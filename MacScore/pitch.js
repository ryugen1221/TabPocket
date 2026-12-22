import * as tf from '@tensorflow/tfjs'
import {BasicPitch,outputToNotesPoly,noteFramesToTime} from '@spotify/basic-pitch'
import spec from '@spotify/basic-pitch/model/model.json'
import bytes from '@spotify/basic-pitch/model/group1-shard1of1.bin'
let model
window.predict=async(audio,cb)=>{
 if(!model){
 await tf.setBackend('cpu')
 model=new BasicPitch(tf.loadGraphModel(tf.io.fromMemory({modelTopology:spec.modelTopology,weightSpecs:spec.weightsManifest[0].weights,weightData:bytes.buffer})))
 const frame=model.evaluateSingleFrame.bind(model);model.evaluateSingleFrame=async(...args)=>{await new Promise(r=>setTimeout(r,8));return frame(...args)}
 }
 let f=[],o=[]
 await model.evaluateModel(audio,(x,y)=>{f.push(...x);o.push(...y)},cb)
 return noteFramesToTime(outputToNotesPoly(f,o,.41,.29,6))
}
