# Catatan lapangan eksperimen utama sesi 2, Selasa 8 Desember 2026

Lokasi: Ruas Jalan Prabu Udayana di sekitar gedung Lecture Building, Kampus Universitas Udayana, Bukit Jimbaran
(titik node sama dengan 5-7 Des). Antena node 66 cm.
Node: node-1.3-sweep_lemah_d33e825 (ambang -111/-116), di-flash 13:36 dengan esptool 5.3.1 milik Python312,
BOOT ditahan, MAC ac:67:b2:3c:84:24, write-flash "Hash of data verified", verify-flash "digest matched"
(flash_verify_node_sweep_lemah.txt). Banner di pemantau node: "RSSI detect=-111 exit=-116" (keterangan Wahyu).
Gateway: gateway-1.5, diikat di badan motor seperti K05_SWP_1207_2. Laptop G hampir menempel gateway sepanjang sesi.
Laptop G: gateway COM11. Laptop N: laptop N yang sama dengan 7 Des (sudah diperbaiki Wahyu), node COM5, D:\T45.
Pembanding geser: acuan_hari1_antena_sejajar.json. Jejak GPS HP direkam selama sesi (GPX belum disalin).

## Urutan rekaman

| Rekaman | Jam | Status | Keterangan |
|---|---|---|---|
| ACUAN_1208_AWAL | 15:34-15:40 | tidak dipakai, DITANDAI | antena node agak miring (keterangan Wahyu); node dari seq 0; geser uplink +4/+5/+4/+4 dB, ACK +5 dB; hilang 0/466; energi TIDAK LULUS -0,99..-1,47 % (sebabnya belum diketahui) |
| ACUAN_1208_AWAL_2 | 15:42-15:48 | tidak dipakai, DITANDAI | antena node masih miring; posisi laptop ditata ulang; geser +4/+5/+5/+5 dB, ACK +5 dB; hilang 0/463; energi lulus -0,15..+0,47 % |
| ACUAN_1208_AWAL_3 | 15:49-15:55 | pembuka sesi, DITANDAI (downlink) | antena node ditegakkan; geser uplink +2/+3/+2/+3 dB (lulus), ACK +4 dB (lebih dari 3 dB); hilang 1/458 (0,22 %); energi lulus -0,06..+0,60 %; vbatt 4,18 V |
| L05_SWP_1208_1 | 16:06-16:57 | sah, kuota terpenuhi | motor didorong, mesin mati; 10 lintasan penuh + 3 kontak pendek 4-5 s di titik putar balik sisi seberang; log node 244 keputusan, 46 window |
| L15_SWP_1208_1 | 17:03-17:58 | sah, kuota terpenuhi | motor dijalankan; 22 kontak; log node 209 keputusan, 51 window; gateway tanpa DATA sejak 17:50:43 karena motor berhenti di luar zona sampai aba-aba stop; jendela pemantau laptop N sempat terhenti (mode Select), rekaman node tidak terganggu |
| L30_SWP_1208_1 | 18:01-18:46 | sah, KUOTA KURANG | lampu motor menyala, mulai gelap; 35 kontak; log node 174 keputusan (kurang 26 dari 200), 45 window; dihentikan pada batas waktu 18:45 yang ditetapkan sebelum mulai |
| ACUAN_1208_AKHIR | 18:50-18:56 | tidak dipakai, DITANDAI | ada orang atau kendaraan di dekat antena (keterangan Wahyu); geser uplink -2/-1/-3/-4 dB, ACK -1 dB; hilang 2/462 (0,43 %); energi lulus -0,09..-0,77 % |
| ACUAN_1208_AKHIR_2 | 19:00-19:05 | lulus, tidak ditandai | geser uplink +1/+1/0/+2 dB, ACK +1,5 dB; hilang 0/472; energi lulus -0,02..-0,78 % |

Tegangan sel node sesudah sakelar dimatikan (multimeter, sekitar 19:10): 4,057 V.

Berkas "L30_SWP_1208_1_node (1).txt" adalah salinan ganda dari L30_SWP_1208_1_node.txt (SHA-256 sama), tidak diubah.

## Hasil A.2 (bootstrap 10.000 ulangan, unit contact window)

| Rekaman | Keputusan | Arm terbaik | Setara dengan terbaik | Kelas A.2 | Beacon masuk window, median |
|---|---|---|---|---|---|
| L05_SWP_1208_1 | 244 | 2 | 1, 3, 4 | KUAT | -105 dBm |
| L15_SWP_1208_1 | 209 | 2 | 1, 3 | KUAT | -105 dBm |
| L30_SWP_1208_1 | 174 (kurang) | 3 | 1, 2, 4 | KUAT | -105 dBm |

PDR uplink Arm 1/2/3/4: L05 58,5/68,9/77,0/93,0 %; L15 53,5/67,3/72,5/88,5 %; L30 45,8/58,6/80,2/91,1 %.
Rincian di A2_L05_SWP_1208_1.txt, A2_L15_SWP_1208_1.txt, A2_L30_SWP_1208_1.txt.

## Temuan

- Antena node yang agak miring: geser uplink AWAL/AWAL_2 +4..+5 dB, sesudah ditegakkan (AWAL_3) +2..+3 dB.
  Downlink hanya turun 1 dB (+5 ke +4 dB).
- Jumlah window di log node jauh lebih banyak dari jumlah kontak di gateway (L05 46 window untuk 13 kontak;
  L15 51 untuk 22; L30 45 untuk 35): node keluar-masuk window lebih dari sekali dalam satu lintasan. Sebabnya
  belum diketahui.
- Energi blok pertama sesudah node dinyalakan tidak lulus (AWAL -0,99..-1,47 %), blok berikutnya lulus. Pola
  sama dengan ACUAN_1207_AWAL_4; ACUAN_1207_AWAL (juga blok pertama) lulus. Sebabnya belum diketahui.
- Lama kontak L05 111-162 s, L15 37-67 s, L30 10-39 s.

## Zona dan kecepatan dari GPS (GPS_L05/L15/L30_SWP_1208_1.txt)

GPX dari HP: "20261208-160603 - L05.gpx", "20261208-170326 - L15.gpx", "20261208-180128 - L30.gpx",
"20261208-190712 - Node.gpx" (HP di node 19:07-19:09, 124 titik; median berselisih 11,4 m dari posisi node 7 Des).
Posisi node yang dipakai: node.gpx 7 Des (-8.79358265, 115.1723633), titik node sama. GPX L15 memuat detik pecahan;
tools/olah_lintasan_gps.py diperbaiki agar dapat membacanya.

| Rekaman | Ujung putar balik dari node | Jarak masuk zona, median | Jarak keluar zona, median | Panjang zona, median | Kecepatan selama kontak | Lintasan utuh dalam batas ±20 % |
|---|---|---|---|---|---|---|
| L05 | -218 / +218 m | 144 m | 72 m | 208 m | median 5,8 (5,1-6,7) km/jam | 7 dari 10 (6,1; 6,5; 6,7 di atas 6) |
| L15 | -227 / +217 m | 136 m | 43 m | 185 m | median 14,0 (13,5-15,4) km/jam | 22 dari 22 |
| L30 | -251 / +221 m | 136 m | 39 m | 177 m | median 28,5 (25,1-31,5) km/jam | 35 dari 35 |

Zona tidak simetris terhadap node: node masuk window sekitar 136-144 m sebelum node dan keluar sekitar 39-72 m
sesudah node. Sebabnya belum diketahui.
Menurut SOP 8.5 (lintasan di luar ±20 % target diulang), keputusan L05 dari lintasan dalam batas sekitar 172
(taksiran dari proporsi ACK gateway 154/218 terhadap 244 keputusan node): kuota L05 belum terpenuhi.
Kuota L30 juga belum terpenuhi (174 keputusan).
- Laju turun sel: 4,18 V (15:50) ke 4,06 V (19:05).
