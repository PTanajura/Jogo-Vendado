"""Testes das três dificuldades de bot (Fácil, Médio e Difícil) e memória limitada."""

import random

import pytest
from conftest import card, hand, started_game

from vendado.bots import BotMemory, EasyBot, HardBot, MediumBot, create_bot
from vendado.engine import Game, Phase, Rank
from vendado.engine.game import PendingAbility


def _discard(game, pid, c):
    game.draw_pile.append(c)
    game.draw(pid)
    game.discard_drawn(pid)


def test_fabrica_de_bots():
    assert isinstance(create_bot("facil", 1), EasyBot)
    assert isinstance(create_bot("medio", 1), MediumBot)
    assert isinstance(create_bot("dificil", 1), HardBot)


def test_memoria_curta_lembra_apenas_ultimas_cartas():
    g = started_game(2)
    mem = BotMemory(1, max_items=3)
    mem.observe(g)
    # Simula ver 4 cartas diferentes em sequência.
    for i, text in enumerate(("2H", "3C", "4S", "5D")):
        g.players[0].hand[i] = card(text)
        mem._remember((0, i), g.players[0].hand[i])
    assert len(mem.known) == 3
    assert (0, 0) not in mem.known              # a mais antiga foi esquecida
    assert {(0, 1), (0, 2), (0, 3)} == set(mem.known)


def test_memoria_pode_esquecer_quando_outro_usa_dama():
    g = started_game(3)
    mem = BotMemory(1, forget_on_other_swap=1.0, rng=random.Random(1))
    mem.observe(g)
    _discard(g, 0, card("QD"))
    g.close_reaction()
    g.use_swap(0, (1, 0), (2, 0))
    mem.observe(g)
    assert (2, 0) not in mem.known              # esqueceu a carta movida pelo outro


def test_bot_medio_organiza_mao_com_dama_e_nao_desperdica():
    g = started_game(2)
    # Mão conhecida fora de ordem: [9, 2, 7, 1] -> 1 troca para ficar decrescente/crescente.
    g.players[1].hand = hand("9H", "2C", "7S", "AD")
    bot = MediumBot(1, random.Random(1))
    bot.observe(g)
    for s, c in enumerate(g.players[1].hand):
        bot.memory.known[(1, s)] = c

    g.ability_queue.append(PendingAbility(1, Rank.QUEEN))
    g.phase = Phase.ABILITY
    choice = bot.choose_ability(g)
    assert choice[0] == "swap"
    assert choice[1][0] == 1 and choice[2][0] == 1  # troca dentro da própria mão para ordenar

    # Mão já ordenada [1, 2, 7, 9]: não pula — usa a Dama com a mesa!
    g.players[1].hand = hand("AH", "2C", "7S", "9D")
    for s, c in enumerate(g.players[1].hand):
        bot.memory.known[(1, s)] = c
    choice2 = bot.choose_ability(g)
    assert choice2[0] == "swap"


def test_bot_medio_pede_fim_com_todas_cartas_ate_5():
    g = started_game(2)
    g.players[1].hand = hand("5H", "2C", "3S", "4D")
    bot = MediumBot(1, random.Random(2))
    bot.observe(g)
    for s, c in enumerate(g.players[1].hand):
        bot.memory.known[(1, s)] = c
    assert bot.wants_to_end(g) is True

    g.players[1].hand[0] = card("6H")
    bot.memory.known[(1, 0)] = g.players[1].hand[0]
    assert bot.wants_to_end(g) is False


def test_bot_dificil_pede_fim_com_mao_forte():
    g = started_game(2)
    bot = HardBot(1, random.Random(3))
    bot.observe(g)

    # Soma <= 4: pede o fim mesmo que o oponente tenha menos cartas.
    g.players[0].hand = hand("AH", "2C")
    g.players[1].hand = hand("KS", "KC", "AD", "2H")  # soma = 3
    for s, c in enumerate(g.players[1].hand):
        bot.memory.known[(1, s)] = c
    assert bot.wants_to_end(g) is True

    # Soma = 9 (> 4) com todas <= 3, mas oponente tem menos cartas -> espera.
    g.players[1].hand = hand("3S", "3C", "3D")        # 3 cartas, oponente tem 2
    bot.memory.known.clear()
    for s, c in enumerate(g.players[1].hand):
        bot.memory.known[(1, s)] = c
    assert bot.wants_to_end(g) is False

    # Oponente também tem 3 cartas e bot tem todas <= 3 -> pede o fim!
    g.players[0].hand = hand("10H", "JC", "QS")
    assert bot.wants_to_end(g) is True


def test_bot_dificil_coleciona_pares_e_nunca_chuta_roubo():
    g = started_game(2)
    g.players[1].hand = hand("5H", "2C", "8S", "9D")
    bot = HardBot(1, random.Random(7))
    bot.observe(g)
    for s, c in enumerate(g.players[1].hand):
        bot.memory.known[(1, s)] = c

    # Compra um 5 (faz par com 5H na pos 0) -> troca pela pior carta isolada (9D na pos 3).
    g.draw_pile.append(card("5C"))
    bot.observe(g)
    g.draw(0)
    g.discard_drawn(0)
    g.close_reaction()
    g.end_turn(0)
    g.draw_pile.append(card("5S"))
    g.draw(1)
    bot.observe(g)
    assert bot.choose_decide(g) == 3

    # Na reação com carta que não tem (10), nunca chuta roubo às cegas no oponente.
    g.discard_drawn(1)
    g.close_reaction()
    g.end_turn(1)
    g.draw_pile.append(card("10H"))
    g.draw(0)
    g.discard_drawn(0)
    bot.observe(g)
    for _ in range(20):
        assert bot.choose_reaction(g) is None


@pytest.mark.parametrize("difficulty", ["facil", "medio", "dificil"])
def test_partidas_completas_com_cada_dificuldade(difficulty):
    """Garante que os bots de cada nível jogam partidas inteiras sem travar."""
    rng = random.Random(42)
    g = Game(["B0", "B1", "B2"], seed=42)
    bots = [create_bot(difficulty, i, random.Random(rng.random())) for i in range(3)]
    for p, bot in zip(g.players, bots):
        bot.observe(g)
        g.initial_peek(p.id, bot.choose_initial_peek(g))

    for _ in range(800):
        if g.phase is Phase.GAME_OVER:
            break
        if g.phase is Phase.DRAW:
            g.draw(g.current)
        elif g.phase is Phase.DECIDE:
            b = bots[g.current]
            b.observe(g)
            slot = b.choose_decide(g)
            g.discard_drawn(g.current) if slot is None else g.swap_with_hand(g.current, slot)
        elif g.phase is Phase.REACTION:
            g.close_reaction()
        elif g.phase is Phase.GIVE_CARD:
            pid = g.pending_give[0]
            bots[pid].observe(g)
            g.give_card(pid, bots[pid].choose_give(g))
        elif g.phase is Phase.ABILITY:
            ab = g.current_ability
            b = bots[ab.player_id]
            b.observe(g)
            ch = b.choose_ability(g)
            if ch[0] == "peek":
                g.use_peek(ab.player_id, ch[1], ch[2])
            elif ch[0] == "swap":
                g.use_swap(ab.player_id, ch[1], ch[2])
            else:
                g.skip_ability(ab.player_id)
        elif g.phase is Phase.END_OF_TURN:
            b = bots[g.current]
            b.observe(g)
            g.call_end(g.current) if b.wants_to_end(g) else g.end_turn(g.current)
    assert g.total_cards() == 52
