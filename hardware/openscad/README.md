# PivotEye: 3D-printable parts

Downward-looking camera pod in two sizes, with hood, lid, pipe clamp and a ring that clamps the HDPE film over the thermal camera's opening.

**Status:** CAD available: drafted in OpenSCAD and rendered to STL. Not sliced, printed or fit-checked.

Thermal window: unpigmented HDPE film, 0.025–0.05 mm, under `film_ring` with 4 × M3×8 pan-head self-tapping screws for plastic (into a 5 mm pad inside the floor) and a thin bead of neutral-cure silicone. Measure its infrared transmission with `scripts/window_check.py` and set `thermal_window_transmission` in `farm.yaml`; the software corrects the thermal readings with it.

The body prints floor-down and needs supports under the floor, because the drip lips stand 6 mm proud of it.

Source: `pod.scad` (OpenSCAD 2021.01 or later). Board and sensor sizes are nominal: measure yours and edit the source before printing.

| File | Size X × Y × Z (mm) | Solid volume, before (cm³) | Revision 3 (cm³) | Saved |
|---|---|---|---|---|
| `stl/smart.stl` | 156 × 116 × 79 | 183.4 | 173.5 | 5% |
| `stl/cheap.stl` | 96 × 76 × 54 | 74.7 | 70.3 | 6% |
| `stl/lid.stl` | 156 × 116 × 11 | 59.8 | 59.3 | 1% |
| `stl/hood.stl` | 196 × 156 × 20.4 | 74.7 | 74.6 | see fix note |
| `stl/clamp.stl` | 50 × 30 × 25 | 21.9 | 15.7 | 28% |
| `stl/film_ring.stl` | 34 × 34 × 3 | 1.8 | 1.8 | 2% |
| **All** | | 416.3 | 395.2 | see fix note |

**Revision 3 (2026-12-18):** softened outer edges (0.6 mm chamfers, rounded rims), chamfered drip lips, and the four lid bosses now sit only in the top 16 mm of each corner, blended into both walls and carried on a cone that prints without support (a 14 mm deep bore for the M4 heat-set insert; it used to run the full height). The pipe clamp is now a saddle that follows the tube with two round bolt bosses (28% lighter); the lid lugs are rounded and the hood slots have matching rounded corners with the same 1 mm clearance. Every window, lip, pilot hole, gland and vent hole, screw pattern, bore and outside size is unchanged. The bodies, lid, hood and film ring are thin sealing or shading walls, so they lose little plastic. Volumes are solid volumes; actual filament depends on infill. Checks: `parts_check.json` with the Oasis parts checker (`tools/parts_check/parts_check.py` in the oasisagritech-site repo) (holes at full diameter, key points, bed contact, overhangs, one piece, saving).

## Printing

- Stage 1, bench and demo: PLA+, indoors only. It softens at about 55–60 °C: never outdoors or in a barn, and never left in a parked vehicle or closed trunk in a warm climate.
- Stage 2, field trial, once the geometry is settled: ASA for sun and barns, or PETG for shade. Set `material_profile` to `ASA_FIELD` or `PETG_FIELD` and export again; the STL files are `PLA_BENCH`.
- Guide: https://oasisagritech.org/designs/print-guide/

3D view: https://oasisagritech.org/designs/pivoteye/

Licence: CERN-OHL-P-2.0 (hardware).

**Fix (2026-12-22):** the sun hood's two slots now sit over the lid lugs (before, they were 12 and 28 mm off and the lugs hit the roof). Checked in CAD only. How high the hood sits and how the arm clamp fixes to the lugs are still not defined.
