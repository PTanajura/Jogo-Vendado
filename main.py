"""
Ponto de entrada do Vendado.

Por enquanto, como a interface gráfica ainda não existe, este arquivo faz uma
pequena demonstração em texto: cria uma mesa, distribui as cartas e mostra
o estado inicial. Execute com:   python main.py
"""

import sys

from vendado import __version__
from vendado.engine import Game

# Garante que os símbolos dos naipes (♠ ♥ ♦ ♣) apareçam corretamente no Windows.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main() -> None:
    game = Game(["Você", "Bot Ana", "Bot Beto", "Bot Caio"])
    print(f"=== VENDADO v{__version__} ===")
    print(f"Jogadores: {len(game.players)} | Baralhos: {game.num_decks} | "
          f"Cartas no monte: {len(game.draw_pile)}\n")

    for p in game.players:
        hidden = " ".join("[?]" for _ in p.hand)  # cartas viradas para baixo
        print(f"{p.name:<10} {hidden}")

    # Espiada inicial do humano (posição 0) só para demonstrar o motor.
    card = game.initial_peek(0, 0)
    print(f"\nVocê espiou sua carta da posição 0: {card} ({card.points} pts)")
    print("\nA interface gráfica (Pygame) será construída na próxima etapa.")


if __name__ == "__main__":
    main()
