import copy
import pandas as pd
import streamlit as st
import db
import layanan
import proses
from algoritma import ATRIBUT_C45, KELAS, latih_c45, gabung_daun_sama, evaluasi, pohon_ke_dot, daftar_node
from ui import judul, tabel

OPSI = {"umur": ["Baru", "Sedang", "Tua"], "pemakaian": ["Rendah", "Tinggi"], "perbaikan": ["Tidak", "Pernah"],
        "keluhan": ["Tidak", "Ada"], "kondisi": KELAS}


# ------------------------------------------------------------------ DATA RIWAYAT PEMERIKSAAN
def data_riwayat(user):
    judul("Data Riwayat Pemeriksaan", "D5: hasil pemeriksaan kondisi barang 2023-2025 yang kondisinya sudah diketahui, "
          "dipakai C4.5 untuk membentuk pohon keputusan (pelatihan) dan mengukur akurasi (pengujian)")
    df = proses.data_riwayat()
    c = st.columns(4)
    c[0].metric("Total data riwayat", len(df))
    c[1].metric("Dipakai pelatihan model", int((df["tipe_data"] == "latih").sum()) if not df.empty else 0)
    c[2].metric("Dipakai pengujian model", int((df["tipe_data"] == "uji").sum()) if not df.empty else 0)
    c[3].metric("Kelas Rusak Berat", int((df["kondisi"] == "Rusak Berat").sum()) if not df.empty else 0)
    st.caption("Kategori umur: Baru = 0-3 tahun, Sedang = 4-6 tahun, Tua = lebih dari 6 tahun. "
               "Perbaikan dan keluhan dihitung dalam 12 bulan terakhir. Kolom tipe_data: latih = dipakai membentuk pohon, "
               "uji = dipakai mengukur akurasi.")
    f = st.radio("Tampilkan", ["Semua", "latih", "uji"], horizontal=True,
                 format_func=lambda x: {"Semua": "Semua", "latih": "Untuk pelatihan", "uji": "Untuk pengujian"}[x])
    tabel(df if f == "Semua" else df[df["tipe_data"] == f], hide_index=True, height=320)
    if not df.empty:
        st.markdown("**Distribusi kelas**")
        tabel(pd.crosstab(df["tipe_data"], df["kondisi"]))

    t1, t2 = st.tabs(["Tambah data", "Hapus data"])
    with t1:
        with st.form("tambah_riwayat", clear_on_submit=True):
            c = st.columns(6)
            v = {k: c[i].selectbox(k.capitalize(), OPSI[k]) for i, k in enumerate(ATRIBUT_C45 + ["kondisi"])}
            tipe = c[5].selectbox("Tipe", ["latih", "uji"])
            if st.form_submit_button("Simpan", type="primary"):
                db.execute("INSERT INTO riwayat_pemeriksaan (umur, pemakaian, perbaikan, keluhan, kondisi, tipe_data) VALUES (%s,%s,%s,%s,%s,%s)",
                           (v["umur"], v["pemakaian"], v["perbaikan"], v["keluhan"], v["kondisi"], tipe))
                st.success("Data ditambahkan.")
                st.rerun()
    with t2:
        if not df.empty:
            ids = st.multiselect("Pilih ID data", df["id_data"].tolist())
            if st.button("Hapus data terpilih", type="primary") and ids:
                for i in ids:
                    db.execute("DELETE FROM riwayat_pemeriksaan WHERE id_data=%s", (int(i),))
                st.success(f"{len(ids)} data dihapus.")
                st.rerun()


# ------------------------------------------------------------------ KLASIFIKASI
def klasifikasi(user):
    judul("Klasifikasi Kondisi Barang (C4.5)", "Proses 3.0: latih model dari data riwayat pemeriksaan, uji akurasi, prediksi kondisi unit, dan verifikasi")
    t1, t2, t3 = st.tabs(["1. Latih & uji model", "2. Prediksi kondisi unit", "3. Verifikasi hasil"])
    with t1:
        _tab_latih()
    with t2:
        _tab_prediksi()
    with t3:
        _tab_verifikasi()


def _tab_latih():
    df = proses.data_riwayat()
    latih = df[df["tipe_data"] == "latih"].to_dict("records")
    uji = df[df["tipe_data"] == "uji"].to_dict("records")
    c = st.columns([1, 1, 2])
    min_sampel = c[0].number_input("Minimal data per cabang", 2, 20, 4)
    min_gain = c[1].number_input("Minimal gain", 0.0, 0.5, 0.01, step=0.01, format="%.2f")
    c[2].caption("Kriteria pemilihan atribut: **Gain Ratio** = Gain / Split Info. Cabang berhenti bila data homogen, "
                 "data terlalu sedikit, atau gain di bawah batas.")
    if st.button("Latih model C4.5", type="primary"):
        try:
            idm, akurasi = proses.latih_model(int(min_sampel), float(min_gain))
            st.success(f"Model #{idm} tersimpan. Akurasi data pengujian: {akurasi * 100:.2f}%")
        except ValueError as e:
            st.error(str(e))

    m = layanan.model_aktif()
    if not m:
        st.info("Belum ada model. Tekan **Latih model C4.5**.")
        return
    st.markdown("### Model aktif")
    c = st.columns(3)
    c[0].metric("Model", f"#{int(m['id_model'])}")
    c[1].metric("Data riwayat untuk pelatihan", int(m["jumlah_data_riwayat"]))
    c[2].metric("Akurasi (data pengujian)", f"{float(m['akurasi']):.2f}%")

    st.markdown("### Pohon keputusan")
    st.graphviz_chart(pohon_ke_dot(m["pohon"]), use_container_width=True)

    st.markdown("### Aturan JIKA-MAKA")
    at = db.query("SELECT urutan AS no, kondisi_aturan AS jika, hasil_kondisi AS maka FROM aturan_c45 WHERE id_model=%s ORDER BY urutan",
                  (int(m["id_model"]),))
    tabel(at, use_container_width=True, hide_index=True)

    if uji:
        akurasi, cm = evaluasi(m["pohon"], uji)
        st.markdown("### Confusion matrix (data pengujian)")
        st.caption("Baris = kondisi sebenarnya, kolom = hasil prediksi.")
        tabel(pd.DataFrame(cm).T[KELAS], use_container_width=True)

    st.markdown("### Detail perhitungan Entropy & Gain Ratio")
    ms = int(m.get("min_sampel") or 4)
    mg = float(m.get("min_gain") or 0.01)
    st.caption(f"Parameter model aktif: minimal data per cabang = {ms}, minimal gain = {mg:.2f}. "
               "Node yang semua cabangnya menghasilkan kelas yang sama dipangkas dan **dijadikan daun** pada pohon akhir.")
    if len(latih) != int(m["jumlah_data_riwayat"]):
        st.warning("Data riwayat pemeriksaan sudah berubah sejak model aktif dilatih. Tekan **Latih model C4.5** lagi "
                   "agar detail perhitungan di bawah sama dengan pohon keputusan di atas.")
    pohon_lengkap = latih_c45(latih, ATRIBUT_C45, min_sampel=ms, min_gain=mg) if latih else None
    if pohon_lengkap and not pohon_lengkap["daun"]:
        akhir = {}

        def kumpulkan(n):
            akhir[n["jalur"]] = n
            if not n["daun"]:
                for anak in n["cabang"].values():
                    kumpulkan(anak)
        kumpulkan(gabung_daun_sama(copy.deepcopy(pohon_lengkap)))
        i = 0
        for node in daftar_node(pohon_lengkap):
            n_akhir = akhir.get(node["jalur"])
            if n_akhir is None:
                continue  # bagian dari cabang yang sudah dipangkas
            if n_akhir["daun"]:
                hasil = f"dijadikan daun: {n_akhir['kelas']} (semua cabang {node['atribut'].upper()} menghasilkan kelas sama)"
            else:
                hasil = f"dipilih: {node['atribut'].upper()}"
            with st.expander(f"Node: {node['jalur']}  (n={node['jumlah']}, Entropy={node['entropy']:.4f}) -> {hasil}",
                             expanded=(i == 0)):
                tabel(pd.DataFrame(node["tabel"]), hide_index=True)
                st.caption("Entropy(S) = -sum p_i log2 p_i ; Gain = Entropy(S) - sum |Sv|/|S| Entropy(Sv) ; "
                           "Split Info = -sum |Sv|/|S| log2 |Sv|/|S| ; Gain Ratio = Gain / Split Info. "
                           "Baris per nilai atribut berisi Entropy; baris (total atribut) berisi Gain, Split Info, dan Gain Ratio.")
            i += 1


def _tab_prediksi():
    m = layanan.model_aktif()
    if not m:
        st.info("Latih model terlebih dahulu.")
        return
    dp = layanan.data_penilaian()
    st.caption(f"{len(dp)} barang elektronik dinilai. Fitur dihitung otomatis: umur dari tahun perolehan, "
               "perbaikan dari riwayat perbaikan, keluhan dari laporan kerusakan (12 bulan terakhir).")
    if st.button("Prediksi kondisi semua unit", type="primary"):
        n, idm = proses.prediksi_semua()
        st.success(f"{n} unit diprediksi dengan model #{idm}.")
    kl = layanan.klasifikasi_terbaru()
    if kl.empty:
        return
    gab = dp.merge(kl[["id_unit", "kondisi_prediksi", "kondisi_verifikasi", "kondisi_akhir"]], on="id_unit", how="left")
    c = st.columns(3)
    for i, k in enumerate(KELAS):
        c[i].metric(k, int((gab["kondisi_akhir"] == k).sum()))
    tabel(gab[["kode_unit", "nama_barang", "merk", "nama_ruangan", "umur_tahun", "umur", "pemakaian", "perbaikan", "keluhan",
                      "keadaan_kir", "kondisi_prediksi", "kondisi_verifikasi"]],
                 use_container_width=True, hide_index=True, height=420)


def _tab_verifikasi():
    kl = layanan.klasifikasi_terbaru()
    if kl.empty:
        st.info("Belum ada hasil prediksi.")
        return
    st.caption("Setelah barang dicek fisik, Admin dapat mengoreksi hasil prediksi. "
               "Hasil verifikasi dapat ditambahkan ke data riwayat pemeriksaan agar model makin akurat.")
    pilih = st.selectbox("Unit", kl["id_klasifikasi"],
                         format_func=lambda i: " | ".join(str(x) for x in kl.set_index("id_klasifikasi").loc[i, ["kode_unit", "nama_barang", "nama_ruangan", "kondisi_akhir"]]))
    with st.form("verif"):
        kondisi = st.selectbox("Kondisi hasil pengecekan", KELAS)
        tambah = st.checkbox("Tambahkan ke data riwayat pemeriksaan", value=True)
        if st.form_submit_button("Simpan verifikasi", type="primary"):
            db.execute("UPDATE hasil_klasifikasi SET kondisi_verifikasi=%s WHERE id_klasifikasi=%s", (kondisi, int(pilih)))
            if tambah:
                id_unit = int(kl.set_index("id_klasifikasi").loc[pilih, "id_unit"])
                dp = layanan.data_penilaian()
                r = dp[dp["id_unit"] == id_unit].iloc[0]
                db.execute("INSERT INTO riwayat_pemeriksaan (umur, pemakaian, perbaikan, keluhan, kondisi, tipe_data) VALUES (%s,%s,%s,%s,%s,'latih')",
                           (r["umur"], r["pemakaian"], r["perbaikan"], r["keluhan"], kondisi))
            st.success("Verifikasi disimpan.")
            st.rerun()
    ver = kl[kl["kondisi_verifikasi"].notna()]
    if not ver.empty:
        st.markdown("**Unit yang sudah diverifikasi**")
        tabel(ver[["kode_unit", "nama_barang", "nama_ruangan", "kondisi_prediksi", "kondisi_verifikasi"]], use_container_width=True, hide_index=True)
