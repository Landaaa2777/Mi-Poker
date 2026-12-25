"""La pista de estrategia básica: la jugada del bot Difícil, solo en la vista de quien decide."""

import asyncio
import json
import random

import pytest

from core.testing import room_context, until
from games.blackjack.bots import create_bot
from games.blackjack.engine import BlackjackGame, Phase, Rules, Shoe, table_view
from games.blackjack.hints import NO_INSURANCE, advice
from games.blackjack.protocol import RoomConfig
from games.blackjack.room import BlackjackRoom
from games.blackjack.tests.helpers import rigged


def my_advice(cards, **rules):
    """La pista para el jugador 0 nada más repartir (zapato preparado, ver `rigged`)."""
    game = rigged(cards, **rules)
    game.start_round({0: 100})
    return advice(table_view(game, 0))


@pytest.mark.parametrize(
    ("cards", "rules", "expected"),
    [
        ("Th Tc 6d 7c", {}, "hit"),  # 16 contra 10, sin rendición: pedir
        ("Th Tc 6d 7c", {"surrender": True}, "surrender"),  # con rendición: rendirse
        ("Th 6c 6d 7c", {}, "stand"),  # 16 contra 6: plantarse
        ("8h 6c 8d 7c", {}, "split"),  # los ochos se dividen
        ("6h 5c 5d 7c", {}, "double"),  # 11 contra 5: doblar
        ("Ah 3c 7d 9c", {}, "double"),  # 18 blando contra 3: doblar
        ("Ah 9c 7d 8c", {}, "hit"),  # 18 blando contra 9: pedir
        ("6h 5c 5d Ac", {}, "double"),  # 11 contra As, pero sin blackjack: ahora contra un 5
    ],
)
def test_the_advice_is_the_basic_strategy(cards, rules, expected):
    assert my_advice(cards, **rules) == expected


def test_against_an_ace_the_advice_is_no_insurance():
    game = rigged("9h Ad 9c 7s")
    game.start_round({0: 100})
    view = table_view(game, 0)
    assert view.insurance_offered and advice(view) == NO_INSURANCE
    game.insure(0, False)
    # Sin blackjack del crupier, a jugar: 18 duro contra un As, plantarse.
    assert advice(table_view(game, 0)) == "stand"


def test_no_advice_when_it_is_not_my_turn():
    game = rigged("Th 5h 9d 6c 7h Ts", players=2)
    assert advice(table_view(game, 0)) is None  # todavía se apuesta
    game.start_round({0: 100, 1: 100})
    assert game.to_act[0] == 0
    assert advice(table_view(game, 1)) is None  # le toca al otro
    assert advice(table_view(game, None)) is None  # quien solo mira
    assert advice(table_view(game, 0)) is not None


def test_the_hole_card_and_the_shoe_never_change_the_advice():
    # Mismas cartas a la vista; cambian la tapada del crupier y lo que queda en el zapato.
    first = my_advice("Th 9c 6d 7c 2h 2s")
    second = my_advice("Th 9c 6d Kc Ah As")
    assert first == second == "hit"


def test_it_matches_the_hard_bot_in_every_decision():
    """En muchas rondas al azar, la pista es siempre lo que haría el bot Difícil."""
    rng = random.Random(7)
    hard = create_bot("hard", "Pista", rng)
    for rules in (Rules(), Rules(surrender=True, dealer_hits_soft_17=True)):
        shoe = Shoe(rules.decks, rules.penetration, rng=random.Random(11))  # con semilla: se repite
        game = BlackjackGame(["Tú", "Brisa"], 100_000, rules, shoe=shoe)
        checked = 0
        for _ in range(300):
            game.start_round({0: 20, 1: 20})
            while game.phase == Phase.INSURANCE:
                pending = next(seat for seat in game.seats if seat.insurance_pending)
                game.insure(pending.seat, False)
            while game.phase == Phase.PLAYING:
                seat, _ = game.to_act
                view = table_view(game, seat)
                expected = hard.decide(view)
                assert advice(view) == expected.value
                checked += 1
                game.act(seat, rng.choice(game.legal_actions(seat)))
        assert checked > 300


def test_in_a_room_only_whoever_decides_gets_the_advice():
    async def scenario():
        room = BlackjackRoom(room_context(RoomConfig()))
        room.start()
        for user_id in (1, 2):
            assert room.state(user_id)["advice"] is None  # apostando, nada que aconsejar
            room.handle(user_id, json.dumps({"type": "bet", "amount": 10}))
        room.wake()
        await until(lambda: room.game.round_number == 1)
        await until(lambda: room.game.phase != Phase.INSURANCE or room.state(1)["insurance_offered"])
        states = {user_id: room.state(user_id) for user_id in (1, 2)}
        for user_id, state in states.items():
            deciding = bool(state["legal_actions"]) or state["insurance_offered"]
            assert (state["advice"] is not None) == deciding
        room.close()

    asyncio.run(scenario())


# La partida contra bots por WebSocket, con las mismas piezas que test_server.
from games.blackjack.tests.test_server import app, table  # noqa: E402, F401


def test_the_game_against_bots_advises_only_when_i_decide(table):
    table.socket.send_json({"type": "new_game", "config": {"bots": 2, "starting_stack": 5000}})
    table.receive()
    for _ in range(15):
        table.play_round(bet=20, action="hit")
    advised = 0
    for state in table.states:
        if state["insurance_offered"]:
            assert state["advice"] == NO_INSURANCE
        elif state["legal_actions"]:
            assert state["advice"] in state["legal_actions"]
            advised += 1
        else:
            assert state["advice"] is None
    assert advised > 0
