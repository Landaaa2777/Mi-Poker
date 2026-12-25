"""Estadísticas de Prisma: qué se cuenta de cada ronda y cómo sale en el perfil.

Se apuntan al terminar cada ronda (ver `core/stats.py`). Contra bots, aparte
por el nivel de los bots, como el poker; en las salas, como "Con amigos". Y
además por modo: Clásico, Doble cara y Sin tregua.

Qué cuenta como qué:
- La racha es de rondas ganadas seguidas: cualquier ronda que no se gana la
  corta. Se lleva por nivel (o sala) y modo, y la mejor es la mayor de todas.
- Las partidas solo cuentan jugando a puntos (sin puntos, cada ronda es una
  partida). Como en el poker, una partida cuenta como jugada al terminar su
  primera ronda, y como ganada si se llega a la meta.
- Un desafío se gana desafiando un farol o cuando te desafían sin razón, y se
  pierde desafiando una jugada legal o cuando te pillan el farol.
"""

from __future__ import annotations

from accounts import RoundRecord
from core.bots import LEVEL_NAMES
from core.room import ROOM_LEVEL
from core.stats import Breakdown, GameStats, StatField

from .engine import Phase, PrismaGame
from .protocol import MODE_CHOICES

GAME_ID = "prisma"

STATS = GameStats(
    fields=(
        StatField("rounds_played", "Rondas jugadas", column="Rondas"),
        StatField("rounds_won", "Rondas ganadas", share="rounds_played", note="de las jugadas", column="Ganadas"),
        StatField("win_streak", "Mejor racha", note="rondas ganadas seguidas", column="Racha"),
        StatField("games_played", "Partidas jugadas", note="jugando a puntos"),
        StatField("games_won", "Partidas ganadas", out_of="games_played", note="jugadas a puntos"),
        StatField("caught", "Te pillaron", note="sin decir «¡Última!»"),
        StatField("catches", "Pillaste", note="a quien no dijo «¡Última!»"),
        StatField("challenges_won", "Desafíos ganados", note="de comodines, desafiando o desafiado"),
        StatField("challenges_lost", "Desafíos perdidos"),
        StatField("overflows", "Desbordes", note="en Sin tregua, al llegar a 25 cartas"),
    ),
    breakdowns=(
        Breakdown(
            title="Según el nivel de los rivales",
            heading="Nivel",
            by="scope",
            names={**LEVEL_NAMES, ROOM_LEVEL: "Con amigos"},
        ),
        Breakdown(
            title="Según el modo",
            heading="Modo",
            by="variant",
            names={choice["value"]: choice["label"] for choice in MODE_CHOICES},
        ),
    ),
    empty="Todavía no has terminado ninguna ronda de Prisma con esta cuenta.",
)


def round_record(game: PrismaGame, seat: int, scope: str) -> RoundRecord:
    """Lo que deja en las estadísticas de `seat` la ronda que acaba de terminar.

    `scope` es el nivel de los bots contra bots, o `ROOM_LEVEL` en una sala.
    """
    assert game.phase == Phase.ROUND_OVER and game.winner is not None, "La ronda todavía no ha terminado"
    won = game.winner == seat
    caught = catches = overflows = challenges_won = challenges_lost = 0
    for event in game.events:  # el registro de esta ronda, de principio a fin
        if event.kind == "caught":
            caught += event.seat == seat  # me pillaron a mí
            catches += event.target == seat  # pillé yo
        elif event.kind == "eliminated":
            overflows += event.seat == seat
        elif event.kind == "challenge" and seat in (event.seat, event.target):
            # "guilty": era un farol. Gana quien desafió; si no, quien jugó el comodín.
            challenger_wins = event.result == "guilty"
            if (event.seat == seat) == challenger_wins:
                challenges_won += 1
            else:
                challenges_lost += 1
    scoring = game.rules.scoring
    return RoundRecord(
        game=GAME_ID,
        scope=scope,
        variant=game.mode.value,
        counts={
            "rounds_played": 1,
            "rounds_won": int(won),
            "games_played": int(scoring and game.round_number == 1),
            "games_won": int(scoring and game.game_over and won),
            "caught": caught,
            "catches": catches,
            "challenges_won": challenges_won,
            "challenges_lost": challenges_lost,
            "overflows": overflows,
        },
        streaks={"win_streak": won},
    )
