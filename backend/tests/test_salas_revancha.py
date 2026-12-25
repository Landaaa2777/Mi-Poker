"""Salas: la revancha al terminar una partida y las reacciones rápidas."""

import anyio
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from accounts import Cost
from core.bots import BOT_NAMES, pick_names
from server.app import create_app
from server.salas import REACTION_EVERY, REACTIONS

PASSWORD = "una clave de prueba"


# --- Ayudantes ---


class Clock:
    def __init__(self) -> None:
        self.now = 1_000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def app(tmp_path):
    # Sin pausas entre manos y con tiempo de sobra para decidir: nada se juega solo.
    return create_app(
        bot_delay=(0, 0),
        simulations=30,
        serve_frontend=False,
        database=tmp_path / "cuentas.db",
        password_cost=Cost(n=16, r=1, p=1),
        turn_seconds=30,
        pause_seconds=0,
    )


@pytest.fixture
def portal():
    with anyio.from_thread.start_blocking_portal() as portal:
        yield portal


@pytest.fixture
def browser(app, portal):
    def open_browser(name):
        client = TestClient(app)
        client.portal = portal
        assert client.post("/api/register", json={"username": name, "password": PASSWORD}).status_code == 201
        return client

    return open_browser


def create(client, game="poker"):
    return client.post("/api/salas", json={"game": game}).json()["code"]


def wait_for(socket, kind, check=lambda value: True, limit=300):
    """Lee mensajes hasta el primero de ese tipo que cumpla `check`, y devuelve su contenido."""
    for _ in range(limit):
        message = socket.receive_json()
        if message["type"] == kind:
            value = message.get(kind, message.get("message"))
            if check(value):
                return value
    raise AssertionError(f"No llegó ningún «{kind}» así")


def sala_of(app, code):
    return app.state.salas.get(code)


def end_game(app, portal, code):
    """Termina la partida de la sala, como si alguien se hubiera quedado con todo."""
    session = sala_of(app, code).session

    def finish():
        session.finished = True
        session.wake()

    portal.call(finish)


def over(sala):
    return sala["status"] == "waiting" and sala["rematch"] is not None


def accepted(sala):
    return {player["name"] for player in sala["rematch"]["players"] if player["accepted"]}


def playing(sala):
    return sala["status"] == "playing"


def seat_names(app, code):
    """Nombres de la mesa en orden de asiento (vale para los tres juegos)."""
    session = sala_of(app, code).session
    game = session.game
    if hasattr(game, "seats"):  # blackjack
        return [seat.name for seat in game.seats]
    return [player.name for player in game.players]


# --- Revancha ---


def test_the_rematch_starts_by_itself_with_the_same_seats_bots_and_options(app, browser, portal):
    ana, luis = browser("Ana"), browser("Luis")
    code = create(ana)
    luis.post(f"/api/salas/{code}")
    with ana.websocket_connect(f"/ws/sala/{code}") as a, luis.websocket_connect(f"/ws/sala/{code}") as b:
        a.send_json({"type": "configure", "options": {"bots": 2, "starting_stack": 2000}})
        a.send_json({"type": "start"})
        wait_for(a, "sala", playing)
        before = seat_names(app, code)
        first = sala_of(app, code).session
        assert wait_for(b, "sala", playing)["rematch"] is None  # jugando no hay revancha

        # Antes de terminar no se puede pedir.
        b.send_json({"type": "rematch", "want": True})
        assert wait_for(b, "error") == "No hay ninguna revancha pendiente"

        end_game(app, portal, code)
        for socket in (a, b):
            sala = wait_for(socket, "sala", over)
            assert sala["game_over"] and sala["seated"]
            rematch = sala["rematch"]
            assert [p["name"] for p in rematch["players"]] == ["Ana", "Luis"]
            assert rematch["eligible"] and not rematch["accepted"] and rematch["problem"] is None
        # Luis la acepta: los dos lo ven, y la puede deshacer.
        b.send_json({"type": "rematch", "want": True})
        assert accepted(wait_for(a, "sala", lambda s: over(s) and accepted(s))) == {"Luis"}
        mine = wait_for(b, "sala", lambda s: over(s) and accepted(s))
        assert mine["rematch"]["accepted"]
        b.send_json({"type": "rematch", "want": True})
        assert wait_for(b, "error") == "Ya has aceptado la revancha"
        b.send_json({"type": "rematch", "want": False})
        assert accepted(wait_for(a, "sala", lambda s: over(s) and not accepted(s))) == set()
        b.send_json({"type": "rematch", "want": False})
        assert wait_for(b, "error") == "No habías aceptado la revancha"
        b.send_json({"type": "rematch", "want": "sí"})
        assert "inválido" in wait_for(b, "error")
        # Los dos la aceptan: empieza sola, sin pasar por la espera.
        b.send_json({"type": "rematch", "want": True})
        a.send_json({"type": "rematch", "want": True})
        sala = wait_for(a, "sala", playing)
        assert sala["seated"] and sala["rematch"] is None
        second = sala_of(app, code).session
        assert second is not first and not second.finished
        assert seat_names(app, code) == before  # mismas personas, mismos bots, mismos asientos
        assert second.options.starting_stack == 2000 and second.options.bots == 2
        state = wait_for(b, "state")
        assert state["seats"][state["human_seat"]]["name"] == "Luis"


def test_the_host_can_start_now_with_those_who_accepted(app, browser, portal):
    ana, luis, eva = browser("Ana"), browser("Luis"), browser("Eva")
    code = create(ana, "prisma")
    luis.post(f"/api/salas/{code}")
    eva.post(f"/api/salas/{code}")
    with (
        ana.websocket_connect(f"/ws/sala/{code}") as a,
        luis.websocket_connect(f"/ws/sala/{code}") as b,
        eva.websocket_connect(f"/ws/sala/{code}") as e,
    ):
        a.send_json({"type": "configure", "options": {"bots": 1}})
        a.send_json({"type": "start"})
        wait_for(e, "sala", playing)
        bots = sala_of(app, code).session.bot_names
        end_game(app, portal, code)
        wait_for(a, "sala", over)
        # Solo Luis la acepta: Eva no, así que no empieza sola.
        b.send_json({"type": "rematch", "want": True})
        sala = wait_for(a, "sala", lambda s: over(s) and accepted(s))
        assert sala["rematch"]["can_start_now"]  # Ana y Luis: ya son dos
        assert not wait_for(b, "sala", lambda s: over(s) and accepted(s))["rematch"]["can_start_now"]
        # Solo el anfitrión puede empezarla ya.
        b.send_json({"type": "rematch_now"})
        assert wait_for(b, "error") == "Solo el anfitrión puede empezar la revancha"
        a.send_json({"type": "rematch_now"})
        sala = wait_for(e, "sala", playing)
        assert not sala["seated"]  # Eva se queda en la sala, esperando la siguiente
        session = sala_of(app, code).session
        assert set(session.seat_of) == {1, 2}  # los ids de Ana y Luis
        assert session.bot_names == bots
        assert seat_names(app, code)[:2] == ["Ana", "Luis"]
        # Eva no recibe la mesa ni puede jugar en ella.
        assert wait_for(b, "state")["players"][1]["name"] == "Luis"
        e.send_json({"type": "draw"})
        assert wait_for(e, "error") == "Ya no estás en esta partida"
        e.send_json({"type": "react", "id": "uf"})
        message = e.receive_json()
        assert message == {"type": "reaction", "reaction": {"name": "Eva", "id": "uf"}}  # nada de mesa para ella
        # Al terminar, la revancha es solo para quienes jugaron; Eva entra en la siguiente normal.
        end_game(app, portal, code)
        sala = wait_for(e, "sala", over)
        assert [p["name"] for p in sala["rematch"]["players"]] == ["Ana", "Luis"]
        assert not sala["rematch"]["eligible"] and not sala["seated"]
        e.send_json({"type": "rematch", "want": True})
        assert wait_for(e, "error") == "La revancha es para quienes jugaron la partida anterior"
        a.send_json({"type": "start"})
        assert wait_for(e, "sala", playing)["seated"]


def test_newcomers_wait_and_the_rematch_does_not_wait_for_them(app, browser, portal):
    ana, luis, eva = browser("Ana"), browser("Luis"), browser("Eva")
    code = create(ana)
    luis.post(f"/api/salas/{code}")
    with ana.websocket_connect(f"/ws/sala/{code}") as a, luis.websocket_connect(f"/ws/sala/{code}") as b:
        a.send_json({"type": "start"})
        wait_for(a, "sala", playing)
        end_game(app, portal, code)
        wait_for(a, "sala", over)
        assert eva.post(f"/api/salas/{code}").status_code == 200  # tras la partida se puede entrar
        with eva.websocket_connect(f"/ws/sala/{code}") as e:
            sala = wait_for(e, "sala", over)
            assert not sala["rematch"]["eligible"] and not sala["seated"]
            a.send_json({"type": "rematch", "want": True})
            b.send_json({"type": "rematch", "want": True})
            sala = wait_for(e, "sala", playing)
            assert not sala["seated"]
            assert sala_of(app, code).seated == (1, 2)


def test_a_disconnected_player_does_not_block_the_rematch(app, browser, portal):
    ana, luis, eva = browser("Ana"), browser("Luis"), browser("Eva")
    code = create(ana, "blackjack")
    luis.post(f"/api/salas/{code}")
    eva.post(f"/api/salas/{code}")
    with (
        ana.websocket_connect(f"/ws/sala/{code}") as a,
        luis.websocket_connect(f"/ws/sala/{code}") as b,
        eva.websocket_connect(f"/ws/sala/{code}") as e,
    ):
        a.send_json({"type": "start"})
        wait_for(a, "sala", playing)
        end_game(app, portal, code)
        wait_for(a, "sala", over)
        a.send_json({"type": "rematch", "want": True})
        b.send_json({"type": "rematch", "want": True})
        sala = wait_for(a, "sala", lambda s: over(s) and len(accepted(s)) == 2)
        assert not sala["rematch"]["players"][2]["accepted"]  # falta Eva
        e.close()  # Eva cierra la pestaña: era la única que faltaba
        sala = wait_for(a, "sala", playing)
        assert sala_of(app, code).seated == (1, 2)
        assert 3 in sala_of(app, code).members  # sigue en la sala, para la siguiente


def test_without_enough_chips_you_cannot_accept_until_the_host_lowers_them(app, browser, portal):
    ana, luis = browser("Ana"), browser("Luis")
    code = create(ana)
    luis.post(f"/api/salas/{code}")
    with ana.websocket_connect(f"/ws/sala/{code}") as a, luis.websocket_connect(f"/ws/sala/{code}") as b:
        a.send_json({"type": "start"})
        wait_for(a, "sala", playing)
        end_game(app, portal, code)
        wait_for(a, "sala", over)
        a.send_json({"type": "rematch", "want": True})
        wait_for(b, "sala", lambda s: over(s) and accepted(s) == {"Ana"})
        store = app.state.accounts
        store.add_chips(store.authenticate("Luis", PASSWORD), -9_500)  # a Luis le quedan 500
        b.send_json({"type": "rematch", "want": True})
        assert wait_for(b, "error") == "No te llegan las fichas: tienes 500 libres y la mesa pide 1000"
        # Las mismas opciones no cambian nada: Ana sigue aceptándola.
        a.send_json({"type": "configure", "options": {"starting_stack": 1000}})  # igual: no cambia nada
        b.send_json({"type": "rematch", "want": False})
        assert wait_for(b, "error") == "No habías aceptado la revancha"
        # La anfitriona baja las fichas: vale para la revancha y hay que volver a aceptarla.
        a.send_json({"type": "configure", "options": {"starting_stack": 500}})
        sala = wait_for(b, "sala", lambda s: over(s) and s["options"]["starting_stack"] == 500)
        assert accepted(sala) == set() and sala["rematch"]["problem"] is None
        b.send_json({"type": "rematch", "want": True})
        a.send_json({"type": "rematch", "want": True})
        wait_for(a, "sala", playing)
        assert sala_of(app, code).session.options.starting_stack == 500


def test_the_short_player_is_shown_to_everyone(app, browser, portal):
    ana, luis = browser("Ana"), browser("Luis")
    code = create(ana)
    luis.post(f"/api/salas/{code}")
    store = app.state.accounts
    with ana.websocket_connect(f"/ws/sala/{code}") as a, luis.websocket_connect(f"/ws/sala/{code}") as b:
        a.send_json({"type": "start"})
        wait_for(a, "sala", playing)
        store.add_chips(store.authenticate("Luis", PASSWORD), -9_500)
        end_game(app, portal, code)
        sala = wait_for(a, "sala", over)
        assert [p["short"] for p in sala["rematch"]["players"]] == [False, True]
        assert wait_for(b, "sala", over)["rematch"]["problem"].startswith("No te llegan las fichas")
        # Con Luis sin fichas, Ana no tiene con quién empezarla ya.
        assert not sala["rematch"]["can_start_now"]
        a.send_json({"type": "rematch_now"})
        assert wait_for(a, "error") == "Hacen falta al menos dos personas que acepten la revancha"


def test_if_the_host_leaves_the_new_host_runs_the_rematch(app, browser, portal):
    ana, luis, eva = browser("Ana"), browser("Luis"), browser("Eva")
    code = create(ana)
    luis.post(f"/api/salas/{code}")
    eva.post(f"/api/salas/{code}")
    with luis.websocket_connect(f"/ws/sala/{code}") as b, eva.websocket_connect(f"/ws/sala/{code}") as e:
        with ana.websocket_connect(f"/ws/sala/{code}") as a:
            a.send_json({"type": "start"})
            wait_for(a, "sala", playing)
            end_game(app, portal, code)
            wait_for(a, "sala", over)
            e.send_json({"type": "rematch", "want": True})
            wait_for(b, "sala", lambda s: over(s) and accepted(s) == {"Eva"})
            a.send_json({"type": "leave"})
            with pytest.raises(WebSocketDisconnect):
                while True:
                    a.receive_json()
        sala = wait_for(b, "sala", lambda s: over(s) and s["host"] == "Luis")
        assert [p["name"] for p in sala["rematch"]["players"]] == ["Luis", "Eva"]
        assert sala["rematch"]["can_start_now"]
        b.send_json({"type": "rematch_now"})
        wait_for(e, "sala", playing)
        assert seat_names(app, code)[:2] == ["Luis", "Eva"]
        # Si se va alguien y ya no quedan dos que la jugaran, no hay revancha.
        end_game(app, portal, code)
        wait_for(b, "sala", over)
        e.send_json({"type": "leave"})
        with pytest.raises(WebSocketDisconnect):
            while True:
                e.receive_json()
        sala = wait_for(b, "sala", lambda s: [m["name"] for m in s["members"]] == ["Luis"])
        assert sala["rematch"] is None


def test_leaving_can_complete_the_rematch(app, browser, portal):
    ana, luis, eva = browser("Ana"), browser("Luis"), browser("Eva")
    code = create(ana, "prisma")
    luis.post(f"/api/salas/{code}")
    eva.post(f"/api/salas/{code}")
    with (
        ana.websocket_connect(f"/ws/sala/{code}") as a,
        luis.websocket_connect(f"/ws/sala/{code}") as b,
        eva.websocket_connect(f"/ws/sala/{code}") as e,
    ):
        a.send_json({"type": "start"})
        wait_for(a, "sala", playing)
        end_game(app, portal, code)
        wait_for(a, "sala", over)
        a.send_json({"type": "rematch", "want": True})
        b.send_json({"type": "rematch", "want": True})
        wait_for(a, "sala", lambda s: over(s) and len(accepted(s)) == 2)
        assert eva.post(f"/api/salas/{code}/salir").status_code == 200  # Eva se va: ya están todos
        wait_for(a, "sala", playing)
        with pytest.raises(WebSocketDisconnect):
            while True:
                e.receive_json()


def test_changing_the_game_cancels_the_rematch(app, browser, portal):
    ana, luis = browser("Ana"), browser("Luis")
    code = create(ana)
    luis.post(f"/api/salas/{code}")
    with ana.websocket_connect(f"/ws/sala/{code}") as a, luis.websocket_connect(f"/ws/sala/{code}") as b:
        a.send_json({"type": "start"})
        wait_for(a, "sala", playing)
        end_game(app, portal, code)
        wait_for(b, "sala", over)
        a.send_json({"type": "configure", "game": "prisma", "options": {}})
        sala = wait_for(b, "sala", lambda s: s["game"] == "prisma")
        assert sala["rematch"] is None
        b.send_json({"type": "rematch", "want": True})
        assert wait_for(b, "error") == "No hay ninguna revancha pendiente"
        a.send_json({"type": "rematch_now"})
        assert wait_for(a, "error") == "No hay ninguna revancha pendiente"


def test_rematch_needs_two_people_from_the_last_game(app, browser):
    ana, luis = browser("Ana"), browser("Luis")
    code = create(ana)
    luis.post(f"/api/salas/{code}")
    with ana.websocket_connect(f"/ws/sala/{code}") as a:
        a.send_json({"type": "start"})
        wait_for(a, "sala", playing)
        with luis.websocket_connect(f"/ws/sala/{code}") as b:
            wait_for(b, "state")
            b.send_json({"type": "leave"})  # Luis abandona: Ana se queda sola y gana
            with pytest.raises(WebSocketDisconnect):
                while True:
                    b.receive_json()
        sala = wait_for(a, "sala", lambda s: s["status"] == "waiting")
        assert sala["game_over"] and sala["rematch"] is None


# --- Reacciones ---


def test_reactions_reach_everyone_in_the_sala(app, browser):
    ana, luis = browser("Ana"), browser("Luis")
    code = create(ana)
    luis.post(f"/api/salas/{code}")
    clock = Clock()
    app.state.salas.clock = clock
    with ana.websocket_connect(f"/ws/sala/{code}") as a, luis.websocket_connect(f"/ws/sala/{code}") as b:
        wait_for(a, "sala", lambda s: all(m["connected"] for m in s["members"]))
        # En la sala de espera, también.
        b.send_json({"type": "react", "id": "fuego"})
        for socket in (a, b):
            assert wait_for(socket, "reaction") == {"name": "Luis", "id": "fuego"}
        # Una cada 2 segundos como mucho: la de más se ignora, sin contestar.
        # Como una reacción ignorada no contesta, tras cada una se manda un id
        # inválido y se espera su error: así sabemos que el servidor ya la ha
        # mirado antes de mover el reloj (si no, el test dependería de la suerte).
        def processed(socket):
            socket.send_json({"type": "react", "id": "sincronizar"})
            wait_for(socket, "error")

        b.send_json({"type": "react", "id": "risa"})
        processed(b)
        clock.now += REACTION_EVERY - 0.1
        b.send_json({"type": "react", "id": "uf"})
        processed(b)
        clock.now += 0.2
        b.send_json({"type": "react", "id": "aplauso"})
        assert wait_for(a, "reaction") == {"name": "Luis", "id": "aplauso"}
        # Cada persona tiene su propio freno.
        a.send_json({"type": "react", "id": "buena-mano"})
        assert wait_for(b, "reaction") == {"name": "Luis", "id": "aplauso"}
        assert wait_for(b, "reaction") == {"name": "Ana", "id": "buena-mano"}
        # Solo los ids de la lista: nada de texto libre.
        clock.now += 10
        for wrong in ("hola", "<b>", "", "Aplauso"):
            a.send_json({"type": "react", "id": wrong})
            assert "inválido" in wait_for(a, "error")
        a.send_json({"type": "react", "id": "fuego", "text": "hola"})
        assert "inválido" in wait_for(a, "error")
        a.send_json({"type": "react", "id": 3})
        assert "inválido" in wait_for(a, "error")
        # Durante la partida, igual.
        a.send_json({"type": "start"})
        wait_for(b, "state")
        a.send_json({"type": "react", "id": "sorpresa"})
        assert wait_for(b, "reaction") == {"name": "Ana", "id": "sorpresa"}


def test_the_reaction_list_is_closed_and_small():
    assert len(REACTIONS) == 6 and len(set(REACTIONS)) == 6
    assert all(reaction.isascii() and reaction == reaction.lower() for reaction in REACTIONS)


# --- Los mismos bots ---


def test_bot_names_prefer_the_last_ones():
    assert pick_names(3, prefer=["Vela", "Coral", "Musgo"]) == ["Vela", "Coral", "Musgo"]
    names = pick_names(3, taken=["coral"], prefer=["Vela", "Coral", "Vela"])
    assert names[0] == "Vela" and "Coral" not in names and len(set(names)) == 3
    assert set(pick_names(2, prefer=["Nadie"])) <= set(BOT_NAMES)
