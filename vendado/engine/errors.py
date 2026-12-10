"""
Erros do motor de regras.

Sempre que alguém tentar uma ação proibida (ex.: comprar fora do seu turno),
o motor lança um RuleError. A interface pode capturar esse erro e mostrar
uma mensagem amigável, sem quebrar o jogo.
"""


class RuleError(Exception):
    """Ação inválida segundo as regras do Vendado."""
