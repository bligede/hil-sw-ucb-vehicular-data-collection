# -*- coding: utf-8 -*-
"""Perbandingan lintasan L05_SWU_1210_1 (pagi 10 Des) menurut kecepatan GPS: dalam batas (sah, <= 6 km/jam) dan di
atas batas (cepat, > 6 km/jam). Agen sama, sesi sama. Kecepatan dan status dari KUOTA_/KEP_L05_SWU_1210_1.csv
(kuota_gps MODE lalu). Besaran per kelompok: PDR uplink (DATA gateway), proporsi keputusan dengan ACK diterima
(r > -1), reward rata-rata, energi per paket sukses, keputusan per lintasan, sebaran arm.
Selang kepercayaan selisih: bootstrap 10.000 ulangan, lintasan sebagai unit, benih 20261205, kelompok dicuplik terpisah.
Pemakaian: python -I tools/banding_l05_kecepatan.py KELUAR.txt
"""
import csv, glob, random, re, sys

D = "D:/Wahyu/TESIS/firmware/data/lapangan/1210/"
ID = "L05_SWU_1210_1"
B, BENIH = 10000, 20261205
v = {int(r["lintasan"]): (None if r["v_kmj_rentang"] == "-" else float(r["v_kmj_rentang"].split("-")[0]))
     for r in csv.DictReader(open(D + "KUOTA_" + ID + ".csv", encoding="utf-8"))}
st = {int(r["seq"]): r for r in csv.DictReader(open(D + "KEP_" + ID + ".csv", encoding="utf-8"))}
gw = set()
for g in glob.glob(D + ID + "*_gateway.csv"):
    if "_sambung" in g:
        continue
    for x in csv.reader(open(g, encoding="utf-8", errors="replace")):
        if x and x[0] == "DATA" and len(x) > 3 and x[3].isdigit():
            gw.add(int(x[3]))
K, tx = [], []
for b in open(D + ID + "_node.txt", encoding="utf-8", errors="replace"):
    m = re.match(r"TX seq=(\d+) arm=(\d) e=([\d.]+)mJ", b)
    if m:
        tx.append((int(m.group(1)), float(m.group(3)))); continue
    m = re.match(r"UPD,t=(\d+),arm=(\d),r=(-?[\d.]+)", b)
    if m:
        r = st.get(tx[-1][0]) if tx else None
        if r and r["status"] in ("sah", "cepat"):
            K.append(dict(lin=int(r["lintasan"]), grp=r["status"], t=int(m.group(1)), arm=int(m.group(2)),
                          r=float(m.group(3)), e=sum(e for _, e in tx), n=len(tx), rx=sum(1 for s, _ in tx if s in gw)))
        tx = []


def ukur(L):
    n = len(L); e = sum(k["e"] for k in L); rx = sum(k["rx"] for k in L); p = sum(k["n"] for k in L)
    return dict(keputusan=n, pdr=rx / p, ack=sum(1 for k in L if k["r"] > -1) / n, reward=sum(k["r"] for k in L) / n,
                e_sukses=e / rx, arm=[sum(1 for k in L if k["arm"] == a) for a in (1, 2, 3, 4)])


G = {g: {} for g in ("sah", "cepat")}
for k in K:
    G[k["grp"]].setdefault(k["lin"], []).append(k)
out = []
P = out.append
P("PERBANDINGAN L05_SWU_1210_1 (pagi 10 Des) MENURUT KECEPATAN LINTASAN (tools/banding_l05_kecepatan.py)")
P("agen SW-UCB sama (t %d..%d); keputusan tanpa GPS dan saat motor diam tidak ikut" % (min(k["t"] for k in K), max(k["t"] for k in K)))
H = {}
for g, nama in (("sah", "dalam batas (<= 6 km/jam)"), ("cepat", "di atas batas (> 6 km/jam)")):
    L = [k for l in G[g].values() for k in l]
    H[g] = ukur(L)
    lin = sorted(G[g])
    P("")
    P("%s: lintasan %s, kecepatan %s km/jam" % (nama, lin, [v[l] for l in lin]))
    P("  keputusan %(keputusan)d, PDR %(pdr).3f, ACK diterima %(ack).3f, reward rata %(reward)+.3f, E/paket sukses %(e_sukses).2f mJ, arm %(arm)s" % H[g])
    P("  keputusan per lintasan: %s, t: %s" % ([len(G[g][l]) for l in lin], ["%d-%d" % (G[g][l][0]["t"], G[g][l][-1]["t"]) for l in lin]))
    for l in lin:
        u = ukur(G[g][l])
        P("    lintasan %2d  %.1f km/jam  keputusan %2d  PDR %.3f  ACK %.3f  reward %+.3f  E/sukses %6.2f  arm %s" % (
            l, v[l], u["keputusan"], u["pdr"], u["ack"], u["reward"], u["e_sukses"], u["arm"]))
rng = random.Random(BENIH)
bs = {x: [] for x in ("pdr", "ack", "reward", "e_sukses", "kep_per_lintasan")}
for _ in range(B):
    c = {}
    for g in G:
        ls = list(G[g]); pick = [rng.choice(ls) for _ in ls]
        c[g] = ukur([k for l in pick for k in G[g][l]]); c[g]["kep_per_lintasan"] = c[g]["keputusan"] / len(ls)
    for x in bs:
        bs[x].append(c["cepat"][x] - c["sah"][x])
P("")
P("Selisih (di atas batas - dalam batas), bootstrap %d ulangan, unit lintasan (%d vs %d lintasan):" % (B, len(G["cepat"]), len(G["sah"])))
for x in bs:
    s = sorted(bs[x]); titik = (H["cepat"][x] - H["sah"][x]) if x != "kep_per_lintasan" else (
        H["cepat"]["keputusan"] / len(G["cepat"]) - H["sah"]["keputusan"] / len(G["sah"]))
    P("  %-17s %+8.3f  CI 95 %% [%+.3f, %+.3f]" % (x, titik, s[int(0.025 * B)], s[int(0.975 * B) - 1]))
open(sys.argv[1], "w", encoding="utf-8").write("\n".join(out) + "\n")
print("\n".join(out))
