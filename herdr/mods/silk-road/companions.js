// Travellers of history who ride with an expedition for a while: when one is on the same road as the party, or the next
// road on, within reach, they keep company until their roads part. Each keeps what passed between them in the Book of
// Roads: where they met, how far they rode together, a small kindness, a keepsake, and how they said goodbye.
// Lines marked `said` are what the traveller wrote or is recorded or told to have said, with where; the rest is imagined.
import { EDGES } from "./scene.js";
import { routeOf, PLACE, hash } from "./routes.js";
import { KEEPSAKES } from "./encounters.js";

const SEC = 1000, MIN = 60 * SEC;
// How near, in km along the road, a traveller must be to fall in with a party, and how far they drift before parting.
export const REACH = 300, PART = 360;
// Each line is spoken for this long; after the greeting, a new exchange begins every CHAT.
export const LINE = 7 * SEC, CHAT = 80 * SEC;
// The greeting is four lines; the small kindness comes in the first exchange after it, a keepsake in the second.
export const KINDNESS_AT = 4 * LINE, GIFT_AT = 4 * LINE + CHAT;
// A farewell is heard for this long after parting.
export const FAREWELL = 3 * LINE;

export const WORDS = {
  zhangqian: {
    hello: "Well met. I am Zhang Qian, envoy of the Han. Ride with me a while; the Xiongnu are less bold with company.",
    again: "The caravan from {place}! I never forget a face on this road. It has kept me alive.",
    road: ["Ganfu says there is water past the next ridge. He is always right.", "I keep the emperor's staff dry before I keep myself dry."],
    fire: ["Ten years the Xiongnu held me. I married there. I still think of them, some nights.", "In Ferghana the horses sweat blood, they say. Here, have some of my millet."],
    kindness: { give: "Take this: a handful of grape seeds from Ferghana. Plant them when you are home.", recall: "Did the grape seeds from {place} ever sprout?" },
    farewell: "{together}. When they ask at court what lies west, I will say: good company.",
    said: { text: "When I was in Daxia I saw bamboo canes from Qiong and cloth made in Shu.", source: "his report, in Sima Qian's Records of the Grand Historian", kind: "history" },
  },
  ganying: {
    hello: "Gan Ying, sent by General Ban Chao to find Rome. You would not know the way, I suppose?",
    again: "You again, from {place}! Still no Rome, I am afraid. But you are better news.",
    road: ["Every inn on this road has a different story about Rome.", "The post horses here are fresh. Keep up if you can."],
    fire: ["The sailors told me some sea makes men die of longing for home. I believe them less each night.", "Four hundred walled towns, they say, and kings chosen for their worth. Imagine."],
    kindness: { give: "I saved you a fig from the market at Merv. The last one, I promise.", recall: "Was the fig from {place} as sweet as I said?" },
    farewell: "{together}. If you ever reach Rome, write to me. I would like to know.",
    said: { text: "The sea is vast. With good winds the crossing takes three months; with slow winds it can take two years.", source: "Parthian sailors to Gan Ying, in the Book of the Later Han", kind: "history" },
  },
  faxian: {
    hello: "Forgive an old monk for walking slowly. I am Faxian, going to India for the books of the rule.",
    again: "Ah, the kind ones from {place}. My knees remember you. They were grateful for the rest.",
    road: ["Look at the sky. Not one bird. We keep to the road and go gently.", "At sixty I thought the road would be shorter. It is not."],
    fire: ["My friend Huijing died in the snow mountains. He told me to go on. So I go on.", "I copy a sutra each night. It keeps my hand steady and my mind steadier."],
    kindness: { give: "Here, my spare pair of straw sandals. Yours are worn through at the heel.", recall: "Are the sandals from {place} still holding together?" },
    farewell: "{together}. I will remember you in my evening chant.",
    said: { text: "There are no birds above and no beasts below. The only marks on the road are the dry bones of the dead.", source: "Faxian, A Record of Buddhist Kingdoms", kind: "history" },
  },
  kumarajiva: {
    hello: "I am Kumarajiva of Kucha. The general's men walk with me, but they are poor company. Will you talk?",
    again: "From {place}, yes! I have been practising my Chinese. Tell me if it is good now.",
    road: ["A word in Sanskrit can wear three coats in Chinese. Choosing is the work.", "The soldiers are kind enough. They just never stop marching."],
    fire: ["Seventeen years in Wuwei. I learned your language word by word, like counting sand.", "A translation should taste of the original, but not smell of it."],
    kindness: { give: "Take this little bell from Kucha. When it rings, think of the music there.", recall: "Do you still have the Kuchean bell from {place}?" },
    farewell: "{together}. May every word you speak be understood.",
    said: { text: "If what I have translated is true, my tongue will not burn.", source: "a vow told of him in the Biographies of Eminent Monks", kind: "legend" },
  },
  xuanzang: {
    hello: "Peace on your road. I am Xuanzang, a monk of Chang'an, going west for the true books.",
    again: "Friends from {place}! My old horse knew you before I did. He stopped to wait.",
    road: ["My horse has crossed this desert many times. I follow him, not the map.", "Every king on this road wants to keep me. I only want to read."],
    fire: ["Once I dropped my water skin and lost every drop. Four nights, five days. Drink while you can.", "The king of Turpan would not let me go, so I stopped eating. Kings hate that."],
    kindness: { give: "I saved you the last apricot from Kucha. Go on, I have had plenty.", recall: "Do you remember the apricot from {place}? I still think it was the best one." },
    farewell: "{together}. When I am old and writing it all down, you will be in it.",
    said: { text: "I would rather die going west than live by turning back east.", source: "his vow, in Huili's Life of Xuanzang", kind: "account" },
  },
  silkmonks: {
    hello: "Two humble monks, going home to Constantinople. Nothing to declare. Please do not touch the canes.",
    again: "The friends from {place}. You did not ask about the canes last time. We liked that.",
    road: ["Keep to the shade. Some things we carry do not like the sun.", "If anyone asks, we are pilgrims. Which is true. Mostly."],
    fire: ["The emperor pays in gold, but the road pays in blisters.", "Not too near the fire, please. Our canes are... delicate."],
    kindness: { give: "Here, a mulberry leaf from the last tree on the road. Keep it pressed in a book.", recall: "Do you still have the mulberry leaf from {place}? Good. Say nothing." },
    farewell: "{together}. In a few years, everyone in Constantinople will wear silk. Remember who you rode with.",
    said: { text: "Certain worms are the makers of silk; nature is their teacher.", source: "the monks to Justinian, as Procopius tells it in the History of the Wars", kind: "history" },
  },
  silkprincess: {
    hello: "I ride to Khotan to marry its king. Walk beside me, and tell no one what is in my headdress.",
    again: "You, from {place}! You kept my secret. A queen does not forget that.",
    road: ["The headdress is heavy. Every guard looks at it and looks away.", "They say Khotan has no silk. It will soon."],
    fire: ["At the last gate the guards searched every bale. Not my hair. Never my hair.", "My mother gave me mulberry seeds and told me to be brave. I am trying."],
    kindness: { give: "Take a thread of my silk. It is the first of Khotan's.", recall: "Do you still carry the silk thread from {place}?" },
    farewell: "{together}. When you see silk in Khotan, think of me.",
    said: { text: "No guard dared to search the headdress of a princess.", source: "the legend Xuanzang heard in Khotan, in his Great Tang Records on the Western Regions", kind: "legend" },
  },
  miwnay: {
    hello: "Miwnay, of Samarkand. Three years I begged for a caravan home. You are going west? Then I am with you.",
    again: "From {place}! You were kind to Shayn. She talks about you every night.",
    road: ["Shayn, say hello. She is shy, but she has been counting your camels.", "Nobody would take us home. Now the whole road seems to go our way."],
    fire: ["I wrote to my husband that I would rather be a dog's wife. I meant every word.", "My mother will not believe it is us. I have written so many letters."],
    kindness: { give: "Shayn made this for you: a little felt camel. She insisted.", recall: "Shayn wants to know if the felt camel from {place} is still with you." },
    farewell: "{together}. If you pass Samarkand, ask for my mother's house. There will be bread.",
    said: { text: "I would rather be a dog's or a pig's wife than yours!", source: "her letter to her husband, Sogdian Ancient Letter 3, found near Dunhuang", kind: "history" },
  },
  duhuan: {
    hello: "Du Huan, once of the Tang army. A prisoner now, but they let me write. May I write you down?",
    again: "The caravan from {place}! You are in my notes already. Page eleven.",
    road: ["Samarkand paper is better than ours. Do not tell anyone at home I said so.", "They march us west. I count the days, and the towns."],
    fire: ["At Talas we lost. I keep writing so it was not for nothing.", "In the caliph's lands I met Chinese painters and weavers. Small world, long road."],
    kindness: { give: "A clean sheet of Samarkand paper. Write home on it.", recall: "Did you ever write home on the paper from {place}?" },
    farewell: "{together}. You will be in my book. Under good company.",
    said: { text: "Of the painters there, Fan Shu and Liu Ci came from Chang'an; the weavers Le Huan and Lü Li from Hedong.", source: "Du Huan's Record of Travels, quoted in the Tongdian", kind: "history" },
  },
  marcopolo: {
    hello: "Marco Polo, of Venice! You trade too? Then tell me everything. Prices, roads, gossip.",
    again: "From {place}! I told my father about you. He said I exaggerate. I said not enough.",
    road: ["Write this down: here they burn black stones for heat. No one at home will believe it.", "My uncle says I ask too many questions. How else does one learn?"],
    fire: ["They will call it a book of a million lies. Let them. I was there.", "In this desert, spirits call travellers by name at night. Stay close to the fire."],
    kindness: { give: "A pinch of saffron from the market at Kerman. Worth more than its weight in silver.", recall: "Did you sell the saffron from {place}, or keep it? I would have kept it." },
    farewell: "{together}. When I tell this story in Venice, you will be in it.",
    said: { text: "I have not told half of what I saw.", source: "told of him on his deathbed by Jacopo d'Acqui", kind: "account" },
  },
  barsauma: {
    hello: "Rabban Bar Sauma, a monk from near Khanbaliq, on the road to Jerusalem. Markos and I welcome company.",
    again: "Friends from {place}! Markos remembered your names. I remembered your kindness.",
    road: ["Markos walks faster than I do now. The young always do.", "We set out for Jerusalem. God seems to have other plans."],
    fire: ["One day, God willing, I will tell kings in the far west about this road.", "We pray at every church along the way. There are more than you would think."],
    kindness: { give: "Here, a little cross of the Church of the East. For safe roads.", recall: "Do you still have the cross from {place}? Markos asks." },
    farewell: "{together}. Markos and I will pray for your road.",
    said: { text: "There were thirty thousand students in Paris, learning and writing every kind of wisdom.", source: "from the History of Rabban Sawma", kind: "history" },
  },
  ibnbattuta: {
    hello: "Ibn Battuta, a judge of Tangier, going wherever the road goes. You look like people who know a good meal.",
    again: "From {place}! Is it not wonderful? A road so wide, and still we meet again.",
    road: ["I have a rule: never take the same road twice if I can help it.", "Every sultan gives me a robe. I need another camel."],
    fire: ["I left home at twenty-one. My parents are long dead now. I think of them at fires like this.", "On the steppe I wore so many furs I had to be lifted onto my horse."],
    kindness: { give: "A cone of sugar from the last feast. A guest must never arrive empty-handed.", recall: "Was the sugar from {place} sweet enough for your tea?" },
    farewell: "{together}. I will tell it to the sultan in Fez, if he asks.",
    said: { text: "I set out alone, having neither fellow-traveller in whose company I might find cheer, nor caravan whose party I might join.", source: "Ibn Battuta, the Rihla", kind: "history" },
  },
  alexander: {
    hello: "I am Alexander. Do not kneel; my men do enough of that. Ride with us and tell me what lies east.",
    again: "You, from {place}! Bucephalus likes your camels. He likes almost no one.",
    road: ["Every river here wants a city beside it. I will found one and name it after myself.", "My men want to go home. I want to see what is over the next hill."],
    fire: ["I read Homer every night. Achilles had a friend to ride with. So should everyone.", "At Maracanda I did something I will regret all my life. Ride carefully with your temper."],
    kindness: { give: "Take this silver coin. My face is on it, so you will not forget me.", recall: "Do you still have the coin from {place}? Good. Show it to the next king you meet." },
    farewell: "{together}. You were braver than half my officers.",
    said: { text: "So many worlds, and I have not yet conquered one.", source: "told of him by Plutarch", kind: "account" },
  },
  stein: {
    hello: "Aurel Stein. Archaeologist. And this is Dash, who is in charge. Do mind your boots near him.",
    again: "From {place}, of course! Dash remembered you first. He always does.",
    road: ["Every mound of sand here could be a town. Every one.", "I lost toes in the Kunlun. Wrap your feet before the passes."],
    fire: ["There have been seven Dashes. Each one the best dog in Asia.", "A cave sealed for nine hundred years, full of books. I still dream of it."],
    kindness: { give: "A pottery shard from Niya. Two thousand years old, and now it is yours.", recall: "Is the shard from {place} still in one piece? Dash would like to know." },
    farewell: "{together}. I shall put you in a footnote. A long one.",
  },
  wangxuance: {
    hello: "Wang Xuance, envoy of the Tang, riding to India by the new road through Tibet. Join the escort.",
    again: "From {place}! You rode with us before. The escort counts you as one of us now.",
    road: ["The road through Nepal is steep, but it is ours now.", "The emperor wants to know how Indians make sugar. Every envoy has a task."],
    fire: ["They robbed my escort once. I came back with an army. I would rather come back with friends.", "At Kyirong I carved our names in the cliff. Yours could go under mine."],
    kindness: { give: "A cake of cane sugar from Magadha. The emperor need not know.", recall: "Did the sugar cake from {place} last the journey?" },
    farewell: "{together}. The road through the mountains is shorter in good company.",
  },
  wencheng: {
    hello: "I am Wencheng, going to Lhasa to marry its king. My people move slowly. Will you ride with us a while?",
    again: "From {place}! My attendants remember you. They say you sing better than the drivers.",
    road: ["The statue of the Buddha rides under its canopy. Even the horses walk softly near it.", "I bring seeds, books and craftsmen. And myself."],
    fire: ["I had a mirror that showed my home. At the pass I let it go.", "Butter tea is strange the first time. By the third bowl, you will like it."],
    kindness: { give: "Take these seeds from my mother's garden. They will grow anywhere you are happy.", recall: "Did the seeds from {place} grow?" },
    farewell: "{together}. In Lhasa they will light a lamp for you.",
    said: { text: "At the Sun and Moon Pass she threw down the mirror that showed her home, so she would stop looking back.", source: "Tibetan and Chinese legend", kind: "legend" },
  },
  yijing: {
    hello: "Yijing, a monk who came by sea. My legs are still learning the land again. Walk with me?",
    again: "Friends from {place}. You are on my list, the good list: those I met and who were well.",
    road: ["Two years of ships to get here. The land feels too still.", "At Nalanda the debates go on past midnight. Bring a lamp."],
    fire: ["I write the lives of monks who went to India before me. Many died on the way. I keep their names.", "On Sumatra I learned Sanskrit grammar. The teachers were strict and the fruit was excellent."],
    kindness: { give: "A palm-leaf page of grammar, copied in my own hand. Study it slowly.", recall: "Have you learned the grammar from {place} yet? Slowly, slowly." },
    farewell: "{together}. I will write your caravan into my notes. On the good list.",
  },
};

// What the party says back. {name} is the traveller's name.
const REPLY = {
  hello: ["Well met! Ride with us as long as you like.", "An honour. There is room by our fire.", "Welcome! We were hoping for company."],
  said: ["We will remember that.", "Is that really what happened?", "Someone should write that down."],
  again: ["{name}! We hoped we would meet again.", "We remember. How could we not?", "Our road is better for seeing you again."],
  road: ["Tell us more.", "We are listening.", "Go on, we have time."],
  kindness: ["You are too kind.", "We will keep it all the way home.", "Thank you, truly."],
  gift: ["We will keep it safe, all the way home.", "This will hang where everyone can see it.", "We have nothing so fine to give back. Only thanks."],
  farewell: ["Safe roads, {name}.", "Until the road brings us together again.", "Go well, friend."],
};

const pick = (list, h) => list[h % list.length];
const fill = (text, v) => text.replace(/\{(\w+)\}/g, (_, k) => v[k] ?? "");
const nameOf = (id) => PLACE[id]?.name ?? id;
const quoted = (s) => `“${s.text}”`;

// Where a route is at d: the road under it, and how far along that road in the road's own direction.
export function onRoad(route, d) {
  const k = d * route.km, g = route.segs.find((q) => k >= q.k0 - 1e-6 && k <= q.k1 + 1e-6) ?? route.segs.at(-1);
  if (!g) return null;
  return { edge: g.edge, off: Math.max(0, Math.min(EDGES[g.edge].km, g.rev ? g.k1 - k : k - g.k0)) };
}

// How far apart two points of the roads are, along them: on one road, or on two that meet. Further is Infinity.
export function apart(p, q) {
  if (!p || !q) return Infinity;
  if (p.edge === q.edge) return Math.abs(p.off - q.off);
  const a = EDGES[p.edge], b = EDGES[q.edge];
  for (const n of [a.a, a.b]) if (n === b.a || n === b.b) return (n === a.a ? p.off : a.km - p.off) + (n === b.a ? q.off : b.km - q.off);
  return Infinity;
}

const FRESH = { meetings: [], km: 0, kindness: null, gift: null, heard: [] };
const memoryOf = (l, key) => (l.companions ??= {})[key] ??= { meetings: [], km: 0, kindness: null, gift: null, heard: [] };
// The other expedition this journey of the traveller rides with, if any. Whoever they joined first keeps them.
const heldBy = (l, e, key, slot, since = Infinity) => Object.values(l.expeditions ?? {}).find((o) => o !== e && o.companion?.key === key
  && o.companion.slot === slot && (o.companion.since < since || (o.companion.since === since && o.id < e.id)));
const thousands = (n) => String(Math.round(n)).replace(/\B(?=(\d{3})+$)/g, ",");
const together = (c, km) => (km < 20 ? `We shared a fire at ${c.placeName}` : `${thousands(km)} km together from ${c.placeName}`);

// Moves an expedition's companionship on to now. `trip` is where the party is (expedition.js tripOf), `place` the place
// nearest it. Returns news: { kind: "joined" | "kindness" | "gift" | "parted", key, place, ... }.
export function accompany(l, e, trip, visits, now, place) {
  const here = onRoad(routeOf(trip.path), trip.d), news = [];
  const c = e.companion;
  if (c) {
    const v = visits.find((x) => x.who.key === c.key && x.slot === c.slot);
    const gap = v && !heldBy(l, e, c.key, c.slot, c.since) ? apart(here, onRoad(v.route, v.d)) : Infinity, mem = memoryOf(l, c.key);
    c.km = Math.max(0, e.km - c.k0);
    if (gap <= PART) {
      if (!mem.kindness && now - c.since >= KINDNESS_AT) {
        mem.kindness = { at: now, place: c.place, expedition: e.id };
        news.push({ kind: "kindness", key: c.key, place: c.place });
      }
      if (!mem.gift && now - c.since >= GIFT_AT && (c.n > 0 || now - c.since >= 8 * MIN)) {
        mem.gift = { at: now, place: c.place, expedition: e.id, item: KEEPSAKES[c.key].gift };
        news.push({ kind: "gift", key: c.key, place: c.place, item: mem.gift.item });
      }
      return news;
    }
    mem.meetings.push({ at: c.since, until: now, place: c.place, to: place, km: Math.round(c.km), expedition: e.id });
    mem.km += c.km;
    e.parted = { key: c.key, slot: c.slot, at: now, place, km: Math.round(c.km), from: c.place };
    e.companion = null;
    news.push({ kind: "parted", key: c.key, place, km: Math.round(c.km), from: c.place });
  }
  let best = null;
  for (const v of visits) {
    if (e.parted?.slot === v.slot && e.parted.key === v.who.key || heldBy(l, e, v.who.key, v.slot)) continue;
    const gap = apart(here, onRoad(v.route, v.d));
    if (gap <= REACH && (!best || gap < best.gap)) best = { v, gap };
  }
  if (best) {
    const mem = memoryOf(l, best.v.who.key), told = mem.meetings.length % best.v.who.tales.length;
    if (mem.meetings.length >= 2 && !mem.heard.includes(told)) mem.heard.push(told);
    e.companion = { key: best.v.who.key, slot: best.v.slot, since: now, place, placeName: nameOf(place), k0: e.km, km: 0, n: mem.meetings.length };
    news.push({ kind: "joined", key: best.v.who.key, place, again: mem.meetings.length > 0 });
  }
  return news;
}

// The greeting when a traveller falls in with the party: an introduction the first time, then recognition, and from
// the third meeting a tale. [speaker, text, said?] with speaker "famous" or "party".
function greeting(c, mem, who) {
  const w = WORDS[c.key], h = hash(`${c.key}:${c.since}`), last = mem.meetings.at(-1), name = who.name;
  if (!last) {
    return [["famous", w.hello], ["party", pick(REPLY.hello, h)],
      w.said ? ["famous", quoted(w.said), true] : ["famous", w.road[0]], ["party", w.said ? pick(REPLY.said, h >>> 3) : pick(REPLY.road, h >>> 3)]];
  }
  const tale = mem.meetings.length >= 2 ? `Have I told you this? ${who.tales[mem.meetings.length % who.tales.length].split(". ")[0]}.` : null;
  return [["famous", fill(w.again, { place: nameOf(last.place) })], ["party", fill(pick(REPLY.again, h), { name })],
    ["famous", tale ?? (mem.kindness ? fill(w.kindness.recall, { place: nameOf(mem.kindness.place) }) : w.road[h % w.road.length])],
    ["party", pick(REPLY.road, h >>> 5)]];
}

// What is being said between a party and its companion now, worked out from when they met, so every copy agrees:
// the greeting, then an exchange every CHAT (a kindness, a keepsake, then talk of the road or, at camp, by the fire),
// and the farewell after they part. Returns [[speaker, text, said?]] for the line being spoken, speaker as greeting().
export function conversation(l, e, who, now, camped) {
  const c = e.companion;
  if (c && who?.key === c.key) {
    const mem = l.companions?.[c.key] ?? FRESH, w = WORDS[c.key], t = Math.max(0, now - c.since), opening = greeting(c, mem, who);
    const i = Math.floor(t / LINE);
    if (i < opening.length) return [opening[i]];
    const k = Math.floor((t - opening.length * LINE) / CHAT), at = (t - opening.length * LINE) % CHAT, h = hash(`${c.key}:${c.since}:${k}`);
    let pair;
    if (k === 0 && mem.kindness?.at >= c.since) pair = [["famous", w.kindness.give], ["party", pick(REPLY.kindness, h)]];
    else if (k === 1 && mem.gift?.at >= c.since) pair = [["famous", `Before I forget: ${mem.gift.item}. For you.`], ["party", pick(REPLY.gift, h)]];
    else pair = [["famous", pick(camped ? w.fire : w.road, h)], ["party", pick(REPLY.road, h >>> 4)]];
    const j = Math.floor(at / LINE);
    return j < pair.length ? [pair[j]] : [];
  }
  const p = e.parted;
  if (p && who?.key === p.key && now >= p.at && now - p.at < FAREWELL) {
    const w = WORDS[p.key], line = fill(w.farewell, { together: together({ placeName: nameOf(p.from) }, p.km) });
    return [Math.floor((now - p.at) / LINE) % 2 ? ["party", fill(pick(REPLY.farewell, hash(p.key + p.at)), { name: who.name })] : ["famous", line]];
  }
  return [];
}

// Every line a traveller is recorded or told to have said, with its source, for the Book of Roads.
export const SAID = Object.fromEntries(Object.entries(WORDS).filter(([, w]) => w.said).map(([k, w]) => [k, w.said]));
