"""Field test: disease list, what the walker found, and the score."""
import json
from dataclasses import replace
from datetime import date, datetime, UTC
from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from pivoteye.config import FarmConfig, UnitConfig, end_tower_id, load_config
from pivoteye.hub import db as hubdb
from pivoteye.hub import diseases
from pivoteye.hub.app import create_app
from pivoteye.hub.disease import DISEASE_LABELS, Detection
from pivoteye.hub.i18n import LANGS
from pivoteye.hub.scout import score
from pivoteye.hub.worker import process_new

ROOT = Path(__file__).resolve().parent.parent
CFG = FarmConfig(
    center_lat=30.4, center_lon=30.2, pivot_length_m=100, cell_m=10,
    units=[UnitConfig("smart-1", "smart", 85.0)], hub_url="http://hub.local:8000",
    mm_at_100pct=4.0, planting_date=date(2026, 12, 15), tower_radii_m=[50.0, 85.0])


def _jpeg(w=64, h=48):
    ok, buf = cv2.imencode(".jpg", np.full((h, w, 3), (60, 160, 70), np.uint8))
    assert ok
    return buf.tobytes()


@pytest.fixture
def env(tmp_path):
    """One scanned ring (ring 8), pass 1, a photo in every cell, none of them flagged."""
    db, data = tmp_path / "hub.db", tmp_path / "data"
    client = TestClient(create_app(CFG, db, data))
    con = hubdb.connect(db)
    now = hubdb.iso(datetime.now(UTC))
    con.execute("INSERT INTO passes VALUES(1,?,0,360,359,?)", (now, now))
    n = 53
    for s in range(n):
        con.execute("INSERT INTO photos(id,unit_id,kind,ts,angle,radius_m,pass_id,path,meta_json,image,processed)"
                    " VALUES(?,?,?,?,?,?,1,'x.jpg',?,'color',1)",
                    (f"p{s}", "smart-1", "smart", now, (s + 0.5) / n * 360, 85.0,
                     json.dumps({"image": "color", "capture_id": f"p{s}"})))
        con.execute("INSERT INTO cells VALUES(1,8,?,'cwsi',0.3)", (s,))
    con.commit()
    con.close()
    return client, db, data


def _post(client, files=None, **kw):
    form = {"source": "flagged", "metric": "disease_score", "pass_id": 1, "ring": 8, "sector": 3,
            "found": "late_blight", "confirmed_by": "eye"} | kw
    return client.post("/api/scout", data={k: v for k, v in form.items() if v is not None}, files=files)


# ---- the disease list ------------------------------------------------------------------------
def test_every_disease_is_named_in_both_languages_and_has_a_known_group_and_sign():
    ids = [d.id for d in diseases.DISEASES]
    assert len(ids) == len(set(ids))
    for d in diseases.DISEASES:
        assert d.group in diseases.GROUPS
        assert d.sign is None or d.sign in diseases.SIGNS
        for field in ("name", "confirm"):
            assert set(getattr(d, field)) == set(LANGS) and all(getattr(d, field).values())
    assert {d.group for d in diseases.DISEASES} == {"water_mold", "fungus", "bacterium", "virus"}


def test_detector_keeps_the_first_labels_and_knows_every_sign():
    assert {"late_blight", "early_blight", "virus", "wilt"} <= DISEASE_LABELS
    assert DISEASE_LABELS == set(diseases.SIGNS)


def test_a_wilt_can_have_several_causes_so_the_photo_never_names_one():
    causes = {d.id for d in diseases.DISEASES if d.sign == "wilt"}
    assert {"brown_rot", "fusarium_wilt", "verticillium_wilt"} <= causes


# ---- trust, one label at a time --------------------------------------------------------------
class _Fake:
    def __init__(self, *labels):
        self.labels = labels

    def detect(self, img):
        return [Detection(x, 0.9, (1, 2, 20, 30), True) for x in self.labels]


def _suspected(tmp_path, cfg, *labels):
    con = hubdb.connect(tmp_path / "h.db")
    hubdb.init_db(tmp_path / "h.db")
    (tmp_path / "a.jpg").write_bytes(_jpeg())
    con.execute("INSERT INTO photos(id,unit_id,kind,ts,path,meta_json,image) VALUES('a','smart-1','smart',"
                "'2026-12-26T10:00:00+00:00',?,'{\"image\":\"color\"}','color')", (str(tmp_path / "a.jpg"),))
    con.commit()
    process_new(con, _Fake(*labels), cfg, tmp_path / "data")
    m = json.loads(con.execute("SELECT meta_json FROM photos").fetchone()[0])
    return {d["label"]: d["suspected"] for d in m["detections"]}


def test_new_labels_are_detected_and_stay_suspected_until_listed(tmp_path):
    cfg = replace(CFG, disease_model_is_field_trained=True)
    assert _suspected(tmp_path, cfg, "late_blight", "powdery_mildew") == {
        "late_blight": False, "powdery_mildew": True}


def test_trusted_labels_limits_trust_to_the_listed_ones(tmp_path):
    cfg = replace(CFG, disease_model_is_field_trained=True,
                  disease_trusted_labels=frozenset({"early_blight"}))
    assert _suspected(tmp_path, cfg, "late_blight", "early_blight") == {
        "late_blight": True, "early_blight": False}


def test_listing_labels_does_nothing_while_the_model_is_not_field_trained(tmp_path):
    cfg = replace(CFG, disease_trusted_labels=frozenset({"late_blight"}))
    assert _suspected(tmp_path, cfg, "late_blight") == {"late_blight": True}


def test_config_rejects_an_unknown_trusted_label(tmp_path):
    text = (ROOT / "farm.field-test.yaml").read_text(encoding="utf-8")
    p = tmp_path / "f.yaml"
    p.write_text(text.replace("model_is_field_trained: false",
                              "model_is_field_trained: true\n  trusted_labels: [late_blite]"), encoding="utf-8")
    with pytest.raises(ValueError, match="late_blite"):
        load_config(str(p))


# ---- the smallest kit ------------------------------------------------------------------------
def test_field_test_config_is_one_smart_pod_and_one_close_up_camera():
    cfg = load_config(str(ROOT / "farm.field-test.yaml"))
    assert [(u.unit_id, u.kind) for u in cfg.units] == [("smart-1", "smart"), ("close-1", "cheap")]
    assert end_tower_id(cfg) == "smart-1"
    a, b = cfg.units
    assert int(a.radius_m // cfg.cell_m) == int(b.radius_m // cfg.cell_m)   # same strip of the field
    assert cfg.disease_model_is_field_trained is False


# ---- recording what was found ------------------------------------------------------------------
def test_record_with_photo_is_stored_without_the_phone_location(env):
    client, db, data = env
    exif = b"\xff\xe1\x00\x10Exif\x00\x00SECRETGP"
    raw = _jpeg()
    r = _post(client, files={"photo": ("leaf.jpg", raw[:2] + exif + raw[2:], "image/jpeg")}, note="lower leaves")
    assert r.status_code == 201, r.text
    row = hubdb.connect(db).execute("SELECT * FROM scout").fetchone()
    assert (row["found"], row["ring"], row["sector"], row["note"]) == ("late_blight", 8, 3, "lower leaves")
    saved = (data / row["photo"]).read_bytes()
    assert b"SECRETGP" not in saved and cv2.imdecode(np.frombuffer(saved, np.uint8), 1) is not None


@pytest.mark.parametrize("bad", [
    {"found": "made_up"}, {"source": "x"}, {"metric": "x"}, {"confirmed_by": "x"},
    {"ring": -1}, {"ring": 10}, {"sector": 53}, {"source": "flagged", "metric": None}])
def test_bad_records_are_refused(env, bad):
    client, db, _ = env
    assert _post(client, **bad).status_code == 422
    assert hubdb.connect(db).execute("SELECT COUNT(*) FROM scout").fetchone()[0] == 0


def test_a_file_that_is_not_a_picture_is_refused(env):
    client, _, data = env
    assert _post(client, files={"photo": ("a.jpg", b"<script>", "image/jpeg")}).status_code == 422
    assert not list(data.glob("scout/**/*.jpg"))


def test_missed_report_by_distance_and_direction_knows_if_the_strip_was_scanned(env):
    client, db, _ = env
    base = {"source": "missed", "metric": None, "ring": None, "sector": None, "pass_id": None}
    assert _post(client, **base, radius_m=84, bearing_deg=90).status_code == 201
    assert _post(client, **base, radius_m=30, bearing_deg=90).status_code == 201
    rows = hubdb.connect(db).execute("SELECT ring, scanned FROM scout ORDER BY id").fetchall()
    assert [tuple(r) for r in rows] == [(8, 1), (3, 0)]


# ---- where to walk ---------------------------------------------------------------------------
def test_plan_gives_the_same_random_checks_all_day_and_only_scanned_cells(env):
    client, _, _ = env
    a = client.get("/api/scout/plan?lang=en").json()
    assert a == client.get("/api/scout/plan?lang=en").json()
    assert len(a["random"]) == 5 and len({(c["ring"], c["sector"]) for c in a["random"]}) == 5
    assert all(c["ring"] == 8 and "Tower 2" in c["directions"] for c in a["random"])


def test_options_list_diseases_in_arabic_and_english(env):
    client, _, _ = env
    en = client.get("/api/scout/options?lang=en").json()
    ar = client.get("/api/scout/options").json()
    ids = [o["id"] for g in en["groups"] for o in g["items"]]
    assert ids == [o["id"] for g in ar["groups"] for o in g["items"]]
    assert {d.id for d in diseases.DISEASES} | {"healthy", "water_stress", "nozzle", "pest", "not_sure"} <= set(ids)
    assert "اللفحة المتأخرة" in json.dumps(ar, ensure_ascii=False)


# ---- the score -------------------------------------------------------------------------------
def _row(i, source="flagged", metric="disease_score", sector=0, found="late_blight", scanned=1, by="eye"):
    return dict(id=i, source=source, metric=metric, pass_id=1, ring=8, sector=sector, found=found,
                scanned=scanned, confirmed_by=by)


def test_score_counts_real_right_and_random():
    s = score([
        _row(1, sector=1), _row(2, sector=2, found="healthy"), _row(3, sector=3, found="water_stress"),
        _row(4, sector=4, found="not_sure"),
        _row(5, metric="cwsi", sector=5, found="nozzle"),
        _row(6, source="random", metric=None, sector=6, found="healthy"),
        _row(7, source="random", metric=None, sector=7, found="early_blight", by="lab"),
        _row(8, source="missed", metric=None, sector=8), _row(9, source="missed", metric=None, sector=9, scanned=0)])
    assert s["flagged"]["disease_score"] == {"checked": 3, "real": 2, "right_kind": 1, "not_sure": 1}
    assert s["flagged"]["cwsi"] == {"checked": 1, "real": 1, "right_kind": 1, "not_sure": 0}
    assert s["random"] == {"checked": 2, "problem": 1, "not_sure": 0}
    assert s["missed"] == {"in_scanned_strip": 1, "outside": 1}
    assert s["found"]["late_blight"] == {"total": 3, "lab": 0}
    assert s["found"]["early_blight"] == {"total": 1, "lab": 1}


def test_a_later_answer_for_the_same_spot_replaces_the_first():
    s = score([_row(1, found="not_sure"), _row(2, found="brown_rot", by="lab")])
    assert s["flagged"]["disease_score"] == {"checked": 1, "real": 1, "right_kind": 1, "not_sure": 0}
    assert s["found"] == {"brown_rot": {"total": 1, "lab": 1}}


def test_brown_rot_carries_its_warning(env):
    client, _, _ = env
    r = _post(client, found="brown_rot").json()
    assert r["warning"]
    assert _post(client, found="late_blight", sector=4).json()["warning"] is None


def test_score_and_csv_come_from_the_hub(env):
    client, _, _ = env
    _post(client, note="=1+1")
    assert client.get("/api/scout/score").json()["flagged"]["disease_score"]["checked"] == 1
    csv = client.get("/api/scout.csv")
    assert csv.headers["content-type"].startswith("text/csv")
    assert "late_blight" in csv.text and "\n=1+1" not in csv.text and ",=1+1" not in csv.text


def test_hot_spot_names_the_suspected_disease_in_the_reader_s_language(env):
    client, db, _ = env
    con = hubdb.connect(db)
    for s in (10, 11, 12):
        con.execute("UPDATE photos SET meta_json=? WHERE id=?", (json.dumps(
            {"image": "color", "capture_id": f"p{s}", "detections": [
                {"label": "wilt", "score": 0.9, "suspected": True}]}), f"p{s}"))
    con.executemany("INSERT INTO cells VALUES(1,8,?,'disease_score',?)",
                    [(s, 0.9 if s in (10, 11, 12) else 0.0) for s in range(53)])
    con.commit()
    con.close()
    en = client.get("/api/hotspots?lang=en").json()["hotspots"][0]
    assert en["labels"] == ["wilt"] and en["label_names"] == [diseases.SIGNS["wilt"]["en"]]
    assert client.get("/api/hotspots?lang=ar").json()["hotspots"][0]["label_names"] == [diseases.SIGNS["wilt"]["ar"]]
    # a random check never sends the walker to a spot that is already flagged
    assert not {10, 11, 12} & {c["sector"] for c in client.get("/api/scout/plan").json()["random"]}
