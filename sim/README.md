# PivotEye: virtual field

Runs the pods and the hub together for days before anything is mounted on the pivot. The
unchanged node agent (`run_once`, the real `Outbox` and sender) runs for four pods: the end-tower
smart pod (with GPS), a middle smart pod and two cheap pods (without GPS, so they ask the hub for
the angle through the real `HubAngle`). They upload to the unchanged hub app. The pivot is a model
that turns forward at a steady speed, day and night, in the potato season (10 November). Cameras,
the Lepton and the SHT45 are stand-ins that write tiny images and fixed readings. Time is virtual.
Everything the hub stores is compared with the true pivot angle.

    python -m pytest -q sim          # about two minutes
    python sim/pivot_sim.py          # about 20 minutes; writes results/pivot_sim.json

## What it found (2026-12-08)

Three days at four pivot speeds (100% is one full turn in 20 hours, `rotation_hours_at_100pct`):

| Speed | True full turns | Passes the hub made | Pod photos with an angle (no-GPS pods) | Outer ring photographed in the first pass |
| --- | --- | --- | --- | --- |
| 100% | 3.6 | **1** | 100% | 74% (over 3.6 turns) |
| 50% | 1.8 | 2 | 99% | 49% |
| 30% | 1.1 | 1 | **51–60%** | 44% |
| 20% | 0.7 | 1 | **2–16%** | 19% |

When a photo did get an angle, it was right to within about 2 m, a fifth of a 10 m map cell.

### 1. Night travel is read as going backwards

Pods take photos only in daylight, but the pivot keeps turning at night. At 100% speed it turns
about 260° between the last photo of the evening and the first of the morning. The hub measures the
turn between two end-tower photos as the shortest way round (`angle_delta`), so 260° forward reads
as 100° **backwards**. The pass's running total then never reaches a full turn: in three days the
pivot went round 3.6 times and the hub kept one pass. The map for "the latest pass" mixes three
days of photos, and the water and hot-spot pages compare the wrong passes.

It happens whenever the pivot turns more than half a circle overnight: above about 70% speed in
November (14 dark hours), above about 90% in June. At 50% the night turn stays under half a circle
and the passes come out right.

Possible fixes (not made here): let the end-tower pod post its angle through the night (an
angle-only update every few minutes, no photo), or have the hub count a long gap in the pivot's
usual direction of travel instead of the shortest way.

### 2. At slow settings most photos from pods without GPS get no angle

The hub gives a pod's photo the end-tower angle interpolated between the end-tower photos just
before and just after it, but only if both are within 10 minutes (`INTERP_WINDOW`). The end-tower
pod photographs every 8 m of travel, which is every 3.8 minutes at 100% but every 12.7 minutes at
30% and every 19 minutes at 20%. Below about 38% one of the two brackets is often too far away,
and the photo is stored with no angle, so it never reaches the map. The water advice can recommend
settings this low when the crop needs a deep watering (for example 20% for 20 mm).

Possible fixes (not made here): widen `INTERP_WINDOW` to cover the slowest setting the water advice
can give (about 80 minutes at 5%), or let the end-tower pod post its angle every few minutes.

### 3. A pass maps only the part of the field that was passed in daylight

Even with the passes right (50% speed), the first pass photographed 49% of the outer ring: the rest
was passed in the dark. That is expected from daylight-only capture, but it means one pass is not a
whole-field map. The sector passed at night shifts from one turn to the next, so the whole field
fills in over several passes. Read hot-spot maps with that in mind.

### Checked and fine

- Pods without GPS got angles accurate to within about 2 m at 100% and 50%, through the hub's
  interpolation, including the cheap pod 12 m from the centre.

## Assumptions

| Item | Value |
| --- | --- |
| Field | `farm.example.yaml` (450 m pivot, 10 m cells, 20 h per turn at 100%) |
| Pods simulated | smart-3 (400 m, GPS), smart-1 (100 m), cheap-01 (12 m), cheap-33 (396 m) |
| Pivot | turns forward at a steady speed day and night, starting at 0° at midnight UTC, 10 November 2026 |
| Loop | agent every 10 s, outbox flushed every minute, as in `agent.main` |
| Daylight | the agent's own `is_daylight` (sunrise + 30 min to sunset − 30 min) |
