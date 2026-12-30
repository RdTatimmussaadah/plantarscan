"""FastAPI: POST /classify menerima rata-rata sensor (Newton) kedua kaki + biodata, memprediksi dengan
model numerik, menyimpan hasil ke Firebase (subjects/{id}/recordings/{key}/hasil), dan mengembalikannya ke website."""
import os, re
try:
    from dotenv import load_dotenv
    load_dotenv()          # membaca backend/.env otomatis (Windows/Mac/Linux)
except ImportError:
    pass
from typing import Optional
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from . import fb
from .inference import Engine

MODELS_DIR = os.getenv("MODELS_DIR", os.path.join(os.path.dirname(__file__), "..", "models"))
from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(_):
    global engine
    fb.init()
    engine = Engine(MODELS_DIR)
    yield


app = FastAPI(title="Klasifikasi Lengkung Kaki", version="2.0", lifespan=lifespan)
origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5500,http://127.0.0.1:5500").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"])
engine: Optional[Engine] = None


class Subject(BaseModel):
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,40}$")
    name: Optional[str] = Field(default=None, max_length=80)
    age: float = Field(ge=3, le=100)
    sex: str = Field(pattern="^[LP]$")
    height_cm: float = Field(ge=80, le=230)
    weight_kg: float = Field(ge=10, le=250)
    shoe_size: float = Field(ge=20, le=60)


class Foot(BaseModel):
    newton: list[float]
    samples: Optional[list[list[float]]] = None

    @field_validator("newton")
    @classmethod
    def _8(cls, v):
        if len(v) != 8 or any(x < 0 or x != x for x in v):
            raise ValueError("newton harus 8 angka tidak negatif (s0..s7)")
        return v


class Req(BaseModel):
    subject: Subject
    record_key: str = Field(pattern=r"^[A-Za-z0-9_-]{1,40}$")
    left: Foot
    right: Foot


def hasil_ringkas(out: dict) -> dict:
    """Bentuk hasil yang disimpan (dan dibaca website): label + peluang abnormal tiap kaki, kualitas rekaman, nama model."""
    L, R, m = out["left"], out["right"], out["model"]
    return {"left": L["numerik"], "right": R["numerik"], "kualitas_ok": bool(L["kualitas"]["ok"] and R["kualitas"]["ok"]),
            "model": f"{m['numerik']['model']} / {m['numerik']['set']}", "uji_coba": bool(m["model_uji_coba"]), "created": fb.server_ts()}


@app.get("/health")
def health():
    return {"status": "ok", "firebase": fb.ready(), **(engine.info() if engine else {})}


@app.post("/classify")
def classify(req: Req, authorization: Optional[str] = Header(default=None)):
    try:
        admin = fb.verify(authorization)
    except PermissionError as e:
        raise HTTPException(401, str(e))
    subj = req.subject.model_dump()
    res = {}
    for side, foot in (("left", req.left), ("right", req.right)):
        q = engine.kualitas(foot.newton, foot.samples)
        try:
            p = engine.predict_foot(foot.newton, subj)
        except ValueError as e:
            raise HTTPException(422, f"Kaki {side}: {e}")
        res[side] = {"numerik": p["numerik"], "kualitas": q}
    out = {"record_key": req.record_key, "subject_id": subj["id"], "left": res["left"], "right": res["right"],
           "model": engine.info(), "diperiksa_oleh": admin, "persisted": False}
    if fb.ready():
        # hasil disimpan DI DALAM rekaman subjek: subjects/{id}/recordings/{key}/hasil (tidak ada node lain)
        fb.write({f"subjects/{subj['id']}/recordings/{req.record_key}/hasil": hasil_ringkas(out)})
        out["persisted"] = True
    return out
