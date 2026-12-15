"""
Memória de um bot: o que ele SABE sobre as cartas da mesa.

A memória é um dicionário  (id_do_jogador, posição) -> Card.
Ela é atualizada lendo SOMENTE os eventos que o bot tem direito de ver
(game.events_for). Assim o bot nunca "trapaceia" olhando cartas ocultas.

Exemplos de como cada evento altera a memória:
    - Espiei a posição 2 do Beto e vi um 7      -> lembra (Beto, 2) = 7
    - Uma Dama trocou (Ana, 0) com (Beto, 2)     -> as lembranças trocam de lugar
    - Alguém trocou a compra pela posição 1      -> esquece (essa posição mudou)
    - Interceptação errada revelou um K          -> todos passam a saber
"""

from __future__ import annotations

import random

from vendado.engine.card import Card
from vendado.engine.events import Event, EventType
from vendado.engine.game import Game

Position = tuple[int, int]


class BotMemory:
    def __init__(
        self,
        me: int,
        max_items: int | None = None,
        forget_on_other_swap: float = 0.0,
        forget_on_turn: float = 0.0,
        rng: random.Random | None = None,
    ) -> None:
        self.me = me                              # id do bot dono desta memória
        self.max_items = max_items                # limite de lembranças (ex.: Fácil lembra 3)
        self.forget_on_other_swap = forget_on_other_swap
        self.forget_on_turn = forget_on_turn
        self.rng = rng or random.Random()
        self.known: dict[Position, Card] = {}     # o que o bot sabe (ordem = mais antiga -> mais nova)
        self.last_drawn: Card | None = None       # última carta que ELE comprou
        self._cursor = 0                          # até qual evento já leu

    # ------------------------------------------------------------------ leitura
    def observe(self, game: Game) -> None:
        """Lê os eventos novos desde a última chamada."""
        new_events = game.events[self._cursor:]
        self._cursor = len(game.events)
        for event in new_events:
            if event.is_visible_to(self.me):
                self._apply(event)

    def known_own(self, game: Game) -> dict[int, Card]:
        """Cartas da PRÓPRIA mão que o bot conhece: {posição: carta}."""
        return self.known_of(game, self.me)

    def known_of(self, game: Game, player_id: int) -> dict[int, Card]:
        """Cartas conhecidas de um jogador (só posições que ainda têm carta)."""
        filled = set(game.players[player_id].filled_slots)
        return {slot: card for (pid, slot), card in self.known.items()
                if pid == player_id and slot in filled}

    def unknown_own_slots(self, game: Game) -> list[int]:
        known = self.known_own(game)
        return [s for s in game.players[self.me].filled_slots if s not in known]

    # ------------------------------------------------------------- atualização
    def _remember(self, pos: Position, card: Card) -> None:
        """Guarda uma lembrança como a mais recente e respeita o limite `max_items`."""
        self.known.pop(pos, None)
        self.known[pos] = card
        if self.max_items is not None:
            while len(self.known) > self.max_items:
                oldest = next(iter(self.known))
                del self.known[oldest]

    def _forget(self, pos: Position) -> Card | None:
        return self.known.pop(pos, None)

    def _shift_left(self, player_id: int, removed_slot: int) -> None:
        """Quando uma carta sai sem deixar buraco, as seguintes recuam 1 posição."""
        updated: dict[Position, Card] = {}
        for (pid, slot), card in list(self.known.items()):
            if pid == player_id and slot > removed_slot:
                del self.known[(pid, slot)]
                updated[(pid, slot - 1)] = card
        self.known.update(updated)

    def _shift_right(self, player_id: int, inserted_slot: int) -> None:
        """Quando uma carta entra numa posição (Roubo), as seguintes avançam 1."""
        updated: dict[Position, Card] = {}
        for (pid, slot), card in list(self.known.items()):
            if pid == player_id and slot >= inserted_slot:
                del self.known[(pid, slot)]
                updated[(pid, slot + 1)] = card
        self.known.update(updated)

    def _apply(self, e: Event) -> None:
        d, t = e.data, e.type

        if t is EventType.INITIAL_PEEK:
            self._remember((d["player"], d["slot"]), d["card"])
        elif t is EventType.CONTINUITY_PEEK:
            self._remember((d["owner"], d["slot"]), d["card"])
        elif t is EventType.PEEK_RESULT:
            self._remember((d["target"], d["slot"]), d["card"])

        elif t is EventType.TURN_STARTED and d["player"] == self.me:
            if self.forget_on_turn > 0 and len(self.known) > 1:
                # Pequena chance de esquecer uma lembrança antiga no início do próprio turno.
                candidates = list(self.known)[:-1]
                for pos in candidates:
                    if self.rng.random() < self.forget_on_turn:
                        self._forget(pos)

        elif t is EventType.DRAWN_CARD_SEEN:
            self.last_drawn = d["card"]
        elif t is EventType.HAND_SWAPPED:
            pos = (d["player"], d["slot"])
            if d["player"] == self.me and self.last_drawn is not None:
                self._remember(pos, self.last_drawn)   # eu sei o que coloquei ali
            else:
                self._forget(pos)                        # outro jogador colocou algo desconhecido

        elif t is EventType.CARD_DISCARDED:
            # Se auto_compact estiver ativo, as cartas seguintes recuam; senão, só esquece.
            compact = d.get("compact", True)
            if d["source"] == "intercept":
                self._forget((d["player"], d["slot"]))
                if compact:
                    self._shift_left(d["player"], d["slot"])
            elif d["source"] == "steal":
                self._forget((d["target"], d["slot"]))
                if compact:
                    self._shift_left(d["target"], d["slot"])

        elif t is EventType.INTERCEPT_FAILED:
            self._remember((d["player"], d["slot"]), d["card"])   # carta foi revelada
        elif t is EventType.STEAL_FAILED:
            self._remember((d["target"], d["slot"]), d["card"])

        elif t is EventType.CARD_GIVEN:
            # A carta muda de dono: sai da mão do ladrão e entra na posição do alvo.
            compact = d.get("compact", True)
            card = self._forget((d["player"], d["from_slot"]))
            if compact:
                self._shift_left(d["player"], d["from_slot"])
                self._shift_right(d["target"], d["to_slot"])
            if card is not None:
                self._remember((d["target"], d["to_slot"]), card)

        elif t is EventType.SWAP_USED:
            a, b = tuple(d["a"]), tuple(d["b"])
            card_a, card_b = self._forget(a), self._forget(b)
            other = d["player"] != self.me
            if card_b is not None and not (other and self.rng.random() < self.forget_on_other_swap):
                self._remember(a, card_b)
            if card_a is not None and not (other and self.rng.random() < self.forget_on_other_swap):
                self._remember(b, card_a)

        elif t is EventType.PENALTY:
            self._forget((d["player"], d["slot"]))  # carta nova, ninguém viu
