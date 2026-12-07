# Catatan lapangan eksperimen utama sesi 1, Senin 7 Desember 2026

Lokasi: Ruas Jalan Prabu Udayana di sekitar gedung Lecture Building, Kampus Universitas Udayana, Bukit Jimbaran
(titik node sama dengan Tahap 4.5). Antena node 66 cm.
Node: node-1.3-sweep_kuat_d33e825 (ambang -103/-108), di-flash 13:12 dengan esptool 5.3.1 milik Python312
(esptool paket PlatformIO gagal: modul intelhex tidak ada), MAC ac:67:b2:3c:84:24, verify_flash "digest matched"
(flash_verify_node_sweep_kuat.txt). Banner di log node: "node-1.3-sweep", "RSSI detect=-103 exit=-108".
Gateway: gateway-1.5, diikat di badan motor (cara ikat baru, berbeda dari 5-6 Des). Laptop G: gateway COM11.
Laptop N: node COM5. Pembanding geser: acuan_hari1_antena_sejajar.json.
Patok: titik node, putar balik 150 m kedua arah, tanda 3 m. Jejak GPS HP direkam (GPX disimpan Wahyu).

## Urutan rekaman

| Rekaman | Jam | Status | Keterangan |
|---|---|---|---|
| ACUAN_1207_AWAL | 13:30-13:41 | tidak dipakai sebagai pembuka, sesi DITANDAI | 10 menit, sekaligus uji meja biner baru (node dari seq 0, banner benar, keempat arm bergiliran, hilang 0,77 %, energi lulus +0,61..+0,80 %); geser +6/+7/+6/+7 dB, ACK +6 dB; laptop G jauh dari gateway |
| ACUAN_1207_AWAL_2 | 13:46-13:52 | tidak dipakai | antena gateway disetel; geser +7/+8/+7/+7 dB; energi tidak lulus +1,02..+1,20 % |
| ACUAN_1207_AWAL_3 | 13:53-13:58 | pembuka sesi 1 (pilihan A Wahyu), sesi DITANDAI | setelan antena lain; geser +9/+10/+10/+10 dB; energi tidak lulus +1,06..+1,39 %; vbatt awal 4,16 V |
| K05_SWP_1207_1 | 14:07-14:34 | TIDAK DIPAKAI | node tetap dalam window di patok putar balik 150 m (uplink Arm 1 sekitar -93 dBm), zona melewati 150 m; gateway menyala ulang (teks boot "ets Jul 29 2019") tepat sebelum rekaman dihentikan 14:34, saat gateway dilepas untuk dipasang ulang, sebabnya belum diketahui; log node disalin dari laptop N sesudah sesi (K05_SWP_1207_1_node.txt): hanya 14:07:10-14:11:58, 789 baris, 248 TX, perekaman node berhenti lebih awal dari gateway, sebabnya belum diketahui |
| (jeda) | 14:35-16:15 | | sakelar node mati, sel utama diisi ulang ke 4,199 V (sel cadangan 4,0 V tidak memenuhi syarat mulai); laptop G dikembalikan hampir menempel gateway seperti 5-6 Des |
| ACUAN_1207_AWAL_4 | 16:18-16:24 | pembuka sesi 2, tidak ditandai | node dari seq 0, banner benar; geser -1,0/0,0/-0,5/+0,5 dB, ACK +1 dB; hilang 0,45 %; vbatt awal 4,19 V; energi TIDAK LULUS -1,17..-1,51 % (diketahui sesudah lapangan, blok tidak diulang; hari ditandai "energi"), sebabnya belum diketahui |
| K05_SWP_1207_2 | 16:28-17:38 | sah, kuota terpenuhi | 21 lintasan, 217 keputusan dipakai (Arm 1-4: 54/54/55/54), 22 window; kecepatan 5-9 km/jam pada lintasan awal (motor sulit stabil pada 5 km/jam), status per lintasan dari GPS |
| ACUAN_1207_AKHIR | 17:46-17:51 | lulus, tidak ditandai | geser 0,0/0,0/0,0/+0,5 dB, ACK 0,0 dB; hilang 0/444; energi lulus -0,22..+0,31 % |

K15 dan K30 tidak direkam: K05 tergolong lemah (di bawah), K30 tidak muat dalam sisa sel dan hari.

## Hasil A.2 K05_SWP_1207_2 (A2_K05_SWP_1207_2.txt)

| Arm | Keputusan | Reward rata | PDR uplink | RSSI med | Selisih terbaik-arm, CI 95 % |
|---|---|---|---|---|---|
| 1 | 54 | 0,052 | 65,0 % | -93 | [+0,003, +0,298] |
| 2 | 54 | 0,212 | 81,7 % | -92 | arm terbaik |
| 3 | 55 | 0,052 | 86,2 % | -88 | [+0,042, +0,289] |
| 4 | 54 | -0,143 | 95,5 % | -84 | [+0,256, +0,450] |

KELAS A.2: LEMAH (arm terbaik 2; Arm 1 tidak setara, batas bawah CI +0,003).
Beacon saat masuk window median -101 dBm (n 22). ACK timeout 21, pada 13 di antaranya gateway sempat mengirim ACK.
Lama kontak per lintasan 22-77 s; pada 5-9 km/jam itu sekitar 60-110 m panjang zona (R dari GPS belum dihitung).

## Temuan

- Laptop G yang hampir menempel gateway menurunkan RSSI dua arah sekitar 9-10 dB: AWAL_3 (laptop jauh, geser
  +9..+10 dB) dibanding AWAL_4 (laptop hampir menempel seperti 5-6 Des, geser -1..+0,5 dB), lokasi dan node sama.
  Di antara kedua blok setelan ikatan antena gateway juga berubah, jadi perbandingan ini tidak terkendali penuh
  (uji laptop terpisah 2 menit tidak diambil). Tahap 4.5 (5-6 Des) direkam dengan laptop hampir menempel gateway,
  jadi ambang -103/-108 dan -111/-116 berlaku untuk susunan itu. Mulai AWAL_4 laptop menempel gateway adalah
  bagian dari susunan baku.
- Dengan laptop jauh, node tetap dalam window di patok 150 m (K05_SWP_1207_1).
- Laju turun sel di 3 m (mengirim terus) sekitar 0,1 V per jam; selama lintasan K05 sekitar 0,065 V per jam.
- Kecepatan 5 km/jam sulit dijaga dengan motor bermesin; usulan lapangan: motor didorong dengan mesin mati.

Tegangan sel node sesudah sakelar dimatikan (multimeter, sekitar 17:55): 4,103 V.

Sesudah sesi laptop N tidak mau menyala sama sekali (keterangan Wahyu, malam 7 Des), sebabnya belum diketahui.
Semua log node 7 Des, termasuk K05_SWP_1207_1_node.txt, sudah tersalin.

Posisi node: node.gpx (GPS HP diam di samping node 17:46:48-17:53:18, saat ACUAN_1207_AKHIR; 391 titik, sebaran 5 m; median -8.79358265, 115.1723633). Kolom desc di berkas tertulis "Gateway" karena salah beri nama (keterangan Wahyu); HP berada di node. Berkas GPX tidak diubah.
