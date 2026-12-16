# Audit Bias & Privasi pada Sistem Seleksi CV Otomatis
UAS PBL Etika Profesi – Prodi Informatika
Nama: [FauzanPermana] | NIM: [243016001]

## Deskripsi
Simulasi audit etika AI pada sistem seleksi CV otomatis:
1. Menguji bias gender (Selection Rate, Demographic Parity, Disparate Impact / aturan 4/5)
2. Perbaikan teknis: penghapusan fitur sensitif + penyesuaian ambang per kelompok
3. Audit privasi: deteksi PII (NIK, No HP, Email) + pseudonimisasi & generalisasi umur
4. Log transparansi seluruh proses (log_transparansi.json)

## Data
Data **sintetis** (1.000 kandidat) dibangkitkan oleh skrip dengan seed = 42.
Bias gender **sengaja disisipkan** pada label historis untuk keperluan simulasi.
Data tidak merepresentasikan individu nyata.

## Hasil
| Model | Lolos L | Lolos P | Disparate Impact | Lolos 4/5 |
|---|---|---|---|---|
| Sebelum (pakai gender) | 0.613 | 0.367 | 0.599 |
| Hapus gender | 0.444 | 0.513 | 1.156 |
| Hapus gender + ambang adil | 0.479 | 0.481 | 1.004 |

## Cara Menjalankan
pip install numpy pandas matplotlib
python audit_bias_privasi_cv.py

## Pernyataan Integritas
- Tidak ada fabrikasi/falsifikasi: hasil dapat direproduksi (seed tetap).
- Tidak ada konflik kepentingan.
- Rujukan: ACM Code of Ethics (1.4 Be fair, 1.6 Respect privacy), UU PDP No. 27/2022.