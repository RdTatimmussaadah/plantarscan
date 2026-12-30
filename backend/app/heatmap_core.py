"""Pembuat heatmap: SALIN APA ADANYA dari kode v4 milik pengguna (Buat_Heatmap_Training, Sel 3.2).
JANGAN diubah: citra di sini harus identik dengan citra saat model dilatih.
Pengaturan final skripsi: interpolasi = rbf_tps, gamma = 1.0, satuan Newton, 7 sensor (s1..s7)."""
import matplotlib
matplotlib.use("Agg")
# --- awal kode milik pengguna (Buat_Heatmap_Training.ipynb, v4); jangan diubah ---
# ===== 1. PENGATURAN & FUNGSI (jalankan sekali; JANGAN diubah agar hasil sama dengan notebook v4) =====
import numpy as np
from matplotlib.path import Path
from matplotlib.colors import Normalize, LinearSegmentedColormap
from scipy.interpolate import RBFInterpolator, BSpline, splprep, splev

GRID, CANVAS_MM, CX, CY = 128, 280.0, 83.0, 121.0        # 128x128 piksel per kaki, kanvas 280 mm
ANCHOR_OFFSET, N_ANCHORS = 12.0, 28                       # titik jangkar bernilai 0, 12 mm di luar kontur
NX, NY, LAMBDA = 8, 14, 1e-2                              # parameter B-spline (P-spline)
CMAP = LinearSegmentedColormap.from_list("plantar_web",
        [(0, "#0000ff"), (0.25, "#00c8ff"), (0.5, "#00dc3c"), (0.75, "#ffdc00"), (1, "#c80000")], N=256)   # sama dengan web
CMAP.set_bad("white")

# 7 sensor (kaki kanan, mm). Hallux tidak dipakai.
SENSOR_NAMES = ["MTH1", "MTH3", "MTH5", "Medial Arch", "Lateral Midfoot", "Medial Heel", "Lateral Heel"]
S = np.array([(60,172), (80,182), (112,165), (62,100), (108,110), (65,25), (95,25)], float)

PX = CANVAS_MM / GRID
xs = CX - CANVAS_MM/2 + (np.arange(GRID) + 0.5) * PX
ys = CY - CANVAS_MM/2 + (np.arange(GRID) + 0.5) * PX
X, Y = np.meshgrid(xs, ys)
XY = np.column_stack([X.ravel(), Y.ravel()])
EXTENT = [xs[0]-PX/2, xs[-1]+PX/2, ys[0]-PX/2, ys[-1]+PX/2]

SOLE_OUTLINE_R = np.array([
    (39.7,162.4),(36.0,179.6),(35.2,189.3),(36.0,200.5),(38.2,208.7),(42.7,214.6),(48.7,220.6),
    (56.1,223.6),(62.8,223.6),(72.5,221.4),(80.7,217.6),(88.2,213.9),(94.9,210.2),(104.6,202.7),
    (112.8,196.7),(120.3,187.8),(125.5,179.6),(130.7,167.6),(133.7,156.4),(135.2,146.7),
    (134.5,137.8),(131.5,127.3),(128.5,118.4),(123.3,107.2),(121.0,99.0),(118.8,87.8),(115.8,75.8),
    (115.1,61.7),(114.3,46.7),(114.3,34.8),(112.1,20.6),(107.6,10.2),(100.9,-1.0),(87.5,-6.3),
    (77.0,-7.0),(66.6,-7.0),(56.9,-1.8),(47.9,7.2),(43.4,21.4),(44.9,38.5),(45.7,56.4),(47.2,73.6),
    (46.4,93.7),(46.4,113.9),(47.2,127.3),(45.7,141.5),(41.9,153.4)], float)

def smooth_closed(poly, n=400, s=120):
    """Haluskan polygon tertutup dengan spline periodik."""
    pts = np.vstack([poly, poly[:1]])
    tck, _ = splprep([pts[:,0], pts[:,1]], s=s, per=True)
    x, y = splev(np.linspace(0, 1, n, endpoint=False), tck)
    return np.column_stack([x, y])

def polygon_mask(poly, XY, shape):
    return Path(poly).contains_points(XY).reshape(shape)

def smooth_closed(poly, n=400, s=120):
    pts = np.vstack([poly, poly[:1]])
    tck, _ = splprep([pts[:,0], pts[:,1]], s=s, per=True)
    x, y = splev(np.linspace(0, 1, n, endpoint=False), tck)
    return np.column_stack([x, y])

OUTLINE = smooth_closed(SOLE_OUTLINE_R)
MASK = Path(OUTLINE).contains_points(XY).reshape(X.shape)
assert Path(OUTLINE).contains_points(S).all(), "Ada sensor di luar kontur!"

def make_anchors(poly, offset=ANCHOR_OFFSET, n=N_ANCHORS):
    area = 0.5*np.sum(poly[:,0]*np.roll(poly[:,1],-1) - np.roll(poly[:,0],-1)*poly[:,1])
    t = np.roll(poly,-1,0) - np.roll(poly,1,0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    nrm = np.column_stack([t[:,1], -t[:,0]]) if area > 0 else np.column_stack([-t[:,1], t[:,0]])
    idx = np.linspace(0, len(poly), n, endpoint=False).astype(int)
    return poly[idx] + offset*nrm[idx]
ANCHORS = make_anchors(OUTLINE)

def rbf_tps(xy, z, Q):
    return RBFInterpolator(xy, z, kernel="thin_plate_spline", degree=1)(Q)

def _basis(v, a, b, n, k=3):
    t = np.concatenate([[a]*(k+1), np.linspace(a, b, n-k+1)[1:-1], [b]*(k+1)])
    return BSpline.design_matrix(np.clip(v, a, b-1e-9), t, k).toarray()

def bspline_cubic(xy, z, Q, nx=NX, ny=NY, lam=LAMBDA):
    a, b = xy.min(0) - 2, xy.max(0) + 2
    Bx, By = _basis(xy[:,0], a[0], b[0], nx), _basis(xy[:,1], a[1], b[1], ny)
    B = (Bx[:,:,None] * By[:,None,:]).reshape(len(z), -1)
    D1, D2 = np.diff(np.eye(nx), 2, axis=0), np.diff(np.eye(ny), 2, axis=0)
    P = np.kron(D1.T @ D1, np.eye(ny)) + np.kron(np.eye(nx), D2.T @ D2)
    c = np.linalg.solve(B.T @ B + lam*P + 1e-8*np.eye(nx*ny), B.T @ z)
    Bq = (_basis(Q[:,0], a[0], b[0], nx)[:,:,None] * _basis(Q[:,1], a[1], b[1], ny)[:,None,:]).reshape(len(Q), -1)
    return Bq @ c

METODE = {"rbf_tps": rbf_tps, "bspline": bspline_cubic}     # nama folder keluaran = kunci ini

def heatmap(method, v):
    """7 nilai ternormalisasi (0..1) -> grid 128x128, NaN di luar kaki."""
    xy = np.vstack([S, ANCHORS]); z = np.concatenate([v, np.zeros(len(ANCHORS))])
    g = np.clip(METODE[method](xy, z, XY).reshape(X.shape), 0, None)
    g[~MASK] = np.nan
    return g

def normalisasi(x, gamma):
    """Newton 7 sensor -> 0..1 per sampel: (x / sensor tertinggi) ** gamma. gamma=1 = normalisasi max biasa."""
    x = np.clip(np.asarray(x, float), 0, None)
    if x.max() <= 0:
        print("[peringatan] semua sensor 0 -> heatmap kosong"); return np.zeros_like(x)
    return (x / x.max()) ** gamma

def ke_rgb(g, bg=(0, 0, 0)):
    """Grid 0..1 -> gambar RGB uint8 128x128 (latar luar kaki = bg)."""
    rgb = (CMAP(Normalize(0, 1)(np.ma.masked_invalid(np.clip(g, 0, 1))))[..., :3] * 255).astype(np.uint8)
    rgb[np.isnan(g)] = bg
    return rgb

