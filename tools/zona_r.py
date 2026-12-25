# -*- coding: utf-8 -*-
"""R terukur per skenario (Tabel 4.7): setengah panjang zona kontak dari jejak GPS kendaraan.

Aturan (ditulis sebelum menghitung, 19 Des 2026):
- Rekaman dan berkas keputusan sama dengan tools/uji_hipotesis.py (sapuan dan SW-UCB per skenario).
- Unit = lintasan yang memuat sedikitnya satu keputusan sah menurut berkas keputusan (kolom "Lin." Tabel 5.4).
- Paket lintasan = seluruh TX seq node pada keputusan lintasan itu (semua status), yang diterima gateway.
- Jam paket: ts_ms gateway + offset jam gateway->PC per kelompok boot, cara yang sama dengan tools/kuota_gps.py.
- Posisi: GPX HP pada hari itu (tanpa GPX node), diproyeksikan ke sumbu jalan (komponen utama titik GPS hari itu);
  titik node -8.79358265, 115.1723633 (sama dengan kuota_gps.py). Titik GPS berjarak > 5 s: posisi tidak ada.
- Batas zona = posisi paket pertama dan paket terakhir yang diterima pada lintasan itu.
  jarak masuk = jarak sebelum node (searah gerak), jarak keluar = jarak sesudah node (negatif bila belum melewati node).
  panjang zona = |s_keluar - s_masuk|, R lintasan = panjang / 2, lama kontak = jam paket terakhir - jam paket pertama.
- REVISI sesudah hitungan pertama (19 Des 2026): 7 lintasan berlama kontak > 240 s dengan kecepatan rata-rata
  0,5-2 km/jam menunjukkan motor berhenti atau berbalik di dalam zona, sehingga paket pertama dan terakhir bisa
  berdekatan (contoh R 7 m pada lama 199 s). Batas zona diganti menjadi selubung: jarak masuk = posisi terjauh sebelum
  node, jarak keluar = posisi terjauh sesudah node, dari semua paket diterima yang punya posisi GPS; arah gerak dari
  GPS +-3 s di sekitar paket yang paling dekat dengan node. Hasil aturan awal tetap disimpan (kunci "awal") sebagai
  pembanding.
- R skenario = median R lintasan; dilaporkan juga P10-P90, median jarak masuk dan keluar, median lama kontak.
- Lintasan tanpa posisi GPS di salah satu batas tidak dihitung dan jumlahnya dilaporkan.
- Pelengkap (bukan bagian aturan R): taksiran jarak lateral d = jarak tegak lurus titik node ke median posisi tegak
  lurus titik GPS dalam +-30 m sepanjang jalan dari node. Ketelitian GPS HP beberapa meter, jadi angka ini taksiran.

Pemakaian: python -I tools/zona_r.py FOLDER_KELUAR
"""
import bisect, csv, glob, json, math, os, re, statistics as st, sys
import datetime as dt
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding="utf-8")
R = "D:/Wahyu/TESIS/firmware/data/lapangan/"
A2 = R + "A2_SKENARIO_1212/"
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
JEDA, KLUSTER = 20.0, 30.0
NLAT, NLON = -8.79358265, 115.1723633

SAPUAN = {
    "K05": [("1211", "K05_SWP_1211_1")],
    "K15": [("1211", "K15_SWP_1211_1")],
    "K30": [("1209", "K30_SWP_1209_1"), ("1211", "K30_SWP_1211_1")],
    "L05": [("1208", "L05_SWP_1208_1"), ("1211", "L05_SWP_1211_1")],
    "L15": [("1208", "L15_SWP_1208_1")],
    "L30": [("1208", "L30_SWP_1208_1"), ("1209", "L30_SWP_1209_1")],
}
SWUCB = {
    "K05": [("1212", "K05_SWU_1212_1", R + "1212/KEP_K05_SWU_1212_1.csv")],
    "K30": [("1212", "K30_SWU_1212_1", R + "1212/KEP_K30_SWU_1212_1.csv"),
            ("1212", "K30_SWU_1212_1_lanjut", R + "1212/KEP_K30_SWU_1212_1_lanjut.csv")],
    "K15": [("1212", "K15_SWU_1212_1", R + "1212/KEP_K15_SWU_1212_1.csv")],
    "L05": [("1210", "L05_SWU_1210_1", A2 + "kep_L05_SWU_1210_1.csv"),
            ("1210", "L05_SWU_1210_1_lanjut", A2 + "kep_L05_SWU_1210_1_lanjut.csv")],
    "L15": [("1210", "L15_SWU_1210_1", A2 + "kep_L15_SWU_1210_1.csv")],
    "L30": [("1210", "L30_SWU_1210_1", A2 + "kep_L30_SWU_1210_1.csv"),
            ("1210", "L30_SWU_1210_1_lanjut", A2 + "kep_L30_SWU_1210_1_lanjut.csv")],
}
GGLOB = {"L05_SWU_1210_1_lanjut": "L05_SWU_1210_1_sambung", "L30_SWU_1210_1_lanjut": "L30_SWU_1210_1_lanjut*"}


def jam_paket(tgl, id_):
    """seq -> jam PC (detik epoch), cara offset kuota_gps.py (per kelompok boot gateway)."""
    pola = R + tgl + "/" + GGLOB.get(id_, id_ + "*") + "_gateway.csv"
    bag, offs = [], []
    for g in sorted(x for x in glob.glob(pola) if "_gabungan_" not in x):
        rows = [r for r in csv.reader(open(g, encoding="utf-8", errors="replace")) if r]
        Ds = [r for r in rows if r[0] == "DATA" and len(r) > 3 and r[1].isdigit() and r[3].isdigit()]
        if not Ds:
            continue
        offs_g = []
        p = g[:-4] + "_pantau.txt"
        if os.path.exists(p):
            kont, cur = [], [Ds[0]]
            for r in Ds[1:]:
                if int(r[1]) - int(cur[-1][1]) > JEDA * 1000:
                    kont.append(cur); cur = []
                cur.append(r)
            kont.append(cur)
            for ln in open(p, encoding="utf-8", errors="replace"):
                m = re.match(r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) kontak (\d+) mulai", ln)
                if m and int(m.group(2)) <= len(kont):
                    pc = dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S").timestamp()
                    offs_g.append(pc - int(kont[int(m.group(2)) - 1][0][1]) / 1000)
        offs += offs_g
        bag.append((min(offs_g) if offs_g else None, [(int(r[3]), int(r[1])) for r in Ds]))
    klas = []
    for o in sorted(o for o, _ in bag if o is not None):
        if klas and o - klas[-1][-1] <= KLUSTER:
            klas[-1].append(o)
        else:
            klas.append([o])
    pts = {}
    for o, D in bag:
        of = min(next(k for k in klas if o in k)) if o is not None else min(offs)
        for s, t in D:
            pts.setdefault(s, t / 1000 + of)
    return pts


def gps_hari(tgl):
    G = []
    for gx in glob.glob(R + tgl + "/*.gpx"):
        if "node" in os.path.basename(gx).lower():
            continue
        for p in ET.parse(gx).getroot().iter():
            if p.tag.endswith("trkpt"):
                tt = [c for c in p if c.tag.endswith("time")]
                if not tt:
                    continue
                t = dt.datetime.strptime(tt[0].text[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp()
                G.append((t, float(p.get("lat")), float(p.get("lon"))))
    G.sort()
    lat0, lon0 = NLAT, NLON
    X = [((lo - lon0) * 111320 * math.cos(math.radians(lat0)), (la - lat0) * 110540) for _, la, lo in G]
    mx = sum(x for x, _ in X) / len(X); my = sum(y for _, y in X) / len(X)
    sxx = sum((x - mx) ** 2 for x, _ in X); syy = sum((y - my) ** 2 for _, y in X)
    sxy = sum((x - mx) * (y - my) for x, y in X)
    ang = 0.5 * math.atan2(2 * sxy, sxx - syy)
    c, s_ = math.cos(ang), math.sin(ang)
    sv = [(x - mx) * c + (y - my) * s_ for x, y in X]          # sepanjang jalan
    pv = [-(x - mx) * s_ + (y - my) * c for x, y in X]         # tegak lurus
    snode = (0 - mx) * c + (0 - my) * s_
    pnode = -(0 - mx) * s_ + (0 - my) * c
    GT = [t for t, _, _ in G]

    def s_at(t):
        i = bisect.bisect_left(GT, t)
        if i <= 0 or i >= len(GT) or GT[i] - GT[i - 1] > 5:
            return None
        return sv[i - 1] + (sv[i] - sv[i - 1]) * (t - GT[i - 1]) / (GT[i] - GT[i - 1])
    dekat = [p for s, p in zip(sv, pv) if abs(s - snode) <= 30]
    d_lat = abs(pnode - st.median(dekat)) if dekat else None
    return s_at, snode, d_lat, len(G)


def lintasan(tgl, id_, fkep):
    """{lintasan: dict(sah=bool, seq=[...])} dari log node dan berkas keputusan."""
    kep = {int(r["seq"]): r for r in csv.DictReader(open(fkep, encoding="utf-8"))}
    L, tx = {}, []
    for b in open(R + tgl + "/" + id_ + "_node.txt", encoding="utf-8", errors="replace"):
        m = re.match(r"TX seq=(\d+) arm=(\d)", b)
        if m:
            tx.append(int(m.group(1))); continue
        if re.match(r"UPD,t=(\d+),arm=(\d)", b):
            r = kep.get(tx[-1]) if tx else None
            if r and r["lintasan"] not in ("-", ""):
                x = L.setdefault(int(r["lintasan"]), dict(sah=False, seq=[]))
                x["seq"] += tx
                x["sah"] |= r["status"] == "sah"
            tx = []
    return L


def pct(v, q):
    v = sorted(v)
    k = (len(v) - 1) * q
    f = math.floor(k)
    return v[f] if f + 1 >= len(v) else v[f] + (v[f + 1] - v[f]) * (k - f)


def ringkas(rows):
    if not rows:
        return None
    Rv = [r["R"] for r in rows]
    return dict(n=len(rows), R_median=st.median(Rv), R_p10=pct(Rv, 0.1), R_p90=pct(Rv, 0.9),
                R_min=min(Rv), R_maks=max(Rv),
                masuk_median=st.median(r["masuk"] for r in rows), keluar_median=st.median(r["keluar"] for r in rows),
                panjang_median=st.median(r["panjang"] for r in rows),
                lama_median=st.median(r["lama"] for r in rows), lama_min=min(r["lama"] for r in rows),
                lama_maks=max(r["lama"] for r in rows),
                lama_lebih_240=sum(1 for r in rows if r["lama"] > 240),
                v_median=st.median(r["v"] for r in rows if r["v"] is not None),
                awal=dict(R_median=st.median(r["R_awal"] for r in rows),
                          masuk_median=st.median(r["masuk_awal"] for r in rows),
                          keluar_median=st.median(r["keluar_awal"] for r in rows)))


GPS = {}
hasil, semua_baris, teks = {}, [], []
for skn in ["K05", "K15", "K30", "L05", "L15", "L30"]:
    hasil[skn] = {}
    for jenis, daftar in (("sapuan", [(t, i, A2 + "kep_" + i + ".csv") for t, i in SAPUAN[skn]]), ("swucb", SWUCB[skn])):
        rows, tanpa = [], 0
        for tgl, id_, fkep in daftar:
            if tgl not in GPS:
                GPS[tgl] = gps_hari(tgl)
            s_at, snode, _, _ = GPS[tgl]
            pts = jam_paket(tgl, id_)
            for lin, x in sorted(lintasan(tgl, id_, fkep).items()):
                if not x["sah"]:
                    continue
                tt = sorted(pts[s] for s in x["seq"] if s in pts)
                if not tt:
                    tanpa += 1; continue
                a, b = s_at(tt[0]), s_at(tt[-1])
                if a is None or b is None:
                    tanpa += 1; continue
                pos = [(t, s_at(t)) for t in tt]
                pos = [(t, s) for t, s in pos if s is not None]
                t_dekat = min(pos, key=lambda q: abs(q[1] - snode))[0]
                u, w = s_at(t_dekat - 3), s_at(t_dekat + 3)
                arah = (1 if w >= u else -1) if u is not None and w is not None and w != u else (1 if b >= a else -1)
                masuk = max((snode - s) * arah for _, s in pos)
                keluar = max((s - snode) * arah for _, s in pos)
                lama = tt[-1] - tt[0]
                panjang = masuk + keluar
                arah0 = 1 if b >= a else -1
                r = dict(skenario=skn, jenis=jenis, rekaman=id_, lintasan=lin, masuk=masuk,
                         keluar=keluar, panjang=panjang, R=panjang / 2, lama=lama,
                         v=abs(b - a) / lama * 3.6 if lama > 0 else None,
                         paket_kirim=len(x["seq"]), paket_terima=len(tt),
                         R_awal=abs(b - a) / 2, masuk_awal=(snode - a) * arah0, keluar_awal=(b - snode) * arah0)
                rows.append(r)
        semua_baris += rows
        hasil[skn][jenis] = dict(ringkas=ringkas(rows), tanpa_gps=tanpa)
    gab = [r for r in semua_baris if r["skenario"] == skn]
    hasil[skn]["gabungan"] = dict(ringkas=ringkas(gab),
                                  tanpa_gps=hasil[skn]["sapuan"]["tanpa_gps"] + hasil[skn]["swucb"]["tanpa_gps"])


def f(x, d=0):
    return ("%." + str(d) + "f") % x


teks.append("R TERUKUR PER SKENARIO (tools/zona_r.py, aturan di kepala skrip)")
teks.append("Satuan meter dan detik. R = setengah panjang zona; batas zona = posisi terjauh sebelum dan sesudah node dari paket yang diterima gateway (selubung).")
teks.append("")
teks.append("%-4s %-9s %4s %6s %13s %7s %7s %7s %6s %13s %6s %5s" % (
    "Sk", "Rekaman", "Lin", "R med", "R P10-P90", "masuk", "keluar", "panjang", "lama", "lama min-maks", "v", "tGPS"))
for skn in hasil:
    for jenis in ("sapuan", "swucb", "gabungan"):
        h = hasil[skn][jenis]; q = h["ringkas"]
        if q is None:
            teks.append("%-4s %-9s tidak ada lintasan dengan posisi GPS (tanpa GPS %d)" % (skn, jenis, h["tanpa_gps"])); continue
        teks.append("%-4s %-9s %4d %6s %13s %7s %7s %7s %6s %13s %6s %5d" % (
            skn, jenis, q["n"], f(q["R_median"]), f(q["R_p10"]) + "-" + f(q["R_p90"]), f(q["masuk_median"]),
            f(q["keluar_median"]), f(q["panjang_median"]), f(q["lama_median"]),
            f(q["lama_min"]) + "-" + f(q["lama_maks"]), f(q["v_median"], 1), h["tanpa_gps"]))
teks.append("")
teks.append("Pembanding aturan awal (paket pertama sampai paket terakhir) dan lintasan berlama kontak > 240 s")
for skn in hasil:
    for jenis in ("sapuan", "swucb", "gabungan"):
        q = hasil[skn][jenis]["ringkas"]
        if q:
            teks.append("  %-4s %-9s R awal %4s (masuk %4s, keluar %4s); lama > 240 s: %d lintasan" % (
                skn, jenis, f(q["awal"]["R_median"]), f(q["awal"]["masuk_median"]), f(q["awal"]["keluar_median"]),
                q["lama_lebih_240"]))
teks.append("")
teks.append("Pelengkap: taksiran jarak lateral d dari GPS (ketelitian GPS HP beberapa meter) dan jumlah titik GPS per hari")
for tgl, (_, _, d_lat, n) in sorted(GPS.items()):
    teks.append("  %s: d sekitar %s m, %d titik GPS" % (tgl, "-" if d_lat is None else f(d_lat, 1), n))
print("\n".join(teks))
open(os.path.join(OUT, "ZONA_R.txt"), "w", encoding="utf-8").write("\n".join(teks) + "\n")
json.dump(dict(hasil=hasil, d_lateral={k: v[2] for k, v in GPS.items()}), open(os.path.join(OUT, "ZONA_R.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
with open(os.path.join(OUT, "ZONA_R_lintasan.csv"), "w", newline="", encoding="utf-8") as fo:
    w = csv.DictWriter(fo, fieldnames=list(semua_baris[0].keys()))
    w.writeheader(); w.writerows(semua_baris)
