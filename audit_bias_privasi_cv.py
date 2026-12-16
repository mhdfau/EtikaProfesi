
"""
UAS PBL Etika Profesi - Audit Bias & Privasi pada Sistem Seleksi CV Otomatis
Data: SINTETIS (dibuat oleh skrip ini, tidak ada data orang asli).
Seed tetap (42) -> hasil dapat direproduksi (anti fabrikasi/falsifikasi).
Butuh: numpy, pandas, matplotlib
"""
import os, re, json, hashlib, datetime
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEED = 42
OUT = os.environ.get("OUT_DIR", "output")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(SEED)
LOG = {"waktu_eksekusi": datetime.datetime.now().isoformat(), "seed": SEED, "langkah": []}
def log(msg, **kw):
    print(msg); LOG["langkah"].append({"pesan": msg, **kw})

# ---------- 1. DATA SINTETIS ----------
N = 1000
gender = rng.choice(["L", "P"], N)
umur = rng.integers(21, 40, N)
ipk = np.round(np.clip(rng.normal(3.2, 0.35, N), 2.0, 4.0), 2)
pengalaman = rng.integers(0, 10, N)
skor_tes = np.round(np.clip(rng.normal(70, 12, N), 30, 100), 1)
nik = [f"3171{rng.integers(10**11, 10**12)}" for _ in range(N)]
hp = [f"08{rng.integers(10**9, 10**10)}" for _ in range(N)]
email = [f"kandidat{i}@mail.com" for i in range(N)]

# Label historis yg BIAS: rekruter lama memberi bonus ke laki-laki
merit = 0.04*skor_tes + 1.5*ipk + 0.25*pengalaman
bias_hist = np.where(gender == "L", 0.9, 0.0)
logit = merit + bias_hist - np.mean(merit) - 0.45 + rng.normal(0, 0.6, N)
diterima_hist = (logit > 0).astype(int)

df = pd.DataFrame(dict(nik=nik, no_hp=hp, email=email, gender=gender, umur=umur,
                       ipk=ipk, pengalaman=pengalaman, skor_tes=skor_tes,
                       diterima_hist=diterima_hist))
df.to_csv(f"{OUT}/data_sintetis_mentah.csv", index=False)
log("Data sintetis dibuat", jumlah=N)

# ---------- 2. MODEL (regresi logistik numpy) ----------
def siapkan(d, pakai_gender):
    X = d[["ipk", "pengalaman", "skor_tes", "umur"]].astype(float).copy()
    if pakai_gender: X["gender_L"] = (d["gender"] == "L").astype(float)
    return X
def latih(X, y, it=3000, lr=0.1):
    mu, sd = X.mean(), X.std()
    Z = ((X - mu) / sd).values; Z = np.c_[np.ones(len(Z)), Z]
    w = np.zeros(Z.shape[1])
    for _ in range(it):
        p = 1/(1+np.exp(-Z@w)); w -= lr * Z.T@(p-y)/len(y)
    return dict(w=w, mu=mu, sd=sd, kolom=list(X.columns))
def prob(m, X):
    Z = ((X[m["kolom"]] - m["mu"]) / m["sd"]).values; Z = np.c_[np.ones(len(Z)), Z]
    return 1/(1+np.exp(-Z@m["w"]))

idx = rng.permutation(N); tr, te = idx[:700], idx[700:]
train, test = df.iloc[tr].reset_index(drop=True), df.iloc[te].reset_index(drop=True)
y_tr = train["diterima_hist"].values
# "Kebenaran" berbasis merit saja (untuk mengukur akurasi yang adil)
merit_te = (0.04*test.skor_tes + 1.5*test.ipk + 0.25*test.pengalaman)
y_merit = (merit_te > np.median(merit_te)).astype(int).values

# ---------- 3. METRIK FAIRNESS ----------
def audit(pred, nama):
    sr = {g: pred[test.gender == g].mean() for g in ["L", "P"]}
    di = sr["P"]/sr["L"] if sr["L"] > 0 else np.nan
    hasil = dict(model=nama, selection_rate_L=round(sr["L"],3), selection_rate_P=round(sr["P"],3),
                 demographic_parity_diff=round(sr["L"]-sr["P"],3), disparate_impact=round(di,3),
                 lolos_aturan_4per5=bool(di >= 0.8), akurasi_vs_merit=round((pred==y_merit).mean(),3))
    log(f"Audit {nama}", **hasil); return hasil

THR = 0.5
mA = latih(siapkan(train, True), y_tr)
predA = (prob(mA, siapkan(test, True)) >= THR).astype(int)
hA = audit(predA, "A_sebelum (pakai gender)")

# ---------- 4. PERBAIKAN TEKNIS ----------
# Perbaikan: hapus fitur sensitif (gender) + kalibrasi ambang per kelompok
# agar selection rate setara (demographic parity) -> dicatat transparan.
mB = latih(siapkan(train, False), y_tr)
pB = prob(mB, siapkan(test, False))
predB0 = (pB >= THR).astype(int)
hB0 = audit(predB0, "B1_hapus_gender")
target = predB0.mean()
thr_g = {g: float(np.quantile(pB[test.gender == g], 1-target)) for g in ["L", "P"]}
predB = np.array([int(p >= thr_g[g]) for p, g in zip(pB, test.gender)])
hB = audit(predB, "B2_hapus_gender+ambang_adil")
log("Ambang per kelompok", ambang=thr_g)

# ---------- 5. AUDIT PRIVASI ----------
POLA = {"NIK": r"^\d{16}$", "No HP": r"^08\d{8,11}$", "Email": r"^[\w.]+@[\w.]+$"}
temuan = {}
for col in df.columns:
    s = df[col].astype(str)
    for jenis, pola in POLA.items():
        if s.str.match(pola).mean() > 0.9: temuan[col] = jenis
log("PII terdeteksi (risiko kebocoran)", temuan=temuan)
SALT = "ganti-salt-rahasia"
aman = df.copy()
aman["id_pseudonim"] = [hashlib.sha256((SALT+x).encode()).hexdigest()[:12] for x in df.nik]
aman = aman.drop(columns=list(temuan))
aman["umur"] = pd.cut(aman.umur, [20,25,30,35,40], labels=["21-25","26-30","31-35","36-40"])
aman.to_csv(f"{OUT}/data_anonim.csv", index=False)
sisa = [c for c in aman.columns for p in POLA.values() if aman[c].astype(str).str.match(p).mean() > 0.9]
log("Setelah anonimisasi", pii_tersisa=sisa)

# ---------- 6. OUTPUT ----------
tabel = pd.DataFrame([hA, hB0, hB]); tabel.to_csv(f"{OUT}/hasil_audit.csv", index=False)
print("\n", tabel.to_string(index=False))
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
lbl = ["Sebelum", "Hapus gender", "Hapus gender\n+ambang adil"]
x = np.arange(3)
ax[0].bar(x-0.2, tabel.selection_rate_L, 0.4, label="Laki-laki")
ax[0].bar(x+0.2, tabel.selection_rate_P, 0.4, label="Perempuan")
ax[0].set_xticks(x, lbl); ax[0].set_title("Selection rate per gender"); ax[0].legend()
ax[1].bar(x, tabel.disparate_impact, color=["#d9534f","#f0ad4e","#5cb85c"])
ax[1].axhline(0.8, ls="--", c="k", label="Batas 4/5 (0.8)")
ax[1].set_xticks(x, lbl); ax[1].set_title("Disparate Impact"); ax[1].legend()
plt.tight_layout(); plt.savefig(f"{OUT}/grafik_audit.png", dpi=150)
with open(f"{OUT}/log_transparansi.json", "w") as f: json.dump(LOG, f, indent=2, default=str)
print("\nSelesai. Semua output di folder:", OUT)
