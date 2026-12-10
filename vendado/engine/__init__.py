"""
Motor de regras do Vendado (sem interface gráfica).

Aqui reexportamos as classes principais para que o resto do código possa
escrever simplesmente:  from vendado.engine import Game, Phase
"""

from vendado.engine.card import Card, Rank, Suit
from vendado.engine.errors import RuleError
from vendado.engine.events import Event, EventType
from vendado.engine.game import Game, PendingAbility, Phase
from vendado.engine.player import Player
from vendado.engine.scoring import MatchResult, decide_result, hand_key

__all__ = [
    "Card", "Rank", "Suit", "RuleError", "Event", "EventType", "Game",
    "PendingAbility", "Phase", "Player", "MatchResult", "decide_result", "hand_key",
]
