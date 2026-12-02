"""Beranda: sapaan, kartu angka beranimasi, kondisi barang, rencana terbaru, cara kerja, dan video Sulawesi Utara."""
import streamlit as st
import db
import layanan
from ui import hero_beranda, kartu_angka, judul_bagian, ikon, rp, _html

# Video YouTube resmi (diputar langsung dari YouTube, tidak diunduh)
VIDEO = [
    ("Peluang Investasi Sulawesi Utara", "https://www.youtube.com/watch?v=IuuXuz6hvD0",
     "Video Promosi Investasi Provinsi Sulawesi Utara 2022 · kanal YouTube Promosi Investasi Sulawesi Utara"),
    ("UMKM & Karya Kreatif", "https://www.youtube.com/watch?v=8xN6-ON2V8g",
     "Karya Kreatif Indonesia Seri I 2021 · kanal YouTube Bank Indonesia Sulawesi Utara"),
    ("Bitung, Kota Kreatif", "https://www.youtube.com/watch?v=8zktRU92AOo",
     "Video Profil Kota Kreatif Bitung, Sulawesi Utara · kanal YouTube Kementerian Pariwisata"),
]
WARNA = {"Baik": "#16A34A", "Kurang Baik": "#F59E0B", "Rusak Berat": "#DC2626"}


def halaman(user):
    peran = "Pengurus Barang" if user["peran"] == "admin" else "Kepala Dinas"
    hero_beranda(user["nama"], peran)

    b = db.query("SELECT COUNT(*) AS baris, COALESCE(SUM(jumlah),0) AS unit FROM barang").iloc[0]
    n_ruang = int(db.query("SELECT COUNT(*) AS n FROM ruangan").iloc[0]["n"])
    el = layanan.elektronik()
    k = el["kondisi"].value_counts() if not el.empty else {}
    kartu_angka([
        ("box", int(b["unit"]), "Barang di KIR", f"{int(b['baris'])} baris · {n_ruang} ruangan", "merah"),
        ("cpu", len(el), "Barang elektronik", "dinilai per unit", "biru"),
        ("check", int(k.get("Baik", 0)), "Kondisi Baik", "tidak perlu ditangani", "hijau"),
        ("alert", int(k.get("Kurang Baik", 0)), "Kurang Baik", "perlu perawatan", "kuning"),
        ("x", int(k.get("Rusak Berat", 0)), "Rusak Berat", "perbaiki atau ganti", "tua"),
    ])

    kiri, kanan = st.columns([1.15, 1])
    with kiri:
        _kondisi(el, k)
    with kanan:
        _rencana()

    judul_bagian("Cara kerja sistem", "list")
    _html("""
    <div class="langkah-grid">
    <div class="lk tunda-1"><div class="no">1</div><b>Cek Kondisi</b><p>Sistem belajar dari catatan pemeriksaan yang lalu,
    lalu menebak kondisi setiap barang elektronik: Baik, Kurang Baik, atau Rusak Berat.</p><small>Metode C4.5 · pohon keputusan</small></div>
    <div class="lk tunda-2"><div class="no">2</div><b>Urutan Prioritas</b><p>Barang yang Kurang Baik atau Rusak Berat diberi nilai
    dari kondisi, umur, kepentingan, dan biaya. Nilai tertinggi paling perlu ditangani.</p><small>Metode SAW · pembobotan</small></div>
    <div class="lk tunda-3"><div class="no">3</div><b>Rencana Perbaikan</b><p>Barang diambil dari urutan teratas selama dana masih
    cukup, lalu dikirim ke Kepala Dinas untuk disetujui.</p><small>Metode Greedy · sesuai dana</small></div>
    </div>""")

    judul_bagian("Mengenal Sulawesi Utara: industri, perdagangan, dan UMKM", "play")
    tabs = st.tabs([v[0] for v in VIDEO])
    for tab, (_, url, sumber) in zip(tabs, VIDEO):
        with tab:
            st.video(url)
            st.caption(f"Sumber: {sumber}. Diputar langsung dari YouTube.")


def _kondisi(el, k):
    total = max(len(el), 1)
    if el.empty or el["kondisi"].isna().all():
        _html(f'<div class="panel"><h4>{ikon("cpu", 18)} Kondisi barang elektronik</h4>'
              '<p>Belum ada hasil. Jalankan Langkah 1 – Cek Kondisi.</p></div>')
        return
    seg = "".join(f'<div style="width:{int(k.get(n, 0)) / total * 100:.1f}%;background:{w};animation-delay:{i * .15:.2f}s"></div>'
                  for i, (n, w) in enumerate(WARNA.items()))
    leg = "".join(f'<span><i style="background:{w}"></i>{n}: <b>{int(k.get(n, 0))}</b> '
                  f'({int(k.get(n, 0)) / total * 100:.0f}%)</span>' for n, w in WARNA.items())
    _html(f'<div class="panel"><h4>{ikon("cpu", 18)} Kondisi {len(el)} barang elektronik</h4>'
          f'<div class="batang">{seg}</div><div class="legenda">{leg}</div></div>')


def _rencana():
    r = layanan.rencana_terakhir()
    if not r:
        _html(f'<div class="panel"><h4>{ikon("wallet", 18)} Rencana perbaikan terbaru</h4>'
              '<p>Belum ada rencana. Jalankan Langkah 3.</p></div>')
        return
    det = layanan.detail_rencana(r["id_rencana"])
    n_ok = int((det["status"] == "Dikerjakan").sum())
    pakai = int(r["total_biaya"]) / max(int(r["dana"]), 1) * 100
    _html(f'<div class="panel"><h4>{ikon("wallet", 18)} Rencana perbaikan tahun {int(r["tahun_anggaran"])}'
          f' <span class="pil pil-{r["status"]}">{r["status"]}</span></h4>'
          f'<div style="font-size:.9rem;color:#475569">Dana terpakai <b>{rp(r["total_biaya"])}</b> dari {rp(r["dana"])}</div>'
          f'<div class="progres"><div style="width:{min(pakai, 100):.1f}%"></div></div>'
          f'<div style="font-size:.85rem;color:#64748B">{pakai:.0f}% terpakai · <b>{n_ok}</b> barang dikerjakan · '
          f'<b>{len(det) - n_ok}</b> ditunda</div></div>')
