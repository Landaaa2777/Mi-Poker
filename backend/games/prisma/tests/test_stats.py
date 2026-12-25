"""Estadísticas de Prisma: qué deja cada ronda, contra bots, en las salas y en el perfil."""

import asyncio
import json
import random

import pytest
from fastapi.testclient import TestClient

from accounts import Cost
from core.room import ROOM_LEVEL
from core.testing import FakeAccount, room_context, until
from games.prisma.engine import Color, Mode, Phase
from games.prisma.protocol import PrismaConfig, RoomConfig
from games.prisma.room import PrismaRoom
from games.prisma.session import PrismaSession
from games.prisma.stats import STATS, round_record
from games.prisma.tests.helpers import card_id, rigged, rigged_double
from games.prisma.tests.test_server import Table, play_any
from server.app import create_app

JOKER = {"username": "Joker", "password": "una clave de prueba"}
KEYS = [stat.key for stat in STATS.fields]
HALO = Color.HALO


def counts(game, seat, scope="medium"):
    """Lo que apunta la ronda terminada para `seat`: contadores y racha, todo junto."""
    record = round_record(game, seat, scope)
    assert record.game == "prisma" and record.scope == scope and record.variant == game.mode.value
    return {**record.counts, "streak": record.streaks["win_streak"]}


def only(**expected):
    """Lo esperado, con 0 en todo lo demás (una ronda jugada y no ganada)."""
    base = dict.fromkeys(KEYS, 0) | {"rounds_played": 1, "streak": False}
    del base["win_streak"]  # la racha va en "streak": True si ganó la ronda
    return base | expected


def move_to_deck(game, seat, code):
    """Quita una carta de una mano y la pone al fondo del mazo (las cartas en juego no cambian)."""
    card = next(card for card in game.players[seat].hand if card.code == code)
    game.players[seat].hand.remove(card)
    game.draw_pile.insert(0, card)


# --- Lo que deja cada ronda ---


def test_winning_and_losing_a_round():
    game = rigged(["panal-1", "halo-9"], "panal-7")
    game.play(0, card_id(game, 0, "panal-1"))
    assert counts(game, 0) == only(rounds_won=1, streak=True)
    assert counts(game, 1) == only()


def test_catching_and_being_caught():
    # Me quedo con una carta sin decir «¡Última!» y el otro me pilla: robo halo-3 y astro-9.
    game = rigged(["panal-1 panal-2", "panal-5 halo-2"], "panal-7", "halo-3 astro-9")
    game.play(0, card_id(game, 0, "panal-1"))
    game.catch(1)
    game.play(1, card_id(game, 1, "panal-5"), declare=True)
    game.play(0, card_id(game, 0, "panal-2"))
    game.play(1, card_id(game, 1, "halo-2"))  # el 2 sobre el 2: gana él
    assert counts(game, 0) == only(caught=1)
    assert counts(game, 1) == only(rounds_won=1, catches=1, streak=True)


def test_challenging_a_bluff_wins_the_challenge():
    # Juego el +4 teniendo panal (farol); el otro me desafía y roba quien faroleó.
    game = rigged(["camaleon4 panal-1", "halo-1 halo-2"], "panal-7", "halo-5 astro-1 astro-2 astro-3")
    game.play(0, card_id(game, 0, "camaleon4"), HALO, declare=True)
    game.challenge(1)
    game.play(1, card_id(game, 1, "halo-1"), declare=True)
    game.play(0, card_id(game, 0, "halo-5"))
    game.play(1, card_id(game, 1, "halo-2"))
    assert counts(game, 0) == only(challenges_lost=1)
    assert counts(game, 1) == only(rounds_won=1, challenges_won=1, streak=True)


def test_a_challenge_against_a_legal_play_is_lost_by_whoever_challenged():
    game = rigged(["camaleon4 halo-1", "astro-1 astro-2"], "panal-7")
    game.play(0, card_id(game, 0, "camaleon4"), HALO, declare=True)  # sin panal: era legal
    game.challenge(1)  # roba 6 y pierde el turno: me toca otra vez
    game.play(0, card_id(game, 0, "halo-1"))
    assert counts(game, 0) == only(rounds_won=1, challenges_won=1, streak=True)
    assert counts(game, 1) == only(challenges_lost=1)


def test_overflowing_in_relentless_mode():
    game = rigged(["camaleon10 panal-1", "halo-1 halo-2"], "panal-5", mode=Mode.SIN_TREGUA, scoring=True, target=1000)
    game.players[1].hand += [game.draw_pile.pop() for _ in range(13)]  # 15 cartas
    game.play(0, card_id(game, 0, "camaleon10"), Color.PANAL)
    game.draw(1)  # roba 10: llega a 25 y queda fuera; gano yo, la última que queda
    assert game.phase == Phase.ROUND_OVER and not game.game_over
    # Jugando a puntos, la primera ronda cuenta una partida jugada (ganada todavía no).
    assert counts(game, 0) == only(rounds_won=1, games_played=1, streak=True)
    assert counts(game, 1) == only(games_played=1, overflows=1)


def test_reaching_the_target_wins_the_game():
    game = rigged(["panal-1", "camaleon4"], "panal-7", scoring=True, target=50)
    game.play(0, card_id(game, 0, "panal-1"))
    assert game.game_over
    assert counts(game, 0) == only(rounds_won=1, games_played=1, games_won=1, streak=True)
    assert counts(game, 1) == only(games_played=1)


def test_only_the_first_round_counts_a_game_played():
    game = rigged(["panal-1", "camaleon4"], "panal-7", scoring=True, target=500)
    game.round_number = 2  # como si fuera la segunda ronda de la partida
    game.play(0, card_id(game, 0, "panal-1"))
    assert counts(game, 0) == only(rounds_won=1, streak=True)


def test_without_scoring_there_are_no_games_to_count():
    game = rigged(["panal-1", "halo-9"], "panal-7")
    game.play(0, card_id(game, 0, "panal-1"))
    assert game.game_over  # cada ronda es una partida, pero solo cuentan las de a puntos
    assert counts(game, 0)["games_played"] == counts(game, 0)["games_won"] == 0


def test_each_mode_is_kept_apart():
    game = rigged_double(["panal-1", "halo-9"], "panal-7")
    game.play(0, card_id(game, 0, "panal-1"))
    assert round_record(game, 0, "hard").variant == "doble_cara"
    assert counts(game, 0, "hard") == only(rounds_won=1, streak=True)


# --- Contra bots: por nivel, y una ronda a medias no cuenta ---


def test_rounds_against_bots_count_by_level_and_mode_and_a_round_left_halfway_does_not():
    async def scenario():
        account = FakeAccount()
        session = PrismaSession(bot_delay=(0, 0), player_name="Joker", account=account)
        session.new_game(PrismaConfig(bots=1, difficulty="hard"))
        # Termino yo la ronda: se apunta antes de que el servidor me mande el estado.
        session.game = rigged(["panal-1", "halo-9"], "panal-7")
        session.handle(json.dumps({"type": "play", "card": card_id(session.game, 0, "panal-1")}))
        [record] = account.rounds
        assert (record.scope, record.variant, record.counts["rounds_won"]) == ("hard", "clasico", 1)
        # La termina el bot: también se apunta, una sola vez.
        session.new_game(PrismaConfig(bots=1, difficulty="hard"))
        game = session.game = rigged(["panal-1 astro-9", "panal-2 halo-3"], "panal-7")
        move_to_deck(game, 1, "halo-3")  # al bot le queda una carta, que se puede jugar
        session.handle(json.dumps({"type": "play", "card": card_id(game, 0, "panal-1"), "declare": True}))
        await until(lambda: game.phase == Phase.ROUND_OVER)
        await asyncio.sleep(0.01)
        assert len(account.rounds) == 2 and account.rounds[1].counts["rounds_won"] == 0
        # Una ronda a medias (empiezo otra partida antes de acabarla) no cuenta.
        session.new_game(PrismaConfig(bots=1, difficulty="hard", mode="sin_tregua"))
        session.new_game(PrismaConfig(bots=1, difficulty="hard"))
        assert len(account.rounds) == 2
        session.close()

    asyncio.run(scenario())


# --- En las salas: "Con amigos", y quien se va no cuenta ---


def test_rounds_in_a_sala_count_as_with_friends():
    async def scenario():
        room = PrismaRoom(room_context(RoomConfig(), ("Ana", "Luis")))
        ana, luis = (person.account for person in room.context.people)
        game = room.game = rigged(["panal-1 panal-2", "halo-1 panal-3"], "panal-7")
        room.handle(1, json.dumps({"type": "play", "card": card_id(game, 0, "panal-1"), "declare": True}))
        room.handle(2, json.dumps({"type": "play", "card": card_id(game, 1, "panal-3"), "declare": True}))
        room.handle(1, json.dumps({"type": "play", "card": card_id(game, 0, "panal-2")}))
        assert game.phase == Phase.ROUND_OVER
        assert [(record.scope, record.counts["rounds_won"]) for record in ana.rounds + luis.rounds] == [
            (ROOM_LEVEL, 1),
            (ROOM_LEVEL, 0),
        ]
        room.close()

    asyncio.run(scenario())


def test_whoever_leaves_a_sala_halfway_does_not_get_the_round():
    async def scenario():
        room = PrismaRoom(room_context(RoomConfig(), ("Ana", "Luis")))
        ana, luis = (person.account for person in room.context.people)
        game = room.game = rigged(["panal-1 panal-2", "astro-5 astro-6"], "panal-7", "cumbre-8")
        room.start()
        room.handle(1, json.dumps({"type": "play", "card": card_id(game, 0, "panal-1"), "declare": True}))
        room.abandon(2)  # Luis se va: un bot sigue con sus cartas, roba y pasa
        await until(lambda: game.turn == 0 and game.phase == Phase.PLAYING)
        room.handle(1, json.dumps({"type": "play", "card": card_id(game, 0, "panal-2")}))
        await until(lambda: room.finished)
        assert len(ana.rounds) == 1 and ana.rounds[0].counts["rounds_won"] == 1
        assert luis.rounds == []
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


def prisma(client):
    return next(game for game in client.get("/api/profile").json()["games"] if game["id"] == "prisma")


def prisma_url(client):
    response = client.post("/api/partidas", json={"game": "prisma"})
    assert response.status_code == 200, response.text
    return f"/ws/prisma/{response.json()['partida_id']}"


def expected(finished):
    """Las estadísticas que deberían salir de unas rondas, vistas desde el cliente."""
    total = dict.fromkeys(KEYS, 0)
    streaks = {}  # la racha en curso, por nivel y modo (así la lleva el servidor)
    for state in finished:
        me = state["human_seat"]
        won = state["winner"] == me
        total["rounds_played"] += 1
        total["rounds_won"] += won
        group = (state["config"]["difficulty"], state["config"]["mode"])
        streaks[group] = streaks.get(group, 0) + 1 if won else 0
        total["win_streak"] = max(total["win_streak"], streaks[group])
        for event in state["events"]:
            if event["kind"] == "caught":
                total["caught"] += event["seat"] == me
                total["catches"] += event["target"] == me
            elif event["kind"] == "challenge" and me in (event["seat"], event["target"]):
                challenger_wins = event["result"] == "guilty"
                key = "challenges_won" if (event["seat"] == me) == challenger_wins else "challenges_lost"
                total[key] += 1
    return total


def play_rounds(table, rounds, rng, **config):
    """Juega rondas enteras de partidas sin puntos (cada ronda, una partida). Devuelve cómo acabó cada una."""
    finished = []
    state = table.request(type="new_game", config=config)
    while True:
        if state["phase"] == "round_over":
            finished.append(state)
            if len(finished) == rounds:
                return finished
            state = table.request(type="restart")
            continue
        state = table.request(**play_any(state, rng))


def test_a_new_account_starts_from_zero(joker):
    section = prisma(joker)
    assert section["name"] == "Prisma" and section["total"] == dict.fromkeys(KEYS, 0)
    assert [(b["title"], b["heading"], b["rows"]) for b in section["breakdowns"]] == [
        ("Según el nivel de los rivales", "Nivel", []),
        ("Según el modo", "Modo", []),
    ]


def test_every_finished_round_is_counted_as_the_player_saw_it(joker):
    rng = random.Random(3)
    with joker.websocket_connect(prisma_url(joker)) as socket:
        socket.receive_json()
        table = Table(socket, None)
        easy = play_rounds(table, 3, rng, bots=1, difficulty="easy")
        # Guardadas antes de que el cliente vea cómo acabó la ronda.
        assert prisma(joker)["total"]["rounds_played"] == 3
        hard = play_rounds(table, 2, rng, bots=2, difficulty="hard", mode="doble_cara")
    section = prisma(joker)
    assert section["total"] == expected(easy + hard)
    levels, modes = section["breakdowns"]
    assert [(row["id"], row["name"]) for row in levels["rows"]] == [("easy", "Fácil"), ("hard", "Difícil")]
    assert levels["rows"][0]["stats"] == expected(easy)
    assert [(row["id"], row["name"]) for row in modes["rows"]] == [("clasico", "Clásico"), ("doble_cara", "Doble cara")]
    assert modes["rows"][1]["stats"]["rounds_played"] == 2


def test_a_failure_saving_the_stats_does_not_break_the_round(app, joker, monkeypatch, caplog):
    def broken(*_):
        raise OSError("disco lleno")

    monkeypatch.setattr(app.state.accounts, "record_round", broken)
    with joker.websocket_connect(prisma_url(joker)) as socket:
        socket.receive_json()
        [state] = play_rounds(Table(socket, None), 1, random.Random(5), bots=1, difficulty="easy")
    assert state["phase"] == "round_over" and state["winner"] is not None
    assert "No se pudo guardar el resultado de una ronda" in caplog.text
    assert prisma(joker)["total"]["rounds_played"] == 0
