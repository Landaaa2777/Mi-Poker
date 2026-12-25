"""Estadísticas de juego de una cuenta.

Las del poker se llevan aparte por nivel de los rivales (`HandOutcome`,
`LevelStats`). Las de los demás juegos son genéricas: ver `RoundRecord`.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field


@dataclass(frozen=True)
class HandOutcome:
    """Cómo le fue al jugador en una mano que ha terminado."""

    difficulty: str  # nivel de los bots de la partida
    chips_won: int = 0  # lo que cobró de los botes; 0 si no ganó ninguno
    chips_delta: int = 0  # cuánto cambiaron sus fichas en la mano: cobrado menos apostado
    best_hand: int | None = None  # categoría de la mano que enseñó, si llegó al showdown
    first_hand: bool = False  # era la primera mano de la partida
    game_won: bool = False  # con esta mano dejó sin fichas al último rival


@dataclass(frozen=True)
class LevelStats:
    """Lo acumulado contra un nivel de bots (o contra todos, si `difficulty` va vacío)."""

    difficulty: str = ""
    hands_played: int = 0
    hands_won: int = 0
    biggest_win: int = 0  # lo máximo cobrado en una sola mano
    best_hand: int | None = None  # la mejor categoría enseñada en un showdown
    games_played: int = 0
    games_won: int = 0


def total(levels: Iterable[LevelStats]) -> LevelStats:
    """Todas las partidas juntas, sin distinguir nivel."""
    levels = list(levels)
    shown = [level.best_hand for level in levels if level.best_hand is not None]
    return LevelStats(
        hands_played=sum(level.hands_played for level in levels),
        hands_won=sum(level.hands_won for level in levels),
        biggest_win=max((level.biggest_win for level in levels), default=0),
        best_hand=max(shown, default=None),
        games_played=sum(level.games_played for level in levels),
        games_won=sum(level.games_won for level in levels),
    )


# --- Estadísticas de los demás juegos (blackjack, Prisma y los que vengan) ---
#
# El poker tiene su propia tabla (la de arriba). Los demás juegos guardan sus
# cifras de forma genérica: un contador por cuenta, juego, ámbito, modo y nombre.
# Así un juego nuevo puede apuntar las suyas sin tocar la base de datos.
#
# Cada cifra es de una de estas clases:
#   "sum": se suma ronda a ronda (rondas jugadas, manos ganadas…).
#   "max": un récord, se guarda el mayor (mayor ganancia en una ronda…).
#   "now": la racha en curso. No se enseña: sirve para calcular la mejor racha.

SUM, MAX, NOW = "sum", "max", "now"
NOW_SUFFIX = ".now"  # la racha en curso de "win_streak" se guarda como "win_streak.now"


@dataclass(frozen=True)
class RoundRecord:
    """Lo que deja en las estadísticas una ronda terminada de un juego.

    Ejemplo (una ronda de blackjack ganada contra bots, doblando):

        RoundRecord(
            game="blackjack",
            scope="bots",
            counts={"rounds_played": 1, "rounds_won": 1, "doubles": 1, "doubles_won": 1},
            records={"biggest_win": 40},
            streaks={"win_streak": True},
        )
    """

    game: str  # id del juego: "blackjack", "prisma"…
    scope: str  # contra quién: el nivel de los bots, "bots" o "friends" (salas con amigos)
    variant: str = ""  # el modo del juego, si tiene varios ("" si no)
    counts: Mapping[str, int] = field(default_factory=dict)  # se suman
    records: Mapping[str, int] = field(default_factory=dict)  # se guarda el mayor
    # Rachas: True la alarga (y quizá bate la mejor), False la corta y None la deja igual.
    streaks: Mapping[str, bool | None] = field(default_factory=dict)


@dataclass(frozen=True)
class StatRow:
    """Una cifra guardada: de qué juego, ámbito y modo es, cómo se acumula y cuánto vale."""

    scope: str
    variant: str
    stat: str
    kind: str  # SUM, MAX o NOW
    value: int


def combine(
    rows: Iterable[StatRow],
    keys: Iterable[str] = (),
    scope: str | None = None,
    variant: str | None = None,
) -> dict[str, int]:
    """Junta las cifras guardadas: las de clase "sum" se suman y los récords se quedan con el mayor.

    Con `scope` o `variant`, solo las de ese ámbito o modo. Las de `keys` salen
    siempre, aunque valgan 0. Las rachas en curso ("now") no salen.

    >>> rows = [StatRow("easy", "", "rounds_played", SUM, 3), StatRow("hard", "", "rounds_played", SUM, 2),
    ...         StatRow("easy", "", "win_streak", MAX, 4), StatRow("hard", "", "win_streak", MAX, 1)]
    >>> combine(rows)
    {'rounds_played': 5, 'win_streak': 4}
    >>> combine(rows, scope="hard")
    {'rounds_played': 2, 'win_streak': 1}
    """
    result = dict.fromkeys(keys, 0)
    seen: set[str] = set()
    for row in rows:
        if row.kind == NOW or (scope is not None and row.scope != scope):
            continue
        if variant is not None and row.variant != variant:
            continue
        if row.kind == MAX:
            # El primer récord sustituye al 0 de partida (un balance puede ser negativo).
            result[row.stat] = row.value if row.stat not in seen else max(result[row.stat], row.value)
        else:
            result[row.stat] = result.get(row.stat, 0) + row.value
        seen.add(row.stat)
    return result
