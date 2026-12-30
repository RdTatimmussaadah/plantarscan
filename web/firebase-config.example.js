// Salin berkas ini menjadi firebase-config.js lalu isi nilainya dari Firebase Console
// (Project settings > General > Your apps > Web app > SDK setup and configuration).
// firebase-config.js TIDAK boleh di-commit ke GitHub (sudah ada di .gitignore).
// Catatan: config web Firebase bukan kunci rahasia; yang melindungi data adalah Authentication + Security Rules.
export const FIREBASE = {
  apiKey: "ISI",
  authDomain: "ISI.firebaseapp.com",
  databaseURL: "https://ISI-default-rtdb.asia-southeast1.firebasedatabase.app",
  projectId: "ISI",
  appId: "ISI",
};
// Alamat server FastAPI. Lokal: http://localhost:8000 ; setelah deploy: alamat dari layanan hosting.
export const API_URL = "http://localhost:8000";
