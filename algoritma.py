"""
Algoritma SIPANDAI-BMD (versi sederhana)
- C4.5  : klasifikasi kondisi barang (Baik / Kurang Baik / Rusak Berat)
- SAW   : perangkingan prioritas penanganan barang
- Greedy: pemilihan unit yang ditangani sesuai pagu anggaran
Semua ditulis manual (tanpa library machine learning) agar setiap langkah bisa ditampilkan.
"""
import math
from collections import Counter

ATRIBUT_C45 = ["umur", "pemakaian", "pernah_diperbaiki", "ada_keluhan"]
LABEL = {"umur": "Umur barang", "pemakaian": "Pemakaian", "pernah_diperbaiki": "Pernah diperbaiki",
         "ada_keluhan": "Ada keluhan"}
KELAS = ["Baik", "Kurang Baik", "Rusak Berat"]
NILAI_KONDISI = {"Baik": 1, "Kurang Baik": 2, "Rusak Berat": 3}


def kategori_umur(umur_tahun):
    if umur_tahun <= 3:
        return "Baru"
    if umur_tahun <= 6:
        return "Sedang"
    return "Tua"


# ============================== C4.5 ==============================
def entropy(rows, target="kondisi"):
    n = len(rows)
    if n == 0:
        return 0.0
    c = Counter(r[target] for r in rows)
    return -sum((v / n) * math.log2(v / n) for v in c.values() if v)


def hitung_node(rows, atribut, target="kondisi"):
    """Hitung entropy, gain, split info, dan gain ratio setiap atribut pada satu node.
    Mengembalikan (entropy_total, daftar_baris_tabel)."""
    n = len(rows)
    e_total = entropy(rows, target)
    tabel = []
    for a in atribut:
        nilai = sorted(set(r[a] for r in rows))
        sisa, split_info = 0.0, 0.0
        for v in nilai:
            sub = [r for r in rows if r[a] == v]
            p = len(sub) / n
            e_sub = entropy(sub, target)
            sisa += p * e_sub
            split_info -= p * math.log2(p)
            cnt = Counter(r[target] for r in sub)
            tabel.append({"Atribut": a, "Nilai": v, "Jumlah": len(sub),
                          **{k: cnt.get(k, 0) for k in KELAS},
                          "Entropy": round(e_sub, 4), "Gain": None, "Split Info": None, "Gain Ratio": None})
        gain = e_total - sisa
        gr = gain / split_info if split_info > 0 else 0.0
        tabel.append({"Atribut": a, "Nilai": "(total atribut)", "Jumlah": n,
                      **{k: None for k in KELAS}, "Entropy": None,
                      "Gain": round(gain, 4), "Split Info": round(split_info, 4), "Gain Ratio": round(gr, 4)})
    return e_total, tabel


def latih_c45(rows, atribut=None, target="kondisi", min_sampel=4, min_gain=0.01, _depth=0, _jalur="Akar"):
    """Membangun pohon C4.5 (atribut kategorikal, kriteria Gain Ratio).
    Node daun : {"daun": True, "kelas": ..., "jumlah": n, "distribusi": {...}}
    Node cabang: {"daun": False, "atribut": a, "cabang": {nilai: node}, "mayoritas": kelas, ...}"""
    atribut = list(atribut or ATRIBUT_C45)
    cnt = Counter(r[target] for r in rows)
    mayoritas = cnt.most_common(1)[0][0]
    dasar = {"jumlah": len(rows), "distribusi": dict(cnt), "jalur": _jalur}
    if len(cnt) == 1 or not atribut or len(rows) < min_sampel:
        return {"daun": True, "kelas": mayoritas, **dasar}
    e_total, tabel = hitung_node(rows, atribut, target)
    ringkas = [t for t in tabel if t["Nilai"] == "(total atribut)"]
    terbaik = max(ringkas, key=lambda t: (t["Gain Ratio"], t["Gain"]))
    if terbaik["Gain"] < min_gain:
        return {"daun": True, "kelas": mayoritas, **dasar}
    a = terbaik["Atribut"]
    sisa_atribut = [x for x in atribut if x != a]
    cabang = {}
    for v in sorted(set(r[a] for r in rows)):
        sub = [r for r in rows if r[a] == v]
        cabang[v] = latih_c45(sub, sisa_atribut, target, min_sampel, min_gain, _depth + 1, f"{_jalur} > {a}={v}")
    return {"daun": False, "atribut": a, "cabang": cabang, "mayoritas": mayoritas,
            "entropy": round(e_total, 4), "tabel": tabel, **dasar}


def prediksi_c45(pohon, data):
    node = pohon
    while not node["daun"]:
        nilai = data.get(node["atribut"])
        if nilai not in node["cabang"]:
            return node["mayoritas"]
        node = node["cabang"][nilai]
    return node["kelas"]


def aturan_c45(pohon, syarat=None):
    """Ubah pohon menjadi daftar aturan JIKA-MAKA."""
    syarat = syarat or []
    if pohon["daun"]:
        teks = " dan ".join(f"{LABEL.get(a, a)} = {v}" for a, v in syarat) or "(semua data)"
        return [{"kondisi_aturan": teks, "hasil_kondisi": pohon["kelas"], "jumlah_data": pohon["jumlah"]}]
    hasil = []
    for v, anak in pohon["cabang"].items():
        hasil += aturan_c45(anak, syarat + [(pohon["atribut"], v)])
    return hasil


def gabung_daun_sama(pohon):
    """Pangkas cabang yang seluruh anaknya daun dengan kelas sama (pohon lebih ringkas)."""
    if pohon["daun"]:
        return pohon
    for v in list(pohon["cabang"]):
        pohon["cabang"][v] = gabung_daun_sama(pohon["cabang"][v])
    anak = list(pohon["cabang"].values())
    if all(x["daun"] for x in anak) and len(set(x["kelas"] for x in anak)) == 1:
        return {"daun": True, "kelas": anak[0]["kelas"], "jumlah": pohon["jumlah"],
                "distribusi": pohon["distribusi"], "jalur": pohon["jalur"]}
    return pohon


def evaluasi(pohon, rows, target="kondisi"):
    """Akurasi + confusion matrix."""
    benar = 0
    cm = {a: {p: 0 for p in KELAS} for a in KELAS}
    for r in rows:
        p = prediksi_c45(pohon, r)
        cm[r[target]][p] += 1
        benar += p == r[target]
    return (benar / len(rows) if rows else 0.0), cm


def pohon_ke_dot(pohon, warna="#A4133C"):
    """Graphviz DOT untuk st.graphviz_chart."""
    garis = ['digraph G {', 'rankdir=TB;', 'node [fontname="Helvetica", fontsize=11];', 'edge [fontname="Helvetica", fontsize=10];']
    warna_kelas = {"Baik": "#D1FAE5", "Kurang Baik": "#FEF3C7", "Rusak Berat": "#FECACA"}
    k = [0]

    def jalan(node):
        k[0] += 1
        nid = f"n{k[0]}"
        if node["daun"]:
            garis.append(f'{nid} [label="{node["kelas"]}\\n(n={node["jumlah"]})", shape=box, style="rounded,filled", fillcolor="{warna_kelas[node["kelas"]]}"];')
        else:
            garis.append(f'{nid} [label="{LABEL.get(node["atribut"], node["atribut"])}?", shape=ellipse, style=filled, fillcolor="{warna}", fontcolor=white];')
            for v, anak in node["cabang"].items():
                cid = jalan(anak)
                garis.append(f'{nid} -> {cid} [label="{v}"];')
        return nid

    jalan(pohon)
    garis.append("}")
    return "\n".join(garis)


def daftar_node(pohon):
    """Semua node cabang (untuk menampilkan detail perhitungan tiap node)."""
    if pohon["daun"]:
        return []
    hasil = [pohon]
    for anak in pohon["cabang"].values():
        hasil += daftar_node(anak)
    return hasil


def bersihkan_untuk_simpan(pohon):
    """Buang tabel perhitungan agar JSON pohon yang disimpan ke database kecil."""
    if pohon["daun"]:
        return {k: pohon[k] for k in ("daun", "kelas", "jumlah", "distribusi")}
    return {"daun": False, "atribut": pohon["atribut"], "mayoritas": pohon["mayoritas"], "jumlah": pohon["jumlah"],
            "distribusi": pohon["distribusi"], "cabang": {v: bersihkan_untuk_simpan(a) for v, a in pohon["cabang"].items()}}


# ============================== SAW ==============================
def saw(alternatif, kriteria):
    """alternatif: list dict berisi 'id' + nilai untuk setiap kriteria (kunci = kode kriteria, mis. 'C1').
    kriteria   : list dict {kode, nama, jenis, bobot}.
    Return dict: X (matriks keputusan), R (normalisasi), V (nilai preferensi), ranking."""
    if not alternatif:
        return {"X": [], "R": [], "hasil": [], "pembagi": {}}
    pembagi = {}
    for k in kriteria:
        nilai = [float(a[k["kode"]]) for a in alternatif]
        pembagi[k["kode"]] = max(nilai) if k["jenis"] == "benefit" else min(nilai)
    X, R, hasil = [], [], []
    for a in alternatif:
        xr, rr, v = {"id": a["id"]}, {"id": a["id"]}, 0.0
        for k in kriteria:
            x = float(a[k["kode"]])
            p = pembagi[k["kode"]]
            if k["jenis"] == "benefit":
                r = x / p if p else 0.0
            else:
                r = p / x if x else 1.0
            xr[k["kode"]] = x
            rr[k["kode"]] = round(r, 4)
            v += float(k["bobot"]) * r
        X.append(xr)
        R.append(rr)
        hasil.append({"id": a["id"], "nilai_v": round(v, 4)})
    hasil.sort(key=lambda h: -h["nilai_v"])
    for i, h in enumerate(hasil, 1):
        h["ranking"] = i
    return {"X": X, "R": R, "hasil": hasil, "pembagi": pembagi}


# ============================== GREEDY ==============================
def tentukan_tindakan(kondisi, est_biaya_perbaikan, harga_baru, batas_ganti=0.5):
    """Rusak Berat dan biaya perbaikan lebih dari 50% harga baru -> Ganti (beli baru); selain itu Perbaiki."""
    if kondisi == "Rusak Berat" and harga_baru and est_biaya_perbaikan > batas_ganti * harga_baru:
        return "Ganti", int(harga_baru)
    return "Perbaiki", int(est_biaya_perbaikan)


def greedy_anggaran(daftar, pagu):
    """daftar sudah urut ranking SAW; tiap item punya 'biaya'.
    Ambil dari ranking teratas selama sisa anggaran mencukupi (item yang terlalu mahal dilewati)."""
    sisa, hasil = int(pagu), []
    for item in daftar:
        if item["biaya"] <= sisa:
            sisa -= item["biaya"]
            hasil.append({**item, "status": "Dikerjakan"})
        else:
            hasil.append({**item, "status": "Ditunda"})
    return hasil, int(pagu) - sisa
