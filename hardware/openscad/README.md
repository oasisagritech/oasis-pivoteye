# PivotEye: 3D-printable parts

Downward-looking camera pod in two sizes, with hood, lid, pipe clamp and a ring that clamps the HDPE film over the thermal camera's opening.

**Status:** CAD available: drafted in OpenSCAD and rendered to STL. Not sliced, printed or fit-checked.

Thermal window: unpigmented HDPE film, 0.025–0.05 mm, under `film_ring` with 4 × M3×8 pan-head self-tapping screws for plastic (into a 5 mm pad inside the floor) and a thin bead of neutral-cure silicone. Measure its infrared transmission with `scripts/window_check.py` and set `thermal_window_transmission` in `farm.yaml`; the software corrects the thermal readings with it.

The body prints floor-down and needs supports under the floor, because the drip lips stand 6 mm proud of it.

Source: `pod.scad` (OpenSCAD 2021.01 or later). Board and sensor sizes are nominal: measure yours and edit the source before printing.

| File | Size X × Y × Z (mm) |
|---|---|
| `stl/cheap.stl` | 96 × 76 × 54 |
| `stl/clamp.stl` | 50 × 30 × 25 |
| `stl/film_ring.stl` | 34 × 34 × 3 |
| `stl/hood.stl` | 196 × 156 × 20.4 |
| `stl/lid.stl` | 156 × 116 × 11 |
| `stl/smart.stl` | 156 × 116 × 79 |

3D view: https://oasisagritech.org/designs/pivoteye/

Licence: CERN-OHL-P-2.0 (hardware).
