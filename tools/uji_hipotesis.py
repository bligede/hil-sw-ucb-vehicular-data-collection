# -*- coding: utf-8 -*-
"""Uji H-Minor 2, H-Minor 3, dan H-Mayor (b) menurut definisi beku A.1/A.2 (Arahan 25 Nov 2026).

Aturan (ditetapkan sebelum hasil dihitung, 12 Des 2026 malam):
- Keputusan yang dipakai: berstatus sah menurut tools/kuota_gps.py MODE lalu (berkas kep/KEP), sama dengan kuota.
- Kelas skenario: dari data/lapangan/A2_SKENARIO_1212/A2_SKENARIO_1212.json, himpunan "sah".
- Fase peralihan: 50 keputusan pertama tiap skenario (t agen t0..t0+49, t0 = t keputusan pertama skenario);
  fase tunak: t >= t0 + 50. Bagian SW-UCB yang didahului keputusan tak tercatat dengan kondisi tak diketahui
  (L30_SWU_1210_1_lanjut) tidak punya fase yang dapat ditentukan: tidak masuk fase tunak, masuk "semua".
- Energi per paket sukses = jumlah e seluruh paket TX keputusan / jumlah paket yang seq-nya ada di DATA gateway.
  PDR = paket diterima gateway / paket dikirim.
- Statis worst-case: Arm 4 pada rekaman sapuan (keputusan sah). Statis optimal: arm dengan energi per paket sukses
  terendah pada lintasan bernomor ganjil rekaman sapuan, dinilai pada lintasan bernomor genap. Nomor lintasan
  berurutan lintas rekaman sapuan satu skenario (urut tanggal).
- H-Mayor (b) utama: semua keputusan sah SW-UCB skenario (peralihan + tunak); pelengkap: fase tunak saja.
- Selang kepercayaan: bootstrap 10.000 ulangan, lintasan sebagai unit cuplik, benih 20261205; rekaman SW-UCB dan
  rekaman sapuan dicuplik terpisah. Putusan tiap syarat: TERPENUHI bila seluruh CI 95 % memenuhi syarat,
  TIDAK bila seluruh CI melanggar, TIDAK TEGAS bila CI memotong batas.
- H-Minor 2 dan arm terbanyak H-Minor 3: hitungan arm pada keputusan sah fase tunak (bunyi hipotesis); pelengkap:
  proporsi ulangan bootstrap (lintasan) yang arm terbanyaknya sama.
Pemakaian: python -I tools/uji_hipotesis.py KELUAR_FOLDER
"""
import csv, glob, json, os, random, re, sys

B, BENIH = 10000, 20261205
R = "D:/Wahyu/TESIS/firmware/data/lapangan/"
A2 = R + "A2_SKENARIO_1212/"
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

SAPUAN = {
    "K05": [("1211", "K05_SWP_1211_1")],
    "K15": [("1211", "K15_SWP_1211_1")],
    "K30": [("1209", "K30_SWP_1209_1"), ("1211", "K30_SWP_1211_1")],
    "L05": [("1208", "L05_SWP_1208_1"), ("1211", "L05_SWP_1211_1")],
    "L15": [("1208", "L15_SWP_1208_1")],
    "L30": [("1208", "L30_SWP_1208_1"), ("1209", "L30_SWP_1209_1")],
}
# (tanggal, ID, berkas keputusan, t0 skenario atau None bila fase tidak dapat ditentukan)
SWUCB = {
    "K05": [("1212", "K05_SWU_1212_1", R + "1212/KEP_K05_SWU_1212_1.csv", 1)],
    "K30": [("1212", "K30_SWU_1212_1", R + "1212/KEP_K30_SWU_1212_1.csv", 231),
            ("1212", "K30_SWU_1212_1_lanjut", R + "1212/KEP_K30_SWU_1212_1_lanjut.csv", 231)],
    "K15": [("1212", "K15_SWU_1212_1", R + "1212/KEP_K15_SWU_1212_1.csv", 471)],
    "L05": [("1210", "L05_SWU_1210_1", A2 + "kep_L05_SWU_1210_1.csv", 1),
            ("1210", "L05_SWU_1210_1_lanjut", A2 + "kep_L05_SWU_1210_1_lanjut.csv", 1067)],
    "L15": [("1210", "L15_SWU_1210_1", A2 + "kep_L15_SWU_1210_1.csv", 333)],
    "L30": [("1210", "L30_SWU_1210_1", A2 + "kep_L30_SWU_1210_1.csv", 628),
            ("1210", "L30_SWU_1210_1_lanjut", A2 + "kep_L30_SWU_1210_1_lanjut.csv", None)],
}
KELAS = {s: v["sah"] for s, v in json.load(open(A2 + "A2_SKENARIO_1212.json", encoding="utf-8")).items() if s != "swucb"}


# pola berkas gateway per rekaman, sama dengan GGLOB pada hitungan kuota (log node _lanjut sore L05 = gateway _sambung)
GGLOB = {"L05_SWU_1210_1_lanjut": "L05_SWU_1210_1_sambung", "L30_SWU_1210_1_lanjut": "L30_SWU_1210_1_lanjut*"}


def seq_gateway(tgl, id_):
    s = set()
    for g in glob.glob(R + tgl + "/" + GGLOB.get(id_, id_ + "*") + "_gateway.csv"):
        for x in csv.reader(open(g, encoding="utf-8", errors="replace")):
            if x and x[0] == "DATA" and len(x) > 3 and x[3].isdigit():
                s.add(int(x[3]))
    return s


def keputusan(tgl, id_, fkep, t0, rek):
    """Daftar keputusan sah: dict(rek, lin, t, arm, e, tx, rx, fase)."""
    st = {int(r["seq"]): r for r in csv.DictReader(open(fkep, encoding="utf-8"))}
    gw = seq_gateway(tgl, id_)
    out, tx = [], []
    for b in open(R + tgl + "/" + id_ + "_node.txt", encoding="utf-8", errors="replace"):
        m = re.match(r"TX seq=(\d+) arm=(\d) e=([\d.]+)mJ", b)
        if m:
            tx.append((int(m.group(1)), float(m.group(3)))); continue
        m = re.match(r"UPD,t=(\d+),arm=(\d)", b)
        if m and tx:
            r = st.get(tx[-1][0])
            if r and r["status"] == "sah":
                t = int(m.group(1))
                fase = None if t0 is None else ("tunak" if t >= t0 + 50 else "peralihan")
                out.append(dict(rek=rek, lin=(rek, int(r["lintasan"])), t=t, arm=int(m.group(2)),
                                e=sum(e for _, e in tx), tx=len(tx), rx=sum(1 for s, _ in tx if s in gw), fase=fase))
            tx = []
        elif m:
            tx = []
    return out


def agregat(K):
    e = sum(k["e"] for k in K); rx = sum(k["rx"] for k in K); tx = sum(k["tx"] for k in K)
    return (e / rx if rx else float("inf")), (rx / tx if tx else 0.0), e, rx, tx


def per_lin(K):
    d = {}
    for k in K:
        x = d.setdefault(k["lin"], [0.0, 0, 0])
        x[0] += k["e"]; x[1] += k["rx"]; x[2] += k["tx"]
    return d


def cuplik(d, rng):
    ks = list(d)
    e = rx = tx = 0
    for _ in ks:
        x = d[rng.choice(ks)]
        e += x[0]; rx += x[1]; tx += x[2]
    return e, rx, tx


def ci(v):
    v = sorted(v)
    return v[int(0.025 * len(v))], v[int(0.975 * len(v)) - 1]


def putus(lo, hi, ok):
    a, b = ok(lo), ok(hi)
    return "TERPENUHI" if a and b else ("TIDAK" if not a and not b else "TIDAK TEGAS")


def terbanyak(K):
    n = [sum(1 for k in K if k["arm"] == a) for a in (1, 2, 3, 4)]
    m = max(n)
    return n, [a for a in (1, 2, 3, 4) if n[a - 1] == m]


hasil, teks = {}, []
P = lambda s="": teks.append(s)
P("UJI HIPOTESIS H-MINOR 2, H-MINOR 3, H-MAYOR (b)  (tools/uji_hipotesis.py; aturan di kepala skrip)")
P("bootstrap %d ulangan, unit lintasan, benih %d; keputusan berstatus sah (kuota_gps MODE lalu)" % (B, BENIH))
for s in ("K05", "K15", "K30", "L05", "L15", "L30"):
    kl = KELAS[s]
    # sapuan
    SW = []
    nomor = 0
    for i, (tgl, id_) in enumerate(SAPUAN[s]):
        K = keputusan(tgl, id_, A2 + "kep_" + id_ + ".csv", 0, i)
        lins = sorted({k["lin"] for k in K}, key=lambda x: x[1])
        peta = {}
        for l in lins:
            nomor += 1; peta[l] = nomor
        for k in K:
            k["lin_g"] = peta[k["lin"]]
        SW += K
    arm_sw = {a: [k for k in SW if k["arm"] == a] for a in (1, 2, 3, 4)}
    sw_arm = {a: agregat(arm_sw[a]) for a in (1, 2, 3, 4)}
    ganjil = {a: agregat([k for k in arm_sw[a] if k["lin_g"] % 2 == 1]) for a in (1, 2, 3, 4)}
    a_opt = min((1, 2, 3, 4), key=lambda a: ganjil[a][0])
    opt_genap = [k for k in arm_sw[a_opt] if k["lin_g"] % 2 == 0]
    E_opt = agregat(opt_genap)[0]
    E_wc = sw_arm[4][0]
    ada80 = any(sw_arm[a][1] >= 0.80 for a in (1, 2, 3, 4))
    # SW-UCB
    SU = []
    for i, (tgl, id_, fk, t0) in enumerate(SWUCB[s]):
        SU += keputusan(tgl, id_, fk, t0, 100 + i)
    tunak = [k for k in SU if k["fase"] == "tunak"]
    rng = random.Random(BENIH)
    dl = {"semua": per_lin(SU), "tunak": per_lin(tunak)}
    d_wc, d_opt = per_lin(arm_sw[4]), per_lin(opt_genap)
    bs = {h: {"rasio_opt": [], "selisih_wc": [], "pdr": []} for h in dl}
    for _ in range(B):
        e, rx, _tx = cuplik(d_wc, rng); ewc = e / rx if rx else float("inf")
        e, rx, _tx = cuplik(d_opt, rng); eop = e / rx if rx else float("inf")
        for h, d in dl.items():
            if not d: continue
            e, rx, tx = cuplik(d, rng)
            es = e / rx if rx else float("inf")
            bs[h]["rasio_opt"].append(es / eop); bs[h]["selisih_wc"].append(ewc - es); bs[h]["pdr"].append(rx / tx)
    H = dict(kelas=kl["kelas"], terbaik=kl["terbaik"], setara=kl["setara"],
             sapuan={a: dict(E_per_sukses=sw_arm[a][0], pdr=sw_arm[a][1], tx=sw_arm[a][4]) for a in (1, 2, 3, 4)},
             statis_optimal=dict(arm=a_opt, ganjil={a: ganjil[a][0] for a in (1, 2, 3, 4)}, E_genap=E_opt,
                                 lintasan_genap=len(d_opt)),
             statis_worst=dict(E=E_wc, lintasan=len(d_wc)), ada_arm_pdr80=ada80)
    P(); P("=" * 100)
    P("SKENARIO %s  kelas %s (arm terbaik %d, setara %s)" % (s, kl["kelas"], kl["terbaik"], kl["setara"]))
    P("  sapuan %s: lintasan %d" % ([x[1] for x in SAPUAN[s]], nomor))
    for a in (1, 2, 3, 4):
        P("    Arm %d: paket %4d, PDR %5.1f %%, E/paket sukses %6.2f mJ (ganjil %6.2f)" % (
            a, sw_arm[a][4], 100 * sw_arm[a][1], sw_arm[a][0], ganjil[a][0]))
    P("  statis optimal: Arm %d (dipilih dari lintasan ganjil), dinilai pada %d lintasan genap: %.2f mJ" % (a_opt, len(d_opt), E_opt))
    P("  statis worst-case: Arm 4, %.2f mJ (%d lintasan); ada arm sapuan dengan PDR >= 80 %%: %s" % (E_wc, len(d_wc), "ya" if ada80 else "tidak"))
    for h in ("semua", "tunak"):
        K = SU if h == "semua" else tunak
        if not K:
            continue
        es, pdr, e, rx, tx = agregat(K)
        n, mx = terbanyak(K)
        lo_r, hi_r = ci(bs[h]["rasio_opt"]); lo_w, hi_w = ci(bs[h]["selisih_wc"]); lo_p, hi_p = ci(bs[h]["pdr"])
        r1 = putus(lo_w, hi_w, lambda x: x > 0)
        r2 = putus(lo_r, hi_r, lambda x: x <= 1.10)
        r3 = putus(lo_p, hi_p, lambda x: x >= 0.80) if ada80 else "TIDAK BERLAKU"
        H["swucb_" + h] = dict(keputusan=len(K), lintasan=len(dl[h]), arm=n, terbanyak=mx, E=es, pdr=pdr,
                               rasio_opt=es / E_opt, ci_rasio_opt=(lo_r, hi_r), selisih_wc=E_wc - es, ci_selisih_wc=(lo_w, hi_w),
                               ci_pdr=(lo_p, hi_p), syarat_wc=r1, syarat_opt=r2, syarat_pdr=r3)
        P("  SW-UCB %-5s: keputusan %d, lintasan %d, arm %s, E/paket sukses %.2f mJ, PDR %.1f %% CI [%.1f, %.1f]" % (
            h, len(K), len(dl[h]), n, es, 100 * pdr, 100 * lo_p, 100 * hi_p))
        P("     E_SWUCB/E_optimal = %.3f, CI [%.3f, %.3f] -> tidak lebih dari 1,10: %s" % (es / E_opt, lo_r, hi_r, r2))
        P("     E_worst - E_SWUCB = %+.2f mJ, CI [%+.2f, %+.2f] -> lebih rendah dari worst-case: %s" % (E_wc - es, lo_w, hi_w, r1))
        P("     PDR >= 80 %%: %s" % r3)
    # H-Minor 2 / 3 (fase tunak)
    if tunak:
        n, mx = terbanyak(tunak)
        dt = {}
        for k in tunak:
            dt.setdefault(k["lin"], []).append(k["arm"])
        ks = list(dt); rng2 = random.Random(BENIH); sama = 0
        for _ in range(B):
            c = [0] * 4
            for l in (rng2.choice(ks) for _ in ks):
                for a in dt[l]:
                    c[a - 1] += 1
            m = max(c)
            sama += [a for a in (1, 2, 3, 4) if c[a - 1] == m] == mx
        H["tunak_bootstrap_terbanyak_sama"] = sama / B
        if kl["kelas"] == "KUAT":
            ok = mx == [1]
            H["H_Minor_2"] = "DIDUKUNG" if ok else "TIDAK DIDUKUNG"
            P("  H-Minor 2 (KUAT): arm terbanyak fase tunak %s (hitungan %s) -> %s; bootstrap: arm terbanyak sama pada %.1f %% ulangan" % (
                mx, n, H["H_Minor_2"], 100 * sama / B))
        else:
            boleh = {kl["terbaik"]} | set(kl["setara"])
            ok_arm = set(mx) <= boleh
            p = H["swucb_tunak"]["syarat_pdr"] if ada80 else None
            lo_p, hi_p = H["swucb_tunak"]["ci_pdr"]
            ok_pdr = putus(lo_p, hi_p, lambda x: x >= 0.80)
            H["H_Minor_3"] = dict(arm=("YA" if ok_arm else "TIDAK"), pdr_tunak=H["swucb_tunak"]["pdr"], pdr_ci=(lo_p, hi_p), pdr_putusan=ok_pdr)
            P("  H-Minor 3 (LEMAH): arm terbanyak fase tunak %s (hitungan %s), arm boleh %s -> %s; PDR tunak %.1f %% CI [%.1f, %.1f] -> >= 80 %%: %s; bootstrap arm terbanyak sama %.1f %%" % (
                mx, n, sorted(boleh), "YA" if ok_arm else "TIDAK", 100 * H["swucb_tunak"]["pdr"], 100 * lo_p, 100 * hi_p, ok_pdr, 100 * sama / B))
    hasil[s] = H

P(); P("=" * 100); P("RINGKASAN")
for s, H in hasil.items():
    a = H.get("swucb_semua", {}); b = H.get("swucb_tunak", {})
    hm = H.get("H_Minor_2") or ("H-Minor 3: arm %s, PDR %s" % (H["H_Minor_3"]["arm"], H["H_Minor_3"]["pdr_putusan"]) if "H_Minor_3" in H else "-")
    P("%s %-5s | H-Mayor(b) semua: <worst %s, <=1,10 opt %s (%.3f), PDR %s | tunak: <worst %s, <=1,10 opt %s (%.3f), PDR %s | %s" % (
        s, H["kelas"], a.get("syarat_wc"), a.get("syarat_opt"), a.get("rasio_opt", float("nan")), a.get("syarat_pdr"),
        b.get("syarat_wc"), b.get("syarat_opt"), b.get("rasio_opt", float("nan")), b.get("syarat_pdr"), hm))
open(OUT + "/UJI_HIPOTESIS.txt", "w", encoding="utf-8").write("\n".join(teks) + "\n")
json.dump(hasil, open(OUT + "/UJI_HIPOTESIS.json", "w", encoding="utf-8"), indent=1, default=str)
print("\n".join(teks))
