# people/maia.py : Maia, ten years old. Everything that fits only her
HEIGHT=1.345                     # with boots; 1.32 without
MAC=dict(age=.17,weight=.32,muscle=.44)       # MakeHuman's own child form, not an adult made smaller
TX={"arms/measure-upperarm-length-incr":.47,"hands/measure-wrist-circ-incr":.38,"feet/measure-ankle-circ-incr":.12,"legs/measure-knee-circ-incr":.24,"feet/*-foot-scale-incr":.27,"head/head-scale-vert-incr":.18,"head/head-scale-horiz-incr":.15,"torso/measure-hips-circ-decr":.3,"torso/measure-bust-circ-decr":.2,"torso/measure-shoulder-dist-decr":.3,"legs/measure-calf-circ-decr":.3,"hands/*-hand-scale-incr":.1,"cheek/*-cheek-volume-incr":.3,"head/head-round":.3}
ADULT=1.70                       # the bend shapes are made at this size (their numbers are in metres of a grown body) and brought back afterwards
# eyes
IRISK=1.07; WET=.10; CORNEA=1.0; SCLERA=[192,198,206.]; IRIS=1.0; IRIS_RGB=(.62,.60,.60)
LASH=(110,46); SHUT=.20; BLINK=1.25
# hair: combed from a parting that is not quite straight to two plaits behind the ears; the left one is thicker and tied lower
PAINTED=True                     # her combed hair is the photographs on her skull, no net over it: a net looked like a helmet
HAIR=(24,20,19)                  # blue, green, red
HAIRLINE=.300                    # the front hairline: height above the eyes as a share of eye to crown ... see hair.py
PLAITS=dict(l=dict(long=.215,wide=.0106),r=dict(long=.190,wide=.0095))
SKIN=(.50,.50)                   # stand-in skin until the photographs come: shares of the dark and the light MakeHuman picture
# what the kit's scripts ask for and a grown woman's numbers do not fit: to be set when the sculpted head is there
HEAD=0.; TIE=(0,0); LOCKS=0; LOOSE=0
# places read off the profile photograph (close_side), dots
SIDEPX={'4':(226,508),'2':(258,548),'0':(252,592),'17':(268,650),'152':(318,741),'168':(268,385),'263':(363,413),'291':(316,622),'386':(337,398),'eartop':(640,368),'earlow':(598,550),'earback':(697,425)}
LINEUP=.022   # the net of hair begins this much above the line in the photograph, m
BOOT=1.04; BOOTW=1.0; LEATHER=1.45   # boots against MakeHuman's laced shoe; the sculptor's leather came out too dark
BITE=-.0004   # the row of teeth lies this much lower than MakeHuman's: with her lips just apart 2 to 3 mm of the front ones show
LIDSHADE=.62   # share of the light the upper lid takes from the ball under it

TFWD=(.0074,.0080)   # the rows stand this far before MakeHuman's place: 2 mm behind the lips, as in anybody. A centimetre back they floated in a hole
JAWW=.030   # lower face wider
CHEEK=(.0042,.040)   # how far the cheeks go out in a laugh, and where (m from the middle)
LAUGHJAW=.62   # the lower teeth stand as near below the upper ones as in the photograph
