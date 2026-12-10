"""
Ferramentas compartilhadas pelos testes (o pytest carrega este arquivo sozinho).
"""

import itertools

import pytest

from vendado.engine import Card, Game, Rank, Suit

# Gera ids únicos para cartas criadas manualmente nos testes.
_ids = itertools.count(10_000)


def card(text: str) -> Card:
    """
    Cria uma carta a partir de um texto curto, ex.: "7H", "KS", "10D", "AC".
    Naipes: S=Espadas, H=Copas, D=Ouros, C=Paus.
    """
    suits = {"S": Suit.SPADES, "H": Suit.HEARTS, "D": Suit.DIAMONDS, "C": Suit.CLUBS}
    rank_text, suit_text = text[:-1], text[-1]
    rank = next(r for r in Rank if r.value == rank_text)
    return Card(next(_ids), rank, suits[suit_text])


def hand(*texts: str) -> list[Card]:
    return [card(t) for t in texts]


def started_game(num_players: int = 3, seed: int = 1) -> Game:
    """Cria um jogo e já faz a espiada inicial de todos (posição 0)."""
    game = Game([f"J{i}" for i in range(num_players)], seed=seed)
    for p in game.players:
        game.initial_peek(p.id, 0)
    return game


@pytest.fixture
def game3() -> Game:
    return started_game(3)
