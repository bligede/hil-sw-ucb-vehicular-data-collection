"""Olah rekaman semalam B.1 (Arahan Lanjutan Tesis 29 Nov 2026): ketahanan gateway, energi per arm per jam
terhadap vbatt, RSSI uplink dan ACK per jam.

    python tools/olah_b1.py data/b1_semalam/B1_SEMALAM_02 --keluar data/b1_semalam/ringkas_B1_SEMALAM_02

Sumber:
- Energi per transmisi: baris TX node (e=..mJ), sama dengan cara 7e. Acuan sweep dingin 21 Nov 2026.
- vbatt dan RSSI uplink: baris DATA gateway. RSSI ACK: baris REWARD node (rssi=).
- Jam: waktu menyala gateway (ts_ms) pada segmen pertama, dihitung dari paket pertama. Sesudah gateway menyala
  ulang ts_ms mulai dari nol lagi, jadi segmen sesudahnya dilaporkan sebagai satu baris tersendiri.
- Baris TX node dipetakan ke jam lewat seq: seq yang diterima gateway memberi ts_ms; seq yang hilang memakai seq
  terdekat yang diterima pada segmen yang sama.
"""
import argparse, bisect, csv, re, statistics as st, sys
sys.stdout.reconfigure(encoding="utf-8")

ACUAN = {1: 42.44, 2: 46.23, 3: 59.39, 4: 80.50}   # sweep dingin 21 Nov 2026, mJ


def baca_gateway(path):
    seg, data, acks, hit = 0, [], 0, {"GATEWAY_BOOT": 0, "rst:": 0, "FATAL": 0, "RADIO_REINIT": 0, "TOLAK": 0}
    rst = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for b in f:
            for k in hit:
                if k in b:
                    hit[k] += 1
            m = re.search(r"rst:(0x\w+) \((\w+)\)", b)
            if m:
                rst.append(m.group(2))
            if "# GATEWAY_BOOT" in b:
                seg += 1
            if b.startswith("DATA,"):
                p = b.strip().split(",")
                if len(p) < 9:
                    continue
                try:
                    data.append(dict(seg=seg, ts=int(p[1]), seq=int(p[3]), arm=int(p[4]), vbatt=float(p[6]),
                                     rssi=int(p[7]), snr=float(p[8])))
                except ValueError:
                    pass
            elif b.startswith("ACK,"):
                acks += 1
    return data, acks, hit, rst


def baca_node(path):
    tx, ack, kejadian = [], [], {"ACK timeout": 0, "BATTERY_GUARD": 0, "CONTACT_WINDOW masuk": 0,
                                  "timeout_window": 0, "rssi ACK=": 0}
    rst = {}
    seq_akhir = None
    with open(path, encoding="utf-8", errors="replace") as f:
        for b in f:
            for k in kejadian:
                if k in b:
                    kejadian[k] += 1
            m = re.search(r"rst:(0x\w+) \((\w+)\)", b)
            if m:
                rst[m.group(2)] = rst.get(m.group(2), 0) + 1
            m = re.match(r"TX seq=(\d+) arm=(\d) e=([\d.]+)mJ", b)
            if m:
                seq_akhir = int(m.group(1))
                tx.append((seq_akhir, int(m.group(2)), float(m.group(3))))
                continue
            m = re.match(r"REWARD .*rssi=(-?\d+)", b)
            if m and seq_akhir is not None:
                ack.append((seq_akhir, int(m.group(1))))
    return tx, ack, kejadian, rst


def gambar(baris, path):
    """Grafik deviasi energi per arm terhadap vbatt, digambar dengan PyMuPDF (matplotlib diblokir di mesin ini)."""
    import pymupdf
    W, H = 640, 380
    doc = pymupdf.open(); pg = doc.new_page(width=W, height=H)
    L, R, T, B = 70, 150, 40, 320
    xs = [r["vbatt_med"] for r in baris]
    ys = [r["E%d_dev_pct" % k] for r in baris for k in (1, 2, 3, 4) if "E%d_dev_pct" % k in r]
    x0, x1 = max(xs) + 0.02, min(xs) - 0.02          # tegangan turun ke kanan
    y0, y1 = min(-1.2, min(ys) - 0.1), max(1.2, max(ys) + 0.1)
    fx = lambda v: L + (x0 - v) / (x0 - x1) * (W - R - L)
    fy = lambda v: B - (v - y0) / (y1 - y0) * (B - T)
    hitam, abu, abu2 = (0.1, 0.1, 0.1), (0.4, 0.4, 0.4), (0.94, 0.94, 0.94)
    pg.insert_text((L, 24), "B.1: energi median per arm per jam terhadap tegangan sel", fontsize=11, color=hitam)
    t = y0 - (y0 % 0.5)
    while t <= y1:
        if t >= y0:
            pg.draw_line((L, fy(t)), (W - R, fy(t)), color=abu2, width=0.8)
            pg.insert_text((L - 34, fy(t) + 3), ("%+.1f" % t).replace(".", ","), fontsize=8, color=abu)
        t += 0.5
    for v in (-1, 1):
        pg.draw_line((L, fy(v)), (W - R, fy(v)), color=(0.61, 0.61, 0.61), width=1, dashes="[4 3] 0")
        pg.insert_text((W - R + 4, fy(v) + 3), "%+d %%" % v, fontsize=8, color=abu)
    pg.draw_line((L, fy(0)), (W - R, fy(0)), color=abu, width=1)
    v = round(x0, 1)
    while v >= x1:
        if v <= x0:
            pg.draw_line((fx(v), B), (fx(v), B + 4), color=abu, width=0.8)
            pg.insert_text((fx(v) - 10, B + 15), ("%.2f" % v).replace(".", ","), fontsize=8, color=abu)
        v = round(v - 0.05, 2)
    pg.insert_text((L + 120, B + 32), "vbatt median per jam (V), turun ke kanan", fontsize=9, color=hitam)
    pg.insert_text((14, B - 40), "Energi per TX terhadap acuan (%)", fontsize=9, color=hitam, rotate=90)
    warna = {1: "#257de0", 2: "#f47230", 3: "#00b894", 4: "#f2a600"}
    rgb = lambda h: tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    for k in (1, 2, 3, 4):
        tt = [(fx(r["vbatt_med"]), fy(r["E%d_dev_pct" % k])) for r in baris if "E%d_dev_pct" % k in r]
        for p, q in zip(tt, tt[1:]):
            pg.draw_line(p, q, color=rgb(warna[k]), width=2)
        for p in tt:
            pg.draw_circle(p, 3.5, color=(1, 1, 1), fill=rgb(warna[k]), width=1)
        ly = T + 14 + (k - 1) * 16
        pg.draw_line((W - R + 34, ly - 3), (W - R + 52, ly - 3), color=rgb(warna[k]), width=2)
        pg.draw_circle((W - R + 43, ly - 3), 3.5, color=(1, 1, 1), fill=rgb(warna[k]), width=1)
        pg.insert_text((W - R + 56, ly), ("Arm %d (%.2f mJ)" % (k, ACUAN[k])).replace(".", ","), fontsize=8, color=hitam)
    pg.insert_text((W - R + 34, T + 14 + 4 * 16), "acuan: sweep dingin", fontsize=7, color=abu)
    pg.insert_text((W - R + 34, T + 24 + 4 * 16), "21 Nov 2026", fontsize=7, color=abu)
    pg.get_pixmap(dpi=200).save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("awalan")
    ap.add_argument("--keluar", required=True)
    a = ap.parse_args()
    data, n_ack_gw, hit, rst_gw = baca_gateway(a.awalan + "_gateway.csv")
    tx, ack, kej, rst_node = baca_node(a.awalan + "_node.txt")

    seg_awal = min(d["seg"] for d in data)
    ts0 = min(d["ts"] for d in data if d["seg"] == seg_awal)
    seq_ke = {d["seq"]: d for d in data}
    seqs = sorted(seq_ke)

    def label(seq):
        i = bisect.bisect_left(seqs, seq)
        kand = [seqs[j] for j in (i - 1, i) if 0 <= j < len(seqs)]
        s = min(kand, key=lambda x: abs(x - seq))
        d = seq_ke[s]
        if d["seg"] == seg_awal:
            return "J%d" % (int((d["ts"] - ts0) // 3600000) + 1)
        return "SESUDAH_PADAM"

    urut = []
    for s in seqs:
        lb = label(s)
        if lb not in urut:
            urut.append(lb)
    kel = {lb: dict(e={1: [], 2: [], 3: [], 4: []}, v=[], ru=[], ra=[], ntx=0, ndata=0) for lb in urut}
    for d in data:
        g = kel[label(d["seq"])]
        g["v"].append(d["vbatt"]); g["ru"].append(d["rssi"]); g["ndata"] += 1
    for s, arm, e in tx:
        g = kel[label(s)]
        g["e"][arm].append(e); g["ntx"] += 1
    for s, r in ack:
        kel[label(s)]["ra"].append(r)

    seg1 = [d for d in data if d["seg"] == seg_awal]
    lama1 = (max(d["ts"] for d in seg1) - ts0) / 3600000.0
    out = []
    out.append("RINGKASAN %s" % a.awalan)
    out.append("Gateway: DATA %d, ACK %d, GATEWAY_BOOT %d, baris rst %d %s, FATAL %d, RADIO_REINIT %d, TOLAK %d"
               % (len(data), n_ack_gw, hit["GATEWAY_BOOT"], hit["rst:"], rst_gw, hit["FATAL"], hit["RADIO_REINIT"],
                  hit["TOLAK"]))
    out.append("Segmen gateway: %s" % ", ".join("seg%d %d DATA" % (k + 1, sum(1 for d in data if d["seg"] == k))
                                               for k in sorted({d["seg"] for d in data})))
    out.append("Segmen 1 (sejak paket pertama sampai paket terakhir sebelum boot ulang pertama): %.2f jam" % lama1)
    out.append("Node: TX %d, REWARD %d, ACK timeout %d, BATTERY_GUARD %d, masuk window %d, keluar timeout_window %d, "
               "keluar rssi ACK %d, rst %s" % (len(tx), len(ack), kej["ACK timeout"], kej["BATTERY_GUARD"],
                                               kej["CONTACT_WINDOW masuk"], kej["timeout_window"], kej["rssi ACK="],
                                               rst_node))
    out.append("")
    out.append("Jam | vbatt med | TX | DATA | E1 med (dev%) | E2 | E3 | E4 | RSSI up med (min..maks) | RSSI ACK med "
               "(min..maks)")
    baris_csv = []
    for lb in urut:
        g = kel[lb]
        v = st.median(g["v"])
        sel = []
        r = dict(jam=lb, vbatt_med=round(v, 3), n_tx=g["ntx"], n_data=g["ndata"])
        for arm in (1, 2, 3, 4):
            if g["e"][arm]:
                m = st.median(g["e"][arm]); dv = (m / ACUAN[arm] - 1) * 100
                sel.append("%.2f (%+.2f) n=%d" % (m, dv, len(g["e"][arm])))
                r["E%d_med" % arm] = round(m, 3); r["E%d_dev_pct" % arm] = round(dv, 3); r["n%d" % arm] = len(g["e"][arm])
            else:
                sel.append("-")
        ru = "%d (%d..%d)" % (st.median(g["ru"]), min(g["ru"]), max(g["ru"]))
        ra = "%d (%d..%d)" % (st.median(g["ra"]), min(g["ra"]), max(g["ra"])) if g["ra"] else "-"
        r.update(rssi_up_med=st.median(g["ru"]), rssi_up_min=min(g["ru"]), rssi_up_maks=max(g["ru"]),
                 rssi_ack_med=st.median(g["ra"]) if g["ra"] else "", n_ack=len(g["ra"]))
        baris_csv.append(r)
        out.append("%s | %.2f | %d | %d | %s | %s | %s" % (lb, v, g["ntx"], g["ndata"], " | ".join(sel), ru, ra))
    teks = "\n".join(out)
    print(teks)
    with open(a.keluar + ".txt", "w", encoding="utf-8") as f:
        f.write(teks + "\n")
    with open(a.keluar + ".csv", "w", encoding="utf-8", newline="") as f:
        kol = list(dict.fromkeys(k for r in baris_csv for k in r))
        w = csv.DictWriter(f, fieldnames=kol); w.writeheader(); w.writerows(baris_csv)

    gambar(baris_csv, a.keluar + ".png")
    print("tersimpan:", a.keluar + ".txt/.csv/.png")


if __name__ == "__main__":
    main()
