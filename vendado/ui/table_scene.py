"""
Tela da mesa: desenha a partida e transforma cliques em ações do controlador.

Ordem de desenho (o que é desenhado depois fica POR CIMA):
    mesa -> monte/descarte -> cronômetro -> mãos -> compra -> textos -> botões -> resultado
"""

from __future__ import annotations

import pygame

from vendado.engine import Phase, Rank
from vendado.ui import theme
from vendado.ui.controller import HUMAN_ID, GameController
from vendado.ui.layout import TableLayout
from vendado.ui.messages import result_lines
from vendado.ui.render import (Button, draw_card_back, draw_card_face, draw_empty_slot,
                               draw_outline, draw_text)


class TableScene:
    def __init__(self, app, num_bots: int, hand_size: int,
                 previous_result=None, first_player: int = 0, seed: int | None = None):
        self.app = app
        self.num_bots = num_bots
        self.hand_size = hand_size
        self.first_player = first_player
        self.ctrl = GameController(num_bots, hand_size, seed=seed,
                                   previous_result=previous_result, first_player=first_player)
        self.layout = TableLayout(theme.WIDTH, theme.HEIGHT, num_bots + 1, HUMAN_ID)

    # ======================================================================
    # Entrada (mouse e teclado)
    # ======================================================================
    def handle(self, event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._go_to_menu()
            return
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        pos = event.pos

        for b in self._buttons():
            if b.hit(pos):
                self._press(b.id)
                return
        if self.ctrl.phase is Phase.GAME_OVER:
            return

        hit = self._card_at(pos)
        if hit:
            self.ctrl.click_card(*hit)
        elif self.layout.draw_pile_rect().collidepoint(pos):
            self.ctrl.click_draw_pile()
        elif self.layout.discard_rect().collidepoint(pos):
            self.ctrl.click_discard_pile()

    def _card_at(self, pos) -> tuple[int, int] | None:
        """Descobre em qual carta (jogador, posição) o clique caiu."""
        for p in self.ctrl.game.players:
            for slot, rect in enumerate(self.layout.slot_rects(p.id, len(p.hand))):
                if p.hand[slot] is not None and rect.collidepoint(pos):
                    return (p.id, slot)
        return None

    def _buttons(self) -> list[Button]:
        if self.ctrl.phase is Phase.GAME_OVER:
            specs = [("new_game", "Nova partida"), ("menu", "Menu")]
        else:
            specs = self.ctrl.available_buttons()
        return [Button(bid, label, pygame.Rect(30, theme.HEIGHT - 70 - i * 60, 210, 46))
                for i, (bid, label) in enumerate(specs)]

    def _press(self, button_id: str) -> None:
        if button_id == "menu":
            self._go_to_menu()
        elif button_id == "new_game":
            # Nova partida com a regra de continuidade e o próximo jogador começando.
            n = self.num_bots + 1
            self.app.scene = TableScene(self.app, self.num_bots, self.hand_size,
                                        previous_result=self.ctrl.game.result,
                                        first_player=(self.first_player + 1) % n)
        else:
            self.ctrl.press_button(button_id)

    def _go_to_menu(self) -> None:
        from vendado.ui.menu_scene import MenuScene
        self.app.scene = MenuScene(self.app, self.num_bots, self.hand_size)

    def update(self, dt: float) -> None:
        self.ctrl.update(dt)

    # ======================================================================
    # Desenho
    # ======================================================================
    def draw(self, screen) -> None:
        screen.fill(theme.FELT_DARK)
        cx, cy = self.layout.center
        pygame.draw.ellipse(screen, theme.FELT,
                            pygame.Rect(0, 0, theme.WIDTH - 60, theme.HEIGHT - 40).move(30, 0))
        self._draw_piles(screen)
        self._draw_timer(screen)
        for p in self.ctrl.game.players:
            self._draw_player(screen, p)
        self._draw_drawn_card(screen)
        self._draw_texts(screen)
        mouse = pygame.mouse.get_pos()
        for b in self._buttons():
            b.draw(screen, self.app.fonts, mouse)
        if self.ctrl.phase is Phase.GAME_OVER:
            self._draw_result(screen)

    def _draw_piles(self, screen) -> None:
        f, g = self.app.fonts, self.ctrl.game
        draw_rect, disc_rect = self.layout.draw_pile_rect(), self.layout.discard_rect()

        if g.draw_pile:
            draw_card_back(screen, draw_rect)
        else:
            draw_empty_slot(screen, draw_rect)
        draw_text(screen, f"Monte ({len(g.draw_pile)})", f.small, theme.WHITE,
                  midbottom=(draw_rect.centerx, draw_rect.top - 4))

        if g.top_card:
            draw_card_face(screen, disc_rect, g.top_card, f)
        else:
            draw_empty_slot(screen, disc_rect)
        draw_text(screen, "Descarte", f.small, theme.WHITE,
                  midbottom=(disc_rect.centerx, disc_rect.top - 4))

        # Destaca o que é clicável na sua vez.
        if g.phase is Phase.DRAW and self.ctrl.human_turn:
            draw_outline(screen, draw_rect, theme.GOLD)
        if g.phase is Phase.DECIDE and self.ctrl.human_turn:
            draw_outline(screen, disc_rect, theme.GOLD)

    def _draw_timer(self, screen) -> None:
        left = self.ctrl.reaction_time_left()
        if left <= 0:
            return
        from vendado.config import REACTION_WINDOW_SECONDS
        bar = self.layout.timer_rect()
        pygame.draw.rect(screen, theme.PANEL, bar, border_radius=5)
        fill = bar.copy()
        fill.w = int(bar.w * left / REACTION_WINDOW_SECONDS)
        color = theme.TIMER_OK if left > 1.0 else theme.TIMER_LOW
        pygame.draw.rect(screen, color, fill, border_radius=5)
        draw_text(screen, f"Reação: {left:.1f}s", self.app.fonts.small, theme.WHITE,
                  midtop=(bar.centerx, bar.bottom + 3))

    def _draw_player(self, screen, player) -> None:
        f, g, ctrl = self.app.fonts, self.ctrl.game, self.ctrl
        rects = self.layout.slot_rects(player.id, len(player.hand))
        mouse = pygame.mouse.get_pos()

        for slot, rect in enumerate(rects):
            card = player.hand[slot]
            if card is None:
                draw_empty_slot(screen, rect)
                continue
            visible = ctrl.visible_card(player.id, slot)
            if visible:
                draw_card_face(screen, rect, visible, f)
            else:
                draw_card_back(screen, rect)
            # Contornos: seleção da Dama > destaque de mudança > mouse por cima.
            if ctrl.q_selection == (player.id, slot):
                draw_outline(screen, rect, theme.CYAN, 4)
            elif (player.id, slot) in ctrl.highlights:
                draw_outline(screen, rect, theme.GOLD)
            elif rect.collidepoint(mouse) and g.phase is not Phase.GAME_OVER:
                draw_outline(screen, rect, theme.WHITE, 2)

        # Nome, quantidade de cartas e etiquetas.
        bounds = self.layout.hand_bounds(player.id, len(player.hand))
        is_current = g.current == player.id and g.phase is not Phase.GAME_OVER
        color = theme.GOLD if is_current else theme.WHITE
        label = f"{ctrl.names[player.id]}  ({player.card_count})"
        if g.end_caller == player.id:
            label += "  • pediu o fim"
        if player.is_out:
            label += "  • saiu"
        if g.phase is Phase.GAME_OVER:
            label += f"  = {player.score} pts"
        if self.layout.relative(player.id) == 0:
            draw_text(screen, label, f.bold, color, midtop=(bounds.centerx, bounds.bottom + 6))
        else:
            draw_text(screen, label, f.bold, color, midbottom=(bounds.centerx, bounds.top - 4))

    def _draw_drawn_card(self, screen) -> None:
        g, f = self.ctrl.game, self.app.fonts
        if g.phase is not Phase.DECIDE or g.drawn_card is None:
            return
        rect = self.layout.drawn_card_rect()
        mine = self.ctrl.human_drawn_card()
        if mine:
            draw_card_face(screen, rect, mine, f)
            draw_outline(screen, rect, theme.GOLD)
            caption = "Sua compra"
        else:
            draw_card_back(screen, rect)
            caption = f"Compra de {self.ctrl.names[g.current]}"
        draw_text(screen, caption, f.small, theme.WHITE, midbottom=(rect.centerx, rect.top - 4))

    def _draw_texts(self, screen) -> None:
        f, ctrl = self.app.fonts, self.ctrl
        human_bounds = self.layout.hand_bounds(HUMAN_ID, len(ctrl.game.players[HUMAN_ID].hand))

        # Dica do que fazer agora, logo acima da sua mão.
        draw_text(screen, ctrl.hint(), f.bold, theme.GOLD,
                  midbottom=(theme.WIDTH // 2, human_bounds.top - 14))

        # Habilidade em andamento.
        ability = ctrl.game.current_ability
        if ability:
            name = "J - Espiar" if ability.rank is Rank.JACK else "Q - Trocar"
            pending = len(ctrl.game.ability_queue)
            draw_text(screen, f"Habilidade: {name}  (fila: {pending})", f.small, theme.CYAN,
                      midtop=(self.layout.center[0], self.layout.timer_rect().bottom + 24))

        # Aviso temporário (ex.: ação inválida).
        if ctrl.message:
            draw_text(screen, ctrl.message, f.bold, theme.TIMER_LOW,
                      midbottom=(theme.WIDTH // 2, human_bounds.top - 42))

        # Histórico de jogadas, na lateral direita (longe da sua mão).
        panel = pygame.Rect(theme.WIDTH - 305, 290, 290, 205)
        surf = pygame.Surface(panel.size, pygame.SRCALPHA)
        surf.fill((*theme.PANEL, 190))
        screen.blit(surf, panel)
        draw_text(screen, "Histórico", f.bold, theme.GOLD, topleft=(panel.x + 10, panel.y + 6))
        for i, line in enumerate(ctrl.log):
            draw_text(screen, line, f.small, theme.WHITE,
                      topleft=(panel.x + 10, panel.y + 32 + i * 18))

        draw_text(screen, "ESC: menu", f.small, theme.GRAY, topleft=(12, 8))

    def _draw_result(self, screen) -> None:
        f, result = self.app.fonts, self.ctrl.game.result
        lines = result_lines(result, self.ctrl.names)
        box = pygame.Rect(0, 0, 560, 70 + 30 * len(lines))
        box.center = (self.layout.center[0], self.layout.center[1] + 20)
        surf = pygame.Surface(box.size, pygame.SRCALPHA)
        surf.fill((*theme.PANEL, 250))
        screen.blit(surf, box)
        pygame.draw.rect(screen, theme.GOLD, box, 2, border_radius=8)
        won = HUMAN_ID in result.winner_ids
        title = "Você venceu!" if won else "Fim de jogo"
        draw_text(screen, title, f.big, theme.GOLD, midtop=(box.centerx, box.y + 12))
        for i, line in enumerate(lines):
            draw_text(screen, line, f.normal, theme.WHITE,
                      midtop=(box.centerx, box.y + 56 + i * 30))
