"""Left-hand search. Strings 1..6; frets relative to capo. Finger 0 is open, 5 thumb."""
import itertools, csv, sys
from pathlib import Path
import guitarpro as gp
from guitarpro import models as M

STANDARD=(64,59,55,50,45,40)
# Physical grips, low to high. Multiple fingerings can share a shape.
SHAPES={
 'C':('x32010','032010'),'Dm':('xx0231','000231'),'Em':('022000','023000'),
 'F':('133211','134211'),'G':('320003','210003'),'Am':('x02210','002310'),
 'Bdim':('x2343x','012430'),'A':('x02220','001230'),'B':('x24442','012341'),
 'D':('xx0232','000132'),'E':('022100','023100'),'G7':('320001','320001'),
 'G-alt':('320033','210034'),'Em-alt':('022000','012000'),'A-alt':('x02220','002130')}
def presets(frets,tuning):
 if tuple(tuning)!=STANDARD:return []
 result=[]
 for name,(shape,hand) in SHAPES.items():
  if len(frets)>=3 and all(shape[6-s]==str(f) for s,f in frets.items()):
   result.append((name,{s:int(hand[6-s]) for s in frets}))
 return result

def valid(frets,hand,thumb=False):
 if set(hand)!=set(frets):return False
 used={}
 for s,f in frets.items():
  h=hand[s]
  if not 1<=s<=6 or f<0 or h not in range(6) or (f==0)!=(h==0):return False
  if h==5 and (not thumb or s!=6):return False
  if h:used.setdefault(h,[]).append(s)
 if not used:return True
 pos={h:frets[ss[0]] for h,ss in used.items()}
 if max(pos.values())-min(pos.values())>5:return False
 for h,ss in used.items():
  if len(ss)>1:
   if h not in (1,3) or (h==3 and max(ss)-min(ss)>2):return False
   if any(frets[s]!=pos[h] for s in ss):return False
   if any(min(ss)<s<max(ss) and f<=pos[h] and hand[s]!=h for s,f in frets.items()):return False
  for k in used:
   if k<=h:continue
   delta=pos[k]-pos[h]
   if k==5:
    if abs(delta)>3:return False
   elif not 0<=delta<=min(5,1+ k-h+(k-h>=3)):return False
 return True

def options(frets,tuning=STANDARD,thumb=False,locks=None):
 locks=locks or {}
 keys=sorted(frets,reverse=True)
 templates=presets(frets,tuning)
 for vals in itertools.product(*[([locks[s]] if s in locks else [0] if not frets[s] else range(1,6 if thumb and s==6 else 5)) for s in keys]):
  h=dict(zip(keys,vals))
  if not valid(frets,h,thumb):continue
  names=[n for n,p in templates if h==p]
  cost=0 if not templates or names else 4
  for i,x in enumerate(vals):
   if not x:continue
   if x==5:cost+=3
   if x==4:cost+=.12
   if x in vals[:i]:cost+=.36 if x==1 else 1.2
   for k in range(i):
    if vals[k] and frets[keys[k]]==frets[keys[i]] and vals[k]>x:cost+=.6
  yield cost,h,','.join(names)

def pitch_options(pitches,tuning=STANDARD,capo=0,thumb=False):
 # Allow alternate strings only before the reference fretboard has been locked.
 choices=[[(s,p-o-capo) for s,o in enumerate(tuning,1) if 0<=p-o-capo<=21-capo] for p in pitches]
 for shape in itertools.product(*choices):
  frets=dict(shape)
  if len(frets)!=len(shape):continue
  for cost,h,name in options(frets,tuning,thumb):
   yield cost+.06*sum(frets.values()),frets,h,name

def grip_hints(frames,tuning,thumb):
 # Prepare the next half-bar grip, ending when the same string changes fret.
 blocks={}
 for t,items in sorted(frames.items()):
  for _,n,_ in items:
   blocks.setdefault((t-960)//1920,[]).append((t,n.string,n.value))
 hints={}
 for block in blocks.values():
  frets={}
  for _,s,f in block:frets.setdefault(s,f)
  positive={f for f in frets.values() if f}
  if not positive:continue
  target=min(positive)
  def rank(opt):
   cost,h,name=opt
   for s,f in frets.items():
    if f:cost+=abs(min(4,1+f-target)-h[s])*.95
   return cost
  best=min(options(frets,tuning,thumb),key=rank,default=None)
  if best:
   _,hand,name=best
   for t,s,f in block:
    if f and frets[s]==f:hints[t,s]=(hand[s],name)
 return hints

def solve(src,out,thumb=False):
 song=gp.parse(str(src));tr=song.tracks[0]
 tuning=tuple(s.value for s in tr.strings)
 if len(tuning)!=6:raise ValueError('six strings required')
 frames={};prev={}
 for bar,m in enumerate(tr.measures,1):
  for v in m.voices:
   for b in v.beats:
    for n in b.notes:
     if n.type not in (M.NoteType.normal,M.NoteType.tie):continue
     frames.setdefault(b.start,[]).append((bar,n,b.start+b.duration.time))
 hints=grip_hints(frames,tuning,thumb)
 active={};hist=[];paths=[(0,{},1,[])]
 for t,items in sorted(frames.items()):
  bar=items[0][0];new={n.string for _,n,_ in items if n.type==M.NoteType.normal}
  frets={s:f for s,(f,end) in active.items() if end>t}
  locks={}
  for _,n,end in items:
   s=n.string
   if s in frets:raise ValueError(('string collision',bar,s))
   frets[s]=n.value;active[s]=(n.value,end)
   if n.effect.leftHandFinger.value>=0:locks[s]=n.effect.leftHandFinger.value or 5
  candidates=[]
  for base,h,name in options(frets,tuning,thumb,locks):
   moving={n.string for _,n,_ in items if n.effect.hammer or
           (n.string in prev and prev[n.string][0].effect.hammer)}
   if any(h[s] and list(h.values()).count(h[s])>1 for s in moving):continue
   for s in new:
    if (t,s) in hints:
     d,label=hints[t,s]
     if h[s]!=d:base+=3.2
     elif label:name=label
   for cost,old,anchor,chain in paths:
    if any(old.get(s,(None,None))!=(f,h[s]) for s,f in frets.items() if s not in new):continue
    fingers={s:(f,h[s]) for s,f in frets.items()}
    poses=[max(1,f-h[s]+1) for s,f in frets.items() if f and h[s]!=5]
    at=sorted(poses)[len(poses)//2] if poses else anchor
    penalty=.58*abs(at-anchor)+.42*sum(abs(x-at) for x in poses)+.06*(at-1)
    for s,(f,d) in fingers.items():
     if not f:continue
     if s in old and old[s][0]==f and old[s][1]!=d:penalty+=2.4
     if s in prev and prev[s][0].effect.hammer and s in new:
      before=prev[s][0].value
      if before and (before-f)*(old.get(s,(0,0))[1]-d)<=0:penalty+=100
     for ss,(ff,dd) in old.items():
      if dd==d and ss!=s and ss not in fingers and not (d==1 and ff==f):
       penalty+=.15*abs(ss-s)+(.85 if prev[ss][0].effect.letRing else 0)
    if penalty>=100:continue
    candidates.append((cost+base+penalty,fingers,at,chain+[(h,name)]))
  paths=[];seen=set()
  for state in sorted(candidates,key=lambda q:q[0]):
   key=(tuple(sorted(state[1].items())),state[2])
   if key not in seen:paths.append(state);seen.add(key)
   if len(paths)>=48:break
  if not paths:raise ValueError(('manual review',bar,t,frets))
  hist.append((bar,t,items,frets))
  prev={s:v for s,v in prev.items() if s in frets}
  for _,n,_ in items:prev[n.string]=(n,t)
 out=Path(out);out.mkdir(exist_ok=True)
 with (out/'fingers.csv').open('w',encoding='utf-8-sig',newline='') as file:
  w=csv.writer(file);w.writerow(['小节','拍','弦','品','左手','同时占弦','匹配手型'])
  for (bar,t,items,frets),(h,name) in zip(hist,paths[0][3]):
   for _,n,_ in items:
    d=h[n.string]
    if d:n.effect.leftHandFinger=M.Fingering(d if d!=5 else 0)
    if n.type==M.NoteType.normal:w.writerow([bar,round(1+(t-tr.measures[bar-1].start)/960,3),n.string,n.value,d if d!=5 else 'T',str(frets),name])
 gp.write(song,str(out/'fingers.gp5'))
 print(len(hist),'hand states')
if __name__=='__main__':solve(sys.argv[1],sys.argv[2],'--thumb' in sys.argv)
