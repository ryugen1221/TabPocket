"""Engrave beat-aligned, two-voice GP5 practice charts with Pillow."""
from pathlib import Path
from functools import lru_cache
import argparse, math
import guitarpro as gp
from PIL import Image, ImageDraw, ImageFont
from guitarpro.models import BeatStatus, NoteType

INK='#172a38'
BASS='#00685e'
GOLD='#a64b24'
FAINT='#d5e3e0'
BG='#fffefa'
@lru_cache(None)
def font(size,bold):
    return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',size)

def pitch(m):
    return 'C C♯ D D♯ E F F♯ G G♯ A A♯ B'.split()[m%12]

def render(path,out,title=None):
    song=gp.parse(str(path))
    track=song.tracks[0]
    if len(track.strings)!=6 or len(song.tracks)!=1:raise ValueError('需要单轨六弦 GP5')
    out=Path(out);out.mkdir(exist_ok=True,parents=True)
    def text(x,y,value,size,color=INK,anchor='mm',bold=False,limit=None):
        value=str(value)
        if limit:
            while len(value)>1 and font(size,bold).getlength(value)>limit:value=value[:-2]+'…'
        d.text((round(x),round(y)),value,font=font(size,bold),anchor=anchor,fill=color)
    def rhythm(items,y,color,sgn):
        prev=None
        for x,b,group in items:
            dur=b.duration
            n=dur.value
            rest=not b.notes
            if rest:
                text(x,y,'休'+str(n)+('·' if dur.isDotted else ''),21,color)
                prev=None
                continue
            else:
                d.ellipse((x-13,y-9,x+13,y+9),outline=color,fill=BG if n<=2 else color,width=4)
            if dur.isDotted:d.ellipse((x+17,y-4,x+24,y+3),fill=color)
            if n>1:
                a=x-11*sgn
                d.line((a,y+sgn*11,a,y+sgn*55),color,4)
            levels=max(0,int(math.log2(n))-2)
            for level in range(levels):
                yy=y+sgn*(55-level*12)
                left=prev and prev[1]==group and prev[2]>level
                if left:d.line((prev[0],yy,a,yy),color,7)
                else:d.line((a,yy,a+17,yy),color,7)
            prev=(x-11*sgn,group,levels)
            if dur.tuplet.enters!=dur.tuplet.times:
                text(x,y+sgn*74,dur.tuplet.enters,19,color)
    # Dense bars get their own system rather than colliding across the barline.
    systems=[]
    for ix,m in enumerate(track.measures,1):
        events=sorted({b.start-m.start for v in m.voices for b in v.beats if b.status!=BeatStatus.empty}|{0,m.header.length})
        narrow=min(b-a for a,b in zip(events,events[1:]))/m.header.length < .057
        if not systems or narrow or len(systems[-1])>=2 or systems[-1][0][2]:systems.append([])
        systems[-1].append((ix,m,narrow))
    count=math.ceil(len(systems)/6)
    files=[]
    for pg in range(count):
        im=Image.new('RGB',(2480,3508),BG);d=ImageDraw.Draw(im)
        text(125,115,title or song.title or Path(path).stem,70,INK,'lm',True,1720)
        text(2350,111,'吉他指弹    /    %02d    —    %02d'%(pg+1,count),34,BASS,'rm',True)
        tuning='  '.join(pitch(s.value) for s in reversed(track.strings))
        text(130,219,f'六弦至一弦    {tuning}      ·      Capo {track.offset}      ·      起始速度 {song.tempo} BPM',36,INK,'lm')
        text(2350,219,'上行节奏为声部 1     /     下行节奏为声部 2',32,BASS,'rm')
        d.line((130,278,2350,278),INK,4)
        for r,row in enumerate(systems[pg*6:pg*6+6]):
            y=447+r*504
            for k,s in enumerate(track.strings):
                text(134,y+48*k,pitch(s.value),28,INK,'mm',True)
                d.line((192,y+48*k,2350,y+48*k),'#74818b',2)
            for c,(idx,m,_) in enumerate(row):
                w=2158/len(row);l=192+w*c
                sig=m.header.timeSignature
                beats=sig.numerator
                d.line((l,y,l,y+240),INK,4)
                d.line((l+w,y,l+w,y+240),INK,4)
                text(l+3,y-126,f'{idx:02d}',29,BASS,'lm',True)
                marker=m.header.marker.title if m.header.marker else ''
                annotation=next((b.text for v in m.voices for b in v.beats if b.text),None)
                label='   ·   '.join(dict.fromkeys(s for s in [marker,annotation] if s))
                text(l+74,y-126,label,30,INK,'lm',True,w-240)
                text(l+w-24,y-126,f'{beats}/{sig.denominator.value}',27,BASS,'rm')
                for j in range(1,beats):
                    px=l+w*j/beats
                    for yy in range(y+5,y+240,12):d.line((px,yy,px,yy+6),'#acc1bd',3)
                for vi,v in enumerate(m.voices):
                    color=[INK,BASS][vi];items=[]
                    for b in v.beats:
                        if b.status==BeatStatus.empty:continue
                        frac=(b.start-m.start)/m.header.length
                        x=l+min(35,w/(beats*8))+w*frac
                        group=int(frac*beats+1e-6)
                        if beats in (6,9,12) and sig.denominator.value==8:group//=3
                        items.append((x,b,group))
                        for n in b.notes:
                            ny=y+48*(n.string-1)
                            tie=n.type==NoteType.tie
                            z='×' if n.type==NoteType.dead else f'({n.value})' if tie else str(n.value)
                            size=24 if tie else 34
                            half=font(size,True).getlength(z)/2+4
                            d.rectangle((x-half,ny-18,x+half,ny+18),fill=BG)
                            text(x,ny,z,size,color,'mm',True)
                            fx=n.effect
                            finger=fx.leftHandFinger.value
                            if n.value and finger>=0 and not tie:text(x+half+2,ny-15,str(finger) if finger else 'T',18,GOLD,'mm',True)
                            sign='H/P' if fx.hammer else 'S' if fx.slides else 'B' if fx.bend else '◇' if fx.harmonic else ''
                            if sign:text(x,ny+22,sign,15,GOLD,'mm',True)
                    rhythm(items,y-39 if not vi else y+280,color,-1 if not vi else 1)
        d.line((130,3334,2350,3334),INK,3)
        text(130,3396,'休后数字为时值分母    ·    橙色小字为左手指号或技巧    ·    H/P 击勾弦    S 滑音    B 推弦    ◇ 泛音    ( ) 延音    × 闷音',31,INK,'lm')
        text(2350,3396,'指法与时值练习谱',30,BASS,'rm',True)
        p=out/f'tab-{pg+1:02}.png';im.save(p,dpi=(300,300));files.append(p)
        if not pg:im.crop((0,0,2480,1300)).resize((1240,650),Image.Resampling.LANCZOS).save(out/'preview.png')
    pages=[Image.open(f) for f in files]
    pages[0].save(out/'tab.pdf',resolution=300,quality=96,save_all=True,append_images=pages[1:])
    for p in pages:p.close()
    print(out/'tab.pdf',len(files),'pages')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('gp5');parser.add_argument('output');parser.add_argument('--title')
    args=parser.parse_args()
    render(args.gp5,args.output,args.title)

