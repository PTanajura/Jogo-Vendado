"""
Pontuação, vencedores e desempate (seção 7 das regras).

Ideia central: cada mão é transformada numa "chave de comparação" (uma tupla).
Em Python, tuplas são comparadas elemento a elemento, da esquerda para a direita:
    (10, 2, (1, 9)) < (10, 2, (2, 8))   -> True, porque 1 < 2
Isso implementa automaticamente os critérios de desempate na ordem certa:
    1º menor soma de pontos
    2º menor quantidade de cartas          (critério a)
    3º menores cartas comparadas em ordem   (critério b)
    chaves idênticas = empate absoluto      (critério c)
"""

from __future__ import annotations

from dataclasses import dataclass

from vendado.engine.player import Player


def hand_key(player: Player) -> tuple[int, int, tuple[int, ...]]:
    """Chave de comparação da mão: quanto MENOR, MELHOR."""
    values = tuple(sorted(c.points for c in player.cards))
    return (player.score, player.card_count, values)


@dataclass(frozen=True)
class MatchResult:
    winner_ids: tuple[int, ...]
    loser_ids: tuple[int, ...]
    scores: dict[int, int]
    reason: str                       # "empty_hand", "end_call" ou "last_player"
    end_caller_id: int | None = None
    caller_succeeded: bool | None = None  # o pedido de encerramento deu certo?


def _best(players: list[Player]) -> tuple[int, ...]:
    """Ids de quem tem a melhor (menor) chave. Mais de um = empate absoluto."""
    best_key = min(hand_key(p) for p in players)
    return tuple(p.id for p in players if hand_key(p) == best_key)


def _worst(players: list[Player]) -> tuple[int, ...]:
    """Ids de quem tem a pior (maior) chave."""
    if not players:
        return ()
    worst_key = max(hand_key(p) for p in players)
    return tuple(p.id for p in players if hand_key(p) == worst_key)


def decide_result(
    players: list[Player],
    end_caller_id: int | None,
    empty_hand_winner_ids: list[int],
) -> MatchResult:
    """Calcula vencedores e perdedores ao fim da partida."""
    scores = {p.id: p.score for p in players}

    # --- Condição 2: alguém esvaziou a mão -> o PRIMEIRO a esvaziar vence.
    if empty_hand_winner_ids:
        winner = empty_hand_winner_ids[0]
        # O perdedor é a pior mão entre quem ainda tem cartas.
        remaining = [p for p in players if not p.is_out]
        return MatchResult(
            winner_ids=(winner,),
            loser_ids=_worst(remaining),
            scores=scores,
            reason="empty_hand",
            end_caller_id=end_caller_id,
        )

    # --- Condição 1: pedido de encerramento.
    if end_caller_id is not None:
        caller = next(p for p in players if p.id == end_caller_id)
        others = [p for p in players if p.id != end_caller_id]

        # Regra de risco: só vence com a menor pontuação ISOLADA (empate = derrota).
        if all(caller.score < o.score for o in others):
            return MatchResult(
                winner_ids=(caller.id,),
                loser_ids=_worst(others),
                scores=scores,
                reason="end_call",
                end_caller_id=caller.id,
                caller_succeeded=True,
            )

        # Pedido falhou: vence a melhor mão entre os demais (com desempates),
        # e quem pediu o fim é o perdedor.
        return MatchResult(
            winner_ids=_best(others),
            loser_ids=(caller.id,),
            scores=scores,
            reason="end_call",
            end_caller_id=caller.id,
            caller_succeeded=False,
        )

    # --- Segurança: fim sem pedido nem mão vazia (não deveria acontecer).
    return MatchResult(
        winner_ids=_best(players),
        loser_ids=_worst(players),
        scores=scores,
        reason="last_player",
    )
