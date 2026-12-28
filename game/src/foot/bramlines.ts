/* Made by lab/footwalk/bram_voice.py: Bram's lines, their length in seconds, and how far his mouth is open (0 to 9), 30 times a second.
   The voice is made by a machine (Chatterbox, MIT licence); it is nobody's. */
export const SAID = {
  open: { say: "Come in! It\u2019s open.", d: 1.27, env: '000159656667200000015000899500321000000' },
  hello: { say: "Hey, there you are! Come in, come in.", d: 1.83, env: '0177649667688799978510000696754552100001197675564200000' },
  take: { say: "Here, take it. I kept it for you.", d: 1.96, env: '00369840005886001720008999870004840001400001688853333200000' },
  eat: { say: "Eat something yourself. You look like a ghost.", d: 2.61, env: '0003753100498802667677400014332000000000000005999989503772014210365330000000000' },
  saw: { say: "You stopped it with your hand. I saw it. I won\u2019t ask.", d: 2.98, env: '005530000199000074353056842477653320000000079996000376666000000000897998687776510000000000' },
  tray: { say: "I dropped a whole tray. First time in thirty years.", d: 2.63, env: '0007740199400342288730106975520000000009980000598687620008970056445666420000000' },
  boys: { say: "One of those boys bought buns from me on Sunday.", d: 2.33, env: '00039686698600007989740006773000699878400026322323344000476633332100000' },
  four: { say: "Four o\u2019clock, every single morning. The dough doesn\u2019t care about wars.", d: 3.9, env: '0089899202069870010000000775126600056652665554443222200000000000000630699994399106510004778740655520014544322100000000' },
  sister: { say: "Take one home for your sister. She\u2019d never tell you she\u2019s hungry.", d: 2.93, env: '0000596002899852499970077770000770000310000000000248469946400289876323120015687323300000' },
  through: { say: "Cut through the shop if you like. Everybody does.", d: 2.3, env: '017920003862532215990036002656779950000000000320410354402678600000000' },
  sorry: { say: "Sorry. It\u2019s tight back here.", d: 1.61, env: '0000069976510000000160000016997000630200553000000' },
  flour: { say: "Flour. Everywhere. Every single day.", d: 2.26, env: '00006999665200000000199205653565420000005930783003896373067653200000' },
  bye: { say: "Take care out there.", d: 0.97, env: '003883002028999986663001443000' },
  why: { say: "I don\u2019t even know why I\u2019m here.", d: 1.72, env: '0004101764004672179997677426889656755101566552000000' },
  awful: { say: "Your flour is terrible.", d: 1.56, env: '00005860000698999997334100000178876200432000000' },
};
export type Line = keyof typeof SAID;
