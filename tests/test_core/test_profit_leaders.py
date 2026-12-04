"""Who leads on profit so far (spec 8.5): ``profit_leaders``.

* the leader has the highest sum of resolved days' profit, to the cent;
* every player tied for the top is named, in seat order, never one drawn;
* the lead may be the smallest loss;
* nobody leads before day 1 resolves, nor once the game is over;
* players see it only with ``show_profit_leader``; the host always does.
"""

import copy
from types import SimpleNamespace
from typing import Any

from app.core.config_models import GameConfig
from app.core.defaults import DEFAULT_CONFIG
from app.core.engine import PulkyEngine
from app.core.enums import IncotermTier
from app.core.money import round_cents
from app.core.records import Decision
from app.core.stats import profit_leaders


def days(*profits: float) -> list[Any]:
    """Resolved days with these profits (only ``profit`` is read)."""
    return [SimpleNamespace(profit=p) for p in profits]


def test_the_highest_profit_so_far_leads() -> None:
    records = {"P1": days(100, 50.5), "P2": days(150.49), "P3": days(-20)}
    assert profit_leaders(records) == ["P1"]


def test_every_player_tied_for_the_top_is_named_in_seat_order() -> None:
    records = {"P10": days(300), "P2": days(100, 200), "P1": days(10)}
    assert profit_leaders(records) == ["P2", "P10"]


def test_a_tie_is_decided_to_the_cent_not_by_float_noise() -> None:
    # 0.1 + 0.2 is 0.30000000000000004: still the same cent as 0.3.
    assert profit_leaders({"P1": days(0.1, 0.2), "P2": days(0.3)}) == ["P1", "P2"]


def test_when_everyone_loses_the_smallest_loss_leads() -> None:
    records = {"P1": days(-400), "P2": days(-12.5), "P3": days(-90)}
    assert profit_leaders(records) == ["P2"]


def test_nobody_leads_before_a_day_has_resolved() -> None:
    assert profit_leaders({"P1": [], "P2": []}) is None
    assert profit_leaders({}) is None


# ---------------------------------------------------------------- the engine


def config(**top: Any) -> GameConfig:
    data = copy.deepcopy(DEFAULT_CONFIG)
    data["max_players"] = 3
    data["supplier"]["spot_spread"] = 0
    data["supplier"]["capacity_sd_per_player"] = 0
    data["supplier"]["disruption_probability"] = 0
    data["transport"]["failure_probability"] = 0
    data.update(top)
    return GameConfig.from_dict(data)


def start(cfg: GameConfig) -> PulkyEngine:
    return PulkyEngine.start(cfg, {"P1": "Ana", "P2": "Luis", "P3": "Eva"}, 11)


def play(e: PulkyEngine, spot: dict[str, int]) -> None:
    day = e.day
    for alias in e.aliases:
        e.submit(
            alias,
            Decision(
                day, spot.get(alias, 0), 0, IncotermTier.EXW, (), False, None, None
            ),
        )
    e.resolve_day()


def expected(e: PulkyEngine) -> list[str]:
    totals = {a: round_cents(sum(r.profit for r in e.records(a))) for a in e.aliases}
    top = max(totals.values())
    return [a for a in e.aliases if totals[a] == top]


def test_the_engine_names_the_leader_to_players_and_host() -> None:
    e = start(config())
    assert e.profit_leaders() is None
    assert e.player_view("P1")["profit_leaders"] is None
    assert e.host_view()["profit_leaders"] is None

    play(e, {"P1": 40, "P2": 0, "P3": 15})
    leaders = expected(e)
    assert e.profit_leaders() == leaders
    for alias in e.aliases:
        assert e.player_view(alias)["profit_leaders"] == leaders
        assert e.player_view(alias, full=False)["profit_leaders"] == leaders
    assert e.host_view()["profit_leaders"] == leaders
    assert e.host_view(full=False)["profit_leaders"] == leaders


def test_with_the_setting_off_only_the_host_is_told() -> None:
    e = start(config(show_profit_leader=False))
    play(e, {"P1": 40})
    for alias in e.aliases:
        assert e.player_view(alias)["profit_leaders"] is None
    assert e.host_view()["profit_leaders"] == expected(e)


def test_once_the_game_is_over_the_final_leaderboard_takes_its_place() -> None:
    e = start(config())
    play(e, {"P1": 40})
    e.end_early()
    assert e.profit_leaders() is None
    assert e.player_view("P1")["profit_leaders"] is None
    assert e.host_view()["profit_leaders"] is None


def test_the_setting_is_on_by_default_and_a_room_without_it_loads_as_on() -> None:
    assert DEFAULT_CONFIG["show_profit_leader"] is True
    data = copy.deepcopy(DEFAULT_CONFIG)
    del data["show_profit_leader"]  # a room saved before the setting existed
    assert GameConfig.from_host_config(data).show_profit_leader is True


def test_a_lobby_saved_before_the_setting_can_still_change_it() -> None:
    from app.core.config_models import host_default_config, validate_config

    current = host_default_config()
    del current["show_profit_leader"]

    unchanged = validate_config({"max_players": 3}, current)
    assert unchanged.config is not None and unchanged.host_config is not None
    assert unchanged.config.show_profit_leader is True
    assert unchanged.host_config["show_profit_leader"] is True

    off = validate_config({"show_profit_leader": False}, current)
    assert off.config is not None and off.config.show_profit_leader is False


def test_the_setting_must_be_true_or_false() -> None:
    from app.core.config_models import validate_config

    result = validate_config({"show_profit_leader": "yes"})
    assert result.config is None
    assert [(e.field, e.message) for e in result.errors] == [
        ("show_profit_leader", "Must be true or false.")
    ]
