"""
Tela de menu: escolhe quantidade de bots e tamanho da mão, consulta regras,
configurações ou começa a partida.
"""

from __future__ import annotations

import pygame

from vendado import config
from vendado.ui import theme
from vendado.ui.render import Button, draw_text

MAX_BOTS = 5          # até 6 jogadores na versão solo (cabe bem na tela)
MAX_HAND_SIZE = 8


class MenuScene:
    def __init__(self, app, num_bots: int = 3, hand_size: int = config.DEFAULT_HAND_SIZE):
        self.app = app
        self.num_bots = num_bots
        self.hand_size = hand_size
        cx = theme.WIDTH // 2
        # Cada opção tem um botão "-" e um "+" ao lado do valor.
        self.buttons = [
            Button("bots-", "-", pygame.Rect(cx + 60, 255, 44, 44)),
            Button("bots+", "+", pygame.Rect(cx + 170, 255, 44, 44)),
            Button("hand-", "-", pygame.Rect(cx + 60, 325, 44, 44)),
            Button("hand+", "+", pygame.Rect(cx + 170, 325, 44, 44)),
            Button("play", "Jogar", pygame.Rect(cx - 120, 425, 240, 54)),
            Button("rules", "Regras", pygame.Rect(cx - 185, 495, 175, 44)),
            Button("settings", "Configurações", pygame.Rect(cx + 10, 495, 175, 44)),
            Button("quit", "Sair", pygame.Rect(cx - 120, 555, 240, 42)),
        ]

    def handle(self, event) -> None:
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
            self._start()
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for b in self.buttons:
                if b.hit(event.pos):
                    self._press(b.id)

    def _press(self, button_id: str) -> None:
        if button_id == "bots-":
            self.num_bots = max(1, self.num_bots - 1)
        elif button_id == "bots+":
            self.num_bots = min(MAX_BOTS, self.num_bots + 1)
        elif button_id == "hand-":
            self.hand_size = max(config.MIN_HAND_SIZE, self.hand_size - 1)
        elif button_id == "hand+":
            self.hand_size = min(MAX_HAND_SIZE, self.hand_size + 1)
        elif button_id == "play":
            self._start()
        elif button_id == "rules":
            from vendado.ui.rules_scene import RulesScene
            self.app.scene = RulesScene(self.app, self)
        elif button_id == "settings":
            from vendado.ui.settings_scene import SettingsScene
            self.app.scene = SettingsScene(self.app, self)
        elif button_id == "quit":
            self.app.running = False

    def _start(self) -> None:
        from vendado.ui.table_scene import TableScene  # import aqui evita import circular
        self.app.scene = TableScene(self.app, self.num_bots, self.hand_size)

    def update(self, dt: float) -> None:
        pass

    def draw(self, screen) -> None:
        f = self.app.fonts
        screen.fill(theme.FELT_DARK)
        cx = theme.WIDTH // 2
        draw_text(screen, "VENDADO", f.title, theme.GOLD, center=(cx, 125))
        draw_text(screen, "memória, blefe e reflexo", f.normal, theme.WHITE, center=(cx, 185))

        draw_text(screen, "Oponentes (bots):", f.bold, theme.WHITE, midright=(cx + 40, 277))
        draw_text(screen, str(self.num_bots), f.big, theme.GOLD, center=(cx + 137, 277))
        draw_text(screen, "Cartas na mão:", f.bold, theme.WHITE, midright=(cx + 40, 347))
        draw_text(screen, str(self.hand_size), f.big, theme.GOLD, center=(cx + 137, 347))

        decks = config.recommended_decks(self.num_bots + 1, self.hand_size)
        draw_text(screen, f"Baralhos: {decks}  |  Dificuldade: Médio (em breve)",
                  f.small, theme.GRAY, center=(cx, 395))

        if self.app.settings.dev_mode:
            draw_text(screen, "[MODO DEV ATIVO - F3]", f.small, theme.CYAN, topright=(theme.WIDTH - 16, 12))

        mouse = pygame.mouse.get_pos()
        for b in self.buttons:
            b.draw(screen, f, mouse)
