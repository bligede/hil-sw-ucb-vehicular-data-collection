# Catatan lapangan Tahap 4.5, Sabtu 5 Desember 2026

Node: node-1.3-sweep_kal45_4dff8bd (sha256 4301d5f2...), ambang detect -130, exit -135, di-flash 08:41 (verify OK).
Gateway: gateway-1.5 (2b4aee16), tanpa UNGGAH_SHEETS. Laptop G merekam gateway (COM11), laptop N merekam node (COM5).

## Urutan rekaman

| Rekaman | Jam | Status | Keterangan |
|---|---|---|---|
| BATAL1_ACUAN_1205_AWAL | pagi | batal | gateway tidak membalas ID (jumper TXD belum terpasang) |
| ACUAN_1205_AWAL | sesi 1 | energi tidak lulus Arm 1-3 | susunan antena lama; disimpan sebagai acuan_hari1.json |
| ACUAN_1205_AWAL_2 | sesi 1 | lulus | gateway menyala ulang sekitar 15:40 di antara blok |
| T45_050_LOS_1 | 16:12-16:21 | TIDAK RESMI | node dan gateway dinyalakan ulang sebelum titik, vbatt 4,14 V |
| ACUAN_1205_AWAL_S2 | 17:44-17:51 | ditandai, energi tidak lulus | sel diisi ulang ke 4,20 V (sesi 2); antena gateway dinaikkan sejajar node, geser +9 dB; disimpan sebagai acuan_hari1_antena_sejajar.json |
| PRA_ACUAN_1205_AWAL_S2_2 | 17:55-17:59 | tidak dipakai | rekaman node belum dimulai |
| ACUAN_1205_AWAL_S2_2 | 18:01-18:08 | lulus, tidak ditandai | acuan pembuka sesi 2 |
| T45_050_LOS_2 | 18:16-18:41 | sah | keputusan 206, window 5 |
| T45_100_LOS_1 | 18:55-19:17 | sah | log node: keputusan 218 |
| T45_150_LOS_1 | 19:35-20:15 | sah | log node: keputusan 361; berkas node bernama T45_150_LOS_2_node.txt (salah ketik ID) |
| T45_180_LOS_1 (+ _b) | 20:30-20:49 | TIDAK SAH | gateway jatuh karena getaran kendaraan sekitar 20:32, kabel CP2102 lepas, radio gateway diam sampai reset 21:01 |
| ACUAN_1205_AKHIR | 20:58-21:00 | batal | 0 DATA, radio gateway diam |
| ACUAN_1205_AKHIR_2 | 21:05-21:12 | lulus, tidak ditandai | log node bernama ACUAN_1205_AKHIR_node.txt (ID tanpa _2) |

Tinggi antena gateway dan node sejak sesi 2: 66 cm dari tanah, sejajar.
Titik peredam tidak diambil: alat peredam tidak tersedia. Titik 150 m terhalang belum diambil.

## Hasil titik sah (sisi gateway)

| Titik | Paket hilang | RSSI med Arm 1/2/3/4 (dBm) | SNR med Arm 1/2/3/4 (dB) |
|---|---|---|---|
| ACUAN_1205_AWAL_S2_2 (3 m) | 0/336 | -75/-71/-67/-63 | 11,5/11,5/12,0/12,2 |
| T45_050_LOS_2 | 3/2120 (0,14 %) | -96/-93/-90/-86 | -4,8/-1,0/1,5/7,2 |
| T45_100_LOS_1 | 469/2112 (22 %) | -93/-93/-92/-90 | -11,8/-9,2/-7,0/-0,5 |
| T45_150_LOS_1 | 1707/3501 (49 %) | -/-95/-94/-93 | -/-12,0/-10,5/-4,5 |
| ACUAN_1205_AKHIR_2 (3 m) | 0/289 | -77/-73/-67/-63,5 | 11,2/11,8/11,8/11,8 |

Di 150 m tidak ada paket Arm 1 yang diterima.

## Kejadian yang sebabnya belum diketahui

- Energi blok ACUAN_1205_AWAL dan ACUAN_1205_AWAL_S2 menyimpang -1,1 sampai -1,6 % (tidak lulus), blok lain lulus.
- Pemantau di laptop N berhenti memperbarui tampilan pada keputusan 182 di titik 150 m; rekam.py tetap menulis.
- Satu bacaan vbatt 3,91 V di titik 150 m di antara 1793 bacaan 4,04-4,08 V.
- Radio gateway diam sejak sekitar 20:32 sampai reset, padahal prosesor menjawab perintah S.
- Satu ACK timeout di titik 50 m.

## Belum dikerjakan

- T45_180_LOS_1 diulang dan T45_150_HAL_1 diambil.
