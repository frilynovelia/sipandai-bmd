"""Akses database SIPANDAI-BMD.

Dua mode (otomatis):
  1. MySQL  -> dipakai bila server MySQL di config_db.py (atau st.secrets["mysql"]) bisa dihubungi,
              misalnya MySQL XAMPP di laptop.
  2. SQLite -> dipakai bila MySQL tidak tersedia, misalnya saat di-hosting di Streamlit Community Cloud.
              File database dibuat otomatis dari database/sipandai_bmd.sql pada saat pertama dijalankan.
Semua query ditulis dengan placeholder %s; untuk SQLite otomatis diubah menjadi ?.
"""
import os
import re
import sqlite3
import pandas as pd
from config_db import DB, MODE

BASE = os.path.dirname(os.path.abspath(__file__))
SQL_FILE = os.path.join(BASE, "database", "sipandai_bmd.sql")
SQLITE_FILE = os.path.join(BASE, "database", "sipandai_bmd_v3.sqlite")

_mode = None  # "mysql" / "sqlite"


def _cfg_mysql():
    cfg = dict(DB)
    try:  # Streamlit Cloud: [mysql] di Secrets (opsional)
        import streamlit as st
        if "mysql" in st.secrets:
            cfg.update(dict(st.secrets["mysql"]))
    except Exception:
        pass
    return cfg


def _mysql_conn():
    import pymysql
    c = _cfg_mysql()
    return pymysql.connect(host=c["host"], port=int(c.get("port", 3306)), user=c["user"], password=c["password"],
                           database=c["database"], charset="utf8mb4", cursorclass=pymysql.cursors.DictCursor,
                           connect_timeout=3)


def _sqlite_init():
    """Buat database SQLite dari file SQL MySQL (dikonversi) bila belum ada."""
    if os.path.exists(SQLITE_FILE):
        return
    s = open(SQL_FILE, encoding="utf-8").read()
    s = re.sub(r"^(DROP DATABASE|CREATE DATABASE|USE |SET ).*?;\s*$", "", s, flags=re.M)
    s = s.replace("INT AUTO_INCREMENT PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT")
    s = re.sub(r"ENUM\([^)]*\)", "TEXT", s)
    s = s.replace(") ENGINE=InnoDB;", ");")
    tmp = SQLITE_FILE + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    con = sqlite3.connect(tmp)
    con.executescript(s)
    con.commit()
    con.close()
    os.replace(tmp, SQLITE_FILE)


class _SqliteCur:
    def __init__(self, con):
        self.c = con.cursor()
        self.description = None
        self.lastrowid = None

    def execute(self, sql, params=()):
        self.c.execute(sql.replace("%s", "?"), tuple(params))
        self.description = self.c.description
        self.lastrowid = self.c.lastrowid

    def executemany(self, sql, seq):
        self.c.executemany(sql.replace("%s", "?"), [tuple(x) for x in seq])

    def fetchall(self):
        cols = [d[0] for d in self.c.description]
        return [dict(zip(cols, r)) for r in self.c.fetchall()]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class _SqliteConn:
    def __init__(self):
        self.con = sqlite3.connect(SQLITE_FILE, timeout=10)
        self.con.execute("PRAGMA foreign_keys = ON")

    def cursor(self):
        return _SqliteCur(self.con)

    def commit(self):
        self.con.commit()

    def close(self):
        self.con.close()


def mode():
    """Tentukan mode sekali per proses."""
    global _mode
    if _mode:
        return _mode
    pilihan = os.environ.get("SIPANDAI_DB", MODE)
    if pilihan in ("auto", "mysql"):
        try:
            _mysql_conn().close()
            _mode = "mysql"
            return _mode
        except Exception:
            if pilihan == "mysql":
                raise
    _sqlite_init()
    _mode = "sqlite"
    return _mode


def koneksi():
    return _mysql_conn() if mode() == "mysql" else _SqliteConn()


def query(sql, params=None):
    """SELECT -> pandas DataFrame."""
    con = koneksi()
    try:
        with con.cursor() as cur:
            cur.execute(sql, params or ())
            rows = cur.fetchall()
            cols = [d[0] for d in cur.description] if cur.description else []
        return pd.DataFrame(rows, columns=cols)
    finally:
        con.close()


def execute(sql, params=None):
    """INSERT/UPDATE/DELETE -> id baris terakhir (untuk INSERT)."""
    con = koneksi()
    try:
        with con.cursor() as cur:
            cur.execute(sql, params or ())
            last = cur.lastrowid
        con.commit()
        return last
    finally:
        con.close()


def executemany(sql, seq):
    con = koneksi()
    try:
        with con.cursor() as cur:
            cur.executemany(sql, list(seq))
        con.commit()
    finally:
        con.close()


def reset_database():
    """Kembalikan data ke kondisi awal (hanya mode SQLite)."""
    if mode() == "sqlite" and os.path.exists(SQLITE_FILE):
        os.remove(SQLITE_FILE)
        _sqlite_init()


def cek_koneksi():
    try:
        query("SELECT 1 AS ok")
        return True, ""
    except Exception as e:  # noqa
        return False, str(e)
