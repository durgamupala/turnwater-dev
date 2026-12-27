V={'v1':(-1.2,1.6,-1.5,-3.6,.9,4,60),'v2':(-4.6,1.6,3.0,.2,.8,-2.5,62),'v3':(-1.0,1.6,3.3,-5,.8,-2.5,62),'v4':(-4.6,1.6,-2.0,-.4,.8,3.6,62),
'v5':(-2.9,1.6,-.6,-2.9,.9,4,62),'v6':(-2.8,1.65,2.6,-2.7,.7,-1.5,62),'v7':(-1.0,1.6,2.2,-1.6,1.0,-3.8,62),'v8':(-3.2,1.6,-1.6,-5.6,1.0,2.6,62),'v9':(-3.0,1.7,2.2,-.2,.9,3.4,62)}
C="the blue check of the tablecloth, the small sprigs on the wallpaper, the white window frames and the white plates"
W="the small sprigs on the wallpaper, the white window frames and the painted boards"
c="creased linen, worn old wood with scratches and rubbed edges, glazed crockery, crusty bread, aged plaster, scuffed paint, old floorboards"
w="aged plaster, faded wallpaper, scuffed paint, worn old wood, old floorboards with dust in the joints"
K={'v7':(W,w),'v8':("the small sprigs on the wallpaper, the closed linen blind that covers the whole window and the painted boards",w+", thick linen"),'v9':("the small sprigs on the wallpaper, the plain wall and the painted boards",w+", glazed crockery")}
P={k:f"Turn this computer picture into an unretouched photograph of a real, lived-in farmhouse kitchen of 1905. Keep the camera, the light and the place, size, colour and outline of every object exactly the same, also {K.get(k,(C,c))[0]}. Make every surface real: {K.get(k,(C,c))[1]}, true contact shadows. Add no object, no person, no text." for k in V}
MASK={'v2':[(448,1095,492,1215)],'v8':[(425,200,780,840)],'v6':[(312,625,458,708)],'v5':[(645,470,780,545),(368,665,482,742),(570,672,642,742)],'v4':[(30,405,260,665),(205,405,530,530)]}
