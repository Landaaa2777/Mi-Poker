"""Ayudas al jugar al poker: el nombre de la mejor mano que lleva cada jugador.

Se calcula con el evaluador del motor (se usa tal cual, sin cambiarlo) y solo
con lo que ese jugador ya ve: sus dos cartas y las comunitarias de la mesa.
Por eso va únicamente en su vista, nunca en la de los demás.

Ejemplo:

    >>> from games.poker.engine import parse_cards
    >>> hand_name(parse_cards("8h 8d"), [])
    (<HandCategory.PAIR: 2>, 'Pareja de ochos')
    >>> hand_name(parse_cards("Kh 8d"), parse_cards("Kc 8s 2d"))
    (<HandCategory.TWO_PAIR: 3>, 'Doble pareja: reyes y ochos')
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from games.poker.engine import Card, Game, HandCategory, evaluate

# Cada valor en plural ("pareja de ochos") y en singular con su artículo
# ("escalera al as", "color a la dama"): la jota y la dama son femeninas.
PLURAL = {
    2: "doses",
    3: "treses",
    4: "cuatros",
    5: "cincos",
    6: "seises",
    7: "sietes",
    8: "ochos",
    9: "nueves",
    10: "dieces",
    11: "jotas",
    12: "damas",
    13: "reyes",
    14: "ases",
}
SINGULAR = {
    2: "dos",
    3: "tres",
    4: "cuatro",
    5: "cinco",
    6: "seis",
    7: "siete",
    8: "ocho",
    9: "nueve",
    10: "diez",
    11: "jota",
    12: "dama",
    13: "rey",
    14: "as",
}


def _to(rank: int) -> str:
    """"al as", "a la dama": la carta más alta de una escalera o de un color."""
    article = "a la" if rank in (11, 12) else "al"
    return f"{article} {SINGULAR[rank]}"


def describe(category: HandCategory, ranks: Sequence[int]) -> str:
    """El nombre de una jugada, a partir de lo que devuelve el evaluador.

    `ranks` son los desempates del evaluador: el valor que forma la jugada
    primero (el del trío en un full, la carta más alta en una escalera...).
    """
    top = ranks[0]
    if category == HandCategory.ROYAL_FLUSH:
        return "Escalera real"
    if category == HandCategory.STRAIGHT_FLUSH:
        return f"Escalera de color {_to(top)}"
    if category == HandCategory.FOUR_OF_A_KIND:
        return f"Póker de {PLURAL[top]}"
    if category == HandCategory.FULL_HOUSE:
        return f"Full de {PLURAL[top]} con {PLURAL[ranks[1]]}"
    if category == HandCategory.FLUSH:
        return f"Color {_to(top)}"
    if category == HandCategory.STRAIGHT:
        return f"Escalera {_to(top)}"
    if category == HandCategory.THREE_OF_A_KIND:
        return f"Trío de {PLURAL[top]}"
    if category == HandCategory.TWO_PAIR:
        return f"Doble pareja: {PLURAL[top]} y {PLURAL[ranks[1]]}"
    if category == HandCategory.PAIR:
        return f"Pareja de {PLURAL[top]}"
    return f"Carta alta ({SINGULAR[top]})"


def hand_name(hole: Sequence[Card], board: Sequence[Card]) -> tuple[HandCategory, str] | None:
    """La mejor jugada con mis dos cartas y las comunitarias que se ven.

    Antes del flop solo se nombra una pareja servida: con dos cartas sueltas
    todavía no hay jugada que contar (devuelve None).
    """
    if len(hole) != 2:
        return None
    if not board:
        first, second = (card.rank for card in hole)
        if first != second:
            return None
        return HandCategory.PAIR, describe(HandCategory.PAIR, (first,))
    category, ranks = evaluate([*hole, *board])
    return category, describe(category, ranks)


def my_hand_names(game: Game, seat: int | None) -> list[dict[str, Any]]:
    """Lo que lleva el jugador de `seat` según las comunitarias que se van viendo.

    Una entrada por cada momento de la mano ya alcanzado: antes del flop
    (`board` 0, si hay pareja), con el flop (3), con el turn (4) y con el river
    (5). Así el navegador enseña la que toca con las cartas que ya ha dibujado,
    aunque el servidor vaya por delante. Solo usa sus cartas y las de la mesa:
    nunca las de otros jugadores ni el mazo.
    """
    hand = game.hand
    if seat is None or hand is None:
        return []
    player = game.players[seat]
    if not player.in_hand or len(player.hole_cards) != 2:
        return []
    names = []
    for count in (0, 3, 4, 5):
        if count > len(hand.board):
            break
        found = hand_name(player.hole_cards, hand.board[:count])
        if found is not None:
            category, name = found
            names.append({"board": count, "category": int(category), "name": name})
    return names
