"""Single solo guitar audio to fingerable quantized GP5 and time-aligned preview."""
import argparse,sys,subprocess,json,csv,itertools,shutil
from pathlib import Path
cache=Path.home()/'.cache/guitar-tab-visualizer'
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'HandLab')]
import numpy as np,onnxruntime as ort,guitarpro as gp,guitarpro.models as g,hand
from scipy.signal import find_peaks
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('input',type=Path);p.add_argument('out',type=Path)
p.add_argument('--seconds',type=float);p.add_argument('--bpm',type=float)
p.add_argument('--offset',type=float);p.add_argument('--meter',choices=['4/4','3/4','6/8','12/8'],default='4/4')
p.add_argument('--tuning',default='40,45,50,55,59,64');p.add_argument('--capo',type=int,default=0)
p.add_argument('--threshold',type=float,default=.4)
args=p.parse_args();out=args.out
out.mkdir(parents=True,exist_ok=True)
if any(out.iterdir()):sys.exit('Use a fresh output directory')
T=list(reversed(list(map(int,args.tuning.split(',')))))
assert len(T)==6 and 0<=args.capo<=12
rate=22050
trim=['-t',str(args.seconds)] if args.seconds else []
x=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-nostdin','-i',str(args.input),*trim,'-vn','-ac','1','-ar',str(rate),'-f','s16le','-']),'<i2').astype('f')/32768
duration=len(x)/rate
# ONNX overlapping contexts, step 256 samples.
op=ort.SessionOptions();op.intra_op_num_threads=2
model=ort.InferenceSession(str(cache/'nmp.onnx'),op)
padded=np.pad(x,(3840+4096,43844))
frames=[]
for i in range(0,len(x)+4096,142*256):
 z=model.run(['StatefulPartitionedCall:2','StatefulPartitionedCall:1'],{model.get_inputs()[0].name:padded[i:i+43844][None,:,None]})
 frames.append(np.array(z)[:,0,15:-15])
on,held=np.concatenate(frames,axis=1)
cand=[]
for pitch in range(min(T)+args.capo,max(T)+22):
 j=pitch-21
 for i in find_peaks(on[:,j],height=args.threshold,distance=9)[0]:
  t=max(0.,float((i-16)*256/rate))
  if t>=duration-.045 or held[i:i+9,j].mean()<.30:continue
  q=i+5
  while q<len(held) and held[q,j]>.29 and q<i+260:q+=1
  u=min(duration,max(t+.11,(q-16)*256/rate))
  pos=round(t*rate); y=x[pos:pos+3072]
  z=abs(np.fft.rfft(y*np.hanning(len(y)),8192))
  hz=440*2**((pitch-69)/12)
  mag=sum(max(z[round(h*hz*8192/rate)-2:round(h*hz*8192/rate)+3])/h for h in range(1,4))
  cand.append((t,pitch,u,float(on[i,j]),float(mag)))
cand.sort()
# Suppress retriggering of decaying tones by other strings.
accepted=[];last={};weak=[]
for t,pitch,u,prob,mag in cand:
 prev=x[max(0,round(t*rate)-3200):max(0,round(t*rate)-128)]
 hz=440*2**((pitch-69)/12)
 z=abs(np.fft.rfft(prev*np.hanning(len(prev)),8192))
 before=sum(max(z[round(h*hz*8192/rate)-2:round(h*hz*8192/rate)+3])/h for h in range(1,4))
 if (mag<before*1.13 and prob<.85 and t-last.get(pitch,-5)<2) or (mag<before*1.07 and prob<.53):
  weak.append((t,pitch,'decay'));continue
 last[pitch]=t;accepted.append((t,pitch,u,prob,mag))
cand=accepted
if not cand:sys.exit('No pitched events detected')
times,ps,ends,conf,mags=np.array(cand).T
# Fit a quarter-note pulse with subdivisions. A supplied BPM locks tempo.
w=conf*(1+.55*(ps<55))*np.clip(mags/(np.median(mags)+1e-6),.33,2)
def pulse(b):
 phi=np.exp(2j*np.pi*times*b/60)
 z=[(w*phi**h).sum()/w.sum() for h in [1,2,4]]
 return .5*abs(z[0])+.85*abs(z[1])+.32*abs(z[2])-.34*abs(np.log2(b/82))
tempo=args.bpm or float(max(np.arange(52,126,.1),key=pulse))
unit=15/tempo
def phase(o):
 d=(times-o)/unit
 return float(np.average(np.cos(d*2*np.pi)+.6*np.cos(d*np.pi)+.5*np.cos(d*np.pi/2),weights=w))
origin=args.offset if args.offset is not None else float(max(np.linspace(times[0]-unit*3.6,times[0]+unit*.45,100),key=phase))
num,den=map(int,args.meter.split('/'));size=num*16//den
events=[];reject=weak;target=3
groups={}
for c in cand:
 k=max(0,round((c[0]-origin)/unit))
 groups.setdefault(k,[]).append(c)
for k,seq in sorted(groups.items()):
 seq.sort(key=lambda c:-c[3])
 active=[n for n in events if n['stop']>k]
 shape={};pitches=set()
 for t,pitch,u,prob,mag in seq:
  if pitch in pitches or len(shape)>=5:
   reject.append((t,pitch,'duplicate or dense'));continue
  opts=[]
  for s,o in enumerate(T,1):
   f=pitch-o-args.capo
   if not 0<=f<=21-args.capo or s in shape:continue
   new={**shape,s:f}
   for release in range(len(active)+1):
    keep=active[release:]
    if any(n['s'] in new or n['p']==pitch for n in keep):continue
    grip={**new,**{n['s']:n['f'] for n in keep}}
    pressed=[v for v in grip.values() if v]
    if pressed and max(pressed)-min(pressed)>4:continue
    if next(hand.options(grip,T),None) is None:continue
    cost=release*4+(.37*f+abs(f-target)*.7 if f else -.9)+.7*((pitch<55)!=(s>=4))
    opts.append((cost,s,f,release));break
  if not opts:
   reject.append((t,pitch,'no feasible grip'));continue
  _,s,f,r=min(opts)
  for n in active[:r]:n['stop']=k;n['u']=min(n['u'],t)
  active=active[r:]
  shape[s]=f;pitches.add(pitch)
  vel=int(np.clip(79+14*np.log2((mag+.01)/(np.median(mags)+.01)),49,110))
  events.append(dict(k=k,stop=max(k+1,round((u-origin)/unit)),s=s,f=f,p=pitch,l=2 if pitch<55 else 1,v=vel,t=t,u=u,confidence=prob))
 if any(shape.values()):target=np.median([v for v in shape.values() if v])
events.sort(key=lambda n:n['t'])
for n in events:
 n['u']=max(n['t']+.02,n['u'])
with (out/'events.csv').open('w',newline='') as f:
 wr=csv.DictWriter(f,fieldnames=list(events[0]));wr.writeheader();wr.writerows(events)
with (out/'rejected.csv').open('w',newline='') as f:
 wr=csv.writer(f);wr.writerow(['time','midi','reason']);wr.writerows(reject)
with (out/'performance.csv').open('w',newline='') as f:
 wr=csv.writer(f);wr.writerow('start end string fret midi voice velocity tech'.split())
 for n in events:wr.writerow([n[key] for key in ['t','u','s','f','p','l','v']]+[''])
song=g.Song(title='Acoustic study',tempo=round(tempo));tr=song.tracks[0]
tr.strings=[g.GuitarString(s,v) for s,v in enumerate(T,1)];tr.offset=args.capo;tr.channel.instrument=25
for base in range(0,max(n['stop'] for n in events),size):
 if base:song.newMeasure()
 m=tr.measures[-1];m.header.timeSignature.numerator=num;m.header.timeSignature.denominator.value=den
 if den==8:m.header.timeSignature.beams=[3]*(num//3)+[0]*(4-num//3)
 for l,voice in enumerate(m.voices,1):
  ns=[n for n in events if n['l']==l and n['k']<base+size and n['stop']>base]
  bounds=sorted({base,base+size}|{i for n in ns for i in (n['k'],n['stop']) if base<i<base+size})
  for k,b in zip(bounds,bounds[1:]):
   playing=[n for n in ns if n['k']<=k<n['stop']]
   while k<b:
    d=max(d for d in (1,2,3,4,6,8,12,16) if d<=b-k and (k-base)%({3:1,6:2,12:4}.get(d,d))==0)
    dot=d in [3,6,12]
    bt=g.Beat(voice,start=960+k*240,duration=g.Duration(16//(2*d//3 if dot else d),isDotted=dot),status=g.BeatStatus.normal if playing else g.BeatStatus.rest)
    for n in playing:
     note=g.Note(bt,string=n['s'],value=n['f'],velocity=n['v'],type=g.NoteType.normal if n['k']==k else g.NoteType.tie)
     note.effect.letRing=n['stop']-n['k']>=2;bt.notes.append(note)
    voice.beats.append(bt);k+=d
gp.write(song,str(out/'score.gp5'))
check=gp.parse(str(out/'score.gp5')).tracks[0]
assert all(sum(b.duration.time for b in v.beats)==m.header.length for m in check.measures for v in m.voices)
assert sorted(((b.start-960)//240,n.string,n.value,l)for m in check.measures for l,v in enumerate(m.voices,1) for b in v.beats for n in b.notes if n.type==g.NoteType.normal)==sorted((n['k'],n['s'],n['f'],n['l'])for n in events)
meta=dict(tempo=round(tempo,3),origin=origin,step=unit,meter=args.meter,tuning=T,capo=args.capo,notes=len(events),bass=sum(n['l']==2 for n in events),bars=len(check.measures),rejected=len(reject),duration=duration)
print(meta)
(out/'meta.json').write_text(json.dumps(meta,indent=2))
skill=Path(__file__).resolve().parents[1]/'scripts/draft.py'
subprocess.run([sys.executable,str(skill),str(args.input),str(out/'audio'),'--csv',str(out/'performance.csv'),'--meter',args.meter,'--capo',str(args.capo),'--tuning',args.tuning,'--bpm',str(round(tempo)),'--memo','音频反扒初稿，弦品为推断，录音时间与谱面网格分开',*(['--seconds',str(args.seconds)] if args.seconds else [])],check=True)
for name,dest in [('draft.wav','score.wav'),('draft.mid','score.mid'),('review.html','review.html'),('notes.csv','notes.csv'),('left-original-right-draft.wav','compare.wav')]:
 shutil.copyfile(out/'audio'/name,out/dest)

