# Catatan lapangan eksperimen utama sesi 4, Kamis 10 Desember 2026

Disusun 12 Des 2026 malam dari berkas rekaman, penanda di berkas gateway, log penyambung otomatis, dan catatan
checkpoint (tidak ada catatan_cepat untuk hari ini).

Lokasi: Ruas Jalan Prabu Udayana di sekitar gedung Lecture Building, Kampus Universitas Udayana, Bukit Jimbaran
(titik node sama dengan 5-9 Des). Antena node 66 cm.
Isi sesi: SW-UCB kelas L (L05, L15, L30) dengan satu agen, blok acuan pembuka dan penutup (sweep_lemah).
Gateway: gateway-1.5, daya dari powerbank; sambungan ke laptop G lewat CP2102 (data saja).
Laptop G: gateway COM11. Laptop N: node COM5, D:\T45.
Pembanding geser: acuan_hari1_antena_sejajar.json. Tegangan sel awal sesi 4,2 V; sesudah sakelar dimatikan (multimeter,
sekitar 16:05) 4,041 V.

## Flash node

Esptool 5.3.1 milik Python312, MAC ac:67:b2:3c:84:24, write-flash "Hash of data verified", verify-flash "digest matched".

| Jam berkas bukti | Biner | Bukti | Dipakai untuk |
|---|---|---|---|
| 08:44 | node-1.3-sweep_lemah_d33e825 | flash_verify_node_sweep_lemah.txt | ACUAN_1210_AWAL..AWAL_3 |
| 11:09 | node-1.3-swucb_lemah_d33e825 | flash_verify_node_swucb_lemah.txt | L05, L15, L30 SW-UCB |
| 15:37 | node-1.3-sweep_lemah_d33e825 | flash_verify_node_sweep_lemah_sore.txt | ACUAN_1210_AKHIR, AKHIR_2 |

## Urutan rekaman

| Rekaman | Jam | Status | Keterangan |
|---|---|---|---|
| ACUAN_1210_AWAL | 10:47:52-10:53:31 | tidak dipakai, DITANDAI | dihentikan atas aba-aba ulang Wahyu; geser +10/+10/+9/+10 dB, downlink +10 dB; hilang 2/431; energi tidak lulus pada Arm 1-3 (blok pertama sesudah node dinyalakan) |
| ACUAN_1210_AWAL_2 | 10:54:20-10:59:28 | tidak dipakai, DITANDAI | geser +6/+7/+6/+7 dB, downlink +7 dB; hilang 3/441; energi lulus |
| ACUAN_1210_AWAL_3 | 11:00:21-11:05:29 | pembuka sesi, tidak ditandai | geser +1/+2/+1/+1 dB, downlink +1 dB; hilang 0/441; energi lulus |
| (flash) | 11:09 | | swucb_lemah |
| L05_SWU_1210_1 | 11:18:38-12:06:33 | sah (sebagian) | log node t = 37..332 (296 keputusan); CP2102 putus 1 kali, lanjut di _lanjut 11:58:02 |
| L15_SWU_1210_1 | 12:09:37-13:14:15 | sah | t = 333..627 (295 keputusan); CP2102 putus 2 kali dan macet 1 kali tanpa error (12:50:28, dua lintasan tanpa DATA); bagian _lanjut, _lanjut2, _lanjut3 |
| L30_SWU_1210_1 | 13:15:29-14:13:24 | sah | t = 628..878 (251 keputusan); CP2102 putus/macet 6 kali (13:18-13:33), bagian _lanjut.._lanjut6 |
| (tanpa log) | 14:14:28-14:34:23 | tidak tercatat | t = 879..1010 (132 keputusan) tidak ada di log node mana pun dan tidak ada rekam gateway. Sebabnya belum diketahui |
| L30_SWU_1210_1 sambungan | 14:34:41-14:52:43 | sah | log node L30_SWU_1210_1_lanjut_node.txt, t = 1011..1066 (56 keputusan); gateway _lanjut7.._lanjut15, CP2102 putus 9 kali, disambung otomatis; berakhir karena port COM11 hilang 14:52:43 |
| L05_SWU_1210_1 sambungan | 15:01:58-15:28:34 | sah, penyimpangan | log node L05_SWU_1210_1_lanjut_node.txt, t = 1067..1214 (148 keputusan); gateway L05_SWU_1210_1_sambung; agen sama sesudah L15 dan L30 (pilihan A Wahyu) |
| (flash) | 15:37 | | sweep_lemah |
| ACUAN_1210_AKHIR | 15:43:09-15:48:40 | tidak dipakai, DITANDAI | geser +5/+5/+5/+5 dB, downlink +5 dB; hilang 0/485; energi lulus |
| ACUAN_1210_AKHIR_2 | 15:51:27-15:56:58 | penutup sesi, DITANDAI | geser -3/-2/-3/-4 dB (Arm 4 lewat batas), downlink -2 dB; hilang 0/477; energi lulus |

RESET AGEN SW-UCB tidak ada di log node hari ini: log node L05_SWU_1210_1 dimulai 11:18:20 (baris Bangun t=36,
keputusan pertama UPD t=37), jadi reset agen sesudah flash 11:09 dan 36 keputusan pertama (t = 1..36) tidak tercatat
(keputusan pertama sesudah reset bernomor t=1, seperti di log K05_SWU_1212_1). Sebabnya belum diketahui. Akibatnya replay
agen dari nol tidak dapat dijalankan untuk sesi ini.

Pembacaan CP2102 terhenti 19 kali sepanjang hari (16 SerialException, 2 macet tanpa error, 1 tidak menjawab). USB
selective suspend dimatikan 13:20; gangguan tetap terjadi. Sebabnya belum diketahui. Penyambung otomatis dipakai sejak
13:25 (log L30_SWU_1210_1_sambung_otomatis.txt, L05_SWU_1210_1_sambung_otomatis.txt).

## Kuota (tools/kuota_gps.py MODE lalu, dihitung ulang 12 Des malam dengan alat yang sudah diperbaiki; angka sama)

| Skenario | Rekaman | Keputusan node | Tercatat gateway | Sah | Lintasan, kecepatan |
|---|---|---|---|---|---|
| L05 (4-6 km/jam) | L05_SWU_1210_1 | 296 | 293 | 157 | 10 lintasan 5,4-6,6 km/jam; cepat 109, tanpa GPS 25, diam 2 |
| L05 | L05_SWU_1210_1_lanjut (sore) | 148 | 144 | 138 | 4 lintasan 5,0-5,8 km/jam; diam 6 |
| L15 (12-18 km/jam) | L15_SWU_1210_1 | 295 | 236 | 235 | 26 lintasan 13,5-17,7 km/jam; diam 1 |
| L30 (24-36 km/jam) | L30_SWU_1210_1 | 251 | 222 | 215 | 40 lintasan 23,0-32,2 km/jam; diam 7 |
| L30 | L30_SWU_1210_1_lanjut (sambungan) | 56 | 47 | 47 | 10 lintasan 28,4-33,3 km/jam |

L05 157 + 138 = 295 (bagian sore = penyimpangan, agen sama sesudah L15 dan L30), L15 235, L30 215 + 47 = 262.
Berkas: KUOTA_<ID>.csv, KEP_<ID>.csv, KUOTA_<ID>_stdout.txt. GGLOB: L05 sore L05_SWU_1210_1_sambung,
L30 sambungan L30_SWU_1210_1_lanjut*.

Pilihan arm SW-UCB fase tunak (sah) ada di data/lapangan/A2_SKENARIO_1212.

## Temuan

- Blok acuan pagi bergeser +6..+10 dB (AWAL, AWAL_2) sebelum AWAL_3 +1..+2 dB; blok sore AKHIR +5 dB lalu AKHIR_2
  -2..-4 dB. Sebabnya belum diketahui.
- Empat lintasan L05 pagi di atas 6 km/jam gugur (lintasan 2, 4, 9, 10: 6,6/6,1/6,1/6,6 km/jam, 109 keputusan);
  lintasan 8 tanpa GPS (25 keputusan). Target waktu kontak 145 s yang disarankan operator G
  terlalu pendek untuk zona L05 swucb_lemah hari ini (lama kontak 200-207 s pada 5,2-5,3 km/jam). Kesalahan saran
  operator G, dicatat.
- Pembacaan CP2102 putus jauh lebih sering saat motor berjalan cepat (L30) dibanding L05. Sebabnya belum diketahui.
