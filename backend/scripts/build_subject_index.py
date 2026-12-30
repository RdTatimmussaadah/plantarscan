"""Sekali jalan: membuat node subject_index (kode, nama, usia, gender) dari subjek yang sudah ada di Firebase,
supaya pencarian subjek di website cepat. Jalankan dari folder backend dengan .env terisi:
  python scripts/build_subject_index.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from dotenv import load_dotenv
load_dotenv()
from app import fb
from firebase_admin import db
assert fb.init(), "Isi FIREBASE_DATABASE_URL dan kredensial di .env"
keys = db.reference("subjects").get(shallow=True) or {}
upd = {}
for k in keys:
    info = db.reference(f"subjects/{k}/info").get() or {}
    upd[f"subject_index/{k}"] = {"name": info.get("name", ""), "age": info.get("age"), "sex": info.get("sex")}
db.reference("/").update(upd); print(len(upd), "subjek diindeks")
