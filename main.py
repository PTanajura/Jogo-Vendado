"""
Ponto de entrada do Vendado.

Execute com:   python main.py
"""

import asyncio

from vendado.ui.app import App


async def main() -> None:
    await App().run()


if __name__ == "__main__":
    asyncio.run(main())
