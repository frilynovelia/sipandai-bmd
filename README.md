# SIPANDAI-BMD
**Sistem Pendukung Keputusan Pemeliharaan Barang Inventaris Kantor**
Dinas Perindustrian dan Perdagangan Provinsi Sulawesi Utara

Metode: **C4.5** (klasifikasi kondisi barang) · **SAW** (ranking prioritas penanganan) · **Greedy** (pemilihan unit sesuai pagu anggaran)
Teknologi: Python + Streamlit. Database: **MySQL (XAMPP / phpMyAdmin)** saat dijalankan di laptop, atau **SQLite bawaan** saat di-hosting di Streamlit Community Cloud (dipilih otomatis).

---

## 0. Hosting gratis di Streamlit Community Cloud (link publik)
1. Buat repository **publik** di GitHub, misalnya `sipandai-bmd`. Klik **uploading an existing file**, lalu seret **seluruh isi** folder ini, termasuk folder `.streamlit`, `halaman`, dan `database`. Klik **Commit changes**.
2. Buka **https://share.streamlit.io**, lalu klik **Continue with GitHub** dan izinkan akses.
3. Klik **Create app**, lalu pilih **Deploy a public app from GitHub**:
   - Repository: `namaanda/sipandai-bmd`
   - Branch: `main`
   - Main file path: `app.py`
   - App URL: misalnya `sipandai-bmd` (hasilnya `https://sipandai-bmd.streamlit.app`)
   - **Advanced settings**, Python version: **3.12**
4. Klik **Deploy**. Tunggu 2-4 menit sampai aplikasi terbuka.

Di cloud aplikasi otomatis memakai **SQLite** yang terisi data awal yang sama (441 unit, 150 data riwayat pemeriksaan, dan seterusnya).
Catatan: Streamlit Cloud bisa me-restart aplikasi yang lama tidak dipakai. Bila itu terjadi, data kembali ke kondisi awal.
Admin juga bisa mereset data kapan saja lewat menu samping, di **Reset data demo**.

## 1. Yang perlu dipasang (menjalankan di laptop)
1. **XAMPP** (sudah termasuk MySQL/MariaDB dan phpMyAdmin)
2. **Python 3.10 atau lebih baru**. Saat memasang di Windows, centang *Add Python to PATH*.

## 2. Menyiapkan database
1. Buka **XAMPP Control Panel**, lalu klik **Start** pada **Apache** dan **MySQL**.
2. Buka browser ke `http://localhost/phpmyadmin`.
3. Klik tab **Import**, lalu **Choose File** dan pilih `database/sipandai_bmd.sql`. Klik **Import** atau **Go** di bagian bawah.
4. Setelah selesai, database **sipandai_bmd** muncul di panel kiri dengan 14 tabel.

> File SQL membuat ulang database dari awal (`DROP DATABASE IF EXISTS`). Kalau diimpor lagi, semua data kembali ke kondisi awal.
> Ini berguna untuk mengulang demo.

## 3. Menjalankan aplikasi
Buka **Command Prompt / Terminal** di folder ini (folder yang berisi `app.py`), lalu jalankan:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Browser akan terbuka otomatis di `http://localhost:8501`.

Kalau MySQL Anda memakai password (bawaan XAMPP tidak memakai password), ubah isi `config_db.py`.
Cara termudah tanpa XAMPP: ubah `MODE = "sqlite"` di `config_db.py`, lalu jalankan `streamlit run app.py`.

Di Windows Anda juga bisa klik dua kali **JALANKAN_SIPANDAI.bat**: file ini mengimpor database ke MySQL XAMPP, memasang paket, lalu menjalankan aplikasi.

## 4. Akun demo
| Peran | Username | Password |
|---|---|---|
| Pengurus Barang (Admin) | `admin` | `admin123` |
| Pegawai Sekretariat | `pegawai_sek` | `pegawai123` |
| Pegawai Perdagangan Luar Negeri | `pegawai_pln` | `pegawai123` |
| Kasubag Perencanaan Keuangan | `kasubag` | `kasubag123` |
| Kepala Dinas | `kadis` | `kadis123` |

## 5. Urutan demo (cocok untuk video)
Saat database pertama kali dibuat (atau setelah **Reset data demo**), sistem otomatis menjalankan seluruh alur sekali
dengan parameter bawaan, yaitu latih model C4.5, prediksi kondisi, ranking SAW, dan rencana dengan pagu Rp 15.000.000.
Karena itu semua menu langsung berisi hasil saat link dibuka. Tombol-tombol di bawah tetap bisa ditekan untuk menghitung ulang.

1. Login sebagai **admin**, lalu buka **Dashboard** (ringkasan kondisi dan rencana terbaru).
2. Buka **Data Unit Barang** (441 unit dari KIR) dan **Laporan Kerusakan** (riwayat keluhan & perbaikan).
3. Buka **Data Riwayat Pemeriksaan** (150 data hasil pemeriksaan kondisi barang 2023-2025: 120 untuk pelatihan model, 30 untuk pengujian).
4. Buka **Klasifikasi C4.5**:
   - Tab 1: pohon keputusan, aturan JIKA-MAKA, akurasi, confusion matrix, dan tabel Entropy/Gain Ratio tiap node. Tekan **Latih model C4.5** untuk melatih ulang.
   - Tab 2: kondisi 62 barang elektronik hasil prediksi. Tekan **Prediksi kondisi semua unit** untuk memprediksi ulang.
   - Tab 3: (opsional) verifikasi hasil prediksi setelah barang dicek fisik.
5. Buka **Kriteria & Bobot SAW** untuk melihat atau mengubah bobot C1-C5.
6. Buka **Prioritas SAW** untuk melihat ranking beserta tab Matriks X, Normalisasi R, dan Nilai V. Tekan **Hitung ranking SAW** untuk menghitung ulang.
7. Keluar, login sebagai **kasubag**, buka **Rencana Pemeliharaan**, isi pagu (misalnya Rp 15.000.000), lalu klik **Susun rencana** (Greedy).
   Sesuai use case, hanya Kasubag Perencanaan Keuangan yang menginput pagu anggaran.
8. Keluar, login sebagai **kadis**, buka **Rencana Pemeliharaan**, lalu klik **Setujui rencana**.
9. Buka **Laporan** untuk mengunduh Excel.
10. (Opsional) Login sebagai **pegawai_sek**, lalu **Laporkan Kerusakan** dan cek **Status Laporan**.

Catatan biaya: di Prioritas SAW kolom biaya adalah **estimasi biaya perbaikan** (kriteria C5). Di Rencana, unit Rusak Berat
yang biaya perbaikannya lebih dari 50% harga baru diusulkan **diganti**, sehingga biayanya memakai harga baru
(contoh: AC AUX TUP-AC-01, perbaikan Rp 4.500.000 menjadi ganti Rp 5.500.000).

## 6. Struktur folder
```
sipandai_bmd/
├── app.py                 # halaman utama: login + menu per peran
├── algoritma.py           # C4.5, SAW, Greedy (ditulis manual)
├── proses.py              # alur latih -> prediksi -> SAW -> rencana (+ hasil awal otomatis)
├── assets/logo_sulut.png  # logo di pojok kiri atas
├── layanan.py             # query gabungan (fitur penilaian, hasil terbaru)
├── db.py, config_db.py    # koneksi MySQL (XAMPP) / SQLite (cloud), dipilih otomatis
├── ui.py                  # tema & komponen tampilan
├── halaman/               # dashboard, master, kerusakan, c45, saw, rencana, laporan
├── database/sipandai_bmd.sql
├── .streamlit/config.toml # tema warna
├── ERD_SIPANDAI-BMD.drawio
└── requirements.txt
```

## 7. Cara sistem menghitung
- **Fitur C4.5** dihitung otomatis dari database:
  - Umur = tahun sekarang - tahun perolehan (Baru ≤ 3 tahun, Sedang 4-6 tahun, Tua > 6 tahun)
  - Pemakaian = intensitas pemakaian unit
  - Perbaikan = ada atau tidaknya riwayat perbaikan dalam 12 bulan terakhir
  - Keluhan = ada atau tidaknya laporan kerusakan dalam 12 bulan terakhir
- **Kriteria SAW:**
  - C1 kondisi (benefit, 0,30)
  - C2 umur (benefit, 0,20)
  - C3 frekuensi laporan 12 bulan (benefit, 0,15)
  - C4 kepentingan (benefit, 0,20)
  - C5 estimasi biaya perbaikan (cost, 0,15)
- **Greedy:** unit diambil dari ranking teratas selama sisa pagu cukup. Unit Rusak Berat yang biaya perbaikannya lebih dari 50% harga baru diusulkan **Ganti** (diganti dengan barang baru dan barang lama diusulkan dihapus).

## 8. Masalah umum
| Masalah | Solusi |
|---|---|
| "Tidak dapat terhubung ke database" | Pastikan MySQL di XAMPP berstatus Start dan file SQL sudah diimpor |
| `streamlit` tidak dikenali | Jalankan `python -m streamlit run app.py` |
| `Access denied for user 'root'` | Isi password MySQL di `config_db.py` |
| Port 3306 dipakai aplikasi lain | Hentikan MySQL lain, atau ubah port di XAMPP dan `config_db.py` |

---
*Data barang berasal dari KIR Disperindag Sulut 2026. Kolom yang kosong di KIR serta data pendukung algoritma (riwayat kerusakan, data riwayat pemeriksaan) adalah **data dummy** untuk keperluan tugas.*
