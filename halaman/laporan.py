import io
import pandas as pd
import streamlit as st
import db
import layanan
from ui import judul, tabel


def _excel(sheets):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for nama, df in sheets.items():
            df.to_excel(w, sheet_name=nama[:31], index=False)
    return buf.getvalue()


def tampil(user):
    judul("Laporan", "Unduh KIR per unit, hasil klasifikasi, ranking prioritas, dan rencana pemeliharaan")
    kir = db.query("""SELECT r.nama_ruangan AS ruangan, u.no_kir, u.kode_unit, u.nama_barang, u.merk, u.no_seri, u.ukuran, u.bahan,
                             u.tahun_perolehan, u.kode_barang, u.no_register, u.asal_perolehan, u.keadaan_kir
                      FROM unit_barang u JOIN ruangan r ON r.id_ruangan = u.id_ruangan ORDER BY u.id_unit""")
    kl = layanan.klasifikasi_terbaru()
    periode = layanan.periode_saw_terbaru()
    saw = layanan.hasil_saw_periode(periode) if periode else pd.DataFrame()
    renc = db.query("""SELECT r.id_rencana, r.tahun_anggaran, r.pagu_anggaran, r.status_persetujuan, h.ranking, u.kode_unit,
                              u.nama_barang, ru.nama_ruangan, d.tindakan, d.biaya, d.status
                       FROM detail_rencana d JOIN rencana_pemeliharaan r ON r.id_rencana = d.id_rencana
                       JOIN hasil_saw h ON h.id_hasil = d.id_hasil JOIN hasil_klasifikasi k ON k.id_klasifikasi = h.id_klasifikasi
                       JOIN unit_barang u ON u.id_unit = k.id_unit JOIN ruangan ru ON ru.id_ruangan = u.id_ruangan
                       ORDER BY r.id_rencana DESC, h.ranking""")

    pilihan = {"KIR per unit": kir}
    if not kl.empty:
        pilihan["Hasil klasifikasi C4.5"] = kl[["kode_unit", "nama_barang", "merk", "nama_ruangan", "keadaan_kir",
                                                "kondisi_prediksi", "kondisi_verifikasi", "kondisi_akhir", "tanggal"]]
    if not saw.empty:
        pilihan["Ranking SAW"] = saw[["ranking", "kode_unit", "nama_barang", "merk", "nama_ruangan", "kondisi", "nilai_v", "est_biaya", "periode"]]
    if not renc.empty:
        pilihan["Rencana pemeliharaan"] = renc

    st.download_button("Unduh semua laporan (Excel)", _excel(pilihan), file_name="Laporan_SIPANDAI-BMD.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")
    for nama, df in pilihan.items():
        with st.expander(f"{nama} ({len(df)} baris)"):
            tabel(df, use_container_width=True, hide_index=True)
            st.download_button(f"Unduh {nama} (CSV)", df.to_csv(index=False).encode("utf-8-sig"),
                               file_name=nama.replace(" ", "_") + ".csv", mime="text/csv", key="csv_" + nama)
