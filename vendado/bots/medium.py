"""
Bot MÉDIO: jogador casual que conhece bem as regras.

Características:
    - Memória humana: lembra da maioria das cartas, podendo esquecer alguma de vez em quando.
    - Turno: foca primeiro em conhecer sua mão e depois em eliminar cartas > 5,
      sem estratégia avançada de colecionar pares ou K preto.
    - Reação: intercepta com segurança suas cartas conhecidas (erra muito pouco) e
      tenta roubos apenas quando já viu a carta do oponente.
    - Habilidades: usa J majoritariamente para conhecer a própria mão e Q para
      organizá-la (crescente ou decrescente, a menos custosa), sem pular à toa.
    - Fim de jogo: pede o fim se todas as cartas da mão estiverem <= 5.
"""

from __future__ import annotations

import random

from vendado.bots.base import AbilityChoice, Bot, ReactionChoice
from vendado.bots.memory import BotMemory
from vendado.engine.card import Rank
from vendado.engine.game import Game


class MediumBot(Bot):
    def __init__(self, player_id: int, rng: random.Random | None = None) -> None:
        r = rng or random.Random()
        mem = BotMemory(player_id, forget_on_other_swap=0.18, forget_on_turn=0.04, rng=r)
        super().__init__(player_id, r, mem)

    def choose_initial_peek(self, game: Game) -> int:
        return self.rng.choice(game.players[self.id].filled_slots)

    def choose_decide(self, game: Game) -> int | None:
        drawn = self.memory.last_drawn
        own = self.memory.known_own(game)
        unknown = self.memory.unknown_own_slots(game)

        # 1º: se tiver carta conhecida > 5 e comprou algo menor, troca logo pela pior.
        if own:
            worst_slot = max(own, key=lambda s: own[s].points)
            if own[worst_slot].points > 5 and drawn.points < own[worst_slot].points:
                return worst_slot

        # 2º: ainda está conhecendo a própria mão -> troca desconhecida se a compra não for altíssima.
        if unknown and drawn.points <= 7:
            return self.rng.choice(unknown)

        # 3º: mão conhecida -> troca qualquer carta se a compra for estritamente menor.
        if own:
            worst_slot = max(own, key=lambda s: own[s].points)
            if drawn.points < own[worst_slot].points:
                return worst_slot
        return None

    def choose_reaction(self, game: Game) -> ReactionChoice:
        top = game.top_card
        # Jogador casual atento: intercepta quase todas as próprias cartas conhecidas.
        mine = [s for s, c in self.memory.known_own(game).items() if c.matches(top)]
        if mine and self.rng.random() < 0.90:
            return ("intercept", mine)

        if game.players[self.id].is_out:
            return None

        # Roubo em cartas já reveladas que conhece (raramente confunde posição).
        matches = [(pid, s) for pid, s, c in self._opp_known(game) if c.matches(top)]
        if matches and self.rng.random() < 0.70:
            pid, slot = self.rng.choice(matches)
            return ("steal", pid, slot)

        opp_unknown = self._opp_unknown(game)
        if opp_unknown and self.rng.random() < 0.02:
            pid, slot = self.rng.choice(opp_unknown)
            return ("steal", pid, slot)
        return None

    def choose_give(self, game: Game) -> int:
        own = self.memory.known_own(game)
        if own:
            worst_slot = max(own, key=lambda s: own[s].points)
            if own[worst_slot].points > 5:
                return worst_slot
        unknown = self.memory.unknown_own_slots(game)
        return self.rng.choice(unknown or game.players[self.id].filled_slots)

    def choose_ability(self, game: Game) -> AbilityChoice:
        ability = game.current_ability
        if ability.rank is Rank.JACK:
            unknown = self.memory.unknown_own_slots(game)
            if unknown:
                return ("peek", self.id, self.rng.choice(unknown))
            opp_unknown = self._opp_unknown(game)
            if opp_unknown:
                pid, slot = self.rng.choice(opp_unknown)
                return ("peek", pid, slot)
            opponents = self._opponents(game)
            if opponents:
                target = self.rng.choice(opponents)
                return ("peek", target.id, self.rng.choice(target.filled_slots))
            return ("skip",)

        # Q: tenta organizar a própria mão (crescente ou decrescente, a menos custosa).
        sort_swap = self._best_sort_swap(game)
        if sort_swap is not None:
            return ("swap", sort_swap[0], sort_swap[1])

        # Mão já ordenada: não desperdiça o Q — pega carta mais leve fora ou mexe nos oponentes.
        own = self.memory.known_own(game)
        opp_known = self._opp_known(game)
        if own and opp_known:
            worst_slot = max(own, key=lambda s: own[s].points)
            best_pid, best_slot, best_card = min(opp_known, key=lambda item: item[2].points)
            if best_card.points < own[worst_slot].points:
                return ("swap", (self.id, worst_slot), (best_pid, best_slot))

        opp_positions = [(p.id, s) for p in self._opponents(game) for s in p.filled_slots]
        if len(opp_positions) >= 2:
            a, b = self.rng.sample(opp_positions, 2)
            return ("swap", a, b)

        all_positions = [(p.id, s) for p in game.players if not p.is_out for s in p.filled_slots]
        if len(all_positions) >= 2:
            a, b = self.rng.sample(all_positions, 2)
            return ("swap", a, b)
        return ("skip",)

    def _best_sort_swap(self, game: Game):
        """Retorna um par de posições próprias para aproximar a mão da ordem crescente/decrescente."""
        own = self.memory.known_own(game)
        if len(own) < 2:
            return None
        slots = sorted(own)
        pts = [own[s].points for s in slots]
        asc = sorted(pts)
        desc = sorted(pts, reverse=True)
        if pts == asc or pts == desc:
            return None

        diff_asc = sum(a != b for a, b in zip(pts, asc))
        diff_desc = sum(a != b for a, b in zip(pts, desc))
        target = asc if diff_asc <= diff_desc else desc

        # Procura primeiro uma troca direta que já coloque duas cartas nos lugares certos.
        for i in range(len(slots)):
            if pts[i] == target[i]:
                continue
            for j in range(i + 1, len(slots)):
                if pts[j] == target[i] and target[j] == pts[i]:
                    return ((self.id, slots[i]), (self.id, slots[j]))
            for j in range(i + 1, len(slots)):
                if pts[j] == target[i] and pts[j] != target[j]:
                    return ((self.id, slots[i]), (self.id, slots[j]))
        return None

    def wants_to_end(self, game: Game) -> bool:
        # Pede o fim se conhecer toda a mão e todas as cartas forem <= 5.
        if self.memory.unknown_own_slots(game):
            return False
        own = self.memory.known_own(game)
        return bool(own) and all(c.points <= 5 for c in own.values())
