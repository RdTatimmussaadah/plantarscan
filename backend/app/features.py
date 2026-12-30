"""Fitur numerik: SALIN dari Notebook_Numerik_Final (fungsi add_features). Urutan sensor s0..s7 = indeks Firebase."""
import numpy as np, pandas as pd

POS = {0: "hallux", 1: "mth1", 2: "mth3", 3: "mth5", 4: "arch_med", 5: "mid_lat", 6: "heel_med", 7: "heel_lat"}
FORE, MID, REAR = [0, 1, 2, 3], [4, 5], [6, 7]
MEDIAL, LATERAL = [0, 1, 4, 6], [3, 5, 7]
RAW = [f"s{i}" for i in range(8)]


def add_features(d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    S = d[RAW].to_numpy(float)
    tot = S.sum(1)
    if not (tot > 0).all():
        raise ValueError("Total tekanan 0: sensor tidak terbaca atau tidak ada beban.")
    share = S / tot[:, None]
    for i in range(8):
        d[f"share_{POS[i]}"] = share[:, i]
    d["fore_share"] = share[:, FORE].sum(1)
    d["mid_share"] = share[:, MID].sum(1)
    d["rear_share"] = share[:, REAR].sum(1)
    d["ratio_med_lat"] = S[:, MEDIAL].sum(1) / (S[:, LATERAL].sum(1) + 1e-9)
    d["ratio_fore_rear"] = S[:, FORE].sum(1) / (S[:, REAR].sum(1) + 1e-9)
    d["std_share"] = share.std(1)
    d["max_over_mean"] = S.max(1) / S.mean(1)
    d["sex_male"] = (d["sex"] == "L").astype(int)
    if "bmi" not in d:
        d["bmi"] = d["weight_kg"] / (d["height_cm"] / 100) ** 2
    return d
