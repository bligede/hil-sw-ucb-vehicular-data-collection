# Catatan lapangan eksperimen utama sesi 5, Jumat 11 Desember 2026

Disusun 12 Des 2026 malam dari catatan_cepat_1211.txt, berkas rekaman, dan penanda di berkas gateway.

Lokasi: Ruas Jalan Prabu Udayana di sekitar gedung Lecture Building, Kampus Universitas Udayana, Bukit Jimbaran
(titik node sama dengan 5-10 Des). Antena node 66 cm.
Isi sesi: sapuan kelas K (K05, K15, tambahan K30) dengan sweep_kuat pagi; sapuan tambahan L05 dengan sweep_lemah sore.
Gateway: gateway-1.5, daya dari powerbank; sambungan ke laptop G lewat CP2102 (data saja).
Laptop G: gateway COM11. Laptop N: node COM5, D:\T45.
Pembanding geser: acuan_hari1_antena_sejajar.json.
Tegangan sel (multimeter): sesudah blok K sebelum diisi 4,052 V; sesudah diisi saat makan siang 4,191 V; akhir sesi
4,127 V (17:23).

## Flash node

Esptool 5.3.1 milik Python312, MAC ac:67:b2:3c:84:24, write-flash "Hash of data verified", verify-flash "digest matched".

| Jam berkas bukti | Biner | Bukti | Dipakai untuk |
|---|---|---|---|
| 07:22 | node-1.3-sweep_kuat_d33e825 | flash_verify_node_sweep_kuat.txt | blok pagi, K05, K15, K30, AKHIR..AKHIR_3 |
| 16:06 | node-1.3-sweep_lemah_d33e825 | flash_verify_node_sweep_lemah.txt (di lokasi) | TENGAH, TENGAH_2, L05, AKHIR_4 |
| malam | node-1.3-swucb_kuat_d33e825 | uji_meja/flash_verify_node_swucb_kuat.txt | uji meja swucb_kuat |
| 20:33 | node-1.3-sweep_kuat_d33e825 | flash_verify_node_sweep_kuat_malam.txt | sesudah uji meja |

## Urutan rekaman

| Rekaman | Jam | Status | Keterangan |
|---|---|---|---|
| ACUAN_1211_AWAL | 09:43:10-09:48:41 | tidak dipakai, DITANDAI | mendung; geser -3/-5/-4/-4 dB, downlink -3 dB; hilang 0/471; energi tidak lulus (blok pertama sesudah node dinyalakan) |
| ACUAN_1211_AWAL_2 | 09:50:21-09:51:59 | tidak dipakai, DITANDAI | dihentikan atas aba-aba ulang; geser -8/-6/-7/-8,5 dB, downlink -4 dB |
| ACUAN_1211_AWAL_3 | 09:52:26-09:57:57 | tidak dipakai, DITANDAI | geser -4/-3/-4/-4 dB, downlink -1 dB; hilang 0/470; energi lulus |
| (gerimis) | | | |
| ACUAN_1211_AWAL_4 | 10:59:25-11:04:56 | pembuka kelas K, DITANDAI (Arm 3) | geser -3/-2/-4/-3 dB, downlink -2 dB; hilang 1/485; energi -1,4..-1,8 % tidak lulus (vbatt 4,16) |
| K05_SWP_1211_1 | 11:12:51-12:21:45 | sah | laptop N 236; CP2102 putus 11:22:39, 11:28:54, 11:29:57; bagian _lanjut.._lanjut6 (disambung otomatis); GPX kosong 11:33:04-11:35:08 |
| K15_SWP_1211_1 | 12:31:55-13:46:56 | sah | laptop N 230; CP2102 tidak putus |
| K30_SWP_1211_1 | 13:52:09-14:14:30 | sah, rekaman tambahan K30 | laptop N 42; CP2102 tidak putus |
| ACUAN_1211_AKHIR | 14:22:38-14:28:08 | tidak dipakai, DITANDAI | geser -7/-6/-7/-8 dB, downlink -4 dB; hilang 1/484; energi tidak lulus |
| ACUAN_1211_AKHIR_2 | 14:29:45-14:35:15 | tidak dipakai, DITANDAI | geser -10/-10/-11/-10 dB, downlink -8 dB; hilang 0/435; energi tidak lulus |
| ACUAN_1211_AKHIR_3 | 14:35:38-14:41:09 | penutup kelas K, DITANDAI | jarak gateway dan kemiringan antena diperbaiki Wahyu sebelum blok (pada AKHIR dan AKHIR_2 jarak tidak tepat 3 m dan antena agak miring); geser -4/-3/-4/-4 dB, downlink -2 dB; hilang 0/465; energi +1,2..+1,7 % tidak lulus (vbatt 4,04) |
| (flash) | 16:06 | | sweep_lemah di lokasi |
| ACUAN_1211_TENGAH | 16:25:56-16:31:27 | tidak dipakai, DITANDAI | jarak kurang dari 3 m menurut Wahyu; geser +4/+5/+4/+5 dB, downlink +5 dB; hilang 2/581; energi lulus |
| ACUAN_1211_TENGAH_2 | 16:31:50-16:37:21 | pembuka L05, DITANDAI (Arm 3) | geser -3/-2/-4/-3 dB (menit pertama masih sekitar +5 dB), downlink -1 dB; hilang 0/432; energi lulus +0,00..+0,24 % |
| L05_SWP_1211_1 | 16:43:43-17:05:57 | sah, rekaman tambahan L05 | laptop N 105; 4 lintasan; 1 paket "# TOLAK alasan=vbatt" (seq 902, rssi -97) |
| ACUAN_1211_AKHIR_4 | 17:12:52-17:18:22 | penutup L05, tidak ditandai | geser -1/0/-1/-1 dB, downlink +1 dB; hilang 1/484; energi -0,35..-0,65 % lulus |

Banner sweep_lemah "RSSI detect=-111 exit=-116" terlihat di ACUAN_1211_TENGAH_node.txt.
Jeda sekitar 62 s satu kali per blok acuan ada di semua blok (AWAL_4, AKHIR, AKHIR_2): pola tetap, bukan node berhenti.

## Kuota (tools/kuota_gps.py MODE lalu; cara baku disatukan 11 Des siang atas permintaan Wahyu)

| Skenario | Rekaman | Keputusan node | Tercatat gateway | Sah | Lintasan, kecepatan |
|---|---|---|---|---|---|
| K05 (4-6 km/jam) | K05_SWP_1211_1 | 236 | 231 | 207 | 14 lintasan 5,0-6,0 km/jam; tanpa GPS 22 (GPX kosong), diam 2 |
| K15 (12-18 km/jam) | K15_SWP_1211_1 | 230 | 229 | 221 | 34 lintasan 13,7-15,6 km/jam; diam 8 |
| K30 (24-36 km/jam) | K30_SWP_1211_1 | 42 | 41 | 41 | 13 lintasan 24,7-30,0 km/jam |
| L05 (4-6 km/jam) | L05_SWP_1211_1 | 105 | 104 | 98 | 4 lintasan 5,0-5,3 km/jam; diam 6 |

Gabungan per skenario sapuan: K30 190 (9 Des) + 41 = 231; L05 153 (8 Des) + 98 = 251 (rekaman L05 9 Des tidak dihitung).
Angka di catatan_cepat_1211 (205, 213, 36, 104) dihitung sebelum cara baku disatukan dan tidak dipakai.
Pembanding alat SOP lama olah_lintasan_gps.py (kontak gateway, ACK gateway) memberi angka lebih kecil dan tidak dipakai
untuk kuota. Berkas KUOTA_<ID>.csv, KEP_<ID>.csv dan KUOTA_<ID>_stdout.txt dibuat ulang 12 Des malam dengan alat yang
sudah diperbaiki; angka sama.

## Hasil A.2 per rekaman (A2_SWP_1211.txt; bootstrap 10.000 ulangan, unit contact window, benih 20261205)

| Rekaman | Keputusan dipakai | Arm terbaik | Setara | Kelas |
|---|---|---|---|---|
| K05_SWP_1211_1 | 236 | 2 | 1 | KUAT |
| K15_SWP_1211_1 | 230 | 3 | 1, 2 | KUAT |
| K30_SWP_1211_1 | 42 | 1 | 2, 3, 4 | KUAT |
| L05_SWP_1211_1 | 104 | 2 | 1, 3 | KUAT |

Kelas per skenario (gabungan rekaman) ada di data/lapangan/A2_SKENARIO_1212: K30 gabungan 1209 + 1211 tergolong LEMAH.

## Uji meja malam

swucb_kuat di meja: replay_indeks 97 dari 97 keputusan cocok (uji_meja/UJI_MEJA_1211_replay.txt). Node lalu di-flash
sweep_kuat (flash_verify_node_sweep_kuat_malam.txt).

## Temuan

- Blok acuan pagi (mendung, gerimis) dan blok penutup K bergeser -3..-11 dB; AKHIR dan AKHIR_2 disertai jarak dan
  antena yang tidak tepat menurut Wahyu. TENGAH +4..+5 dB dengan jarak kurang dari 3 m. Dugaan Wahyu untuk menit
  pertama TENGAH_2: perangkat dingin menambah kualitas sinyal (tidak ada data suhu). Sebabnya belum diketahui.
- Energi blok pertama sesudah node dinyalakan (AWAL, AWAL_4) di luar +-1 %; AKHIR..AKHIR_3 juga di luar +-1 %
  (+1,2..+1,7 % pada AKHIR_3). Sebabnya belum diketahui.
- Pembacaan CP2102 putus 3 kali, semuanya saat K05.
