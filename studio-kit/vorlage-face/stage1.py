# cut + zoom + speed at source res. usage: stage1.py plan.json speed  (plan from motion.py, or a plain segs list)
import json,sys
P=json.load(open(sys.argv[1])); S=float(sys.argv[2])
segs=P['segs'] if isinstance(P,dict) else P; ZF=isinstance(P,dict) and P.get('zoom_first')
f=[];z=False;prev=None
for i,(a,b) in enumerate(segs):
    if prev is not None and a-prev>=0.45: z=not z
    prev=b
    zc=",crop=iw/1.07:ih/1.07:(iw-ow)/2:(ih-oh)*0.35,scale=720:1280:flags=lanczos" if z else ""
    if i==0 and ZF: zc=",crop=iw/1.5:ih/1.5:(iw-ow)/2:0,scale=720:1280:flags=lanczos"
    f.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS{zc},setsar=1[v{i}]")
    f.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={b-a-0.015:.3f}:d=0.015[a{i}]")
n=len(segs)
f.append("".join(f"[v{i}][a{i}]" for i in range(n))+f"concat=n={n}:v=1:a=1[cv][ca]")
f.append(f"[cv]setpts=PTS/{S},fps=30[vo]")
f.append(f"[ca]atempo={S},highpass=f=80,afftdn=nr=8:nf=-40,acompressor=threshold=-20dB:ratio=3:attack=10:release=150:makeup=2,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[ao]")
print(";\n".join(f))
