/* Made by lab/footwalk/bram_voice.py: Pia's lines, their length in seconds, and how far the mouth is open (0 to 9), 30 times a second.
   The voice is made by a machine (Chatterbox, MIT licence); it is nobody's. */
export const SAID = {
  grass: { say: "There\u2019s always been grass here.", d: 1.48, env: '043000056876765650003233300477882000001232100' },
  what: { say: "What\u2019s a bakery?", d: 1.23, env: '0006856000015007733000024444442100000' },
  who: { say: "Who\u2019s Leo?", d: 0.7, env: '0488810277546686542000' },
  forty: { say: "I wrote his name forty times.", d: 2.22, env: '0599769765200000000004762004421443334000478610063002699763222200000' },
  look: { say: "Look. Leo. Leo. Leo.", d: 3.26, env: '02588300000000000000003556564569865433320000000000002457433489887654542000003457667478887655333100' },
  magic: { say: "So the bread is magic!", d: 1.81, env: '0000856675322000000000000320017997002210233768700024200' },
  write: { say: "I have to write this down!", d: 1.57, env: '058544433100069500002018630002200003543211100000' },
  still: { say: "You still have it?", d: 1.08, env: '000345000067763298725554300000000' },
};
export type Line = keyof typeof SAID;
