"""Unduh laporan Excel."""
import io
import pandas as pd
import streamlit as st
import db
import layanan
from layanan import KEPENTINGAN
from ui import judul


def halaman(user):
    judul("Unduh Laporan", "Unduh semua data dan hasil dalam satu file Excel.", ikon_nama="file", label="Laporan")
    kir = db.query("""SELECT r.nama_ruangan AS ruangan, b.no_kir AS no, b.nama_barang, b.merk, b.no_seri, b.ukuran, b.bahan,
                             b.tahun, b.kode_barang, b.jumlah, b.perolehan, b.keadaan, b.keterangan
                      FROM barang b JOIN ruangan r ON r.id_ruangan = b.id_ruangan ORDER BY b.id_barang""")
    el = layanan.elektronik()
    hasil = el[["kode_unit", "nama_barang", "merk", "ruangan", "tahun", "umur", "pemakaian", "pernah_diperbaiki",
                "ada_keluhan", "kepentingan", "biaya_perbaikan", "harga_baru", "kondisi", "nilai_prioritas", "peringkat"]].copy()
    hasil["kepentingan"] = hasil["kepentingan"].map(KEPENTINGAN)
    hasil = hasil.sort_values("peringkat", na_position="last")
    r = layanan.rencana_terakhir()
    rencana = layanan.detail_rencana(r["id_rencana"]) if r else pd.DataFrame()

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        kir.to_excel(xw, sheet_name="Daftar Barang KIR", index=False)
        hasil.to_excel(xw, sheet_name="Kondisi & Prioritas", index=False)
        if not rencana.empty:
            rencana.to_excel(xw, sheet_name="Rencana Perbaikan", index=False)
    st.download_button("Unduh laporan (Excel)", data=buf.getvalue(), file_name="laporan_sipandai_bmd.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")
    st.markdown("Isi file: **Daftar Barang KIR**, **Kondisi & Prioritas** (hasil Langkah 1 dan 2), dan "
                "**Rencana Perbaikan** terbaru (hasil Langkah 3).")
