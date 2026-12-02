"""Langkah 1 - Cek Kondisi (C4.5)."""
import copy
import pandas as pd
import streamlit as st
import layanan
import proses
from algoritma import ATRIBUT_C45, KELAS, LABEL, latih_c45, gabung_daun_sama, aturan_c45, pohon_ke_dot, daftar_node
from ui import judul, tabel


def halaman(user):
    judul("Cek Kondisi Barang",
          "Sistem melihat 4 hal dari setiap barang elektronik: <b>umur</b>, <b>seberapa sering dipakai</b>, "
          "<b>pernah diperbaiki atau tidak</b>, dan <b>ada keluhan atau tidak</b>. Dengan belajar dari data riwayat "
          "pemeriksaan, sistem menebak kondisinya: <b>Baik</b>, <b>Kurang Baik</b>, atau <b>Rusak Berat</b>.",
          ikon_nama="search", langkah=1, label="Langkah 1 dari 3")
    if st.button("Cek kondisi semua barang", type="primary"):
        try:
            n, akurasi = proses.cek_kondisi()
            st.success(f"Selesai. {n} barang sudah dicek. Ketepatan sistem: {akurasi * 100:.2f}%. "
                       "Urutan prioritas lama dihapus, lanjutkan ke Langkah 2.")
        except ValueError as e:
            st.error(str(e))

    el = layanan.elektronik()
    if el.empty or el["kondisi"].isna().all():
        st.info("Belum ada hasil. Tekan tombol di atas.")
        return
    k = el["kondisi"].value_counts()
    c = st.columns(3)
    c[0].metric("Baik", int(k.get("Baik", 0)))
    c[1].metric("Kurang Baik", int(k.get("Kurang Baik", 0)))
    c[2].metric("Rusak Berat", int(k.get("Rusak Berat", 0)))
    saring = st.radio("Tampilkan", ["Semua", "Baik", "Kurang Baik", "Rusak Berat"], horizontal=True)
    t = el if saring == "Semua" else el[el["kondisi"] == saring]
    tabel(t[["kode_unit", "nama_barang", "ruangan", "umur", "pemakaian", "pernah_diperbaiki", "ada_keluhan", "kondisi"]],
          height=360)

    m = layanan.model_terakhir()
    if not m:
        return
    st.markdown("#### Aturan yang dipakai sistem")
    st.caption("Aturan ini dibuat otomatis oleh sistem dari data riwayat pemeriksaan.")
    for i, a in enumerate(aturan_c45(m["pohon"]), 1):
        st.markdown(f"{i}. Jika **{a['kondisi_aturan']}**, maka kondisinya **{a['hasil_kondisi']}**.")
    _detail(m)


def _detail(m):
    with st.expander("Lihat cara hitung (metode C4.5) - untuk penjelasan ke dosen"):
        pohon, akurasi, cm, belajar, uji = proses.buat_pohon()
        c = st.columns(3)
        c[0].metric("Data untuk belajar", len(belajar))
        c[1].metric("Data untuk uji", len(uji))
        c[2].metric("Ketepatan (akurasi)", f"{float(m['akurasi']):.2f}%")
        st.markdown("**Pohon keputusan**")
        try:
            st.graphviz_chart(pohon_ke_dot(m["pohon"]))
        except Exception:
            st.json(m["pohon"])
        st.markdown("**Hasil uji** (baris = kondisi sebenarnya, kolom = tebakan sistem)")
        st.dataframe(pd.DataFrame(cm).T.reindex(index=KELAS, columns=KELAS), use_container_width=True)

        st.markdown("**Perhitungan tiap cabang**")
        st.caption("Entropy = ukuran seberapa campur kondisinya (0 = semua sama). Gain = seberapa banyak sebuah "
                   "pertanyaan mengurangi kecampuran itu. Gain Ratio = Gain / Split Info. Pertanyaan dengan "
                   "Gain Ratio terbesar dipakai lebih dulu.")
        lengkap = latih_c45(belajar, ATRIBUT_C45, min_sampel=proses.MIN_SAMPEL, min_gain=proses.MIN_GAIN)
        akhir = {}

        def kumpulkan(n):
            akhir[n["jalur"]] = n
            if not n["daun"]:
                for anak in n["cabang"].values():
                    kumpulkan(anak)
        kumpulkan(gabung_daun_sama(copy.deepcopy(lengkap)))
        for node in daftar_node(lengkap):
            n_akhir = akhir.get(node["jalur"])
            if n_akhir is None:
                continue
            nama = LABEL.get(node["atribut"], node["atribut"])
            hasil = (f"dijadikan hasil akhir: {n_akhir['kelas']} (semua cabang {nama} hasilnya sama)"
                     if n_akhir["daun"] else f"dipilih: {nama}")
            jalur = node["jalur"]
            for kunci, lbl in LABEL.items():
                jalur = jalur.replace(f"{kunci}=", f"{lbl}=")
            st.markdown(f"**{jalur}** (jumlah data {node['jumlah']}, Entropy {node['entropy']:.4f}) → {hasil}")
            tb = pd.DataFrame(node["tabel"])
            tb["Atribut"] = tb["Atribut"].map(lambda a: LABEL.get(a, a))
            tabel(tb)
