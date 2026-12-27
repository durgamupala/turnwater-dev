import urllib.request,json,base64,io,numpy as np
from PIL import Image
def js(c):
    try: return json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:5250/',data=c.encode()),timeout=280))
    except urllib.error.HTTPError as e: raise SystemExit('PAGE '+e.read().decode()[:1200])
def png(u): return Image.open(io.BytesIO(base64.b64decode(u.split(',')[1]))).convert('RGB')
SETUP='''(async()=>{const F=__foot;const base='/next/home/laid/';const L=await import('/src/next/laid.ts');const C=await import('/src/next/contact.ts');const T=await import(performance.getEntriesByType('resource').map(e=>e.name).find(n=>/deps\\/three\\.js/.test(n)));window.L=L;window.T=T;
if(!window.__laid){const rows=await (await fetch(base+'places.json')).json(),bin=await (await fetch(base+'places.bin')).arrayBuffer();window.__laid=L.layPlaces(F.scene,rows,bin);}
for(const P of [C.FLOORPLAN,C.TABLEPLAN]){P.tex.image.data.fill(255);P.tex.needsUpdate=true}
F.scene.traverse(o=>{if(o.isMesh&&o.geometry.attributes.q&&o.geometry.attributes.k&&o.geometry.attributes.s)o.visible=false});
return __laid})()'''
TEX='''(async()=>{const im=new Image();im.src='/next/home/laid/%s?'+Math.random();await im.decode();const t=new T.Texture(im);t.colorSpace='';t.generateMipmaps=%s;t.minFilter=%s;t.anisotropy=4;t.needsUpdate=true;L.LAID.%s.value=t;%s;return 1})()'''
def light(f,top): js(TEX%(f,'false','T.LinearFilter','tLight',f'L.LAID.uLaidTop.value={top};L.LAID.uLaid.value=1'))
def look(f): js(TEX%(f,'true','T.LinearMipmapLinearFilter','tLook','1'))
CAM='''const c=F.cam;c.position.set(F.HOME.x+%f,F.__fy+%f,F.HOME.z+%f);c.up.set(0,1,0);c.lookAt(F.HOME.x+%f,F.__fy+%f,F.HOME.z+%f);c.fov=%f;c.near=.05;c.updateProjectionMatrix();c.updateMatrixWorld(true);'''
def shot(cam,extra=''): return png(js('(()=>{const F=__foot;F.__fy=F.__fy??F.hero.o.position.y;'+CAM%tuple(cam)+extra+'F.hero.o.visible=false;F.cine.renderer.shadowMap.needsUpdate=true;F.cine.render(F.scene,c);const u=F.cine.renderer.domElement.toDataURL("image/png");return u})()'))
def depth(cam):
    r=js('''(()=>{const F=__foot;'''+CAM%tuple(cam)+'''const r=F.cine.renderer,w=780,h=1440;if(!window.__dm){__dm=new T.ShaderMaterial({side:T.DoubleSide,vertexShader:'varying vec3 w;void main(){vec4 q=vec4(position,1.0);w=(modelMatrix*q).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(w,1.0);}',fragmentShader:'varying vec3 w;void main(){gl_FragColor=vec4(distance(w,cameraPosition),0.0,0.0,1.0);}'});__rt=new T.WebGLRenderTarget(w,h,{type:T.FloatType})}
    const hid=[];F.hero.o.visible=false;F.scene.traverse(o=>{if(!o.isMesh||!o.visible)return;const m=Array.isArray(o.material)?o.material[0]:o.material;if(!o.geometry.attributes.uvL&&(m.transparent||m.alphaTest>0||o.isInstancedMesh||o.isSkinnedMesh)){o.visible=false;hid.push(o)}});const bg=F.scene.background;F.scene.background=null;F.scene.overrideMaterial=__dm;r.setRenderTarget(__rt);r.setClearColor(0,1);r.clear();r.render(F.scene,c);F.scene.overrideMaterial=null;F.scene.background=bg;const a=new Float32Array(w*h*4);r.readRenderTargetPixels(__rt,0,0,w,h,a);r.setRenderTarget(null);hid.forEach(o=>o.visible=true);const d=new Uint16Array(w*h);for(let i=0;i<w*h;i++)d[i]=Math.min(65535,a[i*4]*4000);const u=new Uint8Array(d.buffer);let s='';for(let k=0;k<u.length;k+=32768)s+=String.fromCharCode(...u.subarray(k,k+32768));return {d:btoa(s),pv:c.projectionMatrix.clone().multiply(c.matrixWorldInverse).elements,at:c.position.toArray(),H:[F.HOME.x,F.__fy,F.HOME.z]}})()''')
    return np.frombuffer(base64.b64decode(r['d']),'<u2').reshape(1440,780)[::-1]/4000.,np.array(r['pv']).reshape(4,4).T,np.array(r['at']),np.array(r['H'])
