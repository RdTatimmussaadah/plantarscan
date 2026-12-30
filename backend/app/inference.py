"""Mesin inferensi: memuat model numerik (joblib) dan memprediksi satu kaki. (Model heatmap tidak dipakai lagi.)"""
import os, threading
import numpy as np, pandas as pd, joblib
from .features import add_features

THRESHOLD = 0.5          # ambang keputusan sama dengan saat evaluasi (p_abnormal > 0.5)
MIN_COSINE = 0.90        # ambang kemiripan antar sampel, sama dengan Panduan_Metode (seleksi rekaman)


class Engine:
    def __init__(self, models_dir: str):
        self.lock = threading.Lock()
        self.num = joblib.load(os.path.join(models_dir, "model_numerik_final.joblib"))
        self.dev = bool(self.num.get("dev"))

    def info(self):
        return {"numerik": {"model": self.num.get("nama_model"), "set": self.num.get("set")}, "model_uji_coba": self.dev}

    # ---- kualitas rekaman: kemiripan tiap sampel terhadap rata-rata (cosine), seperti seleksi rekaman di metode
    @staticmethod
    def kualitas(newton, samples):
        x = np.asarray(newton, float)
        out = {"jumlah_sampel": 0, "cosine_min": None, "ok": True, "pesan": ""}
        if x.sum() <= 0:
            return {**out, "ok": False, "pesan": "Tidak ada beban terbaca pada kaki ini."}
        if samples and len(samples) >= 2:
            s = np.asarray(samples, float); m = s.mean(0)
            cos = (s @ m) / (np.linalg.norm(s, axis=1) * np.linalg.norm(m) + 1e-9)
            out["jumlah_sampel"] = int(len(s)); out["cosine_min"] = float(cos.min())
            if cos.min() < MIN_COSINE:
                out["ok"] = False; out["pesan"] = f"Pola tekanan berubah selama perekaman (kemiripan minimum {cos.min():.2f} < {MIN_COSINE}). Minta subjek diam dan ulangi."
        return out

    def predict_foot(self, newton, subject):
        row = {f"s{i}": float(newton[i]) for i in range(8)}
        row.update(age=float(subject["age"]), sex=subject["sex"], height_cm=float(subject["height_cm"]),
                   weight_kg=float(subject["weight_kg"]), shoe_size=float(subject["shoe_size"]))
        X = add_features(pd.DataFrame([row]))[self.num["fitur"]]
        with self.lock:
            pn = float(self.num["model"].predict_proba(X)[0, 1])
        return {"numerik": {"label": "abnormal" if pn > THRESHOLD else "normal", "p_abnormal": round(pn, 4)}}
