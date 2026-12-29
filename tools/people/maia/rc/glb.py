# small glb reader / skinned glb writer (points, normals, uv, bones, pictures)
import json,struct,io,numpy as np
from skel import load,acc,mat
def read(p):
    """first mesh of a static glb in world metres: V N UV F and its pictures (bytes)"""
    j,B=load(p); N=j['nodes']; out=None
    def walk(i,M):
        nonlocal out
        n=N[i]; M=M@mat(n)
        if 'mesh' in n and out is None:
            q=j['meshes'][n['mesh']]['primitives'][0]; A=q['attributes']; V=acc(j,B,A['POSITION']).astype(float)@M[:3,:3].T+M[:3,3]
            R=M[:3,:3]/np.cbrt(np.linalg.det(M[:3,:3])); Nn=acc(j,B,A['NORMAL']).astype(float)@R.T; uv=acc(j,B,A['TEXCOORD_0']).astype(float); F=acc(j,B,q['indices']).reshape(-1,3).astype(int)
            m=j['materials'][q['material']]; pb=m.get('pbrMetallicRoughness',{}); g={}
            def im(t): v=j['bufferViews'][j['images'][j['textures'][t['index']]['source']]['bufferView']]; o=v.get('byteOffset',0); return B[o:o+v['byteLength']]
            if 'baseColorTexture' in pb: g['col']=im(pb['baseColorTexture'])
            if 'metallicRoughnessTexture' in pb: g['mr']=im(pb['metallicRoughnessTexture'])
            if 'normalTexture' in m: g['nrm']=im(m['normalTexture'])
            if 'occlusionTexture' in m: g['ao']=im(m['occlusionTexture'])
            out=(V,Nn,uv,F,g)
        for c in n.get('children',[]): walk(c,M)
    for r in j['scenes'][j.get('scene',0)]['nodes']: walk(r,np.eye(4))
    return out
def write(path,parts,names,Bind,parent):
    """parts: dicts name,V,N,uv,F,J,W,col(jpg bytes),nrm(jpg bytes),rough ; Bind: world matrix of each bone in the pose the points stand in"""
    b=bytearray(); bv=[]; ac=[]; img=[]; tex=[]; mats=[]; meshes=[]; nodes=[]
    def buf(x,t=None):
        while len(b)%4: b.append(0)
        o=len(b); b.extend(x); v={'buffer':0,'byteOffset':o,'byteLength':len(x)}
        if t: v['target']=t
        bv.append(v); return len(bv)-1
    def add(a,ty,ct,t=None,mm=False,norm=False):
        d={'bufferView':buf(a.tobytes(),t),'componentType':ct,'count':len(a),'type':ty}
        if mm: d['min']=a.min(0).tolist(); d['max']=a.max(0).tolist()
        if norm: d['normalized']=True
        ac.append(d); return len(ac)-1
    def pic(x):
        img.append({'bufferView':buf(x),'mimeType':'image/png' if x[:4]==b'\x89PNG' else 'image/jpeg'}); tex.append({'source':len(img)-1,'sampler':0}); return len(tex)-1
    n=len(names); L=[np.linalg.inv(Bind[parent[i]])@Bind[i] if parent[i]>=0 else Bind[i] for i in range(n)]
    for i in range(n): nodes.append({'name':str(names[i]),'matrix':L[i].T.ravel().tolist(),'children':[k for k in range(n) if parent[k]==i]})
    for d in nodes:
        if not d['children']: del d['children']
    ibm=add(np.stack([np.linalg.inv(m).T for m in Bind]).astype('<f4').reshape(n,16),'MAT4',5126)
    top=[i for i in range(n) if parent[i]<0]
    for p in parts:
        m={'name':p['name'],'pbrMetallicRoughness':{'metallicFactor':0,'roughnessFactor':p.get('rough',.9)},'doubleSided':p.get('two',False)}
        if p.get('col'): m['pbrMetallicRoughness']['baseColorTexture']={'index':pic(p['col'])}
        if p.get('mr'): m['pbrMetallicRoughness']['metallicRoughnessTexture']={'index':pic(p['mr'])}
        if p.get('nrm'): m['normalTexture']={'index':pic(p['nrm'])}
        if p.get('alpha'): m['alphaMode']='MASK'; m['alphaCutoff']=p['alpha']
        mats.append(m)
        A={'POSITION':add(p['V'].astype('<f4'),'VEC3',5126,34962,True),'NORMAL':add(p['N'].astype('<f4'),'VEC3',5126,34962),'TEXCOORD_0':add(p['uv'].astype('<f4'),'VEC2',5126,34962),
           'JOINTS_0':add(p['J'].astype('u1'),'VEC4',5121,34962),'WEIGHTS_0':add(p['W'].astype('<f4'),'VEC4',5126,34962)}
        if 'ao' in p: A['COLOR_0']=add(np.repeat(p['ao'][:,None],3,1).astype('<f4'),'VEC3',5126,34962)   # how much of the sky each point sees
        if 'skirt' in p: A['_LINEN']=add(p['skirt'].astype('<f4'),'VEC4',5126,34962); A['_LINENN']=add(p['skirtn'].astype('<f4'),'VEC3',5126,34962)   # hem.ts
        meshes.append({'name':p['name'],'primitives':[{'attributes':A,'indices':add(p['F'].astype('<u4').ravel(),'SCALAR',5125,34963),'material':len(mats)-1}]})
        if p.get('morph') is not None:   # face shapes: moves added to the points
            meshes[-1]['primitives'][0]['targets']=[dict({'POSITION':add(m_.astype('<f4'),'VEC3',5126,34962,True)},**({'NORMAL':add(p['mnorm'][q_].astype('<f4'),'VEC3',5126,34962)} if 'mnorm' in p else {})) for q_,m_ in enumerate(p['morph'])]; meshes[-1]['weights']=[0]*len(p['morph']); meshes[-1]['extras']={'targetNames':[str(x) for x in p['mnames']]}
        nodes.append({'name':p['name'],'mesh':len(meshes)-1,'skin':0}); top.append(len(nodes)-1)
    J={'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':top}],'nodes':nodes,'meshes':meshes,'materials':mats,'textures':tex,'images':img,'samplers':[{'magFilter':9729,'minFilter':9987}],'skins':[{'joints':list(range(n)),'inverseBindMatrices':ibm}],'accessors':ac,'bufferViews':bv,'buffers':[{'byteLength':len(b)}]}
    js=json.dumps(J).encode(); js+=b' '*(-len(js)%4); b+=b'\0'*(-len(b)%4)
    open(path,'wb').write(struct.pack('<III',0x46546C67,2,28+len(js)+len(b))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(b),0x4E4942)+b)
