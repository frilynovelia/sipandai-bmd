"""Pengambilan data yang dipakai banyak halaman."""
import datetime as dt
import json
import db

KEPENTINGAN = {1: "Biasa", 2: "Penting", 3: "Sangat penting"}


def tahun_sekarang():
    return dt.date.today().year


def kategori_umur(umur):
    """Baru = 0-3 tahun, Sedang = 4-6 tahun, Tua = lebih dari 6 tahun."""
    return "Baru" if umur <= 3 else ("Sedang" if umur <= 6 else "Tua")


def elektronik():
    """Semua barang elektronik + ruangan + umur."""
    df = db.query("""SELECT e.*, r.nama_ruangan AS ruangan FROM barang_elektronik e
                     JOIN barang b ON b.id_barang = e.id_barang JOIN ruangan r ON r.id_ruangan = b.id_ruangan
                     ORDER BY e.id_elektronik""")
    if not df.empty:
        df["umur_tahun"] = tahun_sekarang() - df["tahun"].astype(int)
        df["umur"] = df["umur_tahun"].apply(kategori_umur)
    return df


def kriteria():
    k = db.query("SELECT * FROM kriteria ORDER BY kode")
    k["bobot"] = k["bobot"].astype(float)
    return k


def model_terakhir():
    m = db.query("SELECT * FROM model_c45 ORDER BY id_model DESC LIMIT 1")
    if m.empty:
        return None
    m = m.iloc[0].to_dict()
    m["pohon"] = json.loads(m["pohon"])
    return m


def rencana_terakhir():
    r = db.query("SELECT * FROM rencana ORDER BY id_rencana DESC LIMIT 1")
    return None if r.empty else r.iloc[0].to_dict()


def detail_rencana(id_rencana):
    return db.query("""SELECT d.peringkat, e.kode_unit, e.nama_barang, r.nama_ruangan AS ruangan, e.kondisi, d.tindakan,
                              d.biaya, d.status, e.biaya_perbaikan, e.harga_baru
                       FROM rencana_detail d JOIN barang_elektronik e ON e.id_elektronik = d.id_elektronik
                       JOIN barang b ON b.id_barang = e.id_barang JOIN ruangan r ON r.id_ruangan = b.id_ruangan
                       WHERE d.id_rencana = %s ORDER BY d.peringkat""", (int(id_rencana),))
