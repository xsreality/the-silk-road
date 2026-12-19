// The ledger in use: one for every copy of the mod, as the road is (journey.js). Each copy keeps its own storage
// up to date; at start the newest save any copy holds wins. Routine progress is written at most every SAVE_EVERY
// ms; a discovery, letter, choice or change of pace at once.
import { read, write, SAVE_EVERY } from "./ledger.js";

export const book = { ledger: null, note: null, readOnly: false, version: 0, critical: 0 };

const rank = (l) => [l.revision, l.origin?.stamp ?? 0];

// Opens this copy's ledger, before anything this version does writes the copy's road record: a road found here
// was kept by an older version, and is carried over.
export function open(keeper, now) {
  if (keeper.ledgerSeen != null) return book;
  keeper.ledgerSeen = -1;
  keeper.ledgerWrote = 0;
  const { ledger, note, readOnly } = read(localStorage, now);
  if (note) book.note = note;
  if (readOnly) { book.readOnly = true; return book; }
  const [r, s] = rank(ledger), [r0, s0] = book.ledger ? rank(book.ledger) : [-1, -1];
  if (!book.ledger || r > r0 || (r === r0 && s > s0)) book.ledger = ledger;
  return book;
}

// Marks the ledger changed. `critical`: worth writing at once.
export function touched(critical = false) {
  book.version++;
  if (critical) book.critical = book.version;
}

// Brings this copy's storage up to date, if it is behind and a write is due. `force` writes whatever is pending.
export function save(keeper, now, force = false) {
  if (!book.ledger || book.readOnly || keeper.ledgerSeen === book.version) return null;
  const due = force || keeper.ledgerSeen < book.critical || now - (keeper.ledgerWrote ?? 0) >= SAVE_EVERY;
  if (!due) return null;
  const result = write(localStorage, book.ledger, now);
  if (result === "saved") {
    keeper.ledgerSeen = book.version;
    keeper.ledgerWrote = now;
    if (book.note?.startsWith("Your journeys could not be saved")) book.note = null;
  } else if (result === "failed") {
    keeper.ledgerWrote = now;
    book.note = "Your journeys could not be saved just now. They are kept while Herdr runs, and saving is tried again.";
  } else {
    // Another copy saved a newer ledger to this storage: this copy reads it rather than writing over it.
    keeper.ledgerSeen = null;
    open(keeper, now);
  }
  return result;
}
