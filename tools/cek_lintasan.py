# -*- coding: utf-8 -*-
"""Status cepat rekaman lintasan dari log gateway rekam.py.

Menampilkan jumlah DATA, kontak (deret DATA dengan jeda <= 20 s), keputusan menurut ACK gateway, vbatt terakhir,
dan per kontak: lama, DATA, ACK, RSSI puncak dan terendah, arm yang terlihat. Baris terakhir menyebut kapan berkas
terakhir ditulis; bila lama tidak bertambah padahal motor sudah lewat, periksa jendela rekam.

ACK gateway lebih kecil dari jumlah keputusan node, karena ACK timeout hanya tercatat di log node.

Pemakaian:  python tools/cek_lintasan.py data/lapangan/1210/L05_SWU_1210_1_gateway.csv
"""
import csv
import os
import sys
import time

if len(sys.argv) != 2:
    sys.exit(__doc__)
f = sys.argv[1]
R = [x for x in csv.reader(open(f, encoding="utf-8", errors="replace")) if x]
D = [x for x in R if x[0] == "DATA" and len(x) >= 9 and x[1].isdigit()]
A = [int(x[1]) for x in R if x[0] == "ACK" and len(x) > 1 and x[1].isdigit()]
lain = [",".join(x)[:90] for x in R if x[0] not in ("DATA", "ACK", "jenis")]
print("jam PC", time.strftime("%H:%M:%S"))
if not D:
    print("belum ada DATA; baris lain:", lain[-3:])
    sys.exit()
k, cur = [], [D[0]]
for x in D[1:]:
    if int(x[1]) - int(cur[-1][1]) > 20000:
        k.append(cur)
        cur = []
    cur.append(x)
k.append(cur)
print("DATA %d, kontak %d, keputusan (ACK gateway) %d, vbatt %s" % (len(D), len(k), len(A), D[-1][6]))
for i, c in enumerate(k, 1):
    t0, t1 = int(c[0][1]), int(c[-1][1])
    na = sum(1 for a in A if t0 <= a <= t1 + 2000)
    r = [int(float(x[7])) for x in c]
    arms = "".join(sorted(set(x[4] for x in c)))
    print("  kontak %d: lama %3.0f s, DATA %3d, ACK %2d, RSSI puncak %d, min %d, arm %s" % (
        i, (t1 - t0) / 1000, len(c), na, max(r), min(r), arms))
umur = time.time() - os.path.getmtime(f)
print("berkas terakhir ditulis %s (%.0f s lalu)" % (time.strftime("%H:%M:%S", time.localtime(os.path.getmtime(f))), umur))
if lain[-2:]:
    print("baris lain terakhir:", lain[-2:])
