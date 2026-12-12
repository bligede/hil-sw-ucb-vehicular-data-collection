# -*- coding: utf-8 -*-
"""Kelas A.2 per skenario (gabungan rekaman sapuan yang dipakai untuk kuota) dan pilihan arm SW-UCB.

Aturan A.2 sama dengan tools/olah_a2_titik.py (reward = r baris UPD, bootstrap 10.000 ulangan,
unit contact window, benih 20261205, KUAT bila arm terbaik Arm 1 atau setara Arm 1).
Dua himpunan keputusan:
  semua : semua keputusan yang paket pertamanya tercatat sebelum gateway berhenti (cara olah_a2_titik.py)
  sah   : hanya keputusan berstatus sah menurut tools/kuota_gps.py (--keputusan), cara kuota baku

Pemakaian: python -I tools/a2_skenario.py data/lapangan/A2_SKENARIO_1212
Folder itu berisi kep_<ID>.csv dari: python -I tools/kuota_gps.py FOLDER ID GPX VMIN VMAX --keputusan kep_<ID>.csv
(L05_SWU_1210_1_lanjut dengan GGLOB=L05_SWU_1210_1_sambung). Hasil: A2_SKENARIO_1212.json di folder yang sama.
"""
import csv, json, random, re, sys

B, BENIH = 10000, 20261205
R = "D:/Wahyu/TESIS/firmware/data/lapangan/"
K = sys.argv[1]  # folder berkas kep_*.csv


def baca_gw(f):
    s = []
    for x in csv.reader(open(f, encoding="utf-8", errors="replace")):
        if x and x[0] == "DATA" and len(x) >= 9:
            s.append(int(x[3]))
        elif x and x[0] == "ACK" and len(x) >= 5:
            s.append(int(x[4]))
    return max(s) if s else float("inf")


def baca_node(f):
    kep, win, tx = [], 0, []
    for b in open(f, encoding="utf-8", errors="replace"):
        b = b.strip()
        if b.startswith("CONTACT_WINDOW masuk"):
            win += 1; continue
        m = re.match(r"TX seq=(\d+) arm=(\d)", b)
        if m:
            tx.append(int(m.group(1))); continue
        m = re.match(r"UPD,t=(\d+),arm=(\d),r=(-?[\d.]+)", b)
        if m:
            kep.append(dict(t=int(m.group(1)), arm=int(m.group(2)), r=float(m.group(3)), win=win, tx=tx)); tx = []
    return kep


def baca_kep(id_):
    return {int(r["seq"]): r["status"] for r in csv.DictReader(open(K + "/kep_" + id_ + ".csv", encoding="utf-8"))}


def kelas(bagian, himpunan):
    per_win, n_win = {}, 0
    for i, (tgl, id_, gw) in enumerate(bagian):
        smaks = baca_gw(R + tgl + "/" + gw)
        st = baca_kep(id_)
        for k in baca_node(R + tgl + "/" + id_ + "_node.txt"):
            if not k["tx"] or min(k["tx"]) > smaks:
                continue
            if himpunan == "sah" and st.get(k["tx"][-1]) != "sah":
                continue
            per_win.setdefault((i, k["win"]), {a: [] for a in (1, 2, 3, 4)})[k["arm"]].append(k["r"])
    wins = sorted(per_win)
    n = {a: sum(len(per_win[w][a]) for w in wins) for a in (1, 2, 3, 4)}
    rata = {a: (sum(sum(per_win[w][a]) for w in wins) / n[a]) if n[a] else None for a in (1, 2, 3, 4)}
    ada = [a for a in (1, 2, 3, 4) if n[a]]
    tb = max(ada, key=lambda a: rata[a])
    jum = {w: {a: (sum(per_win[w][a]), len(per_win[w][a])) for a in ada} for w in wins}
    rng = random.Random(BENIH)
    sel = {a: [] for a in ada if a != tb}
    for _ in range(B):
        tot = {a: [0.0, 0] for a in ada}
        for w in (rng.choice(wins) for _ in wins):
            for a in ada:
                tot[a][0] += jum[w][a][0]; tot[a][1] += jum[w][a][1]
        if not tot[tb][1]:
            continue
        mt = tot[tb][0] / tot[tb][1]
        for a in sel:
            if tot[a][1]:
                sel[a].append(mt - tot[a][0] / tot[a][1])
    ci = {}
    for a, v in sel.items():
        v.sort()
        ci[a] = (v[int(0.025 * len(v))], v[int(0.975 * len(v)) - 1]) if len(v) >= 100 else None
    setara = [a for a, c in ci.items() if c and c[0] <= 0 <= c[1]]
    return dict(keputusan=sum(n.values()), window=len(wins), n=n, rata=rata, terbaik=tb, ci=ci, setara=setara,
                kelas="KUAT" if tb == 1 or 1 in setara else "LEMAH")


SKEN = {
    "K05": [("1211", "K05_SWP_1211_1", "K05_SWP_1211_1_gabungan_gateway.csv")],
    "K15": [("1211", "K15_SWP_1211_1", "K15_SWP_1211_1_gateway.csv")],
    "K30": [("1209", "K30_SWP_1209_1", "K30_SWP_1209_1_gabungan_gateway.csv"),
            ("1211", "K30_SWP_1211_1", "K30_SWP_1211_1_gateway.csv")],
    "L05": [("1208", "L05_SWP_1208_1", "L05_SWP_1208_1_gateway.csv"),
            ("1211", "L05_SWP_1211_1", "L05_SWP_1211_1_gateway.csv")],
    "L15": [("1208", "L15_SWP_1208_1", "L15_SWP_1208_1_gateway.csv")],
    "L30": [("1208", "L30_SWP_1208_1", "L30_SWP_1208_1_gateway.csv"),
            ("1209", "L30_SWP_1209_1", "L30_SWP_1209_1_gateway.csv")],
}
hasil = {}
for s, bg in SKEN.items():
    hasil[s] = {}
    for h in ("sah", "semua"):
        x = kelas(bg, h)
        hasil[s][h] = x
        ci = "; ".join("%d:[%+.3f,%+.3f]" % (a, c[0], c[1]) for a, c in sorted(x["ci"].items()) if c)
        print("%s %-5s kep %3d win %2d n %s rata %s terbaik %d setara %s %s | %s" % (
            s, h, x["keputusan"], x["window"], [x["n"][a] for a in (1, 2, 3, 4)],
            ["%.3f" % x["rata"][a] for a in (1, 2, 3, 4)], x["terbaik"], x["setara"], x["kelas"], ci))

# SW-UCB L: arm pada keputusan sah, fase peralihan = 50 keputusan pertama skenario (t agen)
SWU = [("L05", "L05_SWU_1210_1", 0), ("L15", "L15_SWU_1210_1", 333), ("L30", "L30_SWU_1210_1", 628),
       ("L30 sambungan", "L30_SWU_1210_1_lanjut", None), ("L05 sambungan", "L05_SWU_1210_1_lanjut", 1067)]
hasil["swucb"] = {}
for nama, id_, t0 in SWU:
    rows = list(csv.DictReader(open(K + "/kep_" + id_ + ".csv", encoding="utf-8")))
    ts = [int(r["t"]) for r in rows]
    sah = [r for r in rows if r["status"] == "sah"]
    tunak = [r for r in sah if t0 is not None and int(r["t"]) >= t0 + 50]
    hit = lambda L: [sum(1 for r in L if r["arm"] == str(a)) for a in (1, 2, 3, 4)]
    hasil["swucb"][nama] = dict(id=id_, t=(min(ts), max(ts)), t_awal_skenario=t0, sah=hit(sah), tunak_sah=hit(tunak))
    print("SWU %-14s t %4d-%4d awal skenario %s  sah %s (n %d)  tunak sah %s (n %d)" % (
        nama, min(ts), max(ts), t0, hit(sah), len(sah), hit(tunak), len(tunak)))
json.dump(hasil, open(K + "/A2_SKENARIO_1212.json", "w", encoding="utf-8"), indent=1, default=str)
