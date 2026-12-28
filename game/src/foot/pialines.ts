/* Made by lab/footwalk/bram_voice.py: Pia's lines, their length in seconds, and how far the mouth is open (0 to 9), 30 times a second.
   The voice is made by a machine (Chatterbox, MIT licence); it is nobody's. */
export const SAID = {
  grass: { say: "There\u2019s always been grass here.", d: 1.59, env: '000353330167684520000049999982000000223333200000' },
  what: { say: "What\u2019s a bakery?", d: 1.23, env: '0006856000015007733000024444442100000' },
  who: { say: "Who\u2019s Leo?", d: 0.87, env: '000565510000699764200000000' },
  forty: { say: "I wrote his name forty times.", d: 2.48, env: '000899521399000785476204666645443100000467950003500013676532221111000000000' },
  look: { say: "Look. Leo. Leo. Leo.", d: 2.46, env: '00244353000000000000048836541000000000001887564210000000005786642000000000' },
  magic: { say: "So the bread is magic!", d: 2.5, env: '0000003457868730001488666840200033466311100000000000003454566620021000000000' },
  write: { say: "I have to write this down!", d: 1.59, env: '000672125992000322388620037600005665333321000000' },
  still: { say: "You still have it?", d: 1.08, env: '000345000067763298725554300000000' },
};
export type Line = keyof typeof SAID;
