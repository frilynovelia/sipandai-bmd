"""Beranda: ringkasan dan cara kerja sistem dalam bahasa sederhana."""
import streamlit as st
import db
import layanan
from ui import judul, rp


def halaman(user):
    judul("Beranda", "Ringkasan kondisi barang inventaris kantor Disperindag Provinsi Sulawesi Utara")
    b = db.query("SELECT COUNT(*) AS baris, COALESCE(SUM(jumlah),0) AS unit FROM barang").iloc[0]
    el = layanan.elektronik()
    k = el["kondisi"].value_counts() if not el.empty else {}
    c = st.columns(5)
    c[0].metric("Barang di KIR", f"{int(b['unit'])} unit", f"{int(b['baris'])} baris, 19 ruangan", delta_color="off")
    c[1].metric("Barang elektronik", len(el))
    c[2].metric("Kondisi Baik", int(k.get("Baik", 0)))
    c[3].metric("Kurang Baik", int(k.get("Kurang Baik", 0)))
    c[4].metric("Rusak Berat", int(k.get("Rusak Berat", 0)))

    r = layanan.rencana_terakhir()
    if r:
        det = layanan.detail_rencana(r["id_rencana"])
        n_ok = int((det["status"] == "Dikerjakan").sum())
        st.info(f"**Rencana perbaikan terbaru (tahun {int(r['tahun_anggaran'])})**: {n_ok} barang dikerjakan, "
                f"biaya {rp(r['total_biaya'])} dari dana {rp(r['dana'])}. Status: **{r['status']}**.")

    if not el.empty and el["kondisi"].notna().any():
        st.markdown("#### Jumlah barang elektronik per kondisi")
        st.bar_chart(el["kondisi"].value_counts().reindex(["Baik", "Kurang Baik", "Rusak Berat"]).fillna(0),
                     color="#A4133C")

    st.markdown("#### Cara kerja sistem")
    a, b2, c3 = st.columns(3)
    a.markdown("**Langkah 1 – Cek Kondisi**  \nSistem belajar dari catatan pemeriksaan barang yang lalu, "
               "lalu menebak kondisi setiap barang elektronik: *Baik*, *Kurang Baik*, atau *Rusak Berat*.  \n"
               "_Metode: C4.5 (pohon keputusan)_")
    b2.markdown("**Langkah 2 – Urutan Prioritas**  \nBarang yang Kurang Baik atau Rusak Berat diberi nilai "
                "berdasarkan kondisi, umur, kepentingan, dan biaya. Nilai tertinggi = paling perlu ditangani.  \n"
                "_Metode: SAW (pembobotan)_")
    c3.markdown("**Langkah 3 – Rencana Perbaikan**  \nBarang diambil dari urutan teratas selama dana masih cukup. "
                "Rencana dikirim ke Kepala Dinas untuk disetujui.  \n_Metode: Greedy_")
