"""Fungsi pengambilan data yang dipakai banyak halaman."""
import datetime as dt
import json
import pandas as pd
import db
from algoritma import kategori_umur


def hari_ini():
    return dt.date.today()


def batas_12_bulan():
    return (hari_ini() - dt.timedelta(days=365)).isoformat()


def tahun_sekarang():
    return hari_ini().year


def data_penilaian():
    """Barang elektronik yang dinilai beserta fitur C4.5 dan kriteria SAW."""
    b = batas_12_bulan()
    df = db.query("""
        SELECT u.id_unit, u.kode_unit, u.nama_barang, u.merk, r.nama_ruangan, u.tahun_perolehan,
               u.intensitas_pemakaian, u.kepentingan, u.est_biaya_perbaikan, u.harga_baru, u.keadaan_kir,
               (SELECT COUNT(*) FROM riwayat_perbaikan p WHERE p.id_unit = u.id_unit AND p.tanggal_perbaikan >= %s) AS jml_perbaikan,
               (SELECT COUNT(*) FROM laporan_kerusakan l WHERE l.id_unit = u.id_unit AND l.tanggal_lapor >= %s) AS jml_laporan
        FROM unit_barang u JOIN ruangan r ON r.id_ruangan = u.id_ruangan
        WHERE u.kepentingan IS NOT NULL
        ORDER BY u.id_unit""", (b, b))
    if df.empty:
        return df
    th = tahun_sekarang()
    df["umur_tahun"] = th - df["tahun_perolehan"].astype(int)
    df["umur"] = df["umur_tahun"].apply(kategori_umur)
    df["pemakaian"] = df["intensitas_pemakaian"].fillna("Rendah")
    df["perbaikan"] = df["jml_perbaikan"].astype(int).apply(lambda x: "Pernah" if x > 0 else "Tidak")
    df["keluhan"] = df["jml_laporan"].astype(int).apply(lambda x: "Ada" if x > 0 else "Tidak")
    return df


def model_aktif():
    df = db.query("SELECT * FROM model_c45 WHERE status_aktif = 1 ORDER BY id_model DESC LIMIT 1")
    if df.empty:
        return None
    m = df.iloc[0].to_dict()
    m["pohon"] = json.loads(m["struktur_pohon"])
    return m


def klasifikasi_terbaru():
    return db.query("""
        SELECT k.id_klasifikasi, k.id_unit, k.id_model, k.kondisi_prediksi, k.kondisi_verifikasi, k.tanggal,
               COALESCE(k.kondisi_verifikasi, k.kondisi_prediksi) AS kondisi_akhir,
               u.kode_unit, u.nama_barang, u.merk, u.keadaan_kir, r.nama_ruangan
        FROM hasil_klasifikasi k
        JOIN unit_barang u ON u.id_unit = k.id_unit
        JOIN ruangan r ON r.id_ruangan = u.id_ruangan
        WHERE k.id_klasifikasi IN (SELECT MAX(id_klasifikasi) FROM hasil_klasifikasi GROUP BY id_unit)
        ORDER BY u.id_unit""")


def periode_saw_terbaru():
    df = db.query("SELECT periode FROM hasil_saw ORDER BY id_hasil DESC LIMIT 1")
    return None if df.empty else df.iloc[0]["periode"]


def hasil_saw_periode(periode):
    return db.query("""
        SELECT h.id_hasil, h.periode, h.nilai_v, h.ranking, h.est_biaya,
               COALESCE(k.kondisi_verifikasi, k.kondisi_prediksi) AS kondisi,
               u.id_unit, u.kode_unit, u.nama_barang, u.merk, u.harga_baru, r.nama_ruangan
        FROM hasil_saw h
        JOIN hasil_klasifikasi k ON k.id_klasifikasi = h.id_klasifikasi
        JOIN unit_barang u ON u.id_unit = k.id_unit
        JOIN ruangan r ON r.id_ruangan = u.id_ruangan
        WHERE h.periode = %s ORDER BY h.ranking""", (periode,))


def ke_dataframe(rows):
    return pd.DataFrame(rows)
