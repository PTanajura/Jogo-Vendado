"""
Bot DIFÍCIL: domina suas cartas e atrapalha o jogo alheio.

Características:
    - Memória quase perfeita (raramente esquece alguma carta).
    - Turno: conhece a mão rápido e depois foca em eliminar cartas > 3.
    - Reação: intercepta praticamente todas as cartas conhecidas e rouba com alta precisão.
    - Habilidades: usa J para conhecer sua mão e depois as dos adversários;
      usa Q para pegar cartas <= 3 ou bagunçar a mão dos adversários.
    - Fim de jogo: pede o fim se tiver todas as cartas <= 3 e a menor quantidade
      de cartas da mesa (ou soma total <= 4).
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

    def choose_decide(self, game: Game) -> int | None:
        drawn = self.memory.last_drawn
        own = self.memory.known_own(game)
        unknown = self.memory.unknown_own_slots(game)

        # 1º: elimina carta alta conhecida (> 3) se comprou algo menor.
        if own:
            worst_slot = max(own, key=lambda s: own[s].points)
            if own[worst_slot].points > 3 and drawn.points < own[worst_slot].points:
                return worst_slot

        # 2º: conhece cartas próprias desconhecidas quando a compra é boa (<= 6).
        if unknown and drawn.points <= 6:
            return self.rng.choice(unknown)

        # 3º: mesmo com tudo <= 3, melhora se comprou algo ainda menor (ex.: K preto = 0 ou Ás = 1).
        if own:
            worst_slot = max(own, key=lambda s: own[s].points)
            if drawn.points < own[worst_slot].points:
                return worst_slot
        return None

    def choose_reaction(self, game: Game) -> ReactionChoice:
        top = game.top_card
        # Intercepta praticamente todas as cartas próprias conhecidas.
        mine = [s for s, c in self.memory.known_own(game).items() if c.matches(top)]
        if mine and self.rng.random() < 0.96:
            return ("intercept", mine)

        if game.players[self.id].is_out:
            return None

        # Roubo de alta precisão nas cartas conhecidas dos oponentes.
        matches = [(pid, s) for pid, s, c in self._opp_known(game) if c.matches(top)]
        if matches and self.rng.random() < 0.90:
            # Prefere roubar de quem tem menos cartas para atrasá-lo.
            pid, slot = min(matches, key=lambda item: game.players[item[0]].card_count)
            return ("steal", pid, slot)

        # Taxa de erro baixíssima (~2%).
        opp_unknown = self._opp_unknown(game)
        if opp_unknown and self.rng.random() < 0.02:
            pid, slot = self.rng.choice(opp_unknown)
            return ("steal", pid, slot)
        return None

    def choose_give(self, game: Game) -> int:
        own = self.memory.known_own(game)
        if own:
            worst_slot = max(own, key=lambda s: own[s].points)
            if own[worst_slot].points > 3:
                return worst_slot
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

        # Q: 1º troca carta sua > 3 por carta menor conhecida de um oponente.
        own = self.memory.known_own(game)
        opp_known = self._opp_known(game)
        if own and opp_known:
            worst_slot = max(own, key=lambda s: own[s].points)
            best_pid, best_slot, best_card = min(opp_known, key=lambda item: item[2].points)
            if own[worst_slot].points > 3 and best_card.points < own[worst_slot].points:
                return ("swap", (self.id, worst_slot), (best_pid, best_slot))

        # 2º: atrapalha os adversários trocando cartas entre eles (priorizando quem tem menos cartas).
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
