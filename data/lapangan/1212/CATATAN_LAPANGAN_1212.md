# Catatan lapangan eksperimen utama sesi 6, Sabtu 12 Desember 2026

Lokasi: Ruas Jalan Prabu Udayana di sekitar gedung Lecture Building, Kampus Universitas Udayana, Bukit Jimbaran
(titik node sama dengan 5-11 Des). Antena node 66 cm.
Isi sesi: SW-UCB kelas K (K05, K30, K15) dengan satu agen, ditambah blok acuan pembuka dan penutup (sweep_kuat).
Gateway: gateway-1.5, daya dari powerbank; sambungan ke laptop G lewat CP2102 (data saja, tanpa daya).
Laptop G: gateway COM11. Laptop N: node COM5, D:\T45.
Pembanding geser: acuan_hari1_antena_sejajar.json. Tegangan sel node sebelum AWAL (laporan Wahyu, 10:32): 4,2 V.

## Flash node

Semua flash dengan esptool milik Python312, sakelar node mati, BOOT ditahan, MAC ac:67:b2:3c:84:24, write-flash
"Hash of data verified", verify-flash "Verification successful (digest matched)".

| Jam | Biner | SHA-256 | Bukti | Dipakai untuk |
|---|---|---|---|---|
| 10:51 | node-1.3-swucb_kuat_d33e825 | af9117b1... | flash_verify_node_swucb_kuat.txt | tidak dipakai (node di-flash ulang ke sweep_kuat untuk mengulang blok pembuka) |
| 10:59 | node-1.3-sweep_kuat_d33e825 | 1b6e872c... | flash_verify_node_sweep_kuat_awal2.txt | ACUAN_1212_AWAL_2 |
| 11:11 | node-1.3-swucb_kuat_d33e825 | af9117b1... | flash_verify_node_swucb_kuat_2.txt | K05, K30, K15 SW-UCB |
| 20:38 | node-1.3-sweep_kuat_d33e825 | 1b6e872c... | flash_verify_node_sweep_kuat_akhir.txt | ACUAN_1212_AKHIR..AKHIR_4 |

Banner SW-UCB di log node K05_SWU_1212_1: "mode=SW-UCB", W=50 xi=0.05 alpha=1.00 beta=1.00, "RSSI detect=-103 exit=-108".
RESET AGEN 11:21:39 ("RTC RAM kosong atau rusak", boot sesudah flash). Sesudah itu tidak ada RESET AGEN lagi sampai K15
selesai: satu agen, t = 1..711.

## Urutan rekaman

| Rekaman | Jam | Status | Keterangan |
|---|---|---|---|
| ACUAN_1212_AWAL | 10:42:10-10:47:40 | tidak dipakai, DITANDAI | geser uplink +1/+2/+1/+1 dB, downlink +3,5 dB (lewat batas 3 dB); hilang 0/484; energi -1,53..-1,96 % (vbatt 4,20) |
| ACUAN_1212_AWAL_2 | 11:00:49-11:06:20 | pembuka sesi, tidak ditandai | geser +1/+2/+1/+1 dB, downlink +3,0 dB; hilang 0/485; energi -1,30..-1,84 % (vbatt 4,18), di luar +-1 % pada keempat arm (blok pertama sesudah node dinyalakan, pola sama dengan 7, 8, 9, 11 Des) |
| K05_SWU_1212_1 | 11:23-12:45 | sah | t = 1..230, laptop N 230; 17 lintasan 5,1-6,1 km/jam; rekam gateway diam 303 s sesudah 12:00:29 dan disambung otomatis ke _lanjut 12:05:36 |
| (hujan) | 12:47-13:02 | | node tetap menyala (status agen dijaga), gateway mati |
| K30_SWU_1212_1 | 13:09:27-14:03:47 | sah, bagian 1 | t = 231..337, 107 keputusan; 43 lintasan 24,1-30,8 km/jam; dihentikan karena hujan |
| (hujan) | 14:03-16:39 | | node tetap menyala, gateway mati |
| K30_SWU_1212_1_lanjut | 16:53-18:08:43 | sah, bagian 2 | t = 338..470, 133 keputusan; 43 lintasan 25,1-31,1 km/jam; lihat bagian gangguan gateway |
| K15_SWU_1212_1 | 18:21:59-20:22:31 | sah | t = 471..711, 241 keputusan; 57 lintasan 13,3-15,1 km/jam; kondisi gelap; jeda 19:46-19:54 (HP lowbat, internet dimatikan Wahyu); GPX dua berkas |
| ACUAN_1212_AKHIR | 20:41:32-20:44:31 | tidak dipakai, DITANDAI | dihentikan; jarak lebih dari 3 m (keterangan Wahyu, sesudah ralat); geser -5/-5/-5,5/-5 dB, downlink -4 dB; hilang 0/318 |
| ACUAN_1212_AKHIR_2 | 20:45:05-20:46:52 | tidak dipakai, DITANDAI | dihentikan; geser -6/-5/-6/-5 dB, downlink -4 dB; hilang 0/75 |
| ACUAN_1212_AKHIR_3 | 20:49:00-20:54:31 | DITANDAI | geser -4/-3/-5/-4 dB, downlink -2 dB; hilang 3/346 menurut log node (0,87 %); energi lulus -0,82..-0,96 % |
| ACUAN_1212_AKHIR_4 | 20:54:42-21:00:15 | penutup sesi, DITANDAI | geser -4/-3/-5/-4 dB, downlink -2 dB; hilang 2/485 (0,41 %); energi -0,99..-1,08 % (Arm 2-4 sedikit di luar +-1 %); vbatt 3,97 V |

Blok penutup berhenti di AKHIR_4 atas keputusan Wahyu (vbatt 3,96-3,98 V, dekat batas henti 3,95 V; kondisi gelap).
Antena dan konektor tidak diubah posisinya sesudah AKHIR_4, untuk diperiksa 13 Des di tempat terang.

## Keputusan dan penyimpangan (oleh Wahyu)

- 12:57: K30_SWU direkam sebelum K15_SWU karena hujan. Urutan agen menjadi K05 -> K30 -> K15 (rencana K05-K15-K30).
- 16:47: K30_SWU dilanjutkan sampai kuota walau lewat batas lintasan terakhir 17.30 di skenario Sesi 6.
- 18:21: K15_SWU direkam malam ini dengan agen yang sama; kondisi gelap diabaikan.
- Agen SW-UCB yang sama dipakai melewati dua jeda hujan (sekitar 3 jam total); node tidak pernah dimatikan, sehingga
  status agen tetap di RTC RAM. Replay membuktikan tidak ada lompatan (lihat bawah).

## K30_SWU_1212_1_lanjut: gangguan gateway

| Waktu | Kejadian |
|---|---|
| 16:53 | rekam pertama gagal: COM11 semaphore timeout |
| 16:54:23 | rekam kedua hanya menerima byte acak, id_window tidak diterima; berkas K30_SWU_1212_1_lanjut_gagal_gateway.csv (tanpa DATA) |
| 17:00:26 | rekam ketiga (K30_SWU_1212_1_lanjut) id_window berlaku |
| 17:00:36 | penyambung otomatis membaca Traceback lama (dari percobaan 16:53 di _lanjut_rekam_stdout.txt) dan pindah ke _lanjut2; _lanjut kosong (0 DATA). Alat sudah diperbaiki malam ini |
| 17:00:37-17:07 | USB gateway putus (ClearCommError Access denied); _lanjut3.._lanjut7 tidak dijawab gateway (_lanjut4 4 DATA) |
| 17:09:45 | uji USB lulus; _lanjut8 mulai |
| 17:14:35 | DATA terakhir _lanjut8; dua lintasan sesudahnya tanpa DATA walau port terbuka dan proses hidup; Wahyu tidak mendengar bunyi |
| 17:19:57 | _lanjut9 mulai sesudah gateway dinyalakan ulang menurut catatan operator. Catatan: ts_ms gateway di _lanjut9 bersambung dengan _lanjut8 (boot gateway sama, mulai sekitar 16:57), jadi menurut jam gateway tidak terjadi reboot sebelum _lanjut9. Sebabnya belum diketahui |
| 17:37:30 | DATA terakhir _lanjut9; dua lintasan sesudahnya tanpa DATA, port terbuka (pola sama dengan 17:14) |
| 17:42:09 | _lanjut10 mulai sesudah gateway dinyalakan ulang; ts_ms gateway mulai dari 113 s (reboot terbukti) |
| 18:08:43 | stop atas kata Wahyu |

Log node lanjut: 133 keputusan, 111 tercatat gateway, 22 tidak tercatat (sebagian besar pada 17:00-17:09, 17:14-17:19,
17:37-17:42). Pada keputusan itu node menerima ACK timeout, sehingga reward -1 masuk window agen karena gangguan
gateway, bukan karena kanal. Dicatat sebagai penyimpangan. Sebab gateway berhenti mengirim DATA tanpa error belum
diketahui (dugaan operator: lembap sesudah hujan; tidak ada pengukuran).

## Kuota (tools/kuota_gps.py MODE lalu, sesudah perbaikan offset jam per boot gateway 12 Des)

| Skenario | Rekaman | Keputusan node | Tercatat gateway | Sah | Tidak dihitung |
|---|---|---|---|---|---|
| K05 (4-6 km/jam) | K05_SWU_1212_1 | 230 | 228 | 212 | cepat 16 (lintasan 8, 6,1 km/jam) |
| K30 (24-36 km/jam) | K30_SWU_1212_1 | 107 | 107 | 105 | diam 2 |
| K30 | K30_SWU_1212_1_lanjut | 133 | 111 | 107 | tidak tercatat 22, tanpa GPS 4 |
| K15 (12-18 km/jam) | K15_SWU_1212_1 (dua GPX) | 241 | 239 | 225 | tanpa GPS 10, diam 4, tidak tercatat 2 |

K30 total 105 + 107 = 212. Ketiga kuota SW-UCB K terpenuhi.
Berkas resmi: KUOTA_<ID>.csv, KEP_<ID>.csv, KUOTA_<ID>_stdout.txt. Berkas per bagian (KEP_K30_SWU_1212_1_lanjut_lanjut8/9/10/48,
KUOTA_K15_SWU_1212_1_lanjut, KEP_K15_SWU_1212_1_lanjut) adalah hitungan sementara di lapangan sebelum alat diperbaiki;
jumlahnya sama (13 + 38 + 56 = 107; 154 + 71 = 225), disimpan sebagai jejak.
Hitungan K30 lanjut dengan satu offset untuk semua bagian (95) salah karena jam gateway mulai dari nol sesudah reboot.

## Replay agen

SWU_K_1212_gabungan_node.txt = gabungan urut log node K05, K30, K30 lanjut, K15 (berkas turunan, t = 1..711 tanpa celah).
tools/replay_indeks.py: reset agen terbaca 1, keputusan cocok (indeks, N, arm) 711 dari 711, selisih indeks terbesar
8,12e-07 (REPLAY_SWU_K_1212.txt/.csv).

## Pilihan arm SW-UCB (dari KEP_*.csv; fase peralihan = 50 keputusan pertama tiap skenario)

| Skenario | Peralihan Arm 1/2/3/4 | Tunak, semua | Tunak, sah |
|---|---|---|---|
| K05 (t 1..230) | 1/44/3/2 | 84/73/16/7 | 77/63/16/7 |
| K30 (t 231..470) | 21/11/3/15 | 25/122/31/12 | 24/95/31/12 |
| K15 (t 471..711) | 41/0/8/1 | 98/68/14/11 | 97/66/13/11 |

Kelas A.2 (A2_SKENARIO_1212): K05 KUAT, K15 KUAT, K30 LEMAH (arm terbaik 4, setara 2 dan 3).
Uji hipotesis resmi belum dijalankan; tabel ini hanya hitungan.

## Temuan

- Blok penutup malam (AKHIR..AKHIR_4) bergeser -3..-6 dB uplink dan -2..-4 dB downlink terhadap hari pertama, padahal
  AWAL_2 pagi +1..+2 dB dan downlink +3 dB. Uplink dan downlink sama-sama turun sekitar 5 dB dari pagi. Kondisi:
  sesudah hujan, gelap, gateway sudah dinyalakan ulang beberapa kali. Sebabnya belum diketahui.
- Energi blok pertama sesudah node dinyalakan (AWAL, AWAL_2) di luar +-1 % (-1,3..-2,0 %), pola sama dengan hari lain.
- Gateway dua kali berhenti mengirim DATA tanpa error (17:14:35, 17:37:30) sesudah hujan; pembacaan CP2102 tetap
  terbuka. Sebabnya belum diketahui.
- Tegangan node turun dari 4,18-4,20 V (pagi) ke 3,96-3,98 V (21:00) dalam sekitar 10 jam menyala.

## Catatan alat (diperbaiki malam 12 Des)

- tools/kuota_gps.py: offset jam gateway dihitung per kelompok boot gateway (berkas yang offsetnya berselisih lebih dari
  30 s dianggap boot lain); hitungan rekaman lama tidak berubah (diuji: K05_SWP_1211_1 207, K30_SWP_1209_1 190,
  L05_SWU_1210_1 157 + 138, L15_SWU 235, L30_SWU 215 + 47, K15_SWP_1211_1 221, K30_SWP_1211_1 41, L05_SWP_1211_1 98).
  GPX boleh lebih dari satu berkas (dipisah "|").
- tools/sambung_otomatis.sh: hanya memeriksa isi stdout yang ditulis sesudah pengawasan dimulai.
- ACUAN_1212_AWAL2_node.txt adalah nama asli salinan laptop N; ACUAN_1212_AWAL_2_node.txt salinan bernama baku.
