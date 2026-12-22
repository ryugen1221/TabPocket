const el=id=>document.getElementById(id),msg=s=>el('status').textContent=s
let data,historyList=[],sel=[0,0],points=[],video=document.createElement('video'),source,ready=false
const names='C C# D D# E F F# G G# A A# B'.split(' ')
const label=p=>names[p%12]+(Math.floor(p/12)-1)
function params(){
 const bpm=+el('bpm').value,capo=+el('capo').value,meter=el('meter').value
 const tuning=el('tune').value.trim().split(/\s+/).reverse().map(n=>{
 const m=/^([A-G])([#b]?)([1-6])$/.exec(n);return m?(+m[3]+1)*12+names.indexOf(m[1])+(m[2]=='#'?1:m[2]?-1:0):NaN})
 if(tuning.length!==6||tuning.some(isNaN)||!Number.isInteger(capo)||capo<0||capo>12||bpm<35||bpm>240)throw Error('检查速度、变调夹和定弦，如 E2 A2 D3 G3 B3 E4')
 return {bpm,capo,tuning,meter,n:meter=='4/4'?16:12,bars:4,notes:[]}
}
function remember(){if(data){historyList.push(JSON.stringify([data,el('title').value]));if(historyList.length>40)historyList.shift()}}
function undo(){if(historyList.length){let [d,t]=JSON.parse(historyList.pop());data=d;el('title').value=t;draw()}}
function blank(){try{let d=params();remember();data=d;sel=[0,0];draw()}catch(e){msg(e.message)}}
function add(){remember();data.bars++;draw()}
function draw(){
 const {n,bars,tuning,notes,bpm,meter,capo}=data
 el('meta').textContent=meter+'　♩ = '+bpm+'　 /　'+[...tuning].reverse().map(label).join('  ')+'　 /　Capo '+capo+'　 /　'+bars+' 小节 · '+notes.length+' 音'
 const map=new Map()
 for(const a of notes)for(let j=0;j<a.d;j++)map.set(a.s+':'+(a.k+j),[j?'·':a.f,a.v])
 let h=''
 for(let b=0;b<bars;b++){
 h+='<section style="--n:'+n+'"><b>'+String(b+1).padStart(2,'0')+'</b><div><em></em>'
 const beat=meter=='6/8'?2:4
 for(let j=0;j<n;j++)h+='<small>'+(j%beat?'':1+j/beat)+'</small>'
 for(let s=0;s<6;s++){
 h+='<strong>'+label(tuning[s])+'</strong>'
 for(let j=0;j<n;j++){
 const k=b*n+j,[f,v]=map.get(s+':'+k)||['',0]
 h+='<button data-cell="'+s+','+k+'" class="'+(j%beat?'':'beat ')+(v==2?'bass':'')+'"><span>'+f+'</span></button>'
 }}
 h+='</div></section>'
 }
 el('desk').innerHTML=h;choose(...sel,false)
}
function choose(s,k,focus=true){
 document.querySelector('.sel')?.classList.remove('sel')
 sel=[s,k];document.querySelector('[data-cell="'+sel+'"]')?.classList.add('sel')
 const a=data.notes.find(a=>a.s==s&&a.k==k)
 el('pos').textContent=(s+1)+' 弦 · 第 '+(1+Math.floor(k/data.n))+' 小节 · 格 '+(k%data.n+1)
 el('fret').value=a?.f??0
 if(focus){el('fret').focus({preventScroll:true});el('fret').select()}
}
el('desk').onclick=e=>{const a=e.target.closest('button');if(a)choose(...a.dataset.cell.split(',').map(Number))}
el('fret').onkeydown=e=>{if(e.key=='Enter')setNote(+e.target.value)}
function setNote(f){
 if(!Number.isInteger(f)||f>24||f< -1)return
 remember();let [s,k]=sel
 data.notes=data.notes.filter(a=>a.s!=s||a.k!=k)
 if(f>=0){
 let d=Math.min(+el('len').value,data.n*data.bars-k)
 for(let a of data.notes)if(a.s==s){if(a.k<k)a.d=Math.min(a.d,k-a.k);else d=Math.min(d,a.k-k)}
 data.notes.push({s,k,f,d,v:s>=3?2:1})
 }
 draw()
}
function download(text,ext){
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type:'application/octet-stream'}));a.download=el('title').value+ext;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
function save(){download(JSON.stringify({...data,title:el('title').value}),'.json')}
el('project').onchange=async e=>{
 try{
 const d=JSON.parse(await e.target.files[0].text()),int=(x,a,b)=>Number.isInteger(x)&&x>=a&&x<=b
 if(!int(d.bars,1,1000)||!['4/4','3/4','6/8'].includes(d.meter)||d.n!==(d.meter=='4/4'?16:12)||!int(d.capo,0,12)||!Number.isFinite(d.bpm)||d.tuning.length!==6||!d.tuning.every(x=>int(x,20,96))||!d.notes.every(a=>int(a.f,0,24)&&int(a.s,0,5)&&int(a.k,0,d.n*d.bars-1)&&int(a.d,1,d.n*d.bars-a.k)&&int(a.v,1,2)))throw Error()
 remember();data=d;sel=[0,0];el('title').value=d.title;draw();msg('已恢复工程')
 }catch{msg('工程格式错误')}
}
const cv=el('board')
function paint(){
 let g=cv.getContext('2d');g.drawImage(video,0,0,cv.width,cv.height)
 points.forEach(([x,y],i)=>{g.fillStyle='#ffd05a';g.beginPath();g.arc(x*cv.width,y*cv.height,5,0,7);g.fill();g.font='bold 18px sans-serif';g.fillText(i+1,x*cv.width+6,y*cv.height)})
 el('tip').textContent=['点击琴枕处六弦（粗弦）','点击琴枕处一弦（细弦）','点击第十二品丝六弦','点击第十二品丝一弦','标定完成，点击自动扒谱'][points.length]+' · 有变调夹以夹位为零品，第十二品也按相对位置计算'
}
cv.onclick=e=>{if(ready&&points.length<4){points.push([e.offsetX/cv.clientWidth,e.offsetY/cv.clientHeight]);paint()}}
el('audio').onchange=e=>{
 source=e.target.files[0];if(!source)return
 points=[];ready=false;el('cal').hidden=true
 msg(source.name+' · 请核对速度与调弦')
 if(source.type.startsWith('video')||/\.mp4$/i.test(source.name)){
 if(video.src)URL.revokeObjectURL(video.src)
 video.onloadeddata=()=>{cv.width=video.videoWidth;cv.height=video.videoHeight;ready=true;el('cal').hidden=false;paint()}
 video.onerror=()=>msg('无法读取画面，请用 H.264 MP4')
 video.src=URL.createObjectURL(source);video.muted=true;video.load()
 }}
function project([x,y]){
 const [a,b,c,d]=points
 let u=.5,v=.5
 for(let i=0;i<5;i++){
 let [dx,dy]=[0,1].map(j=>(1-v)*(c[j]-a[j])+v*(d[j]-b[j]))
 let [ex,ey]=[0,1].map(j=>(1-u)*(b[j]-a[j])+u*(d[j]-c[j]))
 let X=x-a[0]-v*(b[0]-a[0])-u*dx,Y=y-a[1]-v*(b[1]-a[1])-u*dy,det=dx*ey-dy*ex
 if(Math.abs(det)<1e-7)return [99,99]
 u+=(X*ey-Y*ex)/det;v+=(Y*dx-X*dy)/det
 }
 return [-12*Math.log2(Math.max(.1,1-u/2))+.45,5-5*v]
}
function filterPeaks(raw,samples){
 const level=(p,start)=>{
 const w=2*Math.PI*440*2**((p-69)/12)/22050
 let u=0,v=0,coeff=2*Math.cos(w)
 for(let i=0;i<3000;i++){
 const y=(samples[start+i]||0)*(.5-.5*Math.cos(2*Math.PI*i/3000))+coeff*u-v
 v=u;u=y
 }
 return Math.sqrt(Math.max(0,u*u+v*v-u*v*coeff))
 }
 const last=new Map(),out=[]
 for(const r of raw.sort((a,b)=>a.startTimeSeconds-b.startTimeSeconds)){
 let p=r.pitchMidi,t=r.startTimeSeconds,i=Math.round(t*22050)
 let mag=level(p,i),prev=level(p,i-3200)
 if(mag<prev*1.1&&t-(last.get(p)??-9)<1.9)continue
 if(p>=58&&[12,19,24,28,31,36].some(j=>p-j>=36&&level(p-j,i)>mag*2.4&&raw.some(a=>a.pitchMidi==p-j&&a.startTimeSeconds<t+.08&&a.startTimeSeconds+a.durationSeconds>t-.06)))continue
 out.push(r);last.set(p,t)
 }
 return out
}
function arrange(d,raw,frames){
 const step=15/d.bpm,groups=new Map(),base=d.tuning.map(t=>t+d.capo)
 raw.sort((a,b)=>a.startTimeSeconds-b.startTimeSeconds)
 if(!raw.length)throw Error('未找到稳定音高')
 const origin=raw[0].startTimeSeconds
 for(const r of raw){
 let k=Math.round((r.startTimeSeconds-origin)/step)
 if(!groups.has(k))groups.set(k,[])
 groups.get(k).push(r)
 }
 let last=3,seen=0,rejected=0,idx=0
 for(const [k,rs] of groups){
 const t=rs[0].startTimeSeconds
 while(idx<frames.length&&frames[idx].t<t-.075)idx++
 let tips=[]
 for(let j=idx;j<frames.length&&frames[j].t<t+.08;j++)tips.push(...frames[j].tips.map(project))
 const held=d.notes.filter(a=>a.k+a.d>k)
 let paths=[{a:[],cost:0}]
 for(const r of rs.sort((a,b)=>b.amplitude-a.amplitude).slice(0,8)){
 let next=[]
 for(const path of paths){
 next.push({a:path.a,cost:path.cost+3+6*r.amplitude})
 for(let s=0;s<6;s++){
 let f=r.pitchMidi-base[s]
 if(f<0||f>22||path.a.some(a=>a.s==s||a.pitch==r.pitchMidi))continue
 const active=held.filter(a=>a.s!=s&&!path.a.some(x=>x.s==a.s))
 const frets=[...active,...path.a,{f}].map(a=>a.f).filter(Boolean)
 if(frets.length&&(Math.max(...frets)-Math.min(...frets)>5||new Set(frets).size>4))continue
 let dist=Math.min(3,...tips.map(([u,v])=>Math.hypot(u-f,(v-s)*.52)))
 let cost=(f?.16*Math.abs(f-last)+.09*f+(!tips.length?Math.max(0,f-10)*.62:0):-.38)+(held.some(a=>a.s==s&&a.f!=f)?1.8:0)
 if(tips.length&&f)cost+=1.7*(dist-1.4)
 next.push({cost:path.cost+cost,a:[...path.a,{k,s,f,d:Math.max(1,Math.round(r.durationSeconds/step)),pitch:r.pitchMidi,v:s>=3&&r.pitchMidi<56?2:1,time:r.startTimeSeconds,score:r.amplitude,tipDistance:f&&tips.length?dist:null}]})
 }}
 paths=next.sort((a,b)=>a.cost-b.cost).slice(0,32)
 }
 const a=paths[0].a;rejected+=rs.length-a.length
 for(const x of a){for(const h of held)if(h.s==x.s)h.d=k-h.k
 if(x.tipDistance!=null)seen++;d.notes.push(x)}
 let frets=a.map(x=>x.f).filter(Boolean)
 if(frets.length)last=frets.reduce((x,y)=>x+y)/frets.length
 }
 if(!d.notes.length)throw Error('当前定弦下无可用音，请检查设置')
 d.bars=Math.ceil(Math.max(...d.notes.map(x=>x.k+x.d))/d.n)
 d.audit={frames:frames.length,handFrames:frames.filter(r=>r.tips.length).length,seen,rejected,origin,points}
 return d
}
async function run(){
 el('params').disabled=true
 try{
 let d=params(),isVid=source&&(source.type.startsWith('video')||/\.mp4$/i.test(source.name))
 if(isVid&&(!ready||points.length!==4))throw Error('请先完成画面四点标定')
 const buf=source?await source.arrayBuffer():Uint8Array.from(atob(window.demo),c=>c.charCodeAt(0)).buffer
 msg('读取音轨…')
 const audio=await new OfflineAudioContext(1,1,22050).decodeAudioData(buf.slice(0))
 let samples=audio.getChannelData(0).slice()
 if(audio.numberOfChannels>1){let right=audio.getChannelData(1);for(let i=0;i<samples.length;i++)samples[i]=(samples[i]+right[i])/2}
 const progress=l=>async p=>{msg(l+' '+Math.round(p*100)+'%')}
 msg('分析多音高…');await new Promise(r=>setTimeout(r,50))
 const raw=await predict(samples,progress('分析多音高'))
 const frames=isVid?await track(buf,points,progress('逐帧定位手指')):[]
 const result=arrange(d,filterPeaks(raw,samples),frames)
 remember();data=result;sel=[0,0];el('title').value=source?source.name.replace(/\.[^.]+$/,''):'溪岸';draw()
 msg((isVid?'检测到手 '+d.audit.handFrames+' / '+frames.length+' 帧，'+d.audit.seen+' 音参与视觉比对':'纯音频推断')+' · '+raw.length+' 个音高候选，保留 '+d.notes.length+' 音。请核对弦品、延音与节拍。')
 }catch(e){msg('未完成 · '+e.message+'。视频建议用 Chrome 打开 H.264 + AAC 的 MP4。');console.error(e)}
 finally{el('params').disabled=false}
}
function xml(){
 const {bpm,tuning,capo,n,meter,bars,notes}=data
 const pitch=(p,t='')=>{let v=names[p%12];return '<'+t+'step>'+v[0]+'</'+t+'step>'+(v.length>1?'<'+t+'alter>1</'+t+'alter>':'')+'<'+t+'octave>'+(Math.floor(p/12)-1)+'</'+t+'octave>'}
 let x='<?xml version="1.0" encoding="UTF-8"?><score-partwise version="4.0"><work><work-title>'+el('title').value.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')+'</work-title></work><part-list><score-part id="P1"><part-name>Guitar</part-name></score-part></part-list><part id="P1">'
 for(let b=0;b<bars;b++){
 x+='<measure number="'+(b+1)+'">'
 if(!b)x+='<attributes><divisions>4</divisions><time><beats>'+meter[0]+'</beats><beat-type>'+meter[2]+'</beat-type></time><clef><sign>TAB</sign><line>5</line></clef><staff-details><staff-lines>6</staff-lines>'+[...tuning].reverse().map((p,i)=>'<staff-tuning line="'+(i+1)+'">'+pitch(p,'tuning-')+'</staff-tuning>').join('')+'<capo>'+capo+'</capo></staff-details></attributes><sound tempo="'+bpm+'"/>'
 for(let v=1;v<=2;v++){
 if(v==2)x+='<backup><duration>'+n+'</duration></backup>'
 const list=notes.filter(a=>a.v==v&&a.k<(b+1)*n&&a.k+a.d>b*n)
 for(let k=b*n;k<(b+1)*n;){
 const next=Math.min((b+1)*n,...list.flatMap(a=>[a.k,a.k+a.d]).filter(i=>i>k))
 const d=[16,8,4,2,1].find(i=>i<=next-k&&k%i==0),type=({16:'whole',8:'half',4:'quarter',2:'eighth',1:'16th'})[d]
 const active=list.filter(a=>a.k<=k&&a.k+a.d>k)
 if(!active.length)active.push(null)
 active.forEach((a,i)=>{
 let ties=a?[...(a.k<k?['stop']:[]),...(a.k+a.d>k+d?['start']:[])]:[]
 x+='<note>'+(i?'<chord/>':'')+(a?'<pitch>'+pitch(tuning[a.s]+capo+a.f)+'</pitch>':'<rest/>')+'<duration>'+d+'</duration>'+ties.map(t=>'<tie type="'+t+'"/>').join('')+'<voice>'+v+'</voice><type>'+type+'</type>'
 if(a)x+='<notations>'+ties.map(t=>'<tied type="'+t+'"/>').join('')+'<technical><string>'+(a.s+1)+'</string><fret>'+a.f+'</fret></technical></notations>'
 x+='</note>'
 })
 k+=d
 }}
 x+='</measure>'
 }
 download(x+'</part></score-partwise>','.musicxml')
}
blank()
