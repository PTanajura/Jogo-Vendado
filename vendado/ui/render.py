"""
Funções de desenho reutilizáveis: cartas, textos e botões.

As cartas são desenhadas com formas e texto (sem imagens), então o projeto
não depende de arquivos de arte por enquanto.
"""

from __future__ import annotations

import pygame

from vendado.engine import Card
from vendado.ui import theme


class Fonts:
    """Carrega as fontes uma única vez (carregar fonte a cada quadro é lento)."""

    def __init__(self) -> None:
        name = theme.FONT_NAMES
        self.title = pygame.font.SysFont(name, 72, bold=True)
        self.big = pygame.font.SysFont(name, 30, bold=True)
        self.normal = pygame.font.SysFont(name, 20)
        self.bold = pygame.font.SysFont(name, 20, bold=True)
        self.small = pygame.font.SysFont(name, 16)
        self.card_large = pygame.font.SysFont(name, 24, bold=True)
        self.card_small = pygame.font.SysFont(name, 15, bold=True)
        self.suit_large = pygame.font.SysFont(name, 40)
        self.suit_small = pygame.font.SysFont(name, 22)


def draw_text(surface, text, font, color, **pos) -> pygame.Rect:
    """
    Desenha um texto. `pos` aceita qualquer atributo de Rect, ex.:
        draw_text(tela, "Oi", fonte, cor, center=(100, 50))
        draw_text(tela, "Oi", fonte, cor, topleft=(10, 10))
    """
    image = font.render(text, True, color)
    rect = image.get_rect(**pos)
    surface.blit(image, rect)
    return rect


def draw_card_face(surface, rect: pygame.Rect, card: Card, fonts: Fonts) -> None:
    """Carta virada para cima: valor no canto e naipe grande no centro."""
    pygame.draw.rect(surface, theme.WHITE, rect, border_radius=theme.CARD_RADIUS)
    pygame.draw.rect(surface, theme.GRAY, rect, 1, border_radius=theme.CARD_RADIUS)
    color = theme.RED if card.suit.is_red else theme.BLACK
    large = rect.w >= 70
    rank_font = fonts.card_large if large else fonts.card_small
    suit_font = fonts.suit_large if large else fonts.suit_small
    draw_text(surface, card.rank.value, rank_font, color, topleft=(rect.x + 4, rect.y + 2))
    draw_text(surface, card.suit.value, suit_font, color,
              center=(rect.centerx, rect.centery + (6 if large else 7)))


def draw_card_back(surface, rect: pygame.Rect) -> None:
    """Verso da carta: azul com moldura e listras diagonais."""
    pygame.draw.rect(surface, theme.CARD_BACK, rect, border_radius=theme.CARD_RADIUS)
    inner = rect.inflate(-8, -8)
    # Listras diagonais desenhadas numa superfície separada, recortada pela moldura.
    stripes = pygame.Surface(inner.size, pygame.SRCALPHA)
    for x in range(-inner.h, inner.w, 9):
        pygame.draw.line(stripes, theme.CARD_BACK_LINE, (x, inner.h), (x + inner.h, 0), 2)
    surface.blit(stripes, inner)
    pygame.draw.rect(surface, theme.WHITE, inner, 2, border_radius=4)


def draw_empty_slot(surface, rect: pygame.Rect) -> None:
    """Posição vazia: só o contorno (a posição continua existindo)."""
    pygame.draw.rect(surface, theme.FELT_LIGHT, rect, 2, border_radius=theme.CARD_RADIUS)


def draw_outline(surface, rect: pygame.Rect, color, width: int = 3) -> None:
    pygame.draw.rect(surface, color, rect.inflate(6, 6), width,
                     border_radius=theme.CARD_RADIUS + 2)


class Button:
    def __init__(self, button_id: str, label: str, rect: pygame.Rect) -> None:
        self.id = button_id
        self.label = label
        self.rect = rect

    def draw(self, surface, fonts: Fonts, mouse_pos) -> None:
        hovered = self.rect.collidepoint(mouse_pos)
        color = theme.BUTTON_HOVER if hovered else theme.BUTTON
        pygame.draw.rect(surface, color, self.rect, border_radius=10)
        draw_text(surface, self.label, fonts.bold, theme.BUTTON_TEXT, center=self.rect.center)

    def hit(self, pos) -> bool:
        return self.rect.collidepoint(pos)
