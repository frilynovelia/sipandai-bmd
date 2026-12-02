import datetime as dt
import json
import pandas as pd
import streamlit as st
import db
import layanan
from algoritma import (ATRIBUT_C45, KELAS, latih_c45, gabung_daun_sama, evaluasi, aturan_c45, pohon_ke_dot,
                       daftar_node, bersihkan_untuk_simpan, prediksi_c45, hitung_node)
from ui import judul

OPSI = {"umur": ["Baru", "Sedang", "Tua"], "pemakaian": ["Rendah", "Tinggi"], "perbaikan": ["Tidak", "Pernah"],
        "keluhan": ["Tidak", "Ada"], "kondisi": KELAS}


def _sekarang():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _data_latih():
    return db.query("SELECT * FROM data_latih ORDER BY id_data")


# ------------------------------------------------------------------ DATA LATIH
def data_latih(user):
    judul("Data Latih C4.5", "D5: contoh barang yang kondisinya sudah diketahui, untuk melatih dan menguji model")
    df = _data_latih()
    c = st.columns(4)
    c[0].metric("Total data", len(df))
    c[1].metric("Data latih", int((df["tipe_data"] == "latih").sum()) if not df.empty else 0)
    c[2].metric("Data uji", int((df["tipe_data"] == "uji").sum()) if not df.empty else 0)
    c[3].metric("Kelas Rusak Berat", int((df["kondisi"] == "Rusak Berat").sum()) if not df.empty else 0)
    st.caption("Kategori umur: Baru = 0-3 tahun, Sedang = 4-6 tahun, Tua = lebih dari 6 tahun. "
               "Perbaikan dan keluhan dihitung dalam 12 bulan terakhir.")
    f = st.radio("Tampilkan", ["Semua", "latih", "uji"], horizontal=True)
    st.dataframe(df if f == "Semua" else df[df["tipe_data"] == f], use_container_width=True, hide_index=True, height=320)
    if not df.empty:
        st.markdown("**Distribusi kelas**")
        st.dataframe(pd.crosstab(df["tipe_data"], df["kondisi"]), use_container_width=True)

    t1, t2 = st.tabs(["Tambah data", "Hapus data"])
    with t1:
        with st.form("tambah_latih", clear_on_submit=True):
            c = st.columns(6)
            v = {k: c[i].selectbox(k.capitalize(), OPSI[k]) for i, k in enumerate(ATRIBUT_C45 + ["kondisi"])}
            tipe = c[5].selectbox("Tipe", ["latih", "uji"])
            if st.form_submit_button("Simpan", type="primary"):
                db.execute("INSERT INTO data_latih (umur, pemakaian, perbaikan, keluhan, kondisi, tipe_data) VALUES (%s,%s,%s,%s,%s,%s)",
                           (v["umur"], v["pemakaian"], v["perbaikan"], v["keluhan"], v["kondisi"], tipe))
                st.success("Data ditambahkan.")
                st.rerun()
    with t2:
        if not df.empty:
            ids = st.multiselect("Pilih ID data", df["id_data"].tolist())
            if st.button("Hapus data terpilih", type="primary") and ids:
                for i in ids:
                    db.execute("DELETE FROM data_latih WHERE id_data=%s", (int(i),))
                st.success(f"{len(ids)} data dihapus.")
                st.rerun()


# ------------------------------------------------------------------ KLASIFIKASI
def klasifikasi(user):
    judul("Klasifikasi Kondisi Barang (C4.5)", "Proses 3.0: latih model, uji akurasi, prediksi kondisi unit, dan verifikasi")
    t1, t2, t3 = st.tabs(["1. Latih & uji model", "2. Prediksi kondisi unit", "3. Verifikasi hasil"])
    with t1:
        _tab_latih()
    with t2:
        _tab_prediksi()
    with t3:
        _tab_verifikasi()


def _tab_latih():
    df = _data_latih()
    latih = df[df["tipe_data"] == "latih"].to_dict("records")
    uji = df[df["tipe_data"] == "uji"].to_dict("records")
    c = st.columns([1, 1, 2])
    min_sampel = c[0].number_input("Minimal data per cabang", 2, 20, 4)
    min_gain = c[1].number_input("Minimal gain", 0.0, 0.5, 0.01, step=0.01, format="%.2f")
    c[2].caption("Kriteria pemilihan atribut: **Gain Ratio** = Gain / Split Info. Cabang berhenti bila data homogen, "
                 "data terlalu sedikit, atau gain di bawah batas.")
    if st.button("Latih model C4.5", type="primary"):
        if len(latih) < 5 or not uji:
            st.error("Data latih / uji belum cukup.")
        else:
            pohon = gabung_daun_sama(latih_c45(latih, ATRIBUT_C45, min_sampel=int(min_sampel), min_gain=float(min_gain)))
            akurasi, _ = evaluasi(pohon, uji)
            db.execute("UPDATE model_c45 SET status_aktif = 0")
            idm = db.execute("INSERT INTO model_c45 (tanggal_latih, jumlah_data_latih, akurasi, status_aktif, struktur_pohon) VALUES (%s,%s,%s,1,%s)",
                             (_sekarang(), len(latih), round(akurasi * 100, 2), json.dumps(bersihkan_untuk_simpan(pohon))))
            db.executemany("INSERT INTO aturan_c45 (id_model, urutan, kondisi_aturan, hasil_kondisi) VALUES (%s,%s,%s,%s)",
                           [(idm, i, a["kondisi_aturan"], a["hasil_kondisi"]) for i, a in enumerate(aturan_c45(pohon), 1)])
            st.session_state["param_c45"] = (int(min_sampel), float(min_gain))
            st.success(f"Model #{idm} tersimpan. Akurasi data uji: {akurasi * 100:.2f}%")

    m = layanan.model_aktif()
    if not m:
        st.info("Belum ada model. Tekan **Latih model C4.5**.")
        return
    st.markdown("### Model aktif")
    c = st.columns(3)
    c[0].metric("Model", f"#{int(m['id_model'])}")
    c[1].metric("Jumlah data latih", int(m["jumlah_data_latih"]))
    c[2].metric("Akurasi (data uji)", f"{float(m['akurasi']):.2f}%")

    st.markdown("### Pohon keputusan")
    st.graphviz_chart(pohon_ke_dot(m["pohon"]), use_container_width=True)

    st.markdown("### Aturan JIKA-MAKA")
    at = db.query("SELECT urutan AS no, kondisi_aturan AS jika, hasil_kondisi AS maka FROM aturan_c45 WHERE id_model=%s ORDER BY urutan",
                  (int(m["id_model"]),))
    st.dataframe(at, use_container_width=True, hide_index=True)

    if uji:
        akurasi, cm = evaluasi(m["pohon"], uji)
        st.markdown("### Confusion matrix (data uji)")
        st.caption("Baris = kondisi sebenarnya, kolom = hasil prediksi.")
        st.dataframe(pd.DataFrame(cm).T[KELAS], use_container_width=True)

    st.markdown("### Detail perhitungan Entropy & Gain Ratio")
    ms, mg = st.session_state.get("param_c45", (4, 0.01))
    pohon_lengkap = latih_c45(latih, ATRIBUT_C45, min_sampel=ms, min_gain=mg) if latih else None
    if pohon_lengkap and not pohon_lengkap["daun"]:
        for i, node in enumerate(daftar_node(pohon_lengkap)):
            with st.expander(f"Node: {node['jalur']}  (n={node['jumlah']}, Entropy={node['entropy']}) -> dipilih: {node['atribut'].upper()}",
                             expanded=(i == 0)):
                tb = pd.DataFrame(node["tabel"])
                st.dataframe(tb, use_container_width=True, hide_index=True)
                st.caption("Entropy(S) = -sum p_i log2 p_i ; Gain = Entropy(S) - sum |Sv|/|S| Entropy(Sv) ; "
                           "Split Info = -sum |Sv|/|S| log2 |Sv|/|S| ; Gain Ratio = Gain / Split Info")


def _tab_prediksi():
    m = layanan.model_aktif()
    if not m:
        st.info("Latih model terlebih dahulu.")
        return
    dp = layanan.data_penilaian()
    st.caption(f"{len(dp)} barang elektronik dinilai. Fitur dihitung otomatis: umur dari tahun perolehan, "
               "perbaikan dari riwayat perbaikan, keluhan dari laporan kerusakan (12 bulan terakhir).")
    if st.button("Prediksi kondisi semua unit", type="primary"):
        waktu = _sekarang()
        rows = [(int(r["id_unit"]), int(m["id_model"]), prediksi_c45(m["pohon"], r), waktu) for r in dp.to_dict("records")]
        db.executemany("INSERT INTO hasil_klasifikasi (id_unit, id_model, kondisi_prediksi, kondisi_verifikasi, tanggal) VALUES (%s,%s,%s,NULL,%s)", rows)
        st.success(f"{len(rows)} unit diprediksi dengan model #{int(m['id_model'])}.")
    kl = layanan.klasifikasi_terbaru()
    if kl.empty:
        return
    gab = dp.merge(kl[["id_unit", "kondisi_prediksi", "kondisi_verifikasi", "kondisi_akhir"]], on="id_unit", how="left")
    c = st.columns(3)
    for i, k in enumerate(KELAS):
        c[i].metric(k, int((gab["kondisi_akhir"] == k).sum()))
    st.dataframe(gab[["kode_unit", "nama_barang", "merk", "nama_ruangan", "umur_tahun", "umur", "pemakaian", "perbaikan", "keluhan",
                      "keadaan_kir", "kondisi_prediksi", "kondisi_verifikasi"]],
                 use_container_width=True, hide_index=True, height=420)


def _tab_verifikasi():
    kl = layanan.klasifikasi_terbaru()
    if kl.empty:
        st.info("Belum ada hasil prediksi.")
        return
    st.caption("Setelah barang dicek fisik, Admin dapat mengoreksi hasil prediksi. "
               "Hasil verifikasi dapat ditambahkan ke data latih agar model makin akurat.")
    pilih = st.selectbox("Unit", kl["id_klasifikasi"],
                         format_func=lambda i: " | ".join(str(x) for x in kl.set_index("id_klasifikasi").loc[i, ["kode_unit", "nama_barang", "nama_ruangan", "kondisi_akhir"]]))
    with st.form("verif"):
        kondisi = st.selectbox("Kondisi hasil pengecekan", KELAS)
        tambah = st.checkbox("Tambahkan ke data latih", value=True)
        if st.form_submit_button("Simpan verifikasi", type="primary"):
            db.execute("UPDATE hasil_klasifikasi SET kondisi_verifikasi=%s WHERE id_klasifikasi=%s", (kondisi, int(pilih)))
            if tambah:
                id_unit = int(kl.set_index("id_klasifikasi").loc[pilih, "id_unit"])
                dp = layanan.data_penilaian()
                r = dp[dp["id_unit"] == id_unit].iloc[0]
                db.execute("INSERT INTO data_latih (umur, pemakaian, perbaikan, keluhan, kondisi, tipe_data) VALUES (%s,%s,%s,%s,%s,'latih')",
                           (r["umur"], r["pemakaian"], r["perbaikan"], r["keluhan"], kondisi))
            st.success("Verifikasi disimpan.")
            st.rerun()
    ver = kl[kl["kondisi_verifikasi"].notna()]
    if not ver.empty:
        st.markdown("**Unit yang sudah diverifikasi**")
        st.dataframe(ver[["kode_unit", "nama_barang", "nama_ruangan", "kondisi_prediksi", "kondisi_verifikasi"]], use_container_width=True, hide_index=True)
