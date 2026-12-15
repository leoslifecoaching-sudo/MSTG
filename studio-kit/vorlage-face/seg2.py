import re,sys,json
import subprocess as sp; D=float(sp.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",sys.argv[2]]))
ev=[(m.group(1),float(m.group(2))) for m in (re.match(r'silence_(start|end): ([\d.]+)',l) for l in open(sys.argv[1])) if m]
sil=[];s=None
for k,v in ev:
    if k=='start': s=v
    elif s is not None: sil.append((s,v)); s=None
if s is not None: sil.append((s,D))
PRE,POST=0.06,0.10
keep=[];cur=0.0
for a,b in sil:
    # speech from cur..a ; silence a..b
    if a>cur: keep.append([max(0,cur-PRE) if keep else max(0,cur-PRE),a+POST])
    cur=b
if cur<D: keep.append([cur-PRE,D])
m=[]
for a,b in keep:
    a=max(0,a);b=min(D,b)
    if m and a-m[-1][1]<0.12: m[-1][1]=max(m[-1][1],b)
    else: m.append([a,b])
m=[x for x in m if x[1]-x[0]>0.15]
print(json.dumps([[round(a,3),round(b,3)] for a,b in m]))
print(len(m),round(sum(b-a for a,b in m),2),file=sys.stderr)
