// meshopt simplify only nodes whose name matches SEL (default ^ama_); garments are thinned by thin_rest.py instead,
// because a global simplify at LOD1 ratios deleted the thin skirt tube outright.
//   NODE_PATH=<gltf-transform node_modules> node simplify_sel.cjs IN OUT RATIO ERROR
const {NodeIO}=require('@gltf-transform/core');const {ALL_EXTENSIONS}=require('@gltf-transform/extensions');
const {simplifyPrimitive,weld}=require('@gltf-transform/functions');const {MeshoptSimplifier}=require('meshoptimizer');
(async()=>{const [IN,OUT,R,ER]=process.argv.slice(2);await MeshoptSimplifier.ready;
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS);const d=await io.read(IN);const sel=new RegExp(process.env.SEL||'^ama_');const rep={};
for(const n of d.getRoot().listNodes()){const m=n.getMesh();if(!m||!sel.test(n.getName()))continue;
 for(const p of m.listPrimitives()){const a=p.getIndices().getCount()/3;simplifyPrimitive(p,{simplifier:MeshoptSimplifier,ratio:+R,error:+ER,lockBorder:false});rep[n.getName()]=[a,p.getIndices().getCount()/3]}}
await io.write(OUT,d);console.log('SIMPLIFY_SEL',JSON.stringify(rep))})();
