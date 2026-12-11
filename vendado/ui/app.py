"""
Aplicativo Pygame: abre a janela e roda o laço principal (game loop).

O game loop repete ~60 vezes por segundo:
    1. lê eventos (mouse, teclado, fechar janela);
    2. atualiza a cena atual (lógica e tempo);
    3. desenha a cena e mostra na tela.

Por que `async`? Para hospedar no navegador no futuro (com pygbag), o laço
precisa "ceder a vez" ao navegador a cada quadro com `await asyncio.sleep(0)`.
No computador isso não muda nada.
"""

from __future__ import annotations

import asyncio

import pygame

from vendado.ui import theme
from vendado.ui.render import Fonts


class App:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption(theme.TITLE)
        self.screen = pygame.display.set_mode((theme.WIDTH, theme.HEIGHT))
        self.clock = pygame.time.Clock()
        self.fonts = Fonts()
        self.running = True

        from vendado.ui.menu_scene import MenuScene
        self.scene = MenuScene(self)   # cena atual (menu ou mesa)

    async def run(self) -> None:
        while self.running:
            dt = self.clock.tick(theme.FPS) / 1000  # segundos desde o último quadro
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                else:
                    self.scene.handle(event)
            self.scene.update(dt)
            self.scene.draw(self.screen)
            pygame.display.flip()
            await asyncio.sleep(0)
        pygame.quit()
