import datetime as dt
import pandas as pd
import streamlit as st
import db
import layanan
from algoritma import saw, NILAI_KONDISI
from ui import judul, rp


def _kriteria():
    df = db.query("SELECT * FROM kriteria ORDER BY kode_kriteria")
    df["bobot"] = df["bobot"].astype(float)
    return df


# ------------------------------------------------------------------ KRITERIA
def kriteria(user):
    judul("Kriteria & Bobot SAW", "D8: kriteria penilaian prioritas penanganan barang")
    df = _kriteria()
    st.dataframe(df[["kode_kriteria", "nama_kriteria", "jenis", "bobot", "sumber_data"]], use_container_width=True, hide_index=True)
    st.caption("Benefit: makin besar makin prioritas (normalisasi x / max). Cost: makin kecil makin prioritas (normalisasi min / x). "
               "Total bobot harus 1.")
    with st.form("bobot"):
        baru = {}
        for _, k in df.iterrows():
            c = st.columns([3, 1, 1])
            c[0].markdown(f"**{k['kode_kriteria']}** - {k['nama_kriteria']}")
            j = c[1].selectbox("Jenis", ["benefit", "cost"], index=0 if k["jenis"] == "benefit" else 1, key=f"j{k['id_kriteria']}")
            b = c[2].number_input("Bobot", 0.0, 1.0, float(k["bobot"]), step=0.05, format="%.2f", key=f"b{k['id_kriteria']}")
            baru[int(k["id_kriteria"])] = (j, b)
        total = sum(b for _, b in baru.values())
        if st.form_submit_button("Simpan bobot", type="primary"):
            if abs(total - 1) > 0.001:
                st.error(f"Total bobot = {total:.2f}. Harus 1,00.")
            else:
                for i, (j, b) in baru.items():
                    db.execute("UPDATE kriteria SET jenis=%s, bobot=%s WHERE id_kriteria=%s", (j, round(b, 2), i))
                st.success("Bobot disimpan. Jalankan ulang perhitungan SAW agar ranking ikut berubah.")
                st.rerun()


# ------------------------------------------------------------------ PERANGKINGAN
def prioritas(user):
    judul("Perangkingan Prioritas (SAW)", "Proses 4.0: unit berkondisi Kurang Baik / Rusak Berat diranking untuk ditangani")
    kr = _kriteria()
    kl = layanan.klasifikasi_terbaru()
    if kl.empty:
        st.info("Belum ada hasil klasifikasi C4.5. Jalankan prediksi di menu Klasifikasi C4.5.")
        return
    alt = kl[kl["kondisi_akhir"].isin(["Kurang Baik", "Rusak Berat"])]
    st.caption(f"{len(alt)} unit menjadi alternatif (dari {len(kl)} unit yang dinilai). Total bobot kriteria: {kr['bobot'].sum():.2f}")
    if st.button("Hitung ranking SAW", type="primary"):
        if alt.empty:
            st.warning("Tidak ada unit Kurang Baik / Rusak Berat.")
        else:
            dp = layanan.data_penilaian().set_index("id_unit")
            data = []
            for _, a in alt.iterrows():
                f = dp.loc[int(a["id_unit"])]
                data.append({"id": int(a["id_klasifikasi"]), "kondisi": NILAI_KONDISI[a["kondisi_akhir"]], "umur": int(f["umur_tahun"]),
                             "frekuensi": int(f["jml_laporan"]), "kepentingan": int(f["kepentingan"]),
                             "biaya": int(f["est_biaya_perbaikan"] or 0)})
            hasil = saw(data, kr.to_dict("records"))
            periode = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            X = {x["id"]: x for x in hasil["X"]}
            R = {r["id"]: r for r in hasil["R"]}
            biaya = {d["id"]: d["biaya"] for d in data}
            for h in hasil["hasil"]:
                idh = db.execute("INSERT INTO hasil_saw (id_klasifikasi, periode, nilai_v, ranking, est_biaya) VALUES (%s,%s,%s,%s,%s)",
                                 (h["id"], periode, h["nilai_v"], h["ranking"], biaya[h["id"]]))
                db.executemany("INSERT INTO detail_saw (id_hasil, id_kriteria, nilai_x, nilai_r) VALUES (%s,%s,%s,%s)",
                               [(idh, int(k["id_kriteria"]), X[h["id"]][k["kode_kriteria"]], R[h["id"]][k["kode_kriteria"]])
                                for _, k in kr.iterrows()])
            st.success(f"Ranking {len(hasil['hasil'])} unit tersimpan (periode {periode}).")

    periode = layanan.periode_saw_terbaru()
    if not periode:
        st.info("Tekan **Hitung ranking SAW** untuk memulai.")
        return
    hs = layanan.hasil_saw_periode(periode)
    det = db.query("""SELECT d.id_hasil, k.kode_kriteria, d.nilai_x, d.nilai_r FROM detail_saw d
                      JOIN kriteria k ON k.id_kriteria = d.id_kriteria
                      JOIN hasil_saw h ON h.id_hasil = d.id_hasil WHERE h.periode = %s""", (periode,))
    det["nilai_x"] = det["nilai_x"].astype(float)
    det["nilai_r"] = det["nilai_r"].astype(float)
    label = hs.set_index("id_hasil")["kode_unit"]
    st.markdown(f"**Periode perhitungan:** {periode}")

    t1, t2, t3, t4 = st.tabs(["Hasil ranking", "1. Matriks keputusan (X)", "2. Normalisasi (R)", "3. Nilai preferensi (V)"])
    with t1:
        tampil = hs[["ranking", "kode_unit", "nama_barang", "merk", "nama_ruangan", "kondisi", "nilai_v", "est_biaya"]].copy()
        tampil["est_biaya"] = tampil["est_biaya"].apply(rp)
        st.dataframe(tampil, use_container_width=True, hide_index=True, height=460)
    with t2:
        X = det.pivot(index="id_hasil", columns="kode_kriteria", values="nilai_x")
        X.index = X.index.map(label)
        st.caption("C1 kondisi: Baik=1, Kurang Baik=2, Rusak Berat=3 | C2 umur (tahun) | C3 jumlah laporan kerusakan 12 bulan | "
                   "C4 kepentingan 1-5 | C5 estimasi biaya perbaikan (Rp)")
        st.dataframe(X, use_container_width=True)
        pemb = {k["kode_kriteria"]: (X[k["kode_kriteria"]].max() if k["jenis"] == "benefit" else X[k["kode_kriteria"]].min())
                for _, k in kr.iterrows() if k["kode_kriteria"] in X.columns}
        st.markdown("**Nilai pembagi** (max untuk benefit, min untuk cost)")
        st.dataframe(pd.DataFrame([pemb], index=["pembagi"]), use_container_width=True)
    with t3:
        R = det.pivot(index="id_hasil", columns="kode_kriteria", values="nilai_r")
        R.index = R.index.map(label)
        st.latex(r"r_{ij} = \frac{x_{ij}}{\max_i x_{ij}} \;(\text{benefit}) \qquad r_{ij} = \frac{\min_i x_{ij}}{x_{ij}} \;(\text{cost})")
        st.dataframe(R, use_container_width=True)
    with t4:
        st.latex(r"V_i = \sum_{j=1}^{n} w_j \, r_{ij}")
        w = kr.set_index("kode_kriteria")["bobot"]
        R = det.pivot(index="id_hasil", columns="kode_kriteria", values="nilai_r")
        kontribusi = R.mul(w, axis=1).round(4)
        kontribusi["V"] = kontribusi.sum(axis=1).round(4)
        kontribusi.index = kontribusi.index.map(label)
        st.dataframe(kontribusi.sort_values("V", ascending=False), use_container_width=True)
        st.caption("Bobot: " + ", ".join(f"{k} = {v:.2f}" for k, v in w.items()))
