# -*- coding: utf-8 -*-
"""Klasifikasi titik Tahap 4.5 menurut definisi A.2 (Arahan Revisi Tesis 25 Nov 2026) dan ambang deteksi.

Masukan per titik: log gateway (rekam.py, _gateway.csv) dan log node (_node.txt) dari mode SWEEP.

Aturan (SOP dan Panduan Eksperimen Lapangan, 3 Des 2026):
- reward per keputusan = nilai r pada baris UPD log node (ACK timeout memberi r = -1);
- arm terbaik terukur = reward rata-rata tertinggi;
- arm setara = selang kepercayaan 95 % selisih reward (arm terbaik - arm itu) memuat nol,
  bootstrap 10.000 ulangan dengan contact window sebagai unit cuplik (titik diam tidak punya lintasan);
- titik kuat: arm terbaik Arm 1 atau setara Arm 1; titik lemah: selain itu.
- ambang deteksi >= RSSI beacon median pada 167 m, interpolasi log jarak antara 150 dan 180 m;
  ambang keluar = ambang deteksi - 5 dB.

Pemotongan: keputusan node yang paket pertamanya ber-seq di atas seq terbesar yang tercatat di gateway
(DATA atau penanda ACK) dibuang, karena dikirim sesudah rekaman gateway berhenti.

Pemakaian:
  python -I tools/olah_a2_titik.py --titik NAMA JARAK_m GATEWAY.csv NODE.txt [--titik ...] [--keluar berkas]
JARAK_m boleh '-' untuk titik yang tidak ikut interpolasi (mis. titik berhalangan).
"""
import argparse
import csv
import json
import math
import random
import re
import statistics as st
import sys

B = 10000
BENIH = 20261205


def baca_gateway(berkas):
    data, ack_penanda = [], set()
    with open(berkas, encoding="utf-8", errors="replace") as f:
        for x in csv.reader(f):
            if not x:
                continue
            if x[0] == "DATA" and len(x) >= 9:
                data.append(dict(seq=int(x[3]), arm=int(x[4]), rssi=float(x[7]), snr=float(x[8])))
            elif x[0] == "ACK" and len(x) >= 5:
                ack_penanda.add(int(x[4]))
    return data, ack_penanda


def baca_node(berkas):
    kep, beacon = [], []
    win, tx, timeout = 0, [], False
    with open(berkas, encoding="utf-8", errors="replace") as f:
        for b in f:
            b = b.strip()
            m = re.match(r"CONTACT_WINDOW masuk rssi=(-?\d+)", b)
            if m:
                win += 1
                beacon.append(int(m.group(1)))
                continue
            m = re.match(r"TX seq=(\d+) arm=(\d)", b)
            if m:
                tx.append((int(m.group(1)), int(m.group(2))))
                continue
            if b.startswith("ACK timeout"):
                timeout = True
                continue
            m = re.match(r"UPD,t=\d+,arm=(\d),r=(-?[\d.]+)", b)
            if m:
                kep.append(dict(arm=int(m.group(1)), r=float(m.group(2)), win=win, tx=tx, timeout=timeout))
                tx, timeout = [], False
    return kep, beacon


def olah(nama, jarak, f_gw, f_node, rng):
    data, ack_pen = baca_gateway(f_gw)
    kep, beacon = baca_node(f_node)
    # gateway tanpa DATA dan ACK sama sekali: tidak ada batas seq, semua keputusan node dipakai
    s_maks = max([d["seq"] for d in data] + list(ack_pen)) if (data or ack_pen) else float("inf")
    dipakai = [k for k in kep if k["tx"] and min(s for s, _ in k["tx"]) <= s_maks]
    dibuang = len(kep) - len(dipakai)
    hasil = dict(nama=nama, jarak=jarak, gateway=f_gw, node=f_node, keputusan=len(dipakai), dibuang=dibuang)

    # PDR uplink per arm: paket node (seq <= s_maks) yang tercatat di gateway
    seq_gw = {d["seq"] for d in data}
    pdr, rssi, snr = {}, {}, {}
    for a in (1, 2, 3, 4):
        kirim = [s for k in dipakai for s, aa in k["tx"] if aa == a and s <= s_maks]
        pdr[a] = (sum(1 for s in kirim if s in seq_gw), len(kirim))
        q = [d for d in data if d["arm"] == a]
        rssi[a] = st.median(d["rssi"] for d in q) if q else None
        snr[a] = st.median(d["snr"] for d in q) if q else None
    hasil["pdr"], hasil["rssi_med"], hasil["snr_med"] = pdr, rssi, snr

    # ACK timeout: gateway mengirim ACK (downlink hilang) atau tidak (uplink kurang)
    to = [k for k in dipakai if k["timeout"]]
    to_ack_terkirim = sum(1 for k in to if min(s for s, _ in k["tx"]) in ack_pen)
    hasil["ack_timeout"] = len(to)
    hasil["ack_timeout_gateway_mengirim_ack"] = to_ack_terkirim

    # reward per arm, per window
    wins = sorted({k["win"] for k in dipakai})
    per_win = {w: {a: [] for a in (1, 2, 3, 4)} for w in wins}
    for k in dipakai:
        per_win[k["win"]][k["arm"]].append(k["r"])
    hasil["window"] = len(wins)
    rata, n_arm = {}, {}
    for a in (1, 2, 3, 4):
        semua = [r for w in wins for r in per_win[w][a]]
        n_arm[a] = len(semua)
        rata[a] = sum(semua) / len(semua) if semua else None
    hasil["n_keputusan_arm"], hasil["reward_rata"] = n_arm, rata
    ada = [a for a in (1, 2, 3, 4) if rata[a] is not None]
    terbaik = max(ada, key=lambda a: rata[a])
    hasil["arm_terbaik"] = terbaik

    # bootstrap per window
    jum = {w: {a: (sum(per_win[w][a]), len(per_win[w][a])) for a in (1, 2, 3, 4)} for w in wins}
    selisih = {a: [] for a in ada if a != terbaik}
    for _ in range(B):
        pilih = [rng.choice(wins) for _ in wins]
        tot = {a: [0.0, 0] for a in ada}
        for w in pilih:
            for a in ada:
                s, n = jum[w][a]
                tot[a][0] += s
                tot[a][1] += n
        if tot[terbaik][1] == 0:
            continue
        mt = tot[terbaik][0] / tot[terbaik][1]
        for a in selisih:
            if tot[a][1]:
                selisih[a].append(mt - tot[a][0] / tot[a][1])
    ci = {}
    for a, v in selisih.items():
        v.sort()
        if len(v) < 100:
            ci[a] = None
            continue
        ci[a] = (v[int(0.025 * len(v))], v[int(0.975 * len(v)) - 1], len(v))
    hasil["ci_selisih"] = ci
    setara = [a for a, c in ci.items() if c and c[0] <= 0 <= c[1]]
    hasil["arm_setara"] = setara
    if all(d == 0 for d, _ in pdr.values()):
        # tidak ada paket satu arm pun yang sampai: semua reward -1, arm terbaik tidak terdefinisi
        hasil["kelas"] = "TIDAK TERSAMBUNG (uplink nol di semua arm)"
    else:
        hasil["kelas"] = "KUAT" if (terbaik == 1 or 1 in setara) else "LEMAH"

    hasil["beacon"] = dict(n=len(beacon), med=st.median(beacon) if beacon else None,
                           min=min(beacon) if beacon else None, maks=max(beacon) if beacon else None)
    return hasil


def tulis(h, L):
    L.append("TITIK %s  (jarak %s m)" % (h["nama"], h["jarak"]))
    L.append("  gateway %s" % h["gateway"])
    L.append("  node    %s" % h["node"])
    L.append("  keputusan dipakai %d (dibuang sesudah gateway berhenti: %d), window %d, ACK timeout %d "
             "(gateway sempat mengirim ACK pada %d)" % (h["keputusan"], h["dibuang"], h["window"], h["ack_timeout"],
                                                       h["ack_timeout_gateway_mengirim_ack"]))
    bc = h["beacon"]
    if bc["n"]:
        L.append("  RSSI beacon saat masuk window: med %.1f dBm (min %d, maks %d, n %d)" % (bc["med"], bc["min"],
                                                                                         bc["maks"], bc["n"]))
    L.append("  Arm | keputusan | reward rata | PDR uplink | RSSI med | SNR med | selisih terbaik-arm, CI 95 %")
    for a in (1, 2, 3, 4):
        r = h["reward_rata"][a]
        d, n = h["pdr"][a]
        p = "%d/%d (%.1f %%)" % (d, n, 100.0 * d / n) if n else "-"
        rs = "%.1f" % h["rssi_med"][a] if h["rssi_med"][a] is not None else "-"
        sn = "%.1f" % h["snr_med"][a] if h["snr_med"][a] is not None else "-"
        if h["kelas"].startswith("TIDAK"):
            c = "-"
        elif a == h["arm_terbaik"]:
            c = "ARM TERBAIK"
        elif h["ci_selisih"].get(a):
            lo, hi, nb = h["ci_selisih"][a]
            c = "[%+.3f, %+.3f]%s" % (lo, hi, "  setara" if a in h["arm_setara"] else "")
        else:
            c = "-"
        L.append("  %d | %d | %s | %s | %s | %s | %s" % (a, h["n_keputusan_arm"][a],
                                                        "%.3f" % r if r is not None else "-", p, rs, sn, c))
    if h["kelas"].startswith("TIDAK"):
        L.append("  KELAS A.2: %s" % h["kelas"])
    else:
        L.append("  KELAS A.2: %s (arm terbaik %d%s)" % (h["kelas"], h["arm_terbaik"],
                                                        ", setara: " + ",".join(map(str, h["arm_setara"]))
                                                        if h["arm_setara"] else ""))
    L.append("")


def ambang(hasil, L):
    p = {h["jarak"]: h["beacon"]["med"] for h in hasil if h["jarak"] not in ("-", None) and h["beacon"]["med"] is not None}
    L.append("AMBANG DETEKSI (beacon median 167 m, interpolasi log jarak 150-180 m)")
    if 150.0 in p and 180.0 in p:
        x0, x1 = math.log10(150), math.log10(180)
        y = p[150.0] + (p[180.0] - p[150.0]) * (math.log10(167) - x0) / (x1 - x0)
        det = math.ceil(y)   # SOP: ambang deteksi >= median 167 m, jadi dibulatkan ke atas
        L.append("  beacon med 150 m %.1f, 180 m %.1f -> 167 m %.2f dBm" % (p[150.0], p[180.0], y))
        L.append("  ambang deteksi %d dBm (dibulatkan ke atas, syarat >= median 167 m), ambang keluar %d dBm" % (det, det - 5))
    else:
        L.append("  belum dapat dihitung: perlu titik sah 150 m dan 180 m (tersedia: %s)" %
                 ", ".join("%g m" % k for k in sorted(p)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--titik", nargs=4, action="append", metavar=("NAMA", "JARAK", "GATEWAY", "NODE"), required=True)
    ap.add_argument("--keluar", help="simpan ringkasan teks dan .json (tanpa akhiran)")
    a = ap.parse_args()
    rng = random.Random(BENIH)
    hasil = []
    for nama, jarak, gw, node in a.titik:
        j = None if jarak == "-" else float(jarak)
        hasil.append(olah(nama, j if j is not None else "-", gw, node, rng))
    L = ["KLASIFIKASI TITIK TAHAP 4.5 MENURUT A.2  (bootstrap %d ulangan, unit contact window, benih %d)" % (B, BENIH),
         "reward = r pada baris UPD log node; ACK timeout = -1", ""]
    for h in hasil:
        tulis(h, L)
    ambang(hasil, L)
    teks = "\n".join(L)
    sys.stdout.reconfigure(encoding="utf-8")
    print(teks)
    if a.keluar:
        with open(a.keluar + ".txt", "w", encoding="utf-8") as f:
            f.write(teks + "\n")
        with open(a.keluar + ".json", "w", encoding="utf-8") as f:
            json.dump(hasil, f, ensure_ascii=False, indent=1, default=str)


if __name__ == "__main__":
    main()
