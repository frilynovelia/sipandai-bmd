"""Tampilan bersama: tema, animasi, kartu angka, judul halaman, format rupiah, tabel.

Semua animasi memakai CSS saja (tanpa JavaScript) dan otomatis dimatikan bila perangkat pengguna
meminta 'kurangi gerakan' (prefers-reduced-motion).
"""
import base64
import datetime as dt
import os
import pandas as pd
import streamlit as st

PRIMARY = "#A4133C"
GELAP = "#6B0F2A"
LOGO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "logo_sulut.png")

# Ikon garis sederhana (24x24)
_IKON = {
    "box": '<path d="M21 8l-9-5-9 5 9 5 9-5z"/><path d="M3 8v8l9 5 9-5V8"/><path d="M12 13v8"/>',
    "cpu": '<rect x="5" y="5" width="14" height="14" rx="2"/><rect x="9" y="9" width="6" height="6"/>'
           '<path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.5 2.5L16 9.5"/>',
    "alert": '<path d="M12 3l9.5 17h-19L12 3z"/><path d="M12 10v4M12 17.5v.01"/>',
    "x": '<circle cx="12" cy="12" r="9"/><path d="M9 9l6 6M15 9l-6 6"/>',
    "home": '<path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>',
    "list": '<path d="M8 6h13M8 12h13M8 18h13"/><circle cx="4" cy="6" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/>',
    "wallet": '<rect x="3" y="6" width="18" height="14" rx="2"/><path d="M3 10h18"/><circle cx="16" cy="15" r="1.2"/>',
    "file": '<path d="M14 3H6v18h12V7l-4-4z"/><path d="M14 3v4h4M9 13h6M9 17h6"/>',
    "door": '<path d="M5 21V4h11v17"/><path d="M3 21h18M13 12v.01"/>',
    "book": '<path d="M4 5a2 2 0 012-2h13v16H6a2 2 0 00-2 2V5z"/><path d="M4 19a2 2 0 012-2h13"/>',
    "play": '<circle cx="12" cy="12" r="9"/><path d="M10 8.5l5.5 3.5-5.5 3.5z"/>',
}


def ikon(nama, ukuran=22, warna="currentColor"):
    return (f'<svg width="{ukuran}" height="{ukuran}" viewBox="0 0 24 24" fill="none" stroke="{warna}" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{_IKON[nama]}</svg>')


def _html(teks):
    """st.markdown untuk HTML: baris digabung agar tidak dibaca sebagai blok kode Markdown."""
    st.markdown("".join(baris.strip() for baris in teks.splitlines()), unsafe_allow_html=True)


def logo_b64():
    with open(LOGO, "rb") as f:
        return base64.b64encode(f.read()).decode()


_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
@property --n { syntax: '<integer>'; initial-value: 0; inherits: false; }
@keyframes muncul { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }
@keyframes pudar { from { opacity: 0; } to { opacity: 1; } }
@keyframes geserWarna { 0% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } 100% { background-position: 0% 50%; } }
@keyframes melayang { 0%,100% { transform: translateY(0) rotate(0deg); } 50% { transform: translateY(-14px) rotate(6deg); } }
@keyframes kilau { 0% { left: -60%; } 100% { left: 130%; } }
@keyframes hitung { from { --n: 0; } }
@keyframes isi { from { width: 0; } }
@keyframes denyut { 0%,100% { box-shadow: 0 0 0 0 rgba(164,19,60,.35); } 60% { box-shadow: 0 0 0 10px rgba(164,19,60,0); } }

html, body, [class*="css"], [data-testid="stApp"] { font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif; }
.block-container { padding-top: 4.2rem; padding-bottom: 3rem; }
[data-testid="stMainBlockContainer"] [data-testid="stElementContainer"] { animation: pudar .5s ease both; }
h1, h2, h3, h4 { letter-spacing: -0.01em; }

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] { background: linear-gradient(170deg, #A4133C 0%, #7A0E2D 55%, #4E0A1E 100%); }
[data-testid="stSidebar"] * { color: #FFF5F7; }
[data-testid="stSidebar"] [role="radiogroup"] label {
  padding: .55rem .75rem; margin: 2px 0; border-radius: 10px; transition: background .2s, transform .2s; width: 100%; }
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: rgba(255,255,255,.12); transform: translateX(3px); }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { background: rgba(255,255,255,.2); box-shadow: inset 3px 0 0 #FFD6E0; }
[data-testid="stSidebar"] [role="radiogroup"] label div[data-testid="stMarkdownContainer"] p { font-weight: 500; }
[data-testid="stSidebar"] .stButton button { background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.35); }
[data-testid="stSidebar"] .stButton button:hover { background: rgba(255,255,255,.22); border-color: #fff; }
[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.25); }
[data-testid="stSidebar"] [data-testid="stExpander"] { border-color: rgba(255,255,255,.3); background: rgba(0,0,0,.08); }
.sb-profil { display: flex; gap: .7rem; align-items: center; background: rgba(255,255,255,.1); border-radius: 14px;
  padding: .7rem .8rem; margin: .4rem 0 .8rem; animation: muncul .6s ease both; }
.sb-avatar { width: 40px; height: 40px; border-radius: 50%; background: #FFD6E0; color: #7A0E2D !important;
  display: flex; align-items: center; justify-content: center; font-weight: 800; animation: denyut 3s ease-in-out infinite; }
.sb-avatar * { color: #7A0E2D !important; }
.sb-nama { font-weight: 700; line-height: 1.2; }
.sb-peran { font-size: .78rem; opacity: .8; }
.sb-judul { font-size: 1.35rem; font-weight: 800; letter-spacing: .02em; margin: 0; }

/* ---------- komponen bawaan ---------- */
div[data-testid="stMetric"] { background: #FFFFFF; border: 1px solid #F3C4D0; border-radius: 14px; padding: .8rem 1rem;
  box-shadow: 0 2px 10px rgba(164,19,60,.06); transition: transform .25s, box-shadow .25s; animation: muncul .6s ease both; }
div[data-testid="stMetric"]:hover { transform: translateY(-3px); box-shadow: 0 10px 24px rgba(164,19,60,.14); }
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {
  border-radius: 10px; font-weight: 600; transition: transform .2s, box-shadow .2s; position: relative; overflow: hidden; }
.stButton > button:hover, .stDownloadButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
  transform: translateY(-2px); box-shadow: 0 8px 18px rgba(164,19,60,.25); }
button[kind="primary"], button[kind="primaryFormSubmit"] {
  background: linear-gradient(120deg, #A4133C, #D23A64, #A4133C) !important; background-size: 200% 100% !important;
  border: none !important; animation: geserWarna 6s ease infinite; }
button[kind="primary"]::after, button[kind="primaryFormSubmit"]::after {
  content: ""; position: absolute; top: 0; left: -60%; width: 40%; height: 100%;
  background: linear-gradient(100deg, transparent, rgba(255,255,255,.35), transparent); animation: kilau 3.2s ease-in-out infinite; }
[data-testid="stDataFrame"], [data-testid="stTable"] { border-radius: 12px; overflow: hidden;
  box-shadow: 0 2px 12px rgba(30,41,59,.06); animation: muncul .6s ease both; }
[data-testid="stExpander"] { border-radius: 12px; border-color: #F3C4D0; background: #FFFFFF; }
[data-testid="stForm"] { border-radius: 16px; border-color: #F3C4D0; background: #FFFFFF; box-shadow: 0 4px 18px rgba(164,19,60,.07); }
.stTabs [data-baseweb="tab-list"] { gap: .4rem; }
.stTabs [data-baseweb="tab"] { border-radius: 10px 10px 0 0; padding: .4rem .9rem; transition: background .2s; }
.stTabs [data-baseweb="tab"]:hover { background: #FCE4EA; }
[data-testid="stAlert"] { border-radius: 12px; animation: muncul .5s ease both; }

/* ---------- judul halaman ---------- */
.hero { position: relative; overflow: hidden; border-radius: 20px; padding: 1.5rem 1.7rem; margin: .2rem 0 1.2rem;
  color: #fff; background: linear-gradient(120deg, #A4133C, #C8234F, #7A0E2D, #A4133C); background-size: 300% 300%;
  animation: geserWarna 14s ease infinite, muncul .7s ease both; box-shadow: 0 14px 34px rgba(164,19,60,.25); }
.hero h2 { color: #fff !important; margin: 0 0 .35rem; font-size: 1.65rem; font-weight: 800; }
.hero p { color: #FFE4EA; margin: 0; max-width: 820px; line-height: 1.55; }
.hero b { color: #fff; }
.hero .label { display: inline-flex; gap: .45rem; align-items: center; font-size: .78rem; font-weight: 700; letter-spacing: .08em;
  text-transform: uppercase; background: rgba(255,255,255,.16); border-radius: 999px; padding: .25rem .7rem; margin-bottom: .7rem; }
.gelembung { position: absolute; border-radius: 50%; background: rgba(255,255,255,.10); animation: melayang 7s ease-in-out infinite; }
.g1 { width: 170px; height: 170px; right: -40px; top: -50px; }
.g2 { width: 90px; height: 90px; right: 140px; bottom: -35px; animation-delay: -2s; }
.g3 { width: 46px; height: 46px; right: 70px; top: 40px; animation-delay: -4s; background: rgba(255,214,224,.25); }
.hero-isi { position: relative; z-index: 1; display: flex; gap: 1.2rem; align-items: center; }
.hero-logo { width: 74px; flex-shrink: 0; filter: drop-shadow(0 6px 12px rgba(0,0,0,.25)); animation: melayang 6s ease-in-out infinite; }

/* langkah 1-2-3 */
.jalur { display: flex; align-items: center; gap: .4rem; margin-top: 1rem; flex-wrap: wrap; }
.titik { display: flex; align-items: center; gap: .45rem; font-size: .82rem; font-weight: 600; color: #FFD6E0;
  background: rgba(255,255,255,.10); padding: .3rem .75rem .3rem .3rem; border-radius: 999px; }
.titik span { width: 24px; height: 24px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center;
  background: rgba(255,255,255,.2); color: #fff; font-weight: 800; }
.titik.aktif { background: #fff; color: #A4133C; animation: denyut 2.4s ease-in-out infinite; }
.titik.aktif span { background: #A4133C; }
.titik.selesai span { background: #FFD6E0; color: #A4133C; }
.garis { width: 26px; height: 2px; background: rgba(255,255,255,.4); border-radius: 2px; }

/* kartu angka */
.kartu-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: .9rem; margin: .4rem 0 1.2rem; }
.kartu { position: relative; overflow: hidden; background: #fff; border: 1px solid #F3C4D0; border-radius: 16px; padding: 1rem 1.1rem;
  box-shadow: 0 2px 12px rgba(164,19,60,.06); transition: transform .25s, box-shadow .25s; animation: muncul .7s ease both; }
.kartu:hover { transform: translateY(-4px); box-shadow: 0 14px 28px rgba(164,19,60,.16); }
.kartu .ik { width: 40px; height: 40px; border-radius: 12px; display: flex; align-items: center; justify-content: center; margin-bottom: .6rem; }
.kartu .angka { font-size: 1.9rem; font-weight: 800; color: #1E293B; line-height: 1.1; --n: var(--t); counter-reset: n var(--n);
  animation: hitung 1.6s cubic-bezier(.2,.8,.2,1) both; }
.kartu .angka::after { content: counter(n); }
.kartu .lbl { color: #475569; font-size: .86rem; font-weight: 600; margin-top: .15rem; }
.kartu .sub { color: #94A3B8; font-size: .75rem; margin-top: .1rem; }
.kartu::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px; background: var(--w); }
.w-merah { --w: #A4133C; } .w-merah .ik { background: #FCE4EA; color: #A4133C; }
.w-biru { --w: #2563EB; } .w-biru .ik { background: #DBEAFE; color: #2563EB; }
.w-hijau { --w: #16A34A; } .w-hijau .ik { background: #DCFCE7; color: #16A34A; }
.w-kuning { --w: #D97706; } .w-kuning .ik { background: #FEF3C7; color: #D97706; }
.w-tua { --w: #DC2626; } .w-tua .ik { background: #FEE2E2; color: #DC2626; }

/* batang kondisi + progres dana */
.panel { background: #fff; border: 1px solid #F3C4D0; border-radius: 16px; padding: 1.1rem 1.2rem; margin-bottom: 1.1rem;
  box-shadow: 0 2px 12px rgba(164,19,60,.05); animation: muncul .8s ease both; }
.panel h4 { margin: 0 0 .7rem; font-size: 1rem; color: #1E293B; display: flex; align-items: center; gap: .5rem; }
.batang { display: flex; height: 18px; border-radius: 999px; overflow: hidden; background: #F1F5F9; }
.batang div { height: 100%; animation: isi 1.4s cubic-bezier(.2,.8,.2,1) both; }
.legenda { display: flex; gap: 1.2rem; flex-wrap: wrap; margin-top: .7rem; font-size: .84rem; color: #475569; }
.legenda i { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: .35rem; }
.progres { height: 12px; border-radius: 999px; background: #F1F5F9; overflow: hidden; margin: .6rem 0 .4rem; }
.progres div { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #A4133C, #E0567B);
  animation: isi 1.6s cubic-bezier(.2,.8,.2,1) both; }
.pil { display: inline-block; padding: .15rem .6rem; border-radius: 999px; font-size: .75rem; font-weight: 700; }
.pil-Menunggu { background: #FEF3C7; color: #92400E; } .pil-Disetujui { background: #DCFCE7; color: #166534; }
.pil-Ditolak { background: #FEE2E2; color: #991B1B; }

/* kartu langkah */
.langkah-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: .9rem; margin-bottom: 1.2rem; }
.lk { background: #fff; border: 1px solid #F3C4D0; border-radius: 16px; padding: 1.1rem; transition: transform .25s, box-shadow .25s;
  animation: muncul .7s ease both; }
.lk:hover { transform: translateY(-4px) scale(1.01); box-shadow: 0 14px 28px rgba(164,19,60,.14); }
.lk .no { width: 34px; height: 34px; border-radius: 10px; background: linear-gradient(135deg, #A4133C, #E0567B); color: #fff;
  font-weight: 800; display: flex; align-items: center; justify-content: center; margin-bottom: .6rem; }
.lk b { color: #1E293B; } .lk p { color: #475569; font-size: .88rem; margin: .35rem 0 .5rem; line-height: 1.5; }
.lk small { color: #A4133C; font-weight: 600; }
.judul-bagian { display: flex; align-items: center; gap: .55rem; font-weight: 800; font-size: 1.1rem; color: #1E293B; margin: .6rem 0 .7rem; }
.judul-bagian svg { color: #A4133C; }
.tunda-1 { animation-delay: .08s !important; } .tunda-2 { animation-delay: .16s !important; } .tunda-3 { animation-delay: .24s !important; }
.tunda-4 { animation-delay: .32s !important; } .tunda-5 { animation-delay: .40s !important; } .tunda-6 { animation-delay: .48s !important; }

/* halaman masuk */
.masuk-hero { position: relative; overflow: hidden; text-align: center; border-radius: 22px; padding: 1.8rem 1.4rem 1.5rem;
  margin: 1rem 0 1rem; color: #fff; background: linear-gradient(135deg, #A4133C, #D23A64, #6B0F2A, #A4133C); background-size: 300% 300%;
  animation: geserWarna 12s ease infinite, muncul .8s ease both; box-shadow: 0 18px 40px rgba(164,19,60,.3); }
.masuk-hero img { width: 92px; filter: drop-shadow(0 8px 14px rgba(0,0,0,.3)); animation: melayang 6s ease-in-out infinite; position: relative; z-index: 1; }
.masuk-hero h1 { color: #fff !important; font-size: 1.9rem; font-weight: 800; margin: .6rem 0 .2rem; padding: 0; position: relative; z-index: 1; }
.masuk-hero p { color: #FFE4EA; margin: 0; font-size: .92rem; line-height: 1.5; position: relative; z-index: 1; }
.catatan { text-align: center; color: #64748B; font-size: .8rem; margin-top: .6rem; }

@media (max-width: 640px) { .hero-isi { flex-direction: column; align-items: flex-start; } .hero h2 { font-size: 1.35rem; } }
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
  .kartu .angka { --n: var(--t); }
}
</style>
"""


def css():
    st.markdown(_CSS, unsafe_allow_html=True)


def judul(teks, keterangan="", ikon_nama="home", langkah=None, label="SIPANDAI-BMD"):
    """Judul halaman berbentuk banner bergradasi + (opsional) penunjuk Langkah 1-2-3."""
    jalur = ""
    if langkah:
        nama = ["Cek Kondisi", "Urutan Prioritas", "Rencana Perbaikan"]
        bagian = []
        for i, n in enumerate(nama, 1):
            kelas = "aktif" if i == langkah else ("selesai" if i < langkah else "")
            bagian.append(f'<div class="titik {kelas}"><span>{i}</span>{n}</div>')
        jalur = '<div class="jalur">' + '<div class="garis"></div>'.join(bagian) + "</div>"
    _html(f"""
    <div class="hero"><div class="gelembung g1"></div><div class="gelembung g2"></div><div class="gelembung g3"></div>
    <div style="position:relative;z-index:1"><div class="label">{ikon(ikon_nama, 15, '#fff')} {label}</div>
    <h2>{teks}</h2><p>{keterangan}</p>{jalur}</div></div>""")


def sapaan():
    jam = (dt.datetime.utcnow() + dt.timedelta(hours=8)).hour  # WITA
    return "Selamat pagi" if jam < 11 else "Selamat siang" if jam < 15 else "Selamat sore" if jam < 19 else "Selamat malam"


def tanggal_indonesia():
    hari = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
    bulan = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober",
             "November", "Desember"]
    d = dt.datetime.utcnow() + dt.timedelta(hours=8)
    return f"{hari[d.weekday()]}, {d.day} {bulan[d.month - 1]} {d.year}"


def hero_beranda(nama, peran):
    _html(f"""
    <div class="hero"><div class="gelembung g1"></div><div class="gelembung g2"></div><div class="gelembung g3"></div>
    <div class="hero-isi"><img class="hero-logo" src="data:image/png;base64,{logo_b64()}" alt="Logo Sulawesi Utara">
    <div><div class="label">{ikon('home', 15, '#fff')} {tanggal_indonesia()}</div>
    <h2>{sapaan()}, {nama}</h2>
    <p>Selamat datang di <b>SIPANDAI-BMD</b>, sistem pendukung keputusan pemeliharaan barang inventaris kantor
    Dinas Perindustrian dan Perdagangan Provinsi Sulawesi Utara. Anda masuk sebagai <b>{peran}</b>.</p></div></div></div>""")


def kartu_angka(daftar):
    """daftar: [(ikon, angka, label, sub, warna)], warna: merah/biru/hijau/kuning/tua. Angka naik dari 0 (animasi)."""
    isi = "".join(
        f'<div class="kartu w-{w} tunda-{i}"><div class="ik">{ikon(ik)}</div>'
        f'<div class="angka" style="--t:{int(a)}"></div><div class="lbl">{lb}</div><div class="sub">{sb}</div></div>'
        for i, (ik, a, lb, sb, w) in enumerate(daftar, 1))
    _html(f'<div class="kartu-grid">{isi}</div>')


def judul_bagian(teks, ikon_nama="list"):
    _html(f'<div class="judul-bagian">{ikon(ikon_nama, 20)}{teks}</div>')


def rp(x):
    try:
        return "Rp " + f"{int(x):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "-"


def rapikan(df):
    """Nilai kosong (None/NaN/"") ditampilkan sebagai "-"."""
    if not isinstance(df, pd.DataFrame) or df.empty:
        return df
    df = df.copy()
    for c in df.columns:
        kol = df[c]
        kosong = kol.isna() | kol.astype(str).isin(["", "None", "nan", "NaT"])
        if kosong.any():
            df[c] = [("-" if k else (str(int(x)) if isinstance(x, float) and x.is_integer() else str(x)))
                     for x, k in zip(kol, kosong)]
    return df


def tabel(df, **kw):
    kw.setdefault("use_container_width", True)
    kw.setdefault("hide_index", True)
    return st.dataframe(rapikan(df), **kw)
