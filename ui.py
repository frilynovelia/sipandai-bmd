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
    .block-container {{padding-top: 2rem;}}
    h1, h2, h3 {{color: {PRIMARY};}}
    div[data-testid="stMetric"] {{background: #FFFFFF; border: 1px solid #F3C4D0; border-left: 6px solid {PRIMARY};
        border-radius: 10px; padding: 12px 16px;}}
    section[data-testid="stSidebar"] {{border-right: 1px solid #F3C4D0;}}
    .kartu {{background:#FFFFFF; border:1px solid #F3C4D0; border-radius:10px; padding:14px 18px; margin-bottom:10px;}}
    .judul-app {{font-size:1.6rem; font-weight:800; color:{PRIMARY}; margin-bottom:0;}}
    .sub-app {{color:#64748B; margin-top:0;}}
    </style>""", unsafe_allow_html=True)


def judul(teks, sub=""):
    st.markdown(f"## {teks}")
    if sub:
        st.caption(sub)


def kartu(html):
    st.markdown(f'<div class="kartu">{html}</div>', unsafe_allow_html=True)
