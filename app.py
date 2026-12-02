"""SIPANDAI-BMD (versi sederhana)
Sistem Pendukung Keputusan Pemeliharaan Barang Inventaris Kantor - Disperindag Provinsi Sulawesi Utara
Jalankan: streamlit run app.py
"""
import base64
import hashlib
import os
import streamlit as st

st.set_page_config(page_title="SIPANDAI-BMD", page_icon="🏛️", layout="wide")

import db  # noqa: E402
import proses  # noqa: E402
from ui import css  # noqa: E402
from halaman import dashboard, master, c45, saw, rencana, laporan  # noqa: E402

css()
LOGO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "logo_sulut.png")
CATATAN = "Prototipe akademik (Proyek Akhir SPK) - bukan sistem resmi Pemprov Sulawesi Utara."
try:
    st.logo(LOGO, size="large")
except Exception:
    pass

MENU = {
    "admin": [("Beranda", dashboard.halaman), ("Daftar Barang (KIR)", master.daftar_barang),
              ("Barang Elektronik", master.barang_elektronik), ("Data Riwayat Pemeriksaan", master.data_riwayat),
              ("Langkah 1 - Cek Kondisi", c45.halaman), ("Langkah 2 - Urutan Prioritas", saw.halaman),
              ("Langkah 3 - Rencana Perbaikan", rencana.halaman), ("Unduh Laporan", laporan.halaman)],
    "kadis": [("Beranda", dashboard.halaman), ("Persetujuan Rencana", rencana.halaman),
              ("Urutan Prioritas", saw.halaman), ("Unduh Laporan", laporan.halaman)],
}
NAMA_PERAN = {"admin": "Pengurus Barang (Admin)", "kadis": "Kepala Dinas"}


def _logo_b64():
    with open(LOGO, "rb") as f:
        return base64.b64encode(f.read()).decode()


def _hasil_awal():
    try:
        proses.siapkan_hasil_awal()
    except Exception as e:  # noqa
        st.warning(f"Contoh hasil awal belum dapat disiapkan: {e}")


def halaman_login():
    _, tengah, _ = st.columns([1, 1.3, 1])
    with tengah:
        st.markdown(f'''<div style="display:flex;align-items:center;gap:16px;margin:8px 0 6px 0;">
            <img src="data:image/png;base64,{_logo_b64()}" style="width:72px;height:auto;flex-shrink:0;" alt="Logo">
            <div><p class="judul-app">SIPANDAI-BMD</p>
            <p class="sub-app" style="margin:0;">Sistem Pendukung Keputusan Pemeliharaan Barang Inventaris Kantor<br>
            Disperindag Provinsi Sulawesi Utara</p></div></div>''', unsafe_allow_html=True)
        try:
            db.mode()
        except Exception as e:  # noqa
            st.error(f"Database tidak dapat dibuka: {e}")
            st.stop()
        _hasil_awal()
        with st.form("login"):
            username = st.text_input("Nama pengguna")
            password = st.text_input("Kata sandi", type="password")
            if st.form_submit_button("Masuk", type="primary", use_container_width=True):
                u = db.query("SELECT * FROM pengguna WHERE username=%s", (username.strip(),))
                if not u.empty and u.iloc[0]["password"] == hashlib.sha256(password.encode()).hexdigest():
                    st.session_state["user"] = u.iloc[0].to_dict()
                    st.rerun()
                else:
                    st.error("Nama pengguna atau kata sandi salah.")
        st.caption(CATATAN)
        st.caption("Akun contoh: admin / admin123 (Pengurus Barang) · kadis / kadis123 (Kepala Dinas)")


def main():
    user = st.session_state.get("user")
    if not user:
        halaman_login()
        return
    _hasil_awal()
    menu = MENU[user["peran"]]
    with st.sidebar:
        st.markdown('<p class="judul-app">SIPANDAI-BMD</p>', unsafe_allow_html=True)
        st.caption("Disperindag Provinsi Sulawesi Utara")
        st.markdown(f"**{user['nama']}**  \n{NAMA_PERAN[user['peran']]}")
        pilih = st.radio("Menu", [m[0] for m in menu], label_visibility="collapsed")
        st.divider()
        if st.button("Keluar", use_container_width=True):
            st.session_state.clear()
            st.rerun()
        st.caption(CATATAN)
        st.caption(f"Database: {'MySQL (XAMPP)' if db.mode() == 'mysql' else 'SQLite'}")
        if user["peran"] == "admin" and db.mode() == "sqlite":
            with st.expander("Kembalikan data contoh"):
                st.caption("Semua perubahan dihapus dan data kembali seperti awal.")
                if st.button("Kembalikan", key="reset"):
                    db.reset_database()
                    st.rerun()
    dict(menu)[pilih](user)


main()
