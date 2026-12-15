"""
Aplicativo Pygame: abre a janela e roda o laço principal (game loop).

O game loop repete ~60 vezes por segundo:
    1. lê eventos (mouse, teclado, fechar janela);
    2. atualiza a cena atual (lógica e tempo);
    3. desenha a cena e mostra na tela.

Tela cheia segura:
    Tudo é sempre desenhado numa superfície lógica 1280x720 (16:9).
    Em tela cheia, abrimos a resolução nativa do monitor sem SDL renderer
    (evita o crash `failed to create renderer`) e escalamos o quadro mantendo
    a proporção, convertendo também os cliques do mouse.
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
        self._scale_rect = pygame.Rect(0, 0, theme.WIDTH, theme.HEIGHT)
        self._display = self._create_display()
        self.screen = self._make_canvas()
        self.clock = pygame.time.Clock()
        self.fonts = Fonts()
        self.running = True
        self.next_first_player = 0     # alterna quem inicia cada partida

        from vendado.ui.menu_scene import MenuScene
        self.scene = MenuScene(self)   # cena atual (menu ou mesa)

    def _create_display(self) -> pygame.Surface:
        if self.settings.fullscreen:
            try:
                disp = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                self._update_scale_rect(disp.get_size())
                return disp
            except pygame.error:
                self.settings.fullscreen = False
        self._scale_rect = pygame.Rect(0, 0, theme.WIDTH, theme.HEIGHT)
        return pygame.display.set_mode((theme.WIDTH, theme.HEIGHT))

    def _make_canvas(self) -> pygame.Surface:
        if self.settings.fullscreen:
            return pygame.Surface((theme.WIDTH, theme.HEIGHT))
        return self._display

    def _update_scale_rect(self, disp_size: tuple[int, int]) -> None:
        dw, dh = disp_size
        scale = min(dw / theme.WIDTH, dh / theme.HEIGHT)
        w, h = int(theme.WIDTH * scale), int(theme.HEIGHT * scale)
        self._scale_rect = pygame.Rect((dw - w) // 2, (dh - h) // 2, w, h)

    def apply_display(self) -> None:
        """Reaplica modo janela / tela cheia quando o usuário muda nas configurações."""
        self._display = self._create_display()
        self.screen = self._make_canvas()

    def to_logical(self, pos: tuple[int, int]) -> tuple[int, int]:
        """Converte uma coordenada da janela/tela cheia para 1280x720."""
        if not self.settings.fullscreen:
            return pos
        r = self._scale_rect
        lx = int((pos[0] - r.x) * theme.WIDTH / max(r.w, 1))
        ly = int((pos[1] - r.y) * theme.HEIGHT / max(r.h, 1))
        return (lx, ly)

    def mouse_pos(self) -> tuple[int, int]:
        return self.to_logical(pygame.mouse.get_pos())

    def _present(self) -> None:
        if self.settings.fullscreen:
            self._display.fill((0, 0, 0))
            scaled = pygame.transform.smoothscale(self.screen, self._scale_rect.size)
            self._display.blit(scaled, self._scale_rect)
        pygame.display.flip()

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
                    if hasattr(event, "pos") and self.settings.fullscreen:
                        data = dict(event.dict, pos=self.to_logical(event.pos))
                        event = pygame.event.Event(event.type, data)
                    self.scene.handle(event)
            self.scene.update(dt)
            self.draw()
            self._present()
            await asyncio.sleep(0)
        pygame.quit()
