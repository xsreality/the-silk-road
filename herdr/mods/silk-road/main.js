import { View, div, image, svg, Background, PathBuilder } from "gpui-kit";
import { v_flex, h_flex } from "gpui-base";
import { agents, terminals, spaces, focused, run, props, closeOverlay, setAgentOrder, settings, window, checking, setShared } from "herdr";
import { WORLD, LANDMARKS, SPRITES, SPARKLES, SMOKE, SITES, WHEEL, FLAGS, VILLAGES, FIREFLIES, PROFILE, EDGES, ALT_TOP,
  FOG, RIVERLIFE, TILES, LMS, LM, PLACES as NETWORK, REGION_NAMES, GUSTS, SNOWFALL, CLOUDS, MINIMAP, PEAKS, RANGE_LINES, RIVER_LINES,
  LAKE_NAMES, KINGDOMS, RIVER_NOTES, RANGE_NOTES } from "./scene.js";
import { thousands, kms, kmFrom, homeName, routeFor, placeOf, clock, metres, camped, fresh, duration, nameOf as realName, stopAt, riseOf,
  groundY, troubleOf, stormAt, innAt,
  charted, chartedShare, mapDraws, lodging } from "./journey.js";
import { FAMOUS, visitsAt, visitAt, rumourAt } from "./famous.js";
import { conversation, FAREWELL } from "./companions.js";
import { initBar, renderBar } from "./bar.js";
import { step, close as closeWorld } from "./world.js";
import { letterRow, letterPending, waitingOf, departure, bookSheet, expeditionOf, departed, whereabouts, foundCount, unreadCount, FINDABLE } from "./pages.js";
import { fete, gatherings, spotOf, placeName, title, feastNews } from "./fete.js";
import { PLACE, CLASSIC_ROUTE, along as alongRoute, stopAt as stopOn, homeOf, routeOf } from "./routes.js";
import { rideAlong, landscape, FRAME, CAMP_FRAME } from "./ride.js";
import { partyOf, WORD as ROLE_WORD } from "./party.js";
import { haltOf } from "./expedition.js";
import { ask, machineOf, others, silence, stateOf, towersOf } from "./machines.js";
import { leadsOn, relay, siteOf, snowyAt, thread } from "./towers.js";
import { FLAME, TOWERS } from "./beacons.js";
import { Ear, RUN, newsOf } from "./news.js";
import { BENCH } from "./bench.js";
import { seasonOn, today } from "./calendar.js";
import { speech, hash, NPCS, HERDS, npcAt } from "./encounters.js";
import { SERIF, BACK, PANEL, HEAD, GOLD, BRONZE, EDGE, TEXT, DIM, PARCH, INK, QUILL, FEAST, dot, panel, button, inkButton } from "./palette.js";
import { state as motion, poseBlend, quiet, hush, modeOf, paceOf, MOVES, TOUCH, BURST, PACE } from "./motion.js";
import { tuneIn, air, sound, toggleSound, toggleAmbience, option } from "./sounds.js";

const ART = "mods/silk-road/art";
const TICK = 4000;
const LEFT_W = 300;
const TYPES = ["camel", "horse", "monk"];
const KIND = { camel: "Camel merchant", horse: "Horse rider", monk: "Pilgrim monk" };
const PACK = { camel: "packcamel", horse: "packhorse", monk: "monk" };
// A trade between two caravans in the chronicle and the journal.
const TRADE = "#c8945a";
const STATE = {
  working: { label: "On the road", color: "#e0b050" },
  blocked: { label: "Needs you", color: "#e8603f" },
  done: { label: "Made camp", color: "#86c35e" },
  idle: { label: "Resting", color: "#9aa3c0" },
};
const HELPER_WORD = { working: "working", blocked: "needs you", done: "done", idle: "resting" };
const STATE_ORDER = { blocked: 0, working: 1, done: 2, idle: 3 };
const WAIT = "#f08a70";
const newsColor = (e) => e.status === "famous" ? GOLD : e.status === "feast" ? FEAST : e.status === "trade" ? TRADE : STATE[e.status]?.color ?? DIM;
const ZOOMS = [1, 1.6, 2.6, 4, 6];
// The road runs near 40° north, so that is the latitude its daylight follows.
const LAT = 40;
const MODES = [null, "dawn", "noon", "dusk", "night"];
const MOONS = ["new moon", "waxing crescent", "first quarter", "waxing gibbous", "full moon", "waning gibbous", "last quarter", "waning crescent"];
// Names written across the land and sea, as on a chart: text, x, y, size, whether it is water.
const REGIONS = REGION_NAMES.map(([text, x, y, size, water]) => [text, x, y, [16, 13, 11.5][size], water]);
const SNOW = SNOWFALL;
// How each kind of place is marked and named on the map. Homes are the eight cities caravans set out from.
const KINDS = {
  city: "City", town: "Town", pass: "Mountain pass", port: "Port", ruin: "Ruins", edge: "The road leaves the map",
};
const RANK = { city: 1, port: 2, pass: 3, ruin: 4, town: 5, edge: 6 };
// The length of every road on land, for the top bar.
const NETWORK_KM = EDGES.reduce((sum, e) => sum + (e.sea ? 0 : e.km), 0);
const roadsFrom = (p) => (p?.roads?.length ? [["Roads to", p.roads.join(", ")]] : []);
const LANDMARK_AT = Object.fromEntries(LANDMARKS.map((m) => [m.place, m.key]));
const VILLAGE_AT = Object.fromEntries(VILLAGES.map((v) => [v.name, v.name]));
const VILLAGE_ID = Object.fromEntries(VILLAGES.map((v) => [v.name, NETWORK.find((p) => p.name === v.name)?.id]));

// What the card says about each waystation.
const WAYS = {
  Tianshui: { today: "Gansu, China", goods: "Grain, lacquerware",
    text: "The first big town west of Chang'an. Nearby, the Maijishan Grottoes hold Buddhist shrines cut into a red cliff from the late 300s onward." },
  Wuwei: { today: "Gansu, China", goods: "Horses, grape wine",
    text: "Ancient Liangzhou, a garrison town of the Hexi Corridor. The bronze Flying Horse of Gansu was found in a Han tomb here in 1969." },
  Zhangye: { today: "Gansu, China", goods: "Grain, medicinal herbs",
    text: "Ancient Ganzhou. Its Great Buddha Temple, begun in 1098, holds a reclining Buddha about 35 m long. Marco Polo wrote that he stayed here a year." },
  Hami: { today: "Xinjiang, China", goods: "Melons, dried fruit",
    text: "Also called Kumul: the first oasis after the long crossing of the Gobi, famous across China for its sweet melons." },
  Kucha: { today: "Xinjiang, China", goods: "Iron, copper, felt",
    text: "A Buddhist kingdom on the northern road. The Kizil Caves are nearby, the translator Kumarajiva was born here in 344, and its music was the fashion of the Tang court." },
  Gilgit: { today: "Gilgit-Baltistan, Pakistan", goods: "Salt, gold dust, apricots",
    text: "A valley town deep in the Karakoram. Buddhist manuscripts found here in 1931 are among the oldest books to survive in South Asia." },
  Peshawar: { today: "Khyber Pakhtunkhwa, Pakistan", goods: "Spices, cloth, tea",
    text: "Ancient Purushapura, a capital of the Kushan emperor Kanishka, whose great stupa amazed Chinese pilgrims. Its Qissa Khwani bazaar is the 'market of storytellers'." },
  Kabul: { today: "Afghanistan", goods: "Dried fruit, horses, lapis lazuli",
    text: "A crossroads about 1,800 m up, between India and Central Asia. Babur, founder of the Mughal empire, loved the city and is buried in his garden here." },
  Balkh: { today: "Afghanistan", goods: "Camels, grain, lapis lazuli",
    text: "Ancient Bactra, which the Arabs called the 'Mother of Cities'. The poet Rumi was born in its region in 1207. Genghis Khan destroyed the city in 1220." },
  Hamadan: { today: "Iran", goods: "Leather, carpets, ceramics",
    text: "Ancient Ecbatana, capital of the Medes and summer seat of the Persian kings. The physician Avicenna died here in 1037 and is buried in the city." },
  "Dura-Europos": { today: "Syria", goods: "Grain, wine, textiles",
    text: "A fortress town on the Euphrates, founded about 300 BC. It fell to the Persians about 256 and was never lived in again, which kept its painted synagogue and an early house church." },
  Antioch: { today: "Antakya, Türkiye", goods: "Silk for Rome, glass, purple dye",
    text: "Founded in 300 BC and for centuries one of the largest cities of the Roman world. Here eastern goods reached the Mediterranean." },
  Konya: { today: "Türkiye", goods: "Carpets, wool, grain",
    text: "Ancient Iconium and capital of the Seljuk sultans of Rum. Rumi lived and died here in 1273, and his followers became the whirling dervishes." },
  Nicaea: { today: "İznik, Türkiye", goods: "Tiles, silk, olives",
    text: "A walled lake town where church councils met in 325 and 787. Later, as İznik, it made the painted tiles of the Ottoman mosques." },
};
// What the card says about the lands and waters named on the map.
const LANDS = {
  "TIAN SHAN": { name: "Tian Shan", kind: "Mountain range · Central Asia", fact: ["Size", "About 2,500 km long, to 7,439 m"],
    text: "The 'Heavenly Mountains'. Their meltwater feeds the oases of the northern road, which runs along their foot." },
  "QILIAN RANGE": { name: "Qilian Range", kind: "Mountain range · Gansu and Qinghai, China", fact: ["Size", "About 800 km long"],
    text: "The southern wall of the Hexi Corridor. Rivers of its snowmelt make the corridor's line of oases possible." },
  "LOESS PLATEAU": { name: "Loess Plateau", kind: "Highland · northern China", fact: ["Size", "About 640,000 km²"],
    text: "Wind-blown silt lies here in a layer up to hundreds of metres deep. It is easy to farm and easy to wash away, and it gives the Yellow River its colour." },
  "HEXI CORRIDOR": { name: "Hexi Corridor", kind: "Passage · Gansu, China", fact: ["Size", "About 1,000 km long"],
    text: "A narrow strip between the Qilian mountains and the Gobi: the one easy way from China to the west, and so the neck of the whole road." },
  GOBI: { name: "Gobi Desert", kind: "Desert · China and Mongolia", fact: ["Size", "About 1.3 million km²"],
    text: "Mostly bare rock and gravel, not sand. Summers are hot, and winter nights fall below −30 °C." },
  TAKLAMAKAN: { name: "Taklamakan Desert", kind: "Desert · Xinjiang, China", fact: ["Size", "About 337,000 km²"],
    text: "A sea of shifting dunes in the Tarim Basin. No caravan crossed it: the road split to pass along its northern and southern edges, from oasis to oasis." },
  PAMIR: { name: "Pamir", kind: "Mountains · Tajikistan and neighbours", fact: ["Size", "Peaks above 7,000 m"],
    text: "The 'Roof of the World', a high knot where the Tian Shan, Karakoram and Hindu Kush meet. Caravans crossed it by passes above 4,000 m." },
  KARAKORAM: { name: "Karakoram", kind: "Mountain range · Pakistan, India, China", fact: ["Size", "K2, 8,611 m"],
    text: "Home of K2, the second highest mountain on earth, and the most heavily glaciated range outside the polar regions." },
  "HINDU KUSH": { name: "Hindu Kush", kind: "Mountain range · Afghanistan and Pakistan", fact: ["Size", "About 800 km long, to 7,708 m"],
    text: "The barrier between Central Asia and India. Traders and pilgrims crossed it by a few high passes, closed by snow for much of the year." },
  GANDHARA: { name: "Gandhara", kind: "Ancient land · Pakistan and Afghanistan", fact: ["Known for", "Greco-Buddhist art"],
    text: "The country around Peshawar and Taxila. Its sculptors, working in a Greek manner, made some of the first images of the Buddha in human form." },
  SOGDIANA: { name: "Sogdiana", kind: "Ancient land · Uzbekistan and Tajikistan", fact: ["Known for", "Its merchants"],
    text: "The land between the Oxus and the Jaxartes. Sogdian merchants ran so much of the trade that their language was spoken along the whole road." },
  KARAKUM: { name: "Karakum Desert", kind: "Desert · Turkmenistan", fact: ["Size", "About 350,000 km²"],
    text: "The 'Black Sand'. It covers about 70% of Turkmenistan, and the road crossed it between the oases of Bukhara and Merv." },
  KHORASAN: { name: "Khorasan", kind: "Historic land · Iran, Turkmenistan, Afghanistan", fact: ["Chief cities", "Nishapur, Merv, Herat, Balkh"],
    text: "'The land of the sunrise' in Persian: the great eastern province of Persia, rich in cities, scholars and poets." },
  ZAGROS: { name: "Zagros Mountains", kind: "Mountain range · Iran and Iraq", fact: ["Size", "About 1,600 km long"],
    text: "The wall between the Persian plateau and Mesopotamia. The road came down through its gorges, past the rock carvings of Bisotun." },
  MESOPOTAMIA: { name: "Mesopotamia", kind: "River plain · Iraq", fact: ["Rivers", "Tigris and Euphrates"],
    text: "'The land between the rivers' in Greek. Cities and writing began here more than 5,000 years ago." },
  "SYRIAN DESERT": { name: "Syrian Desert", kind: "Desert · Syria, Iraq, Jordan", fact: ["Size", "About 500,000 km²"],
    text: "Dry steppe and gravel between the Euphrates and the coast. The spring at Palmyra made a straight crossing possible." },
  ANATOLIA: { name: "Anatolia", kind: "Plateau · Türkiye", fact: ["Known for", "Seljuk caravanserais"],
    text: "The high plateau of Asia Minor. In the 1200s the Seljuks built fortified inns along its roads, about a day's march apart." },
  BITHYNIA: { name: "Bithynia", kind: "Ancient land · Türkiye", fact: ["Chief cities", "Nicaea, Nicomedia"],
    text: "The green country on the Asian shore of the Sea of Marmara, the last stage before the crossing to Constantinople." },
  "SEA OF MARMARA": { name: "Sea of Marmara", kind: "Sea · Türkiye", fact: ["Size", "About 11,350 km²"],
    text: "A small sea between the Bosphorus and the Dardanelles, joining the Black Sea to the Aegean. It is named for the marble of Marmara Island." },
  "Yellow River": { name: "Yellow River", kind: "River · China", fact: ["Length", "5,464 km"],
    text: "The Huang He, China's second longest river, coloured by loess silt. Caravans crossed it at Lanzhou by ferry and on rafts of inflated sheepskins." },
  Oxus: { name: "Oxus", kind: "River · today the Amu Darya", fact: ["Length", "About 2,500 km"],
    text: "It runs from the Pamirs toward the Aral Sea. The lands on its far side were called Transoxiana, 'beyond the Oxus'." },
  Tigris: { name: "Tigris", kind: "River · Türkiye and Iraq", fact: ["Length", "About 1,900 km"],
    text: "It flows from the Taurus mountains to the Persian Gulf. Ctesiphon stood on its bank, and later Baghdad a little upstream." },
};
// What the place card says about each landmark.
const PLACES = {
  changan: { today: "Xi'an, China", goods: "Silk, porcelain, tea, lacquer",
    text: "Capital of the Tang dynasty and one of the largest cities on earth around 700. The pagoda was built in 652 to keep the scriptures the monk Xuanzang carried home from India." },
  lanzhou: { today: "Gansu, China", goods: "Grain, horses, wool",
    text: "Where caravans crossed the Yellow River. Giant wooden waterwheels, first built here in the 1500s, lifted river water into the fields along its banks." },
  jiayuguan: { today: "Gansu, China", goods: "Travel passes, tolls, supplies",
    text: "The fort at the western end of the Ming Great Wall, built in 1372. Leaving through its gate meant leaving China for the deserts beyond." },
  dunhuang: { today: "Gansu, China", goods: "Water, supplies, Buddhist manuscripts",
    text: "An oasis at the edge of the Gobi. Nearby, the Mogao Caves hold a thousand years of Buddhist murals, and the Diamond Sutra of 868, the oldest dated printed book, was found there." },
  turpan: { today: "Xinjiang, China", goods: "Grapes, raisins, cotton",
    text: "An oasis in one of the lowest and hottest places on earth, under the red Flaming Mountains. Underground canals called karez carried snowmelt to its vineyards." },
  kashgar: { today: "Xinjiang, China", goods: "Jade, carpets, melons",
    text: "Where the northern and southern roads around the Taklamakan Desert meet again. Its great market drew traders from China, India and Persia." },
  karakoram: { today: "Xinjiang, China", goods: "Wool, yak hides, salt",
    text: "A stone fortress town about 3,100 m up on the Pamir plateau, home to Tajik herders. From here caravans climbed the Khunjerab Pass south toward India." },
  taxila: { today: "Punjab, Pakistan", goods: "Cotton, spices, gems, indigo",
    text: "A great city of Gandhara in ancient India and one of the oldest seats of learning. Greek, Persian and Indian art met here, and its stupas drew Buddhist pilgrims from China." },
  khyber: { today: "Pakistan–Afghanistan border", goods: "Horses, dried fruit, lapis lazuli",
    text: "The narrow pass through the mountains between the plains of India and the valleys of Afghanistan, used by traders, pilgrims and armies for thousands of years." },
  bamiyan: { today: "Afghanistan", goods: "Lodging and blessings for travellers",
    text: "A green valley in the Hindu Kush where two giant Buddhas, 55 m and 38 m tall, were carved into the cliff in the 500s. Xuanzang saw them in 630. They were destroyed in 2001." },
  samarkand: { today: "Uzbekistan", goods: "Paper, textiles, glassware",
    text: "Home of the Sogdian merchants, the great middlemen of the Silk Road. Paper making spread west from here, and the Registan square is framed by three tiled madrasas." },
  bukhara: { today: "Uzbekistan", goods: "Carpets, cotton, books",
    text: "A centre of Islamic learning. The Kalyan Minaret, built in 1127, is so striking that, the story goes, Genghis Khan spared it when he burned the city." },
  merv: { today: "Turkmenistan", goods: "Cotton, silk, steel",
    text: "An oasis city on the Murghab river, once among the largest cities in the world. The domed tomb of Sultan Sanjar, from 1157, survived the Mongol sack of 1221." },
  persia: { today: "Near Tehran, Iran", goods: "Silver, carpets, pistachios",
    text: "On the Persian plateau, caravanserais stood about a day's ride apart, giving travellers and camels safe walls for the night. Windcatchers cooled the houses." },
  ctesiphon: { today: "Iraq", goods: "Silver plate, pearls, brocade",
    text: "Capital of the Sasanian Persian empire on the Tigris. The Taq Kasra, about 37 m high, is among the largest brick vaults ever built." },
  palmyra: { today: "Syria", goods: "Incense, dyes, silk in transit",
    text: "A caravan city in the Syrian desert that grew rich taxing the trade between Rome and the East. Queen Zenobia ruled it in the 200s." },
  cappadocia: { today: "Central Turkey", goods: "Wine, horses, shelter",
    text: "Volcanic rock carved by wind into fairy chimneys, hollowed into homes, churches and whole underground cities. Seljuk caravanserais lined the roads." },
  constantinople: { today: "Istanbul, Türkiye", goods: "Silk cloth, gold, glassware",
    text: "Capital of Byzantium and the western end of the road. Hagia Sophia, finished in 537, had the largest dome in the world for nearly a thousand years." },
};
// Townsfolk strolling near a landmark: place, offset from it, how far they wander, ms per stroll, which clothes.
const FOLK = [
  ["samarkand", -42, 30, 14, 36000, 0], ["samarkand", 46, 28, 10, 42000, 1], ["samarkand", -8, 40, 18, 50000, 2],
  ["kashgar", -46, 34, 12, 38000, 1], ["kashgar", 40, 32, 12, 46000, 0], ["bukhara", -40, 34, 12, 39000, 2],
  ["constantinople", -44, 38, 12, 40000, 2], ["constantinople", 52, 30, 14, 44000, 1],
  ["changan", -52, 38, 14, 41000, 0], ["changan", -74, 18, 10, 47000, 1], ["taxila", 40, 30, 12, 43000, 2],
];
// Boats: from, to, ms per crossing, size.
const BOATS = [];
const ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"];
// A banner colour for each space, so its caravans can be told apart on the road.
const BANNERS = ["#c8452e", "#2f6fb5", "#3f8f4f", "#d9a336", "#8a4fb0", "#d9712b", "#2f9c98", "#c04f86"];
const WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

// Who is selected, followed and read about is one choice for every copy, so the sidebar and the map agree.
const pick = { selected: null, follow: null, journal: null, book: false, trace: null, focus: null };

let pokes = 0;
const poke = () => setShared("silk-road.pick", ++pokes);

function typeOf(a) {
  let h = 0;
  for (const ch of a.address) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return TYPES[h % TYPES.length];
}

const hm = (h) => `${String(Math.floor(h)).padStart(2, "0")}:${String(Math.floor((h % 1) * 60)).padStart(2, "0")}`;
const spaced = (s) => s.split("").join(" ");

// Screenshots for the public repo swap real agent names for made-up ones, on screen only.
const masked = (s) => (BENCH?.names ? String(s).replace(new RegExp(Object.keys(BENCH.names).join("|"), "g"), (m) => BENCH.names[m]) : s);
const helperName = (k) => masked(k.name || k.template || k.program?.name || k.address);
const nameOf = (a) => masked(realName(a));
const titled = (s) => s.toLowerCase().replace(/(^|[\s-])\p{L}/gu, (m) => m.toUpperCase());

// Whether a route is at sea at a fraction of its length, by the road it is on there.
const seaAt = (r, d) => {
  const km = d * r.km, seg = r.segs.find((g) => km < g.k1) ?? r.segs.at(-1);
  return !!seg && !!EDGES[seg.edge]?.sea;
};

// A party's members in a few words: who rides, who rests and who needs you.
const tally = (p) => [[p.working, p.sea ? "sailing" : "riding"], [p.resting.length, "resting"], [p.attention.length, p.attention.length === 1 ? "needs you" : "need you"]]
  .filter(([n]) => n > 0).map(([n, word]) => `${n} ${word}`).join(" · ");

// One member of a party: its own part in it, and where the party is.
function partyStory(a, trip, now, p, { leg, near, from, bound }) {
  const role = p.roles.get(a.address);
  const others = p.working - (role === "scout" ? 1 : 0), riding = p.working ? `${p.working} ${p.sea ? "sailing" : "riding"}` : p.sea ? "at anchor" : CAMP_WORD[p.stage];
  if (p.sea && role === "scout") return { line: `At sea, working the ship · bound for ${bound}`, sub: `${from} · ${others ? `${others} more of the crew` : "the only one working"}` };
  if (p.sea && role === "resting") {
    return { line: p.working ? `A passenger at sea · near ${near}` : `At anchor near ${near}`, sub: `${from} · ${a.status === "done" ? "its work is done, look when you can" : "joins the crew when work begins"}` };
  }
  if (role === "error") return { line: `Its work has failed, near ${near}`, sub: `${from} · look at its terminal · party ${riding}`, alarm: true };
  if (role === "waiting") {
    return { line: `Waiting for your word near ${near}`, sub: `${from} · ${duration(now - (a.since ?? now))} · party ${riding}`, alarm: true };
  }
  if (role === "scout") {
    return { line: trip.back ? `Riding ahead, homeward to ${bound}` : `Riding ahead · ${leg}, bound for ${bound}`,
      sub: `${from} · ${others ? `${others} more riding` : "the only one working"}` };
  }
  const done = a.status === "done" ? "its work is done, look when you can" : "rides out when work begins";
  if (p.working) return { line: `Resting in the wagon · near ${near}`, sub: `${from} · ${done}` };
  if (fresh(trip)) return { line: `At the gates of ${homeName(trip)}`, sub: `Waiting for the first journey · ${done}` };
  return { line: `In camp near ${near} · ${CAMP_WORD[p.stage]}`, sub: `${from} · ${done}` };
}

// Where a party's camp has got to since the last of them stopped.
const CAMP_WORD = { halted: "halted", fire: "fire lit", tents: "tents pitched", settled: "camped for the night" };

function story(a, trip, now, p = null) {
  const { leg, near } = stopAt(trip), from = kmFrom(trip), bound = routeFor(trip).stops.at(-1).name;
  if (p) return partyStory(a, trip, now, p, { leg, near, from, bound });
  if (camped(a) && fresh(trip)) return { line: `Camped at the gates of ${homeName(trip)}`, sub: "Waiting for its first journey" };
  const inn = lodging(a, trip)?.name;
  if (a.status === "idle") return { line: inn ? `Resting at the caravanserai in ${inn}` : `Resting in camp near ${near}`, sub: `${from} · rides on when work begins` };
  if (a.status === "done") {
    return { line: inn ? `Lodging at the caravanserai in ${inn}` : `Made camp near ${near}`, sub: `${from} · its work is done, look when you can` };
  }
  if (a.status === "blocked") {
    const storm = stormAt(trip) === "snow" ? "snowstorm" : "sandstorm";
    const what = ["", "a wheel has broken", "vultures are gathering", `a ${storm} is closing in`][troubleOf(a, now)];
    return { line: `Halted near ${near}: ${what}`, sub: `${from} · waiting ${duration(now - (a.since ?? now))} for your word`, alarm: true };
  }
  return { line: trip.back ? `Homeward to ${bound} · near ${near}` : `${leg} · near ${near}, bound for ${bound}`,
    sub: `${from} · ${duration(trip.worked + (now - (trip.from ?? now)))} on the road` };
}

// The light on the road: the sun rises and sets as it does at this latitude on this date, by the local clock.
function sky(now, mode) {
  const date = new Date(now);
  const n = Math.floor((date - new Date(date.getFullYear(), 0, 0)) / 864e5);
  const decl = (-23.44 * Math.cos((2 * Math.PI * (n + 10)) / 365) * Math.PI) / 180;
  const half = (Math.acos(-Math.tan((LAT * Math.PI) / 180) * Math.tan(decl)) * 12) / Math.PI;
  const rise = 12 - half, set = 12 + half;
  const hour = { dawn: rise - 0.15, noon: 12.5, dusk: set + 0.1, night: 23.5 }[mode] ?? date.getHours() + date.getMinutes() / 60;
  const ramp = (x, a, b) => Math.max(0, Math.min(1, (x - a) / (b - a)));
  const night = Math.max(1 - ramp(hour, rise - 0.9, rise + 0.5), ramp(hour, set - 0.5, set + 0.9));
  const glow = (c) => Math.max(0, 1 - Math.abs(hour - c) / 1.2);
  const phase = ((((now / 864e5 - 10962.76) / 29.530588853) % 1) + 1) % 1;
  const name = night > 0.97 ? "Night" : glow(rise) > 0.25 ? "Dawn" : glow(set) > 0.25 ? "Dusk" : night > 0 ? "Twilight"
    : hour < 11 ? "Morning" : hour < 14 ? "Midday" : "Afternoon";
  return { hour, rise, set, night, dawn: glow(rise), dusk: glow(set), moon: Math.round(phase * 8) % 8,
    moonlight: (1 - Math.cos(2 * Math.PI * phase)) / 2, name };
}

// The point d (0 at Chang'an, 1 at Constantinople) along the classic road: where the merchants who are not yours ride.
const along = (d) => alongRoute(CLASSIC_ROUTE, d);

// Nothing glides: a glide makes Herdr redraw the window at the display's full rate. Slow movers are drawn afresh each redraw
// instead, a fraction of a pixel on, and what goes to and fro is a native loop, drawn at about 30 frames a second.
const glide = (el) => el;
// Nor does anything fade: values that change are drawn afresh each redraw, and a fade restarted every redraw never ends.
const fade = (el) => el;

// The light of the hour: [angle, colour, from %, alpha, to %, alpha] for each wash laid over the view.
const RECT = () => PathBuilder.fill().move_to("0%", "0%").line_to("100%", "0%").line_to("100%", "100%").line_to("0%", "100%").close().build();
const HAZE = {
  "atmosphere.svg": [[180, "#f4ecd8", 0, 0.3, 30, 0], [180, "#140a04", 66, 0, 100, 0.32], [225, "#ffe2a0", 0, 0.38, 45, 0]],
  "dawn.svg": [[270, "#ff9e7a", 0, 0, 100, 0.26], [270, "#ffc98a", 0, 0.62, 75, 0]],
  "dusk.svg": [[90, "#7a3a8a", 0, 0, 100, 0.26], [90, "#ff8a4a", 0, 0.62, 75, 0]],
};

// The modelled sprites are pictures; the rest are drawn as shapes.
const MODELLED = /^(camel|horse|monk|packcamel|packhorse|hero-camel|hero-horse|wagon|folk-\d|sheep|yak|inn|tent|bales|wheel|skiff|raft|guffa|felucca|fisher|washer|heron|duck|buffalo|icefisher|beacon)\b/;
// The modelled sprites that have a night mask to darken them with.
const MASKED = /^(camel|horse|monk|packcamel|packhorse|hero-camel|hero-horse|wagon|folk-\d|tent|bales)\b/;
const art = (name) => `${ART}/${name}.${MODELLED.test(name) ? "png" : "svg"}`;

// Caravans stand above the night's lamplight, or lit windows would show through them, so they carry their own share
// of the dark: their silhouette in the night's colour, as strong as the veil over the land. Set as each frame is drawn.
const NIGHT = "#090f2c";
let shadeNow = 0;
const shadow = (name, w, h) => svg(`${ART}/mask-${name}.svg`).absolute().top(0).left(0).w(w).h(h).text_color(NIGHT);

// The beacon of another machine: lit while it is connected, yellow when it wants a login, cold while it is silent.
const YELLOW = "#f0cf5a", FAINT = 0.55;
const flame = (state, size) => state === "lit" ? image(`${ART}/fire.svg`).w(size).h(size).flex_none()
  : svg(`${ART}/fire.svg`).w(size).h(size).flex_none().text_color(state === "login" ? YELLOW : "#6f6a78");

// Two poses swapped by native loops. With animation off, one pose: two left standing would show through each other.
function twoFrames(a, b, period, w, h, dim = false) {
  if (quiet()) {
    const pose = motion.step && motion.pose ? b : a;
    return dim ? still(pose, w, h) : div().relative().w(w).h(h).flex_none().child(image(art(pose)).absolute().top(0).left(0).w(w).h(h));
  }
  const first = poseBlend(period, false), second = poseBlend(period, true);
  return div().relative().w(w).h(h).flex_none()
    .child(image(art(a)).absolute().top(0).left(0).w(w).h(h).loop("opacity", first))
    .child(image(art(b)).absolute().top(0).left(0).w(w).h(h).loop("opacity", second))
    .when(dim && shadeNow > 0.02, (el) => el.child(div().absolute().top(0).left(0).w(w).h(h).opacity(shadeNow)
      .child(shadow(a, w, h).loop("opacity", first))
      .child(shadow(b, w, h).loop("opacity", second))));
}

// A still sprite that darkens with the night.
function still(name, w, h) {
  return div().relative().w(w).h(h).flex_none().child(image(art(name)).absolute().top(0).left(0).w(w).h(h))
    .when(shadeNow > 0.02, (el) => el.child(shadow(name, w, h).opacity(shadeNow)));
}

// The road in cross-section, drawn as shapes so it stays sharp: two far ranges behind, snow on their tops, then the
// land in the colours of the ground beside the road, darker with depth. Each piece is [left, top, w, h, path, fill].
// The strip's land for each road, built by a timer since it is too slow for a render; shared by every copy of the mod.
const RELIEF = { job: null, done: new Map() };
const SEASONS = ["spring", "summer", "autumn", "winter"], SNOWLINE = [4300, 4900, 4400, 3300];
function relief(route, inner, top, plotH, which) {
  const step = Math.max(2, inner / 700), n = Math.ceil(inner / step) + 1;
  const yOf = (alt) => top + plotH - riseOf(alt, plotH), floor = top + plotH + 2;
  const xs = [], alts = [], kms = [];
  for (let i = 0; i < n; i++) {
    const x = Math.min(inner, i * step);
    xs.push(x); alts.push(alongRoute(route, x / inner).alt); kms.push((x / inner) * route.km);
  }
  const rand = (k, seed) => {
    let v = Math.imul(k ^ Math.imul(seed, 374761393), 668265263);
    v = Math.imul(v ^ (v >>> 13), 1274126177);
    return ((v ^ (v >>> 16)) >>> 0) / 4294967296;
  };
  const noise = (t, seed) => { const i = Math.floor(t), f = t - i, u = f * f * (3 - 2 * f); return rand(i, seed) * (1 - u) + rand(i + 1, seed) * u; };
  const ridge = (t, seed) => 1 - Math.abs(2 * noise(t, seed) - 1);
  const sum = [0];
  for (const a of alts) sum.push(sum[sum.length - 1] + a);
  const reach = Math.round(44 / step), near = alts.map((_, i) => {
    const lo = Math.max(0, i - reach), hi = Math.min(n, i + reach + 1);
    return (sum[hi] - sum[lo]) / (hi - lo);
  });
  const range = (lift, seed) => alts.map((_, i) => {
    const a = near[i] * 0.8 + lift + ridge(kms[i] / 430, seed) * 1100 + ridge(kms[i] / 120, seed + 1) * 520 + ridge(kms[i] / 32, seed + 2) * 190;
    return yOf((ALT_TOP * (1 - Math.exp((-a / ALT_TOP) * 1.5))) / 0.78);
  });
  const farther = range(900, 91), far = range(250, 81), land = alts.map(yOf);
  const shape = (upper, lower, i0 = 0, i1 = n - 1, dx = 0) => {
    const pts = [];
    for (let i = i0; i <= i1; i++) pts.push([xs[i] - dx, upper[i]]);
    for (let i = i1; i >= i0; i--) pts.push([xs[i] - dx, lower(i)]);
    return PathBuilder.fill().add_polygon(pts, true).build();
  };
  const H = floor + 2, whole = (upper, lower, fill) => [0, 0, inner, H, shape(upper, lower), fill];
  const grad = (angle, a, b) => Background.linear_gradient(angle, Background.stop(a, 0), Background.stop(b, 1));
  const snowFar = far.map((y, i) => Math.max(y, yOf(3800 + (noise(kms[i] / 60, 84) - 0.5) * 700)));
  const snowLand = land.map((y, i) => Math.max(y, yOf(SNOWLINE[which] + (noise(kms[i] / 40, 86) - 0.5) * 500)));
  const pieces = [
    whole(farther, () => floor, "#4c568452"),
    whole(far, () => floor, grad(180, "#5c668ed0", "#5c668e40")),
    whole(far, (i) => snowFar[i], "#d4dbeec0"),
    whole(land, () => floor, grad(180, "#5e4a3a", "#18131a")),
  ];
  // The ground's own colours along the road, blended from one sample to the next.
  const hex = (c) => [1, 3, 5].map((k) => parseInt(c.slice(k, k + 2), 16));
  const css = (rgb, a = 1) => `#${rgb.map((v) => Math.round(v).toString(16).padStart(2, "0")).join("")}${Math.round(a * 255).toString(16).padStart(2, "0")}`;
  const marks = [], span = Math.max(14, route.km * 12 / inner);
  for (const [km, colours] of route.tints) {
    const last = marks[marks.length - 1], rgb = hex(colours[which]);
    if (last && km - last.km0 < span) { last.sum = last.sum.map((v, k) => v + rgb[k]); last.n++; last.km = km; }
    else marks.push({ km0: km, km, sum: rgb, n: 1 });
  }
  const stops = marks.map((m) => ({ x: Math.min(inner, ((m.km0 + m.km) / 2 / route.km) * inner), rgb: m.sum.map((v) => v / m.n) }));
  if (stops.length) stops.unshift({ x: 0, rgb: stops[0].rgb }), stops.push({ x: inner, rgb: stops[stops.length - 1].rgb });
  const body = [94, 74, 58], mix = (rgb, t) => rgb.map((v, k) => v * (1 - t) + body[k] * t);
  for (let k = 1; k < stops.length; k++) {
    const a = stops[k - 1], b = stops[k];
    const i0 = Math.max(0, Math.floor(a.x / step)), i1 = Math.min(n - 1, Math.ceil(b.x / step));
    if (i1 <= i0) continue;
    const left = xs[i0], w = Math.max(1, xs[i1] - left);
    pieces.push([left, 0, w, H, shape(land, (i) => Math.min(floor, land[i] + 16), i0, i1, left), grad(90, css(mix(a.rgb, 0.55), 0.85), css(mix(b.rgb, 0.55), 0.85))]);
    pieces.push([left, 0, w, H, shape(land, (i) => Math.min(floor, land[i] + 6), i0, i1, left), grad(90, css(a.rgb), css(b.rgb))]);
  }
  pieces.push(whole(land, (i) => snowLand[i], "#eef2f8e6"));
  pieces.push([0, 0, inner, H, PathBuilder.stroke(1).add_polygon(xs.map((x, i) => [x, land[i]]), false).build(), "#fff1cf70"]);
  const lines = PathBuilder.stroke(1).dash_array([2, 6]);
  for (const m of [1000, 2000, 3000, 4000]) lines.move_to(0, yOf(m)).line_to(inner, yOf(m));
  pieces.push([0, 0, inner, H, lines.build(), "#ece0c42a"]);
  return pieces;
}

// Where along its stretch a river's name may go, nearest the middle first.
const SLIDES = [0, ...Array.from({ length: 9 }, (_, i) => [(i + 1) * 0.05, -(i + 1) * 0.05]).flat()];

// Names the map already shows another way, which a lake's name must not repeat.
const TOWN_NAMES = new Set([...NETWORK.map((p) => p.name), ...REGION_NAMES.map(([text]) => text)].map((n) => n.toLowerCase()));

// Everything on the map with a name, for the search: what it is, where, and the card it opens.
let NAMED = null;
function named() {
  if (NAMED) return NAMED;
  const card = (p) => (LANDMARK_AT[p.id] ? `l:${LANDMARK_AT[p.id]}` : VILLAGE_AT[p.name] ? `v:${p.name}` : `p:${p.id}`);
  const out = [
    ...NETWORK.filter((p) => p.kind !== "edge").map((p) => ({ name: p.name, kind: p.home ? "home city" : KINDS[p.kind].toLowerCase(), x: p.x, y: p.y, card: card(p) })),
    ...LANDMARKS.map((m) => ({ name: m.name === PLACE[m.place]?.name ? `${m.name}, ${m.what}` : m.name, kind: "landmark", x: SITES[m.key][0], y: SITES[m.key][1], card: `l:${m.key}` })),
    ...PEAKS.map((k) => ({ name: k.name, kind: `peak, ${thousands(k.alt)} m`, x: k.x, y: k.y, card: `k:${k.id}` })),
    ...LAKE_NAMES.map(([name, x, y]) => ({ name, kind: "lake", x, y, card: null })),
    ...RANGE_LINES.map(([text, , line]) => { const m = line[line.length >> 1]; return { name: titled(text), kind: "mountain range", x: m[0], y: m[1], card: `m:${text}|${Math.round(m[0])}|${Math.round(m[1])}` }; }),
    ...REGIONS.map(([text, x, y]) => ({ name: titled(text), kind: RANGE_NOTES[text] ? "mountain range" : "land or sea", x, y, card: `g:${text}` })),
    ...KINGDOMS.map(([text, x, y, title]) => ({ name: title, kind: "land of old", x, y, card: `q:${text}` })),
  ];
  const rivers = new Map();
  for (const [name, pts] of RIVER_LINES) if (!rivers.has(name) || pts.length > rivers.get(name).length) rivers.set(name, pts);
  for (const [name, pts] of rivers) {
    const m = pts[pts.length >> 1];
    out.push({ name: name === "Yellow River" ? name : `${name} river`, kind: "river", x: m[0], y: m[1], card: `r:${name}|${Math.round(m[0])}|${Math.round(m[1])}` });
  }
  return (NAMED = out);
}
const findPlaces = (q) => {
  const s = (q ?? "").trim().toLowerCase();
  if (!s) return [];
  const hits = named().filter((r) => r.name.toLowerCase().includes(s));
  return hits.sort((a, b) => (b.name.toLowerCase().startsWith(s) - a.name.toLowerCase().startsWith(s)) || a.name.length - b.name.length);
};

// A layer of the map, unless bench.js switches it off to measure what it costs.
// While the map is open as a dialog over the band, the band behind it keeps only its ground.
let DIALOG_AT = 0, COVERED = false;
const COVER_BEAT = 2500, PANEL_FIRST = 1000;
// Builds a layer's pieces on first use only, so a layer that is switched off or hidden costs nothing.
const once = (make) => { let v; return () => (v ??= make()); };
// Each layer animates only if the copy's mode lets it (see motion.js); MOVING is set as each frame is drawn.
let MOVING = null;
const show = (layer, make) => ((motion.hidden && layer !== "ground") || BENCH?.off?.includes(layer) ? []
  : hush(!!MOVING && !MOVING.has(layer), make));

// A line of the map measured along its length: the point any distance along it, and whether a ridge hides a stretch.
function measure(pts) {
  const cum = [0];
  for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const index = (d) => { let lo = 0, hi = pts.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (cum[m] <= d) lo = m; else hi = m; } return lo; };
  return {
    len: cum[cum.length - 1],
    at(d) {
      const i = index(Math.max(0, Math.min(cum[cum.length - 1], d))), j = Math.min(pts.length - 1, i + 1), t = cum[j] > cum[i] ? (d - cum[i]) / (cum[j] - cum[i]) : 0;
      return [pts[i][0] + (pts[j][0] - pts[i][0]) * t, pts[i][1] + (pts[j][1] - pts[i][1]) * t];
    },
    hidden(a, b) { for (let i = index(a); i <= index(b) + 1 && i < pts.length; i++) if (pts[i][2]) return true; return false; },
  };
}

// "Still map": every animation and glide stands still, for when the map should cost next to nothing. The element
// functions are shared with other mods, so it holds only while this mod is drawing (see motion.js). Each load wraps
// the original afresh, so the wrapper of an earlier load never outlives it.
motion.still = BENCH && "still" in BENCH ? BENCH.still : localStorage.getItem("still") === "1";
for (const el of [div(), image(""), svg("")]) {
  for (const name of ["loop", "transition", "spring"]) {
    let proto = Object.getPrototypeOf(el);
    while (proto && !Object.prototype.hasOwnProperty.call(proto, name)) proto = Object.getPrototypeOf(proto);
    if (!proto) continue;
    const real = proto[name].real ?? proto[name];
    const wrapped = function (...args) { return quiet() ? this : real.apply(this, args); };
    wrapped.real = real;
    proto[name] = wrapped;
  }
}
const setStill = (on) => { motion.still = on; localStorage.setItem("still", on ? "1" : "0"); };

export default class SilkRoad extends View {
  init(_props, cx) {
    // Laid into a layout this mod is the road in the status bar. Opened as an overlay, or given room, it is the map.
    const role = props()?.role;
    this.role = role === "map" || role === "caravanserai" ? role : null;
    this.bar = !props()?.overlay && !this.role && !checking();
    this.size = { width: 1300, height: 1000 };
    this.measured = false;
    this.look = { x: 0, y: 0 };
    this.pin = null;
    this.pinnedAt = 0;
    this.hover = null;
    this.zoom = 1;
    this.cam = { x: WORLD.w / 2, y: WORLD.h / 2 };
    this.cut = 0;
    this.drag = null;
    this.wheel = 0;
    this.mode = null;
    this.view = null;
    this.keys = cx.focus_handle();
    this.trips = {};
    this.events = [];
    this.fog = {};
    this.fogShown = new Set();
    this.whole = localStorage.getItem("whole") === "1";
    this.fogSeen = localStorage.getItem("fogSeen");
    this.visit = null;
    try { this.bannerOf = JSON.parse(localStorage.getItem("banners") ?? "{}") ?? {}; } catch { this.bannerOf = {}; }
    try { this.told = JSON.parse(localStorage.getItem("told") ?? "{}") ?? {}; } catch { this.told = {}; }
    try { this.folded = new Set(JSON.parse(localStorage.getItem("folded") ?? "[]")); } catch { this.folded = new Set(); }
    tuneIn();
    this.said = new Map();
    // The band opens on Ride Along unless it was last left on the map. The dialog always opens on the map.
    this.cinema = false;
    this.rideDue = this.role === "map" && (BENCH?.ride ?? localStorage.getItem("ride") !== "0");
    this.rideElapsed = 0;
    this.rideAt = null;
    // The map opens where it was last left: the same zoom, the same spot, the same traveller followed.
    try {
      const kept = JSON.parse(localStorage.getItem("view") ?? "null");
      if (kept && ZOOMS.includes(kept.zoom)) {
        this.zoom = kept.zoom;
        if (kept.cam) this.cam = kept.cam;
        if (pick.selected == null) {
          this.follow = kept.follow ?? null;
          this.selected = kept.selected ?? null;
        }
        this.kept = JSON.stringify(kept);
      }
    } catch { /* a view that cannot be read is not restored */ }
    // tools/cpu_check.py and screenshots open the map at a set view through bench.js.
    if (BENCH?.zoom && (props()?.overlay || BENCH.band)) Object.assign(this, { zoom: BENCH.zoom, cam: { x: BENCH.x, y: BENCH.y }, follow: null, pin: BENCH.pin ?? null, search: BENCH.search ?? null, searchAt: 0, stripX: BENCH.stripX ?? null, whole: BENCH.whole ?? this.whole, mode: BENCH.mode ?? null });
    if (checking()) return;
    if (this.bar) initBar(this, cx);
    else this.unroll(cx);
  }

  // The band behind uncovers at its next one-second check, not after the heartbeat lapses.
  async close() {
    if (props()?.overlay) DIALOG_AT = 0;
    if (!checking()) closeWorld(this);
  }

  label(a) { return nameOf(a); }

  // Whether an expedition has ever passed a place: then it keeps its name, whatever the fog does.
  found(id) { return !!(id && this.book?.ledger?.discoveries[id]); }

  toggleBook(cx) {
    pick.book = !pick.book;
    poke();
    cx.notify();
  }

  // Shows an expedition's road on the map, or stops showing it.
  trace(id, cx) {
    pick.trace = pick.trace === id ? null : id;
    poke();
    cx.notify();
  }

  get selected() { return pick.selected; }
  set selected(v) { pick.selected = v; }
  get follow() { return pick.follow; }
  set follow(v) { pick.follow = v; }
  get journal() { return pick.journal; }
  set journal(v) { pick.journal = v; }

  // Starts the map: its clock, and as a dialog the keyboard and a famous traveller's card if one is passing ungreeted.
  // One timer per copy, rescheduled each time by the copy's mode (motion.js): it keeps the heartbeats, builds the
  // strip's land between redraws, and asks for a redraw when one is due. Input redraws at once, through the handlers.
  unroll(cx) {
    this.bar = false;
    this.drawnAt = 0;
    let beatTask;
    const beat = (cx) => {
      const now = Date.now(), win = window();
      // A heartbeat, not the dialog's draws, says the dialog is open: a still or quiet dialog draws rarely.
      if (props()?.overlay) DIALOG_AT = now;
      if (this.role !== "caravanserai" && win?.visible) mapDraws(now);
      const away = !this.attended(win), covered = now - DIALOG_AT < COVER_BEAT;
      const changed = away !== motion.paused || covered !== COVERED;
      motion.paused = away;
      COVERED = covered;
      ask(now, cx, poke);
      this.hear(now);
      const job = RELIEF.job;
      if (job) {
        RELIEF.job = null;
        RELIEF.done.set(job.key, relief(...job.args));
        if (RELIEF.done.size > 12) RELIEF.done.delete(RELIEF.done.keys().next().value);
      }
      const mode = this.modeNow(now), pace = this.paceNow(mode, now);
      // Hidden copies may skip render entirely. Drop their local time anchor
      // here so the first frame back never tries to catch up with the journey.
      if (mode === "hidden" || mode === "inactive" || motion.still) this.rideAt = null;
      const remaining = this.drawnAt + pace - now;
      const due = changed || job || remaining <= Math.min(50, pace / 4);
      if (due) cx.notify();
      // An input redraw can land just before this beat. Wait out the balance
      // instead of dropping a whole frame. Never queue catch-up renders.
      const delay = due ? pace : remaining;
      beatTask = cx.timer.after(Math.min(this.role === "caravanserai" ? PACE.panel : 1000, delay), beat);
    };
    // When the user wakes a calm band there can be nearly a second left
    // on its heartbeat. Replace the pending task so the first frame is on time.
    this.restartBeat = (cx, delay) => {
      beatTask?.cancel();
      beatTask = cx.timer.after(delay, beat);
    };
    this.restartBeat(cx, this.role === "caravanserai" ? PANEL_FIRST : 0);
    if (!this.role) {
      const visit = visitsAt(Date.now()).find((v) => !this.met(v));
      if (visit) this.meet(visit);
      cx.timer.after(250, () => this.keys.focus());
    }
    cx.notify();
  }

  hear(now) {
    (this.ear ??= new Ear()).listen(now);
  }

  // Whether to animate as if Herdr were the front window.
  attended(win) {
    return !!BENCH?.awake || win?.active !== false || option("unfocused") === "play";
  }

  modeNow(now) {
    const win = window();
    return modeOf({ role: this.role, overlay: !!props()?.overlay, visible: win?.visible !== false, active: this.attended(win),
      covered: COVERED, follow: this.follow, touched: this.touched, lively: BENCH?.lively ?? option("activity") === "lively", now });
  }

  // Still holds redraws to the pace of work: the map changes as caravans move, not as things sway.
  paceNow(mode, now) {
    if (["work", "observe", "explore"].includes(mode) && !motion.still && this.ear?.running(now)) return 80;
    if (this.cinema && !motion.still && ["work", "observe", "explore"].includes(mode)) {
      // A party rides on while any of its members works, whoever is followed.
      const list = agents(), chosen = list.find((a) => a.address === this.selected);
      const moving = chosen && (this.parties ? list.some((a) => a.space === chosen.space && a.status === "working") : chosen.status === "working");
      return moving ? FRAME : CAMP_FRAME;
    }
    const calm = motion.still && (mode === "explore" || mode === "observe") ? "work" : mode;
    const moving = calm === "work" && (agents().some((a) => a.status === "working") || visitsAt(now).length > 0);
    return paceOf(calm, moving);
  }

  // A touch of the band wakes it for a while. True if it was calm, so the caller redraws.
  touch(cx) {
    const was = this.touched ?? -Infinity;
    this.touched = Date.now();
    const woke = this.role === "map" && this.touched - was >= TOUCH;
    if (woke && !this.cinema && !motion.still) this.restartBeat?.(cx, PACE.explore);
    return woke;
  }

  // Animated if the copy's mode lets bodies move, or for a short while after a caravan comes to need you. Otherwise a
  // working caravan steps between its poses at each redraw, which costs nothing between redraws.
  animated(a, make) {
    // A party pulses when any of its members has just come to need you.
    const who = this.at?.get(a.address)?.party?.attention ?? [a];
    const burst = who.some((m) => m.status === "blocked" && Date.now() - (m.since ?? 0) < BURST);
    const free = !MOVING || MOVING.has("bodies") || burst;
    return hush(!free, make, !free && a.status === "working");
  }

  setJournal(address, cx) {
    this.journal = this.journal === address ? null : address;
    poke();
    cx.notify();
  }

  // Close-up zoom for riding along: the band is already zoomed in to fill its width.
  closeUp() {
    return this.role === "map" ? ZOOMS[1] : ZOOMS[2];
  }

  // Opens a famous traveller's card and remembers that this journey of theirs has been greeted.
  meet(visit) {
    this.pin = `f:${visit.who.key}`;
    this.pinnedAt = Date.now();
    if (!this.met(visit)) localStorage.setItem("met", JSON.stringify([visit.slot, ...this.metSlots()].slice(0, 12)));
  }

  metSlots() {
    try { const m = JSON.parse(localStorage.getItem("met") ?? "[]"); return Array.isArray(m) ? m : []; } catch { return []; }
  }

  met(visit) { return this.metSlots().includes(visit.slot); }

  // The expedition a traveller of history rides with now, if any: who keeps them company, by space.
  companionOf(spaceId, now) {
    const l = this.book?.ledger, e = l?.settings.style === "expedition" ? expeditionOf(this.book, spaceId) : null;
    if (!e) return null;
    const key = e.companion?.key ?? (e.parted && now - e.parted.at < FAREWELL ? e.parted.key : null), who = key && FAMOUS.find((f) => f.key === key);
    return who ? { e, who, key, kind: who.kind, name: who.name, since: e.companion?.since ?? e.parted.at, parting: e.companion ? null : e.parted.at } : null;
  }

  // Where on the map a traveller of history riding with a party is: beside its first member.
  besideOf(v, list, at) {
    const a = list.find((x) => this.companionOf(x.space, Date.now())?.key === v.who.key && !this.companionOf(x.space, Date.now()).parting);
    return a ? at.get(a.address) ?? null : null;
  }

  // What travellers of history keeping company with an expedition say, and what its party answers (companions.js).
  withCompany(said, list, now) {
    const l = this.book?.ledger, done = new Set();
    for (const a of list) {
      if (done.has(a.space)) continue;
      done.add(a.space);
      const c = this.companionOf(a.space, now);
      if (!c) continue;
      const camped = !list.some((x) => x.space === a.space && x.status === "working");
      for (const [speaker, text] of conversation(l, c.e, c.who, now, camped)) said.set(speaker === "famous" ? `famous:${c.key}` : a.address, text);
    }
    return said;
  }

  // The next few places your caravans will reach, for word of travellers of history coming their way.
  ahead(list) {
    return list.flatMap((a) => {
      const t = this.trips?.[a.address];
      return t ? routeFor(t).stops.filter((x) => x.d > t.d).slice(0, 4).map((x) => x.id) : [];
    });
  }

  // The traveller of history the map speaks of first: the one pinned or ridden with, else one not yet greeted, else the
  // one who set out last.
  featured(visits) {
    const key = this.pin?.startsWith("f:") ? this.pin.slice(2) : this.follow?.startsWith("famous:") ? this.follow.slice(7) : null;
    return visits.find((v) => v.who.key === key) ?? visits.find((v) => !this.met(v)) ?? visits.at(-1) ?? null;
  }

  // Which tale a traveller tells: the first at a first meeting, then the next one on each later visit or asking.
  taleOf(v, step = 0) {
    const was = this.told[v.who.key];
    const at = was ? (was.at + (was.slot === v.slot ? 0 : 1) + step) % v.who.tales.length : 0;
    if (!was || was.slot !== v.slot || step) {
      this.told[v.who.key] = { slot: v.slot, at };
      localStorage.setItem("told", JSON.stringify(this.told));
    }
    return at;
  }

  toggleWhole(cx) {
    this.whole = !this.whole;
    localStorage.setItem("whole", this.whole ? "1" : "0");
    cx.notify();
  }

  rideFamous(cx, key) {
    this.follow = this.follow === `famous:${key}` ? null : `famous:${key}`;
    if (this.follow && this.zoom < this.closeUp()) this.zoom = this.closeUp();
    this.cut++;
    this.pinnedAt = Date.now();
    poke();
    cx.notify();
  }

  // Every space keeps the banner colour it was first given.
  bannersFor(list) {
    const kept = this.bannerOf, live = new Set(list.map((a) => a.space));
    let dirty = false;
    if (list.length) for (const id of Object.keys(kept)) if (!live.has(id)) { delete kept[id]; dirty = true; }
    for (const id of live) {
      if (id in kept) continue;
      const used = new Set(Object.values(kept));
      const free = BANNERS.findIndex((_c, i) => !used.has(i));
      kept[id] = free >= 0 ? free : Object.keys(kept).length % BANNERS.length;
      dirty = true;
    }
    if (dirty) localStorage.setItem("banners", JSON.stringify(kept));
  }

  banner(a) {
    return BANNERS[this.bannerOf[a.space] ?? 0];
  }

  // Where the ambience comes from: the caravan riding along, or the one the camera follows, or else the one selected.
  whereAbout(chosen, now) {
    const s = seasonOn(today(now)), season = s.t >= 0.5 ? s.to : s.from, sk = sky(now, this.mode);
    const around = (trip, kind, moving, wagon, still) => {
      const l = landscape(trip, season), sea = l.biome === "sea";
      const town = l.site && ["city", "town", "port"].includes(l.site.kind) ? Math.abs(l.site.delta) : null;
      return { biome: l.biome, terrain: l.terrain, alt: l.altitude, land: (l.site ?? l.prev ?? l.next)?.land, season, kind, sea, moving, wagon,
        camped: still && !sea, night: sk.night > 0.5, dusk: sk.dusk > 0.25, town, arrive: town != null && town < 8,
        river: l.crossing ? Math.abs(l.crossing.delta) : null, frozen: !!l.crossing?.ice && season === "winter", cinema: this.cinema };
    };
    if (this.follow?.startsWith("famous:") && !this.cinema) {
      const v = visitAt(now, this.follow.slice(7));
      return v ? around({ path: v.route.path, d: v.d }, v.who.kind, true, false, false) : null;
    }
    const a = (this.cinema && chosen) || agents().find((x) => x.address === this.follow) || chosen, t = a && this.trips[a.address];
    if (!t) return null;
    const p = this.parties?.get(a.space), moving = p ? p.working > 0 : a.status === "working";
    return around(t, typeOf(a), moving, !!p, p ? !moving : camped(a));
  }

  dismiss() {
    const id = props()?.overlay;
    if (id) closeOverlay(id);
  }

  open(a) {
    this.dismiss();
    run("pane.focus", { pane: a.pane });
  }

  setHover(address, on, cx) {
    this.hover = on ? address : this.hover === address ? null : this.hover;
    cx.notify();
  }

  // A click on a name keeps its card open; a second click, or a click on the map, puts it away.
  togglePin(id, cx) {
    this.pin = this.pin === id ? null : id;
    this.pinnedAt = Date.now();
    cx.notify();
  }

  // What a card shows for a landmark ("l:"), a waystation ("v:"), a land or water ("g:"), a famous traveller ("f:")
  // or another machine ("t:").
  describe(id, list) {
    const key = id.slice(2);
    const near = (x, y) => {
      const who = list.filter((a) => { const q = this.at?.get(a.address); return q && Math.hypot(q.x - x, q.y - y) < 30; });
      return ["Travellers", who.length ? who.map(nameOf).join(", ") : "None here right now"];
    };
    const height = (p) => ["Height", `${thousands(p?.alt ?? 0)} m above the sea`];
    const rumour = (m, what, x, y, lift) => ({ title: m.name, badge: "", sub: "Uncharted", x, y, lift, rows: [["To chart it", "Send a caravan past"]],
      text: `Travellers speak of ${what} here. None of your caravans has passed this way in the last two days, so the map is dark.` });
    if (id[0] === "l") {
      const m = LANDMARKS.find((x) => x.key === key), place = PLACE[m?.place];
      const info = PLACES[key] ?? { today: place?.about, goods: place?.goods, text: place?.text };
      if (m && !this.known(...SITES[key]) && !this.found(m.place)) return rumour(m, "a great city", m.x, m.y, 20);
      const p = PLACE[m.place];
      const lm = LMS[key], [sx, sy] = SITES[key];
      return m && { title: m.name, badge: "", sub: `${info.today ?? ""} · ${m.what}`, text: info.text ?? "", x: m.x, y: m.y, lift: 20,
        beside: [sx - lm.ax, sy - lm.ay, sx - lm.ax + lm.w, sy - lm.ay + lm.h],
        rows: [["Traded", info.goods ?? "—"], height(p), ...roadsFrom(p), near(p.x, p.y)] };
    }
    if (id[0] === "t") return this.machineCard(this.machines?.find((m) => m.name === key));
    if (id[0] === "v") {
      const m = VILLAGES.find((x) => x.name === key), info = WAYS[key] ?? {};
      if (m && !this.known(m.x, m.y) && !this.found(NETWORK.find((x) => x.name === m.name)?.id)) return rumour(m, "a waystation", m.x, m.y + 5, 0);
      const p = NETWORK.find((x) => x.name === m.name);
      return m && { title: m.name, badge: "", sub: `${info.today ?? ""} · waystation`, text: info.text ?? "", x: m.x, y: m.y + 5, lift: 0,
        rows: [["Traded", info.goods ?? "—"], height(p), ...roadsFrom(p), near(m.x, m.y)] };
    }
    if (id[0] === "e") {
      const here = gatherings(Date.now()).find((g) => g.place === key);
      if (!here) return null;
      const [main, ...rest] = [...here.list].sort((a, b) => a.small - b.small);
      const spot = spotOf(key), dateOf = (day) => { const x = new Date(day * 864e5); return `${x.getUTCDate()} ${MONTHS[x.getUTCMonth()]}`; };
      const when = main.eve ? `From ${dateOf(main.start)}` : main.end > main.start ? `${dateOf(main.start)} to ${dateOf(main.end)}` : "Today";
      const elsewhere = main.at.filter((p) => p !== key).map(placeName);
      return { title: title(main.name), badge: main.small ? "" : "Festival", sub: `${main.eve ? "Coming soon" : "Under way"} in ${placeName(key)}`,
        text: main.text, x: spot.x, y: spot.y - 20, lift: 0,
        rows: [["When", when], ...(elsewhere.length ? [["Also in", elsewhere.join(", ")]] : []),
          ...rest.map((r) => ["Also here", `${title(r.name)}${r.eve ? ", soon" : ""}`])] };
    }
    if (id[0] === "r") {
      const [name, x, y] = key.split("|"), n = RIVER_NOTES[name];
      return { title: name === "Yellow River" ? name : `The ${name}`, badge: "", sub: n ? `River · about ${thousands(n[0])} km long` : "River",
        text: n?.[3] ?? "", x: +x, y: +y, lift: 0, beside: [+x, +y - 6, +x, +y + 4], pad: 30,
        rows: n ? [["Rises in", n[1]], ["Flows into", n[2]]] : [] };
    }
    if (id[0] === "m") {
      const [name, x, y] = key.split("|"), n = RANGE_NOTES[name];
      return { title: titled(name), badge: "", sub: "Mountain range", text: n?.[1] ?? "", x: +x, y: +y, lift: 0,
        beside: [+x, +y - 8, +x, +y + 8], pad: 40, rows: n ? [["Highest", n[0]]] : [] };
    }
    if (id[0] === "q") {
      const q = KINGDOMS.find((k) => k[0] === key);
      return q && { title: q[3], badge: "", sub: "A land of old", text: q[4], x: q[1], y: q[2], lift: 0, beside: [q[1], q[2] - 8, q[1], q[2] + 8], pad: 90, rows: [] };
    }
    if (id[0] === "k") {
      const k = PEAKS.find((x) => x.id === key);
      return k && { title: k.name, badge: "", sub: `${k.about} · ${k.range}`, text: k.text, x: k.x, y: k.y, lift: 10,
        beside: [k.x, k.y - 8, k.x, k.y], pad: 190,
        rows: [["Height", `${thousands(k.alt)} m above the sea`], ["Range", k.range]] };
    }
    if (id[0] === "p") {
      const p = NETWORK.find((x) => x.id === key);
      if (!p) return null;
      const kind = p.home ? "home city" : KINDS[p.kind].toLowerCase();
      // "Mountain pass between Kyrgyzstan and China" already says what it is.
      const says = p.about && p.about.toLowerCase().includes(kind.split(" ").pop().replace(/s$/, ""));
      const sub = p.about ? (says ? p.about : `${p.about} · ${kind}`) : KINDS[p.kind];
      if (p.kind !== "edge" && !this.known(p.x, p.y) && !this.found(p.id)) {
        return { title: p.name, badge: "", sub: "Uncharted", x: p.x, y: p.y, lift: 0,
          rows: [["To chart it", "Send a caravan past"]],
          text: `Travellers speak of a ${kind} here. None of your caravans has passed this way in the last two days, so the map is dark.` };
      }
      return { title: p.name, badge: "", sub, text: p.text, x: p.x, y: p.y, lift: 0,
        rows: [...(p.goods ? [["Traded", p.goods]] : []), ...(p.kind === "edge" ? [] : [height(p)]), ...roadsFrom(p),
          ...(p.kind === "edge" ? [] : [near(p.x, p.y)])] };
    }
    if (id[0] === "f") {
      const v = this.visits?.find((x) => x.who.key === key);
      if (!v) return null;
      const tale = this.taleOf(v), left = (at) => Math.max(1, Math.round((at - Date.now()) / 60000));
      return { title: v.who.name, badge: v.who.years, sub: v.who.role, text: v.who.tales[tale], famous: v, tale,
        rows: [["Journey", v.who.route], ["This stretch", `${v.from} to ${v.to}`],
          ["Now", v.stop ? `Stopping at ${v.stop.name}, for about ${left(v.stop.until)} more minutes` : `Near ${v.near}, bound for ${v.to}`]] };
    }
    const r = REGIONS.find((x) => x[0] === key), info = LANDS[key];
    if (r && !info && RANGE_NOTES[key]) {
      return { title: titled(key), badge: "", sub: "Mountain range", text: RANGE_NOTES[key][1], x: r[1], y: r[2], lift: 0, rows: [["Highest", RANGE_NOTES[key][0]]] };
    }
    return r && info && { title: info.name, badge: "", sub: info.kind, text: info.text, x: r[1], y: r[2], lift: 0, rows: [info.fact] };
  }

  select(address, cx) {
    this.selected = address;
    if (this.follow) this.follow = address;
    poke();
    cx.notify();
  }

  // Going to another terminal, by a click, a tab or a key, brings its caravan to the front as a click in the sidebar
  // does. A terminal with no agent brings its space's. Until the focus moves again, the map can pick another. A peek
  // has no pane, and leaves the map where it is.
  followFocus(list, parentOf) {
    const f = focused(), key = f?.pane && `${f.space}|${f.terminal}`;
    if (!key || key === pick.focus) return;
    const first = pick.focus == null;
    pick.focus = key;
    // A helper rides under the agent that started it.
    let lead = null;
    const seen = new Set();
    for (let at = f.terminal; at && !seen.has(at); at = parentOf.get(at)) {
      seen.add(at);
      if (list.some((a) => a.address === at)) lead = at;
    }
    if (!lead && !list.some((a) => a.address === this.selected && a.space === f.space)) {
      const p = this.parties?.get(f.space), mine = p ? [...p.attention, ...p.scouts, ...p.resting] : list.filter((a) => a.space === f.space);
      lead = mine[0]?.address;
    }
    if (!lead) return;
    this.selected = lead;
    // At the start the map stays where it was left, unless it was riding along with someone.
    if (!first || (this.follow && !this.follow.startsWith("famous:"))) this.follow = lead;
  }

  // The camera rides with one traveller until the map is dragged or zoomed by hand.
  ride(address, cx) {
    this.selected = address;
    this.follow = this.follow === address ? null : address;
    if (this.follow && this.zoom < this.closeUp()) this.zoom = this.closeUp();
    this.cut++;
    poke();
    cx.notify();
  }

  // Zooms a step, keeping the spot under the pointer where it is.
  zoomBy(step, at, cx) {
    const v = this.view;
    const to = ZOOMS[Math.max(0, Math.min(ZOOMS.length - 1, ZOOMS.indexOf(this.zoom) + step))];
    if (!v || to === this.zoom) return;
    const mx = at?.x ?? v.mapW / 2, my = at?.y ?? v.mapH / 2;
    const wx = (v.ox + mx) / v.s, wy = (v.oy + my) / v.s, s2 = v.base * to;
    this.cam = { x: (wx * s2 - mx + v.mapW / 2) / s2, y: (wy * s2 - my + v.mapH / 2) / s2 };
    this.zoom = to;
    if (this.follow) poke();
    this.follow = null;
    this.cut++;
    cx.notify();
  }

  toggleStill(cx) {
    setStill(!motion.still);
    if (!motion.still) this.restartBeat?.(cx, this.cinema ? FRAME : PACE.explore);
    this.cut++;
    cx.notify();
  }

  toggleRide(cx) {
    this.cinema = !this.cinema;
    if (this.role === "map") localStorage.setItem("ride", this.cinema ? "1" : "0");
    if (this.cinema) {
      this.search = null;
      if (pick.book || this.journal) {
        pick.book = false;
        this.journal = null;
        poke();
      }
    }
    this.drag = this.pin = null;
    if (this.cinema && !motion.still) this.restartBeat?.(cx, FRAME);
    this.rideElapsed = 0;
    this.rideAt = null;
    this.keys.focus();
    cx.notify();
  }

  key(e, cx, sorted) {
    if (this.search == null && !e.modifiers?.platform && !e.modifiers?.control) {
      if ((e.key === "r" && (this.cinema || sorted.length)) || (this.cinema && e.key === "escape")) {
        this.toggleRide(cx);
        cx.stop_propagation();
        return;
      }
      if (this.cinema && ["+", "=", "-", "0", "/", "f", "b", "j"].includes(e.key)) this.cinema = false;
    }
    if (this.touch(cx)) cx.notify();
    if (this.search != null) return this.searchKey(e, cx);
    if (e.key === "/" || e.key_char === "/") { this.search = ""; this.searchAt = 0; cx.notify(); return; }
    const i = sorted.findIndex((a) => a.address === this.selected);
    const step = (by) => sorted.length && this.select(sorted[(i + by + sorted.length) % sorted.length].address, cx);
    const k = e.key;
    if (k === "escape") return this.dismiss();
    if (k === "=" || k === "+") this.zoomBy(1, null, cx);
    else if (k === "-") this.zoomBy(-1, null, cx);
    else if (k === "0") this.zoomBy(-ZOOMS.length, null, cx);
    else if (k === "f" && sorted[i]) this.ride(sorted[i].address, cx);
    else if (k === "m") this.toggleWhole(cx);
    else if (k === "x") this.toggleStill(cx);
    else if (k === "s") { toggleSound(); cx.notify(); }
    else if (k === "a") { toggleAmbience(this.whereAbout(sorted[i], Date.now())); cx.notify(); }
    else if (k === "j" && sorted[i]) this.setJournal(sorted[i].address, cx);
    else if (k === "b" && !e.modifiers?.platform && !e.modifiers?.control) this.toggleBook(cx);
    else if (k === "t") { this.mode = MODES[(MODES.indexOf(this.mode) + 1) % MODES.length]; cx.notify(); }
    else if (k === "down" || k === "right") step(1);
    else if (k === "up" || k === "left") step(-1);
    else if (k === "enter" && sorted[i]) this.open(sorted[i]);
    else return;
    cx.stop_propagation();
  }

  // Where each traveller stands on the map, in map pixels, which way it faces, and where its pack animals follow.
  places(list, helpers) {
    const at = new Map();
    at.fires = [];
    at.inns = [];
    const trip = (a) => this.trips[a.address];
    const together = this.parties ? this.parade(at) : new Set();
    list = list.filter((a) => !together.has(a.address));
    const home = (a) => camped(a) && fresh(trip(a));
    const waiting = new Map();
    for (const a of list.filter(home)) {
      const h = trip(a)?.home ?? "changan", i = waiting.get(h) ?? 0, p = PLACE[h];
      waiting.set(h, i + 1);
      at.set(a.address, { x: p.x - 12 - Math.floor(i / 3) * 22 + (i % 3) * 7, y: p.y + 14 + (i % 3) * 9, east: false, train: [] });
    }
    const road = list.filter((a) => !home(a));
    // A helper on another machine is there, not with the caravan.
    const pack = (a) => Math.min(4, this.kin?.(a.address).filter(({ k }) => k.parent === a.address && !this.abroad(k, a)).length ?? helpers.get(a.address) ?? 0);
    const spotAt = (t, d) => alongRoute(routeFor(t), d);
    // A caravan that stops close to a town lodges at its caravanserai: the animals wait outside, the riders are within.
    const settled = new Set(), guests = new Map();
    for (const a of road) {
      const town = innAt(trip(a));
      if (camped(a) && town) guests.set(town.id, [...(guests.get(town.id) ?? []), a]);
    }
    for (const [id, members] of guests) {
      const t = trip(members[0]), town = routeFor(t).stops.find((x) => x.id === id), p = spotAt(t, town.d), side = p.ny < 0 ? -1 : 1;
      const inn = { x: p.x + p.nx * 17 * side, y: p.y + p.ny * 17 * side + 3, name: town.name, id, guests: members.length };
      at.inns.push(inn);
      members.forEach((a, i) => {
        const out = i % 2 ? 1 : -1, x = typeOf(a) === "monk" ? inn.x : inn.x + out * (27 + Math.floor(i / 2) * 13);
        at.set(a.address, { x, y: inn.y + 1, east: out < 0, train: [], lodged: true, lift: i * 17 });
        settled.add(a.address);
      });
    }
    // Every other caravan where its trip has brought it.
    const placed = [];
    for (const a of road) {
      if (settled.has(a.address)) continue;
      const t = trip(a), r = routeFor(t), d = t.d, camp = camped(a), p0 = spotAt(t, d);
      const crowd = placed.filter((q) => q.camp === camp && Math.hypot(q.x - p0.x, q.y - p0.y) < 14).length;
      placed.push({ x: p0.x, y: p0.y, camp, a, space: a.space });
      // A camp stands beside the road, on the side nearer the viewer; travellers share the road itself.
      const shift = camp ? 14 + crowd * 12 : crowd === 0 ? 0 : (crowd % 2 ? -1 : 1) * Math.ceil(crowd / 2) * 9;
      const spot = (dd) => {
        const p = spotAt(t, dd), side = camp && p.ny < 0 ? -1 : 1;
        return { x: p.x + p.nx * shift * side, y: p.y + p.ny * shift * side + 3, east: p.east, hid: p.hid };
      };
      const train = [];
      for (let j = 1; j <= pack(a); j++) {
        const dd = d - (j * 30) / r.km;
        if (dd > 0) train.push(spot(dd));
      }
      at.set(a.address, { ...spot(d), train });
    }
    // Camped caravans of one space that stopped close together in open country gather in a ring round one fire.
    const camps = placed.filter((q) => q.camp);
    const used = new Set();
    for (const q of camps) {
      if (used.has(q.a.address)) continue;
      const members = camps.filter((o) => !used.has(o.a.address) && o.space === q.space && Math.hypot(o.x - q.x, o.y - q.y) < 26);
      if (members.length < 2) continue;
      members.forEach((o) => used.add(o.a.address));
      const n = members.length, fx = members.reduce((sum, o) => sum + o.x, 0) / n, fy = members.reduce((sum, o) => sum + o.y, 0) / n;
      const fire = { x: fx, y: fy + 16 }, reach = 16 + n * 2;
      at.fires.push(fire);
      members.forEach(({ a }, i) => {
        const turn = (2 * Math.PI * i) / n + (n % 2 ? Math.PI / 2 : 0), out = Math.cos(turn) < 0 ? -1 : 1;
        const x = fire.x + Math.cos(turn) * reach, y = fire.y + Math.sin(turn) * reach * 0.5 + 4;
        const train = Array.from({ length: pack(a) }, (_v, j) => ({ x: x + out * (j + 1) * 11, y: y + ((j % 2) * 2 - 1) * 2, east: out < 0 }));
        at.set(a.address, { x, y, east: out < 0, train, convoy: true, lift: (i % 2) * 17 });
      });
    }
    return at;
  }

  // In the Expedition style every space's agents travel as one party; in the Classic style each rides alone (null).
  partiesOf(list, now) {
    const l = this.book?.ledger;
    if (!l || this.book.readOnly || l.settings.style !== "expedition") return null;
    const bySpace = new Map();
    for (const a of list) bySpace.set(a.space, [...(bySpace.get(a.space) ?? []), a]);
    const out = new Map();
    for (const [space, members] of bySpace) {
      const e = expeditionOf(this.book, space);
      const t = this.trips[members[0].address];
      out.set(space, { ...partyOf(members, { halt: e ? haltOf(e) : null, now, errors: this.errors }), space, name: members[0].space_name,
        sea: !!t && seaAt(routeFor(t), t.d) });
    }
    return out;
  }

  // Each expedition's party, placed once: one member stands for it and the others are kept at the same spot, unseen.
  // On the move its scouts ride ahead, fewer drawn than there are, and the covered wagon follows with those resting.
  // At a halt it camps beside the road, a little more of the camp up the longer it rests; near a town it lodges.
  parade(at) {
    const done = new Set();
    for (const p of this.parties.values()) {
      const rep = p.scouts[0] ?? p.attention[0] ?? p.resting[0], t = rep && this.trips[rep.address];
      if (!t) continue;
      const r = routeFor(t), d = t.d, q0 = alongRoute(r, d), halted = p.stage !== "moving", units = [];
      const flag = p.attention.length ? (p.error ? "error" : "wait") : null;
      // A unit behind the lead stands where the road was a little way back, unless that was the sea or before the start.
      const spot = (back) => {
        const dd = d - back / r.km;
        if (back && (dd <= 0 || seaAt(r, dd))) return null;
        const q = back ? alongRoute(r, dd) : q0;
        return { x: q.x, y: q.y + 3, east: q.east, hid: q.hid, d: dd };
      };
      let base = spot(0);
      // At sea the whole party is aboard one ship: sails set while anyone works, furled at anchor while nobody does.
      if (p.sea) units.push({ sprite: halted ? "felucca-furled" : "felucca", ...base, k: 1.4, moving: !halted, flag });
      else if (!halted) {
        let back = 0;
        const follow = (sprite, k, gap) => {
          const q = spot(back);
          back += gap;
          if (q) units.push({ sprite, ...q, k, moving: true });
          return q;
        };
        for (const a of p.scouts.slice(0, p.tier)) follow(typeOf(a), 0.9, 20);
        for (let k = 0; k < p.tier - 2; k++) follow(PACK[typeOf(rep)], 0.74, 18);
        if (p.resting.length || p.attention.length) {
          back += 4;
          follow("wagon", 0.9, 0);
        }
        // The pennant goes on the wagon, or on the lead where the road has no room behind for one yet.
        if (flag) (units.filter((u) => u.sprite === "wagon").at(-1) ?? units[0]).flag = flag;
      } else {
        const people = Math.min(4, p.members.length), animal = PACK[typeOf(rep)] === "monk" ? "packcamel" : PACK[typeOf(rep)];
        const town = innAt(t);
        if (town) {
          const stop = r.stops.find((x) => x.id === town.id), q = alongRoute(r, stop.d), side = q.ny < 0 ? -1 : 1;
          const inn = { x: q.x + q.nx * 17 * side, y: q.y + q.ny * 17 * side + 3, name: stop.name, id: town.id, guests: Math.min(3, p.members.length) };
          at.inns.push(inn);
          units.push({ sprite: "wagon", x: inn.x - 32, y: inn.y + 2, east: false, k: 0.9, flag });
          units.push({ sprite: animal, x: inn.x + 30, y: inn.y + 1, east: true, k: 0.74 });
          base = { x: inn.x, y: inn.y + 1, east: false, lodged: true };
        } else {
          const side = q0.ny < 0 ? -1 : 1, c = { x: q0.x + q0.nx * 16 * side, y: q0.y + q0.ny * 16 * side + 3 };
          base = { ...c, east: q0.east };
          const later = p.stage !== "halted", tents = p.stage === "tents" || p.stage === "settled";
          if (tents) {
            units.push({ sprite: "tent", x: c.x + 6, y: c.y - 7, east: false, k: 0.9 });
            if (p.stage === "settled" || people > 2) units.push({ sprite: "tent", x: c.x + 24, y: c.y - 5, east: false, k: 0.8 });
            units.push({ sprite: "bales", x: c.x - 4, y: c.y - 3, east: false, k: 0.9 });
          }
          units.push({ sprite: "wagon", x: c.x - 22, y: c.y - 1, east: q0.east, k: 0.9, flag });
          for (let i = 0; i < Math.min(3, people); i++) units.push({ sprite: animal, x: c.x + 26 + i * 9, y: c.y + 3 + (i % 2) * 3, east: !q0.east, k: 0.7 });
          // The fire is one of the map's camp fires, which glow at night.
          if (later) at.fires.push({ x: c.x + 4, y: c.y + 12 });
          // On foot round the fire once it is lit; beside the animals they have just left before that.
          for (let i = 0; i < people; i++) {
            const turn = (2 * Math.PI * i) / people;
            units.push(later
              ? { sprite: `folk-${i % 3}`, x: c.x + 4 + Math.cos(turn) * 11, y: c.y + 9 + Math.sin(turn) * 4, east: Math.cos(turn) < 0, k: 0.9 }
              : { sprite: `folk-${i % 3}`, x: c.x + 18 + i * 6, y: c.y + 9, east: !q0.east, k: 0.9 });
          }
        }
      }
      at.set(rep.address, { ...base, train: [], party: p, units, camp: halted && !p.sea });
      for (const a of p.members) {
        done.add(a.address);
        if (a !== rep) at.set(a.address, { ...base, train: [], hidden: true });
      }
    }
    return done;
  }

  // A party's pieces, each with the row it stands on, for drawing in order with everything else on the ground.
  formation(rep, pos, s, zk) {
    const p = pos.party, lit = p.members.some((a) => this.hover === a.address || this.selected === a.address);
    return pos.units.map((u, i) => {
      const spr = SPRITES[u.sprite], w = spr.w * s * u.k, h = spr.h * s * u.k, f = u.east ? "-r" : "", shaded = MASKED.test(u.sprite);
      const name = (pose) => `${u.sprite}-${pose}${f}`;
      const still_ = (n) => (shaded ? still(n, w, h) : image(art(n)).w(w).h(h));
      const pic = u.moving ? twoFrames(name("a"), name("b"), 520 + i * 37, w, h, shaded)
        : still_(/^(folk|felucca)/.test(u.sprite) ? name("a") : /^(tent|bales)$/.test(u.sprite) ? u.sprite : name("still"));
      const flag = u.flag && image(`${ART}/ride/signal-${u.flag}-${u.moving ? 0 : 1}.png`).absolute()
        .left(u.east ? w * 0.18 : w * 0.82 - 10 * s).top(-13 * s).w(10 * s).h(14.5 * s);
      return [u.y, glide(div().id(`party-${rep.address}-${i}-${zk}`).absolute().left(u.x * s - w / 2).top(u.y * s - h).w(w).h(h).opacity(u.hid ? 0.3 : 1))
        .child(div().absolute().left(w * 0.12).top(h - 2.4 * s).w(w * 0.76).h(3 * s).rounded(99).bg("#1a0d0548"))
        .when(lit && i === 0, (el) => el.child(div().absolute().left(w * 0.02).top(h - 3.4 * s).w(w * 0.96).h(5 * s).rounded(99).border(2).border_color(GOLD)))
        .when(!!u.moving && /^(camel|horse|monk|packcamel|packhorse|wagon)$/.test(u.sprite), (el) => el.child(image(`${ART}/dust.svg`).absolute()
          .left(u.east ? -5 * s : w - 3 * s).top(h - 5 * s).w(8 * s).h(6 * s).loop("opacity", { from: 0.7, to: 0, period: 700, easing: "linear" })))
        .child(pic)
        .when(!!flag, (el) => el.child(flag))];
    });
  }

  // The animal and its rider, under the night. The name and the pointer's target are drawn above it, in tag().
  body(a, pos, s, zk) {
    const kind = typeOf(a), spr = SPRITES[kind];
    const w = spr.w * s * 0.9, h = spr.h * s * 0.9;
    const lit = this.hover === a.address || this.selected === a.address;
    const face = pos.east ? "-r" : "";
    const within = pos.lodged && kind === "monk";
    const sprite = a.status === "working"
      ? twoFrames(`${kind}-a${face}`, `${kind}-b${face}`, 520, w, h, true).loop("top", { from: 0, to: -0.8 * s, period: 260 })
      : still(`${pos.lodged ? PACK[kind] : kind}-still${face}`, w, h);
    const tall = (name) => SPRITES[name].h * s * 0.9;
    const extra = (name, left, top, el = (x) => x) => {
      const ew = SPRITES[name].w * s * 0.9, eh = SPRITES[name].h * s * 0.9;
      // The fire gives light, so it alone is left out of the dark.
      const pic = MODELLED.test(name) ? still(name, ew, eh) : image(art(name)).w(ew).h(eh);
      return el(div().absolute().left(left).top(top).w(ew).h(eh).child(pic)
        .when(!MODELLED.test(name) && name !== "fire" && shadeNow > 0.02,
          (x) => x.child(svg(art(name)).absolute().top(0).left(0).w(ew).h(eh).text_color(NIGHT).opacity(shadeNow))));
    };
    // Offsets are written for an animal facing west; one facing east has them mirrored.
    const side = (left, name) => (pos.east ? w - left - SPRITES[name].w * s * 0.9 : left);
    const pole = Math.max(1, 0.9 * s), staff = pos.east ? w * 0.34 - pole : w * 0.66;
    return glide(div().id(`body-${a.address}-${zk}`).absolute().left(pos.x * s - w / 2).top(pos.y * s - h).w(w).h(h).opacity(pos.hid ? 0.3 : 1))
      .when(!within, (el) => el.child(div().absolute().left(w * 0.12).top(h - 2.4 * s).w(w * 0.76).h(3.2 * s).rounded(99).bg("#1a0d0550")))
      .when(lit, (el) => el.child(div().absolute().left(w * 0.02).top(h - 3.4 * s).w(w * 0.96).h(5 * s).rounded(99)
        .border(2).border_color(GOLD)))
      // A lone camp is pitched ahead of the animal, clear of its pack train. Round a shared fire the tents stand behind.
      .when(camped(a) && !pos.lodged, (el) => el.child(extra("tent", side(pos.convoy ? w - 5 * s : -27 * s, "tent"), h - tall("tent") - 3 * s)))
      .when(a.status === "done", (el) => el.child(extra("bales", side(pos.lodged ? -13 * s : pos.convoy ? w + 8 * s : -36 * s, "bales"), h - tall("bales") - 0.5 * s)))
      .when(camped(a) && !pos.convoy && !pos.lodged, (el) => el.child(extra("fire", side(-9 * s, "fire"), h - 9 * s, (x) => x.loop("opacity", { from: 0.55, to: 1, period: 600 }))))
      .when(a.status === "blocked", (el) => el.child(extra("brokenwheel", side(-12 * s, "brokenwheel"), h - 9.5 * s)))
      .when(a.status === "working", (el) => el.child(image(`${ART}/dust.svg`).absolute().left(pos.east ? -5 * s : w - 3 * s).top(h - 5 * s)
        .w(8 * s).h(6 * s).loop("opacity", { from: 0.7, to: 0, period: 700, easing: "linear" })))
      .when(!within, (el) => el.child(sprite)
        .child(div().absolute().left(staff).top(-1 * s).w(pole).h(8 * s).bg("#3a2616"))
        .child(div().absolute().left(pos.east ? staff - 5.5 * s : staff + pole).top(-1 * s).w(5.5 * s).h(3.6 * s).bg(this.banner(a))
          .border(1).border_color("#00000080").child(div().size_full().bg(NIGHT).opacity(shadeNow))));
  }

  inn(i, s) {
    const w = SPRITES.inn.w * s * 0.9, h = SPRITES.inn.h * s * 0.9;
    return div().absolute().left(i.x * s - w / 2).top(i.y * s - h).w(w).h(h).child(still("inn", w, h));
  }

  // At night a window is lit for each guest, up to the three the caravanserai has.
  innLight(i, s, night) {
    const w = SPRITES.inn.w * s * 0.9, h = SPRITES.inn.h * s * 0.9;
    return fade(div().id(`innlight-${i.name}`).absolute().left(i.x * s - w / 2).top(i.y * s - h).w(w).h(h).opacity(night))
      .child(image(`${ART}/glow.svg`).absolute().left(w / 2 - 24 * s).top(h * 0.62 - 22 * s).w(48 * s).h(44 * s).loop("opacity", { from: 0.5, to: 0.9, period: 1500 }))
      .child(image(art(`inn-lit-${Math.min(3, i.guests)}`)).absolute().left(0).top(0).w(w).h(h));
  }

  bonfire(f, s) {
    const w = SPRITES.bonfire.w * s, h = SPRITES.bonfire.h * s;
    return image(`${ART}/bonfire.svg`).absolute().left(f.x * s - w / 2).top(f.y * s - h).w(w).h(h).loop("opacity", { from: 0.6, to: 1, period: 520 });
  }

  // A helper agent, walking behind its leader as a laden animal.
  packAnimal(a, pos, j, s, zk) {
    const kind = PACK[typeOf(a)], spr = SPRITES[kind];
    const w = spr.w * s * 0.74, h = spr.h * s * 0.74, face = pos.east ? "-r" : "";
    return glide(div().id(`pack-${a.address}-${j}-${zk}`).absolute().left(pos.x * s - w / 2).top(pos.y * s - h).w(w).h(h))
      .child(div().absolute().left(w * 0.12).top(h - 2 * s).w(w * 0.76).h(2.6 * s).rounded(99).bg("#1a0d0548"))
      .child(a.status === "working"
        ? twoFrames(`${kind}-a${face}`, `${kind}-b${face}`, 520 + j * 30, w, h, true).loop("top", { from: 0, to: -0.6 * s, period: 260 + j * 20 })
        : still(`${kind}-still${face}`, w, h));
  }

  tag(a, pos, s, zk, now, dark) {
    // A party has one tag: its space's name and how many travel in it, in trouble while any of them waits.
    const p = pos.party, spr = SPRITES[typeOf(a)];
    const w = spr.w * s * 0.9, h = spr.h * s * 0.9, tagH = 16;
    const lit = p ? p.members.some((m) => this.hover === m.address || this.selected === m.address) : this.hover === a.address || this.selected === a.address;
    const stage = p ? Math.max(0, ...p.attention.map((m) => troubleOf(m, now))) : troubleOf(a, now), storm = stormAt(this.trips[a.address]);
    const alarmed = p ? p.attention.length > 0 : a.status === "blocked";
    const label = h_flex().h(tagH).rounded(3).overflow_hidden().border(1)
      .border_color(alarmed ? STATE.blocked.color : lit ? GOLD : BRONZE)
      .child(div().w(4).h_full().flex_none().bg(this.banner(a)))
      .child(div().h_full().max_w(150).px(5).flex().items_center().bg(lit ? PARCH : stage === 3 ? "#7a1f14f0" : "#1c2132e6")
        .font_family(SERIF).font_weight(700).text_size(11).text_color(lit ? INK : TEXT).truncate()
        .child(p ? `${masked(p.name || "Expedition")} · ${p.members.length}` : nameOf(a)));
    const halo = (file, size, el = (x) => x) => el(image(`${ART}/${file}.svg`).absolute().left(w / 2 - size / 2).top(h * 0.62 - size / 2).w(size).h(size));
    // Trouble grows with the wait: vultures circle after a while, and in the end a storm closes over the caravan.
    const vulture = (i) => {
      const from = w / 2 - (17 + i * 5) * s;
      return div().absolute().top(-(22 + 8 * s) - i * 3 * s).left(from)
        .loop("left", { from, to: w / 2 + (5 + i * 5) * s, period: 2600 + i * 700 })
        .child(twoFrames("vulture-a", "vulture-b", 900 + i * 130, 13 * s * 0.8, 6 * s * 0.8).loop("top", { from: 0, to: 5 * s, period: 1500 + i * 400 }));
    };
    const squall = (k) => {
      const from = w / 2 - (52 + (k ? -12 : 12)) * s;
      return image(`${ART}/storm-${storm}-${k}.svg`).absolute().top(h * 0.5 - 21 * s).left(from).w(104 * s).h(56 * s)
        .loop("left", { from, to: w / 2 - (52 + (k ? 12 : -12)) * s, period: 3600 + k * 1500, easing: "linear" })
        .loop("opacity", { from: 0.55, to: 1, period: 2300 + k * 900 });
    };
    const lift = pos.lift ?? 0;
    return glide(v_flex().id(`tag-${a.address}-${zk}`).absolute().left(pos.x * s - w / 2).top(pos.y * s - h - tagH - 2 - lift).w(w).items_center().gap(2 + lift))
      .cursor_pointer()
      .tooltip(p ? `${masked(p.name || "Expedition")} · ${tally(p)}` : `${nameOf(a)} · ${story(a, this.trips[a.address], now).line}`)
      .on_hover((on, cx) => this.setHover(a.address, on, cx))
      .on_click((e, cx) => {
        // A click on a party picks whoever needs you first, else keeps the one already chosen in it.
        const who = !p ? a.address : (p.attention[0] ?? p.members.find((m) => m.address === this.selected) ?? a).address;
        return e.click_count >= 2 ? this.ride(who, cx) : this.select(who, cx);
      })
      .child(label)
      .child(div().relative().w(w).h(h)
        .when(dark > 0.05 && !pos.lodged, (el) => el.child(fade(div().id(`lamp-${a.address}`).absolute().top(0).left(0).opacity(dark))
          .child(halo("glow", ((p ? pos.camp : camped(a)) ? 34 : 26) * s, (x) => x.loop("opacity", { from: 0.7, to: 1, period: 900 })))))
        .when(stage >= 3, (el) => el.children([0, 1].map(squall)))
        .when(stage >= 2, (el) => el.children([0, 1, 2].map(vulture)))
        .when(stage >= 1, (el) => el
          .child(halo("alarm", (26 + stage * 8) * s, (x) => x.loop("opacity", { from: 0.15, to: 1, period: 1100 })))
          .child(image(`${ART}/bubble.svg`).absolute().left(w - 1 * s).top(1 * s).w(SPRITES.bubble.w * s * 0.9).h(SPRITES.bubble.h * s * 0.9)
            .loop("opacity", { from: 0.5, to: 1, period: 800 })))
        .when(!p && a.status === "done", (el) => el.child(image(`${ART}/twinkle.svg`).absolute().left(w - 3 * s).top(h - 17 * s).w(7 * s).h(7 * s)
          .loop("opacity", { from: -0.4, to: 1, period: 1300 }))));
  }

  // The dark over land no caravan has seen lately, one square at a time. A square lifts as caravans pass,
  // and the ground a traveller stands on is never covered.
  fogTiles(now, s, held) {
    const out = [], next = new Set(), size = (FOG.cell + 2 * FOG.pad) * s;
    for (let i = 0; i < FOG.near.length; i++) {
      if (!this.vis(((i % FOG.cols) + 0.5) * FOG.cell, (Math.floor(i / FOG.cols) + 0.5) * FOG.cell, FOG.cell)) continue;
      const veil = this.whole || held.has(i) ? 0 : 1 - charted(this.fog, i, now);
      if (veil >= 0.02) next.add(i);
      else if (!this.fogShown.has(i)) continue;
      out.push(fade(div().id(`fog-${i}`).absolute().left(((i % FOG.cols) * FOG.cell - FOG.pad) * s)
        .top((Math.floor(i / FOG.cols) * FOG.cell - FOG.pad) * s).opacity(veil), 1800)
        .child(image(`${ART}/fog.png`).w(size).h(size)));
    }
    this.fogShown = next;
    return out;
  }

  // A traveller of history on the road: in purple and gold, with a light about them and their name on a gold plate.
  // `beside`: where the party they ride with is, to keep them together on the map too.
  famous(v, s, zk, beside = null) {
    const p = alongRoute(v.route, v.d), kind = v.who.kind, spr = SPRITES[kind];
    const w = spr.w * s * 0.95, h = spr.h * s * 0.95, face = p.east !== v.back ? "-r" : "";
    const pos = beside ? { x: beside.x + 9, y: beside.y - 2 } : { x: p.x - p.nx * 6, y: p.y - p.ny * 6 + 3 }, seen = Math.max(0, Math.min(1, v.t / 0.02, (1 - v.t) / 0.02));
    const on = this.pin === `f:${v.who.key}`;
    const body = () => fade(glide(div().id(`famous-${v.slot}-${zk}`).absolute().left(pos.x * s - w / 2).top(pos.y * s - h).w(w).h(h).opacity(seen)), TICK)
      .child(image(`${ART}/glow.svg`).absolute().left(w / 2 - 24 * s).top(h - 28 * s).w(48 * s).h(44 * s).loop("opacity", { from: 0.55, to: 1, period: 1200 }))
      .child(div().absolute().left(w * 0.12).top(h - 2.4 * s).w(w * 0.76).h(3.2 * s).rounded(99).bg("#1a0d0550"))
      .child(div().absolute().left(w / 2 - 12 * s).top(h - 4.2 * s).w(24 * s).h(6.4 * s).rounded(99).border(2).border_color("#ffd76a")
        .loop("opacity", { from: 0.45, to: 1, period: 1200 }))
      .child(twoFrames(`${kind}-a${face}`, `${kind}-b${face}`, 520, w, h, true).loop("top", { from: 0, to: -0.8 * s, period: 260 }));
    const tag = () => fade(glide(v_flex().id(`famous-tag-${v.slot}-${zk}`).absolute().left(pos.x * s - 100).top(pos.y * s - h - 22).w(200).items_center()
      .opacity(seen)), TICK)
      .child(div().id("famous-name").h(18).px(7).flex().items_center().rounded(3).cursor_pointer().bg(on ? PARCH : "#4a3d1cf0").border(1).border_color(GOLD)
        .font_family(SERIF).font_weight(700).text_size(11.5).text_color(on ? INK : "#ffd76a").whitespace_nowrap()
        .tooltip(`${v.who.role}. Click to hear the tale.`)
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .on_click((_e, cx) => {
          if (on) { this.pin = null; this.pinnedAt = Date.now(); } else this.meet(v);
          cx.notify();
        })
        .child(`★ ${v.who.name}`));
    return { pos, body, tag };
  }

  // One traveller's journal: what it has done on the road, newest first.
  journalSheet(a, now, mapH) {
    const t = this.trips[a.address] ?? {}, quill = "#6b5330";
    const waited = (t.waited ?? 0) + (t.halt != null ? now - t.halt : 0), worked = (t.worked ?? 0) + (t.from != null ? now - t.from : 0);
    const stat = (label, value) => v_flex().flex_1().min_w(0)
      .child(div().font_family(SERIF).italic().text_size(10.5).text_color(quill).child(label))
      .child(div().truncate().font_family(SERIF).font_weight(700).text_size(13).text_color(INK).child(value));
    const day = (at) => {
      const x = new Date(at);
      return `${WEEKDAYS[x.getDay()]} ${x.getDate()} ${MONTHS[x.getMonth()]}`;
    };
    const rows = [];
    let last = null;
    // Riding with an expedition, the road's milestones are the expedition's: its own passing of places is not drawn.
    const company = this.book?.ledger?.settings.style === "expedition" ? expeditionOf(this.book, a.space) : null;
    const own = (t.log ?? []).filter((e) => !company || (e.kind !== "pass" && e.kind !== "turn"));
    const shared = company ? this.book.ledger.journal.filter((j) => j.expedition === company.id)
      .map((j) => ({ at: j.at, text: j.text, kind: j.kind === "chapter" || j.kind === "stamp" ? "famous" : "pass" })) : [];
    for (const e of [...own, ...shared].sort((x, y) => x.at - y.at).reverse()) {
      if (day(e.at) !== last) {
        last = day(e.at);
        rows.push(div().mt(rows.length ? 8 : 0).font_family(SERIF).font_weight(700).text_size(10.5).text_color(quill).child(last.toUpperCase()));
      }
      rows.push(h_flex().gap(8).items_start()
        .child(div().w(34).flex_none().font_family(SERIF).italic().text_size(11.5).text_color(quill).child(clock(e.at)))
        .child(div().mt(5).child(dot(e.kind === "famous" ? GOLD : e.kind === "trade" ? TRADE : STATE[e.kind]?.color ?? BRONZE, 6)))
        .child(div().flex_1().min_w(0).font_family(SERIF).font_weight(e.kind === "famous" ? 700 : 400).text_size(12.5).line_height(1.3)
          .text_color(e.kind === "famous" ? "#7a4a08" : INK).child(e.kind === "famous" ? `★ ${e.text}` : e.text)));
    }
    return v_flex().id("journal").absolute().left(10).top(10).w(330).h(mapH - 20).rounded(4).border(2).border_color(BRONZE).bg(PARCH)
      .shadow_lg().overflow_hidden()
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_scroll_wheel((_e, cx) => cx.stop_propagation())
      .on_click(() => { this.pinnedAt = Date.now(); })
      .child(h_flex().flex_none().items_center().gap(8).px(12).py(8).border_b(1).border_color("#8a6a3288")
        .child(v_flex().flex_1().min_w(0)
          .child(div().font_family(SERIF).italic().text_size(11).text_color(quill).child("The journal of"))
          .child(div().truncate().font_family(SERIF).font_weight(700).text_size(17).text_color(INK).child(nameOf(a))))
        .child(div().id("journal-close").w(24).h(24).flex().items_center().justify_center().rounded(3).border(1).border_color(BRONZE).cursor_pointer()
          .font_family(SERIF).font_weight(700).text_size(15).text_color(INK).hover((el) => el.bg("#d9c38e"))
          .on_click((_e, cx) => this.setJournal(this.journal, cx)).child("×")))
      .child(h_flex().flex_none().gap(8).px(12).py(8).border_b(1).border_color("#8a6a3288")
        .child(stat("Travelled", kms(t.km ?? 0)))
        .child(stat("Trips", String(Math.floor((t.lap ?? 0) / 2))))
        .child(stat("On the road", duration(worked)))
        .child(stat("Waited for you", waited >= 60000 ? duration(waited) : "none")))
      .child(div().id("journal-list").flex_1().min_h(0).overflow_y_scrollbar()
        .child(v_flex().gap(5).px(12).py(10)
          .when(rows.length === 0, (el) => el.child(div().font_family(SERIF).italic().text_size(12.5).text_color(quill)
            .child("Nothing written yet. The journal fills as it travels.")))
          .children(rows)));
  }

  // What moves over the map. Clouds and their shadows sit at different heights, so they slide apart as the pointer moves.
  effects(now, s, wW, wH, zk) {
    const cw = 64 * s * 1.7, ch = 28 * s * 1.7;
    const layer = (k, kids) => div().absolute().top(0).left(0).w(wW).h(wH).left(this.look.x * k).top(this.look.y * k * 0.6)
      .spring("left", { response: 900, damping: 1 }).spring("top", { response: 900, damping: 1 }).children(kids);
    // Each cloud drifts to and fro over its own stretch of sky; its shadow keeps the same beat, so they move together.
    const drift = (file, dx, dy) => CLOUDS.map(([y, k, period, phase]) => {
      const x0 = phase * (WORLD.w - 700) - 60 + dx;
      return div().absolute().top((y + dy) * s).w(cw).h(ch)
        .loop("left", { from: x0 * s, to: (x0 + 760) * s, period: period * 1.4, easing: "ease-in-out" })
        .child(image(`${ART}/${file}-${k}.svg`).w(cw).h(ch));
    });
    const bw = 7 * s, bh = 4.6 * s;
    // A flock wheels over its own patch of country.
    const flock = (i, y, period, phase) => {
      const x0 = 300 + phase * (WORLD.w - 700);
      return div().absolute().w(60 * s).h(30 * s)
        .loop("left", { from: x0 * s, to: (x0 + 260) * s, period: period / 9, easing: "ease-in-out" })
        .loop("top", { from: (y - 30) * s, to: (y + 30) * s, period: period / 13, easing: "ease-in-out" })
        .children([[0, 8, 420], [14, 0, 380], [20, 14, 460], [34, 6, 400]].map(([dx, dy, flap]) =>
          div().absolute().left(dx * s).top(dy * s).loop("top", { from: dy * s, to: (dy + 2) * s, period: 2400 })
            .child(twoFrames("bird-a", "bird-b", flap, bw, bh))));
    };
    const puff = (x, y, period, dx) => image(`${ART}/smoke.svg`).absolute().left((x + dx) * s).top(y * s).w(8 * s).h(8 * s)
      .loop("top", { from: y * s, to: (y - 18) * s, period, easing: "linear" })
      .loop("opacity", { from: 0.85, to: -0.15, period, easing: "linear" });
    // Snow: two sheets fall in turn, one fading in as the other fades out.
    const tile = 96 * s;
    const snow = SNOW.filter(([x, y, w, h]) => this.vis(x + w / 2, y + h / 2, Math.max(w, h))).flatMap(([x, y, w, h], r) => [0, 1].map((k) => {
      const tiles = [];
      for (let ty = -1; ty * 96 < h; ty++) for (let tx = -1; tx * 96 < w; tx++) {
        tiles.push(image(`${ART}/snow-${(k + tx + ty + 4) % 2}.svg`).absolute().left(tx * tile).top(ty * tile).w(tile).h(tile));
      }
      return div().absolute().left(x * s).top(y * s).w(w * s).h(h * s).overflow_hidden()
        .child(div().absolute().left(0).top(0)
          .loop("top", { from: -6 * s, to: 10 * s, period: 5200 + k * 1700 + r * 300, easing: "ease-in-out" })
          .loop("left", { from: 0, to: 8 * s, period: 7300 + k * 900, easing: "ease-in-out" })
          .loop("opacity", k ? { from: 0.15, to: 0.9, period: 3400 } : { from: 0.9, to: 0.15, period: 3400 })
          .children(tiles));
    }));
    // A gust sweeps across and back, seen mostly mid-sweep.
    const gusts = GUSTS.filter(([x, y]) => this.vis(x + 90, y, 120)).map(([x, y, phase], i) => {
      const period = 20000 + i * 1700 + Math.round(phase * 900);
      return div().absolute().top(y * s)
        .loop("left", { from: x * s, to: (x + 190) * s, period, easing: "linear" })
        .loop("opacity", { from: -0.6, to: 0.85, period: period / 2 })
        .child(image(`${ART}/gust.svg`).w(96 * s).h(20 * s));
    });
    return {
      // Sun on the water: soft streaks and now and then a twinkle, each flashing for a moment at its own pace.
      water: (this.zoom >= 1.6 ? SPARKLES : []).filter(([x, y]) => this.vis(x, y, 10)).map(([x, y, star, size], i) => {
        const w = Math.max(star ? 7 : 8, Math.min(star ? 15 : 18, (star ? 5 : 7) * size * s)), h = star ? w : w / 4;
        return image(`${ART}/${star ? "twinkle" : "glint"}.svg`).absolute().left(x * s - w / 2).top(y * s - h / 2).w(w).h(h)
          .loop("opacity", { from: star ? -4 : -2.4, to: 1, period: 1700 + ((i * 373) % 3100), easing: "ease-in-out" });
      }),
      shadows: layer(-5, drift("cloud-shadow", 40, 70)),
      over: [
        ...SMOKE.filter(([x, y]) => this.vis(x, y)).flatMap(([x, y]) => [puff(x, y, 3200, -4), puff(x, y - 4, 4100, -2)]),
        ...gusts,
        ...snow,
        layer(-16, drift("cloud", 0, 0)),
        flock(0, 150, 76000, 0.2),
        flock(1, 330, 98000, 0.7),
        flock(2, 70, 124000, 0.45),
      ],
    };
  }

  // Everything alive on the map that is not one of your agents.
  life(now, s, zk, season) {
    const out = [];
    const walk = (id, x, y, w, h, opacity, kid) => fade(glide(div().id(`${id}-${zk}`).absolute().left(x - w / 2).top(y - h).opacity(opacity)), TICK)
      .child(kid);
    NPCS.forEach((n, i) => {
      const { d: lead, t, lap } = npcAt(n, now);
      const seen = Math.max(0, Math.min(1, t / 0.06, (1 - t) / 0.06));
      const spr = SPRITES[n.kind], w = spr.w * s * 0.7, h = spr.h * s * 0.7;
      for (let j = 0; j < n.train; j++) {
        const d = lead - n.dir * j * 0.005;
        const p = along(d);
        if (!this.vis(p.x, p.y)) continue;
        const face = (n.dir > 0 ? p.east : !p.east) ? "-r" : "";
        const side = n.dir > 0 ? -4 : 4;
        const kind = j > 0 && n.kind !== "monk" ? `pack${n.kind}` : n.kind;
        out.push(walk(`npc-${i}-${j}-${lap}`, (p.x + p.nx * side) * s, (p.y + p.ny * side + 2) * s, w, h, seen,
          twoFrames(`${kind}-a${face}`, `${kind}-b${face}`, 600, w, h)));
      }
    });
    // Townsfolk stroll to and fro beside their landmark.
    FOLK.forEach(([key, dx, dy, range, period, look], i) => {
      const [sx, sy] = SITES[key];
      const w = SPRITES[`folk-${look}`].w * s * 0.9, h = SPRITES[`folk-${look}`].h * s * 0.9, face = i % 2 ? "-r" : "";
      if (!this.vis(sx, sy)) return;
      out.push(div().absolute().top((sy + dy * LM) * s - h)
        .loop("left", { from: (sx + (dx - range) * LM) * s - w / 2, to: (sx + (dx + range) * LM) * s - w / 2, period, easing: "ease-in-out" })
        .child(twoFrames(`folk-${look}-a${face}`, `folk-${look}-b${face}`, 520, w, h)));
    });
    HERDS.forEach(([kind, x, y], i) => this.vis(x, y) && out.push(image(art(kind)).absolute().left(x * s).top(y * s).w(SPRITES[kind].w * s).h(SPRITES[kind].h * s)
      .loop("left", { from: x * s, to: (x + 2) * s, period: 6000 + i * 700 }).loop("top", { from: y * s, to: (y - 0.6) * s, period: 900 + i * 90 })));
    // Ferries ply across and back.
    BOATS.forEach(([[x0, y0], [x1, y1], period, size], i) => {
      const w = 24 * s * size, h = 20 * s * size, face = i % 2 ? "-r" : "";
      out.push(div().absolute()
        .loop("left", { from: x0 * s - w / 2, to: x1 * s - w / 2, period, easing: "ease-in-out" })
        .loop("top", { from: y0 * s - h, to: y1 * s - h, period, easing: "ease-in-out" })
        .child(image(`${ART}/boat${face}.svg`).w(w).h(h).loop("top", { from: 0, to: -0.8 * s, period: 1800 })));
    });
    out.push(...this.riverside(now, s, zk, season));
    if (this.vis(WHEEL[0], WHEEL[1])) out.push(div().absolute().left(WHEEL[0] * s).top(WHEEL[1] * s).child(twoFrames("wheel-a", "wheel-b", 1400, WHEEL[2] * s, WHEEL[3] * s)));
    // Each flag flies from the top of a pole that stands on its landmark.
    for (const [x, y, color] of FLAGS) {
      if (!this.vis(x, y)) continue;
      out.push(div().absolute().left((x - 0.9 * LM) * s).top((y - 7.2 * LM) * s).child(twoFrames(`flag-${color}-a`, `flag-${color}-b`, 700, 5.4 * LM * s, 7.2 * LM * s)));
    }
    return out;
  }

  // Life on the rivers: boats ply up and down the open stretches, people and animals keep to the banks,
  // and where a river freezes the boats are gone and people fish through the ice instead.
  riverside(now, s, zk, season) {
    const icy = season.from === "winter" ? season.to === "winter" || season.t < 0.5 : season.to === "winter" && season.t >= 0.5;
    const { reaches, boats, folk, rings } = RIVERLIFE;
    const shut = (n) => icy && reaches[n].ice;
    const seen = (n) => { const p = reaches[n].pts[reaches[n].pts.length >> 1]; return this.vis(p[0], p[1], 80); };
    const size = (kind) => ({ w: SPRITES[kind].w * s, h: SPRITES[kind].h * s });
    const at = (pts, t) => {
      const f = Math.max(0, Math.min(pts.length - 1.001, t * (pts.length - 1))), i = Math.floor(f), k = f - i;
      const [x0, y0] = pts[i], [x1, y1] = pts[i + 1];
      return { x: x0 + (x1 - x0) * k, y: y0 + (y1 - y0) * k, east: x1 > x0 };
    };
    const ring = (x, y, period, w) => image(`${ART}/ring.svg`).absolute().left((x - w / 2) * s).top((y - w * 0.2) * s)
      .w(w * s).h(w * 0.42 * s).loop("opacity", { from: -1.2, to: 0.9, period });
    const out = [];
    boats.forEach(([n, kind, period, phase], i) => {
      if (shut(n) || !seen(n)) return;
      const a = 2 * Math.PI * (now / period + phase), t = 0.5 - 0.5 * Math.cos(a), down = Math.sin(a) > 0;
      const { w, h } = size(kind);
      const crew = kind === "duck" ? 3 : 1;
      for (let j = 0; j < crew; j++) {
        const p = at(reaches[n].pts, t - (down ? 1 : -1) * j * 0.035);
        const face = p.east === down ? "-r" : "";
        const kid = kind === "duck" || kind === "felucca"
          ? image(art(`${kind}-a${face}`)).w(w).h(h).loop("top", { from: 0, to: -0.5 * s, period: 1700 + j * 200 })
          : twoFrames(`${kind}-a${face}`, `${kind}-b${face}`, 1500, w, h);
        out.push(fade(glide(div().id(`river-${i}-${j}-${zk}`).absolute().left(p.x * s - w / 2).top((p.y + 1.5) * s - h)), TICK).child(kid));
      }
    });
    folk.forEach(([kind, x, y, right, n, cx, cy], i) => {
      const frozen = shut(n);
      if ((frozen && kind !== "fisher") || !this.vis(x, y)) return;
      const k = frozen ? "icefisher" : kind, [px, py] = frozen ? [cx, cy + 1] : [x, y];
      const { w, h } = size(k), face = right ? "-r" : "";
      const period = { fisher: 4200, icefisher: 3000, washer: 900, heron: 5200 }[k];
      const kid = k === "buffalo" ? image(art(`buffalo-a${face}`)).w(w).h(h).loop("top", { from: 0, to: -0.4 * s, period: 2600 })
        : twoFrames(`${k}-a${face}`, `${k}-b${face}`, period, w, h);
      if (k === "buffalo" || k === "heron") out.push(ring(px, py, 2600 + i * 300, k === "buffalo" ? 11 : 6));
      out.push(div().absolute().left(px * s - w / 2).top(py * s - h).child(kid));
    });
    rings.forEach(([x, y, n], i) => { if (!shut(n) && this.vis(x, y)) out.push(ring(x, y, 3800 + i * 610, 7)); });
    return out;
  }

  // The land in its season. While one season turns into the next, the next is laid over it and grows clearer day by day.
  ground(season, z, wW, wH) {
    const { ox, oy, s, mapW, mapH } = this.view;
    // A map pixel wider than a screen pixel shows the 2x ground enlarged; past that the 4x ground keeps it sharp.
    const fine = s * (Number(settings().zoom) || 1) > 1.05, grid = TILES[fine ? "4" : "2"], file = fine ? "ground4" : "ground";
    const tw = grid.w * s, th = grid.h * s, near = (a, b, size, from, span) => a + size > from - size && a < from + span + size;
    const layer = (name, opacity) => {
      const tiles = [];
      for (let c = 0; c < grid.cols; c++) for (let r = 0; r < grid.rows; r++) {
        if (near(c * tw, 0, tw, ox, mapW) && near(r * th, 0, th, oy, mapH)) {
          tiles.push(image(`${ART}/${file}-${name}-${c}${r}.png`).absolute().left(c * tw).top(r * th).w(tw + 0.6).h(th + 0.6));
        }
      }
      return div().id(`ground-${name}`).absolute().top(0).left(0).w(wW).h(wH).opacity(opacity).children(tiles);
    };
    return season.from === season.to ? [layer(season.to, 1)] : [layer(season.from, 1), layer(season.to, season.t)];
  }

  // Light over the part of the land in view, drawn as gradients so it always fills the view exactly.
  overView(id, file, zk) {
    const { ox, oy, mapW, mapH } = this.view;
    const hex = (a) => Math.round(a * 255).toString(16).padStart(2, "0");
    return div().id(`${id}-${zk}`).absolute().left(ox).top(oy).w(mapW).h(mapH).when(!!this.follow, glide)
      .children(HAZE[file].map(([angle, color, p0, a0, p1, a1]) => globalThis.window.paint_path(RECT(),
        Background.linear_gradient(angle, Background.stop(`${color}${hex(a0)}`, p0 / 100), Background.stop(`${color}${hex(a1)}`, p1 / 100)))
        .absolute().top(0).left(0).size_full()));
  }

  // What only the dark shows: lamplight in doors and windows, the camp's fire, fireflies along the rivers.
  nightfall(sk, s, wW, wH, summer, zk) {
    const veil = sk.night * (0.8 - 0.1 * sk.moonlight);
    const lamps = Math.min(1, sk.night * 1.8);
    return [
      fade(div().id("dawn").absolute().top(0).left(0).w(wW).h(wH).opacity(sk.dawn * 0.8)).child(this.overView("dawn", "dawn.svg", zk)),
      fade(div().id("dusk").absolute().top(0).left(0).w(wW).h(wH).opacity(sk.dusk * 0.72)).child(this.overView("dusk", "dusk.svg", zk)),
      fade(div().id("veil").absolute().top(0).left(0).w(wW).h(wH).bg("#0a0f2e").opacity(veil * 0.82)),
      fade(div().id("lamps").absolute().top(0).left(0).w(wW).h(wH).opacity(lamps))
        .children(NETWORK.filter((p) => (p.kind === "city" || p.home) && this.vis(p.x, p.y)).map((p) => image(`${ART}/glow.svg`)
          .absolute().left((p.x - 14) * s).top((p.y - 16) * s).w(28 * s).h(26 * s).opacity(0.7)))
        .children(sk.night > 0.3 && summer && this.zoom >= 1.6 ? FIREFLIES.filter(([x, y]) => this.vis(x, y)).map(([x, y], i) => image(`${ART}/firefly.svg`).absolute().w(4.5 * s).h(4.5 * s)
          .loop("left", { from: x * s, to: (x + 5 + (i % 3) * 2) * s, period: 5200 + i * 430 })
          .loop("top", { from: y * s, to: (y - 4 - (i % 4)) * s, period: 3700 + i * 290 })
          .loop("opacity", { from: -0.8, to: 1, period: 1900 + ((i * 577) % 1700) })) : []),
    ];
  }

  // A landmark standing at its town: snowy in a snowy winter, darkened by the night with its windows lit.
  landmark(m, s, icy, sk) {
    const lm = LMS[m.key], [x, y] = SITES[m.key], w = lm.w * s, h = lm.h * s;
    const file = icy && lm.snowy ? `lm-${m.key}-snow` : `lm-${m.key}`;
    const dark = sk.night * (0.8 - 0.1 * sk.moonlight), lamps = Math.min(1, sk.night * 1.8);
    return div().id(`lm-${m.key}`).absolute().left((x - lm.ax) * s).top((y - lm.ay) * s).w(w).h(h).cursor_pointer()
      .on_click((_e, cx) => this.togglePin(`l:${m.key}`, cx))
      .child(image(`${ART}/${file}.png`).absolute().left(0).top(0).w(w).h(h))
      .when(dark > 0.02, (el) => el.child(fade(div().id(`lm-dark-${m.key}`).absolute().left(0).top(0).w(w).h(h).opacity(dark))
        .child(image(`${ART}/lm-${m.key}-dark.png`).w(w).h(h))))
      .when(lm.lit && lamps > 0.02, (el) => el.child(fade(div().id(`lm-lit-${m.key}`).absolute().left(0).top(0).w(w).h(h).opacity(lamps))
        .child(image(`${ART}/lm-${m.key}-lit.png`).w(w).h(h))));
  }

  // Every other machine: its tower's place, how it is, its spaces, and the helpers it runs for agents elsewhere.
  machinesOf(list) {
    const names = others(), towns = towersOf(names), away = this.awayOf(list, this.kin);
    return names.map((name) => ({ name, town: towns.get(name), ...siteOf(towns.get(name)), ...stateOf(name), helpers: away.get(name) ?? [],
      spaces: spaces().filter((sp) => sp.machine === name) }));
  }

  // The helpers each machine runs for agents that are elsewhere.
  awayOf(list, kin) {
    const away = new Map(), seen = new Set();
    for (const a of list) for (const x of kin(a.address)) {
      const m = machineOf(x.k.address);
      if (!m || m === machineOf(a.address) || seen.has(x.k.address)) continue;
      seen.add(x.k.address);
      if (!away.has(m)) away.set(m, []);
      away.get(m).push({ ...x, a });
    }
    return away;
  }

  // The roads between a party and each machine that has helpers of it: the selected traveller's, and any that carries
  // news. `dots` and `towers` stand along it, and `lit` is how far the fire has come, from 0 to 1.
  roadsOf(chosen, now) {
    const roads = new Map();
    for (const a of [chosen, ...this.word.map((n) => n.a)]) {
      const trip = a && this.trips[a.address];
      if (!trip) continue;
      for (const m of this.machines) {
        const key = `${a.space}-${m.name}`, mine = this.word.filter((n) => n.m === m && n.a.space === a.space);
        if (roads.has(key) || (a !== chosen && !mine.length) || !m.helpers.some((x) => x.a.space === a.space)) continue;
        const lit = Math.max(0, ...mine.map((n) => (n.at == null ? 0 : Math.min(1, (now - n.at) / RUN)))), route = routeFor(trip);
        const dots = thread(m.town, route, trip.d), end = dots.at(-1)?.k ?? 1, on = (km) => lit > 0 && km <= lit * end;
        roads.set(key, { key, m, urgent: mine.some((n) => n.blocked), lit, dots: dots.map((p) => ({ ...p, on: on(p.k), head: lit < 1 && on(p.k) && !on(p.k + 90) })),
          towers: relay(m.town, route, trip.d).map((p) => ({ ...p, id: `${key}-${p.k}`, state: m.state, fire: on(p.k) })) });
      }
    }
    return [...roads.values()];
  }

  // The line from a party to a machine: orange like its fire, grey while it is out of reach, and alight with news.
  threads(roads, s) {
    return roads.flatMap(({ key, m, urgent, dots }) => dots.filter((p) => this.vis(p.x, p.y, 8)).map((p) => {
      const dot = Math.max(5, 2.6 * s) * (p.head ? 2.4 : p.on ? (s > 1 ? 1.5 : 1.15) : 1);
      return div().id(`thread-${key}-${p.k}`).absolute().left(p.x * s - dot / 2).top((p.y + 2) * s - dot / 2).w(dot).h(dot).rounded(99)
        .bg(p.head ? "#fff3c4" : p.on ? (urgent ? "#ff4b3a" : "#ffc04a") : m.state === "lit" ? "#ff7a2a" : "#8b90a5")
        .border(1).border_color(p.on ? "#c8321a" : "#3a1206");
    }));
  }

  abroad(k, a) {
    const m = machineOf(k.address);
    return !!m && m !== machineOf(a.address);
  }

  // What the ride shows of other machines and spaces (ride-signals.js).
  signalsOf(agent, list, now) {
    const trip = this.trips[agent.address], own = machineOf(agent.address), home = this.machines.find((m) => m.name === own);
    const away = this.machines.map((m) => [m, m.helpers.filter((x) => x.a.space === agent.space).length]).filter(([, n]) => n);
    const word = this.word.filter((n) => n.a.space === agent.space && n.at != null), [m] = word.length ? [word[0].m] : away[0] ?? [];
    const route = trip && routeFor(trip), here = trip && alongRoute(route, trip.d), on = trip && alongRoute(route, Math.min(1, trip.d + 0.1)), smokes = new Map();
    for (const a of trip ? list : []) {
      const t = this.trips[a.address];
      if (!t || a.space === agent.space || smokes.has(a.space) || !(a.status === "blocked" || this.errors.has(a.address))) continue;
      // Ahead of the party or behind it, as it lies on the map.
      const p = alongRoute(routeFor(t), t.d), [ux, uy, vx, vy] = [on.x - here.x, on.y - here.y, p.x - here.x, p.y - here.y];
      const bearing = (ux * vx + uy * vy) / ((Math.hypot(ux, uy) || 1) * (Math.hypot(vx, vy) || 1));
      smokes.set(a.space, { id: a.space, name: masked(a.space_name || "Expedition"), x: 0.5 + bearing * 0.36, go: () => run("agent.focus", { terminal: a.address }) });
    }
    return { towers: away.length > 0, ahead: !!m && !!trip && leadsOn(m.town, route, trip.d), smokes: [...smokes.values()], lost: !!home && ["cold", "login"].includes(home.state),
      fire: word.length ? { since: Math.max(...word.map((n) => now - n.at)), urgent: word.some((n) => n.blocked) } : null,
      away: away.map(([at, n]) => `${n} helper${n > 1 ? "s" : ""} at ${masked(at.name)}`).join("  ·  ") };
  }

  // Over the ride of a party whose machine is out of reach: what is wrong, and the way to log in.
  lostPlate(m, width, now) {
    return h_flex().absolute().left(0).top(this.word.length ? 50 : 10).w(width).justify_center()
      .child(h_flex().id("lost-plate").items_center().gap(9).px(10).py(4).rounded(4).border(2).border_color(m.state === "login" ? YELLOW : "#8b90a5").bg("#20222ef5").shadow_lg()
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .child(div().font_family(SERIF).font_weight(700).text_size(14).text_color("#e6e4ee").whitespace_nowrap()
          .child(m.state === "login" ? `${masked(m.name)} needs a login` : silence(m.since, now).replace(/^no word/, `No word from ${masked(m.name)}`)))
        .when(m.state === "login", (el) => el.child(button("lost-login", "Log in", () => this.logIn(m.name)))));
  }

  // One plate for all the news, over the map and the ride alike. Look opens the first of it.
  newsPlate(chosen, width) {
    const [n] = this.word, more = this.word.length - 1, all = more > 0 && !n.blocked, from = new Set(this.word.map((x) => x.m.name));
    const what = all ? `${this.word.length} helpers are done` : `${helperName(n.k)} ${n.blocked ? "needs you" : "is done"}`;
    const whose = !all && n.a.space !== chosen?.space && spaces().find((sp) => sp.id === n.a.space)?.name;
    const words = `Word from ${all && from.size > 1 ? `${from.size} machines` : masked(n.m.name)}: ${what}${whose ? ` · for ${masked(whose)}` : ""}${more > 0 && !all ? ` · ${more} more` : ""}`;
    return h_flex().absolute().left(0).top(10).w(width).justify_center()
      .child(h_flex().id("news-plate").items_center().gap(9).pl(10).pr(5).py(4).rounded(4).border(2).border_color(n.blocked ? "#ff4b3a" : "#ff9a3a").bg("#2a1a16f5").shadow_lg()
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .child(image(art("beacon-fire-a")).w(13).h(18).flex_none())
        .child(div().font_family(SERIF).font_weight(700).text_size(14).text_color("#ffe2b8").whitespace_nowrap().child(words))
        .child(div().id("news-look").px(10).py(2).rounded(3).cursor_pointer().bg(n.blocked ? "#ff4b3a" : "#ff9a3a").hover((el) => el.bg("#ffc04a"))
          .font_family(SERIF).font_weight(700).text_size(13).text_color("#2a1206")
          .on_click(() => { if (!this.role) this.dismiss(); run(n.agent ? "pane.focus" : "terminal.peek", { terminal: n.k.address }); }).child("Look")));
  }

  // A tower at its foot (x, y). A machine's own has a fire while it is connected and a small yellow one while it wants a
  // login, a small one only for news; lamps burn in the windows unless the machine is silent.
  tower(kind, { x, y, state, fire: news }, s, icy, sk) {
    const m = TOWERS[kind], name = kind === "station" ? "beacon" : "beacon-relay", w = m.w * s, h = m.h * s;
    const dark = sk.night * (0.8 - 0.1 * sk.moonlight), lamps = Math.min(1, sk.night * 1.8), fire = kind === "station" ? { lit: "fire", login: "ember" }[state] : news && "fire";
    const picture = (file, alpha) => image(art(`${name}${file}`)).absolute().left(0).top(0).w(w).h(h).when(alpha != null, (el) => el.opacity(alpha));
    const k = kind === "relay" ? 0.6 : state === "login" ? 0.7 : 1, fw = FLAME.w * k * s, fh = FLAME.h * k * s, free = !MOVING || MOVING.has("bodies"), halo = (kind === "relay" ? 44 : state === "login" ? 40 : 74) * s;
    return div().absolute().left((x - m.ax) * s).top((y - m.ay) * s).w(w).h(h)
      .child(picture(icy && snowyAt(x, y) ? "-snow" : ""))
      .when(dark > 0.02, (el) => el.child(picture("-dark", dark)))
      .when(dark > 0.02 && fire === "fire", (el) => el.child(picture("-glow", sk.night)))
      .when(lamps > 0.02 && state !== "cold", (el) => el.child(picture("-lit", lamps)))
      .when(!!fire, (el) => el
        .when(sk.night > 0.05, (x) => x.child(image(`${ART}/glow.svg`).absolute().left(m.fx * s - halo / 2).top(m.fy * s - halo * 0.6).w(halo).h(halo).opacity(sk.night * 0.8)))
        .child(div().absolute().left((m.fx - FLAME.ax * k) * s).top(m.fy * s - fh * 0.94)
          .child(hush(!free, () => twoFrames(`beacon-${fire}-a`, `beacon-${fire}-b`, 620, fw, fh), !free))));
  }

  station(m, s, icy, sk) {
    return this.tower("station", m, s, icy, sk).id(`tower-${m.name}`).cursor_pointer()
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((_e, cx) => this.togglePin(`t:${m.name}`, cx));
  }

  // A tower's plate: the machine's name, and its helpers or what is wrong with it.
  towerPlate(m, [x0, y0, x1, y1]) {
    const id = `t:${m.name}`, on = this.pin === id, well = m.state === "lit";
    return div().id(`plate-${m.name}`).absolute().left(x0).top(y0).w(x1 - x0).h(y1 - y0).flex().items_center().justify_center().whitespace_nowrap().cursor_pointer()
      .rounded(3).border(1).border_color(on ? GOLD : m.state === "login" ? YELLOW : well ? "#c8682a" : "#6f6a78").bg(on ? PARCH : "#2a1a16ee").shadow_md()
      .font_family(SERIF).font_weight(700).text_size(11.5).text_color(on ? INK : m.state === "login" ? YELLOW : well ? "#ffd9b0" : DIM)
      .hover((h) => h.bg(on ? PARCH : "#4a2c22")).on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((_e, cx) => this.togglePin(id, cx)).child(this.towerWords(m));
  }

  towerWords(m) {
    const n = m.helpers.length, word = m.state === "lit" ? n && `${n} helper${n > 1 ? "s" : ""}` : this.trouble(m);
    return [masked(m.name), word].filter(Boolean).join(" · ");
  }

  // What keeps a machine from answering, null when nothing does.
  trouble({ state, since }, now = Date.now()) {
    return { login: "needs a login", calling: "calling…", cold: silence(since, now) }[state] ?? null;
  }

  machineCard(m) {
    if (!m) return null;
    const box = TOWERS.station, go = (command, args) => () => { this.dismiss(); run(command, args); };
    const crew = (sp) => { const n = this.listed.filter((a) => a.space === sp.id).length; return `${n || "no"} agent${n === 1 ? "" : "s"}`; };
    const helpers = [...m.helpers].sort((a, b) => STATE_ORDER[a.status] - STATE_ORDER[b.status]);
    return { title: masked(m.name), badge: "", sub: `Another machine · ${this.trouble(m) ?? "connected"}`, x: m.x, y: m.y, lift: 0,
      beside: [m.x - box.ax, m.y - box.ay, m.x - box.ax + box.w, m.y - box.ay + box.h], pad: 44,
      text: { lit: "Its fire burns while Herdr is connected to it.", calling: "Herdr is reaching it.",
        login: "It wants a password or a code before it answers. What follows is as last seen.",
        cold: "Herdr cannot reach it. What follows is as last seen." }[m.state],
      rows: [["Stands by", PLACE[m.town].name],
        ...m.spaces.map((sp, i) => [i ? "" : "Spaces", `${masked(sp.name)} · ${crew(sp)}`, go("space.select", { id: sp.id }), `card-space-${sp.id}`]),
        ...helpers.map(({ k, status, agent, a }, i) => [i ? "" : "Helpers", `${helperName(k)} · ${HELPER_WORD[status]} · for ${nameOf(a)}`,
          go(agent ? "pane.focus" : "terminal.peek", { terminal: k.address }), `card-helper-${k.address}`])],
      actions: m.state === "lit" ? [["tower-space", "New space there", go("space.new", { machine: m.name })]]
        : m.state === "login" ? [["tower-login", "Log in", () => this.logIn(m.name)]] : [] };
  }

  // The great peaks: a small mountain at the summit and its name and height, the highest first as the map zooms in.
  // A name that would cover another tries the other side, and gives way if both are taken.
  peaks(s, dark) {
    const most = this.zoom >= 2.6 ? 2 : this.zoom >= 1.6 ? 1 : 0, out = [], names = [];
    const taken = [...(this.namesTaken ?? []), ...(this.lettersTaken ?? [])];
    const free = (b) => !taken.some((o) => b[0] < o[2] && b[2] > o[0] && b[1] < o[3] && b[3] > o[1]);
    const shown = PEAKS.filter((k) => k.rank <= most && this.vis(k.x, k.y, 30)).sort((a, b) => a.rank - b.rank || b.alt - a.alt);
    for (const k of shown) {
      const id = `k:${k.id}`, on = this.pin === id, X = k.x * s, Y = k.y * s;
      const px = k.rank ? 10.5 : 11.5, w = k.name.length * px * 0.5 + 44, h = 16;
      taken.push([X - 7, Y - 12, X + 7, Y]);
      const right = [X + 9, Y - 14, X + 9 + w, Y - 14 + h], left = [X - 9 - w, Y - 14, X - 9, Y - 14 + h];
      const side = [right, left, [X - w / 2, Y - 16 - h, X + w / 2, Y - 16], [X - w / 2, Y + 2, X + w / 2, Y + 2 + h],
        [X + 6, Y - 18 - h, X + 6 + w, Y - 18], [X - 6 - w, Y - 18 - h, X - 6, Y - 18], [X + 6, Y + 4, X + 6 + w, Y + 4 + h],
        [X - 6 - w, Y + 4, X - 6, Y + 4 + h]].find(free);
      const hover = (el) => el.cursor_pointer().on_click((_e, cx) => this.togglePin(id, cx));
      out.push(hover(div().id(`peak-${k.id}`).absolute().left(X - 7).top(Y - 12).w(14).h(11).child(image(`${ART}/peak.svg`).w(14).h(11))));
      if (!side) continue;
      taken.push(side);
      const plate = h_flex().items_baseline().gap(4).px(4).rounded(3).bg(dark ? "#141a30c4" : on ? "#fff4d4f0" : "#f6ecd2b8")
        .border(1).border_color(on ? GOLD : "#00000000")
        .child(div().whitespace_nowrap().font_family(SERIF).italic().font_weight(700).text_size(px).text_color(dark ? "#f0e4c0" : "#2b1a10").child(k.name))
        .child(div().whitespace_nowrap().font_family(SERIF).italic().text_size(9.5).text_color(dark ? "#b8b0c8" : "#6a4a2a").child(`${thousands(k.alt)} m`));
      names.push(hover(side === left
        ? div().id(`peak-name-${k.id}`).absolute().left(side[2] - 220).top(side[1]).w(220).flex().justify_end().child(plate)
        : div().id(`peak-name-${k.id}`).absolute().left(side[0]).top(side[1]).child(plate)));
    }
    return [...out, ...names];
  }

  // Each letter of a name stood along a line of the map, with a pale edge so it reads over any ground.
  lettering(letters, s, px, color, halo, weight, taken, card) {
    const out = [];
    letters.forEach(([ch, x, y], i) => {
      if (ch === " " || !this.vis(x, y, 20)) return;
      taken?.push([x * s - px * 0.5, y * s - px * 0.62, x * s + px * 0.5, y * s + px * 0.62]);
      const one = (dx, dy, c) => div().absolute().left(x * s - px + dx).top(y * s - px * 0.62 + dy).w(px * 2).flex().justify_center()
        .child(div().font_family(SERIF).italic().font_weight(weight).text_size(px).text_color(c).child(ch));
      for (const [dx, dy] of [[-1, -1], [1, 1]]) out.push(one(dx, dy, halo));
      const face = one(0, 0, card && this.pin === card ? GOLD : color);
      out.push(card ? face.id(`${card}#${i}`).cursor_pointer()
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation()).on_click((_e, cx) => this.togglePin(card, cx)) : face);
    });
    return out;
  }

  // Typing into the search: letters narrow it, the arrows choose, enter goes there, escape gives up.
  searchKey(e, cx) {
    const found = findPlaces(this.search);
    if (e.key === "escape") this.search = null;
    else if (e.key === "enter") { if (found[this.searchAt]) this.goTo(found[this.searchAt]); this.search = null; }
    else if (e.key === "backspace") { this.search = this.search.slice(0, -1); this.searchAt = 0; }
    else if (e.key === "down") this.searchAt = Math.min(found.length - 1, this.searchAt + 1);
    else if (e.key === "up") this.searchAt = Math.max(0, this.searchAt - 1);
    else if (e.key_char && e.key_char.length === 1 && !e.modifiers?.platform && !e.modifiers?.control) { this.search += e.key_char; this.searchAt = 0; }
    else return;
    cx.stop_propagation?.();
    cx.notify();
  }

  // Flies the map to a place found, close enough to see it, with its card open.
  goTo(r) {
    if (this.follow) poke();
    this.follow = null;
    this.cam = { x: r.x, y: r.y };
    if (this.zoom < 2.6) this.zoom = 2.6;
    if (r.card) { this.pin = r.card; this.pinnedAt = Date.now(); }
    this.cut++;
  }

  searchBox(v) {
    const found = findPlaces(this.search).slice(0, 8);
    const row = (r, i) => h_flex().id(`found-${i}`).gap(8).px(8).py(3).rounded(3).cursor_pointer().bg(i === this.searchAt ? "#323a56" : "#00000000")
      .hover((h) => h.bg("#323a56"))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((_e, cx) => { this.goTo(r); this.search = null; cx.notify(); })
      .child(div().flex_1().whitespace_nowrap().font_family(SERIF).font_weight(700).text_size(13).text_color(TEXT).child(r.name))
      .child(div().whitespace_nowrap().font_family(SERIF).italic().text_size(11.5).text_color(DIM).child(r.kind));
    return v_flex().absolute().left(Math.max(8, v.mapW / 2 - 170)).top(44).w(340).p(8).gap(4).rounded(4).border(2).border_color(GOLD)
      .bg("#1c2132f4").shadow_lg().on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .child(h_flex().gap(6).px(6).py(4).rounded(3).bg("#0c0e16").border(1).border_color(BRONZE)
        .child(div().text_color(GOLD).text_size(14).child("⌕"))
        .child(div().flex_1().font_family(SERIF).text_size(14).text_color(this.search ? TEXT : DIM)
          .child(this.search ? `${this.search}▏` : "Type a town, peak, river, lake, range…")))
      .children(this.search ? (found.length ? found.map(row) : [div().px(8).py(3).font_family(SERIF).italic().text_size(12).text_color(DIM)
        .child("Nothing by that name on the map")]) : [])
      .child(div().px(8).font_family(SERIF).italic().text_size(10.5).text_color(DIM).child("↑ ↓ to choose · enter to go · esc to close"));
  }

  // A home city hovered or chosen: the roads its caravans plan, out and home, as dashed gold lines.
  routePreview(list, s, wW, wH) {
    const traced = pick.trace && this.book?.ledger?.expeditions[pick.trace];
    if (traced) {
      const pts = routeOf(traced.path).pts.filter((_, i, all) => i % 2 === 0 || i === all.length - 1).map(([x, y]) => [x * s, y * s]);
      return [globalThis.window.paint_path(PathBuilder.stroke(5).add_polygon(pts, false).build(), "#1c213290").absolute().top(0).left(0).w(wW).h(wH),
        globalThis.window.paint_path(PathBuilder.stroke(2.4).dash_array([8, 5]).add_polygon(pts, false).build(), "#ffd76ae8").absolute().top(0).left(0).w(wW).h(wH)];
    }
    const id = this.pin ?? "", key = id.slice(2);
    const place = id[0] === "p" ? PLACE[key] : id[0] === "l" ? PLACE[LANDMARKS.find((m) => m.key === key)?.place] : null;
    if (!place?.home) return [];
    const seen = new Set(), out = [];
    for (const a of list) {
      const trip = this.trips[a.address], route = trip && routeFor(trip);
      if (!route || seen.has(route.key) || (route.path[0] !== place.id && route.path[route.path.length - 1] !== place.id)) continue;
      seen.add(route.key);
      const pts = route.pts.filter((_, i) => i % 2 === 0 || i === route.pts.length - 1).map(([x, y]) => [x * s, y * s]);
      out.push(globalThis.window.paint_path(PathBuilder.stroke(5).add_polygon(pts, false).build(), "#1c213290").absolute().top(0).left(0).w(wW).h(wH));
      out.push(globalThis.window.paint_path(PathBuilder.stroke(2.4).dash_array([8, 5]).add_polygon(pts, false).build(), "#ffd76ae8")
        .absolute().top(0).left(0).w(wW).h(wH));
    }
    return out;
  }

  // Lakes named in blue on their water: the great ones from afar, the rest as the map zooms in.
  lakes(s, dark) {
    const big = new Set(["Aral Sea", "Balkhash", "Issyk-Kul", "Qinghai Lake", "Lake Van", "Lake Urmia"]);
    const px = Math.max(10, 11 * Math.sqrt(s / 1.6)), out = [];
    for (const [name, x, y] of LAKE_NAMES) {
      if (TOWN_NAMES.has(name.toLowerCase())) continue;
      if ((this.zoom < 1.6 && !big.has(name)) || !this.vis(x, y, 40)) continue;
      const one = (dx, dy, c) => div().absolute().left(x * s - 100 + dx).top(y * s - px * 0.6 + dy).w(200).flex().justify_center()
        .child(div().whitespace_nowrap().font_family(SERIF).italic().font_weight(600).text_size(px).text_color(c).child(name));
      out.push(one(-1, -1, dark ? "#0c1024" : "#eef6fa"), one(1, 1, dark ? "#0c1024" : "#eef6fa"), one(0, 0, dark ? "#9fd0ee" : "#174f7a"));
    }
    return out;
  }

  // The lands of old, faint under everything, from afar only: they are the size of empires.
  kingdoms(s, dark) {
    if (this.zoom > 2.6) return [];
    const px = Math.max(11, 12 * Math.sqrt(s / 1.2));
    return KINGDOMS.filter(([, x, y]) => this.vis(x, y, 80)).map(([text, x, y]) => {
      const id = `q:${text}`, on = this.pin === id;
      return div().absolute().left(x * s - 160).top(y * s - px * 0.6).w(320).flex().justify_center()
        .child(div().id(`kingdom-${text}`).whitespace_nowrap().cursor_pointer().font_family(SERIF).font_weight(600).text_size(px)
          .text_color(on ? (dark ? "#ffd76a" : "#8a2318") : dark ? "#e6b4a0b0" : "#6e1e12a8").child(spaced(text))
          .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
          .on_click((_e, cx) => this.togglePin(id, cx)));
    });
  }

  // A scale bar for the middle of the view: a round number of kilometres, about a hundred pixels long.
  scaleBar(v) {
    const k = WORLD.w / ((114.5 - 25.5) * Math.PI / 180), top = Math.log(Math.tan(Math.PI / 4 + (47.5 * Math.PI) / 360));
    const lat = 2 * Math.atan(Math.exp(top - (v.oy + v.mapH / 2) / v.s / k)) - Math.PI / 2;
    const kmPerPx = (111.32 * Math.cos(lat)) / (WORLD.w / (114.5 - 25.5)) / v.s;
    const km = [2000, 1000, 500, 250, 200, 100, 50, 25].find((n) => n / kmPerPx <= 130) ?? 25, w = km / kmPerPx;
    return v_flex().absolute().left(v.mapW - 96 - w).top(v.mapH - 34).gap(2).items_start()
      .child(div().font_family(SERIF).italic().text_size(10.5).text_color("#2b1a10").px(3).rounded(2).bg("#f6ecd2c8").child(`${thousands(km)} km`))
      .child(h_flex().w(w).h(5).border(1).border_color("#2b1a10").bg("#f6ecd2").child(div().w(w / 2).h_full().bg("#2b1a10")));
  }

  // The great ranges named along their crests, letters spread wide as old maps do.
  ranges(s, dark, known) {
    const out = [];
    this.lettersTaken = [];
    for (const [text, size, line] of RANGE_LINES) {
      const px = Math.max(11, [16, 13, 11.5][size] * 1.12 * Math.sqrt(s / 1.6));
      const arc = measure(line), want = (text.length * px * 1.4) / s, span = Math.min(arc.len * 0.92, want);
      const start = (arc.len - span) / 2, step = text.length > 1 ? span / (text.length - 1) : 0;
      const letters = [...text].map((ch, i) => [ch, ...arc.at(start + i * step)]);
      const mid = arc.at(arc.len / 2), seen = known(mid[0], mid[1] + 6);
      out.push(...this.lettering(letters, s, px, !seen ? "#737a94" : dark ? "#f0e4c0" : "#3a2208",
        !seen ? "#05060c" : dark ? "#0c1024" : "#fff4d4", 700, this.lettersTaken, `m:${text}|${Math.round(mid[0])}|${Math.round(mid[1])}`));
    }
    return out;
  }

  // Each great river named in small blue letters along its own course, again every so often.
  rivers(s, dark) {
    if (this.zoom < 1.6) return [];
    const px = this.zoom >= 4 ? 12 : 10.5, key = `${s.toFixed(3)}`;
    const wide = (ch) => (/[A-Z]/.test(ch) ? 0.7 : /[mw]/.test(ch) ? 0.75 : /[iljtrf]/.test(ch) ? 0.34 : ch === " " ? 0.3 : 0.52) * px;
    if (this.riverKey !== key) {
      this.riverKey = key;
      this.riverText = [];
      for (const [name, pts] of RIVER_LINES) {
        const widths = [...name].map(wide), sum = widths.reduce((a, b) => a + b, 0);
        const arc = measure(pts), len = (sum + 6) / s, gap = Math.max(len * 3.5, 460 / s);
        for (let c = gap * 0.45; c + len / 2 < arc.len; c += gap) {
          // Slide a little along until the stretch is straight enough, gentle enough and not behind a ridge.
          for (const shift of SLIDES) {
            const a = c + shift * gap - len / 2, b = a + len;
            if (a < 0 || b > arc.len) continue;
            const p0 = arc.at(a), p1 = arc.at(b), chord = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]);
            // Upright letters on a slanting river stand further apart along it, so each clears the last.
            const flat = Math.abs(p1[0] - p0[0]) / Math.max(chord, 1e-6), stretch = 1 / Math.max(flat, 0.62);
            if (chord < len * 0.92 || flat < 0.62 || b + len * (stretch - 1) > arc.len || arc.hidden(a, a + len * stretch)) continue;
            let run = 3;
            const ltr = p1[0] >= p0[0], letters = [...name].map((ch, i) => {
              const k = ((run + widths[i] / 2) * stretch) / s;
              run += widths[i];
              return [ch, ...arc.at(ltr ? a + k : a + len * stretch - k)];
            });
            const m = letters[letters.length >> 1];
            this.riverText.push([name, letters, `r:${name}|${Math.round(m[1])}|${Math.round(m[2])}`]);
            break;
          }
        }
      }
    }
    const out = [];
    for (const [, letters, card] of this.riverText) {
      out.push(...this.lettering(letters, s, px, dark ? "#9fd0ee" : "#164f7c", dark ? "#0c1024" : "#f2f8f6", 600, null, card));
    }
    return out;
  }

  // Every place on screen: a mark for its kind, and its name beside it where there is room. Homes and cities have a
  // plate; the rest a soft backing. A name that would cover another tries the other side, above, then below, and a
  // minor one gives way.
  labels(s, known) {
    // Zoomed out, only the cities; passes and ports come in as the map grows, then the towns.
    const level = (p) => (p.home || p.kind === "city" ? 0 : p.kind === "pass" || p.kind === "port" || p.kind === "edge" ? 0.7 : 1.05);
    const shown = NETWORK.filter((p) => s >= level(p) && this.vis(p.x, p.y, 30))
      .sort((a, b) => (a.home ? 0 : RANK[a.kind]) - (b.home ? 0 : RANK[b.kind]));
    const taken = shown.map((p) => [p.x * s - 6, p.y * s - 6, p.x * s + 6, p.y * s + 6]);
    const free = ([x0, y0, x1, y1]) => taken.every(([a0, b0, a1, b1]) => x1 < a0 || x0 > a1 || y1 < b0 || y0 > b1);
    const marks = [], names = [];
    // A machine's plate goes under its tower, else over or beside it, and the towns' names keep off both.
    for (const m of this.machines.filter((x) => this.vis(x.x, x.y, 80))) {
      const t = TOWERS.station, X = m.x * s, top = (m.y - t.ay) * s, foot = (m.y - t.ay + t.h) * s, w = this.towerWords(m).length * 6.3 + 16, h = 18;
      const box = [[X - w / 2, foot + 1], [X - w / 2, top - h - 2], [X + t.w * s / 2, m.y * s - h], [X - t.w * s / 2 - w, m.y * s - h]].map(([x, y]) => [x, y, x + w, y + h]);
      const spot = box.find(free) ?? box[0];
      taken.push(spot, [X - t.w * s * 0.42, top + t.h * s * 0.2, X + t.w * s * 0.42, foot]);
      names.push(this.towerPlate(m, spot));
    }
    for (const p of shown) {
      const X = p.x * s, Y = p.y * s, seen = known(p.x, p.y) || !!this.book?.ledger?.discoveries[p.id];
      marks.push(this.mark(p, X, Y, seen));
      const big = p.home || p.kind === "city", size = p.home ? 13.5 : big ? 12 : 11;
      const w = p.name.length * size * (big ? 0.58 : 0.5) + (p.home ? 26 : big ? 16 : 10), h = size + (p.home ? 12 : big ? 8 : 5);
      const gap = p.home ? 12 : 9;
      const spot = [[X + gap, Y - h / 2], [X - gap - w, Y - h / 2], [X - w / 2, Y - gap - h], [X - w / 2, Y + gap]]
        .map(([x, y]) => [x, y, x + w, y + h]).find(free);
      if (!spot && !p.home) continue;
      const box = spot ?? [X + gap, Y - h / 2, X + gap + w, Y + h / 2];
      taken.push(box);
      names.push(this.plate(p, box, size, seen));
    }
    this.namesTaken = taken;
    return [...marks, ...names];
  }

  mark(p, X, Y, seen) {
    const at = (size) => div().absolute().left(X - size / 2).top(Y - size / 2).w(size).h(size).flex_none();
    const dim = seen ? 1 : 0.55;
    if (p.home) {
      return at(15).rounded(99).bg(PANEL).border(2).border_color(GOLD).shadow_md().opacity(dim).flex().items_center().justify_center()
        .child(div().w(5).h(5).rounded(1).bg(GOLD));
    }
    if (p.kind === "city") return at(10).rounded(99).bg("#b0301e").border(1).border_color("#f4ead2").opacity(dim);
    if (p.kind === "town") return at(7).rounded(99).bg("#28221e").border(1).border_color("#f4ead2").opacity(dim);
    if (p.kind === "port") return at(10).rounded(99).bg("#14283c").border(2).border_color("#7cc4f0").opacity(dim);
    if (p.kind === "ruin") return at(8).rounded(1).bg("#3c2816").border(1).border_color("#d9b878").opacity(dim);
    const glyph = p.kind === "pass" ? "▲" : p.y > WORLD.h - 6 ? "↓" : p.x > WORLD.w / 2 ? "→" : "←";
    return at(14).flex().items_center().justify_center().text_size(p.kind === "pass" ? 10 : 14).opacity(dim)
      .text_color(p.kind === "pass" ? "#e8e0f0" : "#a8e0a0").child(glyph);
  }

  plate(p, [x0, y0, x1, y1], size, seen) {
    const id = LANDMARK_AT[p.id] ? `l:${LANDMARK_AT[p.id]}` : VILLAGE_AT[p.name] ? `v:${p.name}` : `p:${p.id}`;
    const on = this.pin === id;
    const big = p.home || p.kind === "city";
    const colour = { town: "#f4ead2", pass: "#e6def2", port: "#d6ecfa", ruin: "#ecd6a2", edge: "#d6f2cf" }[p.kind] ?? GOLD;
    const face = on ? INK : !seen ? "#8f8a9e" : big ? GOLD : colour;
    let el = div().id(`name-${p.id}`).absolute().left(x0).top(y0).h(y1 - y0).flex().items_center().whitespace_nowrap().cursor_pointer()
      .font_family(SERIF).text_size(size).text_color(face)
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((_e, cx) => this.togglePin(id, cx));
    if (big) {
      el = el.px(p.home ? 3 : 6).rounded(4).font_weight(700).shadow_md().border(p.home ? 2 : 1)
        .border_color(on ? GOLD : !seen ? "#4a3d24" : p.home ? GOLD : BRONZE).bg(on ? PARCH : seen ? "#1c2132ee" : "#0a0c14e6")
        .hover((h) => h.bg(on ? PARCH : "#323a56"));
      return p.home ? el.child(div().px(5).rounded(2).border(1).border_color(on ? INK : BRONZE).child(p.name)) : el.child(p.name);
    }
    return el.px(4).rounded(3).italic().bg(on ? PARCH : "#0c0e16b8").hover((h) => h.bg(on ? PARCH : "#262c44e6")).child(p.name);
  }

  // The whole land, small, with a dot for every caravan and a frame round what the map shows. Click to look there.
  minimap(at, list, mapW, mapH, s, ox, oy) {
    const mw = Math.min(230, mapW * 0.24), mh = (mw * MINIMAP.h) / MINIMAP.w, k = mw / WORLD.w;
    return div().id("minimap").absolute().left(10).top(mapH - 44 - mh).w(mw).h(mh).rounded(3).border(1).border_color(BRONZE)
      .overflow_hidden().shadow_md().cursor_pointer()
      .tooltip("The whole road. Click to look there.")
      .on_mouse_down("left", (e, cx) => {
        cx.stop_propagation();
        const zz = Number(settings().zoom) || 1, p = e.local_position;
        if (!p) return;
        if (this.follow) poke();
        this.follow = null;
        this.cam = { x: p.x / zz / k, y: p.y / zz / k };
        this.cut++;
        cx.notify();
      })
      .child(image(`${ART}/minimap.png`).absolute().left(0).top(0).w(mw).h(mh))
      .children(list.map((a) => {
        const q = at.get(a.address);
        return q ? div().absolute().left(q.x * k - 2.5).top(q.y * k - 2.5).w(5).h(5).rounded(99).bg(STATE[a.status].color)
          .border(1).border_color("#000000aa") : null;
      }).filter(Boolean))
      .children(this.machines.map((m) => div().absolute().left(m.x * k - 2).top(m.y * k - 3).w(4).h(6).rounded(1)
        .bg({ lit: "#f98a24", login: YELLOW }[m.state] ?? "#6f6a78").border(1).border_color("#000000aa")))
      .child(div().absolute().left((ox / s) * k).top((oy / s) * k).w((mapW / s) * k).h((mapH / s) * k).border(1).border_color("#ffffffd0"));
  }

  // The road the chosen traveller has covered on this crossing, as a line of gold marks.
  trail(trip, s) {
    const r = routeFor(trip), lo = 0, hi = trip.d;
    const n = Math.min(200, Math.floor(((hi - lo) * r.km) / 22));
    const out = [], dot = Math.max(4, 2.3 * s);
    for (let i = 1; i < n; i++) {
      const k = i / n, p = alongRoute(r, lo + (hi - lo) * k);
      out.push(div().absolute().left(p.x * s - dot / 2).top((p.y + 2) * s - dot / 2).w(dot).h(dot).rounded(99).bg("#ffd76a")
        .border(1).border_color("#5a3210").opacity(0.45 + 0.55 * k));
    }
    return out;
  }

  // A place's card hangs by its name. A famous traveller's card keeps to a corner, since its subject will not stand still.
  // `clear` is how far down the map the card must keep, under the road band's news of a famous traveller.
  infoCard(c, v, clear = 4) {
    const w = Math.min(c.famous ? 380 : 320, v.mapW - 16);
    let x = c.famous ? Math.max(8, v.mapW - w - 48) : Math.max(8, Math.min(v.mapW - w - 8, c.x * v.s - v.ox - w / 2));
    // A landmark's card stands beside it, never over it.
    if (c.beside) {
      const [x0, , x1] = c.beside.map((m, i) => m * v.s - (i % 2 ? v.oy : v.ox)), pad = c.pad ?? 12;
      x = x1 + pad + w <= v.mapW - 8 ? x1 + pad : Math.max(8, x0 - pad - w);
    }
    const labelTop = c.famous ? 0 : Math.max(2, c.y * v.s - c.lift) - v.oy;
    // A place's card hangs under its name, or over it when there is more room there; either way it never leaves the map.
    const under = c.beside ? Math.max(clear, c.beside[1] * v.s - v.oy) : Math.max(clear, labelTop + 26), roomBelow = v.mapH - under - 8, roomAbove = labelTop - 4 - clear;
    const below = c.famous || c.beside || roomBelow >= 260 || roomBelow >= roomAbove;
    const top = c.famous ? clear + 6 : below ? under : clear;
    const room = c.famous ? v.mapH - clear - 16 : below ? roomBelow : roomAbove;
    const row = ([label, value, go, id]) => h_flex().gap(8).items_start()
      .when(!!go, (el) => el.id(id).rounded(3).cursor_pointer().hover((h) => h.bg("#323a56")).on_click(go))
      .child(div().w(70).flex_none().font_family(SERIF).italic().text_size(11.5).text_color(DIM).child(label))
      .child(div().flex_1().min_w(0).font_family(SERIF).text_size(12.5).text_color(TEXT).child(value));
    const card = v_flex().id("info-card").w(w).max_h(room).gap(6).p(12).rounded(4).border(2).border_color(c.famous ? GOLD : BRONZE).bg("#1c2132f2").shadow_lg()
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click(() => { this.pinnedAt = Date.now(); })
      .child(h_flex().flex_none().items_start().gap(8)
        .child(div().mt(c.famous ? 3 : 6).flex_none().text_color(GOLD).text_size(c.famous ? 13 : 9).child(c.famous ? "★" : "◆"))
        .child(div().flex_1().min_w(0).font_family(SERIF).font_weight(700).text_size(18).text_color(GOLD).child(c.title))
        .when(!!c.badge, (el) => el.child(div().flex_none().mt(2).px(6).py(1).rounded(3).bg("#00000040").font_family(SERIF).text_size(11).text_color(DIM).child(c.badge))))
      .child(div().flex_none().font_family(SERIF).italic().text_size(12).text_color(DIM).child(c.sub))
      .child(div().flex_none().h(1).bg(BRONZE))
      .child(div().id("info-body").flex_shrink(1).min_h(0).overflow_y_scrollbar()
        .child(v_flex().gap(6)
          .child(div().font_family(SERIF).text_size(13).line_height(1.4).text_color(TEXT).child(c.text))
          .children(c.rows.map(row))))
      .when(!!c.actions?.length, (el) => el.child(h_flex().flex_none().gap(8).mt(2).children(c.actions.map(([id, label, go]) => button(id, label, go)))))
      .when(!!c.famous, (el) => el.child(h_flex().flex_none().items_center().gap(8).mt(2)
        .child(button("tale-next", "Next tale  ›", (_e, cx) => { this.taleOf(c.famous, 1); this.pinnedAt = Date.now(); cx.notify(); }))
        .child(button("tale-ride", this.follow === `famous:${c.famous.who.key}` ? "Riding along" : "Ride along", (_e, cx) => this.rideFamous(cx, c.famous.who.key),
          this.follow === `famous:${c.famous.who.key}`))
        .child(div().flex_1())
        .child(div().font_family(SERIF).italic().text_size(11.5).text_color(DIM).child(`Tale ${c.tale + 1} of ${c.famous.who.tales.length}`))));
    return v_flex().absolute().left(x).top(top).w(w).h(Math.max(0, room)).when(!below, (el) => el.justify_end()).child(card);
  }

  topBar(list, now, sk, share) {
    const n = (st) => list.filter((a) => a.status === st).length;
    const stat = (value, label, color) => h_flex().items_center().gap(8).px(14).h_full().border_l(1).border_color(BRONZE)
      .child(dot(color, 10))
      .child(v_flex().gap(0)
        .child(div().font_family(SERIF).font_weight(700).text_size(15).text_color(TEXT).child(String(value)))
        .child(div().font_family(SERIF).text_size(10.5).text_color(DIM).child(label)));
    const dark = sk.night > 0.5, visit = this.visit, rumour = rumourAt(now, { ahead: this.ahead(list) });
    const word = visit && !this.met(visit)
      ? div().id("silk-famous").px(10).py(3).rounded(3).border(1).border_color(GOLD).bg("#4a3d1c").cursor_pointer().truncate()
        .font_family(SERIF).font_weight(700).text_size(12.5).text_color("#ffd76a").hover((el) => el.bg("#5a4a22"))
        .loop("opacity", { from: 0.5, to: 1, period: 900 })
        .on_click((_e, cx) => { this.meet(visit); cx.notify(); })
        .child(`★ ${visit.who.name} is ${visit.stop ? "stopping at" : "passing"} ${visit.stop?.name ?? visit.near} · hear the tale`)
      : div().truncate().font_family(SERIF).italic().text_size(11.5).text_color(DIM).child(rumour?.text ?? "The road is quiet");
    return h_flex().h(50).flex_none().items_center().rounded(4).border(2).border_color(BRONZE).bg(PANEL).overflow_hidden()
      .child(h_flex().h_full().items_center().gap(10).px(14).bg(HEAD)
        .child(image(art("camel-still")).w(25).h(30))
        .child(v_flex()
          .child(div().font_family(SERIF).font_weight(700).text_size(19).text_color(GOLD).child("THE SILK ROADS"))))
      .child(stat(n("working"), "on the road", STATE.working.color))
      .child(stat(n("blocked"), "need you", STATE.blocked.color))
      .child(stat(n("done"), "made camp", STATE.done.color))
      .child(stat(n("idle"), "resting", STATE.idle.color))
      .child(stat(thousands(Math.round(NETWORK_KM / 100) * 100), "km of roads", GOLD))
      .child(stat(`${Math.round(share * 100)}%`, "of the map charted", PARCH))
      .child(stat(`${foundCount(this.book)} / ${FINDABLE}`, "places found", GOLD))
      .child(v_flex().flex_1().min_w(0).h_full().items_center().justify_center().gap(2).px(12).border_l(1).border_color(BRONZE)
        .child(word)
        .child(div().id("silk-feasts").truncate().font_family(SERIF).italic().text_size(11).text_color(FEAST)
          .tooltip(feastNews(now).tip).child(feastNews(now).line)))
      .child(h_flex().id("silk-sky").h_full().items_center().gap(9).px(14).border_l(1).border_color(BRONZE).cursor_pointer()
        .bg(this.mode ? "#4a3d1c" : "#00000000").hover((el) => el.bg("#323a56"))
        .tooltip(`Sunrise ${hm(sk.rise)}, sunset ${hm(sk.set)} at ${LAT}° north today. Click to see the road at dawn, noon, dusk and night.`)
        .on_click((_e, cx) => { this.mode = MODES[(MODES.indexOf(this.mode) + 1) % MODES.length]; cx.notify(); })
        .child(image(`${ART}/${dark ? `moon-${sk.moon}` : "sun"}.svg`).w(26).h(26))
        .child(v_flex().gap(0)
          .child(div().font_family(SERIF).font_weight(700).text_size(14).text_color(TEXT).child(sk.name))
          .child(div().font_family(SERIF).italic().text_size(10.5).text_color(this.mode ? GOLD : DIM)
            .child(this.mode ? "preview · click for next" : dark ? MOONS[sk.moon] : `sun sets ${hm(sk.set)}`))))
      .child(div().px(14).h_full().flex().items_center().border_l(1).border_color(BRONZE)
        .font_family(SERIF).font_weight(700).text_size(17).text_color(TEXT).child(clock(now)))
      .child(div().id("silk-close").mr(10).px(10).py(3).rounded(3).border(1).border_color(BRONZE).cursor_pointer()
        .font_family(SERIF).text_size(12).text_color(DIM).hover((el) => el.text_color(TEXT).bg("#323a56"))
        .on_click(() => this.dismiss()).child("Close  esc"));
  }

  // The agents of each space, every space numbered as ctrl-1 to ctrl-9 pick them, even with no travellers.
  spaceGroups(sorted, kin) {
    const family = new Map(sorted.map((a) => [a.address, kin(a.address)]));
    // A helper that is an agent itself rides under its leader, not in a row of its own.
    const nested = new Set([...family.values()].flatMap((ks) => ks.map((x) => x.k.address)));
    const groups = new Map(spaces().map((sp) => [sp.id, { sp, name: sp.name, members: [] }]));
    for (const a of sorted) {
      if (nested.has(a.address)) continue;
      if (!groups.has(a.space)) groups.set(a.space, { sp: null, name: a.space_name || "Herdr", members: [] });
      groups.get(a.space).members.push(a);
    }
    const blocks = [...groups.values()].map(({ sp, name: space, members }, gi) => {
      const id = sp?.id ?? members[0]?.space ?? space;
      // Rows keep their places as caravans move: waiting first, oldest wait first, then by tab. Camped ones fold away.
      const order = (x, y) => (x.status === "blocked") === (y.status === "blocked")
        ? (x.status === "blocked" ? (x.since ?? 0) - (y.since ?? 0) : 0) || x.tab_index - y.tab_index || (x.address < y.address ? -1 : 1)
        : x.status === "blocked" ? -1 : 1;
      // A party lists who needs you, then its riders; those resting in the wagon fold away.
      const party = this.parties?.get(sp?.id ?? members[0]?.space);
      const listed = (list) => list.filter((a) => members.includes(a));
      const active = party ? listed([...party.attention, ...party.scouts]) : members.filter((a) => !camped(a)).sort(order);
      const camp = party ? listed(party.resting) : members.filter(camped).sort(order);
      const expedition = this.book?.ledger?.settings.style === "expedition" ? expeditionOf(this.book, sp?.id ?? members[0]?.space) : null;
      return { sp, space, members, id, machine: sp ? sp.machine ?? null : machineOf(members[0]?.address), here: !!sp?.active, n: sp?.index ?? gi + 1, party, active, camp, expedition,
        campKey: `camp:${sp?.id ?? space}`, home: PLACE[expedition?.home ?? homeOf(sp?.id ?? members[0]?.space)]?.name ?? "" };
    });
    return { family, blocks };
  }

  // The sidebar: one panel, its spaces and agents filling the height. The selected agent opens in its own row.
  caravanserai(sorted, helpers, now, kin) {
    const { family, blocks } = this.spaceGroups(sorted, kin);
    this.departing ??= new Set();
    const waiting = waitingOf(this, sorted, now);
    const mail = Object.values(this.book?.ledger?.letters ?? {}).sort((a, b) => b.at - a.at);
    const posted = new Set();
    this.shelves ??= new Set();
    // Letters still to read or answer stay in sight; the rest wait on a shelf behind one line.
    const pending = (x) => letterPending(this, x);
    const lettersOf = (key, list) => {
      const read = list.filter((x) => !pending(x)), open = this.shelves.has(key);
      return [...list.filter(pending).map((x) => letterRow(this, x)),
        ...(read.length ? [h_flex().id(`shelf-${key}`).items_center().gap(8).pl(12).pr(8).py(1).cursor_pointer().rounded(3)
          .hover((h) => h.bg("#2a3048")).on_click((_e, cx) => { if (!this.shelves.delete(key)) this.shelves.add(key); cx.notify(); })
          .child(div().w(8).text_size(10).text_color(BRONZE).child(open ? "▾" : "▸"))
          .child(div().font_family(SERIF).italic().text_size(11).text_color(DIM).child(`${read.length} letter${read.length > 1 ? "s" : ""} read`))] : []),
        ...(open ? read.map((x) => letterRow(this, x)) : [])];
    };
    const rowsOf = (a) => this.travellerRow(a, now, family);
    const needy = (a) => family.get(a.address)?.some((x) => x.status === "blocked");
    const spaceBlock = ({ sp, space, members, id, machine, here, n, party, active, camp, campKey, expedition, home }) => {
      const lost = machine && stateOf(machine).state !== "lit";
      const where = expedition ? `${whereabouts(this.book, expedition)}${party && departed(expedition) ? ` · ${party.sea ? (party.working ? "under sail" : "at anchor")
        : party.working ? "on the move" : CAMP_WORD[party.stage]}` : ""}` : null;
      const folded = this.folded.has(campKey), ready = !!expedition && !departed(expedition);
      const departing = ready && this.departing.has(expedition.id);
      return v_flex().id(`block-${id}`).gap(1).px(4).py(5).rounded(3).border(1).border_color(here ? "#e2bf6a55" : "#00000000").when(here, (el) => el.bg("#232941"))
        .when(!!lost, (el) => el.opacity(FAINT))
        .child(h_flex().id(`space-${id}`).items_center().gap(7).px(4).py(2).rounded(3)
          .when(!!sp && !here, (el) => el.cursor_pointer().hover((h) => h.bg("#2a3048"))
            .tooltip(n <= 9 ? `Go to this space · ctrl-${n}` : "Go to this space")
            .on_click(() => run("space.select", { id: sp.id })))
          .child(div().w(11).h(8).flex_none().border(1).border_color(members.length ? "#00000080" : BRONZE)
            .when(members.length > 0, (el) => el.bg(this.banner(members[0]))))
          .child(div().w(16).flex_none().font_family(SERIF).font_weight(700).text_size(11).text_color(BRONZE).child(ROMAN[n - 1] ?? String(n)))
          .child(div().min_w(0).truncate().font_family(SERIF).font_weight(700).text_size(14).text_color(GOLD).child(masked(space)))
          .child(div().flex_1())
          .child(div().id(`home-${id}`).flex_none().font_family(SERIF).italic().text_size(11).text_color(DIM)
            .tooltip("This space's caravans set out from here and come home here").child(home)))
        .when(!!where && !ready, (el) => el.child(div().id(`where-${id}`).pl(34).pr(4).pb(2).truncate().font_family(SERIF).italic().text_size(11)
          .text_color(DIM).tooltip(where).child(where)))
        // Left alone, a new expedition rides the journey chosen for it, so its choices wait behind one line.
        .when(ready, (el) => el.child(h_flex().id(`depart-${id}`).items_center().gap(6).ml(26).mr(4).px(4).rounded(3).cursor_pointer()
          .hover((h) => h.bg("#2a3048")).tooltip(where)
          .on_click((_e, cx) => { if (!this.departing.delete(expedition.id)) this.departing.add(expedition.id); cx.notify(); })
          .child(div().w(8).text_size(10).text_color(BRONZE).child(departing ? "▾" : "▸"))
          .child(div().min_w(0).truncate().font_family(SERIF).italic().text_size(11).text_color(GOLD).child("Ready to set out · choose its journey"))))
        .when(ready && departing, (el) => el.child(departure(this, expedition)))
        .children(active.map(rowsOf))
        .when(camp.length > 0, (el) => el.child(h_flex().id(`camp-${id}`).items_center().gap(8).pl(12).pr(8).py(1).cursor_pointer().rounded(3)
          .hover((h) => h.bg("#2a3048")).on_click((_e, cx) => this.fold(campKey).toggle(cx))
          .child(div().w(8).text_size(10).text_color(BRONZE).child(folded ? "▸" : "▾"))
          .child(div().font_family(SERIF).italic().text_size(11).text_color(DIM)
            .child(party ? `${camp.length} resting ${party.sea ? "aboard" : "in the wagon"}` : `${camp.length} at camp${active.length ? "" : ", none on the road"}`))))
        // A folded camp still shows the agent that is selected, and any whose helper needs you.
        .children(camp.filter((a) => !folded || a.address === this.selected || needy(a)).map(rowsOf))
        .children(lettersOf(id, mail.filter((x) => x.space === id && posted.add(x.id))));
    };
    const list = this.byMachine(blocks, family, now, spaceBlock), strays = lettersOf("strays", mail.filter((x) => !posted.has(x.id)));
    const head = h_flex().flex_none().items_center().gap(8).px(12).py(8).border_b(1).border_color("#8a6a3270")
      .child(div().font_family(SERIF).font_weight(700).text_size(14).text_color(GOLD).child("CARAVANSERAI"))
      .child(div().flex_1())
      .child(waiting.length
        ? h_flex().id("cvs-waiting").items_center().gap(6).px(5).py(1).rounded(3).cursor_pointer().hover((h) => h.bg("#3a1d16"))
          .tooltip(`Go to ${this.label(waiting[0])}, waiting longest`)
          .on_click(() => run("agent.focus", { terminal: waiting[0].address }))
          .child(dot(STATE.blocked.color, 7))
          .child(div().font_family(SERIF).font_weight(700).text_size(11.5).text_color(WAIT).child(`${waiting.length} need${waiting.length === 1 ? "s" : ""} you`))
        : div().font_family(SERIF).italic().text_size(11.5).text_color(DIM).child(`${sorted.length} traveller${sorted.length === 1 ? "" : "s"}`));
    return v_flex().flex_1().min_h(0).rounded(4).border(2).border_color(BRONZE).bg(PANEL).overflow_hidden()
      .child(head)
      .child(div().id("caravans").flex_1().min_h(0).overflow_y_scrollbar()
        .child(v_flex().gap(4).p(6)
          .when(sorted.length === 0, (el) => el.child(div().px(6).py(4).font_family(SERIF).italic().text_size(12.5).text_color(DIM)
            .child("No travellers yet. Agents join the road when they report their status.")))
          .children(list)
          .when(strays.length > 0, (el) => el.child(v_flex().gap(4).px(4).children(strays)))))
      .child(this.news(sorted, now));
  }

  // The spaces under a heading for each machine: this computer first, then the others by name. With no other machine
  // there is nothing to tell apart, so there are no headings.
  byMachine(blocks, family, now, draw) {
    const names = others();
    if (!names.length) return blocks.map(draw);
    // A heading counts the helpers at work there for agents elsewhere. They are listed under those agents.
    const towers = towersOf(names), away = this.awayOf(blocks.flatMap((b) => b.members), (address) => family.get(address) ?? []);
    return [null, ...names].flatMap((m) => {
      const mine = blocks.filter((b) => b.machine === m);
      if (!m && !mine.length) return [];
      return [this.machineHeading(m, towers.get(m), away.get(m)?.length ?? 0, now), ...mine.map(draw)];
    });
  }

  machineHeading(name, town, helpers, now) {
    const how = name ? stateOf(name) : { state: "here" }, { state } = how;
    const word = this.trouble(how, now) ?? [town && `at ${PLACE[town].name}`, helpers && `${helpers} helper${helpers > 1 ? "s" : ""}`].filter(Boolean).join(" · ");
    const tip = { here: "The spaces on this computer", lit: `${name} is connected`, calling: `Reaching ${name}`,
      login: `${name} wants a password or a code before it answers. Its agents are shown as last seen.`,
      cold: `${name} cannot be reached. Its agents are shown as last seen.` }[state];
    return h_flex().id(`machine-${name ?? "here"}`).items_center().gap(6).pl(6).pr(6).pt(6).pb(3).border_b(1).border_color("#8a6a3255").tooltip(tip)
      .when(!!name, (el) => el.child(flame(state, 13)))
      .child(div().min_w(0).truncate().font_family(SERIF).font_weight(700).text_size(12.5).text_color(state === "cold" ? DIM : PARCH)
        .child(name ? masked(name) : "This computer"))
      .child(div().flex_1())
      .when(!!word, (el) => el.child(div().flex_none().font_family(SERIF).italic().text_size(11).text_color(state === "login" ? YELLOW : DIM).child(word)))
      .when(state === "login", (el) => el.child(button(`login-${name}`, "Log in", (_e, cx) => {
        cx.stop_propagation();
        this.logIn(name);
      })));
  }

  // Only a person can type the password or code, so the login opens in a terminal on this computer.
  logIn(name) {
    const at = spaces().find((s) => !s.machine), what = { name: `Log in to ${name}`, argv: ["hc", "machine", "login", name] };
    this.dismiss();
    if (at) run("tab.new", { ...what, space: at.id });
    else run("space.new", { ...what, machine: "" });
  }

  // The latest news of the road in one line; a click shows a few more.
  news(sorted, now) {
    const lines = this.chronicleLines(sorted, now, this.newsOpen ? 5 : 1);
    return v_flex().id("news").flex_none().gap(5).px(12).py(8).border_t(1).border_color("#8a6a3270").cursor_pointer()
      .hover((h) => h.bg("#20263a")).tooltip(this.newsOpen ? "Show only the latest news" : "Show more news of the road")
      .on_click((_e, cx) => { this.newsOpen = !this.newsOpen; cx.notify(); })
      .when(lines.length === 0, (el) => el.child(div().font_family(SERIF).italic().text_size(11.5).text_color(DIM).child("The road is quiet.")))
      .children(lines.map((e, i) => h_flex().gap(7).items_start().opacity(1 - i * 0.13)
        .child(div().mt(5).child(dot(newsColor(e), 6)))
        .child(div().flex_1().min_w(0).font_family(SERIF).text_size(11.5).line_height(1.3).text_color(TEXT).child(masked(e.text)))
        .child(div().flex_none().mt(1).font_family(SERIF).italic().text_size(10.5).text_color(DIM).child(clock(e.at)))));
  }

  // One agent in the sidebar: status, name, helpers and a word. The selected one opens into a card with its story.
  travellerRow(a, now, family) {
    const on = this.selected === a.address, lit = this.hover === a.address;
    const party = this.parties?.get(a.space), role = party?.roles.get(a.address), kin = family.get(a.address) ?? [];
    const red = on ? "#8a2318" : WAIT, quiet = on ? QUILL : DIM;
    const [word, color, bold] = role === "error" ? [ROLE_WORD.error, red, true]
      : a.status === "blocked" ? [`${Math.max(1, Math.round((now - (a.since ?? now)) / 60000))}m`, red, true]
      : role === "scout" ? [party.sea ? "crewing the ship" : ROLE_WORD.scout, on ? INK : GOLD]
      : role === "resting" ? [party.sea ? "a passenger" : a.status === "done" ? "done · in the wagon" : ROLE_WORD.resting, quiet]
      : a.status === "working" ? ["riding", on ? INK : GOLD]
      : [a.status === "done" ? "done" : "resting", quiet];
    // The sidebar sits beside the terminals, so one click goes there; the dialog would close, so it asks for two.
    const direct = this.role === "caravanserai";
    // The helpers can be folded away, but not while one of them needs you.
    const held = kin.some((x) => x.status === "blocked"), fold = this.fold(`kin:${a.address}`), open = held || fold.open;
    const row = h_flex().id(`row-${a.address}`).items_center().gap(8).pl(on ? 11 : 12).pr(8).py(4).rounded(3).cursor_pointer()
      .when(!on, (el) => el.bg(lit ? "#2a3048" : "#00000000"))
      .on_hover((v, cx) => this.setHover(a.address, v, cx))
      .on_click((e, cx) => {
        if (direct && e.click_count > 1) return;
        if (!direct && e.click_count < 2) return this.select(a.address, cx);
        if (this.follow !== a.address) this.ride(a.address, cx);
        this.open(a);
      })
      .tooltip(`${direct ? "Click: follow it on the map and open its terminal"
        : "Click: light it up on the map · Double-click: follow it and open its terminal"}${kin.length ? ` · ${kin.length} helper${kin.length > 1 ? "s" : ""} travelling with it` : ""}`)
      .child(dot(STATE[a.status].color, 8))
      .child(div().min_w(0).truncate().font_family(SERIF).font_weight(700).text_size(13).text_color(on ? INK : TEXT).child(nameOf(a)))
      .child(div().flex_1())
      .child(div().flex_none().font_family(SERIF).text_size(11).text_color(color)
        .when(!!bold, (el) => el.font_weight(700)).when(!bold, (el) => el.italic()).child(word))
      .when(kin.length > 0, (el) => el.child(h_flex().id(`kin-fold-${a.address}`).flex_none().items_center().gap(3).px(3).rounded(3)
        .font_family(SERIF).text_size(11).text_color(quiet)
        .when(!held, (x) => x.hover((h) => h.bg(on ? "#d9c38e" : "#3a4260")).tooltip(open ? "Hide its helpers" : "Show its helpers")
          .on_click((_e, cx) => { cx.stop_propagation(); fold.toggle(cx); }))
        .child(String(kin.length)).child(div().text_size(10).child(open ? "▾" : "▸"))));
    const rows = open ? kin.map((x) => this.helperRow(a, x)) : [];
    if (!on) return rows.length ? v_flex().child(row).children(rows) : row;
    const kind = typeOf(a), spr = SPRITES[kind], tale = story(a, this.trips[a.address], now, party);
    const card = v_flex().my(2).rounded(3).border(1).border_color(GOLD).bg(PARCH)
      .child(row)
      .child(h_flex().gap(10).items_start().pl(12).pr(10).pb(8)
        .child(div().w(44).h(46).flex_none().rounded(3).border(1).border_color(BRONZE).bg("#2a2015").flex().items_center().justify_center()
          .child(image(art(`${kind}-still`)).w((spr.w * 34) / spr.h).h(34)))
        .child(v_flex().flex_1().min_w(0).gap(2)
          .child(div().font_family(SERIF).text_size(12.5).line_height(1.35).text_color(tale.alarm ? "#8a2318" : INK).child(tale.line))
          .child(div().font_family(SERIF).italic().text_size(11.5).text_color(QUILL).child(tale.sub))))
      .child(h_flex().gap(6).pl(12).pr(10).pt(7).pb(9).border_t(1).border_color("#8a6a3255")
        .when(!direct, (el) => el.child(inkButton("silk-go", "Go", () => this.open(a), true)))
        .child(inkButton("silk-ride", this.follow === a.address ? "Following" : "Follow", (_e, cx) => this.ride(a.address, cx), this.follow === a.address))
        .child(inkButton("silk-journal", "Journal", (_e, cx) => this.setJournal(a.address, cx), this.journal === a.address)));
    return rows.length ? v_flex().child(card).children(rows) : card;
  }

  // A helper under the agent that started it, on the lines of its branch. A flame names its machine when that is not
  // its agent's own.
  helperRow(a, { k, status, agent, lines }) {
    const machine = machineOf(k.address), abroad = machine && machine !== machineOf(a.address);
    const state = machine ? stateOf(machine).state : null, lost = !!abroad && state !== "lit", here = focused()?.terminal === k.address;
    return h_flex().id(`kin-${k.address}`).h(22).items_center().pl(15).pr(8).rounded(3).cursor_pointer()
      .when(here, (el) => el.bg("#3a4260")).hover((h) => h.bg("#2a3048")).when(lost, (el) => el.opacity(FAINT))
      .tooltip(`${STATE[status].label}${lost ? " when last seen" : ""} · click to ${agent ? "go to it" : "peek"}`)
      .on_click(() => run(agent ? "pane.focus" : "terminal.peek", { terminal: k.address }))
      .children(lines.map((line) => div().relative().w(12).h(22).flex_none()
        .when(line !== "", (el) => el.child(div().absolute().left(0).top(0).w(1).h(line === "└" ? 11 : 22).bg(BRONZE)))
        .when(line === "└" || line === "├", (el) => el.child(div().absolute().left(0).top(11).w(8).h(1).bg(BRONZE)))))
      .child(dot(STATE[status].color, 6))
      .child(div().ml(6).min_w(0).truncate().font_family(SERIF).text_size(12).text_color(here ? TEXT : "#c9bfae")
        .child(helperName(k)))
      .when(!!abroad, (el) => el.child(h_flex().flex_none().items_center().gap(3).ml(8)
        .child(flame(state, 11)).child(div().font_family(SERIF).italic().text_size(11).text_color(DIM).child(masked(machine)))))
      .child(div().flex_1())
      .child(div().flex_none().ml(8).font_family(SERIF).text_size(11).text_color(status === "blocked" ? WAIT : status === "working" ? GOLD : DIM)
        .when(status === "blocked", (el) => el.font_weight(700)).when(status !== "blocked", (el) => el.italic()).child(HELPER_WORD[status]));
  }

  fold(title) {
    return { open: !this.folded.has(title), toggle: (cx) => {
      if (!this.folded.delete(title)) this.folded.add(title);
      localStorage.setItem("folded", JSON.stringify([...this.folded]));
      cx.notify();
    } };
  }

  chronicleLines(list, now, max) {
    return this.events.length ? this.events.slice(0, max)
      : list.slice(0, Math.max(1, max - 1)).map((a) => ({ at: a.since ?? now, place: stopAt(this.trips[a.address]).near, status: a.status,
        text: `${nameOf(a)} · ${STATE[a.status].label.toLowerCase()}` }));
  }

  // Bubbles over whoever is speaking: a caravan's over its name plate, the traveller of history's over theirs.
  voices(shown, at, guest, s, now, sk, season, helpers) {
    const name = season.t < 0.5 ? season.from : season.to;
    const said = this.withCompany(speech(shown, this.trips, this.talks ?? [], now, (a) => ({ night: sk.night > 0.5, season: name,
      lodged: !!at.get(a.address)?.lodged, helpers: helpers.get(a.address) ?? 0 })), shown, now);
    const out = [];
    for (const a of shown) {
      const text = said.get(a.address), pos = at.get(a.address);
      if (!text || !pos) continue;
      const h = SPRITES[typeOf(a)].h * s * 0.9, top = pos.y * s - h - 18 - (pos.lift ?? 0);
      out.push(this.bubble(`say-${a.address}`, text, pos.x * s, top - 2, false, pos.y * s + 2));
    }
    for (const g of guest) {
      const me = `famous:${g.who.key}`;
      if (!said.has(me)) continue;
      const h = SPRITES[g.who.kind].h * s * 0.95;
      out.push(this.bubble(`say-${me}`, said.get(me), g.pos.x * s, g.pos.y * s - h - 24, true, g.pos.y * s + 2));
    }
    // The people of the road. A villager, herder, ferryman or innkeeper steps out to the roadside to speak.
    for (const [who, text] of said) {
      const [kind, key] = who.split(":");
      if (!key || kind === "famous") continue;
      let x, y, tall;
      if (kind === "npc") {
        const n = NPCS[key], p = along(npcAt(n, now).d), side = n.dir > 0 ? -4 : 4;
        [x, y, tall] = [p.x + p.nx * side, p.y + p.ny * side + 2, SPRITES[n.kind].h * 0.7];
      } else {
        // A town or inn speaks from beside its place; a ferryman from the spot where the road meets the river.
        const spot = kind === "bridge" ? key.split("|").map(Number) : kind === "herd" ? [HERDS[key][1] + 8, HERDS[key][2] + 6]
          : PLACE[key] ? [PLACE[key].x - 13, PLACE[key].y + 7] : null;
        if (!spot) continue;
        [x, y] = spot;
        const look = `folk-${hash(who) % 3}`, w = SPRITES[look].w * s * 0.8;
        tall = SPRITES[look].h * 0.8;
        out.push(div().absolute().left(x * s - w / 2).top((y - tall) * s)
          .child(twoFrames(`${look}-a`, `${look}-b`, 700, w, tall * s, true)));
      }
      out.push(this.bubble(`say-${who}`, text, x * s, (y - tall) * s - 4, false, y * s + 2));
    }
    return out;
  }

  // A line spoken on the road, in an oval bubble whose tail ends at y, or rises from `feet` when there is no room above.
  // Border, fill and shadow are the same oval in three colours, and the fill's tail is drawn last, over the border where they
  // join. The oval is sized to the text as last measured; until then, to a guess.
  bubble(id, text, x, y, gold, feet) {
    const v = this.view, fill = gold ? "#fff0c4" : PARCH, edge = gold ? GOLD : BRONZE;
    const seen = this.said.get(text);
    const tw = seen?.w ?? Math.min(150, text.length * 5.6), th = seen?.h ?? Math.ceil((text.length * 5.6) / 150) * 14.4;
    // Room for the text's corners inside the curve.
    const W = Math.max(tw + 36, tw * 1.3), H = Math.max(th + 18, th * 1.7), BW = W + 3, BH = H + 3;
    const ratio = Math.max(15, Math.min(90, Math.round((W / H) * 10)));
    const TW = 15, TH = (TW * 22) / 24, SINK = 4;
    const mid = Math.max(v.ox + BW / 2 + 4, Math.min(v.ox + v.mapW - BW / 2 - 4, x));
    const tip = Math.max(-W * 0.28, Math.min(W * 0.28, x - mid));
    // The tail's foot sits a little inside the curve, which rises away from the middle.
    const base = tip + TW / 4, rise = (H / 2) * (1 - Math.sqrt(Math.max(0, 1 - (base / (W / 2)) ** 2)));
    const under = y - (TH - rise - SINK) - BH < v.oy + 4;
    const top = under ? feet + 2 + TH - rise - SINK : y - TH - BH + 1.5 + rise + SINK;
    const oval = (color, left, top2, w, h) => svg(`${ART}/oval-${ratio}.svg`).absolute().left(left).top(top2).w(w).h(h).text_color(color);
    const tailAt = BW / 2 + tip - TW / 4;
    const tail = (color, grow) => svg(`${ART}/tail-${under ? "up" : "down"}.svg`).absolute().left(tailAt - grow).w(TW + 2 * grow).h(TH + grow * 1.1)
      .top(under ? 1.5 + rise + SINK - TH - grow * 1.1 : 1.5 + H - rise - SINK).text_color(color);
    return div().id(id).absolute().left(mid - BW / 2).top(top).w(BW).h(BH)
      .child(oval("#00000040", 0, 3, BW, BH))
      .child(oval(edge, 0, 0, BW, BH))
      .child(tail(edge, 1.5))
      .child(oval(fill, 1.5, 1.5, W, H))
      .child(tail(fill, 0))
      .child(div().id(`${id}-text`).absolute().left(1.5 + (W - tw) / 2).top(1.5 + (H - th) / 2).max_w(150).text_center()
        .font_family(SERIF).italic().text_size(11.5).line_height(1.25).text_color(INK)
        .on_size_change((size, cx) => {
          const zz = Number(settings().zoom) || 1, m = { w: size.width / zz, h: size.height / zz };
          const was = this.said.get(text);
          if (was && Math.abs(was.w - m.w) < 0.5 && Math.abs(was.h - m.h) < 0.5) return;
          if (this.said.size > 200) this.said.clear();
          this.said.set(text, m);
          cx.notify();
        })
        .child(text));
  }

  // The whole road in cross-section, with every traveller on it at the height they have climbed to.
  strip(sorted, W, plotH, chosen, now) {
    const inner = W - 4, top = 17, H = top + plotH + 18;
    const trip = chosen && this.trips[chosen.address], route = trip ? routeFor(trip) : CLASSIC_ROUTE, done = trip?.d ?? 0;
    const yOf = (d) => top + groundY(route, d, plotH);
    const label = (x, text, y, color, bold) => {
      const left = Math.max(3, Math.min(inner - 123, x - 60));
      return div().absolute().left(left).top(y).w(120).flex()
        .when(left === x - 60, (el) => el.justify_center()).when(left > x - 60, (el) => el.justify_start()).when(left < x - 60, (el) => el.justify_end())
        .child(div().whitespace_nowrap().font_family(SERIF).font_weight(bold ? 700 : 400).text_size(11).text_color(color).child(text));
    };
    const season = seasonOn(today(now)), which = SEASONS.indexOf(season.t < 0.5 ? season.from : season.to);
    const key = `${route.key}|${Math.round(inner)}|${Math.round(plotH)}|${which}`;
    // Built just after the render, which must stay quick; until then the last road's land stands in.
    if (RELIEF.done.has(key)) this.relief = RELIEF.done.get(key);
    else if (RELIEF.job?.key !== key) RELIEF.job = { key, args: [route, inner, top, plotH, which] };
    const columns = (this.relief ?? []).map(([left, y, w, h, path, bg]) => globalThis.window.paint_path(path, bg)
      .absolute().left(left).top(y).w(w).h(h));
    // Places on the way: cities, homes and landmarks named, towns as dots, high passes flagged.
    const named = route.stops.filter((p) => p.home || p.kind === "city" || LANDMARK_AT[p.id]);
    const passes = route.stops.filter((p) => p.kind === "pass" && p.alt > 2000);
    const sameRoad = sorted.filter((a) => routeFor(this.trips[a.address]).key === route.key);
    return div().id("strip").relative().w(W).h(H + 4).flex_none().rounded(4).border(2).border_color(BRONZE).bg("#141827").overflow_hidden()
      .children(columns)
      .children([2000, 4000].map((m) => div().absolute().left(5).top(top + plotH - riseOf(m, plotH) - 12).font_family(SERIF).italic().text_size(9.5)
        .text_color("#ece0c499").child(`${thousands(m)} m`)))
      .child(div().absolute().left(0).top(top + plotH).w(inner).h(2).bg("#00000066"))
      .when(!!trip, (el) => el.child(div().absolute().left(0).top(top + plotH).w(done * inner).h(2).bg(GOLD)))
      .children(route.stops.filter((p) => !named.includes(p)).map((m) => div().absolute().left(m.d * inner - 1.5).top(yOf(m.d) - 1.5).w(3).h(3)
        .rounded(99).bg("#ece0c4").opacity(0.75)))
      .children(named.flatMap((m, i) => {
        const x = Math.min(inner - 3, Math.max(2, m.d * inner)), y = yOf(m.d), up = i % 2 === 0;
        const key = LANDMARK_AT[m.id], on = key && this.pin === `l:${key}`;
        return [
          div().absolute().left(x).top(up ? 15 : y).w(1).h(up ? Math.max(0, y - 15) : H - 16 - y).bg(on ? GOLD : "#e2bf6a66"),
          div().absolute().left(x - 3).top(y - 3).w(7).h(7).rounded(99).bg(on ? PARCH : m.home ? GOLD : "#e2bf6acc").border(1).border_color("#2b1a10"),
          label(x, m.name, up ? 1 : H - 15, on ? GOLD : TEXT, on || m.home),
        ];
      }))
      .children(passes.map((m) => div().absolute().left(Math.min(inner - 160, m.d * inner + 8)).top(top + 2).whitespace_nowrap().font_family(SERIF)
        .italic().text_size(10.5).text_color(TEXT).child(`${m.name}, ${thousands(m.alt)} m`)))
      .children(route.cross.map((c, i) => div().id(`cross-${i}`).absolute().left(c.d * inner - 6).top(yOf(c.d) - 16).w(12).h(12).flex()
        .items_center().justify_center().text_size(12).font_weight(700).text_color("#8fd0f2").child("≈")
        .tooltip(`Crosses the ${c.river}${c.ice ? ", on the ice in winter" : ""}`)))
      .children(route.segs.filter((g) => EDGES[g.edge].sea).map((g, i) => image(`${ART}/boat.svg`).id(`ship-${i}`)
        .absolute().left(((g.k0 + g.k1) / 2 / route.km) * inner - 10).top(top + plotH - 17).w(20).h(17).tooltip("By sea")))
      .on_mouse_move((e, cx) => {
        const x = Math.max(0, Math.min(inner, e.local_position.x - 2));
        if (Math.abs((this.stripX ?? -9) - x) >= 2) { this.stripX = x; cx.notify(); }
      })
      .on_hover((on, cx) => { if (!on && this.stripX != null) { this.stripX = null; cx.notify(); } })
      .when(this.stripX != null, (el) => {
        const d = this.stripX / inner, at = alongRoute(route, d), here = stopOn(route, d), left = this.stripX > inner - 260;
        const text = `${here.near} · ${thousands(Math.round(at.alt / 10) * 10)} m · ${thousands(Math.round(d * route.km))} km from ${route.stops[0].name}`;
        return el.child(div().absolute().left(this.stripX).top(top).w(1).h(plotH).bg("#ffd76ab0"))
          .child(div().absolute().left(this.stripX - 3).top(yOf(d) - 3).w(7).h(7).rounded(99).bg("#ffd76a").border(1).border_color(INK))
          .child(div().absolute().top(top + 1).when(left, (x) => x.right(inner - this.stripX + 8)).when(!left, (x) => x.left(this.stripX + 8))
            .px(6).py(1).rounded(3).bg("#1c2132ee").border(1).border_color(BRONZE).whitespace_nowrap().font_family(SERIF).text_size(11)
            .text_color(TEXT).child(text));
      })
      .children(sameRoad.map((a) => {
        const d = this.trips[a.address]?.d ?? 0, on = this.selected === a.address || this.hover === a.address;
        const size = on ? 14 : 11;
        return glide(v_flex().id(`pin-${a.address}-${this.measured ? 1 : 0}`).absolute().items_center().w(size)
          .left(Math.max(1, Math.min(inner - size - 1, d * inner - size / 2))).top(yOf(d) - size - 7).cursor_pointer())
          .tooltip(`${nameOf(a)} · ${kmFrom(this.trips[a.address])} · ${metres(this.trips[a.address])}`)
          .on_hover((v, cx) => this.setHover(a.address, v, cx))
          .on_click((_e, cx) => this.select(a.address, cx))
          .when(troubleOf(a, now) >= 2, (el) => el.loop("opacity", { from: 0.35, to: 1, period: 700 }))
          .child(div().w(size).h(size).rounded(99).bg(STATE[a.status].color).border(2).border_color(on ? PARCH : "#14182799"))
          .child(div().w(on ? 2 : 1.5).h(7).bg(on ? PARCH : STATE[a.status].color));
      }));
  }

  render() {
    motion.drawing = true;
    try { return this.draw(); } finally { motion.drawing = false; motion.hush = false; MOVING = null; }
  }

  draw() {
    if (this.bar) return renderBar(this);

    const now = Date.now(), band = this.role === "map";
    if (props()?.overlay) DIALOG_AT = now;
    motion.hidden = band && COVERED;
    this.drawnAt = now;
    const mode = this.role === "caravanserai" ? "panel" : this.modeNow(now);
    MOVING = mode === "explore" || mode === "hidden" || mode === "inactive" ? null : MOVES[mode];
    // In a calm mode nothing outside the layers MOVES allows may loop, the famous traveller's banner included.
    motion.hush = !!MOVING;
    motion.pose = Math.floor(now / PACE.work) % 2;
    if (this.role !== "caravanserai") mapDraws(now);
    const { list, trips, events, fog, talks, book } = step(this, now);
    Object.assign(this, { trips, events, fog, talks, book });
    const visits = this.visits = visitsAt(now), visit = this.visit = this.featured(visits);
    if (this.pin?.startsWith("f:") && !visits.some((v) => `f:${v.who.key}` === this.pin)) this.pin = null;
    this.bannersFor(list);
    // Whether the land at a point of the map has been charted. Until it has, a town there is only a name.
    const known = this.known = (x, y) => this.whole || charted(this.fog, Math.max(0, Math.min(FOG.rows - 1, Math.floor(y / FOG.cell))) * FOG.cols
      + Math.max(0, Math.min(FOG.cols - 1, Math.floor(x / FOG.cell))), now) > 0.5;
    const helpers = new Map(), families = new Map(), parentOf = new Map(), errors = new Set();
    for (const k of terminals()) {
      if (k.status === "error") errors.add(k.address);
      if (!k.parent || k.state !== "live") continue;
      helpers.set(k.parent, (helpers.get(k.parent) ?? 0) + 1);
      parentOf.set(k.address, k.parent);
      if (!families.has(k.parent)) families.set(k.parent, []);
      families.get(k.parent).push(k);
    }
    this.errors = errors;
    this.parties = this.partiesOf(list, now);
    const listed = new Map(list.map((a) => [a.address, a.status]));
    // An agent's helpers, and theirs in turn, each with the lines of its branch and a status the map knows.
    const kin = (parent, lead = [], seen = new Set([parent])) => {
      const members = (families.get(parent) ?? []).filter((k) => !seen.has(k.address));
      return members.flatMap((k, i) => {
        seen.add(k.address);
        const word = listed.get(k.address) ?? (k.status === "error" ? "blocked" : k.status), last = i === members.length - 1;
        return [{ k, status: STATE[word] ? word : "idle", agent: listed.has(k.address), lines: [...lead, last ? "└" : "├"] },
          ...kin(k.address, [...lead, last ? "" : "│"], seen)];
      });
    };
    this.kin = kin;
    const sorted = [...list].sort((x, y) => STATE_ORDER[x.status] - STATE_ORDER[y.status]
      || (this.trips[y.address]?.d ?? 0) - (this.trips[x.address]?.d ?? 0) || y.seq - x.seq);
    setAgentOrder(sorted.map((a) => a.address));
    this.followFocus(sorted, parentOf);
    if (BENCH?.pick) this.selected = list.find((a) => realName(a) === BENCH.pick)?.address ?? this.selected;
    const chosen = sorted.find((a) => a.address === this.selected) ?? sorted[0];
    if (chosen) this.selected = chosen.address;
    air(this.whereAbout(chosen, now), now);
    if (this.role === "caravanserai") {
      return v_flex().id("silk-root").size_full().bg(BACK).p(10).child(this.caravanserai(sorted, helpers, now, kin));
    }
    if (this.follow !== this.seenFollow) {
      if (this.follow && this.zoom < this.closeUp()) this.zoom = this.closeUp();
      this.seenFollow = this.follow;
      this.cut++;
    }
    // The layout's Motion option stops or starts the map's animations when it changes, as x does.
    const motionOption = option("motion");
    if (motionOption && motionOption !== this.motionSeen) {
      if (this.motionSeen != null) { setStill(motionOption === "still"); this.cut++; }
      this.motionSeen = motionOption;
    }
    // The layout's Map option switches the fog when it changes, as m does.
    const fogOption = option("fog");
    if (fogOption && fogOption !== this.fogSeen) {
      if (this.fogSeen != null) {
        this.whole = fogOption === "whole";
        localStorage.setItem("whole", this.whole ? "1" : "0");
      }
      localStorage.setItem("fogSeen", this.fogSeen = fogOption);
    }
    const sk = sky(now, this.mode);
    shadeNow = sk.night * (0.8 - 0.1 * sk.moonlight) * 0.6;
    const dark = sk.night > 0.5;
    const season = BENCH?.season ? { from: BENCH.season, to: BENCH.season, t: 0 } : seasonOn(today(now));

    const pad = 12, gap = 10, topH = 50, ratio = PROFILE.h / PROFILE.w;
    let mapW, mapH, base;
    if (band) {
      // The band is wider than the map's shape: the map covers it and is dragged to see the rest.
      mapW = Math.max(200, this.size.width);
      mapH = Math.max(120, this.size.height);
      base = Math.max(mapW / WORLD.w, mapH / WORLD.h);
    } else {
      const availW = Math.max(300, this.size.width - pad * 2 - LEFT_W - gap - 10);
      // The strip under the map keeps the shape of its picture, so its height follows the map's width.
      const total = Math.max(260, this.size.height - pad * 2 - topH - gap * 2 - 10);
      // The map takes all the room beside the panels and above the strip; the land is wider than that, so it is dragged.
      mapW = availW;
      mapH = Math.max(160, total - 39 - 8 * ratio - mapW * ratio);
      base = Math.max(mapW / WORLD.w, mapH / WORLD.h);
    }
    // With nobody to ride with, the ride waits for the next agent.
    if (this.cinema && !chosen) this.rideDue = true;
    if (!chosen || pick.book || this.journal) this.cinema = false;
    else if (this.rideDue) {
      this.cinema = true;
      this.rideDue = false;
      this.drag = this.pin = null;
    }
    const share = band && this.cinema ? 0 : chartedShare(this.fog, now);
    this.machines = this.machinesOf(list);
    this.word = this.ear ? newsOf(this.machines, this.ear) : [];
    const news = () => this.newsPlate(chosen, mapW), own = chosen && machineOf(chosen.address);
    const lost = own && this.machines.find((m) => m.name === own && ["cold", "login"].includes(m.state));
    const map = this.cinema
      ? this.roadside(chosen, mapW, mapH, now, mode, season, sk, list, helpers)
      : this.atlas({ mapW, mapH, base, now, band, chosen, list, helpers, visit, season, sk, dark, known, share });

    const measure = (size, cx) => {
      const zz = Number(settings().zoom) || 1;
      this.size = { width: size.width / zz, height: size.height / zz };
      this.measured = true;
      cx.notify();
    };
    if (band) {
      return div().id("silk-root").relative().size_full().bg(BACK).overflow_hidden()
        .track_focus(this.keys)
        .on_key_down((e, cx) => this.key(e, cx, sorted))
        .on_size_change(measure)
        .child(map)
        .when(this.word.length > 0, (el) => el.child(news()))
        .when(this.cinema && !!lost, (el) => el.child(this.lostPlate(lost, mapW, now)))
        .when(!this.cinema && !!visit && !this.word.length, (el) => el.child(h_flex().absolute().left(0).top(10).w(mapW).justify_center()
          .child(div().id("silk-famous").px(10).py(3).rounded(3).border(1).border_color(GOLD).bg("#4a3d1ce6").cursor_pointer()
            .font_family(SERIF).font_weight(700).text_size(12.5).text_color("#ffd76a").hover((el) => el.bg("#5a4a22"))
            .when(!this.met(visit), (el) => el.loop("opacity", { from: 0.5, to: 1, period: 900 }))
            .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
            .on_click((_e, cx) => { this.meet(visit); cx.notify(); })
            .child(`★ ${visit.who.name} is ${visit.stop ? "stopping at" : "passing"} ${visit.stop?.name ?? visit.near} · hear the tale${visits.length > 1 ? ` · ${visits.length - 1} more on the road` : ""}`))));
    }
    return v_flex().id("silk-root").size_full().bg(BACK).p(pad).gap(gap)
      .track_focus(this.keys)
      .on_key_down((e, cx) => this.key(e, cx, sorted))
      .on_size_change(measure)
      .child(this.topBar(list, now, sk, share))
      .child(h_flex().flex_1().min_h(0).gap(gap).items_start()
        .child(v_flex().w(LEFT_W).flex_none().h_full().child(this.caravanserai(sorted, helpers, now, kin)))
        .child(v_flex().flex_1().h_full().justify_center().items_center().gap(gap)
          .child(div().relative().p(3).rounded(4).border(2).border_color(BRONZE).bg(EDGE).child(map).when(this.word.length > 0, (el) => el.child(news())))
          .children(show("strip", () => [this.strip(sorted, mapW + 12, (mapW + 8) * ratio, chosen, now)]))));
  }

  roadside(agent, width, height, now, mode, season, sky, list, helpers) {
    const p = this.parties?.get(agent.space);
    const party = p && { name: masked(p.name || "Expedition"), stage: p.stage, working: p.working,
      members: p.members.map((a) => ({ address: a.address, name: nameOf(a), kind: typeOf(a), status: a.status, since: a.since, role: p.roles.get(a.address) })) };
    const active = !motion.still && mode !== "hidden" && mode !== "inactive" && (party ? party.working > 0 : agent.status === "working");
    if (active && this.rideAt != null) this.rideElapsed += Math.max(0, Math.min(now - this.rideAt, FRAME * 2));
    this.rideAt = active ? now : null;
    const name = season.t < .5 ? season.from : season.to, talks = this.talks ?? [];
    const said = this.withCompany(speech(list, this.trips, talks, now, (a) => ({ night: sky.night > 0.5, season: name, lodged: false,
      helpers: helpers.get(a.address) ?? 0 })), list, now);
    // Others on the road pass in the far lane; a party's own members ride with it.
    const company = list.filter((a) => a.address !== agent.address && !(party && a.space === agent.space))
      .map((a) => ({ address: a.address, status: a.status, kind: typeOf(a), trip: this.trips[a.address] }));
    // What the party carries: the goods of its trades and the keepsakes given it, whoever is carrying them.
    const carriers = party ? party.members.map((m) => this.trips[m.address]).filter(Boolean) : [this.trips[agent.address]].filter(Boolean);
    const goods = { cargo: [...new Set(carriers.flatMap((t) => t.cargo ?? []))],
      keepsakes: [...new Set(carriers.flatMap((t) => Object.keys(t.keepsakes ?? {})))] };
    // Helpers that are agents themselves ride as members of a party of their own, and those on another machine are
    // there, so only the rest are drawn here.
    const helping = (party ? party.members : [agent]).flatMap((m) => (this.kin?.(m.address) ?? []).filter((x) => !x.agent && !this.abroad(x.k, m)))
      .map(({ k, status }) => ({ address: k.address, name: masked(k.name || k.title || k.address), status, since: k.created_ms ?? null,
        doneAt: status === "done" ? k.status_ms ?? null : null }))
      .sort((a, b) => STATE_ORDER[a.status] - STATE_ORDER[b.status] || (a.since ?? 0) - (b.since ?? 0));
    return rideAlong({ trip: this.trips[agent.address], agent, name: nameOf(agent), kind: typeOf(agent),
      season: name, sky, width, height, elapsed: this.rideElapsed, now, still: motion.still, company, said, talks,
      visits: this.visits ?? [], party, banner: this.bannerOf[agent.space] ?? null, goods, companion: party ? this.companionOf(agent.space, now) : null,
      helpers: helping, signals: this.signalsOf(agent, list, now), leave: (_e, cx) => this.toggleRide(cx) });
  }

  atlas({ mapW, mapH, base, now, band, chosen, list, helpers, visit, season, sk, dark, known, share }) {
    const z = this.zoom, s = base * z, wW = WORLD.w * s, wH = WORLD.h * s, zk = `${z}-${this.cut}-${this.measured ? 1 : 0}`;
    const roomy = wW > mapW + 1 || wH > mapH + 1;
    const at = this.at = this.places(list, helpers);
    this.listed = list;
    const roads = this.measured ? this.roadsOf(chosen, now) : [], relays = roads.flatMap((r) => r.towers);
    const guest = this.measured ? (this.visits ?? []).map((v) => ({ who: v.who, ...this.famous(v, s, zk, this.besideOf(v, list, at)) })) : [];
    for (const g of guest) at.set(`famous:${g.who.key}`, g.pos);
    const riding = this.follow ? at.get(this.follow) : null;
    if (this.follow && !riding && this.measured) this.follow = null;
    if (riding) this.cam = { x: riding.x, y: riding.y - 12 };
    if (this.measured && !this.drag) {
      // While the camera rides with a traveller the spot is theirs, so only who is followed is kept.
      const spot = this.follow ? JSON.parse(this.kept ?? "{}").cam : { x: Math.round(this.cam.x), y: Math.round(this.cam.y) };
      const kept = JSON.stringify({ zoom: this.zoom, cam: spot, follow: this.follow, selected: this.selected });
      if (kept !== this.kept) localStorage.setItem("view", this.kept = kept);
    }
    const ox = Math.max(0, Math.min(wW - mapW, this.cam.x * s - mapW / 2));
    const oy = Math.max(0, Math.min(wH - mapH, this.cam.y * s - mapH / 2));
    const v = this.view = { ox, oy, s, mapW, mapH, base };
    // Whether a point of the map is on screen, give or take a margin in map pixels: what is not is left out.
    this.vis = (x, y, m = 60) => x * s > ox - m * s && x * s < ox + mapW + m * s && y * s > oy - m * s && y * s < oy + mapH + m * s;
    const icy = season.from === "winter" ? season.to === "winter" || season.t < 0.5 : season.to === "winter" && season.t >= 0.5;
    const fx = once(() => this.effects(now, s, wW, wH, zk));
    // Until the real size is known, positions are for a guessed size: anything that moves waits, or it would glide across on the first resize.
    const shown = this.measured ? [...list].sort((x, y) => at.get(x.address).y - at.get(y.address).y) : [];
    // What stands on the map is built only near the view. Speech is not culled: a bubble keeps to the map's edge.
    const near = (p, m = 60) => this.vis(p.x, p.y, m);
    const standing = shown.filter((a) => near(at.get(a.address), 100) || [...at.get(a.address).train, ...(at.get(a.address).units ?? [])].some((q) => near(q)));
    const fires = this.measured ? at.fires.filter((f) => near(f)) : [], inns = this.measured ? at.inns.filter((i) => near(i)) : [];
    const party = once(() => (this.measured ? fete(now, s, zk, sk.night, (x, y, m) => this.vis(x, y, m)) : { ground: [], glow: [], sky: [] }));
    const held = once(() => {
      const cells = new Set();
      const hold = (x, y, reach = 24, rise = 36) => {
        for (let cy = Math.floor((y - rise) / FOG.cell); cy <= Math.floor((y + 6) / FOG.cell); cy++) {
          for (let cx = Math.floor((x - reach) / FOG.cell); cx <= Math.floor((x + reach) / FOG.cell); cx++) {
            if (cx >= 0 && cy >= 0 && cx < FOG.cols && cy < FOG.rows) cells.add(cy * FOG.cols + cx);
          }
        }
      };
      for (const a of list) {
        const pos = at.get(a.address);
        hold(pos.x, pos.y, camped(a) ? 44 : 24);
        for (const q of [...pos.train, ...(pos.units ?? [])]) hold(q.x, q.y);
      }
      for (const spot of [...at.fires, ...at.inns, ...guest.map((g) => g.pos)]) hold(spot.x, spot.y);
      for (const m of this.machines) hold(m.x, m.y, 30, 50);
      for (const r of relays) hold(r.x, r.y, 14, 26);
      return cells;
    });
    const bodies = () => [...standing.flatMap((a) => {
      const pos = at.get(a.address);
      if (pos.hidden) return [];
      if (pos.party) return this.animated(a, () => this.formation(a, pos, s, zk));
      return this.animated(a, () => [...pos.train.filter((p) => near(p)).map((p) => [p.y, this.packAnimal(a, p, pos.train.indexOf(p), s, zk)]),
        ...(near(pos, 100) ? [[pos.y, this.body(a, pos, s, zk)]] : [])]);
    }), ...LANDMARKS.filter((m) => this.vis(...SITES[m.key], 80)).map((m) => [SITES[m.key][1], this.landmark(m, s, icy, sk)]),
    ...this.machines.filter((m) => this.vis(m.x, m.y, 80)).map((m) => [m.y, this.station(m, s, icy, sk)]),
    ...relays.filter((r) => near(r)).map((r) => [r.y, this.tower("relay", r, s, icy, sk).id(`relay-${r.id}`)]),
    ...fires.map((f) => [f.y, this.bonfire(f, s)]), ...inns.map((i) => [i.y - 1, this.inn(i, s)]),
    ...guest.filter((g) => near(g.pos, 100)).map((g) => [g.pos.y, g.body()]), ...party().ground]
      .sort((x, y) => x[0] - y[0]).map((x) => x[1]);
    const trip = chosen && this.trips[chosen.address];
    const scribe = this.journal && list.find((a) => a.address === this.journal);
    const sea = dark ? "#cfe4ee" : "#f0f8fa";
    const mapButton = (id, label, tip, onClick) => div().id(id).w(26).h(24).flex().items_center().justify_center().rounded(3).border(1)
      .border_color(BRONZE).bg("#1c2132e6").cursor_pointer().font_family(SERIF).font_weight(700).text_size(15).text_color(GOLD)
      .hover((el) => el.bg("#323a56")).tooltip(tip).on_click(onClick)
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation()).child(label);
    const pointer = (e) => {
      const zz = Number(settings().zoom) || 1;
      return { x: e.position.x / zz, y: e.position.y / zz };
    };

    // Towns are named first, so the peaks' names go where the towns' are not.
    const names = once(() => {
      if (!this.measured) return { towns: [], ranges: [], peaks: [] };
      const towns = this.labels(s, known), ranges = this.ranges(s, dark, known);
      return { towns, ranges, peaks: this.peaks(s, dark) };
    });
    const world = div().id(`world-${zk}-${this.follow ? "ride" : "free"}`).absolute().left(-ox).top(-oy).w(wW).h(wH)
      .when(!!this.follow && !BENCH?.off?.includes("ride"), glide)
      .children(show("ground", () => this.ground(season, z, wW, wH)))
      .children(show("water", () => fx().water))
      .children(show("haze", () => [fade(div().id("day").absolute().top(0).left(0).w(wW).h(wH).opacity(1 - sk.night))
        .child(this.overView("atmosphere", "atmosphere.svg", zk))
        .child(fx().shadows)]))
      .children(show("life", () => (this.measured ? this.life(now, s, zk, season) : [])))
      .children(show("sky", () => fx().over))
      .children(show("night", () => this.nightfall(sk, s, wW, wH, season.from === "summer" || season.to === "summer", zk)))
      .children(show("bodies", bodies))
      .children(show("fete", () => party().glow))
      .children(show("fog", () => (this.measured ? this.fogTiles(now, s, held()) : [])))
      .children(show("fete", () => party().sky))
      .children(show("rings", () => [...LANDMARKS.map((m) => [...SITES[m.key], 9, m.place]), ...VILLAGES.map((m) => [m.x, m.y, 6, VILLAGE_ID[m.name]])]
        .filter(([x, y, , id]) => this.vis(x, y - 6, 10) && !known(x, y) && !this.found(id))
        .map(([x, y, size]) => div().absolute().left(x * s - size / 2).top((y - 6) * s - size / 2).w(size).h(size).rounded(99)
          .border(1).border_color("#8a6a32").bg("#8a6a3250").loop("opacity", { from: 0.35, to: 1, period: 2600 }))))
      .children(show("regions", () => REGIONS.filter(([text, x, y]) => this.vis(x, y, text.length * 9)).flatMap(([text, x, y, size, water]) => {
        // Drawn five times: four copies shifted a pixel make the outline, the fifth is the name itself.
        const px = Math.max(11, size * 1.12 * Math.sqrt(s / 1.6)), words = text === text.toUpperCase() ? spaced(text) : text;
        const one = (dx, dy, color) => div().absolute().left(x * s - 200 + dx).top(y * s + dy).w(400).flex().justify_center()
          .child(div().whitespace_nowrap().font_family(SERIF).italic().font_weight(700).text_size(px).text_color(color).child(words));
        const seen = known(x, y + 6);
        const halo = !seen ? "#05060c" : water ? "#0e2a44" : dark ? "#0c1024" : "#fff4d4";
        const face = !seen ? "#737a94" : water ? sea : dark ? "#f0e4c0" : "#3a2208";
        const copies = [[-1.1, -1.1], [1.1, -1.1], [-1.1, 1.1], [1.1, 1.1]].map(([dx, dy]) => one(dx, dy, halo));
        const top = div().absolute().left(x * s - 200).top(y * s).w(400).flex().justify_center()
          .child(div().id(`land-${text}`).whitespace_nowrap().font_family(SERIF).italic().font_weight(700).text_size(px).cursor_pointer()
            .text_color(this.pin === `g:${text}` ? (dark ? "#ffd76a" : "#8a2318") : face)
            .on_click((_e, cx) => this.togglePin(`g:${text}`, cx)).child(words));
        return [...copies, top];
      })))
      .children(show("trail", () => (this.measured ? [...this.threads(roads, s), ...(trip && !fresh(trip) ? this.trail(trip, s) : [])] : [])))
      .children(show("kingdoms", () => this.kingdoms(s, dark)))
      .children(show("rivers", () => (this.measured ? this.rivers(s, dark) : [])))
      .children(show("lakes", () => this.lakes(s, dark)))
      .children(show("routes", () => this.routePreview(list, s, wW, wH)))
      .children(show("ranges", () => names().ranges))
      .children(show("peaks", () => names().peaks))
      .children(show("towns", () => names().towns))
      .children(show("fete", () => gatherings(now).filter(({ place }) => near(spotOf(place), 140))).map(({ place, list }) => {
        const spot = spotOf(place, along), cx = spot.x * s, above = (spot.y - 22) * s - 20;
        // Over the gathering, unless a town's name is there already; then under it.
        const clash = LANDMARKS.some((m) => Math.abs(m.x * s - cx) < 110 && Math.abs(Math.max(2, m.y * s - 20) - above) < 20)
          || VILLAGES.some((m) => Math.abs(m.x * s - cx) < 100 && Math.abs((m.y + 5) * s - above) < 18);
        const top = clash ? (spot.y + 3) * s + 2 : above;
        const names = list.map((h) => `${title(h.name)}${h.eve ? ", soon" : ""}`).join(" · "), on = this.pin === `e:${place}`;
        return div().absolute().left(cx - 110).top(top).w(220).flex().justify_center()
          .child(div().id(`fete-${place}`).px(6).rounded(3).cursor_pointer().whitespace_nowrap().bg(on ? PARCH : "#4a2a3ae6").border(1)
            .border_color(on ? GOLD : FEAST).font_family(SERIF).italic().font_weight(700).text_size(10.5).text_color(on ? INK : "#ffd9e4")
            .hover((el) => el.bg("#5a3a4a")).on_mouse_down("left", (_e, cx) => cx.stop_propagation())
            .on_click((_e, cx) => this.togglePin(`e:${place}`, cx)).child(`✦ ${names}`));
      }))
      .children(show("night", () => (sk.night > 0.05 ? inns.map((i) => this.innLight(i, s, sk.night)) : [])))
      .children(show("night", () => (sk.night > 0.05 ? fires.map((f, i) => fade(div().id(`fireglow-${i}`).absolute().left((f.x - 26) * s).top((f.y - 30) * s).opacity(sk.night))
        .child(image(`${ART}/glow.svg`).w(52 * s).h(48 * s).loop("opacity", { from: 0.6, to: 1, period: 700 }))) : [])))
      .children(show("tags", () => standing.filter((a) => !at.get(a.address).hidden && near(at.get(a.address), 100)).map((a) => this.animated(a, () => this.tag(a, at.get(a.address), s, zk, now, sk.night)))))
      .children(show("tags", () => guest.filter((g) => near(g.pos, 140)).map((g) => g.tag())))
      .children(show("tags", () => (this.measured ? this.voices(shown, at, guest, s, now, sk, season, helpers) : [])))

    const card = this.pin ? this.describe(this.pin, list) : null;
    return div().id("map").relative().w(mapW).h(mapH).overflow_hidden().border(1).border_color("#000000")
      .when(roomy, (el) => (this.drag ? el.cursor_grabbing() : el.cursor_grab()))
      .on_mouse_move((e, cx) => {
        if (this.drag) return;
        const woke = this.touch(cx), zz = Number(settings().zoom) || 1;
        const q = (n) => Math.round(Math.max(-1, Math.min(1, n * 2 - 1)) * 12) / 12;
        const x = q(e.local_position.x / zz / mapW), y = q(e.local_position.y / zz / mapH);
        if (woke || x !== this.look.x || y !== this.look.y) { this.look = { x, y }; cx.notify(); }
      })
      .on_hover((on, cx) => { if (!on) { this.look = { x: 0, y: 0 }; cx.notify(); } })
      .on_scroll_wheel((e, cx) => {
        if (this.touch(cx)) cx.notify();
        this.wheel += e.delta.y;
        if (Math.abs(this.wheel) < 36) return;
        const zz = Number(settings().zoom) || 1, p = e.local_position;
        this.zoomBy(this.wheel > 0 ? 1 : -1, p ? { x: p.x / zz, y: p.y / zz } : null, cx);
        this.wheel = 0;
      })
      .on_pinch((e, cx) => {
        this.wheel += e.delta * 120;
        if (Math.abs(this.wheel) < 36) return;
        const zz = Number(settings().zoom) || 1, p = e.local_position;
        this.zoomBy(this.wheel > 0 ? 1 : -1, p ? { x: p.x / zz, y: p.y / zz } : null, cx);
        this.wheel = 0;
      })
      .on_mouse_down("left", (e, cx) => {
        this.keys.focus();
        if (this.touch(cx)) cx.notify();
        if (roomy) this.drag = { from: pointer(e), cam: { x: (ox + mapW / 2) / s, y: (oy + mapH / 2) / s }, moved: false };
      })
      .on_window_mouse_move((e, cx) => {
        if (!this.drag) return;
        if (e.pressed_button !== "left") { this.drag = null; cx.notify(); return; }
        const p = pointer(e), dx = p.x - this.drag.from.x, dy = p.y - this.drag.from.y;
        if (!this.drag.moved && Math.abs(dx) + Math.abs(dy) < 4) return;
        if (!this.drag.moved) { this.drag.moved = true; if (this.follow) poke(); this.follow = null; this.cut++; }
        const half = { x: mapW / 2 / s, y: mapH / 2 / s };
        this.cam = { x: Math.max(half.x, Math.min(WORLD.w - half.x, this.drag.cam.x - dx / s)),
          y: Math.max(half.y, Math.min(WORLD.h - half.y, this.drag.cam.y - dy / s)) };
        cx.notify();
      })
      .on_window_mouse_up("left", (_e, cx) => { if (this.drag) { this.drag = null; cx.notify(); } })
      .child(world)
      .child(image(`${ART}/compass.svg`).absolute().left(mapW - 78).top(mapH - 84).w(64).h(71))
      .child(this.scaleBar(v))
      .when(this.search != null, (el) => el.child(this.searchBox(v)))
      .child(v_flex().absolute().left(mapW - 38).top(10).gap(4)
        .child(mapButton("zoom-in", "+", "Zoom in  (scroll, or +)", (_e, cx) => this.zoomBy(1, null, cx)))
        .child(mapButton("zoom-out", "−", "Zoom out  (scroll, or -)", (_e, cx) => this.zoomBy(-1, null, cx)))
        .when(z > 1, (el) => el.child(mapButton("zoom-all", "◇", "Show the whole road  (0)", (_e, cx) => this.zoomBy(-ZOOMS.length, null, cx))))
        .child(mapButton("book", div().text_color(pick.book ? PARCH : GOLD).child(unreadCount(this.book) ? "✉" : "❦"),
          unreadCount(this.book) ? `The Book of Roads: a letter waits  (b)` : "The Book of Roads: your passport, letters and pace  (b)",
          (_e, cx) => this.toggleBook(cx)))
        .child(mapButton("search", "⌕", "Find a place on the map  (/)", (_e, cx) => {
          this.search = this.search == null ? "" : null;
          this.searchAt = 0;
          cx.notify();
        }))
        .child(div().h(4))
        .child(mapButton("still", div().text_color(motion.still ? "#5c6378" : GOLD).child(motion.still ? "▶" : "❚❚"),
          motion.still ? "The map stands still. Click to let it move again  (x)" : "Click to stop every animation, so the map costs next to nothing  (x)",
          (_e, cx) => this.toggleStill(cx)))
        .child(mapButton("sound", div().text_color(sound().on ? GOLD : "#5c6378").child("♪"),
          sound().on ? "Sounds on: a bell, a fire, a breaking wheel as things happen. Click to mute every sound  (s)" : "Sounds off. Click to hear the road  (s)",
          (_e, cx) => { toggleSound(); cx.notify(); }))
        .child(mapButton("ambience", div().text_color(sound().ambience && sound().on ? GOLD : "#5c6378").child("≋"),
          sound().ambience && sound().on ? "Ambience on: now and then, hooves, bells, water, a market or the night where your caravan is, more often as you ride along. Click to stop  (a)"
            : "Ambience off. Click to hear, now and then, the road where your caravan is  (a)",
          (_e, cx) => { toggleAmbience(this.whereAbout(chosen, Date.now())); cx.notify(); })))
      .when(z > 1, (el) => el.child(div().absolute().left(band ? 84 : 10).top(10).max_w(mapW - (band ? 84 : 10) - 56).truncate().px(8).py(2).rounded(3).bg("#1c2132e0").border(1).border_color(BRONZE)
        .font_family(SERIF).italic().text_size(11).text_color(DIM)
        .child(this.follow?.startsWith("famous:") && visit ? `Riding with ${visit.who.name}. Drag to look around.`
          : this.follow && chosen ? `Riding with ${nameOf(chosen)}. Drag to look around.` : "Drag to move. Double-click a traveller to ride along.")))
      .child(h_flex().absolute().left(10).top(mapH - 36).max_w(mapW - 100).gap(6)
        .when(band, (el) => el.child(div().id("lodge-toggle").flex_none().px(9).py(3).rounded(3).border(1).border_color(BRONZE).bg("#1c2132e6")
          .cursor_pointer().font_family(SERIF).font_weight(700).text_size(11.5).text_color(GOLD).hover((el) => el.bg("#323a56"))
          .tooltip("Show or hide the caravanserai  (⌘B)")
          .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
          .on_click(() => run("layout.toggle", { id: "sidebar" })).child("☰ Caravanserai")))
        .when(!!chosen, (el) => el.child(button("ride-start", "Ride Along", (_e, cx) => this.toggleRide(cx))
          .tooltip("Ride alongside the selected traveller  (r)")
          .on_mouse_down("left", (_e, cx) => cx.stop_propagation())))
        .child(div().id("fog-toggle").min_w(0).truncate().px(9).py(3).rounded(3).border(1).border_color(BRONZE).bg("#1c2132e6").cursor_pointer()
        .font_family(SERIF).font_weight(700).text_size(11.5).text_color(GOLD).hover((el) => el.bg("#323a56"))
        .tooltip("The map shows only where your caravans have passed in the last two days. The rest lies in the dark.  (m)")
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .on_click((_e, cx) => this.toggleWhole(cx))
        .child(this.whole ? "Whole map shown · press M to show only what is charted" : `${Math.round(share * 100)}% charted · press M to show the whole map`)))
      .when(roomy && this.measured, (el) => el.child(this.minimap(at, list, mapW, mapH, s, ox, oy)))
      .when(!!scribe && !pick.book, (el) => el.child(this.journalSheet(scribe, now, mapH)))
      .when(pick.book, (el) => el.child(bookSheet(this, now, mapH)))
      .on_click((_e, cx) => { if (this.pin && Date.now() - this.pinnedAt > 80) { this.pin = null; cx.notify(); } })
      .when(!!card, (el) => el.child(this.infoCard(card, v, band && !!visit ? 40 : 4)));
  }
}
