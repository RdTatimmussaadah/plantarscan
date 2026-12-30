import os, sys
os.environ["AUTH_DISABLED"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np, pandas as pd
from fastapi.testclient import TestClient
from app.main import app

SUBJ = {"id": "UJI-001", "name": "Uji Coba", "age": 17, "sex": "L", "height_cm": 168, "weight_kg": 60, "shoe_size": 41}
FLAT = [0.0, 8.0, 9.0, 7.0, 3.0, 9.0, 12.0, 11.0]
NORM = [2.0, 9.0, 10.0, 6.0, 0.1, 7.0, 13.0, 12.0]


def body(l=NORM, r=FLAT, samples=True, **kw):
    mk = lambda v: {"newton": v, "samples": ([[float(x) for x in np.array(v) * f] for f in (1.0, 1.02, 0.98, 1.01, 0.99)] if samples else None)}
    return {"subject": dict(SUBJ), "record_key": "-Nabc123", "left": mk(l), "right": mk(r), **kw}


def test_health_and_classify():
    with TestClient(app) as c:
        h = c.get("/health").json(); assert h["status"] == "ok" and "numerik" in h and "heatmap" not in h
        r = c.post("/classify", json=body()); assert r.status_code == 200, r.text
        j = r.json()
        for side in ("left", "right"):
            assert j[side]["numerik"]["label"] in ("normal", "abnormal") and 0 <= j[side]["numerik"]["p_abnormal"] <= 1
            assert "heatmap" not in j[side] and j[side]["kualitas"]["ok"]
        assert j["persisted"] is False and "manual" not in j


def test_numeric_consistent_with_training_data():
    """Prediksi backend untuk kaki dari dataset = prediksi langsung dari model dengan fitur yang sama."""
    import joblib
    from app.features import add_features
    p = joblib.load(os.path.join(os.path.dirname(__file__), "..", "models", "model_numerik_final.joblib"))
    d = pd.read_csv(os.environ.get("DATASET", "dataset_per_kaki_v2.csv")) if os.path.exists(os.environ.get("DATASET", "dataset_per_kaki_v2.csv")) else None
    if d is None: return
    row = d.iloc[3]; v = [float(row[f"s{i}"]) for i in range(8)]
    ref = float(p["model"].predict_proba(add_features(d.iloc[[3]])[p["fitur"]])[0, 1])
    s = {"id": "X1", "age": float(row.age), "sex": str(row.sex), "height_cm": float(row.height_cm), "weight_kg": float(row.weight_kg), "shoe_size": float(row.shoe_size)}
    with TestClient(app) as c:
        j = c.post("/classify", json={"subject": s, "record_key": "k1", "left": {"newton": v}, "right": {"newton": v}}).json()
    assert abs(j["left"]["numerik"]["p_abnormal"] - round(ref, 4)) < 1e-4


def test_unstable_recording_flagged():
    b = body(); b["right"]["samples"] = [[5, 5, 5, 5, 5, 5, 5, 5], [0, 0, 0, 0, 30, 0, 0, 0], [30, 0, 0, 0, 0, 0, 0, 0]]
    with TestClient(app) as c:
        j = c.post("/classify", json=b).json()
    assert j["right"]["kualitas"]["ok"] is False and "ulangi" in j["right"]["kualitas"]["pesan"]


def test_bad_input_rejected():
    with TestClient(app) as c:
        assert c.post("/classify", json=body(l=[1, 2, 3])).status_code == 422
        b = body(); b["subject"]["id"] = "bad id!"; assert c.post("/classify", json=b).status_code == 422
        b = body(l=[0] * 8); assert c.post("/classify", json=b).status_code == 422     # tidak ada beban


def test_auth_required_when_enabled():
    os.environ["AUTH_DISABLED"] = "0"
    try:
        with TestClient(app) as c:
            assert c.post("/classify", json=body()).status_code == 401
    finally:
        os.environ["AUTH_DISABLED"] = "1"
