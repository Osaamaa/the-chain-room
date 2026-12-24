// Draw the watch flat from its numbers, on the real outline of the arm: from above, from the thumb side and from the hand end.
// Run: node scripts/52_draw_watch_plan.mjs hero hero_watch   (after scripts/51_measure_wrist.py)
// Writes renders/hero/watch_plan.svg. Nothing here is a 3D model: if a number in parts/WATCH.parts.json changes, the drawing changes.
import fs from "fs";

const [name, watch] = process.argv.slice(2);
const plan = JSON.parse(fs.readFileSync(`parts/${watch}.parts.json`, "utf8"));
const arm = JSON.parse(fs.readFileSync(`models/work/${name}/watch_place.json`, "utf8"));
const P = Object.fromEntries(plan.parts.map((p) => [p.name, p]));
const { black, metal, glow } = plan.materials, S = 34; // pixels a centimetre
const COLOUR = { black, metal, glow }, INK = "#2A2118", SKIN = "#D9A486", LINE = "#8A5A3A";
const n = (v) => +v.toFixed(1);
const out = [];
const view = (x0, y0, across, down, [left, top, right, bottom]) => { // across, down: which way each axis of the watch goes on the paper
  const at = (p) => [x0 + S * across(p), y0 + S * down(p)];
  return {
    at,
    arm: () => { // every triangle turned the same way round, or front and back would cancel each other out
      const d = arm.triangles.map((t) => t.map((i) => at(arm.points[i]).map(n))).map(([a, b, c]) => ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0 ? [a, c, b] : [a, b, c]));
      const id = `cut${out.length}`;
      out.push(`<clipPath id="${id}"><rect x="${left}" y="${top}" width="${right - left}" height="${bottom - top}" rx="10"/></clipPath><rect x="${left}" y="${top}" width="${right - left}" height="${bottom - top}" rx="10" fill="#FBF8F2"/><path clip-path="url(#${id})" fill="${SKIN}" stroke="${SKIN}" stroke-width="1" stroke-linejoin="round" d="${d.map((t) => `M${t.map((p) => p.join(" ")).join("L")}Z`).join("")}"/>`);
    },
    shape: (points, fill, more = "") => out.push(`<path fill="${fill}" stroke="#000" stroke-opacity=".45" stroke-width="1" stroke-linejoin="round" ${more} d="M${points.map((p) => at(p).map(n).join(" ")).join("L")}Z"/>`),
    round: (p, d, fill, more = "") => { const [x, y] = at(p); out.push(`<circle cx="${n(x)}" cy="${n(y)}" r="${n((d / 2) * S)}" fill="${fill}" stroke="#000" stroke-opacity=".45" ${more}/>`); },
    size: (a, b, label, shift, turn = false) => { // a measuring line from a to b, moved aside by shift pixels
      const [x1, y1] = at(a), [x2, y2] = at(b), flat = Math.abs(y1 - y2) < Math.abs(x1 - x2);
      const [ax, ay, bx, by] = flat ? [x1, y1 + shift, x2, y1 + shift] : [x1 + shift, y1, x1 + shift, y2];
      out.push(`<path stroke="${LINE}" stroke-width="1.2" fill="none" d="M${n(x1)} ${n(y1)}L${n(ax)} ${n(ay)}M${n(x2)} ${n(y2)}L${n(bx)} ${n(by)}" stroke-dasharray="3 3" opacity=".7"/><path stroke="${LINE}" stroke-width="1.6" fill="none" marker-start="url(#tip)" marker-end="url(#tip)" d="M${n(ax)} ${n(ay)}L${n(bx)} ${n(by)}"/>`);
      const mx = (ax + bx) / 2, my = (ay + by) / 2;
      out.push(flat ? `<text x="${n(mx)}" y="${n(my + (shift < 0 ? -9 : 21))}" text-anchor="middle" class="size">${label}</text>` : `<text x="${n(mx + (shift < 0 ? -9 : 9))}" y="${n(my + 5)}" text-anchor="${shift < 0 ? "end" : "start"}" class="size">${label}</text>`);
    },
  };
};
const title = (x, y, text) => out.push(`<text x="${x}" y="${y}" text-anchor="middle" class="title" direction="rtl">${text}</text>`);
const note = (x, y, text) => out.push(`<text x="${x}" y="${y}" text-anchor="middle" class="note" direction="rtl">${text}</text>`);
const mid = (p, k) => (p.from_cm[k] + p.to_cm[k]) / 2;
const rings = Object.entries(arm.rings).map(([y, ring]) => ({ y: +y, ring })).sort((a, b) => a.y - b.y);
const grow = P.cuff.gap_to_skin + P.cuff.thick;
const ends = (ring, k) => [Math.min(...ring.map((p) => p[k])) - grow, Math.max(...ring.map((p) => p[k])) + grow];

// ---- from above: the hand points up, so -y is up and the thumb (-x) is on the right
const A = view(300, 560, ([x]) => -x, ([, y]) => y, [20, 80, 590, 970]);
A.arm();
A.shape([...rings.map((r) => [ends(r.ring, 0)[0], r.y]), ...rings.map((r) => [ends(r.ring, 0)[1], r.y]).reverse()], black);
for (const p of plan.parts.filter((p) => p.name.startsWith("link"))) A.shape([[p.from_cm[0], p.from_cm[1]], [p.to_cm[0], p.from_cm[1]], [p.to_cm[0], p.to_cm[1]], [p.from_cm[0], p.to_cm[1]]], metal);
A.round([0, 0], P.case.across, metal);
A.round([0, 0], P.face.across, black);
for (let i = 1; i <= plan.lamps.count; i++) {
  const rim = P[`lamp_rim_${i}`], at = [mid(rim, 0), mid(rim, 1)];
  A.round(at, rim.across, "#A9ABB0");
  A.round(at, P[`lamp_${i}`].across, i <= plan.lamps.lit_at_start ? plan.lit_lamp : "#101012");
}
A.round([0, 0], P.glow_frame.across, metal);
A.round([0, 0], P.glow.across, "url(#shine)");
const R = P.case.across / 2, edge = P.link_little_hand.to_cm[0];
A.size([edge, R], [-edge, R], `${plan.size_cm[0]} cm`, 62);
A.size([R, -R], [R, R], `${P.case.across} cm`, -44);
A.size([2.55, 0], [-2.55, 0], `${P.glow.across} cm`, -0.01);
title(300, 60, "من فوق (الإيد لفوق)");

// ---- from the thumb side: the hand on the left, the back of the arm up
const B = view(885, 220, ([, y]) => y, ([, , z]) => -z, [610, 80, 1160, 500]);
B.arm();
B.shape([...rings.map((r) => [0, r.y, ends(r.ring, 1)[1]]), ...rings.map((r) => [0, r.y, ends(r.ring, 1)[0]]).reverse()], black);
const under = (y) => { const [a, b] = [rings[0], rings.at(-1)]; return ends(a.ring, 1)[0] + ((y - a.y) / (b.y - a.y)) * (ends(b.ring, 1)[0] - ends(a.ring, 1)[0]); };
const [c0, c1] = [P.clasp.from_cm[1], P.clasp.to_cm[1]], thick = P.clasp.sticks_out;
B.shape([[0, c0, under(c0) + 0.1], [0, c1, under(c1) + 0.1], [0, c1, under(c1) - thick], [0, c0, under(c0) - thick]], metal);
const slab = (p, fill, bevel = 0) => { const [, a, lo] = p.from_cm, [, b, hi] = p.to_cm; B.shape([[0, a, lo + bevel], [0, a + bevel, lo], [0, b - bevel, lo], [0, b, lo + bevel], [0, b, hi - bevel], [0, b - bevel, hi], [0, a + bevel, hi], [0, a, hi - bevel]], fill); };
slab(P.base, black);
slab(P.glow, glow, 0.24);
slab(P.glow_frame, metal, P.glow_frame.bevel);
for (let i = 1; i <= plan.lamps.count; i++) if (mid(P[`lamp_rim_${i}`], 0) < 0.01) slab({ from_cm: [0, P[`lamp_rim_${i}`].from_cm[1], 1.8], to_cm: P[`lamp_rim_${i}`].to_cm }, "#A9ABB0");
slab(P.case, metal, P.case.bevel);
for (const end of ["hand", "elbow"]) { const p = P[`link_thumb_${end}`]; slab(p, metal, p.bevel); }
B.size([0, -R, 0], [0, -R, P.glow.to_cm[2]], `${P.glow.to_cm[2]} cm`, -34);
B.size([0, P.cuff.from_cm[1], -6.1], [0, P.cuff.to_cm[1], -6.1], `${(P.cuff.to_cm[1] - P.cuff.from_cm[1]).toFixed(1)} cm`, 34);
title(885, 60, "من الجنب (ناحية الصباع الكبير)");

// ---- from the hand end: the cuff cut in the middle
const C = view(885, 695, ([x]) => x, ([, , z]) => -z, [610, 560, 1160, 970]);
out.push('<rect x="610" y="560" width="550" height="410" rx="10" fill="#FBF8F2"/>');
const middle = rings.find((r) => r.y === 0).ring, m = [0, 1].map((k) => (ends(middle, k)[0] + ends(middle, k)[1]) / 2);
const wider = (by) => middle.map((p) => { const d = [p[0] - m[0], p[1] - m[1]], l = Math.hypot(...d); return [p[0] + (d[0] / l) * by, 0, p[1] + (d[1] / l) * by]; });
for (const side of ["thumb", "little"]) C.shape(P[`link_${side}_hand`].outline_xz_cm.map(([x, z]) => [x, 0, z]), metal);
const block = (p, fill) => C.shape([[p.from_cm[0], 0, p.from_cm[2]], [p.to_cm[0], 0, p.from_cm[2]], [p.to_cm[0], 0, p.to_cm[2]], [p.from_cm[0], 0, p.to_cm[2]]], fill);
const low = Math.min(...middle.map((p) => p[1])) - grow;
C.shape([[-1.5, 0, low + 0.3], [1.5, 0, low + 0.3], [1.5, 0, low - thick], [-1.5, 0, low - thick]], metal);
block(P.base, black);
C.shape(wider(grow), black);
C.shape(wider(P.cuff.gap_to_skin), "#FBF8F2");
C.shape(wider(0), SKIN);
block(P.case, metal);
block(P.glow, glow);
C.size([P.link_thumb_hand.from_cm[0], 0, 2.1], [P.link_little_hand.to_cm[0], 0, 2.1], `${plan.size_cm[0]} cm`, -22);
C.size([edge, 0, low], [edge, 0, 0], `${(-low).toFixed(1)} cm`, 40);
title(885, 540, "مقطوعة من النص (من ناحية الإيد)");

out.unshift(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1180 990" font-family="Segoe UI, Tahoma, sans-serif"><defs><marker id="tip" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 1L10 5L0 9Z" fill="${LINE}"/></marker><radialGradient id="shine"><stop offset="0" stop-color="#FFB347"/><stop offset=".75" stop-color="${glow}"/><stop offset="1" stop-color="#D9660A"/></radialGradient></defs><style>.title{font-size:21px;font-weight:600;fill:${INK}}.size{font-size:18px;font-weight:600;fill:${INK}}.note{font-size:16px;fill:${INK}}</style><rect width="1180" height="990" fill="#F4EEE4"/>`);
out.push("</svg>");
fs.writeFileSync(`renders/${name}/watch_plan.svg`, out.join("\n"));
console.log(`renders/${name}/watch_plan.svg`, Math.round(out.join("\n").length / 1000), "KB");
