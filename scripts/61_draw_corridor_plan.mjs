// Draws the plan of the lab corridor from its numbers: from above and from the side, with both bodies in their real size.
// Run: node scripts/61_draw_corridor_plan.mjs   Writes renders/lab_corridor/plan.svg. First it checks that everybody fits where they should.
import { readFileSync, writeFileSync } from "node:fs";

const plan = JSON.parse(readFileSync("parts/lab_corridor.parts.json", "utf8")), room = JSON.parse(readFileSync("parts/chain_room.parts.json", "utf8"));
const by = (list) => Object.fromEntries(list.map((p) => [p.name, p]));
const place = by(plan.places), hole = by(plan.openings), gate = by(plan.gates), old = by(room.parts), part = by(plan.parts), { steam, valve, lever } = plan, { haddad, hero } = plan.bodies;
const wide = 2 * haddad.radius, narrow = (p) => Math.min(p.max[0] - p.min[0], p.max[1] - p.min[1]), across = (p) => p.max[1] - p.min[1], long = (p) => p.max[0] - p.min[0];

// ---------------------------------------------------------------- checks
const faults = [], check = (name, good, value) => (console.log(`${good ? "ok  " : "BAD "} ${name}: ${value}`), good || faults.push(name));
const m = (v) => `${+v.toFixed(2)} m`;
check("mouth fits the wall that is there now", hole.corridor_mouth.min[0] === old.exit_right_top.min[0] && hole.corridor_mouth.max[0] === old.exit_right_top.max[0] && hole.corridor_mouth.height === old.exit_right_top.min[2] && place.gap_chamber.max[1] === old.exit_end.min[1], m(across(hole.corridor_mouth)));
check("Haddad through the mouth", across(hole.corridor_mouth) > wide + 0.3, `${m(across(hole.corridor_mouth))} for ${m(wide)}`);
check("Haddad in the corridor beside the valve, the thing that sticks out most", place.corridor.max[1] - valve.max[1] > wide + 0.4, m(place.corridor.max[1] - valve.max[1]));
check("Haddad through the power door", across(gate.power_door) > wide + 0.3 && gate.power_door.max[2] > haddad.height + 0.3, `${m(across(gate.power_door))}, ${m(gate.power_door.max[2])} high`);
for (const p of [place.side_passage, place.control_room]) check(`Haddad stays out of ${p.name}, so nobody can change there`, narrow(p) < wide, `${m(narrow(p))} for ${m(wide)}`);
for (const p of [hole.passage_door, hole.control_door]) check(`hero through ${p.name}`, Math.max(long(p), across(p)) > 2 * hero.radius + 0.4 && p.height > hero.height + 0.3, `${m(Math.max(long(p), across(p)))}, ${m(p.height)} high`);
check("lockdown gate falls behind Haddad, not on him", plan.lockdown_at_x - haddad.radius > gate.lockdown_gate.max[0] + 0.3, m(plan.lockdown_at_x - haddad.radius - gate.lockdown_gate.max[0]));
check("room to change between lockdown gate and steam", plan.steam.from_x - gate.lockdown_gate.max[0] > wide + 0.5, m(plan.steam.from_x - gate.lockdown_gate.max[0]));
check("the steam covers the small door too, so the valve comes first", steam.from_x < hole.passage_door.min[0] - 1 && steam.to_x >= hole.passage_door.max[0], `${steam.from_x} to ${steam.to_x}`);
check("room to change in front of the small door, once the steam is off", gate.steel_gate.min[0] - steam.from_x > wide + 0.5, m(gate.steel_gate.min[0] - steam.from_x));
check("the lever is within reach over the desk", part.desk.max[1] + hero.radius - lever.at[1] < 0.6, m(part.desk.max[1] + hero.radius - lever.at[1]));
check("room to change before the power door", gate.power_door.min[0] - gate.steel_gate.max[0] > wide + 0.5, m(gate.power_door.min[0] - gate.steel_gate.max[0]));
check("valve out of reach of the hero while the steam is on", valve.min[0] - steam.from_x > 1.1 + 0.5, m(valve.min[0] - steam.from_x));
check("window looks at the steel gate", hole.window.min[0] < gate.steel_gate.min[0] && hole.window.max[0] > gate.steel_gate.max[0], `${hole.window.min[0]} to ${hole.window.max[0]}`);
const chain = { min: [-5.8, -7.8], max: [5.8, 7.8] }, all = plan.places.filter((p) => !p.exists && !p.later);
const hits = (a, b, w) => a.min[0] - w < b.max[0] && a.max[0] + w > b.min[0] && a.min[1] - w < b.max[1] && a.max[1] + w > b.min[1];
check("nothing new cuts into the chain room", !all.some((p) => hits(p, chain, 0)), "clear");
check("walls between the new places", !all.some((a, i) => all.some((b, j) => i < j && hits(a, b, 0))), "clear");
if (faults.length) process.exit(1);

// ---------------------------------------------------------------- paper
const S = 46, W = 1240, X = (x) => 92 + S * (x + 4), Y = (y) => 116 + S * (14.7 - y), out = [], n = (v) => +v.toFixed(1);
const C = { paper: "#FBF8F2", ink: "#2A2118", wall: "#4A4742", floor: "#E4DED2", old: "#D3CCBD", hero: "#C8501E", haddad: "#5B4A8A", steam: "#7FA3B5", gate: "#8C3A2B", power: "#1F6FB2", small: "#F3D9B8" };
const box = (a, b, fill, more = "") => out.push(`<rect x="${n(Math.min(a[0], b[0]))}" y="${n(Math.min(a[1], b[1]))}" width="${n(Math.abs(b[0] - a[0]))}" height="${n(Math.abs(b[1] - a[1]))}" fill="${fill}" ${more}/>`);
const top = (p, fill, more, grow = 0) => box([X(p.min[0] - grow), Y(p.min[1] - grow)], [X(p.max[0] + grow), Y(p.max[1] + grow)], fill, more);
const ar = (x, y, text, kind = "note", more = "") => out.push(`<text x="${n(x)}" y="${n(y)}" text-anchor="middle" class="${kind}" direction="rtl" ${more}>${text}</text>`);
const en = (x, y, text, more = "") => out.push(`<text x="${n(x)}" y="${n(y)}" text-anchor="middle" class="en" ${more}>${text}</text>`);
const line = (d, colour, more = "") => out.push(`<path d="${d}" stroke="${colour}" fill="none" ${more}/>`);
const size = (x1, y1, x2, y2, text) => {
  line(`M${n(x1)} ${n(y1)}L${n(x2)} ${n(y2)}`, C.ink, 'stroke-width="1.2" marker-start="url(#tip)" marker-end="url(#tip)"');
  const flat = Math.abs(y1 - y2) < 1, x = (x1 + x2) / 2, y = (y1 + y2) / 2, w = text.length * 8 + 8;
  box([x - w / 2, y - 10], [x + w / 2, y + 10], C.paper);
  out.push(`<text x="${n(x)}" y="${n(y + 5)}" text-anchor="middle" class="size">${text}</text>`);
};
const step = (i, x, y, who) => out.push(`<circle cx="${n(x)}" cy="${n(y)}" r="15" fill="${who}" stroke="#fff" stroke-width="2"/><text x="${n(x)}" y="${n(y + 6)}" text-anchor="middle" class="num">${i}</text>`);
const body = (x, y, who, colour) => out.push(`<circle cx="${n(X(x))}" cy="${n(Y(y))}" r="${n(who.radius * S)}" fill="${colour}" fill-opacity=".18" stroke="${colour}" stroke-width="2" stroke-dasharray="5 4"/>`);

ar(W / 2, 44, "مخطط ممر المعمل", "title");
ar(W / 2, 74, "المقاسات بالمتر، والدواير المنقّطة هي حجم الهداد والبطل الحقيقي", "note");

// ---- from above
const strip = { min: [-3.9, 5.75], max: [2.9, 7.5] };
top(strip, C.old);
for (const p of [...all, place.gap_chamber]) top(p, C.wall, "", plan.wall);
box([X(-4), Y(7.8)], [X(2.9), Y(7.5)], C.wall);
box([X(9.1), Y(14.4)], [X(11), Y(11.4)], C.wall);
top(place.gap_chamber, C.old);
top(place.corridor, C.floor);
top(place.side_passage, C.small);
top(place.control_room, C.small);
top(place.empty_cell, C.old);
top({ min: [old.cracked_wall.min[0], 7.5], max: [old.cracked_wall.max[0], 7.8] }, C.old);
top(hole.corridor_mouth, C.floor);
top(hole.passage_door, C.small);
top(hole.control_door, C.small);
for (const glass of [hole.window, hole.cell_glass]) top(glass, "#BFE0EA");
box([X(17.7), Y(11.7)], [X(19.6), Y(7.5)], "url(#fade)");
line(`M${X(-3)} ${Y(7.62)}l14 -7 12 9 15 -10 13 8 16 -7 14 9 15 -8 12 7 16 -9 14 8 15 -8 13 7 14 -8 15 9 14 -7 16 6`, C.gate, 'stroke-width="2.5"');
ar(X(-0.5), Y(6.35), "أوضة السلاسل", "place");
ar(X(-1.95), Y(8.15), "الحيطة المكسورة", "small");
box([X(-0.75), Y(10.8)], [X(-0.25), Y(10.55)], C.wall);
ar(X(-0.5), Y(10.2), "السلم (الفتحة مقفولة)", "small");
// steam, pipe, valve
box([X(steam.from_x), Y(11.4)], [X(steam.to_x), Y(7.8)], C.steam, 'fill-opacity=".28"');
box([X(part.steam_pipe.from), Y(8.16)], [X(part.steam_pipe.to), Y(7.8)], "#9A6B4A");
top(valve, "#55606A");
for (const x of steam.jets_x) out.push(`<path d="M${X(x)} ${Y(8.1)}L${X(x) - 16} ${Y(11.1)}Q${X(x)} ${Y(11.5)} ${X(x) + 16} ${Y(11.1)}Z" fill="${C.steam}" fill-opacity=".55"/>`);
out.push(`<circle cx="${X(valve.wheel_at[0])}" cy="${Y(valve.wheel_at[1])}" r="13" fill="${C.gate}" stroke="#fff" stroke-width="2"/>`);
// gates
top(gate.lockdown_gate, "url(#bars)", `stroke="${C.gate}" stroke-width="1.5"`);
top(gate.steel_gate, "url(#bars)", `stroke="${C.gate}" stroke-width="1.5"`);
top(gate.power_door, C.power);
top(part.desk, "#A9B1B8");
out.push(`<circle cx="${X(plan.lever.at[0])}" cy="${Y(plan.lever.at[1])}" r="8" fill="${C.hero}" stroke="#fff" stroke-width="2"/>`);
// the way they go
const way = (points, colour) => line(`M${points.map(([x, y]) => `${n(X(x))} ${n(Y(y))}`).join("L")}`, colour, 'stroke-width="4" stroke-linejoin="round" stroke-linecap="round" stroke-opacity=".75" marker-end="url(#go)"');
way([[-0.5, 6.9], [-0.5, 9.4], [1.2, 9.6], [10.9, 9.6]], C.haddad);
way([[10, 9.95], [10, 13.5], [11.8, 13.5], [11.8, 12.6]], C.hero);
way([[11.6, 10.4], [13.7, 10.4]], C.hero);
way([[14.3, 9.6], [16.9, 9.6]], C.haddad);
body(5.2, 9.6, haddad, C.haddad);
body(10, 12.4, hero, C.hero);
body(15.3, 9.6, haddad, C.haddad);
ar(X(12.95), Y(12.75), "أوضة التحكم", "place");
ar(X(14.9), Y(6.65), "زنزانة فاضية", "place");
ar(X(18.65), Y(10.4), "أوضة", "place");
ar(X(18.65), Y(9.9), "الكهربا", "place");
ar(X(18.65), Y(9.4), "(بعدين)", "small");
ar(X(8.15), Y(13.2), "ممر الصيانة", "place");
step(1, X(1.35), Y(8.75), C.haddad);
step(2, X(8.2), Y(10.55), C.haddad);
step(3, X(11), Y(8.85), C.haddad);
step(4, X(10), Y(10.75), C.hero);
step(5, X(12.3), Y(13.5), C.hero);
step(6, X(13.35), Y(8.4), C.hero);
step(7, X(16.85), Y(8.45), C.haddad);
size(X(2.4), Y(5.45), X(17.4), Y(5.45), "15 m");
size(X(3.5), Y(7.8), X(3.5), Y(11.4), "3.6");
size(X(9.4), Y(14.62), X(10.6), Y(14.62), "1.2");
size(X(11), Y(14.62), X(14), Y(14.62), "3.0");
size(X(14.55), Y(11.7), X(14.55), Y(14.1), "2.4");

// ---- from the side: the wall with the small passage, the pipe side is behind us
const base = 772, Z = (z) => base - S * z;
ar(W / 2, 584, "الممر من الجنب", "head");
box([X(2.4), Z(0)], [X(17.4), Z(3.4)], C.floor);
box([X(2.1), Z(0)], [X(17.7), Z(-0.2)], C.wall);
box([X(2.1), Z(3.4)], [X(17.7), Z(3.6)], C.wall);
box([X(steam.from_x), Z(0)], [X(steam.to_x), Z(3.4)], C.steam, 'fill-opacity=".35"');
box([X(9.4), Z(0)], [X(10.6), Z(2.1)], C.small, `stroke="${C.wall}" stroke-width="2"`);
box([X(11.6), Z(1)], [X(13.4), Z(2.2)], "#BFE0EA", `stroke="${C.wall}" stroke-width="2"`);
for (const g of [gate.lockdown_gate, gate.steel_gate]) box([X(g.min[0]), Z(0)], [X(g.max[0]), Z(3.4)], "url(#bars)", `stroke="${C.gate}" stroke-width="1.5"`);
box([X(17.4), Z(0)], [X(17.7), Z(2.9)], C.power);
const figure = (x, who, colour, name) => {
  const w = who.radius * (who === haddad ? 0.8 : 0.75), h = who.height;
  out.push(`<rect x="${n(X(x - w))}" y="${n(Z(h * 0.78))}" width="${n(2 * w * S)}" height="${n(h * 0.78 * S)}" rx="${n(w * S * 0.5)}" fill="${colour}" fill-opacity=".85"/><circle cx="${n(X(x))}" cy="${n(Z(h * 0.88))}" r="${n(h * 0.12 * S)}" fill="${colour}"/>`);
  ar(X(x), Z(Math.max(h, who === hero ? 2.1 : 0)) - 8, name, "small");
};
figure(5.1, haddad, C.haddad, "الهداد 2.4");
figure(10, hero, C.hero, "البطل 1.65");
box([X(3.95), Z(2.85)], [X(6.25), Z(3.25)], "#2F4A3C");
en(X(5.1), Z(2.96), "POWER ROOM →", 'fill="#fff"');
size(X(1.6), Z(0), X(1.6), Z(3.4), "3.4");
ar(X(7.6), Z(1.6), "بخار", "small");
ar(X(12), Z(1.52), "شباك", "small");
ar(X(2.9), Z(3.6) - 9, "باب بينزل وراك", "small");
ar(X(12.55), Z(3.6) - 9, "باب صلب بيترفع بالدراع", "small");
ar(X(17.4), Z(3.6) - 9, "باب بيتكسر", "small");

// ---- what happens
const steps = [
  [C.haddad, "تعدّي من الحيطة المكسورة وتلف يمين. باب حديد ينزل وراك ولمبة حمرا تشتغل."],
  [C.haddad, "بخار سخن قافل الممر. البطل بيترجع لورا من غير ما يموت، والهداد بيعدّي عادي."],
  [C.haddad, "الهداد يضرب المحبس، والبخار يقف وسكة الباب الصغير تفتح."],
  [C.hero, "باب صلب، والهداد مايقدرش عليه. ترجع بطل وتدخل ممر الصيانة الضيق."],
  [C.hero, "تشد الدراع في أوضة التحكم، وتشوف الباب وهو بيترفع من الشباك."],
  [C.hero, "تعدّي جنب زنزانة إزازها مكسور، ولوحة: وحش رقم 2 اتنقل لأوضة الكهربا."],
  [C.haddad, "نور أزرق بيرعش من تحت آخر باب. الهداد يكسره، وتبدأ الأوضة الجاية."],
];
ar(W / 2, 836, "اللي هيحصل بالترتيب", "head");
steps.forEach(([colour, text], i) => {
  const y = 872 + i * 38;
  step(i + 1, W - 130, y, colour);
  out.push(`<text x="${W - 160}" y="${y + 6}" class="step" direction="rtl" text-anchor="start">${text}</text>`);
});
for (const [i, [colour, text]] of [[C.haddad, "وإنت الهداد"], [C.hero, "وإنت البطل"]].entries()) {
  out.push(`<circle cx="${250}" cy="${872 + i * 30}" r="9" fill="${colour}"/><text x="${235}" y="${878 + i * 30}" class="step" direction="rtl" text-anchor="start">${text}</text>`);
}

const defs = `<defs><marker id="tip" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 1L9 5L0 9Z" fill="${C.ink}"/></marker><marker id="go" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="4" markerHeight="4" orient="auto"><path d="M0 0L10 5L0 10Z" fill="context-stroke"/></marker><pattern id="bars" width="6" height="6" patternUnits="userSpaceOnUse"><rect width="6" height="6" fill="#E9C9BF"/><path d="M0 6L6 0" stroke="${C.gate}" stroke-width="2"/></pattern><linearGradient id="fade"><stop offset="0" stop-color="${C.power}" stop-opacity=".45"/><stop offset="1" stop-color="${C.power}" stop-opacity=".06"/></linearGradient></defs>`;
const style = `<style>text{fill:${C.ink};font-family:"Segoe UI",Tahoma,sans-serif}.title{font-size:28px;font-weight:700}.head{font-size:20px;font-weight:700}.place{font-size:16px;font-weight:600}.note{font-size:15px}.small{font-size:13px}.step{font-size:16px}.size{font-size:14px;font-weight:600}.en{font-size:12px;font-weight:700}.en[fill]{fill:#fff}.num{font-size:16px;font-weight:700;fill:#fff}</style>`;
writeFileSync("renders/lab_corridor/plan.svg", `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} 1140">${defs}${style}<rect width="${W}" height="1140" fill="${C.paper}"/>\n${out.join("\n")}\n</svg>\n`);
console.log("renders/lab_corridor/plan.svg");
