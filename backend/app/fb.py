"""Firebase Admin: verifikasi login admin dan tulis hasil ke Realtime Database. Opsional (mode uji tanpa Firebase)."""
import json, os
_app = None; _ready = False


def init():
    global _app, _ready
    url = os.getenv("FIREBASE_DATABASE_URL")
    cred_json = os.getenv("FIREBASE_CREDENTIALS_JSON")           # isi file service account (rahasia!)
    cred_file = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")      # atau lokasi file-nya
    if not url or not (cred_json or cred_file):
        return False
    import firebase_admin
    from firebase_admin import credentials
    cred = credentials.Certificate(json.loads(cred_json) if cred_json else cred_file)
    _app = firebase_admin.initialize_app(cred, {"databaseURL": url}); _ready = True
    return True


def ready(): return _ready


def verify(authorization: str | None) -> str:
    """Kembalikan email admin bila token sah dan email ada di daftar ADMIN_EMAILS; selain itu lempar PermissionError."""
    if os.getenv("AUTH_DISABLED") == "1":
        return "dev@local"
    if not _ready:
        raise PermissionError("Server belum terhubung ke Firebase (cek variabel lingkungan).")
    if not authorization or not authorization.lower().startswith("bearer "):
        raise PermissionError("Token login tidak ada.")
    from firebase_admin import auth
    try:
        tok = auth.verify_id_token(authorization.split(" ", 1)[1])
    except Exception as e:
        raise PermissionError(f"Token tidak valid: {type(e).__name__}")
    email = (tok.get("email") or "").lower()
    allow = [e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()]
    if not allow or email not in allow:                           # daftar kosong = tolak semua (aman secara bawaan)
        raise PermissionError("Akun ini bukan admin.")
    if os.getenv("REQUIRE_VERIFIED", "0") == "1" and not tok.get("email_verified", False):
        raise PermissionError("Email admin belum diverifikasi.")
    return email


def write(updates: dict):
    from firebase_admin import db
    db.reference("/").update(updates)


def server_ts():
    return {".sv": "timestamp"}
