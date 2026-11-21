"""Perekam serial kalibrasi INA219 dengan cap waktu, tersambung ulang otomatis bila USB putus.
Perintah ke node dikirim lewat berkas perintah (tulis 'Z' ke berkas itu).
Dibuka tanpa DTR/RTS; tidak mereset node.
    python log_kal.py COM11 keluaran.txt perintah.txt
"""
import datetime, os, sys, time
import serial

port, keluar, perintah = sys.argv[1], sys.argv[2], sys.argv[3]
open(perintah, "w").close()


def kini():
    return datetime.datetime.now().isoformat(timespec="seconds")


with open(keluar, "a", encoding="utf-8") as f:
    while True:
        try:
            s = serial.Serial()
            s.port = port; s.baudrate = 115200; s.timeout = 0.2; s.dtr = False; s.rts = False
            s.open()
        except serial.SerialException:
            time.sleep(1)
            continue
        f.write("# port %s terbuka %s\n" % (port, kini())); f.flush()
        buf = b""
        try:
            while True:
                if os.path.getsize(perintah) > 0:
                    with open(perintah) as p:
                        c = p.read().strip()
                    open(perintah, "w").close()
                    if c:
                        s.write(c.encode())
                        f.write("# kirim %s %s\n" % (c, kini()))
                buf += s.read(256)
                while b"\n" in buf:
                    baris, buf = buf.split(b"\n", 1)
                    f.write("%s,%s\n" % (kini(), baris.decode(errors="replace").rstrip()))
                    f.flush()
        except (serial.SerialException, OSError):
            f.write("# port %s putus %s\n" % (port, kini())); f.flush()
            try:
                s.close()
            except Exception:
                pass
            time.sleep(1)
