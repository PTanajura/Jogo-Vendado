"""
Contrato (interface) que todo bot deve seguir.

O controlador do jogo pergunta ao bot "o que você faz agora?" e o bot responde.
Cada nível de dificuldade (fácil, médio, difícil) será uma subclasse de Bot
que implementa essas perguntas de um jeito diferente.
"""

from __future__ import annotations

import random
from abc import ABC, abstractmethod

from vendado.bots.memory import BotMemory
from vendado.engine.game import Game

Position = tuple[int, int]

# Formatos das respostas:
#   choose_reaction -> None | ("intercept", [posições]) | ("steal", id_alvo, posição)
#   choose_ability  -> ("peek", id_alvo, posição) | ("swap", (id, pos), (id, pos)) | ("skip",)
ReactionChoice = tuple | None
AbilityChoice = tuple


class Bot(ABC):
    def __init__(self, player_id: int, rng: random.Random | None = None) -> None:
        self.id = player_id
        self.rng = rng or random.Random()
        self.memory = BotMemory(player_id)

    def observe(self, game: Game) -> None:
        """Atualiza a memória com os eventos novos. Chamar antes de decidir."""
        self.memory.observe(game)

    @abstractmethod
    def choose_initial_peek(self, game: Game) -> int:
        """Qual posição da própria mão espiar no começo."""

    @abstractmethod
    def choose_decide(self, game: Game) -> int | None:
        """Com a carta comprada: None = descarte direto, int = trocar com essa posição."""

    @abstractmethod
    def choose_reaction(self, game: Game) -> ReactionChoice:
        """Durante a janela de reação: interceptar, roubar ou não fazer nada."""

    @abstractmethod
    def choose_give(self, game: Game) -> int:
        """Após um Roubo certo: qual posição própria entregar ao alvo."""

    @abstractmethod
    def choose_ability(self, game: Game) -> AbilityChoice:
        """Como usar o J ou a Q que está na vez de resolver."""

    @abstractmethod
    def wants_to_end(self, game: Game) -> bool:
        """No fim do turno: pedir o encerramento da partida?"""
