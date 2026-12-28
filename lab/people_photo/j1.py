import json
S=' Museum costume-collection photograph, very soft shadowless even light, plain light grey background, natural colour, real wool with visible weave and natural creases, sharp everywhere. No text, no logos.'
COAT='a heavy navy blue wool double-breasted overcoat from about 1910, wide notched lapels, two rows of three dark horn buttons, flap pockets, straight cut to the knee, sewn-in sleeves with natural shoulders'
j=[
('full_front','Full-length photograph of exactly the man of the picture, same face, 23 years old, strong build, standing straight facing the camera in an A-pose for a 3D body scan: arms straight and held 45 degrees away from the body, fingers slightly spread, legs apart with a clear gap. He wears '+COAT+' buttoned up, a thin brown knitted scarf folded flat inside the collar, a grey-brown tweed flat cap, dark charcoal wool trousers, worn brown leather boots. Whole figure from cap to boot soles in frame.'+S,['/tmp/face.jpg'],'2:3'),
('coat_front','Ghost mannequin photograph, front view: '+COAT+', buttoned up, worn by an invisible person, nobody visible, the sleeves held out 45 degrees from the body with clear empty background between sleeves and coat, open empty cuffs and empty collar. The whole coat in frame.'+S,[],'1:1'),
('trousers','Ghost mannequin photograph, front view: dark charcoal wool work trousers from about 1910, high waist, straight legs with soft creases, legs clearly apart, nobody visible. Whole trousers in frame.'+S,[],'2:3'),
('boot','One worn brown leather lace-up ankle boot from about 1910, single boot, seen three-quarters from the front and slightly above, empty.'+S,[],'1:1'),
('cap','One grey-brown herringbone tweed flat cap from about 1910, low soft crown, small stitched peak, seen three-quarters from the front, as if worn by an invisible head.'+S,[],'1:1'),
('scarf','A thin brown hand-knitted wool scarf as worn by an invisible person, wrapped once close and flat round the neck, crossing at the throat, two short flat ends lying on the chest, nobody visible, seen from the front.'+S,[],'1:1'),
('hand','The right hand and wrist of a 23-year-old working man, seen from the back of the hand, relaxed, fingers a little apart and very slightly bent, short clean natural nails, visible knuckle creases, veins and fine hairs, cut off at the wrist by the picture edge.'+S,[],'1:1'),
('head34','Studio photograph of exactly the man of the picture, same face, same hair and beard, bare shoulders, head turned 45 degrees to the left of the picture, neutral face.'+S,['/tmp/face.jpg'],'1:1'),
]
json.dump([dict(n=a,prompt=b,images=c,ar=d,seed=11) for a,b,c,d in j],open('j1.json','w'))
