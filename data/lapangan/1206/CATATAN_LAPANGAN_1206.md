# Catatan lapangan Tahap 4.5 hari 2, Minggu 6 Desember 2026

Lokasi, titik node, dan susunan sama dengan 5 Des: antena gateway dan node 66 cm dari tanah, sejajar.
Node node-1.3-sweep_kal45_4dff8bd (ambang -130/-135), gateway gateway-1.5. Satu sesi (node menyala 17:48, sel 4,20 V).
Laptop G: gateway di COM11. Laptop N: node di COM5. Pembanding geser: acuan_hari1_antena_sejajar.json (ACUAN_1205_AWAL_S2).

## Urutan rekaman

| Rekaman | Jam | Status | Keterangan |
|---|---|---|---|
| ACUAN_1206_AWAL | 17:48-17:55 | tidak dipakai | log node rusak (karakter acak; kabel USB node panjang), banner tidak terekam; geser gateway -5..-6 dB |
| ACUAN_1206_AWAL_2 | 18:01-18:06 | tanpa log node | dihentikan untuk uji kabel; log node kosong (kabel panjang); geser gateway -1..0 dB |
| CEK_SERIAL_2 | 18:12 | uji 20 s | kabel pendek semula: log bersih |
| ACUAN_1206_AWAL_3 | 18:15-18:22 | blok pembuka sah, sesi DITANDAI | energi lulus (+-0,12 %), hilang 2/431; geser -3/-3/-4/-3 dB, ACK -3 dB |
| T45_180_LOS_2 | 18:29-19:09 | sah | batas 40 menit; log node 288 keputusan, 229 window |
| T45_150_HAL_1 | 19:25-19:43 | sah, tidak tersambung | 0 DATA di gateway; node: 20 window, 20 ACK timeout, 200 TX (50 per arm); dihentikan 19:43 |
| ACUAN_1206_AKHIR | 19:52-19:59 | energi lulus, geser -8..-9 dB | ada orang di sekitar antena |
| ACUAN_1206_AKHIR_2 | 20:05-20:12 | lulus, tidak ditandai | semua orang >= 3 m dari antena; energi +-0,34 %, hilang 0/431, geser +1..+2 dB, ACK +3 dB |

Halangan T45_150_HAL_1: tembok pagar beton, bangunan kafe, pepohonan.

## Hasil titik

| Titik | PDR uplink Arm 1/2/3/4 | Beacon med saat masuk window | Kelas A.2 |
|---|---|---|---|
| T45_180_LOS_2 | 0/0/0/61,9 % | -113 dBm | LEMAH (arm terbaik 4) |
| T45_150_HAL_1 | 0/0/0/0 % | -113 dBm | TIDAK TERSAMBUNG |

Klasifikasi lima titik Tahap 4.5 dan ambang: data/lapangan/A2_KLASIFIKASI_TAHAP45.txt.
Ambang deteksi -111 dBm, ambang keluar -116 dBm (beacon median 150 m dari 5 Des dan 180 m dari 6 Des).

## Temuan

- Orang di sekitar antena menurunkan RSSI dua arah sekitar 9-10 dB: ACUAN_1206_AKHIR (ada orang) dibanding
  ACUAN_1206_AKHIR_2 (semua >= 3 m), lokasi dan susunan sama. Sebaran RSSI Arm 1 menyempit dari -94..-74 ke -74..-66 dBm.
- Geser -6 dB pada ACUAN_1206_AWAL terjadi saat rekan memeriksa kabel di dekat node; diduga sebab yang sama, belum dibuktikan.
- Kabel USB node yang lebih panjang membuat log serial rusak lalu kosong; kabel pendek semula bersih. Gateway tetap
  menerima paket node dengan bersih, jadi radio node tidak terpengaruh.
- Spasi di akhir `set ID=` di Command Prompt memecah jalur berkas (pemantau menolak argumen `_node.txt`).
