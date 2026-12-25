"""Estadísticas del blackjack: qué se cuenta de cada ronda y cómo sale en el perfil.

Se apuntan al terminar cada ronda (ver `core/stats.py`), contra bots o en una
sala con amigos. El nivel de los bots no cambia lo que le pasa al jugador
contra el crupier, así que no hay desglose por nivel: solo "Contra bots" y
"Con amigos".

Qué cuenta como qué:
- Una ronda se gana si se acaba con más fichas que al empezarla (seguro
  incluido) y se pierde si se acaba con menos. Si se acaba igual, no es ni lo
  uno ni lo otro: la racha de rondas ganadas ni crece ni se corta.
- Las manos se cuentan una a una, también las que salen de dividir. Rendirse
  cuenta como mano perdida.
- Un blackjack natural es el de las dos primeras cartas (después de dividir,
  As y figura son 21, no blackjack), aunque el crupier también lo tenga.
"""

from __future__ import annotations

from accounts import RoundRecord
from core.room import ROOM_LEVEL
from core.stats import BOTS_SCOPE, Breakdown, GameStats, StatField

from .engine import BlackjackGame, HandStatus, Phase, Result

GAME_ID = "blackjack"

STATS = GameStats(
    fields=(
        StatField("rounds_played", "Rondas jugadas", column="Rondas"),
        StatField("rounds_won", "Rondas ganadas", share="rounds_played", note="de las jugadas", column="Ganadas"),
        StatField("balance", "Balance", note="fichas ganadas menos perdidas", format="signed", column="Balance"),
        StatField("biggest_win", "Mayor ganancia", note="fichas, en una ronda", format="chips"),
        StatField("win_streak", "Mejor racha", note="rondas ganadas seguidas"),
        StatField("hands_won", "Manos ganadas", share="hands_played", note="de las manos jugadas"),
        StatField("hands_lost", "Manos perdidas", note="rendirse cuenta como perdida"),
        StatField("hands_pushed", "Manos empatadas"),
        StatField("blackjacks", "Blackjacks", note="con las dos primeras cartas"),
        StatField("doubles_won", "Dobladas ganadas", out_of="doubles", note="dobladas"),
        StatField("splits", "Divisiones", note="parejas divididas"),
        StatField("insurance_won", "Seguros cobrados", out_of="insurance_taken", note="tomados"),
        # Solo sirven para el tanto por ciento o el "de N" de otras cifras.
        StatField("hands_played", "Manos jugadas", tile=False),
        StatField("doubles", "Dobladas", tile=False),
        StatField("insurance_taken", "Seguros tomados", tile=False),
    ),
    breakdowns=(
        Breakdown(
            title="Contra bots y con amigos",
            heading="Mesa",
            by="scope",
            names={BOTS_SCOPE: "Contra bots", ROOM_LEVEL: "Con amigos"},
        ),
    ),
    empty="Todavía no has terminado ninguna ronda de blackjack con esta cuenta.",
)


def round_record(game: BlackjackGame, seat: int, stack_before: int, scope: str = BOTS_SCOPE) -> RoundRecord:
    """Lo que deja en las estadísticas de `seat` la ronda que acaba de terminar.

    `stack_before` son las fichas que tenía antes de apostar en ella; `scope`,
    `BOTS_SCOPE` contra bots o `ROOM_LEVEL` en una sala.
    """
    assert game.phase == Phase.COMPLETE, "La ronda todavía no ha terminado"
    place = game.seats[seat]
    hands = place.hands
    delta = place.stack - stack_before  # lo ganado (o perdido, si es negativo) en la ronda
    mine = [event for event in game.events if event.seat == seat]
    insured = any(event.kind == "insurance" and event.amount > 0 for event in mine)
    insurance_paid = any(event.kind == "insurance_paid" and event.amount > 0 for event in mine)
    return RoundRecord(
        game=GAME_ID,
        scope=scope,
        counts={
            "rounds_played": 1,
            "rounds_won": int(delta > 0),
            "balance": delta,
            "hands_played": len(hands),
            "hands_won": sum(hand.result in (Result.WIN, Result.BLACKJACK) for hand in hands),
            "hands_lost": sum(hand.result in (Result.LOSE, Result.SURRENDER) for hand in hands),
            "hands_pushed": sum(hand.result == Result.PUSH for hand in hands),
            "blackjacks": sum(hand.status == HandStatus.BLACKJACK for hand in hands),
            "doubles": sum(hand.doubled for hand in hands),
            "doubles_won": sum(hand.doubled and hand.result == Result.WIN for hand in hands),
            "splits": sum(event.kind == "split" for event in mine),
            "insurance_taken": int(insured),
            "insurance_won": int(insurance_paid),
        },
        records={"biggest_win": max(delta, 0)},
        # Ganar alarga la racha y perder la corta; quedarse igual la deja como estaba.
        streaks={"win_streak": True if delta > 0 else False if delta < 0 else None},
    )
