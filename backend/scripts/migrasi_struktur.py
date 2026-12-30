"""Sekali jalan: merapikan Firebase ke struktur final (hanya sensor_data dan subjects).
  - history/{key} di tiap subjek  -> disalin ke recordings/{key}/hasil (bila rekamannya ada), lalu history dihapus
  - subjects/{id}/info/n_exams, label_left, label_right dihapus (hasil manual tidak dipakai lagi di web)
  - node exams, subject_index, admins, devices di root dihapus
Bawaan = SIMULASI (hanya mencetak apa yang akan dilakukan). Tambah --terapkan untuk benar-benar mengubah.
Jalankan dari folder backend dengan .env terisi:   python scripts/migrasi_struktur.py   lalu   python scripts/migrasi_struktur.py --terapkan
PERINGATAN: --terapkan menghapus data. Export cadangan dulu (Realtime Database > Data > menu tiga titik > Export JSON)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from dotenv import load_dotenv
load_dotenv()
from app import fb
from firebase_admin import db
assert fb.init(), "Isi FIREBASE_DATABASE_URL dan kredensial di .env"
APPLY = "--terapkan" in sys.argv
upd, n_hist, n_skip = {}, 0, 0
for k in (db.reference("subjects").get(shallow=True) or {}):
    hist = db.reference(f"subjects/{k}/history").get() or {}
    recs = db.reference(f"subjects/{k}/recordings").get(shallow=True) or {}
    for rk, h in hist.items():
        if rk in recs and isinstance(h, dict) and h.get("numerik"):
            upd[f"subjects/{k}/recordings/{rk}/hasil"] = {"left": h["numerik"].get("left"), "right": h["numerik"].get("right"),
                "kualitas_ok": h.get("kualitas_ok", True), "model": str((h.get("model") or {}).get("numerik", {}).get("model", "-")), "created": h.get("created")}
            n_hist += 1
        else:
            n_skip += 1
    if hist: upd[f"subjects/{k}/history"] = None
    for f in ("n_exams", "label_left", "label_right"):
        upd[f"subjects/{k}/info/{f}"] = None
for node in ("exams", "subject_index", "admins", "devices"):
    upd[node] = None
print(f"{n_hist} hasil dipindah ke recordings/*/hasil, {n_skip} riwayat dilewati (rekaman tidak ada / bukan numerik).")
print("Node dihapus di root: exams, subject_index, admins, devices. Total operasi:", len(upd))
if APPLY: db.reference("/").update(upd); print("SELESAI diterapkan.")
else: print("Ini SIMULASI. Tambah --terapkan untuk menjalankan.")
