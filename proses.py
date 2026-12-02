"""Proses utama SIPANDAI-BMD (dipakai oleh tombol di halaman dan oleh pengisian hasil awal).

Urutan alur: latih model C4.5 -> prediksi kondisi unit -> hitung ranking SAW -> susun rencana (Greedy).
"""
import datetime as dt
import json
import threading
import db
import layanan
from algoritma import (ATRIBUT_C45, NILAI_KONDISI, latih_c45, gabung_daun_sama, evaluasi, aturan_c45,
                       bersihkan_untuk_simpan, prediksi_c45, saw, tentukan_tindakan, greedy_anggaran)

PAGU_AWAL = 15_000_000
_kunci = threading.Lock()


def sekarang():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def data_riwayat():
    return db.query("SELECT * FROM riwayat_pemeriksaan ORDER BY id_data")


def latih_model(min_sampel=4, min_gain=0.01):
    """Latih C4.5 dari data riwayat bertipe 'latih', uji dengan tipe 'uji'. Return (id_model, akurasi 0-1)."""
    df = data_riwayat()
    latih = df[df["tipe_data"] == "latih"].to_dict("records")
    uji = df[df["tipe_data"] == "uji"].to_dict("records")
    if len(latih) < 5 or not uji:
        raise ValueError("Data riwayat pemeriksaan untuk pelatihan / pengujian belum cukup.")
    pohon = gabung_daun_sama(latih_c45(latih, ATRIBUT_C45, min_sampel=int(min_sampel), min_gain=float(min_gain)))
    akurasi, _ = evaluasi(pohon, uji)
    db.execute("UPDATE model_c45 SET status_aktif = 0")
    idm = db.execute("INSERT INTO model_c45 (tanggal_latih, jumlah_data_riwayat, min_sampel, min_gain, akurasi, status_aktif, "
                     "struktur_pohon) VALUES (%s,%s,%s,%s,%s,1,%s)",
                     (sekarang(), len(latih), int(min_sampel), float(min_gain), round(akurasi * 100, 2),
                      json.dumps(bersihkan_untuk_simpan(pohon))))
    db.executemany("INSERT INTO aturan_c45 (id_model, urutan, kondisi_aturan, hasil_kondisi) VALUES (%s,%s,%s,%s)",
                   [(idm, i, a["kondisi_aturan"], a["hasil_kondisi"]) for i, a in enumerate(aturan_c45(pohon), 1)])
    return idm, akurasi


def prediksi_semua():
    """Prediksi kondisi semua unit elektronik dengan model aktif. Return (jumlah unit, id_model)."""
    m = layanan.model_aktif()
    if not m:
        raise ValueError("Belum ada model C4.5.")
    waktu = sekarang()
    rows = [(int(r["id_unit"]), int(m["id_model"]), prediksi_c45(m["pohon"], r), waktu)
            for r in layanan.data_penilaian().to_dict("records")]
    db.executemany("INSERT INTO hasil_klasifikasi (id_unit, id_model, kondisi_prediksi, kondisi_verifikasi, tanggal) "
                   "VALUES (%s,%s,%s,NULL,%s)", rows)
    return len(rows), int(m["id_model"])


def hitung_saw():
    """Ranking SAW untuk unit Kurang Baik / Rusak Berat. Return (jumlah alternatif, periode)."""
    kr = db.query("SELECT * FROM kriteria ORDER BY kode_kriteria")
    kr["bobot"] = kr["bobot"].astype(float)
    kl = layanan.klasifikasi_terbaru()
    alt = kl[kl["kondisi_akhir"].isin(["Kurang Baik", "Rusak Berat"])] if not kl.empty else kl
    if alt.empty:
        return 0, None
    dp = layanan.data_penilaian().set_index("id_unit")
    data = []
    for _, a in alt.iterrows():
        f = dp.loc[int(a["id_unit"])]
        data.append({"id": int(a["id_klasifikasi"]), "kondisi": NILAI_KONDISI[a["kondisi_akhir"]], "umur": int(f["umur_tahun"]),
                     "frekuensi": int(f["jml_laporan"]), "kepentingan": int(f["kepentingan"]),
                     "biaya": int(f["est_biaya_perbaikan"] or 0)})
    hasil = saw(data, kr.to_dict("records"))
    periode = sekarang()
    X = {x["id"]: x for x in hasil["X"]}
    R = {r["id"]: r for r in hasil["R"]}
    biaya = {d["id"]: d["biaya"] for d in data}
    for h in hasil["hasil"]:
        idh = db.execute("INSERT INTO hasil_saw (id_klasifikasi, periode, nilai_v, ranking, est_biaya) VALUES (%s,%s,%s,%s,%s)",
                         (h["id"], periode, h["nilai_v"], h["ranking"], biaya[h["id"]]))
        db.executemany("INSERT INTO detail_saw (id_hasil, id_kriteria, nilai_x, nilai_r) VALUES (%s,%s,%s,%s)",
                       [(idh, int(k["id_kriteria"]), X[h["id"]][k["kode_kriteria"]], R[h["id"]][k["kode_kriteria"]])
                        for _, k in kr.iterrows()])
    return len(hasil["hasil"]), periode


def susun_rencana(tahun, pagu):
    """Greedy: ambil unit dari ranking SAW teratas selama sisa pagu cukup. Return (id_rencana, unit tertangani, total)."""
    periode = layanan.periode_saw_terbaru()
    if not periode:
        raise ValueError("Belum ada hasil ranking SAW.")
    daftar = []
    for _, h in layanan.hasil_saw_periode(periode).iterrows():
        tindakan, biaya = tentukan_tindakan(h["kondisi"], int(h["est_biaya"] or 0), int(h["harga_baru"] or 0))
        daftar.append({"id_hasil": int(h["id_hasil"]), "tindakan": tindakan, "biaya": biaya})
    hasil, total = greedy_anggaran(daftar, int(pagu))
    idr = db.execute("INSERT INTO rencana_pemeliharaan (id_user, tahun_anggaran, pagu_anggaran, total_biaya, status_persetujuan) "
                     "VALUES (NULL,%s,%s,%s,'Menunggu')", (int(tahun), int(pagu), int(total)))
    db.executemany("INSERT INTO detail_rencana (id_rencana, id_hasil, tindakan, biaya, status) VALUES (%s,%s,%s,%s,%s)",
                   [(idr, x["id_hasil"], x["tindakan"], x["biaya"], x["status"]) for x in hasil])
    return idr, sum(x["status"] == "Tertangani" for x in hasil), total


def siapkan_hasil_awal():
    """Bila database masih baru (belum ada model C4.5), jalankan seluruh alur sekali dengan parameter bawaan
    agar Dashboard, Klasifikasi, SAW, dan Rencana langsung berisi contoh hasil."""
    if int(db.query("SELECT COUNT(*) AS n FROM model_c45").iloc[0]["n"]) > 0:
        return False
    with _kunci:
        if int(db.query("SELECT COUNT(*) AS n FROM model_c45").iloc[0]["n"]) > 0:
            return False
        latih_model()
        prediksi_semua()
        n, _ = hitung_saw()
        if n:
            susun_rencana(layanan.tahun_sekarang() + 1, PAGU_AWAL)
    return True
