# PivotEye: virtual field

Runs the pods and the hub together for days before anything is mounted on the pivot. The
unchanged node agent (`run_once`, the real `Outbox` and sender) runs for four pods: the end-tower
smart pod (with GPS), a middle smart pod and two cheap pods (without GPS, so they ask the hub for
the angle through the real `HubAngle`). They upload to the unchanged hub app, and the end-tower
pod posts its 2-minute angle track day and night, as `agent.main` does. The pivot is a model
that turns forward at a steady speed, day and night, in the potato season (10 November). Cameras,
the Lepton and the SHT45 are stand-ins that write tiny images and fixed readings. Time is virtual.
Everything the hub stores is compared with the true pivot angle.

    python -m pytest -q sim          # about two minutes
    python sim/pivot_sim.py          # about 20 minutes; writes results/pivot_sim.json

## What it found (2026-12-08), and what changed

Three days at four pivot speeds (100% is one full turn in 20 hours, `rotation_hours_at_100pct`).
"Before" is the first run of this virtual field; "now" is after the two fixes below.

| Speed | True full turns | Passes the hub made (before → now) | Pod photos with an angle, no-GPS pods (before → now) | Outer ring photographed per pass (now) |
| --- | --- | --- | --- | --- |
| 100% | 3.6 | **1** → 4 (three full turns and a part) | 100% → 100% | 49%, 49%, 36%, 13% (the last pass is unfinished) |
| 50% | 1.8 | 2 → 2 | 99% → 100% | 50%, 25% |
| 30% | 1.1 | 1 → 2 | **51–60%** → 100% | 44%, 0% (a 5-hour start of the next turn, at night) |
| 20% | 0.7 | 1 → 1 | **2–16%** → 100% | 30% |

When a photo gets an angle it is right to within 0.4 m (before: about 2 m).

### 1. Night travel was read as going backwards (fixed)

Pods take photos only in daylight, but the pivot keeps turning at night. At 100% speed it turns
about 260° between the last photo of the evening and the first of the morning. The hub measured
the turn between two end-tower photos as the shortest way round (`angle_delta`), so 260° forward
read as 100° **backwards**, and the pass never reached a full turn: in three days the pivot went
round 3.6 times and the hub kept one pass. It happened whenever the pivot turned more than half a
circle overnight: above about 70% speed in November (14 dark hours), above about 90% in June.

**Fix:** the end-tower pod (the one with GPS, which stays powered at night) now records its angle
every 2 minutes, day and night, and posts it to the hub's new `POST /api/track`. The hub counts
the pass through the night from that track, so each pass is one full turn (20.0 h at 100%).

### 2. At slow settings most photos from pods without GPS got no angle (fixed)

The hub gives a pod's photo the end-tower angle interpolated between the end-tower positions just
before and just after it, both within 10 minutes (`INTERP_WINDOW`). With only photos to go on
(one every 8 m of travel: every 12.7 minutes at 30%, 19 at 20%), most slow-speed photos were
stored with no angle and never reached the map. The water advice can recommend settings this low.

**Fix:** the 2-minute track brackets every photo, at any speed. `GET /api/angle` also uses it, so
pods without GPS get a fresh angle and take a photo every 8 m of travel instead of falling back to
one every 5 minutes. That is why they take fewer photos at slow speeds now (for example 90 instead
of 324 over three days at 20% for the outer cheap pod), with each one placed on the map.

### 3. A pass maps only the part of the field that was passed in daylight

With the passes right, each pass photographs about half of the outer ring at 100% and less at slow
speeds: the rest was passed in the dark. That is expected from daylight-only capture, but one pass
is not a whole-field map. The sector passed at night shifts from one turn to the next, so the whole
field fills in over several passes. Read hot-spot maps with that in mind.

### If the end-tower pod is off at night

Without its track the hub falls back to the old behaviour (photos only), with both problems above.
Keep the end-tower pod's battery sized for the night (`docs/build/smart-unit.md`).

## Assumptions

| Item | Value |
| --- | --- |
| Field | `farm.example.yaml` (450 m pivot, 10 m cells, 20 h per turn at 100%) |
| Pods simulated | smart-3 (400 m, GPS), smart-1 (100 m), cheap-01 (12 m), cheap-33 (396 m) |
| Pivot | turns forward at a steady speed day and night, starting at 0° at midnight UTC, 10 November 2026 |
| Loop | agent every 10 s, outbox flushed every minute, as in `agent.main` |
| Daylight | the agent's own `is_daylight` (sunrise + 30 min to sunset − 30 min) |
