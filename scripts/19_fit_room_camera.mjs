// Finds the camera and the room size that best explain points read off the picture (1672 x 941).
// The result is stored in parts/chain_room.parts.json under "picture". Run: node scripts/19_fit_room_camera.mjs
const pts = [ // name, measured px, function giving the 3D point (x right, y up, d = depth from the camera), weight
  ["back floor left", 449, 564, (p) => [-p.W / 2, 0, p.Db]], ["back floor right", 1262, 561, (p) => [p.W / 2, 0, p.Db]],
  ["back ceiling right", 1262, 197, (p) => [p.W / 2, 5, p.Db]],
  ["platform far edge", 840, 575, (p) => [p.px, p.ph, p.Dc + p.R]], ["platform near top", 840, 671, (p) => [p.px, p.ph, p.Dc - p.R]],
  ["platform near bottom", 840, 730, (p) => [p.px, 0, p.Dc - p.R]],
];
const names = ["f", "cx", "pitch", "hc", "Db", "W", "px", "ph", "Dc", "R"];
const start = [1300, 845, 0, 1.65, 17, 10.5, 0, 0.33, 10.4, 2.8];
const step = [150, 10, 0.02, 0.15, 1.5, 0.6, 0.1, 0.05, 1, 0.3];
const P = (v) => Object.fromEntries(names.map((n, i) => [n, v[i]]));
export function project(p, [x, y, d]) {
  const s = Math.sin(p.pitch), c = Math.cos(p.pitch), Y = y - p.hc;
  const dd = d * c + Y * s, yy = Y * c - d * s; // positive pitch looks up
  return [p.cx + (p.f * x) / dd, 470.5 - (p.f * yy) / dd];
}
function errors(p) {
  const e = [];
  for (const [n, u, v, g] of pts) { const [a, b] = project(p, g(p)); if (!n.startsWith("platform")) e.push([n + " x", a - u]); e.push([n + " y", b - v]); }
  let lo = 1e9, hi = -1e9, yAt = 0;
  for (let i = 0; i < 360; i++) { const t = (i * Math.PI) / 180, [a, b] = project(p, [p.px + p.R * Math.cos(t), p.ph, p.Dc + p.R * Math.sin(t)]); if (a < lo) { lo = a; yAt = b; } hi = Math.max(hi, a); }
  e.push(["platform left", lo - 474], ["platform right", hi - 1207], ["platform widest row", (yAt - 632) * 0.5]);
  for (const [u, v] of [[1312, 575], [1430, 615], [1672, 693]]) { // the floor line of the right wall
    let best = 1e9; for (let d = 6; d < p.Db; d += 0.02) { const [a, b] = project(p, [p.W / 2, 0, d]); if (Math.abs(a - u) < Math.abs(best)) { best = a - u; yAt = b; } }
    e.push([`right wall floor at x=${u}`, (yAt - v) * 0.7]);
  }
  return e;
}
const cost = (v) => { const p = P(v); if (p.R <= 0 || p.f < 300 || p.ph < 0) return 1e12; return errors(p).reduce((s, [, e]) => s + e * e, 0); };
function minimise(x0, st) { // Nelder-Mead
  let S = [x0, ...x0.map((_, i) => x0.map((v, j) => (i === j ? v + st[i] : v)))].map((x) => [cost(x), x]);
  for (let k = 0; k < 2500; k++) {
    S.sort((a, b) => a[0] - b[0]); const n = x0.length, c = x0.map((_, j) => S.slice(0, n).reduce((s, q) => s + q[1][j], 0) / n), w = S[n];
    const at = (t) => { const x = c.map((v, j) => v + t * (w[1][j] - v)); return [cost(x), x]; };
    const r = at(-1); if (r[0] < S[0][0]) { const e = at(-2); S[n] = e[0] < r[0] ? e : r; } else if (r[0] < S[n - 1][0]) S[n] = r;
    else { const q = at(r[0] < w[0] ? -0.5 : 0.5); if (q[0] < w[0]) S[n] = q; else S = S.map((s, i) => (i ? ((x) => [cost(x), x])(s[1].map((v, j) => (v + S[0][1][j]) / 2)) : s)); }
  }
  return S.sort((a, b) => a[0] - b[0])[0];
}
let best = minimise(start, step); for (let i = 0; i < 3; i++) best = minimise(best[1], step.map((s) => s / 3));
const p = P(best[1]);
console.log(Object.entries(p).map(([k, v]) => `${k}=${v.toFixed(3)}`).join("  "));
for (const [n, e] of errors(p)) console.log(n.padEnd(30), e.toFixed(1), "px");
// Places on the walls and ceiling, from where they sit in the picture
const ray = (u, v) => { const s = Math.sin(p.pitch), c = Math.cos(p.pitch), a = (u - p.cx) / p.f, b = (470.5 - v) / p.f; return [a, b * c + s, c - b * s]; };
const wall = (u, v, side) => { const r = ray(u, v), t = (side * p.W) / 2 / r[0]; return `height ${(p.hc + r[1] * t).toFixed(2)}, from back wall ${(p.Db - r[2] * t).toFixed(2)}`; };
const plane = (u, v, y) => { const r = ray(u, v), t = (y - p.hc) / r[1]; return `x ${(r[0] * t).toFixed(2)}, from back wall ${(p.Db - r[2] * t).toFixed(2)}`; };
const back = (u, v) => { const r = ray(u, v), t = p.Db / r[2]; return `x ${(r[0] * t).toFixed(2)}, height ${(p.hc + r[1] * t).toFixed(2)}`; };
for (const [n, u, v, s] of [["ring left front", 82, 300, -1], ["ring left back", 405, 368, -1], ["ring right back", 1363, 367, 1], ["ring right front", 1615, 295, 1], ["lamp", 175, 150, -1], ["tall pipe", 295, 300, -1], ["low pipe right end", 370, 530, -1], ["low pipe left", 5, 545, -1], ["vent right", 1442, 200, 1]]) console.log(n.padEnd(22), wall(u, v, s));
for (const [n, u, v] of [["grate far left", 640, 143], ["grate far right", 1045, 143], ["grate left at top", 588, 40], ["grate right at top", 1100, 40]]) console.log(n.padEnd(22), plane(u, v, 5));
for (const [n, u, v] of [["crate A left foot", 1018, 566], ["crate A right foot", 1105, 566], ["crate B left foot", 1112, 571], ["crate B right foot", 1198, 571], ["barrel left foot", 1221, 573], ["barrel right foot", 1294, 573]]) console.log(n.padEnd(22), plane(u, v, 0));
for (const [n, u, v] of [["crack left", 625, 340], ["crack right", 1015, 280], ["crack top", 800, 255], ["crack bottom", 750, 535]]) console.log(n.padEnd(22), back(u, v));
