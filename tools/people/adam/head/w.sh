cd /home/user/face; timeout 110 /tmp/bpyv/bin/python wrapa.py sh.npz sh_lm3.npy wr.npz > /tmp/wrap.log 2>&1; grep -v bone /tmp/wrap.log | tail -6 | cut -c1-300; /tmp/bpyv/bin/python vw.py &
/tmp/bpyv/bin/python - <<'P'
exec(open('/home/user/face/vw.py').read().split("for y in")[0].replace("A=sys.argv","A=['x']"))
im=[shot(V,F,np.full((len(F),3),190.),0,1.545,.15,900,y) for y in(0,35)]; cv2.imwrite('/tmp/vwa/wr2.jpg',np.hstack(im).astype('u1'))
P
wait
