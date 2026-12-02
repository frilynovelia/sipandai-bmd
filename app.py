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
from ui import css, logo_b64  # noqa: E402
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


def _hasil_awal():
    try:
        proses.siapkan_hasil_awal()
    except Exception as e:  # noqa
        st.warning(f"Contoh hasil awal belum dapat disiapkan: {e}")


def halaman_login():
    st.markdown("<style>[data-testid='stApp']{background:linear-gradient(-45deg,#FBF6F7,#FCE4EA,#FFF7F9,#F9D9E2);"
                "background-size:400% 400%;animation:geserWarna 16s ease infinite;}</style>", unsafe_allow_html=True)
    _, tengah, _ = st.columns([1, 1.3, 1])
    with tengah:
        st.markdown(f'''<div class="masuk-hero"><div class="gelembung g1"></div><div class="gelembung g2"></div>
            <div class="gelembung g3"></div><img src="data:image/png;base64,{logo_b64()}" alt="Logo Sulawesi Utara">
            <h1>SIPANDAI-BMD</h1><p>Sistem Pendukung Keputusan Pemeliharaan Barang Inventaris Kantor<br>
            Dinas Perindustrian dan Perdagangan Provinsi Sulawesi Utara</p></div>'''.replace("\n", ""), unsafe_allow_html=True)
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
        st.markdown(f'<p class="catatan">{CATATAN}<br>Akun contoh: <b>admin</b> / admin123 (Pengurus Barang) · '
                    '<b>kadis</b> / kadis123 (Kepala Dinas)</p>', unsafe_allow_html=True)



def main():
    user = st.session_state.get("user")
    if not user:
        halaman_login()
        return
    _hasil_awal()
    menu = MENU[user["peran"]]
    with st.sidebar:
        inisial = "".join(k[0] for k in user["nama"].split()[:2]).upper()
        st.markdown(f'<p class="sb-judul">SIPANDAI-BMD</p><p style="opacity:.8;margin:0;font-size:.85rem">'
                    f'Disperindag Provinsi Sulawesi Utara</p><div class="sb-profil"><div class="sb-avatar">{inisial}</div>'
                    f'<div><div class="sb-nama">{user["nama"]}</div><div class="sb-peran">{NAMA_PERAN[user["peran"]]}</div>'
                    f'</div></div>', unsafe_allow_html=True)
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
