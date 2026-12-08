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


def test_a_slow_pivot_leaves_most_photos_off_the_map():
    s = pivot_sim.summarize(pivot_sim.run_field(20, days=2 / 24, start=MORNING))
    assert s["units"]["smart-3"]["with_angle"] == 1.0
    for uid in ("smart-1", "cheap-01", "cheap-33"):
        assert s["units"][uid]["with_angle"] < 0.5, uid


def test_overnight_travel_is_read_as_going_backwards():
    s = pivot_sim.summarize(pivot_sim.run_field(100, days=0.9, units=("smart-3",), start=EVENING))
    assert s["true_turns"] > 1.0                              # the pivot went all the way round
    assert s["passes"] == 1 and abs(s["travelled_deg"][0]) < 90   # the hub thinks it moved a little
