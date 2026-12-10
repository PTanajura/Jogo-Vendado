"""
Vendado - jogo de cartas de memória e blefe.

Organização do pacote:
    vendado/config.py   -> constantes e configurações gerais do jogo
    vendado/engine/     -> MOTOR DE REGRAS (Python puro, sem interface gráfica)
    vendado/bots/       -> jogadores controlados pelo computador (fácil/médio/difícil)
    vendado/ui/         -> interface gráfica (Pygame) - próxima etapa

Por que separar o motor da interface?
    O motor só sabe as REGRAS. Ele não sabe desenhar nada nem quanto tempo passou.
    Isso permite reaproveitar o mesmo motor na versão solo, nos testes automáticos,
    nos bots e, no futuro, num servidor multiplayer.
"""

__version__ = "0.1.0"
