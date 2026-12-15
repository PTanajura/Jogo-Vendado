"""
Bot DIFÍCIL: jogador estrategista.

Características:
    - Memória quase perfeita (raramente esquece alguma carta).
    - Nunca chuta roubo às cegas: só rouba quando conhece a carta do oponente.
    - Conhece rapidamente sua mão nos primeiros turnos.
    - Coleciona K preto (0 pts) e Ás (1 pt) para manter a pontuação mínima.
    - Junta cartas iguais (pares/trincas) quando têm valor razoável (<= 6),
      visando interceptar várias cartas de uma só vez.
    - Usa J para mapear sua mão e depois as dos adversários; usa Q para pegar
      cartas baixas/pares ou embaralhar a mão dos adversários.
    - Pede o fim com mão muito forte: todas <= 3 e menor número de cartas da mesa
      (ou soma total <= 4).
"""

from __future__ import annotations

import random

from vendado.bots.base import AbilityChoice, Bot, ReactionChoice
from vendado.bots.memory import BotMemory
from vendado.engine.card import Rank
from vendado.engine.game import Game


class HardBot(Bot):
    def __init__(self, player_id: int, rng: random.Random | None = None) -> None:
        r = rng or random.Random()
        mem = BotMemory(player_id, forget_on_other_swap=0.04, forget_on_turn=0.01, rng=r)
        super().__init__(player_id, r, mem)

    def choose_initial_peek(self, game: Game) -> int:
        return self.rng.choice(game.players[self.id].filled_slots)

    def _own_ranks(self, own: dict[int, object]) -> set[Rank]:
        return {c.rank for c in own.values()}

    def _worst_replaceable_slot(self, own: dict[int, object]) -> int:
        """
        Escolhe a pior carta própria para descartar/entregar, evitando quebrar
        K preto (0), Ás (1) ou cartas repetidas (pares para interceptação múltipla).
        """
        counts: dict[Rank, int] = {}
        for c in own.values():
            counts[c.rank] = counts.get(c.rank, 0) + 1

        def discard_priority(slot: int) -> tuple[int, int]:
            c = own[slot]
            is_isolated = 1 if counts[c.rank] == 1 else 0
            return (is_isolated, c.points)

        return max(own, key=discard_priority)

    def choose_decide(self, game: Game) -> int | None:
        drawn = self.memory.last_drawn
        own = self.memory.known_own(game)
        unknown = self.memory.unknown_own_slots(game)

        # 1º: K preto (0) e Ás (1) são ouro — sempre entram no lugar da pior carta ou desconhecida.
        if drawn.points <= 1:
            if own:
                worst = max(own, key=lambda s: own[s].points)
                if own[worst].points > drawn.points:
                    return worst
            if unknown:
                return self.rng.choice(unknown)

        # 2º: junta pares de cartas razoáveis (<= 6) para interceptar múltiplas de uma vez.
        if drawn.points <= 6 and drawn.rank in self._own_ranks(own):
            if own:
                worst = self._worst_replaceable_slot(own)
                if own[worst].points > drawn.points and own[worst].rank is not drawn.rank:
                    return worst
            if unknown:
                return self.rng.choice(unknown)

        # 3º: busca conhecer rapidamente a própria mão (troca desconhecida com qualquer carta < 10).
        if unknown and drawn.points <= 8:
            return self.rng.choice(unknown)

        # 4º: elimina cartas altas conhecidas (> 3) ou melhora cartas isoladas.
        if own:
            worst = self._worst_replaceable_slot(own)
            if own[worst].points > 3 and drawn.points < own[worst].points:
                return worst
            if drawn.points < own[worst].points:
                return worst
        return None

    def choose_reaction(self, game: Game) -> ReactionChoice:
        top = game.top_card
        # Intercepta praticamente todas as cartas próprias conhecidas (inclusive múltiplas).
        mine = [s for s, c in self.memory.known_own(game).items() if c.matches(top)]
        if mine and self.rng.random() < 0.97:
            return ("intercept", mine)

        if game.players[self.id].is_out:
            return None

        # Estrategista NUNCA chuta roubo às cegas: só rouba quando conhece a carta.
        matches = [(pid, s) for pid, s, c in self._opp_known(game) if c.matches(top)]
        if matches and self.rng.random() < 0.92:
            pid, slot = min(matches, key=lambda item: game.players[item[0]].card_count)
            return ("steal", pid, slot)
        return None

    def choose_give(self, game: Game) -> int:
        own = self.memory.known_own(game)
        if own:
            worst = self._worst_replaceable_slot(own)
            if own[worst].points > 3:
                return worst
        unknown = self.memory.unknown_own_slots(game)
        return self.rng.choice(unknown or game.players[self.id].filled_slots)

    def choose_ability(self, game: Game) -> AbilityChoice:
        ability = game.current_ability
        if ability.rank is Rank.JACK:
            unknown = self.memory.unknown_own_slots(game)
            if unknown:
                return ("peek", self.id, self.rng.choice(unknown))
            # Espia adversários, priorizando quem tem menos cartas.
            opp_unknown = self._opp_unknown(game)
            if opp_unknown:
                pid, slot = min(opp_unknown, key=lambda item: game.players[item[0]].card_count)
                return ("peek", pid, slot)
            opponents = self._opponents(game)
            if opponents:
                target = min(opponents, key=lambda p: p.card_count)
                return ("peek", target.id, self.rng.choice(target.filled_slots))
            return ("skip",)

        # Q: 1º troca carta ruim sua (> 3) por carta baixa (<= 3) ou par conhecida de oponente.
        own = self.memory.known_own(game)
        opp_known = self._opp_known(game)
        if own and opp_known:
            worst = self._worst_replaceable_slot(own)
            best_pid, best_slot, best_card = min(opp_known, key=lambda item: item[2].points)
            if own[worst].points > 3 and best_card.points < own[worst].points:
                return ("swap", (self.id, worst), (best_pid, best_slot))

        # 2º: atrapalha os adversários trocando cartas entre quem tem menos cartas.
        opponents = sorted(self._opponents(game), key=lambda p: p.card_count)
        if len(opponents) >= 2:
            p1, p2 = opponents[0], opponents[1]
            return ("swap", (p1.id, self.rng.choice(p1.filled_slots)),
                    (p2.id, self.rng.choice(p2.filled_slots)))
        if opponents and len(opponents[0].filled_slots) >= 2:
            p = opponents[0]
            s1, s2 = self.rng.sample(p.filled_slots, 2)
            return ("swap", (p.id, s1), (p.id, s2))
        return ("skip",)

    def wants_to_end(self, game: Game) -> bool:
        if self.memory.unknown_own_slots(game):
            return False
        own = self.memory.known_own(game)
        if not own:
            return False
        me = game.players[self.id]
        total = sum(c.points for c in own.values())
        if total <= 4:
            return True
        all_low = all(c.points <= 3 for c in own.values())
        opponents = self._opponents(game)
        min_opp_cards = min((p.card_count for p in opponents), default=me.card_count)
        return all_low and me.card_count <= min_opp_cards
