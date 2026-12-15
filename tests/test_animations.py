"""Testes das animações contínuas das cartas."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
from conftest import card  # noqa: E402

from vendado.engine import Phase  # noqa: E402
from vendado.settings import UserSettings  # noqa: E402
from vendado.ui.animations import AnimationManager, CardAnimation, ease_out_cubic, lerp_rect  # noqa: E402
from vendado.ui.app import App  # noqa: E402
from vendado.ui.table_scene import TableScene  # noqa: E402


def test_ease_out_e_lerp_rect():
    assert ease_out_cubic(0.0) == 0.0
    assert ease_out_cubic(1.0) == 1.0
    assert ease_out_cubic(0.5) > 0.5            # começa rápido e desacelera

    a = pygame.Rect(0, 100, 50, 70)
    b = pygame.Rect(200, 100, 100, 140)
    mid = lerp_rect(a, b, 0.5, arc=40)
    assert 0 < mid.x < 200
    assert mid.y < 100                          # arco sobe a carta no meio do caminho
    assert lerp_rect(a, b, 1.0, arc=40) == b


def test_gerenciador_de_animacoes():
    mgr = AnimationManager()
    anim = CardAnimation(pygame.Rect(0, 0, 50, 70), pygame.Rect(100, 0, 50, 70),
                         duration=0.3, hide_slot=(1, 2), hide_drawn=True)
    mgr.add(anim)
    assert mgr.active
    assert (1, 2) in mgr.hidden_slots()
    assert mgr.hides_drawn()
    mgr.update(0.15)
    assert mgr.active
    mgr.update(0.20)
    assert not mgr.active


def test_mesa_anima_compra_troca_e_nao_come_tempo_de_reacao():
    app = App(UserSettings())
    try:
        scene = TableScene(app, 2, 4, seed=1)
        scene.update(1 / 30)
        scene.ctrl.click_card(0, 0)
        for _ in range(60):
            scene.update(1 / 30)
        assert scene.ctrl.phase is Phase.DRAW

        # Compra carta -> cria animação do Monte para "Sua compra".
        scene.ctrl.game.draw_pile.append(card("5C"))
        draw_rect = scene.layout.draw_pile_rect()
        scene.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=draw_rect.center))
        assert scene.anims.active and scene.anims.hides_drawn()
        scene.draw(app.screen)

        # Termina a animação (~0,3 s).
        for _ in range(12):
            scene.update(1 / 30)
        assert not scene.anims.active

        # Descarte -> anima até o descarte sem consumir os 5s da janela de reação.
        disc_rect = scene.layout.discard_rect()
        scene.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=disc_rect.center))
        assert scene.anims.active and scene.anims.hides_discard()
        for _ in range(12):
            scene.update(1 / 30)
        assert not scene.anims.active
        assert scene.ctrl.reaction_time_left() >= 4.9
    finally:
        pygame.quit()
