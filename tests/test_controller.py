"""
Testes do controlador (tempo, bots e cliques). Não precisam de janela:
simulamos a passagem do tempo chamando update(dt) várias vezes.
"""

import pytest
from conftest import card, hand

from vendado import config
from vendado.engine import Phase
from vendado.ui.controller import HUMAN_ID, INITIAL_PEEK_SECONDS, GameController

DT = 1 / 30  # um "quadro" de 30 FPS


def run(ctrl, seconds):
    for _ in range(int(seconds / DT)):
        ctrl.update(DT)


def run_until(ctrl, condition, max_seconds=60):
    for _ in range(int(max_seconds / DT)):
        if condition():
            return True
        ctrl.update(DT)
    return condition()


def quiet_bots(ctrl):
    """Faz os bots nunca reagirem, para testar o relógio sem interferência."""
    for bot in ctrl.bots.values():
        bot.choose_reaction = lambda game: None


@pytest.fixture
def ctrl():
    c = GameController(num_bots=2, seed=5)
    c.update(DT)                 # bots fazem a espiada inicial
    c.click_card(HUMAN_ID, 0)    # humano espia
    run(c, INITIAL_PEEK_SECONDS + 0.1)  # espera a carta virar para baixo para começar
    return c


def test_espiada_inicial_segura_inicio_ate_virar_para_baixo():
    c = GameController(num_bots=2, seed=5, first_player=1)
    c.update(DT)
    c.click_card(HUMAN_ID, 0)
    assert c.visible_card(HUMAN_ID, 0) is not None
    assert c.is_waiting_initial_flip() is True
    # Enquanto a carta está visível, os bots ainda não espiaram nem compraram.
    run(c, INITIAL_PEEK_SECONDS - 0.3)
    assert c.phase is Phase.INITIAL_PEEK and c.game.drawn_card is None
    # Depois que vira para baixo, os bots espiam e o jogo começa.
    run(c, 0.5)
    assert c.is_waiting_initial_flip() is False
    assert c.visible_card(HUMAN_ID, 0) is None
    assert c.phase is Phase.DRAW


def test_continuidade_bot_perdedor_espia_depois_do_usuario_pelo_mesmo_tempo():
    from vendado.engine.scoring import MatchResult
    prev = MatchResult(winner_ids=(0,), loser_ids=(1,), scores={0: 2, 1: 20}, reason="end_call")
    c = GameController(num_bots=1, seed=5, previous_result=prev)
    c.update(DT)
    c.click_card(HUMAN_ID, 0)
    # Durante a espiada do usuário, a carta do perdedor ainda não aparece.
    run(c, INITIAL_PEEK_SECONDS - 0.3)
    assert c.visible_card(1, 0) is None
    # Quando a do usuário vira para baixo, o bot perdedor espia pelo mesmo tempo.
    run(c, 0.5)
    loser_slot = c.game.initial_peeks[1]
    assert c.visible_card(1, loser_slot) is not None
    assert c.is_waiting_initial_flip() is True
    run(c, INITIAL_PEEK_SECONDS + 0.1)
    assert c.visible_card(1, loser_slot) is None
    assert c.is_waiting_initial_flip() is False


def test_aviso_grande_quando_alguem_pede_o_fim(ctrl):
    quiet_bots(ctrl)
    ctrl.game.draw_pile.append(card("5C"))
    ctrl.click_draw_pile()
    ctrl.click_discard_pile()
    ctrl.press_button("pass_reaction")
    ctrl.press_button("call_end")
    ctrl.update(DT)
    assert "PEDIU O FIM" in ctrl.end_call_banner


def test_janela_de_reacao_fecha_em_5_segundos(ctrl):
    quiet_bots(ctrl)
    ctrl.game.draw_pile.append(card("5C"))
    ctrl.click_draw_pile()
    ctrl.click_discard_pile()
    ctrl.update(DT)
    assert ctrl.phase is Phase.REACTION
    run(ctrl, config.REACTION_WINDOW_SECONDS - 0.3)
    assert ctrl.phase is Phase.REACTION          # ainda aberta
    run(ctrl, 0.5)
    assert ctrl.phase is Phase.END_OF_TURN       # fechou


def test_passar_reacao_fecha_quando_ninguem_vai_agir(ctrl):
    quiet_bots(ctrl)
    ctrl.game.draw_pile.append(card("5C"))
    ctrl.click_draw_pile()
    ctrl.click_discard_pile()
    ctrl.update(DT)
    assert ctrl.phase is Phase.REACTION
    ctrl.press_button("pass_reaction")
    assert ctrl.phase is Phase.END_OF_TURN


def test_passar_reacao_nao_impede_bot_de_reagir(ctrl):
    quiet_bots(ctrl)
    ctrl.game.players[1].hand = hand("5H", "2C", "3S", "4D")
    ctrl.bots[1].choose_reaction = lambda g: ("intercept", [0])
    ctrl.game.draw_pile.append(card("5C"))
    ctrl.click_draw_pile()
    ctrl.click_discard_pile()
    ctrl.update(DT)
    ctrl.press_button("pass_reaction")
    ctrl.update(DT)
    assert ctrl.game.players[1].card_count == 3  # bot ainda executou a interceptação


def test_interceptacao_certa_reinicia_a_janela(ctrl):
    quiet_bots(ctrl)
    ctrl.game.players[HUMAN_ID].hand = hand("5H", "5S", "9C", "9D")
    ctrl.game.draw_pile.append(card("5C"))
    ctrl.click_draw_pile()
    ctrl.click_discard_pile()
    ctrl.update(DT)
    run(ctrl, 2.0)
    ctrl.click_card(HUMAN_ID, 0)                 # intercepta aos 2 s
    ctrl.update(DT)
    run(ctrl, 2.0)
    assert ctrl.phase is Phase.REACTION          # janela reiniciou: ainda aberta
    assert ctrl.game.players[HUMAN_ID].card_count == 3


def test_clique_invalido_mostra_mensagem(ctrl):
    ctrl.click_card(1, 0)                        # roubar fora da janela de reação
    assert ctrl.message


def test_dama_do_humano_troca_com_dois_cliques(ctrl):
    g = ctrl.game
    g.players[1].hand = hand("AH", "2C", "3S", "4D")
    g.players[2].hand = hand("5H", "6C", "7S", "8D")
    quiet_bots(ctrl)
    g.draw_pile.append(card("QD"))
    ctrl.click_draw_pile()
    ctrl.click_discard_pile()
    assert run_until(ctrl, lambda: ctrl.phase is Phase.ABILITY)
    ctrl.click_card(1, 0)
    assert ctrl.q_selection == (1, 0)
    ctrl.click_card(2, 3)
    assert g.players[1].hand[0].points == 8
    assert ctrl.phase is Phase.END_OF_TURN


def test_valete_do_humano_revela_a_carta(ctrl):
    g = ctrl.game
    quiet_bots(ctrl)
    g.draw_pile.append(card("JD"))
    ctrl.click_draw_pile()
    ctrl.click_discard_pile()
    assert run_until(ctrl, lambda: ctrl.phase is Phase.ABILITY)
    ctrl.click_card(2, 1)
    assert ctrl.visible_card(2, 1) is not None


def test_bots_jogam_sozinhos_ate_o_fim():
    """O humano joga de forma simples e a partida inteira precisa terminar."""
    c = GameController(num_bots=3, seed=11)
    c.update(DT)
    c.click_card(HUMAN_ID, 0)
    run(c, INITIAL_PEEK_SECONDS + 0.1)
    turns = 0
    for _ in range(int(900 / DT)):
        g = c.game
        if g.phase is Phase.GAME_OVER:
            break
        if g.current == HUMAN_ID:
            if g.phase is Phase.DRAW:
                c.click_draw_pile()
            elif g.phase is Phase.DECIDE:
                c.click_discard_pile()
            elif g.phase is Phase.END_OF_TURN:
                turns += 1
                c.press_button("call_end" if turns >= 5 else "end_turn")
        if g.phase is Phase.GIVE_CARD and g.pending_give[0] == HUMAN_ID:
            c.click_card(HUMAN_ID, g.players[HUMAN_ID].filled_slots[0])
        if c.game.current_ability and c.game.current_ability.player_id == HUMAN_ID:
            c.press_button("skip")
        c.update(DT)
    assert c.game.phase is Phase.GAME_OVER
    assert c.log                                  # o histórico foi preenchido
