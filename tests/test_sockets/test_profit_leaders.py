"""``profit_leaders`` on the wire (spec 8.5, 11.1, 12.4, 12.5).

Players get it in ``your_state`` (daily and on a resync) when the host left
``show_profit_leader`` on; the host gets it in ``host_state`` always. It is never
on a room broadcast (the host sits in the room), and it carries aliases only.
"""

from typing import Any

import pytest

from app.core.money import round_cents
from app.sockets.handlers.play import request_state
from tests.fixtures.play_loop import play_day, room_engine
from tests.fixtures.sockets import Game, World, all_keys

pytestmark = pytest.mark.usefixtures("persist")
aio = pytest.mark.asyncio

PATCH: dict[str, Any] = {"duration_days": 7, "futures": {"horizon_days": 3}}
# P1 orders far more than it can sell, so the day's profits differ.
ORDERS = {"P1": {"order_spot": 200}, "P2": {"order_spot": 5}, "P3": {}}


async def leaders_now(world: World, game: Game) -> list[str]:
    engine = room_engine(await world.room(game.code))
    totals = {
        a: round_cents(sum(r.profit for r in engine.records(a))) for a in engine.aliases
    }
    top = max(totals.values())
    return [a for a in engine.aliases if totals[a] == top]


@aio
async def test_players_and_host_are_told_who_leads(world: World) -> None:
    game = await world.running_game(PATCH, players=3)
    assert world.last("host-1", "host_state")["profit_leaders"] is None

    await play_day(game, 1, ORDERS)
    leaders = await leaders_now(world, game)

    for alias, sid in game.sids.items():
        assert world.last(sid, "your_state")["profit_leaders"] == leaders, alias
    assert world.last("host-1", "host_state")["profit_leaders"] == leaders

    # A resync carries it too.
    for sid in (*game.sids.values(), "host-1"):
        await request_state(sid, {"room_id": game.code})
    for sid in game.sids.values():
        assert world.last(sid, "your_state")["profit_leaders"] == leaders
    assert world.last("host-1", "host_state")["profit_leaders"] == leaders


@aio
async def test_it_is_never_on_a_room_broadcast(world: World) -> None:
    game = await world.running_game(PATCH, players=3)
    await play_day(game, 1, ORDERS)
    await play_day(game, 2, ORDERS)
    for payload in world.sent(game.code):
        assert "profit_leaders" not in set(all_keys(payload))


@aio
async def test_with_the_setting_off_only_the_host_is_told(world: World) -> None:
    game = await world.running_game({**PATCH, "show_profit_leader": False}, players=3)
    await play_day(game, 1, ORDERS)
    for sid in game.sids.values():
        assert world.last(sid, "your_state")["profit_leaders"] is None
    host = world.last("host-1", "host_state")
    assert host["profit_leaders"] == await leaders_now(world, game)
    assert host["config"]["show_profit_leader"] is False


@aio
async def test_a_room_saved_before_the_setting_plays_as_on(world: World) -> None:
    game = await world.running_game(PATCH, players=3)
    await world.mutate(game.code, lambda room: room["config"].pop("show_profit_leader"))

    await play_day(game, 1, ORDERS)

    leaders = await leaders_now(world, game)
    for sid in game.sids.values():
        assert world.last(sid, "your_state")["profit_leaders"] == leaders
