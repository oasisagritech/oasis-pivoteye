"""Farm configuration loading."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Literal

import yaml

from pivoteye.hub.diseases import SIGNS

UnitKind = Literal["smart", "cheap", "trap"]
_KINDS = ("smart", "cheap", "trap")


@dataclass(frozen=True)
class UnitConfig:
    unit_id: str
    kind: UnitKind
    radius_m: float


@dataclass(frozen=True)
class FarmConfig:
    center_lat: float
    center_lon: float
    pivot_length_m: float
    cell_m: float
    units: list[UnitConfig]
    hub_url: str
    mm_at_100pct: float
    planting_date: date
    tower_radii_m: list[float] = field(default_factory=list)
    elevation_m: float = 0.0
    disease_model_is_field_trained: bool = False
    disease_trusted_labels: frozenset[str] | None = None   # None: the first four labels
    trap_interval_h: float = 6.0
    rotation_hours_at_100pct: float = 20.0
    thermal_window_transmission: float = 1.0   # 1.0 = no film in front of the Lepton
    thermal_offset_c: float = 0.0              # field bias from the sun test, added after correction


def end_tower_id(cfg: FarmConfig) -> str | None:
    """The smart unit on the end tower (largest radius): the only one with GPS."""
    smart = [u for u in cfg.units if u.kind == "smart"]
    return max(smart, key=lambda u: u.radius_m).unit_id if smart else None


def load_config(path: str) -> FarmConfig:
    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    units = []
    for u in raw["units"]:
        if u["kind"] not in _KINDS:
            raise ValueError(f"unknown unit kind: {u['kind']!r}")
        units.append(UnitConfig(str(u["unit_id"]), u["kind"], float(u["radius_m"])))
    mm_at_100pct = float(raw["mm_at_100pct"])
    if not mm_at_100pct > 0:
        raise ValueError(f"mm_at_100pct must be > 0, got {mm_at_100pct}")
    tau = float(raw.get("thermal_window_transmission", 1.0))
    if not 0.3 <= tau <= 1.0:
        raise ValueError("thermal_window_transmission must be between 0.3 and 1.0 "
                         f"(measure it with scripts/window_check.py), got {tau}")
    offset = float(raw.get("thermal_offset_c", 0.0))
    if not -5.0 <= offset <= 5.0:
        raise ValueError(f"thermal_offset_c must be between -5 and 5 degC, got {offset}")
    disease = raw.get("disease") or {}
    trusted = disease.get("trusted_labels")
    if trusted is not None:
        unknown = sorted(set(map(str, trusted)) - set(SIGNS))
        if unknown:
            raise ValueError(f"unknown disease trusted_labels: {', '.join(unknown)}")
        trusted = frozenset(map(str, trusted))
    planting = raw["planting_date"]
    if not isinstance(planting, date):
        planting = date.fromisoformat(str(planting))
    return FarmConfig(
        center_lat=float(raw["center_lat"]),
        center_lon=float(raw["center_lon"]),
        pivot_length_m=float(raw["pivot_length_m"]),
        cell_m=float(raw["cell_m"]),
        units=units,
        hub_url=str(raw["hub_url"]),
        mm_at_100pct=mm_at_100pct,
        planting_date=planting,
        tower_radii_m=[float(r) for r in raw.get("tower_radii_m", [])],
        elevation_m=float(raw.get("elevation_m", 0.0)),
        disease_model_is_field_trained=bool(disease.get("model_is_field_trained", False)),
        disease_trusted_labels=trusted,
        trap_interval_h=float(raw.get("trap_interval_h", 6.0)),
        rotation_hours_at_100pct=float(raw.get("rotation_hours_at_100pct", 20.0)),
        thermal_window_transmission=tau,
        thermal_offset_c=offset,
    )
