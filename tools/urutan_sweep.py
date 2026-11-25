#!/usr/bin/env python3
"""Bangun ulang dan periksa urutan acak mode sweep node-1.3 (Arahan Revisi Tesis 25 Nov 2026 B.1).

Firmware (node/src/modules/fsm.cpp, fsm_sweep_putaran_baru) mengacak urutan keempat arm
tiap putaran dengan Fisher-Yates di atas pembangkit xorshift32 yang dibenihi nilai pada
baris "SWEEP_BENIH benih=<n>". Skrip ini memakai algoritma yang sama, sehingga:

  1. tanpa log: mencetak urutan putaran 1..P dari satu benih;
  2. dengan log node: memeriksa bahwa setiap baris "SWEEP_PUTARAN p=.. urutan=a,b,c,d"
     sama dengan hasil bangun ulang dari benih, dan bahwa arm pada baris UPD (satu per
     keputusan) mengikuti deret putaran itu tanpa loncatan.

Pemakaian:
  python tools/urutan_sweep.py --benih 123456789 --putaran 5
  python tools/urutan_sweep.py --log data/x/REKAM_node.txt
Kode keluar 0 bila log cocok.
"""

import argparse
import re
import sys

M32 = 0xFFFFFFFF
N_ARMS = 4

RE_BENIH = re.compile(r"SWEEP_BENIH benih=(\d+)")
RE_LANJUT = re.compile(r"SWEEP_LANJUT benih=(\d+) putaran=(\d+) posisi=(\d+)")
RE_PUTARAN = re.compile(r"SWEEP_PUTARAN p=(\d+) urutan=(\d),(\d),(\d),(\d)")
RE_UPD = re.compile(r"\bUPD,t=(\d+),arm=(\d+),r=")


class Pembangkit:
    """xorshift32 (Marsaglia, 2003), sama persis dengan sweep_acak() di firmware."""

    def __init__(self, benih):
        self.x = (benih & M32) or 1

    def acak(self):
        x = self.x
        x ^= (x << 13) & M32
        x ^= x >> 17
        x ^= (x << 5) & M32
        self.x = x & M32
        return self.x


def deret_putaran(benih, jumlah):
    """Daftar urutan arm bernomor 1..4 untuk putaran 1..jumlah."""
    g = Pembangkit(benih)
    hasil = []
    for _ in range(jumlah):
        u = list(range(N_ARMS))
        for i in range(N_ARMS - 1, 0, -1):
            j = g.acak() % (i + 1)
            u[i], u[j] = u[j], u[i]
        hasil.append([a + 1 for a in u])
    return hasil


def periksa_log(berkas):
    with open(berkas, "rb") as f:
        teks = f.read().decode("utf-8", "replace").replace("\x00", "")
    sesi = []          # satu sesi per baris SWEEP_BENIH
    cur = None
    for baris in teks.splitlines():
        m = RE_BENIH.search(baris)
        if m:
            cur = dict(benih=int(m.group(1)), putaran={}, upd=[])
            sesi.append(cur)
            continue
        if cur is None:
            continue
        m = RE_PUTARAN.search(baris)
        if m:
            cur["putaran"][int(m.group(1))] = [int(m.group(k)) for k in range(2, 6)]
            continue
        m = RE_UPD.search(baris)
        if m:
            cur["upd"].append(int(m.group(2)))
    if not sesi:
        print("Tidak ada baris SWEEP_BENIH; log ini bukan dari env sweep node-1.3 sejak reset agen.")
        return 1

    semua_ok = True
    for i, s in enumerate(sesi, 1):
        p_maks = max(s["putaran"]) if s["putaran"] else 0
        harap = deret_putaran(s["benih"], max(p_maks, 1))
        salah = [p for p, u in s["putaran"].items() if harap[p - 1] != u]
        hilang = [p for p in range(1, p_maks + 1) if p not in s["putaran"]]
        # Arm tiap keputusan harus mengikuti deret putaran berurutan.
        datar = [a for u in harap for a in u]
        n = len(s["upd"])
        if n > len(datar):
            datar = [a for u in deret_putaran(s["benih"], n // N_ARMS + 2) for a in u]
        beda = [k for k in range(n) if s["upd"][k] != datar[k]]
        ok = not salah and not hilang and not beda
        semua_ok &= ok
        print("Sesi %d: benih=%d putaran tercetak=%d keputusan=%d" % (i, s["benih"], len(s["putaran"]), n))
        print("  urutan tercetak sama dengan bangun ulang: %s" % ("ya" if not salah else "TIDAK, putaran %s" % salah[:5]))
        if hilang:
            print("  baris SWEEP_PUTARAN hilang: %s" % hilang[:10])
        print("  arm keputusan mengikuti deret: %s" % (
            "ya" if not beda else "TIDAK, keputusan ke-%s" % ", ".join(str(k + 1) for k in beda[:5])))
        hitung = {a: s["upd"].count(a) for a in range(1, N_ARMS + 1)}
        print("  keputusan per arm: %s" % ", ".join("Arm %d=%d" % (a, c) for a, c in hitung.items()))
    print("HASIL: %s" % ("COCOK" if semua_ok else "TIDAK COCOK"))
    return 0 if semua_ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--benih", type=int, help="benih dari baris SWEEP_BENIH")
    ap.add_argument("--putaran", type=int, default=10, help="jumlah putaran yang dicetak")
    ap.add_argument("--log", help="log node (rekam.py) untuk diperiksa")
    a = ap.parse_args()
    if a.log:
        return periksa_log(a.log)
    if a.benih is None:
        ap.error("sebutkan --benih atau --log")
    for p, u in enumerate(deret_putaran(a.benih, a.putaran), 1):
        print("putaran %d: %s" % (p, ",".join(map(str, u))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
