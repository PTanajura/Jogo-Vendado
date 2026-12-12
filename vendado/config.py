"""
Configurações gerais do Vendado.

Deixar números "mágicos" num único arquivo facilita ajustar o jogo depois
(por exemplo, mudar o tempo da janela de reação) sem caçar valores no código.
"""

import math

# --- Jogadores e mão -------------------------------------------------------
MIN_PLAYERS = 2            # menor mesa possível
MAX_PLAYERS = 12           # limite prático (3 baralhos)
MIN_HAND_SIZE = 4          # regra 4.1: mínimo (e padrão) de 4 cartas
DEFAULT_HAND_SIZE = 4

# --- Baralho ---------------------------------------------------------------
CARDS_PER_DECK = 52        # baralho comum, sem coringas
PLAYERS_PER_DECK = 4       # 1 baralho a cada 4 jogadores

# Fração máxima do baralho que pode ir para as mãos na distribuição.
# Garante que sobre um Monte de Compras confortável para a partida.
MAX_DEALT_FRACTION = 0.5

# --- Tempo -----------------------------------------------------------------
# Janela (em segundos) para Interceptações e Roubos após uma carta ir ao descarte.
# Obs.: o MOTOR não conta tempo; quem controla o relógio é a interface/controlador.
REACTION_WINDOW_SECONDS = 5.0


def recommended_decks(num_players: int, hand_size: int = DEFAULT_HAND_SIZE) -> int:
    """
    Sugere quantos baralhos usar.

    Regra base: 1 baralho a cada 4 jogadores (1-4 -> 1, 5-8 -> 2, 9-12 -> 3).
    Ajuste extra: se a mão for grande, adiciona baralhos até que no máximo
    50% das cartas sejam distribuídas (para o monte não acabar rápido demais).
    """
    decks = math.ceil(num_players / PLAYERS_PER_DECK)
    while num_players * hand_size > decks * CARDS_PER_DECK * MAX_DEALT_FRACTION:
        decks += 1
    return decks
