/* Made by lab/footwalk/bram_voice.py: Bram's lines, their length in seconds, and how far his mouth is open (0 to 9), 30 times a second.
   The voice is made by a machine (Chatterbox, MIT licence); it is nobody's. */
export const SAID = {
  open: { say: "Come in! It\u2019s open.", d: 1.27, env: '000159656667200000015000899500321000000' },
  hello: { say: "Hey, there you are! Come in, come in.", d: 1.5, env: '0006886444476540000000116979775014855543300000' },
  take: { say: "Here, take it. I kept it for you.", d: 1.89, env: '000399755431000000029930164000000000008000288867500000000' },
  eat: { say: "Eat something yourself. You look like a ghost.", d: 1.82, env: '0005750000565200422000000698993039600520276530000000000' },
  saw: { say: "You stopped it with your hand. I saw it. I won\u2019t ask.", d: 2.72, env: '0003410099900056154236413664230000000000970007999610000000035798358992000232200000' },
  tray: { say: "I dropped a whole tray. First time in thirty years.", d: 2.63, env: '0007740199400342288730106975520000000009980000598687620008970056445666420000000' },
  boys: { say: "One of those boys bought buns from me on Sunday.", d: 2.33, env: '00039686698600007989740006773000699878400026322323344000476633332100000' },
  four: { say: "Four o\u2019clock, every single morning. The dough doesn\u2019t care about wars.", d: 3.34, env: '00018998600105540010000000067203665644311000000000000000040099962930250010677660565300122221000000000' },
  sister: { say: "Take one home for your sister. She\u2019d never tell you she\u2019s hungry.", d: 2.63, env: '0000593000571179897011672000740000442000000024899839200398523151015787324310000' },
  through: { say: "Cut through the shop if you like. Everybody does.", d: 2.23, env: '0004994012764732129950030005767898602000039506502744300444300000000' },
  sorry: { say: "Sorry. It\u2019s tight back here.", d: 1.61, env: '0000069976510000000160000016997000630200553000000' },
  flour: { say: "Flour. Everywhere. Every single day.", d: 2.26, env: '00006999665200000000199205653565420000005930783003896373067653200000' },
  bye: { say: "Take care out there.", d: 1.08, env: '000179997700378876730286533100000' },
  why: { say: "I don\u2019t even know why I\u2019m here.", d: 1.29, env: '000023059989888426897665440036653200000' },
  awful: { say: "Your flour is terrible.", d: 1.56, env: '00005860000698999997334100000178876200432000000' },
};
export type Line = keyof typeof SAID;
