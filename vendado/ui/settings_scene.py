"""
Tela de Configurações: ajusta janela de reação, velocidade dos bots,
tela cheia e o modo desenvolvedor temporário.
"""

from __future__ import annotations

import pygame

from vendado.settings import BOT_SPEED_LABELS, save_settings
from vendado.ui import theme
from vendado.ui.render import Button, draw_text


class SettingsScene:
    def __init__(self, app, return_scene) -> None:
        self.app = app
        self.return_scene = return_scene
        cx = theme.WIDTH // 2
        self.buttons = [
            Button("reaction", "Alterar", pygame.Rect(cx + 150, 200, 140, 42)),
            Button("speed", "Alterar", pygame.Rect(cx + 150, 270, 140, 42)),
            Button("fullscreen", "Alternar", pygame.Rect(cx + 150, 340, 140, 42)),
            Button("dev", "Alternar", pygame.Rect(cx + 150, 410, 140, 42)),
            Button("back", "Salvar e voltar", pygame.Rect(cx - 120, 530, 240, 50)),
        ]

    def handle(self, event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._close()
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for b in self.buttons:
                if b.hit(event.pos):
                    self._press(b.id)
                    return

    def _press(self, button_id: str) -> None:
        s = self.app.settings
        if button_id == "reaction":
            s.cycle_reaction()
        elif button_id == "speed":
            s.cycle_bot_speed()
        elif button_id == "fullscreen":
            s.fullscreen = not s.fullscreen
            self.app.apply_display()
        elif button_id == "dev":
            s.dev_mode = not s.dev_mode
        elif button_id == "back":
            self._close()

    def _close(self) -> None:
        save_settings(self.app.settings)
        self.app.scene = self.return_scene

    def update(self, dt: float) -> None:
        pass

    def draw(self, screen) -> None:
        f, s = self.app.fonts, self.app.settings
        screen.fill(theme.FELT_DARK)
        cx = theme.WIDTH // 2
        draw_text(screen, "CONFIGURAÇÕES", f.big, theme.GOLD, center=(cx, 95))

        rows = [
            ("Janela de reação:", f"{s.reaction_seconds:.0f} s", 221),
            ("Velocidade dos bots:", BOT_SPEED_LABELS.get(s.bot_speed, s.bot_speed), 291),
            ("Tela cheia (16:9):", "Sim" if s.fullscreen else "Não", 361),
            ("Modo Desenvolvedor (F3):", "Ligado" if s.dev_mode else "Desligado", 431),
        ]
        for label, value, y in rows:
            draw_text(screen, label, f.bold, theme.WHITE, midright=(cx - 40, y))
            draw_text(screen, value, f.big, theme.GOLD, center=(cx + 55, y))

        draw_text(screen, "Dica: pressione F3 a qualquer momento para ativar/desativar o Modo Dev.",
                  f.small, theme.GRAY, center=(cx, 488))

        mouse = pygame.mouse.get_pos()
        for b in self.buttons:
            b.draw(screen, f, mouse)
