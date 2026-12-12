#!/bin/bash
# Sambung ulang otomatis rekam gateway bila pembacaan CP2102 putus (Traceback/SerialException),
# port hilang karena CP2102 dicabut, atau berkas tidak bertambah lebih dari DIAM detik.
# Sesudah putus: tunggu port COM11 ada lagi, mulai bagian baru, pastikan gateway menjawab (id_window berlaku);
# bila tidak menjawab, coba lagi dengan bagian berikutnya. Tidak pernah berhenti sendiri.
# Pemakaian: [TGL=1211] [PFX=lanjut] [DIAM=300] [PORT=COM11] sambung_otomatis.sh ID BAGIAN_AKTIF NOMOR_BERIKUTNYA
#   contoh: TGL=1211 sambung_otomatis.sh K05_SWP_1211_1 K05_SWP_1211_1 1
#   (NOMOR 1 menghasilkan awalan ID_lanjut, nomor 2 dst menghasilkan ID_lanjut2 dst)
ID=$1; AKTIF=$2; N=$3; DIAM=${DIAM:-300}; PFX=${PFX:-lanjut}; TGL=${TGL:-1211}; PORT=${PORT:-COM11}
cd D:/Wahyu/TESIS/firmware || exit 1
PY=C:/Users/user/AppData/Local/Programs/Python/Python312/python.exe
D=data/lapangan/$TGL
LOG=$D/${ID}_sambung_otomatis.txt
nama() { if [ "$1" = "1" ]; then echo "${ID}_${PFX}"; else echo "${ID}_${PFX}$1"; fi; }
ada_port() { $PY -I -c "import serial.tools.list_ports as l,sys; sys.exit(0 if any(p.device=='$PORT' for p in l.comports()) else 1)"; }
pantau() { $PY -I tools/pantau_lapangan.py --gateway $D/$1_gateway.csv --diam-maks 300 --bunyi-kontak > /dev/null 2>&1 & }
henti() {
  powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { \$_.CommandLine -match '$1(\s|_gateway|\$)' } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force }" > /dev/null 2>&1
}
echo "$(date +%H:%M:%S) mulai mengawasi $AKTIF" >> $LOG
pantau $AKTIF
# perbaikan 12 Des 2026: Traceback lama yang sudah ada di stdout sebelum pengawasan dimulai tidak dihitung
# (dulu membuat pengawas langsung pindah ke bagian berikutnya). Hanya isi stdout sesudah OFS byte yang diperiksa.
OFS=$(stat -c %s $D/${AKTIF}_rekam_stdout.txt 2>/dev/null || echo 0)
while true; do
  F=$D/${AKTIF}_gateway.csv; S=$D/${AKTIF}_rekam_stdout.txt
  sebab=""
  if tail -c +$((OFS+1)) $S 2>/dev/null | grep -q "Traceback\|SerialException"; then sebab="putus (SerialException)"; fi
  if [ -z "$sebab" ] && [ -f $F ]; then
    a=$(( $(date +%s) - $(stat -c %Y $F) ))
    [ $a -gt $DIAM ] && sebab="diam $a s tanpa error"
  fi
  if [ -n "$sebab" ]; then
    akhir=$(date -d @$(stat -c %Y $F) +%H:%M:%S)
    henti $AKTIF
    while true; do
      until ada_port; do sleep 3; done
      BARU=$(nama $N); N=$((N+1))
      echo "# rekam $sebab, berkas terakhir ditulis $akhir; disambung otomatis ke $BARU pada $(date +%H:%M:%S)" >> $F
      $PY -I tools/rekam.py --gateway $PORT --id $ID --detik 0 --awalan $D/$BARU > $D/${BARU}_rekam_stdout.txt 2>&1 &
      sleep 12
      if grep -q "id_window=$ID berlaku" $D/${BARU}_gateway.csv 2>/dev/null; then
        AKTIF=$BARU; OFS=0; pantau $AKTIF
        echo "$(date +%H:%M:%S) $sebab; terakhir ditulis $akhir; lanjut ke $AKTIF" >> $LOG
        break
      fi
      echo "$(date +%H:%M:%S) $BARU tidak dijawab gateway; dicoba lagi" >> $LOG
      henti $BARU; F=$D/${BARU}_gateway.csv; sebab="tidak dijawab"; sleep 5
    done
    sleep 3
  fi
  sleep 3
done
