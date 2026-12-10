"""Testes de pontuação, regra de risco e desempates (seção 7)."""

from conftest import hand

from vendado.engine import Player, decide_result


def make_players(*hands):
    return [Player(i, f"J{i}", list(h)) for i, h in enumerate(hands)]


def test_quem_pediu_fim_vence_com_menor_pontuacao_isolada():
    ps = make_players(hand("AH", "2C"), hand("5H", "5C"), hand("KH"))
    r = decide_result(ps, end_caller_id=0, empty_hand_winner_ids=[])
    assert r.winner_ids == (0,) and r.caller_succeeded


def test_quem_pediu_fim_perde_se_empatar():
    ps = make_players(hand("3H"), hand("AH", "2C"), hand("10H"))
    r = decide_result(ps, end_caller_id=0, empty_hand_winner_ids=[])
    assert not r.caller_succeeded
    assert r.winner_ids == (1,)
    assert r.loser_ids == (0,)


def test_desempate_a_menos_cartas():
    # J0 pede fim e perde; J1 e J2 empatam em 6 pontos, J2 tem menos cartas.
    ps = make_players(hand("10H"), hand("AH", "2C", "3D"), hand("2H", "4C"))
    r = decide_result(ps, end_caller_id=0, empty_hand_winner_ids=[])
    assert r.winner_ids == (2,)


def test_desempate_b_menor_carta():
    # Exemplo das regras: mão com 1 e 4 vence mão com 2 e 3.
    ps = make_players(hand("10H"), hand("2H", "3C"), hand("AH", "4C"))
    r = decide_result(ps, end_caller_id=0, empty_hand_winner_ids=[])
    assert r.winner_ids == (2,)


def test_desempate_c_empate_absoluto():
    ps = make_players(hand("10H"), hand("2H", "3C"), hand("2D", "3S"))
    r = decide_result(ps, end_caller_id=0, empty_hand_winner_ids=[])
    assert set(r.winner_ids) == {1, 2}


def test_k_preto_vale_zero_no_desempate():
    # KS (0) + 5 = 5 pontos vs AH + 4 = 5 pontos -> KS tem a menor carta.
    ps = make_players(hand("10H"), hand("AH", "4C"), hand("KS", "5C"))
    r = decide_result(ps, end_caller_id=0, empty_hand_winner_ids=[])
    assert r.winner_ids == (2,)


def test_mao_vazia_vence():
    ps = make_players([], hand("AH"), hand("KH", "QH"))
    r = decide_result(ps, end_caller_id=None, empty_hand_winner_ids=[0])
    assert r.winner_ids == (0,)
    assert r.loser_ids == (2,)
