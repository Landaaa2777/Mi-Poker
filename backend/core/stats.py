"""Las estadísticas de un juego en el perfil: qué cifras tiene y cómo se enseñan.

Cada juego que apunta estadísticas genéricas (todos menos el poker, que tiene
las suyas) trae en su ficha del registro un `GameStats`: la lista de cifras con
su nombre en pantalla y los desgloses (por nivel de los rivales, por modo…).
El perfil (`GET /api/profile`) lo usa para mandar al navegador las cifras ya
juntadas y cómo enseñarlas, así que la web no necesita saber nada de cada juego.

Para que un juego nuevo tenga estadísticas:

1. En `games/<juego>/stats.py`, su `GameStats` (qué cifras enseña) y una función
   que, al terminar una ronda, cuente lo que pasó en ella y devuelva un
   `accounts.RoundRecord`.
2. En su ficha (`info.py`): `stats=STATS`.
3. En su partida (`session.py`) y en su mesa de sala (`room.py`), al terminar
   cada ronda y antes de avisar de que ha cambiado el estado:
   `account.record_round(registro)` (una sola vez por ronda; nunca para una
   ronda que alguien dejó a medias). En las salas, el ámbito es `ROOM_LEVEL`.

No hace falta tocar la base de datos, ni la API, ni la web.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Literal

from accounts import StatRow, combine

BOTS_SCOPE = "bots"  # ámbito de las partidas contra bots en los juegos sin desglose por nivel

Format = Literal["count", "chips", "signed"]


@dataclass(frozen=True)
class StatField:
    """Una cifra tal como sale en el perfil.

    `format`: "count" (un número), "chips" (fichas) o "signed" (fichas con signo,
    como un balance: +1.200 o −300).
    `share`: otra cifra de la que esta es una parte; el perfil dice el tanto por
    ciento ("45 %" + `note`).
    `out_of`: otra cifra con la que se compara; el perfil dice "de 12" + `note`.
    `column`: si se da, la cifra sale también como columna de las tablas de los
    desgloses, con ese título corto.
    `tile`: si sale como recuadro en el total (las que solo sirven para
    calcular el tanto por ciento de otra pueden ir sin recuadro).
    """

    key: str
    label: str
    note: str = ""
    format: Format = "count"
    share: str = ""
    out_of: str = ""
    column: str = ""
    tile: bool = True

    def describe(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "label": self.label,
            "note": self.note,
            "format": self.format,
            "share": self.share,
            "out_of": self.out_of,
            "column": self.column,
            "tile": self.tile,
        }


@dataclass(frozen=True)
class Breakdown:
    """Un desglose de las cifras: una fila por cada ámbito (o modo) jugado.

    `by` es "scope" (contra quién: nivel de los bots o salas con amigos) o
    "variant" (el modo del juego). `names` da el nombre de cada fila, en el
    orden en que se enseñan; las que no se han jugado no salen.
    """

    title: str  # "Según el nivel de los rivales"
    heading: str  # título de la primera columna: "Nivel", "Modo"…
    by: Literal["scope", "variant"]
    names: Mapping[str, str]


@dataclass(frozen=True)
class GameStats:
    """Las estadísticas de un juego en el perfil."""

    fields: tuple[StatField, ...]
    breakdowns: tuple[Breakdown, ...] = ()
    played: str = "rounds_played"  # la cifra que dice si se ha jugado algo
    empty: str = "Todavía no has terminado ninguna ronda con esta cuenta."

    def section(self, game_id: str, name: str, rows: Iterable[StatRow]) -> dict[str, Any]:
        """Lo que recibe el perfil de este juego: el total, los desgloses y cómo enseñarlos."""
        rows = list(rows)
        keys = [stat.key for stat in self.fields]
        breakdowns = []
        for breakdown in self.breakdowns:
            played = {getattr(row, breakdown.by) for row in rows}
            entries = [
                {
                    "id": entry,
                    "name": label,
                    "stats": combine(rows, keys, **{breakdown.by: entry}),
                }
                for entry, label in breakdown.names.items()
                if entry in played
            ]
            breakdowns.append({"title": breakdown.title, "heading": breakdown.heading, "rows": entries})
        return {
            "id": game_id,
            "name": name,
            "played": self.played,
            "empty": self.empty,
            "fields": [stat.describe() for stat in self.fields],
            "total": combine(rows, keys),
            "breakdowns": breakdowns,
        }
