/* Made by lab/footwalk/bram_voice.py: Tove's lines, their length in seconds, and how far the mouth is open (0 to 9), 30 times a second.
   The voice is made by a machine (Chatterbox, MIT licence); it is nobody's. */
export const SAID = {
  morning: { say: "Good morning. Mind the step.", d: 2.48, env: '000699984003469998775676666544410000000000046987666631610000018666600000000' },
  nowhere: { say: "It doesn\u2019t go anywhere. But it\u2019s a good step.", d: 3.36, env: '00499100001540000233003777998557988774343210000000000000000000000000009448400016000155200000000243300' },
  held: { say: "You held on to that bread all night?", d: 2.21, env: '0026982237789960986655400363777500004998874155444455445542000000000' },
  sleep: { say: "I sleep like that, too. One hand closed.", d: 3.74, env: '00478997879820000003488920005564420001445400001139885444300000000000000047998994155544433100204776544332000000000' },
  why: { say: "And I couldn\u2019t tell you why.", d: 2.19, env: '000378787665554799987772022598216786100057665677654355542221100000' },
  home: { say: "Go home, child. It gets dark early these days.", d: 3.9, env: '0005966763012687996653200103333322222220000000000000007940079830000004999777520317877766444103444200015533433200000000' },
};
export type Line = keyof typeof SAID;
