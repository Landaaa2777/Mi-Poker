"""Pista de estrategia básica para quien juega al blackjack.

Es la misma jugada que haría un bot Difícil en su lugar: la estrategia básica
para las reglas de la mesa (`bots/strategy.py`), mirando solo su mano y la
carta vista del crupier. Se calcula con la vista de ese jugador, así que nunca
cuenta con la carta tapada ni con el zapato, y va solo en su vista.

Ejemplo: con 16 duro contra un 10 del crupier, sin rendición en la mesa, la
pista es "hit" (pedir carta).
"""

from __future__ import annotations

from games.blackjack.bots.levels import BlackjackBot
from games.blackjack.bots.strategy import basic_strategy
from games.blackjack.engine import TableView

NO_INSURANCE = "no_insurance"  # el crupier enseña un As: la estrategia básica no se asegura


def advice(view: TableView) -> str | None:
    """Lo recomendable para quien mira, o None si no le toca decidir nada.

    Devuelve una jugada ("hit", "stand", "double", "split" o "surrender") de
    entre las que puede hacer ahora, o "no_insurance" cuando tiene que decidir
    el seguro.
    """
    if view.insurance_offered:
        return NO_INSURANCE
    if not view.legal_actions or view.viewer_seat is None or view.to_act_hand is None:
        return None
    # Lo mismo que decide el bot Difícil (HardBot), con la vista de este jugador.
    action = basic_strategy(
        BlackjackBot.my_cards(view),
        BlackjackBot.dealer_up(view),
        BlackjackBot.rules_of(view),
        BlackjackBot.legal(view),
    )
    return action.value
