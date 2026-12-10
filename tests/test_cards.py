"""Testes de cartas, baralho e configuração."""

from conftest import card

from vendado.config import recommended_decks
from vendado.engine.deck import build_deck


def test_pontuacao_das_cartas():
    assert card("KS").points == 0    # K preto
    assert card("KC").points == 0
    assert card("KH").points == 13   # K vermelho
    assert card("KD").points == 13
    assert card("AH").points == 1
    assert card("7C").points == 7
    assert card("10D").points == 10
    assert card("JS").points == 13
    assert card("QH").points == 13


def test_comparacao_por_rank_ignora_cor_e_naipe():
    assert card("KS").matches(card("KH"))      # K preto combina com K vermelho
    assert card("7C").matches(card("7D"))
    assert not card("JS").matches(card("QS"))  # J e Q valem 13, mas são ranks diferentes


def test_habilidades():
    assert card("JH").has_ability and card("QS").has_ability
    assert not card("KH").has_ability


def test_baralho_tem_52_cartas_com_ids_unicos():
    cards = build_deck(2)
    assert len(cards) == 104
    assert len({c.id for c in cards}) == 104


def test_sugestao_de_baralhos():
    assert recommended_decks(2) == 1
    assert recommended_decks(4) == 1
    assert recommended_decks(5) == 2
    assert recommended_decks(8) == 2
    assert recommended_decks(9) == 3
    assert recommended_decks(12) == 3
    # Mão grande força mais baralhos: 4 jogadores x 8 cartas = 32 > 26 (metade de 52)
    assert recommended_decks(4, hand_size=8) == 2
