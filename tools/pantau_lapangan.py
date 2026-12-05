"""Pemantau log langsung untuk sesi lapangan (arahan Pembimbing I 2 Des 2026 butir 2, 3, dan 12).

Pemantau HANYA MEMBACA berkas yang sedang ditulis tools/rekam.py. Port serial tidak disentuh, jadi bila pemantau
ditutup atau macet, rekaman tetap berjalan. Jalankan di jendela terminal kedua sesudah rekam.py mulai.

    python tools/pantau_lapangan.py --gateway data/lapangan/0512/T45_050_LOS_1_gateway.csv
    python tools/pantau_lapangan.py --gateway G_gateway.csv --node N_node.txt --diam-maks 0
    python tools/pantau_lapangan.py --gateway data/b1_semalam/B1_SEMALAM_02_gateway.csv --sekali   (uji)

Yang ditampilkan:
- arm terpilih (arm pada paket terakhir) beserta TP dan CR, deret arm 12 keputusan terakhir, dan bagian tiap arm
  pada 50 keputusan terakhir (keputusan = baris ACK gateway; arm diambil dari paket DATA siklus itu);
- RSSI dan SNR paket terakhir, vbatt node (dikirim di muatan), paket hilang total dan pada 100 seq terakhir;
- kontak: satu kontak berakhir bila tidak ada DATA selama --jeda-kontak detik (waktu gateway); jumlah kontak
  dipakai untuk menghitung lintasan atau contact window;
- dari log node (bila diberikan): reward terakhir, RSSI ACK, RSSI beacon saat masuk window, ACK timeout.

Alarm (bunyi dan baris merah, juga dicatat ke <berkas gateway>_pantau.txt sebagai bukti pemantauan):
- GATEWAY_BOOT, FATAL, RADIO_REINIT, NODE_RESET di log gateway; rst:, BATTERY_GUARD di log node;
- median vbatt 10 paket terakhir di bawah 3,95 V: HENTIKAN REKAMAN (butir 3);
- median vbatt 10 paket pertama tidak di atas 4,15 V: sesi tidak memenuhi syarat mulai (butir 3);
- berkas gateway tidak bertambah selama --diam-maks detik (0 = mati, untuk lintasan bergerak).
"""
import argparse, collections, os, re, statistics as st, sys, time

ARM = {1: "TP 5 dBm CR 4/5", 2: "TP 10 dBm CR 4/5", 3: "TP 14 dBm CR 4/7", 4: "TP 20 dBm CR 4/8"}
V_MULAI, V_HENTI = 4.15, 3.95

MERAH, KUNING, HIJAU, TEBAL, BIASA = "\x1b[91m", "\x1b[93m", "\x1b[92m", "\x1b[1m", "\x1b[0m"


def bunyi():
    try:
        import winsound
        winsound.Beep(1800, 350)
    except Exception:
        sys.stdout.write("\a")


class Ekor:
    """Membaca baris baru dari berkas yang sedang ditulis proses lain."""

    def __init__(self, path):
        self.path, self.pos, self.sisa, self.t_tumbuh = path, 0, b"", time.time()

    def baca(self):
        if not self.path or not os.path.exists(self.path):
            return []
        ukuran = os.path.getsize(self.path)
        if ukuran < self.pos:               # berkas dibuat ulang
            self.pos, self.sisa = 0, b""
        if ukuran == self.pos:
            return []
        with open(self.path, "rb") as f:
            f.seek(self.pos)
            d = f.read()
        self.pos += len(d)
        self.t_tumbuh = time.time()
        d = self.sisa + d
        baris = d.split(b"\n")
        self.sisa = baris.pop()
        return [b.decode("utf-8", "replace").rstrip("\r") for b in baris]


class Keadaan:
    def __init__(self, a):
        self.a = a
        self.data_n = 0
        self.seq_arm = {}
        self.seq_akhir = None
        self.hilang = 0
        self.kirim = 0
        self.hilang_seq = collections.deque(maxlen=100)   # 1 = hilang, 0 = diterima, per seq
        self.terakhir = None
        self.v = collections.deque(maxlen=10)
        self.v_awal = []
        self.keputusan = collections.deque(maxlen=50)     # (arm, n)
        self.ack_n = 0
        self.ack_per_arm = {}
        self.kontak = 0
        self.kontak_ts0 = None
        self.kontak_paket = 0
        self.ts_akhir = None
        self.alarm = []          # (waktu, teks)
        self.alarm_tetap = {}    # kunci -> teks, tampil terus
        self.node = dict(reward=None, ack_rssi=None, beacon=None, timeout=0, masuk=0, mode="", ambang="",
                         versi="", vbatt=None, keluar="", n_reward=0)
        self.gw_selesai = False
        self.log = None
        if a.gateway:
            dasar = os.path.splitext(a.gateway)[0]
            try:
                self.log = open(dasar + "_pantau.txt", "a", encoding="utf-8")
                self.log.write("# pantau mulai %s\n" % time.strftime("%Y-%m-%d %H:%M:%S"))
                self.log.flush()
            except OSError:
                self.log = None

    def catat(self, teks, kunci=None, bunyikan=True):
        w = time.strftime("%H:%M:%S")
        self.alarm.append((w, teks))
        self.alarm = self.alarm[-8:]
        if kunci:
            self.alarm_tetap[kunci] = "%s %s" % (w, teks)
        if self.log:
            self.log.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), teks))
            self.log.flush()
        if bunyikan and not self.a.sekali:
            bunyi()

    # ---------------- gateway ----------------
    def gateway(self, b):
        if b.startswith("# GATEWAY_BOOT"):
            self.catat("GATEWAY MENYALA ULANG (%s): blok/lintasan ini diulang" % b[2:], "boot")
            self.seq_akhir = None
            return
        for k in ("FATAL", "RADIO_REINIT", "NODE_RESET"):
            if k in b:
                self.catat("gateway: " + b.strip("# "), None if k != "FATAL" else "fatal")
                if k == "NODE_RESET":
                    self.seq_akhir = None
                return
        if b.startswith("# rekam selesai"):
            self.gw_selesai = True
            return
        p = b.split(",")
        if p[0] == "DATA" and len(p) >= 9:
            try:
                ts, seq, arm = int(p[1]), int(p[3]), int(p[4])
                vb, rssi, snr = float(p[6]), int(p[7]), float(p[8])
            except ValueError:
                return
            self.data_n += 1
            self.seq_arm[seq] = arm
            if len(self.seq_arm) > 5000:
                for s in sorted(self.seq_arm)[:1000]:
                    del self.seq_arm[s]
            if self.seq_akhir is not None and seq > self.seq_akhir:
                celah = seq - self.seq_akhir - 1
                if celah < 500:
                    self.hilang += celah
                    self.kirim += celah
                    self.hilang_seq.extend([1] * celah)
            self.kirim += 1
            self.hilang_seq.append(0)
            self.seq_akhir = seq if self.seq_akhir is None or seq > self.seq_akhir else self.seq_akhir
            # kontak
            if self.ts_akhir is None or ts - self.ts_akhir > self.a.jeda_kontak * 1000 or ts < self.ts_akhir:
                self.kontak += 1
                self.kontak_ts0, self.kontak_paket = ts, 0
                if self.kontak > 1 or self.data_n == 1:
                    self.catat("kontak %d mulai (arm %d, RSSI %d dBm)" % (self.kontak, arm, rssi),
                               bunyikan=self.a.bunyi_kontak)
            self.kontak_paket += 1
            self.ts_akhir = ts
            self.terakhir = dict(ts=ts, seq=seq, arm=arm, vbatt=vb, rssi=rssi, snr=snr, jam=time.strftime("%H:%M:%S"))
            self.v.append(vb)
            if len(self.v_awal) < 10:
                self.v_awal.append(vb)
                if len(self.v_awal) == 10 and st.median(self.v_awal) <= V_MULAI:
                    self.catat("vbatt awal %.2f V tidak di atas %.2f V: sesi tidak memenuhi syarat mulai (butir 3)"
                               % (st.median(self.v_awal), V_MULAI), "mulai")
            if len(self.v) == 10 and st.median(self.v) < V_HENTI and "henti" not in self.alarm_tetap:
                self.catat("vbatt %.3f V di bawah %.2f V: HENTIKAN REKAMAN, ganti sel (butir 3)"
                           % (st.median(self.v), V_HENTI), "henti")
        elif p[0] == "ACK" and len(p) >= 5:
            try:
                n, s0 = int(p[3]), int(p[4])
            except ValueError:
                return
            arm = next((self.seq_arm[s] for s in range(s0, s0 + 10) if s in self.seq_arm), None)
            self.keputusan.append((arm, n))
            self.ack_n += 1
            self.ack_per_arm[arm] = self.ack_per_arm.get(arm, 0) + 1

    # ---------------- node ----------------
    def node_baris(self, b):
        nd = self.node
        m = re.match(r"REWARD pdr=([\d.]+) .*r=(-?[\d.]+) rssi=(-?\d+)", b)
        if m:
            nd["reward"] = (float(m.group(1)), float(m.group(2)))
            nd["ack_rssi"] = int(m.group(3))
            nd["n_reward"] += 1
            return
        if "ACK timeout" in b:
            nd["timeout"] += 1
            return
        m = re.match(r"CONTACT_WINDOW masuk rssi=(-?\d+)", b)
        if m:
            nd["beacon"] = int(m.group(1))
            nd["masuk"] += 1
            return
        if b.startswith("CONTACT_WINDOW keluar"):
            nd["keluar"] = b.split(":", 1)[-1].strip()
            return
        m = re.search(r"Node sensor\s+(\S+)", b)
        if m:
            nd["versi"] = m.group(1)
        m = re.search(r"^\s+mode=(\S+)", b)
        if m:
            nd["mode"] = m.group(1)
        m = re.search(r"RSSI detect=(-?\d+) exit=(-?\d+)", b)
        if m:
            nd["ambang"] = "%s/%s" % m.groups()
        m = re.match(r"Bangun: .*vbatt=([\d.]+)V", b)
        if m:
            nd["vbatt"] = float(m.group(1))
        if b.startswith("TX seq="):
            nd["tx_terlihat"] = True
        # Boot di awal berkas (sebelum TX pertama) adalah awal rekaman, bukan kejadian.
        if b.startswith("rst:") and "DEEPSLEEP_RESET" not in b and nd.get("tx_terlihat"):
            self.catat("node menyala ulang: " + b[:40], "node_rst")
        elif "BATTERY_GUARD masuk" in b:
            self.catat("node masuk BATTERY_GUARD: " + b, "guard")
        elif b.startswith("RESET AGEN"):
            self.catat("node: " + b[:70], bunyikan=False)


def layar(k, ekor_g, ekor_n):
    a = k.a
    L = []
    L.append(TEBAL + "PEMANTAU LAPANGAN  %s" % time.strftime("%Y-%m-%d %H:%M:%S") + BIASA)
    L.append("gateway: %s" % (a.gateway or "-"))
    if a.node:
        L.append("node   : %s" % a.node)
    # Salah ketik nama berkas (mis. akhiran _node.txt terlewat) membuat pemantau diam tanpa tanda; tampilkan merah.
    for jenis, berkas, akhiran in (("gateway", a.gateway, "_gateway.csv"), ("node", a.node, "_node.txt")):
        if berkas and not os.path.exists(berkas):
            L.append(MERAH + TEBAL + "!! berkas %s TIDAK ADA: %s  (cek ID dan akhiran %s)" % (jenis, berkas, akhiran)
                     + BIASA)
    if k.alarm_tetap:
        for t in k.alarm_tetap.values():
            L.append(MERAH + TEBAL + "!! " + t + BIASA)
    t = k.terakhir
    if t:
        L.append("")
        L.append(TEBAL + "  ARM TERPILIH: %d   (%s)" % (t["arm"], ARM.get(t["arm"], "?")) + BIASA)
        deret = " ".join(str(x[0]) if x[0] else "?" for x in list(k.keputusan)[-12:])
        L.append("  12 keputusan terakhir: %s" % (deret or "-"))
        if k.keputusan:
            c = collections.Counter(x[0] for x in k.keputusan)
            n = len(k.keputusan)
            L.append("  bagian pada %d keputusan terakhir: " % n +
                     "  ".join("Arm %d %3.0f%%" % (i, 100.0 * c.get(i, 0) / n) for i in (1, 2, 3, 4)))
        L.append("")
        L.append("  paket terakhir %s: seq %d, RSSI %d dBm, SNR %.1f dB" % (t["jam"], t["seq"], t["rssi"], t["snr"]))
        vm = st.median(k.v) if k.v else None
        warna = MERAH if vm is not None and vm < V_HENTI else (KUNING if vm is not None and vm < 4.0 else HIJAU)
        L.append("  vbatt node (median 10 paket): " + warna + "%.3f V" % vm + BIASA +
                 "   batas henti %.2f V, syarat mulai > %.2f V" % (V_HENTI, V_MULAI))
        h100 = sum(k.hilang_seq)
        L.append("  DATA %d, paket hilang %d dari %d (%.2f %%), pada 100 seq terakhir %d"
                 % (k.data_n, k.hilang, k.kirim, 100.0 * k.hilang / k.kirim if k.kirim else 0, h100))
        L.append("  keputusan (ACK gateway) %d: " % k.ack_n +
                 ", ".join("Arm %d %d" % (i, k.ack_per_arm.get(i, 0)) for i in (1, 2, 3, 4)) +
                 "; kontak %d, kontak berjalan %d paket, %.0f s"
                 % (k.kontak, k.kontak_paket, (t["ts"] - k.kontak_ts0) / 1000.0 if k.kontak_ts0 else 0))
    elif a.gateway:   # tanpa --gateway bagian ini tidak berarti; jangan tampilkan (laptop N hanya memantau node)
        L.append("")
        L.append("  belum ada baris DATA gateway")
    diam = time.time() - ekor_g.t_tumbuh if a.gateway else 0
    if a.gateway:
        s = "  berkas gateway terakhir bertambah %.0f s lalu" % diam
        if a.diam_maks and diam > a.diam_maks and not k.gw_selesai:
            s = MERAH + TEBAL + s + "  >> GATEWAY DIAM, periksa LED dan catu" + BIASA
        L.append(s)
        if k.gw_selesai:
            L.append(KUNING + "  rekam.py sudah selesai menulis berkas gateway" + BIASA)
    if a.node:
        nd = k.node
        L.append("")
        L.append("  NODE %s mode %s ambang %s" % (nd["versi"] or "-", nd["mode"] or "-", nd["ambang"] or "-"))
        L.append("  keputusan node %d (reward %d + ACK timeout %d)" % (nd["n_reward"] + nd["timeout"],
                                                                      nd["n_reward"], nd["timeout"]))
        rw = "pdr %.2f r %.3f" % nd["reward"] if nd["reward"] else "-"
        L.append("  reward terakhir %s, RSSI ACK %s, RSSI beacon masuk %s, masuk window %d, ACK timeout %d, "
                 "keluar terakhir: %s" % (rw, nd["ack_rssi"] if nd["ack_rssi"] is not None else "-",
                                          nd["beacon"] if nd["beacon"] is not None else "-", nd["masuk"],
                                          nd["timeout"], nd["keluar"] or "-"))
        if a.gateway is None:
            L.append("  berkas node terakhir bertambah %.0f s lalu" % (time.time() - ekor_n.t_tumbuh))
    if k.alarm:
        L.append("")
        L.append("  catatan:")
        for w, x in k.alarm[-6:]:
            L.append("   %s %s" % (w, x))
    L.append("")
    L.append("  Ctrl+C menutup pemantau saja; rekaman tetap berjalan.")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description="Pemantau log langsung (hanya membaca berkas rekam.py).")
    ap.add_argument("--gateway", help="berkas _gateway.csv yang sedang direkam")
    ap.add_argument("--node", help="berkas _node.txt yang sedang direkam (bila node direkam di laptop yang sama)")
    ap.add_argument("--diam-maks", type=float, default=90,
                    help="alarm bila berkas gateway tidak bertambah selama sekian detik; 0 = mati (lintasan)")
    ap.add_argument("--jeda-kontak", type=float, default=20, help="jeda DATA (detik) yang memisahkan dua kontak")
    ap.add_argument("--bunyi-kontak", action="store_true", help="bunyi juga saat kontak baru mulai")
    ap.add_argument("--sekali", action="store_true", help="baca seluruh berkas, tampilkan sekali, keluar (uji)")
    ap.add_argument("--selang", type=float, default=1.0, help="selang segar layar (detik)")
    a = ap.parse_args()
    if not a.gateway and not a.node:
        ap.error("sebutkan --gateway dan/atau --node")
    os.system("")                       # aktifkan kode warna ANSI di konsol Windows
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    k = Keadaan(a)
    eg, en = Ekor(a.gateway), Ekor(a.node)
    try:
        while True:
            for b in eg.baca():
                k.gateway(b)
            for b in en.baca():
                k.node_baris(b)
            teks = layar(k, eg, en)
            if a.sekali:
                print(re.sub(r"\x1b\[\d+m", "", teks))
                break
            sys.stdout.write("\x1b[H\x1b[J" + teks + "\n")
            sys.stdout.flush()
            if "henti" in k.alarm_tetap and int(time.time()) % 10 == 0:
                bunyi()
            time.sleep(a.selang)
    except KeyboardInterrupt:
        pass
    if k.log:
        k.log.write("# pantau selesai %s\n" % time.strftime("%Y-%m-%d %H:%M:%S"))
        k.log.close()


if __name__ == "__main__":
    main()
