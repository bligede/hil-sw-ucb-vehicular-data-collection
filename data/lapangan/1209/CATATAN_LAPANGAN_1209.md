# Catatan lapangan eksperimen utama sesi 3, Rabu 9 Desember 2026

Lokasi: Ruas Jalan Prabu Udayana di sekitar gedung Lecture Building, Kampus Universitas Udayana, Bukit Jimbaran
(titik node sama dengan 5-8 Des). Antena node 66 cm.
Node pagi: node-1.3-sweep_lemah_d33e825 (ambang -111/-116, sisa dari 8 Des, tidak di-flash ulang); banner di log node
ACUAN_1209_AWAL "RSSI detect=-111 exit=-116".
Node siang: node-1.3-sweep_kuat_d33e825 (ambang -103/-108), di-flash 12:15 dengan esptool 5.3.1 milik Python312,
sakelar node mati, BOOT ditahan, MAC ac:67:b2:3c:84:24, SHA-256 biner 1b6e872c...51767a, write-flash "Hash of data
verified", verify-flash "Verification successful (digest matched)" (flash_verify_node_sweep_kuat.txt). Banner di log
node ACUAN_1209_TENGAH "RSSI detect=-103 exit=-108".
Gateway: gateway-1.5, daya dari powerbank; sambungan ke laptop G lewat CP2102 (data saja, tanpa daya).
Laptop G: gateway COM11. Laptop N: node COM5, D:\T45.
Pembanding geser: acuan_hari1_antena_sejajar.json. Tegangan sel node awal (multimeter): 4,198 V.

## Urutan rekaman

| Rekaman | Jam | Status | Keterangan |
|---|---|---|---|
| ACUAN_1209_AWAL | 10:59-11:05 | tidak dipakai, DITANDAI | node dinyalakan sesudah rekam gateway mulai; geser uplink -7/-6/-7/-7 dB, ACK -6 dB; hilang 0/465; energi TIDAK LULUS -1,17..-1,62 % (blok pertama sesudah node dinyalakan, sebabnya belum diketahui) |
| ACUAN_1209_AWAL_2 | 11:06-11:11 | tidak dipakai, DITANDAI | ada mobil parkir (keterangan Wahyu); geser -4/-3/-4/-4 dB, ACK -3 dB; hilang 4/464 (0,86 %); energi lulus |
| ACUAN_1209_AWAL_3 | 11:12-11:16 | tidak dipakai, DITANDAI | dihentikan atas aba-aba ulang Wahyu; geser -9/-11/-10/-8 dB, ACK -11 dB; energi lulus |
| ACUAN_1209_AWAL_4 | 11:17-11:19 | tidak dipakai (118 s), DITANDAI | alat-alat di antara antena disingkirkan Wahyu sekitar 11:17:50; geser -1/0/-1/-1 dB, ACK -1,5 dB; energi lulus; dihentikan untuk memulai AWAL_5 |
| ACUAN_1209_AWAL_5 | 11:19-11:25 | pembuka sesi pagi, tidak ditandai | geser -1/0/-1/0 dB, ACK -1 dB; hilang 0/473; energi lulus +0,00..+0,54 % |
| L30_SWP_1209_1 | 11:34-11:47 | sah, rekaman tambahan L30 (pilihan B) | motor dijalankan; 8 lintasan; log node 41 keputusan (40 dipakai A.2, 1 sesudah gateway berhenti) |
| L05_SWP_1209_1 | 11:51-12:07 | TIDAK DIHITUNG (kecepatan di luar batas) | motor didorong, mesin mati; 3 lintasan + 1 kontak pendek 3 s di titik putar balik; log node 59 keputusan; GPS 6,1 / 7,1 / 6,5 km/jam, ketiganya di atas 6 km/jam (SOP 8.5) |
| (flash) | 12:15 | | node di-flash sweep_kuat, lihat atas; node tidak dibuka blok acuan sebelum flash |
| ACUAN_1209_TENGAH | 12:21-12:27 | tidak dipakai, DITANDAI | node dari seq 0 (boot baru sesudah flash); geser uplink -6/-6/-6/-6 dB, ACK -5 dB; hilang 2/558 (0,36 %); energi lulus -0,40..-0,78 %; proses rekam tertinggal sampai 12:28:28 dan menulis DATA sesudah 305 s (lihat catatan alat) |
| ACUAN_1209_TENGAH_2 | 12:31-12:36 | pembuka sesi siang, DITANDAI | konektor dan arah antena diperiksa Wahyu sebelum blok, posisi sama; geser -4/-3/-5/-5 dB, ACK -5 dB; hilang 0/442; energi TIDAK LULUS pada Arm 1 (+1,04 %), arm lain +0,61..+0,93 % |
| K30_SWP_1209_1 | 12:48-13:25:49 | sah, bagian 1 | motor dijalankan; urutan dibalik atas permintaan Wahyu (K30 sebelum K05) |
| (celah 1) | 13:25:49-13:36:59 | keputusan DITANDAI | rekam gateway berhenti membaca (SerialException ClearCommError, Access is denied); percobaan lanjut 13:35:20 tidak dijawab (K30_SWP_1209_1_lanjut_gagal_*); CP2102 dicabut-colok, gateway tidak dimatikan |
| K30_SWP_1209_1 (lanjut) | 13:36:59-14:04:43 | sah, bagian 2 | berkas K30_SWP_1209_1_lanjut_gateway.csv |
| (celah 2) | 14:04:43-14:11:52 | keputusan DITANDAI | error sama; CP2102 dicabut-colok |
| K30_SWP_1209_1 (lanjut2) | 14:11:52-14:45:08 | sah, bagian 3 | berkas K30_SWP_1209_1_lanjut2_gateway.csv; dihentikan atas aba-aba stop Wahyu |
| ACUAN_1209_AKHIR | 14:57-15:03 | penutup sesi siang, DITANDAI | cuaca mendung, K05 ditunda; geser -4/-3/-4/-4 dB, ACK -4 dB; hilang 2/431 (0,46 %); energi lulus +0,30..+0,64 %; tidak diulang karena geser sama dengan TENGAH_2 sesudah pemeriksaan antena dan hujan mengancam |

Tegangan sel node sesudah sakelar dimatikan (multimeter, sekitar 15:05): 4,053 V.
K05_SWP_1209_1 tidak direkam hari ini.

## K30_SWP_1209_1: pembagian keputusan

Log node satu berkas (K30_SWP_1209_1_node.txt, 226 baris UPD). Log gateway tiga berkas; gabungannya
K30_SWP_1209_1_gabungan_gateway.csv adalah berkas turunan (ts_ms gateway bersambung karena gateway tidak pernah
mati). Pembagian menurut seq node:

| Bagian | seq gateway | Keputusan | ACK diterima | ACK timeout |
|---|---|---|---|---|
| bagian 1 | 1926..2634 | 71 | 55 | 16 |
| celah 1 | 2635..2744 | 11 | 7 | 4 |
| bagian 2 | 2745..3494 | 75 | 57 | 18 |
| celah 2 | 3495..3554 | 6 | 4 | 2 |
| bagian 3 | 3555..4174 | 62 | 50 | 12 |
| sesudah stop | 4184 | 1 | 0 | 1 |

Selama kedua celah node tetap menerima ACK dengan proporsi seperti bagian yang terekam: gateway tetap bekerja,
yang berhenti adalah pembacaan CP2102 di laptop G. Sebab putusnya belum diketahui. Keputusan celah ditandai karena
tidak ada catatan uplink gateway.

Kecepatan dari GPS (GPS_K30_SWP_1209_1*.txt): bagian 1 median 28,1 km/jam, 3 dari 25 lintasan di bawah 24 km/jam
(21,2; 23,4; 21,9; 5 keputusan); bagian 2 median 28,3 km/jam, 23 dari 23 dalam batas; bagian 3 median 27,4 km/jam
untuk lintasan 10-21. GPX HP kosong 14:10:57-14:24:35 (juga 13:30:18-13:37:44 dalam celah 1), sehingga lintasan 1-9
bagian 3 (28 keputusan) tidak punya data kecepatan; angka 0,1 km/jam di GPS_K30_SWP_1209_1_lanjut2.txt berasal dari
celah GPX, bukan kecepatan.

Hitungan kuota K30 (keputusan dari lintasan yang kecepatannya terbukti dalam 24-36 km/jam): sekitar 175 dari 208
keputusan bagian 1-3. Lintasan tanpa GPS tidak dihitung. Kekurangan sekitar 25 keputusan dilengkapi dengan rekaman
tambahan sweep_kuat (pilihan B).

## Hasil A.2 (bootstrap 10.000 ulangan, unit contact window)

| Rekaman | Keputusan dipakai | Arm terbaik | Setara dengan terbaik | Kelas A.2 | Beacon masuk window, median |
|---|---|---|---|---|---|
| L30_SWP_1209_1 | 40 | 3 | 1, 2, 4 | KUAT | -109 dBm |
| L05_SWP_1209_1 | 58 (lintasan di luar batas kecepatan) | 3 | 1, 2 | KUAT | -109 dBm |
| K30_SWP_1209_1 (gabungan, termasuk 17 keputusan celah) | 225 | 4 | 2, 3 | LEMAH | -99 dBm |

PDR uplink Arm 1/2/3/4: L30 34,4/39,0/77,1/95,0 %; L05 54,7/60,7/86,4/91,1 %; K30 30,7/40,7/55,3/87,3 %.
K30 dengan ambang kuat tergolong lemah, sama dengan K05_SWP_1207_2. Sebabnya belum diketahui.

## Zona dari GPS

| Rekaman | Panjang zona, median | Masuk, median | Keluar, median | Kecepatan selama kontak |
|---|---|---|---|---|
| L30_SWP_1209_1 | 170 m | 124 m sebelum node | 45 m sesudah node | median 28,2 (26,9-28,9) km/jam, 8 dari 8 dalam batas |
| L05_SWP_1209_1 | 188 m | 93 m | 95 m | median 6,8 (6,1-7,6) km/jam, 0 dari 3 dalam batas |
| K30 bagian 1 | 76 m | 30 m | 46 m | median 28,1 (21,2-31,8) km/jam |
| K30 bagian 2 | 88 m | 36 m | 59 m | median 28,3 (25,1-30,7) km/jam |

## Temuan

- Benda dan alat di antara antena menurunkan RSSI blok acuan sekitar 6-7 dB (AWAL); sesudah disingkirkan geser 0..-1 dB
  (AWAL_4, AWAL_5). Mobil parkir di dekat lokasi (AWAL_2, AWAL_3) disertai geser -4 sampai -11 dB.
- Blok acuan siang (TENGAH, TENGAH_2, AKHIR) bergeser -3..-6 dB uplink dan -4..-5 dB downlink, padahal AWAL_5 pagi
  0..-1 dB dan posisi diperiksa ulang sebelum TENGAH_2. Cuaca siang lebih panas (keterangan Wahyu). Sebabnya belum
  diketahui.
- Energi blok pertama sesudah node dinyalakan kembali tidak lulus (AWAL -1,17..-1,62 %), pola sama dengan 7 dan 8 Des.
  Blok pertama sesudah flash (TENGAH) lulus. TENGAH_2 tidak lulus pada Arm 1 (+1,04 %). Sebabnya belum diketahui.
- Pembacaan CP2102 gateway di laptop G putus dua kali selama K30 saat motor berjalan; pagi (L30, L05) tidak putus.
  Sebabnya belum diketahui.
- Mendorong motor dengan langkah biasa menghasilkan 6,1-7,1 km/jam (lama kontak 100-110 s di zona sekitar 190 m).

## Catatan alat

- Penghenti otomatis TENGAH hanya menghentikan pantau; proses rekam berhenti 12:28:28 dan baris penanda 12:27:27
  tertimpa. Sejak TENGAH_2 penghentian memakai satu skrip PowerShell yang menghentikan kedua proses sebelum menulis
  penanda.
