import pandas as pd
import streamlit as st
import db
import layanan
from ui import judul, rp


def tampil(user):
    judul("Dashboard", "Ringkasan kondisi barang inventaris kantor Disperindag Provinsi Sulawesi Utara")
    jml_ruang = int(db.query("SELECT COUNT(*) AS n FROM ruangan").iloc[0]["n"])
    jml_unit = int(db.query("SELECT COUNT(*) AS n FROM unit_barang").iloc[0]["n"])
    jml_nilai = int(db.query("SELECT COUNT(*) AS n FROM unit_barang WHERE kepentingan IS NOT NULL").iloc[0]["n"])
    lap_baru = int(db.query("SELECT COUNT(*) AS n FROM laporan_kerusakan WHERE status <> 'Selesai'").iloc[0]["n"])
    kl = layanan.klasifikasi_terbaru()

    c = st.columns(5)
    c[0].metric("Ruangan", jml_ruang)
    c[1].metric("Unit barang (KIR)", jml_unit)
    c[2].metric("Elektronik dinilai", jml_nilai)
    c[3].metric("Kurang Baik / Rusak Berat", "-" if kl.empty else int((kl["kondisi_akhir"] != "Baik").sum()))
    c[4].metric("Laporan belum selesai", lap_baru)

    if kl.empty:
        st.info("Belum ada hasil klasifikasi. Admin perlu melatih model C4.5 lalu menjalankan prediksi di menu **Klasifikasi C4.5**.")
    else:
        st.markdown("### Kondisi menurut KIR vs hasil sistem (C4.5)")
        kiri, kanan = st.columns([1, 2])
        kir = kl["keadaan_kir"].str.title().value_counts()
        sis = kl["kondisi_akhir"].value_counts()
        banding = pd.DataFrame({"KIR asli": kir, "Hasil sistem": sis}).reindex(["Baik", "Kurang Baik", "Rusak Berat"]).fillna(0).astype(int)
        kiri.dataframe(banding, use_container_width=True)
        kiri.caption("KIR mencatat kondisi per kelompok barang, sistem menilai per unit.")
        per_ruang = kl.pivot_table(index="nama_ruangan", columns="kondisi_akhir", values="id_unit", aggfunc="count", fill_value=0)
        kanan.bar_chart(per_ruang, color=[c for k, c in [("Baik", "#16A34A"), ("Kurang Baik", "#D97706"), ("Rusak Berat", "#DC2626")]
                                          if k in per_ruang.columns])

    st.markdown("### Rencana pemeliharaan terbaru")
    r = db.query("SELECT * FROM rencana_pemeliharaan ORDER BY id_rencana DESC LIMIT 1")
    if r.empty:
        st.info("Belum ada rencana pemeliharaan.")
    else:
        r = r.iloc[0]
        c = st.columns(4)
        c[0].metric("Tahun anggaran", int(r["tahun_anggaran"]))
        c[1].metric("Pagu", rp(r["pagu_anggaran"]))
        c[2].metric("Total terpakai", rp(r["total_biaya"]))
        c[3].metric("Status", r["status_persetujuan"])
