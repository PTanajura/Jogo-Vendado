"""
Bots (jogadores controlados pelo computador).

Planejamento:
    - memory.py  -> memória do bot (o que ele sabe sobre cada posição de cada mão)
    - medium.py  -> bot nível MÉDIO (primeiro a ser implementado)
    - easy.py / hard.py -> próximas etapas

Regra de ouro: um bot só pode usar informações que ele VERIA numa mesa real.
Por isso ele aprende apenas através de game.events_for(id_do_bot).
"""
