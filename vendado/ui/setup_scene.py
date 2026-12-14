"""
Tela de preparação da partida: aberta ao clicar em "Jogar" no Menu.
Aqui o jogador escolhe bots, cartas na mão, velocidade dos bots e dificuldade.
"""

from __future__ import annotations

import pygame

from vendado import config
from vendado.settings import BOT_SPEED_LABELS, DIFFICULTY_LABELS, save_settings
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
            Button("bots-", "-", pygame.Rect(cx + 60, 195, 44, 44)),
            Button("bots+", "+", pygame.Rect(cx + 170, 195, 44, 44)),
            Button("hand-", "-", pygame.Rect(cx + 60, 260, 44, 44)),
            Button("hand+", "+", pygame.Rect(cx + 170, 260, 44, 44)),
            Button("speed", "Alterar", pygame.Rect(cx + 130, 325, 130, 42)),
            Button("diff", "Alterar", pygame.Rect(cx + 130, 390, 130, 42)),
            Button("start", "Iniciar partida", pygame.Rect(cx - 125, 495, 250, 46)),
            Button("back", "Voltar (ESC)", pygame.Rect(cx - 125, 555, 250, 46)),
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
        s = self.app.settings
        if button_id == "bots-":
            self.num_bots = max(1, self.num_bots - 1)
        elif button_id == "bots+":
            self.num_bots = min(MAX_BOTS, self.num_bots + 1)
        elif button_id == "hand-":
            self.hand_size = max(config.MIN_HAND_SIZE, self.hand_size - 1)
        elif button_id == "hand+":
            self.hand_size = min(MAX_HAND_SIZE, self.hand_size + 1)
        elif button_id == "speed":
            s.cycle_bot_speed()
        elif button_id == "diff":
            s.cycle_difficulty()
        elif button_id == "start":
            self._start()
        elif button_id == "back":
            self._back()

    def _back(self) -> None:
        save_settings(self.app.settings)
        self.return_scene.num_bots = self.num_bots
        self.return_scene.hand_size = self.hand_size
        self.app.scene = self.return_scene

    def _start(self) -> None:
        save_settings(self.app.settings)
        from vendado.ui.table_scene import TableScene
        self.app.scene = TableScene(self.app, self.num_bots, self.hand_size)

    def update(self, dt: float) -> None:
        pass

    def draw(self, screen) -> None:
        f, s = self.app.fonts, self.app.settings
        screen.fill(theme.FELT_DARK)
        cx = theme.WIDTH // 2
        draw_text(screen, "CONFIGURAR PARTIDA", f.big, theme.GOLD, center=(cx, 90))
        draw_text(screen, "Escolha o tamanho da mesa e os bots", f.normal, theme.WHITE, center=(cx, 135))

        draw_text(screen, "Oponentes (bots):", f.bold, theme.WHITE, midright=(cx + 40, 217))
        draw_text(screen, str(self.num_bots), f.big, theme.GOLD, center=(cx + 137, 217))
        draw_text(screen, "Cartas na mão:", f.bold, theme.WHITE, midright=(cx + 40, 282))
        draw_text(screen, str(self.hand_size), f.big, theme.GOLD, center=(cx + 137, 282))

        speed_txt = BOT_SPEED_LABELS.get(s.bot_speed, s.bot_speed)
        diff_txt = DIFFICULTY_LABELS.get(s.difficulty, s.difficulty)
        draw_text(screen, "Velocidade dos bots:", f.bold, theme.WHITE, midright=(cx - 35, 346))
        draw_text(screen, speed_txt, f.big, theme.GOLD, center=(cx + 45, 346))
        draw_text(screen, "Dificuldade:", f.bold, theme.WHITE, midright=(cx - 35, 411))
        draw_text(screen, diff_txt, f.big, theme.GOLD, center=(cx + 45, 411))

        decks = config.recommended_decks(self.num_bots + 1, self.hand_size)
        compact = "Sim" if s.auto_compact else "Não"
        draw_text(screen, f"Baralhos: {decks}  |  Auto-reajuste: {compact}",
                  f.small, theme.GRAY, center=(cx, 460))

        mouse = self.app.mouse_pos()
        for b in self.buttons:
            b.draw(screen, f, mouse)
