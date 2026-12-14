"""
Testes do fluxo da partida.

Técnica usada: "armamos" a mesa manualmente (definindo mãos e monte) para
testar uma situação exata, em vez de depender da sorte do embaralhamento.
Lembrete: o monte é uma lista e compramos do FINAL dela (pop()).
"""

import random

import pytest
from conftest import card, hand, started_game

from vendado.engine import EventType, Game, Phase, Rank, RuleError


# ---------------------------------------------------------------- preparação
def test_distribuicao_e_espiada_inicial():
    g = Game(["Ana", "Bia", "Caio"], seed=42)
    assert all(p.card_count == 4 for p in g.players)
    assert len(g.draw_pile) == 52 - 12
    assert g.phase is Phase.INITIAL_PEEK

    g.initial_peek(0, 2)
    with pytest.raises(RuleError):
        g.initial_peek(0, 1)          # só pode espiar 1 vez
    g.initial_peek(1, 0)
    g.initial_peek(2, 3)
    assert g.phase is Phase.DRAW and g.current == 0


def test_espiada_inicial_e_privada():
    g = Game(["Ana", "Bia"], seed=1)
    g.initial_peek(0, 0)
    assert any(e.type is EventType.INITIAL_PEEK for e in g.events_for(0))
    assert not any(e.type is EventType.INITIAL_PEEK for e in g.events_for(1))


# ---------------------------------------------------------------- turno básico
def test_descarte_direto(game3):
    drawn = game3.draw(0)
    assert game3.phase is Phase.DECIDE
    game3.discard_drawn(0)
    assert game3.top_card == drawn
    assert game3.phase is Phase.REACTION


def test_descarte_por_troca(game3):
    old = game3.players[0].hand[1]
    drawn = game3.draw(0)
    game3.swap_with_hand(0, 1)
    assert game3.players[0].hand[1] == drawn
    assert game3.top_card == old


def test_nao_pode_comprar_fora_do_turno(game3):
    with pytest.raises(RuleError):
        game3.draw(1)


def test_turno_completo_passa_a_vez(game3):
    _discard(game3, 0, card("5C"))  # carta sem habilidade, para não abrir fase de J/Q
    game3.close_reaction()
    assert game3.phase is Phase.END_OF_TURN
    game3.end_turn(0)
    assert game3.current == 1 and game3.phase is Phase.DRAW


# ---------------------------------------------------------------- interceptação
def _discard(game, player_id, c):
    """Atalho: faz o jogador comprar `c` e descartá-la diretamente."""
    game.draw_pile.append(c)
    game.draw(player_id)
    game.discard_drawn(player_id)


def test_interceptacao_certa_com_varias_cartas(game3):
    game3.players[1].hand = hand("7H", "2C", "7S", "9D")
    _discard(game3, 0, card("7D"))
    serial = game3.reaction_serial
    assert game3.intercept(1, [0, 2]) == [True, True]
    assert game3.players[1].card_count == 2
    assert [str(c) for c in game3.players[1].hand] == ["2♣", "9♦"]  # sem buracos
    assert game3.top_card.rank is Rank.SEVEN
    assert game3.reaction_serial > serial            # janela reiniciada


def test_interceptacao_sem_auto_reajuste_mantem_buraco():
    g = Game(["A", "B"], seed=1, auto_compact=False)
    for p in g.players:
        g.initial_peek(p.id, 0)
    g.players[1].hand = hand("7H", "2C", "7S", "9D")
    _discard(g, 0, card("7D"))
    assert g.intercept(1, [0, 2]) == [True, True]
    assert g.players[1].hand[0] is None
    assert g.players[1].hand[2] is None
    assert str(g.players[1].hand[1]) == "2♣"


def test_interceptacao_errada_gera_penalidade(game3):
    game3.players[1].hand = hand("7H", "2C", "3S", "9D")
    _discard(game3, 0, card("5D"))
    top = game3.top_card
    assert game3.intercept(1, [1]) == [False]
    assert game3.players[1].hand[1] is not None      # carta errada voltou ao lugar
    assert game3.players[1].card_count == 5          # +1 de penalidade
    assert game3.top_card == top                     # topo não mudou


# ---------------------------------------------------------------- roubo
def test_roubo_certo_e_entrega(game3):
    game3.players[1].hand = hand("AH", "2C", "3S", "4D")
    game3.players[2].hand = hand("8H", "9C", "10S", "8D")
    _discard(game3, 0, card("8C"))

    assert game3.steal(1, 2, 3) is True
    assert game3.phase is Phase.GIVE_CARD
    game3.give_card(1, 0)                            # entrega o Ás
    assert game3.players[1].card_count == 3          # ladrão diminui 1
    assert game3.players[2].card_count == 4          # alvo mantém
    assert game3.players[2].hand[3].rank is Rank.ACE
    assert game3.phase is Phase.REACTION


def test_roubo_errado(game3):
    game3.players[2].hand = hand("8H", "9C", "10S", "8D")
    _discard(game3, 0, card("8C"))
    assert game3.steal(1, 2, 1) is False
    assert game3.players[2].card_count == 4
    assert game3.players[1].card_count == 5


def test_nao_pode_roubar_de_si_mesmo(game3):
    _discard(game3, 0, card("8C"))
    with pytest.raises(RuleError):
        game3.steal(1, 1, 0)


# ---------------------------------------------------------------- habilidades
def test_ordem_de_resolucao_dos_valetes(game3):
    """Exemplo das regras: A joga 2 J, B intercepta, C rouba -> 2, 1, 1 espiadas."""
    game3.players[0].hand = hand("JH", "2C", "3S", "4D")
    game3.players[1].hand = hand("JS", "2H", "3D", "4C")
    game3.players[2].hand = hand("5H", "6C", "7S", "8D")

    _discard(game3, 0, card("JD"))          # J0 descarta um J...
    game3.intercept(0, [0])                 # ...e intercepta o outro (2 J de uma vez)
    game3.intercept(1, [0])                 # J1 intercepta
    game3.players[0].hand[1] = card("JC")   # arma um J na mão do J0 para o J2 roubar
    game3.steal(2, 0, 1)
    game3.give_card(2, 0)
    game3.close_reaction()

    order = []
    while game3.phase is Phase.ABILITY:
        ab = game3.current_ability
        assert ab.rank is Rank.JACK
        order.append(ab.player_id)
        game3.use_peek(ab.player_id, 2, game3.players[2].filled_slots[0])
    assert order == [0, 0, 1, 2]


def test_espiada_do_valete_e_privada(game3):
    game3.players[2].hand = hand("5H", "6C", "7S", "8D")
    _discard(game3, 0, card("JD"))
    game3.close_reaction()
    seen = game3.use_peek(0, 2, 1)
    assert str(seen) == "6♣"
    assert any(e.type is EventType.PEEK_RESULT for e in game3.events_for(0))
    assert not any(e.type is EventType.PEEK_RESULT for e in game3.events_for(1))


def test_dama_troca_cartas_de_dois_oponentes(game3):
    game3.players[1].hand = hand("AH", "2C", "3S", "4D")
    game3.players[2].hand = hand("5H", "6C", "7S", "8D")
    _discard(game3, 0, card("QD"))
    game3.close_reaction()
    game3.use_swap(0, (1, 0), (2, 3))
    assert game3.players[1].hand[0].rank is Rank.EIGHT
    assert game3.players[2].hand[3].rank is Rank.ACE
    assert game3.phase is Phase.END_OF_TURN


def test_habilidade_pode_ser_pulada(game3):
    _discard(game3, 0, card("QD"))
    game3.close_reaction()
    game3.skip_ability(0)
    assert game3.phase is Phase.END_OF_TURN


# ---------------------------------------------------------------- fim de jogo
def _play_simple_turn(game, extra_card="5C"):
    pid = game.current
    _discard(game, pid, card(extra_card))
    game.close_reaction()
    return pid


def test_pedido_de_encerramento_da_ultimo_turno_aos_demais(game3):
    game3.players[0].hand = hand("AH")
    game3.players[1].hand = hand("KH", "QH")
    game3.players[2].hand = hand("9H", "9C")

    _play_simple_turn(game3)
    game3.call_end(0)
    assert game3.current == 1
    _play_simple_turn(game3)                 # último turno do J1 (sem botão de fim)
    assert game3.current == 2
    _play_simple_turn(game3)                 # último turno do J2 -> acaba
    assert game3.phase is Phase.GAME_OVER
    assert game3.result.winner_ids == (0,)
    assert game3.result.caller_succeeded


def test_mao_vazia_vence_imediatamente():
    g = started_game(2)
    g.players[1].hand = hand("7H")
    g.players[0].hand = hand("KH", "QH", "JH", "10H")
    _discard(g, 0, card("7C"))
    g.intercept(1, [0])
    assert g.phase is Phase.GAME_OVER
    assert g.result.winner_ids == (1,)
    assert g.result.loser_ids == (0,)


def test_monte_vazio_reembaralha_mantendo_topo(game3):
    game3.discard_pile = hand("2H", "3H", "4H")
    top = game3.discard_pile[-1]
    game3.draw_pile = []
    game3.draw(0)
    assert game3.discard_pile == [top]
    assert len(game3.draw_pile) == 1         # 3 cartas - topo - 1 comprada


def test_monte_reembaralha_imediatamente_ao_comprar_ultima_carta(game3):
    game3.discard_pile = hand("2H", "3H", "4H")
    top = game3.discard_pile[-1]
    game3.draw_pile = hand("5S")
    drawn = game3.draw(0)
    assert str(drawn) == "5♠"
    assert game3.discard_pile == [top]
    assert len(game3.draw_pile) == 2         # reembaralhou logo após esvaziar


# ---------------------------------------------------------------- teste de estresse
@pytest.mark.parametrize("seed", range(40))
def test_partidas_aleatorias_nunca_quebram(seed):
    """
    Joga partidas inteiras com ações aleatórias (inclusive erradas de propósito)
    e verifica que nenhuma carta some ou duplica e que o jogo sempre termina.
    """
    rng = random.Random(seed)
    num_players = rng.randint(2, 6)
    g = Game([f"J{i}" for i in range(num_players)], seed=seed)
    total = g.total_cards()

    for p in g.players:
        g.initial_peek(p.id, rng.choice(p.filled_slots))

    for _ in range(5_000):
        if g.phase is Phase.GAME_OVER:
            break
        pid = g.current
        if g.phase is Phase.DRAW:
            g.draw(pid)
        elif g.phase is Phase.DECIDE:
            if rng.random() < 0.5:
                g.discard_drawn(pid)
            else:
                g.swap_with_hand(pid, rng.choice(g.current_player.filled_slots))
        elif g.phase is Phase.REACTION:
            roll = rng.random()
            actor = rng.choice([p for p in g.players if not p.is_out])
            if roll < 0.15:
                g.intercept(actor.id, [rng.choice(actor.filled_slots)])
            elif roll < 0.25:
                targets = [p for p in g.players if p.id != actor.id and not p.is_out]
                if targets:
                    t = rng.choice(targets)
                    g.steal(actor.id, t.id, rng.choice(t.filled_slots))
            else:
                g.close_reaction()
        elif g.phase is Phase.GIVE_CARD:
            thief = g.players[g.pending_give[0]]
            g.give_card(thief.id, rng.choice(thief.filled_slots))
        elif g.phase is Phase.ABILITY:
            ab = g.current_ability
            alive = [p for p in g.players if not p.is_out]
            if ab.rank is Rank.JACK:
                t = rng.choice(alive)
                g.use_peek(ab.player_id, t.id, rng.choice(t.filled_slots))
            else:
                positions = [(p.id, s) for p in alive for s in p.filled_slots]
                if len(positions) >= 2:
                    a, b = rng.sample(positions, 2)
                    g.use_swap(ab.player_id, a, b)
                else:
                    g.skip_ability(ab.player_id)
        elif g.phase is Phase.END_OF_TURN:
            if rng.random() < 0.1:
                g.call_end(pid)
            else:
                g.end_turn(pid)

        assert g.total_cards() == total      # conservação das cartas

    assert g.phase is Phase.GAME_OVER
    assert g.result is not None and g.result.winner_ids
