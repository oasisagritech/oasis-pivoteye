"""Field test record: what the person who walked to a spot really found, and the running score.

Three kinds of record: a spot PivotEye flagged, a random spot it did not flag (the fair
comparison), and a problem someone found that it missed. Photos are re-encoded on arrival, which
drops the phone's location and other hidden data, and stay on the hub.
"""
from __future__ import annotations

import csv
import io
import random
import re
import threading
from collections.abc import Callable, Iterable
from datetime import datetime, timedelta, UTC
from pathlib import Path

import cv2
import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

from pivoteye.config import FarmConfig
from pivoteye.geo import cell_of, sectors_in_ring
from pivoteye.hub import db
from pivoteye.hub.diseases import BY_ID, DISEASES, GROUPS
from pivoteye.hub.i18n import norm_lang, t

SOURCES = ("flagged", "random", "missed")
METRICS = ("cwsi", "ndvi", "disease_score", "pest_score")
CONFIRMED_BY = ("eye", "stem_test", "lab")
OTHER_FINDINGS = ("healthy", "water_stress", "nozzle", "pest", "nutrition", "other", "not_sure")
FINDINGS = frozenset(BY_ID) | frozenset(OTHER_FINDINGS)
# Findings that are the same kind of problem as the alarm. Low vigour has many true causes.
_RIGHT = {"cwsi": frozenset({"water_stress", "nozzle"}), "pest_score": frozenset({"pest"}),
          "disease_score": frozenset(BY_ID), "ndvi": FINDINGS - {"healthy", "not_sure"}}
RANDOM_CHECKS = 5
SCANNED_WITHIN = timedelta(days=7)
MAX_PHOTO_BYTES = 15_000_000
MAX_NOTE = 500
_COLUMNS = ("id", "ts", "source", "metric", "pass_id", "ring", "sector", "scanned", "found",
            "confirmed_by", "note", "photo")


def score(rows: Iterable) -> dict:
    """Counts only, never a percentage: a field test starts with small numbers.

    The latest record for a spot replaces earlier ones (a laboratory result arrives later)."""
    latest: dict[tuple, dict] = {}
    for r in sorted((dict(x) for x in rows), key=lambda x: x["id"]):
        latest[(r["source"], r["metric"], r["pass_id"], r["ring"], r["sector"])] = r
    flagged: dict[str, dict[str, int]] = {}
    rnd = {"checked": 0, "problem": 0, "not_sure": 0}
    missed = {"in_scanned_strip": 0, "outside": 0}
    found: dict[str, dict[str, int]] = {}
    for r in latest.values():
        what = r["found"]
        unsure, real = what == "not_sure", what not in ("healthy", "not_sure")
        if r["source"] == "flagged":
            f = flagged.setdefault(r["metric"], {"checked": 0, "real": 0, "right_kind": 0, "not_sure": 0})
            f["not_sure"] += unsure
            f["checked"] += not unsure
            f["real"] += real
            f["right_kind"] += real and what in _RIGHT[r["metric"]]
        elif r["source"] == "random":
            rnd["not_sure"] += unsure
            rnd["checked"] += not unsure
            rnd["problem"] += real
        elif real:
            missed["in_scanned_strip" if r["scanned"] else "outside"] += 1
        if real:
            c = found.setdefault(what, {"total": 0, "lab": 0})
            c["total"] += 1
            c["lab"] += r["confirmed_by"] == "lab"
    return {"flagged": flagged, "random": rnd, "missed": missed, "found": found}


def _clean_photo(raw: bytes) -> bytes:
    if len(raw) > MAX_PHOTO_BYTES:
        raise HTTPException(422, "photo too large")
    try:
        img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR) if raw else None
    except cv2.error:
        img = None
    if img is None:
        raise HTTPException(422, "not a readable photo")
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 92])
    if not ok:
        raise HTTPException(422, "not a readable photo")
    return buf.tobytes()


def _safe_cell(v):
    """Spreadsheets run text that starts with = + - @ as a formula; keep it as text."""
    return "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r") else v


def register_scout(app: FastAPI, cfg: FarmConfig, db_path: Path, data_dir: Path,
                   directions: Callable, flagged_cells: Callable) -> None:
    """`directions(cells, lang)` -> text; `flagged_cells()` -> (latest pass id, set of flagged cells)."""
    lock = threading.Lock()
    rings = int(cfg.pivot_length_m // cfg.cell_m)

    def scanned(con, ring: int, sector: int, now: datetime) -> bool:
        rows = con.execute(
            "SELECT DISTINCT angle, radius_m FROM photos WHERE ts>=? AND angle IS NOT NULL"
            " AND radius_m>=? AND radius_m<?",
            (db.iso(now - SCANNED_WITHIN), ring * cfg.cell_m, (ring + 1) * cfg.cell_m)).fetchall()
        return any(cell_of(r["angle"], r["radius_m"], cfg.cell_m) == (ring, sector) for r in rows)

    @app.get("/api/scout/options")
    def options(lang: str | None = None):
        lang = norm_lang(lang)
        groups = [{"label": t("scout_other", lang),
                   "items": [{"id": x, "label": t("found_" + x, lang), "confirm": None} for x in OTHER_FINDINGS]}]
        for g, names in GROUPS.items():
            groups.append({"label": names[lang], "items": [
                {"id": d.id, "label": d.name[lang], "confirm": d.confirm[lang]}
                for d in DISEASES if d.group == g]})
        return {"groups": groups,
                "confirmed_by": [{"id": x, "label": t("by_" + x, lang)} for x in CONFIRMED_BY]}

    @app.get("/api/scout/plan")
    def plan(lang: str | None = None):
        """Spots PivotEye did NOT flag, picked at random but the same all day, to check as well."""
        lang = norm_lang(lang)
        pid, flagged = flagged_cells()
        if pid is None:
            return {"pass_id": None, "random": []}
        con = db.connect(db_path)
        try:
            cells = {(r["ring"], r["sector"]) for r in con.execute(
                "SELECT DISTINCT ring, sector FROM cells WHERE pass_id=?", (pid,))}
        finally:
            con.close()
        pool = sorted(cells - flagged)
        rng = random.Random(f"{pid}-{datetime.now(UTC).date().isoformat()}")
        picked = sorted(rng.sample(pool, min(RANDOM_CHECKS, len(pool))))
        return {"pass_id": pid, "random": [
            {"ring": r, "sector": s, "directions": directions([(r, s)], lang)} for r, s in picked]}

    @app.post("/api/scout", status_code=201)
    def record(source: str = Form(...), found: str = Form(...), confirmed_by: str = Form("eye"),
               metric: str | None = Form(None), pass_id: int | None = Form(None),
               ring: int | None = Form(None), sector: int | None = Form(None),
               radius_m: float | None = Form(None), bearing_deg: float | None = Form(None),
               note: str = Form(""), photo: UploadFile | None = File(None), lang: str | None = None):
        if source not in SOURCES or found not in FINDINGS or confirmed_by not in CONFIRMED_BY:
            raise HTTPException(422, "unknown source, finding or check")
        if (source == "flagged") != (metric in METRICS):
            raise HTTPException(422, "a flagged spot needs its alarm type; other records have none")
        if ring is None and radius_m is not None and bearing_deg is not None:
            if not (0 <= radius_m < cfg.pivot_length_m and 0 <= bearing_deg <= 360):
                raise HTTPException(422, "that place is outside the field")
            ring, sector = cell_of(bearing_deg, radius_m, cfg.cell_m)
        if ring is None or sector is None or not (0 <= ring < rings and 0 <= sector < sectors_in_ring(ring)):
            raise HTTPException(422, "that place is outside the field")
        now = datetime.now(UTC)
        rel = None
        if photo is not None and photo.filename:
            clean = _clean_photo(photo.file.read(MAX_PHOTO_BYTES + 1))
            name = re.sub(r"[^0-9]", "", db.iso(now))[:20] + f"-{found}-r{ring}s{sector}.jpg"
            rel = f"scout/{now:%Y-%m-%d}/{name}"
            path = data_dir / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(clean)
        with lock:
            con = db.connect(db_path)
            try:
                cur = con.execute(
                    "INSERT INTO scout(ts,source,metric,pass_id,ring,sector,scanned,found,confirmed_by,note,photo)"
                    " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (db.iso(now), source, metric, pass_id, ring, sector, int(scanned(con, ring, sector, now)),
                     found, confirmed_by, note.strip()[:MAX_NOTE], rel))
                con.commit()
                rid = cur.lastrowid
            finally:
                con.close()
        d = BY_ID.get(found)
        return {"id": rid, "warning": d.warning[norm_lang(lang)] if d and d.warning else None}

    def rows() -> list:
        con = db.connect(db_path)
        try:
            return con.execute(f"SELECT {','.join(_COLUMNS)} FROM scout ORDER BY id").fetchall()
        finally:
            con.close()

    @app.get("/api/scout/score")
    def current_score(lang: str | None = None):
        lang = norm_lang(lang)
        s = score(rows())
        names = {k: BY_ID[k].name[lang] if k in BY_ID else t("found_" + k, lang) for k in s["found"]}
        return {**s, "names": names}

    @app.get("/api/scout.csv")
    def as_csv():
        out = io.StringIO()
        w = csv.writer(out)
        w.writerow(_COLUMNS)
        for r in rows():
            w.writerow([_safe_cell(v) for v in r])
        return Response("\ufeff" + out.getvalue(), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": 'attachment; filename="pivoteye-field-test.csv"'})
