// Checks the numbers of the hall of the guard and draws its plan from above: his round, how far he sees, and the bodies in their real size.
// node scripts/73_draw_guard_hall.mjs   ->   renders/guard_hall/plan.svg
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), ".."), read = (name) => JSON.parse(readFileSync(join(root, `parts/${name}.parts.json`), "utf8"));
const plan = read("guard_hall"), power = read("power_room"), main = readFileSync(join(root, "game/main.js"), "utf8");
const { room, bodies, parts, guard, route, lever, exit, safe, starts_at: first } = plan, { sees, baton } = guard, wrong = [], said = [];
const check = (good, what) => (good ? said : wrong).push(what), part = (name) => parts.find((p) => p.name === name), fits = (wide, name) => wide > 2 * bodies[name].radius + 0.1;

// The bodies are the ones of the game
const speed = {};
for (const [name, { radius, height }] of Object.entries(bodies)) {
  const line = main.split("\n").find((l) => l.trim().startsWith(`${name}: { label`)) ?? "";
  speed[name] = Number(/speed: ([\d.]+)/.exec(line)?.[1]);
  check(line.includes(`radius: ${radius},`) && line.includes(`height: ${height},`), `${name} is as big as in game/main.js`);
}
check(guard.speed.run < speed.hero && guard.speed.run > speed.haddad, `running, the guard (${guard.speed.run} m/s) is slower than the hero (${speed.hero}) and faster than Haddad (${speed.haddad})`);
// Two solid things may touch but not stand inside each other
const boxes = parts.filter((p) => p.solid === "box");
for (let i = 0; i < boxes.length; i++) for (let k = i + 1; k < boxes.length; k++) {
  const [a, b] = [boxes[i], boxes[k]];
  if ([0, 1, 2].every((n) => Math.min(a.max[n], b.max[n]) - Math.max(a.min[n], b.min[n]) > 0.001)) wrong.push(`${a.name} and ${b.name} cut into each other`);
}
const floor = power.parts.find((p) => p.name === "floor_exit");
check(Math.abs(floor.max[0] - part("hall_floor").min[0]) < 0.001, "the hall begins where the passage of the power room ends");
const door = part("hall_in_back").min[1] - part("hall_in_front").max[1], gate = exit.max[1] - exit.min[1];
check(fits(door, "haddad") && fits(gate, "haddad"), `Haddad fits through the way in (${door.toFixed(2)} m) and the gate (${gate.toFixed(2)} m)`);
const [one, two] = [part("block_1"), part("block_2")], ways = { front: one.min[1] - part("locker_1").max[1], back: part("locker_5").min[1] - one.max[1], left: one.min[0] - room.min[0], middle: two.min[0] - one.max[0], right: room.max[0] - two.max[0] };
for (const [name, wide] of Object.entries(ways)) check(fits(wide, "haddad"), `Haddad fits through the ${name} way: ${wide.toFixed(2)} m`);

// The guard sees over nothing and through nothing, so the gaps between the lockers have to stay dark on his whole round
const hides = parts.filter((p) => p.hides), gaps = [[1, 2], [3, 4], [5, 6], [7, 8]].map(([a, b]) => {
  const [l, r] = [part(`locker_${a}`), part(`locker_${b}`)], back = l.max[1] === room.max[1];
  check(fits(r.min[0] - l.max[0], "hero") && !fits(r.min[0] - l.max[0], "haddad"), `the gap between lockers ${a} and ${b} is ${(r.min[0] - l.max[0]).toFixed(2)} m wide: only for the hero (and Saeq)`);
  return { name: `${a} and ${b}`, x: (l.max[0] + r.min[0]) / 2, y: back ? room.max[1] - bodies.hero.radius - 0.05 : room.min[1] + bodies.hero.radius + 0.05 };
});
const free = (x, y, u, v) => hides.every(({ min, max }) => {
  const dx = u - x || 1e-9, dy = v - y || 1e-9, a = [(min[0] - x) / dx, (max[0] - x) / dx].sort((p, q) => p - q), b = [(min[1] - y) / dy, (max[1] - y) / dy].sort((p, q) => p - q);
  return !(Math.max(a[0], b[0], 0) < Math.min(a[1], b[1], 1));
});
const sway = 0.1, half = (sees.half * Math.PI) / 180 + sway; // radians: guard.js turns his chest a little while he walks
for (const gap of gaps) {
  let longest = 0;
  for (let i = 0; i < route.length; i++) {
    const [x, y] = route[i].at, [u, v] = route[(i + 1) % route.length].at, long = Math.hypot(u - x, v - y), way = Math.atan2(v - y, u - x);
    let much = 0;
    for (let s = 0; s < long; s += 0.05) {
      const px = x + ((u - x) * s) / long, py = y + ((v - y) * s) / long, far = Math.hypot(gap.x - px, gap.y - py), off = Math.atan2(gap.y - py, gap.x - px) - way;
      if (far < sees.far && Math.abs(Math.atan2(Math.sin(off), Math.cos(off))) < half && free(px, py, gap.x, gap.y)) much += 0.05 / guard.speed.walk;
    }
    longest = Math.max(longest, much);
  }
  check(longest < 0.5, `the gap between lockers ${gap.name} is lit for at most ${longest.toFixed(1)} s at a time while he walks past`);
}
check(route.every(({ at: [x, y] }) => boxes.every(({ min, max }) => x < min[0] - guard.radius || x > max[0] + guard.radius || y < min[1] - guard.radius || y > max[1] + guard.radius)), "every place of his round is free");
check(safe.to_x < room.min[0] && safe.wakes[0] < safe.to_x, "the hero wakes up where the guard does not see him");
check(baton.from < baton.hits, "the baton still reaches whoever he lifts it at");

const S = 62, X = (x) => ((x - 35.6) * S).toFixed(1), Y = (y) => ((13.3 - y) * S).toFixed(1), W = 27.2 * S, H = 10.8 * S;
const rect = ({ min, max }, fill, more = "") => `<rect x="${X(min[0])}" y="${Y(max[1])}" width="${((max[0] - min[0]) * S).toFixed(1)}" height="${((max[1] - min[1]) * S).toFixed(1)}" fill="${fill}" ${more}/>`;
const text = (x, y, words, size = 15, colour = "#e9e6dc") => `<text x="${X(x)}" y="${Y(y)}" font-size="${size}" fill="${colour}" text-anchor="middle">${words}</text>`;
const circle = (x, y, r, fill, more = "") => `<circle cx="${X(x)}" cy="${Y(y)}" r="${(r * S).toFixed(1)}" fill="${fill}" ${more}/>`;
const [gx, gy] = route[first].at, next = route[(first + 1) % route.length].at, way = Math.atan2(next[1] - gy, next[0] - gx), wing = (side) => { const a = way + (side * sees.half * Math.PI) / 180; return `${X(gx + sees.far * Math.cos(a))},${Y(gy + sees.far * Math.sin(a))}`; };
const svg = [`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" font-family="Segoe UI, sans-serif"><rect width="100%" height="100%" fill="#1b1d20"/>`,
  rect(floor, "#3c3d40"), ...parts.filter((p) => p.solid === "ground").map((p) => rect(p, "#4a4c4e")),
  `<polygon points="${X(gx)},${Y(gy)} ${wing(1)} ${wing(-1)}" fill="#fff2cc" opacity=".25"/>`,
  ...boxes.map((p) => rect(p, plan.colours[p.colour], 'stroke="#111"')), rect(exit, plan.colours.gate),
  `<polygon points="${route.map(({ at: [x, y] }) => `${X(x)},${Y(y)}`).join(" ")}" fill="none" stroke="#e8b020" stroke-width="3" stroke-dasharray="10 8"/>`,
  ...route.filter((stop) => stop.looks).map(({ at: [x, y] }) => circle(x, y, 0.14, "#e8b020")),
  ...gaps.map(({ x, y }) => circle(x, y, bodies.hero.radius, "#e08a3a")),
  circle(gx, gy, guard.radius, "#cfd3d6"), text(gx, gy + 0.45, "Guard"), circle(lever.at[0], lever.at[1], 0.14, "#ff7a2a"), text(56.6, 11.75, "hand lever"), text(56.9, 4.9, "gate"), text(60.2, 4.9, "way out"),
  circle(...safe.wakes, bodies.hero.radius, "#e08a3a", 'opacity=".6"'), text(36.9, 8.4, "wakes up"), text(45, 7.8, "block 1"), text(52.4, 7.8, "block 2"), circle(41.2, 7.9, bodies.haddad.radius, "#a07860", 'opacity=".6"'), text(41.2, 7.8, "Haddad"),
  "</svg>"].join("\n");
mkdirSync(join(root, "renders/guard_hall"), { recursive: true });
writeFileSync(join(root, "renders/guard_hall/plan.svg"), svg);
console.log(said.map((s) => `ok     ${s}`).join("\n"));
console.log(wrong.map((s) => `WRONG  ${s}`).join("\n"));
process.exitCode = wrong.length ? 1 : 0;
