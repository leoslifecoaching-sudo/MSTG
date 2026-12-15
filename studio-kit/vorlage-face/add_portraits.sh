#!/bin/bash
# Blendet Porträts (aus portrait_gfx.py) oben rechts ins fertige Video ein, mit kurzem Slide-in/out.
# usage: add_portraits.sh <in.mp4> <out.mp4> <portrait.png>@<start>-<end> [...]
# Zeiten in Sekunden des fertigen Videos (z.B. aus dem Whisper-Transkript). Bildnachweis steckt im PNG.
set -euo pipefail
IN=$1; OUT=$2; shift 2
ARGS=(); FC="[0:v]null[v0]"; i=0
for spec in "$@"; do
  png=${spec%@*}; tr=${spec#*@}; a=${tr%-*}; b=${tr#*-}; i=$((i+1))
  ARGS+=(-loop 1 -framerate 30 -i "$png")
  X="W-w-40+(w+60)*pow(max(0\,1-(t-$a)/0.35)\,3)+(w+60)*pow(min(1\,max(0\,(t-($b-0.35))/0.35))\,3)"
  FC="$FC;[v$((i-1))][$i:v]overlay=x='$X':y=210:enable='between(t\,$a\,$b)':shortest=1[v$i]"
done
ffmpeg -v error -y -i "$IN" "${ARGS[@]}" -filter_complex "$FC;[v$i]format=yuv420p[vo]" -map "[vo]" -map 0:a -c:v libx264 -preset medium -crf 18 -c:a copy -movflags +faststart "$OUT"
echo "fertig: $OUT"
