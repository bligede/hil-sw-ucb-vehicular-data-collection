#!/usr/bin/env python3
"""Ringkas rekaman gate 9 (pesan Pembimbing I 25 Nov 2026 butir 9): RSSI dua arah per konfigurasi dan jarak.

Uplink (node ke gateway): kolom rssi dan snr baris DATA gateway, per arm.
Downlink (gateway ke node): rssi pada baris REWARD node (RSSI ACK) dan CONTACT_WINDOW masuk (RSSI beacon).

Pemakaian:  python tools/olah_gate9.py data/gate9/G9_A0_1m [awalan lain ...]
Untuk rekaman yang bagian G dan N-nya terpisah, beri awalan bagian G dan bagian N; baris yang tidak ada
di suatu berkas cukup dilewati.
"""
import os
import re
import statistics as st
import sys


def baca(path):
    if not os.path.exists(path):
        return []
    return open(path, encoding="utf-8", errors="replace").read().splitlines()


def med(x):
    return "%.1f" % st.median(x) if x else "-"


def ringkas(awalan):
    g = baca(awalan + "_gateway.csv")
    n = baca(awalan + "_node.txt")
    up = {a: [] for a in range(1, 5)}
    snr = {a: [] for a in range(1, 5)}
    boot = 0
    for b in g:
        if b.startswith("# GATEWAY_BOOT"):
            boot += 1
        if not b.startswith("DATA,"):
            continue
        k = b.split(",")
        try:
            a = int(k[4]); up[a].append(int(k[7])); snr[a].append(float(k[8]))
        except (ValueError, IndexError, KeyError):
            pass
    ack = [int(m.group(1)) for b in n for m in [re.search(r"REWARD .*rssi=(-?\d+)", b)] if m]
    bcn = [int(m.group(1)) for b in n for m in [re.search(r"CONTACT_WINDOW masuk rssi=(-?\d+)", b)] if m]
    nama = os.path.basename(awalan)
    sel = ["%s n=%d SNR %s" % (med(up[a]), len(up[a]), med(snr[a])) if up[a] else "-" for a in range(1, 5)]
    print("%-14s up Arm1 %-22s Arm4 %-22s | ACK %s (n=%d, %s..%s) beacon %s | boot %d" % (
        nama, sel[0], sel[3], med(ack), len(ack), min(ack) if ack else "-", max(ack) if ack else "-",
        ",".join(map(str, bcn)) or "-", boot))
    return up, ack


if __name__ == "__main__":
    for aw in sys.argv[1:]:
        ringkas(aw)
