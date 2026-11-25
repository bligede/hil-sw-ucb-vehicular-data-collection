#include "fsm.h"
#include <esp_sleep.h>
#include "../config/params.h"
#include "SW_UCB_Agent.h"
#include "energy_meter.h"
#include "radio.h"
#include "sensor.h"

// ---- keadaan yang bertahan lintas deep sleep, didefinisikan di main.cpp ----
// Atribut RTC_DATA_ATTR hanya dipasang pada definisinya, bukan pada deklarasi
// extern ini, karena atribut penempatan section tidak berlaku untuk deklarasi.
extern uint16_t rtc_pkt_seq;
extern uint16_t rtc_ack_counter;
extern double   rtc_energi_akum_mJ;
extern uint8_t  rtc_arm_sekarang;
extern float    rtc_vbatt;
extern float    rtc_e_prev_mJ;
extern uint32_t rtc_cooldown_sampai_s;
extern uint32_t rtc_uptime_s;
extern bool     rtc_dalam_guard;
extern uint8_t  rtc_sweep_arm;
extern uint8_t  rtc_sweep_urutan[];
extern uint32_t rtc_sweep_rng;
extern uint16_t rtc_sweep_putaran;
extern uint16_t rtc_seq_awal;
#ifdef UJI_HILANG
extern uint8_t  rtc_uji_kasus;
#endif

extern SW_UCB_Agent agent;

#ifdef UJI_HILANG
// Saklar uji penyisipan kehilangan paket (catatan Pembimbing I 1 Nov 2026, B.3).
// HANYA untuk env uji_hilang, bukan firmware penelitian. Pola paket yang tidak
// dipancarkan berganti tiap siklus ACK mengikuti daftar berulang di bawah; bit k
// menyala berarti paket berindeks k dilewati. Paket yang dilewati tetap dihitung
// terkirim (rtc_ack_counter dan rtc_pkt_seq naik), dan node tetap menunggu
// selama waktu udara paket itu supaya jadwal siklus sama dengan pancaran nyata.
static const uint16_t UJI_HILANG_POLA[] = {
    0,                               // kasus 0: tidak ada
    (1u << 5),                       // kasus 1: satu di tengah
    (1u << 4) | (1u << 5),           // kasus 2: dua berturut-turut di tengah
    (1u << 8) | (1u << 9),           // kasus 3: dua terakhir
    (1u << 7) | (1u << 8) | (1u << 9), // kasus 4: tiga terakhir
    (1u << 0),                       // kasus 5: paket pertama
    // Tiga kasus berikut ditambahkan menurut pesan Pembimbing I 25 Nov 2026 butir 7c dan 7d.
    0x3FFu,                          // kasus 6: seluruh sepuluh paket
    (1u << 0) | (1u << 1) | (1u << 2), // kasus 7: tiga pertama
    (1u << 15),                      // kasus 8: semua terkirim, ACK diabaikan node (ACK hilang)
};
// Bit 15: node tidak mendengarkan ACK siklus itu, meniru ACK yang hilang di kanal
// sementara gateway menerima seluruh paket (perilaku beacon diam, butir 7d).
static const uint16_t UJI_HILANG_ABAIKAN_ACK = (1u << 15);
static const uint8_t UJI_HILANG_N_KASUS = sizeof(UJI_HILANG_POLA) / sizeof(UJI_HILANG_POLA[0]);
// Waktu udara terukur per arm (DOKUMENTASI_FIRMWARE.md Bagian 4.1), dibulatkan ke ms.
static const uint16_t UJI_HILANG_WAKTU_UDARA_MS[N_ARMS] = {83, 83, 99, 107};
static uint16_t s_pola_lewati = 0;

static void cetak_kasus_uji(uint8_t kasus, uint16_t pola) {
    char daftar[40];
    int pos = 0;
    daftar[0] = '\0';
    for (uint8_t k = 0; k < ACK_SETIAP_N; k++) {
        if (pola & (1u << k)) {
            pos += snprintf(daftar + pos, sizeof(daftar) - pos, "%s%u", pos ? "," : "", (unsigned)k);
        }
    }
    Serial.printf("UJI_HILANG kasus=%u lewati={%s}%s\n", (unsigned)kasus, daftar,
                  (pola & UJI_HILANG_ABAIKAN_ACK) ? " abaikan_ack" : "");
}
#endif

static FSMState s_state = STATE_IDLE;
static uint32_t s_t_masuk_window = 0;

const char* fsm_nama_state(FSMState s) {
    switch (s) {
        case STATE_IDLE:           return "IDLE";
        case STATE_CONTACT_WINDOW: return "CONTACT_WINDOW";
        case STATE_REWARD_EVAL:    return "REWARD_EVAL";
        case STATE_BATTERY_GUARD:  return "BATTERY_GUARD";
    }
    return "?";
}

FSMState fsm_state_sekarang() { return s_state; }

void fsm_init() { s_state = STATE_IDLE; }

// Tidur dalam, sekaligus mencatat waktu agar cooldown tetap terhitung meski
// millis() ikut hilang bersama RAM utama.
//
// Waktu terjaga ikut ditambahkan, bukan hanya durasi tidurnya. Satu siklus
// IDLE menghabiskan sekitar 1,2 detik untuk memindai, dan bila itu diabaikan,
// cooldown 60 detik berjalan jauh lebih lama daripada yang ditetapkan.
static void tidur(uint64_t detik) {
    rtc_uptime_s += (uint32_t)(millis() / 1000UL) + (uint32_t)detik;
    radio_tidur();
    Serial.flush();
    esp_deep_sleep((uint64_t)detik * 1000000ULL);
}

// ------------------------------ sweep -------------------------------------
#if MODE_SWEEP_AKTIF
// Urutan arm mode sweep diacak tiap putaran empat keputusan, dengan benih yang
// dicetak di log (Arahan Revisi Tesis 25 Nov 2026 B.1). Pada skenario tercepat
// hanya ada sekitar dua keputusan per lintasan, sehingga urutan tetap 1, 2, 3, 4
// akan selalu menaruh arm yang sama di bagian zona yang sama.
//
// Pembangkit xorshift32 (Marsaglia, 2003). Keadaannya disimpan di RTC RAM, jadi
// deret berlanjut lintas deep sleep dan lintas lintasan; giliran tidak kembali
// ke awal pada contact window berikutnya. Seluruh deret dapat dibangun ulang dari
// benih pada baris SWEEP_BENIH dengan tools/urutan_sweep.py.
static_assert(N_ARMS == 4, "baris SWEEP_PUTARAN mencetak empat arm");

static uint32_t sweep_acak() {
    uint32_t x = rtc_sweep_rng;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    rtc_sweep_rng = x;
    return x;
}

void fsm_sweep_putaran_baru() {
#if defined(SWEEP_URUTAN_1234) || defined(SWEEP_URUTAN_3142)
    // Urutan tetap hanya untuk mengulang uji lama (sweep dekat 19 Nov, C.3).
#ifdef SWEEP_URUTAN_3142
    static const uint8_t TETAP[N_ARMS] = {2, 0, 3, 1};
#else
    static const uint8_t TETAP[N_ARMS] = {0, 1, 2, 3};
#endif
    for (uint8_t i = 0; i < N_ARMS; i++) rtc_sweep_urutan[i] = TETAP[i];
#else
    // Fisher-Yates dari urutan 1, 2, 3, 4 pada setiap putaran.
    for (uint8_t i = 0; i < N_ARMS; i++) rtc_sweep_urutan[i] = i;
    for (uint8_t i = N_ARMS - 1; i > 0; i--) {
        const uint8_t j = (uint8_t)(sweep_acak() % (uint32_t)(i + 1));
        const uint8_t t = rtc_sweep_urutan[i];
        rtc_sweep_urutan[i] = rtc_sweep_urutan[j];
        rtc_sweep_urutan[j] = t;
    }
#endif
    rtc_sweep_arm = 0;
    rtc_sweep_putaran++;
    Serial.printf("SWEEP_PUTARAN p=%u urutan=%u,%u,%u,%u\n", (unsigned)rtc_sweep_putaran,
                  (unsigned)(rtc_sweep_urutan[0] + 1), (unsigned)(rtc_sweep_urutan[1] + 1),
                  (unsigned)(rtc_sweep_urutan[2] + 1), (unsigned)(rtc_sweep_urutan[3] + 1));
}
#endif

// ------------------------- CONTACT_WINDOW ---------------------------------
static void kirim_satu_paket() {
#if MODE_SWEEP_AKTIF
    // Arm tetap sepanjang satu siklus ACK; posisi putaran maju di evaluasi_reward().
    uint8_t arm_idx = rtc_sweep_urutan[rtc_sweep_arm % N_ARMS];
#else
    // Satu keputusan per siklus ACK (naskah Bab III): arm dipilih pada paket pertama
    // siklus dan dipakai sepuluh paket, sehingga t naik satu per siklus. rtc_ack_counter
    // bernilai nol pada paket pertama setelah evaluasi reward, masuk window, maupun
    // keluar karena timeout_window.
    uint8_t arm_idx = rtc_arm_sekarang;
    if (rtc_ack_counter == 0) {
        arm_idx = agent.select_arm();
        // Keempat indeks dicetak pada setiap keputusan, supaya replay dapat
        // membandingkan indeks, bukan hanya arm terpilih (catatan A.1, 1 Nov 2026).
        // Indeks tak hingga (N = 0) tercetak sebagai "inf".
        Serial.printf("IDX,t=%lu,I=%.6f;%.6f;%.6f;%.6f,N=%lu;%lu;%lu;%lu,pilih=%u\n",
                      (unsigned long)agent.t(),
                      agent.skor_terakhir(0), agent.skor_terakhir(1),
                      agent.skor_terakhir(2), agent.skor_terakhir(3),
                      (unsigned long)agent.n_terakhir(0), (unsigned long)agent.n_terakhir(1),
                      (unsigned long)agent.n_terakhir(2), (unsigned long)agent.n_terakhir(3),
                      (unsigned)(arm_idx + 1));
    }
#endif
    rtc_arm_sekarang = arm_idx;

    // Indeks paket di dalam siklus = rtc_ack_counter sebelum dinaikkan: 0 pada paket
    // pertama sesudah evaluasi reward, masuk window, maupun keluar karena timeout_window
    // (ketiganya mengosongkan rtc_ack_counter). Penanda siklus adalah nomor urut paket
    // berindeks 0; ACK yang penandanya lain ditolak di radio_tunggu_ack() (B.3).
    const uint8_t indeks = (uint8_t)rtc_ack_counter;
    if (indeks == 0) {
        rtc_seq_awal = rtc_pkt_seq;
#ifdef UJI_HILANG
        s_pola_lewati = UJI_HILANG_POLA[rtc_uji_kasus % UJI_HILANG_N_KASUS];
        cetak_kasus_uji((uint8_t)(rtc_uji_kasus % UJI_HILANG_N_KASUS), s_pola_lewati);
        rtc_uji_kasus = (uint8_t)((rtc_uji_kasus + 1) % UJI_HILANG_N_KASUS);
#endif
    }

    int16_t ax, ay, az;
    sensor_baca_mg(ax, ay, az);

    Payload p;
    p.arm       = (uint8_t)(arm_idx + 1);   // muatan memakai penomoran 1..4
    p.indeks    = indeks;
    p.seq       = rtc_pkt_seq;
    p.e_prev_mJ = rtc_e_prev_mJ;            // energi paket sebelumnya (D6)
    p.vbatt_V   = rtc_vbatt;
    p.ax = ax; p.ay = ay; p.az = az;

#ifdef UJI_HILANG
    if (s_pola_lewati & (1u << indeks)) {
        // Tidak dipancarkan; energi dicatat 0, jadwal dijaga dengan menunggu waktu udaranya.
        delay(UJI_HILANG_WAKTU_UDARA_MS[arm_idx]);
        rtc_e_prev_mJ = 0.0f;
        rtc_pkt_seq++;
        rtc_ack_counter++;
        Serial.printf("LEWATI seq=%u indeks=%u\n", (unsigned)p.seq, (unsigned)indeks);
        if (rtc_ack_counter >= ACK_SETIAP_N) s_state = STATE_REWARD_EVAL;
        return;
    }
#endif

    float e_mJ = radio_kirim_paket(p);

    rtc_e_prev_mJ = e_mJ;                   // dikirim pada paket berikutnya
    rtc_energi_akum_mJ += (double)e_mJ;
    rtc_pkt_seq++;
    rtc_ack_counter++;

    // k = indeks paket di siklus, ditambahkan di ujung baris pada node-1.3.
    // us = lama pencuplikan energi transmisi ini (pesan Pembimbing I 25 Nov 2026 butir 6).
    Serial.printf("TX seq=%u arm=%u e=%.2fmJ n=%u k=%u us=%lu\n",
                  (unsigned)p.seq, (unsigned)p.arm, e_mJ,
                  (unsigned)energy_jumlah_sampel(), (unsigned)indeks,
                  (unsigned long)energy_lama_us());

    if (rtc_ack_counter >= ACK_SETIAP_N) s_state = STATE_REWARD_EVAL;
}

// -------------------------- REWARD_EVAL -----------------------------------
//
// PENYIMPANGAN D15 terhadap Panduan HIL Subbab 2.5.
//
// Panduan memanggil beacon_scan_rssi() sesudah SETIAP paket untuk memeriksa
// apakah kendaraan masih di dalam jangkauan. Dengan durasi pemindaian 1.200 ms
// (D2), satu pemeriksaan seperti itu tiga kali lebih lama daripada seluruh
// siklus transmisi, sehingga laju paket runtuh dan jumlah siklus ACK per
// jendela kontak jatuh jauh di bawah perhitungan pada Dokumen Kerja Revisi.
//
// Penggantinya memakai keterangan yang sudah tersedia tanpa biaya tambahan:
// RSSI paket ACK, dan kegagalan menerima ACK itu sendiri. Kepergian kendaraan
// terdeteksi paling lambat satu siklus ACK, tanpa satu pun pemindaian tambahan.
//
// Catatan: kegagalan ACK tetap diberi penalti reward. Kegagalan itu memang
// peristiwa transmisi yang gagal, jadi sah dipelajari agen. Konsekuensinya,
// siklus terakhir tiap jendela kontak cenderung membawa satu penalti akibat
// kendaraan menjauh, bukan akibat pilihan arm. Pengaruhnya melemah seiring
// bertambahnya jumlah jendela dan perlu disebut di Bab Pembahasan.
static void evaluasi_reward() {
#ifdef UJI_HILANG
    int n_diterima;
    if (s_pola_lewati & UJI_HILANG_ABAIKAN_ACK) {
        // Radio tidak menerima selama batas tunggu ACK, seolah ACK hilang di kanal.
        Serial.println("UJI_HILANG ACK diabaikan");
        delay(ACK_TIMEOUT_MS);
        n_diterima = -1;
    } else {
        n_diterima = radio_tunggu_ack(rtc_seq_awal);
    }
#else
    int n_diterima = radio_tunggu_ack(rtc_seq_awal);
#endif
    float reward;
    bool kendaraan_pergi = false;

    if (n_diterima < 0) {
        reward = REWARD_TIMEOUT;
        kendaraan_pergi = true;
        Serial.println("ACK timeout -> penalti, keluar contact window");
    } else {
        float pdr = (float)n_diterima / (float)ACK_SETIAP_N;      // rasio [0,1]
        float e_rata = (float)(rtc_energi_akum_mJ / (double)ACK_SETIAP_N);

        // Normalisasi energi ke [0,1] terhadap batas atas empiris (Catatan
        // Perbaikan A.1). Tanpa ini, PDR dan energi berada pada skala yang jauh
        // berbeda dan salah satu komponen mendominasi secara trivial.
        float e_norm = e_rata / E_MAKS_mJ;
        if (e_norm > 1.0f) e_norm = 1.0f;
        if (e_norm < 0.0f) e_norm = 0.0f;

        reward = ALPHA * pdr - BETA * e_norm;

        int rssi_ack = radio_rssi_terakhir();
        Serial.printf("REWARD pdr=%.2f e_rata=%.2fmJ e_norm=%.3f r=%.3f rssi=%d\n",
                      pdr, e_rata, e_norm, reward, rssi_ack);

        if (rssi_ack < RSSI_EXIT) {
            kendaraan_pergi = true;
            Serial.printf("CONTACT_WINDOW keluar: rssi ACK=%d\n", rssi_ack);
        }
    }

    agent.update(rtc_arm_sekarang, reward);
    // Reward persis yang masuk ke agen, enam desimal, untuk replay berbasis indeks.
    Serial.printf("UPD,t=%lu,arm=%u,r=%.6f\n", (unsigned long)agent.t(),
                  (unsigned)(rtc_arm_sekarang + 1), reward);

#if MODE_SWEEP_AKTIF
    // Giliran lanjut ke arm berikutnya dalam putaran, juga lintas contact window,
    // sehingga sebaran siklus antar-arm tetap merata sepanjang sesi. Siklus yang
    // terpotong timeout_window tidak sampai ke sini, jadi arm-nya diulang.
    rtc_sweep_arm++;
    if (rtc_sweep_arm >= N_ARMS) fsm_sweep_putaran_baru();
#endif

    rtc_ack_counter = 0;
    rtc_energi_akum_mJ = 0.0;
    s_state = kendaraan_pergi ? STATE_IDLE : STATE_CONTACT_WINDOW;
}

// ------------------------------ tick --------------------------------------
void fsm_tick() {
    // --- BATTERY_GUARD: prioritas mutlak, diperiksa lebih dahulu ---
    //
    // Keadaan guard disimpan di RTC RAM, bukan pada variabel biasa. Deep sleep
    // menghapus RAM utama dan memulai program dari awal, sehingga penanda yang
    // disimpan sebagai variabel statis akan hilang dan node menganggap dirinya
    // tidak pernah masuk guard.
    //
    // Tanpa penanda itu, satu-satunya syarat masuk maupun keluar adalah ambang
    // 3,3 V, sehingga node kembali memancar begitu tegangan menyentuh 3,3 V
    // lagi. Tabel 4.1 naskah menetapkan syarat keluar pada 3,5 V, dan pita
    // 0,2 V itulah yang mencegah node berkedip masuk-keluar guard saat baterai
    // hampir habis dan tegangannya naik-turun mengikuti beban.
    // Pembacaan gagal tidak boleh memicu guard: nilai sah terakhir dipakai dan
    // kegagalannya dicatat. Node yang benar-benar kehabisan baterai tidak akan
    // menyala untuk membaca 0 V, jadi pembacaan rendah semacam itu selalu error baca.
    const float v_baca = energy_baca_vbatt_V();
    if (isnan(v_baca)) {
        Serial.printf("VBATT_GAGAL baca INA219 gagal 3 kali, memakai nilai terakhir %.2fV\n",
                      rtc_vbatt);
    } else {
        rtc_vbatt = v_baca;
    }

    if (rtc_dalam_guard) {
        if (rtc_vbatt > V_BATT_PULIH) {
            rtc_dalam_guard = false;
            s_state = STATE_IDLE;
            Serial.printf("BATTERY_GUARD pulih vbatt=%.2fV\n", rtc_vbatt);
        }
        else {
            Serial.printf("BATTERY_GUARD tetap vbatt=%.2fV (pulih di %.2fV)\n",
                          rtc_vbatt, V_BATT_PULIH);
            tidur(GUARD_SLEEP_S);
            return;  // tidak tercapai; deep sleep memulai ulang program
        }
    }
    else if (rtc_vbatt < V_BATT_MIN) {
        rtc_dalam_guard = true;
        s_state = STATE_BATTERY_GUARD;
        Serial.printf("BATTERY_GUARD masuk vbatt=%.2fV -> tidur %lus\n",
                      rtc_vbatt, (unsigned long)GUARD_SLEEP_S);
        tidur(GUARD_SLEEP_S);
        return;  // tidak tercapai
    }

    switch (s_state) {

    case STATE_IDLE: {
        // Cooldown sesudah keluar lewat batas waktu (D9)
        if (rtc_uptime_s < rtc_cooldown_sampai_s) {
            uint32_t sisa = rtc_cooldown_sampai_s - rtc_uptime_s;
            Serial.printf("COOLDOWN sisa %us\n", (unsigned)sisa);
            tidur(sisa < T_SLEEP_S ? T_SLEEP_S : (uint64_t)sisa);
            return;
        }

        int rssi = radio_scan_beacon();
        if (rssi > RSSI_DETECT) {
            rtc_ack_counter = 0;
            rtc_energi_akum_mJ = 0.0;
            s_t_masuk_window = millis();
            s_state = STATE_CONTACT_WINDOW;
            Serial.printf("CONTACT_WINDOW masuk rssi=%d t=%lu\n",
                          rssi, (unsigned long)agent.t());
        } else {
            tidur(T_SLEEP_S);
        }
        break;
    }

    case STATE_CONTACT_WINDOW: {
        // Satu-satunya kondisi keluar yang diperiksa di sini adalah batas waktu.
        // Kepergian kendaraan ditangani di REWARD_EVAL (lihat catatan D15).
        if (millis() - s_t_masuk_window >= TIMEOUT_WINDOW_MS) {
            Serial.println("CONTACT_WINDOW keluar: timeout_window");
            rtc_cooldown_sampai_s = rtc_uptime_s + (COOLDOWN_MS / 1000UL);
            rtc_ack_counter = 0;
            s_state = STATE_IDLE;
            break;
        }

        kirim_satu_paket();

        // Jeda hanya bila masih akan mengirim paket berikutnya; bila sudah
        // saatnya evaluasi ACK, node harus segera masuk mode terima.
        if (s_state == STATE_CONTACT_WINDOW) delay(JEDA_ANTAR_PAKET_MS);  // D7
        break;
    }

    case STATE_REWARD_EVAL:
        evaluasi_reward();
        break;

    // STATE_BATTERY_GUARD tidak muncul di sini. Seluruh penanganannya sudah
    // selesai di awal fungsi ini, yang selalu berakhir dengan deep sleep atau
    // dengan pemulihan ke IDLE, sehingga alur tidak pernah sampai ke switch
    // dalam keadaan guard.
    }
}
