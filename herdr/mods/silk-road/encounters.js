// Meetings on the road and what travellers say. Two caravans that pass greet each other in the local tongue and trade,
// a traveller of history gives a keepsake, and every caravan now and then says what it makes of the road.
import { LANDMARKS, HERDS, PLACES } from "./scene.js";
import { amend, altOf, camped, fresh, innAt, nameOf, stopAt, troubleOf, stormAt, routeFor, placeOf as posOf } from "./journey.js";
import { CLASSIC_ROUTE, along, stopAt as stopOn } from "./routes.js";
import { visitsAt } from "./famous.js";
import { happenings } from "./festivals.js";
import { seasonOn, today } from "./calendar.js";

const SEC = 1000, MIN = 60000;
// One line of a conversation shows this long, then the other speaker answers.
const LINE = 7 * SEC;
// Two caravans this close on the map, in map pixels, meet; the same two meet again no sooner than AGAIN.
const NEAR = 10, AGAIN = 45 * MIN;
// A caravan stops to talk with the people of the road at most this often, and with the same caravan or herd less often.
const CHAT = 90 * SEC, AGAIN_LOCAL = 30 * MIN, INN_CHAT = 20 * MIN;
// Each caravan speaks for SAY out of every MUSE, most of the time; the traveller of history a little more often.
const MUSE = 140 * SEC, FAMOUS_MUSE = 100 * SEC, SAY = 9 * SEC;

export function hash(s) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}
const pick = (list, h) => list[h % list.length];
const fill = (text, words) => text.replace(/\{(\w+)\}/g, (_m, k) => words[k]);

// ---------- where you are: the land a stretch of road runs through, from the stop it begins at ----------

// The land a caravan is in: that of the nearest place on its way. A merchant who is not yours rides the classic road.
const landAt = (trip) => stopAt(trip).place?.land ?? "china";
const landOn = (d) => stopOn(CLASSIC_ROUTE, d).place?.land ?? "china";
const near = (p, q, reach) => Math.hypot(p.x - q.x, p.y - q.y) < reach;

// The last place a caravan passed on this trip.
function behind(trip) {
  const r = routeFor(trip), d = trip?.d ?? 0;
  return r.stops.filter((s) => s.d <= d + 1e-9).at(-1) ?? r.stops[0];
}

// What a place trades: the road's own lists for the classic stops, the place's card for the rest.
const BY_NAME = Object.fromEntries(PLACES.map((p) => [p.name, p]));
const goodsOf = (name) => GOODS[name] ?? (BY_NAME[name]?.goods && !/^(Nothing|Once)/.test(BY_NAME[name].goods)
  ? BY_NAME[name].goods.toLowerCase().split(/, | and /) : ["salt", "wool", "dried fruit"]);

// ---------- greetings: a hello and its answer, as they are said in each land ----------

const GREET = {
  china: [["Ni hao!", "Ni hao! Yi lu ping an: peace all the way!"], ["Chi le ma? Have you eaten?", "Not since Lanzhou! You?"],
    ["Yi lu ping an!", "And to you. Mind the tax men at the gate."], ["Ni hao! Where are you bound?", "West, like everyone with silk."]],
  gobi: [["Ni hao! Water ahead?", "Two days to the next well. Ping an!"], ["Yi lu ping an!", "Ping an! The dunes sang all night."],
    ["Ni hao, stranger!", "Ni hao! Past the gate, we're all strangers."]],
  tarim: [["Yaxshimusiz? Are you well?", "Yaxshi! Well, and thirsty."], ["Assalamu aleykum!", "Wa aleykum assalam! Sand in everything."],
    ["Yaxshimusiz!", "Yaxshi, yaxshi! The Kashgar market is busy."], ["Ni hao! Or salam?", "Both! It's that kind of road."]],
  pamir: [["Salom!", "Salom! Rohi safed: a white road to you!"], ["Rohi safed!", "And to you. The pass is clear, just."],
    ["Salom! Cold enough?", "My yak says yes."]],
  gandhara: [["Namaste!", "Namaste! The stupas are lovely this season."], ["Staray ma shay! May you not be tired!", "Khwar ma shay! May you never be poor!"],
    ["Svasti! Blessings!", "Svasti! And a safe Khyber to you."], ["Namaste! Spices?", "Always. Namaste!"]],
  bactria: [["Khasta nabashi! May you not be tired!", "Zinda bashi! May you live long!"], ["Salaam alaikum!", "Wa alaikum salaam! The Hindu Kush is wild today."],
    ["Staray ma shay!", "Khwar ma shay! Watch the passes."]],
  sogdiana: [["Assalomu alaykum!", "Vaalaykum assalom! Yo'lingiz bo'lsin: may your road be good!"], ["Yo'lingiz bo'lsin!", "Rahmat! Samarkand's bazaar is wild."],
    ["Peace to you, friend!", "And to you. Spoken like a Sogdian: what are you selling?"]],
  persia: [["Dorud!", "Dorud! Safar bekheyr: a good journey!"], ["Khaste nabashid!", "Salamat bashid! Stay well!"],
    ["Salaam!", "Salaam! The next caravanserai has good bread."], ["Safar bekheyr!", "Merci, merci. Watch the Zagros."]],
  mesopotamia: [["As-salamu alaykum!", "Wa alaykum as-salam! Hot enough?"], ["Shlama! Peace!", "Shlama! The Tigris is high."],
    ["Marhaba!", "Marhaba! Ahlan wa sahlan: you are among family!"]],
  syria: [["Marhaba!", "Marhaba! Zenobia sends her regards."], ["Shlama!", "Shlama! Mind the Palmyra tax post."],
    ["As-salamu alaykum!", "Wa alaykum as-salam! The coast is close."]],
  anatolia: [["Chaire!", "Chaire! Rejoice, friend!"], ["Kolay gelsin! May your work be easy!", "Sag ol! And yours!"],
    ["Hayirli yolculuklar! Good travels!", "Sag ol! The caravanserai at Konya has room."]],
  rome: [["Chaire! Welcome to the City!", "Chaire! Is that the dome? It's enormous!"], ["Salve!", "Salve! Vale, and safe seas!"],
    ["Chairete! Rejoice!", "Rejoice? My feet disagree. Chaire!"]],
};

// ---------- trade: what each stop sends down the road, and how the bargain goes ----------

const GOODS = {
  "Chang'an": ["silk", "porcelain", "tea", "lacquerware", "rhubarb"], Tianshui: ["lacquerware", "millet"], Lanzhou: ["wool", "rhubarb"],
  Wuwei: ["grape wine", "horses"], Zhangye: ["medicinal herbs", "rhubarb"], Jiayuguan: ["felt boots", "dried meat"],
  Dunhuang: ["dried apricots", "copied sutras"], Hami: ["Hami melons", "raisins"], Turpan: ["raisins", "cotton", "grape wine"],
  Kucha: ["copper", "felt", "iron"], Aksu: ["walnuts", "cotton"], Kashgar: ["jade", "carpets", "melons"], Tashkurgan: ["yak wool", "salt"],
  Gilgit: ["salt", "gold dust", "apricots"], Taxila: ["cotton", "spices", "indigo", "gems"], Peshawar: ["spices", "cloth"],
  "Khyber Pass": ["dried fruit", "lapis lazuli"], Kabul: ["dried fruit", "lapis lazuli"], Bamiyan: ["prayer beads", "felt"],
  Balkh: ["lapis lazuli", "camel wool"], Samarkand: ["paper", "glassware", "textiles"], Bukhara: ["carpets", "cotton", "books"],
  Merv: ["cotton", "steel"], Nishapur: ["turquoise", "ceramics"], Rayy: ["silver", "pistachios", "saffron"], Hamadan: ["leather", "carpets"],
  Ctesiphon: ["pearls", "brocade", "silver plate"], "Dura-Europos": ["dates", "wine"], Palmyra: ["incense", "purple dye"],
  Antioch: ["glass", "purple dye", "olive oil"], Tarsus: ["linen", "olive oil"], Konya: ["carpets", "wool"], Nicaea: ["tiles", "olives"],
  Constantinople: ["gold coins", "glassware", "silk cloth"],
};
const OFFERS = ["{mine} from {from} for your {theirs}?", "Fancy some {mine}? I could use {theirs}.", "I'll swap {mine} for {theirs}. Best price on the road.",
  "{theirs}! I've looked for that since {from}. Take my {mine}.", "My {mine} for your {theirs}, and the news of the road?",
  "One bale of {mine}, one bale of {theirs}. Fair?", "Is that {theirs}? I have {mine}, fresh from {from}.",
  "Trade you {mine} for {theirs}. My camel's tired of carrying it."];
const ANSWERS = ["Done! Mind the road ahead.", "Deal. Watch the tax men at the next gate.", "Throw in a melon and it's yours. Fine, no melon.",
  "Done. The well at the next stop is sweet.", "Fair enough. Safe road!", "Two bales and it's a deal. Fine, one.",
  "Agreed. Tell nobody what I paid.", "Done, if you tell me where the bandits are.", "Deal! Sogdians would have charged double.",
  "Done. May your camel never sit down in a river."];

// ---------- the travellers of history: what each says, and the keepsake each gives once ----------

export const KEEPSAKES = {
  zhangqian: { gift: "a pouch of grape seeds from Ferghana", quotes: ["Ten years the Xiongnu held me. I kept the emperor's staff all the same.",
    "In Bactria I found bamboo from Sichuan for sale. The world is bigger than the court thinks.", "Have you seen the horses of Ferghana? They sweat blood, they say.",
    "A hundred of us set out. Two came home. Pack well."] },
  ganying: { gift: "a shell from the shore of the Western Sea", quotes: ["The sailors said the crossing takes three months, or two years. I turned back.",
    "They say a sea out west makes men die of homesickness. I chose to live.", "Rome has four hundred walled towns, I hear. I never saw one."] },
  faxian: { gift: "a palm-leaf copy of the monks' rule book", quotes: ["Out there, the only signposts are the bones of the dead.",
    "No bird in the sky, no beast on the ground. Just the road.", "I set out at sixty. You have no excuse.", "In those mountains there is snow in winter and summer alike."] },
  kumarajiva: { gift: "a translator's brush", quotes: ["If my translations are true, my tongue will not burn.", "Seventeen years held in Wuwei. I learned Chinese. Perfectly.",
    "An army marched down this road to fetch me. I prefer walking."] },
  xuanzang: { gift: "a water skin, with a stopper that holds", quotes: ["I would rather die going west than live by turning east.",
    "Four nights and five days without water. My old horse found the spring.", "The Buddhas of Bamiyan shine with gold. Go and see.",
    "I left without the emperor's leave. I came home with 657 books."] },
  silkmonks: { gift: "a hollow walking cane", quotes: ["Silk comes from worms, not trees. Don't tell anyone.", "Nice cane? Don't shake it.",
    "The emperor Justinian pays well for secrets. Very well."] },
  silkprincess: { gift: "a silkworm cocoon", quotes: ["No guard dares search a princess's headdress.", "My dowry is in my hair. All of it.",
    "Khotan wanted silk. I brought the whole secret."] },
  miwnay: { gift: "a letter, sealed and very cross", quotes: ["Tell my husband I'd rather be wife to a dog or a pig than to him!",
    "Three years stranded in Dunhuang. Nobody sends money.", "If you pass Samarkand, ask about a merchant called Nanai-dhat. Then tell him off."] },
  duhuan: { gift: "a sheet of paper from Samarkand", quotes: ["Captured at Talas, and I wrote it all down.", "In Kufa I met Chinese weavers and painters. Small world, long road.",
    "Twelve years away. My notes are better than my luck."] },
  marcopolo: { gift: "the Great Khan's golden paiza", quotes: ["I have not told half of what I saw.", "In Cathay they pay with paper money! You won't believe me.",
    "In this desert, spirits call travellers by name. Keep close.", "They call me Il Milione. I can't think why."] },
  barsauma: { gift: "a small cross of the Church of the East", quotes: ["I gave the King of England communion. True story.",
    "Rome, Paris, Gascony. Not bad for a monk from Khanbaliq.", "The kings of the West listen politely, then do nothing."] },
  ibnbattuta: { gift: "a robe of honour", quotes: ["I set out alone, swayed by an overmastering impulse.", "My rule: never travel the same road twice, if I can help it.",
    "The Hindu Kush means 'killer of Indians', they told me. Wrap up.", "Every sultan gives me a robe. I need a bigger camel."] },
  alexander: { gift: "a silver coin with his face on it", quotes: ["Is there a city here yet? Let's call it Alexandria.",
    "I married Roxana in Bactria. Best decision of the campaign.", "My men want to go home. I want to see what's next."] },
  stein: { gift: "a printed page of the Diamond Sutra, dated 868", quotes: ["Have you met Dash? There have been seven of him.",
    "A cave sealed for nine hundred years, full of books. Imagine!", "I left a few toes in the Kunlun. Wrap your feet."] },
  wangxuance: { gift: "a cake of cane sugar from Magadha", quotes: ["They robbed my escort. So I borrowed an army.",
    "Through Tibet and Nepal: the new road to India. Mind the snow at Kyirong.", "Have you tasted Indian sugar? The emperor wants the recipe."] },
  wencheng: { gift: "a pouch of seeds from the gardens of Chang'an", quotes: ["Lhasa is far, but the king rode out to meet me.",
    "I am bringing the Buddha to Tibet. He is heavy. Very heavy.", "At the pass I stopped looking back. You should too."] },
  yijing: { gift: "a palm-leaf page of Sanskrit grammar", quotes: ["I came by sea. Two years on ships, and I would do it again.",
    "Ten years at Nalanda, and still the debates go on past midnight.", "Many set out for India. I write down the names of those who never came home."] },
};
const AWE = ["Wait. THE {name}?", "Can I put you in my journal?", "My camel is starstruck.", "Any tips for the road ahead?",
  "Is it true, what they say about you?", "Honoured! Truly. Mind the vultures.", "Nobody at the caravanserai will believe this.",
  "Could you sign my saddlebag?", "You're taller in the stories.", "I've heard about you since Chang'an!"];
const GIVE = ["Take this: {gift}.", "For your road: {gift}.", "Keep this, traveller: {gift}.", "Something to remember me by: {gift}."];
const THANKS = ["I'll treasure it!", "Into the saddlebag. Carefully.", "The chronicle must hear of this!", "Thank you! Safe road, master."];

// ---------- what a caravan says to itself on the road ----------

const ALONG = {
  china: ["Chang'an has a million people. Half of them owe me money.", "The Hexi Corridor: mountains left, desert right, tax man ahead.",
    "Silk out, horses in. That's the whole Han trade plan.", "Every gate wants a travel pass. I have seventeen.",
    "Pack the porcelain on top. On TOP.", "Wuwei gave us the Flying Horse bronze. Mine prefers walking.",
    "The Yellow River carries so much mud you could farm it.", "Zhangye's hills are striped like a merchant's best silk.",
    "Kumarajiva waited seventeen years in Wuwei. I can wait for lunch.", "Rhubarb: the Persians pay a fortune. Don't ask me why."],
  gobi: ["Past the Jiayuguan gate. Officially: not China. Unofficially: sand.", "Throw a stone at the wall: if it chirps back, you'll come home. It chirped!",
    "Dunhuang: a thousand caves of Buddhas, not one with shade for camels.", "The dunes here sing. Nobody asked for an encore.",
    "Crescent Lake has never dried up. My water skin did, in two days.", "Hami melons: worth the whole trip. Almost.",
    "Faxian said: no bird above, no beast below. Not even a snack.", "Gobi means desert. So this is the Desert Desert."],
  tarim: ["Taklamakan: 'go in and you won't come out.' We're skirting it. Firmly.", "Turpan lies below sea level. So does morale in this heat.",
    "The Flaming Mountains look hot. They ARE hot.", "Turpan's karez canals run underground for miles. Show-offs.",
    "Marco Polo said desert spirits call you by name. Did someone just say mine?", "Kucha's musicians were the pop stars of Chang'an.",
    "Old camels smell a sandstorm coming. Mine's just sulking.", "Two roads round the Taklamakan. We took the one with fewer ghosts.",
    "Kashgar's market: everything from melons to donkeys. I came for the melons."],
  pamir: ["They call this the Roof of the World. My knees call it something else.", "Xuanzang called these the Onion Mountains. They make me cry too.",
    "Faxian crossed these gorges on rope bridges. I'm not looking down.", "Tashkurgan means stone fortress. Still not warm.",
    "Yak butter tea: an acquired taste. I'm acquiring it.", "The Indus gorge: one wrong step and you reach India early.",
    "Even the yaks are out of breath up here."],
  gandhara: ["Greek faces on Buddha statues. Gandhara mixes everything.", "Taxila: monks, students, very old libraries. Shh.",
    "Every army bound for India seems to use this pass. Let's hurry.", "Kanishka's stupa at Peshawar was the tallest thing for miles.",
    "Spices, indigo, cotton. My saddlebags smell like a kitchen.", "Faxian walked here at sixty-five. I'm complaining at forty km."],
  bactria: ["Ibn Battuta said Hindu Kush means 'killer of Indians', for the cold. Scarf on.", "Xuanzang saw the Bamiyan Buddhas shining with gold. Look!",
    "Balkh: the Arabs called it the mother of cities.", "Lapis from Badakhshan: Egypt's pharaohs paid fortunes for this blue.",
    "Rumi was born in Balkh. Then he left too. Everyone leaves.", "Alexander married Roxana around here. I'd settle for dinner."],
  sogdiana: ["Sogdians put honey on a baby's lips to speak sweetly, and glue in its hand so coins stick.", "Samarkand paper: lighter than silk, cheaper than parchment.",
    "The Sogdians speak every language on the road. Mostly money.", "Bukhara's minaret: even Genghis Khan bowed to it.",
    "Zarafshan means 'gold spreader'. I'm keeping an eye on the riverbed.", "Samarkand's bazaar: if it exists, it's for sale. If not, ask tomorrow.",
    "Ulugh Beg measured the year to within a minute. I can't measure a day's ride."],
  persia: ["Merv was one of the biggest cities on earth. Then the Mongols visited.", "A caravanserai every day's ride. Persian planning at its finest.",
    "Omar Khayyam was from Nishapur. A jug of wine, a loaf of bread, and a camel.", "Herodotus: neither snow nor rain stops a Persian courier. Or me.",
    "Pistachios: one for the road, one for the camel, three for me.", "Wind towers on every roof: air conditioning, two thousand years early.",
    "Hamadan was Ecbatana, the kings' summer capital. Still cool.", "Polo began in Persia. My horse would like a word."],
  mesopotamia: ["The Taq Kasra: one of the biggest brick arches ever built. Neck ache.", "Tigris and Euphrates: two rivers, one very old civilisation, no shade.",
    "Writing was invented around here. So were tax receipts.", "Guffas on the Tigris: round boats that go everywhere, mostly in circles.",
    "Dura-Europos: a temple, a church and a synagogue on one street. Busy town.", "Date palms: a hundred uses, and every one tastes of dates."],
  syria: ["Palmyra's tax law is carved in stone. Literally. 137 CE.", "Queen Zenobia took on Rome. Bold. Rome won.",
    "Antioch had street lamps at night. Fancy.", "Purple dye: thousands of sea snails for one robe. Don't spill it.",
    "Antioch: where followers of Jesus were first called Christians.", "The desert ends soon. I can smell the sea. Or the dye works."],
  anatolia: ["Cleopatra sailed into Tarsus on a golden barge to meet Mark Antony. Show-off.",
    "Seljuk caravanserais: three nights free, by order of the sultan.", "Cappadocia: people live in rock chimneys and underground cities.",
    "The Cilician Gates: a pass so narrow, armies queue.", "Nicaea: where the bishops wrote the Creed. And argued about it.",
    "Konya: Rumi's town. Whirl, don't worry.", "Nearly there. These hills are the last ones. Probably."],
  rome: ["Hagia Sophia's dome looks hung from heaven on a golden chain. Procopius said so.", "Walls that held for a thousand years. Impressive. Tiring to walk past.",
    "Rome paid for silk in gold. Pliny moaned: a hundred million sesterces a year.", "Tiberius banned men from wearing silk. It didn't work.",
    "The Bosphorus: Europe on one side, Asia on the other, me in the middle."],
};
const ON_THE_ROAD = ["The dogs bark, but the caravan moves on.", "A journey of a thousand li begins with a single step. I'm on step four million.",
  "Trust in God, but tie your camel.", "The camel never sees its own hump.", "One step, then another. That's the whole secret.",
  "Every bale on this camel is somebody's deadline.", "Silk weighs nothing. Somehow the bags weigh everything.",
  "Who packed the porcelain under the iron? Who?", "Riding west: sun in my eyes every afternoon. Every. Afternoon.",
  "My camel just drank a hundred litres. Show-off.", "A camel walks forty km a day. Mine heard that and slowed down.",
  "Inventory: silk, spices, three strong opinions about the weather.", "Note for the journal: still walking.",
  "Good road, hard work, stubborn camel. Two out of three.", "If anyone asks, this was the plan all along.",
  "Tests pass, camels march.", "Another bug in the saddlebag. Squashed.", "Merging into traffic. Traffic is one goat.",
  "Ship it! Wait, wrong kind of ship.", "Nobody ever said this road was too short.", "A caravanserai every day. Some days are longer.",
  "The road is paid for in footsteps and patience.", "Heavy things: silk by the camel-load, my eyelids.",
  "Trade, walk, trade again. Repeat for 11,000 km.", "The camel bells keep time. Ding. Ding. Ding.",
  "Hardly anyone walked the whole Silk Road. Except, apparently, me.", "Silk changed hands a dozen times on this road. I'm hand number nine.",
  "Somewhere a Roman is waiting for this silk. Patience, Rome.", "Sun up, boots on, road west.",
  "If the road had a complaints desk, the queue would be all camels.", "Counted my steps. Lost count. Started again.",
  "Refactoring the load: heavy bales low, porcelain high.", "Work, walk, repeat. The camel has stopped asking why.",
  "Halfway is the hardest part. So is the start. And the end.", "The map in Chang'an says 'here be dragons'. Typical."];
const NIGHT = ["Marching by night, like every sensible desert caravan.", "The stars are the only map that never needs updating.",
  "Night shift. The moon is my lamp, the camel my alarm clock.", "North Star on my right, Constantinople ahead.",
  "Moonlit march. Even the scorpions are asleep. I hope."];
const SEASONS = {
  winter: ["Snow on the road. The camels don't mind. I mind.", "A frozen river makes the best bridge. Mostly.",
    "Two felt blankets, one fur hat, no warmth at all.", "Winter: the season of 'just one more caravanserai'."],
  spring: ["Spring! The steppe is green and the horses are smug.", "Apricots in blossom. Nowruz is near, or just past.",
    "Snowmelt in the rivers: the fords are deep. Choose wisely."],
  summer: ["Summer in the desert: march by night, bake by day.", "Hot enough to bake bread on the camel's back.",
    "The melons are ripe. The road can wait five minutes."],
  autumn: ["Grapes in, raisins drying, caravans racing the snow to the passes.", "The poplars have turned gold. I wish the profits had."],
};
const HIGH = ["Thin air. Every step costs double.", "Above the clouds, below the yaks.", "Headache, short breath, glorious view.",
  "Faxian warned of snow up here in summer. He wasn't joking."];
const HOMEWARD = ["Heading home: lighter pack, heavier purse.", "Constantinople was lovely. Chang'an is home.",
  "Every step east is a step nearer a proper bed.", "Going back the way I came. Ibn Battuta would disapprove.",
  "Bringing home glass, silver, and stories nobody will believe."];
const SETTING_OUT = ["First day out. Still optimistic.", "Chang'an behind me, 11,000 km ahead. Fine. Totally fine.",
  "Waved goodbye at the West Gate. Very dramatic.", "Fresh camel, fresh boots, fresh doubts."];
const PACK = ["{n} behind me. At last, someone else carries the bags.", "My pack train is longer than my patience.",
  "Helpers! Keep up, and don't eat the cargo.", "A caravan of {n} and one of me. Leadership!"];
const BLOCKED = ["Broken wheel. Waiting for your word.", "Halted. One word from you and we roll.", "The wheel's off. I'll just stand here.",
  "Need a decision. The camel is getting ideas.", "Stuck. Please advise. Politely urgent.", "'Patience is the key to relief,' they say. Key, please.",
  "Waiting. Even the Silk Road has a review queue.", "Any time now. No pressure. Some pressure.", "Have you seen my human? Busy, about this tall?",
  "Wheel says no. Your word says yes?", "I've counted every grain of sand here. Twice.", "The camel has started a journal. It's about you.",
  "Still here. Still waiting. Still charming.", "A merchant just passed and asked if I live here now.", "Holding position. Holding breath. Holding the camel.",
  "Xuanzang went five days without water. I can go five minutes without an answer. Barely.", "Your word, and we're off like a Ferghana horse.",
  "Sitting by the road like a milestone. A very patient milestone.", "Is it a yes? A no? A 'let me think'? I'll take any of them."];
const VULTURES = ["Those vultures are getting ideas.", "Vultures circling. I'm fine. Totally fine.", "Shoo! I'm not lunch. I'm waiting.",
  "The vultures are better at waiting than I am."];
const SANDSTORM = ["Sandstorm! Old camels bury their noses. So do I.", "Can't see the road. Can hear the vultures laughing.",
  "Your word, please, before I become a dune."];
const SNOWSTORM = ["Snowstorm. My beard is now a glacier.", "Can't feel my toes. Stein lost a few up here. Your word, please!",
  "White everywhere. Is that you? Hello? Your word?"];
const DONE = ["Work done. Tea on.", "Bales unloaded, boots off.", "Made camp. Counting coins, then stars.", "Job finished. I told the camel it was teamwork.",
  "Done for now. The road will still be there tomorrow.", "A good day's trade. Pass the dates.", "Finished! Someone tell the chronicle.",
  "Fire lit, work done, story time.", "Rest is part of the road too.", "Mission complete. Requesting dumplings.",
  "Delivered. The camel wants a raise.", "All bales accounted for. One melon missing. No comment.", "Wrote it all down for the chronicle. Twice, neatly.",
  "Finished early. Don't tell anyone, they'll expect it again.", "Sold everything. Bought dates. Ate the dates.", "Work done. Boots drying, feet complaining.",
  "The job is done and the stars are out. Fair trade.", "Polishing my compass. It points to bed.", "Done! A Sogdian would have charged extra for that.",
  "Camp made, goods safe, camel asleep standing up. Show-off."];
const IDLE = ["Resting by the fire. Wake me for the next job.", "Idle hands, happy camel.", "Waiting for orders. Practising my camel whisper.",
  "Nothing to do. Suspicious.", "The tent is cosy. The camel snores.", "Tea number four.", "Ready when you are.", "I could ride, or I could nap. Napping.",
  "Mending a saddle. It wasn't broken. I'm thorough.", "Teaching the camel to count. We're at two.", "Listening to traders lie about their prices. Relaxing.",
  "Resting. Not lazy. Resting. There's a difference.", "Sharpened my knife, darned my socks, out of chores.", "Watching the road. The road is watching back.",
  "Playing dice with a Sogdian. Losing, obviously.", "If you need me, I'm under this tree.", "The kettle's on. Say the word and I'll saddle up.",
  "Writing a letter home. Mostly about the food.", "A day off on the Silk Road: very rare, very sandy."];
const LODGED = ["A caravanserai: four walls, one well, a hundred camels, no quiet.", "Free lodging for three nights. I'm testing that.",
  "The innkeeper says the bread is fresh. The innkeeper says many things.", "Swapping rumours in the courtyard. Best news on the road.",
  "Roof, walls, a gate locked at night. Luxury.", "Shared a pot of tea with a Persian, an Armenian and a monk. Great stories.",
  "The courtyard smells of camels and saffron. Home, almost.", "Someone in the next room is snoring in three languages.",
  "The well here is the deepest on the road, they say. They say a lot.", "The innkeeper keeps our goods behind a locked gate. Sleeping well."];
const NIGHT_CAMP = ["The fire crackles, the camels grumble, the stars are out.", "Telling ghost stories of the Taklamakan. The camel left.",
  "The moon is up. Counting the stars instead of the coins.", "Someone's playing a lute by the fire. Kucha style.",
  "Wolves howling far off. Fire a bit bigger, please.", "Night watch. Me, the fire, and an owl with opinions."];

// ---------- the people of the road ----------

// Caravans that are not agents, travelling part of the road: d range, direction, ms per trip, start offset, animals in the train.
export const NPCS = [
  { kind: "camel", from: 0.02, to: 0.2, dir: 1, period: 220000, phase: 0.1, train: 3 },
  { kind: "horse", from: 0.12, to: 0.34, dir: -1, period: 180000, phase: 0.5, train: 1 },
  { kind: "camel", from: 0.28, to: 0.46, dir: 1, period: 240000, phase: 0.3, train: 2 },
  { kind: "monk", from: 0.4, to: 0.52, dir: 1, period: 260000, phase: 0.7, train: 1 },
  { kind: "camel", from: 0.5, to: 0.7, dir: -1, period: 230000, phase: 0.2, train: 3 },
  { kind: "horse", from: 0.6, to: 0.8, dir: 1, period: 170000, phase: 0.6, train: 2 },
  { kind: "camel", from: 0.76, to: 0.95, dir: -1, period: 250000, phase: 0.4, train: 2 },
  { kind: "horse", from: 0.86, to: 0.99, dir: 1, period: 150000, phase: 0.9, train: 1 },
];
// Where one of them is now on the road, and how far through its trip.
export function npcAt(n, now) {
  const cyc = now / n.period + n.phase, lap = Math.floor(cyc), t = cyc - lap;
  return { d: n.dir > 0 ? n.from + (n.to - n.from) * t : n.to - (n.to - n.from) * t, t, lap };
}
// Flocks and herds grazing on the map: kind, x, y.
// Herds grazing beside the road: kind, x, y in map pixels.
export { HERDS };
// Where each herd grazes, and the land of the place nearest it.
const HERD_AT = HERDS.map(([, x, y]) => {
  const p = PLACES.reduce((best, q) => (Math.hypot(q.x - x, q.y - y) < Math.hypot(best.x - x, best.y - y) ? q : best));
  return { x, y, land: p.land };
});
const placeOf = (key) => LANDMARKS.find((m) => m.key === key)?.name ?? key;

// What the people of each town call out to a caravan going by.
const STOP_TALK = {
  "Chang'an": ["The West Market has goods from forty countries! Buy before you go!", "A willow twig for luck? We snap one for everyone who leaves.",
    "Leaving Chang'an? Look back once. It's the biggest city on earth."],
  Tianshui: ["Fuxi was born here, they say. He invented nearly everything!", "Maiji's cliff Buddhas are just south. Worth a detour!"],
  Lanzhou: ["Last good water before the Hexi Corridor! Fill up!", "Sheepskin rafts for hire! Cheapest way over the river!"],
  Wuwei: ["Liangzhou horses! The finest in the empire!", "Kumarajiva preached here for seventeen years. Stay a night at least!"],
  Zhangye: ["Rest here. After us comes the end of the Wall, and the desert.", "Our striped hills glow at sunset. Stay and see!"],
  Jiayuguan: ["Travel pass, please! No pass, no west.", "Throw a stone at the wall for luck, traveller!"],
  Dunhuang: ["Visit the caves! A thousand Buddhas, painted fresh!", "Last oasis before the Gobi! Water, ten coppers a skin!"],
  Hami: ["Hami melons! So sweet we send them to the emperor!", "Crossed the Gobi? Then you've earned a melon."],
  Turpan: ["Grapes! Raisins! Shade under the vines!", "The karez keeps us green. Want to see the tunnels?"],
  Kucha: ["Kucha's musicians play tonight! Stay and listen!", "The Kizil caves are just west, painted by our great-grandfathers."],
  Aksu: ["Walnuts and apples, fresh from the oasis!", "That's the Taklamakan, right there. Don't wander off."],
  Kashgar: ["Kashgar's market! Everything from everywhere!", "Both desert roads meet here. Which way did you come?"],
  Tashkurgan: ["Stone fortress, warm bread, cold nights.", "Hire a yak for the pass! They know the way."],
  Gilgit: ["Apricots, dried on our roofs!", "Gold dust from the river, for anyone with patience."],
  Taxila: ["Students come from all over the world to study here!", "The monks will bless your road. For a small donation."],
  Peshawar: ["Kanishka's stupa! The tallest in the world, they say!", "Spices! Tea! Cloth! The bazaar never sleeps."],
  "Khyber Pass": ["Toll for the pass! We keep this road safe.", "Narrow ahead. Single file, and keep your camels close."],
  Kabul: ["Fruit from every valley in Kabul's bazaar!", "Dried mulberries for the road?"],
  Bamiyan: ["Bow to the Buddhas as you pass, traveller.", "The monks have rooms. Simple, but out of the wind."],
  Balkh: ["Balkh, mother of cities, welcomes you!", "The Oxus is close. Ferrymen are cheaper at dawn."],
  Samarkand: ["Paper! Lighter than silk, cheaper than parchment!", "Sell to a Sogdian, and he'll sell it back to you dearer!"],
  Bukhara: ["Rest by the pool under the mulberry trees!", "Books! Bukhara has more books than anywhere east of Baghdad!"],
  Merv: ["Merv, soul of kings! Cotton, silk and steel!", "Our ice house keeps snow all summer. Sherbet?"],
  Nishapur: ["Turquoise from our mines, the bluest in Persia!", "Khayyam's town! Wine and poems for sale."],
  Rayy: ["Rayy pottery shines like silver!", "The plateau is windy. Buy a felt cloak!"],
  Hamadan: ["The kings spent their summers here. So should you!", "Hamadan leather: the softest saddles on the road!"],
  Ctesiphon: ["Stand under the great arch and shout! Hear it ring!", "Pearls from the Gulf, fresh off the boats!"],
  "Dura-Europos": ["Last Roman fort for a while. Pay your respects.", "Wine from the Euphrates valley!"],
  Palmyra: ["Tax post! The tariff is carved on the stone. Read it and weep.", "Zenobia's city welcomes you. Pay at the gate."],
  Antioch: ["Antioch, crown of the East! Lamps lit all night!", "Purple cloth, dyed with real sea snails!"],
  Tarsus: ["Paul's town, and Cleopatra's harbour!", "The Cilician Gates are steep. Rest first."],
  Konya: ["The sultan's caravanserais are free for three nights!", "Carpets! Knotted by the finest hands in Rum."],
  Nicaea: ["Iznik tiles, blue as the sea!", "One more day to the City. Don't stop now!"],
  Constantinople: ["Welcome to the Queen of Cities!", "Silk sells for gold here. You're rich!"],
};
const HAIL_SEASON = {
  winter: ["Come in and warm yourself by the stove!", "Snow on the passes. Stay a night or two."],
  spring: ["Spring lambs and fresh bread!", "The roads are mud, but the orchards are in flower!"],
  summer: ["Rest in the shade till the heat breaks!", "Cold water from the well, free for travellers!"],
  autumn: ["The harvest is in! Fresh bread and new wine!", "Buy fodder now. It's dear once the snow comes."],
};
const HAIL_NIGHT = ["The gates close at dark! Hurry in!", "Late travellers get the worst rooms!", "The lantern's lit. Come in out of the dark."];
const CURFEW = ["The drums are sounding! Curfew! Inside the walls!", "Night drums! Get off the street before the watch finds you!"];
const HAIL_FEAST = ["{feast} today! Stay and celebrate!", "Join us for {feast}! There's food for everyone!", "It's {feast}! Stay a while!"];
// The day's doings in a town, called out by the people there.
const HAIL_DOING = {
  market: ["Market day! Best prices on the road!", "Market day! Melons, two for one!"], wedding: ["A wedding today! Stay for the feast!", "Drums and dancing! A wedding!"],
  caravan: ["A great caravan came in today! Come and trade!"], races: ["Chariot races today! Blues or Greens?"],
  sunday: ["Sunday market! Everything from melons to donkeys!"],
};
const HAIL_EVE = ["{feast} starts tomorrow! Stay the night!", "Help us hang the lanterns for {feast}!"];
const REPLY = ["Can't stop, the deadline won't wait!", "On my way back, I promise!", "Save me a seat, I'll be back!", "Just passing. Wave if you see my camel again.",
  "Tempting! The road says no.", "I'll take some {good} for the road!", "If I stop now, I'll never leave.", "Thank you! Good days to you!", "Next time! The work comes first."];
const REPLY_FEAST = ["Save me a lantern!", "Eat a dumpling for me!", "Dance one for me!", "I'll celebrate on the road!"];
const REPLY_NIGHT = ["Coming, coming!", "Keep the gate open, I'm nearly there!", "I'll sleep under the stars. Again."];
// Word of the road ahead, from the people of a town to a caravan bound for the next stop.
const AHEAD = {
  Jiayuguan: "Past Jiayuguan it's desert. Fill every water skin.", Dunhuang: "Next is Dunhuang, then the Gobi. Follow the old bones, as Faxian did.",
  Kucha: "The Taklamakan's on your left all the way. Don't go in.", Tashkurgan: "Up to Tashkurgan, then the Khunjerab: 4,660 m. Wrap up.",
  Gilgit: "The Indus gorge is next. Watch your step on the ledges.", "Khyber Pass": "The Khyber's ahead. Pay the toll and keep moving.",
  Bamiyan: "The Hindu Kush. Cold even in summer.", Merv: "The Karakum is next. Black sand and no water.",
  Hamadan: "The Zagros next: steep and rocky going.", Palmyra: "The Syrian desert. Travel by night.",
  Tarsus: "The Cilician Gates: narrow, steep, and bandits.", Constantinople: "The City is near! Two days, three at most.",
};
const AHEAD_HOME = {
  "Chang'an": "Chang'an is close! You'll sleep at home.", Kashgar: "Down to Kashgar. The hard part's behind you.",
  Lanzhou: "The Yellow River next, then home.", Dunhuang: "Dunhuang next. You've beaten the Gobi.", Balkh: "Balkh, then the Hindu Kush. Wrap up.",
};

// What another caravan has to say, by who rides in it.
const COURIER = {
  china: "Imperial post! Make way!", gobi: "Imperial post! Fresh horses at the next station!", tarim: "Make way! The Khan's yam rider!",
  pamir: "Make way! Message for Kashgar!", gandhara: "Royal runner! Make way!", bactria: "Messenger for Balkh! Out of the way!",
  sogdiana: "Make way! The Khan's yam relay!", persia: "Chapar rider! Fresh horses at the next post house!", mesopotamia: "Barid post! Make way for the caliph's letters!",
  syria: "Barid post! Make way!", anatolia: "Imperial courier from the City! Out of the way!", rome: "Imperial courier! Make way!",
};
const COURIER_REPLY = ["Sorry! Moving!", "Go on, I'll eat your dust.", "Deliver one for me: 'running late'!", "Fast horse! Mine is more of a thinker.",
  "Make way, camel! Royal business!"];
const PILGRIM = ["Peace on your road, merchant.", "Which way to the Buddhas of Bamiyan?", "Alms for a pilgrim?", "I walk to India for the scriptures. And you?",
  "May no demon cross your path.", "The Buddha's footprint is further than they told me."];
const PILGRIM_REPLY = ["Here, dried apricots for the road.", "Over the mountains, then keep going!", "Bless my camel too, please!",
  "You carry wisdom, I carry silk. Fair split.", "Safe road, master. Mind the passes."];
const NEWS_REPLY = ["Thanks, friend! Safe road!", "Good to know. My camel thanks you.", "Then I'll hurry!", "Noted in the journal!", "Bad news travels faster than silk."];
const PRICES = ["Silk sells for its weight in gold in Antioch.", "Glass is cheap in Samarkand this month.", "Rhubarb prices are up in Persia. Who knew?",
  "Pepper's dear in Constantinople. Buy in Taxila.", "Nobody in Kashgar wants felt this year.", "Paper from Samarkand sells double in Baghdad."];

// Herders, ferrymen and innkeepers.
const HERDER = {
  china: ["Mind my sheep! They're worth more than your silk.", "Fresh milk for a copper!"], gobi: ["Mind the flock!", "Wolves about last night. Keep your fire high."],
  tarim: ["Mind the sheep, they bite. Not really.", "Fat-tailed sheep! The best mutton on the road!"],
  pamir: ["Yak butter tea? Salty, as it should be.", "Stay in our yurt tonight, traveller!", "Kumis? Fermented mare's milk, the finest!"],
  gandhara: ["Mind the goats! They eat silk!", "Fresh curd for the road?"], bactria: ["Kumis? Fermented mare's milk!", "Mind the flock, they've right of way here."],
  sogdiana: ["Our sheep will be shashlik by spring. Hungry?", "Mind the flock!"], persia: ["Mind my sheep! Lambs this spring, rugs next year."],
  mesopotamia: ["The flock has right of way, friend.", "Buffalo milk! Thick as cream!"], syria: ["Mind the goats, they climb everything."],
  anatolia: ["Mind the flock! Angora goats, softest wool there is!", "Ayran for a copper? Cold and salty!"], rome: ["Mind the sheep!"],
};
const HERDER_REPLY = ["Lovely flock! I'll walk round.", "Maybe on the way back!", "Thank you! My camel is jealous.", "Mind my camel, he bites. Really.",
  "I'll trade you some silk for that!"];
const BRIDGE = {
  "Yellow River": { open: ["Floating bridge! One copper per camel!", "Or take a sheepskin raft. Fourteen skins, very safe!"],
    ice: ["The ice is thick! Walk the camels across, single file.", "Frozen solid. No toll today, the river's a road!"] },
  Oxus: { open: ["Ferry over the Oxus! Camels swim behind!", "Alexander crossed here on tents stuffed with straw. Our ferry's better."],
    ice: ["Ice at the edges. Ferry's slow today, mind the floes.", "The Oxus is half frozen. Cross at noon, when it's firmest."] },
  Tigris: { open: ["Bridge of boats ahead! Mind the gaps!", "A guffa across? Round boat, straight price!"],
    ice: ["The ford's iced over up here. Slowly does it."] },
};
// Rivers with no ferry talk of their own: a ford or a ferry anyone might run.
const FORD = {
  open: ["Ford here! Knee-deep today, if you're quick.", "Ferry across! Two coppers a load.", "Hold the camel's tail and walk. That's how we cross."],
  ice: ["Frozen hard. Walk across, single file.", "The ice will hold. Probably. Go one at a time."],
};
// What a town with no calls of its own says to a caravan going by.
const TOWN_TALK = ["Welcome to {town}! Rest your animals.", "{town} welcomes you! Fresh {good} in the market today!",
  "Water and fodder, cheap! Stop a while in {town}.", "From {town} the road goes on. Buy {good} before you leave!"];
// The lands of the southern road: Tibet and India.
GREET.tibet = [["Tashi delek!", "Tashi delek! May the road be kind."], ["Tashi delek! Butter tea?", "Always. With salt, please."],
  ["Kale phe! Go slowly!", "Kale shu! Stay well!"]];
GREET.india = [["Namaste!", "Namaste! The Ganges is high this year."], ["Ram Ram!", "Ram Ram! Where are you bound?"],
  ["Namaskar!", "Namaskar! Dust and blessings, both."]];
ALONG.tibet = ["Thin air, thick butter tea. That's the plateau.", "A yak carries the tea, and the tea carries the trade.",
  "Prayer flags send a prayer every time the wind blows. The wind is very devout up here.",
  "Four thousand metres up, and the camel is complaining. So am I.", "Tea bricks for Tibetan horses: the oldest swap on the road."];
ALONG.india = ["The Ganges plain: flat, green, and full of pilgrims.", "Nalanda has thousands of monks and more books than I've ever seen.",
  "Every river here is holy. Even the small ones.", "Pepper, cotton, indigo: India sells, everyone buys.",
  "Elephants on the road! Give them room. Lots of room."];
HERDER.tibet = ["Mind the yaks! They mind nobody.", "Fresh yak butter for your tea!"];
HERDER.india = ["Mind the cows! They have right of way.", "Fresh curd for a copper!"];
COURIER.tibet = "Make way! A message for Lhasa!";
COURIER.india = "The king's runner! Make way!";
const BRIDGE_REPLY = ["Toll? I'm carrying silk, not coppers.", "Fine, one copper. And a smile.", "Floating bridges make my camel nervous.",
  "Across we go!", "Do camels swim? We're about to find out."];
const ICE_REPLY = ["Slowly, slowly. If the camel slips, I'm not helping.", "Walking on water! Frozen water, but still.", "Single file. No dancing."];
const INNKEEPER = ["Another pot of tea?", "Your camels ate more than you did.", "A Sogdian in room three wants to buy your {cargo}.",
  "Gate closes at sunset. Keep your goods inside.", "The bread's fresh. Mostly.", "Three free nights, then we talk prices.",
  "News from the road: a caravan got lost in the dunes last week.", "Want a bath? The hammam is hot tonight."];
const INN_REPLY = ["Yes please. And bread.", "Tell him the price just went up.", "I'll pay in stories.", "Goodnight! Wake me for the next job.",
  "Lost? Not me. I have a very good camel."];

// What a caravan says when you give it work, by what the screen says the work is about.
const ORDERS = [
  [/\btests?\b|\bspec\b|assert/i, ["Tests! Like a customs inspection, but the inspector is you.", "Counting every bale twice. That's what tests are, right?",
    "If the tests fail, I'm blaming the camel.", "Green tests, green oasis. Both rare out here."]],
  [/\bbugs?\b|\bfix|error|crash|broken|fail/i, ["A bug? I'll fetch the camel's fly swatter.", "Something's broken? I fix wheels. How hard can this be?",
    "Bug hunt! Like scorpion hunting, with fewer stings.", "Errors in the ledger? The Sogdians would be horrified."]],
  [/refactor|clean ?up|rename|simplif/i, ["Repacking the camels: same goods, better balance.", "Tidying the saddlebags. You'd be shocked what's in there.",
    "Renaming the camels. This one is Kevin now.", "Cleaner loads travel further. Old caravan wisdom."]],
  [/deploy|release|\bship|\bpush|merge|\bpr\b|commit/i, ["Shipping it! Overland, as usual.", "Sealing the bales with wax. Off it goes!",
    "Merging caravans. Mind the camels' tempers.", "Release day! Tell the Romans to get their gold ready."]],
  [/\bdocs?\b|readme|recipe|comment|changelog/i, ["Writing it all down for the chronicle, scroll by scroll.", "Docs! The scribes will love this.",
    "Writing it plainly, so even the camel understands.", "A good map is worth ten guides. Drawing one now."]],
  [/review/i, ["Inspecting the goods, bale by bale.", "A second pair of eyes? I've brought the camel's.", "Reviewing like the guards at Jiayuguan. Strictly."]],
  [/\bcss\b|\bui\b|design|colou?r|layout|style|icon|\bfont/i, ["Making it pretty. Silk buyers appreciate that.", "Colours! Like the bazaar in Samarkand.",
    "Adjusting the banner. It must fly just right."]],
  [/database|\bsql\b|migration|schema|query/i, ["Counting the stores. Again.", "Updating the ledgers: every bale, every coin.",
    "Moving the goods to a new warehouse. Careful with the porcelain."]],
  [/\bslow|faster|perf|speed|cache/i, ["Faster? Swapping the camel for a Ferghana horse.", "Taking the short cut. The camel is not pleased."]],
  [/secur|\bauth|token|secret|password|permission/i, ["Doubling the night watch.", "Locking the saddlebags. Two locks.", "Checking everyone's travel pass. Twice."]],
  [/thank|cheers|great job|nice|love it/i, ["Thank you! The camel blushed.", "Kind words! Better than a full water skin. Nearly.", "You're too kind. Back to work, though."]],
];
const NEW_ORDERS = ["New orders! Saddling up.", "A message from the capital! Breaking camp.", "Orders received. The camel sighed loudly.",
  "Right away! After this date. Right away.", "On it! Westward, or wherever you said.", "Yes, chief! Packing the tent.",
  "Understood. Mostly. Riding out!", "A new job! Like a new road, but with fewer bandits."];
const ANSWERED = ["Your word! The wheel is mended!", "Thank you! Rolling again.", "That's all I needed. Onward!", "At last! The vultures are disappointed.",
  "Decision made, wheel fixed, camel happy."];

// ---------- meetings ----------

// Where meetings look for a caravan's trip: the road's own record, or what meetings() was given for the moment.
let TRIP = null, TOGETHER = null;
const tripIn = (road, address) => TRIP?.(address) ?? road.trips[address];

function log(trip, at, text, kind) {
  trip.log ??= [];
  trip.log.push({ at, text, kind });
  if (trip.log.length > 60) trip.log.splice(0, trip.log.length - 60);
}

function chronicle(road, at, place, text, status) {
  road.events.unshift({ at, place, text, status });
  road.events.length = Math.min(road.events.length, 8);
}

// Two caravans pass: they greet each other in the local tongue and swap a load from the last towns they passed.
function trade(road, a, b, now) {
  const ta = tripIn(road, a.address), tb = tripIn(road, b.address);
  const place = stopAt(ta).near, h = hash(`${a.address}|${b.address}|${Math.floor(now / MIN)}`);
  const from = behind(ta).name, mine = pick(goodsOf(from), h);
  const wares = goodsOf(behind(tb).name).filter((g) => g !== mine), theirs = wares.length ? pick(wares, h >>> 4) : "salt";
  const [hello, reply] = pick(GREET[landAt(ta)], h >>> 8);
  road.talks.unshift({ at: now, lines: [[a.address, hello], [b.address, reply],
    [a.address, fill(pick(OFFERS, h >>> 12), { mine, theirs, from })], [b.address, pick(ANSWERS, h >>> 16)]] });
  ta.cargo = [theirs, ...(ta.cargo ?? []).filter((g) => g !== theirs)].slice(0, 4);
  tb.cargo = [mine, ...(tb.cargo ?? []).filter((g) => g !== mine)].slice(0, 4);
  log(ta, now, `Met ${nameOf(b)} near ${place} and traded ${mine} for ${theirs}`, "trade");
  log(tb, now, `Met ${nameOf(a)} near ${place} and traded ${theirs} for ${mine}`, "trade");
  chronicle(road, now, place, `${nameOf(a)} and ${nameOf(b)} meet and trade ${mine} for ${theirs}`, "trade");
}

// A traveller of history meets a caravan: a word of their own, and the first time, a keepsake.
function audience(road, a, visit, now) {
  const t = tripIn(road, a.address), who = visit.who, keep = KEEPSAKES[who.key], place = stopAt(t).near;
  const h = hash(`${visit.slot}:${a.address}`), quote = h % keep.quotes.length;
  t.keepsakes ??= {};
  const first = !t.keepsakes[who.key];
  const me = `famous:${who.key}`;
  const lines = [[me, keep.quotes[quote]], [a.address, fill(pick(AWE, h >>> 6), { name: who.name })]];
  if (first) {
    t.keepsakes[who.key] = { at: now, place };
    lines.push([me, fill(pick(GIVE, h >>> 10), { gift: keep.gift })], [a.address, pick(THANKS, h >>> 14)]);
  } else {
    lines.push([me, keep.quotes[(quote + 1) % keep.quotes.length]]);
  }
  road.talks.unshift({ at: now, lines });
  log(t, now, first ? `Met ${who.name} near ${place}, who gave ${keep.gift}` : `Met ${who.name} again near ${place}`, "famous");
  chronicle(road, now, place, first ? `${who.name} gives ${nameOf(a)} ${keep.gift}` : `${nameOf(a)} meets ${who.name} again`, "famous");
}

// A town calls out to a caravan going by: what is on there today, or its own news, and word of the road ahead.
function hail(a, t, i, now) {
  const stops = routeFor(t).stops, stop = stops[i], h = hash(`${a.address}@${stop.name}@${Math.floor(now / MIN)}`), at = `stop:${stop.id}`;
  const feast = happenings(now).find((x) => x.at.some((p) => placeOf(p) === stop.name));
  const night = isNight(now), good = pick(goodsOf(stop.name), h >>> 3);
  let call, answer;
  if (feast) {
    call = feast.small ? pick(HAIL_DOING[feast.key], h) : fill(pick(feast.eve ? HAIL_EVE : HAIL_FEAST, h), { feast: feast.name });
    answer = pick(REPLY_FEAST, h >>> 5);
  } else if (night) {
    call = pick(stop.name === "Chang'an" ? CURFEW : HAIL_NIGHT, h);
    answer = pick(REPLY_NIGHT, h >>> 5);
  } else {
    call = pick([...(STOP_TALK[stop.name] ?? fill(pick(TOWN_TALK, h >>> 2), { town: stop.name, good }).split("\n")), ...HAIL_SEASON[seasonNow(now)]], h);
    answer = fill(pick(REPLY, h >>> 5), { good });
  }
  const next = stops[i + 1], ahead = next && (next.x < stop.x ? AHEAD : AHEAD_HOME)[next.name];
  return [[at, call], [a.address, answer], ...(ahead ? [[at, ahead]] : [])];
}

// Another caravan on the road: a merchant trades news, a courier wants the road, a pilgrim wants alms.
function passing(a, n, i, now) {
  const at = `npc:${i}`, d = npcAt(n, now).d, land = landOn(d), h = hash(`${a.address}~npc${i}~${Math.floor(now / MIN)}`);
  if (n.kind === "horse") return [[at, COURIER[land]], [a.address, pick(COURIER_REPLY, h)]];
  if (n.kind === "monk") return [[at, pick(PILGRIM, h)], [a.address, pick(PILGRIM_REPLY, h >>> 4)]];
  const [hello, reply] = pick(GREET[land], h);
  return [[at, hello], [a.address, reply], [at, news(n, now, h >>> 6)], [a.address, pick(NEWS_REPLY, h >>> 9)]];
}

// What a merchant has heard on the stretch of road it travels: a festival, the traveller of history, the weather, prices, bandits.
function news(n, now, h) {
  const along = CLASSIC_ROUTE.stops.filter((s) => s.d >= n.from - 0.01 && s.d <= n.to + 0.01);
  const heard = [...PRICES, `Bandits near ${pick(along, h).name}. Travel in company.`];
  for (const f of happenings(now)) {
    const there = f.at.map(placeOf).find((p) => along.some((s) => s.name === p));
    if (there) heard.push(f.eve ? `They're hanging lanterns in ${there} for ${f.name}.` : `${f.name} in ${there}! The whole town is out.`);
  }
  for (const v of visitsAt(now)) heard.push(v.stop ? `${v.who.name} is stopping at ${v.stop.name}. Go and see!` : `${v.who.name} is on the road near ${v.near}, bound for ${v.to}!`);
  const season = seasonNow(now), pass = along.find((s) => s.alt > 2400);
  if (season === "winter" && pass) heard.push(`Snow is deep near ${pass.name}. Wrap your camels' feet.`);
  if (season === "summer") heard.push(`It's hot as a kiln back at ${pick(along, h >>> 3).name}.`);
  return pick(heard, h >>> 5);
}

const isNight = (now) => { const hr = new Date(now).getHours(); return hr < 6 || hr >= 20; };
const seasonNow = (now) => { const s = seasonOn(today(now)); return s.t < 0.5 ? s.from : s.to; };

// The caravan answers at once when it is given work: about the work, if the screen says what it is.
function orders(a, t, screen) {
  const h = hash(`${a.address}^${a.since}`);
  if (t.was === "blocked") return [[a.address, pick(ANSWERED, h)]];
  const theme = screen && ORDERS.find(([words]) => words.test(screen));
  return [[a.address, pick(theme ? theme[1] : NEW_ORDERS, h)]];
}

// Finds who has met whom since the last tick and writes it down once, whichever copy of the mod sees it first.
// listen(address) gives the last lines on an agent's screen, or null. Returns the conversations still under way.
// `tripOf(address)` gives a caravan's trip where it is not the road's own (a caravan riding with its expedition);
// `together(a, b)` is true for two caravans of one company, which never trade with each other.
export function meetings(keeper, list, now, listen = () => null, { tripOf = null, together = null } = {}) {
  TRIP = tripOf;
  TOGETHER = together;
  try { return meet(keeper, list, now, listen); } finally { TRIP = TOGETHER = null; }
}

function meet(keeper, list, now, listen) {
  const visits = visitsAt(now);
  return amend(keeper, now, (road) => {
    road.met ??= {};
    road.talks ??= [];
    road.guests ??= [];
    let dirty = false, critical = false;
    const talking = (who) => road.talks.some((k) => now - k.at < k.lines.length * LINE && k.lines.some(([w]) => w === who));
    const talk = (lines) => { road.talks.unshift({ at: now, lines }); dirty = true; };
    for (const a of list) {
      const t = tripIn(road, a.address);
      if (!t) continue;
      if (a.status === "working" && a.since && a.since !== t.heard && now - a.since < 20 * SEC) {
        t.heard = a.since;
        talk(orders(a, t, listen(a.address)));
      }
      if (t.was !== a.status) { t.was = a.status; dirty = true; }
    }
    const out = list.filter((a) => tripIn(road, a.address) && !fresh(tripIn(road, a.address)));
    for (let i = 0; i < out.length; i++) {
      for (let j = i + 1; j < out.length; j++) {
        const [a, b] = [out[i], out[j]].sort((x, y) => (x.address < y.address ? -1 : 1));
        if ((a.status !== "working" && b.status !== "working") || TOGETHER?.(a, b)) continue;
        if (!near(posOf(tripIn(road, a.address)), posOf(tripIn(road, b.address)), NEAR)) continue;
        const pair = `${a.address}|${b.address}`;
        if (now - (road.met[pair] ?? 0) < AGAIN) continue;
        road.met[pair] = now;
        trade(road, a, b, now);
        dirty = critical = true;
      }
    }
    // An expedition's party keeps company with them instead (companions.js).
    for (const visit of TOGETHER ? [] : visits) {
      if (visit.t <= 0.02 || visit.t >= 0.98) continue;
      for (const a of out) {
        const id = `${visit.slot}:${a.address}`;
        if (!near(posOf(tripIn(road, a.address)), along(visit.route, visit.d), NEAR * 1.4) || road.guests.includes(id)) continue;
        road.guests.unshift(id);
        road.guests.length = Math.min(road.guests.length, 30);
        audience(road, a, visit, now);
        dirty = critical = true;
      }
    }
    // The people of the road, one at a time, never while the caravan is already talking.
    for (const a of out) {
      const t = tripIn(road, a.address);
      if (talking(a.address) || now - (t.chatted ?? 0) < CHAT) continue;
      let lines = null;
      if (a.status === "working") {
        const lap = t.lap ?? 0, r = routeFor(t), here = posOf(t);
        const cross = r.cross.findIndex((c) => Math.abs(c.d - t.d) * r.km < 25);
        const stop = r.stops.findIndex((s) => Math.abs(s.d - t.d) * r.km < 30);
        const npc = NPCS.findIndex((n, i) => Math.abs(npcAt(n, now).t - 0.5) < 0.44 && near(along(CLASSIC_ROUTE, npcAt(n, now).d), here, NEAR) && now - (road.met[`npc${i}|${a.address}`] ?? 0) > AGAIN_LOCAL);
        const herd = HERD_AT.findIndex((g, i) => near(g, here, 30) && now - (road.met[`herd${i}|${a.address}`] ?? 0) > AGAIN_LOCAL);
        if (cross >= 0 && t.bridged !== `${r.key}:${cross}:${lap}`) {
          t.bridged = `${r.key}:${cross}:${lap}`;
          const c = r.cross[cross], ice = c.ice && seasonNow(now) === "winter", h = hash(`${a.address}=${cross}=${lap}`);
          const p = along(r, c.d), talk = BRIDGE[c.river] ?? FORD;
          lines = [[`bridge:${Math.round(p.x)}|${Math.round(p.y)}`, pick(talk[ice ? "ice" : "open"], h)], [a.address, pick(ice ? ICE_REPLY : BRIDGE_REPLY, h >>> 4)]];
        } else if (stop >= 0 && t.hailed !== `${r.stops[stop].id}:${lap}`) {
          t.hailed = `${r.stops[stop].id}:${lap}`;
          lines = hail(a, t, stop, now);
        } else if (npc >= 0) {
          road.met[`npc${npc}|${a.address}`] = now;
          lines = passing(a, NPCS[npc], npc, now);
        } else if (herd >= 0) {
          road.met[`herd${herd}|${a.address}`] = now;
          const h = hash(`${a.address}%${herd}%${Math.floor(now / MIN)}`);
          lines = [[`herd:${herd}`, pick(HERDER[HERD_AT[herd].land], h)], [a.address, pick(HERDER_REPLY, h >>> 4)]];
        }
      } else if (camped(a) && innAt(t) && now - (t.chatted ?? 0) > INN_CHAT) {
        const h = hash(`${a.address}#${Math.floor(now / MIN)}`);
        lines = [[`inn:${innAt(t).id}`, fill(pick(INNKEEPER, h), { cargo: t.cargo?.[0] ?? "silk" })], [a.address, pick(INN_REPLY, h >>> 4)]];
      }
      if (lines) {
        t.chatted = now;
        talk(lines);
      }
    }
    const talks = road.talks.filter((t) => now - t.at < t.lines.length * LINE + MIN);
    if (talks.length !== road.talks.length) { road.talks = talks; dirty = true; }
    for (const [pair, when] of Object.entries(road.met)) if (now - when > AGAIN) { delete road.met[pair]; dirty = true; }
    road.talks.length = Math.min(road.talks.length, 20);
    return dirty && (critical || "routine");
  }).talks;
}

// ---------- who is saying what at this moment ----------

// What a caravan says when it speaks on its own, from where it is and how it is doing. Each pool is walked in turn,
// so a caravan does not repeat itself until it has said everything there is to say.
function muse(a, trip, now, ctx, slot) {
  const seed = hash(a.address), h = hash(`${a.address}~${slot}`);
  const say = (pool) => fill(pool[(seed + slot) % pool.length], { n: `${ctx.helpers} helper${ctx.helpers === 1 ? "" : "s"}` });
  if (a.status === "blocked") {
    const stage = troubleOf(a, now);
    return say(stage >= 3 ? (stormAt(trip) === "snow" ? SNOWSTORM : SANDSTORM) : stage === 2 ? VULTURES : BLOCKED);
  }
  if (camped(a)) {
    const rest = a.status === "done" ? DONE : IDLE;
    const pools = [rest, rest, ALONG[landAt(trip)], SEASONS[ctx.season], ...(ctx.lodged ? [LODGED, LODGED] : []), ...(ctx.night ? [NIGHT_CAMP] : [])];
    return say(pick(pools, h));
  }
  const land = ALONG[landAt(trip)];
  const pools = [land, land, ON_THE_ROAD, ON_THE_ROAD, SEASONS[ctx.season]];
  if (ctx.night) pools.push(NIGHT);
  if (altOf(trip) > 2800) pools.push(HIGH, HIGH);
  if (trip.back) pools.push(HOMEWARD);
  else if (!trip.lap && trip.d < 0.03) pools.push(SETTING_OUT, SETTING_OUT);
  if (ctx.helpers) pools.push(PACK);
  return say(pick(pools, h));
}

// Every line being spoken now, keyed by the speaker: an agent's address, "famous:" and the key of a traveller of history,
// or "stop:", "npc:", "herd:", "bridge:" or "inn:" and which one, for the people of the road.
// talks are the conversations meetings() returned; context(a) gives { night, season, lodged, helpers } for a caravan.
export function speech(list, trips, talks, now, context) {
  const out = new Map(), busy = new Set();
  for (const talk of talks) {
    const k = Math.floor((now - talk.at) / LINE);
    if (k < 0 || k >= talk.lines.length) continue;
    for (const [who] of talk.lines) busy.add(who);
    const [who, text] = talk.lines[k];
    if (!out.has(who)) out.set(who, text);
  }
  for (const a of list) {
    const trip = trips[a.address];
    if (!trip || busy.has(a.address)) continue;
    const off = hash(a.address) % MUSE, slot = Math.floor((now + off) / MUSE);
    if ((now + off) % MUSE >= SAY || hash(`${a.address}:${slot}`) % 10 >= 7) continue;
    out.set(a.address, muse(a, trip, now, context(a), slot));
  }
  for (const v of visitsAt(now)) {
    const me = `famous:${v.who.key}`, off = hash(me) % FAMOUS_MUSE;
    if (busy.has(me) || (now + off) % FAMOUS_MUSE >= SAY) continue;
    const quotes = KEEPSAKES[v.who.key].quotes;
    out.set(me, quotes[Math.floor((now + off) / FAMOUS_MUSE) % quotes.length]);
  }
  return out;
}
