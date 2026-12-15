#!/bin/bash
# MorningShow2Grow Face-Video-Vorlage: Pausen kuerzen, max 90 s, Grade, News-Rahmen, Bauchbinde, Ticker, Abspann (Intro v6 mit Tagesdatum).
# Unruhe-Regel: nie Hinsetzen, Wackeln, Griff zum Handy zeigen (motion.py).
# usage: face_video.sh <input.mp4> <output.mp4> "<Quelle/Thema>" "<Zitat oder Themenzeile>" "<Ticker-Text>" [Datum|auto]
# Bauchbinde: immer LEON FISCHER / Independent Reporter & Founder (in news_gfx.py), Thema nur als Zitat.
set -euo pipefail
IN=$1; OUT=$2; TITLE=$3; SUB=$4; TICK=$5; DATE=${6:-auto}
V=/mnt/project-files/vorlage-face; W=$(mktemp -d /home/claude/fv.XXXX)
mkdir -p /home/claude/fonts /home/claude/intro
cp -n /mnt/project-files/intro/assets_*.png /home/claude/intro/
F=https://raw.githubusercontent.com/google/fonts/main/ofl
[ -f /home/claude/fonts/Montserrat.ttf ] || curl -sSfL -o /home/claude/fonts/Montserrat.ttf "$F/montserrat/Montserrat%5Bwght%5D.ttf"
[ -f /home/claude/fonts/Anton.ttf ] || curl -sSfL -o /home/claude/fonts/Anton.ttf "$F/anton/Anton-Regular.ttf"
# 1 Grafiken (Rahmen bleibt gleich, nur Bauchbinde/Ticker aendern sich)
mkdir -p $W/gfx; TW=$(python3 $V/news_gfx.py $W/gfx "$TITLE" "$SUB" "$TICK" "$DATE" | cut -d' ' -f1)
# 2 Abspann: einmal pro Tag erzeugen, danach wiederverwenden
DK=$(python3 -c "import datetime,zoneinfo;print(datetime.datetime.now(zoneinfo.ZoneInfo('Europe/Berlin')).date())")
OUTRO=/mnt/project-files/intro/MorningShow2Grow_Intro_v6_$DK.mp4
if [ "$DATE" != auto ] || [ ! -f "$OUTRO" ]; then
  [ "$DATE" != auto ] && OUTRO=$W/outro.mp4
  python3 $V/intro_gfx4.py $W/ov.mp4 "$DATE"; python3 $V/intro_audio6.py $W/oa.wav
  ffmpeg -v error -y -i $W/ov.mp4 -i $W/oa.wav -c:v copy -c:a aac -b:a 192k -shortest "$OUTRO"
fi
# 3 Pausen finden, Tempo so waehlen, dass Video + Abspann <= 90 s (max 1.10x)
ffmpeg -hide_banner -i "$IN" -af silencedetect=noise=-35dB:d=0.3 -f null - 2>&1 | grep -oE "silence_(start|end): [0-9.]+" > $W/sil.txt || true
python3 $V/seg2.py $W/sil.txt "$IN" > $W/segs.json 2>$W/len.txt
S=$(python3 -c "l=float(open('$W/len.txt').read().split()[1]);print(round(min(1.10,max(1.0,l/87.4)),3))")
# 4 Schnitt + Tempo (schnell, Quellaufloesung)
# 4a Unruhige Stellen: Anfang reinzoomen, Griff zum Handy am Ende wegschneiden, Umsetzen in der Mitte mit Markenkarte ueberdecken
python3 $V/motion.py "$IN" $W/sil.txt $W/segs.json $S > $W/plan.json; cat $W/plan.json
COV=$(python3 -c "import json,sys;c=json.load(open(sys.argv[1]))['covers'];print('+'.join('between(t,%s,%s)'%(a,b) for a,b in c) or '0')" $W/plan.json)
python3 $V/stage1.py $W/plan.json $S > $W/fc1.txt
ffmpeg -v error -y -i "$IN" -filter_complex_script $W/fc1.txt -map "[vo]" -map "[ao]" -c:v libx264 -preset ultrafast -crf 8 -c:a pcm_s16le $W/s1.mov
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $W/s1.mov)
# 5 Grade + Overlays
G="hqdn3d=1.5:1.5:3:3,colorbalance=rs=-0.04:gs=-0.01:bs=0.04:rm=-0.03:bm=0.03,eq=contrast=1.06:saturation=1.05:gamma=1.03,scale=1080:1920:flags=lanczos,unsharp=7:7:0.9:5:5:0,cas=0.4"
ffmpeg -v error -y -i $W/s1.mov -loop 1 -framerate 30 -t $D -i $W/gfx/frame.png -loop 1 -framerate 30 -t $D -i $W/gfx/lt.png -loop 1 -framerate 30 -t $D -i $W/gfx/ticker.png -loop 1 -framerate 30 -t $D -i $W/gfx/card.png \
 -filter_complex "[0:v]$G[g0];[g0][4]overlay=enable='$COV':shortest=1,drawbox=x=12:y=1708:w=1056:h=62:color=white:t=fill[g];[g][3]overlay=x='163-mod(t*110\,$TW)':y=1708:shortest=1[g2];[g2][1]overlay=shortest=1[g3];[g3][2]overlay=x='12-1100*pow(max(0\,1-(t-0.6)/0.4)\,3)-1100*pow(min(1\,max(0\,(t-7.5)/0.4))\,3)':y=1260:enable='between(t\,0.6\,8.0)':shortest=1,format=yuv420p[vo]" \
 -map "[vo]" -map 0:a -c:v libx264 -preset medium -crf 18 -c:a aac -b:a 192k -t $D $W/main.mp4
# 6 Abspann anhaengen
ffmpeg -v error -y -i $W/main.mp4 -i "$OUTRO" -filter_complex "[0:v]setsar=1[a];[1:v]fps=30,setsar=1,format=yuv420p[b];[0:a]aresample=48000,aformat=channel_layouts=stereo[x];[1:a]aresample=48000,aformat=channel_layouts=stereo[y];[a][x][b][y]concat=n=2:v=1:a=1[v][au]" -map "[v]" -map "[au]" -c:v libx264 -preset medium -crf 18 -c:a aac -b:a 192k -movflags +faststart "$OUT"
echo "fertig: $OUT ($(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT") s, Tempo $S)"
rm -rf $W
