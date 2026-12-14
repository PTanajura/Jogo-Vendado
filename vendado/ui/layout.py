"""
Layout da mesa: ONDE cada coisa fica na tela.

Só faz contas (geometria); não desenha nada. Separar o "onde" do "como desenhar"
facilita testar e ajustar posições.

Disposição:
    - Você fica embaixo, no centro.
    - Os oponentes ficam num arco (elipse) da esquerda para a direita, passando pelo topo.
    - Monte e descarte ficam no centro da mesa.
"""

from __future__ import annotations

import math

import pygame

from vendado.ui import theme


class TableLayout:
    def __init__(self, width: int, height: int, num_players: int, human_id: int = 0) -> None:
        self.w, self.h = width, height
        self.n = num_players
        self.human_id = human_id
        self.center = (width // 2, height // 2 - 75)   # centro da mesa (deixa folga embaixo)

    # ---------------------------------------------------------------- assentos
    def relative(self, pid: int) -> int:
        """Posição do jogador em relação a você (0 = você, 1 = próximo...)."""
        return (pid - self.human_id) % self.n

    def card_size(self, pid: int) -> tuple[int, int]:
        if self.relative(pid) == 0:
            return theme.HUMAN_CARD
        # Mesa cheia: cartas dos oponentes encolhem para não se sobreporem.
        return theme.OPPONENT_CARD_SMALL if self.n >= 5 else theme.OPPONENT_CARD

    def seat_center(self, pid: int) -> tuple[int, int]:
        """Centro da área da mão do jogador."""
        rel = self.relative(pid)
        if rel == 0:
            return (self.w // 2, self.h - 108)
        # Oponentes distribuídos no arco superior: ângulo de 180° (esquerda) até 0° (direita).
        opponents = self.n - 1
        angle = math.pi - rel / (opponents + 1) * math.pi
        cx, cy = self.center
        rx, ry = self.w / 2 - 135, self.h / 2 - 115
        return (int(cx + rx * math.cos(angle)), int(cy - ry * math.sin(angle)))

    def card_gap(self, pid: int) -> int:
        if self.relative(pid) != 0 and self.n >= 5:
            return theme.CARD_GAP_SMALL
        return theme.CARD_GAP

    # ---------------------------------------------------------------- cartas
    @staticmethod
    def grid_shape(hand_len: int) -> tuple[int, int]:
        """(colunas, linhas) da grade. Até 4 por linha; mãos maiores ganham 2 linhas."""
        cols = max(4, math.ceil(hand_len / 2))
        rows = max(1, math.ceil(hand_len / cols))
        return cols, rows

    def slot_rects(self, pid: int, hand_len: int) -> list[pygame.Rect]:
        """Retângulo de cada posição da mão (inclusive as vazias)."""
        cw, ch = self.card_size(pid)
        gap = self.card_gap(pid)
        cols, rows = self.grid_shape(hand_len)
        grid_w = cols * cw + (cols - 1) * gap
        grid_h = rows * ch + (rows - 1) * gap
        cx, cy = self.seat_center(pid)
        left = cx - grid_w // 2
        top = cy - grid_h // 2
        left = max(16, min(left, self.w - grid_w - 16))  # nunca sai da tela lateralmente
        top = max(38, min(top, self.h - grid_h - 36))  # nunca sai da tela e deixa espaço pro nome
        return [
            pygame.Rect(left + (i % cols) * (cw + gap), top + (i // cols) * (ch + gap), cw, ch)
            for i in range(hand_len)
        ]

    def hand_bounds(self, pid: int, hand_len: int) -> pygame.Rect:
        rects = self.slot_rects(pid, max(hand_len, 1))
        return rects[0].unionall(rects[1:]) if len(rects) > 1 else rects[0].copy()

    # ---------------------------------------------------------------- mesa
    def draw_pile_rect(self) -> pygame.Rect:
        cw, ch = theme.HUMAN_CARD
        r = pygame.Rect(0, 0, cw, ch)
        r.center = (self.center[0] - 60, self.center[1] + 20)
        return r

    def discard_rect(self) -> pygame.Rect:
        cw, ch = theme.HUMAN_CARD
        r = pygame.Rect(0, 0, cw, ch)
        r.center = (self.center[0] + 60, self.center[1] + 20)
        return r

    def drawn_card_rect(self) -> pygame.Rect:
        """Onde aparece a carta comprada que aguarda decisão."""
        cw, ch = theme.HUMAN_CARD
        r = pygame.Rect(0, 0, cw, ch)
        r.center = (self.center[0] + 200, self.center[1] + 20)
        return r

    def timer_rect(self) -> pygame.Rect:
        r = pygame.Rect(0, 0, 220, 10)
        r.center = (self.center[0], self.discard_rect().bottom + 16)
        return r
