import {HandLandmarker} from '@mediapipe/tasks-vision'
import {createFile,DataStream} from 'mp4box'
import task from './hand.task'
import binary from './node_modules/@mediapipe/tasks-vision/wasm/vision_wasm_internal.wasm'
import loader from './loader.txt'
const blob=(x,type)=>URL.createObjectURL(new Blob([x],{type}))
window.track=async(buf,points,progress)=>{
 const model=await HandLandmarker.createFromOptions({wasmLoaderPath:blob(loader,'text/javascript'),wasmBinaryPath:blob(binary,'application/wasm')},{baseOptions:{modelAssetBuffer:task},runningMode:'VIDEO',numHands:1,minHandDetectionConfidence:.28,minHandPresenceConfidence:.3,minTrackingConfidence:.35})
 try{
 const file=createFile(),samples=[]
 let track,err
 file.onError=(...a)=>{err=Error(a.join(' '))}
 file.onReady=info=>{track=info.videoTracks[0];file.setExtractionOptions(track.id,null,{nbSamples:30});file.start()}
 file.onSamples=(id,u,s)=>samples.push(...s)
 buf.fileStart=0;file.appendBuffer(buf);file.flush()
 if(err||!samples.length)throw err||Error('请使用 H.264 MP4')
 const desc=file.getTrackById(track.id).mdia.minf.stbl.stsd.entries[0]
 const ds=new DataStream(undefined,0,false)
 ;(desc.avcC||desc.hvcC).write(ds)
 const c=document.createElement('canvas');c.width=512;c.height=320
 const g=c.getContext('2d'),out=[]
 let x=Math.max(0,Math.min(...points.map(p=>p[0]))-.14),y=Math.max(0,Math.min(...points.map(p=>p[1]))-.23)
 let w=Math.min(1-x,Math.max(...points.map(p=>p[0]))+.14-x),h=Math.min(1-y,Math.max(...points.map(p=>p[1]))+.25-y)
 const decoder=new VideoDecoder({error:e=>err=e,output:f=>{
 try{
 const W=f.displayWidth,H=f.displayHeight
 g.drawImage(f,x*W,y*H,w*W,h*H,0,0,512,320)
 const r=model.detectForVideo(c,Math.round(f.timestamp/1000))
 const hand=r.landmarks[0]
 out.push({t:f.timestamp/1e6,tips:hand?[4,8,12,16,20].map(i=>[x+w*hand[i].x,y+h*hand[i].y]):[]})
 }catch(e){err=e}finally{f.close()}
 }})
 decoder.configure({codec:track.codec,description:new Uint8Array(ds.buffer,8)})
 let offset=Math.min(...samples.slice(0,30).map(s=>s.cts))
 for(let i=0;i<samples.length;i++){
 const s=samples[i]
 if(err)throw err
 decoder.decode(new EncodedVideoChunk({type:s.is_sync?'key':'delta',timestamp:Math.round(1e6*(s.cts-offset)/s.timescale),data:s.data}))
 if(i%10===0){progress(i/samples.length);while(decoder.decodeQueueSize>12&&!err)await new Promise(r=>setTimeout(r,15))}
 }
 await decoder.flush();decoder.close();if(err)throw err
 return out
 }finally{model.close()}
}

