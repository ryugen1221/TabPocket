"""Read-only GP5 audit + HandLab fretting. Defaults to strict, no thumb."""
from pathlib import Path
from collections import defaultdict
import argparse,sys,tempfile,json,csv
import guitarpro as gp
from guitarpro import models as M
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'HandLab'))
import hand

def check(ok,*detail):
    if not ok:
        raise ValueError(detail)

def audit(path,thumb=False,solved=False):
    song=gp.parse(str(path))
    check(len(song.tracks)==1,'expected single track')
    tr=song.tracks[0]
    tuning={s.number:s.value for s in tr.strings}
    check(set(tuning)==set(range(1,7)),'expected six strings')
    frames=defaultdict(list)
    content=[(song.tempo,tuple(tuning.items()),tr.offset)]
    fingers={}
    for bar,m in enumerate(tr.measures,1):
        check(len(m.voices)==2,'voice count',bar)
        content.append((bar,m.start,m.header.length))
        for i,v in enumerate(m.voices,1):
            tick=m.start
            for b in v.beats:
                check(b.start==tick,'noncontiguous beat',bar,i,tick)
                tick+=b.duration.time
                content.append((i,b.start,b.duration.time,b.status.value))
                for n in b.notes:
                    s,f=n.string,n.value
                    check(0<=f<=tr.fretCount-tr.offset,'fret out of range',bar,s,f)
                    pitch=tuning[s]+f+tr.offset
                    e=n.effect
                    content.append((s,f,pitch,n.type.value,n.velocity,e.letRing,e.hammer,
                                    tuple(e.slides),str(e.bend),str(e.harmonic),e.rightHandFinger.value))
                    fingers[b.start,s,i]=e.leftHandFinger.value
                    if n.type in (M.NoteType.normal,M.NoteType.tie):
                        frames[b.start].append((s,f,tick,bar,n,i,pitch))
            check(tick==m.start+m.header.length,'voice duration',bar,i,tick-m.start,m.header.length)
    live={}
    rows=[]
    wide=set()
    for t,group in sorted(frames.items()):
        prev=live
        live={s:v for s,v in prev.items() if v[1]>t}
        for s,f,end,bar,n,i,pitch in group:
            check(s not in live,'string collision',bar,t,s)
            d=fingers[t,s,i]
            d=5 if d==0 else 0 if d<0 else d
            if n.type==M.NoteType.tie:
                check(s in prev and prev[s][:2]==(f,t),'broken tie',bar,t,s)
                if solved:check(d==prev[s][2],'changed tied finger',bar,t,s)
            live[s]=(f,end,d)
            if n.type==M.NoteType.normal:
                rows.append((bar,t,i,s,f,pitch,'T' if d==5 else d,'pima'[max(0,4-s)]))
        frets={s:v[0] for s,v in live.items()}
        used=[v for v in frets.values() if v]
        if used and max(used)-min(used)>4:wide.add(bar)
        if solved:
            check(hand.valid(frets,{s:v[2] for s,v in live.items()},thumb),'invalid grip',bar,t,live)
    return content,fingers,rows,dict(bars=len(tr.measures),events=len(rows),frames=len(frames),
        capo=tr.offset,tuning_6_to_1=[tuning[s] for s in range(6,0,-1)],span_over_four_bars=sorted(wide))

def run(src,out,thumb=False):
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    for name in ('fingered.gp5','audit.json','fingers.csv'):
        if (out/name).exists():raise FileExistsError('Use a fresh directory: '+str(out/name))
    log=out/'audit.json'
    try:
        orig,locks,_,stats=audit(src,thumb)
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            hand.solve(str(src),tmp,thumb)
            result=Path(tmp)/'fingers.gp5'
            new,assigned,rows,stats=audit(result,thumb,True)
            check(new==orig,'changed notes, timing, tuning, right hand or effects')
            locked={k:v for k,v in locks.items() if v>=0}
            check(all(assigned[k]==d for k,d in locked.items()),'lost manual finger')
            stats.update(ok=True,locked=len(locked),thumb_enabled=thumb,
                scope='GP5 written durations incl. ties; Let Ring beyond duration is soft. RH suggestions only.')
            with (out/'fingers.csv').open('w',encoding='utf-8-sig',newline='') as fp:
                writer=csv.writer(fp)
                writer.writerow(['bar','tick','voice','string','fret','midi','left','right_suggestion'])
                writer.writerows(rows)
            result.replace(out/'fingered.gp5')
    except Exception as exc:
        log.write_text(json.dumps(dict(ok=False,error=str(exc)),ensure_ascii=False),encoding='utf8')
        raise
    log.write_text(json.dumps(stats,indent=2),encoding='utf8')
    print(stats)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input')
    p.add_argument('out')
    p.add_argument('--thumb',action='store_true')
    args=p.parse_args()
    run(args.input,args.out,args.thumb)
