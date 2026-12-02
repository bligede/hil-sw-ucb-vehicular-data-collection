"""Uraian paket hilang dan ACK timeout dari log yang sudah ada (Arahan Pembimbing I 2 Des 2026, butir 4).

    python tools/olah_hilang.py data/b1_semalam/B1_SEMALAM_02 --keluar data/b1_semalam/hilang_B1_SEMALAM_02

Tanpa pengukuran baru. Sumber:
- Node: baris TX (seq, arm, k = posisi paket dalam siklus 0..9), "ACK timeout", REWARD (RSSI ACK),
  "CONTACT_WINDOW masuk" (awal jendela kontak), "Bangun:" (bangun dari tidur).
- Gateway: baris DATA (ts_ms, seq, arm, rssi, snr), baris ACK (n, penanda siklus seq_awal), baris boot.
- Paket hilang = seq yang tercatat TX di node tetapi tidak ada sebagai DATA di gateway.
- Waktu paket hilang ditaksir dengan interpolasi linear ts_ms dari dua seq terdekat yang diterima pada segmen
  gateway yang sama. Jam J1, J2, ... dihitung dari paket pertama segmen pertama, sama dengan olah_b1.py.
- Error CRC tidak dapat diuraikan: gateway-1.5 tidak mencatat paket yang gagal CRC (pustaka LoRa membuangnya
  di parsePacket()).
"""
import argparse, bisect, collections, csv, re, statistics as st, sys
sys.stdout.reconfigure(encoding="utf-8")


def baca_gateway(path):
    seg, data, ack = 0, {}, {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for b in f:
            if "# GATEWAY_BOOT" in b:
                seg += 1
            p = b.strip().split(",")
            if b.startswith("DATA,") and len(p) >= 9:
                try:
                    s = int(p[3])
                    data[s] = dict(seg=seg, ts=int(p[1]), arm=int(p[4]), rssi=int(p[7]), snr=float(p[8]))
                except ValueError:
                    pass
            elif b.startswith("ACK,") and len(p) >= 5:
                try:
                    ack[int(p[4])] = dict(seg=seg, ts=int(p[1]), n=int(p[3]))
                except ValueError:
                    pass
    return data, ack


def baca_node(path):
    tx, siklus, jendela = [], {}, 0
    seq_akhir = k_akhir = None
    with open(path, encoding="utf-8", errors="replace") as f:
        for b in f:
            if b.startswith("CONTACT_WINDOW masuk"):
                jendela += 1
                urutan_dlm = 0
                continue
            m = re.match(r"TX seq=(\d+) arm=(\d) e=[\d.]+mJ n=\d+ k=(\d+)", b)
            if m:
                s, arm, k = int(m.group(1)), int(m.group(2)), int(m.group(3))
                tx.append(dict(seq=s, arm=arm, k=k, jendela=jendela))
                awal = s - k
                if awal not in siklus:
                    urutan_dlm += 1
                    siklus[awal] = dict(arm=arm, jendela=jendela, ke=urutan_dlm, seqs=[], hasil=None, rssi_ack=None)
                siklus[awal]["seqs"].append(s)
                seq_akhir, k_akhir = s, k
                continue
            if b.startswith("ACK timeout") and seq_akhir is not None:
                siklus[seq_akhir - k_akhir]["hasil"] = "timeout"
                continue
            m = re.match(r"REWARD .*rssi=(-?\d+)", b)
            if m and seq_akhir is not None:
                c = siklus[seq_akhir - k_akhir]
                c["hasil"] = "ack"; c["rssi_ack"] = int(m.group(1))
    return tx, siklus


def med(x):
    return st.median(x) if x else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("awalan")
    ap.add_argument("--keluar", required=True)
    a = ap.parse_args()
    data, ack_gw = baca_gateway(a.awalan + "_gateway.csv")
    tx, siklus = baca_node(a.awalan + "_node.txt")

    seg_awal = min(d["seg"] for d in data.values())
    ts0 = min(d["ts"] for d in data.values() if d["seg"] == seg_awal)
    diterima = sorted(data)

    def taksir(seq):
        """(segmen, ts_ms taksiran, keterangan) untuk seq; seq hilang diinterpolasi dari tetangga diterima."""
        if seq in data:
            return data[seq]["seg"], data[seq]["ts"], "diterima"
        i = bisect.bisect_left(diterima, seq)
        kiri = data[diterima[i - 1]] if i > 0 else None
        kanan = data[diterima[i]] if i < len(diterima) else None
        if kiri and kanan and kiri["seg"] == kanan["seg"]:
            s0, s1 = diterima[i - 1], diterima[i]
            return kiri["seg"], kiri["ts"] + (kanan["ts"] - kiri["ts"]) * (seq - s0) / (s1 - s0), "antara"
        if kiri and kanan:
            return kiri["seg"], None, "celah_boot_ulang"
        d = kiri or kanan
        return d["seg"], None, "tepi_rekaman"

    def jam(seg, ts):
        if seg != seg_awal:
            return "SESUDAH_PADAM"
        return "J%d" % (int((ts - ts0) // 3600000) + 1)

    for t in tx:
        seg, ts, ket = taksir(t["seq"])
        t.update(seg=seg, ts=ts, ket=ket, hilang=t["seq"] not in data)
        t["jam"] = jam(seg, ts) if ts is not None else ket.upper()
        t["menit"] = (ts - ts0) / 60000.0 if (ts is not None and seg == seg_awal) else None

    urut_jam = list(dict.fromkeys(t["jam"] for t in tx))
    hilang = [t for t in tx if t["hilang"]]
    out = []
    o = out.append
    o("URAIAN PAKET HILANG DAN ACK TIMEOUT %s (tanpa pengukuran baru)" % a.awalan)
    o("TX node %d, DATA gateway %d, hilang %d (%.2f %%)" % (len(tx), len(data), len(hilang), 100 * len(hilang) / len(tx)))
    o("Paket hilang menurut posisi waktu: %s" % dict(collections.Counter(t["ket"] for t in hilang)))
    o("")

    # 1. Per jam per arm
    o("1. Paket hilang per jam per arm (hilang/TX, persen)")
    o("Jam | Arm 1 | Arm 2 | Arm 3 | Arm 4 | Semua")
    baris_csv = []
    for j in urut_jam:
        sel, r = [], dict(jam=j)
        for arm in (1, 2, 3, 4, None):
            g = [t for t in tx if t["jam"] == j and (arm is None or t["arm"] == arm)]
            h = sum(t["hilang"] for t in g)
            sel.append("%d/%d (%.2f)" % (h, len(g), 100 * h / len(g)) if g else "-")
            kunci = "semua" if arm is None else "arm%d" % arm
            r[kunci + "_hilang"] = h; r[kunci + "_tx"] = len(g)
        baris_csv.append(r)
        o("%s | %s" % (j, " | ".join(sel)))
    for nama, sel_jam in (("J1-J2", ("J1", "J2")), ("J3 dst", None)):
        sel = []
        for arm in (1, 2, 3, 4):
            g = [t for t in tx if t["arm"] == arm and ((t["jam"] in sel_jam) if sel_jam else (t["jam"] not in ("J1", "J2")))]
            h = sum(t["hilang"] for t in g)
            sel.append("%d/%d (%.2f)" % (h, len(g), 100 * h / len(g)))
        o("%s | %s" % (nama, " | ".join(sel)))
    o("")

    # 2. Posisi dalam siklus
    o("2. Paket hilang menurut posisi paket dalam siklus (k = 0..9), J1-J2 dan J3 dst")
    o("k | J1-J2 hilang/TX | J3 dst hilang/TX")
    for k in range(10):
        a1 = [t for t in tx if t["k"] == k and t["jam"] in ("J1", "J2")]
        a2 = [t for t in tx if t["k"] == k and t["jam"] not in ("J1", "J2")]
        o("%d | %d/%d (%.2f) | %d/%d (%.2f)" % (k, sum(t["hilang"] for t in a1), len(a1),
                                                100 * sum(t["hilang"] for t in a1) / len(a1),
                                                sum(t["hilang"] for t in a2), len(a2),
                                                100 * sum(t["hilang"] for t in a2) / len(a2)))
    o("")

    # 3. Bentuk kehilangan: per siklus dan deretan beruntun
    o("3. Bentuk kehilangan per siklus (jumlah paket hilang dalam satu siklus 10 paket)")
    per_siklus = collections.defaultdict(collections.Counter)
    for awal, c in siklus.items():
        h = sum(1 for s in c["seqs"] if s not in data)
        j = next(t["jam"] for t in tx if t["seq"] == c["seqs"][0])
        grp = "J1-J2" if j in ("J1", "J2") else "J3 dst"
        per_siklus[grp][h] += 1
        c["hilang"] = h; c["jam"] = j
    for grp in ("J1-J2", "J3 dst"):
        o("%s: %s" % (grp, ", ".join("%d hilang: %d siklus" % (h, n) for h, n in sorted(per_siklus[grp].items()))))
    run, runs = [], []
    for t in tx:
        if t["hilang"]:
            run.append(t)
        elif run:
            runs.append(run); run = []
    if run:
        runs.append(run)
    pj = collections.Counter(min(len(r), 11) for r in runs)
    o("Deretan paket hilang beruntun (menurut urutan TX): %d deretan; panjang: %s"
      % (len(runs), ", ".join("%s: %d" % ("%d" % L if L < 11 else ">=11", n) for L, n in sorted(pj.items()))))
    panjang = sorted(runs, key=len, reverse=True)[:8]
    o("Deretan terpanjang (seq awal..akhir, panjang, jam, menit ke-, keterangan):")
    for r in panjang:
        o("  %d..%d, %d paket, %s, menit %s, %s" % (r[0]["seq"], r[-1]["seq"], len(r), r[0]["jam"],
                                                  "%.1f" % r[0]["menit"] if r[0]["menit"] is not None else "-",
                                                  r[0]["ket"]))
    o("")

    # 4. Sebaran waktu
    o("4. Sebaran waktu paket hilang dan ACK timeout per 10 menit (segmen pertama, menit dari paket pertama)")
    to_menit = []
    for awal, c in siklus.items():
        if c["hasil"] == "timeout":
            t = next(t for t in tx if t["seq"] == c["seqs"][-1])
            to_menit.append(t["menit"])
    bins = collections.Counter(int(t["menit"] // 10) for t in hilang if t["menit"] is not None)
    bins_tx = collections.Counter(int(t["menit"] // 10) for t in tx if t["menit"] is not None)
    bins_to = collections.Counter(int(m // 10) for m in to_menit if m is not None)
    o("Menit | TX | hilang | ACK timeout")
    for b in range(0, max(bins_tx) + 1):
        if b < 18 or bins.get(b, 0) >= 5 or bins_to.get(b, 0):
            o("%d-%d | %d | %d | %d" % (b * 10, b * 10 + 10, bins_tx.get(b, 0), bins.get(b, 0), bins_to.get(b, 0)))
    ada = [t["menit"] for t in hilang if t["menit"] is not None]
    o("Paket hilang terakhir yang termasuk deretan >= 3 di segmen pertama: menit %.1f"
      % max([r[0]["menit"] for r in runs if len(r) >= 3 and r[0]["menit"] is not None] or [float("nan")]))
    o("Paket hilang di segmen pertama sesudah menit 120: %d dari %d" % (sum(1 for m in ada if m >= 120), len(ada)))
    o("")

    # 5. ACK timeout
    o("5. ACK timeout: per arm, posisi siklus dalam jendela kontak, dan catatan gateway untuk siklus itu")
    to = [(awal, c) for awal, c in siklus.items() if c["hasil"] == "timeout"]
    o("Per arm (timeout/siklus): " + ", ".join(
        "Arm %d %d/%d" % (arm, sum(1 for _, c in to if c["arm"] == arm), sum(1 for c in siklus.values() if c["arm"] == arm))
        for arm in (1, 2, 3, 4)))
    o("Per arm J1-J2: " + ", ".join(
        "Arm %d %d/%d" % (arm, sum(1 for _, c in to if c["arm"] == arm and c["jam"] in ("J1", "J2")),
                          sum(1 for c in siklus.values() if c["arm"] == arm and c["jam"] in ("J1", "J2")))
        for arm in (1, 2, 3, 4)))
    kat = collections.Counter()
    for awal, c in to:
        g = ack_gw.get(awal)
        if g is None:
            kat["gateway tidak mengirim ACK (paket diterima %d)" % (len(c["seqs"]) - c["hilang"])] += 1
        else:
            kat["gateway mengirim ACK n=%d, node tidak menerimanya" % g["n"]] += 1
    for k_, n in sorted(kat.items(), key=lambda x: -x[1]):
        o("  %s: %d" % (k_, n))
    o("Urutan siklus dalam jendela kontak saat timeout: %s"
      % dict(sorted(collections.Counter(min(c["ke"], 9) for _, c in to).items())))
    o("Paket hilang pada siklus yang berakhir timeout: %s"
      % dict(sorted(collections.Counter(c["hilang"] for _, c in to).items())))
    o("")

    # 6. SNR dan RSSI gateway
    o("6. SNR dan RSSI uplink di gateway per jam per arm (median; min)")
    o("Jam | Arm 1 SNR | Arm 2 | Arm 3 | Arm 4 | RSSI Arm 1 | Arm 2 | Arm 3 | Arm 4")
    for j in urut_jam:
        sn, rs = [], []
        for arm in (1, 2, 3, 4):
            g = [data[t["seq"]] for t in tx if t["jam"] == j and t["arm"] == arm and not t["hilang"]]
            sn.append("%.1f; %.1f" % (med([d["snr"] for d in g]), min(d["snr"] for d in g)) if g else "-")
            rs.append("%d; %d" % (med([d["rssi"] for d in g]), min(d["rssi"] for d in g)) if g else "-")
        o("%s | %s | %s" % (j, " | ".join(sn), " | ".join(rs)))
    sebelum, sesudah = [], []
    for r in runs:
        i0 = bisect.bisect_left(diterima, r[0]["seq"])
        if i0 > 0:
            sebelum.append(data[diterima[i0 - 1]]["snr"])
        if i0 < len(diterima):
            sesudah.append(data[diterima[i0]]["snr"])
    semua = [d["snr"] for d in data.values()]
    o("SNR paket diterima tepat sebelum tiap deretan hilang: median %.1f, min %.1f (n=%d)"
      % (med(sebelum), min(sebelum), len(sebelum)))
    o("SNR paket diterima tepat sesudah tiap deretan hilang: median %.1f, min %.1f (n=%d)"
      % (med(sesudah), min(sesudah), len(sesudah)))
    o("SNR seluruh paket diterima: median %.1f, min %.1f, maks %.1f; paket dengan SNR < 0 dB: %d"
      % (med(semua), min(semua), max(semua), sum(1 for x in semua if x < 0)))
    o("")
    o("7. Error CRC: tidak tercatat. gateway-1.5 memanggil LoRa.enableCrc(); paket yang gagal CRC dibuang di "
      "parsePacket() pustaka dan tidak menghasilkan baris log, jadi jumlahnya tidak dapat diuraikan dari log ini.")

    teks = "\n".join(out)
    print(teks)
    with open(a.keluar + ".txt", "w", encoding="utf-8") as f:
        f.write(teks + "\n")
    with open(a.keluar + "_per_jam.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(baris_csv[0])); w.writeheader(); w.writerows(baris_csv)
    with open(a.keluar + "_paket.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["seq", "arm", "k", "jendela", "hilang", "segmen", "ts_ms_taksiran", "jam", "keterangan"])
        for t in tx:
            w.writerow([t["seq"], t["arm"], t["k"], t["jendela"], int(t["hilang"]), t["seg"],
                        "" if t["ts"] is None else round(t["ts"]), t["jam"], t["ket"]])
    print("tersimpan:", a.keluar + ".txt, _per_jam.csv, _paket.csv")


if __name__ == "__main__":
    main()
