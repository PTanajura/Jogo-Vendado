"""Testes da memória dos bots: o bot só sabe o que poderia ver numa mesa real."""

from conftest import card, hand, started_game

from vendado.bots import BotMemory, SimpleBot
from vendado.engine import Game, Phase


def _discard(game, pid, c):
    game.draw_pile.append(c)
    game.draw(pid)
    game.discard_drawn(pid)


def test_lembra_da_espiada_inicial_e_nao_ve_a_dos_outros():
    g = Game(["A", "B"], seed=3)
    g.initial_peek(0, 1)
    g.initial_peek(1, 2)
    mem = BotMemory(1)
    mem.observe(g)
    assert set(mem.known) == {(1, 2)}          # só a própria espiada


def test_lembra_da_carta_que_colocou_na_mao():
    g = started_game(2)
    mem = BotMemory(0)
    g.draw_pile.append(card("3H"))
    g.draw(0)
    g.swap_with_hand(0, 2)
    mem.observe(g)
    assert str(mem.known[(0, 2)]) == "3♥"


def test_esquece_posicao_trocada_por_outro_jogador():
    g = started_game(2)
    mem = BotMemory(1)
    mem.known[(0, 1)] = g.players[0].hand[1]
    g.draw(0)
    g.swap_with_hand(0, 1)
    mem.observe(g)
    assert (0, 1) not in mem.known


def test_dama_move_as_lembrancas():
    g = started_game(3)
    g.players[1].hand = hand("AH", "2C", "3S", "4D")
    g.players[2].hand = hand("5H", "6C", "7S", "8D")
    mem = BotMemory(1)
    mem.observe(g)
    mem.known[(1, 0)] = g.players[1].hand[0]   # o bot 1 sabe que tem um Ás na posição 0
    _discard(g, 0, card("QD"))
    g.close_reaction()
    g.use_swap(0, (1, 0), (2, 3))
    mem.observe(g)
    assert (1, 0) not in mem.known
    assert mem.known[(2, 3)].points == 1       # o Ás foi parar com o jogador 2


def test_erro_de_interceptacao_revela_para_todos():
    g = started_game(3)
    g.players[1].hand = hand("9H", "2C", "3S", "4D")
    _discard(g, 0, card("5D"))
    g.intercept(1, [0])
    mem = BotMemory(2)
    mem.observe(g)
    assert str(mem.known[(1, 0)]) == "9♥"


def test_entrega_do_roubo_acompanha_a_carta():
    g = started_game(3)
    g.players[1].hand = hand("KH", "2C", "3S", "4D")
    g.players[2].hand = hand("8H", "9C", "10S", "8D")
    mem = BotMemory(1)
    mem.observe(g)
    mem.known[(1, 0)] = g.players[1].hand[0]
    _discard(g, 0, card("8C"))
    g.steal(1, 2, 0)
    g.give_card(1, 0)
    mem.observe(g)
    assert (1, 0) not in mem.known
    assert str(mem.known[(2, 0)]) == "K♥"


def test_bot_simples_intercepta_carta_conhecida():
    g = started_game(2)
    g.players[1].hand = hand("7H", "2C", "3S", "4D")
    bot = SimpleBot(1)
    bot.observe(g)                                  # lê os eventos antigos primeiro
    bot.memory.known[(1, 0)] = g.players[1].hand[0]
    _discard(g, 0, card("7C"))
    bot.observe(g)
    assert bot.choose_reaction(g) == ("intercept", [0])
    assert g.phase is Phase.REACTION


def test_memoria_acompanha_deslocamento_apos_interceptacao():
    g = started_game(2)
    g.players[1].hand = hand("7H", "9C", "3S", "4D")
    mem = BotMemory(1)
    mem.observe(g)
    mem.known[(1, 1)] = g.players[1].hand[1]        # sabe o 9C na posição 1
    _discard(g, 0, card("7C"))
    g.intercept(1, [0])                             # remove a posição 0 -> 9C desliza para 0
    mem.observe(g)
    assert str(mem.known[(1, 0)]) == "9♣"
    assert (1, 1) not in mem.known


def test_memoria_sem_auto_reajuste_nao_desloca():
    g = Game(["A", "B"], seed=1, auto_compact=False)
    for p in g.players:
        g.initial_peek(p.id, 0)
    g.players[1].hand = hand("7H", "9C", "3S", "4D")
    mem = BotMemory(1)
    mem.observe(g)
    mem.known[(1, 1)] = g.players[1].hand[1]
    _discard(g, 0, card("7C"))
    g.intercept(1, [0])
    mem.observe(g)
    assert str(mem.known[(1, 1)]) == "9♣"
    assert (1, 0) not in mem.known


def test_bot_usa_q_para_carta_menor_e_j_nos_oponentes():
    g = started_game(2)
    g.players[0].hand = hand("4H", "8C", "9S", "10D")
    g.players[1].hand = hand("5H", "2C", "3S", "6D")
    bot = SimpleBot(1)
    bot.observe(g)
    # Bot conhece toda a própria mão e conhece o 4H do oponente (menor que o 6D dele).
    for s, c in enumerate(g.players[1].hand):
        bot.memory.known[(1, s)] = c
    bot.memory.known[(0, 0)] = g.players[0].hand[0]

    _discard(g, 0, card("5C"))
    g.close_reaction()
    g.end_turn(0)

    _discard(g, 1, card("JD"))
    g.close_reaction()
    choice_j = bot.choose_ability(g)
    assert choice_j[0] == "peek" and choice_j[1] == 0  # espia oponente pois já conhece a própria mão
    g.skip_ability(1)
    g.end_turn(1)

    _discard(g, 0, card("QD"))
    g.ability_queue.clear()
    from vendado.engine import Rank
    from vendado.engine.game import PendingAbility
    g.ability_queue.append(PendingAbility(1, Rank.QUEEN))
    g.close_reaction()
    choice_q = bot.choose_ability(g)
    assert choice_q == ("swap", (1, 3), (0, 0))     # troca seu 6D pelo 4H do oponente
