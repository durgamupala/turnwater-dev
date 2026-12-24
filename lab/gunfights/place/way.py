# the two runs up the first street, picture by picture: run by st.py with way=<way.json> run=<1 or 2 or 1,2> (every=<n>: only each n-th picture; w=1: the wide look)
r.use_persistent_data=True;c.max_bounces=6;c.diffuse_bounces=4;cd.clip_start=.05;wd='wide' if 'w' in A else 'tall'
for q in A['run'].split(','):
    F=WAY['runs'][int(q)-1][wd];d=B+f"way_{A['o']}{q}";os.makedirs(d,exist_ok=True);json.dump(F,open(d+'/path.json','w'))
    for f in range(0,len(F),int(A.get('every',1))):
        fn=f'{d}/{f:03d}.exr'
        if os.path.exists(fn) and 'again' not in A: continue
        e,l=F[f]['e'],F[f]['l'];cam.location=W(*e);cam.rotation_euler=(W(*l)-W(*e)).to_track_quat('-Z','Y').to_euler();r.filepath=fn;bpy.ops.render.render(write_still=True)
