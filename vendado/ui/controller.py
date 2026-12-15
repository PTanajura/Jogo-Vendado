"""
Controlador da partida solo.

Ele é a "ponte" entre três coisas:
    1. o MOTOR (regras, em vendado/engine);
    2. o TEMPO (janela de 3 s, pausas para os bots "pensarem");
    3. os CLIQUES do jogador humano (que chegam da tela).

Importante: este arquivo NÃO usa Pygame. A tela apenas chama update(dt) a cada
quadro e repassa os cliques. Isso deixa o controlador fácil de testar e, no
futuro, reaproveitável num servidor multiplayer.
"""

from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass

from vendado import config
from vendado.bots import Bot, create_bot
from vendado.engine import Card, EventType, Game, Phase, Rank, RuleError
from vendado.engine.scoring import MatchResult
from vendado.ui.messages import describe_event

HUMAN_ID = 0
BOT_NAMES = ["Ana", "Beto", "Caio", "Duda", "Edu", "Fábio", "Gabi", "Léo", "Nina", "Rafa"]

# Tempos (em segundos) para a partida ficar acompanhável.
BOT_SPEED_PRESETS: dict[str, tuple[float, tuple[float, float]]] = {
    "lento": (2.6, (2.2, 4.5)),
    "normal": (1.8, (1.8, 4.2)),
    "rapido": (1.2, (1.2, 3.6)),
}
BOT_THINK_SECONDS = 1.8             # padrão ("normal")
BOT_REACTION_RANGE = (1.8, 4.2)     # padrão ("normal")
INITIAL_PEEK_SECONDS = 1.8          # tempo curto para memorizar a carta inicial
REVEAL_SECONDS = 2.5                # quanto tempo uma carta espiada fica visível
FAILED_REVEAL_SECONDS = 2.5         # carta revelada num erro de interceptação/roubo
HIGHLIGHT_SECONDS = 1.2             # destaque visual de posições que mudaram
MESSAGE_SECONDS = 2.5
END_BANNER_SECONDS = 2.8            # aviso grande no centro quando alguém pede o fim

Position = tuple[int, int]


@dataclass
class Reveal:
    """Uma carta que o humano pode ver virada para cima até `expires`."""
    card: Card
    expires: float


class GameController:
    def __init__(
        self,
        num_bots: int = 3,
        hand_size: int = config.DEFAULT_HAND_SIZE,
        seed: int | None = None,
        previous_result: MatchResult | None = None,
        first_player: int = 0,
        reaction_seconds: float = config.REACTION_WINDOW_SECONDS,
        bot_speed: str = "normal",
        difficulty: str = "medio",
        auto_compact: bool = False,
    ) -> None:
        self.rng = random.Random(seed)
        self.reaction_seconds = reaction_seconds
        self.difficulty = difficulty
        think, react_range = BOT_SPEED_PRESETS.get(bot_speed, BOT_SPEED_PRESETS["normal"])
        self.bot_think_seconds = think
        self.bot_reaction_range = react_range
        self.names = ["Você"] + self.rng.sample(BOT_NAMES, num_bots)
        self.game = Game(self.names, hand_size=hand_size, seed=seed,
                         first_player=first_player, previous_result=previous_result,
                         auto_compact=auto_compact)
        self.bots: dict[int, Bot] = {
            pid: create_bot(difficulty, pid, random.Random(self.rng.random()))
            for pid in range(1, num_bots + 1)
        }

        self.time = 0.0                                   # relógio interno
        self.reveals: dict[Position, Reveal] = {}         # cartas visíveis ao humano
        self.highlights: dict[Position, float] = {}       # posições destacadas (dourado)
        self.error_highlights: dict[Position, float] = {} # posições de erro (vermelho)
        self.log: deque[str] = deque(maxlen=9)            # histórico na tela
        self.message = ""                                 # aviso temporário
        self._message_until = 0.0
        self.end_call_banner = ""                         # aviso grande de pedido de fim
        self._end_banner_until = 0.0
        self._start_hold_until = 0.0                      # aguarda espiada inicial virar
        self.q_selection: Position | None = None          # 1ª carta escolhida na Dama

        self._event_cursor = 0
        self._reaction_serial = -1          # última janela de reação vista
        self.reaction_deadline = 0.0        # quando a janela atual fecha
        self._bot_reactions: dict[int, tuple[float, tuple]] = {}
        self._bot_key = None                # identifica a ação de bot em espera
        self._bot_ready_at = 0.0

    # ======================================================================
    # Laço principal: chamado pela tela a cada quadro
    # ======================================================================
    def update(self, dt: float) -> None:
        self.time += dt
        g = self.game
        if g.phase is Phase.INITIAL_PEEK:
            self._bots_initial_peek()
        elif self.is_waiting_initial_flip():
            pass  # aguarda a carta da espiada inicial virar para baixo antes de começar
        elif g.phase is Phase.REACTION:
            self._update_reaction()
        elif g.phase is not Phase.GAME_OVER:
            self._update_bot_turn()
        self._process_events()
        self._expire_visuals()

    # ======================================================================
    # Consultas para a tela
    # ======================================================================
    def is_waiting_initial_flip(self) -> bool:
        """True enquanto a carta da espiada inicial ainda está visível."""
        return self.time < self._start_hold_until
    @property
    def phase(self) -> Phase:
        return self.game.phase

    @property
    def human_turn(self) -> bool:
        return self.game.current == HUMAN_ID

    def reaction_time_left(self) -> float:
        if self.game.phase is not Phase.REACTION:
            return 0.0
        return max(0.0, self.reaction_deadline - self.time)

    def visible_card(self, pid: int, slot: int) -> Card | None:
        """Carta que o humano enxerga nessa posição (None = virada para baixo)."""
        card = self.game.players[pid].hand[slot]
        if card is None:
            return None
        if self.game.phase is Phase.GAME_OVER:
            return card                                  # no fim, tudo é revelado
        reveal = self.reveals.get((pid, slot))
        # Só mostra se a carta ainda for a mesma (uma Dama pode tê-la movido).
        if reveal and reveal.card.id == card.id:
            return card
        return None

    def human_drawn_card(self) -> Card | None:
        g = self.game
        if g.phase is Phase.DECIDE and g.current == HUMAN_ID:
            return g.drawn_card
        return None

    def available_buttons(self) -> list[tuple[str, str]]:
        """Botões que fazem sentido agora: lista de (id, texto)."""
        g = self.game
        if g.phase is Phase.REACTION:
            return [("pass_reaction", "Passar reação")]
        if g.phase is Phase.END_OF_TURN and self.human_turn:
            return [("end_turn", "Encerrar turno"), ("call_end", "Pedir o fim!")]
        ability = g.current_ability
        if ability and ability.player_id == HUMAN_ID:
            return [("skip", "Pular habilidade")]
        return []

    def hint(self) -> str:
        """Frase de orientação mostrada acima da sua mão."""
        g = self.game
        current = self.names[g.current]
        if g.phase is Phase.INITIAL_PEEK:
            if HUMAN_ID not in g.initial_peeks:
                return "Clique em 1 carta sua para espiar (memorize!)"
            return "Memorize sua carta..."
        if g.phase is Phase.DRAW:
            if self.is_waiting_initial_flip():
                has_continuity = any(pid != HUMAN_ID for pid, _ in self.reveals)
                return "Continuidade: memorize a carta do perdedor!" if has_continuity else "Memorize sua carta..."
            return "Sua vez: clique no monte para comprar" if self.human_turn \
                else f"Vez de {current}"
        if g.phase is Phase.DECIDE:
            if self.human_turn:
                return "Clique no DESCARTE para descartar, ou numa carta sua para trocar"
            return f"{current} está decidindo..."
        if g.phase is Phase.REACTION:
            return (f"Reação ({g.top_card.rank.value}): sua carta = interceptar, "
                    f"carta de oponente = roubar")
        if g.phase is Phase.GIVE_CARD:
            thief = g.pending_give[0]
            if thief == HUMAN_ID:
                return "Roubo certo! Escolha uma carta sua para entregar"
            return f"{self.names[thief]} está escolhendo a carta para entregar"
        if g.phase is Phase.ABILITY:
            ab = g.current_ability
            if ab.player_id != HUMAN_ID:
                return f"{self.names[ab.player_id]} está usando a habilidade..."
            if ab.rank is Rank.JACK:
                return "J: clique em QUALQUER carta para espiar"
            if self.q_selection is None:
                return "Q: clique na 1ª carta que deseja trocar"
            return "Q: agora clique na 2ª carta"
        if g.phase is Phase.END_OF_TURN:
            return "Espaço / botão: encerrar turno — ou peça o fim à esquerda" if self.human_turn \
                else f"{current} está terminando o turno..."
        return "Fim de jogo!"

    # ======================================================================
    # Ações do humano (chamadas pela tela)
    # ======================================================================
    def click_card(self, pid: int, slot: int) -> None:
        g = self.game
        try:
            if g.phase is Phase.INITIAL_PEEK and pid == HUMAN_ID:
                card = g.initial_peek(HUMAN_ID, slot)
                self._reveal(pid, slot, card, INITIAL_PEEK_SECONDS)
                self._start_hold_until = self.time + INITIAL_PEEK_SECONDS
            elif self.is_waiting_initial_flip():
                return
            elif g.phase is Phase.DECIDE and self.human_turn and pid == HUMAN_ID:
                g.swap_with_hand(HUMAN_ID, slot)
            elif g.phase is Phase.REACTION:
                if pid == HUMAN_ID:
                    g.intercept(HUMAN_ID, [slot])
                else:
                    g.steal(HUMAN_ID, pid, slot)
            elif g.phase is Phase.GIVE_CARD and g.pending_give[0] == HUMAN_ID:
                if pid != HUMAN_ID:
                    raise RuleError("Escolha uma carta da SUA mão para entregar.")
                g.give_card(HUMAN_ID, slot)
            elif g.phase is Phase.ABILITY and g.current_ability.player_id == HUMAN_ID:
                self._human_ability_click(pid, slot)
            else:
                self.show_message("Agora não é possível usar essa carta.")
        except RuleError as err:
            self.show_message(str(err))

    def click_draw_pile(self) -> None:
        if self.is_waiting_initial_flip():
            return
        if self.game.phase is Phase.DRAW and self.human_turn:
            self._safe(lambda: self.game.draw(HUMAN_ID))

    def click_discard_pile(self) -> None:
        if self.game.phase is Phase.DECIDE and self.human_turn:
            self._safe(lambda: self.game.discard_drawn(HUMAN_ID))

    def press_button(self, button_id: str) -> None:
        g = self.game
        if button_id == "pass_reaction":
            self._pass_reaction()
            return
        actions = {
            "end_turn": lambda: g.end_turn(HUMAN_ID),
            "call_end": lambda: g.call_end(HUMAN_ID),
            "skip": lambda: g.skip_ability(HUMAN_ID),
        }
        if button_id in actions:
            self.q_selection = None
            self._safe(actions[button_id])

    def _pass_reaction(self) -> None:
        """Humano abre mão de reagir: acelera o fim da janela (se bots também não forem agir)."""
        if self.game.phase is not Phase.REACTION:
            return
        if not self._bot_reactions:
            self.game.close_reaction()
            return
        # Há bots com reação agendada: executa a mais próxima imediatamente.
        earliest = min(when for when, _ in self._bot_reactions.values())
        shift = earliest - self.time
        if shift > 0:
            self._bot_reactions = {
                pid: (when - shift, choice) for pid, (when, choice) in self._bot_reactions.items()
            }
            self.reaction_deadline = max(self.time + 0.05, self.reaction_deadline - shift)

    def show_message(self, text: str) -> None:
        self.message = text
        self._message_until = self.time + MESSAGE_SECONDS

    # ======================================================================
    # Funções internas
    # ======================================================================
    def _safe(self, action) -> None:
        try:
            action()
        except RuleError as err:
            self.show_message(str(err))

    def _human_ability_click(self, pid: int, slot: int) -> None:
        g = self.game
        if g.current_ability.rank is Rank.JACK:
            card = g.use_peek(HUMAN_ID, pid, slot)
            self._reveal(pid, slot, card, REVEAL_SECONDS)
            return
        # Dama: primeiro clique escolhe, segundo clique troca.
        g.player(pid).card_at(slot)  # valida que existe carta ali
        if self.q_selection is None:
            self.q_selection = (pid, slot)
        elif self.q_selection == (pid, slot):
            self.q_selection = None  # clicar de novo desmarca
        else:
            first, self.q_selection = self.q_selection, None
            g.use_swap(HUMAN_ID, first, (pid, slot))

    def _reveal(self, pid: int, slot: int, card: Card, seconds: float) -> None:
        self.reveals[(pid, slot)] = Reveal(card, self.time + seconds)

    def _expire_visuals(self) -> None:
        self.reveals = {k: v for k, v in self.reveals.items() if v.expires > self.time}
        self.highlights = {k: v for k, v in self.highlights.items() if v > self.time}
        self.error_highlights = {k: v for k, v in self.error_highlights.items() if v > self.time}
        if self.message and self.time > self._message_until:
            self.message = ""
        if self.end_call_banner and self.time > self._end_banner_until:
            self.end_call_banner = ""

    def _process_events(self) -> None:
        """Lê os eventos novos visíveis ao humano: histórico + efeitos visuais."""
        events = self.game.events
        for e in events[self._event_cursor:]:
            if not e.is_visible_to(HUMAN_ID):
                continue
            text = describe_event(e, self.names)
            if text:
                self.log.append(text)
            self._visual_effects(e)
        self._event_cursor = len(events)

    def _shift_visuals(self, pid: int, from_slot: int, delta: int) -> None:
        """Mantém revelações e destaques alinhados quando cartas deslizam na mão."""
        for store in (self.reveals, self.highlights, self.error_highlights):
            moved = {}
            for (p, s), val in list(store.items()):
                if p == pid and (s > from_slot if delta < 0 else s >= from_slot):
                    del store[(p, s)]
                    moved[(p, s + delta)] = val
            store.update(moved)

    def _visual_effects(self, e) -> None:
        d, t = e.data, e.type
        until = self.time + HIGHLIGHT_SECONDS
        if t is EventType.INTERCEPT_FAILED:
            self._reveal(d["player"], d["slot"], d["card"], FAILED_REVEAL_SECONDS)
            self.error_highlights[(d["player"], d["slot"])] = self.time + FAILED_REVEAL_SECONDS
            self.show_message(f"{self.names[d['player']]} errou a interceptação!")
        elif t is EventType.STEAL_FAILED:
            self._reveal(d["target"], d["slot"], d["card"], FAILED_REVEAL_SECONDS)
            self.error_highlights[(d["target"], d["slot"])] = self.time + FAILED_REVEAL_SECONDS
            self.show_message(f"{self.names[d['player']]} errou o roubo!")
        elif t is EventType.CONTINUITY_PEEK:
            # Perdedor espia após a carta do usuário virar, pelo mesmo tempo.
            self._reveal(d["owner"], d["slot"], d["card"], INITIAL_PEEK_SECONDS)
            self._start_hold_until = max(self._start_hold_until, self.time + INITIAL_PEEK_SECONDS)
        elif t is EventType.CARD_DISCARDED:
            if d.get("compact", True):
                if d["source"] == "intercept":
                    self._shift_visuals(d["player"], d["slot"], -1)
                elif d["source"] == "steal":
                    self._shift_visuals(d["target"], d["slot"], -1)
        elif t in (EventType.HAND_SWAPPED, EventType.PENALTY):
            self.highlights[(d["player"], d["slot"])] = until
        elif t is EventType.PEEK_USED:
            self.highlights[(d["target"], d["slot"])] = until
        elif t is EventType.SWAP_USED:
            self.highlights[tuple(d["a"])] = until
            self.highlights[tuple(d["b"])] = until
        elif t is EventType.CARD_GIVEN:
            if d.get("compact", True):
                self._shift_visuals(d["player"], d["from_slot"], -1)
                self._shift_visuals(d["target"], d["to_slot"], +1)
            self.highlights[(d["target"], d["to_slot"])] = until
        elif t is EventType.END_CALLED:
            self.end_call_banner = f"{self.names[d['player']].upper()} PEDIU O FIM!"
            self._end_banner_until = self.time + END_BANNER_SECONDS

    # ---------------------------------------------------------------- bots
    def _bots_initial_peek(self) -> None:
        # Os bots (inclusive o perdedor) aguardam o usuário espiar e a carta virar para baixo.
        if HUMAN_ID not in self.game.initial_peeks or self.is_waiting_initial_flip():
            return
        for pid, bot in self.bots.items():
            if pid not in self.game.initial_peeks and self.game.phase is Phase.INITIAL_PEEK:
                bot.observe(self.game)
                self.game.initial_peek(pid, bot.choose_initial_peek(self.game))

    def _update_reaction(self) -> None:
        """Gerencia a janela de 3 s e as reações agendadas dos bots."""
        g = self.game
        if g.reaction_serial != self._reaction_serial:
            # Nova carta no descarte: reinicia o cronômetro e cada bot decide se reage.
            self._reaction_serial = g.reaction_serial
            self.reaction_deadline = self.time + self.reaction_seconds
            self._bot_reactions = {}
            min_d, max_d = self.bot_reaction_range
            max_d = min(max_d, max(min_d, self.reaction_seconds * 0.85))
            min_d = min(min_d, max_d)
            for pid, bot in self.bots.items():
                bot.observe(g)
                choice = bot.choose_reaction(g)
                if choice:
                    delay = self.rng.uniform(min_d, max_d)
                    self._bot_reactions[pid] = (self.time + delay, choice)

        # Executa as reações cujo tempo chegou (a mais rápida primeiro).
        for pid, (when, choice) in sorted(self._bot_reactions.items(), key=lambda i: i[1][0]):
            if self.time < when:
                break
            del self._bot_reactions[pid]
            self._execute_bot_reaction(pid, choice)
            if g.phase is not Phase.REACTION or g.reaction_serial != self._reaction_serial:
                return  # algo mudou na mesa: recomeça no próximo quadro

        if self.time >= self.reaction_deadline:
            g.close_reaction()

    def _execute_bot_reaction(self, pid: int, choice: tuple) -> None:
        try:
            if choice[0] == "intercept":
                self.game.intercept(pid, choice[1])
            elif choice[0] == "steal":
                self.game.steal(pid, choice[1], choice[2])
        except RuleError:
            pass  # a situação mudou desde que o bot decidiu (ex.: carta já saiu)

    def _actor(self) -> int | None:
        """Quem precisa agir agora fora da janela de reação."""
        g = self.game
        if g.phase in (Phase.DRAW, Phase.DECIDE, Phase.END_OF_TURN):
            return g.current
        if g.phase is Phase.GIVE_CARD:
            return g.pending_give[0]
        if g.phase is Phase.ABILITY:
            return g.current_ability.player_id
        return None

    def _update_bot_turn(self) -> None:
        actor = self._actor()
        if actor is None or actor not in self.bots:
            self._bot_key = None
            return
        # Cada nova situação ganha uma pausa de "pensamento" antes da ação.
        key = (self.game.phase, actor, len(self.game.events))
        if key != self._bot_key:
            self._bot_key = key
            self._bot_ready_at = self.time + self.bot_think_seconds
            return
        if self.time >= self._bot_ready_at:
            self._execute_bot_turn(actor)

    def _execute_bot_turn(self, pid: int) -> None:
        g, bot = self.game, self.bots[pid]
        bot.observe(g)
        try:
            if g.phase is Phase.DRAW:
                g.draw(pid)
            elif g.phase is Phase.DECIDE:
                slot = bot.choose_decide(g)
                g.discard_drawn(pid) if slot is None else g.swap_with_hand(pid, slot)
            elif g.phase is Phase.GIVE_CARD:
                g.give_card(pid, bot.choose_give(g))
            elif g.phase is Phase.ABILITY:
                choice = bot.choose_ability(g)
                if choice[0] == "peek":
                    g.use_peek(pid, choice[1], choice[2])
                elif choice[0] == "swap":
                    g.use_swap(pid, choice[1], choice[2])
                else:
                    g.skip_ability(pid)
            elif g.phase is Phase.END_OF_TURN:
                g.call_end(pid) if bot.wants_to_end(g) else g.end_turn(pid)
        except RuleError:
            self._bot_fallback(pid)

    def _bot_fallback(self, pid: int) -> None:
        """Se o bot tentar algo inválido, faz uma ação segura para o jogo não travar."""
        g = self.game
        if g.phase is Phase.DECIDE:
            g.discard_drawn(pid)
        elif g.phase is Phase.GIVE_CARD:
            g.give_card(pid, g.players[pid].filled_slots[0])
        elif g.phase is Phase.ABILITY:
            g.skip_ability(pid)
        elif g.phase is Phase.END_OF_TURN:
            g.end_turn(pid)
