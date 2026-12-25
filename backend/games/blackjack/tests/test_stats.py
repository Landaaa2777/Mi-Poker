"""Estadísticas del blackjack: qué deja cada ronda, contra bots, en las salas y en el perfil."""

import asyncio
import json
import random
import time

import anyio
import pytest
from fastapi.testclient import TestClient

from accounts import Cost
from core.cards import parse_cards
from core.room import ROOM_LEVEL
from core.stats import BOTS_SCOPE
from core.testing import FakeAccount, room_context, until
from games.blackjack.engine import Action, Phase, Shoe
from games.blackjack.protocol import BlackjackConfig, RoomConfig
from games.blackjack.room import BlackjackRoom
from games.blackjack.session import BlackjackSession
from games.blackjack.stats import STATS, round_record
from games.blackjack.tests.helpers import rigged
from games.blackjack.tests.test_server import Table, blackjack_url
from server.app import create_app
from tests.test_salas_partidas import create, wait_for

JOKER = {"username": "Joker", "password": "una clave de prueba"}
KEYS = [stat.key for stat in STATS.fields]


def counts(game, seat=0, before=1000):
    """Lo que apunta la ronda terminada: contadores, récords y racha, todo junto."""
    record = round_record(game, seat, before)
    assert record.game == "blackjack" and record.scope == BOTS_SCOPE and record.variant == ""
    return {**record.counts, **record.records, "streak": record.streaks["win_streak"]}


def only(**expected):
    """Lo esperado, con 0 en todo lo demás (una ronda jugada)."""
    base = dict.fromkeys(KEYS, 0) | {"rounds_played": 1, "streak": None}
    del base["win_streak"]  # la racha va en "streak": True, False o None
    return base | expected


# --- Lo que deja cada ronda ---


def test_a_natural_blackjack():
    game = rigged("Ah 9d Kc 7s")  # yo: A K; crupier: 9 y 7 tapado
    game.start_round({0: 100})
    assert counts(game) == only(
        rounds_won=1, balance=150, biggest_win=150, hands_played=1, hands_won=1, blackjacks=1, streak=True
    )


def test_a_natural_against_the_dealer_blackjack_is_a_push_that_keeps_the_streak():
    game = rigged("Ah Kd Tc As")  # yo: A 10; el crupier, K y As tapado
    game.start_round({0: 100})
    assert counts(game) == only(hands_played=1, hands_pushed=1, blackjacks=1)


def test_losing_cuts_the_streak():
    game = rigged("Th 9d 7c Ts")  # 17 contra 19
    game.start_round({0: 100})
    game.act(0, Action.STAND)
    assert counts(game) == only(balance=-100, hands_played=1, hands_lost=1, streak=False)


def test_each_hand_after_splitting_counts_and_so_does_the_double():
    # Yo: 8 8; crupier 6, tapa 10. Al dividir: 8+3 (doblo y saco K: 21) y 8+9 (17).
    game = rigged("8h 6d 8c Ts 3h Kd 9c 2c")
    game.start_round({0: 100})
    game.act(0, Action.SPLIT)
    game.act(0, Action.DOUBLE)
    game.act(0, Action.STAND)  # el crupier saca 18: gana la doblada y pierde la otra
    assert counts(game) == only(
        rounds_won=1, balance=100, biggest_win=100, hands_played=2, hands_won=1, hands_lost=1,
        doubles=1, doubles_won=1, splits=1, streak=True,
    )


def test_insurance_taken_and_paid():
    game = rigged("9h Ad 9c Ks")  # el crupier tiene blackjack: el seguro paga 2 a 1
    game.start_round({0: 100})
    game.insure(0, True)
    assert game.phase == Phase.COMPLETE
    # Pierdo los 100 de la mano y el seguro me devuelve 150 de los 50 que puse: quedo igual.
    assert counts(game) == only(hands_played=1, hands_lost=1, insurance_taken=1, insurance_won=1)


def test_insurance_taken_and_lost():
    game = rigged("Th Ad 9c 7s")  # el crupier no tiene blackjack: 19 contra 18
    game.start_round({0: 100})
    game.insure(0, True)
    game.act(0, Action.STAND)
    assert counts(game) == only(
        rounds_won=1, balance=50, biggest_win=50, hands_played=1, hands_won=1, insurance_taken=1, streak=True
    )


def test_surrendering_counts_as_a_lost_hand():
    game = rigged("Th Td 6c 9s", surrender=True)  # 16 contra un 10
    game.start_round({0: 100})
    game.act(0, Action.SURRENDER)
    assert counts(game) == only(balance=-50, hands_played=1, hands_lost=1, streak=False)


def test_only_my_own_seat_counts():
    # Dos jugadores: el del asiento 0 divide sus 8 y se planta en las dos; yo (asiento 1), con 20.
    game = rigged("8h Th 6d 8c Tc Ts 9h 9c 5d", players=2)
    game.start_round({0: 100, 1: 100})
    game.act(0, Action.SPLIT)
    game.act(0, Action.STAND)
    game.act(0, Action.STAND)
    game.act(1, Action.STAND)  # el crupier tiene 16 y saca un 5: 21
    assert counts(game, seat=0)["splits"] == 1
    assert counts(game, seat=1) == only(balance=-100, hands_played=1, hands_lost=1, streak=False)


# --- Contra bots: se apunta cada ronda terminada, y ninguna a medias ---


def test_every_finished_round_is_recorded_once_and_a_round_left_halfway_is_not():
    async def scenario():
        account = FakeAccount()
        session = BlackjackSession(bot_delay=(0, 0), account=account, player_name="Joker")
        session.new_game(BlackjackConfig(bots=0, starting_stack=1000))
        session.game.shoe = Shoe(cards=parse_cards("Ah 9d Kc 7s Th 9d 7c Ts 9h 7d Tc 8s"))
        session.bet(100)  # blackjack natural: la ronda termina sola
        session.bet(100)
        session.act("stand")  # 17 contra 19
        assert [record.counts["balance"] for record in account.rounds] == [150, -100]
        assert all(record.scope == BOTS_SCOPE for record in account.rounds)
        session.bet(100)  # 19 contra 18: la dejo a medias empezando otra partida
        assert session.game.round_in_progress
        session.new_game(BlackjackConfig(bots=0, starting_stack=1000))
        assert len(account.rounds) == 2
        session.close()

    asyncio.run(scenario())


def test_the_bots_rounds_are_not_mine():
    async def scenario():
        account = FakeAccount()
        session = BlackjackSession(bot_delay=(0, 0), account=account, player_name="Joker")
        session.new_game(BlackjackConfig(bots=4, starting_stack=1000))
        for round_number in range(1, 6):
            session.bet(50)
            while session.game.round_in_progress:
                if session.game.phase == Phase.INSURANCE:
                    session.insure(False)
                elif session.game.to_act and session.game.to_act[0] == session.human_seat:
                    session.act("stand")
                else:
                    await asyncio.sleep(0.001)  # juegan los bots
            assert len(account.rounds) == round_number
        session.close()

    asyncio.run(scenario())


# --- En las salas: "Con amigos", y quien se va no cuenta ---


def test_rounds_in_a_sala_count_as_with_friends_and_whoever_leaves_does_not_count():
    async def scenario():
        room = BlackjackRoom(room_context(RoomConfig(), ("Ana", "Luis", "Eva")))
        # Los tres sacan 18; el crupier enseña un 9, tapa un 7 y, al pedir, se pasa con una K.
        room.game.shoe = Shoe(cards=parse_cards("Th Tc Td 9s 8h 8c 8d 7s Kh"))
        room.start()
        ana, luis, eva = (person.account for person in room.context.people)
        for user_id in (1, 2, 3):
            room.handle(user_id, json.dumps({"type": "bet", "amount": 50}))
        room.wake()
        await until(lambda: room.game.round_number == 1)
        room.abandon(3)  # Eva se va a media ronda: su mano se planta sola
        for user_id in (1, 2):
            await until(lambda: room.game.to_act is not None and room.game.to_act[0] == user_id - 1)
            room.handle(user_id, json.dumps({"type": "action", "action": "stand"}))
        await until(lambda: room.game.phase == Phase.COMPLETE)
        assert [record.scope for record in ana.rounds + luis.rounds] == [ROOM_LEVEL, ROOM_LEVEL]
        assert ana.rounds[0].counts["balance"] == 50 and ana.rounds[0].streaks["win_streak"] is True
        assert eva.rounds == []  # se fue: su ronda no cuenta
        assert eva.balance() == 10_050  # aunque lo ganado sí llega a su saldo
        room.close()

    asyncio.run(scenario())


# --- En el servidor y en el perfil ---


@pytest.fixture
def app(tmp_path):
    return create_app(
        bot_delay=(0, 0),
        serve_frontend=False,
        database=tmp_path / "cuentas.db",
        password_cost=Cost(n=16, r=1, p=1),
    )


@pytest.fixture
def joker(app):
    client = TestClient(app)
    assert client.post("/api/register", json=JOKER).status_code == 201
    return client


def blackjack(client):
    return next(game for game in client.get("/api/profile").json()["games"] if game["id"] == "blackjack")


def play_round(table, stack, rng):
    """Juega una ronda entera: a veces se asegura, dobla o divide. Devuelve el estado final."""
    state = table.request(type="bet", amount=min(rng.choice([10, 50, 100]), stack // 10 * 10))
    while state["phase"] not in ("complete", "betting"):
        if state["insurance_offered"]:
            state = table.request(type="insurance", take=rng.random() < 0.5)
        else:
            legal = state["legal_actions"]
            preferred = [action for action in ("split", "double") if action in legal]
            action = preferred[0] if preferred and rng.random() < 0.7 else rng.choice(["hit", "stand"])
            state = table.request(type="action", action=action)
    return state


def expected(finished, starting_stack):
    """Las estadísticas que deberían salir de unas rondas, vistas desde el cliente."""
    total = dict.fromkeys(KEYS, 0)
    streak = 0
    before = starting_stack
    for state in finished:
        seat = state["seats"][state["human_seat"]]
        mine = [event for event in state["events"] if event["seat"] == state["human_seat"]]
        hands = seat["hands"]
        delta = seat["stack"] - before
        before = seat["stack"]
        total["rounds_played"] += 1
        total["rounds_won"] += delta > 0
        total["balance"] += delta
        total["biggest_win"] = max(total["biggest_win"], delta)
        streak = streak + 1 if delta > 0 else 0 if delta < 0 else streak
        total["win_streak"] = max(total["win_streak"], streak)
        total["hands_played"] += len(hands)
        total["hands_won"] += sum(hand["result"] in ("win", "blackjack") for hand in hands)
        total["hands_lost"] += sum(hand["result"] in ("lose", "surrender") for hand in hands)
        total["hands_pushed"] += sum(hand["result"] == "push" for hand in hands)
        total["blackjacks"] += sum(hand["status"] == "blackjack" for hand in hands)
        total["doubles"] += sum(hand["doubled"] for hand in hands)
        total["doubles_won"] += sum(hand["doubled"] and hand["result"] == "win" for hand in hands)
        total["splits"] += sum(event["kind"] == "split" for event in mine)
        total["insurance_taken"] += any(e["kind"] == "insurance" and e["amount"] > 0 for e in mine)
        total["insurance_won"] += any(e["kind"] == "insurance_paid" and e["amount"] > 0 for e in mine)
    return total


def test_a_new_account_starts_from_zero(joker):
    section = blackjack(joker)
    assert section["name"] == "Blackjack" and section["played"] == "rounds_played"
    assert section["total"] == dict.fromkeys(KEYS, 0)
    assert section["breakdowns"] == [{"title": "Contra bots y con amigos", "heading": "Mesa", "rows": []}]
    assert [field["key"] for field in section["fields"]] == KEYS


def test_every_finished_round_is_counted_as_the_player_saw_it(joker):
    rng = random.Random(7)
    with joker.websocket_connect(blackjack_url(joker, None)) as socket:
        socket.receive_json()
        table = Table(socket)
        socket.send_json({"type": "new_game", "config": {"bots": 2, "starting_stack": 3000, "difficulty": "hard"}})
        table.receive()
        finished = []
        stack = 3000
        for _ in range(25):
            finished.append(play_round(table, stack, rng))
            stack = finished[-1]["seats"][finished[-1]["human_seat"]]["stack"]
            # Guardadas antes de que el cliente vea cómo acabó la ronda.
            assert blackjack(joker)["total"]["rounds_played"] == len(finished)
            if finished[-1]["human_out"]:
                break
    section = blackjack(joker)
    assert section["total"] == expected(finished, 3000)
    [row] = section["breakdowns"][0]["rows"]
    assert row["id"] == "bots" and row["name"] == "Contra bots" and row["stats"] == section["total"]


def test_a_failure_saving_the_stats_does_not_break_the_round(app, joker, monkeypatch, caplog):
    def broken(*_):
        raise OSError("disco lleno")

    monkeypatch.setattr(app.state.accounts, "record_round", broken)
    with joker.websocket_connect(blackjack_url(joker, None)) as socket:
        socket.receive_json()
        table = Table(socket)
        socket.send_json({"type": "new_game", "config": {"bots": 0, "starting_stack": 1000}})
        table.receive()
        final = table.play_round(bet=100)
    assert final["phase"] == "complete"
    assert "No se pudo guardar el resultado de una ronda" in caplog.text
    assert blackjack(joker)["total"]["rounds_played"] == 0
    # El saldo sí se apunta: va aparte de las estadísticas.
    assert final["balance"] == joker.get("/api/me").json()["user"]["balance"]


def test_rounds_in_a_sala_reach_each_profile_as_with_friends(tmp_path):
    app = create_app(
        bot_delay=(0, 0),
        serve_frontend=False,
        database=tmp_path / "cuentas.db",
        password_cost=Cost(n=16, r=1, p=1),
        turn_seconds=30,
        pause_seconds=0,
    )
    with anyio.from_thread.start_blocking_portal() as portal:
        people = []
        for name in ("Ana", "Luis"):
            client = TestClient(app)
            client.portal = portal
            assert client.post("/api/register", json={**JOKER, "username": name}).status_code == 201
            people.append(client)
        ana, luis = people
        code = create(ana, "blackjack")
        luis.post(f"/api/salas/{code}")
        with ana.websocket_connect(f"/ws/sala/{code}") as a, luis.websocket_connect(f"/ws/sala/{code}") as b:
            a.send_json({"type": "start"})
            wait_for(a, "state", lambda state: state["phase"] == "betting")
            a.send_json({"type": "bet", "amount": 50})
            b.send_json({"type": "bet", "amount": 50})
            session = app.state.salas.get(code).session
            sockets = {session.seat_of[1]: a, session.seat_of[2]: b}
            for _ in range(200):  # cada uno se planta (y rechaza el seguro) cuando le toca
                game = session.game
                if game.round_number == 1 and game.phase == Phase.COMPLETE:
                    break
                if game.phase == Phase.INSURANCE:
                    for seat, socket in sockets.items():
                        if game.seats[seat].insurance_pending:
                            socket.send_json({"type": "insurance", "take": False})
                elif game.phase == Phase.PLAYING and game.to_act and game.to_act[0] in sockets:
                    sockets[game.to_act[0]].send_json({"type": "action", "action": "stand"})
                time.sleep(0.03)
            for socket in (a, b):  # el estado que enseña el final llega cuando ya está apuntada
                wait_for(socket, "state", lambda state: state["phase"] == "complete", limit=500)
        for client in (ana, luis):
            [row] = blackjack(client)["breakdowns"][0]["rows"]
            assert (row["id"], row["name"], row["stats"]["rounds_played"]) == ("friends", "Con amigos", 1)
