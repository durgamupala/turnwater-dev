# beside.sh : her photographs and the figure side by side, same size, angle and light -> /tmp/s1.jpg (heads) /tmp/s2.jpg (whole)
cd /home/user/maia; export SS=${SS:-1}; (WHO=3 bash look.sh a 1000 1000 look:.4:0:.72:1.24 >/dev/null)& (WHO=3 FEEL=joy bash look.sh b 1000 1000 look:.9:0:.95:1.15 >/dev/null)& (WHO=3 bash look.sh c 832 1248 look:.4:0:3.9:.66 look:.4:-90:3.9:.66 >/dev/null) & (WHO=3 bash look.sh d 1000 1000 look:.4:180:1.1:1.14 look:.4:90:.75:1.23 >/dev/null)& wait
/tmp/bpyv/bin/python - <<'P'
import cv2
P='/home/user/maia/ph/pics/'; R=lambda n:cv2.imread(f'/tmp/L_{n}.jpg'); q=lambda i,h=1000:cv2.resize(i,(int(i.shape[1]*h/i.shape[0]),h),interpolation=cv2.INTER_AREA)
c=R('c'); w=c.shape[1]//2; d=R('d'); v=d.shape[1]//2; ph=lambda n:cv2.imread(P+n+'.png')
cv2.imwrite('/tmp/s1.jpg',cv2.vconcat([cv2.hconcat([q(ph('close_2')),R('a'),q(ph('close_smile')),R('b')]),cv2.hconcat([q(ph('close_side')),d[:,v:],q(ph('head_back')),d[:,:v]])]))
cv2.imwrite('/tmp/s2.jpg',cv2.hconcat([q(ph('full_front'),1248),c[:,:w],q(ph('full_side'),1248),c[:,w:]]))
P
