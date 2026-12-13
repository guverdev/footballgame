#!/bin/bash
# Builds the match narration from Guver's own recording (real voice, no cloning).
set -e
cd "$(dirname "$0")"
SRC="$HOME/Downloads/WhatsApp Ptt 2026-12-13 at 6.07.00 PM.ogg"
rm -rf final piezas; mkdir -p final piezas w16
pieza() { d=$(echo "$3 - $2" | bc -l); fo=$(echo "$d - 0.09" | bc -l)
  ffmpeg -v error -y -ss $2 -to $3 -i "$SRC" -af "highpass=f=90,afftdn=nr=10:nf=-40,afade=t=in:d=0.03,afade=t=out:st=${fo}:d=0.09" -ar 48000 -ac 1 piezas/$1.wav; }
pieza inicio_a 0.90 13.10;  pieza inicio_b 14.10 16.36; pieza gol_a 77.25 78.55;   pieza gol_e 86.45 91.32
pieza lluvia 93.30 96.54;   pieza fallo 123.05 124.77;  pieza penal 125.82 133.95;  pieza baggio 140.45 144.08
pieza gol2_a 166.75 169.30; pieza gol2_c 175.58 177.24; pieza final_a 193.46 197.28; pieza final_b 198.48 201.30
pieza palo 54.95 57.90
linea() { out=$1; shift; n=$#; ins=(); f=""; cat=""; i=0
  for p in "$@"; do ins+=(-i "piezas/$p.wav"); f="${f}[${i}:a]apad=pad_dur=0.35[p${i}];"; cat="${cat}[p${i}]"; i=$((i+1)); done
  ffmpeg -v error -y "${ins[@]}" -filter_complex "${f}${cat}concat=n=${n}:v=0:a=1,acompressor=threshold=-22dB:ratio=3:attack=5:release=120:makeup=3,loudnorm=I=-15:TP=-1.5:LRA=7[o]" -map "[o]" -ar 32000 -ac 1 -c:a pcm_s16le -bitexact -map_metadata -1 final/$out.wav; }
linea inicio inicio_a inicio_b; linea inicio_corto inicio_b; linea gol1 gol_a gol2_c; linea gol2 gol2_a; linea golpenal gol_a gol_e
linea penal penal; linea baggio baggio; linea fallo fallo; linea lluvia lluvia; linea palo palo; linea final final_a final_b
for f in final/*.wav; do n=$(basename $f .wav); d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $f); h=$(xxd -s 36 -l 4 -p $f)
  ffmpeg -v error -y -i $f -ar 16000 w16/$n.wav
  t=$(whisper-cli -m ~/Downloads/modelos-whisper/ggml-large-v3-turbo-q5_0.bin -l es -nt -np w16/$n.wav 2>/dev/null | tr -d '\n' | cut -c1-150)
  echo "$n ${d}s cab=$h |$t"; done
du -sh final | cut -f1
