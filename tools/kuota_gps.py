# -*- coding: utf-8 -*-
"""Hitung keputusan sah per rekaman (sapuan dan SW-UCB): keputusan node (UPD) -> seq TX -> jam PC -> kecepatan GPS.

Cara baku (MODE=lalu, disepakati 11 Des 2026; dipakai untuk semua rekaman):
- satu lintasan = satu kali motor melewati node menurut GPS;
- kecepatan lintasan = rata-rata GPS pada ruas +-RUAS m dari node (baku 100 m, patok tempat pengemudi wajib
  sudah di kecepatan target);
- yang dihitung = keputusan node (baris UPD di log node, sama dengan hitungan laptop N);
- ruas yang GPS-nya berlubang lebih dari 5 s tidak punya kecepatan dan tidak dihitung;
- keputusan yang seq-nya jatuh di celah rekaman gateway tidak dihitung.
MODE lain (lintasan, kontak, per keputusan) hanya untuk pembanding.

Pemakaian: python -I tools/kuota_gps.py FOLDER ID GPX[|GPX2...] VMIN VMAX [--csv keluar.csv] [--keputusan kep.csv]
  env GGLOB: pola berkas gateway (baku ID*), RUAS: setengah panjang ruas (baku 100)
"""
import bisect, csv, glob, math, os, re, sys, datetime as dt
import xml.etree.ElementTree as ET

folder, ID, gpx, vmin, vmax = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
keluar = sys.argv[sys.argv.index("--csv") + 1] if "--csv" in sys.argv else None
# berkas *_gabungan_gateway.csv (dibuat untuk A.2) tidak ikut: isinya salinan bagian lain dan menggeser offset jam
# --keputusan berkas.csv: satu baris per keputusan node (t agen, seq, arm, status); tidak mengubah hitungan
keluar_kep = sys.argv[sys.argv.index("--keputusan") + 1] if "--keputusan" in sys.argv else None
JEDA = 20.0

# 1. gateway: seq->ts dan cakupan per bagian
pts = {}
cakupan = []
offs = []
bag = []  # per berkas gateway: (nama, offset jam berkas atau None, [(seq, ts_ms)])
for g in sorted(g for g in glob.glob(os.path.join(folder, os.environ.get("GGLOB", ID + "*") + "_gateway.csv")) if "_gabungan_" not in g):
    rows = [r for r in csv.reader(open(g, encoding="utf-8", errors="replace")) if r]
    D = [(int(r[3]), int(r[1])) for r in rows if r[0] == "DATA" and len(r) > 3 and r[1].isdigit() and r[3].isdigit()]
    if not D:
        continue
    offs_g = []
    cakupan.append((min(s for s, _ in D), max(s for s, _ in D), os.path.basename(g)))
    # offset jam: pantau "kontak N mulai" vs DATA pertama kontak N
    p = g[:-4] + "_pantau.txt"
    if os.path.exists(p):
        kont = []
        Ds = [r for r in rows if r[0] == "DATA" and len(r) > 3 and r[1].isdigit()]
        cur = [Ds[0]]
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
    bag.append((os.path.basename(g), min(offs_g) if offs_g else None, D))
# offset jam per kelompok berkas (perbaikan 12 Des 2026): ts_ms gateway mulai dari nol lagi sesudah gateway
# dimatikan-dinyalakan, sehingga berkas dari boot gateway berbeda punya offset berbeda jauh. Offset berkas yang
# berselisih <= KLUSTER s dianggap satu boot dan memakai min offset kelompoknya (sama dengan cara lama, min semua
# berkas, bila gateway tidak pernah reboot; hitungan rekaman lama tidak berubah).
KLUSTER = 30.0
ob = sorted(o for _, o, _ in bag if o is not None)
klas = []
for o in ob:
    if klas and o - klas[-1][-1] <= KLUSTER: klas[-1].append(o)
    else: klas.append([o])
def off_kel(o):
    return min(next(k for k in klas if o in k)) if o is not None else min(offs)
off = min(offs)
OFF_BERKAS = {}
for nm, o, D in bag:
    OFF_BERKAS[nm] = off_kel(o)
    for s, t in D:
        pts.setdefault(s, t / 1000 + OFF_BERKAS[nm])
S = sorted(pts)
T = [pts[s] for s in S]

def seq2pc(s):
    i = bisect.bisect_left(S, s)
    if i == 0: i = 1
    if i >= len(S): i = len(S) - 1
    s0, s1, t0, t1 = S[i-1], S[i], T[i-1], T[i]
    return t0 + (t1 - t0) * (s - s0) / (s1 - s0)

# 2. node: UPD -> seq TX terakhir
dec = []
last = None
for ln in open(os.path.join(folder, ID + "_node.txt"), encoding="utf-8", errors="replace"):
    m = re.match(r"TX seq=(\d+) arm=(\d)", ln)
    if m:
        last = int(m.group(1)); continue
    m = re.match(r"UPD,t=(\d+),arm=(\d)", ln)
    if m and last is not None:
        dec.append((last, int(m.group(2)), int(m.group(1))))

# 3. GPS
ns = {"g": "http://www.topografix.com/GPX/1/1"}
# GPX boleh lebih dari satu berkas, dipisah "|" (mis. rekaman HP terputus di tengah skenario, 12 Des 2026)
G = []
for gx in gpx.split("|"):
    for p in ET.parse(gx).getroot().iter():
        if p.tag.endswith("trkpt"):
            tt = [c for c in p if c.tag.endswith("time")]
            if not tt: continue
            t = dt.datetime.strptime(tt[0].text[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp()
            G.append((t, float(p.get("lat")), float(p.get("lon"))))
G.sort()
lat0, lon0 = G[0][1], G[0][2]
X = [((lo - lon0) * 111320 * math.cos(math.radians(lat0)), (la - lat0) * 110540) for _, la, lo in G]
mx = sum(x for x, _ in X) / len(X); my = sum(y for _, y in X) / len(X)
sxx = sum((x - mx) ** 2 for x, _ in X); syy = sum((y - my) ** 2 for _, y in X); sxy = sum((x - mx) * (y - my) for x, y in X)
ang = 0.5 * math.atan2(2 * sxy, sxx - syy)
sv = [(x - mx) * math.cos(ang) + (y - my) * math.sin(ang) for x, y in X]
GT = [t for t, _, _ in G]

def s_at(t):
    i = bisect.bisect_left(GT, t)
    if i <= 0 or i >= len(GT): return None
    if GT[i] - GT[i-1] > 5: return None
    return sv[i-1] + (sv[i] - sv[i-1]) * (t - GT[i-1]) / (GT[i] - GT[i-1])

# 4. kelompokkan per lintasan
rec = []
for s, a, tg in dec:
    tpc = seq2pc(s)
    tercatat = any(lo <= s <= hi for lo, hi, _ in cakupan)
    rec.append([s, a, tpc, tercatat, tg])
status = {}
lin = []
for r in rec:
    if lin and r[2] - lin[-1][-1][2] <= JEDA:
        lin[-1].append(r)
    else:
        lin.append([r])
tot = {"semua": 0, "tercatat": 0, "sah": 0, "lambat": 0, "cepat": 0, "tanpa_gps": 0, "diam": 0}
# keputusan saat motor diam tidak sah (aturan lapangan); diperiksa pada MODE lalu, ambang baku 1 km/jam
DIAM_KMJ = float(os.environ.get("DIAM_KMJ", "1.0"))
DIAM_CEK = os.environ.get("MODE", "lalu") == "lalu"
baris = []
HW = float(os.environ.get("HW", "3"))  # kecepatan lokal tiap keputusan: perpindahan sumbu jalan dalam +-HW s
def v_at(t):
    a, b = s_at(t - HW), s_at(t + HW)
    return None if a is None or b is None else abs(b - a) / (2 * HW) * 3.6
NLAT, NLON = -8.79358265, 115.1723633
_nx, _ny = (NLON - lon0) * 111320 * math.cos(math.radians(lat0)), (NLAT - lat0) * 110540
SNODE = (_nx - mx) * math.cos(ang) + (_ny - my) * math.sin(ang)
if os.environ.get("MODE", "lalu") == "lalu":
    # lintasan = satu kali lalu melewati node menurut GPS; kecepatan = rata-rata pada ruas +-RUAS m dari node
    # (ruas tempat pengemudi wajib di kecepatan target, patok 100 m); ruas yang GPS-nya berlubang > 5 s: tanpa kecepatan
    RU = float(os.environ.get("RUAS", "100"))
    d = [s - SNODE for s in sv]
    LL = []
    i = 0; n = len(d)
    while i < n - 1:
        if abs(d[i]) >= RU and abs(d[i+1]) < RU or (abs(d[i]) >= RU and abs(d[i+1]) >= RU and (d[i] < 0) != (d[i+1] < 0)):
            j = i + 1
            while j < n and abs(d[j]) < RU: j += 1
            if j >= n: break
            if (d[i] < 0) != (d[j] < 0):
                t0, t1 = GT[i], GT[j]
                lub = any(GT[k+1] - GT[k] > 5 for k in range(i, j))
                LL.append((t0, t1, None if lub else abs(sv[j] - sv[i]) / (t1 - t0) * 3.6))
            i = j
        else:
            i += 1
    lin2 = [[] for _ in LL]
    mids = [(LL[k][1] + LL[k+1][0]) / 2 for k in range(len(LL) - 1)]
    diluar = []  # keputusan jauh di luar rentang lintasan GPS (lebih dari 120 s): tanpa kecepatan
    for r in rec:
        if not LL or r[2] < LL[0][0] - 120 or r[2] > LL[-1][1] + 120:
            diluar.append(r); continue
        lin2[bisect.bisect_left(mids, r[2])].append(r)
    lin = [(L, LL[k][2]) for k, L in enumerate(lin2) if L] + ([(diluar, None)] if diluar else [])
if os.environ.get("MODE", "lalu") == "kontak":
    # cara SOP (olah_lintasan_gps.py): lintasan = kontak gateway (DATA dengan jeda <= 20 s), kecepatan = |s_keluar - s_masuk| / lama
    # kontak; tambahan keputusan 9 Des: kontak yang GPS-nya berlubang (> 5 s) tidak dihitung
    KT = []
    for g in sorted(g for g in glob.glob(os.path.join(folder, os.environ.get("GGLOB", ID + "*") + "_gateway.csv")) if "_gabungan_" not in g):
        Dt = sorted(int(r[1]) / 1000 + OFF_BERKAS.get(os.path.basename(g), off) for r in csv.reader(open(g, encoding="utf-8", errors="replace"))
                    if r and r[0] == "DATA" and len(r) > 3 and r[1].isdigit())
        if not Dt: continue
        cur = [Dt[0]]
        for t in Dt[1:]:
            if t - cur[-1] > JEDA: KT.append((cur[0], cur[-1])); cur = []
            cur.append(t)
        KT.append((cur[0], cur[-1]))
    KT.sort()
    def v_kontak(t0, t1):
        i0 = bisect.bisect_left(GT, t0); i1 = bisect.bisect_right(GT, t1)
        if i0 <= 0 or i1 >= len(GT): return None
        if max(GT[j+1] - GT[j] for j in range(i0 - 1, i1)) > 5: return None
        a, b = s_at(t0), s_at(t1)
        return None if a is None or b is None or t1 - t0 <= 0 else abs(b - a) / (t1 - t0) * 3.6
    lin = [[] for _ in KT]; luar = []
    for r in rec:
        j = next((j for j, (a, b) in enumerate(KT) if a - 2 <= r[2] <= b + 2), None)
        (luar if j is None else lin[j]).append(r)
    VK = [v_kontak(a, b) for a, b in KT]
    lin = [(L, v) for L, v in zip(lin, VK) if L]
    if luar: print("keputusan di luar kontak gateway (tidak dihitung): %d" % len(luar)); tot["semua"] += len(luar)
for i, L in enumerate(lin, 1):
    if os.environ.get("MODE", "lalu") in ("kontak", "lalu"):
        L, vk = L
        vs = [vk] * len(L)
    elif os.environ.get("MODE", "lalu") == "lintasan":
        a, b = s_at(L[0][2]), s_at(L[-1][2]); dtl = L[-1][2] - L[0][2]
        vm = abs(b - a) / dtl * 3.6 if a is not None and b is not None and dtl > 5 else None
        vs = [vm] * len(L)
        if vm is None and os.environ.get("TUNGGAL") == "lokal":  # keputusan tunggal: kecepatan GPS +-HW s
            vs = [v_at(r[2]) for r in L]
    else:
        vs = [v_at(r[2]) for r in L]
    n = len(L); nt = sum(1 for r in L if r[3])
    ns = nl = nc = ng = 0
    for r, v in zip(L, vs):
        tot["semua"] += 1
        if not r[3]: status[id(r)] = (i, "tidak_tercatat"); continue
        tot["tercatat"] += 1
        if v is None: tot["tanpa_gps"] += 1; ng += 1; status[id(r)] = (i, "tanpa_gps")
        elif DIAM_CEK and (lambda w: w is not None and w < DIAM_KMJ)(v_at(r[2])):
            tot["diam"] += 1; nl += 1; status[id(r)] = (i, "diam")  # motor diam saat keputusan (GPS +-HW s di bawah DIAM_KMJ): tidak sah
        elif vmin <= v <= vmax: tot["sah"] += 1; ns += 1; status[id(r)] = (i, "sah")
        elif v < vmin: tot["lambat"] += 1; nl += 1; status[id(r)] = (i, "lambat")
        else: tot["cepat"] += 1; nc += 1; status[id(r)] = (i, "cepat")
    vv = [v for v in vs if v is not None]
    jam = dt.datetime.fromtimestamp(L[0][2]).strftime("%H:%M:%S")
    rng = "-" if not vv else "%.1f-%.1f" % (min(vv), max(vv))
    baris.append((i, jam, n, nt, rng, ns, nl, nc, ng))
    print("%3d %s keputusan %2d tercatat %2d  v=%-11s sah %2d lambat %2d cepat %2d tanpaGPS %d" % baris[-1])
NLAT, NLON = -8.79358265, 115.1723633
nx, ny = (NLON - lon0) * 111320 * math.cos(math.radians(lat0)), (NLAT - lat0) * 110540
snode = (nx - mx) * math.cos(ang) + (ny - my) * math.sin(ang)
dd = sorted(abs(s_at(r[2]) - snode) for r in rec if s_at(r[2]) is not None)
if dd: print("jarak sepanjang jalan dari node saat keputusan: median %.0f m, p90 %.0f m, maks %.0f m" % (dd[len(dd)//2], dd[int(len(dd)*0.9)], dd[-1]))
print("offset jam gateway->PC %.2f s; bagian:" % off, [c[2] for c in cakupan])
if len(klas) > 1:
    print("gateway reboot terdeteksi: %d kelompok offset;" % len(klas), {nm: round(o, 2) for nm, o in OFF_BERKAS.items()})
print("JUMLAH: keputusan %(semua)d, tercatat gateway %(tercatat)d, SAH %(sah)d, lambat %(lambat)d, cepat %(cepat)d, tanpa GPS %(tanpa_gps)d, diam %(diam)d" % tot)
if keluar:
    with open(keluar, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["lintasan", "jam_mulai", "keputusan", "tercatat_gateway", "v_kmj_rentang", "sah", "lambat", "cepat", "tanpa_gps"]); w.writerows(baris)
if keluar_kep:
    with open(keluar_kep, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["t", "seq", "arm", "lintasan", "status"])
        for r in rec:
            li, stt = status.get(id(r), ("-", "di_luar"))
            w.writerow([r[4], r[0], r[1], li, stt])
