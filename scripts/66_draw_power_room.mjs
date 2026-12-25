// Checks the numbers of the power room and draws its plan from above, with the three bodies in their real size.
// node scripts/66_draw_power_room.mjs   ->   renders/power_room/plan.svg
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const plan = JSON.parse(readFileSync(join(root, "parts/power_room.parts.json"), "utf8")), corridor = JSON.parse(readFileSync(join(root, "parts/lab_corridor.parts.json"), "utf8"));
const main = readFileSync(join(root, "game/main.js"), "utf8");
const { room, bodies, parts, mats, water, capsule, generators, cover, exit, socket } = plan, wrong = [], said = [];
const check = (good, what) => (good ? said : wrong).push(what);

// The bodies are the ones of the game
for (const [name, { radius, height }] of Object.entries(bodies)) {
  const line = main.split("\n").find((l) => l.trim().startsWith(`${name}: { label`)) ?? "";
  check(line.includes(`radius: ${radius},`) && line.includes(`height: ${height},`), `${name} is as big as in game/main.js`);
}
// Two solid things may touch but not stand inside each other
const boxes = parts.filter((p) => p.solid === "box");
for (let i = 0; i < boxes.length; i++) for (let k = i + 1; k < boxes.length; k++) {
  const [a, b] = [boxes[i], boxes[k]];
  if ([0, 1, 2].every((n) => Math.min(a.max[n], b.max[n]) - Math.max(a.min[n], b.min[n]) > 0.001)) wrong.push(`${a.name} and ${b.name} cut into each other`);
}
const part = (name) => parts.find((p) => p.name === name), fits = (wide, name) => wide > 2 * bodies[name].radius + 0.1;
const gap = part("machine_2").min[1] - room.min[1];
check(fits(gap, "hero") && !fits(gap, "haddad"), `the gap behind generator 2 is ${gap.toFixed(2)} m wide: the hero fits, Haddad does not`);
const door = part("wall_door_back").min[1] - part("wall_door_front").max[1], inner = corridor.parts.filter((p) => /^wall_(front|back)_3$/.test(p.name));
check(fits(door, "haddad"), `the door is ${door.toFixed(2)} m wide`);
check(inner.length === 2 && inner.every((p) => Math.abs(p.max[0] - room.min[0]) < 0.001), "the corridor ends where the room begins");
check(fits(exit.max[1] - exit.min[1], "haddad"), `the exit is ${(exit.max[1] - exit.min[1]).toFixed(2)} m wide`);
const [cx, cy] = capsule.at, lanes = parts.filter((p) => p.solid === "box" && p.max[2] > 0.4 && p.min[2] < 2.4).map((p) => [Math.hypot(Math.max(p.min[0] - cx, 0, cx - p.max[0]), Math.max(p.min[1] - cy, 0, cy - p.max[1])) - capsule.base.radius, p.name]).sort((a, b) => a[0] - b[0])[0];
check(fits(lanes[0], "haddad"), `Haddad can walk round the capsule: ${lanes[0].toFixed(2)} m to ${lanes[1]}`);
const rise = Number(/hero: .*?high: ([\d.]+), tuck: ([\d.]+)/.exec(main)[1]) + Number(/hero: .*?high: ([\d.]+), tuck: ([\d.]+)/.exec(main)[2]), low = part("case_3").max[2], top = part("platform_3").max[2];
check(low < rise && top - low < rise && top > rise, `he jumps ${rise.toFixed(2)} m: onto the case (${low} m) and from there onto the platform (${top} m), not straight up`);
const wet = (x, y) => !mats.at.some(([a, b]) => Math.abs(x - a) < mats.size[0] / 2 && Math.abs(y - b) < mats.size[1] / 2) && water.some(([a, b, wide, long]) => Math.hypot((x - a) / wide, (y - b) / long) < 1);
for (const g of generators) if (g.lever) check(!wet(g.lever.at[0], g.lever.at[1] + 0.6 * g.lever.towards), `one stands dry at the lever of ${g.name}`);
for (const [x, y] of mats.at) {
  const inside = parts.filter((p) => p.solid === "box" && p.max[2] > 0.1 && Math.abs((p.min[0] + p.max[0]) / 2 - x) < (p.max[0] - p.min[0] + mats.size[0]) / 2 - 0.001 && Math.abs((p.min[1] + p.max[1]) / 2 - y) < (p.max[1] - p.min[1] + mats.size[1]) / 2 - 0.001);
  check(!inside.length && Math.hypot(Math.max(Math.abs(x - cx) - mats.size[0] / 2, 0), Math.max(Math.abs(y - cy) - mats.size[1] / 2, 0)) >= capsule.base.radius, `the mat at ${x}, ${y} lies free`);
}

const S = 60, X = (x) => ((x - 19.5) * S).toFixed(1), Y = (y) => ((16.4 - y) * S).toFixed(1), W = 20.2 * S, H = 13.4 * S;
const rect = ({ min, max }, fill, more = "") => `<rect x="${X(min[0])}" y="${Y(max[1])}" width="${((max[0] - min[0]) * S).toFixed(1)}" height="${((max[1] - min[1]) * S).toFixed(1)}" fill="${fill}" ${more}/>`;
const text = (x, y, words, size = 15, colour = "#e9e6dc") => `<text x="${X(x)}" y="${Y(y)}" font-size="${size}" fill="${colour}" text-anchor="middle">${words}</text>`;
const circle = (x, y, r, fill, more = "") => `<circle cx="${X(x)}" cy="${Y(y)}" r="${(r * S).toFixed(1)}" fill="${fill}" ${more}/>`;
const svg = [`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" font-family="Segoe UI, sans-serif"><rect width="100%" height="100%" fill="#1b1d20"/>`,
  ...parts.filter((p) => p.solid === "ground").map((p) => rect(p, "#4a4c4e")),
  ...water.map(([x, y, a, b]) => `<ellipse cx="${X(x)}" cy="${Y(y)}" rx="${a * S}" ry="${b * S}" fill="#1d5f8f"/>`),
  ...mats.at.map(([x, y]) => rect({ min: [x - mats.size[0] / 2, y - mats.size[1] / 2], max: [x + mats.size[0] / 2, y + mats.size[1] / 2] }, "#222", 'stroke="#d0a52a" stroke-width="3" stroke-dasharray="9 7"')),
  ...generators.map((g) => `<polyline points="${g.cable.map(([x, y]) => `${X(x)},${Y(y)}`).join(" ")}" fill="none" stroke="#66b6ff" stroke-width="5"/>`),
  ...parts.filter((p) => p.solid === "box").map((p) => rect(p, plan.colours[p.colour], 'stroke="#111"')),
  rect(cover, plan.colours.cover), rect(exit, plan.colours.gate),
  circle(cx, cy, capsule.base.radius, "#8a6248"), circle(cx, cy, capsule.glass.radius, "#9fd0ea"), text(cx, cy - 0.08, "Saeq", 15, "#123"),
  ...generators.map((g, i) => text(g.sign[0], [15.05, 5.45, 15.1][i], `Generator ${i + 1}`)),
  ...plan.arrows.at.map(([x, y]) => circle(x, y, 0.1, "#e8b020")),
  ...generators.filter((g) => g.lever).map((g) => circle(g.lever.at[0], g.lever.at[1], 0.12, "#ff7a2a")),
  circle(socket.at[0], socket.at[1], 0.2, "#4fb3ff"), text(33.3, 10.85, "socket"), text(36.8, 7.8, "way out"), text(20.9, 9.5, "door"),
  circle(21.9, 11.2, bodies.haddad.radius, "#a07860", 'opacity=".75"'), text(21.9, 11.1, "Haddad"), circle(24.2, 4.15, bodies.hero.radius, "#e08a3a"), text(22.2, 4.05, "Hero"), circle(32.3, 9.2, bodies.saeq.radius, "#3d6fd0"),
  "</svg>"].join("\n");
mkdirSync(join(root, "renders/power_room"), { recursive: true });
writeFileSync(join(root, "renders/power_room/plan.svg"), svg);
console.log(said.map((s) => `ok     ${s}`).join("\n"));
console.log(wrong.map((s) => `WRONG  ${s}`).join("\n"));
process.exitCode = wrong.length ? 1 : 0;
