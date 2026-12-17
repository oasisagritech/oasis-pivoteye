"""Correct thermal readings taken through a film window (HDPE) in front of the Lepton.

A thin film passes only part of the infrared from the crop (its transmission, tau) and adds
its own glow, at roughly air temperature, for the rest. The camera then reports a temperature
pulled towards the film's. Model, in 8-14 um band radiance L:

    L_seen = tau * L_crop + (1 - tau) * L_film

`correct` solves this for the crop temperature. tau is measured once per film on the bench
(`scripts/window_check.py`); it is not assumed. The model ignores reflection off the film and
the film's own emissivity being slightly less than 1 - tau; both are folded into the measured
tau, which is why tau must be measured with the film actually used.

On the bench (film, room and camera at one temperature) that folding is exact. In the field
the film and the inside of a sunlit pod can be warmer than the outside air used here as the
film temperature, which biases canopy readings warm by up to a few degC. The 3-day sun test
measures that bias against a reference target and `thermal_offset_c` in farm.yaml removes it.
"""
from __future__ import annotations

import numpy as np

_C1 = 1.191042972e-16   # 2hc^2, W m^2 / sr
_C2 = 1.438776877e-2    # hc/k, m K
_WL = np.linspace(8e-6, 14e-6, 241)
_GRID_C = np.linspace(-60.0, 200.0, 5201)


def band_radiance(t_c) -> np.ndarray:
    """Blackbody radiance integrated over 8-14 um (Lepton band), W m^-2 sr^-1."""
    t = np.asarray(t_c, dtype=np.float64)[..., None] + 273.15
    spectral = _C1 / _WL**5 / np.expm1(_C2 / (_WL * t))
    return np.trapezoid(spectral, _WL, axis=-1) if hasattr(np, "trapezoid") \
        else np.trapz(spectral, _WL, axis=-1)


_GRID_L = band_radiance(_GRID_C)


def _to_temp(radiance: np.ndarray) -> np.ndarray:
    return np.interp(radiance, _GRID_L, _GRID_C, left=np.nan, right=np.nan)


def correct(observed_c, transmission: float, window_c: float) -> np.ndarray:
    """Crop temperature from what the camera saw through a film of this transmission."""
    if not 0.0 < transmission <= 1.0:
        raise ValueError(f"transmission must be in (0, 1], got {transmission}")
    obs = np.asarray(observed_c, dtype=np.float32)
    if transmission == 1.0:
        return obs
    seen = band_radiance(obs)
    crop = (seen - (1.0 - transmission) * band_radiance(window_c)) / transmission
    return _to_temp(crop).astype(np.float32)


def transmission(open_c: float, film_c: float, window_c: float) -> float:
    """Film transmission from one warm target read without and with the film.

    open_c: target as seen with no film; film_c: the same target through the film;
    window_c: film temperature (room/air temperature on the bench)."""
    if not all(np.isfinite(v) for v in (open_c, film_c, window_c)):
        raise ValueError("readings must be finite numbers")
    if open_c - window_c < 10.0:
        raise ValueError("the target must be at least 10 degC warmer than the film "
                         f"(got {open_c:.1f} vs {window_c:.1f})")
    lo, lf, lw = (float(band_radiance(x)) for x in (open_c, film_c, window_c))
    return (lf - lw) / (lo - lw)
