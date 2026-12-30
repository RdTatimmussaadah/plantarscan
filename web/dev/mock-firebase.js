// MODE UJI (?mock=1): meniru Firebase di memori browser agar tampilan bisa diuji tanpa akun Firebase. Tidak dipakai saat produksi.
const NOW = Date.now(), mk = (l, r) => ({ newton: { left: l, right: r } });
const db = { subjects: { S001: { info: { name: "Budi Santoso", age: 17, sex: "L", height_cm: 168, weight_kg: 60, shoe_size: 41, n_recordings: 2 },
    recordings: {
      "-Nold1": { created: NOW - 86400000, mean: mk([2, 9, 10, 6, 2.4, 7, 13, 12], [0.5, 8, 9, 7, 3, 9, 12, 11]), hasil: { left: { label: "normal", p_abnormal: 0.2 }, right: { label: "abnormal", p_abnormal: 0.7 }, kualitas_ok: true, model: "RandomForest / Set C", created: NOW - 86400000 } },
      "-Nold2": { created: NOW - 3 * 86400000, mean: mk([2.2, 9, 9, 6, 2, 7, 12, 12], [0.5, 8, 9, 7, 3, 9, 12, 11]), hasil: { left: { label: "normal", p_abnormal: 0.31 }, right: { label: "abnormal", p_abnormal: 0.64 }, kualitas_ok: false, model: "RandomForest / Set C", created: NOW - 3 * 86400000 } } } },
  S002: { info: { name: "Sari Dewi", age: 20, sex: "P", height_cm: 158, weight_kg: 52, shoe_size: 38, n_recordings: 0 } } } };
const subs = []; let user = null; const authSubs = [];
const parts = (p) => p.split("/").filter(Boolean);
const getp = (p) => parts(p).reduce((o, k) => (o == null ? undefined : o[k]), db);
const setp = (p, v) => { const a = parts(p); let o = db; a.slice(0, -1).forEach((k) => (o = o[k] ??= {})); if (v === null) delete o[a.at(-1)]; else o[a.at(-1)] = v; };
const res = (v, p) => (v && typeof v === "object" && v.__ts ? Date.now() : v);
const snap = (p, lim) => ({ val: () => { let v = getp(p); if (v && lim) v = Object.fromEntries(Object.entries(v).slice(-lim)); return v === undefined ? null : JSON.parse(JSON.stringify(v)); } });
const notify = () => subs.forEach((s) => s.cb(snap(s.p, s.lim)));
export const initializeApp = () => ({});
export const getDatabase = () => ({});
export const getAuth = () => ({ get currentUser() { return user && { ...user, getIdToken: async () => "mock-token" }; } });
export const ref = (_d, p = "") => ({ p });
export const query = (r, lim) => ({ ...r, lim });
export const limitToLast = (n) => n;
export const serverTimestamp = () => ({ __ts: 1 });
export const increment = (n) => ({ __inc: n });
export const onValue = (r, cb) => { const s = { p: r.p, lim: r.lim, cb }; subs.push(s); setTimeout(() => cb(snap(r.p, r.lim)), 0); return () => subs.splice(subs.indexOf(s), 1); };
export const get = async (r) => snap(r.p);
export const set = async (r, v) => { setp(r.p, v); notify(); };
let nk = 0; export const push = (r) => { const key = "-Nnew" + ++nk; return { p: r.p + "/" + key, key }; };
const fix = (v, old) => (v && typeof v === "object" ? (v.__inc != null ? (old || 0) + v.__inc : v.__ts ? Date.now() : Array.isArray(v) ? v : Object.fromEntries(Object.entries(v).map(([k, x]) => [k, fix(x, old?.[k])]))) : v);
export const update = async (r, obj) => { for (const [p, v] of Object.entries(obj)) setp(p, fix(v, getp(p))); notify(); };
export const signInWithEmailAndPassword = async (_a, e, p) => { if (p !== "test") throw new Error("auth/wrong"); user = { email: e }; authSubs.forEach((f) => f(user)); };
export const signOut = async () => { user = null; authSubs.forEach((f) => f(null)); };
export const onAuthStateChanged = (_a, cb) => { authSubs.push(cb); setTimeout(() => cb(user), 0); };
// sensor simulasi: kaki kiri normal, kanan flat, ~2 Hz
let N = [2, 9, 10, 6, 2.4, 7, 13, 12], F = [0.5, 8, 9, 7, 3, 9, 12, 11];
// ?mock=1&pose=tiptoe|outer|lean|zero|none  -> simulasi posisi salah untuk menguji penolakan
const POSE = new URLSearchParams(location.search).get("pose");
const mul = (v, ix, k) => v.map((x, i) => (ix.includes(i) ? x * k : x));
if (POSE === "tiptoe") { N = mul(N, [6, 7], 0.03); F = mul(F, [6, 7], 0.03); }
if (POSE === "outer") { N = mul(N, [0, 1, 4, 6], 0.02); F = mul(F, [0, 1, 4, 6], 0.02); }
if (POSE === "lean") { N = N.map((x) => x * 0.2); }
if (POSE === "zero") { N = N.map(() => 0); F = F.map(() => 0); }
setInterval(() => { const j = (v) => v.map((x) => +(x * (1 + (Math.random() - 0.5) * 0.04)).toFixed(3)); setp("sensor_data", { left_fsr_newton: j(N), right_fsr_newton: j(F), left_fsr_digital: N.map((x) => x * 1000), right_fsr_digital: F.map((x) => x * 1000), left_fsr_volt: N.map((x) => x / 10), right_fsr_volt: F.map((x) => x / 10) }); notify(); }, 500);
