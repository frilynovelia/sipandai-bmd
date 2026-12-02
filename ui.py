"""Komponen tampilan bersama."""
import streamlit as st

PRIMARY = "#A4133C"
WARNA_KONDISI = {"Baik": "#16A34A", "Kurang Baik": "#D97706", "Rusak Berat": "#DC2626"}


def rp(x):
    try:
        return "Rp " + f"{int(x):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "-"


def css():
    st.markdown(f"""
    <style>
    .block-container {{padding-top: 4.5rem;}}
    h1, h2, h3 {{color: {PRIMARY};}}
    div[data-testid="stMetric"] {{background: #FFFFFF; border: 1px solid #F3C4D0; border-left: 6px solid {PRIMARY};
        border-radius: 10px; padding: 12px 16px;}}
    section[data-testid="stSidebar"] {{border-right: 1px solid #F3C4D0;}}
    .kartu {{background:#FFFFFF; border:1px solid #F3C4D0; border-radius:10px; padding:14px 18px; margin-bottom:10px;}}
    .judul-app {{font-size:1.6rem; font-weight:800; color:{PRIMARY}; margin:0; line-height:1.35; overflow:visible;}}
    .sub-app {{color:#64748B; margin-top:0;}}
    </style>""", unsafe_allow_html=True)


def judul(teks, sub=""):
    st.markdown(f"## {teks}")
    if sub:
        st.caption(sub)


def kartu(html):
    st.markdown(f'<div class="kartu">{html}</div>', unsafe_allow_html=True)


def rapikan(df):
    """Ganti nilai kosong (None/NaN/"") dengan "-" agar tabel tidak menampilkan 'None'."""
    import pandas as pd
    if not isinstance(df, pd.DataFrame) or df.empty:
        return df
    df = df.copy()
    for c in df.columns:
        kol = df[c]
        kosong = kol.isna() | kol.astype(str).isin(["", "None", "nan", "NaT"])
        if kosong.any():
            def teks(x):
                if isinstance(x, float) and x.is_integer():
                    return str(int(x))
                return str(x)
            df[c] = [("-" if k else teks(x)) for x, k in zip(kol, kosong)]
    return df


def tabel(df, **kw):
    """st.dataframe dengan nilai kosong ditampilkan sebagai '-'."""
    kw.setdefault("use_container_width", True)
    return st.dataframe(rapikan(df), **kw)
