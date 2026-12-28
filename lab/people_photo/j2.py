import json
S=' Same soft shadowless even light, plain light grey background, natural colour, real photograph, sharp everywhere. No text, no logos.'
P='pics/'
j=[
('full_back','The same man in exactly the same clothes and the same A-pose, photographed from directly behind: back of the tweed cap, short dark hair at the neck, brown scarf inside the turned-down coat collar, back of the navy coat with a centre back seam, a half belt with two buttons and a centre vent, arms held 45 degrees away from the body, legs apart. Whole figure in frame.'+S,[P+'full_front.png'],'2:3'),
('full_side','The same man in exactly the same clothes, photographed in exact profile from his left side, standing straight, arm hanging down straight at his side. Whole figure from cap to boot soles in frame.'+S,[P+'full_front.png'],'2:3'),
('coat_back','The same navy coat, ghost mannequin, photographed from directly behind, same size in the frame, sleeves held out the same way: centre back seam, half belt with two dark horn buttons at the waist, centre vent from the seat to the hem, natural soft folds.'+S,[P+'coat_front.png'],'1:1'),
('coat_front2','Exactly the same navy coat in the same position and size, but worn by an invisible strong man with real body inside: full chest, the sleeves held out sideways 50 degrees with natural folds at the elbow and armpit, soft heavy drape in the skirt with a few long vertical folds, ghost mannequin.'+S,[P+'coat_front.png'],'1:1'),
('trousers2','The same trousers as worn by an invisible strong man standing with legs apart, ghost mannequin, round full legs, loose straight cut, natural folds behind the knee and at the ankle, no pressed crease.'+S,[P+'trousers.png'],'2:3'),
('head_front','Studio photograph, exactly the same man, same face, hair and beard, facing the camera squarely, bare neck and bare shoulders, no clothes visible, neutral face, mouth closed. Head, neck and shoulders fill the frame.'+S,['/tmp/face.jpg'],'1:1'),
('head_side','Studio photograph, exactly the same man, same face, hair and beard, exact profile from his left side, bare neck and shoulders, no clothes visible, neutral face. Head, neck and shoulders fill the frame.'+S,['/tmp/face.jpg',P+'head34.png'],'1:1'),
('head_back','Studio photograph, exactly the same man seen from directly behind, short dark hair cropped at the nape, both ears visible, bare neck and shoulders, no clothes visible.'+S,['/tmp/face.jpg',P+'head34.png'],'1:1'),
('palm','The same right hand and wrist, bare forearm without any sleeve, now seen from the palm side in the same position, natural palm lines and fingerprints creases.'+S,[P+'hand.png'],'1:1'),
('hand2','Exactly the same hand in the same position from the back, but bare forearm without any sleeve or cloth, fingers a little closer and relaxed.'+S,[P+'hand.png'],'1:1'),
]
json.dump([dict(n=a,prompt=b,images=c,ar=d,seed=21) for a,b,c,d in j],open('j2.json','w'))
