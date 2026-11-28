"""Olah kalibrasi INA219 terpasang, 14 Nov 2026 (SEL-B1, rakitan dengan TP4056 berproteksi)."""
import csv, statistics as st

LOG = r"D:\Wahyu\TESIS\firmware\data\kalibrasi_ina219_14nov\ina219_terpasang_14nov.txt"
SHUNT_FW = 0.1021
PROBE = 0.6
R_MENTAH = [100.2, 98.4, 99.8, 99.4, 99.8]          # Fluke, dingin, sebelum dipakai
R = [r - PROBE for r in R_MENTAH]
BANK5_DINGIN = 20.3 - PROBE                           # diukur 5 menit sesudah dilepas
BANK5_PANAS = 20.0 - PROBE                            # diukur <10 s sesudah dilepas
F_PANAS = BANK5_PANAS / BANK5_DINGIN

rows = []
with open(LOG, encoding="utf-8") as f:
    for ln in f:
        if ln.startswith("#"):
            continue
        p = ln.strip().split(",")
        if len(p) != 9 or p[1] == "detik":
            continue
        rows.append((p[0], float(p[2]), float(p[3]), float(p[4])))


def rata(akhir, detik=10, mulai=None):
    """rata-rata baris dengan cap waktu <= akhir, 'detik' baris terakhir."""
    sel = [r for r in rows if r[0] <= akhir and (mulai is None or r[0] >= mulai)][-detik:]
    return (st.mean(r[1] for r in sel), st.mean(r[2] for r in sel), st.mean(r[3] for r in sel), len(sel))


def par(rs):
    return 1.0 / sum(1.0 / x for x in rs)


# Putaran 1: Fluke rentang A seri (waktu = saat pesan masuk)
p1 = [("1R", "2026-11-14T19:20:03", 40), ("2R", "2026-11-14T19:21:15", 81), ("3R", "2026-11-14T19:22:54", 120),
      ("4R", "2026-11-14T19:23:55", 159), ("5R", "2026-11-14T19:24:56", 197)]
print("Putaran 1: Fluke A seri")
print(" titik  vbus_V  I_ina_mA  I_fluke_mA  rasio")
x1, y1 = [], []
for nm, t, fl in p1:
    vb, vs, i, n = rata(t)
    x1.append(i); y1.append(fl)
    print(f" {nm}   {vb:.3f}  {i:8.2f}  {fl:8.0f}   {fl/i:.4f}")
# regresi Fluke = a*INA + b
mx, my = st.mean(x1), st.mean(y1)
a = sum((x - mx) * (y - my) for x, y in zip(x1, y1)) / sum((x - mx) ** 2 for x in x1)
b = my - a * mx
print(f" regresi: I_fluke = {a:.4f} * I_ina + {b:+.2f} mA  -> shunt efektif {SHUNT_FW/a:.4f} ohm")

# Putaran 2: V Fluke di kaki bank / R bank
p2 = [("1V", "2026-11-14T19:34:44", 4.063, 1), ("2V", "2026-11-14T19:36:10", 4.047, 2),
      ("3V", "2026-11-14T19:36:54", 4.031, 3), ("4V", "2026-11-14T19:37:55", 4.016, 4),
      ("5V", "2026-11-14T19:39:22", 4.000, 5)]
print(f"\nPutaran 2: V/R  (R dari Fluke dikurangi probe {PROBE} ohm; faktor panas {F_PANAS:.4f})")
print(f" bank 5 dihitung dari R individu {par(R):.3f} ohm, diukur dingin {BANK5_DINGIN:.2f}, panas {BANK5_PANAS:.2f}")
print(" titik  vbus_ina  V_fluke  dV_mV  I_ina   I_ref_dingin r_dingin  I_ref_panas r_panas")
xa, yd, yp = [], [], []
for nm, t, v, k in p2:
    vb, vs, i, n = rata(t)
    rb = par(R[:k])
    idg = v / rb * 1000
    ipn = v / (rb * F_PANAS) * 1000
    xa.append(i); yd.append(idg); yp.append(ipn)
    print(f" {nm}   {vb:.3f}    {v:.3f}  {1000*(vb-v):5.1f}  {i:7.2f}  {idg:7.2f}     {idg/i:.4f}    {ipn:7.2f}     {ipn/i:.4f}")
for lab, ys in (("dingin", yd), ("panas", yp)):
    mx, my = st.mean(xa), st.mean(ys)
    a2 = sum((x - mx) * (y - my) for x, y in zip(xa, ys)) / sum((x - mx) ** 2 for x in xa)
    b2 = my - a2 * mx
    print(f" regresi ({lab}): I_ref = {a2:.4f} * I_ina + {b2:+.2f} mA -> shunt efektif {SHUNT_FW/a2:.4f} ohm")
