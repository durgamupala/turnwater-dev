/* Made by lab/footwalk/bram_voice.py: Cellar's lines, their length in seconds, and how far the mouth is open (0 to 9), 30 times a second.
   The voice is made by a machine (Chatterbox, MIT licence); it is nobody's. */
export const SAID = {
  gone: { say: "Is it gone?", d: 0.87, env: '000242041100188995210000000' },
  where: { say: "What did you do with it?", d: 1.03, env: '0001877819900650028800165310000' },
};
export type Line = keyof typeof SAID;
