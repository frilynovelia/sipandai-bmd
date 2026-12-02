import datetime as dt
import streamlit as st
import db
import layanan
import proses
from ui import judul, rp, tabel


def tampil(user):
    judul("Rencana Pemeliharaan & Pengadaan", "Proses 5.0 dan 6.0: pilih unit sesuai pagu anggaran (Greedy), lalu ajukan ke Kepala Dinas")
    role = user["role"]
    if role == "kasubag":
        _buat_rencana()
    elif role == "admin":
        st.info("Pagu anggaran diinput oleh **Kasubag Perencanaan Keuangan** (sesuai use case). "
                "Admin menyiapkan ranking SAW; rencana di bawah dapat dilihat dan rencana yang belum disetujui dapat dihapus.")
    rc = db.query("""SELECT r.id_rencana, r.tahun_anggaran, r.pagu_anggaran, r.total_biaya, r.status_persetujuan,
                            r.tanggal_persetujuan, s.nama AS penyetuju
                     FROM rencana_pemeliharaan r LEFT JOIN users s ON s.id_user = r.id_user ORDER BY r.id_rencana DESC""")
    if rc.empty:
        st.info("Belum ada rencana pemeliharaan.")
        return
    st.markdown("### Daftar rencana")
    t = rc.copy()
    t["pagu_anggaran"] = t["pagu_anggaran"].apply(rp)
    t["total_biaya"] = t["total_biaya"].apply(rp)
    tabel(t, use_container_width=True, hide_index=True)

    pilih = st.selectbox("Lihat detail rencana", rc["id_rencana"],
                         format_func=lambda i: f"Rencana #{i} - tahun {int(rc.set_index('id_rencana').loc[i, 'tahun_anggaran'])} "
                                               f"({rc.set_index('id_rencana').loc[i, 'status_persetujuan']})")
    r = rc.set_index("id_rencana").loc[pilih]
    det = db.query("""SELECT h.ranking, u.kode_unit, u.nama_barang, u.merk, ru.nama_ruangan,
                             COALESCE(k.kondisi_verifikasi, k.kondisi_prediksi) AS kondisi, h.nilai_v, d.tindakan, d.biaya, d.status,
                             h.est_biaya AS biaya_perbaikan, u.harga_baru
                      FROM detail_rencana d JOIN hasil_saw h ON h.id_hasil = d.id_hasil
                      JOIN hasil_klasifikasi k ON k.id_klasifikasi = h.id_klasifikasi
                      JOIN unit_barang u ON u.id_unit = k.id_unit JOIN ruangan ru ON ru.id_ruangan = u.id_ruangan
                      WHERE d.id_rencana = %s ORDER BY h.ranking""", (int(pilih),))
    det["nilai_v"] = det["nilai_v"].astype(float).map(lambda v: f"{v:.4f}")
    det["keterangan"] = [
        (f"Ganti: biaya perbaikan {rp(b)} > 50% harga baru {rp(h)}, jadi dipakai harga baru" if t == "Ganti" else "Perbaiki: biaya perbaikan")
        for t, b, h in zip(det["tindakan"], det["biaya_perbaikan"], det["harga_baru"])]
    det = det.drop(columns=["biaya_perbaikan", "harga_baru"])
    ok = det[det["status"] == "Tertangani"]
    tunda = det[det["status"] == "Ditunda"]
    c = st.columns(4)
    c[0].metric("Pagu anggaran", rp(r["pagu_anggaran"]))
    c[1].metric("Terpakai", rp(r["total_biaya"]))
    c[2].metric("Unit tertangani", len(ok))
    c[3].metric("Unit ditunda", len(tunda))
    for teks, d in (("Unit yang ditangani tahun ini", ok), ("Unit ditunda ke tahun berikutnya", tunda)):
        st.markdown(f"#### {teks}")
        if d.empty:
            st.caption("-")
        else:
            d = d.copy()
            d["biaya"] = d["biaya"].apply(rp)
            tabel(d, use_container_width=True, hide_index=True)
    ganti = det[(det["tindakan"] == "Ganti")]
    if not ganti.empty:
        st.markdown("#### Usulan pengadaan pengganti & penghapusan barang")
        st.caption("Unit Rusak Berat yang biaya perbaikannya lebih dari 50% harga baru diusulkan diganti, "
                   "dan barang lamanya diusulkan untuk dihapus dari daftar barang.")
        g = ganti[["kode_unit", "nama_barang", "merk", "nama_ruangan", "biaya", "status"]].copy()
        g["biaya"] = g["biaya"].apply(rp)
        tabel(g, use_container_width=True, hide_index=True)

    if role == "kadis" and r["status_persetujuan"] == "Menunggu":
        st.markdown("### Persetujuan Kepala Dinas")
        c = st.columns(2)
        if c[0].button("Setujui rencana", type="primary"):
            _putuskan(pilih, "Disetujui", user)
        if c[1].button("Tolak rencana"):
            _putuskan(pilih, "Ditolak", user)
    if role == "admin" and r["status_persetujuan"] != "Disetujui":
        if st.button("Hapus rencana ini"):
            db.execute("DELETE FROM rencana_pemeliharaan WHERE id_rencana=%s", (int(pilih),))
            st.success("Rencana dihapus.")
            st.rerun()


def _putuskan(id_rencana, status, user):
    db.execute("UPDATE rencana_pemeliharaan SET status_persetujuan=%s, id_user=%s, tanggal_persetujuan=%s WHERE id_rencana=%s",
               (status, int(user["id_user"]), dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), int(id_rencana)))
    st.success(f"Rencana {status.lower()}.")
    st.rerun()


def _buat_rencana():
    periode = layanan.periode_saw_terbaru()
    with st.expander("Buat rencana baru (input pagu anggaran)", expanded=True):
        if not periode:
            st.info("Belum ada hasil ranking SAW. Admin (Pengurus Barang) perlu menjalankan perhitungan SAW terlebih dahulu.")
            return
        hs = layanan.hasil_saw_periode(periode)
        st.caption(f"Memakai ranking SAW periode {periode} ({len(hs)} unit). Unit diambil dari ranking teratas selama sisa anggaran "
                   "mencukupi; unit yang biayanya melebihi sisa anggaran dilewati (Greedy).")
        with st.form("rencana_baru"):
            c = st.columns(2)
            tahun = c[0].number_input("Tahun anggaran", 2020, 2100, layanan.tahun_sekarang() + 1)
            pagu = c[1].number_input("Pagu anggaran pemeliharaan (Rp)", 0, 10**11, 15_000_000, step=500_000)
            if st.form_submit_button("Susun rencana", type="primary"):
                idr, n_ok, total = proses.susun_rencana(int(tahun), int(pagu))
                st.success(f"Rencana #{idr} disusun: {n_ok} unit tertangani, total {rp(total)} dari pagu {rp(pagu)}. "
                           "Menunggu persetujuan Kepala Dinas.")
