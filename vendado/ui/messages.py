"""
Textos exibidos na interface: histórico de jogadas e resumo do resultado.

Fica separado do desenho para facilitar ajustes de texto (e uma futura tradução).
"""

from __future__ import annotations

from vendado.engine.card import Rank
from vendado.engine.events import Event, EventType
from vendado.engine.scoring import MatchResult

ABILITY_NAMES = {Rank.JACK: "J (Espiar)", Rank.QUEEN: "Q (Trocar)"}


def describe_event(e: Event, names: list[str]) -> str | None:
    """Transforma um evento numa frase curta. None = não aparece no histórico."""
    d, t = e.data, e.type
    who = names[d["player"]] if "player" in d else ""
    target = names[d["target"]] if "target" in d else ""

    if t is EventType.GAME_STARTED:
        return "Partida iniciada!"
    if t is EventType.INITIAL_PEEK:
        return f"Você espiou: {d['card']}"
    if t is EventType.CONTINUITY_PEEK:
        return f"Continuidade: você viu {d['card']} de {names[d['owner']]}"
    if t is EventType.TURN_STARTED:
        return "— Sua vez —" if d["player"] == 0 else f"— Vez de {who} —"
    if t is EventType.DRAWN_CARD_SEEN:
        return f"Você comprou {d['card']}"
    if t is EventType.HAND_SWAPPED:
        return f"{who} trocou a compra pela posição {d['slot'] + 1}"
    if t is EventType.CARD_DISCARDED:
        card, source = d["card"], d["source"]
        if source == "intercept":
            return f"{who} INTERCEPTOU com {card}!"
        if source == "steal":
            return f"{who} ROUBOU {card} de {target}!"
        return f"{who} descartou {card}"
    if t is EventType.INTERCEPT_FAILED:
        return f"{who} errou a interceptação ({d['card']}) +1 carta"
    if t is EventType.STEAL_FAILED:
        return f"{who} errou o roubo ({d['card']}) +1 carta"
    if t is EventType.CARD_GIVEN:
        return f"{who} entregou uma carta para {target}"
    if t is EventType.DECK_RESHUFFLED:
        return "Monte acabou: descarte reembaralhado"
    if t is EventType.ABILITY_STARTED:
        return f"{who} vai usar {ABILITY_NAMES[d['rank']]}"
    if t is EventType.PEEK_USED:
        alvo = "uma carta própria" if d["target"] == d["player"] else f"uma carta de {target}"
        return f"{who} espiou {alvo}"
    if t is EventType.PEEK_RESULT:
        return f"Você viu: {d['card']}"
    if t is EventType.SWAP_USED:
        return f"{who} trocou duas cartas de lugar"
    if t is EventType.ABILITY_SKIPPED:
        return f"{who} não usou a habilidade"
    if t is EventType.END_CALLED:
        return f"{who} PEDIU O FIM! Último turno."
    if t is EventType.EMPTY_HAND_WIN:
        return f"{who} esvaziou a mão!"
    if t is EventType.GAME_OVER:
        return "Fim de jogo!"
    return None


def result_lines(result: MatchResult, names: list[str]) -> list[str]:
    """Linhas do painel de resultado."""
    winners = ", ".join(names[i] for i in result.winner_ids)
    losers = ", ".join(names[i] for i in result.loser_ids)
    lines = []
    if result.reason == "empty_hand":
        lines.append(f"{winners} venceu esvaziando a mão!")
    elif result.end_caller_id is not None:
        caller = names[result.end_caller_id]
        if result.caller_succeeded:
            lines.append(f"{caller} pediu o fim e venceu com a menor pontuação!")
        else:
            lines.append(f"{caller} pediu o fim, mas não teve a menor pontuação isolada.")
            lines.append(f"Vencedor: {winners}")
    else:
        lines.append(f"Vencedor: {winners}")
    if losers:
        lines.append(f"Perdedor: {losers}")
    return lines
