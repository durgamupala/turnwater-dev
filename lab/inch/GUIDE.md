# Handing a part in: "An Inch"

Part J judges, it doesn't build. A part goes on the page only when J has said yes. Run the checks yourself first: they find in a minute what would otherwise cost a day.

## Before the first run
Any thread's computer has all it needs. Copy the folder, it is faster than running it from the shared one:

    cp -r /mnt/project-files/turnwater/an_inch/checks /tmp/checks; export NODE_PATH=$(npm root -g); cd /tmp/checks

`node check.cjs self` plants 25 faults in a small example room and shows that each one is found (about 2 minutes).

## The commands
| You made | Run | Takes |
|---|---|---|
| a person | `node check.cjs part FILE.glb --kind person --tall 1.78 --out OUT` | 1 to 2 min, all movements |
| a thing | `node check.cjs part FILE.glb --size 80x75x150 --share 5 --out OUT` (cm wide x high x deep) | seconds |
| a place | `node check.cjs part FILE.glb --kind place --share 90 --out OUT`, then on the page | seconds |
| words | `node check.cjs lines FILE.json --voices DIR` or a folder with en.txt, ar.txt ... | seconds |
| anything on the page | `node check.cjs page http://127.0.0.1:PORT/inch.html contact,things --scenes S3 --out OUT` | 1 to 4 min a scene |

`--clips Walk,Idle` looks at these movements only. FILE.json is `{ "S3.theo.1": { "en": "...", "ar": "..." } }`; voices are `DIR/ar/S3.theo.1.mp3`.

**It ends with** 0: the machine finds nothing. 1: faults. 2: something could not be checked, and that is not a pass. Every fault says how deep in cm and when, and has a picture with a red ring. `report.txt` in OUT holds it all.

## What is looked at on the page
| Name | What it finds |
|---|---|
| `contact` | plays the scene to its end: hands, bodies, clothes and held things in each other or in the world, hand not at real size, a held thing nobody touches, somebody jumps, sliding feet |
| `calm` | people within 10 m of the eye: whoever stands, sits or kneels must not tremble (0.2 mm back and forth, many times a second) or twitch (trunk or head 5 mm, a hand or foot 8.5 mm faster or slower from one picture to the next, at 60 a second); no part of a body jerks within one picture; no thumb behind the hand or turned about itself |
| `walkat` | You walk against every thing from up to eight sides: is there a hard edge. The scene is played until you may walk, and you are only put where your feet can bring you |
| `things` | each thing against the shared list: missing, not listed, not the listed size (2.5 cm), hangs in the air, lies in another one |
| `sides` | sheets of pictures from eight sides at five moments, faces and hands close. Finds nothing by itself: somebody has to look |
| `speed` | half of all steps under 16 ms, 95 of 100 under 33, none over 120, on a processor slowed four times; 350,000 triangles, 160 calls. **Run it alone** |
| `memory` | what an iPhone would hold: aim 700 MB, stop 950 MB per scene, and what a scene leaves behind |
| `screen` | words in twelve languages cut off, off the screen or still English; buttons covered, not whole, smaller than 44 dots; on a small and a usual phone |
| `use` | each usable thing: does using it change anything |
| `strict` | dots that only an iPhone shows (a root or power of something below zero) |

Without a name all ten run. Two runs at a time at most.

## The limits
Hands: 9.5 to 12.8 % of the height, wrist to fingertip. Never more than 4 % off while moving. In own body, clothes or a thing: 2 cm. Fingers in what they hold: 6 mm. Gap to what they hold: 1.2 cm. In the ground: 3 cm. A person: 60,000 triangles, 90 bones, pictures up to 1024 dots, 45 MB. A place: its share from `limits.ts`.
A soft thing may need more, a hand in a pocket for instance. Don't change the check: tell J what and why, and it goes into `allowed.json` with its reason and a number.

## Handing in
Send J ("Check every part is real") one message with:
1. branch, commit and file, and which part of the build plan it is
2. the last line of each run and the OUT folder, copied to `an_inch/checks/handed_in/<part>/`
3. for everything that is to look real: **one picture of ours and one photo of the real thing**, same angle, same distance as the player sees it from, similar light, and where the photo comes from
4. what you know is not right yet. A known fault costs nothing, a hidden one costs a round

J runs it again, looks at the pictures, and lets somebody who has not seen it before compare ours with the photo. The answer is **yes**, or **not yet** with the list. Under 8 out of 10 after three rounds: Raju gets both pictures and decides.

## What these checks can't tell
- **Smoothness on an iPhone.** Only the processor's part is measured. Its graphics chip, heat after ten minutes and the browser's own memory need a real iPhone.
- **The real memory limit.** The number is counted from what the page asks for. When the iPhone really closes the page, only the iPhone knows.
- **Thumbs.** Whether HOLD feels right, tires the hand or is found within ten seconds, only people can show.
- **Looking real.** The machine finds what is wrong, not what is lifeless. Scores from a Claude reviewer are a sieve, not proof: real people have the last word.
- **Language.** Missing or cut words are found. Whether Theo sounds like somebody from Chennai or Cairo, only a native speaker can say. How letters look on an iPhone, only the iPhone shows.
- **Sound** isn't listened to here.
- Fingers of one hand in each other, hair in a collar, and knees bent the wrong way are not measured. Look at the close pictures. `use` sees that something changes, not that it is the right thing.
- `contact` sees one way through a scene, the robot's. Every other way is a sample.

## The door the page needs
`window.__inch`, with `?manual` in the address: THREE, scene, cam, renderer, ready, scenes, start(name), over(), step(seconds, draw), robot(), people(), place(x, z, yaw), walk(x, y), uses(), lang(code), and `things` = the shared list for the present scene. If the page draws through its own film grade: `draw(cam)`. Whatever is missing is reported as NOT CHECKED. An example that has it all: `lab/inch/bench.ts`.

Source: turnwater-dev `lab/inch` on `claude/project-thread-wu5a1l`, `bash lab/inch/build.sh` makes this folder.

## Hard edges of a real place
On a page whose `solids` has `touches` and `floor`, `things` goes everywhere your feet can reach (every 20 cm) and says:
- `an edge with nothing there`: you stop, and nothing drawn is within half a metre
- `no hard edge`: you can stand in something drawn
- `he walks out of the drawn world`: you get to a spot with no ground drawn under it
Walls and heavy things are then no longer compared with the size on the list. Things that can be opened or taken still are.
`speed` counts the drawing calls of the heaviest look of the whole run, all passes and shadows together.
Figures whose root stays at nought are found by their pelvis.

## Many things drawn in one call
Draw the merged shape with `userData.copy = true` and leave each thing's own shape in the scene on a layer nobody draws (31). `things` then asks the own shapes, and compares both: `drawn where no thing is` and `a thing that is not drawn` mean the two differ by more than 1 cm. A shape hidden on purpose (the inside of a shut drawer) goes into `allowed.json` with its reason.
