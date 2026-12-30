"""Membuat model UJI COBA agar sistem bisa dijalankan sebelum model final dari Colab tersedia.
- model_numerik_final.joblib : RandomForest Set C dilatih pada dataset_per_kaki_v2.csv (parameter bawaan).
Diberi tanda dev=True sehingga website menampilkan peringatan 'model uji coba'.
GANTI dengan model_numerik_final.joblib dari Colab untuk pemakaian sebenarnya. (Model heatmap tidak dipakai lagi.)"""
import sys, os, joblib, numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from app.features import add_features, RAW, POS

csv = sys.argv[1] if len(sys.argv) > 1 else "dataset_per_kaki_v2.csv"
out = os.path.join(os.path.dirname(__file__), "..", "models"); os.makedirs(out, exist_ok=True)
df = add_features(pd.read_csv(csv)); y = (df.label_binary == "abnormal").astype(int)
TUR = [f"share_{POS[i]}" for i in range(8)] + ["fore_share", "mid_share", "rear_share", "ratio_med_lat", "ratio_fore_rear", "std_share", "max_over_mean"]
DEMO = ["age", "sex_male", "height_cm", "weight_kg", "bmi", "shoe_size"]
fitur = RAW + TUR + DEMO
m = Pipeline([("sc", StandardScaler()), ("clf", RandomForestClassifier(300, class_weight="balanced", random_state=42, n_jobs=-1))]).fit(df[fitur], y)
joblib.dump({"model": m, "fitur": fitur, "kelas": {0: "normal", 1: "abnormal"}, "set": "N-C (+demografi)", "nama_model": "RandomForest (UJI COBA)", "dev": True}, os.path.join(out, "model_numerik_final.joblib"))
print("Model uji coba dibuat di", os.path.abspath(out))
