import type { Line } from '../lines'; import { TONGUES21 } from './tongues21';
/* Everything said in S21 to S28. ID|English. The other eleven languages stand in tongues21.ts */
const TEXT = `
S21.maia.1|Up! Both of you! Both hands, I mean!
S21.maia.2|Left!
S21.maia.3|Right!
S21.maia.4|Up! Up!
S21.maia.5|Lower!
S21.maia.6|Left! Left! Not so much left!
S21.maia.7|Left! No. Other left. Right!
S21.maia.8|I can't see anything. You go left. I think.
S21.maia.9|That was our chimney.
S21.x_washer.1|Mind my sheets, you donkey!
S21.x_washer.2|Buy a map!
S21.maia.10|There it is! It's hanging in the air!
S21.maia.11|Slowly now. The plates are on the shelf.
S21.x_gate.1|No guns past here. Everybody hangs up something.
S21.x_gate.2|Pockets, please. And number seven, for your hands.
S21.maia.12|How do you hang up hands?
S21.x_gate.3|You keep them in the pockets, love.
S21.x_halden.1|There's always a queue. I don't mind. It's the best part of my week.
S21.x_belmar.1|His lot shot at my lot this morning. He missed, so I'm letting him go first.
S21.x_flour.1|Next! One sack? That's five.
S21.you.1|I've got four.
S21.x_halden.2|Here. Pay me when it's over.
S21.maia.13|That's what Leo said.
S21.x_flour.2|And a bun for the young lady. One for the driver as well?
S21.maia.14|She didn't count them.
S21.x_halden.3|Those are ours.
S22.maia.1|The rope! Hold it!
S22.x_halden.1|Everybody up here is hanging from that. Don't let go.
S22.maia.2|There! That one! With the other hand!
S22.maia.3|You look like him.
S22.maia.4|Put it down. There are people under us.
S22.maia.5|The flour stall!
S22.maia.6|We need something big and soft!
S22.you.1|That takes both hands. Who'll take the rope?
S22.x_halden.2|Give it here.
S22.x_belmar.1|And me. Come on, all of you!
S22.x_gate.1|We've got it. Let go!
S22.maia.7|The silk! All of it!
S22.maia.8|The wind tore it! Look at the flags. Wait till they point at the ships.
S22.maia.9|Now! Now!
S22.maia.10|It's like a flower.
S22.x_captain.1|I can't see a thing. Is somebody going to help me down?
S22.x_captain.2|I've got forty men up there who can't see. Where do we go?
S22.x_flour.1|There goes my stall. I'm still here, though. I keep checking.
S22.maia.11|Here. Half.
S23.maia.1|Take the house up. I want to see the sea.
S23.maia.2|What's that?
S23.maia.3|That's it. That's number one.
S23.you.1|Tomorrow.
S23.maia.4|I'll just fetch some water for tomorrow.
S24.maia.3|Towel. Half a loaf. The list. We've got everything.
S24.you.1|Nearly. Something to drink.
S24.maia.4|I'll just fetch some water to take along.
S24.you.2|One, the sea. Two, a boat. Three, something with chocolate.
S24.you.3|Don't talk. It's only a scratch.
S24.you.4|That was the slow way. At least nobody lives in the river.
S24.x_man.6|Safe!
S24.adam.7|The river's safe. It takes you eleven seconds.
S24.adam.8|Or back where it came from.
S24.x_child.1|Two! I can see them from the roof! Two at once!
S24.maia.1|It doesn't hurt. Don't make that face.
S24.adam.1|Press. Harder. That's right.
S24.maia.2|I only wanted the water.
S24.adam.2|I've got it. Go.
S24.x_man.5|Lina's in there! She's on the stairs!
S24.x_woman.5|Leo! Leave the bread, come out!
S24.x_woman.1|The children first! Hand them down!
S24.x_man.1|That's the Millers' house. Who's got the Millers?
S24.x_woman.2|Mr Hale's still in bed! He can't hear it!
S24.x_man.2|The ladder! Bring the ladder!
S24.x_woman.3|Is the tailor out? Has anybody seen the tailor?
S24.x_man.3|Lina's roof's gone. She's out. She's sitting on the kerb.
S24.x_woman.4|Not that way, love. Come down the middle of the road.
S24.x_man.4|Water! Two buckets, over here!
S24.adam.6|He was asleep. The guns were further along.
S24.adam.5|She'll live. She'll have a limp.
S24.adam.3|They were asleep, most of them. The guns were further along.
S24.adam.4|That one got away from you. Just past midnight.
S24.jonas.1|He was sixteen. He came to the camp the day before.
S24.jonas.2|One of those was yours.
S25.x_bearer.1|Take the other end, will you?
S25.x_bearer.2|Mind the step. There we are.
S25.x_woman.1|Here. It's only water. Drink.
S25.x_woman.2|Did you lose somebody too?
S25.you.1|Yes.
S25.you.2|(Say nothing.)
S25.x_woman.3|Then sit down for a bit, when you can.
S25.x_bearer.3|There's a spade by the willow, if you've still got the arms for it.
S25.jonas.1|Not this one. This one I'll do.
S25.you.3|If he's dead, it'll stop.
S26.x_guard1.1|Is it morning?
S26.x_guard2.1|Five more minutes.
S26.x_guard3.1|I'm awake, sir.
S26.x_general.1|Is somebody there?
S26.x_general.2|No. No, I'm awake. I'm awake.
S26.x_nora.1|Hello? Who's that?
S26.you.1|A friend.
S26.x_nora.2|Oh! It's you!
S27.x_general.1|I had to look after the gun on that hill. She came along to fly her kite. Then a shell came back.
S27.x_general.2|I caught this one. I didn't catch it soon enough.
S27.you.1|It was me.
S27.x_general.3|I know. There are only two of us. Who else could it have been?
S27.x_general.15|On the first day I wanted to kill you. On the second day my arm got tired.
S27.you.2|Can't I just send it out?
S27.x_general.4|It's the cork in the bottle, and it has a hook on it. If it goes, she goes.
S27.you.3|What do you need my hands for?
S27.x_general.5|A doctor could take it out. But that needs four hands. One for the splinter, two for the blood, one to keep her heart still.
S27.you.4|I've lifted a whole kitchen.
S27.x_general.6|A kitchen all goes the same way. In there everything pulls a different way. One hand for each, or it tears.
S27.you.5|You could have asked me!
S27.x_general.7|I wrote to you. The first letter I put in the gate myself. After that Victor had them taken across for me, one every day.
S27.x_general.8|He told me that you laughed at them.
S27.you.6|I only got the first one. I read one line. Then I burnt it.
S27.x_general.9|It got better further down.
S27.x_general.16|I began to say it on the bridge. I shouted it on the train.
S27.you.13|I heard you.
S27.x_general.17|I told you on the mountain.
S27.you.14|I heard that too.
S27.x_general.18|You asked about her. Nobody else ever did.
S27.you.7|Why did you go on shooting? You hit my sister.
S27.x_general.10|Yes.
S27.x_general.11|I thought, if there's nothing left of your town, then you'll have nowhere to go but here.
S27.x_nora.1|That was horrible of you, Papa.
S27.x_general.12|Yes.
S27.you.8|Why didn't you tell your own soldiers?
S27.x_general.13|Victor said that nobody fights for one man's child.
S27.you.9|Nora. Does it hurt?
S27.x_nora.2|Not when Papa's awake.
S27.you.10|Let me.
S27.x_nora.8|Papa, he's allowed to ask.
S27.x_nora.3|Are you going to fight now? Only I'm rather tired.
S27.you.11|I've got it. Let go.
S27.x_general.14|I can't. They don't open any more. Wait. Wait.
S27.x_nora.4|Oh!
S27.you.12|I've got it.
S27.x_nora.5|Ow.
S27.x_nora.6|Ow. It moved.
S27.x_nora.7|He snores. I'd forgotten.
S28.x_nora.1|You've got soup in your eyebrow.
S28.x_nora.2|You mustn't go to sleep. Tell me the one with the broom.
S28.x_nora.3|And then?
S28.x_nora.4|And what did the other one say?
S28.x_nora.5|You're making a face. Is it your nose?
S28.x_nora.6|You haven't got a hand for it. Rub it on your shoulder. Papa does.
S28.x_nora.25|You mustn't go to sleep.
S28.x_nora.7|Did you see me? On the hill?
S28.x_nora.8|It was a good kite.
S28.you.1|A soldier came every morning at seven, to sweep.
S28.you.2|He was the worst sweeper in the world.
S28.you.3|One day there was a second cup on the window sill.
S28.you.4|He swept the same corner for a week.
S28.you.5|He never said anything. He just made more coffee.
S28.you.6|He said, "You missed a bit."
S28.you.7|My nose itches.
S28.you.8|I saw something red.
S28.x_general.1|I've got it. Sleep a minute. I know how it is.
S28.x_nora.15|It's all right. Papa spills more.
S28.x_nora.16|One hand each. The other one behind your back. I'm the judge.
S28.x_nora.17|Whoever drops it has lost. Three wins it. Papa starts.
S28.x_nora.18|No keeping it!
S28.x_nora.19|He dropped it! One for you.
S28.x_nora.20|You dropped it. One for Papa.
S28.x_nora.23|Papa, you let that one fall on purpose.
S28.x_general.2|Ha! Oh.
S28.x_nora.24|He laughed. You laughed, Papa! It still counts.
S28.x_nora.21|You win. Papa has to eat the roll.
S28.x_nora.22|Papa wins. He's been practising with me.
S28.adam.1|He killed Theo.
S28.you.9|Yes.
S28.adam.2|Because of him my brother's dead. And you're sitting here, holding his child. Let go.
S28.x_nora.12|Papa...
S28.x_nora.9|Is that the one who talked so much? Your brother? I know him. From the radio.
S28.adam.3|He never shut up.
S28.x_nora.10|What did he put into the soup?
S28.adam.4|I don't know. I've tried everything.
S28.x_nora.11|Tell me.
S28.adam.5|...so then he put his boot in it. In the soup. And it was better.
S28.x_nora.13|Mama's a doctor. She'd know what to do.
S28.x_general.3|She's up on the small moon. No ships go there any more.
S28.adam.6|How heavy is a kitchen?
S28.adam.7|You only have to open your hand.
`;
/** how Adam's count is said: one, and more than one */ const ONE = ['واحد.', '一个。', 'Uno.', 'Un.', 'Um.', 'एक।', 'একজন।', 'एक.', 'ఒక్కరు.', 'ஒருத்தர்.', 'એક.'], MORE = ['العدد: #.', '#个人。', '# personas.', '# personnes.', '# pessoas.', '# लोग।', '# জন।', '# माणसं.', '# మంది.', '# பேர்.', '# લોકો.'];
const L = ['ar', 'zh', 'es', 'fr', 'pt', 'hi', 'bn', 'mr', 'te', 'ta', 'gu'];
/** the one number that Adam says */ const COUNT: Record<string, Line> = Object.fromEntries(Array.from({ length: 41 }, (_, i) => i).filter((i) => i !== 12 /* Raju never wants that number: who sent that many hears the next one */).map((i) => [`S24.adam.n${i + 1}`, { who: 'adam', en: i ? `${i + 1} people.` : 'One.', far: 3, in: Object.fromEntries(L.map((l, k) => [l, i ? MORE[k].replace('#', String(i + 1)) : ONE[k]])) } as Line]));
const REST = Object.fromEntries(TONGUES21.trim().split('\n').map((q) => { const [id, ...o] = q.split('|'); return [id, o]; }));
export const LINES21: Record<string, Line> = { ...COUNT, ...Object.fromEntries(TEXT.trim().split('\n').map((q) => { const [id, en] = q.split('|'), o = REST[id] ?? []; return [id, { who: id.split('.')[1], en, far: 3, ...(o.length ? { in: Object.fromEntries(o.map((t, i) => [L[i], t])) } : {}) } as Line]; })) };
