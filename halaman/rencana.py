"""Langkah 3 - Rencana Perbaikan (Greedy) dan persetujuan Kepala Dinas."""
import streamlit as st
import db
import layanan
import proses
from ui import judul, rp, tabel


def halaman(user):
    admin = user["peran"] == "admin"
    if admin:
        judul("Rencana Perbaikan",
              "Masukkan dana yang tersedia. Sistem mengambil barang dari <b>urutan prioritas teratas</b> selama dana masih "
              "cukup. Barang yang biayanya melebihi sisa dana dilewati (<b>ditunda</b>) dan sistem lanjut ke barang "
              "berikutnya. Rencana lalu dikirim ke Kepala Dinas.", ikon_nama="wallet", langkah=3, label="Langkah 3 dari 3")
        _buat()
    else:
        judul("Persetujuan Rencana", "Periksa rencana perbaikan dari Pengurus Barang, lalu setujui atau tolak.",
              ikon_nama="check", label="Kepala Dinas")

    semua = db.query("SELECT * FROM rencana ORDER BY id_rencana DESC")
    if semua.empty:
        st.info("Belum ada rencana.")
        return
    pilih = st.selectbox("Pilih rencana", semua["id_rencana"].tolist(),
                         format_func=lambda i: _label(semua[semua["id_rencana"] == i].iloc[0]))
    r = semua[semua["id_rencana"] == pilih].iloc[0]
    det = layanan.detail_rencana(pilih)
    ok, tunda = det[det["status"] == "Dikerjakan"], det[det["status"] == "Ditunda"]
    c = st.columns(4)
    c[0].metric("Dana", rp(r["dana"]))
    c[1].metric("Terpakai", rp(r["total_biaya"]))
    c[2].metric("Sisa dana", rp(int(r["dana"]) - int(r["total_biaya"])))
    c[3].metric("Barang dikerjakan", f"{len(ok)} dari {len(det)}")
    st.markdown(f"Status: **{r['status']}**" + (f" · Catatan Kepala Dinas: {r['catatan_kadis']}" if r["catatan_kadis"] else ""))

    st.markdown("#### Barang yang dikerjakan")
    tabel(_rapikan(ok))
    st.markdown("#### Barang yang ditunda (dana tidak cukup)")
    tabel(_rapikan(tunda))
    st.caption("Tindakan **Ganti** = barang Rusak Berat yang biaya perbaikannya lebih dari setengah harga barang baru, "
               "jadi lebih hemat membeli baru. Biayanya memakai harga barang baru.")

    if not admin and r["status"] == "Menunggu":
        with st.form("setuju"):
            catatan = st.text_input("Catatan (boleh dikosongkan)")
            a, b = st.columns(2)
            setuju = a.form_submit_button("Setujui rencana", type="primary", use_container_width=True)
            tolak = b.form_submit_button("Tolak rencana", use_container_width=True)
            if setuju or tolak:
                db.execute("UPDATE rencana SET status=%s, catatan_kadis=%s WHERE id_rencana=%s",
                           ("Disetujui" if setuju else "Ditolak", catatan or None, int(pilih)))
                st.success("Rencana disetujui." if setuju else "Rencana ditolak.")
                st.rerun()


def _label(r):
    return f"Rencana #{int(r['id_rencana'])} - tahun {int(r['tahun_anggaran'])} - dana {rp(r['dana'])} - {r['status']}"


def _rapikan(d):
    d = d.copy()
    d["keterangan"] = ["Biaya perbaikan " + rp(b) + " lebih dari setengah harga baru " + rp(h) if t == "Ganti" else "-"
                       for t, b, h in zip(d["tindakan"], d["biaya_perbaikan"], d["harga_baru"])]
    d["biaya"] = d["biaya"].apply(rp)
    return d.drop(columns=["status", "biaya_perbaikan", "harga_baru"])


def _buat():
    with st.form("buat_rencana"):
        c = st.columns(2)
        tahun = c[0].number_input("Tahun anggaran", 2024, 2100, layanan.tahun_sekarang() + 1)
        dana = c[1].number_input("Dana yang tersedia (Rp)", 0, 10_000_000_000, proses.DANA_AWAL, step=500_000)
        if st.form_submit_button("Buat rencana", type="primary"):
            try:
                idr, n, total = proses.susun_rencana(int(tahun), int(dana))
                st.success(f"Rencana #{idr} dibuat: {n} barang dikerjakan, biaya {rp(total)} dari dana {rp(dana)}. "
                           "Menunggu persetujuan Kepala Dinas.")
            except ValueError as e:
                st.error(str(e))
