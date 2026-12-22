// Play a baked take without transplanting the animator's IK rig or reloading
// the model. Use the exported joint and morph names, including punctuation.
import {AnimationClip, VectorKeyframeTrack, QuaternionKeyframeTrack, NumberKeyframeTrack} from 'three';

const key = node => node.userData.name || node.name;
const equal = (a,b) => a.length===b.length && a.every((v,i)=>v===b[i]);
const paths = {
  translation:['position',3,VectorKeyframeTrack],
  rotation:['quaternion',4,QuaternionKeyframeTrack],
  scale:['scale',3,VectorKeyframeTrack],
  weights:['morphTargetInfluences',0,NumberKeyframeTrack]
};

export function takeClip(model,data) {
  const {schema,name,fps,frames,substeps,tracks,parents,targets}=data;
  if(!['afterlight.take/1','afterlight.take/2'].includes(schema) || typeof name!=='string' || !name.length ||
     !Number.isFinite(fps) || fps<=0 || !Number.isSafeInteger(frames) || frames<2 ||
     ![1,2,4,8,16,32,64,128,256].includes(substeps) || !Array.isArray(tracks)){
    throw Error('Expected a motion JSON exported by bake_take.py');
  }
  const nodes=new Map(), expected=new Set();
  const props=['translation','rotation','scale'];
  model.traverse(o=>{
    if(!o.isBone && !o.morphTargetInfluences?.length)return;
    const label=key(o);
    if(nodes.has(label))throw Error('Ambiguous part '+label);
    nodes.set(label,o);
    if(o.isBone){
      const parent=o.parent.isBone?key(o.parent):null;
      if(!Object.hasOwn(parents,label)||parents[label]!==parent)throw Error('Joint mismatch on '+label);
      for(const path of props)expected.add(label+'/'+path);
    }else{
      const order=Object.keys(o.morphTargetDictionary).sort((a,b)=>o.morphTargetDictionary[a]-o.morphTargetDictionary[b]);
      if(!Object.hasOwn(targets,label)||!equal(order,targets[label]))throw Error('Target order differs on '+label);
      expected.add(label+'/weights');
    }
  });
  const samples=(frames-1)*substeps+1;
  if(samples>200000||tracks.length!==expected.size)throw Error('Unexpected take size or incompatible rig');
  const times=Float32Array.from({length:samples},(_,i)=>i/(fps*substeps));
  const result=tracks.map(track=>{
    if(!Array.isArray(track)||!(track.length===3||(schema==='afterlight.take/2'&&track.length===4)))throw Error('Invalid take record');
    const [label,kind,values,ticks]=track;
    const thin=track.length===4;
    if(thin && (!Array.isArray(ticks)||ticks.length<2||ticks.length>samples||ticks[0]!==0||
        ticks.at(-1)!==samples-1||!ticks.every((x,i)=>Number.isSafeInteger(x)&&(i===0||x>ticks[i-1])))){
      throw Error('Invalid key times on '+label);
    }
    const obj=nodes.get(label);
    if(!obj || !Object.hasOwn(paths,kind) || !expected.delete(label+'/'+kind))throw Error('Invalid channel '+label);
    const [property,n,Type]=paths[kind];
    const width=n||targets[label].length;
    if(!Array.isArray(values)||(thin?values.length!==width*ticks.length:![width,width*samples].includes(values.length))||
       !values.every(v=>Number.isFinite(v)&&Math.abs(v)<1e6)){
      throw Error('Invalid samples for '+label);
    }
    const dense=values.length!==width;
    const buffer=Float32Array.from(values);
    if(kind==='rotation')for(let i=0;i<buffer.length;i+=4){
      if(Math.abs(Math.hypot(buffer[i],buffer[i+1],buffer[i+2],buffer[i+3])-1)>.0001)
        throw Error('Invalid orientation for '+label);
    }
    const keys=thin?Float32Array.from(ticks,i=>times[i]):dense?times:[0];
    return new Type(obj.uuid+'.'+property,keys,buffer);
  });
  if(expected.size)throw Error('Incomplete take');
  const clip=new AnimationClip(name,(frames-1)/fps,result);
  clip.userData={fps,frames,substeps};
  return clip;
}
