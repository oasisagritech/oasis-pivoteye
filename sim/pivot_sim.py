"""Virtual field for PivotEye: the unchanged node agent (run_once, real Outbox, real sender) on a
few pods riding a simulated pivot, uploading to the unchanged hub app, for several days. The
end-tower pod also posts its 2-minute angle track, day and night, as agent.main does.

Time is virtual: run_once is handed the time, and the cheap pods' HubAngle asks the hub through
the test client with a virtual clock. The camera, Lepton and SHT45 are stand-ins that write tiny
images and fixed readings; the pivot turns at a steady speed day and night, as an irrigation
pivot does.

What it measures, against the true pivot angle:
  * how the hub groups end-tower photos into passes (one pass should be one full turn);
  * how many photos from pods without GPS get an angle, and how far off it is;
  * how much of the outer ring one pass photographs.

    python sim/pivot_sim.py         # about 20 minutes; writes sim/results/pivot_sim.json
"""
from __future__ import annotations

import json
import math
import sqlite3
import sys
import tempfile
from dataclasses import replace
from datetime import datetime, timedelta, UTC
from pathlib import Path

import cv2
import httpx
import numpy as np
from fastapi.testclient import TestClient

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from pivoteye.config import load_config  # noqa: E402
from pivoteye.geo import angle_delta, cell_of, sectors_in_ring  # noqa: E402
from pivoteye.hub import db as hubdb  # noqa: E402
from pivoteye.hub.app import create_app  # noqa: E402
from pivoteye.node import hardware  # noqa: E402
from pivoteye.node.agent import make_sender, make_track_sender, run_once  # noqa: E402
from pivoteye.node.outbox import Outbox  # noqa: E402
from pivoteye.node.trigger import is_daylight  # noqa: E402

CFG = replace(load_config(str(HERE.parent / "farm.example.yaml")), hub_url="http://testserver")
UNITS = {u.unit_id: u for u in CFG.units}
SIM_UNITS = ("smart-3", "smart-1", "cheap-01", "cheap-33")   # end tower (GPS), and three without GPS
START = datetime(2026, 11, 10, 0, 0, tzinfo=UTC)               # potato season, planted 2026-10-15
STEP = timedelta(seconds=10)                                     # the agent's loop sleeps 10 s
FLUSH = timedelta(seconds=60)                                    # and flushes its outbox every minute


class Cam:
    def capture(self, path: Path) -> None:
        cv2.imwrite(str(path), np.full((24, 32, 3), (60, 160, 70), np.uint8))


class Thermal:
    def read_c(self):
        return np.full((120, 160), 27.0, np.float32)


class Air:
    def read(self):
        return 26.0, 45.0


class Gps:
    def __init__(self, pivot):
        self.pivot = pivot

    def angle(self):
        return self.pivot.angle()


class Pivot:
    """A pivot turning forward at `percent` of full speed (a full turn takes
    rotation_hours_at_100pct x 100 / percent hours), day and night."""

    def __init__(self, percent, start=START, start_angle=0.0):
        self.deg_per_s = 360.0 / (CFG.rotation_hours_at_100pct * 3600 * 100 / percent)
        self.start, self.start_angle = start, start_angle
        self.now = start

    def angle_at(self, ts):
        return (self.start_angle + self.deg_per_s * (ts - self.start).total_seconds()) % 360.0

    def angle(self):
        return self.angle_at(self.now)

    def turns(self, ts):
        return self.deg_per_s * (ts - self.start).total_seconds() / 360.0


def run_field(percent, days=3.0, units=SIM_UNITS, start=START, start_angle=0.0):
    """Run the pods and the hub from `start` for `days`; return what the hub stored next to
    the truth."""
    pivot = Pivot(percent, start, start_angle)

    class VirtualDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return pivot.now

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        client = TestClient(create_app(CFG, tmp / "hub.db", tmp / "data"))
        client.__enter__()                  # one event-loop portal for the whole run, not one per request
        devices = {}
        for uid in units:
            u = UNITS[uid]
            angle = Gps(pivot) if uid == "smart-3" else hardware.HubAngle(CFG.hub_url)
            devices[uid] = {"camera": Cam(), "angle": angle}
            if u.kind == "smart":
                devices[uid].update(nir_camera=Cam(), thermal=Thermal(), air=Air())
        boxes = {uid: Outbox(tmp / f"box-{uid}", 10**9) for uid in units}
        states = {uid: {} for uid in units}
        send = make_sender(CFG.hub_url, client)
        send_track = make_track_sender(CFG.hub_url, "smart-3", client)   # as agent.main does
        saved_get, saved_dt = httpx.get, hardware.datetime
        httpx.get = lambda url, timeout=None, **kw: client.get(url)
        hardware.datetime = VirtualDatetime
        next_flush = start
        try:
            end = start + timedelta(days=days)
            while pivot.now < end:
                dark = not is_daylight(pivot.now, CFG.center_lat, CFG.center_lon)
                for uid in units:
                    run_once(UNITS[uid], states[uid], devices[uid], boxes[uid], pivot.now, cfg=CFG)
                if pivot.now >= next_flush:
                    for uid in units:
                        boxes[uid].flush(send)
                    if "smart-3" in units:
                        send_track(states["smart-3"])
                    next_flush = pivot.now + FLUSH
                # In the dark only the end tower's 2-minute track changes anything, so step a
                # minute at a time to keep the night cheap; by day, the agent's 10 s loop.
                pivot.now += timedelta(minutes=1) if dark else STEP
            for uid in units:
                boxes[uid].flush(send)
            if "smart-3" in units:
                send_track(states["smart-3"])
        finally:
            httpx.get, hardware.datetime = saved_get, saved_dt
            client.__exit__(None, None, None)
        con = hubdb.connect(tmp / "hub.db")
        try:
            photos = [dict(r) for r in con.execute(
                "SELECT unit_id, ts, angle, radius_m, pass_id FROM photos WHERE image='color'")]
            passes = [dict(r) for r in con.execute("SELECT * FROM passes ORDER BY pass_id")]
        finally:
            con.close()
    for p in photos:
        p["true_angle"] = pivot.angle_at(hubdb.parse_ts(p["ts"]))
    return {"percent": percent, "days": days, "pivot": pivot, "photos": photos, "passes": passes,
            "true_turns": round(pivot.turns(start + timedelta(days=days)), 2)}


def summarize(run):
    photos, pivot = run["photos"], run["pivot"]
    out = {"percent": run["percent"], "days": run["days"], "true_turns": run["true_turns"],
           "passes": len(run["passes"]),
           "travelled_deg": [round(p["travelled_deg"], 1) for p in run["passes"]],
           "pass_spans_h": [round((hubdb.parse_ts(p["last_ts"]) - hubdb.parse_ts(p["start_ts"])).total_seconds() / 3600, 1)
                            for p in run["passes"]],
           "units": {}}
    for uid in sorted({p["unit_id"] for p in photos}):
        mine = [p for p in photos if p["unit_id"] == uid]
        with_angle = [p for p in mine if p["angle"] is not None]
        err_m = [abs(angle_delta(p["true_angle"], p["angle"])) * math.pi / 180 * p["radius_m"] for p in with_angle]
        out["units"][uid] = {"photos": len(mine), "with_angle": round(len(with_angle) / max(1, len(mine)), 3),
                             "worst_error_m": round(max(err_m), 2) if err_m else None}
    # outer ring: share of its cells that each pass photographed, and what was there to photograph
    ring_unit = UNITS["cheap-33"]
    ring = int(ring_unit.radius_m // CFG.cell_m)
    n = sectors_in_ring(ring)
    per_pass = []
    for p in run["passes"]:
        cells = {cell_of(x["angle"], x["radius_m"], CFG.cell_m)[1] for x in photos
                 if x["unit_id"] == ring_unit.unit_id and x["pass_id"] == p["pass_id"] and x["angle"] is not None}
        per_pass.append(round(len(cells) / n, 3))
    out["outer_ring_cover_per_pass"] = per_pass
    return out


def main():
    report = {"note": "Virtual pivot; unchanged agent and hub. Pods are stand-ins.", "runs": []}
    for percent in (100, 50, 30, 20):
        s = summarize(run_field(percent, days=3))
        report["runs"].append(s)
        print(f"{percent:3d}%: true turns {s['true_turns']}, passes {s['passes']}, travelled {s['travelled_deg']} deg, spans {s['pass_spans_h']} h")
        for uid, u in s["units"].items():
            print(f"      {uid:9s} photos {u['photos']:4d}  with angle {u['with_angle']:.0%}  worst error {u['worst_error_m']} m")
        print(f"      outer ring covered per pass: {s['outer_ring_cover_per_pass']}")
    out = HERE / "results" / "pivot_sim.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    main()
