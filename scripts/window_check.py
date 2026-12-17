"""Measure how much infrared the Lepton's HDPE film window lets through (bench, 10 minutes).

You need: the smart pod's Pi with the Lepton and SHT45 wired, a spare piece of the same film,
and a warm flat target at 50-70 degC: a mug of hot water with matte black tape (or a matte
black painted can) on its side. Glossy or bare metal surfaces will not work.

1. Point the Lepton at the taped area from 10-20 cm, with NO film. Press Enter.
2. Hold the film flat in front of the lens, without moving the target. Press Enter.
3. Remove the film again and press Enter (checks that the target has not cooled much).
The script prints the transmission. Put it in farm.yaml:  thermal_window_transmission: 0.xx
Repeat with a fresh piece; if two results differ by more than 0.03, repeat until they agree.

Offline (numbers you already read):  python scripts/window_check.py --open 60.2 --film 52.9 --air 24.1
"""
from __future__ import annotations

import argparse
import sys

import numpy as np

from pivoteye.thermal_window import transmission

FRAMES = 9
SPOT = 10   # half-width of the centre square, pixels


def _spot(lepton) -> float:
    vals = []
    for _ in range(FRAMES):
        f = np.asarray(lepton.read_c(), dtype=np.float64)
        h, w = f.shape
        vals.append(np.median(f[h // 2 - SPOT:h // 2 + SPOT, w // 2 - SPOT:w // 2 + SPOT]))
    return float(np.median(vals))


def live() -> tuple[float, float, float]:
    from pivoteye.node.hardware import SHT45, Lepton
    lep, air = Lepton(), SHT45()
    input("Step 1: no film, target in the centre. Press Enter... ")
    open1 = _spot(lep)
    input(f"  target {open1:.1f} degC. Step 2: film in front of the lens. Press Enter... ")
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
    a = p.parse_args(argv)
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
    print(f"Film transmission: {tau:.2f}")
    if not 0.3 <= tau <= 1.0:
        sys.exit("Outside 0.3-1.0: check the film is flat, unpigmented and clean, and repeat.")
    if tau < 0.6:
        print("Low: use thinner film (0.025-0.05 mm). Readings will be noisier.")
    print(f"Add to farm.yaml:  thermal_window_transmission: {tau:.2f}")


if __name__ == "__main__":
    main()
