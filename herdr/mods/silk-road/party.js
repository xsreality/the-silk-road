// Who does what in an expedition's party, and how far its camp has come along since the last worker stopped.
// Everyone comes along: working agents ride ahead as scouts, idle and finished ones rest in the covered wagon,
// and one waiting for your word, or failed, carries a pennant so it stands out wherever the party is.

// A halt is a halt at once; the fire is lit after half a minute, the tents go up after five, and after an hour
// the camp is settled for the night.
export const FIRE = 30000, TENTS = 5 * 60000, SETTLED = 60 * 60000;
// How long a rider takes to come up from the rear, or to fall back to the wagon.
export const SHIFT = 6000;

export function stageOf(halt, now) {
  if (halt == null) return "moving";
  const t = now - halt;
  return t < FIRE ? "halted" : t < TENTS ? "fire" : t < SETTLED ? "tents" : "settled";
}

// The size of the party drawn on the map, by how many work: none, one, two or three, four to six, seven or more.
export const tierOf = (working) => working <= 0 ? 0 : working === 1 ? 1 : working <= 3 ? 2 : working <= 6 ? 3 : 4;

export function roleOf(a, errors) {
  if (a.status === "working") return "scout";
  if (errors?.has(a.address)) return "error";
  return a.status === "blocked" ? "waiting" : "resting";
}

export const WORD = { scout: "riding ahead", resting: "in the wagon", waiting: "needs you", error: "has failed" };

const bySince = (a, b) => (a.since ?? 0) - (b.since ?? 0) || (a.address < b.address ? -1 : 1);

// A space's members by role. `halt` is when the last of them stopped working (null while one works). The first
// to start leads the scouts; those that need you are shown longest-waiting first.
export function partyOf(members, { halt = null, now, errors = null } = {}) {
  const groups = { scout: [], resting: [], waiting: [], error: [] }, roles = new Map();
  for (const a of members) {
    const role = roleOf(a, errors);
    groups[role].push(a);
    roles.set(a.address, role);
  }
  for (const list of Object.values(groups)) list.sort(bySince);
  const scouts = groups.scout, attention = [...groups.error, ...groups.waiting];
  return { members, roles, scouts, resting: groups.resting, attention, error: groups.error.length > 0,
    working: scouts.length, tier: tierOf(scouts.length), stage: scouts.length ? "moving" : stageOf(halt ?? now, now) };
}
