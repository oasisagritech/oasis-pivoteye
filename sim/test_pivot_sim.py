"""Checks on the virtual field (sim/pivot_sim.py): unchanged node agent and hub, simulated pivot.
About two minutes."""
import sys
from datetime import datetime, UTC
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pivot_sim  # noqa: E402

MORNING = datetime(2026, 11, 10, 7, 0, tzinfo=UTC)       # 09:00 in Egypt
EVENING = datetime(2026, 11, 10, 13, 0, tzinfo=UTC)      # 15:00 in Egypt, about 1.5 h before dark


def test_pods_without_gps_get_the_right_angle_at_full_speed():
    s = pivot_sim.summarize(pivot_sim.run_field(100, days=2 / 24, start=MORNING))
    for uid, u in s["units"].items():
        assert u["photos"] > 0 and u["with_angle"] == 1.0, uid
        assert u["worst_error_m"] < 5, uid                    # half a 10 m map cell


def test_a_slow_pivot_still_gives_pods_without_gps_their_angle():
    # at 20 % speed the end-tower photos are 19 minutes apart; its 2-minute track brackets the rest
    s = pivot_sim.summarize(pivot_sim.run_field(20, days=2 / 24, start=MORNING))
    for uid, u in s["units"].items():
        assert u["with_angle"] >= 0.95, uid
        assert u["worst_error_m"] < 5, uid


def test_overnight_travel_is_counted_forward():
    s = pivot_sim.summarize(pivot_sim.run_field(100, days=0.9, units=("smart-3",), start=EVENING))
    assert s["true_turns"] > 1.0                              # the pivot went all the way round
    assert s["passes"] == 2                                   # and the hub closed the first pass
    assert 18 < s["pass_spans_h"][0] < 21                    # the first pass lasted one 20 h turn
