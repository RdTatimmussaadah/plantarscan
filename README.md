# PlantarScan — Sistem Plantar Pressure Berbiaya Rendah untuk Klasifikasi Lengkung Kaki

Sistem skrining lengkung kaki berbasis sensor tekanan murah (FSR 402) dan kecerdasan buatan. Petugas (admin) berdiri-kan subjek di atas platform sensor, menekan satu tombol **Periksa**, lalu web menampilkan hasil klasifikasi **normal** atau **abnormal** beserta riwayat dan laporan PDF.

> **Catatan penting:** sistem ini adalah **alat bantu skrining**, bukan alat diagnosis. Hasil abnormal perlu dikonfirmasi oleh tenaga kesehatan.

## Tampilan dan demo

| Gambar | Keterangan |
|---|---|
| ![Arsitektur](docs/arsitektur.png) | Arsitektur sistem |
| ![Sequence](docs/sequence.png) | Diagram urutan proses Periksa |
| ![Activity](docs/activity.png) | Diagram aktivitas |

- **Demo langsung:** https://plantarscan.web.id (cadangan: https://foot-arch.web.app). Halaman memerlukan login admin. Server AI berjalan di komputer peneliti, sehingga demo hanya aktif saat server dinyalakan.
- **Tangkapan layar antarmuka:** *(tambahkan ke folder `docs/`, misalnya `docs/screenshot-hasil.png`. Buramkan nama dan data subjek sebelum diunggah.)*

## Fitur utama

- Perekaman 10 detik dari 16 sensor FSR (8 per kaki) lewat satu tombol **Periksa**.
- Dua cabang model: **numerik** (fitur distribusi tekanan) dan **heatmap** (citra hasil interpolasi), hasilnya ditampilkan berdampingan dengan hasil manual sebagai acuan.
- Penyimpanan data subjek, rekaman, dan riwayat pemeriksaan di Firebase Realtime Database.
- Login admin (Firebase Authentication); server memverifikasi token dan daftar email admin sebelum memproses.
- Laporan PDF per pemeriksaan dan riwayat per subjek.
- Tombol **Klasifikasi ulang** bila server sempat mati; data sensor tetap tersimpan.
- Mode lokal cadangan untuk demo tanpa domain (lihat bagian Menjalankan).

## Ringkasan hasil penelitian

| Cabang | Model terbaik | Akurasi | Catatan |
|---|---|---|---|
| Numerik | Random Forest (Set C) | 78,6% | macro F1 0,755 |
| Heatmap | VGG16, interpolasi RBF-TPS (γ = 1,0) | 75,8% | |

Evaluasi memakai 266 subjek (532 kaki), *nested* 5-fold `StratifiedGroupKFold` (seed 42) tanpa subjek yang bocor antara data latih dan uji. Label berasal dari tes jejak basah dan Chippaux-Smirak Index (<25% tinggi; 25–45% normal; >45% datar).

## Teknologi yang digunakan

| Lapisan | Teknologi |
|---|---|
| Perangkat keras | 16 sensor FSR 402, rangkaian pembagi tegangan, buffer MCP6002, filter RC, 4× ADS1115, mikrokontroler ESP32 |
| Penyimpanan dan autentikasi | Firebase Realtime Database, Firebase Authentication |
| Web | HTML dan JavaScript statis, jsPDF (laporan PDF), Firebase Hosting |
| Server | Python, FastAPI, Uvicorn, Firebase Admin SDK |
| Model AI | scikit-learn (Random Forest), PyTorch dan torchvision (VGG16, ResNet18), NumPy, SciPy, pandas |
| Akses publik | Cloudflare Tunnel (`api.plantarscan.web.id`), DNS Cloudflare, domain `.web.id` |

## Alur sistem

```
Admin login → pilih/isi subjek → tekan "Periksa (10 detik)"
 → ESP32 mengirim data sensor ke Firebase (sensor_data)
 → web merekam 10 detik, menyimpan ke subjects/{id}/recordings
 → web memanggil server FastAPI  POST /classify  (membawa token login)
 → server membuat heatmap dan fitur → model heatmap dan model numerik
 → hasil disimpan ke Firebase (history, exams) lalu ditampilkan di web
```

## Struktur folder

```
.
├── web/                        # Situs statis (dipasang di Firebase Hosting)
│   ├── index.html              # Seluruh antarmuka dashboard
│   ├── firebase-config.example.js   # Contoh konfigurasi (salin jadi firebase-config.js)
│   ├── vendor/                 # Pustaka jsPDF
│   ├── dev/                    # Mode uji tanpa Firebase (?mock=1)
│   └── prosedur_*.png          # Gambar petunjuk posisi subjek
├── backend/
│   ├── app/
│   │   ├── main.py             # Endpoint FastAPI (/health, /classify)
│   │   ├── fb.py               # Koneksi Firebase dan verifikasi token admin
│   │   ├── heatmap_core.py     # Pembuatan heatmap (interpolasi RBF-TPS)
│   │   ├── features.py         # Fitur untuk model numerik
│   │   └── inference.py        # Memuat model dan memprediksi satu kaki
│   ├── models/                 # Letakkan model numerik (.joblib) dan heatmap (.pt)
│   ├── scripts/                # Skrip bantu (indeks subjek, model uji coba, run lokal)
│   ├── tests/                  # Uji alur dasar
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example            # Contoh variabel lingkungan
├── docs/                       # Diagram arsitektur, sequence, activity
├── database.rules.json         # Aturan keamanan Firebase Realtime Database
├── firebase.json               # Konfigurasi Firebase Hosting
└── README.md
```

Firmware ESP32 dan dataset tidak disertakan di repositori ini (alasan privasi dan keamanan).

## Menjalankan

### Prasyarat
- Python 3.10 atau lebih baru, Node.js (untuk Firebase CLI), proyek Firebase dengan Realtime Database dan Authentication.
- Dua berkas model hasil pelatihan di `backend/models/`: `model_numerik_final.joblib` dan `model_heatmap_final.pt`.

### 1. Konfigurasi (berkas rahasia **tidak** ikut repositori)
```bash
cp web/firebase-config.example.js web/firebase-config.js   # isi konfigurasi web Firebase dan API_URL
cp backend/.env.example backend/.env                       # isi ADMIN_EMAILS, CORS_ORIGINS, GOOGLE_APPLICATION_CREDENTIALS
```
`GOOGLE_APPLICATION_CREDENTIALS` menunjuk ke berkas kunci service account di luar folder proyek.

### 2. Server
```bash
python -m venv .venv
.venv\Scripts\activate            # Windows
pip install -r backend/requirements.txt
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Buka `http://localhost:8000/health`. Hasil yang benar menunjukkan `firebase: true` dan `model_uji_coba: false`.

### 3. Web
- **Lokal:** sajikan folder `web/` (misalnya `python -m http.server 5500`) lalu buka `http://localhost:5500`.
- **Hosting:** `firebase deploy --only hosting --project <ID-PROYEK>` (jangan sertakan `database` agar aturan tidak tertimpa).

### 4. Akses dari komputer lain (opsional)
Jalankan Cloudflare Tunnel yang mengarah ke `http://localhost:8000`, lalu isi `API_URL` di `web/firebase-config.js` dengan alamat tunnel tersebut dan tambahkan domain web ke `CORS_ORIGINS`.

## Keamanan dan privasi

- Jangan mengunggah `.env`, `firebase-config.js`, kunci service account, atau kredensial tunnel.
- Pendaftaran akun Firebase Authentication dimatikan; hanya akun admin yang berhak.
- `AUTH_DISABLED` hanya untuk uji lokal dan tidak boleh aktif di server publik.
- Data subjek (nama, usia, berat badan, dataset) adalah data pribadi dan tidak disimpan di repositori ini.

## Penulis

Rd. Tatimmussa'adah (NIM 2304443), Program Studi Teknik Komputer, UPI Kampus Cibiru.