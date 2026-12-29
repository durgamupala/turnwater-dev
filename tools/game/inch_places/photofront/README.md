# The front of house s4, made from photographs

`bash make.sh HOUSE.jpg WALL.png DOOR.jpg STONE.jpg` (about 1.5 minutes, toktx on the PATH) writes `game/public/inch/photofront`.

| photo | used for | address under https://pd12m.s3.us-west-2.amazonaws.com/images/ | licence |
|---|---|---|---|
| HOUSE | shutters (sheet.py expects it 1600 x 1200) | 54592f5e-f503-5682-a37e-d39fd431ad42.jpeg | CC0 1.0 |
| WALL | plaster | faa067c5-3e40-5bd8-900b-9f158e0c7573.png | CC0 1.0 |
| DOOR | mossy foot, plinth | 4b97d034-d482-5b38-85b7-5872f6c8786a.jpeg | CC0 1.0 |
| STONE | stone round the windows | https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/large_sandstone_blocks/large_sandstone_blocks_diff_2k.jpg (Poly Haven) | CC0 1.0 |

Licences of the first three read from the PD12M table itself (its source for all three: Wikimedia Commons). On 29 Dec all three addresses were loaded again and compared with the files used: the same pictures.

`layout.json` says where the windows and the doorway are. `game/src/inch/places/photofront.ts` cuts the old front away and hangs this one; `?plain` shows the street without it.

## More houses out of the same sheet
`s2.json`, `s3.json`, `s5.json`, `s6.json` are plans: span and height, windows, tints, stone bands and corners, a kept old doorway (`doors`, `strips`), corners standing free beside an alley (`open`). `bash one.sh s2` builds and lights one house (1.5 to 3 minutes, four at once are fine; `SHADE=256` for a small one such as s5) and writes `game/public/inch/photofront/s2.glb` and `s2_shade.ktx2`. Where the old front is cut away stands in `MORE` in `game/src/inch/places/photofront.ts`.
`?plain` brings back every old front, `?plain=s2,s6` only these. To take one out for good, delete its line in `MORE`.
Tints multiply the blue-grey boards and the pale wall of the sheet and end at 1.25. Straight lintels are one calm stone: the fan of stones read as wood on them.
