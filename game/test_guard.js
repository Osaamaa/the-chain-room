// Checks of the hall of the guard that play it by themselves. Not loaded by the game.
// In the console of http://localhost:8123/game/?guard (a fresh page for each): (await import("./test_guard.js")).sneak()
import * as THREE from "three";
import { become } from "./test_power.js";
import { blocks, dice, gap, place as put, run, still } from "./test_room.js";

const game = window.game, { player, input, look, solids, grounds, blockers, hero, haddad, saeq, power, hall, step, FORMS } = game, { guard } = hall;
const BODY = { hero, haddad, saeq }, inner = new THREE.Box3(), RIGHT = -Math.PI / 2;
const told = () => document.getElementById("say").textContent, angle = (a) => Math.atan2(Math.sin(a), Math.cos(a)), round = (n) => +n.toFixed(2);

function place(x, z, turn = RIGHT) {
  put(x, z, turn);
  Object.assign(player, { stun: 0, busy: null, thrown: null });
  hero.hands = null;
}
const seat = (x, z, turn, pause = 4) => { // the guard, on his round but somewhere else. He stops there and looks round
  guard.reset();
  guard.position.set(x, 0, z);
  Object.assign(guard, { turn, aim: turn, gaze: 0, pause, stop: 1 });
  guard.pose(0);
};

// What must never happen
export function faults(note) {
  const form = FORMS[player.form], p = player.position, g = guard.position, body = BODY[player.form];
  if (![p.x, p.y, p.z, player.turn, game.zoom, g.x, g.y, g.z, guard.turn, guard.gaze, guard.eye.x, guard.ray.y, guard.notice].every(Number.isFinite)) note("not a number");
  if (!grounds.some(({ min, max }) => p.x >= min.x && p.x <= max.x && p.z >= min.z && p.z <= max.z)) note("left the floor");
  for (const s of solids) if (!s.thin && blocks(s, p, form) && form.radius - gap(s, p) > 0.03) note(`${player.form} ${Math.round((form.radius - gap(s, p)) * 100)} cm inside ${s.object.name}`);
  for (const s of solids) if (s !== guard.solid && hall.mine.has(s) && blocks(s, g, guard.form) && guard.form.radius - gap(s, g) > 0.03) note(`the guard ${Math.round((guard.form.radius - gap(s, g)) * 100)} cm inside ${s.object.name}`);
  const wall = blockers.find(({ box }) => inner.copy(box).expandByScalar(-0.17).containsPoint(game.camera.position));
  if (wall) note(`camera in ${wall.object.name}`);
  if (hall.gate.up < 1 && p.x > 57.9) note("past the gate");
  if (g.x < 39.9 || g.x > 57.6) note("the guard left his hall");
  if (!hall.caught && hall.covered > 0) note("dark without a reason");
  if (hall.caught && player.form !== "hero") note("somebody else was caught");
  if (guard.power > 0.5 && !guard.awake && guard.mode === "dark" && guard.time > 0.4 && guard.time < 9) note("the torch shines without current");
  if (solids.includes(guard.solid) !== guard.awake && guard.mode !== "dark" && !hall.touches(guard)) note(`${guard.mode}, and bodies ${guard.awake ? "go through him" : "bump into him"}`);
  if (!player.thrown && !body.jump.stage && Math.abs(body.body.position.y - p.y) > (hall.body?.far(p.x, p.z) < 1.2 ? 0.24 : 0.12)) note("does not stand on the floor");
}

const many = (out) => (what) => (out.bad[what] = (out.bad[what] ?? 0) + 1);

// The hero stands in the light, near and far, still or in the middle of a jump. He is caught, it gets dark, and he wakes up in the passage
export function caught(times = 12, seed = 1, dt = 1 / 60) {
  become("hero");
  const chance = dice(seed), out = { caught: 0, seconds: [], bad: {} }, note = many(out);
  for (let i = 0; i < times; i++) {
    const back = chance() < 0.5, z = back ? -10.4 : -5.4, far = 2 + chance() * 6, x = 47 + chance() * 6, side = chance() < 0.5 ? 1 : -1, before = hall.times;
    place(x, z, chance() * 6.28), seat(x + side * Math.min(far, side > 0 ? 57 - x : x - 40.5), z, side > 0 ? Math.PI / 2 : RIGHT);
    let t = 0;
    for (; t < 15 && hall.times === before; t += dt) {
      if (chance() < 0.01) game.jump();
      step(dt), faults(note);
    }
    if (hall.times === before) { note(`not caught from ${far.toFixed(1)} m, he ${guard.mode}`); continue; }
    out.caught++, out.seconds.push(round(t));
    if (chance() < 0.5) game.openWatch(), game.transform(); // while he flies
    let dark = 0;
    for (let k = 0; k < 4 / dt; k++) step(dt * game.wheel.pace), game.followWheel(dt), faults(note), (dark = Math.max(dark, hall.covered));
    if (dark < 0.99) note("it did not get dark");
    if (hall.caught || hall.covered || player.stun > 0) note("he does not wake up");
    if (player.form !== "hero" || Math.hypot(player.position.x - hall.wakes.x, player.position.z - hall.wakes.z) > 0.1) note("not in the passage");
    if (guard.mode !== "walks") note(`the guard ${guard.mode}`);
    input.y = 1, run(0.5), still();
    if (player.position.x < hall.wakes.x + 0.5) note("he can not walk");
  }
  return out;
}

// After the end: he lies still, without light, hears and sees nothing, and is in nobody's way
function lies_for_good(note) {
  const { x, z } = guard.position;
  if (!guard.gone || guard.mode !== "down") note(`not gone: ${guard.mode}`);
  if (guard.lies < 0.95) note("he does not lie");
  if (guard.power) note("his torch shines");
  if (solids.includes(guard.solid)) note("bodies bump into him");
  if (hall.plugs().length) note("a spark can still find him");
  guard.hear(player.position, 99), guard.short(), run(0.5);
  if (guard.mode !== "down" || guard.position.x !== x || guard.position.z !== z) note("he moved");
}

// Haddad waits for the guard and hits him, from all sides. How often does he fall, and does he stay down (stays) or come back on his feet?
export function knocks(times = 10, seed = 2, dt = 1 / 60, stays = true) {
  guard.numbers.stays_down = stays;
  become("haddad");
  const chance = dice(seed), out = { fell: 0, numb: 0, blows: 0, up: 0, bad: {} }, note = many(out);
  for (let i = 0; i < times; i++) {
    const z = chance() < 0.5 ? -10.4 : -5.4, side = chance() < 0.5 ? 1 : -1, asleep = chance() < 0.3; // from behind, or while he comes
    place(48.7, z, side > 0 ? RIGHT : Math.PI / 2), seat(48.7 + side * (asleep ? 2.6 : 5), z, asleep ? (side > 0 ? RIGHT : Math.PI / 2) : side > 0 ? Math.PI / 2 : RIGHT);
    let numb = 0;
    const hits = 2 + chance() * 1.6;
    for (let t = 0; t < 14 && guard.mode !== "down"; t += dt) {
      const x = guard.position.x - player.position.x, zz = guard.position.z - player.position.z;
      look.yaw = Math.atan2(-x, -zz);
      input.y = asleep && Math.hypot(x, zz) > 2 ? 0.5 : 0;
      if (Math.hypot(x, zz) < (asleep ? 2.1 : hits) && !haddad.swinging && !player.stun) game.hit(), out.blows++;
      step(dt), faults(note);
      if (player.stun && !numb) out.numb++;
      numb = player.stun;
    }
    still();
    if (guard.mode !== "down") { note(`he stands, ${guard.mode}`); continue; }
    out.fell++;
    for (let t = 0; t < 10.5; t += dt) step(dt), faults(note);
    if (stays) lies_for_good(note);
    else if (guard.awake && !guard.lies) out.up++;
    else note("he stays down");
  }
  return out;
}

// Saeq and his spark, and what the baton does to him
export function sparks(times = 10, seed = 3, dt = 1 / 60, stays = true) {
  guard.numbers.stays_down = stays;
  become("saeq");
  const chance = dice(seed), out = { dark: 0, by_baton: 0, back: 0, tries: 0, bad: {} }, note = many(out);
  for (let i = 0; i < times; i++) {
    const z = chance() < 0.5 ? -10.4 : -5.4, side = chance() < 0.5 ? 1 : -1, waits = i % 3 === 2;
    place(48.7, z, side > 0 ? RIGHT : Math.PI / 2), seat(48.7 + side * 5.5, z, side > 0 ? Math.PI / 2 : RIGHT);
    for (let t = 0; t < 12 && guard.mode !== "dark"; t += dt) {
      if (!waits && Math.hypot(guard.position.x - player.position.x, guard.position.z - player.position.z) < 4.2 && !saeq.swinging) game.hit(), out.tries++;
      step(dt), faults(note);
    }
    if (guard.mode !== "dark") { note(`still light, he ${guard.mode}${waits ? ", baton" : ""}`); continue; }
    out.dark++, (out.by_baton += waits);
    run(1), guard.power && note("the torch still shines");
    if (guard.look()) note("he sees without light");
    if (stays) {
      for (let t = 0; t < 10; t += dt) step(dt), faults(note);
      lies_for_good(note);
      if (player.stun) note("Saeq is numb");
      continue;
    }
    let back = false;
    for (let t = 0; t < 10; t += dt) step(dt), faults(note), (back ||= guard.awake && guard.power === 1);
    if (back) out.back++;
    else note("he stays dark");
    if (player.stun) note("Saeq is numb");
  }
  return out;
}

// He lies there for good, and everybody walks over him from all sides. deepest: how far a foot goes into the line through his body (cm), per body the
// share of the pictures in which it does, and how long the longest way over him takes
export function over(times = 8, seed = 5, dt = 1 / 60) {
  guard.numbers.stays_down = true;
  const chance = dice(seed), out = { bad: {}, forms: {} }, note = many(out);
  for (const form of ["hero", "haddad", "saeq"]) {
    const row = (out.forms[form] = { ways: 0, stuck: 0, longest: 0, deepest: 0, inside: 0 });
    let pictures = 0;
    become(form);
    for (let i = 0; i < times; i++) {
      place(41, -7.9), seat(48.7 + chance() * 3, chance() < 0.5 ? -5.4 : -10.4, chance() * 6.28, 9);
      i % 2 ? guard.short() : guard.knock({ x: guard.position.x + chance() - 0.5, z: guard.position.z + chance() - 0.5 });
      run(3);
      if (!hall.body || !game.lines.includes(hall.body)) { note("nothing to step over"); continue; }
      const hips = guard.figure.hips.getWorldPosition(new THREE.Vector3()), side = i % 4 < 2 ? 1 : -1, from = hips.x + side * 2.2;
      place(from, hips.z, side > 0 ? Math.PI / 2 : RIGHT);
      look.yaw = side > 0 ? Math.PI / 2 : RIGHT, (input.x = 0), (input.y = i % 3 ? 1 : 0.4);
      let t = 0;
      for (; t < 9 && (player.position.x - hips.x) * side > -1.8; t += dt) {
        step(dt), faults(note);
        for (const f of BODY[form].feet.both) {
          const at = f.bones[2].getWorldPosition(new THREE.Vector3()), far = hall.body.far(at.x, at.z);
          pictures++;
          if (far < 0 && at.y < 0.2) row.inside++, (row.deepest = Math.max(row.deepest, round(-far * 100)));
        }
      }
      still();
      row.ways++, (row.longest = Math.max(row.longest, round(t)));
      if (t >= 9) { // by him, or by something that stands there anyway? The same way once more without him
        const at = [round(player.position.x), round(player.position.z), round(hips.x), round(hips.z)], line = game.lines.splice(0);
        place(from, hips.z, look.yaw), (input.y = i % 3 ? 1 : 0.4);
        for (t = 0; t < 9 && (player.position.x - hips.x) * side > -1.8; t += dt) step(dt);
        still(), game.lines.push(...line);
        t >= 9 ? (row.wall = (row.wall ?? 0) + 1) : (row.stuck++, (row.where = at));
      }
    }
    row.inside = round((100 * row.inside) / Math.max(1, pictures));
  }
  place(41, -7.9), guard.reset(), run(0.1);
  if (hall.body || game.lines.length) note("the line stays without him");
  return out;
}

// The hero runs away from a guard who has just seen him, round the blocks. How often does he get away, and how long does it take?
export function flee(times = 10, seed = 4, dt = 1 / 60) {
  become("hero");
  const chance = dice(seed), out = { away: 0, caught: 0, seconds: [], bad: {} }, note = many(out), loop = [[41.2, -5.4], [41.2, -10.4], [48.7, -10.4], [48.7, -5.4]];
  for (let i = 0; i < times; i++) {
    const far = 3 + chance() * 4, before = hall.times;
    place(48.7 - 1, -5.4, Math.PI / 2), seat(Math.min(56, 47.7 + far), -5.4, Math.PI / 2), guard.spot();
    let k = 0, t = 0;
    for (; t < 40 && hall.times === before && !["looks", "walks"].includes(guard.mode); t += dt) {
      const [x, z] = loop[k % 4], dx = x - player.position.x, dz = z - player.position.z;
      if (Math.hypot(dx, dz) < 0.8) k++;
      look.yaw += Math.max(-7 * dt, Math.min(7 * dt, angle(Math.atan2(-dx, -dz) - look.yaw))), (input.y = 1);
      step(dt), faults(note);
    }
    still();
    hall.times === before ? out.away++ : out.caught++;
    out.seconds.push(round(t));
    if (hall.times > before) run(3.2);
  }
  return out;
}

// Plays the hall as the hero alone, without a change: he knows the round of the guard, waits for the right moment, walks softly from one gap
// between the lockers to the next, pulls the lever, and runs. Shows that it can be done, and how long one waits
export function sneak({ seed = 1, dt = 1 / 60, soft = 0.33 } = {}) {
  become("hero");
  const chance = dice(seed), out = { log: [], bad: {}, waited: 0 }, note = many(out);
  let t = 0, last = told(), mode = guard.mode;
  const log = (what) => out.log.push(`${t.toFixed(1)} s ${what}`);
  const tick = () => {
    step(dt), (t += dt), faults(note);
    if (told() !== last) log(`says: ${(last = told())}`);
    if (guard.mode !== mode) log(`the guard ${(mode = guard.mode)}, ${Math.hypot(guard.position.x - player.position.x, guard.position.z - player.position.z).toFixed(1)} m away`);
  };
  const go = (x, z, much, near = 0.2) => {
    for (let i = 0; i < 40 / dt; i++) {
      const dx = x - player.position.x, dz = z - player.position.z, way = Math.atan2(-dx, -dz);
      if (Math.hypot(dx, dz) < near) return still(), true;
      if (hall.caught) return still(), false;
      look.yaw += Math.max(-5 * dt, Math.min(5 * dt, angle(way - look.yaw) * 0.2));
      input.y = much * Math.max(0.5, Math.cos(angle(way - player.turn)));
      tick();
    }
    return still(), note(`did not get to ${x}, ${z}`), false;
  };
  // His round, written down once: where he is at every tenth of a second from now
  const watchRound = (seconds) => {
    const saved = { ...guard }, fast = guard.velocity.clone(), from = guard.position.clone(), was = player.position.clone(), rows = [], loud = hall.sound.play;
    hall.sound.play = () => {}, player.position.set(30, 0, -7.9);
    for (let s = 0; s < seconds * 10; s++) { for (let i = 0; i < 6; i++) guard.update(1 / 60); rows.push({ eye: guard.eye.clone(), turn: guard.turn, gaze: guard.gaze }); }
    hall.sound.play = loud, player.position.copy(was), Object.assign(guard, saved, { way: [], planned: 0 }), guard.position.copy(from), guard.velocity.copy(fast), guard.pose(0);
    return rows;
  };
  const free = ({ eye, turn, gaze }, x, z) => { // would he see the hero there?
    const kept = { eye: guard.eye.clone(), turn: guard.turn, gaze: guard.gaze }, was = player.position.clone();
    guard.eye.copy(eye), Object.assign(guard, { turn, gaze }), player.position.set(x, 0, z);
    const seen = guard.look(), far = guard.far;
    guard.eye.copy(kept.eye), Object.assign(guard, { turn: kept.turn, gaze: kept.gaze }), player.position.copy(was);
    return seen < 0.25 && far > 1.6; // less than that he does not notice (guard.js)
  };
  // Waits until the whole way to the next place stays dark, and stays dark there for a while
  const leg = (what, stops, stays, last = () => true) => { // last: what else has to be true of the guard when he arrives
    const rows = watchRound(130), fast = soft * FORMS.hero.speed, path = [];
    let at = [player.position.x, player.position.z];
    for (const [x, z] of stops) { const n = Math.ceil((Math.hypot(x - at[0], z - at[1]) / fast + 0.25) * 10); for (let i = 1; i <= n; i++) path.push([at[0] + ((x - at[0]) * i) / n, at[1] + ((z - at[1]) * i) / n]); at = [x, z]; }
    for (let i = 0; i < stays * 10; i++) path.push(at);
    let start = -1;
    for (let s = 0; s + path.length + 7 < rows.length && start < 0; s += 2) if (last(rows[s + path.length]) && path.every(([x, z], i) => [0, -7, 7].every((late) => free(rows[Math.max(0, s + i + late)], x, z))) && rows.slice(0, s).every((row) => player.position.x < 38.9 || free(row, player.position.x, player.position.z))) start = s;
    if (start < 0) return note(`no dark moment for: ${what}`), false;
    for (let i = 0; i < (start * 0.1) / dt; i++) tick();
    out.waited += start * 0.1;
    log(`goes: ${what}`);
    return stops.every(([x, z]) => go(x, z, soft));
  };
  step(dt), go(38.5, -7.9 + (chance() - 0.5), 0.5);
  if (!hall.began) return note("nobody is here"), out;
  const first = leg("to the gap between the first lockers", [[41, -9.8], [45, -10.8], [45, -12.2]], 3) && leg("to the second gap", [[45.3, -11], [52.4, -10.8], [52.4, -12.2]], 3) && leg("to the lever", [[52.7, -11], [56.6, -11.7]], 2.5, ({ eye }) => Math.hypot(eye.x - 57, eye.z + 5.1) > 9); // far from the gate, because he comes when it moves
  if (first && !hall.caught) {
    if (hall.offer()?.kind !== "lever") note(`no offer at the lever, he stands at ${round(player.position.x)}, ${round(player.position.z)}`);
    look.yaw = player.aim = 0, game.use();
    for (let i = 0; i < 1.4 / dt; i++) tick();
    if (hall.hand.on) note("the lever does nothing");
    go(56.6, -9.5, 1, 0.5) && go(56.4, -5.6, 1, 0.5);
    for (let i = 0; i < 3 / dt && hall.gate.up < 1.9 && !hall.caught; i++) tick();
    go(60.3, -5.1, 1, 0.4);
  }
  for (let i = 0; i < 0.5 / dt; i++) tick();
  return { ...out, through: hall.done, caught: hall.times, waited: round(out.waited), seconds: round(t) };
}

// The hero stands in a gap between the lockers, as deep as he fits, while the guard walks his round. He must never wonder
export function hides(seconds = 140, places = [[45, -12.25], [52.4, -12.25], [45, -3.55], [52.4, -3.55]], dt = 1 / 60) {
  become("hero"), place(37.5, -7.9), run(0.2); // now the guard is there
  return places.map(([x, z]) => {
    place(x, z, z < -8 ? Math.PI : 0), guard.reset();
    let most = 0, wonders = 0, was = guard.mode;
    for (let t = 0; t < seconds; t += dt) {
      step(dt), (most = Math.max(most, guard.notice));
      if (guard.mode !== was && (was = guard.mode) === "wonders") wonders++;
    }
    return { x, z, notice: round(most), wonders, caught: hall.times, stands: [round(player.position.x), round(player.position.z)] };
  });
}

// Random walking, jumps, blows, changes and Use. Nothing of faults() may ever happen
export function wander(steps = 6000, seed = 1, form = "hero", open = false) {
  become(form);
  if (open) hall.openGate(), run(3);
  place(41, -7.9);
  const chance = dice(seed), out = { bad: {}, first: [], caught: 0, numb: 0, down: 0, dark: 0, chases: 0, changes: 0, time: {}, fastest_eye: 0, x: [99, 0] }, eye = game.eye.clone();
  let moved = false, spin = 0, wants = 0, was_mode = guard.mode;
  for (let i = 0; i < steps; i++) {
    const dt = chance() < 0.1 ? 0.05 : 1 / 60, was = player.form;
    if (chance() < 0.02) (input.x = (chance() * 2 - 1) * 0.6), (input.y = chance() * 1.7 - 0.5);
    if (chance() < 0.02) wants = (chance() - 0.5) * 6;
    if (chance() < 0.03) wants = 0;
    if (chance() < 0.004) look.yaw = Math.atan2(player.position.x - guard.position.x, player.position.z - guard.position.z), (input.x = 0), (input.y = 1); // towards him
    spin += (wants - spin) * 0.2;
    look.yaw += spin * dt;
    look.pitch = Math.max(-1.1, Math.min(0.55, look.pitch + (chance() - 0.5) * 0.08));
    if (chance() < 0.015) game.hit();
    if (chance() < 0.004) game.transform();
    if (chance() < 0.004) game.pick(chance() < 0.5 ? "haddad" : "saeq");
    if (chance() < 0.003) game.openWatch();
    if (game.wheel.on && chance() < 0.05) chance() < 0.3 ? game.wheel.close() : game.wheel.take(["hero", "haddad", "saeq"][Math.floor(chance() * 3)]);
    if (chance() < 0.01) game.use();
    if (chance() < 0.01) game.jump();
    const woke = hall.caught?.woke;
    step(dt * game.wheel.pace), game.followWheel(dt);
    if (was !== player.form) out.changes++;
    else if (!moved && woke === hall.caught?.woke && !(hall.covered > 0.99)) { const fast = game.eye.distanceTo(eye) / dt; if (i && fast > out.fastest_eye) (out.fastest_eye = fast), (out.eye_at = [i, player.form, guard.mode, round(game.eye.distanceTo(eye)), round(player.position.x), round(player.position.z), hall.caught?.time ?? null]); }
    eye.copy(game.eye), (moved = false);
    if (player.stun > 1.1 && player.form === "haddad") out.numb++;
    if (guard.mode !== was_mode) (was_mode = guard.mode), guard.mode === "down" ? out.down++ : guard.mode === "dark" ? out.dark++ : guard.mode === "chases" ? out.chases++ : 0;
    out.x = [Math.min(out.x[0], player.position.x), Math.max(out.x[1], player.position.x)];
    out.time[player.form] = (out.time[player.form] ?? 0) + 1;
    if (guard.gone && guard.time > 4) guard.reset(), (out.ends = (out.ends ?? 0) + 1); // or there is nobody left to meet
    faults((what) => ((out.bad[what] = (out.bad[what] ?? 0) + 1), out.first.length < 6 && out.first.push([i, what, round(player.position.x), round(player.position.z), guard.mode, round(guard.position.x), round(guard.position.z)])));
    if (player.position.x < 36 || hall.done) (hall.done = false), (moved = true), place(41 + chance() * 5, chance() < 0.5 ? -5.4 : -10.4, chance() * 6.28); // he is here to meet the guard
  }
  game.wheel.close(), game.followWheel(1), still();
  return { ...out, caught: hall.times, x: out.x.map(round), fastest_eye: round(out.fastest_eye) };
}

// His body: he walks, wonders, looks round, chases, strikes, falls, gets up and shivers, and every picture is measured. Per part: the lowest point of him
// (cm, less than 0: in the floor), the fastest bone (metres a second), the hardest jerk of a bone (how many cm it is off the way it was on),
// and how far a boot slides while it stands (cm a second, middle and worst 5%)
export function moves(dt = 1 / 60) {
  const { figure } = guard, bones = Object.entries(figure.bones).filter(([name]) => !/Hand.+/.test(name)), out = {}, bad = {}, p = new THREE.Vector3(), skins = [];
  figure.body.traverse((o) => o.isSkinnedMesh && skins.push(o));
  let was = null, before = null, soles = null, share = 0;
  const { stays_down } = guard.numbers;
  guard.numbers.stays_down = false; // first everything he can do
  const watch = (name, seconds) => {
    const row = (out[name] ??= { lowest: 9, fastest: 0, jerk: 0, slides: [] });
    for (let t = 0; t < seconds; t += dt) {
      step(dt);
      const now = bones.map(([, { bone }]) => bone.getWorldPosition(new THREE.Vector3()));
      if (!now.every(({ x, y, z }) => Number.isFinite(x + y + z))) bad["not a number"] = name;
      if (was) now.forEach((at, i) => { const fast = at.distanceTo(was[i]) / dt; if (fast > row.fastest) (row.fastest = fast), (row.which = bones[i][0]); });
      if (before) now.forEach((at, i) => { const off = at.distanceTo(p.copy(was[i]).multiplyScalar(2).sub(before[i])) * 100; if (off > row.jerk) (row.jerk = off), (row.at = `${bones[i][0]} ${(guard.time).toFixed(2)} s`); });
      (before = was), (was = now);
      if (!(share++ % 6)) for (const skin of skins) for (let i = 0; i < skin.geometry.attributes.position.count; i += 7) row.lowest = Math.min(row.lowest, skin.getVertexPosition(i, p).applyMatrix4(skin.matrixWorld).y * 100);
      const feet = figure.feet.both.map((f) => f.bones[3].getWorldPosition(new THREE.Vector3()));
      if (soles && !figure.own) feet.forEach((at, i) => at.y < figure.feet.both[i].low + 0.012 && soles[i].y < figure.feet.both[i].low + 0.012 && row.slides.push((Math.hypot(at.x - soles[i].x, at.z - soles[i].z) / dt) * 100));
      soles = feet;
    }
  };
  const fresh = (x, z, turn) => (place(37, -7.9), seat(x, z, turn, 0), (was = before = soles = null));
  place(37, -7.9), guard.reset(), (was = before = null);
  watch("walks his round", 24);
  fresh(47.7, -10.4, 0), (guard.pause = 6), watch("stands and looks round", 5);
  guard.hear(new THREE.Vector3(52, 0, -5), 99), watch("wonders", 1.1), watch("goes there", 5);
  guard.go("looks"), watch("looks round", 3.2);
  fresh(56, -7.9, Math.PI / 2), place(47, -7.9), guard.spot(), watch("chases and strikes", 3);
  fresh(50, -7.9, 0), guard.knock({ x: 50, z: -9.5 }), watch("falls", 1.4), watch("lies", 3), watch("gets up", 4.55), watch("stands again", 1.5);
  fresh(50, -7.9, 0), guard.short(), watch("shivers", 1.6);
  guard.numbers.stays_down = true; // and now his end
  fresh(50, -7.9, 0), guard.knock({ x: 50, z: -9.5 }), watch("the end: a blow", 2.4), watch("lies for good", 3);
  fresh(50, -7.9, 0), guard.short(), watch("the end: a shock", 3);
  guard.numbers.stays_down = stays_down;
  guard.reset();
  for (const row of Object.values(out)) {
    const s = row.slides.sort((a, b) => a - b);
    row.slides = s.length ? [round(s[s.length >> 1]), round(s[Math.floor(s.length * 0.95)])] : null;
    for (const k of ["lowest", "fastest", "jerk"]) row[k] = round(row[k]);
  }
  return { out, bad };
}
