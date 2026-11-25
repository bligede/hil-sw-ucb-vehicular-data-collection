// energy_meter.h — pengukuran energi transmisi dengan INA219
//
// PENYIMPANGAN D1 terhadap Panduan HIL Subbab 2.3.
//
// Panduan HIL memanggil pembacaan INA219 SESUDAH LoRa.endPacket() selesai.
// Karena endPacket() memblokir sampai transmisi tuntas, radio sudah kembali ke
// mode siaga ketika arus dibaca. Nilai yang terekam adalah arus siaga, lalu
// dikalikan durasi transmisi. Akibatnya E_actual bukan hanya terlalu kecil,
// tetapi hampir seragam untuk keempat arm, sebab arus siaga tidak bergantung
// pada TP maupun CR. Komponen energi pada fungsi reward berubah menjadi derau
// dan Hipotesis Minor 2 tidak dapat diuji.
//
// Modul ini menggantinya dengan integrasi daya sepanjang rentang transmisi:
//   E = sum( V_bus * I_i * dt_i )
// Mode ADC diubah ke konversi tunggal 12-bit (532 us). Mode SAMPLE_MODE_128
// pada Panduan memerlukan 68,1 ms per pembacaan, lebih panjang daripada waktu
// udara sebagian arm (82 ms untuk Arm 1), sehingga satu pasang pembacaan tidak
// selesai di dalam rentang transmisi.
//
// Tegangan bus dibaca sekali sebelum transmisi karena tegangan baterai praktis
// tetap sepanjang rentang 100 ms, sehingga tiap cuplikan hanya perlu satu
// transaksi I2C untuk arus.
//
// Kriteria uji (pesan Pembimbing I 25 Nov 2026 butir 6, menggantikan ambang rasio
// Arm 4 / Arm 1 >= 2,0 yang dicabut pada catatan 26 Okt 2026 B.1): lama
// pencuplikan sama dengan waktu udara tiap arm, dan energi naik monoton dari
// Arm 1 ke Arm 4. Rasio mendekati 1,0 berarti pencuplikan di luar rentang transmisi.
// Lama pencuplikan dicetak pada baris TX sebagai us=<mikrodetik> sejak node-1.3.

#pragma once
#include <Arduino.h>

bool  energy_init();          // false bila INA219 tidak menjawab di I2C
void  energy_begin();         // panggil TEPAT sebelum LoRa.beginPacket()
void  energy_sample();        // panggil berulang selama radio memancar
float energy_end_mJ();        // panggil sesudah transmisi tuntas

float energy_vbatt_V();       // tegangan bus terakhir (untuk BATTERY_GUARD)
float energy_baca_vbatt_V();  // pembacaan tegangan baru, di luar transmisi;
                              // NAN bila tiga pembacaan berturut-turut gagal
uint16_t energy_jumlah_sampel(); // cuplikan pada transmisi terakhir; nol
                                 // menandakan pencuplikan tidak berjalan
uint32_t energy_lama_us();       // lama pencuplikan transmisi terakhir, dari
                                 // energy_begin() sampai cuplikan penutup, mikrodetik
