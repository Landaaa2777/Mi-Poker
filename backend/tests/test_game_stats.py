"""Estadísticas genéricas (blackjack, Prisma y los juegos que vengan): cómo se guardan,
cómo se juntan, cómo se pone al día una base de datos antigua y qué recibe el perfil."""

import sqlite3
from contextlib import closing

import pytest

import accounts.store
from accounts import AccountStore, Cost, HandOutcome, LevelStats, RoundRecord, StatRow, combine, hash_password
from accounts.stats import MAX, NOW, SUM
from core.stats import Breakdown, GameStats, StatField
from games.registry import REGISTRY

FAST = Cost(n=16, r=1, p=1)
PASSWORD = "una clave de prueba"


@pytest.fixture
def store(tmp_path):
    return AccountStore(tmp_path / "cuentas.db", FAST)


@pytest.fixture
def joker(store):
    return store.register("Joker", PASSWORD)


def record(scope="bots", variant="", won=None, **counts):
    return RoundRecord(
        game="prueba",
        scope=scope,
        variant=variant,
        counts={"rounds_played": 1, **counts},
        records={"biggest_win": counts.get("balance", 0)},
        streaks={"win_streak": won},
    )


def totals(store, user, game="prueba", **filters):
    return combine(store.game_stats(user, game), **filters)


# --- Guardar ---


def test_a_new_account_has_no_game_stats(store, joker):
    assert store.game_stats(joker, "blackjack") == []
    assert totals(store, joker) == {}


def test_counters_add_up_and_records_keep_the_best(store, joker):
    store.record_round(joker, record(balance=40, hands_won=2))
    store.record_round(joker, record(balance=-30, hands_won=0))
    store.record_round(joker, record(balance=25, hands_won=1))
    assert totals(store, joker) == {
        "rounds_played": 3,
        "balance": 35,  # ganado menos perdido
        "hands_won": 3,
        "biggest_win": 40,  # el récord no baja aunque luego se pierda
        "win_streak": 0,
    }


def test_the_best_streak_survives_a_broken_streak(store, joker):
    for won in (True, True, True, False, True, None, True):
        store.record_round(joker, record(won=won))
    rows = {row.stat: row for row in store.game_stats(joker, "prueba")}
    assert rows["win_streak"].value == 3 and rows["win_streak"].kind == MAX
    # La racha en curso: 2 (un empate, None, ni la corta ni la alarga). No se enseña.
    assert rows["win_streak.now"].value == 2 and rows["win_streak.now"].kind == NOW
    assert "win_streak.now" not in totals(store, joker)
    for _ in range(2):
        store.record_round(joker, record(won=True))
    assert totals(store, joker)["win_streak"] == 4


def test_each_game_scope_mode_and_account_keeps_its_own(store, joker):
    ana = store.register("Ana", PASSWORD)
    store.record_round(joker, record(scope="easy", variant="clasico", won=True))
    store.record_round(joker, record(scope="easy", variant="sin_tregua", won=True))
    store.record_round(joker, record(scope="friends", variant="clasico", won=False))
    store.record_round(ana, record(scope="easy", variant="clasico"))
    store.record_round(joker, RoundRecord("otro", "bots", counts={"rounds_played": 5}))
    assert totals(store, joker)["rounds_played"] == 3
    assert totals(store, joker, scope="easy")["rounds_played"] == 2
    assert totals(store, joker, variant="clasico")["rounds_played"] == 2
    assert totals(store, joker, scope="friends", variant="clasico")["rounds_played"] == 1
    # La racha se lleva por ámbito y modo: perder con amigos no corta la de los bots.
    assert totals(store, joker, scope="easy")["win_streak"] == 1
    assert totals(store, ana)["rounds_played"] == 1
    assert totals(store, joker, game="otro") == {"rounds_played": 5}


def test_game_stats_do_not_touch_the_balance_or_the_poker_stats(store, joker):
    before = store.balance(joker)
    store.record_round(joker, record(balance=500))
    assert store.balance(joker) == before
    assert store.stats(joker) == []


def test_a_failed_round_saves_nothing(store, joker):
    """Todo o nada: si una cifra no se puede guardar, no se guarda ninguna de esa ronda."""
    broken = RoundRecord("prueba", "bots", counts={"rounds_played": 1, "hands_won": "muchas"})
    with pytest.raises(ValueError):
        store.record_round(joker, broken)
    assert store.game_stats(joker, "prueba") == []


# --- Juntar ---


def test_combine_sums_counters_keeps_the_highest_record_and_hides_running_streaks():
    rows = [
        StatRow("easy", "clasico", "rounds_played", SUM, 3),
        StatRow("hard", "doble_cara", "rounds_played", SUM, 2),
        StatRow("easy", "clasico", "win_streak", MAX, 4),
        StatRow("hard", "doble_cara", "win_streak", MAX, 6),
        StatRow("hard", "doble_cara", "win_streak.now", NOW, 1),
    ]
    assert combine(rows) == {"rounds_played": 5, "win_streak": 6}
    assert combine(rows, scope="easy") == {"rounds_played": 3, "win_streak": 4}
    assert combine(rows, variant="doble_cara") == {"rounds_played": 2, "win_streak": 6}
    assert combine(rows, keys=["overflows"], scope="nadie") == {"overflows": 0}


# --- Bases de datos de antes ---


def test_a_database_from_before_the_game_stats_is_upgraded_in_place(tmp_path):
    """Una base de la versión anterior (sin `game_stats`) conserva todo y ya puede apuntar rondas."""
    path = tmp_path / "antigua.db"
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript(
            """
            CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT NOT NULL,
                username_key TEXT NOT NULL UNIQUE, email TEXT, password_hash TEXT NOT NULL,
                created_at INTEGER NOT NULL, balance INTEGER NOT NULL DEFAULT 10000,
                chips_due_at INTEGER);
            CREATE TABLE sessions (token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                created_at INTEGER NOT NULL, expires_at INTEGER NOT NULL);
            CREATE TABLE stats (user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                difficulty TEXT NOT NULL, hands_played INTEGER NOT NULL DEFAULT 0,
                hands_won INTEGER NOT NULL DEFAULT 0, biggest_win INTEGER NOT NULL DEFAULT 0,
                best_hand INTEGER NOT NULL DEFAULT 0, games_played INTEGER NOT NULL DEFAULT 0,
                games_won INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (user_id, difficulty));
            PRAGMA user_version = 5;
            """
        )
        db.execute(
            "INSERT INTO users (username, username_key, password_hash, created_at, balance)"
            " VALUES ('Joker', 'joker', ?, 123, 7777)",
            (hash_password(PASSWORD, FAST),),
        )
        db.execute("INSERT INTO stats (user_id, difficulty, hands_played) VALUES (1, 'easy', 9)")
    store = AccountStore(path, FAST)
    user = store.authenticate("joker", PASSWORD)
    assert user is not None
    assert store.stats(user) == [LevelStats("easy", hands_played=9)]  # lo del poker sigue ahí
    store.record_round(user, record(won=True, balance=20))
    assert totals(store, user) == {"rounds_played": 1, "balance": 20, "biggest_win": 20, "win_streak": 1}
    store.record_hand(user, HandOutcome("easy"))
    assert store.stats(user)[0].hands_played == 10
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("PRAGMA user_version").fetchone() == (accounts.store.SCHEMA_VERSION,)
    assert store.balance(user) == 7777


def test_deleting_an_account_deletes_its_game_stats(store, joker):
    store.record_round(joker, record())
    with closing(sqlite3.connect(store.path)) as db, db:
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("DELETE FROM users WHERE id = ?", (joker.id,))
        assert db.execute("SELECT COUNT(*) FROM game_stats").fetchone() == (0,)


# --- Lo que recibe el perfil ---

SPEC = GameStats(
    fields=(
        StatField("rounds_played", "Rondas jugadas", column="Rondas"),
        StatField("rounds_won", "Rondas ganadas", share="rounds_played", note="de las jugadas"),
        StatField("win_streak", "Mejor racha"),
    ),
    breakdowns=(
        Breakdown("Según el nivel", "Nivel", "scope", {"easy": "Fácil", "hard": "Difícil", "friends": "Con amigos"}),
        Breakdown("Según el modo", "Modo", "variant", {"clasico": "Clásico", "sin_tregua": "Sin tregua"}),
    ),
    empty="Nada todavía.",
)


def test_the_profile_section_has_the_total_the_breakdowns_and_how_to_show_them():
    rows = [
        StatRow("hard", "sin_tregua", "rounds_played", SUM, 2),
        StatRow("hard", "sin_tregua", "win_streak", MAX, 2),
        StatRow("friends", "sin_tregua", "rounds_played", SUM, 1),
        StatRow("friends", "sin_tregua", "rounds_won", SUM, 1),
    ]
    section = SPEC.section("prueba", "Prueba", rows)
    assert section["id"] == "prueba" and section["name"] == "Prueba"
    assert section["played"] == "rounds_played" and section["empty"] == "Nada todavía."
    assert section["fields"][1] == {
        "key": "rounds_won",
        "label": "Rondas ganadas",
        "note": "de las jugadas",
        "format": "count",
        "share": "rounds_played",
        "out_of": "",
        "column": "",
        "tile": True,
    }
    # Todas las cifras salen siempre, aunque valgan 0.
    assert section["total"] == {"rounds_played": 3, "rounds_won": 1, "win_streak": 2}
    levels, modes = section["breakdowns"]
    assert levels["title"] == "Según el nivel" and levels["heading"] == "Nivel"
    # Solo lo jugado, en el orden de la ficha (los niveles, del más flojo al más fuerte; las salas, al final).
    assert [(row["id"], row["name"]) for row in levels["rows"]] == [("hard", "Difícil"), ("friends", "Con amigos")]
    assert levels["rows"][1]["stats"] == {"rounds_played": 1, "rounds_won": 1, "win_streak": 0}
    assert [row["id"] for row in modes["rows"]] == ["sin_tregua"]
    assert modes["rows"][0]["stats"]["rounds_played"] == 3


def test_an_account_without_rounds_gets_zeros_and_no_rows():
    section = SPEC.section("prueba", "Prueba", [])
    assert section["total"] == {"rounds_played": 0, "rounds_won": 0, "win_streak": 0}
    assert [breakdown["rows"] for breakdown in section["breakdowns"]] == [[], []]


def test_blackjack_and_prisma_have_stats_and_the_poker_keeps_its_own():
    with_stats = [game.id for game in REGISTRY if game.stats is not None]
    assert with_stats == ["blackjack", "prisma"]
    for game in REGISTRY:
        if game.stats is None:
            continue
        keys = [stat.key for stat in game.stats.fields]
        assert len(keys) == len(set(keys)), "cada cifra, una vez"
        assert game.stats.played in keys
        for stat in game.stats.fields:
            assert stat.share in ("", *keys) and stat.out_of in ("", *keys)
            assert stat.format in ("count", "chips", "signed")
