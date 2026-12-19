// Curated journeys, written apart from the generated map: each names its places by id, and the planner joins them by
// real roads. A version changes when a chapter's route or wording changes; an expedition keeps the version it began.
// Kinds of text: "history" is documented, "account" is attributed to someone, "legend" is told, "letter" is invented.
// Wording is a draft pending historical review.

export const ITINERARIES = {
  jade: {
    id: "jade", version: 1, title: "The Jade Road",
    blurb: "East from Khotan with white jade, along the southern edge of the Taklamakan to the gates of China.",
    // Each stage is a list of places to reach in order; a fork offers two stages and takes the default if unanswered.
    stages: [
      { id: "to-khotan", to: ["khotan"] },
      { id: "south-road", via: ["khotan", "keriya", "niya", "cherchen", "charklik"] },
      { id: "fork", fork: "charklik-fork" },
    ],
    forks: {
      "charklik-fork": {
        at: "charklik", default: "jade-gate",
        options: {
          "jade-gate": { label: "By Miran and the Yang Pass to the Jade Gate", via: ["charklik", "miran", "yangguan", "dunhuang", "yumen"] },
          qinghai: { label: "Over the Qaidam to Qinghai Lake and Xining", via: ["charklik", "dulan", "qinghai", "riyue", "xining"] },
        },
      },
    },
    // What happens on reaching a place on this chapter: a stamp in the passport, cargo, a letter, a fact learned.
    arrivals: {
      khotan: { stamp: true, cargo: "white-jade", letter: "letter-khotan", fact: "khotan-jade" },
      niya: { fact: "niya-documents" },
      charklik: { fact: "charklik-fork" },
      yumen: { stamp: true, fact: "jade-gate", ends: true },
      xining: { stamp: true, fact: "qinghai-road", ends: true },
    },
  },
};

export const CARGO = {
  "white-jade": { name: "White jade", from: "khotan",
    text: "Nephrite from the river beds below the Kunlun mountains, the white kind most prized in China." },
};

// One question on the departure card. The answer is the caravan's own trade goods: it changes no route.
export const DEPARTURE = {
  question: "What does the caravan carry out on the road?",
  options: { silk: "Bolts of silk", tea: "Bricks of tea", paper: "Reams of paper" },
  default: "silk",
};

export const LETTERS = {
  "letter-khotan": {
    kind: "letter", title: "A letter from Khotan",
    text: "A merchant has wrapped a piece of white jade for the journey east. What made it worth carrying across the desert?",
    more: "Jade does not cut: it is ground with sand, slowly. In China it stood for purity and lasting virtue, and the white jade of Khotan's rivers was the finest. At Charklik the road divides. One way runs on past Miran to the Yang Pass and Dunhuang, and to the gate that took its name from the jade. The other climbs south-east over the Qaidam to Qinghai Lake.",
    fork: "charklik-fork",
    sources: ["hotan", "yumen"],
  },
};

export const FACTS = {
  "khotan-jade": { kind: "history", place: "khotan",
    text: "Khotan's jade comes from two rivers out of the Kunlun: the Yurungkash, 'white jade', and the Karakash, 'black jade'. It reached China for more than 2,000 years.",
    sources: ["hotan"] },
  "niya-documents": { kind: "history", place: "niya",
    text: "In 1901 Aurel Stein dug hundreds of wooden tablets out of the sand at Niya, written in Kharosthi script about 1,700 years ago.",
    sources: ["niya"] },
  "charklik-fork": { kind: "history", place: "charklik",
    text: "Charklik, today Ruoqiang, stood where the southern road met tracks to Lop Nur and south over the mountains.",
    sources: ["ruoqiang"] },
  "jade-gate": { kind: "history", place: "yumen",
    text: "The Yumen Pass, 'Jade Gate', was a Han dynasty fort west of Dunhuang. Its name is said to come from the jade carried through it from Khotan.",
    sources: ["yumen"] },
  "qinghai-road": { kind: "history", place: "xining",
    text: "South of the Hexi Corridor a road ran by Qinghai Lake, through the lands of the Tuyuhun, and travellers used it when the corridor was closed to them.",
    sources: ["tuyuhun"] },
};

// Kept offline with the content, so the passport can show where a fact comes from.
export const SOURCES = {
  hotan: { title: "Hotan", where: "Wikipedia", url: "https://en.wikipedia.org/wiki/Hotan" },
  niya: { title: "Niya (Tarim Basin)", where: "Wikipedia", url: "https://en.wikipedia.org/wiki/Niya_(Tarim_Basin)" },
  ruoqiang: { title: "Ruoqiang Town", where: "Wikipedia", url: "https://en.wikipedia.org/wiki/Ruoqiang_Town" },
  yumen: { title: "Yumen Pass", where: "Wikipedia", url: "https://en.wikipedia.org/wiki/Yumen_Pass" },
  tuyuhun: { title: "Tuyuhun", where: "Wikipedia", url: "https://en.wikipedia.org/wiki/Tuyuhun" },
};
