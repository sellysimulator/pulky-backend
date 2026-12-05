"""The summary screen's highlights (spec 13.8, D58): ``results_highlights``.

* each measure names every pulquería tied for the best figure, in seat order,
  never one drawn (unlike ``rank_players``);
* profit is compared to the cent, the waste rate to 4 decimals;
* a null waste rate takes no part; every rate null gives an empty list;
* the live ``results()`` payload carries what ``build_stats`` builds.
"""

from typing import Any

from app.core.stats import results_highlights


def player(profit: float, peak_backlog: int, waste: float | None) -> dict[str, Any]:
    return {"total_profit": profit, "peak_backlog": peak_backlog, "waste_rate": waste}


def test_the_single_best_pulqueria_for_each_measure() -> None:
    players = {
        "P1": player(120.0, 9, 0.12),
        "P2": player(340.5, 14, 0.30),
        "P3": player(-20.0, 3, 0.05),
    }
    assert results_highlights(players) == {
        "highest_profit": ["P2"],
        "lowest_peak_backlog": ["P3"],
        "lowest_waste_rate": ["P3"],
    }


def test_every_tie_is_named_in_seat_order_to_the_cent_and_to_four_decimals() -> None:
    players = {
        "P10": player(0.3, 0, 0.10001),
        "P2": player(0.1 + 0.2, 0, 0.1),
        "P1": player(0.29, 4, 0.2),
    }
    out = results_highlights(players)
    assert out["highest_profit"] == ["P2", "P10"]
    assert out["lowest_peak_backlog"] == ["P2", "P10"]
    assert out["lowest_waste_rate"] == ["P2", "P10"]


def test_a_pulqueria_that_never_owed_a_customer_has_the_lowest_peak_backlog() -> None:
    players = {"P1": player(10, 0, 0.2), "P2": player(20, 6, 0.1)}
    assert results_highlights(players)["lowest_peak_backlog"] == ["P1"]


def test_a_null_waste_rate_takes_no_part() -> None:
    players = {"P1": player(10, 1, None), "P2": player(20, 2, 0.4)}
    assert results_highlights(players)["lowest_waste_rate"] == ["P2"]


def test_every_waste_rate_null_gives_an_empty_list() -> None:
    players = {"P1": player(10, 1, None), "P2": player(20, 2, None)}
    assert results_highlights(players)["lowest_waste_rate"] == []


def test_no_players_gives_three_empty_lists() -> None:
    assert results_highlights({}) == {
        "highest_profit": [],
        "lowest_peak_backlog": [],
        "lowest_waste_rate": [],
    }
