"""Tampilan bersama: CSS tema, judul halaman, format rupiah, tabel."""
import pandas as pd
import streamlit as st

PRIMARY = "#A4133C"


def css():
    st.markdown(f"""
    <style>
    .block-container {{padding-top: 4.5rem;}}
    .judul-app {{font-size:1.6rem; font-weight:800; color:{PRIMARY}; margin:0; line-height:1.35;}}
    .sub-app {{color:#64748B; margin-top:0;}}
    .langkah {{background:#FCE4EA; border-left:5px solid {PRIMARY}; padding:0.7rem 1rem; border-radius:6px; margin-bottom:0.8rem;}}
    div[data-testid="stMetric"] {{background:#FFFFFF; border:1px solid #F3C4D0; border-radius:10px; padding:0.6rem 0.9rem;}}
    </style>""", unsafe_allow_html=True)


def judul(teks, keterangan=""):
    st.markdown(f"## {teks}")
    if keterangan:
        st.markdown(f'<div class="langkah">{keterangan}</div>', unsafe_allow_html=True)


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
