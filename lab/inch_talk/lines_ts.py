"""Writes game/src/inch/lines.ts from text/en.txt. The other languages, the lengths and the mouths lie in game/public/inch/talk/<code>.json (pick.py)."""
import json, os, re
import make
ADDED = {'S7.adam.2', 'S4.theo.2', 'S3.maia.3', 'S2.maia.1', 'S5.maia.1', 'S7.adam.3', 'S1.maia.8', 'S2.ladder1.2', 'S2.ladder2.2', *(f'R.nora.{n}' for n in range(1, 17)), 'S2.theo.6', 'S2.theo.7', 'S2.guard2.1', 'S3.adam.10', 'S3.maia.2', 'S4.adam.2', *(f'S3.adam.{n}' for n in (7, 8, 9, 21, 22)), *(f'S3.theo.{n}' for n in range(7, 17))}
# said across a street: from how far it is still as loud as beside you, m
FAR = {**{f'S2.theo.{n}': 9 for n in range(1, 8)}, 'S3.brandt.1': 7, 'S2.ladder1.1': 3.5, 'S2.guard1.1': 3, 'S2.guard2.1': 3}
WHO = {'nora': 'x_nora'}
out = ["import type { Who } from './map';", "/* What is said in S1 to S7. Written by lab/inch_talk/lines_ts.py from lab/inch_talk/text/en.txt: change it there, never here.",
       "   A line is named scene.speaker.number. The words in the other eleven languages come with the voices (public/inch/talk/<code>.json); sound.words(line) gives them in the chosen one.",
       "   added: asked for in first_ten.md but not written out there. far: metres at which it is still as loud as close by. R = the radio in the kitchen after S7, one a day. S3.adam.11 to S3.adam.20 are one to ten, cut out of S3.adam.10. */",
       "export interface Line { who: Who; en: string; added?: true; far?: number; /** later scenes: the same in the other languages, by code (ar, zh, es ...), until the voices bring it */ in?: Record<string, string> }", "export const LINES: Record<string, Line> = {"]
for k, s in make.rd('en').items(): out.append(f"  '{k}': {{ who: '{WHO.get(make.who(k), make.who(k))}', en: {json.dumps(s, ensure_ascii=False)}{', added: true' if k in ADDED else ''}{f', far: {FAR[k]}' if k in FAR else ''} }},")
for n, w in enumerate('One Two Three Four Five Six Seven Eight Nine Ten'.split(), 11): out.append(f"  'S3.adam.{n}': {{ who: 'adam', en: '{w}.', added: true }},")
open(make.H + '/../../game/src/inch/lines.ts', 'w').write('\n'.join(out + ['};', '']))
