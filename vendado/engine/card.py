"""
Cartas do Vendado: naipes, valores (ranks) e pontuação.

Conceitos importantes:
    - "rank" é a FIGURA/NÚMERO da carta (A, 2, ..., 10, J, Q, K).
    - "points" é quanto a carta vale na contagem final.
    - Interceptações e Roubos comparam o RANK (desconsiderando cor e naipe).
      Por isso um K preto (0 pts) e um K vermelho (13 pts) são considerados iguais
      para Interceptar, mesmo valendo pontos diferentes.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Suit(Enum):
    """Naipes. O valor de cada membro é o símbolo usado para exibição."""

    SPADES = "♠"    # Espadas (preto)
    HEARTS = "♥"    # Copas   (vermelho)
    DIAMONDS = "♦"  # Ouros   (vermelho)
    CLUBS = "♣"     # Paus    (preto)

    @property
    def is_red(self) -> bool:
        return self in (Suit.HEARTS, Suit.DIAMONDS)

    @property
    def is_black(self) -> bool:
        return not self.is_red


class Rank(Enum):
    """Valores das cartas. O valor de cada membro é o texto exibido na carta."""

    ACE = "A"
    TWO = "2"
    THREE = "3"
    FOUR = "4"
    FIVE = "5"
    SIX = "6"
    SEVEN = "7"
    EIGHT = "8"
    NINE = "9"
    TEN = "10"
    JACK = "J"
    QUEEN = "Q"
    KING = "K"


# Ranks que ativam habilidade especial ao irem para a Pilha de Descarte.
ABILITY_RANKS = (Rank.JACK, Rank.QUEEN)


# frozen=True torna a carta IMUTÁVEL (não dá para mudar o naipe depois de criada).
# Isso evita bugs e permite usar cartas como chave de dicionário/conjunto.
@dataclass(frozen=True)
class Card:
    """
    Uma carta física.

    `id` é um identificador único. Ele é necessário porque, com 2 ou mais
    baralhos, podem existir duas cartas "7♥" idênticas - o id as diferencia.
    """

    id: int
    rank: Rank
    suit: Suit

    @property
    def points(self) -> int:
        """Pontuação da carta conforme a seção 3 das regras."""
        if self.rank is Rank.KING:
            return 0 if self.suit.is_black else 13  # K preto = 0, K vermelho = 13
        if self.rank in (Rank.JACK, Rank.QUEEN):
            return 13
        if self.rank is Rank.ACE:
            return 1
        return int(self.rank.value)  # 2 a 10 valem o próprio número

    @property
    def has_ability(self) -> bool:
        """True para J (Espiar) e Q (Trocar)."""
        return self.rank in ABILITY_RANKS

    def matches(self, other: Card) -> bool:
        """Duas cartas 'combinam' para Interceptação/Roubo se tiverem o mesmo rank."""
        return self.rank is other.rank

    def __str__(self) -> str:
        return f"{self.rank.value}{self.suit.value}"
