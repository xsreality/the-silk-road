// The calendars of the road, worked out from the sun and the moon: Chinese, Islamic, Persian and the Orthodox Easter.
// Every date is a day number: whole days since 1 January 1970, as on the wall calendar where the feast is held.

const RAD = Math.PI / 180;
const UNIX_JD = 2440587.5;
const MONTH = 29.530588861;

export const dayOf = (y, m, d) => Math.floor(Date.UTC(y, m - 1, d) / 864e5);
export const today = (now) => {
  const t = new Date(now);
  return dayOf(t.getFullYear(), t.getMonth() + 1, t.getDate());
};
export const weekday = (day) => (((day + 4) % 7) + 7) % 7;
export const yearOf = (day) => new Date(day * 864e5).getUTCFullYear();

// The map's seasons turn over twenty days from these dates; spring starts as the orchards flower.
const TURNS = [[3, 1, "winter", "spring"], [5, 5, "spring", "summer"], [9, 20, "summer", "autumn"], [11, 20, "autumn", "winter"]];
const TURNING = 20;

// The season a day is in: `from` fading into `to`, `t` of the way there. Outside a turn both are the same.
export function seasonOn(day) {
  const y = yearOf(day);
  let now = { from: "winter", to: "winter", t: 1 };
  for (const [m, d, from, to] of TURNS) {
    const since = day - dayOf(y, m, d);
    if (since < 0) break;
    now = since < TURNING ? { from, to, t: (since + 1) / (TURNING + 1) } : { from: to, to, t: 1 };
  }
  return now;
}
// The local day at an instant, for a place `zone` hours ahead of UTC, and the hour there.
const localDay = (jd, zone) => Math.floor(jd - UNIX_JD + zone / 24);
const localHour = (jd, zone) => (((jd - UNIX_JD + zone / 24) % 1) + 1) % 1 * 24;

// The sun's apparent longitude in degrees, good to about a hundredth of a degree.
function sunAt(jd) {
  const t = (jd - 2451545) / 36525;
  const l0 = 280.46646 + 36000.76983 * t + 0.0003032 * t * t;
  const m = (357.52911 + 35999.05029 * t - 0.0001537 * t * t) * RAD;
  const c = (1.914602 - 0.004817 * t - 0.000014 * t * t) * Math.sin(m) + (0.019993 - 0.000101 * t) * Math.sin(2 * m) + 0.000289 * Math.sin(3 * m);
  const om = (125.04 - 1934.136 * t) * RAD;
  return (((l0 + c - 0.00569 - 0.00478 * Math.sin(om)) % 360) + 360) % 360;
}

// The instant the sun reaches a longitude: 0 the spring equinox, 15 Qingming, 270 the winter solstice.
function sunReaches(lon, year) {
  let jd = UNIX_JD + dayOf(year, 3, 20) + ((lon / 360) * 365.2422);
  for (let i = 0; i < 6; i++) jd += ((((lon - sunAt(jd) + 540) % 360) - 180) * 365.2422) / 360;
  return jd;
}

// The k-th new moon after 6 January 2000 (Meeus, chapter 49), to within a minute.
function newMoon(k) {
  const t = k / 1236.85, t2 = t * t, t3 = t2 * t, t4 = t3 * t;
  const e = 1 - 0.002516 * t - 0.0000074 * t2;
  const m = (2.5534 + 29.1053567 * k - 0.0000014 * t2 - 0.00000011 * t3) * RAD;
  const mp = (201.5643 + 385.81693528 * k + 0.0107582 * t2 + 0.00001238 * t3 - 0.000000058 * t4) * RAD;
  const f = (160.7108 + 390.67050284 * k - 0.0016118 * t2 - 0.00000227 * t3 + 0.000000011 * t4) * RAD;
  const om = (124.7746 - 1.56375588 * k + 0.0020672 * t2 + 0.00000215 * t3) * RAD;
  const sin = Math.sin;
  return 2451550.09766 + MONTH * k + 0.00015437 * t2 - 0.00000015 * t3 + 0.00000000073 * t4
    - 0.4072 * sin(mp) + 0.17241 * e * sin(m) + 0.01608 * sin(2 * mp) + 0.01039 * sin(2 * f)
    + 0.00739 * e * sin(mp - m) - 0.00514 * e * sin(mp + m) + 0.00208 * e * e * sin(2 * m)
    - 0.00111 * sin(mp - 2 * f) - 0.00057 * sin(mp + 2 * f) + 0.00056 * e * sin(2 * mp + m)
    - 0.00042 * sin(3 * mp) + 0.00042 * e * sin(m + 2 * f) + 0.00038 * e * sin(m - 2 * f)
    - 0.00024 * e * sin(2 * mp - m) - 0.00017 * sin(om) - 0.00007 * sin(mp + 2 * m)
    + 0.00004 * (sin(2 * mp - 2 * f) + sin(3 * m) + sin(mp + m - 2 * f))
    + 0.00003 * (sin(2 * mp + 2 * f) - sin(mp + m + 2 * f) + sin(mp - m + 2 * f))
    - 0.00002 * (sin(mp - m - 2 * f) + sin(3 * mp + m)) + 0.00002 * sin(4 * mp);
}

const lunation = (jd) => Math.round((jd - 2451550.09766) / MONTH);

// The day (in a zone) of the last new moon on or before a day.
function moonOnOrBefore(day, zone) {
  let k = lunation(UNIX_JD + day) + 1;
  while (localDay(newMoon(k), zone) > day) k--;
  return k;
}

// ---------- Chinese: months start at the new moon in Beijing time; month 11 holds the winter solstice ----------
const CST = 8;
const months = new Map();

// The months from the one holding last winter's solstice up to the one holding this winter's: {start, n, leap}.
function chineseSpan(year) {
  if (months.has(year)) return months.get(year);
  const a = moonOnOrBefore(localDay(sunReaches(270, year - 1), CST), CST);
  const b = moonOnOrBefore(localDay(sunReaches(270, year), CST), CST);
  const starts = [];
  for (let k = a; k <= b; k++) starts.push(localDay(newMoon(k), CST));
  // A year of thirteen months repeats the first month in which the sun crosses no thirty-degree mark.
  const mark = (day) => Math.floor(sunAt(UNIX_JD + day - CST / 24) / 30);
  let leapAt = -1;
  if (starts.length === 14) leapAt = starts.findIndex((s, i) => i > 0 && i < 13 && mark(s) === mark(starts[i + 1]));
  const out = [];
  let n = 11;
  for (let i = 0; i < starts.length - 1; i++) {
    const leap = i === leapAt;
    if (i > 0 && !leap) n = (n % 12) + 1;
    out.push({ start: starts[i], n, leap });
  }
  months.set(year, out);
  return out;
}

// The day of month m, day d of the Chinese year that begins in this Gregorian year.
export function chinese(year, m, d) {
  const span = chineseSpan(m >= 11 ? year + 1 : year);
  const month = span.find((x, i) => x.n === m && !x.leap && (m >= 11 ? i < 3 : i >= 2));
  return month ? month.start + d - 1 : null;
}

// The day the sun reaches a longitude, in Beijing.
export const solarTerm = (lon, year) => localDay(sunReaches(lon, year), CST);

// ---------- Islamic: a month begins the evening after the new moon is seen; in Mecca that is the day after ----------
const MECCA = 3;

// Day m/d of a Hijri year. The table calendar finds the month; the moon fixes its first day.
export function hijri(year, m, d) {
  const table = Math.ceil(29.5 * (m - 1)) + (year - 1) * 354 + Math.floor((3 + 11 * year) / 30) + 1948439.5 - UNIX_JD;
  const k = lunation(UNIX_JD + table - 1);
  const jd = newMoon(k);
  const first = localDay(jd, MECCA) + (localHour(jd, MECCA) < 18 ? 1 : 2);
  return first + d - 1;
}

// The Hijri years that touch a Gregorian year.
export const hijriYears = (year) => {
  const h = Math.floor(((year - 622) * 33) / 32);
  return [h - 1, h, h + 1, h + 2];
};

// ---------- Persian: the year begins on the day of the spring equinox in Tehran, if it falls before noon ----------
const TEHRAN = 3.5;

export function nowruz(year) {
  const jd = sunReaches(0, year);
  return localDay(jd, TEHRAN) + (localHour(jd, TEHRAN) < 12 ? 0 : 1);
}

// Day d of month m of the Persian year that begins in this Gregorian year. Months 1 to 6 have 31 days, the rest 30.
export const persian = (year, m, d) => nowruz(year) + (m <= 7 ? (m - 1) * 31 : 186 + (m - 7) * 30) + d - 1;

// ---------- Orthodox Easter: the Julian reckoning, moved onto our calendar (good until 2099) ----------
export function easter(year) {
  const a = year % 4, b = year % 7, c = year % 19;
  const d = (19 * c + 15) % 30, e = (2 * a + 4 * b - d + 34) % 7;
  const month = Math.floor((d + e + 114) / 31), day = ((d + e + 114) % 31) + 1;
  return dayOf(year, month, day) + 13;
}

// ---------- Full moons, as the day falls in India: Holi and the Buddha's day ----------
// The day of the first full moon from a given day, in India's time.
export function fullMoonFrom(day) {
  let k = lunation(UNIX_JD + day) - 1;
  while (localDay(newMoon(k) + MONTH / 2, IST) < day) k++;
  return localDay(newMoon(k) + MONTH / 2, IST);
}

// ---------- Diwali: the new moon of autumn, as the day falls in India ----------
const IST = 5.5;

export function diwali(year) {
  const k = lunation(UNIX_JD + dayOf(year, 10, 28));
  for (const j of [k - 1, k, k + 1]) {
    const day = localDay(newMoon(j), IST);
    if (day >= dayOf(year, 10, 13) && day <= dayOf(year, 11, 12)) return day;
  }
  return null;
}
