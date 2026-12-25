# -*- coding: utf-8 -*-
"""Uji H-Minor 1 dan H-Mayor (a) (Subbab 4.8.5), peragaan pergantian skenario di perangkat, dan lintasan terpotong.

Aturan (ditetapkan 18 Des 2026 SEBELUM angka dihitung; tidak diubah sesudah hasil terlihat):
A. Simulasi offline (Arahan 25 Nov 2026 B.2, Subbab 4.8.5)
   - Kumpulan reward tiap arm tiap skenario: nilai r baris UPD pada keputusan SAH rekaman sapuan, himpunan yang sama
     dengan kelas A.2 "sah" (tools/a2_skenario.py). Diperiksa: rata-rata per arm harus sama dengan A2_SKENARIO_1212.json.
   - Arm terbaik terukur = "terbaik" pada A2_SKENARIO_1212.json (himpunan sah), yaitu rata-rata reward tertinggi.
   - Pasangan UTAMA: satu-satunya skenario bertautan lemah (K30) dengan skenario bertautan kuat yang kecepatannya sama
     (L30), supaya yang berubah hanya kondisi tautan. Pasangan K30 dengan K05, K15, L05, L15 dihitung dengan cara yang
     sama sebagai PELENGKAP. Pasangan yang arm terbaiknya sama tidak diuji (syarat bunyi H-Minor 1).
   - Satu percobaan 500 keputusan, perubahan pada keputusan ke-251; reward = cuplikan acak dengan pengembalian dari
     kumpulan reward arm terpilih pada skenario yang berlaku. Kedua arah perubahan. Benih 1001-1200 (200 percobaan,
     benih laporan Tahap 0). SW-UCB xi 0,05, W 50 (SWUCBCepat, identik dengan firmware); UCB1 dengan xi 0,05; 0,1; 0,2; 0,5.
   - Perpindahan greedy dan dominasi dihitung persis seperti tools/prevalidasi_swucb.py jalankan_skenario().
     Percobaan gagal = 250 keputusan untuk median.
   - Bagian 1 terpenuhi bila median perpindahan greedy SW-UCB <= 30 keputusan.
   - Bagian 2 terpenuhi untuk satu nilai xi UCB1 bila uji tanda eksak dua sisi (pasangan seri dibuang, gagal = paling
     lambat) memberi p < 0,05 DAN SW-UCB lebih cepat pada lebih banyak pasangan.
   - H-Minor 1 didukung pada satu pasangan bila bagian 1 terpenuhi pada kedua arah dan bagian 2 terpenuhi pada kedua
     arah untuk keempat nilai xi. Bila sebagian saja, ditulis bagian mana yang terpenuhi.
B. Peragaan di perangkat: log gabungan 12 Des (SWU_K_1212_gabungan_node.txt, satu agen t 1..711). Arm greedy sesudah
   keputusan t = rata-rata r tertinggi pada window W = 50 (t-49..t), seri ke arm bernomor kecil. Perpindahan greedy
   pada pergantian di t0 = banyak keputusan dari t0 (bernilai 1) sampai keputusan pertama deret 10 keputusan berturut-
   turut yang arm greedy-nya = arm terbaik terukur skenario baru, di dalam keputusan skenario itu. Semua keputusan
   (sah atau tidak) dipakai, karena agen belajar dari semuanya. Konvergensi awal K05 dari t = 1 dilaporkan juga.
C. Lintasan terpotong (paragraf terakhir 4.8.5): per rekaman yang dipakai kuota, lintasan dihitung bila memuat sedikitnya
   satu keputusan sah; lintasan terpotong bila keputusan terakhirnya (urutan log, semua status) berakhir dengan ACK
   timeout (r = -1, sama dengan baris "ACK timeout" pada log node).
Pemakaian: python -I tools/uji_hminor1.py KELUAR_FOLDER
"""
import csv, json, math, os, random, re, statistics, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prevalidasi_swucb as pv  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
R = "D:/Wahyu/TESIS/firmware/data/lapangan/"
A2 = R + "A2_SKENARIO_1212/"
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
J = json.load(open(A2 + "A2_SKENARIO_1212.json", encoding="utf-8"))
SEEDS = range(1001, 1201)
KISI_XI = (0.05, 0.1, 0.2, 0.5)
LOG = []


def p(*a):
    s = " ".join(str(x) for x in a)
    print(s); LOG.append(s)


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


def baca_gw(f):
    s = []
    for x in csv.reader(open(f, encoding="utf-8", errors="replace")):
        if x and x[0] == "DATA" and len(x) >= 9:
            s.append(int(x[3]))
        elif x and x[0] == "ACK" and len(x) >= 5:
            s.append(int(x[4]))
    return max(s) if s else float("inf")


def baca_node(f):
    kep, tx = [], []
    for b in open(f, encoding="utf-8", errors="replace"):
        b = b.strip()
        m = re.match(r"TX seq=(\d+) arm=(\d)", b)
        if m:
            tx.append(int(m.group(1))); continue
        m = re.match(r"UPD,t=(\d+),arm=(\d),r=(-?[\d.]+)", b)
        if m:
            kep.append(dict(t=int(m.group(1)), arm=int(m.group(2)), r=float(m.group(3)), tx=tx)); tx = []
    return kep


def baca_kep(f):
    return {int(r["seq"]): r for r in csv.DictReader(open(f, encoding="utf-8"))}


# ---------------------------------------------------------------- A. kumpulan reward
KUMPUL, TERBAIK = {}, {}
for s, bg in SKEN.items():
    pool = {a: [] for a in (1, 2, 3, 4)}
    for tgl, id_, gw in bg:
        smaks = baca_gw(R + tgl + "/" + gw)
        st = baca_kep(A2 + "kep_" + id_ + ".csv")
        for k in baca_node(R + tgl + "/" + id_ + "_node.txt"):
            if not k["tx"] or min(k["tx"]) > smaks:
                continue
            r = st.get(k["tx"][-1])
            if r and r["status"] == "sah":
                pool[k["arm"]].append(k["r"])
    for a in (1, 2, 3, 4):
        acuan = J[s]["sah"]["rata"][str(a)]
        assert len(pool[a]) == J[s]["sah"]["n"][str(a)] and abs(statistics.mean(pool[a]) - acuan) < 1e-9, (s, a)
    KUMPUL[s], TERBAIK[s] = pool, J[s]["sah"]["terbaik"]
    p("%s kelas %-5s n %s rata %s terbaik Arm %d" % (s, J[s]["sah"]["kelas"], [len(pool[a]) for a in (1, 2, 3, 4)],
      ["%.3f" % statistics.mean(pool[a]) for a in (1, 2, 3, 4)], TERBAIK[s]))
p("Pemeriksaan: kumpulan reward sama dengan A2_SKENARIO_1212.json (n dan rata-rata).")
pv.sapuan_periksa()


def percobaan(agen, seed, s1, s2):
    rng = random.Random(seed)
    pilih, greedy = [], []
    for t in range(pv.N_ITER):
        s = s1 if t < pv.CHANGE_AT else s2
        a = agen.select()
        agen.update(a, rng.choice(KUMPUL[s][a + 1]))
        pilih.append(a); greedy.append(agen.greedy())
    target = TERBAIK[s2] - 1
    dom = grd = None
    for i in range(pv.CHANGE_AT, pv.N_ITER - pv.JENDELA_DOMINAN):
        if pilih[i:i + pv.JENDELA_DOMINAN].count(target) / pv.JENDELA_DOMINAN > pv.DOMINAN:
            dom = i - pv.CHANGE_AT; break
    for i in range(pv.CHANGE_AT, pv.N_ITER - pv.DERET_GREEDY + 1):
        if all(x == target for x in greedy[i:i + pv.DERET_GREEDY]):
            grd = i - pv.CHANGE_AT + 1; break
    return grd, dom


def uji_tanda(sw, uc):
    m = k = 0
    for a, b in zip(sw, uc):
        a_ = math.inf if a is None else a
        b_ = math.inf if b is None else b
        m += a_ < b_; k += a_ > b_
    n = m + k
    pv_ = min(1.0, 2 * sum(math.comb(n, i) for i in range(min(m, k) + 1)) / 2 ** n) if n else 1.0
    return m, len(sw) - n, k, pv_


SISA = pv.N_ITER - pv.CHANGE_AT
med = lambda L: statistics.median(x if x is not None else SISA for x in L)
HASIL = {}
p("\nA. Simulasi offline, 200 percobaan berpasangan (benih 1001-1200), gagal = 250 untuk median")
for kuat in ("L30", "K05", "K15", "L05", "L15"):
    peran = "UTAMA" if kuat == "L30" else "pelengkap"
    if TERBAIK[kuat] == TERBAIK["K30"]:
        p("%s-K30 (%s): arm terbaik sama, tidak diuji" % (kuat, peran)); continue
    for s1, s2 in ((kuat, "K30"), ("K30", kuat)):
        kunci = "%s->%s" % (s1, s2)
        sw = [percobaan(pv.SWUCBCepat(0.05, 50), sd, s1, s2) for sd in SEEDS]
        g_sw = [x[0] for x in sw]; d_sw = [x[1] for x in sw]
        h = dict(peran=peran, target=TERBAIK[s2], swucb=dict(median=med(g_sw), gagal=g_sw.count(None),
                 rata=statistics.mean(x if x is not None else SISA for x in g_sw),
                 dom_median=med(d_sw), dom_gagal=d_sw.count(None), per_percobaan=g_sw), bag1=med(g_sw) <= 30, ucb1={})
        p("\n%s (%s), arm terbaik baru Arm %d" % (kunci, peran, TERBAIK[s2]))
        p("  SW-UCB          : greedy median %5.1f, rata %5.1f, gagal %3d | dominasi median %5.1f, gagal %3d | bagian 1 %s" % (
            h["swucb"]["median"], h["swucb"]["rata"], h["swucb"]["gagal"], h["swucb"]["dom_median"], h["swucb"]["dom_gagal"],
            "TERPENUHI" if h["bag1"] else "TIDAK"))
        for xi in KISI_XI:
            uc = [percobaan(pv.UCB1Xi(xi), sd, s1, s2) for sd in SEEDS]
            g_uc = [x[0] for x in uc]; d_uc = [x[1] for x in uc]
            m, seri, k, pval = uji_tanda(g_sw, g_uc)
            ok = pval < 0.05 and m > k
            h["ucb1"][str(xi)] = dict(median=med(g_uc), gagal=g_uc.count(None), dom_median=med(d_uc),
                                       dom_gagal=d_uc.count(None), sw_lebih_cepat=m, seri=seri, ucb_lebih_cepat=k,
                                       p=pval, bag2=ok, per_percobaan=g_uc)
            p("  UCB1 xi %-5s   : greedy median %5.1f, gagal %3d | dominasi median %5.1f, gagal %3d | SW-UCB cepat %3d, seri %3d, UCB1 cepat %3d, p = %.2g | bagian 2 %s" % (
                xi, med(g_uc), g_uc.count(None), med(d_uc), d_uc.count(None), m, seri, k, pval, "TERPENUHI" if ok else "TIDAK"))
        HASIL[kunci] = h
for kuat in ("L30", "K05", "K15", "L05", "L15"):
    a, b = HASIL.get("%s->K30" % kuat), HASIL.get("K30->%s" % kuat)
    if not a:
        continue
    b1 = a["bag1"] and b["bag1"]
    b2 = all(x["bag2"] for x in list(a["ucb1"].values()) + list(b["ucb1"].values()))
    p("Putusan %s-K30 (%s): bagian 1 %s, bagian 2 %s -> H-Minor 1 %s" % (
        kuat, a["peran"], "terpenuhi" if b1 else "tidak", "terpenuhi" if b2 else "tidak",
        "DIDUKUNG" if b1 and b2 else "TIDAK DIDUKUNG"))

# ---------------------------------------------------------------- B. peragaan di perangkat
p("\nB. Peragaan di perangkat (12 Des, satu agen)")
UPD = [k for k in baca_node(R + "1212/SWU_K_1212_gabungan_node.txt")]
assert [k["t"] for k in UPD] == list(range(1, 712))
GR = {}
for i, k in enumerate(UPD):
    win = [u for u in UPD[max(0, i - 49):i + 1]]
    mu = {}
    for u in win:
        mu.setdefault(u["arm"], []).append(u["r"])
    GR[k["t"]] = max(sorted(mu), key=lambda a: statistics.mean(mu[a]))  # seri: max() ambil yang pertama = arm kecil
PERAGAAN = []
for nama, t0, t1, sk, sebelum in (("Awal K05", 1, 230, "K05", None), ("K05 -> K30", 231, 470, "K30", "K05"),
                                   ("K30 -> K15", 471, 711, "K15", "K30")):
    tgt = TERBAIK[sk]
    hasil = None
    for t in range(t0, t1 - 8):
        if all(GR[x] == tgt for x in range(t, t + 10)):
            hasil = t - t0 + 1; break
    jenis = "-" if sebelum is None else "%s ke %s" % (J[sebelum]["sah"]["kelas"].lower(), J[sk]["sah"]["kelas"].lower())
    sebaran = [sum(1 for t in range(t0, t1 + 1) if GR[t] == a) for a in (1, 2, 3, 4)]  # deskriptif, bukan ukuran uji
    PERAGAAN.append(dict(nama=nama, t0=t0, t1=t1, target=tgt, perpindahan=hasil, jenis=jenis, sebaran_greedy=sebaran,
                         setara=J[sk]["sah"]["setara"]))
    p("  %-11s sebaran arm greedy Arm 1..4 = %s; arm setara arm terbaik (A.2): %s" % (nama, sebaran, J[sk]["sah"]["setara"]))
    p("  %-11s t %3d..%3d (%s), arm terbaik %s = Arm %d: perpindahan greedy %s" % (
        nama, t0, t1, jenis, sk, tgt, "%d keputusan" % hasil if hasil else "tidak terjadi dalam %d keputusan" % (t1 - t0 + 1)))

# ---------------------------------------------------------------- C. lintasan terpotong
p("\nC. Lintasan terpotong oleh ACK hilang (lintasan dengan >= 1 keputusan sah)")
TERPOTONG = {}


def terpotong(tgl, id_, fkep):
    st = baca_kep(fkep)
    per = {}
    for k in baca_node(R + tgl + "/" + id_ + "_node.txt"):
        if not k["tx"]:
            continue
        r = st.get(k["tx"][-1])
        if r is None:
            continue
        x = per.setdefault(r["lintasan"], dict(sah=False, akhir=None))
        x["sah"] |= r["status"] == "sah"
        x["akhir"] = k["r"]
    lin = [v for v in per.values() if v["sah"]]
    return len(lin), sum(1 for v in lin if v["akhir"] == -1.0)


for s in ("K05", "K15", "K30", "L05", "L15", "L30"):
    baris = {}
    for jenis, daftar in (("sapuan", [(t, i, A2 + "kep_" + i + ".csv") for t, i, _ in SKEN[s]]), ("SW-UCB", SWUCB[s])):
        n = c = 0
        for tgl, id_, fk in daftar:
            a, b = terpotong(tgl, id_, fk); n += a; c += b
        baris[jenis] = dict(lintasan=n, terpotong=c)
    TERPOTONG[s] = baris
    p("  %s  sapuan %2d dari %2d lintasan | SW-UCB %2d dari %2d lintasan" % (
        s, baris["sapuan"]["terpotong"], baris["sapuan"]["lintasan"], baris["SW-UCB"]["terpotong"], baris["SW-UCB"]["lintasan"]))

json.dump(dict(simulasi=HASIL, peragaan=PERAGAAN, terpotong=TERPOTONG,
               kumpulan=dict((s, dict(n=[len(KUMPUL[s][a]) for a in (1, 2, 3, 4)], terbaik=TERBAIK[s],
                                    rata=[statistics.mean(KUMPUL[s][a]) for a in (1, 2, 3, 4)],
                                    sd=[statistics.stdev(KUMPUL[s][a]) for a in (1, 2, 3, 4)])) for s in KUMPUL)),
          open(OUT + "/UJI_HMINOR1.json", "w", encoding="utf-8"), indent=1)
open(OUT + "/UJI_HMINOR1.txt", "w", encoding="utf-8").write("\n".join(LOG) + "\n")
