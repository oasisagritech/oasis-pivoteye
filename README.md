# PivotEye · pivot-mounted crop scanner

**Prototype (TRL 2)** · software complete. This is the stage shown on [oasisagritech.org](https://oasisagritech.org/products/pivoteye/).

**Oasis Agritech** · live page and field lab: <https://oasisagritech.org/products/pivoteye/>

PivotEye turns a centre-pivot irrigator into a field scanner. Small solar camera pods ride
along the pivot and, in daylight, photograph every ring of the potato field in colour,
near-infrared and thermal (thermal on three instrumented rings). The pivot keeps turning at
night, so one turn maps the part of the field passed in daylight and the whole field fills in
over several turns (see `sim/README.md`). A Raspberry Pi in the farm office turns the photos into a map.
An Arabic/English dashboard on the farmer's phone shows:

- **water stress** from canopy temperature (Crop Water Stress Index) and **plant vigour**
  (near-infrared/red);
- **hot spots**: patches clearly worse than the rest of the field or than last pass, with
  walking directions to the nearest tower;
- **clogged sprinklers**: a thin dry ring all the way round;
- **suspected disease and pest damage** in the photos (marked "suspected — please check"
  until a model is trained on the farm's own photos), and **pest trap counts**;
- **today's water**: "give X mm, set the pivot to Y %, about H hours", from FAO-56 weather ×
  potato crop coefficient × growth stage, checked against soil probes;
- **late blight risk** from the weather (Hutton criteria).

Everything runs on the farm. There is no cloud and no internet is needed. Flying a drone in Egypt
needs prior government authorization (Law No. 216 of 2017) and satellites are too coarse. The
pivot already passes over the field on a schedule. Water stress and vigour are measured on the
three smart-pod rings only. PivotEye is a scouting and irrigation decision-support prototype,
not a proven disease detector or irrigation prescription engine.

## Layout

```
pivoteye/node/     camera pods: capture trigger, photo queue (survives power cuts),
                   NDVI and CWSI, hardware drivers (Pi cameras, FLIR Lepton, SHT45, GPS)
pivoteye/hub/      office hub (FastAPI + SQLite): ingest, pivot passes, angle
                   interpolation, grid, hot spots, water, growth stage, blight risk,
                   disease/trap worker, dashboard (Arabic/English, offline SVG map)
deploy/            systemd units and chrony (time sync from the hub) configs
scripts/           install scripts, fake season demo, heat-test logger, labelling export
docs/INSTALL.md    installing the hub and the pods
docs/build/        parts lists, wiring, bench test, on-pivot install, season-1 labelling
docs/build/field-test.md  the smallest kit: one smart pod and one close-up camera on one pivot
docs/design/       the design and its decisions
tests/             273 tests, no hardware needed
sim/               virtual field: real pod agent and hub on a simulated pivot (findings in sim/README.md)
```

## Try it without hardware

```sh
python -m venv .venv && .venv/bin/pip install -e ".[dev]"     # Windows: .venv\Scripts\...
.venv/bin/python -m pytest -q                                  # 273 tests

# dashboard with a simulated field (blight patch + clogged sprinkler)
.venv/bin/python scripts/fake_season.py --config farm.example.yaml --db demo.db --data demo-data
PIVOTEYE_CONFIG=farm.example.yaml PIVOTEYE_DB=demo.db PIVOTEYE_DATA=demo-data \
  .venv/bin/uvicorn pivoteye.hub.app:app --port 8000
# open http://127.0.0.1:8000/  (?lang=en for English)
```

The [virtual field](sim/README.md) runs the real pod agent and hub together on a simulated pivot for days. It found two things to fix before the first season: night travel read as going backwards, and pods without GPS losing their angle at slow pivot settings. Both are fixed: the end-tower pod now posts its angle every 2 minutes, day and night, and the hub counts passes and places photos from that track.

## Build it

Start with `docs/build/hub.md` and `docs/build/smart-unit.md` (bench stage), then
`docs/build/cheap-camera.md` and `docs/build/install.md` (on the pivot). The build kit with
the parts list and a printable enclosure (`pod.scad`) is on the
[product page](https://oasisagritech.org/products/pivoteye/#build).

**Before ordering:** confirm Egyptian import rules for the thermal camera and the Wi-Fi gear
(NTRA type approval, customs clearance).

## Status

Prototype. The software is complete and tested against simulated fields. The hardware
bench build, the on-pivot install and season-1 data collection are next. The CWSI baseline,
crop coefficients and disease model are calibrated in the first season.

## What it cannot tell you

- It sees the canopy from above. Tuber diseases, nematodes and root problems show only when
  the leaves change.
- Water stress is measured on the three smart-pod rings and inferred between them.
- Disease detection is weak until it is trained on the farm's own photos.
- Water advice is a guide. Without a flow meter it doesn't know what the pivot applied.

## Cite

Haddad H. (2026). PivotEye v0.2.0 [Software]. Oasis Agritech. https://doi.org/10.5281/zenodo.24847305

This DOI always resolves to the latest archived version.

## Use of AI

Much of this repository (code, designs and documentation) was produced with generative AI tools, including Anthropic's Claude, OpenAI Codex and Google Gemini, under the direction of the author. Check anything here before you rely on it. See [AI-USE.md](.github/AI-USE.md) and [how generative AI was used](https://oasisagritech.org/pricing/#ai).

[`okh.toml`](okh.toml) lists where the parts list, build instructions and design files are, in the machine-readable Open Know-How format, so that open hardware search engines and reviewers (for example under DIN SPEC 3105) can find them.

## License

- Software: MIT, see [LICENSE](LICENSE).
- Hardware design (the build guides in [docs/build/](docs/build/)): CERN Open Hardware Licence Version 2, Permissive (CERN-OHL-P-2.0), see [LICENSE-HARDWARE.txt](LICENSE-HARDWARE.txt).
- Documentation (this README and the other written guides, protocols and data sheets): Creative Commons Attribution 4.0 (CC BY 4.0), see [LICENSE-DOCS.txt](LICENSE-DOCS.txt).

The [`LICENSES/`](LICENSES/) folder and [`REUSE.toml`](REUSE.toml) record which licence covers each file, in the machine-readable [REUSE](https://reuse.software/) format. Security problems: see [SECURITY.md](.github/SECURITY.md). Contributions: see [CONTRIBUTING.md](.github/CONTRIBUTING.md).

## 3D-printable parts

OpenSCAD source and STL files are in [`hardware/openscad/`](hardware/openscad/). [Turn them in 3D](https://oasisagritech.org/designs/pivoteye/). CAD only: not yet sliced, printed or fit-checked.
