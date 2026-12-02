import datetime as dt
import streamlit as st
import db
from ui import judul, rp


def _unit_ruangan(id_ruangan):
    return db.query("""SELECT id_unit, kode_unit, nama_barang, merk FROM unit_barang
                       WHERE id_ruangan=%s ORDER BY id_unit""", (int(id_ruangan),))


# ------------------------------------------------------------------ PEGAWAI
def barang_ruangan(user):
    if not user.get("id_ruangan"):
        st.warning("Akun Anda belum terhubung ke ruangan. Hubungi Pengurus Barang.")
        return
    nama_r = db.query("SELECT nama_ruangan FROM ruangan WHERE id_ruangan=%s", (int(user["id_ruangan"]),)).iloc[0]["nama_ruangan"]
    judul(f"Barang di Ruangan {nama_r}")
    df = db.query("""SELECT kode_unit, nama_barang, merk, no_seri, tahun_perolehan, keadaan_kir
                     FROM unit_barang WHERE id_ruangan=%s ORDER BY id_unit""", (int(user["id_ruangan"]),))
    st.dataframe(df, use_container_width=True, hide_index=True)


def lapor(user):
    judul("Laporkan Kerusakan Barang", "Laporan akan diteruskan ke Pengurus Barang")
    if not user.get("id_ruangan"):
        st.warning("Akun Anda belum terhubung ke ruangan.")
        return
    un = _unit_ruangan(user["id_ruangan"])
    with st.form("lapor", clear_on_submit=True):
        pilih = st.selectbox("Barang", un["id_unit"],
                             format_func=lambda i: " - ".join(str(x) for x in un.set_index("id_unit").loc[i, ["kode_unit", "nama_barang", "merk"]]))
        kel = st.text_area("Keluhan / gejala kerusakan")
        if st.form_submit_button("Kirim laporan", type="primary"):
            if not kel.strip():
                st.error("Keluhan wajib diisi.")
            else:
                db.execute("INSERT INTO laporan_kerusakan (id_unit, id_user, tanggal_lapor, keluhan, status) VALUES (%s,%s,%s,%s,'Baru')",
                           (int(pilih), int(user["id_user"]), dt.date.today().isoformat(), kel.strip()))
                st.success("Laporan terkirim.")


def status_laporan(user):
    judul("Status Laporan Saya")
    df = db.query("""SELECT l.tanggal_lapor, u.kode_unit, u.nama_barang, l.keluhan, l.status
                     FROM laporan_kerusakan l JOIN unit_barang u ON u.id_unit = l.id_unit
                     WHERE l.id_user=%s ORDER BY l.id_laporan DESC""", (int(user["id_user"]),))
    if df.empty:
        st.info("Belum ada laporan.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)


# ------------------------------------------------------------------ ADMIN
def kelola(user):
    judul("Laporan Kerusakan & Riwayat Perbaikan", "D3 dan D4: sumber atribut keluhan, perbaikan, dan frekuensi kerusakan")
    t1, t2 = st.tabs(["Laporan kerusakan", "Riwayat perbaikan"])
    with t1:
        f = st.radio("Status", ["Belum selesai", "Semua"], horizontal=True)
        sql = """SELECT l.id_laporan, l.tanggal_lapor, u.kode_unit, u.nama_barang, r.nama_ruangan, l.keluhan, l.status, s.nama AS pelapor
                 FROM laporan_kerusakan l JOIN unit_barang u ON u.id_unit=l.id_unit JOIN ruangan r ON r.id_ruangan=u.id_ruangan
                 JOIN users s ON s.id_user=l.id_user"""
        if f == "Belum selesai":
            sql += " WHERE l.status <> 'Selesai'"
        df = db.query(sql + " ORDER BY l.id_laporan DESC")
        st.dataframe(df, use_container_width=True, hide_index=True)
        if not df.empty:
            st.markdown("#### Tindak lanjuti laporan")
            pilih = st.selectbox("Laporan", df["id_laporan"],
                                 format_func=lambda i: f"#{i} - " + " | ".join(str(x) for x in df.set_index("id_laporan").loc[i, ["kode_unit", "keluhan"]]))
            with st.form("tindak"):
                c = st.columns(3)
                status = c[0].selectbox("Status baru", ["Diproses", "Selesai"])
                catat = c[1].checkbox("Catat perbaikan (extend)", value=True)
                biaya = c[2].number_input("Biaya perbaikan (Rp)", 0, 10**9, 0, step=50000)
                tindakan = st.text_input("Tindakan perbaikan", "Servis")
                if st.form_submit_button("Simpan", type="primary"):
                    db.execute("UPDATE laporan_kerusakan SET status=%s WHERE id_laporan=%s", (status, int(pilih)))
                    if catat:
                        id_unit = int(db.query("SELECT id_unit FROM laporan_kerusakan WHERE id_laporan=%s", (int(pilih),)).iloc[0]["id_unit"])
                        db.execute("INSERT INTO riwayat_perbaikan (id_unit, id_laporan, tanggal_perbaikan, tindakan, biaya) VALUES (%s,%s,%s,%s,%s)",
                                   (id_unit, int(pilih), dt.date.today().isoformat(), tindakan, int(biaya)))
                    st.success("Laporan diperbarui.")
                    st.rerun()
        st.markdown("#### Catat laporan dari ruangan lain")
        un = db.query("SELECT u.id_unit, u.kode_unit, u.nama_barang FROM unit_barang u WHERE u.kepentingan IS NOT NULL ORDER BY u.id_unit")
        with st.form("lapor_admin", clear_on_submit=True):
            pilih = st.selectbox("Barang", un["id_unit"], format_func=lambda i: " - ".join(un.set_index("id_unit").loc[i, ["kode_unit", "nama_barang"]]))
            kel = st.text_input("Keluhan")
            if st.form_submit_button("Catat laporan"):
                if kel.strip():
                    db.execute("INSERT INTO laporan_kerusakan (id_unit, id_user, tanggal_lapor, keluhan, status) VALUES (%s,%s,%s,%s,'Baru')",
                               (int(pilih), int(user["id_user"]), dt.date.today().isoformat(), kel.strip()))
                    st.success("Laporan dicatat.")
                    st.rerun()
    with t2:
        df = db.query("""SELECT p.tanggal_perbaikan, u.kode_unit, u.nama_barang, r.nama_ruangan, p.tindakan, p.biaya, p.id_laporan
                         FROM riwayat_perbaikan p JOIN unit_barang u ON u.id_unit=p.id_unit JOIN ruangan r ON r.id_ruangan=u.id_ruangan
                         ORDER BY p.tanggal_perbaikan DESC""")
        st.caption(f"{len(df)} perbaikan, total biaya {rp(df['biaya'].sum() if not df.empty else 0)}")
        st.dataframe(df, use_container_width=True, hide_index=True)
