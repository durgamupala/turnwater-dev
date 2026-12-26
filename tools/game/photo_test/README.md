# What holds the picture down (27 December 2026)

One kitchen view and one street view, one cause changed at a time, judged blind beside real photographs (three AI reviewers, one per round; 10 = certainly a photograph). Compare scores only within a round: reviewers differ by about 1.

| picture | round 1 | round 2 | round 3 |
|---|---|---|---|
| real photographs | 9.5 to 10 | 10 | 10 |
| kitchen as in the game | 4 | 3 | 3.5 |
| same shapes and surfaces, traced light (offline) | 5 | 4 | |
| traced light, fallen cloth, other chairs (offline) | | | 4 |
| edited photo-like picture laid on the game's shapes (in the game's page) | | 5 | 5.5 |
| street as in the game | 4.5 | 3 | |
| street, traced light (offline) | 4 | | |
| the picture maker's own street / other kitchen | | 4 / 4 | |

- `dump.cjs OUT kit|street`: the game's frame, bare colours, normals, roughness and shapes of a view. Needs the dev server on 5193.
- `pt.py`: the same view with traced light (Blender 4.5). `pt3.py` with `extra.py`: also a cloth that falls, and Poly Haven chairs. `dev.py`, `comp.py`: develop it, put the window view back.
- `ed.py`: picture edits on RunPod (p-image-edit $0.01 keeps every outline; qwen-image-edit-2511 $0.02 moves things).
- `lay.cjs OUT PICTURE`: lays such a picture on the shapes from its camera, with a depth check, then looks from two places a step aside.

Not done: the laid picture covers one viewpoint only. From a step aside the parts it never saw are empty. No memory measured, no evening light, no moving things. Paths in the scripts point to /tmp/w9.
