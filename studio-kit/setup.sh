#!/bin/bash
# MorningShow2Grow Studio-Kit installieren.
# usage: bash setup.sh [ZIELORDNER]   (Standard: /mnt/project-files)
# Kopiert Vorlagen, Intro, Logos, Porträts, Hashtags in den Zielordner und passt die Pfade in den Skripten an.
# Danach: bash <ZIEL>/vorlage-face/face_video.sh ...  bzw.  python3 <ZIEL>/vorlage-sprache/sprach_clip.py ...
set -euo pipefail
SRC=$(cd "$(dirname "$0")" && pwd); DST=${1:-/mnt/project-files}
mkdir -p "$DST"/{schnitt,uebergabe} /home/claude/fonts /home/claude/intro 2>/dev/null || true
for d in vorlage-face vorlage-sprache intro portraits hashtags automatik; do
  mkdir -p "$DST/$d"; cp -r --update=none "$SRC/$d/." "$DST/$d/"
done
if [ "$DST" != /mnt/project-files ]; then
  grep -rlZ "/mnt/project-files" "$DST"/{vorlage-face,vorlage-sprache,intro,portraits,automatik} 2>/dev/null | xargs -0 -r sed -i "s#/mnt/project-files#$DST#g"
fi
F=https://raw.githubusercontent.com/google/fonts/main/ofl
cd /home/claude/fonts 2>/dev/null && {
  [ -f Anton.ttf ] || curl -sSfL -o Anton.ttf "$F/anton/Anton-Regular.ttf"
  [ -f Montserrat.ttf ] || curl -sSfL -o Montserrat.ttf "$F/montserrat/Montserrat%5Bwght%5D.ttf"
  [ -f Montserrat-Italic.ttf ] || curl -sSfL -o Montserrat-Italic.ttf "$F/montserrat/Montserrat-Italic%5Bwght%5D.ttf"
}
cp --update=none "$SRC"/intro/assets_*.png /home/claude/intro/ 2>/dev/null || true
python3 -c "import PIL, numpy" 2>/dev/null || pip install -q pillow numpy
command -v ffmpeg >/dev/null || echo "ACHTUNG: ffmpeg fehlt (apt-get install -y ffmpeg)"
echo "Studio-Kit installiert in $DST"
