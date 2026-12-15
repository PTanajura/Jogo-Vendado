"""
Tela da mesa: desenha a partida e transforma cliques em ações do controlador.

Ordem de desenho (o que é desenhado depois fica POR CIMA):
    mesa -> monte/descarte -> cronômetro -> mãos -> compra -> textos -> botões ->
    (painel dev, se ativo) -> resultado -> (overlay de pausa, se pausado)
"""

from __future__ import annotations

import pygame

from vendado.engine import EventType, Phase, Rank
from vendado.ui import theme
from vendado.ui.animations import AnimationManager, CardAnimation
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
        s = app.settings
        self.ctrl = GameController(
            num_bots, hand_size, seed=seed,
            previous_result=previous_result, first_player=first_player,
            reaction_seconds=s.reaction_seconds, bot_speed=s.bot_speed,
            difficulty=s.difficulty, auto_compact=s.auto_compact,
        )
        self.layout = TableLayout(theme.WIDTH, theme.HEIGHT, num_bots + 1, HUMAN_ID)
        self.anims = AnimationManager()
        self._anim_cursor = len(self.ctrl.game.events)
        self._last_swap_rect: pygame.Rect | None = None
        self.paused = False
        self.confirm_end = False
        self.dev_reveal_all = False

        self.pause_btn = Button("pause", "Pausa (ESC)", pygame.Rect(16, 12, 128, 34))
        self.dev_reveal_btn = Button("dev_reveal", "Dev: Revelar", pygame.Rect(theme.WIDTH - 166, 12, 150, 34))

    # ======================================================================
    # Entrada (mouse e teclado)
    # ======================================================================
    def handle(self, event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.confirm_end:
                    self.confirm_end = False
                else:
                    self.paused = not self.paused
                return
            if not self.paused and not self.confirm_end and event.key == pygame.K_SPACE:
                if self.ctrl.phase is Phase.REACTION:
                    self.ctrl.press_button("pass_reaction")
                elif self.ctrl.phase is Phase.END_OF_TURN and self.ctrl.human_turn:
                    self.ctrl.press_button("end_turn")
                return

        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        pos = event.pos

        if self.paused:
            for b in self._pause_buttons():
                if b.hit(pos):
                    self._press_pause(b.id)
                    return
            return

        if self.confirm_end:
            for b in self._confirm_end_buttons():
                if b.hit(pos):
                    self._press_confirm_end(b.id)
                    return
            return

        if self.pause_btn.hit(pos):
            self.paused = True
            return

        if self.app.settings.dev_mode and self.dev_reveal_btn.hit(pos):
            self.dev_reveal_all = not self.dev_reveal_all
            return

        for b in self._buttons():
            if b.hit(pos):
                self._press(b.id)
                return
        if self.ctrl.phase is Phase.GAME_OVER:
            return

        if self.anims.active:
            return  # aguarda o voo curto (~0,28s) terminar antes do próximo clique

        hit = self._card_at(pos)
        if hit:
            self.ctrl.click_card(*hit)
            self._spawn_animations()
        elif self.layout.draw_pile_rect().collidepoint(pos):
            self.ctrl.click_draw_pile()
            self._spawn_animations()
        elif self.layout.discard_rect().collidepoint(pos):
            self.ctrl.click_discard_pile()
            self._spawn_animations()

    def _card_at(self, pos) -> tuple[int, int] | None:
        """Descobre em qual carta (jogador, posição) o clique caiu."""
        for p in self.ctrl.game.players:
            for slot, rect in enumerate(self.layout.slot_rects(p.id, len(p.hand))):
                if p.hand[slot] is not None and rect.collidepoint(pos):
                    return (p.id, slot)
        return None

    def _buttons(self) -> list[Button]:
        """
        Botões de ação:
            - "Pedir o fim!" fica isolado no canto inferior ESQUERDO (evita clique acidental).
            - Demais botões ("Encerrar turno", "Passar reação", etc.) ficam no canto inferior DIREITO.
        """
        if self.ctrl.phase is Phase.GAME_OVER:
            specs = [("new_game", "Nova partida"), ("menu", "Menu")]
        else:
            specs = self.ctrl.available_buttons()
        buttons: list[Button] = []
        right_idx = 0
        for bid, label in specs:
            if bid == "call_end":
                buttons.append(Button(bid, label, pygame.Rect(24, theme.HEIGHT - 64, 215, 44)))
            else:
                x = theme.WIDTH - 235
                buttons.append(Button(bid, label, pygame.Rect(x, theme.HEIGHT - 64 - right_idx * 54, 215, 44)))
                right_idx += 1
        return buttons

    def _confirm_end_buttons(self) -> list[Button]:
        cx, cy = theme.WIDTH // 2, theme.HEIGHT // 2
        return [
            Button("confirm_end", "Confirmar pedido", pygame.Rect(cx - 215, cy + 55, 200, 44)),
            Button("cancel_end", "Cancelar", pygame.Rect(cx + 15, cy + 55, 200, 44)),
        ]

    def _pause_buttons(self) -> list[Button]:
        cx, cy = theme.WIDTH // 2, theme.HEIGHT // 2
        specs = [
            ("resume", "Continuar partida"),
            ("rules", "Ver Regras"),
            ("menu", "Voltar ao Menu"),
            ("quit", "Fechar jogo"),
        ]
        return [Button(bid, label, pygame.Rect(cx - 125, cy - 85 + i * 54, 250, 44))
                for i, (bid, label) in enumerate(specs)]

    def _press(self, button_id: str) -> None:
        if button_id == "menu":
            self._go_to_menu()
        elif button_id == "call_end":
            self.confirm_end = True
        elif button_id == "new_game":
            # Nova partida: o ganhador da rodada anterior começa (com regra de continuidade).
            n = self.num_bots + 1
            result = self.ctrl.game.result
            next_first = result.winner_ids[0] if (result and result.winner_ids) else (self.first_player + 1) % n
            self.app.next_first_player = (next_first + 1) % n
            self.app.scene = TableScene(self.app, self.num_bots, self.hand_size,
                                        previous_result=result,
                                        first_player=next_first)
        else:
            self.ctrl.press_button(button_id)

    def _press_confirm_end(self, button_id: str) -> None:
        self.confirm_end = False
        if button_id == "confirm_end":
            self.ctrl.press_button("call_end")

    def _press_pause(self, button_id: str) -> None:
        if button_id == "resume":
            self.paused = False
        elif button_id == "rules":
            from vendado.ui.rules_scene import RulesScene
            self.app.scene = RulesScene(self.app, self)
        elif button_id == "menu":
            self._go_to_menu()
        elif button_id == "quit":
            self.app.running = False

    def _go_to_menu(self) -> None:
        from vendado.ui.menu_scene import MenuScene
        self.app.scene = MenuScene(self.app, self.num_bots, self.hand_size)

    def update(self, dt: float) -> None:
        if self.paused or self.confirm_end:
            return
        if self.anims.active:
            self.anims.update(dt)
            return
        self.ctrl.update(dt)
        self._spawn_animations()

    def _slot_rect(self, pid: int, slot: int) -> pygame.Rect:
        hand_len = max(len(self.ctrl.game.players[pid].hand), slot + 1)
        return self.layout.slot_rects(pid, hand_len)[slot].copy()

    def _spawn_animations(self) -> None:
        """Transforma eventos novos do motor em animações contínuas na mesa."""
        g = self.ctrl.game
        events = g.events
        for e in events[self._anim_cursor:]:
            d, t = e.data, e.type
            if t is EventType.CARD_DRAWN:
                card = g.drawn_card if d["player"] == HUMAN_ID else None
                self.anims.add(CardAnimation(
                    self.layout.draw_pile_rect(), self.layout.drawn_card_rect(),
                    card=card, hide_drawn=True,
                ))
            elif t is EventType.HAND_SWAPPED:
                dest = self._slot_rect(d["player"], d["slot"])
                self._last_swap_rect = dest
                self.anims.add(CardAnimation(
                    self.layout.drawn_card_rect(), dest,
                    card=None, hide_slot=(d["player"], d["slot"]),
                ))
            elif t is EventType.CARD_DISCARDED:
                src = d["source"]
                if src == "discard":
                    start = self.layout.drawn_card_rect()
                elif src == "swap" and self._last_swap_rect is not None:
                    start = self._last_swap_rect
                    self._last_swap_rect = None
                elif src == "intercept":
                    start = self._slot_rect(d["player"], d["slot"])
                elif src == "steal":
                    start = self._slot_rect(d["target"], d["slot"])
                else:
                    continue
                self.anims.add(CardAnimation(
                    start, self.layout.discard_rect(),
                    card=d["card"], hide_discard=True,
                ))
            elif t is EventType.CARD_GIVEN:
                start = self._slot_rect(d["player"], d["from_slot"])
                end = self._slot_rect(d["target"], d["to_slot"])
                self.anims.add(CardAnimation(
                    start, end, card=None, hide_slot=(d["target"], d["to_slot"]),
                ))
            elif t is EventType.SWAP_USED:
                a, b = tuple(d["a"]), tuple(d["b"])
                ra, rb = self._slot_rect(*a), self._slot_rect(*b)
                self.anims.add(CardAnimation(rb, ra, card=None, arc=-40, hide_slot=a))
                self.anims.add(CardAnimation(ra, rb, card=None, arc=40, hide_slot=b))
            elif t is EventType.PENALTY:
                end = self._slot_rect(d["player"], d["slot"])
                self.anims.add(CardAnimation(
                    self.layout.draw_pile_rect(), end,
                    card=None, hide_slot=(d["player"], d["slot"]),
                ))
        self._anim_cursor = len(events)

    # ======================================================================
    # Desenho
    # ======================================================================
    def draw(self, screen) -> None:
        screen.fill(theme.FELT_DARK)
        pygame.draw.ellipse(screen, theme.FELT,
                            pygame.Rect(30, 10, theme.WIDTH - 60, theme.HEIGHT - 30))
        self._draw_piles(screen)
        self._draw_timer(screen)
        for p in self.ctrl.game.players:
            self._draw_player(screen, p)
        self._draw_drawn_card(screen)
        self.anims.draw(screen, self.app.fonts)
        self._draw_texts(screen)

        blocked = self.paused or self.confirm_end
        mouse = self.app.mouse_pos() if not blocked else (-1, -1)
        self.pause_btn.draw(screen, self.app.fonts, mouse)
        for b in self._buttons():
            b.draw(screen, self.app.fonts, mouse)

        if self.app.settings.dev_mode:
            self._draw_dev_overlay(screen, mouse)
        if self.ctrl.end_call_banner and self.ctrl.phase is not Phase.GAME_OVER:
            self._draw_end_banner(screen)
        if self.ctrl.phase is Phase.GAME_OVER:
            self._draw_result(screen)
        if self.confirm_end:
            self._draw_confirm_end_overlay(screen)
        if self.paused:
            self._draw_pause_overlay(screen)

    def _draw_piles(self, screen) -> None:
        f, g = self.app.fonts, self.ctrl.game
        draw_rect, disc_rect = self.layout.draw_pile_rect(), self.layout.discard_rect()

        if g.draw_pile:
            draw_card_back(screen, draw_rect)
        else:
            draw_empty_slot(screen, draw_rect)
        draw_text(screen, f"Monte ({len(g.draw_pile)})", f.small, theme.WHITE,
                  midbottom=(draw_rect.centerx, draw_rect.top - 4))

        shown_discard = g.top_card
        if self.anims.hides_discard():
            shown_discard = g.discard_pile[-2] if len(g.discard_pile) >= 2 else None
        if shown_discard:
            draw_card_face(screen, disc_rect, shown_discard, f)
        else:
            draw_empty_slot(screen, disc_rect)
        draw_text(screen, "Descarte", f.small, theme.WHITE,
                  midbottom=(disc_rect.centerx, disc_rect.top - 4))

        # Destaca o que é clicável na sua vez.
        if g.phase is Phase.DRAW and self.ctrl.human_turn and not self.ctrl.is_waiting_initial_flip():
            draw_outline(screen, draw_rect, theme.GOLD)
        if g.phase is Phase.DECIDE and self.ctrl.human_turn:
            draw_outline(screen, disc_rect, theme.GOLD)

    def _draw_timer(self, screen) -> None:
        left = self.ctrl.reaction_time_left()
        if left <= 0:
            return
        total = max(self.ctrl.reaction_seconds, 0.1)
        bar = self.layout.timer_rect()
        pygame.draw.rect(screen, theme.PANEL, bar, border_radius=5)
        fill = bar.copy()
        fill.w = int(bar.w * min(1.0, left / total))
        color = theme.TIMER_OK if left > 1.2 else theme.TIMER_LOW
        pygame.draw.rect(screen, color, fill, border_radius=5)
        draw_text(screen, f"Reação: {left:.1f}s  (Espaço: passar)",
                  self.app.fonts.small, theme.WHITE, midtop=(bar.centerx, bar.bottom + 3))

    def _draw_player(self, screen, player) -> None:
        f, g, ctrl = self.app.fonts, self.ctrl.game, self.ctrl
        rects = self.layout.slot_rects(player.id, len(player.hand))
        mouse = self.app.mouse_pos() if not self.paused else (-1, -1)
        dev_reveal = self.app.settings.dev_mode and self.dev_reveal_all

        hidden = self.anims.hidden_slots()
        for slot, rect in enumerate(rects):
            card = player.hand[slot]
            if card is None or (player.id, slot) in hidden:
                draw_empty_slot(screen, rect)
                continue
            visible = card if dev_reveal else ctrl.visible_card(player.id, slot)
            if visible:
                draw_card_face(screen, rect, visible, f)
            else:
                draw_card_back(screen, rect)
            # Contornos: seleção da Dama > erro > destaque de mudança > mouse por cima.
            if ctrl.q_selection == (player.id, slot):
                draw_outline(screen, rect, theme.CYAN, 4)
            elif (player.id, slot) in ctrl.error_highlights:
                draw_outline(screen, rect, theme.RED, 4)
            elif (player.id, slot) in ctrl.highlights:
                draw_outline(screen, rect, theme.GOLD)
            elif rect.collidepoint(mouse) and g.phase is not Phase.GAME_OVER:
                draw_outline(screen, rect, theme.WHITE, 2)

        # Nome e etiquetas (sem quantidade de cartas; pontuação só no fim de jogo).
        bounds = self.layout.hand_bounds(player.id, len(player.hand))
        is_current = g.current == player.id and g.phase is not Phase.GAME_OVER
        label = f"> {ctrl.names[player.id]}" if is_current else ctrl.names[player.id]
        if g.end_caller == player.id:
            label += "  • pediu o fim"
        if player.is_out:
            label += "  • saiu"
        if g.phase is Phase.GAME_OVER:
            label += f"  = {player.score} pts"

        pos = {"midtop": (bounds.centerx, bounds.bottom + 8)} if self.layout.relative(player.id) == 0 \
            else {"midbottom": (bounds.centerx, bounds.top - 8)}
        text_img = f.bold.render(label, True, theme.GOLD if is_current else theme.WHITE)
        text_rect = text_img.get_rect(**pos)
        if is_current:
            pill = text_rect.inflate(18, 6)
            pygame.draw.rect(screen, theme.PANEL, pill, border_radius=10)
            pygame.draw.rect(screen, theme.GOLD, pill, 2, border_radius=10)
        screen.blit(text_img, text_rect)

    def _draw_drawn_card(self, screen) -> None:
        g, f = self.ctrl.game, self.app.fonts
        if g.phase is not Phase.DECIDE or g.drawn_card is None or self.anims.hides_drawn():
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
                  midbottom=(theme.WIDTH // 2, human_bounds.top - 12))

        # Habilidade em andamento (ocupa o espaço abaixo do descarte quando não há timer).
        ability = ctrl.game.current_ability
        if ability:
            name = "J - Espiar" if ability.rank is Rank.JACK else "Q - Trocar"
            pending = len(ctrl.game.ability_queue)
            draw_text(screen, f"Habilidade: {name}  (fila: {pending})", f.small, theme.CYAN,
                      midtop=(self.layout.center[0], self.layout.discard_rect().bottom + 14))

        # Aviso temporário (ex.: ação inválida ou erro de roubo).
        if ctrl.message:
            draw_text(screen, ctrl.message, f.bold, theme.TIMER_LOW,
                      midbottom=(theme.WIDTH // 2, human_bounds.top - 36))

    def _draw_dev_overlay(self, screen, mouse) -> None:
        """Painel temporário de desenvolvedor (F3): fase, fila, histórico e revelar cartas."""
        f, g, ctrl = self.app.fonts, self.ctrl.game, self.ctrl
        self.dev_reveal_btn.label = "Dev: Ocultar" if self.dev_reveal_all else "Dev: Revelar"
        self.dev_reveal_btn.draw(screen, f, mouse)

        panel = pygame.Rect(theme.WIDTH - 310, 260, 295, 250)
        surf = pygame.Surface(panel.size, pygame.SRCALPHA)
        surf.fill((*theme.PANEL, 210))
        screen.blit(surf, panel)
        pygame.draw.rect(screen, theme.CYAN, panel, 1, border_radius=6)

        draw_text(screen, f"DEV • Fase: {g.phase.value}", f.bold, theme.CYAN,
                  topleft=(panel.x + 10, panel.y + 8))
        draw_text(screen, f"Turno: {ctrl.names[g.current]} | Fila J/Q: {len(g.ability_queue)}",
                  f.small, theme.GRAY, topleft=(panel.x + 10, panel.y + 32))
        for i, line in enumerate(ctrl.log):
            draw_text(screen, line, f.small, theme.WHITE,
                      topleft=(panel.x + 10, panel.y + 56 + i * 20))

    def _draw_end_banner(self, screen) -> None:
        """Aviso grande no centro da tela quando alguém pede o fim."""
        f = self.app.fonts
        box = pygame.Rect(0, 0, 540, 115)
        box.center = (theme.WIDTH // 2, theme.HEIGHT // 2 - 20)
        surf = pygame.Surface(box.size, pygame.SRCALPHA)
        surf.fill((*theme.PANEL, 240))
        screen.blit(surf, box)
        pygame.draw.rect(screen, theme.RED, box, 4, border_radius=12)
        draw_text(screen, self.ctrl.end_call_banner, f.big, theme.GOLD,
                  midtop=(box.centerx, box.y + 18))
        draw_text(screen, "Último turno dos demais jogadores!", f.bold, theme.WHITE,
                  midtop=(box.centerx, box.y + 66))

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

    def _draw_confirm_end_overlay(self, screen) -> None:
        """Confirmação ao clicar em Pedir o fim! para evitar clique acidental."""
        f = self.app.fonts
        dim = pygame.Surface((theme.WIDTH, theme.HEIGHT), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 160))
        screen.blit(dim, (0, 0))

        box = pygame.Rect(0, 0, 560, 250)
        box.center = (theme.WIDTH // 2, theme.HEIGHT // 2)
        pygame.draw.rect(screen, theme.PANEL, box, border_radius=12)
        pygame.draw.rect(screen, theme.GOLD, box, 2, border_radius=12)

        draw_text(screen, "PEDIR O FIM DA PARTIDA?", f.big, theme.GOLD, midtop=(box.centerx, box.y + 18))
        draw_text(screen, "Todos os outros jogadores terão mais 1 último turno.",
                  f.normal, theme.WHITE, midtop=(box.centerx, box.y + 68))
        draw_text(screen, "RISCO: você só vence com a menor pontuação ISOLADA.",
                  f.bold, theme.TIMER_LOW, midtop=(box.centerx, box.y + 102))
        draw_text(screen, "Se empatar na menor ou tiver mais pontos, você perde!",
                  f.small, theme.GRAY, midtop=(box.centerx, box.y + 132))

        mouse = self.app.mouse_pos()
        for b in self._confirm_end_buttons():
            b.draw(screen, f, mouse)

    def _draw_pause_overlay(self, screen) -> None:
        """Diálogo de Pausa / Recuar: pergunta se quer continuar, ver regras, voltar ao menu ou sair."""
        f = self.app.fonts
        dim = pygame.Surface((theme.WIDTH, theme.HEIGHT), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 160))
        screen.blit(dim, (0, 0))

        box = pygame.Rect(0, 0, 380, 320)
        box.center = (theme.WIDTH // 2, theme.HEIGHT // 2 + 10)
        pygame.draw.rect(screen, theme.PANEL, box, border_radius=12)
        pygame.draw.rect(screen, theme.GOLD, box, 2, border_radius=12)
        draw_text(screen, "PARTIDA PAUSADA", f.big, theme.GOLD, midtop=(box.centerx, box.y + 18))

        mouse = self.app.mouse_pos()
        for b in self._pause_buttons():
            b.draw(screen, f, mouse)
