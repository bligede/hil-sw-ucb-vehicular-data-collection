"""Olah blok acuan 5 menit di 3 m, mode sweep (arahan Pembimbing I 2 Des 2026 butir 13, dan butir 3 untuk energi).

Tiap sesi lapangan dibuka dan ditutup dengan satu blok acuan. Sesi DITANDAI bila:
  - paket hilang pada blok lebih dari 1 %, atau
  - RSSI uplink (diterima gateway, per arm) atau RSSI downlink (ACK diterima node) bergeser lebih dari 3 dB
    dari blok acuan hari pertama.
Energi per transmisi tiap arm dibandingkan dengan acuan sweep dingin 21 Nov 2026 (batas +-1 %).

Pemakaian:
  python tools/olah_blok_acuan.py data/lapangan/0512/ACUAN_0512_AWAL --simpan-acuan data/lapangan/acuan_hari1.json
  python tools/olah_blok_acuan.py data/lapangan/0712/ACUAN_0712_AWAL --acuan data/lapangan/acuan_hari1.json
  python tools/olah_blok_acuan.py --gateway X_gateway.csv --node Y_node.txt --acuan data/lapangan/acuan_hari1.json

Awalan berarti <awalan>_gateway.csv dan <awalan>_node.txt, hasil tools/rekam.py. Keluaran: teks ke layar dan ke
<awalan>_acuan.txt, ringkasan mesin ke <awalan>_acuan.json. Hari pertama = blok pembuka hari lapangan pertama;
ringkasannya disimpan sekali dengan --simpan-acuan dan tidak ditimpa sesudahnya.

Sumber:
- Paket hilang: seq TX di log node yang berada dalam rentang seq yang diterima gateway, dikurangi seq yang
  diterima. Tanpa log node, celah seq di log gateway (arm paket hilang tidak diketahui).
- RSSI uplink dan SNR: baris DATA gateway, per arm. RSSI downlink: rssi= pada baris REWARD node (ACK diterima).
  RSSI beacon: CONTACT_WINDOW masuk rssi= (satu nilai per contact window, hanya informasi).
- Energi: e= pada baris TX node, median per arm, sama dengan tools/olah_b1.py.
- vbatt: kolom vbatt DATA gateway (dikirim node), median 10 paket pertama dan 10 paket terakhir.
"""
import argparse, json, os, re, statistics as st, sys
sys.stdout.reconfigure(encoding="utf-8")

ACUAN_E = {1: 42.44, 2: 46.23, 3: 59.39, 4: 80.50}   # sweep dingin 21 Nov 2026, mJ
BATAS_HILANG = 1.0       # %
BATAS_GESER = 3.0        # dB
BATAS_E = 1.0            # %
V_MULAI = 4.15           # V, sesi dimulai di atas nilai ini
V_HENTI = 3.95           # V, rekaman berhenti di bawah nilai ini


def med(x):
    return st.median(x) if x else None


def baca_gateway(path):
    seg, data, ack = 0, [], []
    hit = {"GATEWAY_BOOT": 0, "FATAL": 0, "RADIO_REINIT": 0, "TOLAK": 0, "NODE_RESET": 0}
    with open(path, encoding="utf-8", errors="replace") as f:
        for b in f:
            for k in hit:
                if k in b:
                    hit[k] += 1
            if "# GATEWAY_BOOT" in b:
                seg += 1
            p = b.strip().split(",")
            if p[0] == "DATA" and len(p) >= 9:
                try:
                    data.append(dict(seg=seg, ts=int(p[1]), seq=int(p[3]), arm=int(p[4]), e=float(p[5]),
                                     vbatt=float(p[6]), rssi=int(p[7]), snr=float(p[8])))
                except ValueError:
                    pass
            elif p[0] == "ACK" and len(p) >= 5:
                try:
                    ack.append(dict(seg=seg, ts=int(p[1]), n=int(p[3]), seq_awal=int(p[4])))
                except ValueError:
                    pass
    return data, ack, hit


def baca_node(path):
    tx, rew, beacon, kej = [], [], [], {"ACK timeout": 0, "BATTERY_GUARD": 0, "RESET AGEN": 0, "rst:": 0,
                                        "CONTACT_WINDOW masuk": 0, "timeout_window": 0, "rssi ACK=": 0}
    info = {"versi": "", "mode": "", "ambang": ""}
    arm_skrg = None
    with open(path, encoding="utf-8", errors="replace") as f:
        for b in f:
            for k in kej:
                # rst: dan RESET AGEN hanya dihitung sesudah TX pertama; bangun dari deep sleep
                # (DEEPSLEEP_RESET) adalah perilaku normal node dan tidak dihitung.
                if k in ("rst:", "RESET AGEN") and (not tx or "DEEPSLEEP_RESET" in b):
                    continue
                if k in b:
                    kej[k] += 1
            m = re.match(r"TX seq=(\d+) arm=(\d) e=([\d.]+)mJ", b)
            if m:
                arm_skrg = int(m.group(2))
                tx.append(dict(seq=int(m.group(1)), arm=arm_skrg, e=float(m.group(3))))
                continue
            m = re.match(r"REWARD pdr=([\d.]+) .*r=(-?[\d.]+) rssi=(-?\d+)", b)
            if m:
                rew.append(dict(arm=arm_skrg, pdr=float(m.group(1)), r=float(m.group(2)), rssi=int(m.group(3))))
                continue
            m = re.match(r"CONTACT_WINDOW masuk rssi=(-?\d+)", b)
            if m:
                beacon.append(int(m.group(1)))
            m = re.search(r"Node sensor\s+(\S+)", b)
            if m:
                info["versi"] = m.group(1)
            m = re.search(r"mode=(\S+)", b)
            if m and not info["mode"]:
                info["mode"] = m.group(1)
            m = re.search(r"RSSI detect=(-?\d+) exit=(-?\d+)", b)
            if m:
                info["ambang"] = "%s/%s" % (m.group(1), m.group(2))
    return tx, rew, beacon, kej, info


def ringkas(gw_path, node_path):
    r = {"gateway": gw_path, "node": node_path, "peringatan": []}
    data, ack, hit = baca_gateway(gw_path) if gw_path and os.path.exists(gw_path) else ([], [], {})
    tx, rew, beacon, kej, info = (baca_node(node_path) if node_path and os.path.exists(node_path)
                                  else ([], [], [], {}, {}))
    if not data:
        r["peringatan"].append("log gateway tidak ada atau tanpa baris DATA")
    if not tx:
        r["peringatan"].append("log node tidak ada atau tanpa baris TX: RSSI downlink, energi, dan arm paket "
                               "hilang tidak dapat dihitung")
    r["info_node"] = info
    r["kejadian_gateway"] = hit
    r["kejadian_node"] = kej
    if hit.get("GATEWAY_BOOT"):
        r["peringatan"].append("GATEWAY_BOOT %d kali di dalam blok: blok diulang" % hit["GATEWAY_BOOT"])
    if kej.get("rst:") or kej.get("RESET AGEN"):
        r["peringatan"].append("node menyala ulang atau agen di-reset di dalam blok (rst %d, RESET AGEN %d)"
                               % (kej.get("rst:", 0), kej.get("RESET AGEN", 0)))
    if info.get("mode") and info["mode"] != "SWEEP":
        r["peringatan"].append("node tidak dalam mode sweep (mode=%s); butir 13 meminta mode sweep" % info["mode"])

    # Durasi dan keputusan
    if data:
        r["durasi_s"] = round((max(d["ts"] for d in data) - min(d["ts"] for d in data)) / 1000.0, 1)
    r["keputusan"] = len(rew) + kej.get("ACK timeout", 0)
    r["ack_timeout"] = kej.get("ACK timeout", 0)

    # Paket hilang
    terima = {d["seq"] for d in data}
    hilang_arm = {1: [0, 0], 2: [0, 0], 3: [0, 0], 4: [0, 0]}   # [hilang, kirim]
    if data:
        lo, hi = min(terima), max(terima)
        kirim = [t for t in tx if lo <= t["seq"] <= hi]
        if tx and not kirim:
            r["peringatan"].append("log node tidak beririsan dengan log gateway (direkam pada waktu berbeda?): "
                                   "paket hilang dihitung dari celah seq gateway")
        if kirim:
            seq_kirim = [t["seq"] for t in kirim]
            if len(seq_kirim) != len(set(seq_kirim)):
                r["peringatan"].append("seq TX berulang di log node (node reset?): hitungan hilang memakai seq unik")
            unik = {}
            for t in kirim:
                unik[t["seq"]] = t["arm"]
            for s, a in unik.items():
                hilang_arm[a][1] += 1
                if s not in terima:
                    hilang_arm[a][0] += 1
            n_kirim = len(unik)
            n_hilang = sum(v[0] for v in hilang_arm.values())
            r["sumber_hilang"] = "log node (seq %d..%d)" % (lo, hi)
        else:
            n_kirim = hi - lo + 1
            n_hilang = n_kirim - len(terima)
            r["sumber_hilang"] = "celah seq gateway (seq %d..%d)" % (lo, hi)
        r["kirim"] = n_kirim
        r["hilang"] = n_hilang
        r["hilang_persen"] = round(100.0 * n_hilang / n_kirim, 2) if n_kirim else None
        r["hilang_per_arm"] = {a: v for a, v in hilang_arm.items()} if kirim else None

    # RSSI dan SNR uplink per arm
    r["uplink"] = {}
    for a in (1, 2, 3, 4):
        x = [d["rssi"] for d in data if d["arm"] == a]
        s = [d["snr"] for d in data if d["arm"] == a]
        if x:
            r["uplink"][str(a)] = dict(n=len(x), rssi_med=med(x), rssi_min=min(x), rssi_maks=max(x), snr_med=med(s))
    # Downlink
    ra = [w["rssi"] for w in rew]
    r["downlink_ack"] = dict(n=len(ra), rssi_med=med(ra), rssi_min=min(ra) if ra else None,
                             rssi_maks=max(ra) if ra else None)
    r["beacon"] = dict(n=len(beacon), rssi_med=med(beacon), nilai=beacon[:20])
    # Energi
    r["energi"] = {}
    for a in (1, 2, 3, 4):
        e = [t["e"] for t in tx if t["arm"] == a]
        if e:
            m = med(e)
            r["energi"][str(a)] = dict(n=len(e), med=round(m, 3), acuan=ACUAN_E[a],
                                       dev_persen=round((m / ACUAN_E[a] - 1) * 100, 2))
    # Reward per arm (informasi untuk Tahap 4.5 dan pemeriksaan)
    r["reward"] = {}
    for a in (1, 2, 3, 4):
        x = [w["r"] for w in rew if w["arm"] == a]
        p = [w["pdr"] for w in rew if w["arm"] == a]
        if x:
            r["reward"][str(a)] = dict(n=len(x), rata=round(st.mean(x), 4), pdr_rata=round(st.mean(p), 4))
    # vbatt
    if data:
        v = [d["vbatt"] for d in data]
        r["vbatt_awal"] = med(v[:10])
        r["vbatt_akhir"] = med(v[-10:])
        r["vbatt_min"] = min(v)
    return r


def bandingkan(r, acuan):
    tanda = []
    if r.get("hilang_persen") is not None and r["hilang_persen"] > BATAS_HILANG:
        tanda.append("paket hilang %.2f %% > %.0f %%" % (r["hilang_persen"], BATAS_HILANG))
    geser = {}
    if acuan:
        for a in ("1", "2", "3", "4"):
            u, u0 = r["uplink"].get(a), acuan.get("uplink", {}).get(a)
            if u and u0:
                g = u["rssi_med"] - u0["rssi_med"]
                geser["uplink Arm " + a] = g
                if abs(g) > BATAS_GESER:
                    tanda.append("RSSI uplink Arm %s bergeser %+.1f dB dari hari pertama" % (a, g))
        d, d0 = r["downlink_ack"], acuan.get("downlink_ack", {})
        if d.get("rssi_med") is not None and d0.get("rssi_med") is not None:
            g = d["rssi_med"] - d0["rssi_med"]
            geser["downlink ACK"] = g
            if abs(g) > BATAS_GESER:
                tanda.append("RSSI downlink (ACK di node) bergeser %+.1f dB dari hari pertama" % g)
        elif d0.get("rssi_med") is not None:
            tanda.append("RSSI downlink tidak dapat dibandingkan: log node blok ini tidak ada")
    return tanda, geser


def tulis(r, acuan, tanda, geser):
    L = []
    L.append("BLOK ACUAN  %s" % (r["gateway"] or r["node"]))
    inf = r.get("info_node") or {}
    L.append("Node: %s, mode %s, ambang deteksi/keluar %s" % (inf.get("versi", "-"), inf.get("mode", "-"),
                                                             inf.get("ambang", "-")))
    if "durasi_s" in r:
        L.append("Durasi DATA %.0f s, keputusan %d (ACK timeout %d)" % (r["durasi_s"], r["keputusan"],
                                                                     r["ack_timeout"]))
    if "vbatt_awal" in r:
        cat = ""
        if r["vbatt_awal"] <= V_MULAI:
            cat = "  << di bawah syarat mulai sesi %.2f V" % V_MULAI
        L.append("vbatt awal %.2f V, akhir %.2f V, min %.2f V%s" % (r["vbatt_awal"], r["vbatt_akhir"],
                                                                     r["vbatt_min"], cat))
        if r["vbatt_akhir"] < V_HENTI:
            L.append("  << vbatt akhir di bawah %.2f V: rekaman berhenti menurut aturan butir 3" % V_HENTI)
    if "kirim" in r:
        L.append("Paket hilang %d dari %d (%.2f %%), sumber %s" % (r["hilang"], r["kirim"], r["hilang_persen"],
                                                                   r["sumber_hilang"]))
        if r.get("hilang_per_arm"):
            L.append("  per arm: " + ", ".join("Arm %s %d/%d" % (a, v[0], v[1])
                                                for a, v in r["hilang_per_arm"].items()))
    L.append("")
    L.append("Arm | n DATA | RSSI uplink med (min..maks) | SNR med | E med mJ (dev thd 21 Nov) | reward rata | "
             "PDR ACK rata")
    for a in ("1", "2", "3", "4"):
        u, e, w = r["uplink"].get(a), r["energi"].get(a), r["reward"].get(a)
        su = "%d | %.1f (%d..%d) | %.1f" % (u["n"], u["rssi_med"], u["rssi_min"], u["rssi_maks"],
                                            u["snr_med"]) if u else "- | - | -"
        se = "%.2f (%+.2f %%)%s" % (e["med"], e["dev_persen"], " <<" if abs(e["dev_persen"]) > BATAS_E else "") \
            if e else "-"
        sw = "%.3f | %.2f" % (w["rata"], w["pdr_rata"]) if w else "- | -"
        L.append("%s | %s | %s | %s" % (a, su, se, sw))
    d = r["downlink_ack"]
    if d["n"]:
        L.append("RSSI downlink (ACK di node): med %.1f (%d..%d), n %d" % (d["rssi_med"], d["rssi_min"],
                                                                           d["rssi_maks"], d["n"]))
    if r["beacon"]["n"]:
        L.append("RSSI beacon saat masuk window: med %.1f, n %d, nilai %s" % (r["beacon"]["rssi_med"],
                                                                             r["beacon"]["n"], r["beacon"]["nilai"]))
    ed = [a for a, e in r["energi"].items() if abs(e["dev_persen"]) > BATAS_E]
    if r["energi"]:
        L.append("Cek energi +-%.0f %% terhadap acuan 21 Nov: %s" % (
            BATAS_E, "LULUS" if not ed else "TIDAK LULUS pada Arm " + ", ".join(ed)))
    L.append("")
    if acuan is not None:
        L.append("Pembanding hari pertama: %s" % acuan.get("_berkas", "-"))
        for k, g in geser.items():
            L.append("  geser %s: %+.1f dB" % (k, g))
    else:
        L.append("Tanpa pembanding hari pertama (--acuan tidak diberikan).")
    for p in r["peringatan"]:
        L.append("PERINGATAN: " + p)
    if tanda:
        L.append("STATUS: SESI DITANDAI (butir 13)")
        for t in tanda:
            L.append("  - " + t)
    else:
        L.append("STATUS: tidak ditandai" + ("" if acuan is not None else " (hanya batas paket hilang yang dapat "
                                                                        "diperiksa)"))
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description="Olah blok acuan 5 menit di 3 m (butir 13).")
    ap.add_argument("awalan", nargs="?", help="awalan berkas rekam.py")
    ap.add_argument("--gateway", help="berkas log gateway (bila tidak memakai awalan)")
    ap.add_argument("--node", help="berkas log node (bila tidak memakai awalan)")
    ap.add_argument("--acuan", help="ringkasan blok hari pertama (.json)")
    ap.add_argument("--simpan-acuan", help="simpan ringkasan blok ini sebagai acuan hari pertama (.json)")
    a = ap.parse_args()
    gw = a.gateway or (a.awalan + "_gateway.csv" if a.awalan else None)
    nd = a.node or (a.awalan + "_node.txt" if a.awalan else None)
    if not gw and not nd:
        ap.error("sebutkan awalan atau --gateway/--node")
    r = ringkas(gw, nd)
    acuan = None
    if a.acuan:
        with open(a.acuan, encoding="utf-8") as f:
            acuan = json.load(f)
    tanda, geser = bandingkan(r, acuan)
    r["ditandai"] = tanda
    teks = tulis(r, acuan, tanda, geser)
    print(teks)
    dasar = a.awalan or os.path.splitext(gw or nd)[0]
    with open(dasar + "_acuan.txt", "w", encoding="utf-8") as f:
        f.write(teks + "\n")
    with open(dasar + "_acuan.json", "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
    if a.simpan_acuan:
        if os.path.exists(a.simpan_acuan):
            print("Acuan hari pertama sudah ada (%s); tidak ditimpa." % a.simpan_acuan)
        else:
            r["_berkas"] = dasar
            with open(a.simpan_acuan, "w", encoding="utf-8") as f:
                json.dump(r, f, ensure_ascii=False, indent=1)
            print("Acuan hari pertama disimpan: %s" % a.simpan_acuan)
    return 1 if tanda else 0


if __name__ == "__main__":
    sys.exit(main())
