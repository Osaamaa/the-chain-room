// Checks of the corridor behind the chain room that play it by themselves. Not loaded by the game.
// In the console of http://localhost:8123/game/ (a fresh page for each): (await import("./test_corridor.js")).escape()
import * as THREE from "three";
import { become, blocks, dice, gap, place, run, still } from "./test_room.js";

const game = window.game, { player, input, look, solids, grounds, blockers, hero, haddad, corridor, step, FORMS } = game;
const RIGHT = -Math.PI / 2; // along the corridor
const told = () => document.getElementById("say").textContent;
const angle = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const inner = new THREE.Box3();

// How far the player has come: 0 the wall is down, 1 the gate has fallen behind him, 2 the steam is off, 3 the steel gate is open, 4 the last door is down
export function goTo(stage, form = "hero") {
  become("haddad");
  place(-0.5, -6, 0), run(0.2), game.hit(), run(1.5);
  if (stage > 0) place(4.8, -9.6, RIGHT), run(1.6);
  if (stage > 1) corridor.shutValve(), run(2);
  if (stage > 2) corridor.openGate(), run(4);
  if (stage > 3) place(15.7, -9.6, RIGHT), run(0.2), game.hit(), run(4);
  const { shut, steamOn, steel, broken } = corridor, reached = broken ? 4 : steel.up >= steel.high ? 3 : !steamOn ? 2 : shut ? 1 : game.dress.opening ? 0 : -1;
  if (reached !== stage) throw new Error(`stage ${reached}, not ${stage}`);
  if (stage) place(5.2, -9.6, RIGHT);
  if (player.form !== form) game.swapBodies();
  run(0.3);
}

// The corridor from a place that is not the one of the camera, as a JPG: nobody in it, no steam, all lamps white, and the still pictures of the
// floor finished. eye and at in metres of the game, fov up and down. The wall in front of it is open, the first gate is not drawn.
export async function shot(eye, at, fov = 60, { width = 1672, height = 941, open = false, hide = true } = {}) {
  await corridor.ready;
  const { renderer, scene, camera, bodies } = game, lens = new THREE.PerspectiveCamera(fov, width / height, 0.05, 60), ratio = renderer.getPixelRatio(), size = renderer.getSize(new THREE.Vector2());
  if (!game.dress.opening) (game.dress.opening = true), (game.dress.open = 0.99); // the next step brings the light of the way out
  still();
  const { looks } = corridor, was = [bodies.hero.visible, bodies.haddad.visible, corridor.cloud.visible];
  lens.position.set(...eye), lens.lookAt(...at), lens.updateMatrixWorld();
  for (let i = 0; i < 14; i++) game.step(1 / 60), corridor.clear(lens); // the small pictures the floor mirrors take twelve of these
  if (hide) bodies.hero.visible = bodies.haddad.visible = corridor.cloud.visible = false;
  corridor.group.visible = true;
  looks?.cull(lens, open || corridor.steel.up > 0);
  renderer.setPixelRatio(1), renderer.setSize(width, height, false);
  if (looks) looks.big.value = (height / 2) / Math.tan((fov * Math.PI) / 360);
  renderer.info.reset();
  renderer.render(scene, lens);
  const seen = { triangles: renderer.info.render.triangles, draws: renderer.info.render.calls }, blob = await new Promise((done) => renderer.domElement.toBlob(done, "image/jpeg", 0.92));
  renderer.setPixelRatio(ratio), renderer.setSize(size.x, size.y, false);
  [bodies.hero.visible, bodies.haddad.visible, corridor.cloud.visible] = was;
  return { blob, ...seen };
}

// From the two places the painted pictures were seen from (references/lab_corridor/cameras.json)
export const likeThePicture = (n = 1) => (n === 1 ? shot([1.25, 1.65, -9.3], [12.4, 1.5, -9.75], 60) : shot([12.9, 1.7, -10.55], [17.4, 1.35, -9.0], 68, { open: true }));

// Everything that must never be true. note(what): called for each one that is
function faults(note) {
  const form = FORMS[player.form], p = player.position, { shut, steel, broken } = corridor;
  if (![p.x, p.y, p.z, player.turn, game.zoom].every(Number.isFinite)) note("not a number");
  if (!grounds.some(({ min, max }) => p.x >= min.x && p.x <= max.x && p.z >= min.z && p.z <= max.z)) note("left the floor");
  for (const s of solids) if (!s.thin && blocks(s, p, form) && form.radius - gap(s, p) > 0.03) note(`${player.form} ${Math.round((form.radius - gap(s, p)) * 100)} cm inside ${s.object.name}`);
  const wall = blockers.find(({ box }) => inner.copy(box).expandByScalar(-0.17).containsPoint(game.camera.position));
  if (wall) note(`camera in ${wall.object.name}`);
  if (player.form === "haddad" && corridor.small(p)) note("Haddad in the small rooms");
  if (player.form === "hero" && corridor.hot(p, -0.6)) note("the hero is in the middle of the steam");
  if (shut && p.x < 3) note("behind the fallen gate");
  if (!steel.goal && p.x > 12.4 && p.z > -11.4) note("past the steel gate");
  if (!broken && p.x > 17.4) note("past the last door");
  if (!player.thrown && !BODY[player.form].jump.stage && Math.abs(Math.hypot(p.x, p.z) - 2.83) > 1.5 && Math.abs(BODY[player.form].body.position.y - p.y) > 0.12) note("does not stand on the floor"); // at the edge of the platform he stands between two heights
}
const BODY = { hero, haddad };

// How the camera moves, in metres a second
class Ride {
  constructor() { Object.assign(this, { eye: game.eye.clone(), zoom: game.zoom, zooms: [], eyes: [], worst: [], form: player.form }); }
  look(dt, t) {
    const zoom = Math.abs(game.zoom - this.zoom) / dt, eye = game.eye.distanceTo(this.eye) / dt;
    if (this.form === player.form) this.zooms.push(zoom), this.eyes.push(eye), this.worst.push([+Math.max(zoom, eye).toFixed(1), `t ${t.toFixed(2)} ${player.form} x ${player.position.x.toFixed(2)} z ${player.position.z.toFixed(2)} yaw ${angle(look.yaw).toFixed(2)} zoom ${this.zoom.toFixed(2)} > ${game.zoom.toFixed(2)} eye ${eye.toFixed(1)}`]);
    this.eye.copy(game.eye), (this.zoom = game.zoom), (this.form = player.form);
  }
  get report() {
    const top = (list) => { const s = [...list].sort((a, b) => b - a); return { most: +s[0].toFixed(1), one_in_100: +s[Math.floor(s.length / 100)].toFixed(1), over_15: s.filter((n) => n > 15).length }; };
    return { zoom: top(this.zooms), eye: top(this.eyes), worst: this.worst.sort((a, b) => b[0] - a[0]).slice(0, 5) };
  }
}

// Plays the corridor from the broken wall to the last room with the stick and the buttons. each(t): called for every picture
export function escape({ seed = 1, dt = 1 / 60, each = null } = {}) {
  become("haddad");
  place(-0.5, -4.5, 0);
  run(0.3);
  const chance = dice(seed), out = { log: [], bad: [], thrown: 0 }, ride = new Ride();
  let t = 0, last = told(), task = null;
  const note = (what) => out.log.push(`${t.toFixed(1)} s ${what}`), wrong = (what) => out.bad.length < 10 && out.bad.push(`${t.toFixed(1)} s ${what}`);
  const tick = () => {
    step(dt);
    t += dt;
    if (told() !== last) note(`says: ${(last = told())}`);
    if (corridor.task !== task) note(`task: ${(task = corridor.task)}`);
    if (player.thrown && !player.thrown.counted) (player.thrown.counted = true), out.thrown++;
    faults(wrong);
    ride.look(dt, t);
    each?.(t);
  };
  const wait = (seconds) => { still(); for (let i = 0; i < seconds / dt; i++) tick(); };
  const until = (done, most, what) => { for (let i = 0; i < most / dt; i++) { if (done()) return true; tick(); } wrong(`never: ${what}`); return false; };
  const eyes = (yaw) => Math.max(-4.5 * dt, Math.min(4.5 * dt, angle(yaw - look.yaw) * 0.16)); // nobody turns his head faster than this
  const steer = (x, z) => {
    const dx = x - player.position.x, dz = z - player.position.z, way = Math.atan2(-dx, -dz);
    look.yaw += eyes(way);
    (input.x = 0), (input.y = Math.min(1, 0.2 + Math.hypot(dx, dz) * 0.7) * Math.max(0.15, Math.cos(angle(way - player.turn))));
    return Math.hypot(dx, dz);
  };
  const go = (x, z, near = 0.25, most = 12) => {
    for (let i = 0; i < most / dt; i++) {
      if (steer(x, z) < near) return still(), true;
      tick();
    }
    still();
    wrong(`${player.form} did not get to ${x}, ${z}, stands at ${player.position.x.toFixed(2)}, ${player.position.z.toFixed(2)}`);
    return false;
  };
  const turn = (yaw, seconds = 0.5) => { for (let i = 0; i < seconds / dt; i++) (look.yaw += eyes(yaw)), tick(); };
  const change = (to) => {
    if (player.form === to) return;
    game.transform();
    if (!game.change.on) return wrong(`no change to ${to} at ${player.position.x.toFixed(2)}, ${player.position.z.toFixed(2)}: ${told()}`);
    until(() => player.form === to && !game.change.on, 4, `change to ${to}`);
    wait(0.3);
  };
  const some = (much) => (chance() - 0.5) * 2 * much;

  go(-0.5 + some(0.6), -6.05, 0.15);
  turn(0);
  game.hit();
  until(() => game.dress.opening, 2, "the wall breaks");
  wait(1.5);
  go(-0.5, -9.2);
  if (chance() < 0.5) change("hero");
  go(1.6, -9.4 + some(0.3), 0.4);
  go(5.2 + some(0.3), -9.6, 0.3);
  until(() => corridor.shut, 3, "the first gate falls");
  wait(1);
  change("hero");
  for (let i = 0; i < 2.2 / dt && !out.thrown; i++) steer(9, -9.6 + some(0.01)), tick(); // straight into the steam
  still();
  if (!out.thrown) wrong("the steam did not stop the hero");
  wait(1.4);
  if (corridor.hot(player.position)) wrong("he lies in the steam");
  change("haddad");
  go(11, -9.75, 0.2);
  turn(Math.PI + some(0.3), 0.8);
  if (chance() < 0.5) game.hit();
  else game.use();
  until(() => !corridor.steamOn && !player.busy, 8, "he turns the wheel until the steam is off");
  if (corridor.steamOn) wrong("the steam is still on");
  turn(RIGHT, 1);
  game.hit();
  wait(1.6);
  go(10, -9.8, 0.25);
  change("hero");
  go(10 + some(0.1), -10.9), go(10, -12.4), go(10 + some(0.1), -13.5), go(11.5, -13.5 + some(0.1)), go(11.9 + some(0.25), -12.75, 0.2);
  if (corridor.offer()?.kind !== "lever") wrong("no offer at the lever");
  game.transform(), wait(0.1);
  if (player.form !== "hero" || game.change.on) wrong("changed in the small room");
  game.use();
  until(() => corridor.steel.up >= corridor.steel.high, 6, "the steel gate opens");
  go(11.4, -13.4), go(10, -13.3), go(10, -12), go(10, -10.6), go(11.4, -9.6, 0.4), go(15.4, -9.6);
  turn(RIGHT);
  if (chance() < 0.5) go(16.7, -9.6), game.hit(), wait(1.2);
  change("haddad");
  go(15.8, -9.6 + some(0.4), 0.2);
  turn(RIGHT, 0.8);
  game.hit();
  until(() => corridor.broken, 2, "the last door breaks");
  wait(1);
  if (chance() < 0.5) change("hero");
  go(18.4, -9.6, 0.15);
  wait(2);
  if (!corridor.done) wrong("not done");
  return { ...out, camera: ride.report, seconds: +t.toFixed(1) };
}

// Random walking, blows, changes and Use from one stage of the corridor on. Nothing of faults() may ever happen
export function wander(steps = 12000, seed = 1, stage = 1, form = "hero", each = null) {
  goTo(stage, form);
  const chance = dice(seed), out = { bad: {}, first: [], thrown: 0, changes: 0, hero: 0, haddad: 0, places: {} }, ride = new Ride();
  let t = 0, spin = 0, wants = 0;
  for (let i = 0; i < steps; i++) {
    const dt = chance() < 0.1 ? 0.05 : 1 / 60;
    if (chance() < 0.02) (input.x = (chance() * 2 - 1) * 0.6), (input.y = chance() * 1.6 - 0.6);
    if (chance() < 0.02) wants = (chance() - 0.5) * 6;
    if (chance() < 0.03) wants = 0;
    spin += (wants - spin) * 0.2;
    look.yaw += spin * dt;
    look.pitch = Math.max(-1.1, Math.min(0.55, look.pitch + (chance() - 0.5) * 0.08));
    if (chance() < 0.006) game.hit();
    if (chance() < 0.004) game.transform();
    if (chance() < 0.01) game.use();
    const was = player.form;
    step(dt);
    t += dt;
    if (was !== player.form) out.changes++;
    if (player.thrown && !player.thrown.counted) (player.thrown.counted = true), out.thrown++;
    out[player.form]++;
    const { x, z } = player.position, where = z < -11.4 ? (x < 10.8 ? "passage" : "control room") : x < 2.4 ? "gap" : x < 6.6 ? "start" : x < 10.6 ? "steam" : x < 12.4 ? "valve" : x < 17.4 ? "cell" : "power room";
    out.places[where] = (out.places[where] ?? 0) + 1;
    faults((what) => ((out.bad[what] = (out.bad[what] ?? 0) + 1), out.first.length < 6 && out.first.push([i, what, +x.toFixed(2), +z.toFixed(2)])));
    ride.look(dt, t);
    each?.(t, i);
  }
  still();
  return { ...out, stage_at_end: { shut: corridor.shut, steam: corridor.steamOn, gate: corridor.steel.up > 0, door: corridor.broken }, camera: ride.report };
}

// The hero runs back as soon as the first gate begins to fall: he has to be on the right side of it when it is down. Fresh page for each
export function runBack(form = "hero", late = 0.1, dt = 1 / 60) {
  goTo(0, form);
  place(3.6, -9.6, RIGHT);
  input.y = 1;
  let t = 0;
  while (!corridor.falling && t < 4) step(dt), (t += dt);
  for (let i = 0; i < late / dt; i++) step(dt);
  look.yaw = Math.PI / 2;
  let near = 99;
  for (t = 0; t < 2.5; t += dt) step(dt), (near = Math.min(near, player.position.x));
  still();
  return { form, late, shut: corridor.shut, nearest_x: +near.toFixed(2), gate_from_to: [2.7, 3.0], good: corridor.shut && near >= 3 + FORMS[form].radius - 0.02 };
}

// The wall is down, but he goes back into the first room, all over it: nothing of the corridor may happen there
export function goBack(form = "hero", seed = 1, steps = 6000) {
  goTo(0, form);
  place(0, -5, 0);
  const chance = dice(seed), out = { form, bad: [], tasks: {} };
  let farRight = -9;
  for (let i = 0; i < steps; i++) {
    if (chance() < 0.03) (input.x = chance() * 2 - 1), (input.y = chance() * 2 - 1);
    if (player.position.z < -6.9) (look.yaw = Math.PI), (input.x = 0), (input.y = 1); // away from the gap
    else if (i % 400 === 0) look.yaw = -Math.PI / 2 + (chance() - 0.5); // to the side where the corridor is, behind the wall
    if (chance() < 0.01) game.hit();
    if (chance() < 0.003) game.transform();
    step(1 / 60);
    farRight = Math.max(farRight, player.position.x);
    out.tasks[document.getElementById("task").textContent] = (out.tasks[document.getElementById("task").textContent] ?? 0) + 1;
    if (corridor.falling) return still(), out.bad.push(`the gate fell while he stood at ${player.position.x.toFixed(2)}, ${player.position.z.toFixed(2)}`), out;
  }
  still();
  return { ...out, farthest_right: +farRight.toFixed(2), room_stands: game.dress.scene.visible };
}

// The hero runs into the steam from both sides, straight and at an angle. Every time he has to land outside, on the side he came from
export function scalded(times = 40, seed = 2, dt = 1 / 60) {
  goTo(1, "hero");
  const chance = dice(seed), out = { times, thrown: 0, bad: [], back_m: [] };
  for (let n = 0; n < times; n++) {
    const left = n % 2 === 0, x = left ? 5.4 : 11.4, z = left ? -8.6 - chance() * 2.2 : -9.2 - chance() * 1.6, yaw = (left ? RIGHT : -RIGHT) + (chance() - 0.5);
    place(x, z, yaw);
    run(0.2, dt);
    input.y = 0.35 + 0.65 * chance();
    let t = 0;
    while (!player.thrown && t < 5) step(dt), (t += dt);
    still();
    if (!player.thrown) { out.bad.push([n, "was not thrown", +player.position.x.toFixed(2), +player.position.z.toFixed(2)]); continue; }
    out.thrown++;
    const from = player.position.x;
    for (t = 0; t < 1.5; t += dt) step(dt), faults((what) => out.bad.push([n, what]));
    out.back_m.push(Math.abs(player.position.x - from));
    if (left ? player.position.x > 6.6 : player.position.x < 10.6) out.bad.push([n, "lies in the steam", +player.position.x.toFixed(2)]);
    if (player.thrown) out.bad.push([n, "still in the air"]);
  }
  out.back_m = [Math.min(...out.back_m), Math.max(...out.back_m)].map((v) => +v.toFixed(2));
  return out;
}

// Both bodies turn the wheel of the steam, from many places. How far his wrists are from where they should be on the rim (metres), how much the
// body moves while he does it, and whether everything is let go afterwards. film: a Film that gets one picture every `every` pictures
export function valve(form = "haddad", { times = 12, seed = 5, dt = 1 / 60, film = null, every = 22, from = null } = {}) {
  goTo(1, form);
  const chance = dice(seed), out = { form, times, done: 0, seconds: [], off_m: { Left: 0, Right: 0 }, moved_m: 0, not_reached: [], bad: {} }, wrist = new THREE.Vector3();
  const note = (what) => (out.bad[what] = (out.bad[what] ?? 0) + 1);
  for (let n = 0; n < times; n++) {
    Object.assign(corridor, { steamOn: true, turned: 0, steam: 1 });
    corridor.valves.forEach((s) => (s.role = "valve"));
    const far = form === "hero" ? 0.75 : 1.5, x = from?.[0] ?? (form === "hero" ? 11.25 : 11) + (chance() - 0.5) * 0.8, z = from?.[1] ?? -8.35 - far - 0.4 * chance();
    place(x, z, from?.[2] ?? Math.PI + (chance() - 0.5) * 1.2);
    run(0.2, dt);
    document.getElementById("say").textContent = "";
    if (chance() < 0.5) game.hit();
    else game.use();
    if (!player.goes) {
      out.not_reached.push([+x.toFixed(2), +z.toFixed(2)]);
      continue;
    }
    const creature = game[form];
    let began = null, stood = null;
    for (let i = 0; i < 9 / dt && (player.goes || player.busy); i++) {
      step(dt);
      faults(note);
      const { busy } = player, { turning } = corridor;
      if (film && i % every === 0) film.shoot(`${busy ? busy.time.toFixed(2) : "-"}`);
      if (film?.side && i % every === 0) {
        const { visible } = corridor.cloud;
        corridor.cloud.visible = false;
        film.shoot("", ...film.side);
        corridor.cloud.visible = visible;
      }
      if (!busy || !turning) continue;
      began ??= i * dt;
      stood ??= player.position.clone();
      if (busy.time < 0.7 || busy.time > turning.how.pulls.at(-1)[1]) continue;
      out.moved_m = Math.max(out.moved_m, stood.distanceTo(player.position));
      for (const arm of creature.arms) out.off_m[arm.side] = Math.max(out.off_m[arm.side], +arm.hand.getWorldPosition(wrist).distanceTo(turning.hands[arm.side === "Left" ? 1 : 0]).toFixed(3));
    }
    out.seconds.push(+(began ?? -1).toFixed(2));
    run(0.4, dt);
    if (creature.hands || creature.bow > 0.02) note("he still holds it");
    if (form === "hero" ? /stuck/.test(told()) && corridor.steamOn : !corridor.steamOn) out.done++;
  }
  (out.moved_m = +out.moved_m.toFixed(3));
  return out;
}

// Blows of both bodies at the steel gate and the last door from many places: what does a blow do there?
export function knocks(times = 30, seed = 3, dt = 1 / 60) {
  goTo(1, "haddad");
  const chance = dice(seed), out = {};
  const at = (name, form, x, z, yaw, worked, again) => {
    become(form);
    const row = (out[`${form}: ${name}`] = { times, worked: 0, missed: [], says: {} });
    for (let n = 0; n < times; n++) {
      place(x + (chance() - 0.5) * 0.7, z - (chance() * 2 - 1) * (form === "hero" ? 0.3 : 0.12), yaw + (chance() - 0.5) * 0.7);
      run(0.15, dt);
      document.getElementById("say").textContent = "";
      const { x: fromX, z: fromZ } = player.position;
      game.hit();
      run(1.4, dt);
      if (worked()) row.worked++, again();
      else row.missed.push([+fromX.toFixed(2), +fromZ.toFixed(2)]);
      row.says[told()] = (row.says[told()] ?? 0) + 1;
    }
    row.missed = row.missed.slice(0, 6);
  };
  at("steel gate", "haddad", 10.9, -9.8, RIGHT, () => /Even he/.test(told()), () => {});
  at("steel gate", "hero", 11.9, -9.6, RIGHT, () => /No way/.test(told()), () => {});
  corridor.openGate(), run(4);
  at("last door", "hero", 16.8, -9.6, RIGHT, () => /too strong/.test(told()), () => {});
  become("haddad"), place(15.8, -9.6, RIGHT), run(0.2), game.hit(), run(1.4);
  out.last_door = corridor.broken;
  return out;
}

// How long the graphics card needs for one picture in the corridor, looking through the steam
export async function speed(pictures = 60, stage = 1, form = "haddad") {
  goTo(stage, form);
  const gl = game.renderer.getContext(), timer = gl.getExtension("EXT_disjoint_timer_query_webgl2"), list = [], moving = [];
  if (!timer) return "this browser does not say";
  for (let i = 0; i < pictures; i++) {
    const before = performance.now();
    step(1 / 60);
    moving.push(performance.now() - before);
    const query = gl.createQuery();
    gl.beginQuery(timer.TIME_ELAPSED_EXT, query);
    game.renderer.render(game.scene, game.camera);
    gl.endQuery(timer.TIME_ELAPSED_EXT);
    gl.flush();
    for (let n = 0; n < 200 && !gl.getQueryParameter(query, gl.QUERY_RESULT_AVAILABLE); n++) await new Promise((done) => setTimeout(done, 2));
    if (!gl.getParameter(timer.GPU_DISJOINT_EXT)) list.push(gl.getQueryParameter(query, gl.QUERY_RESULT) / 1e6);
  }
  const middle = (l) => +[...l].sort((a, b) => a - b)[Math.floor(l.length / 2)].toFixed(2), { width, height } = game.renderer.domElement, { triangles, calls } = game.renderer.info.render;
  return { stage, form, size: `${width}x${height}`, card_ms: middle(list), slowest_ms: +Math.max(...list).toFixed(1), moving_ms: middle(moving), triangles, draws: calls };
}
