# Hasil uji H-Minor 2, H-Minor 3, H-Mayor (b) dan perbandingan kecepatan L05 (12 Desember 2026 malam)

Alat: tools/uji_hipotesis.py dan tools/banding_l05_kecepatan.py. Rincian lengkap di UJI_HIPOTESIS.txt/.json dan
BANDING_L05_KECEPATAN.txt. Definisi dari Arahan 25 Nov 2026 A.1 dan A.2 (dibekukan). Aturan yang tidak diatur arahan
ditulis di kepala skrip dan ditetapkan sebelum hasil dihitung:
- keputusan sah menurut kuota_gps MODE lalu;
- kelas skenario dari A2_SKENARIO_1212 (himpunan sah);
- H-Mayor (b) utama memakai semua keputusan sah SW-UCB skenario, dengan fase tunak sebagai pelengkap;
- CI dihitung dengan bootstrap 10.000 ulangan, lintasan sebagai unit, benih 20261205;
- putusan tiap syarat: TERPENUHI bila seluruh CI 95 % memenuhi, TIDAK bila seluruh CI melanggar, TIDAK TEGAS bila CI
  memotong batas.

## H-Minor 2 (skenario kuat: arm terbanyak pada fase tunak adalah Arm 1)

| Skenario | Kelas | Fase tunak sah, Arm 1/2/3/4 | Arm terbanyak | Hasil | Bootstrap: arm terbanyak sama |
|---|---|---|---|---|---|
| K05 | KUAT | 77/63/16/7 | 1 | didukung | 65,4 % |
| K15 | KUAT | 97/66/13/11 | 1 | didukung | 90,4 % |
| L05 (pagi + sore) | KUAT | 77/77/72/9 | 1 dan 2 seri | tidak didukung (Arm 1 tidak tunggal) | 0,5 % |
| L15 | KUAT | 57/61/22/45 | 2 | tidak didukung | 46,1 % |
| L30 | KUAT | 13/151/11/16 | 2 | tidak didukung | 100 % |

Didukung pada 2 dari 5 skenario kuat (kelas K), tidak pada ketiga skenario kuat kelas L.
L05 per bagian: pagi 31/48/58/6 (Arm 3), sore 46/29/14/3 (Arm 1).
Koreksi: Arm 2 pagi 48, bukan 49 seperti di hitungan sebelumnya. Fase peralihan L05 adalah t = 1..50, dan tools/a2_skenario.py
sebelumnya memakai t0 = 0. Laporan A.2 12 Des sudah dibangun ulang dengan angka 48 (143).

## H-Minor 3 (skenario lemah: arm terbanyak tunak = arm terbaik atau setara, dan PDR tunak >= 80 %)

Satu-satunya skenario lemah: K30 (arm terbaik 4, setara 2 dan 3).

| Syarat | Nilai | Hasil |
|---|---|---|
| Arm terbanyak pada fase tunak | Arm 2 (24/95/31/12) | termasuk arm setara: YA |
| PDR fase tunak | 76,3 %, CI [72,8; 79,9] | di bawah 80 %: TIDAK |

H-Minor 3 tidak didukung: syarat arm terpenuhi, syarat PDR tidak. PDR tunak sebelum hujan 75,1 % (55 keputusan) dan
sesudah hujan 76,9 % (107 keputusan); keduanya di bawah 80 %. Keputusan yang tidak tercatat gateway saat gateway macet
tidak ikut.

## H-Mayor (b) (per skenario: energi per paket sukses di bawah worst-case, tidak lebih dari 10 % di atas statis optimal, PDR >= 80 %)

Semua skenario punya sedikitnya satu arm sapuan dengan PDR >= 80 %, jadi syarat PDR berlaku di semua skenario.

| Skenario | Statis optimal (arm, E genap) | Worst-case Arm 4 | SW-UCB E | E SWU / E opt, CI | < worst | <= 1,10 opt | PDR SW-UCB, CI | PDR >= 80 % |
|---|---|---|---|---|---|---|---|---|
| K05 | Arm 2, 52,44 mJ | 82,31 | 53,96 | 1,029 [0,957; 1,114] | TERPENUHI | TIDAK TEGAS | 88,4 [85,8; 91,1] | TERPENUHI |
| K15 | Arm 2, 61,76 | 82,86 | 61,49 | 0,996 [0,878; 1,126] | TERPENUHI | TIDAK TEGAS | 76,0 [72,6; 79,5] | TIDAK |
| K30 | Arm 4, 86,93 | 86,46 | 69,88 | 0,804 [0,754; 0,854] | TERPENUHI | TERPENUHI | 74,6 [71,4; 77,9] | TIDAK |
| L05 | Arm 2, 55,87 | 86,00 | 63,60 | 1,138 [0,925; 1,318] | TERPENUHI | TIDAK TEGAS | 79,6 [76,8; 82,7] | TIDAK TEGAS |
| L15 | Arm 2, 62,32 | 90,45 | 69,84 | 1,121 [0,946; 1,313] | TERPENUHI | TIDAK TEGAS | 80,0 [76,2; 83,5] | TIDAK TEGAS |
| L30 | Arm 2, 89,92 | 87,07 | 66,72 | 0,742 [0,513; 0,999] | TERPENUHI | TERPENUHI | 76,5 [73,7; 79,5] | TIDAK |

Energi dalam mJ per paket sukses. Hasil pada fase tunak sama arahnya (UJI_HIPOTESIS.txt).

- **< worst-case:** terpenuhi di keenam skenario.
- **<= 1,10 statis optimal:** terpenuhi di K30 dan L30; tidak tegas di empat skenario lain. Titik taksirannya
  1,029 / 0,996 / 1,138 / 1,121, dan tidak ada skenario yang seluruh CI-nya di atas 1,10.
- **PDR >= 80 %:** terpenuhi hanya di K05; tidak di K15, K30, L30; tidak tegas di L05 dan L15.

H-Mayor (b) tidak didukung pada setiap skenario. Yang menggagalkan adalah syarat PDR di K15, K30, dan L30.

Catatan definisi: pada K30 dan L30, statis optimal yang dipilih dari lintasan ganjil menghasilkan energi di lintasan
genap yang lebih tinggi daripada worst-case (86,93 vs 86,46; 89,92 vs 87,07). Di L30 Arm 2 terpilih dari lintasan ganjil
(71,43), padahal pada semua lintasan Arm 3 terendah (74,32). Rasio di kedua skenario ini karena itu kecil.

## Perbandingan L05_SWU_1210_1 pagi menurut kecepatan (agen sama)

| Kelompok | Lintasan | Kecepatan km/jam | Keputusan | PDR | ACK diterima | Reward rata | E/paket sukses | Arm 1/2/3/4 |
|---|---|---|---|---|---|---|---|---|
| dalam batas | 1, 3, 5, 6, 7 | 5,4 / 5,6 / 5,9 / 5,9 / 6,0 | 157 | 0,824 | 0,917 | +0,108 | 63,70 mJ | 37/54/59/7 |
| di atas batas | 2, 4, 9, 10 | 6,6 / 6,1 / 6,1 / 6,6 | 109 | 0,864 | 0,872 | +0,116 | 60,96 mJ | 6/66/29/8 |

Selisih (di atas - dalam batas), CI 95 % bootstrap lintasan (4 vs 5 lintasan):

| Besaran | Selisih | CI 95 % |
|---|---|---|
| PDR | +0,041 | [-0,003; +0,082] |
| ACK diterima | -0,046 | [-0,110; +0,030] |
| reward | +0,007 | [-0,088; +0,109] |
| E/paket sukses | -2,74 mJ | [-9,31; +3,77] |
| keputusan per lintasan | -4,15 | [-7,10; -1,35] |

PDR, ACK, reward, dan energi tidak berbeda nyata: semua CI memuat nol. Lintasan di atas 6 km/jam memberi sekitar 4
keputusan lebih sedikit per lintasan (31,4 vs 27,3), dan CI-nya tidak memuat nol.

Keterbatasan:
- Jumlah lintasan kecil (5 dan 4).
- Kelompok berselang-seling dalam waktu (t 37..249 dan 72..330), sehingga keadaan agen berbeda.
- Sebaran arm berbeda antara kedua kelompok.
- Lintasan 8 tanpa GPS tidak ikut.

Rentang yang ditanyakan (5,3-5,8 dan 6,1-6,5) berasal dari hitungan cepat di lapangan. Kecepatan di sini berasal dari
cara baku kuota_gps.
