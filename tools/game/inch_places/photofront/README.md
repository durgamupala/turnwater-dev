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
