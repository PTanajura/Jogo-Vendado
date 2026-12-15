"""
Bot FÁCIL: deixa o jogador dominar a partida.

Características:
    - Memória curta: lembra apenas das últimas 3 cartas vistas.
    - Turno: troca sem critério (aleatoriamente).
    - Reação: só intercepta cartas recentes (e às vezes perde o tempo);
      quando tenta roubar, costuma chutar no escuro (provavelmente erra).
    - Habilidades J e Q: usa de forma aleatória.
    - Fim de jogo: praticamente nunca pede o fim.
"""

from __future__ import annotations

import random

from vendado.bots.base import AbilityChoice, Bot, ReactionChoice
from vendado.bots.memory import BotMemory
from vendado.engine.card import Rank
from vendado.engine.game import Game


class EasyBot(Bot):
    def __init__(self, player_id: int, rng: random.Random | None = None) -> None:
        r = rng or random.Random()
        super().__init__(player_id, r, BotMemory(player_id, max_items=3, rng=r))

    def choose_initial_peek(self, game: Game) -> int:
        return self.rng.choice(game.players[self.id].filled_slots)

    def choose_decide(self, game: Game) -> int | None:
        # Sem critério estratégico: ~50% de chance de trocar por uma posição aleatória.
        if self.rng.random() < 0.5:
            return self.rng.choice(game.players[self.id].filled_slots)
        return None

    def choose_reaction(self, game: Game) -> ReactionChoice:
        top = game.top_card
        # Só intercepta cartas que ainda estão na memória curta (e às vezes não percebe).
        mine = [s for s, c in self.memory.known_own(game).items() if c.matches(top)]
        if mine and self.rng.random() < 0.65:
            return ("intercept", [self.rng.choice(mine)])

        # Raramente arrisca um roubo chutando uma posição aleatória de um oponente.
        if not game.players[self.id].is_out and self.rng.random() < 0.12:
            opponents = self._opponents(game)
            if opponents:
                target = self.rng.choice(opponents)
                return ("steal", target.id, self.rng.choice(target.filled_slots))
        return None

    def choose_give(self, game: Game) -> int:
        return self.rng.choice(game.players[self.id].filled_slots)

    def choose_ability(self, game: Game) -> AbilityChoice:
        ability = game.current_ability
        alive = [p for p in game.players if not p.is_out]
        if ability.rank is Rank.JACK:
            target = self.rng.choice(alive)
            return ("peek", target.id, self.rng.choice(target.filled_slots))

        # Q aleatório entre duas posições quaisquer em jogo.
        positions = [(p.id, s) for p in alive for s in p.filled_slots]
        if len(positions) >= 2:
            a, b = self.rng.sample(positions, 2)
            return ("swap", a, b)
        return ("skip",)

    def wants_to_end(self, game: Game) -> bool:
        # Praticamente nunca pede o fim (só um caso raríssimo).
        me = game.players[self.id]
        return me.card_count == 1 and me.score <= 2 and self.rng.random() < 0.2
