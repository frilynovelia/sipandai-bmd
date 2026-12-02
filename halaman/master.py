import hashlib
import streamlit as st
import db
from ui import judul

JENIS_RUANGAN = ["Kesekretariatan", "Kasubag", "Staf bidang", "Pelayanan publik", "Pimpinan", "Penunjang"]


def _hash(p):
    return hashlib.sha256(p.encode()).hexdigest()


# ------------------------------------------------------------------ RUANGAN
def ruangan(user):
    judul("Data Ruangan", "Data master ruangan (D1)")
    df = db.query("""SELECT r.id_ruangan, r.kode_ruangan, r.nama_ruangan, r.jenis_ruangan, r.jumlah_pegawai,
                            r.beban_kerja, r.layanan_publik, COUNT(u.id_unit) AS jumlah_unit
                     FROM ruangan r LEFT JOIN unit_barang u ON u.id_ruangan = r.id_ruangan
                     GROUP BY r.id_ruangan, r.kode_ruangan, r.nama_ruangan, r.jenis_ruangan, r.jumlah_pegawai,
                              r.beban_kerja, r.layanan_publik
                     ORDER BY r.id_ruangan""")
    st.dataframe(df, use_container_width=True, hide_index=True)

    t1, t2, t3 = st.tabs(["Tambah", "Ubah", "Hapus"])
    with t1:
        with st.form("tambah_ruangan", clear_on_submit=True):
            c = st.columns(2)
            kode = c[0].text_input("Kode ruangan (maks 10 huruf)", key="tr_Kode ruangan (maks 10 huruf)")
            nama = c[1].text_input("Nama ruangan", key="tr_Nama ruangan")
            jenis = c[0].selectbox("Jenis ruangan", JENIS_RUANGAN, key="tr_Jenis ruangan")
            peg = c[1].number_input("Jumlah pegawai", 0, 200, 1, key="tr_Jumlah pegawai")
            beban = c[0].slider("Beban kerja (1-5)", 1, 5, 3, key="tr_Beban kerja (1-5)")
            lay = c[1].slider("Layanan publik (1-3)", 1, 3, 1, key="tr_Layanan publik (1-3)")
            if st.form_submit_button("Simpan", type="primary"):
                if not kode or not nama:
                    st.error("Kode dan nama wajib diisi.")
                else:
                    db.execute("INSERT INTO ruangan (kode_ruangan, nama_ruangan, jenis_ruangan, jumlah_pegawai, beban_kerja, layanan_publik) "
                               "VALUES (%s,%s,%s,%s,%s,%s)", (kode.upper(), nama.upper(), jenis, int(peg), int(beban), int(lay)))
                    st.success("Ruangan ditambahkan.")
                    st.rerun()
    with t2:
        if not df.empty:
            pilih = st.selectbox("Pilih ruangan", df["id_ruangan"], format_func=lambda i: df.set_index("id_ruangan").loc[i, "nama_ruangan"], key="ubah_r")
            r = df.set_index("id_ruangan").loc[pilih]
            with st.form("ubah_ruangan"):
                c = st.columns(2)
                nama = c[0].text_input("Nama ruangan", r["nama_ruangan"], key="ur_Nama ruangan")
                jenis = c[1].selectbox("Jenis ruangan", JENIS_RUANGAN,
                                       index=JENIS_RUANGAN.index(r["jenis_ruangan"]) if r["jenis_ruangan"] in JENIS_RUANGAN else 0)
                peg = c[0].number_input("Jumlah pegawai", 0, 200, int(r["jumlah_pegawai"]), key="ur_Jumlah pegawai")
                beban = c[1].slider("Beban kerja (1-5)", 1, 5, int(r["beban_kerja"]), key="ur_Beban kerja (1-5)")
                lay = c[0].slider("Layanan publik (1-3)", 1, 3, int(r["layanan_publik"]), key="ur_Layanan publik (1-3)")
                if st.form_submit_button("Simpan perubahan", type="primary"):
                    db.execute("UPDATE ruangan SET nama_ruangan=%s, jenis_ruangan=%s, jumlah_pegawai=%s, beban_kerja=%s, layanan_publik=%s "
                               "WHERE id_ruangan=%s", (nama, jenis, int(peg), int(beban), int(lay), int(pilih)))
                    st.success("Data ruangan diperbarui.")
                    st.rerun()
    with t3:
        if not df.empty:
            pilih = st.selectbox("Pilih ruangan", df["id_ruangan"], format_func=lambda i: df.set_index("id_ruangan").loc[i, "nama_ruangan"], key="hapus_r")
            n = int(df.set_index("id_ruangan").loc[pilih, "jumlah_unit"])
            if n:
                st.warning(f"Ruangan ini masih memiliki {n} unit barang, sehingga tidak dapat dihapus.")
            elif st.button("Hapus ruangan", type="primary"):
                db.execute("DELETE FROM ruangan WHERE id_ruangan=%s", (int(pilih),))
                st.success("Ruangan dihapus.")
                st.rerun()


# ------------------------------------------------------------------ UNIT BARANG
KOLOM_UNIT = ["kode_unit", "no_kir", "nama_barang", "merk", "no_seri", "ukuran", "bahan", "tahun_perolehan", "kode_barang",
              "no_register", "asal_perolehan", "keadaan_kir", "intensitas_pemakaian", "kepentingan", "harga_baru", "est_biaya_perbaikan"]


def unit(user):
    judul("Data Unit Barang", "KIR per unit (D2). Sumber: KIR Disperindag Sulut 2026 yang dilengkapi data dummy.")
    ru = db.query("SELECT id_ruangan, nama_ruangan FROM ruangan ORDER BY id_ruangan")
    c = st.columns([2, 2, 1])
    f_ruang = c[0].selectbox("Filter ruangan", ["(Semua)"] + ru["nama_ruangan"].tolist())
    cari = c[1].text_input("Cari nama / kode / merk")
    hanya = c[2].checkbox("Hanya elektronik dinilai")
    sql = "SELECT u.id_unit, r.nama_ruangan, " + ", ".join("u." + k for k in KOLOM_UNIT) + \
          " FROM unit_barang u JOIN ruangan r ON r.id_ruangan = u.id_ruangan WHERE 1=1"
    par = []
    if f_ruang != "(Semua)":
        sql += " AND r.nama_ruangan = %s"
        par.append(f_ruang)
    if cari:
        sql += " AND (u.nama_barang LIKE %s OR u.kode_unit LIKE %s OR u.merk LIKE %s)"
        par += [f"%{cari}%"] * 3
    if hanya:
        sql += " AND u.kepentingan IS NOT NULL"
    df = db.query(sql + " ORDER BY u.id_unit", tuple(par))
    st.caption(f"{len(df)} unit ditampilkan")
    st.dataframe(df.drop(columns=["id_unit"]), use_container_width=True, hide_index=True, height=380)

    t1, t2, t3 = st.tabs(["Tambah unit", "Ubah unit", "Hapus unit"])
    with t1:
        _form_unit(None, ru)
    with t2:
        if not df.empty:
            pilih = st.selectbox("Pilih unit", df["id_unit"], format_func=lambda i: df.set_index("id_unit").loc[i, "kode_unit"], key="ubah_u")
            data = db.query("SELECT * FROM unit_barang WHERE id_unit=%s", (int(pilih),)).iloc[0].to_dict()
            _form_unit(data, ru)
    with t3:
        if not df.empty:
            pilih = st.selectbox("Pilih unit", df["id_unit"], format_func=lambda i: df.set_index("id_unit").loc[i, "kode_unit"], key="hapus_u")
            st.warning("Menghapus unit juga menghapus laporan, riwayat perbaikan, dan hasil penilaiannya.")
            if st.button("Hapus unit", type="primary"):
                db.execute("DELETE FROM unit_barang WHERE id_unit=%s", (int(pilih),))
                st.success("Unit dihapus.")
                st.rerun()


def _form_unit(d, ru):
    baru = d is None
    d = d or {}
    p = "fu_baru_" if baru else f"fu_{d['id_unit']}_"
    with st.form("form_unit_" + ("baru" if baru else str(d["id_unit"])), clear_on_submit=baru):
        c = st.columns(3)
        ids = ru["id_ruangan"].tolist()
        id_r = c[0].selectbox("Ruangan", ids, index=ids.index(d["id_ruangan"]) if d.get("id_ruangan") in ids else 0,
                              format_func=lambda i: ru.set_index("id_ruangan").loc[i, "nama_ruangan"], key=p + "Ruangan")
        kode = c[1].text_input("Kode unit", d.get("kode_unit") or "", key=p + "Kode unit")
        nama = c[2].text_input("Nama/jenis barang", d.get("nama_barang") or "", key=p + "Nama/jenis barang")
        jenis = c[0].text_input("Jenis (komputer/printer/ac/meja/...)", d.get("jenis_barang") or "", key=p + "Jenis (komputer/printer/ac/meja/...)")
        merk = c[1].text_input("Merk/model", d.get("merk") or "", key=p + "Merk/model")
        seri = c[2].text_input("No. seri pabrik", d.get("no_seri") or "", key=p + "No. seri pabrik")
        ukuran = c[0].text_input("Ukuran", d.get("ukuran") or "", key=p + "Ukuran")
        bahan = c[1].text_input("Bahan", d.get("bahan") or "CAMPURAN", key=p + "Bahan")
        tahun = c[2].number_input("Tahun perolehan", 1990, 2100, int(d.get("tahun_perolehan") or 2024), key=p + "Tahun perolehan")
        kb = c[0].text_input("No. kode barang", d.get("kode_barang") or "", key=p + "No. kode barang")
        reg = c[1].text_input("No. register", d.get("no_register") or "", key=p + "No. register")
        keadaan = c[2].selectbox("Keadaan (KIR)", ["BAIK", "KURANG BAIK", "RUSAK BERAT"],
                                 index=["BAIK", "KURANG BAIK", "RUSAK BERAT"].index(d.get("keadaan_kir") or "BAIK"), key=p + "Keadaan (KIR)")
        st.markdown("**Atribut penilaian** (isi hanya untuk barang elektronik yang ikut dinilai)")
        c = st.columns(4)
        dinilai = c[0].checkbox("Ikut dinilai", value=d.get("kepentingan") is not None and str(d.get("kepentingan")) not in ("", "nan", "None"), key=p + "Ikut dinilai")
        pakai = c[1].selectbox("Intensitas pemakaian", ["Rendah", "Tinggi"], index=1 if d.get("intensitas_pemakaian") == "Tinggi" else 0, key=p + "Intensitas pemakaian")
        kep = c[2].slider("Kepentingan (1-5)", 1, 5, int(_num(d.get("kepentingan"), 3)), key=p + "Kepentingan (1-5)")
        harga = c[3].number_input("Harga baru (Rp)", 0, 10**10, int(_num(d.get("harga_baru"), 0)), step=100000, key=p + "Harga baru (Rp)")
        biaya = c[3].number_input("Estimasi biaya perbaikan (Rp)", 0, 10**10, int(_num(d.get("est_biaya_perbaikan"), 0)), step=50000, key=p + "Estimasi biaya perbaikan (Rp)")
        if st.form_submit_button("Simpan", type="primary"):
            if not kode or not nama:
                st.error("Kode unit dan nama barang wajib diisi.")
                return
            vals = (int(id_r), kode, nama, jenis.lower(), merk, seri, ukuran, bahan, int(tahun), kb, reg, "PEMBELIAN", keadaan,
                    pakai if dinilai else None, int(kep) if dinilai else None, int(harga) if dinilai else None, int(biaya) if dinilai else None)
            if baru:
                db.execute("""INSERT INTO unit_barang (id_ruangan, kode_unit, nama_barang, jenis_barang, merk, no_seri, ukuran, bahan,
                              tahun_perolehan, kode_barang, no_register, asal_perolehan, keadaan_kir, intensitas_pemakaian, kepentingan,
                              harga_baru, est_biaya_perbaikan) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""", vals)
            else:
                db.execute("""UPDATE unit_barang SET id_ruangan=%s, kode_unit=%s, nama_barang=%s, jenis_barang=%s, merk=%s, no_seri=%s,
                              ukuran=%s, bahan=%s, tahun_perolehan=%s, kode_barang=%s, no_register=%s, asal_perolehan=%s, keadaan_kir=%s,
                              intensitas_pemakaian=%s, kepentingan=%s, harga_baru=%s, est_biaya_perbaikan=%s WHERE id_unit=%s""",
                           vals + (int(d["id_unit"]),))
            st.success("Data unit disimpan.")
            st.rerun()


def _num(v, default):
    try:
        f = float(v)
        return default if f != f else f
    except (TypeError, ValueError):
        return default


# ------------------------------------------------------------------ PENGGUNA
def pengguna(user):
    judul("Data Pengguna", "Akun login sistem")
    df = db.query("""SELECT s.id_user, s.nama, s.username, s.role, r.nama_ruangan
                     FROM users s LEFT JOIN ruangan r ON r.id_ruangan = s.id_ruangan ORDER BY s.id_user""")
    st.dataframe(df, use_container_width=True, hide_index=True)
    ru = db.query("SELECT id_ruangan, nama_ruangan FROM ruangan ORDER BY id_ruangan")
    t1, t2 = st.tabs(["Tambah pengguna", "Hapus / reset password"])
    with t1:
        with st.form("tambah_user", clear_on_submit=True):
            c = st.columns(2)
            nama = c[0].text_input("Nama")
            uname = c[1].text_input("Username")
            pw = c[0].text_input("Password", type="password")
            role = c[1].selectbox("Role", ["admin", "pegawai", "kasubag", "kadis"])
            id_r = c[0].selectbox("Ruangan (untuk pegawai)", [None] + ru["id_ruangan"].tolist(),
                                  format_func=lambda i: "-" if i is None else ru.set_index("id_ruangan").loc[i, "nama_ruangan"])
            if st.form_submit_button("Simpan", type="primary"):
                if not (nama and uname and pw):
                    st.error("Nama, username, dan password wajib diisi.")
                elif not db.query("SELECT 1 FROM users WHERE username=%s", (uname,)).empty:
                    st.error("Username sudah dipakai.")
                else:
                    db.execute("INSERT INTO users (id_ruangan, nama, username, password, role) VALUES (%s,%s,%s,%s,%s)",
                               (None if id_r is None else int(id_r), nama, uname, _hash(pw), role))
                    st.success("Pengguna ditambahkan.")
                    st.rerun()
    with t2:
        pilih = st.selectbox("Pilih pengguna", df["id_user"], format_func=lambda i: df.set_index("id_user").loc[i, "username"])
        c = st.columns(2)
        pw = c[0].text_input("Password baru", type="password", key="pw_reset")
        if c[0].button("Reset password") and pw:
            db.execute("UPDATE users SET password=%s WHERE id_user=%s", (_hash(pw), int(pilih)))
            st.success("Password diperbarui.")
        if int(pilih) == int(user["id_user"]):
            c[1].caption("Akun yang sedang dipakai tidak dapat dihapus.")
        elif c[1].button("Hapus pengguna", type="primary"):
            db.execute("DELETE FROM users WHERE id_user=%s", (int(pilih),))
            st.success("Pengguna dihapus.")
            st.rerun()
