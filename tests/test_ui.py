"""
Testes da parte visual: layout sem sobreposições e desenho sem erros.
Usamos o driver de vídeo "dummy" do SDL, que desenha na memória sem abrir janela
(funciona até em servidores de integração contínua, como o GitHub Actions).
"""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from vendado.engine import Phase  # noqa: E402
from vendado.ui import theme  # noqa: E402
from vendado.ui.layout import TableLayout  # noqa: E402

SCREEN = pygame.Rect(0, 0, theme.WIDTH, theme.HEIGHT)


@pytest.mark.parametrize("num_players,hand_size", [(p, 4) for p in range(2, 7)] + [(6, 8)])
def test_maos_nao_se_sobrepoem_e_cabem_na_tela(num_players, hand_size):
    layout = TableLayout(theme.WIDTH, theme.HEIGHT, num_players)
    bounds = [layout.hand_bounds(pid, hand_size) for pid in range(num_players)]
    for b in bounds:
        assert SCREEN.contains(b)
    for i in range(num_players):
        for j in range(i + 1, num_players):
            assert not bounds[i].colliderect(bounds[j]), f"mãos {i} e {j} se sobrepõem"


def test_mao_grande_quebra_em_duas_linhas():
    layout = TableLayout(theme.WIDTH, theme.HEIGHT, 4)
    assert layout.grid_shape(4) == (4, 1)
    assert layout.grid_shape(6) == (4, 2)
    assert len(layout.slot_rects(0, 6)) == 6


def test_monte_e_descarte_nao_cobrem_as_maos():
    layout = TableLayout(theme.WIDTH, theme.HEIGHT, 6)
    piles = layout.draw_pile_rect().union(layout.discard_rect())
    for pid in range(6):
        assert not piles.colliderect(layout.hand_bounds(pid, 4))


def test_timer_nao_sobrepoe_mao_humana_com_8_cartas():
    layout = TableLayout(theme.WIDTH, theme.HEIGHT, 4)
    timer_text_bottom = layout.timer_rect().bottom + 24
    human_top = layout.hand_bounds(0, 8).top
    assert timer_text_bottom < human_top - 45       # sobra espaço para aviso e dica


@pytest.fixture
def app():
    from vendado.settings import UserSettings
    from vendado.ui.app import App
    a = App(UserSettings())
    yield a
    pygame.quit()


def test_menu_e_mesa_desenham_sem_erro(app):
    from vendado.ui.table_scene import TableScene
    app.scene.draw(app.screen)                     # menu
    scene = TableScene(app, 5, 4, seed=1)
    app.scene = scene
    for _ in range(120):                           # ~4 segundos de jogo
        scene.update(1 / 30)
        scene.draw(app.screen)
    scene.ctrl.click_card(0, 0)
    for _ in range(60):                            # ~2s: espera espiada inicial virar
        scene.update(1 / 30)
    scene.draw(app.screen)
    assert scene.ctrl.phase is not Phase.INITIAL_PEEK


def test_clique_na_tela_vira_acao(app):
    from vendado.ui.table_scene import TableScene
    scene = TableScene(app, 2, 4, seed=1)
    app.scene = scene
    scene.update(1 / 30)
    rect = scene.layout.slot_rects(0, 4)[2]
    click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center)
    scene.handle(click)
    assert scene.ctrl.game.initial_peeks[0] == 2   # clicou na sua 3ª carta


def test_pausa_congela_relogio_e_esc_alterna(app):
    from vendado.ui.table_scene import TableScene
    scene = TableScene(app, 2, 4, seed=1)
    scene.update(1 / 30)
    t_before = scene.ctrl.time
    esc = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)
    scene.handle(esc)
    assert scene.paused is True
    scene.update(2.0)
    assert scene.ctrl.time == t_before             # tempo não anda pausado
    scene.draw(app.screen)
    scene.handle(esc)
    assert scene.paused is False


def test_telas_regras_config_e_modo_dev(app):
    from vendado.ui.rules_scene import RulesScene
    from vendado.ui.settings_scene import SettingsScene
    from vendado.ui.table_scene import TableScene

    rules = RulesScene(app, app.scene)
    rules.draw(app.screen)
    rules.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert app.scene is not rules

    settings = SettingsScene(app, app.scene)
    settings.draw(app.screen)

    app.settings.dev_mode = True
    assert "menu_scene.py" in app.current_file_label()
    table = TableScene(app, 2, 4, seed=1)
    app.scene = table
    assert "table_scene.py" in app.current_file_label()
    table.dev_reveal_all = True
    table.update(1 / 30)
    app.draw()


def test_menu_abre_setup_antes_da_mesa(app):
    from vendado.ui.setup_scene import SetupScene
    from vendado.ui.table_scene import TableScene

    play_btn = next(b for b in app.scene.buttons if b.id == "play")
    assert len({b.rect.height for b in app.scene.buttons}) == 1  # altura padronizada
    app.scene.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=play_btn.rect.center))
    assert isinstance(app.scene, SetupScene)

    diff_btn = next(b for b in app.scene.buttons if b.id == "diff")
    app.scene.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=diff_btn.rect.center))
    assert app.settings.difficulty == "dificil"

    start_btn = next(b for b in app.scene.buttons if b.id == "start")
    back_btn = next(b for b in app.scene.buttons if b.id == "back")
    assert start_btn.rect.height == back_btn.rect.height
    app.scene.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=start_btn.rect.center))
    assert isinstance(app.scene, TableScene)


def test_botoes_fim_de_turno_confirmacao_e_atalho_espaco(app):
    from conftest import card
    from vendado.ui.table_scene import TableScene

    scene = TableScene(app, 2, 4, seed=1)
    scene.update(1 / 30)
    scene.ctrl.click_card(0, 0)
    for _ in range(int(2.0 / (1 / 30))):
        scene.update(1 / 30)
    scene.ctrl.game.draw_pile.append(card("5C"))
    scene.ctrl.click_draw_pile()
    scene.ctrl.click_discard_pile()
    scene.ctrl.press_button("pass_reaction")
    assert scene.ctrl.phase is Phase.END_OF_TURN

    buttons = {b.id: b for b in scene._buttons()}
    assert buttons["call_end"].rect.centerx < theme.WIDTH // 2   # esquerda
    assert buttons["end_turn"].rect.centerx > theme.WIDTH // 2   # direita

    # Clicar em Pedir o fim! abre confirmação antes de executar.
    scene.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=buttons["call_end"].rect.center))
    assert scene.confirm_end is True
    assert scene.ctrl.game.end_caller is None
    scene.draw(app.screen)

    cancel = next(b for b in scene._confirm_end_buttons() if b.id == "cancel_end")
    scene.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=cancel.rect.center))
    assert scene.confirm_end is False

    # Espaço encerra o turno.
    scene.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert scene.ctrl.game.current == 1


def test_alterna_quem_comeca_entre_partidas(app):
    from vendado.engine.scoring import MatchResult
    from vendado.ui.setup_scene import SetupScene
    from vendado.ui.table_scene import TableScene

    setup = SetupScene(app, app.scene, num_bots=2, hand_size=4)
    setup._start()
    first_1 = app.scene.first_player
    setup._start()
    first_2 = app.scene.first_player
    assert first_1 != first_2

    # Ao clicar em "Nova partida" após fim de jogo, o ganhador da rodada começa.
    table = TableScene(app, 2, 4, seed=1, first_player=0)
    table.ctrl.game.result = MatchResult(
        winner_ids=(2,), loser_ids=(0,), scores={0: 15, 1: 10, 2: 3}, reason="end_call"
    )
    app.scene = table
    table._press("new_game")
    assert app.scene.first_player == 2
