"""Tiga langkah utama SIPANDAI-BMD.

Langkah 1  Cek kondisi  (C4.5)  : sistem belajar dari data riwayat pemeriksaan, lalu menebak kondisi tiap barang elektronik.
Langkah 2  Prioritas    (SAW)   : barang Kurang Baik / Rusak Berat diberi nilai lalu diurutkan.
Langkah 3  Rencana      (Greedy): barang diambil dari urutan teratas selama dana masih cukup.
"""
import datetime as dt
import json
import threading
import db
import layanan
from algoritma import (ATRIBUT_C45, NILAI_KONDISI, latih_c45, gabung_daun_sama, evaluasi, prediksi_c45,
                       bersihkan_untuk_simpan, saw, tentukan_tindakan, greedy_anggaran)

DANA_AWAL = 15_000_000
MIN_SAMPEL, MIN_GAIN = 4, 0.01
_kunci = threading.Lock()


def sekarang():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def data_riwayat():
    return db.query("SELECT * FROM riwayat_pemeriksaan ORDER BY id_riwayat")


def buat_pohon():
    """Bangun pohon C4.5 dari data riwayat 'Belajar' dan ukur ketepatannya dengan data 'Uji'."""
    df = data_riwayat()
    belajar = df[df["kegunaan"] == "Belajar"].to_dict("records")
    uji = df[df["kegunaan"] == "Uji"].to_dict("records")
    if len(belajar) < 5 or not uji:
        raise ValueError("Data riwayat pemeriksaan belum cukup (perlu data 'Belajar' dan 'Uji').")
    pohon = gabung_daun_sama(latih_c45(belajar, ATRIBUT_C45, min_sampel=MIN_SAMPEL, min_gain=MIN_GAIN))
    akurasi, cm = evaluasi(pohon, uji)
    return pohon, akurasi, cm, belajar, uji


def cek_kondisi():
    """Langkah 1. Return (jumlah barang, akurasi)."""
    pohon, akurasi, _, _, _ = buat_pohon()
    db.execute("INSERT INTO model_c45 (tanggal, akurasi, pohon) VALUES (%s,%s,%s)",
               (sekarang(), round(akurasi * 100, 2), json.dumps(bersihkan_untuk_simpan(pohon))))
    el = layanan.elektronik()
    db.executemany("UPDATE barang_elektronik SET kondisi=%s, nilai_prioritas=NULL, peringkat=NULL WHERE id_elektronik=%s",
                   [(prediksi_c45(pohon, r), int(r["id_elektronik"])) for r in el.to_dict("records")])
    return len(el), akurasi


def data_saw():
    """Nilai tiap kriteria untuk barang Kurang Baik / Rusak Berat."""
    el = layanan.elektronik()
    el = el[el["kondisi"].isin(["Kurang Baik", "Rusak Berat"])]
    return [{"id": int(r["id_elektronik"]), "C1": NILAI_KONDISI[r["kondisi"]], "C2": int(r["umur_tahun"]),
             "C3": int(r["kepentingan"]), "C4": int(r["biaya_perbaikan"])} for r in el.to_dict("records")]


def hitung_prioritas():
    """Langkah 2. Return jumlah barang yang diurutkan."""
    alt = data_saw()
    if not alt:
        return 0
    hasil = saw(alt, layanan.kriteria().to_dict("records"))
    db.execute("UPDATE barang_elektronik SET nilai_prioritas=NULL, peringkat=NULL")
    db.executemany("UPDATE barang_elektronik SET nilai_prioritas=%s, peringkat=%s WHERE id_elektronik=%s",
                   [(h["nilai_v"], h["ranking"], h["id"]) for h in hasil["hasil"]])
    return len(hasil["hasil"])


def susun_rencana(tahun, dana):
    """Langkah 3. Return (id_rencana, jumlah dikerjakan, total biaya)."""
    el = layanan.elektronik()
    el = el[el["peringkat"].notna()].sort_values("peringkat")
    if el.empty:
        raise ValueError("Belum ada urutan prioritas. Jalankan Langkah 2 dulu.")
    daftar = []
    for r in el.to_dict("records"):
        tindakan, biaya = tentukan_tindakan(r["kondisi"], int(r["biaya_perbaikan"]), int(r["harga_baru"]))
        daftar.append({"id": int(r["id_elektronik"]), "peringkat": int(r["peringkat"]), "tindakan": tindakan, "biaya": biaya})
    hasil, total = greedy_anggaran(daftar, int(dana))
    idr = db.execute("INSERT INTO rencana (tanggal, tahun_anggaran, dana, total_biaya, status) VALUES (%s,%s,%s,%s,'Menunggu')",
                     (sekarang(), int(tahun), int(dana), int(total)))
    db.executemany("INSERT INTO rencana_detail (id_rencana, id_elektronik, peringkat, tindakan, biaya, status) "
                   "VALUES (%s,%s,%s,%s,%s,%s)",
                   [(idr, x["id"], x["peringkat"], x["tindakan"], x["biaya"], x["status"]) for x in hasil])
    return idr, sum(x["status"] == "Dikerjakan" for x in hasil), total


def siapkan_hasil_awal():
    """Database baru: jalankan langkah 1-3 sekali (dana Rp 15 juta) agar semua halaman langsung berisi contoh hasil."""
    if int(db.query("SELECT COUNT(*) AS n FROM model_c45").iloc[0]["n"]) > 0:
        return False
    with _kunci:
        if int(db.query("SELECT COUNT(*) AS n FROM model_c45").iloc[0]["n"]) > 0:
            return False
        cek_kondisi()
        if hitung_prioritas():
            susun_rencana(layanan.tahun_sekarang() + 1, DANA_AWAL)
    return True
