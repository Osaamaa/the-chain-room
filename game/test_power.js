// Checks of the power room that play it by themselves. Not loaded by the game.
// In the console of http://localhost:8123/game/?power (a fresh page for each): (await import("./test_power.js")).rescue()
import * as THREE from "three";
import { blocks, dice, Film, gap, place as put, run, still } from "./test_room.js";

const game = window.game, { player, input, look, solids, grounds, blockers, hero, haddad, saeq, corridor, power, step, FORMS } = game;
const BODY = { hero, haddad, saeq }, inner = new THREE.Box3();
const told = () => document.getElementById("say").textContent, angle = (a) => Math.atan2(Math.sin(a), Math.cos(a));

function place(x, z, turn, y = 0) {
  put(x, z, turn);
  if (power.met) saeq.stop();
  Object.assign(player, { stun: 0, busy: null, thrown: null });
  hero.hands = null;
  player.position.y = y;
}

// Another body at once, without the light
export function become(form) {
  if (player.form === form) return;
  if (player.form !== "hero") game.swapBodies();
  if (form !== "hero") (player.choice = form), game.swapBodies();
}

// How far the room has come: 0 nothing, 1 to 3 so many generators are off, 4 the glass is broken, 5 he is in the watch, 6 the exit is open
export function goTo(stage, form = "hero") {
  become("haddad");
  place(24, -8, -Math.PI / 2), run(0.3);
  if (stage > 0) place(27.8, -12.4, 0), run(0.2), game.hit(), run(2.5);
  for (const i of [1, 2]) if (stage > i) power.shutDown(power.generators[i]), run(0.5);
  if (stage > 3) place(25.3, -9.6, -Math.PI / 2), run(0.3), game.hit(), run(3);
  if (stage > 4) (power.power = 1), power.keep(), run(0.2);
  if (stage > 5) become("saeq"), place(33, -10.2, -Math.PI / 2), run(0.2), game.hit(), run(4);
  const reached = power.exit.goal ? 6 : power.met ? 5 : power.mode === "fallen" ? 4 : power.off;
  if (reached !== stage) throw new Error(`stage ${reached}, not ${stage}`);
  become(form);
  place(24, -8, -Math.PI / 2);
  run(0.3);
}

// What must never happen
export function faults(note) {
  const form = FORMS[player.form], p = player.position, { off, met, exit } = power, body = BODY[player.form];
  if (![p.x, p.y, p.z, player.turn, game.zoom].every(Number.isFinite)) note("not a number");
  if (!grounds.some(({ min, max }) => p.x >= min.x && p.x <= max.x && p.z >= min.z && p.z <= max.z)) note("left the floor");
  for (const s of solids) if (!s.thin && blocks(s, p, form) && form.radius - gap(s, p) > 0.03) note(`${player.form} ${Math.round((form.radius - gap(s, p)) * 100)} cm inside ${s.object.name}`);
  const wall = blockers.find(({ box }) => inner.copy(box).expandByScalar(-0.17).containsPoint(game.camera.position));
  if (wall) note(`camera in ${wall.object.name}`);
  if (player.form === "haddad" && power.small(p)) note("Haddad behind the second generator");
  if (player.form === "haddad" && p.y > 0.5) note("Haddad on the platform");
  if (player.form === "saeq" && !met) note("Saeq before he is free");
  if (!exit.goal && p.x > 34.4) note("past the exit");
  if (power.mode === "drops" && off < 3) note("the glass broke too early");
  if (!player.thrown && !body.jump.stage && Math.abs(body.body.position.y - p.y) > 0.12) note("does not stand on the floor");
  if (Object.values(BODY).filter((c) => c.body.visible && c !== body).length > (met ? 0 : 1)) note("too many bodies");
}

// Pictures of the room from fixed places. views: [[what, eye, at, fov], ...]
export function look_at(views, columns = 3, wide = 420, high = 270) {
  const film = new Film(columns, wide, high);
  for (const [what, from, at, fov] of views) film.shoot(what, from, at, fov);
  film.show();
}

const RIGHT = -Math.PI / 2, BACK = 0; // towards the exit, towards the first generator
// Plays the room from its door to the exit with the stick and the buttons. order: the generators. careless: he does not wait for the water to go dark
export function rescue({ seed = 1, dt = 1 / 60, order = [0, 1, 2], careless = false, until: end = "out", each = null } = {}) {
  const chance = dice(seed), out = { log: [], bad: [], thrown: 0, numb: 0, fastest_eye: 0 };
  step(dt);
  let t = 0, last = told(), task = null, eye = game.eye.clone(), body = player.form;
  const note = (what) => out.log.push(`${t.toFixed(1)} s ${what}`), wrong = (what) => out.bad.length < 12 && out.bad.push(`${t.toFixed(1)} s ${what}`);
  const tick = () => {
    step(dt * game.wheel.pace), game.followWheel(dt);
    t += dt;
    if (told() !== last) note(`says: ${(last = told())}`);
    if (power.task !== task) note(`task: ${(task = power.task)}`);
    if (player.thrown && !player.thrown.counted) (player.thrown.counted = true), out.thrown++;
    if (player.stun > 1.1) out.numb++;
    if (body === player.form) out.fastest_eye = Math.max(out.fastest_eye, game.eye.distanceTo(eye) / dt);
    eye.copy(game.eye), (body = player.form);
    faults(wrong);
    each?.(t);
  };
  const wait = (seconds) => { still(); for (let i = 0; i < seconds / dt; i++) tick(); };
  const until = (done, most, what) => { for (let i = 0; i < most / dt; i++) { if (done()) return true; tick(); } wrong(`never: ${what}`); return false; };
  const eyes = (yaw) => Math.max(-4.5 * dt, Math.min(4.5 * dt, angle(yaw - look.yaw) * 0.16));
  const go = (x, z, near = 0.25, most = 12) => {
    for (let i = 0; i < most / dt; i++) {
      const dx = x - player.position.x, dz = z - player.position.z, way = Math.atan2(-dx, -dz);
      if (Math.hypot(dx, dz) < near) return still(), true;
      look.yaw += eyes(way);
      (input.x = 0), (input.y = Math.min(1, 0.2 + Math.hypot(dx, dz) * 0.7) * Math.max(0.15, Math.cos(angle(way - player.turn))));
      tick();
    }
    still();
    wrong(`${player.form} did not get to ${x}, ${z}, stands at ${player.position.x.toFixed(2)}, ${player.position.z.toFixed(2)}`);
    return false;
  };
  const calm = () => careless || until(() => power.off === 3 || power.beat < 0.35, 5, "calm water"); // the water has just gone dark
  const turn = (yaw, seconds = 0.6) => { for (let i = 0; i < seconds / dt; i++) (look.yaw += eyes(yaw)), tick(); };
  const change = (to) => {
    if (player.form === to) return;
    until(() => !player.stun && !player.thrown, 3, "free to change");
    if (to === "hero") game.transform();
    else game.pick(to), tick(); // also straight from one monster to the other
    if (!game.change.on) return wrong(`no change to ${to} at ${player.position.x.toFixed(2)}, ${player.position.z.toFixed(2)}: ${told()}`);
    until(() => player.form === to && !game.change.on, 4, `change to ${to}`);
    wait(0.3);
  };
  const some = (much) => (chance() - 0.5) * 2 * much, off = (i) => !power.generators[i].on;

  const jobs = [
    () => { // the cover: only Haddad
      change("haddad");
      calm(), go(26 + some(0.2), -13 + some(0.1), 0.3);
      go(27 + some(0.2), -12.75, 0.2), turn(BACK);
      for (let n = 0; n < 4 && !off(0); n++) game.hit(), wait(1.8);
      if (!off(0)) wrong("the cover stands");
      calm(), go(23.5, -9.6, 0.3);
    },
    () => { // the gap: only the hero
      change("hero");
      calm(), go(21.4, -7, 0.4), go(21.8, -4.6, 0.4), go(22.6, -4.15, 0.2), go(24.6 + some(0.2), -4.05, 0.15);
      if (power.offer()?.kind !== "lever") wrong(`no offer at the second lever, he stands at ${player.position.x.toFixed(2)}, ${player.position.z.toFixed(2)}`);
      if (seed % 2) game.transform(), wait(0.1), player.form !== "hero" || game.change.on ? wrong("changed in the gap") : 0;
      game.use();
      until(() => off(1), 3, "the second generator stops"), wait(0.8);
      go(22.4, -4.15), go(21.6, -5, 0.4), calm(), go(23.3, -9.6, 0.3);
    },
    () => { // the platform: only the hero can jump up there
      change("hero");
      calm(), go(25.9, -12.8, 0.4), calm(), go(30.4, -12.4, 0.3);
      for (let n = 0; n < 4 && player.position.y < 0.7; n++) go(30.75, -12.55, 0.2), turn(BACK), (input.y = 1), game.jump(), until(() => hero.jump.flies, 1, "off the floor"), until(() => !hero.jump.on, 2, "down again"), still(), wait(0.2);
      if (Math.abs(player.position.y - 0.8) > 0.05) wrong(`not on the case, ${player.position.y.toFixed(2)} high`);
      for (let n = 0; n < 4 && player.position.y < 1.3; n++) turn(RIGHT), (input.y = 1), game.jump(), until(() => hero.jump.flies, 1, "off the case"), until(() => !hero.jump.on, 2, "down again"), still(), wait(0.2);
      if (Math.abs(player.position.y - 1.4) > 0.05) return wrong(`not on the platform, ${player.position.y.toFixed(2)} high`);
      go(32.7 + some(0.15), -13.85, 0.15);
      if (power.offer()?.kind !== "lever") wrong("no offer at the third lever");
      game.use();
      until(() => off(2), 3, "the third generator stops"), wait(0.8);
      calm(), go(31.6, -12.3, 0.4), wait(0.5), calm(), go(26, -12.9, 0.4), calm(), go(23.5, -9.6, 0.3);
    },
  ];
  go(20.8, -9.6), wait(0.5), go(23.4, -9.6, 0.3);
  for (const i of order) jobs[i]();
  if (power.mode !== "dark") return wrong(`not dark but ${power.mode}`), { ...out, seconds: +t.toFixed(1) };
  if (end === "dark") return out;
  change("haddad");
  const side = chance() * 6.28, x = 27.8 + 2.7 * Math.sin(side), z = -9.6 + 2.7 * Math.cos(side);
  if (x < 27) go(x, z, 0.3);
  else go(25.2, -9.6 + some(0.5), 0.3);
  turn(Math.atan2(player.position.x - 27.8, player.position.z + 9.6));
  for (let n = 0; n < 3 && power.mode === "dark"; n++) game.hit(), wait(1.6);
  until(() => power.mode === "fallen", 2, "he falls out");
  wait(0.5);
  change("hero");
  go(power.home.x + 1.1 * Math.sign(player.position.x - power.home.x || 1), power.home.z, 0.4, 5);
  if (power.offer()?.kind !== "give") wrong("no offer at the monster");
  game.use();
  until(() => power.met, 8, "he is in the watch");
  // Two monsters now: the wheel comes out by itself and offers both, and the keys bring it back. Early: he presses E at once, as people do
  const { wheel } = game, both = (when) => {
    const names = wheel.shown.map((one) => one.name).join(" ");
    if (!wheel.on || names !== "haddad saeq") wrong(`${when}: the wheel ${wheel.on ? `offers ${names}` : "is not out"}`);
  };
  const press = (code) => { for (const kind of ["keydown", "keyup"]) dispatchEvent(new KeyboardEvent(kind, { code, bubbles: true })); };
  if (seed % 2) press("KeyE");
  until(() => wheel.on, 3, "the wheel comes out by itself");
  wait(0.5), both("a new monster");
  wheel.take("haddad");
  until(() => player.form === "haddad" && !game.change.on, 5, "Haddad out of the wheel");
  wait(0.4);
  for (const code of ["KeyQ", "KeyE"]) press(code), wait(0.5), both(code), press(code), wait(0.5), wheel.on ? wrong(`${code} does not close it`) : 0;
  press("KeyE"), wait(0.5), both("before Saeq"), wheel.take("saeq");
  until(() => player.form === "saeq" && !game.change.on, 5, "Saeq out of the wheel");
  wait(0.3);
  go(31.5, -11, 0.4), go(32.6, -10.2 + some(0.5), 0.3);
  turn(RIGHT);
  for (let n = 0; n < 3 && !power.exit.goal; n++) game.hit(), wait(1);
  until(() => power.exit.up >= power.exit.high, 5, "the exit opens");
  go(33.6, -7.9), go(36.3, -7.9);
  wait(3);
  if (!power.done) wrong("not done");
  out.fastest_eye = +out.fastest_eye.toFixed(1);
  return { ...out, seconds: +t.toFixed(1) };
}

// Random walking, jumps, blows, changes and Use from one stage of the room on. Nothing of faults() may ever happen
export function wander(steps = 6000, seed = 1, stage = 0, form = "hero") {
  goTo(stage, form);
  const chance = dice(seed), out = { bad: {}, first: [], thrown: 0, numb: 0, jumps: 0, changes: 0, up: 0, time: {}, fastest_eye: 0 }, eye = game.eye.clone();
  let spin = 0, wants = 0;
  for (let i = 0; i < steps; i++) {
    const dt = chance() < 0.1 ? 0.05 : 1 / 60, was = player.form;
    if (chance() < 0.02) (input.x = (chance() * 2 - 1) * 0.6), (input.y = chance() * 1.6 - 0.5);
    if (chance() < 0.02) wants = (chance() - 0.5) * 6;
    if (chance() < 0.03) wants = 0;
    spin += (wants - spin) * 0.2;
    look.yaw += spin * dt;
    look.pitch = Math.max(-1.1, Math.min(0.55, look.pitch + (chance() - 0.5) * 0.08));
    if (chance() < 0.006) game.hit();
    if (chance() < 0.005) game.transform();
    if (chance() < 0.005) game.pick(chance() < 0.5 ? "haddad" : "saeq");
    if (chance() < 0.004) game.openWatch(); // and with the wheel, while everything goes on slowly
    if (game.wheel.on && chance() < 0.05) chance() < 0.3 ? game.wheel.close() : game.wheel.take(["hero", "haddad", "saeq"][Math.floor(chance() * 3)]);
    if (chance() < 0.01) game.use();
    if (chance() < 0.012) game.jump(), out.jumps++;
    step(dt * game.wheel.pace), game.followWheel(dt);
    if (was !== player.form) out.changes++;
    else out.fastest_eye = Math.max(out.fastest_eye, game.eye.distanceTo(eye) / dt);
    eye.copy(game.eye);
    if (player.thrown && !player.thrown.counted) (player.thrown.counted = true), out.thrown++;
    if (player.stun > 1.1) out.numb++;
    if (player.position.y > 0.5) out.up++;
    out.time[player.form] = (out.time[player.form] ?? 0) + 1;
    faults((what) => ((out.bad[what] = (out.bad[what] ?? 0) + 1), out.first.length < 6 && out.first.push([i, what, +player.position.x.toFixed(2), +player.position.y.toFixed(2), +player.position.z.toFixed(2)])));
  }
  game.wheel.close(), game.followWheel(1);
  still();
  return { ...out, fastest_eye: +out.fastest_eye.toFixed(1), at_end: { off: power.off, mode: power.mode, exit: power.exit.goal > 0 } };
}

// How long the graphics card needs for one picture: from the door over the whole room, with the water live, and in the dark
export async function speed(pictures = 40) {
  const gl = game.renderer.getContext(), timer = gl.getExtension("EXT_disjoint_timer_query_webgl2"), out = {};
  if (!timer) return "this browser does not say";
  const middle = (l) => +[...l].sort((a, b) => a - b)[Math.floor(l.length / 2)].toFixed(1);
  const measure = async (what) => {
    const card = [], moving = [];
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
      if (!gl.getParameter(timer.GPU_DISJOINT_EXT)) card.push(gl.getQueryParameter(query, gl.QUERY_RESULT) / 1e6);
    }
    out[what] = { card_ms: middle(card), moving_ms: middle(moving), triangles: game.renderer.info.render.triangles, draws: game.renderer.info.render.calls };
  };
  const { width, height } = game.renderer.domElement;
  out.size = `${width}x${height}`;
  place(16, -9.6, RIGHT), run(0.5), await measure("corridor, looking into the room");
  place(21.3, -9.6, RIGHT), run(1), (power.beat = 3.2), await measure("room, live water");
  place(33, -5, Math.PI / 2 + 0.5), run(1), (power.beat = 3.2), await measure("room, looking back");
  return out;
}
