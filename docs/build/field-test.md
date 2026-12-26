# Field test: the smallest kit on one pivot

Settings file: `farm.field-test.yaml`. Copy it to `/etc/pivoteye/farm.yaml` on the hub and on both
pods, and change every line marked `<--`.

## The kit

| Box | Where | Built from |
|---|---|---|
| Hub | farm office | `hub.md` |
| `smart-1`: color, near-infrared, thermal, humidity, GPS | arm on the last tower | `smart-unit.md` |
| `close-1`: close-up color camera | same arm, about 2 m further out | `cheap-camera.md`, with the camera and lens below |
| 2 outdoor Wi-Fi access points | pivot center and last tower | `install.md` |
| Weather station and soil probes | beside the field | `hub.md` |

**Close-up camera.** Raspberry Pi High Quality Camera (4056 x 3040 pixels of 1.55 um) with a 16 mm
lens. From 5.5 m above the crop that calculates to 0.53 mm per pixel and a view about 2.2 x 1.6 m.
The wide 5 MP camera of the cheap pod calculates to about 7 mm per pixel from that height, too
coarse to tell leaf spots apart. A published early-blight study used 0.3 mm per pixel
(https://doi.org/10.3389/fpls.2024.1206998). Set the lens focus by hand on the ground at the real
distance, then lock it.

**Check on the bench first:** full-size photos from this camera on a Pi Zero 2 W have not been tried.
Run the self-test 50 times. If it runs out of memory, use a Pi 4 or Pi 5 in this pod.

## What one ring can and cannot show

- It sees one strip at the last tower, and only by day. In the simulator, one 20-hour turn
  photographed about 29 % of the strip; every photo was placed within 0.4 m.
- The close-up camera takes a sample every 8 m, not a full picture of the strip.
- A thirsty or sick **patch** along the strip stands out. A sprinkler fault that dries the
  **whole** ring does not, because there is no neighboring ring to compare with.
- No trained disease model is included. Until one is, disease alarms do not appear; heat and
  weak-growth alarms and the late-blight weather risk do, and the walk names the cause.

## Steps

1. **Bench** (`smart-unit.md`, `cheap-camera.md`): both pods send photos to the hub.
2. **Three days in the sun**, on the ground.
3. **Mount.** Pivot switched off **and locked out at the panel**. Follow `install.md` 0 and 1.
4. **First turn:** both pods report, photos are sharp and dry, positions are right.
5. **Every week:** open the dashboard on a phone in the field. Check each flagged spot and the five
   comparison spots, and press *Record what you found here*. Add a close photo. Send wilting plants to a laboratory.
   Report problems PivotEye missed too.
6. **Every month:** `scripts/export_for_labeling.py`, then `labeling-and-training.md`.

## Pass marks (proposed, set before the test starts)

| Question | Pass |
|---|---|
| Does the machine keep running? | 14 days, no visit for repair, at least 90 % of the expected daylight photos reach the hub |
| Are the alarms worth walking to? | after at least 30 flagged and 30 comparison spots, real problems are at least twice as common at flagged spots |
| May it name a disease? | per disease: precision at least 0.8 on held-out photos from this farm; then add it to `disease.trusted_labels` |

The score card and `/api/scout.csv` hold the counts.
