/* Made by lab/footwalk/bram_voice.py: Tove's lines, their length in seconds, and how far the mouth is open (0 to 9), 30 times a second.
   The voice is made by a machine (Chatterbox, MIT licence); it is nobody's. */
export const SAID = {
  morning: { say: "Good morning. Mind the step.", d: 2.48, env: '000699984003469998775676666544410000000000046987666631610000018666600000000' },
  nowhere: { say: "It doesn\u2019t go anywhere. But it\u2019s a good step.", d: 3.46, env: '00069600004766565420004465665214322220000000000000000049985000000000015405751063008990000000996640000000' },
  held: { say: "You held on to that bread all night?", d: 2.87, env: '000488877711245454410444444100330445410023455564000000000999986655323354333320000000000' },
  sleep: { say: "I sleep like that, too. One hand closed.", d: 3.08, env: '000895000024965003688750005776300000000000000000000999975323488876662200407877786530000100000' },
  why: { say: "And I couldn\u2019t tell you why.", d: 2.19, env: '000378787665554799987772022598216786100057665677654355542221100000' },
  home: { say: "Go home, child. It gets dark early these days.", d: 2.95, env: '00039999622444333101033333333000000000000000008940296500000375540001233222332222222000000' },
};
export type Line = keyof typeof SAID;
