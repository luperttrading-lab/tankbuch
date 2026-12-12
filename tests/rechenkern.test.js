// Weiche Zahlendreher-Hinweise (auffaellig) gegen von Hand gerechnete Werte. Aufruf: node tests/rechenkern.test.js
const fs = require('fs');
const src = fs.readFileSync(require('path').join(__dirname, '..', 'index.html'), 'utf8');
const a = src.indexOf('// ---------- Rechenkern'), b = src.indexOf('// ---------- Ende Rechenkern');
eval(src.slice(a, b));
const E = (id, datum, liter, preis, km, voll = true) => ({ id, datum, liter, preis, km, stand: null, voll, ts: 1 });
// Historie: 6,25 · 7,0 · 7,5 l/100 km → Median 7,0, Band ±40 % = 4,2 … 9,8; Literpreise 2,000 · 2,000 · 2,100 → Median 2,000 €/l
const H = [E('A', '2026-09-01', 50, 100, 800), E('B', '2026-09-15', 56, 112, 800), E('C', '2026-10-01', 60, 126, 800)];
const T = (liter, preis, km, datum = '2026-10-20', voll = true) => E('neu', datum, liter, preis, km, voll);
const faelle = [
  ['alles normal (2,100 €/l = +5 %, 7,0 l/100 km)',           H, T(56, 117.60, 800), []],
  ['70 l ≥ 66 l',                                             H, T(70, 147.00, 1000), ['liter']],
  ['Kilometer 480 statt 840: 56/480 = 11,67 > 9,8',           H, T(56, 117.60, 480), ['verbrauch']],
  ['Kilometer 1400: 56/1400 = 4,0 < 4,2',                     H, T(56, 117.60, 1400), ['verbrauch']],
  ['Kilometer 600: 9,33 liegt noch im Band',                  H, T(56, 117.60, 600), []],
  ['Betrag 71,16 statt 117,60: 1,271 €/l = 36,5 % unter 2,0', H, T(56, 71.16, 800), ['preis']],
  ['Literpreis +28 % (56 × 2,56 = 143,36 €) ohne Hinweis',    H, T(56, 143.36, 800), []],
  ['Literpreis +32 % (56 × 2,64 = 147,84 €)',                 H, T(56, 147.84, 800), ['preis']],
  // gespeicherter Ausreißer 1,271 €/l wirkt nicht nach: Median von 1,271 · 2,1 · 2,0 = 2,0 → 2,1 ist +5 %
  ['nach einem Ausreißer ist die normale Tankung unauffällig', H.concat([E('D', '2026-10-10', 56, 71.16, 800)]), T(56, 117.60, 800), []],
  ['Tankung davor 243 Tage alt: +38 % ohne Hinweis',          H, T(56, 162.40, 800, '2027-06-01'), []],
  ['… aber 3,60 €/l liegt über der festen Grenze 3,50',       H, T(56, 201.60, 800, '2027-06-01'), ['preis']],
  ['wenig Historie: 56 l auf 2000 km = 2,8 < 3',              H.slice(0, 1), T(56, 112, 2000), ['verbrauch']],
  ['wenig Historie: 11,2 l/100 km ist zulässig (3–25)',       H.slice(0, 1), T(56, 112, 500), []],
  ['Teilbetankung: kein Verbrauch, kein Hinweis',             H, T(20, 42.00, 100, '2026-10-20', false), []],
  ['ohne Historie: 0,50 €/l unter der festen Grenze 0,80',    [], T(56, 28.00, 800), ['preis']],
  ['Liter und Kilometer zugleich auffällig',                  H, T(70, 147.00, 400), ['liter', 'verbrauch']],
];
let ok = true;
for (const [name, hist, t, soll] of faelle){
  const r = auffaellig(hist.map(e => Object.assign({}, e)), t, 66);
  const gut = JSON.stringify(r.map(h => h.art)) === JSON.stringify(soll);
  ok = ok && gut; console.log(gut ? 'OK  ' : 'FAIL', name, JSON.stringify(r));
}
// Bezugswerte: Verbrauchs-Median 7,0 und Literpreis-Median 2,0
const v = auffaellig(H.map(e => Object.assign({}, e)), T(56, 117.60, 480), 66)[0], pr = auffaellig(H.map(e => Object.assign({}, e)), T(56, 71.16, 800), 66)[0];
const gut = Math.abs(v.ref - 7.0) < 1e-9 && Math.abs(v.wert - 56 / 4.8) < 1e-9 && Math.abs(pr.ref - 2.0) < 1e-9 && Math.abs(pr.wert - 71.16 / 56) < 1e-9;
ok = ok && gut; console.log(gut ? 'OK  ' : 'FAIL', 'Bezugswerte Median 7,0 und Literpreis 2,000', JSON.stringify([v, pr]));
process.exit(ok ? 0 : 1);
