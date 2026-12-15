"""
Bots (jogadores controlados pelo computador).

    base.py    -> contrato que todo bot segue (as "perguntas" do controlador)
    memory.py  -> memória do bot (lê só eventos visíveis; configurável por nível)
    easy.py    -> EasyBot (memória curta, joga sem critério)
    medium.py  -> MediumBot (foca nas próprias cartas, organiza com Q, fecha com <= 5)
    hard.py    -> HardBot (atrapalha oponentes, fecha com <= 3 e menos cartas ou soma <= 4)

Regra de ouro: um bot só pode usar informações que ele VERIA numa mesa real.
"""

from __future__ import annotations

import random

from vendado.bots.base import Bot
from vendado.bots.easy import EasyBot
from vendado.bots.hard import HardBot
from vendado.bots.medium import MediumBot
from vendado.bots.memory import BotMemory
from vendado.bots.simple import SimpleBot

BOT_CLASSES: dict[str, type[Bot]] = {
    "facil": EasyBot,
    "medio": MediumBot,
    "dificil": HardBot,
}


def create_bot(difficulty: str, player_id: int, rng: random.Random | None = None) -> Bot:
    """Cria o bot correspondente ao nível escolhido ('facil', 'medio' ou 'dificil')."""
    cls = BOT_CLASSES.get(difficulty, MediumBot)
    return cls(player_id, rng)


__all__ = ["Bot", "BotMemory", "EasyBot", "MediumBot", "HardBot", "SimpleBot", "create_bot"]
