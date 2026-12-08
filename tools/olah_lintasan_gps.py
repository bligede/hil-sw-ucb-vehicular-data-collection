# -*- coding: utf-8 -*-
"""Zona kontak (R) dan kecepatan per lintasan dari jejak GPS (GPX) dan log gateway.

Masukan:
- log gateway rekam.py (<ID>_gateway.csv): DATA dengan ts_ms (jam gateway);
- log pemantau (<ID>_gateway_pantau.txt): baris "YYYY-mm-dd HH:MM:SS kontak N mulai" (jam PC laptop G);
- GPX dari HP (waktu UTC), satu titik per detik.

Cara:
1. Kontak = deret DATA dengan jeda antarpaket <= --jeda s (baku 20 s, sama dengan pemantau).
2. Jam gateway -> jam PC: selisih (jam PC baris "kontak N mulai" - ts_ms paket pertama kontak N). Pemantau membaca
   berkas berkala, jadi jam PC tercatat sedikit sesudah paket tiba; dipakai selisih terkecil (latensi terkecil).
   Jam PC dianggap sama dengan jam GPS (tidak ada pembanding foto jam), zona waktu --utc-offset jam (baku 8, WITA).
3. Posisi GPS diproyeksikan ke sumbu jalan (komponen utama titik GPS), s dalam meter.
4. Titik node pada sumbu jalan: --node-lat/--node-lon bila ada; bila tidak, dua taksiran:
   (a) tengah antara kedua ujung putar balik (persentil 2 dan 98 nilai s),
   (b) median s pada saat RSSI uplink tertinggi tiap kontak.
5. Per kontak: s saat masuk dan keluar, jarak masuk dan keluar dari node (R_masuk, R_keluar), panjang zona,
   kecepatan rata-rata selama kontak (|s_keluar - s_masuk| / lama), keputusan (baris ACK di gateway).

Pemakaian:
  python -I tools/olah_lintasan_gps.py --gateway G.csv --pantau P.txt --gpx K.gpx [--keluar awalan]
"""
import argparse
import csv
import datetime as dt
import json
import math
import re
import statistics as st
import sys
import xml.etree.ElementTree as ET


def baca_gpx(berkas):
    akar = ET.parse(berkas).getroot()
    ns = akar.tag.split("}")[0] + "}" if akar.tag.startswith("{") else ""
    titik = []
    for p in akar.iter(ns + "trkpt"):
        w = p.find(ns + "time").text
        w = w.replace("Z", "")
        fmt = "%Y-%m-%dT%H:%M:%S.%f" if "." in w else "%Y-%m-%dT%H:%M:%S"   # sebagian GPX memuat detik pecahan
        t = dt.datetime.strptime(w, fmt).replace(tzinfo=dt.timezone.utc)
        titik.append((t.timestamp(), float(p.get("lat")), float(p.get("lon"))))
    titik.sort()
    return titik


def baca_gateway(berkas):
    data, ack = [], []
    with open(berkas, encoding="utf-8", errors="replace") as f:
        for x in csv.reader(f):
            if x and x[0] == "DATA" and len(x) >= 9:
                data.append(dict(ts=int(x[1]) / 1000.0, arm=int(x[4]), rssi=int(float(x[7]))))
            elif x and x[0] == "ACK" and len(x) >= 2:
                ack.append(int(x[1]) / 1000.0)
    return data, ack


def baca_pantau(berkas, utc_offset):
    hasil = {}
    zona = dt.timezone(dt.timedelta(hours=utc_offset))
    with open(berkas, encoding="utf-8", errors="replace") as f:
        for b in f:
            m = re.match(r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) kontak (\d+) mulai", b)
            if m:
                t = dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S").replace(tzinfo=zona)
                hasil[int(m.group(2))] = t.timestamp()
    return hasil


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gateway", required=True)
    ap.add_argument("--pantau", required=True)
    ap.add_argument("--gpx", required=True)
    ap.add_argument("--jeda", type=float, default=20.0)
    ap.add_argument("--utc-offset", type=float, default=8.0)
    ap.add_argument("--node-lat", type=float)
    ap.add_argument("--node-lon", type=float)
    ap.add_argument("--keluar")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    gps = baca_gpx(a.gpx)
    data, ack = baca_gateway(a.gateway)
    pantau = baca_pantau(a.pantau, a.utc_offset)

    # kontak
    kontak, cur = [], []
    for d in data:
        if cur and d["ts"] - cur[-1]["ts"] > a.jeda:
            kontak.append(cur)
            cur = []
        cur.append(d)
    if cur:
        kontak.append(cur)

    # jam gateway -> epoch
    sel = [pantau[i + 1] - k[0]["ts"] for i, k in enumerate(kontak) if (i + 1) in pantau]
    if not sel:
        sys.exit("tidak ada baris 'kontak N mulai' di berkas pemantau")
    geser = min(sel)

    # sumbu jalan
    lat0 = st.mean(p[1] for p in gps)
    lon0 = st.mean(p[2] for p in gps)
    kx = 111320.0 * math.cos(math.radians(lat0))
    ky = 110540.0
    xy = [((p[2] - lon0) * kx, (p[1] - lat0) * ky) for p in gps]
    mx, my = st.mean(x for x, _ in xy), st.mean(y for _, y in xy)
    sxx = sum((x - mx) ** 2 for x, _ in xy)
    syy = sum((y - my) ** 2 for _, y in xy)
    sxy = sum((x - mx) * (y - my) for x, y in xy)
    sudut = 0.5 * math.atan2(2 * sxy, sxx - syy)
    ux, uy = math.cos(sudut), math.sin(sudut)
    s_gps = [(x - mx) * ux + (y - my) * uy for x, y in xy]
    lateral = [abs(-(x - mx) * uy + (y - my) * ux) for x, y in xy]
    t_gps = [p[0] for p in gps]

    def s_pada(t):
        if t < t_gps[0] or t > t_gps[-1]:
            return None
        lo, hi = 0, len(t_gps) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            if t_gps[m] <= t:
                lo = m
            else:
                hi = m
        if t_gps[hi] == t_gps[lo]:
            return s_gps[lo]
        f = (t - t_gps[lo]) / (t_gps[hi] - t_gps[lo])
        return s_gps[lo] + f * (s_gps[hi] - s_gps[lo])

    ss = sorted(s_gps)
    ujung_a, ujung_b = ss[int(0.02 * len(ss))], ss[int(0.98 * len(ss))]
    node_tengah = (ujung_a + ujung_b) / 2
    puncak = []
    for k in kontak:
        dmax = max(k, key=lambda d: d["rssi"])
        s = s_pada(dmax["ts"] + geser)
        if s is not None:
            puncak.append(s)
    node_puncak = st.median(puncak) if puncak else None
    if a.node_lat is not None:
        x, y = (a.node_lon - lon0) * kx, (a.node_lat - lat0) * ky
        node_s, cara = (x - mx) * ux + (y - my) * uy, "koordinat node"
    else:
        node_s, cara = node_tengah, "tengah kedua ujung putar balik"

    L = []
    L.append("ZONA KONTAK DARI GPS  gateway %s" % a.gateway)
    L.append("  GPX %s: %d titik, %s s/d %s (UTC%+g)" % (
        a.gpx, len(gps),
        dt.datetime.fromtimestamp(t_gps[0], dt.timezone(dt.timedelta(hours=a.utc_offset))).strftime("%H:%M:%S"),
        dt.datetime.fromtimestamp(t_gps[-1], dt.timezone(dt.timedelta(hours=a.utc_offset))).strftime("%H:%M:%S"),
        a.utc_offset))
    L.append("  jam gateway -> jam PC: selisih terkecil dari %d kontak (sebaran %.1f s)" % (len(sel), max(sel) - min(sel)))
    L.append("  sumbu jalan: ujung putar balik s = %.0f m dan %.0f m (panjang %.0f m), lateral median %.1f m" % (
        ujung_a, ujung_b, ujung_b - ujung_a, st.median(lateral)))
    L.append("  titik node: %s (s = %.0f m); taksiran dari puncak RSSI s = %s m (selisih %s m)" % (
        cara, node_s, "%.0f" % node_puncak if node_puncak is not None else "-",
        "%.0f" % (node_puncak - node_s) if node_puncak is not None else "-"))
    L.append("")
    L.append("  Kontak | arah | lama s | keputusan (ACK) | R masuk m | R keluar m | panjang zona m | kec. km/jam | RSSI puncak")
    hasil = []
    for i, k in enumerate(kontak, 1):
        t0, t1 = k[0]["ts"] + geser, k[-1]["ts"] + geser
        s0, s1 = s_pada(t0), s_pada(t1)
        n_ack = sum(1 for t in ack if k[0]["ts"] <= t <= k[-1]["ts"] + 2.0)
        if s0 is None or s1 is None:
            L.append("  %d | di luar rentang GPX" % i)
            continue
        arah = "naik" if s1 > s0 else "turun"
        lama = t1 - t0
        kec = abs(s1 - s0) / lama * 3.6 if lama > 0 else float("nan")
        r_in = (s0 - node_s) if arah == "naik" else (node_s - s0)
        r_out = (s1 - node_s) if arah == "naik" else (node_s - s1)
        h = dict(kontak=i, arah=arah, lama_s=round(lama, 1), keputusan_ack=n_ack, r_masuk_m=round(-r_in, 1),
                 r_keluar_m=round(r_out, 1), panjang_m=round(abs(s1 - s0), 1), kec_kmj=round(kec, 1),
                 rssi_puncak=max(d["rssi"] for d in k))
        hasil.append(h)
        L.append("  %d | %s | %.0f | %d | %.0f | %.0f | %.0f | %.1f | %d" % (
            i, arah, lama, n_ack, -r_in, r_out, abs(s1 - s0), kec, h["rssi_puncak"]))
    if hasil:
        L.append("")
        L.append("  R masuk (m sebelum node): median %.0f (%.0f..%.0f); R keluar (m sesudah node): median %.0f (%.0f..%.0f)" % (
            st.median(h["r_masuk_m"] for h in hasil), min(h["r_masuk_m"] for h in hasil), max(h["r_masuk_m"] for h in hasil),
            st.median(h["r_keluar_m"] for h in hasil), min(h["r_keluar_m"] for h in hasil), max(h["r_keluar_m"] for h in hasil)))
        L.append("  panjang zona median %.0f m; kecepatan selama kontak median %.1f km/jam (%.1f..%.1f)" % (
            st.median(h["panjang_m"] for h in hasil), st.median(h["kec_kmj"] for h in hasil),
            min(h["kec_kmj"] for h in hasil), max(h["kec_kmj"] for h in hasil)))
    # (c) batas masuk per arah dalam s mutlak: bila zona simetris, titik node = tengah kedua batas masuk
    s_masuk = {"naik": [], "turun": []}
    for h in hasil:
        if h["panjang_m"] >= 60:   # kontak terpotong tidak dipakai
            s_masuk[h["arah"]].append(node_s - h["r_masuk_m"] if h["arah"] == "naik" else node_s + h["r_masuk_m"])
    if s_masuk["naik"] and s_masuk["turun"]:
        bn, bt = st.median(s_masuk["naik"]), st.median(s_masuk["turun"])
        L.append("  batas masuk (s mutlak, median kontak >= 60 m): arah naik %.0f m, arah turun %.0f m; tengahnya s = %.0f m"
                 " -> bila zona simetris terhadap node: R deteksi sekitar %.0f m per sisi" % (bn, bt, (bn + bt) / 2, (bt - bn) / 2))
    teks = "\n".join(L)
    print(teks)
    if a.keluar:
        with open(a.keluar + ".txt", "w", encoding="utf-8") as f:
            f.write(teks + "\n")
        with open(a.keluar + ".json", "w", encoding="utf-8") as f:
            json.dump(dict(node_s=node_s, node_cara=cara, node_puncak_s=node_puncak, geser_jam=geser, kontak=hasil),
                      f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
