"""Data: daftar barang KIR, barang elektronik, dan data riwayat pemeriksaan."""
import pandas as pd
import streamlit as st
import db
import layanan
from layanan import KEPENTINGAN
from ui import judul, rp, tabel


def daftar_barang(user):
    judul("Daftar Barang (KIR)", "Isi Kartu Inventaris Ruangan (KIR) Disperindag Sulut 2026, sama seperti dokumen PDF.", ikon_nama="door", label="Data")
    ru = db.query("SELECT * FROM ruangan ORDER BY id_ruangan")
    pilih = st.selectbox("Ruangan", ["Semua ruangan"] + ru["nama_ruangan"].tolist())
    df = db.query("""SELECT r.nama_ruangan AS ruangan, b.no_kir AS no, b.nama_barang, b.merk, b.no_seri, b.ukuran, b.bahan,
                            b.tahun, b.kode_barang, b.jumlah, b.perolehan, b.keadaan, b.keterangan
                     FROM barang b JOIN ruangan r ON r.id_ruangan = b.id_ruangan ORDER BY b.id_barang""")
    if pilih != "Semua ruangan":
        df = df[df["ruangan"] == pilih].drop(columns=["ruangan"])
    c = st.columns(3)
    c[0].metric("Jumlah baris", len(df))
    c[1].metric("Jumlah unit", int(df["jumlah"].sum()) if not df.empty else 0)
    c[2].metric("Keadaan Rusak Berat", int((df["keadaan"] == "Rusak Berat").sum()) if not df.empty else 0)
    tabel(df, height=480)
    st.caption("Merk yang kosong, no. seri, ukuran, tahun, kode barang, dan keterangan adalah data contoh (dummy) "
               "untuk melengkapi KIR.")


def barang_elektronik(user):
    judul("Barang Elektronik", "Barang elektronik dari KIR dicatat per unit. Data di sini dipakai sistem untuk "
          "menebak kondisi (Langkah 1) dan menghitung prioritas (Langkah 2). Ubah datanya bila ada perubahan di lapangan.",
          ikon_nama="cpu", label="Data")
    el = layanan.elektronik()
    if el.empty:
        st.info("Belum ada data barang elektronik.")
        return
    tampil = el[["kode_unit", "nama_barang", "merk", "ruangan", "tahun", "umur", "pemakaian", "pernah_diperbaiki",
                 "ada_keluhan", "kepentingan", "biaya_perbaikan", "harga_baru", "kondisi"]].copy()
    tampil["kepentingan"] = tampil["kepentingan"].map(KEPENTINGAN)
    tampil["biaya_perbaikan"] = tampil["biaya_perbaikan"].apply(rp)
    tampil["harga_baru"] = tampil["harga_baru"].apply(rp)
    tampil = tampil.rename(columns={"kondisi": "kondisi (hasil Langkah 1)"})
    tabel(tampil, height=380)
    st.caption("Umur: Baru = 0-3 tahun, Sedang = 4-6 tahun, Tua = lebih dari 6 tahun. "
               "Pernah diperbaiki dan ada keluhan = dalam 1 tahun terakhir.")

    st.markdown("#### Ubah data satu barang")
    kode = st.selectbox("Pilih kode barang", el["kode_unit"].tolist())
    r = el[el["kode_unit"] == kode].iloc[0]
    with st.form("ubah_elektronik"):
        c = st.columns(3)
        pemakaian = c[0].selectbox("Pemakaian", ["Jarang", "Sering"], index=["Jarang", "Sering"].index(r["pemakaian"]))
        diperbaiki = c[1].selectbox("Pernah diperbaiki?", ["Ya", "Tidak"], index=["Ya", "Tidak"].index(r["pernah_diperbaiki"]))
        keluhan = c[2].selectbox("Ada keluhan?", ["Ya", "Tidak"], index=["Ya", "Tidak"].index(r["ada_keluhan"]))
        c = st.columns(3)
        kep = c[0].selectbox("Kepentingan", [1, 2, 3], index=int(r["kepentingan"]) - 1, format_func=KEPENTINGAN.get)
        biaya = c[1].number_input("Biaya perbaikan (Rp)", 0, 100_000_000, int(r["biaya_perbaikan"]), step=50_000)
        harga = c[2].number_input("Harga barang baru (Rp)", 0, 200_000_000, int(r["harga_baru"]), step=100_000)
        if st.form_submit_button("Simpan", type="primary"):
            db.execute("""UPDATE barang_elektronik SET pemakaian=%s, pernah_diperbaiki=%s, ada_keluhan=%s, kepentingan=%s,
                          biaya_perbaikan=%s, harga_baru=%s WHERE id_elektronik=%s""",
                       (pemakaian, diperbaiki, keluhan, int(kep), int(biaya), int(harga), int(r["id_elektronik"])))
            st.success(f"Data {kode} disimpan. Jalankan lagi Langkah 1-3 agar hasilnya ikut berubah.")


def data_riwayat(user):
    judul("Data Riwayat Pemeriksaan", "Catatan pemeriksaan barang elektronik tahun-tahun sebelumnya yang kondisinya "
          "sudah diketahui. Sistem <b>belajar</b> dari data ini untuk menebak kondisi barang (Langkah 1).", ikon_nama="book", label="Data")
    df = db.query("SELECT * FROM riwayat_pemeriksaan ORDER BY id_riwayat")
    c = st.columns(3)
    c[0].metric("Jumlah data", len(df))
    c[1].metric("Untuk belajar", int((df["kegunaan"] == "Belajar").sum()))
    c[2].metric("Untuk menguji ketepatan", int((df["kegunaan"] == "Uji").sum()))
    st.caption("Data **Belajar** dipakai untuk membuat pohon keputusan. Data **Uji** dipakai untuk mengecek "
               "seberapa tepat tebakan sistem.")
    tabel(df.rename(columns={"id_riwayat": "no"}), height=360)
    if not df.empty:
        st.markdown("**Jumlah data per kondisi**")
        st.dataframe(pd.crosstab(df["kegunaan"], df["kondisi"]), use_container_width=True)

    t1, t2 = st.tabs(["Tambah data", "Hapus data"])
    with t1:
        with st.form("tambah_riwayat", clear_on_submit=True):
            c = st.columns(6)
            umur = c[0].selectbox("Umur", ["Baru", "Sedang", "Tua"])
            pem = c[1].selectbox("Pemakaian", ["Jarang", "Sering"])
            dip = c[2].selectbox("Pernah diperbaiki", ["Ya", "Tidak"])
            kel = c[3].selectbox("Ada keluhan", ["Ya", "Tidak"])
            kon = c[4].selectbox("Kondisi", ["Baik", "Kurang Baik", "Rusak Berat"])
            keg = c[5].selectbox("Kegunaan", ["Belajar", "Uji"])
            if st.form_submit_button("Simpan", type="primary"):
                db.execute("INSERT INTO riwayat_pemeriksaan (umur, pemakaian, pernah_diperbaiki, ada_keluhan, kondisi, kegunaan) "
                           "VALUES (%s,%s,%s,%s,%s,%s)", (umur, pem, dip, kel, kon, keg))
                st.success("Data ditambahkan.")
                st.rerun()
    with t2:
        ids = st.multiselect("Pilih nomor data", df["id_riwayat"].tolist())
        if st.button("Hapus data terpilih") and ids:
            for i in ids:
                db.execute("DELETE FROM riwayat_pemeriksaan WHERE id_riwayat=%s", (int(i),))
            st.success(f"{len(ids)} data dihapus.")
            st.rerun()
