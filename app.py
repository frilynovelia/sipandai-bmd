"""
SIPANDAI-BMD
Sistem Pendukung Keputusan Pemeliharaan & Pengadaan Barang Milik Daerah
Dinas Perindustrian dan Perdagangan Provinsi Sulawesi Utara

Jalankan:  streamlit run app.py
"""
import base64
import hashlib
import os
import streamlit as st

st.set_page_config(page_title="SIPANDAI-BMD", page_icon="🏛️", layout="wide")

import db  # noqa: E402
import proses  # noqa: E402
from ui import css  # noqa: E402
from halaman import dashboard, master, kerusakan, c45, saw, rencana, laporan  # noqa: E402

css()

LOGO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "logo_sulut.png")
CATATAN = "Prototipe akademik (Proyek Akhir SPK) - bukan sistem resmi Pemprov Sulawesi Utara."
try:  # logo di pojok kiri atas (header / sidebar)
    st.logo(LOGO, size="large")
except Exception:
    pass

MENU = {
    "admin": [("Dashboard", dashboard.tampil), ("Data Ruangan", master.ruangan), ("Data Unit Barang", master.unit),
              ("Data Pengguna", master.pengguna), ("Laporan Kerusakan", kerusakan.kelola), ("Data Riwayat Pemeriksaan", c45.data_riwayat),
              ("Klasifikasi C4.5", c45.klasifikasi), ("Kriteria & Bobot SAW", saw.kriteria), ("Prioritas SAW", saw.prioritas),
              ("Rencana Pemeliharaan", rencana.tampil), ("Laporan", laporan.tampil)],
    "pegawai": [("Barang di Ruangan", kerusakan.barang_ruangan), ("Laporkan Kerusakan", kerusakan.lapor),
                ("Status Laporan", kerusakan.status_laporan)],
    "kasubag": [("Dashboard", dashboard.tampil), ("Rencana Pemeliharaan", rencana.tampil), ("Laporan", laporan.tampil)],
    "kadis": [("Dashboard", dashboard.tampil), ("Rencana Pemeliharaan", rencana.tampil), ("Laporan", laporan.tampil)],
}
NAMA_ROLE = {"admin": "Pengurus Barang", "pegawai": "Pegawai", "kasubag": "Kasubag Perencanaan Keuangan", "kadis": "Kepala Dinas"}


def _logo_b64():
    with open(LOGO, "rb") as f:
        return base64.b64encode(f.read()).decode()


def _hasil_awal():
    """Database baru -> isi contoh hasil C4.5, SAW, dan rencana agar semua menu langsung berisi data."""
    try:
        proses.siapkan_hasil_awal()
    except Exception as e:  # noqa
        st.warning(f"Hasil awal belum dapat disiapkan: {e}")


def halaman_login():
    _, tengah, _ = st.columns([1, 1.3, 1])
    with tengah:
        st.markdown(f'''<div style="display:flex;align-items:center;gap:16px;margin:8px 0 6px 0;">
            <img src="data:image/png;base64,{_logo_b64()}" style="width:72px;height:auto;flex-shrink:0;" alt="Logo">
            <div><p class="judul-app" style="line-height:1.35;padding-top:2px;">SIPANDAI-BMD</p>
            <p class="sub-app" style="margin:0;">Sistem Pendukung Keputusan Pemeliharaan &amp; Pengadaan Barang Milik Daerah<br>
            Disperindag Provinsi Sulawesi Utara</p></div></div>''', unsafe_allow_html=True)
        ok, err = db.cek_koneksi()
        if not ok:
            st.error("Tidak dapat terhubung ke database. Bila memakai XAMPP, pastikan **MySQL sudah Start** dan file "
                     "`database/sipandai_bmd.sql` sudah diimpor lewat phpMyAdmin, atau ubah MODE di config_db.py menjadi \"sqlite\".")
            st.code(err)
            return
        _hasil_awal()
        with st.form("login"):
            u = st.text_input("Username")
            p = st.text_input("Password", type="password")
            if st.form_submit_button("Masuk", type="primary", use_container_width=True):
                df = db.query("SELECT id_user, id_ruangan, nama, username, role FROM users WHERE username=%s AND password=%s",
                              (u, hashlib.sha256(p.encode()).hexdigest()))
                if df.empty:
                    st.error("Username atau password salah.")
                else:
                    user = df.iloc[0].to_dict()
                    user["id_ruangan"] = None if user["id_ruangan"] is None or str(user["id_ruangan"]) == "nan" else int(user["id_ruangan"])
                    st.session_state["user"] = user
                    st.rerun()
        st.caption(CATATAN)
        st.caption("Akun demo: admin / admin123 · pegawai_sek / pegawai123 · kasubag / kasubag123 · kadis / kadis123")


def main():
    user = st.session_state.get("user")
    if not user:
        halaman_login()
        return
    _hasil_awal()
    menu = MENU[user["role"]]
    with st.sidebar:
        st.markdown('<p class="judul-app">SIPANDAI-BMD</p>', unsafe_allow_html=True)
        st.caption("Disperindag Prov. Sulawesi Utara")
        st.markdown(f"**{user['nama']}**  \n{NAMA_ROLE[user['role']]}")
        pilih = st.radio("Menu", [m[0] for m in menu], label_visibility="collapsed")
        st.divider()
        if st.button("Keluar", use_container_width=True):
            st.session_state.clear()
            st.rerun()
        st.caption(CATATAN)
        st.caption("Metode: C4.5 (klasifikasi kondisi) · SAW (prioritas) · Greedy (anggaran)")
        st.caption("Database: " + ("MySQL (XAMPP)" if db.mode() == "mysql" else "SQLite (bawaan aplikasi)"))
        if user["role"] == "admin" and db.mode() == "sqlite":
            with st.expander("Reset data demo"):
                st.caption("Kembalikan semua data ke kondisi awal. Model C4.5, ranking SAW, dan rencana contoh akan dihitung ulang otomatis.")
                if st.button("Reset sekarang", key="reset_db"):
                    db.reset_database()
                    st.session_state.clear()
                    st.rerun()
    fungsi = dict(menu)[pilih]
    try:
        fungsi(user)
    except Exception as e:  # tampilkan error database dengan ramah, tetapi biarkan kontrol Streamlit lewat
        if type(e).__name__ in ("RerunException", "StopException", "RerunData"):
            raise
        st.error(f"Terjadi kesalahan: {e}")


main()
