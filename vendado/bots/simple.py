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
        others = [p for p in game.players if p.id != self.id and not p.is_out]

        if ability.rank is Rank.JACK:
            # 1º: conhece as próprias cartas desconhecidas.
            unknown = self.memory.unknown_own_slots(game)
            if unknown:
                return ("peek", self.id, self.rng.choice(unknown))
            # 2º: já conhece toda a própria mão -> espia cartas desconhecidas dos oponentes.
            opp_unknown = [
                (p.id, s) for p in others
                for s in p.filled_slots if s not in self.memory.known_of(game, p.id)
            ]
            if opp_unknown:
                pid, slot = self.rng.choice(opp_unknown)
                return ("peek", pid, slot)
            if others:
                target = self.rng.choice(others)
                return ("peek", target.id, self.rng.choice(target.filled_slots))
            return ("skip",)

        # Dama (Q):
        # 1º: se encontrar qualquer carta menor na mão de um oponente, troca pela sua pior.
        own = self.memory.known_own(game)
        if own and others:
            worst_slot = max(own, key=lambda s: own[s].points)
            opp_known = [
                (p.id, s, c) for p in others
                for s, c in self.memory.known_of(game, p.id).items()
            ]
            if opp_known:
                best_pid, best_slot, best_card = min(opp_known, key=lambda item: item[2].points)
                if best_card.points < own[worst_slot].points:
                    return ("swap", (self.id, worst_slot), (best_pid, best_slot))

            # 2º: se tiver carta alta (>= 8 pts), arrisca trocar por uma desconhecida de oponente.
            if own[worst_slot].points >= 8:
                opp_unknown = [
                    (p.id, s) for p in others
                    for s in p.filled_slots if s not in self.memory.known_of(game, p.id)
                ]
                if opp_unknown:
                    pid, slot = self.rng.choice(opp_unknown)
                    return ("swap", (self.id, worst_slot), (pid, slot))

        # 3º: mão já boa -> troca cartas de oponentes para atrapalhar a memória deles.
        opp_positions = [(p.id, s) for p in others for s in p.filled_slots]
        if len(opp_positions) >= 2:
            a, b = self.rng.sample(opp_positions, 2)
            return ("swap", a, b)
        return ("skip",)

    def wants_to_end(self, game: Game) -> bool:
        me = game.players[self.id]
        knows_all = not self.memory.unknown_own_slots(game)
        return knows_all and me.score <= 6
