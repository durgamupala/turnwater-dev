import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS} from '@gltf-transform/extensions';import {dequantize} from '@gltf-transform/functions';import fs from 'fs';
const {MeshoptDecoder}=await import('/home/user/turnwater-dev/game/node_modules/three/examples/jsm/libs/meshopt_decoder.module.js');await MeshoptDecoder.ready;
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder});
for(const n of (process.argv[2]??'soldier_v3,civ_m_heavy_v3,civ_m_young_v3').split(',').flatMap(n=>[n,n+'_lod1'])){const d=await io.read(`/mnt/project-files/turnwater/people/factory/passed/deadstill/${n}.glb`);await d.transform(dequantize());const out={};
for(const node of d.getRoot().listNodes()){const m=node.getMesh();if(!m)continue;const s=node.getSkin(),J=s.listJoints(),ib=s.getInverseBindMatrices();const p=m.listPrimitives()[0],a=k=>Array.from(p.getAttribute(k).getArray());
const jw=J.map(j=>j.getWorldMatrix());
out[node.getName()]={P:a('POSITION'),N:a('NORMAL'),UV:a('TEXCOORD_0'),W:Array.from({length:p.getAttribute('WEIGHTS_0').getCount()},(_,i)=>p.getAttribute('WEIGHTS_0').getElement(i,[])).flat(),J:a('JOINTS_0'),I:Array.from(p.getIndices().getArray()),names:J.map(j=>j.getName()),parent:J.map(j=>j.getParentNode()?.getName?.()),ib:J.map((_,i)=>ib.getElement(i,[])),jw,world:node.getWorldMatrix()};}
d.getRoot().listTextures().forEach((t,i)=>{fs.writeFileSync(`/tmp/sol/${n}_${i}.webp`,t.getImage());console.log(n,t.getName(),t.getSize(),t.getImage().length)});fs.writeFileSync(`/tmp/sol/${n}.json`,JSON.stringify(out));}
