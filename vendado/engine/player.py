"""
Jogador e sua MÃO.

Como a mão funciona no código:
    A mão é uma lista de cartas (Card).
    - Quando uma carta sai por Interceptação, as seguintes deslizam para a esquerda
      (sem deixar "buracos" vazios), mantendo a ordem original.
    - No Roubo, a carta entregue pelo ladrão entra na posição da carta roubada.
    - Cartas de penalidade entram numa nova posição no final da mão.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from vendado.engine.card import Card
from vendado.engine.errors import RuleError


@dataclass
class Player:
    id: int                 # posição do jogador na mesa (0, 1, 2, ...)
    name: str
    hand: list[Card | None] = field(default_factory=list)
    auto_compact: bool = True  # True: junta cartas ao remover; False: mantém "buracos" (None)

    # ---------------------------------------------------------------- consultas
    @property
    def cards(self) -> list[Card]:
        """Somente as cartas existentes (ignora posições vazias quando houver)."""
        return [c for c in self.hand if c is not None]

    @property
    def filled_slots(self) -> list[int]:
        """Índices das posições que têm carta."""
        return [i for i, c in enumerate(self.hand) if c is not None]

    @property
    def card_count(self) -> int:
        return len(self.cards)

    @property
    def is_out(self) -> bool:
        """Jogador sem cartas: esvaziou a mão e saiu da rodada."""
        return self.card_count == 0

    @property
    def score(self) -> int:
        """Soma dos pontos das cartas na mão."""
        return sum(c.points for c in self.cards)

    def card_at(self, slot: int) -> Card:
        """Retorna a carta de uma posição, validando se ela existe."""
        if not 0 <= slot < len(self.hand):
            raise RuleError(f"{self.name} não tem a posição {slot}.")
        card = self.hand[slot]
        if card is None:
            raise RuleError(f"A posição {slot} de {self.name} está vazia.")
        return card

    # ------------------------------------------------------------- alterações
    def remove(self, slot: int) -> Card:
        """Tira a carta da posição. Se auto_compact, junta as demais; senão, deixa None."""
        card = self.card_at(slot)
        if self.auto_compact:
            return self.hand.pop(slot)
        self.hand[slot] = None
        return card

    def replace(self, slot: int, new_card: Card) -> Card:
        """Troca a carta da posição por outra e devolve a antiga."""
        old = self.card_at(slot)
        self.hand[slot] = new_card
        return old

    def place(self, slot: int, card: Card) -> None:
        """Coloca uma carta na posição informada (usado no Roubo)."""
        if self.auto_compact:
            pos = max(0, min(slot, len(self.hand)))
            self.hand.insert(pos, card)
            return
        if not 0 <= slot < len(self.hand) or self.hand[slot] is not None:
            raise RuleError(f"A posição {slot} de {self.name} não está livre.")
        self.hand[slot] = card

    def add(self, card: Card) -> int:
        """Adiciona carta numa nova posição no fim da mão. Retorna o índice."""
        self.hand.append(card)
        return len(self.hand) - 1
