"""
Bot PROVISÓRIO, usado só para a interface ter oponentes enquanto o bot
nível médio não fica pronto. Ele tem memória perfeita e decisões simples.
Será substituído pelo MediumBot na próxima feature.
"""

from __future__ import annotations

from vendado.bots.base import AbilityChoice, Bot, ReactionChoice
from vendado.engine.card import Rank
from vendado.engine.game import Game


class SimpleBot(Bot):
    def choose_initial_peek(self, game: Game) -> int:
        return self.rng.choice(game.players[self.id].filled_slots)

    def choose_decide(self, game: Game) -> int | None:
        drawn = self.memory.last_drawn
        own = self.memory.known_own(game)
        unknown = self.memory.unknown_own_slots(game)

        if own:
            worst_slot = max(own, key=lambda s: own[s].points)
            if drawn.points < own[worst_slot].points:
                return worst_slot              # troca pela pior carta conhecida
        if unknown and drawn.points <= 5:
            return self.rng.choice(unknown)    # carta baixa entra no lugar de uma desconhecida
        return None                            # senão, descarta direto

    def choose_reaction(self, game: Game) -> ReactionChoice:
        top = game.top_card
        # 1) Interceptar com cartas próprias conhecidas de mesmo valor.
        mine = [s for s, c in self.memory.known_own(game).items() if c.matches(top)]
        if mine:
            return ("intercept", mine)
        # 2) Roubar uma carta conhecida de um oponente (às vezes).
        if game.players[self.id].is_out:
            return None
        for p in game.players:
            if p.id == self.id or p.is_out:
                continue
            for slot, card in self.memory.known_of(game, p.id).items():
                if card.matches(top) and self.rng.random() < 0.7:
                    return ("steal", p.id, slot)
        return None

    def choose_give(self, game: Game) -> int:
        own = self.memory.known_own(game)
        if own:
            worst_slot = max(own, key=lambda s: own[s].points)
            if own[worst_slot].points >= 7:
                return worst_slot              # entrega a carta alta que conhece
        unknown = self.memory.unknown_own_slots(game)
        return self.rng.choice(unknown or game.players[self.id].filled_slots)

    def choose_ability(self, game: Game) -> AbilityChoice:
        ability = game.current_ability
        if ability.rank is Rank.JACK:
            unknown = self.memory.unknown_own_slots(game)
            if unknown:
                return ("peek", self.id, self.rng.choice(unknown))
            others = [p for p in game.players if p.id != self.id and not p.is_out]
            if others:
                target = self.rng.choice(others)
                return ("peek", target.id, self.rng.choice(target.filled_slots))
            return ("skip",)

        # Dama: troca sua pior carta conhecida por uma carta baixa conhecida de oponente.
        own = self.memory.known_own(game)
        if own:
            worst_slot = max(own, key=lambda s: own[s].points)
            for p in game.players:
                if p.id == self.id or p.is_out:
                    continue
                for slot, card in self.memory.known_of(game, p.id).items():
                    if card.points + 5 <= own[worst_slot].points:
                        return ("swap", (self.id, worst_slot), (p.id, slot))
        return ("skip",)

    def wants_to_end(self, game: Game) -> bool:
        me = game.players[self.id]
        knows_all = not self.memory.unknown_own_slots(game)
        return knows_all and me.score <= 6
