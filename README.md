# SIPANDAI-BMD
**Sistem Pendukung Keputusan Pemeliharaan Barang Inventaris Kantor**
Dinas Perindustrian dan Perdagangan (Disperindag) Provinsi Sulawesi Utara

> Prototipe untuk tugas Proyek Akhir mata kuliah Sistem Pendukung Keputusan, bukan sistem resmi Pemprov Sulawesi Utara.

Link aplikasi: **https://sipandai-bmd.streamlit.app**

---

## 1. Sistem ini untuk apa?
Disperindag punya 441 unit barang di 19 ruangan (tercatat di KIR 2026). Kondisi barang di KIR dicatat per kelompok,
misalnya "Komputer 14 unit – Baik", padahal satu-dua di antaranya bisa saja sering rusak. Dana perbaikan juga terbatas.

SIPANDAI-BMD membantu Pengurus Barang menjawab 3 pertanyaan:
1. **Barang elektronik mana yang kondisinya kurang baik atau rusak?** → *Langkah 1 – Cek Kondisi* (metode **C4.5**)
2. **Mana yang paling perlu ditangani lebih dulu?** → *Langkah 2 – Urutan Prioritas* (metode **SAW**)
3. **Dengan dana yang ada, barang mana saja yang bisa dikerjakan?** → *Langkah 3 – Rencana Perbaikan* (metode **Greedy**)

Rencana lalu disetujui atau ditolak oleh Kepala Dinas.

## 2. Siapa yang memakai?
| Pengguna | Akun contoh | Yang bisa dilakukan |
|---|---|---|
| Pengurus Barang (Admin) | `admin` / `admin123` | Melihat daftar barang, mengubah data barang elektronik, mengelola data riwayat pemeriksaan, menjalankan Langkah 1-3, mengunduh laporan |
| Kepala Dinas | `kadis` / `kadis123` | Melihat ringkasan dan urutan prioritas, menyetujui / menolak rencana, mengunduh laporan |

## 3. Data yang dipakai
| Data | Jumlah | Asal |
|---|---|---|
| Daftar barang (KIR) | 145 baris / 441 unit, 19 ruangan | KIR Disperindag Sulut 2026 (kolom yang kosong diisi data contoh) |
| Barang elektronik | 62 unit | Diambil dari KIR, dicatat per unit + data contoh: pemakaian, pernah diperbaiki, ada keluhan, kepentingan, biaya perbaikan, harga baru |
| Data riwayat pemeriksaan | 60 data (48 untuk belajar, 12 untuk uji) | Data contoh: hasil pemeriksaan tahun-tahun sebelumnya |

## 4. Cara kerja singkat
**Langkah 1 – Cek Kondisi (C4.5).** Sistem belajar dari 48 data riwayat pemeriksaan dan membuat aturan, misalnya
*"Jika pernah diperbaiki = Ya dan umur = Tua dan ada keluhan = Ya, maka Rusak Berat"*. Aturan diuji dengan 12 data
uji (ketepatan **91,67%**), lalu dipakai untuk menebak kondisi 62 barang elektronik → **30 Baik, 22 Kurang Baik, 10 Rusak Berat**.

**Langkah 2 – Urutan Prioritas (SAW).** 32 barang Kurang Baik / Rusak Berat dinilai dengan 4 hal:

| Kode | Yang dinilai | Bobot | Aturan |
|---|---|---|---|
| C1 | Kondisi barang (Kurang Baik = 2, Rusak Berat = 3) | 35% | makin besar makin diprioritaskan |
| C2 | Umur barang (tahun) | 25% | makin besar makin diprioritaskan |
| C3 | Kepentingan (Biasa 1, Penting 2, Sangat penting 3) | 20% | makin besar makin diprioritaskan |
| C4 | Biaya perbaikan | 20% | makin kecil makin diprioritaskan |

Nilai akhir 0-1; makin tinggi makin perlu ditangani.

**Langkah 3 – Rencana Perbaikan (Greedy).** Barang diambil dari urutan teratas selama dana masih cukup. Barang Rusak Berat
yang biaya perbaikannya lebih dari setengah harga baru diusulkan **diganti**. Contoh dana Rp 15.000.000 →
**13 barang dikerjakan, Rp 14.550.000**, sisanya ditunda.

Saat pertama dibuka, sistem sudah menjalankan Langkah 1-3 sekali (dana Rp 15 juta) supaya semua halaman langsung berisi
contoh hasil. Tombol di setiap langkah bisa ditekan lagi untuk menghitung ulang.

## 5. Urutan demo (untuk video)
1. Masuk sebagai **admin** → **Beranda** (ringkasan + cara kerja).
2. **Daftar Barang (KIR)** → pilih ruangan.
3. **Barang Elektronik** → tunjukkan data 62 unit dan cara mengubah satu barang.
4. **Data Riwayat Pemeriksaan** → data untuk sistem belajar.
5. **Langkah 1 – Cek Kondisi** → tekan *Cek kondisi semua barang*, tunjukkan aturan, buka *Lihat cara hitung*.
6. **Langkah 2 – Urutan Prioritas** → tekan *Hitung urutan prioritas*, buka *Lihat cara hitung*.
7. **Langkah 3 – Rencana Perbaikan** → isi dana, tekan *Buat rencana*.
8. Keluar, masuk sebagai **kadis** → **Persetujuan Rencana** → *Setujui rencana*.
9. **Unduh Laporan** (Excel).

## 6. Menjalankan di laptop
**Cara cepat (tanpa XAMPP):**
```
pip install -r requirements.txt
streamlit run app.py
```
Buka http://localhost:8501. Database SQLite dibuat otomatis.

**Dengan XAMPP (MySQL / phpMyAdmin):**
1. Jalankan XAMPP → *Start* MySQL.
2. phpMyAdmin → tab *Import* → pilih `database/sipandai_bmd.sql` → *Go*.
   (Atau klik dua kali `JALANKAN_SIPANDAI.bat`, yang mengimpor database dan menjalankan aplikasi sekaligus.)
3. `streamlit run app.py`. Aplikasi otomatis memakai MySQL bila tersedia (atur di `config_db.py`).

## 7. Isi folder
```
app.py               halaman masuk + menu
db.py, config_db.py  koneksi database (MySQL XAMPP atau SQLite otomatis)
algoritma.py         C4.5, SAW, Greedy (ditulis sendiri, tanpa library machine learning)
proses.py            Langkah 1-3
layanan.py, ui.py    fungsi bantu dan tampilan
halaman/             dashboard (Beranda), master (data), c45, saw, rencana, laporan
database/            sipandai_bmd.sql (9 tabel + data)
assets/              logo
```
