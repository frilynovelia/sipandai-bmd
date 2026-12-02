"""Langkah 2 - Urutan Prioritas (SAW)."""
import pandas as pd
import streamlit as st
import db
import layanan
import proses
from algoritma import saw
from layanan import KEPENTINGAN
from ui import judul, rp, tabel

ARAH = {"benefit": "makin besar makin diprioritaskan", "cost": "makin kecil makin diprioritaskan"}


def halaman(user):
    admin = user["peran"] == "admin"
    judul("Urutan Prioritas",
          "Barang yang <b>Kurang Baik</b> atau <b>Rusak Berat</b> diberi nilai 0 sampai 1 berdasarkan 4 hal: "
          "kondisi, umur, kepentingan, dan biaya perbaikan. <b>Nilai tertinggi = paling perlu ditangani lebih dulu.</b>",
          ikon_nama="list", langkah=2 if admin else None, label="Langkah 2 dari 3" if admin else "Kepala Dinas")
    kr = layanan.kriteria()
    tk = kr[["kode", "nama", "bobot", "jenis"]].copy()
    tk["bobot"] = (tk["bobot"] * 100).round().astype(int).astype(str) + "%"
    tk["jenis"] = tk["jenis"].map(ARAH)
    tabel(tk.rename(columns={"kode": "kode", "nama": "yang dinilai", "jenis": "aturan"}))

    if admin:
        _atur_bobot(kr)
        if st.button("Hitung urutan prioritas", type="primary"):
            n = proses.hitung_prioritas()
            st.success(f"{n} barang sudah diurutkan. Lanjutkan ke Langkah 3." if n
                       else "Tidak ada barang Kurang Baik / Rusak Berat. Jalankan Langkah 1 dulu.")

    el = layanan.elektronik()
    el = el[el["peringkat"].notna()].sort_values("peringkat") if not el.empty else el
    if el.empty:
        st.info("Belum ada urutan prioritas.")
        return
    t = el[["peringkat", "kode_unit", "nama_barang", "ruangan", "kondisi", "umur_tahun", "kepentingan",
            "biaya_perbaikan", "nilai_prioritas"]].copy()
    t["peringkat"] = t["peringkat"].astype(int)
    t["kepentingan"] = t["kepentingan"].map(KEPENTINGAN)
    t["biaya_perbaikan"] = t["biaya_perbaikan"].apply(rp)
    t["nilai_prioritas"] = t["nilai_prioritas"].astype(float).map(lambda v: f"{v:.4f}")
    tabel(t.rename(columns={"umur_tahun": "umur (tahun)"}), height=420)
    _detail(kr)


def _atur_bobot(kr):
    with st.expander("Ubah bobot (opsional)"):
        st.caption("Bobot = seberapa penting setiap hal. Jumlah semua bobot harus 100%.")
        with st.form("bobot"):
            c = st.columns(len(kr))
            baru = {r["kode"]: c[i].number_input(f"{r['kode']} {r['nama']} (%)", 0, 100, int(round(r["bobot"] * 100)))
                    for i, r in kr.reset_index(drop=True).iterrows()}
            if st.form_submit_button("Simpan bobot"):
                if sum(baru.values()) != 100:
                    st.error(f"Jumlah bobot {sum(baru.values())}%, harus 100%.")
                else:
                    for kode, b in baru.items():
                        db.execute("UPDATE kriteria SET bobot=%s WHERE kode=%s", (b / 100, kode))
                    st.success("Bobot disimpan. Tekan 'Hitung urutan prioritas' agar urutan ikut berubah.")
                    st.rerun()


def _detail(kr):
    with st.expander("Lihat cara hitung (metode SAW) - untuk penjelasan ke dosen"):
        alt = proses.data_saw()
        if not alt:
            return
        h = saw(alt, kr.to_dict("records"))
        nama = layanan.elektronik().set_index("id_elektronik")["kode_unit"]
        st.markdown("**1. Nilai awal tiap barang (X)**  \nC1 kondisi: Kurang Baik = 2, Rusak Berat = 3 · C2 umur dalam tahun · "
                    "C3 kepentingan: Biasa = 1, Penting = 2, Sangat penting = 3 · C4 biaya perbaikan (Rp)")
        X = pd.DataFrame(h["X"]).set_index("id").rename(index=nama)
        st.dataframe(X, use_container_width=True)
        st.markdown("**2. Nilai dibuat setara 0-1 (normalisasi R)**  \nUntuk C1-C3 (makin besar makin prioritas): "
                    "nilai ÷ nilai terbesar. Untuk C4 biaya (makin kecil makin prioritas): biaya terkecil ÷ nilai.")
        st.caption("Pembagi: " + ", ".join(f"{k} = {v:,.0f}" for k, v in h["pembagi"].items()))
        R = pd.DataFrame(h["R"]).set_index("id").rename(index=nama)
        st.dataframe(R.style.format("{:.4f}"), use_container_width=True)
        st.markdown("**3. Nilai akhir (V)** = jumlah (bobot × nilai R) untuk setiap barang")
        w = kr.set_index("kode")["bobot"]
        V = R.mul(w, axis=1)
        V["V"] = V.sum(axis=1)
        st.dataframe(V.sort_values("V", ascending=False).style.format("{:.4f}"), use_container_width=True)
