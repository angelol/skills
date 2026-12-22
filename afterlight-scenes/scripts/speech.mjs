// Use seconds on the mix clock. Call after the body mixer, also on seek and replay.
export function bindSpeech(root, document, actor) {
  if (document.format !== "afterlight.mouth/1") throw Error("Expected a mouth.json track");
  const track = document.actors[actor];
  if (!track || !track.keys?.length) throw Error("No speech for " + actor);
  const { channels, keys, mask_on_seal:guard=[], seal=[] } = track;
  const controls=[...channels,...guard];
  const targets = controls.map(() => []);
  if (guard.length && (seal.length!==keys.length || !seal.every(n=>n>=0&&n<=1))) {
    throw Error("Invalid seal mask for " + actor);
  }
  root.traverse(node => {
    const names = node.morphTargetDictionary, weights = node.morphTargetInfluences;
    if (!names || !weights) return;
    controls.forEach((name, i) => {
      if (Object.hasOwn(names, name) && Number.isInteger(names[name]) &&
          names[name] >= 0 && names[name] < weights.length) targets[i].push([weights,names[name]]);
    });
  });
  const missing = controls.filter((_,i) => !targets[i].length);
  if (missing.length) throw Error("Missing " + actor + " speech targets: " + missing.join(", "));
  if (!keys.every((row,i) => row.length === channels.length+1 && row.every(Number.isFinite) &&
      (!i || row[0]>keys[i-1][0]) && row.slice(1).every(v => v>=0 && v<=1))) {
    throw Error("Invalid or unordered mouth keys for " + actor);
  }
  const masked=targets.slice(channels.length).flat().map(([weights,index])=>
    ({weights,index,base:weights[index],applied:null}));
  function restore(){
    for (const target of masked) {
      if (target.applied===target.weights[target.index]) target.weights[target.index]=target.base;
      target.applied=null;
    }
  }
  function sample(seconds, updateBody) {
    if (!Number.isFinite(seconds)) throw Error("Use finite seconds for mouth sampling");
    restore();
    if (updateBody) updateBody(seconds);
    let low=0, high=keys.length-1;
    while (high-low>1) {
      const mid=(low+high)>>1;
      if (keys[mid][0]<=seconds) low=mid; else high=mid;
    }
    const a=keys[low], b=keys[high];
    const u=a===b ? 0 : Math.max(0,Math.min(1,(seconds-a[0])/(b[0]-a[0])));
    const active=seconds>=0 && seconds<document.samples/document.rate;
    for (let i=0;i<channels.length;i++) {
      const w=active ? a[i+1]+u*(b[i+1]-a[i+1]) : 0;
      for (const [weights,index] of targets[i]) weights[index]=w;
    }
    if (active && masked.length) {
      const factor=1-(seal[low]+u*(seal[high]-seal[low]));
      for (const target of masked) {
        target.base=target.weights[target.index];
        target.applied=target.base*factor;
        target.weights[target.index]=target.applied;
      }
    }
  }
  sample.restore=restore;
  return sample;
}
