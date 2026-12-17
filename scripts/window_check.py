"""Measure how much infrared the Lepton's HDPE film window lets through (bench, 10 minutes).

You need: the smart pod's Pi with the Lepton and SHT45 wired, a spare piece of the same film,
a cardboard frame with a 4 cm hole and the film taped flat over it (or the printed film ring),
and a warm flat target at 50-70 degC: a mug of hot water with matte black tape (or a matte
black painted can) on its side. Glossy or bare metal surfaces will not work.

1. Point the Lepton at the taped area from 10-20 cm, with NO film. Press Enter.
2. Put the framed film in front of the lens, without moving the target. Press Enter.
   Hold it by the cardboard, never the film: hand heat warms thin film in seconds.
3. Remove the film again and press Enter (checks that the target has not cooled much).
The script prints the transmission. Put it in farm.yaml:  thermal_window_transmission: 0.xxx
Repeat with a fresh piece; if two results differ by more than 0.03, repeat until they agree,
then use their average.

Offline (numbers you already read):  python scripts/window_check.py --open 60.2 --film 52.9 --air 24.1

Field bias (during the 3-day sun test, pod mounted, film fitted, transmission already set):
tape a contact thermometer probe to a matte-black-taped bottle of water, stand it in the
pod's view at midday, and run
    python scripts/window_check.py --offset --config /etc/pivoteye/farm.yaml --reference 31.4
with --reference the contact thermometer's reading. It prints the corrected camera reading
and the thermal_offset_c that would make them agree. Do it on two days; if both are within
0.5 degC of each other, put their average in farm.yaml.
"""
from __future__ import annotations

import argparse
import sys

import numpy as np

from pivoteye.thermal_window import correct, transmission

FRAMES = 9
SPOT = 10   # half-width of the centre square, pixels


def _spot(lepton) -> float:
    vals = []
    for _ in range(FRAMES):
        f = np.asarray(lepton.read_c(), dtype=np.float64)
        h, w = f.shape
        vals.append(np.median(f[h // 2 - SPOT:h // 2 + SPOT, w // 2 - SPOT:w // 2 + SPOT]))
    return float(np.median(vals))


def suggest_offset(spot_c: float, tau: float, air_c: float, reference_c: float) -> tuple[float, float]:
    """Corrected camera reading and the offset that makes it match the reference."""
    corrected = float(correct([spot_c], tau, air_c)[0])
    return corrected, reference_c - corrected


def field_offset(config: str, reference_c: float) -> None:
    from pivoteye.config import load_config
    from pivoteye.node.hardware import SHT45, Lepton
    tau = load_config(config).thermal_window_transmission
    spot, air_c = _spot(Lepton()), SHT45().read()[0]
    corrected, offset = suggest_offset(spot, tau, air_c, reference_c)
    print(f"Camera {spot:.1f} degC raw, {corrected:.1f} degC corrected (transmission {tau:.3f}, "
          f"air {air_c:.1f} degC); reference {reference_c:.1f} degC")
    print(f"Suggested  thermal_offset_c: {offset:+.1f}")


def live() -> tuple[float, float, float]:
    from pivoteye.node.hardware import SHT45, Lepton
    lep, air = Lepton(), SHT45()
    input("Step 1: no film, target in the centre. Press Enter... ")
    open1 = _spot(lep)
    input(f"  target {open1:.1f} degC. Step 2: framed film in front of the lens. Press Enter... ")
    film = _spot(lep)
    input(f"  through film {film:.1f} degC. Step 3: film removed. Press Enter... ")
    open2 = _spot(lep)
    air_c = air.read()[0]
    print(f"  target {open2:.1f} degC, air (film) {air_c:.1f} degC")
    if abs(open1 - open2) > 1.0:
        sys.exit("The target changed by more than 1 degC between readings: work faster "
                 "or use a bigger mug, then repeat.")
    return (open1 + open2) / 2, film, air_c


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--open", type=float, help="target without film, degC")
    p.add_argument("--film", type=float, help="target through the film, degC")
    p.add_argument("--air", type=float, help="air/film temperature, degC")
    p.add_argument("--offset", action="store_true", help="field bias check (see above)")
    p.add_argument("--config", help="farm.yaml, for --offset")
    p.add_argument("--reference", type=float, help="contact thermometer reading, for --offset")
    a = p.parse_args(argv)
    if a.offset:
        if a.config is None or a.reference is None:
            p.error("--offset needs --config and --reference")
        return field_offset(a.config, a.reference)
    given = [a.open, a.film, a.air]
    if all(v is None for v in given):
        open_c, film_c, air_c = live()
    elif any(v is None for v in given):
        p.error("give all of --open, --film and --air, or none for a live reading")
    else:
        open_c, film_c, air_c = a.open, a.film, a.air
    try:
        tau = transmission(open_c, film_c, air_c)
    except ValueError as e:
        sys.exit(str(e))
    print(f"Film transmission: {tau:.3f}")
    if not 0.3 <= tau <= 1.0:
        sys.exit("Outside 0.3-1.0: check the film is flat, unpigmented and clean, and repeat.")
    if tau < 0.6:
        print("Low: use thinner film (0.025-0.05 mm). Readings will be noisier.")
    print(f"Add to farm.yaml:  thermal_window_transmission: {tau:.3f}")


if __name__ == "__main__":
    main()
