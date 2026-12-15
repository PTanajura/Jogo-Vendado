"""
Animações contínuas de cartas (movimentos suaves entre Monte, Mãos e Descarte).

Esta camada é 100% visual: ela lê os eventos gerados pelo motor e cria
deslizamentos curtos (~0,28 s) com suavização (ease-out), sem alterar
nenhuma regra do jogo.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

from vendado.engine import Card
from vendado.ui.render import Fonts, draw_card_back, draw_card_face

DEFAULT_DURATION = 0.28


def ease_out_cubic(t: float) -> float:
    """Começa rápido e desacelera suavemente ao chegar no destino."""
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def lerp_rect(a: pygame.Rect, b: pygame.Rect, progress: float, arc: float = 0.0) -> pygame.Rect:
    """Calcula posição e tamanho intermediários entre dois retângulos."""
    e = ease_out_cubic(progress)
    x = a.x + (b.x - a.x) * e
    y = a.y + (b.y - a.y) * e - arc * math.sin(math.pi * max(0.0, min(1.0, progress)))
    w = a.w + (b.w - a.w) * e
    h = a.h + (b.h - a.h) * e
    return pygame.Rect(int(round(x)), int(round(y)), int(round(w)), int(round(h)))


@dataclass
class CardAnimation:
    start: pygame.Rect
    end: pygame.Rect
    card: Card | None = None           # None = verso da carta; Card = frente
    duration: float = DEFAULT_DURATION
    elapsed: float = 0.0
    arc: float = 0.0                   # curvatura vertical (útil nas trocas da Dama)
    hide_slot: tuple[int, int] | None = None
    hide_drawn: bool = False
    hide_discard: bool = False

    @property
    def done(self) -> bool:
        return self.elapsed >= self.duration

    def current_rect(self) -> pygame.Rect:
        return lerp_rect(self.start, self.end, self.elapsed / max(self.duration, 0.001), self.arc)

    def draw(self, surface, fonts: Fonts) -> None:
        rect = self.current_rect()
        if self.card is not None:
            draw_card_face(surface, rect, self.card, fonts)
        else:
            draw_card_back(surface, rect)


class AnimationManager:
    """Gerencia as cartas que estão voando pela mesa neste momento."""

    def __init__(self) -> None:
        self.items: list[CardAnimation] = []

    @property
    def active(self) -> bool:
        return bool(self.items)

    def add(self, anim: CardAnimation) -> None:
        self.items.append(anim)

    def update(self, dt: float) -> None:
        for anim in self.items:
            anim.elapsed += dt
        self.items = [a for a in self.items if not a.done]

    def hidden_slots(self) -> set[tuple[int, int]]:
        return {a.hide_slot for a in self.items if a.hide_slot is not None}

    def hides_drawn(self) -> bool:
        return any(a.hide_drawn for a in self.items)

    def hides_discard(self) -> bool:
        return any(a.hide_discard for a in self.items)

    def draw(self, surface, fonts: Fonts) -> None:
        for anim in self.items:
            anim.draw(surface, fonts)
