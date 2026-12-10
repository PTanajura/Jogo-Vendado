"""
Eventos: o "diário" da partida.

Cada ação gera um ou mais eventos. Alguns são PÚBLICOS (todos veem, ex.: uma carta
foi descartada) e outros são PRIVADOS (só certos jogadores veem, ex.: a carta que
alguém espiou).

Para que servem?
    - A interface lê os eventos para animar e mostrar o histórico.
    - Os bots leem APENAS os eventos que podem ver, para montar sua memória
      sem "trapacear" olhando o estado interno do jogo.
    - No multiplayer, o servidor enviará a cada jogador só os eventos dele.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class EventType(Enum):
    GAME_STARTED = "game_started"
    INITIAL_PEEK = "initial_peek"            # privado: carta espiada no início
    CONTINUITY_PEEK = "continuity_peek"      # privado: vencedor anterior vê a carta do perdedor
    TURN_STARTED = "turn_started"
    CARD_DRAWN = "card_drawn"                # público: alguém comprou (sem mostrar a carta)
    DRAWN_CARD_SEEN = "drawn_card_seen"      # privado: qual carta foi comprada
    HAND_SWAPPED = "hand_swapped"            # público: trocou a compra por uma posição da mão
    CARD_DISCARDED = "card_discarded"        # público: carta foi para a Pilha de Descarte
    INTERCEPT_FAILED = "intercept_failed"    # público: carta revelada errada
    STEAL_FAILED = "steal_failed"            # público: roubo errado
    CARD_GIVEN = "card_given"                # público: ladrão entregou carta (sem revelar)
    PENALTY = "penalty"                      # público: alguém recebeu carta de penalidade
    PENALTY_SKIPPED = "penalty_skipped"      # público: não havia cartas para a penalidade
    REACTION_CLOSED = "reaction_closed"
    ABILITY_STARTED = "ability_started"
    PEEK_USED = "peek_used"                  # público: quem espiou qual posição
    PEEK_RESULT = "peek_result"              # privado: a carta vista pelo J
    SWAP_USED = "swap_used"                  # público: Q trocou duas posições
    ABILITY_SKIPPED = "ability_skipped"
    DECK_RESHUFFLED = "deck_reshuffled"
    END_CALLED = "end_called"
    EMPTY_HAND_WIN = "empty_hand_win"
    GAME_OVER = "game_over"


@dataclass(frozen=True)
class Event:
    type: EventType
    data: dict[str, Any] = field(default_factory=dict)
    # None = público. Caso contrário, conjunto com os ids de quem pode ver.
    visible_to: frozenset[int] | None = None

    def is_visible_to(self, player_id: int) -> bool:
        return self.visible_to is None or player_id in self.visible_to
