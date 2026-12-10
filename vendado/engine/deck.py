"""
Criação do(s) baralho(s).
"""

from __future__ import annotations

import random

from vendado.engine.card import Card, Rank, Suit


def build_deck(num_decks: int = 1) -> list[Card]:
    """
    Cria `num_decks` baralhos de 52 cartas, já misturados num único monte.
    Cada carta recebe um id único e sequencial (0, 1, 2, ...).

    Obs.: esta função NÃO embaralha. Embaralhar é responsabilidade do jogo,
    que usa seu próprio gerador aleatório (isso permite partidas reproduzíveis
    com uma "seed", ótimo para testes).
    """
    if num_decks < 1:
        raise ValueError("É preciso pelo menos 1 baralho.")

    cards: list[Card] = []
    next_id = 0
    for _ in range(num_decks):
        for suit in Suit:
            for rank in Rank:
                cards.append(Card(next_id, rank, suit))
                next_id += 1
    return cards


def shuffled_deck(num_decks: int, rng: random.Random) -> list[Card]:
    """Atalho: cria e embaralha o(s) baralho(s) usando o gerador informado."""
    cards = build_deck(num_decks)
    rng.shuffle(cards)
    return cards
