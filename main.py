"""
Ponto de entrada do Vendado.

Execute com:   python main.py
"""

import asyncio

# O import de `pygame` aqui é obrigatório para o pygbag (versão web)
# detectar e carregar o Pygame em WebAssembly antes de iniciar o jogo.
import pygame  # noqa: F401

from vendado.ui.app import App


async def main() -> None:
    await App().run()


if __name__ == "__main__":
    asyncio.run(main())
