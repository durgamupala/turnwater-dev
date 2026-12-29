# people/woman.py : every number that fits only this one person. For a new person copy this file, give it a new name and set PERSON=that name.
# All places are in metres on the finished head before it is made smaller (x to her left, y up, z ahead); boxes marked "picture" are dots in the 2048 head picture.
HEIGHT=1.70                      # with shoes
HEAD=.073                        # how much smaller the head is made, so that chin to crown is right (22.5 cm here)
HEAD_AT=(1.43,1.53); HEAD_O=(0,1.435,.035)   # over which heights that begins, and the point it shrinks towards
# eyes
IRIS=1.3                         # brightness of the iris; 2.5 was orange, 1.0 grey out of doors
IRIS_RGB=(1.3,1.12,.95)          # blue, green, red
LASH=(128,54)                    # lashes above, below
SHUT=.32; BLINK=1.6              # the lids at rest already this far down; how far a blink goes beyond the plain one
CORNER=30                        # soft steps that even the skin at the outer corner of the eye
LIDS=((640,858,686,824),(1198,1420,654,824)); LIDS_Y=775      # picture: x0, x1, top, bottom of each upper lid
LID_EDGE=(717,687)                # picture: the row where each upper lid carries its lashes, in the middle
GRAIN=(560,700,900,1010)         # picture: x0, x1, top, bottom of plain cheek skin, for its grain
LIDS_FLAT=((640,858,676,824),(1198,1420,644,824)); LIDS_FLAT_Y=765
BROWS=(560,710,580,1480); BROWS_NOT=((660,630,860),(660,1200,1440))   # picture: rows, columns; and the lid places in it
# hair
TIE=(1.547,-.043)                # where the tail is tied: y, z
DARK=62; SCALP=95                # head picture: darker than this is hair, lighter is skin
EAR_X=.062; EAR_TOP=1.612        # beside the head below this is ear, never hair
NAPE=1.535; FACE_Z=.07; FACE_TOP=1.645   # hair ends here at the back; ahead of FACE_Z it begins only above FACE_TOP
BABY=60                         # tufts of short fine hairs along forehead and temples, out of the skin before the hair begins
DOWN=850                         # single short hairs that grow out of the bare skin before the hair begins, fewer and shorter the further out
LOCKS=2100; LOOSE=950            # combed locks, single loose hairs
PARTING=(.0058,1.6785,.1235); PARTING_Y=1.668
CHEEK=(1.585,.035)               # no lock may come below this height ahead of this depth: the face
EAR_CLEAR=((.077,1.530,1.599,-.004,.045),(.058,1.530,1.597,.004,.045),(.046,-9,1.562,-.014,.045))   # no lock here: beyond x, from y, to y, from z, to z
# skin behind the ears: outline in the picture, from (1480,600), mirrored for the other one
EARBACK=[(246,60),(262,20),(286,60),(312,150),(334,250),(346,330),(352,430),(350,520),(338,580),(306,596),(276,572),(256,515),(240,455),(236,380),(240,250),(240,150)]
SKIN_TONE=(1.045,.992,1.0); SKIN_SAT=.80   # blue, green, red
# build of the body: factors on the changes in the body file
SEAT=1.; CAPW=1.; ARM=1.
BODY='sculpt.inc.py'             # the form of this body
OUTFIT='bare.inc.py'             # the clothes, cut for this body
