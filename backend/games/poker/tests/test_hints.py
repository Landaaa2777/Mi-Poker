"""Ayudas al jugar: el nombre de la mano que lleva cada jugador, solo en su vista."""

import asyncio

import pytest

from core.testing import room_context
from games.poker.engine import HandCategory, parse_cards
from games.poker.hints import hand_name, my_hand_names
from games.poker.protocol import RoomConfig
from games.poker.room import PokerRoom
from games.poker.tests.helpers import CALL, CHECK, FOLD, make_game, stacked_deck


@pytest.mark.parametrize(
    ("hole", "board", "category", "name"),
    [
        ("Ah Kh", "Qh Jh Th", HandCategory.ROYAL_FLUSH, "Escalera real"),
        ("9h 8h", "7h 6h 5h", HandCategory.STRAIGHT_FLUSH, "Escalera de color al nueve"),
        ("Qh Jh", "Kh Th 9h", HandCategory.STRAIGHT_FLUSH, "Escalera de color al rey"),
        ("Qs Qh", "Qd Qc 7s", HandCategory.FOUR_OF_A_KIND, "Póker de damas"),
        ("Kh Kd", "Ks 8c 8d", HandCategory.FULL_HOUSE, "Full de reyes con ochos"),
        ("Ad Jd", "8d 6d 2d", HandCategory.FLUSH, "Color al as"),
        ("Qd 9d", "8d 6d 2d", HandCategory.FLUSH, "Color a la dama"),
        ("Th 9c", "8d 7s 6h", HandCategory.STRAIGHT, "Escalera al diez"),
        ("Ah 2c", "3d 4s 5h", HandCategory.STRAIGHT, "Escalera al cinco"),  # el as, abajo
        ("Jh 9c", "8d 7s Th", HandCategory.STRAIGHT, "Escalera a la jota"),
        ("7h 7c", "7d Ks 2h", HandCategory.THREE_OF_A_KIND, "Trío de sietes"),
        ("Kh 8d", "Kc 8s 2d", HandCategory.TWO_PAIR, "Doble pareja: reyes y ochos"),
        ("Ah Ac", "9d 6s 3h", HandCategory.PAIR, "Pareja de ases"),
        ("2h 2c", "9d 6s 3h", HandCategory.PAIR, "Pareja de doses"),
        ("Ah Qc", "8d 5s 3h", HandCategory.HIGH_CARD, "Carta alta (as)"),
        # Con el turn y el river: la mejor de cinco entre seis o siete cartas.
        ("Qh Jc", "Kd Ts 9h 2c", HandCategory.STRAIGHT, "Escalera al rey"),
        ("6h 6c", "Kd Ks 6d 2c Kh", HandCategory.FULL_HOUSE, "Full de reyes con seises"),
    ],
)
def test_names_of_every_category(hole, board, category, name):
    assert hand_name(parse_cards(hole), parse_cards(board)) == (category, name)


def test_before_the_flop_only_a_pocket_pair_has_a_name():
    assert hand_name(parse_cards("8h 8d"), []) == (HandCategory.PAIR, "Pareja de ochos")
    assert hand_name(parse_cards("Jh Jd"), []) == (HandCategory.PAIR, "Pareja de jotas")
    assert hand_name(parse_cards("Ah Kh"), []) is None
    assert hand_name([], parse_cards("Ah Kh 2c")) is None


def test_one_name_per_street_seen_and_only_with_my_cards():
    game = make_game([1000, 1000, 1000], button=0)
    holes = {0: "Qc Qd", 1: "As Ks", 2: "7h 2c"}
    game.start_hand(stacked_deck(holes, "Qs 9h 4d Kd 2h", button=0))
    hand = game.hand
    assert my_hand_names(game, 0) == [{"board": 0, "category": 2, "name": "Pareja de damas"}]
    assert my_hand_names(game, 1) == []  # sin pareja antes del flop
    assert my_hand_names(game, None) == []  # quien solo mira no lleva mano
    # Todos igualan y pasan hasta el river.
    while not hand.is_complete:
        seat = hand.to_act.seat
        hand.act(seat, CHECK if hand.legal_actions().can_check else CALL)
    assert my_hand_names(game, 0) == [
        {"board": 0, "category": 2, "name": "Pareja de damas"},
        {"board": 3, "category": 4, "name": "Trío de damas"},
        {"board": 4, "category": 4, "name": "Trío de damas"},
        {"board": 5, "category": 4, "name": "Trío de damas"},
    ]
    assert [entry["name"] for entry in my_hand_names(game, 1)] == [
        "Carta alta (as)",
        "Pareja de reyes",
        "Pareja de reyes",
    ]
    assert my_hand_names(game, 2)[-1]["name"] == "Pareja de doses"


def test_whoever_was_not_dealt_in_has_no_hand():
    game = make_game([1000, 0, 1000], button=0)
    game.start_hand(stacked_deck({0: "Ac Ad", 2: "Kc Kd"}, "2s 3h 4d 5c 9h", button=0))
    assert my_hand_names(game, 1) == []
    game.hand.act(game.hand.to_act.seat, FOLD)  # quien se retira sigue con sus cartas
    assert my_hand_names(game, 0)[0]["name"] == "Pareja de ases"


def test_each_person_in_a_room_gets_only_their_own_hand():
    async def scenario():
        room = PokerRoom(room_context(RoomConfig(bots=1), ("Ana", "Luis")))
        game = room.game
        for user_id, seat in room.seat_of.items():
            state = room.state(user_id)
            assert state["my_hand"] == my_hand_names(game, seat)
            mine = parse_cards(" ".join(state["hole_cards"]))
            expected = hand_name(mine, [])
            assert state["my_hand"] == (
                [] if expected is None else [{"board": 0, "category": 2, "name": expected[1]}]
            )
        room.close()

    asyncio.run(scenario())


# La partida contra bots por WebSocket, con las mismas piezas que test_server.
from games.poker.tests.test_server import app, new_game, table  # noqa: E402, F401


def expected_names(state):
    """Lo que debería decir el servidor con mis cartas y las comunitarias del estado."""
    hole = parse_cards(" ".join(state["hole_cards"]))
    board = parse_cards(" ".join(state["board"]))
    names = []
    for count in (0, 3, 4, 5):
        if count <= len(board):
            found = hand_name(hole, board[:count])
            if found is not None:
                names.append({"board": count, "category": int(found[0]), "name": found[1]})
    return names


def test_the_game_against_bots_sends_my_hand_in_every_state(table):
    state = new_game(table, bots=2, starting_stack=2000)
    for _ in range(6):
        state = table.play_hand(state, action="call")
        if state["game_over"] or state["human_out"]:
            break
        state = table.request(type="next_hand")
    assert len(table.states) > 5
    for seen in table.states:
        assert seen["my_hand"] == expected_names(seen)
    assert any(len(seen["my_hand"]) >= 2 for seen in table.states)
