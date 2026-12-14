"""
Tela inicial (Menu): Jogar, Regras, Configurações e Sair.
A escolha de bots e cartas acontece na tela seguinte, após clicar em Jogar.
"""

from __future__ import annotations

import pygame

from vendado import config
from vendado.ui import theme
from vendado.ui.render import Button, draw_text


class MenuScene:
    def __init__(self, app, num_bots: int = 3, hand_size: int = config.DEFAULT_HAND_SIZE):
        self.app = app
        self.num_bots = num_bots
        self.hand_size = hand_size
        cx = theme.WIDTH // 2
        self.buttons = [
            Button("play", "Jogar", pygame.Rect(cx - 125, 310, 250, 52)),
            Button("rules", "Regras", pygame.Rect(cx - 125, 380, 250, 48)),
            Button("settings", "Configurações", pygame.Rect(cx - 125, 444, 250, 48)),
            Button("quit", "Sair", pygame.Rect(cx - 125, 508, 250, 46)),
        ]

    def handle(self, event) -> None:
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
            self._open_setup()
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for b in self.buttons:
                if b.hit(event.pos):
                    self._press(b.id)

    def _press(self, button_id: str) -> None:
        if button_id == "play":
            self._open_setup()
        elif button_id == "rules":
            from vendado.ui.rules_scene import RulesScene
            self.app.scene = RulesScene(self.app, self)
        elif button_id == "settings":
            from vendado.ui.settings_scene import SettingsScene
            self.app.scene = SettingsScene(self.app, self)
        elif button_id == "quit":
            self.app.running = False

    def _open_setup(self) -> None:
        from vendado.ui.setup_scene import SetupScene
        self.app.scene = SetupScene(self.app, self, self.num_bots, self.hand_size)

    def update(self, dt: float) -> None:
        pass

    def draw(self, screen) -> None:
        f = self.app.fonts
        screen.fill(theme.FELT_DARK)
        cx = theme.WIDTH // 2
        draw_text(screen, "VENDADO", f.title, theme.GOLD, center=(cx, 160))
        draw_text(screen, "memória, blefe e reflexo", f.normal, theme.WHITE, center=(cx, 222))

        if self.app.settings.dev_mode:
            draw_text(screen, "[MODO DEV ATIVO - F3]", f.small, theme.CYAN,
                      topright=(theme.WIDTH - 16, 12))

        mouse = self.app.mouse_pos()
        for b in self.buttons:
            b.draw(screen, f, mouse)
