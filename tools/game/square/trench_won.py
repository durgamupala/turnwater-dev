# the same trench in other hands: won=1 their trench (boards, dark bags, their flag trodden into the mud), won=2 the heap of stones under their gate. Run by trench4.py mode=won won=<1|2>: the men, the gun and the edge they lean on stay where they are, so the films of our men fit
won=A.get('won','1')
for c in MC.values(): c.hide_render=True
for g_ in (fg,mg): g_.visible_camera=False
bpy.data.objects[o.name] if False else None
def mat(name,col,rough=.85,tex=None,sc_=.5,**k):
    m_=N(name);b_=m_.mix(1,m_.tex(tex,m_.coord(sc_)),(*col,1)[:3],'MULTIPLY') if tex else col;m_.set(Base_Color=b_,Roughness=rough,**k);return m_
Z=lambda x,y:hf(x,y)
if won=='1':
    dk=mat('dbag',(.50,.30,.22),.95,'rough_linen/diff.jpg',1.6);bags.data.materials.clear();bags.data.materials.append(dk.m)
    P1=mat('tar',(.34,.26,.20),.75,'brown_planks_09/diff.jpg',.7);P2=mat('redp',(.52,.09,.06),.6,'brown_planks_09/diff.jpg',.9);a_,b_=MB(),MB();x=-16.
    while x<.4: # upright boards hold the wall, some still in their red paint
        wd=.17+R()*.09;y=WY(x)-.33;h=.86+R()*.2;(b_ if int((x+20)/1.9)%2 and R()<.8 else a_).box((x,y,Z(x,y)+h/2),(wd-.012,.035,h),0,Euler(((R()-.5)*.05,(R()-.5)*.04,(R()-.5)*.06)).to_matrix());x+=wd
    for zz in(.28,.74):
        for i in range(8): u=-16+i*2.1;a_.beam((u,WY(u)-.38,Z(u,WY(u))+zz),(u+2.1,WY(u+2.1)-.38,Z(u+2.1,WY(u+2.1))+zz),.055)
    a_.mesh('boards',[P1.m],W,.006);b_.mesh('boardsr',[P2.m],W,.006)
    # their flag, trodden into the duckboards
    F=mat('flag',(.42,.018,.014),.9,'rough_linen/diff.jpg',3.);nx,ny=46,30;V=[];from_=mathutils=None
    from mathutils import noise as NZ
    cx,cy,ca,sa=-8.0,9.75,math.cos(.35),math.sin(.35)
    for j in range(ny):
        for i in range(nx):
            u,v=(i/(nx-1)-.5)*2.5,(j/(ny-1)-.5)*1.5;x,y=cx+u*ca-v*sa,cy+u*sa+v*ca;V.append((x,y,Z(x,y)+.105+.13*abs(NZ.noise(Vector((x*1.7,y*2.6,4))))+.05*abs(NZ.noise(Vector((x*5,y*4,9))))))
    fc=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1) if not(i>nx-9 and NZ.noise(Vector((j*.35,i*.2,2)))>(nx-i)*.05-.12)]
    me=bpy.data.meshes.new('fl');me.from_pydata(V,[],fc);me.materials.append(F.m);[setattr(p,'use_smooth',True) for p in me.polygons];fo=bpy.data.objects.new('fl',me);W.objects.link(fo);s_=fo.modifiers.new('t','SOLIDIFY');s_.thickness=.012;s_=fo.modifiers.new('s','SUBSURF');s_.render_levels=1
    pole=MB();pole.cyl((-9.5,9.0,Z(-9.5,9.)+.16),(-6.6,10.55,Z(-6.6,10.5)+.17),.022,.018,10);pole.mesh('pole',[P1.m],W)
    BZ=(-5.25,9.55)
else:
    ST=mat('stone',(.62,.56,.50),.9,'medieval_blocks_02/diff.jpg' if os.path.exists(B+'tx/medieval_blocks_02') else None,.5);s_=MB();dk=mat('dbag',(.55,.48,.42),.95,'rough_linen/diff.jpg',1.6);bags.data.materials.clear();bags.data.materials.append(dk.m)
    for r_ in range(4): # blocks fallen from the gate, piled into a wall
        x=-16+R()*.3
        while x<.4:
            l=.35+R()*.5;h=.24+R()*.1;y=WY(x)-.36+(R()-.5)*.12-(.10*(3-r_)/3);s_.box((x+l/2,y,Z(x,y)+.12+r_*.245),(l-.03,.34+R()*.1,h),0,Euler(((R()-.5)*.14,(R()-.5)*.12,(R()-.5)*.24)).to_matrix());x+=l
    for i in range(170):
        x=-13+R()*10;y=8.6+R()*4.3;q_=.05+R()**4*.34;s_.box((x,y,Z(x,y)+q_*.3+.04),(q_*1.4,q_,q_*.8),0,Euler((R()*3,R()*3,R()*3)).to_matrix())
    o_=s_.mesh('stones',[ST.m],W,.02);d_=o_.modifiers.new('sb','SUBSURF');d_.subdivision_type='SIMPLE';d_.render_levels=2;d_=o_.modifiers.new('di','DISPLACE');d_.texture=bpy.data.textures['b'];d_.strength=.06
    BM=mat('beam',(.10,.075,.06),.9,'brown_planks_09/diff.jpg',.7);b_=MB();b_.beam((-9.6,8.9,Z(-9.6,8.9)+.12),(-6.3,10.9,Z(-6.3,10.9)+.30),.20);b_.beam((-5.6,8.8,Z(-5.6,8.8)+.1),(-4.6,11.8,Z(-4.6,11.8)+.7),.18);b_.mesh('beams',[BM.m],W,.012);BZ=(-6.9,9.3)
# a basket of embers
EB=N('coal');EB.set(Base_Color=(.03,.012,.008),Emission_Color=(1,.26,.04),Emission_Strength=11.);IQ=mat('iron',(.05,.045,.04),.6,None,1,Metallic=.6);e_,k_=MB(),MB();bz=Z(*BZ)
for i in range(60): a=R()*6.28;t_=R()**.5*.2;e_.box((BZ[0]+t_*math.cos(a),BZ[1]+t_*math.sin(a),bz+.40+R()*.1),(.05,.045,.04),0,Euler((R()*3,R()*3,R()*3)).to_matrix())
for i in range(12): a=i*math.pi/6;k_.beam((BZ[0]+.19*math.cos(a),BZ[1]+.19*math.sin(a),bz+.1),(BZ[0]+.25*math.cos(a),BZ[1]+.25*math.sin(a),bz+.55),.016)
e_.mesh('emb',[EB.m],W);k_.mesh('bask',[IQ.m],W);d=bpy.data.lights.new('bz','POINT');d.color=(1,.36,.09);d.energy=95;d.shadow_soft_size=.18;q_=bpy.data.objects.new('bz',d);q_.location=(BZ[0],BZ[1],bz+.75);sc.collection.objects.link(q_)
sc.render.image_settings.media_type='MULTI_LAYER_IMAGE';r.image_settings.file_format='OPEN_EXR_MULTILAYER';r.image_settings.color_depth='32';sc.view_settings.view_transform='Raw';r.filepath='/tmp/lab/out/men/f/won%s%s.exr'%(won,A.get('o',''));bpy.ops.render.render(write_still=True);print('WON done')
