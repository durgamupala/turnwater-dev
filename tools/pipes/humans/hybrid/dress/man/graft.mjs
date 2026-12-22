// node graft.mjs RIG CLIPS OUT : copy clip animations onto the rig by node name (rotation only)
import {NodeIO} from '/tmp/gtc/node_modules/@gltf-transform/core/dist/index.js';
import {ALL_EXTENSIONS} from '/tmp/gtc/node_modules/@gltf-transform/extensions/dist/index.js';
const [,,R,C,O]=process.argv; const io=new NodeIO().registerExtensions(ALL_EXTENSIONS);
const rig=await io.read(R), cl=await io.read(C); const root=rig.getRoot(); const buf=root.listBuffers()[0];
const byName={}; for(const n of root.listNodes()) byName[n.getName()]=n;
for(const a of cl.getRoot().listAnimations()){ const na=rig.createAnimation(a.getName()); let k=0;
 for(const ch of a.listChannels()){ if(ch.getTargetPath()!=='rotation') continue; const t=byName[ch.getTargetNode().getName()]; if(!t) continue;
  const s=ch.getSampler(); const inp=rig.createAccessor().setArray(s.getInput().getArray().slice()).setType('SCALAR').setBuffer(buf);
  const out=rig.createAccessor().setArray(s.getOutput().getArray().slice()).setType('VEC4').setBuffer(buf);
  const ns=rig.createAnimationSampler().setInput(inp).setOutput(out).setInterpolation(s.getInterpolation());
  na.addSampler(ns).addChannel(rig.createAnimationChannel().setTargetNode(t).setTargetPath('rotation').setSampler(ns)); k++; }
 console.log('GRAFT',a.getName(),k); }
await io.write(O,rig);
