"""
Aplicativo Pygame: abre a janela 1280x720 (16:9) e roda o laço principal (game loop).

Por que `async`? Para rodar no navegador com pygbag (GitHub Pages), o laço
precisa ceder a vez ao navegador a cada quadro com `await asyncio.sleep(0)`.
No computador isso funciona normalmente.
"""

from __future__ import annotations

import asyncio

import pygame

from vendado.settings import UserSettings, load_settings, save_settings
from vendado.ui import theme
from vendado.ui.render import Fonts


class App:
    def __init__(self, settings: UserSettings | None = None) -> None:
        pygame.init()
        pygame.display.set_caption(theme.TITLE)
        self.settings = settings or load_settings()
        self.screen = pygame.display.set_mode((theme.WIDTH, theme.HEIGHT))
        self.clock = pygame.time.Clock()
        self.fonts = Fonts()
        self.running = True
        self.next_first_player = 0     # alterna quem inicia cada partida

        from vendado.ui.menu_scene import MenuScene
        self.scene = MenuScene(self)   # cena atual (menu ou mesa)

    def mouse_pos(self) -> tuple[int, int]:
        return pygame.mouse.get_pos()

    def current_file_label(self) -> str:
        """Retorna o arquivo e a classe da cena em execução no momento."""
        cls = type(self.scene)
        path = cls.__module__.replace(".", "/") + ".py"
        return f"DEV: {path} ({cls.__name__})"

    def _draw_dev_badge(self) -> None:
        if not self.settings.dev_mode:
            return
        from vendado.ui.render import draw_text
        y = 54 if hasattr(self.scene, "dev_reveal_btn") else 12
        label = self.current_file_label()
        img = self.fonts.small.render(label, True, theme.CYAN)
        rect = img.get_rect(topright=(theme.WIDTH - 16, y))
        pill = rect.inflate(14, 8)
        pygame.draw.rect(self.screen, theme.PANEL, pill, border_radius=6)
        pygame.draw.rect(self.screen, theme.CYAN, pill, 1, border_radius=6)
        draw_text(self.screen, label, self.fonts.small, theme.CYAN, topleft=rect.topleft)

    def draw(self) -> None:
        self.scene.draw(self.screen)
        self._draw_dev_badge()

    async def run(self) -> None:
        while self.running:
            dt = self.clock.tick(theme.FPS) / 1000  # segundos desde o último quadro
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_F3:
                    self.settings.dev_mode = not self.settings.dev_mode
                    save_settings(self.settings)
                else:
                    self.scene.handle(event)
            self.scene.update(dt)
            self.draw()
            pygame.display.flip()
            await asyncio.sleep(0)
        pygame.quit()
