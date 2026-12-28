# How to make any person bend like a real body

Order: suit.py, shoe.py, xf.py, shapes.py, sport.sh (go.sh runs them, about 40 seconds). Film: film.cjs. Look: lab/woman/bends.cjs in turnwater-dev.

1. fit.py fits Meta's MHR body model (Apache 2.0, name it in the credits) to the person. It has learned from scans how flesh moves at each bend.
2. xf.py puts the helper bones in (halfway knee, elbow, hip, shoulder, wrist, ankle, and armroll, armmid, thighroll, foreroll) and shares the skin between them. The shares over the trunk are blurred by true distance.
3. shapes.py poses MHR and the person the same way, takes MHR's change over to her surface, mends it, and saves the difference as shapes with normals. A shape's name holds the whole angle, the made pose included.
4. sport.inc.py cuts clothes from that surface and writes them with bones and shapes.
5. game/src/foot/bend.ts drives bones and shapes. Nothing else is needed in the game.

## Causes we found, check them first
- Halfway bones must be counted from the pose the skin was laid on, not from the pose in the file.
- Print the angle each posed joint really has. MHR's elbow bends with PLUS parameter 46; with minus every elbow shape came from an arm bent backwards.
- The packed file holds a change of a normal only up to 1. Larger ones give white slivers in armpits. sport.inc.py turns the base normal instead (only for joints whose shapes always add up to one).
- Better than turning it: the middle between the largest and smallest normal of all shapes of a joint is the base, then no change is ever above 1. Give the cloth its thickness along the untouched normal.
- A gap between calf and thigh in the game that is not in the shapes: the shin was rolled 19 degrees by the foot. bend.ts now lets it roll less the more the knee is bent.
- Shapes for the bent knee every 12 degrees above 120, because contact does not grow evenly.
- Cutting to four bones per point leaves lines. Subtract the fifth share from all first.
- Pressing calf on thigh: only where both really meet, never against an endless plane, or the calf is cut flat.
- Over chest and belly blur the change itself by true distance. Smoothing the surface there draws detail out and is not allowed.
- Cloth drawn from both sides makes dashed lines along the outline.
