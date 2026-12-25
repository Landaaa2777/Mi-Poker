"""Salas privadas: partidas en línea con otras personas.

Quien crea la sala (el anfitrión) elige el juego y sus opciones, y recibe un
código corto, por ejemplo `K7P2QX`. Los demás entran con el código o abriendo
el enlace `/sala/K7P2QX`. Mientras se espera, todos ven en tiempo real quién
está; el anfitrión decide las opciones y cuándo se empieza.

Cuando el anfitrión empieza, la sala crea la partida del juego (`create_room`
de su ficha), con todas las personas sentadas. Al terminar, la sala vuelve a
la espera y se puede jugar otra.

Revancha: al terminar una partida, quienes la jugaron pueden pedir otra igual
(las mismas opciones, los mismos bots y los mismos asientos). Cuando la
aceptan todas las personas conectadas que la jugaron, empieza sola, sin pasar
por la espera; el anfitrión también puede empezarla ya con quienes la han
aceptado. Quien no la acepta, o llega después, se queda esperando la
siguiente.

Reacciones: cada persona puede mandar a la sala una reacción de una lista
cerrada (nada de texto libre: no es un chat), como mucho una cada 2 segundos.

Cada persona está como mucho en una sala. Desconectarse no es salir: el sitio
se guarda y se puede volver con el mismo enlace. Salir con la partida empezada
es abandonarla, con las consecuencias de cada juego, y ya no se puede volver a
ella. Una sala en la que no queda nadie conectado se cierra sola al cabo de un
rato.

Todo vive en memoria, como las partidas contra bots: al apagar el servidor, las
salas desaparecen. Este módulo no sabe nada de FastAPI.
"""

from __future__ import annotations

import asyncio
import re
import secrets
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from pydantic import BaseModel

from accounts import User
from core.options import describe_options
from core.registry import GameInfo
from core.room import RoomSession

# Sin 0, O, 1, I ni L: no se confunden al leerlos o dictarlos.
CODE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
CODE_LENGTH = 6  # 31^6: casi 900 millones de códigos posibles
MIN_PEOPLE = 2  # una sala es para jugar con alguien
MAX_SALAS = 200
IDLE_SECONDS = 30 * 60  # sin nadie conectado durante este rato, la sala se cierra

# Reacciones rápidas: solo estas, por su id. Cómo se ven lo decide la web.
REACTIONS = ("aplauso", "sorpresa", "risa", "uf", "fuego", "buena-mano")
REACTION_EVERY = 2.0  # segundos: como mucho una reacción cada tanto por persona

_CODE = re.compile(f"[{CODE_ALPHABET}]{{{CODE_LENGTH}}}")


class SalaError(Exception):
    """No se puede hacer lo que se pide; el mensaje es para mostrarlo."""


class SalaNotFound(SalaError):
    pass


class SalaStatus(StrEnum):
    WAITING = "waiting"  # en la sala de espera
    PLAYING = "playing"  # la partida ha empezado


def normalize_code(text: str) -> str | None:
    """El código tal como se guarda, o None si no puede ser un código.

    Se aceptan minúsculas, espacios y guiones: " k7p-2qx " es "K7P2QX".
    """
    code = re.sub(r"[\s-]", "", text).upper()
    return code if _CODE.fullmatch(code) else None


def new_code(taken: Callable[[str], bool]) -> str:
    """Un código al azar que no esté en uso."""
    while True:
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
        if not taken(code):
            return code


def _stake(options: BaseModel) -> int:
    """Fichas que cada persona lleva a la mesa (0 en los juegos sin fichas)."""
    return getattr(options, "starting_stack", 0)


# Le manda a una conexión lo que ve ahora mismo (de la sala, o de la partida).
Push = Callable[[], Awaitable[None]]
# Cierra una conexión, con su código y su motivo.
Close = Callable[[int, str], Awaitable[None]]
# Envía un mensaje cualquiera a una conexión (por ejemplo, una reacción).
Send = Callable[[dict[str, Any]], Awaitable[None]]
# Crea la partida de una sala con quienes se sientan; si no se puede (por
# ejemplo, alguien no tiene fichas suficientes), lanza `SalaError`.
MakeRoom = Callable[["Sala", "Seating"], RoomSession]
# Fichas que una persona puede llevar a la mesa de una sala: su saldo menos lo
# que tiene sentado en otras mesas. Lo sabe el servidor, que lleva las cuentas.
FreeChips = Callable[[User], int]

LEFT = 4000  # código de cierre: has salido de la sala (o se ha cerrado)


@dataclass(eq=False)
class Viewer:
    """Una conexión abierta a la sala: de quién es y cómo se le avisa."""

    user_id: int
    push: Push  # lo que ve de la sala
    push_state: Push  # lo que ve de la partida
    close: Close
    send: Send | None = None  # otros avisos: las reacciones


@dataclass
class Member:
    user: User
    joined_at: float


@dataclass(frozen=True)
class Seating:
    """Lo que la sala pide al crear una partida: quién se sienta, con qué opciones y qué bots."""

    people: tuple[Member, ...]  # en el orden de sus asientos
    options: BaseModel
    bot_names: tuple[str, ...] = ()  # en una revancha, los bots de la partida anterior


@dataclass
class Rematch:
    """La revancha que se ofrece al terminar una partida.

    Solo la pueden aceptar quienes jugaron esa partida y siguen en la sala.
    """

    players: list[int]  # ids de quienes la jugaron, en el orden de sus asientos
    options: BaseModel  # las opciones con las que se jugó
    bot_names: tuple[str, ...]  # sus bots, para repetirlos en los mismos asientos
    accepted: set[int] = field(default_factory=set)
    short: dict[int, int] = field(default_factory=dict)  # a quién no le llegan las fichas: sus fichas libres


@dataclass(eq=False)
class Sala:
    """Una sala: su juego, sus opciones, quién está y quién la lleva."""

    code: str
    game: GameInfo
    host_id: int
    options: BaseModel
    members: dict[int, Member] = field(default_factory=dict)  # por id, en orden de llegada
    status: SalaStatus = SalaStatus.WAITING
    session: RoomSession | None = None  # la partida en curso, o la última que se jugó
    viewers: list[Viewer] = field(default_factory=list)
    idle_since: float | None = None  # desde cuándo no hay nadie conectado
    seated: tuple[int, ...] = ()  # quiénes se sentaron en esa partida, en orden de asiento
    played_options: BaseModel | None = None  # con qué opciones se jugó
    rematch: Rematch | None = None  # la revancha que se ofrece, si hay una
    last_reaction: dict[int, float] = field(default_factory=dict)  # cuándo reaccionó cada uno
    free_chips: FreeChips | None = None  # sin él, no se miran las fichas (tests del almacén)

    @property
    def max_people(self) -> int:
        return self.game.players[1]

    def connected(self, user_id: int) -> bool:
        return any(viewer.user_id == user_id for viewer in self.viewers)

    # --- Opciones ---

    def configure(self, user_id: int, game: GameInfo, options: dict[str, Any]) -> None:
        """El anfitrión cambia el juego o sus opciones antes de empezar."""
        if user_id != self.host_id:
            raise SalaError("Solo el anfitrión puede cambiar las opciones")
        if self.status != SalaStatus.WAITING:
            raise SalaError("La partida ya ha empezado")
        if game.room_options is None:
            raise SalaError("Ese juego no se puede jugar en una sala")
        if len(self.members) > game.players[1]:
            raise SalaError(f"En {game.name} caben como mucho {game.players[1]} personas")
        chosen = game.room_options.model_validate(options)  # salta si no valen
        room_for_bots = game.players[1] - len(self.members)
        if chosen.bots > room_for_bots:
            raise SalaError(f"Con {len(self.members)} personas caben como mucho {room_for_bots} bots")
        if self.rematch is not None:
            if game.id != self.game.id:
                self.rematch = None  # otro juego: ya no es una revancha
            elif chosen != self.rematch.options:
                # Las opciones nuevas valen también para la revancha (así se pueden
                # bajar las fichas iniciales), pero quien la había aceptado lo hizo
                # con las otras: hay que volver a aceptarla.
                self.rematch.options = chosen
                self.rematch.accepted.clear()
        self.game = game
        self.options = chosen

    def _fit_bots(self) -> None:
        """Las personas tienen preferencia: si al entrar alguien no caben los bots, sobran bots."""
        room_for_bots = self.max_people - len(self.members)
        if self.options.bots > room_for_bots:
            self.options = self.options.model_copy(update={"bots": room_for_bots})

    # --- Avisos ---

    def describe(self, viewer_id: int) -> dict[str, Any]:
        """Lo que ve de la sala uno de sus miembros. Solo nombres: nada de cuentas ni correos."""
        host = self.members[self.host_id].user.username if self.host_id in self.members else None
        return {
            "code": self.code,
            "game": self.game.id,
            "game_name": self.game.name,
            "status": self.status.value,
            "you": self.members[viewer_id].user.username if viewer_id in self.members else None,
            "host": host,
            "members": [
                {
                    "name": member.user.username,
                    "connected": self.connected(member.user.id),
                    "host": member.user.id == self.host_id,
                }
                for member in self.members.values()
            ],
            "min_people": MIN_PEOPLE,
            "max_people": self.max_people,
            "options": self.options.model_dump(exclude={"player_name"}),
            "fields": describe_options(type(self.options)),
            "can_start": self.status == SalaStatus.WAITING and len(self.members) >= MIN_PEOPLE,
            # Ya se jugó una partida: su mesa final se sigue viendo hasta la siguiente.
            "game_over": self.session is not None and self.session.finished,
            # Se sienta en la partida en curso (o se sentó en la última): tiene mesa que ver.
            "seated": viewer_id in self.seated,
            "rematch": self._describe_rematch(viewer_id),
        }

    def _describe_rematch(self, viewer_id: int) -> dict[str, Any] | None:
        """La revancha, tal como la ve uno: quién la acepta y qué puede hacer él."""
        rematch = self.rematch
        if rematch is None or self.status != SalaStatus.WAITING:
            return None
        stake = _stake(rematch.options)
        problem = None
        if viewer_id in rematch.short:
            problem = (
                f"No te llegan las fichas: tienes {rematch.short[viewer_id]} libres"
                f" y la mesa pide {stake}"
            )
        return {
            "players": [
                {
                    "name": self.members[user_id].user.username,
                    "accepted": user_id in rematch.accepted,
                    "connected": self.connected(user_id),
                    "short": user_id in rematch.short,  # no le llegan las fichas
                }
                for user_id in rematch.players
            ],
            "eligible": viewer_id in rematch.players,
            "accepted": viewer_id in rematch.accepted,
            "problem": problem,
            "can_start_now": viewer_id == self.host_id and self._rematch_people(viewer_id) is not None,
        }

    def _rematch_people(self, host_id: int) -> list[int] | None:
        """Con quién empezaría ya la revancha el anfitrión: quienes la aceptan y él mismo.

        None si no puede: no la jugó, no le llegan las fichas o no hay dos personas.
        """
        rematch = self.rematch
        if rematch is None or host_id not in rematch.players or host_id in rematch.short:
            return None
        people = [uid for uid in rematch.players if uid in rematch.accepted or uid == host_id]
        return people if len(people) >= MIN_PEOPLE else None

    def _check_chips(self) -> None:
        """Mira a quién de la revancha no le llegan las fichas (y si lo había aceptado, ya no)."""
        rematch = self.rematch
        stake = _stake(rematch.options) if rematch else 0
        if rematch is None or not stake or self.free_chips is None:
            if rematch is not None:
                rematch.short.clear()
            return
        rematch.short = {}
        for user_id in rematch.players:
            free = self.free_chips(self.members[user_id].user)
            if free < stake:
                rematch.short[user_id] = free
                rematch.accepted.discard(user_id)

    async def send_all(self, message: dict[str, Any]) -> None:
        """Un aviso para todas las conexiones de la sala (por ejemplo, una reacción)."""
        await asyncio.gather(*(viewer.send(message) for viewer in list(self.viewers) if viewer.send))

    async def broadcast(self) -> None:
        """Cada conexión recibe lo que ve de la sala. Una conexión que falla no frena a las demás."""
        if self.rematch is not None and self.status == SalaStatus.WAITING:
            self._check_chips()  # el saldo puede haber cambiado (una partida, las fichas diarias…)
        await asyncio.gather(*(viewer.push() for viewer in list(self.viewers)))

    async def broadcast_state(self) -> None:
        """Cada conexión recibe lo que ve de la partida. Si ha terminado, la sala vuelve a la espera."""
        await asyncio.gather(*(viewer.push_state() for viewer in list(self.viewers)))
        if self.status == SalaStatus.PLAYING and self.session is not None and self.session.finished:
            self.status = SalaStatus.WAITING
            self._offer_rematch()
            await self.broadcast()

    def _offer_rematch(self) -> None:
        """Al terminar la partida se ofrece la revancha a quienes la jugaron y siguen aquí."""
        players = [user_id for user_id in self.seated if user_id in self.members]
        if len(players) < MIN_PEOPLE or self.session is None:
            self.rematch = None  # no quedan dos personas que la jugaran
            return
        self.rematch = Rematch(
            players=players,
            options=self.played_options or self.options,
            bot_names=tuple(getattr(self.session, "bot_names", ())),
        )

    async def close_viewers(self, user_id: int | None, reason: str) -> None:
        """Cierra las conexiones de una persona (o de todas, con None)."""
        leaving = [v for v in self.viewers if user_id is None or v.user_id == user_id]
        self.viewers = [v for v in self.viewers if v not in leaving]
        for viewer in leaving:
            await viewer.close(LEFT, reason)


class Salas:
    """Todas las salas abiertas del servidor."""

    def __init__(
        self,
        limit: int = MAX_SALAS,
        clock: Callable[[], float] = time.monotonic,
        free_chips: FreeChips | None = None,
    ) -> None:
        self.limit = limit
        self.clock = clock
        self.free_chips = free_chips  # para saber a quién no le llegan las fichas de la revancha
        # Cómo se crea la partida de una sala. Lo pone el servidor; hace falta para
        # que la revancha empiece sola (al aceptarla todos, o al irse alguien).
        self.make_room: MakeRoom | None = None
        self._by_code: dict[str, Sala] = {}

    def __len__(self) -> int:
        return len(self._by_code)

    def get(self, text: str) -> Sala | None:
        code = normalize_code(text)
        return self._by_code.get(code) if code else None

    def of_user(self, user_id: int) -> Sala | None:
        """La sala en la que está una persona, si está en alguna."""
        return next((sala for sala in self._by_code.values() if user_id in sala.members), None)

    def seated_chips(self, user_id: int) -> int:
        """Fichas de su cuenta sentadas en partidas de salas.

        Se mira en todas, no solo en la suya: quien acaba de irse puede tener
        aún fichas en juego en la mano que se termina sin él.
        """
        return sum(
            sala.session.seated_chips(user_id)
            for sala in self._by_code.values()
            if sala.session is not None
        )

    async def create(self, game: GameInfo, host: User) -> Sala:
        """Una sala nueva con `host` de anfitrión. Si estaba esperando en otra, sale de ella."""
        if game.room_options is None:
            raise SalaError("Ese juego no se puede jugar en una sala")
        await self._leave_waiting_room(host)
        self.sweep()
        if len(self._by_code) >= self.limit:
            raise SalaError("Hay demasiadas salas abiertas. Prueba otra vez en un rato.")
        code = new_code(lambda candidate: candidate in self._by_code)
        now = self.clock()
        sala = Sala(code, game, host.id, game.room_options(), idle_since=now, free_chips=self.free_chips)
        sala.members[host.id] = Member(host, now)
        self._by_code[code] = sala
        return sala

    async def join(self, text: str, user: User) -> Sala:
        """Entra en una sala con su código. Quien ya es miembro vuelve a su sitio."""
        self.sweep()
        sala = self.get(text)
        if sala is None:
            raise SalaNotFound("No hay ninguna sala con ese código")
        if user.id in sala.members:
            return sala  # vuelve: el sitio era suyo
        if sala.status != SalaStatus.WAITING:
            raise SalaError("La partida de esta sala ya ha empezado")
        if len(sala.members) >= sala.max_people:
            raise SalaError("La sala está llena")
        await self._leave_waiting_room(user)
        sala.members[user.id] = Member(user, self.clock())
        sala._fit_bots()
        await sala.broadcast()
        return sala

    async def start(self, sala: Sala, user_id: int, make_room: MakeRoom | None = None) -> None:
        """El anfitrión empieza la partida, con todas las personas de la sala sentadas."""
        if user_id != sala.host_id:
            raise SalaError("Solo el anfitrión puede empezar la partida")
        if sala.status != SalaStatus.WAITING:
            raise SalaError("La partida ya ha empezado")
        if len(sala.members) < MIN_PEOPLE:
            raise SalaError("Hacen falta al menos dos personas para empezar")
        if sala.game.create_room is None:
            raise SalaError("Ese juego no se puede jugar en una sala")
        await self._launch(sala, Seating(tuple(sala.members.values()), sala.options), make_room)

    async def _launch(self, sala: Sala, seating: Seating, make_room: MakeRoom | None = None) -> None:
        """Crea la partida con quienes se sientan y la empieza. La revancha que hubiera, se cierra."""
        make_room = make_room or self.make_room
        if make_room is None:
            raise SalaError("Ese juego no se puede jugar en una sala")
        session = make_room(sala, seating)  # salta con SalaError si alguien no puede sentarse
        if sala.session is not None:
            sala.session.close()  # la partida anterior, ya terminada
        session.listener = sala.broadcast_state
        sala.session = session
        sala.seated = tuple(member.user.id for member in seating.people)
        sala.played_options = seating.options
        sala.rematch = None
        sala.status = SalaStatus.PLAYING
        await sala.broadcast()
        session.start()

    # --- Revancha ---

    async def want_rematch(self, sala: Sala, user_id: int, want: bool) -> None:
        """Acepta la revancha (o deja de aceptarla). Si ya la aceptan todos los conectados, empieza."""
        rematch = sala.rematch
        if rematch is None or sala.status != SalaStatus.WAITING:
            raise SalaError("No hay ninguna revancha pendiente")
        if user_id not in rematch.players:
            raise SalaError("La revancha es para quienes jugaron la partida anterior")
        if want == (user_id in rematch.accepted):
            raise SalaError("Ya has aceptado la revancha" if want else "No habías aceptado la revancha")
        if want:
            stake = _stake(rematch.options)
            if stake and sala.free_chips is not None:
                free = sala.free_chips(sala.members[user_id].user)
                if free < stake:
                    rematch.short[user_id] = free
                    raise SalaError(f"No te llegan las fichas: tienes {free} libres y la mesa pide {stake}")
            rematch.short.pop(user_id, None)
            rematch.accepted.add(user_id)
        else:
            rematch.accepted.discard(user_id)
        if not await self.check_rematch(sala, quiet=False):
            await sala.broadcast()

    async def rematch_now(self, sala: Sala, user_id: int) -> None:
        """El anfitrión empieza ya la revancha con quienes la han aceptado."""
        rematch = sala.rematch
        if rematch is None or sala.status != SalaStatus.WAITING:
            raise SalaError("No hay ninguna revancha pendiente")
        if user_id != sala.host_id:
            raise SalaError("Solo el anfitrión puede empezar la revancha")
        if user_id not in rematch.players:
            raise SalaError("La revancha es para quienes jugaron la partida anterior")
        if user_id in rematch.short:
            raise SalaError("No te llegan las fichas para la revancha")
        people = sala._rematch_people(user_id)
        if people is None:
            raise SalaError("Hacen falta al menos dos personas que acepten la revancha")
        await self._start_rematch(sala, people)

    async def check_rematch(self, sala: Sala, quiet: bool = True) -> bool:
        """Si todas las personas conectadas que jugaron aceptan la revancha (y son dos o más), empieza.

        Se mira cada vez que alguien la acepta, se va o se desconecta. Devuelve
        True si ha empezado. Si no se puede crear la partida, con `quiet` no
        pasa nada (la revancha sigue ofrecida); sin él, salta el `SalaError`.
        """
        rematch = sala.rematch
        if rematch is None or sala.status != SalaStatus.WAITING or self.make_room is None:
            return False
        connected = [uid for uid in rematch.players if sala.connected(uid)]
        if len(rematch.accepted) < MIN_PEOPLE or any(uid not in rematch.accepted for uid in connected):
            return False
        people = [uid for uid in rematch.players if uid in rematch.accepted]
        try:
            await self._start_rematch(sala, people)
        except SalaError:
            if not quiet:
                raise
            return False
        return True

    async def _start_rematch(self, sala: Sala, people: list[int]) -> None:
        rematch = sala.rematch
        assert rematch is not None
        seating = Seating(
            people=tuple(sala.members[uid] for uid in people),  # en sus asientos de antes
            options=rematch.options,
            bot_names=rematch.bot_names,
        )
        await self._launch(sala, seating)

    # --- Reacciones ---

    async def react(self, sala: Sala, user_id: int, reaction: str) -> bool:
        """Manda una reacción a toda la sala. Las que llegan demasiado seguidas se ignoran."""
        if reaction not in REACTIONS:
            raise SalaError("Esa reacción no existe")
        if user_id not in sala.members:
            raise SalaError("No estás en esta sala")
        now = self.clock()
        last = sala.last_reaction.get(user_id)
        if last is not None and now - last < REACTION_EVERY:
            return False
        sala.last_reaction[user_id] = now
        name = sala.members[user_id].user.username
        await sala.send_all({"type": "reaction", "reaction": {"name": name, "id": reaction}})
        return True

    async def leave(self, sala: Sala, user_id: int) -> None:
        """Sale de la sala. Si era el anfitrión, lo pasa a ser quien llegó antes.

        Con la partida empezada, salir es abandonarla: cada juego decide qué pasa
        con su sitio, y ya no se puede volver a ella.
        """
        if user_id not in sala.members:
            return
        if sala.status == SalaStatus.PLAYING and sala.session is not None:
            sala.session.abandon(user_id)
        del sala.members[user_id]
        await sala.close_viewers(user_id, "Has salido de la sala")
        if not sala.members:
            await self.close(sala, "La sala se ha cerrado")
            return
        if sala.host_id == user_id:
            sala.host_id = next(iter(sala.members))
        rematch = sala.rematch
        if rematch is not None and user_id in rematch.players:
            rematch.players.remove(user_id)
            rematch.accepted.discard(user_id)
            rematch.short.pop(user_id, None)
            if len(rematch.players) < MIN_PEOPLE:
                sala.rematch = None  # ya no quedan dos personas de la partida
            elif await self.check_rematch(sala):
                return  # los que quedan ya la habían aceptado: empieza
        await sala.broadcast()

    async def close(self, sala: Sala, reason: str) -> None:
        self._by_code.pop(sala.code, None)
        if sala.session is not None:
            sala.session.close()
        await sala.close_viewers(None, reason)

    def connect(self, sala: Sala, viewer: Viewer) -> None:
        sala.viewers.append(viewer)
        sala.idle_since = None

    def disconnect(self, sala: Sala, viewer: Viewer) -> None:
        if viewer in sala.viewers:
            sala.viewers.remove(viewer)
        if not sala.viewers:
            sala.idle_since = self.clock()

    def sweep(self) -> None:
        """Cierra las salas en las que hace rato que no hay nadie conectado."""
        now = self.clock()
        for code, sala in list(self._by_code.items()):
            if not sala.viewers and sala.idle_since is not None and now - sala.idle_since > IDLE_SECONDS:
                del self._by_code[code]
                if sala.session is not None:
                    sala.session.close()

    async def _leave_waiting_room(self, user: User) -> None:
        """Cada persona está en una sola sala: para entrar en otra, sale de la que esperaba."""
        current = self.of_user(user.id)
        if current is None:
            return
        if current.status != SalaStatus.WAITING:
            raise SalaError(f"Ya estás jugando en la sala {current.code}")
        await self.leave(current, user.id)
