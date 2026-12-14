"""
Tela de preparação da partida: aberta ao clicar em "Jogar" no Menu.
Aqui o jogador escolhe a quantidade de bots e de cartas na mão.
"""

from __future__ import annotations

import pygame

from vendado import config
from vendado.ui import theme
from vendado.ui.render import Button, draw_text

MAX_BOTS = 5          # até 6 jogadores na versão solo
MAX_HAND_SIZE = 8


class SetupScene:
    def __init__(self, app, return_scene, num_bots: int = 3,
                 hand_size: int = config.DEFAULT_HAND_SIZE) -> None:
        self.app = app
        self.return_scene = return_scene
        self.num_bots = num_bots
        self.hand_size = hand_size
        cx = theme.WIDTH // 2
        self.buttons = [
            Button("bots-", "-", pygame.Rect(cx + 60, 230, 44, 44)),
            Button("bots+", "+", pygame.Rect(cx + 170, 230, 44, 44)),
            Button("hand-", "-", pygame.Rect(cx + 60, 310, 44, 44)),
            Button("hand+", "+", pygame.Rect(cx + 170, 310, 44, 44)),
            Button("start", "Iniciar partida", pygame.Rect(cx - 125, 435, 250, 52)),
            Button("back", "Voltar (ESC)", pygame.Rect(cx - 125, 505, 250, 44)),
        ]

    def handle(self, event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._back()
                return
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._start()
                return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for b in self.buttons:
                if b.hit(event.pos):
                    self._press(b.id)
                    return

    def _press(self, button_id: str) -> None:
        if button_id == "bots-":
            self.num_bots = max(1, self.num_bots - 1)
        elif button_id == "bots+":
            self.num_bots = min(MAX_BOTS, self.num_bots + 1)
        elif button_id == "hand-":
            self.hand_size = max(config.MIN_HAND_SIZE, self.hand_size - 1)
        elif button_id == "hand+":
            self.hand_size = min(MAX_HAND_SIZE, self.hand_size + 1)
        elif button_id == "start":
            self._start()
        elif button_id == "back":
            self._back()

    def _back(self) -> None:
        self.return_scene.num_bots = self.num_bots
        self.return_scene.hand_size = self.hand_size
        self.app.scene = self.return_scene

    def _start(self) -> None:
        from vendado.ui.table_scene import TableScene
        self.app.scene = TableScene(self.app, self.num_bots, self.hand_size)

    def update(self, dt: float) -> None:
        pass

    def draw(self, screen) -> None:
        f = self.app.fonts
        screen.fill(theme.FELT_DARK)
        cx = theme.WIDTH // 2
        draw_text(screen, "CONFIGURAR PARTIDA", f.big, theme.GOLD, center=(cx, 110))
        draw_text(screen, "Escolha o tamanho da mesa", f.normal, theme.WHITE, center=(cx, 155))

        draw_text(screen, "Oponentes (bots):", f.bold, theme.WHITE, midright=(cx + 40, 252))
        draw_text(screen, str(self.num_bots), f.big, theme.GOLD, center=(cx + 137, 252))
        draw_text(screen, "Cartas na mão:", f.bold, theme.WHITE, midright=(cx + 40, 332))
        draw_text(screen, str(self.hand_size), f.big, theme.GOLD, center=(cx + 137, 332))

        decks = config.recommended_decks(self.num_bots + 1, self.hand_size)
        compact = "Sim" if self.app.settings.auto_compact else "Não"
        draw_text(screen, f"Baralhos: {decks}  |  Auto-reajuste: {compact}  |  Dificuldade: Médio (em breve)",
                  f.small, theme.GRAY, center=(cx, 390))

        mouse = self.app.mouse_pos()
        for b in self.buttons:
            b.draw(screen, f, mouse)
