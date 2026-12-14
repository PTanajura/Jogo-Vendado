"""
Motor de regras do Vendado.

O jogo é modelado como uma MÁQUINA DE ESTADOS: em cada momento a partida está
numa "fase" (Phase), e cada fase aceita apenas certas ações. Exemplo:
    DRAW (compra) -> só o jogador da vez pode chamar draw()
    DECIDE        -> o jogador da vez escolhe discard_drawn() ou swap_with_hand()
    REACTION      -> QUALQUER jogador pode intercept() ou steal()

Fluxo de um turno:

    DRAW -> DECIDE -> REACTION -> (GIVE_CARD) -> (ABILITY...) -> END_OF_TURN -> próximo
                         ^  |
                         |__|  cada Interceptação/Roubo certo reabre a janela

O motor NÃO conta tempo. A interface é quem cronometra os 3 segundos da janela
de reação e, quando o tempo acaba, chama close_reaction().
"""

from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass
from enum import Enum

from vendado import config
from vendado.engine.card import Card, Rank
from vendado.engine.deck import shuffled_deck
from vendado.engine.errors import RuleError
from vendado.engine.events import Event, EventType
from vendado.engine.player import Player
from vendado.engine.scoring import MatchResult, decide_result


class Phase(Enum):
    INITIAL_PEEK = "espiada_inicial"   # cada jogador olha 1 carta antes de começar
    DRAW = "compra"                    # jogador da vez deve comprar
    DECIDE = "decisao"                 # jogador da vez decide o que fazer com a compra
    REACTION = "reacao"                # janela de Interceptação/Roubo aberta
    GIVE_CARD = "entrega"              # ladrão escolhe a carta que vai entregar
    ABILITY = "habilidade"             # resolvendo habilidades de J/Q na fila
    END_OF_TURN = "fim_de_turno"       # jogador da vez pode pedir o fim da partida
    GAME_OVER = "fim_de_jogo"


@dataclass(frozen=True)
class PendingAbility:
    """Uma habilidade aguardando resolução (J = espiar, Q = trocar)."""
    player_id: int   # quem jogou a carta e vai usar a habilidade
    rank: Rank       # Rank.JACK ou Rank.QUEEN


# Atalho de tipo: uma posição no jogo é (id_do_jogador, índice_da_posição).
Position = tuple[int, int]


class Game:
    def __init__(
        self,
        player_names: list[str],
        hand_size: int = config.DEFAULT_HAND_SIZE,
        num_decks: int | None = None,
        seed: int | None = None,
        first_player: int = 0,
        previous_result: MatchResult | None = None,
        auto_compact: bool = True,
    ) -> None:
        # ---- Validações de configuração
        if not config.MIN_PLAYERS <= len(player_names) <= config.MAX_PLAYERS:
            raise ValueError(
                f"O jogo aceita de {config.MIN_PLAYERS} a {config.MAX_PLAYERS} jogadores."
            )
        if hand_size < config.MIN_HAND_SIZE:
            raise ValueError(f"A mão deve ter pelo menos {config.MIN_HAND_SIZE} cartas.")

        # Gerador aleatório próprio: com a mesma seed, a partida é idêntica (útil em testes).
        self.rng = random.Random(seed)
        self.hand_size = hand_size
        self.auto_compact = auto_compact
        self.num_decks = num_decks or config.recommended_decks(len(player_names), hand_size)

        self.players = [Player(i, name, auto_compact=auto_compact) for i, name in enumerate(player_names)]
        self.draw_pile: list[Card] = shuffled_deck(self.num_decks, self.rng)  # Monte de Compras
        self.discard_pile: list[Card] = []                                    # Pilha de Descarte

        self.phase = Phase.INITIAL_PEEK
        self.current = first_player % len(self.players)   # índice do jogador da vez
        self.drawn_card: Card | None = None               # carta comprada aguardando decisão

        self.ability_queue: deque[PendingAbility] = deque()  # fila de J/Q a resolver
        self.pending_give: tuple[int, int, int] | None = None  # (ladrão, alvo, posição vazia)

        # Aumenta a cada carta que cai no descarte. A interface usa isso para
        # saber quando reiniciar o cronômetro da janela de reação.
        self.reaction_serial = 0

        self.end_caller: int | None = None          # quem pediu o encerramento
        self.empty_hand_winners: list[int] = []     # quem esvaziou a mão (em ordem)
        self.initial_peeks: dict[int, int] = {}     # jogador -> posição espiada no início
        self.previous_result = previous_result      # para a regra de continuidade
        self.result: MatchResult | None = None
        self.events: list[Event] = []

        self._deal()
        self._emit(EventType.GAME_STARTED, players=[p.name for p in self.players],
                   num_decks=self.num_decks, hand_size=hand_size)

    # ======================================================================
    # Consultas úteis para a interface e para os bots
    # ======================================================================
    @property
    def current_player(self) -> Player:
        return self.players[self.current]

    @property
    def top_card(self) -> Card | None:
        """Carta do topo da Pilha de Descarte (define o valor ativo)."""
        return self.discard_pile[-1] if self.discard_pile else None

    @property
    def current_ability(self) -> PendingAbility | None:
        if self.phase is Phase.ABILITY and self.ability_queue:
            return self.ability_queue[0]
        return None

    def player(self, player_id: int) -> Player:
        if not 0 <= player_id < len(self.players):
            raise RuleError(f"Jogador {player_id} não existe.")
        return self.players[player_id]

    def events_for(self, player_id: int) -> list[Event]:
        """Somente os eventos que este jogador tem direito de ver."""
        return [e for e in self.events if e.is_visible_to(player_id)]

    def total_cards(self) -> int:
        """Conta todas as cartas do jogo (usado nos testes para garantir que nada some)."""
        in_hands = sum(p.card_count for p in self.players)
        drawn = 1 if self.drawn_card else 0
        return len(self.draw_pile) + len(self.discard_pile) + in_hands + drawn

    # ======================================================================
    # 4. Preparação
    # ======================================================================
    def _deal(self) -> None:
        """Distribui as cartas uma a uma, em rodadas, como numa mesa real."""
        for _ in range(self.hand_size):
            for p in self.players:
                p.add(self.draw_pile.pop())

    def initial_peek(self, player_id: int, slot: int) -> Card:
        """Regra 4.4: cada jogador olha 1 carta da própria mão antes do 1º turno."""
        self._require_phase(Phase.INITIAL_PEEK)
        if player_id in self.initial_peeks:
            raise RuleError("Você já fez sua espiada inicial.")
        card = self.player(player_id).card_at(slot)
        self.initial_peeks[player_id] = slot
        self._emit(EventType.INITIAL_PEEK, private_to={player_id},
                   player=player_id, slot=slot, card=card)

        # Quando todos espiarem, aplica a continuidade e começa o 1º turno.
        if len(self.initial_peeks) == len(self.players):
            self._apply_continuity()
            self._start_turn()
        return card

    def _apply_continuity(self) -> None:
        """
        Regra de continuidade: os vencedores da partida anterior veem a mesma
        carta que o perdedor escolheu na espiada inicial desta partida.
        """
        prev = self.previous_result
        if prev is None:
            return
        for loser_id in prev.loser_ids:
            if loser_id not in self.initial_peeks:
                continue
            slot = self.initial_peeks[loser_id]
            card = self.players[loser_id].card_at(slot)
            for winner_id in prev.winner_ids:
                if winner_id != loser_id and winner_id < len(self.players):
                    self._emit(EventType.CONTINUITY_PEEK, private_to={winner_id},
                               player=winner_id, owner=loser_id, slot=slot, card=card)

    # ======================================================================
    # 5.1 Turno básico
    # ======================================================================
    def draw(self, player_id: int) -> Card | None:
        """Compra 1 carta do Monte de Compras e a olha em segredo."""
        self._require_phase(Phase.DRAW)
        self._require_active(player_id)
        card = self._take_from_draw_pile()
        if card is None:
            # Caso raríssimo: todas as cartas estão nas mãos. O turno é pulado.
            self._end_of_turn_or_advance()
            return None
        self.drawn_card = card
        self.phase = Phase.DECIDE
        self._emit(EventType.CARD_DRAWN, player=player_id)
        self._emit(EventType.DRAWN_CARD_SEEN, private_to={player_id},
                   player=player_id, card=card)
        return card

    def discard_drawn(self, player_id: int) -> None:
        """Descarte direto: a carta comprada vai virada para cima ao descarte."""
        self._require_phase(Phase.DECIDE)
        self._require_active(player_id)
        card, self.drawn_card = self.drawn_card, None
        self._put_on_discard(card, player_id, source="discard")

    def swap_with_hand(self, player_id: int, slot: int) -> Card:
        """Descarte por troca: a compra entra na posição e a antiga vai ao descarte."""
        self._require_phase(Phase.DECIDE)
        self._require_active(player_id)
        old = self.current_player.replace(slot, self.drawn_card)
        self.drawn_card = None
        self._emit(EventType.HAND_SWAPPED, player=player_id, slot=slot)
        self._put_on_discard(old, player_id, source="swap")
        return old

    # ======================================================================
    # 5.2 Interceptação e 5.3 Roubo (fase REACTION)
    # ======================================================================
    def intercept(self, player_id: int, slots: list[int]) -> list[bool]:
        """
        Joga uma ou mais cartas PRÓPRIAS com o mesmo rank do topo do descarte.
        Retorna uma lista dizendo se cada posição acertou (True) ou errou (False).
        Cada carta errada volta para o lugar e gera 1 carta de penalidade.
        """
        self._require_phase(Phase.REACTION)
        player = self.player(player_id)
        if not slots or len(set(slots)) != len(slots):
            raise RuleError("Informe posições diferentes para interceptar.")
        # Valida TODAS as posições antes de mexer em qualquer carta.
        indexed = [(i, s, player.card_at(s)) for i, s in enumerate(slots)]
        target_rank = self.top_card.rank  # o topo nunca muda de rank numa interceptação

        # Processa da maior posição para a menor, para que remoções não desloquem
        # os índices das posições anteriores na mesma chamada.
        results = [False] * len(slots)
        for orig_idx, slot, card in sorted(indexed, key=lambda item: item[1], reverse=True):
            if card.rank is target_rank:
                player.remove(slot)
                self._put_on_discard(card, player_id, source="intercept", slot=slot)
                results[orig_idx] = True
            else:
                # Erro: a carta foi revelada a todos e volta para a mesma posição.
                self._emit(EventType.INTERCEPT_FAILED, player=player_id, slot=slot, card=card)
                self._give_penalty(player_id)
                results[orig_idx] = False

        self._check_empty_hand(player_id)
        return results

    def steal(self, player_id: int, target_id: int, target_slot: int) -> bool:
        """
        Aponta uma carta de OUTRO jogador com o mesmo rank do topo.
        Acerto: a carta vai ao descarte e o ladrão deve entregar 1 carta sua
                (fase GIVE_CARD -> chame give_card()).
        Erro:   a carta fica onde está e o ladrão recebe 1 penalidade.
        """
        self._require_phase(Phase.REACTION)
        if player_id == target_id:
            raise RuleError("Para jogar cartas próprias use a Interceptação.")
        thief = self.player(player_id)
        if thief.is_out:
            raise RuleError("Você não tem cartas para entregar.")
        target = self.player(target_id)
        card = target.card_at(target_slot)

        if card.rank is self.top_card.rank:
            target.remove(target_slot)
            self._put_on_discard(card, player_id, source="steal",
                                 target=target_id, slot=target_slot)
            self.pending_give = (player_id, target_id, target_slot)
            self.phase = Phase.GIVE_CARD
            return True

        self._emit(EventType.STEAL_FAILED, player=player_id, target=target_id,
                   slot=target_slot, card=card)
        self._give_penalty(player_id)
        return False

    def give_card(self, player_id: int, slot: int) -> None:
        """Após um Roubo certo: o ladrão entrega 1 carta sua (sem olhar) ao alvo."""
        self._require_phase(Phase.GIVE_CARD)
        thief_id, target_id, empty_slot = self.pending_give
        if player_id != thief_id:
            raise RuleError("Só quem realizou o Roubo entrega a carta.")
        card = self.players[thief_id].remove(slot)
        self.players[target_id].place(empty_slot, card)
        self.pending_give = None
        self._emit(EventType.CARD_GIVEN, player=thief_id, from_slot=slot,
                   target=target_id, to_slot=empty_slot, compact=self.auto_compact)
        # A carta roubada caiu na mesa: reabre a janela para novas reações.
        self.phase = Phase.REACTION
        self.reaction_serial += 1
        self._check_empty_hand(thief_id)

    def close_reaction(self) -> None:
        """Chamado pela interface quando a janela de 3 segundos termina sem reações."""
        self._require_phase(Phase.REACTION)
        self._emit(EventType.REACTION_CLOSED)
        self._next_ability_or_end_turn()

    # ======================================================================
    # 6. Habilidades especiais (J e Q)
    # ======================================================================
    def use_peek(self, player_id: int, target_id: int, slot: int) -> Card:
        """J: olha em segredo 1 carta qualquer em jogo."""
        self._require_ability(player_id, Rank.JACK)
        card = self.player(target_id).card_at(slot)
        self._emit(EventType.PEEK_USED, player=player_id, target=target_id, slot=slot)
        self._emit(EventType.PEEK_RESULT, private_to={player_id},
                   player=player_id, target=target_id, slot=slot, card=card)
        self.ability_queue.popleft()
        self._next_ability_or_end_turn()
        return card

    def use_swap(self, player_id: int, a: Position, b: Position) -> None:
        """Q: troca de lugar 2 cartas quaisquer em jogo, sem revelá-las."""
        self._require_ability(player_id, Rank.QUEEN)
        if a == b:
            raise RuleError("Escolha duas posições diferentes.")
        pa, pb = self.player(a[0]), self.player(b[0])
        card_a, card_b = pa.card_at(a[1]), pb.card_at(b[1])
        pa.hand[a[1]], pb.hand[b[1]] = card_b, card_a
        self._emit(EventType.SWAP_USED, player=player_id, a=a, b=b)
        self.ability_queue.popleft()
        self._next_ability_or_end_turn()

    def skip_ability(self, player_id: int) -> None:
        """A habilidade é opcional: o jogador pode abrir mão dela."""
        ability = self.current_ability
        if ability is None or ability.player_id != player_id:
            raise RuleError("Não há habilidade sua para pular.")
        self._emit(EventType.ABILITY_SKIPPED, player=player_id, rank=ability.rank)
        self.ability_queue.popleft()
        self._next_ability_or_end_turn()

    # ======================================================================
    # 7. Fim de turno e fim de jogo
    # ======================================================================
    def call_end(self, player_id: int) -> None:
        """Pedido de encerramento: todos os outros jogam mais 1 turno."""
        self._require_phase(Phase.END_OF_TURN)
        self._require_active(player_id)
        self.end_caller = player_id
        self._emit(EventType.END_CALLED, player=player_id)
        self._advance_turn()

    def end_turn(self, player_id: int) -> None:
        """Encerra o turno normalmente (sem pedir o fim da partida)."""
        self._require_phase(Phase.END_OF_TURN)
        self._require_active(player_id)
        self._advance_turn()

    # ======================================================================
    # Funções internas (o "_" no início indica uso interno da classe)
    # ======================================================================
    def _emit(self, type_: EventType, private_to: set[int] | None = None, **data) -> None:
        visible = frozenset(private_to) if private_to is not None else None
        self.events.append(Event(type_, data, visible))

    def _require_phase(self, *phases: Phase) -> None:
        if self.phase not in phases:
            raise RuleError(f"Ação indisponível na fase '{self.phase.value}'.")

    def _require_active(self, player_id: int) -> None:
        if player_id != self.current:
            raise RuleError("Não é o seu turno.")

    def _require_ability(self, player_id: int, rank: Rank) -> None:
        ability = self.current_ability
        if ability is None or ability.player_id != player_id or ability.rank is not rank:
            raise RuleError("Você não tem essa habilidade para usar agora.")

    def _put_on_discard(self, card: Card, by: int, source: str, **extra) -> None:
        """Toda carta que cai no descarte passa por aqui: abre a janela de reação."""
        self.discard_pile.append(card)
        if card.has_ability:
            # Habilidades acumulam na ordem exata em que as cartas caíram na mesa.
            self.ability_queue.append(PendingAbility(by, card.rank))
        self._emit(EventType.CARD_DISCARDED, player=by, card=card, source=source,
                   compact=self.auto_compact, **extra)
        self.phase = Phase.REACTION
        self.reaction_serial += 1

    def _take_from_draw_pile(self) -> Card | None:
        """Compra do monte; reembaralha o descarte (menos o topo) assim que esvaziar."""
        if not self.draw_pile:
            self._reshuffle_discard()
        card = self.draw_pile.pop() if self.draw_pile else None
        if not self.draw_pile:
            self._reshuffle_discard()
        return card

    def _reshuffle_discard(self) -> None:
        if len(self.discard_pile) <= 1:
            return
        top = self.discard_pile.pop()
        self.draw_pile = self.discard_pile
        self.rng.shuffle(self.draw_pile)
        self.discard_pile = [top]
        self._emit(EventType.DECK_RESHUFFLED, size=len(self.draw_pile))

    def _give_penalty(self, player_id: int) -> None:
        """Penalidade: 1 carta do monte entra na mão SEM o jogador olhar."""
        card = self._take_from_draw_pile()
        if card is None:
            self._emit(EventType.PENALTY_SKIPPED, player=player_id)
            return
        slot = self.players[player_id].add(card)
        self._emit(EventType.PENALTY, player=player_id, slot=slot)

    def _check_empty_hand(self, player_id: int) -> None:
        """Condição 2: quem esvazia a mão vence (o primeiro a fazê-lo)."""
        if self.players[player_id].is_out and player_id not in self.empty_hand_winners:
            self.empty_hand_winners.append(player_id)
            self._emit(EventType.EMPTY_HAND_WIN, player=player_id,
                       is_winner=len(self.empty_hand_winners) == 1)
        # Se sobrar só 1 jogador com cartas, não há mais o que disputar.
        if sum(not p.is_out for p in self.players) < 2:
            self._finish()

    def _start_turn(self) -> None:
        self.phase = Phase.DRAW
        self._emit(EventType.TURN_STARTED, player=self.current)

    def _next_ability_or_end_turn(self) -> None:
        # Jogadores que já saíram (mão vazia) não usam habilidades pendentes.
        while self.ability_queue and self.players[self.ability_queue[0].player_id].is_out:
            self.ability_queue.popleft()
        if self.ability_queue:
            self.phase = Phase.ABILITY
            ab = self.ability_queue[0]
            self._emit(EventType.ABILITY_STARTED, player=ab.player_id, rank=ab.rank)
        else:
            self._end_of_turn_or_advance()

    def _end_of_turn_or_advance(self) -> None:
        # Só faz sentido oferecer "pedir o fim" se ninguém pediu ainda
        # e o jogador da vez continua na partida.
        if self.end_caller is None and not self.current_player.is_out:
            self.phase = Phase.END_OF_TURN
        else:
            self._advance_turn()

    def _advance_turn(self) -> None:
        """Passa a vez para o próximo jogador com cartas (sentido horário)."""
        n = len(self.players)
        for step in range(1, n + 1):
            idx = (self.current + step) % n
            # Chegou de novo a vez de quem pediu o fim -> a partida acaba.
            if self.end_caller is not None and idx == self.end_caller:
                self._finish()
                return
            if not self.players[idx].is_out:
                self.current = idx
                self._start_turn()
                return
        self._finish()

    def _finish(self) -> None:
        if self.phase is Phase.GAME_OVER:
            return
        self.result = decide_result(self.players, self.end_caller, self.empty_hand_winners)
        self.phase = Phase.GAME_OVER
        self._emit(EventType.GAME_OVER,
                   hands={p.id: [str(c) for c in p.cards] for p in self.players},
                   scores=self.result.scores,
                   winners=self.result.winner_ids,
                   losers=self.result.loser_ids)
