"""
Bots (jogadores controlados pelo computador).

    base.py    -> contrato que todo bot segue (as "perguntas" do controlador)
    memory.py  -> memória do bot (o que ele sabe sobre cada posição)
    simple.py  -> bot provisório, usado enquanto o bot médio não fica pronto
    (próximas features: medium.py, easy.py, hard.py)

Regra de ouro: um bot só pode usar informações que ele VERIA numa mesa real.
Por isso ele aprende apenas através de game.events_for(id_do_bot).
"""

from vendado.bots.base import Bot
from vendado.bots.memory import BotMemory
from vendado.bots.simple import SimpleBot

__all__ = ["Bot", "BotMemory", "SimpleBot"]
