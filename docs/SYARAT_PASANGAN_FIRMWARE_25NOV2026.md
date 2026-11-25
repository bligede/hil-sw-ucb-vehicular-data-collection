# Syarat pasangan node-1.3 dan gateway-1.5 (pesan Pembimbing I 25 November 2026, butir 7)

Dokumen ini ditulis dan di-commit SEBELUM uji papan dijalankan, sesuai butir 7c ("tuliskan lebih
dulu perilaku yang Anda harapkan pada tiap kasus, baru jalankan"). Hasil uji ditulis di berkas
terpisah sesudah uji, tanpa mengubah bagian harapan di sini.

Commit ini juga memuat urutan acak mode sweep (Arahan Revisi Tesis B.1 dan B.6) dan lama
pencuplikan pada baris TX (usul untuk butir 6), sehingga verifikasinya cukup satu kali.

## 7a. Uji unit K1 sampai K7

- Python: `python tools/uji_agen.py`, sembilan pemeriksaan K1a, K1b, K2, K3, K4, K5, K6a, K6b, K7.
  Pada commit ini: lolos 9, gagal 0 (agen tidak berubah sejak node-1.2).
- ESP32: env `uji_agen` (SW-UCB, K1 sampai K6) dan `uji_agen_ucb1` (K7), dijalankan di papan node
  sesudah commit ini. Harapan: semua LOLOS dengan indeks yang sama dengan keluaran Python sampai
  enam desimal.

## 7b. Panjang muatan dan waktu udara node-1.3 terhadap node-1.2

| Besaran | node-1.2 | node-1.3 |
|---|---|---|
| Muatan uplink | 12 byte, byte 0 = arm (1..4) | 12 byte, byte 0 = (indeks << 4) \| arm |
| Waktu udara uplink, SF8 BW 125 kHz, header eksplisit, CRC, preambul 8 | 82,4 / 82,4 / 98,8 / 107,0 ms (Arm 1..4) | sama |
| ACK downlink | 3 byte: penanda, penanda, n | 5 byte: penanda, penanda, n, seq_awal (2 byte) |
| Waktu udara ACK (CR 4/5 bawaan gateway) | 62,0 ms | 62,0 ms |
| Beacon | 2 byte, 51,7 ms | sama |

Waktu udara dihitung dengan rumus Semtech (simbol 2,048 ms; 12,25 simbol preambul). Muatan 12 byte
memberi 4 blok, yaitu 28 / 36 / 40 simbol muatan pada CR 4/5, 4/7, 4/8. ACK 3 byte maupun 5 byte
sama-sama memberi 2 blok (18 simbol pada CR 4/5), jadi waktu udara ACK tidak berubah. Indeks paket
menempati 4 bit atas byte 0 yang sebelumnya selalu nol.

## 7c. Kasus tambahan uji penyisipan (env uji_hilang)

Pola kasus berputar tiap siklus: 0 {}, 1 {5}, 2 {4,5}, 3 {8,9}, 4 {7,8,9}, 5 {0},
**6 {0..9}**, **7 {0,1,2}**, **8 {} dengan ACK diabaikan** (kasus 8 untuk butir 7d, lihat di bawah).
Pemeriksa: `python tools/cek_uji_hilang.py --awalan <rekaman>`.

### Kasus 6: seluruh sepuluh paket hilang

Perilaku yang diharapkan:

1. Node melewati sepuluh paket (sepuluh baris `LEWATI`), menunggu waktu udara tiap paket dan jeda
   500 ms seperti pancaran nyata, lalu menunggu ACK selama `ACK_TIMEOUT_MS` = 2000 ms.
2. Gateway tidak menerima satu pun paket siklus itu, jadi tidak membuka siklus, tidak mencetak DATA
   dan tidak mengirim ACK untuk penanda siklus itu. Tidak ada `ACK_TOLAK` di node.
3. Node mencetak `ACK timeout -> penalti, keluar contact window`; reward = −1 masuk ke agen (baris
   `UPD ... r=-1.000000`), t naik satu; node kembali ke IDLE tanpa cooldown.
4. Beacon: paket terakhir yang diterima gateway adalah paket indeks 9 siklus sebelumnya, sekitar
   0,1 s sebelum siklus ini mulai. Siklus yang hilang memakan sekitar 5,4 s ditambah 2,0 s tunggu ACK,
   jadi node mulai memindai sekitar 7,5 s sesudah paket terakhir gateway. Beacon diam berakhir pada
   7,0 s dan beacon dipancar tiap 1 s sejak itu (7,0 s; 8,0 s), sehingga pemindaian 1,2 s pertama
   menangkap beacon 8,0 s. Node masuk contact window lagi sekitar 8,0 sampai 8,2 s sesudah paket
   terakhir gateway, tanpa tidur.
5. Siklus berikutnya (kasus 7) berjalan normal. Karena paket 0..2-nya juga dilewati, DATA pertama
   sesudah jeda adalah indeks 3, sekitar 1,8 s sesudah siklus itu mulai. Jeda tanpa DATA yang
   dicetak pemeriksa diharapkan sekitar 9,8 sampai 10,1 s.

Kriteria LULUS: node mencatat ACK timeout, gateway tidak mengirim ACK dan tidak mencatat DATA untuk
siklus itu, dan siklus berikutnya terbuka di node.

### Kasus 7: paket 0, 1, 2 hilang

Perilaku yang diharapkan:

1. Paket pertama yang diterima gateway adalah indeks 3. Gateway membuka siklus dengan
   seq_awal = seq − 3, yaitu penanda yang sama dengan node, walau paket indeks 0 tidak pernah tiba.
2. Tenggat awal dihitung dari satu paket (T_int bawaan 585 / 600 / 610 ms menurut arm), lalu
   diperbarui dari paket 3..9 yang tiba. Paket indeks 9 tiba, jadi ACK dikirim 50 ms kemudian
   (jeda ACK dari paket terakhir sekitar 112 ms seperti kasus lengkap pada UJI_HILANG_01).
3. ACK n = 7 berpenanda seq_awal; node mencetak `ACK_TERIMA n=7 penanda=<seq_awal>`, PDR 0,70.
   Energi rata-rata siklus dihitung atas sepuluh paket dengan tiga paket berenergi 0, jadi e_rata
   kira-kira 0,7 kali nilai normal (perilaku env uji, bukan firmware penelitian).
4. Tidak ada `ACK_TOLAK`, tidak ada ACK timeout.

Kriteria LULUS: kriteria lama Pembimbing I (node mendengar ACK; n node = n ACK gateway = jumlah DATA
gateway siklus itu = 7 bila kanal tidak menghilangkan paket lain).

## 7d. Akibat beacon diam 7 detik

Aturan gateway-1.5: beacon tidak dipancar selama kurang dari `BEACON_SENYAP_MS` = 7000 ms sejak paket
terakhir yang DITERIMA. Node memakai beacon hanya di IDLE: pindai 1,2 s, tidur 3 s, berulang. Jeda
sampai node dapat masuk contact window lagi bergantung pada sebab siklus gagal.

**(i) Seluruh paket siklus hilang di uplink (kasus 6).** Siklus itu sendiri sudah berlangsung lebih
lama daripada beacon diam: 9 × T_int + waktu udara + 2,0 s tunggu ACK ≈ 7,4 s (Arm 1) sampai 7,6 s
(Arm 4) sejak paket terakhir gateway, terhadap 7,0 s beacon diam. Jadi beacon diam tidak menambah
jeda; yang tersisa hanya menunggu beacon berikutnya, yang jatuh 8,0 s sesudah paket terakhir
gateway. Node kembali sekitar 0,3 sampai 0,6 s sesudah ACK timeout, atau sekitar 7,9 s sesudah awal
siklus yang hilang. Pada 30 km/jam siklus yang hilang beserta jeda itu setara sekitar 66 m.

**(ii) Gateway menerima siklus, tetapi ACK hilang di downlink (kasus 8).** Paket terakhir gateway
adalah indeks 9 siklus itu, jadi beacon diam berlangsung sampai 7,0 s sesudahnya. Node keluar
window 2,0 s sesudah paket itu, memindai 2,0 sampai 3,2 s (beacon masih diam), lalu tidur 3 s dan
bangun dengan boot deep sleep (sekitar 0,3 sampai 0,5 s menurut perkiraan, belum diukur). Pindaian
kedua mulai sekitar 6,5 sampai 6,7 s dan menangkap beacon 7,0 s. Node masuk contact window lagi sekitar 7,1 s
sesudah paket terakhir gateway; bila pindaian kedua mulai sesudah 7,0 s, beacon berikutnya 8,0 s
dan jedanya sekitar 8,1 s. Jeda tanpa DATA yang dicetak pemeriksa diharapkan sekitar 7,1 sampai 8,2 s.
Ini kasus yang dimaksud butir 7d: pada 30 km/jam, 7 s setara 58 m, dan di S7 (zona nominal 100 m,
12 s) sisa zona sesudah satu ACK hilang praktis habis.

**(iii) Node keluar karena RSSI ACK di bawah ambang keluar.** Sama dengan (ii): ACK diterima, gateway
baru saja menerima paket, beacon diam 7 s. Kasus ini memang dimaksudkan sebagai akhir kontak, jadi
jedanya tidak merugikan.

Kasus 8 di env uji_hilang mengukur (ii) langsung: node tidak mendengarkan ACK siklus itu (menunggu
2000 ms tanpa menerima), gateway tetap menerima sepuluh paket dan mengirim ACK. Kriteria LULUS:
node mencatat ACK timeout, gateway mengirim ACK berpenanda siklus itu dengan n sama dengan jumlah
DATA-nya; jeda tanpa DATA dicatat dan dibandingkan dengan perkiraan di atas.

Firmware penelitian tidak diubah untuk butir ini. Bila Pembimbing I menghendaki jeda (ii) diperpendek,
pilihannya (belum dikerjakan): beacon diam diakhiri segera sesudah ACK dikirim, karena tenggat
terpanjang sudah lewat pada saat itu.

## 7e. Rekaman konfirmasi 15 menit

Biner dari commit ini: env `esp32dev` (node-1.3-swucb) dan `sweep` (node-1.3-sweep); gateway-1.5
tidak berubah (2b4aee16). Kriteria: butir 11 arahan 15 Nov, kedua log utuh, replay indeks, dan energi
median tiap arm dalam 1 % dari sweep dingin 21 Nov (42,44 / 46,23 / 59,39 / 80,50 mJ).
Catatan risiko (sudah dilaporkan 25 Nov): energi per transmisi tampak bergantung pada keadaan sel.
Rekaman dibuat pada tegangan sel sekitar 3,73 V, sama dengan sweep dingin.
