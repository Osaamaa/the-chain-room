// Checks of the chain room that play the game by themselves. Not loaded by the game.
// In the console of http://localhost:8123/game/ (a fresh page for each): (await import("./test_room.js")).blows()
import * as THREE from "three";

const game = window.game;
const { player, input, look, solids, grounds, blockers, hero, haddad, captive, step, FORMS } = game;
const BODY = { hero, haddad, saeq: game.saeq };
const STEP_UP = 0.4;
game.renderer.setAnimationLoop(null); // only the test moves the game

export function dice(seed) { // the same row of random numbers every time
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export const gap = (s, p) => (s.round ? Math.hypot(p.x - s.centre.x, p.z - s.centre.z) - s.radius : Math.hypot(Math.max(s.box.min.x - p.x, 0, p.x - s.box.max.x), Math.max(s.box.min.z - p.z, 0, p.z - s.box.max.z)));
// Whether something stands in the way of a body at this height, by the rules of the game: the hero bends down under a chain
export const blocks = (s, p, form) => s.box.max.y > p.y + STEP_UP && s.box.min.y < p.y + ((s.thin && form.ducks) || form.height);
// Whether a body stands lower or higher than the floor it is on, away from every edge. Around a jump his knees are bent
const sinks = ({ body, jump }, p) => Math.abs(Math.hypot(p.x, p.z) - 2.83) > 1.5 && !player.thrown && !jump.stage && Math.abs(body.position.y - p.y) > 0.12;
const v = new THREE.Vector3();
export const become = (form) => {
  game.captive.skip();
  if (form === "saeq") (game.power.met = true), (player.choice = "saeq");
  if (player.form !== form) game.swapBodies();
}; // at once, without the puzzle and the light
export const run = (seconds, dt = 1 / 60) => { for (let t = 0; t < seconds; t += dt) step(dt); };
export const still = () => (input.x = input.y = 0);
export function place(x, z, turn) {
  game.change.stop();
  hero.stop();
  haddad.stop();
  if (game.power.met) game.saeq.stop();
  Object.assign(player, { turn, spin: 0, aim: turn, goal: null });
  player.velocity.set(0, 0, 0);
  player.position.set(x, 0, z);
  look.yaw = turn;
}

// Walk, look, hit, jump, use and transform at random. Nobody may leave the room, stand inside something, or see through a wall.
// free: false = he is still in his chains at the start, true = he is already in the watch
export function randomWalk(steps = 15000, seed = 1, free = false) {
  if (free) game.captive.skip();
  const chance = dice(seed), bad = { left: 0, inside: 0, chain: 0, sunk: 0, camera: 0, notANumber: 0 }, worst = { inside: 0 }, first = [], seen = { hero: 0, haddad: 0, blows: 0, jumps: 0, changes: 0, knocks: 0, stepsWithWall: 0, stepsOutside: 0 };
  const wall = solids.find((s) => s.object.name === "cracked_wall");
  for (let i = 0; i < steps; i++) {
    if (chance() < 0.02) (input.x = chance() * 2 - 1), (input.y = chance() * 2 - 1);
    if (chance() < 0.004) still();
    look.yaw += (chance() - 0.5) * 0.12;
    look.pitch = Math.max(-1.1, Math.min(0.55, look.pitch + (chance() - 0.5) * 0.05));
    if (chance() < 0.01) game.hit(), seen.blows++;
    if (chance() < 0.01) game.jump(), seen.jumps++;
    if (chance() < 0.004) game.transform(), seen.changes++;
    if (chance() < 0.01) game.use();
    if (player.thrown && !player.thrown.seen) (player.thrown.seen = true), seen.knocks++;
    step(chance() < 0.1 ? 0.05 : 1 / 60);
    seen[player.form]++;
    if (solids.includes(wall)) seen.stepsWithWall++;
    if (player.position.z < -7.5) seen.stepsOutside++;
    const form = FORMS[player.form], p = player.position, note = (kind) => (bad[kind]++, first.length < 5 && first.push([i, kind, player.form, +p.x.toFixed(2), +p.z.toFixed(2)]));
    if (![p.x, p.y, p.z, player.turn].every(Number.isFinite)) note("notANumber");
    if (sinks(BODY[player.form], p) || (captive.mode === "chained" && sinks(haddad, captive.beast.position))) note("sunk");
    if (p.y < -0.01 || !grounds.some(({ min, max }) => p.x >= min.x && p.x <= max.x && p.z >= min.z && p.z <= max.z)) note("left");
    for (const s of solids) {
      if (!blocks(s, p, form)) continue;
      const deep = (s.thin ? form.slim : form.radius) - gap(s, p), most = s.thin ? 0.15 : 0.03; // a chain moves by itself and gives way
      if (s.thin) worst.chain = Math.max(worst.chain ?? 0, deep);
      else worst.inside = Math.max(worst.inside, deep);
      if (deep > most) note(s.thin ? "chain" : "inside");
    }
    if (blockers.some((b) => b.object.visible && new THREE.Box3().copy(b.box).expandByScalar(-0.17).containsPoint(game.camera.position))) note("camera");
  }
  still();
  return { steps, seen, bad, first, worstInside_cm: +(worst.inside * 100).toFixed(1), worstInChain_cm: +((worst.chain ?? 0) * 100).toFixed(1), puzzle: `${game.captive.mode}, key ${game.captive.key.state}` };
}

// Takes the top crate off one pile, so that he can get onto the one below. Gives back that one
export function lowPile() {
  const top = solids.find((s) => s.role === "crate" && s.box.min.y > 0.1);
  solids.splice(solids.indexOf(top), 1);
  const i = blockers.findIndex((b) => b.object === top.object);
  if (i >= 0) blockers.splice(i, 1);
  top.object.visible = false;
  return solids.find((s) => s.role === "crate" && gap(s, top.box.getCenter(v)) < 0.1);
}

// Jumps at the crates from all sides and distances, then on in any direction until he is down again. Nobody may end up inside a crate,
// hang in the air or get stuck. In one pile the top crate is gone, the other one is still too high for him. on: how often he landed on one. deep: how far the middle of his body was too close to something
export function jumps(form = "hero", times = 60, seed = 3, dt = 1 / 60) {
  become(form);
  const chance = dice(seed), creature = BODY[form], limit = FORMS[form], p = player.position, out = { form, times, jumped: 0, on: 0, onTwo: 0, notDown: 0, stuck: 0, deep_cm: 0, floats_cm: 0, highest_m: 0, seconds_in_air: 0, bad: [] };
  lowPile();
  const all = solids.filter((s) => s.role === "crate" && s.box.min.y < 0.1).flatMap((s) => (solids.some((o) => o !== s && o.role === "crate" && gap(o, s.box.getCenter(v)) < 0.1) ? [s] : [s, s, s])), look1 = (n) => {
    out.highest_m = Math.max(out.highest_m, p.y);
    for (const s of solids) if (!s.thin && blocks(s, p, limit)) {
      const deep = limit.radius - gap(s, p);
      if (deep > 0.03 && out.bad.length < 6) out.bad.push([n, s.object.name, Math.round(deep * 100), +p.y.toFixed(2), creature.jump.stage]);
      out.deep_cm = Math.max(out.deep_cm, deep * 100);
    }
  };
  for (let n = 0; n < times; n++) {
    const crate = all[n % all.length], cx = (crate.box.min.x + crate.box.max.x) / 2, cz = (crate.box.min.z + crate.box.max.z) / 2;
    let x, z, a, tries = 0;
    do { a = chance() * Math.PI * 2; const far = limit.radius + 1.2 + chance() * 1.2; (x = cx + Math.sin(a) * far), (z = cz + Math.cos(a) * far); }
    while (++tries < 200 && (Math.abs(x) > 5.4 - limit.radius || Math.abs(z) > 7.4 - limit.radius || solids.some((s) => gap(s, { x, z }) < limit.radius + 0.05)));
    if (tries >= 200) continue;
    place(x, z, a);
    still(), run(0.3, dt);
    const at = 0.15 + chance() * 0.45, go = chance() * 1.6 + 0.4, turn = (chance() - 0.5) * 4;
    let asked = false, landed = false, flew = 0;
    for (let t = 0; t < 4; t += dt) {
      input.y = t < at + go || t > 2 ? 1 : 0;
      if (t > 2) look.yaw += turn * dt;
      if (!asked && t > at) (asked = true), game.jump();
      step(dt);
      if (creature.jump.flies) flew += dt;
      if (asked && !creature.jump.stage && p.y > 0.6) landed = true;
      if (landed && p.y > 1.4) landed = 2;
      look1(n);
    }
    still(), run(1.2, dt);
    const under = [0, 0.15, ...solids.filter((s) => s.role === "crate" && gap(s, p) < 0.01).map((s) => s.box.max.y)];
    if (creature.jump.stage || !under.some((y) => Math.abs(y - p.y) < 0.02)) out.notDown++, out.bad.push([n, "not down", +p.y.toFixed(2)]);
    out.floats_cm = Math.max(out.floats_cm, Math.abs(Math.hypot(p.x, p.z) - 2.83) > 1 ? Math.abs(creature.body.position.y - p.y) * 100 : 0);
    if (flew) out.jumped++;
    if (landed) out.on++;
    if (landed === 2) out.onTwo++;
    out.seconds_in_air = Math.max(out.seconds_in_air, flew);
    const from = p.clone(); let moved = 0; // can he still walk away?
    for (const way of [0, 1.6, 3.1, 4.7]) { look.yaw = way, (input.y = 1), run(0.7, dt), (moved = Math.max(moved, p.distanceTo(from))); }
    still();
    if (moved < 0.4) out.stuck++, out.bad.push([n, "stuck", +p.x.toFixed(2), +p.y.toFixed(2), +p.z.toFixed(2)]);
  }
  for (const k of ["deep_cm", "floats_cm", "highest_m", "seconds_in_air"]) out[k] = +out[k].toFixed(2);
  return out;
}

// Blows at the cracked wall from many places. The wall has to fall at the moment the fist is on it, not before and not after.
export function blows(times = 60, seed = 3, dt = 1 / 60) {
  become("haddad");
  const chance = dice(seed), wall = solids.find((s) => s.object.name === "cracked_wall"), blocker = blockers.find((b) => b.object === wall.object);
  const face = wall.box.max.z, landed = [], missed = [], early = [];
  for (let n = 0; n < times; n++) {
    const far = FORMS.haddad.radius + chance() * 0.8, x = wall.box.min.x + 1 + chance() * (wall.box.max.x - wall.box.min.x - 2);
    place(x, face + far, (chance() - 0.5) * 1.2);
    run(0.1, dt);
    game.hit();
    let t = 0, before = null;
    while (t < 1.4 && solids.includes(wall)) {
      before = haddad.fist.getWorldPosition(new THREE.Vector3());
      step(dt);
      t += dt;
    }
    if (solids.includes(wall)) missed.push(+far.toFixed(2));
    else {
      const fist = haddad.fist.getWorldPosition(new THREE.Vector3());
      landed.push({ far, t: haddad.hit.time, gap: fist.z - face, high: fist.y });
      solids.push(wall);
      blockers.push(blocker);
      wall.object.visible = true;
    }
    run(1.6, dt);
  }
  const range = (k) => [Math.min(...landed.map((l) => l[k])), Math.max(...landed.map((l) => l[k]))].map((v) => +v.toFixed(3));
  return { times, landed: landed.length, missed_at_m: missed.sort(), clip_time_s: range("t"), fist_before_wall_m: range("gap"), height_m: range("high"), farthest_that_landed: +Math.max(...landed.map((l) => l.far)).toFixed(2) };
}

// Blows at the piles of crates: one blow, one crate, the top one first
export function crates(form = "haddad", times = 40, seed = 4, dt = 1 / 60) {
  become(form);
  const chance = dice(seed), all = solids.filter((s) => s.role === "crate"), lowest = all.filter((s) => s.box.min.y < 0.1), p = new THREE.Vector3(), out = { form, fist_height_m: [], fist_into_crate_m: [], times: 0, broke: 0, wrongOne: 0, moreThanOne: 0, missed: [] };
  for (let n = 0; n < times; n++) {
    for (const s of all) if (!solids.includes(s)) solids.push(s), (s.object.visible = true);
    const low = lowest[n % lowest.length], middle = (low.box.min.x + low.box.max.x) / 2, far = FORMS[form].radius + chance() * 0.5;
    place(middle + (chance() - 0.5) * 0.6, low.box.max.z + far, (chance() - 0.5) * 0.6);
    for (let blow = 0; blow < 2; blow++) {
      const pile = solids.filter((s) => s.role === "crate"), top = pile.filter((s) => s.box.max.y > 1.2);
      run(0.1, dt);
      game.hit();
      let fist = null;
      for (let t = 0; t < 1.7; t += dt) {
        const count = solids.length;
        step(dt);
        if (solids.length < count) fist = BODY[form].fist.getWorldPosition(p).clone();
      }
      const gone = pile.filter((s) => !solids.includes(s));
      out.times++;
      if (gone.length > 1) out.moreThanOne++;
      if (!gone.length) out.missed.push([blow ? "low" : "top", +far.toFixed(2)]);
      else out.broke++, out.fist_height_m.push(fist.y - gone[0].box.min.y), out.fist_into_crate_m.push(gone[0].box.max.z - fist.z);
      if (gone.some((g) => g.box.max.y < 1.2 && top.some((s) => s.box.min.x < g.box.max.x && s.box.max.x > g.box.min.x))) out.wrongOne++;
    }
  }
  for (const k of ["fist_height_m", "fist_into_crate_m"]) out[k] = [Math.min(...out[k]), Math.max(...out[k])].map((v) => +v.toFixed(2)); // from the bottom and from the front of the crate
  return out;
}

// The hero at the cracked wall: it stays, he hears why, and his hand does not go into it
export function tooStrong(times = 20, seed = 8) {
  become("hero");
  const chance = dice(seed), wall = solids.find((s) => s.object.name === "cracked_wall"), face = wall.box.max.z, p = new THREE.Vector3();
  let deepest = -9, told = 0;
  for (let n = 0; n < times; n++) {
    place(wall.box.min.x + 0.6 + chance() * (wall.box.max.x - wall.box.min.x - 1.2), face + 0.3 + chance() * 0.7, (chance() - 0.5) * 0.6);
    document.getElementById("say").textContent = "";
    run(0.1);
    game.hit();
    for (let i = 0; i < 80; i++) step(1 / 60), (deepest = Math.max(deepest, face - hero.fist.getWorldPosition(p).z));
    told += /too strong/.test(document.getElementById("say").textContent);
  }
  return { times, told, wall_stands: solids.includes(wall), deepest_m: +deepest.toFixed(3) };
}

// Both feet while he walks a straight line: how far the ball of the foot moves while it carries him. push: how far the touch stick is pushed
export function feet(form = "haddad", push = 1, seconds = 6) {
  become(form);
  const body = BODY[form];
  place(3.6, 6, 0);
  Object.assign(input, { x: 0, y: push });
  run(1.2);
  const out = {}, dt = 1 / 120, feet = ["Left", "Right"].map((side) => ({ side, bone: body.body.getObjectByName(`mixamorig${side}ToeBase`), way: [] }));
  const from = player.position.z;
  let t = 0;
  for (; t < seconds && player.position.z > -3; t += dt) {
    step(dt);
    for (const f of feet) f.way.push(f.bone.getWorldPosition(new THREE.Vector3()));
  }
  for (const { side, way } of feet) {
    const low = Math.min(...way.map((p) => p.y)), slides = [];
    let start = null, last = null;
    for (const p of way) {
      if (p.y < low + 0.004) (start ??= p), (last = p);
      else if (start) slides.push(Math.hypot(last.x - start.x, last.z - start.z) * 1000), (start = null);
    }
    out[side] = { steps: slides.length, worst_mm: +Math.max(...slides.slice(1)).toFixed(1), middle_mm: +slides.slice(1).sort((a, b) => a - b)[(slides.length - 1) >> 1]?.toFixed(1) }; // the first one began before the count
  }
  still();
  return { speed: +((from - player.position.z) / t).toFixed(2), clipPlaysAt: +body.walk.timeScale.toFixed(2), ofRun: +(body.run ? body.run.getEffectiveWeight() : 0).toFixed(2), ...out };
}

// How far hands, feet and head go into the side walls during a long walk along them
export function arms(form = "haddad", steps = 6000, seed = 5) {
  become(form);
  const chance = dice(seed), bones = [], deep = {}, p = new THREE.Vector3();
  BODY[form].body.traverse((o) => o.isBone && /(Hand|Head|ToeBase|ForeArm)$|(Index|Middle|Pinky|Thumb)3$/.test(o.name) && bones.push(o));
  place(0, 5, 0);
  let over = 0;
  for (let i = 0; i < steps; i++) {
    if (chance() < 0.02) (input.x = chance() * 2 - 1), (input.y = chance() * 2 - 1);
    look.yaw += (chance() - 0.5) * 0.1;
    step(1 / 30);
    let most = 0;
    for (const b of bones) {
      b.getWorldPosition(p);
      const d = Math.max(Math.abs(p.x) - 5.5, p.z - 7.5, player.position.z > -7 ? -7.5 - p.z : 0);
      most = Math.max(most, d);
      if (d > (deep[b.name] ?? 0)) deep[b.name] = +d.toFixed(2);
    }
    if (most > 0.05) over++;
  }
  still();
  return { form, steps, share_of_time_over_5cm: +(over / steps).toFixed(3), deepest_m: deep };
}

// Blows at a wall that does not break: how deep the fist gets before the arm comes back
export function thuds(form = "haddad", times = 30, seed = 6) {
  become(form);
  const chance = dice(seed), before = solids.length, deep = [], p = new THREE.Vector3();
  for (let n = 0; n < times; n++) {
    place(5.5 - FORMS[form].radius - chance() * 0.5, -3 + chance() * 6, -Math.PI / 2 + (chance() - 0.5) * 0.6);
    run(0.1);
    game.hit();
    let most = -9;
    for (let i = 0; i < 100; i++) {
      step(1 / 60);
      most = Math.max(most, BODY[form].fist.getWorldPosition(p).x - 5.5);
    }
    deep.push(most);
  }
  return { form, times, broke: before - solids.length, deepest_m: +Math.max(...deep).toFixed(3) };
}

// How long one picture takes, drawn to the end
export function speed(form = "haddad", pictures = 60) {
  become(form);
  const gl = game.renderer.getContext(), pixel = new Uint8Array(4);
  const one = () => { step(1 / 60); game.renderer.render(game.scene, game.camera); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel); };
  for (let i = 0; i < 10; i++) one();
  let from = performance.now();
  for (let i = 0; i < pictures; i++) one();
  const all = (performance.now() - from) / pictures;
  from = performance.now();
  for (let i = 0; i < 300; i++) step(1 / 60);
  return { form, ms_a_picture: +all.toFixed(1), ms_of_that_moving: +((performance.now() - from) / 300).toFixed(2), canvas: [game.renderer.domElement.width, game.renderer.domElement.height], triangles: game.renderer.info.render.triangles };
}

// The room from the place the reference picture was seen from (scripts/19_fit_room_camera.mjs), as a JPG
export function likeThePicture(width = 836, hide = true) {
  const { renderer, scene, camera, bodies } = game;
  const eye = new THREE.PerspectiveCamera((2 * Math.atan(941 / 2 / 1313.3) * 180) / Math.PI, 1672 / 941, 3.1, 60);
  eye.position.set(0, 1.722, 10.46);
  eye.rotation.x = -0.025;
  eye.setViewOffset(1672, 941, 836 - 854.7, 0, 1672, 941);
  const size = renderer.getSize(new THREE.Vector2()), was = [bodies.hero.visible, bodies.haddad.visible];
  if (hide) bodies.hero.visible = bodies.haddad.visible = false;
  renderer.setSize(width, Math.round((width * 941) / 1672), false);
  eye.updateMatrixWorld();
  game.dress.halo.quaternion.copy(eye.quaternion);
  renderer.render(scene, eye);
  const picture = renderer.domElement.toDataURL("image/jpeg", 0.92);
  renderer.setSize(size.x, size.y, false);
  [bodies.hero.visible, bodies.haddad.visible] = was;
  renderer.render(scene, camera);
  return picture;
}

// Up onto the platform, over it and down again, from many sides: how deep the legs go into it, how much a planted foot slides,
// whether he floats, and how suddenly he moves. Measured on the real skin of the legs, not on the bones.
export function stepsUp(form = "hero", times = 8, seed = 9, push = 1, dt = 1 / 60) {
  become(form);
  const creature = BODY[form], chance = dice(seed), solid = solids.find((s) => s.object.name === "platform"), { centre, radius } = solid, top = solid.box.max.y;
  const skin = [], p = new THREE.Vector3(), legs = /(UpLeg|Leg|Foot|ToeBase|Toe_End)$/;
  creature.body.traverse((o) => {
    if (!o.isSkinnedMesh) return;
    const { skinIndex, skinWeight, position } = o.geometry.attributes, mine = o.skeleton.bones.map((b) => (legs.test(b.name) ? (b.name.includes("Left") ? 1 : 2) : 0)), foot = o.skeleton.bones.map((b) => /(Foot|ToeBase|Toe_End)$/.test(b.name));
    for (let i = 0; i < position.count; i += form === "hero" ? 1 : 2) {
      let side = 0, most = 0, isFoot = false;
      for (let k = 0; k < 4; k++) if (skinWeight.getComponent(i, k) > most) (most = skinWeight.getComponent(i, k)), (side = mine[skinIndex.getComponent(i, k)]), (isFoot = foot[skinIndex.getComponent(i, k)]);
      if (side) skin.push({ o, i, side, isFoot });
    }
  });
  const out = { form, speed: push, crossings: 0, inside_cm: 0, inside_share: 0, floor_cm: 0, floats_cm: 0, slide_mm: 0, rise_m_s: 0, knee_jump_deg: 0, seconds_across: 0 }, deep = [], slides = [], floats = [], rises = [], knees = [], worst = [], jumps = [];
  let frames = 0, dirty = 0, highest = null;
  for (let n = 0; n < times; n++) {
    const a = chance() * Math.PI * 2, miss = (chance() - 0.5) * 2.4, far = radius + 1.5 + FORMS[form].speed * 0.12;
    const way = { x: -Math.sin(a), z: -Math.cos(a) }, side = { x: way.z, z: -way.x };
    let x = centre.x - way.x * far + side.x * miss, z = centre.z - way.z * far + side.z * miss;
    if (Math.abs(x) > 5.5 - FORMS[form].radius || Math.abs(z) > 7.5 - FORMS[form].radius) { n--; continue; }
    place(x, z, a);
    Object.assign(input, { x: 0, y: push });
    let was = null, hipWas = null, t = 0;
    const kneeWas = [null, null], bones = ["Left", "Right"].map((s) => creature.body.getObjectByName(`mixamorig${s}Leg`)), hold = [null, null];
    for (; t < 9 && Math.hypot(player.position.x - x, player.position.z - z) < 2 * far; t += dt) {
      step(dt);
      const d0 = Math.hypot(player.position.x - centre.x, player.position.z - centre.z) - radius;
      if (Math.abs(player.position.x) > 5.4 - FORMS[form].radius || Math.abs(player.position.z) > 7.4 - FORMS[form].radius) break;
      creature.body.updateMatrixWorld(true);
      if (was !== null) rises.push(Math.abs(creature.body.position.y - was) / dt);
      if (was !== null && rises.at(-1) > 5) out.leaps = (out.leaps ?? 0) + 1, out.leap_at = [form, n, +t.toFixed(2), +player.position.x.toFixed(2), +player.position.z.toFixed(2), +was.toFixed(2), +creature.body.position.y.toFixed(2)];
      was = creature.body.position.y;
      bones.forEach((b, k) => {
        const q = b.quaternion.clone();
        if (kneeWas[k]) knees.push((q.angleTo(kneeWas[k]) * 180) / Math.PI);
        kneeWas[k] = q;
      });
      if (Math.abs(d0) > 1) { hold.fill(null); continue; }
      frames++;
      let most = 0;
      const lowest = [null, null];
      for (const { o, i, side: s, isFoot } of skin) {
        o.getVertexPosition(i, p).applyMatrix4(o.matrixWorld);
        const d = Math.hypot(p.x - centre.x, p.z - centre.z) - radius;
        if (d < 0 && p.y < top) most = Math.max(most, Math.min(-d, top - p.y));
        out.floor_cm = Math.max(out.floor_cm, -p.y * 100);
        const over = p.y - (d < 0 && p.y > top - 0.1 ? top : 0);
        if (isFoot && (!lowest[s - 1] || over < lowest[s - 1].over)) lowest[s - 1] = { over, x: p.x, z: p.z, key: o.uuid + i };
      }
      deep.push(most);
      const story = () => [n, +t.toFixed(2), +d0.toFixed(2), +creature.body.position.y.toFixed(2), ...creature.feet.both.map((f) => `${f.mode} u${f.u?.toFixed(2)} ${f.from.y.toFixed(2)}>${f.to.toFixed(2)} y${f.at.y.toFixed(2)} d${(Math.hypot(f.at.x - centre.x, f.at.z - centre.z) - radius).toFixed(2)} late${f.late.length().toFixed(2)}${f.choice?.thin ? " chain" : ""} r${(f.target.distanceTo(f.hip) / f.long).toFixed(2)}`)].join(" ");
      if (most > 0.02) dirty++, worst.push([+(most * 100).toFixed(1), story()]);
      const jump = Math.max(...knees.slice(-2));
      if (jump > 25) jumps.push([+jump.toFixed(0), story()]);
      floats.push(Math.max(0, Math.min(lowest[0].over, lowest[1].over)));
      if (floats.at(-1) > 0.12 && floats.at(-1) > (highest?.[0] ?? 0)) highest = [+floats.at(-1).toFixed(2), story()];
      lowest.forEach((l, k) => {
        if (l.over < 0.012 && hold[k]?.key === l.key) slides.push(Math.hypot(l.x - hold[k].x, l.z - hold[k].z) * 1000);
        hold[k] = l.over < 0.012 ? l : null;
      });
    }
    out.crossings++;
    out.seconds_across += t / times;
  }
  still();
  const top99 = (list, k = 1, share = 0.99) => { list.sort((a, b) => a - b); return [list[Math.floor(list.length * share)], list.at(-1)].map((v) => +((v ?? 0) * k).toFixed(1)); };
  Object.assign(out, { inside_cm: top99(deep, 100), inside_share: +(dirty / frames).toFixed(3), floor_cm: +out.floor_cm.toFixed(1), floats_cm: top99(floats, 100), slide_mm: top99(slides), rise_m_s: top99(rises), knee_jump_deg: top99(knees), seconds_across: +out.seconds_across.toFixed(1), points: skin.length, worst: worst.sort((a, b) => b[0] - a[0]).slice(0, 4), jumps: jumps.sort((a, b) => b[0] - a[0]).slice(0, 5), highest }); // [99%, most]
  return out;
}

// Over the chains and around them, from many sides: how deep the skin of the whole body goes into a chain (0 = never)
export function overChains(form = "hero", times = 16, seed = 4, push = 1, dt = 1 / 60) {
  become(form);
  const creature = BODY[form], chance = dice(seed), skin = [], p = new THREE.Vector3(), limit = FORMS[form].radius, deep = {}, worst = [];
  let nearest = 9;
  creature.body.traverse((o) => {
    if (!o.isSkinnedMesh) return;
    const { skinIndex, skinWeight, position } = o.geometry.attributes, names = o.skeleton.bones.map((b) => b.name.replace("mixamorig", ""));
    for (let i = 0; i < position.count; i += 2) skin.push({ o, i, part: names[[0, 1, 2, 3].map((k) => [skinWeight.getComponent(i, k), skinIndex.getComponent(i, k)]).sort((a, b) => b[0] - a[0])[0][1]] });
  });
  let pictures = 0, touched = 0, steps = 0, stood = 0;
  for (let n = 0; n < times; n++) {
    const { dots, radius, name } = game.chains[n % game.chains.length], goal = dots[Math.floor((0.35 + chance() * 0.6) * (dots.length - 1))], a = chance() * Math.PI * 2;
    const x = goal.x + Math.sin(a) * 1.9, z = goal.z + Math.cos(a) * 1.9;
    if (Math.abs(x) > 5.4 - limit || Math.abs(z) > 7.4 - limit) { if (chance() < 0.98) n--; continue; }
    place(x, z, a);
    if (solids.some((s) => s.box.max.y > 0.4 && s.box.min.y < 1.6 && gap(s, player.position) < (s.thin ? FORMS[form].slim : limit))) { n--; continue; }
    player.position.y = Math.hypot(x, z) < 2.83 ? 0.33 : 0;
    input.y = push;
    for (let t = 0; t < 3.8 / Math.max(0.6, FORMS[form].speed * push); t += dt) {
      step(dt);
      if (++steps % 2) continue;
      const here = player.position, close = dots.filter((d) => Math.hypot(d.x - here.x, d.z - here.z) < 1.8);
      if (close.length < 2) continue;
      pictures++;
      stood += creature.feet.both.some((f) => f.choice?.thin && f.mode === "down");
      creature.body.updateMatrixWorld(true);
      let most = 0, part = "";
      for (const s of skin) {
        s.o.getVertexPosition(s.i, p).applyMatrix4(s.o.matrixWorld);
        for (const d of close) {
          const far = radius * 0.8 - p.distanceTo(d); // the links are thinner than the space around them
          nearest = Math.min(nearest, radius * 0.8 - far);
          if (far > most) (most = far), (part = s.part);
        }
      }
      if (most > 0.01) touched++, (deep[part] = Math.max(deep[part] ?? 0, +(most * 100).toFixed(1))), worst.push([+(most * 100).toFixed(1), part, name, +t.toFixed(2), +here.x.toFixed(2), +here.z.toFixed(2), +player.turn.toFixed(2), creature.feet.both.map((f) => `${f.mode} u${f.u?.toFixed(2)} y${f.at.y.toFixed(2)} ${f.choice?.thin ? "on" : ""}`).join(" / ")]);
    }
  }
  still();
  return { form, times, pictures, nearest_cm: +(nearest * 100).toFixed(1), touched_share: +(touched / pictures).toFixed(3), stood_on_it: +(stood / pictures).toFixed(3), deep_cm: deep, worst: worst.sort((a, b) => b[0] - a[0]).slice(0, 5) };
}

// One walk over the edge of the platform, picture by picture, to see what the feet do
export function trace(form = "hero", from = 1.2, to = -1.2, angle = 0.4, push = 1, dt = 1 / 60) {
  become(form);
  const creature = BODY[form], solid = solids.find((s) => s.object.name === "platform"), { centre, radius } = solid, start = radius + from, rows = [];
  const inward = Math.sign(from - to);
  place(centre.x + Math.sin(angle) * start, centre.z + Math.cos(angle) * start, inward > 0 ? angle : angle + Math.PI);
  if (from < 0) player.position.y = solid.box.max.y;
  Object.assign(input, { x: 0, y: push });
  for (let t = 0; t < 5; t += dt) {
    step(dt);
    const d = Math.hypot(player.position.x - centre.x, player.position.z - centre.z) - radius;
    if ((d - to) * inward < 0) break;
    const { feet } = creature;
    rows.push([t.toFixed(2), d.toFixed(2), feet.root.toFixed(3), creature.pace.toFixed(2), ...feet.both.map((f) => `${f.mode}${f.mode === "air" ? ` ${f.kind[0]}${f.u.toFixed(2)} ${f.from.y.toFixed(2)}>${f.to.toFixed(2)}` : ""} y${f.at.y.toFixed(2)} d${(Math.hypot(f.at.x - centre.x, f.at.z - centre.z) - radius).toFixed(2)} r${(f.target.distanceTo(f.hip) / f.long).toFixed(2)}`)].join(" | "));
  }
  still();
  return rows;
}

// The whole change with its light, from many places and there and back. How long it takes, whether the finger is on the dial,
// how far the other body stands from the first one, and whether everything is off again at the end.
export function changes(times = 40, seed = 5, dt = 1 / 60) {
  game.captive.skip();
  const chance = dice(seed), { change } = game, out = { times, done: 0, refused: 0, bad: [] }, seconds = { haddad: [], hero: [] }, finger = [], jump = [], jerk = [];
  const at = new THREE.Vector3(), tip = new THREE.Vector3(), eye = new THREE.Vector3(), way = new THREE.Vector3();
  const pad = hero.body.getObjectByName("mixamorigRightHandMiddle3");
  for (let n = 0; n < times; n++) {
    if (player.form === "hero" && player.met) {
      for (let tries = 0; tries < 50; tries++) {
        place((chance() - 0.5) * 9, (chance() - 0.5) * 13, chance() * 6.3);
        if (solids.every((s) => s.box.max.y <= STEP_UP || gap(s, player.position) > (s.thin ? FORMS.hero.slim : FORMS.hero.radius))) break;
      }
      run(0.3, dt);
    }
    const from = player.form, to = from === "hero" ? "haddad" : "hero", start = player.position.clone();
    input.y = chance() < 0.4 ? 1 : 0; // sometimes he is walking
    run(0.4, dt);
    game.transform();
    if (!change.on) {
      out.refused++;
      if (from === "hero") continue;
      throw new Error("stuck as Haddad");
    }
    let t = 0, swapped = 0, nearest = 9;
    start.copy(player.position);
    eye.copy(game.camera.position);
    while (change.live && t < 4) {
      game.hit(); // must do nothing until the change is over
      const busy = change.on, form = player.form;
      if (!busy) still();
      step(dt);
      t += dt;
      if (form !== player.form) (swapped = t), jump.push(Math.hypot(player.position.x - start.x, player.position.z - start.z));
      if (busy && (hero.swinging || haddad.swinging)) out.bad.push([n, "a blow during the change"]);
      way.subVectors(game.camera.position, eye);
      jerk.push(way.length() / dt);
      eye.copy(game.camera.position);
      if (from === "hero" && !swapped && hero.press.time > hero.pressTime) {
        hero.body.updateMatrixWorld(true);
        nearest = Math.min(nearest, hero.heart.getWorldPosition(at).distanceTo(pad.getWorldPosition(tip)));
      }
    }
    if (player.form !== to) out.bad.push([n, "did not change"]);
    else out.done++, seconds[to].push(swapped);
    if (from === "hero") finger.push(nearest);
    const { flashColour } = game.dress.shared;
    if (flashColour.value.r || game.renderer.toneMappingExposure !== 1 || change.halo.visible || hero.glow.uniforms.glowHeat.value.r || haddad.glow.uniforms.glowHeat.value.r) step(dt);
    if (flashColour.value.r || game.renderer.toneMappingExposure !== 1 || change.halo.visible || hero.glow.uniforms.glowHeat.value.r || haddad.glow.uniforms.glowHeat.value.r) out.bad.push([n, "light still on"]);
    if (to === "hero" && hero.lamps.lit !== 1) out.bad.push([n, "lamps", hero.lamps.lit]);
    for (const s of solids) if (s.box.max.y > player.position.y + STEP_UP && (s.thin ? FORMS[to].slim : FORMS[to].radius) - gap(s, player.position) > 0.03) out.bad.push([n, "stands inside something"]);
    run(1, dt);
  }
  const range = (list) => [Math.min(...list), Math.max(...list)].map((v) => +v.toFixed(3));
  return { ...out, seconds_to_haddad: range(seconds.haddad), seconds_to_hero: range(seconds.hero), last_joint_to_dial_m: range(finger), moved_m: range(jump), camera_fastest_m_s: +Math.max(...jerk).toFixed(1) };
}

// The sounds, worked out without a loudspeaker: is each one there, not too loud, and over in time? loud: every 100 ms, 1 = the
// most a device can play. parts: how much of it is deep (under 150 Hz), middle, and high (over 2000 Hz).
export async function sounds(rate = 44100) {
  const { press, charge, flash, roomFor, SCENE } = await import("./sound.js");
  const all = { press: (c, o) => press(c, o, 0.05), to_haddad: (c, o) => (press(c, o, 0.05), charge(c, o, 0.08, 0.46, "haddad"), flash(c, o, 0.54, "haddad")), first_time: (c, o) => (press(c, o, 0.05), charge(c, o, 0.08, 0.84, "haddad"), flash(c, o, 0.92, "haddad")), to_hero: (c, o) => (charge(c, o, 0.05, 0.45, "hero"), flash(c, o, 0.5, "hero")) };
  for (const [name, play] of Object.entries(SCENE)) all[name] = (c, o) => play(c, o, 0.05, 1);
  const report = {};
  for (const [name, play] of Object.entries(all)) {
    const render = async (low, high) => {
      const context = new OfflineAudioContext(1, rate * 3, rate), { into, end } = roomFor(context);
      if (low || high) {
        end.disconnect();
        let last = end;
        for (const [type, at] of [["highpass", low], ["lowpass", high]]) if (at) for (let i = 0; i < 2; i++) { const f = context.createBiquadFilter(); (f.type = type), (f.frequency.value = at), (last = last.connect(f)); }
        last.connect(context.destination);
      }
      play(context, into);
      return (await context.startRendering()).getChannelData(0);
    };
    const data = await render(), step = rate / 10, loud = [], energy = (d) => d.reduce((sum, v) => sum + v * v, 0);
    for (let i = 0; i < 30; i++) loud.push(+Math.sqrt(energy(data.subarray(i * step, (i + 1) * step)) / step).toFixed(2));
    const parts = [energy(await render(0, 150)), energy(await render(150, 2000)), energy(await render(2000, 0))].map((e, i, all) => +(e / (all[0] + all[1] + all[2])).toFixed(2));
    report[name] = { peak: +data.reduce((most, v) => Math.max(most, Math.abs(v)), 0).toFixed(2), broken: data.some((v) => !Number.isFinite(v)), loud: loud.join(" "), deep_middle_high: parts.join(" ") };
  }
  return report;
}

// The camera while he walks about and looks round, much of it close to walls. It may never move with a jump: in metres a second,
// zoom is how fast it comes closer or goes away, eye how fast the place moves that it looks at.
export function cameraRides(form = "hero", seconds = 60, seed = 2, dt = 1 / 60) {
  become(form);
  place(0, 5, 0);
  look.pitch = -0.2;
  const chance = dice(seed), zooms = [], eyes = [], worst = [], eye = new THREE.Vector3(), floor = { low: 9 };
  let spin = 0, wants = 0, zoom = 0;
  run(1, dt);
  (eye.copy(game.eye)), (zoom = game.zoom);
  for (let t = 0; t < seconds; t += dt) {
    if (chance() < 0.02) (input.x = chance() * 2 - 1), (input.y = chance() * 2 - 1);
    if (chance() < 0.02) wants = (chance() - 0.5) * 7;
    if (chance() < 0.03) wants = 0;
    spin += (wants - spin) * 0.2;
    look.yaw += spin * dt;
    look.pitch = Math.max(-1.1, Math.min(0.55, look.pitch + (chance() - 0.5) * 0.08));
    step(dt);
    zooms.push(Math.abs(game.zoom - zoom) / dt), eyes.push(game.eye.distanceTo(eye) / dt);
    worst.push([+zooms.at(-1).toFixed(1), `t ${t.toFixed(2)} x ${player.position.x.toFixed(2)} z ${player.position.z.toFixed(2)} yaw ${look.yaw.toFixed(2)} spin ${spin.toFixed(1)} zoom ${zoom.toFixed(2)} > ${game.zoom.toFixed(2)}`]);
    floor.low = Math.min(floor.low, game.camera.position.y - (Math.hypot(game.camera.position.x, game.camera.position.z) < 2.83 ? 0.33 : 0));
    (eye.copy(game.eye)), (zoom = game.zoom);
  }
  still();
  const top = (list) => { const s = [...list].sort((a, b) => b - a); return { most: +s[0].toFixed(1), one_in_100: +s[Math.floor(s.length / 100)].toFixed(1), over_15: s.filter((n) => n > 15).length }; };
  return { form, pictures: zooms.length, zoom: top(zooms), eye: top(eyes), lowest_over_floor_m: +floor.low.toFixed(2), worst: worst.sort((a, b) => b[0] - a[0]).slice(0, 4) };
}

// Turning on the spot and while walking: does a leg twist or cross the other one, and does a foot slide or spin on the floor?
// where: "open" (nothing near) or "step" (next to the platform). Angles are between the shoe and the way the body looks, less than 0 = toes inwards.
export function turns(form = "haddad", where = "open", dt = 1 / 60) {
  become(form);
  const body = BODY[form], bone = (name) => body.body.getObjectByName(`mixamorig${name}`), spot = where === "open" ? [2.6, 4.9] : [0.4, 2.6 + FORMS[form].radius * 0.2];
  const legs = ["Left", "Right"].map((side) => ({ side, out: side === "Left" ? 1 : -1, hip: bone(`${side}UpLeg`), knee: bone(`${side}Leg`), ankle: bone(`${side}Foot`), ball: bone(`${side}ToeBase`) }));
  const p = new THREE.Vector3(), q = new THREE.Vector3(), r = new THREE.Vector3(), angle = (a) => Math.atan2(Math.sin(a), Math.cos(a)) * 57.296;
  place(...spot, 0);
  run(1, dt);
  for (const leg of legs) leg.rest = angle(Math.atan2(leg.ankle.getWorldPosition(p).x - leg.ball.getWorldPosition(q).x, p.z - q.z) - player.turn), (leg.low = q.y);
  const jobs = { back: () => [0, -1], left: () => [-1, 0], right: () => [1, 0], there_and_back: (t) => [0, Math.floor(t / 1.2) % 2 ? 1 : -1], round: (t) => [Math.sin(t * 2), Math.cos(t * 2)], tap: (t) => (t < 0.15 ? [0, -1] : [0, 0]), walk_then_back: (t) => [0, t < 1 ? 1 : -1] };
  const report = {}, notes = [];
  for (const [name, push] of Object.entries(jobs)) {
    place(...spot, 0);
    still();
    run(1, dt);
    const out = { twist_out: 0, twist_in: 0, ankles_cm: 99, knees_cm: 99, knee_off: 0, slide_cm: 0, spin: 0, turned_s: null, jump_cm: 0 }, start = player.turn;
    for (const leg of legs) (leg.at = null), (leg.slid = 0), (leg.spun = 0);
    for (let t = 0; t < 3.6; t += dt) {
      [input.x, input.y] = push(t);
      step(dt);
      body.body.updateMatrixWorld(true);
      body.body.traverse((o) => { if (o.isBone && !(Math.abs(o.matrixWorld.elements[12] + o.matrixWorld.elements[0]) < 99)) out.broken = 1; }); // a bone without a place: that part of the body is not drawn
      const c = Math.cos(player.turn), s = Math.sin(player.turn), local = (v) => [(v.x - player.position.x) * c - (v.z - player.position.z) * s, (v.x - player.position.x) * s + (v.z - player.position.z) * c];
      const side = {};
      for (const leg of legs) {
        leg.ankle.getWorldPosition(p), leg.ball.getWorldPosition(q);
        const shoe = Math.atan2(p.x - q.x, p.z - q.z), off = leg.out * (angle(shoe - player.turn) - leg.rest), flat = Math.hypot(p.x - q.x, p.z - q.z) > 0.6 * p.distanceTo(q);
        const jump = leg.was ? leg.was.distanceTo(q) : 0; // metres in one picture, wherever the foot is
        leg.was = (leg.was ?? new THREE.Vector3()).copy(q);
        if (jump > 0.19 && t > dt * 2 && notes.length < 16) notes.push(`${name} ${t.toFixed(2)} ${leg.side} jumps ${(jump * 100).toFixed(0)} ${body.feet.on ? body.feet.both.find((f) => f.side === leg.side).mode : "clip"}`);
        out.jump_cm = Math.max(out.jump_cm, t > dt * 2 ? jump * 100 : 0);
        if (flat && Math.abs(off) > 70 && notes.length < 12) {
          const f = body.feet.both.find((f) => f.side === leg.side);
          notes.push(`${name} ${t.toFixed(2)} ${leg.side} ${off.toFixed(0)} ${body.feet.on ? f.mode + " " + f.kind + " u" + f.u?.toFixed(2) : "clip"} stride ${body.stride.toFixed(2)}`);
        }
        if (flat) (out.twist_out = Math.max(out.twist_out, off)), (out.twist_in = Math.min(out.twist_in, off));
        side[leg.side] = [local(p)[0]];
        leg.knee.getWorldPosition(r), side[leg.side].push(local(r)[0]);
        leg.hip.getWorldPosition(v);
        const line = p.clone().sub(v).normalize(), pole = r.clone().sub(v);
        pole.addScaledVector(line, -pole.dot(line));
        const bends = pole.length() / v.distanceTo(p), knee = leg.out * angle(Math.atan2(-pole.x, -pole.z) - player.turn), f = body.feet.both.find((f) => f.side === leg.side);
        if (bends > 0.06) out.knee_off = Math.max(out.knee_off, Math.abs(knee));
        if (bends > 0.06 && Math.abs(knee) > 75 && notes.length < 16) notes.push(`${name} ${t.toFixed(2)} ${leg.side} knee ${knee.toFixed(0)} shoe ${off.toFixed(0)} bends ${bends.toFixed(2)} ${body.feet.on ? f.mode + " " + f.kind + " u" + f.u?.toFixed(2) : "clip"}`);
        if (body.feet.on && (f.mode === "down" || f.mode === "air") ? f.mode === "down" : q.y < leg.low + 0.01) {
          const far = leg.at && Math.hypot(q.x - leg.at.x, q.z - leg.at.z);
          if (far > 0.02 && notes.length < 16) notes.push(`${name} ${t.toFixed(2)} ${leg.side} slides ${(far * 100).toFixed(1)} ${body.feet.on ? f.mode + " " + f.kind + " u" + f.u?.toFixed(2) + " late " + f.late.length().toFixed(2) : "clip"} stride ${body.stride.toFixed(2)}`);
          if (leg.at) (leg.slid += Math.hypot(q.x - leg.at.x, q.z - leg.at.z)), (leg.spun += Math.abs(angle(shoe - leg.at.shoe)));
          leg.at = { x: q.x, z: q.z, shoe };
          (out.slide_cm = Math.max(out.slide_cm, leg.slid * 100)), (out.spin = Math.max(out.spin, leg.spun));
        } else (leg.at = null), (leg.slid = leg.spun = 0);
      }
      out.ankles_cm = Math.min(out.ankles_cm, 100 * (side.Right[0] - side.Left[0]));
      out.knees_cm = Math.min(out.knees_cm, 100 * (side.Right[1] - side.Left[1]));
      if (out.turned_s === null && Math.abs(angle(player.turn - start)) > (name === "back" ? 170 : 80)) out.turned_s = t;
    }
    report[name] = Object.values(out).map((n) => (n === null ? null : +n.toFixed(n > 20 || n < -20 ? 0 : 2)));
  }
  still();
  return { form, where, says: "twist out, twist in, ankles apart cm, knees apart cm, knee off degrees, slide cm, spin degrees, seconds to turn, most cm a foot moves in one picture", notes, ...report };
}

// Runs and walks in circles, as a player does with the mouse, the keys or a thumb, and looks at the legs of the drawn body: how long they get, how close they come,
// how far they leave the straight run. The first line is the straight run, to compare with.
// rate: radians a second the way turns round. keys: W, A, S, D one after the other, so many seconds each
export function circles(form = "hero", { jobs = null, seconds = 6, dt = 1 / 60, each = null } = {}) {
  become(form);
  const { body, feet } = BODY[form], bone = (name) => body.getObjectByName(`mixamorig${name}`), report = {}, worst = {};
  const legs = feet.both.map((f) => ({ f, names: ["UpLeg", "Leg", "Foot", "ToeBase"].map((n) => bone(f.side + n)), at: [0, 1, 2, 3].map(() => new THREE.Vector3()), was: null }));
  const a = new THREE.Line3(), b = new THREE.Line3(), p = new THREE.Vector3(), q = new THREE.Vector3();
  const near = (a0, a1, b0, b1) => { // between two pieces of a leg
    let least = 9;
    a.set(a0, a1), b.set(b0, b1);
    for (let i = 0; i <= 8; i++) a.at(i / 8, p), b.closestPointToPoint(p, true, q), (least = Math.min(least, p.distanceTo(q)));
    return least;
  };
  jobs ??= {
    straight: { push: 1, there: true }, walk_straight: { push: 0.32, there: true },
    ...Object.fromEntries([1.5, 3, 5, 8].flatMap((rate) => [[`run_${rate}`, { rate }], [`run_-${rate}`, { rate: -rate }], [`walk_${rate}`, { rate, push: 0.32 }]])),
    keys_05: { keys: 0.5 }, keys_03: { keys: 0.3 }, keys_018: { keys: 0.18 }, keys_back: { keys: -0.3 }, keys_walk: { keys: 0.3, push: 0.32 }, keys_two: { keys: 0.2, half: true }, 
  };
  for (const [name, { rate = 0, keys = 0, half = false, push = 1, there = false }] of Object.entries(jobs)) {
    place(there ? 0 : 2.6, there ? 5.4 : 4.6, there ? Math.PI / 2 : 0);
    still();
    run(0.6, dt);
    const all = [], out = { stretch: 0, straight: 0, tilt: 0, split_cm: 0, legs_cm: 99, below10: 0, cross_cm: 99, low_cm: 0, slide_cm: 0, off: 0 };
    let pictures = 0;
    for (let t = 0; t < (there ? 1.4 : seconds); t += dt) {
      let way = rate * t;
      if (keys) way = Math.sign(keys) * (half ? Math.PI / 4 : Math.PI / 2) * Math.floor(t / Math.abs(keys));
      (input.x = push * -Math.sin(way)), (input.y = push * Math.cos(way));
      step(dt);
      body.updateMatrixWorld(true);
      const c = Math.cos(player.turn), s = Math.sin(player.turn);
      for (const leg of legs) leg.names.forEach((n, i) => n.getWorldPosition(leg.at[i]));
      const [l, r] = legs.map(({ at }) => at), one = {};
      one.stretch = Math.max(...legs.map(({ f, at }) => at[0].distanceTo(at[2]) / f.long));
      one.tilt = Math.max(...legs.map(({ at }) => 57.3 * Math.acos((at[0].y - at[2].y) / at[0].distanceTo(at[2]))));
      one.split = 100 * Math.hypot(l[2].x - r[2].x, l[2].z - r[2].z);
      one.near = 100 * Math.min(near(l[1], l[2], r[1], r[2]), near(l[2], l[3], r[2], r[3]), near(l[1], l[2], r[2], r[3]), near(r[1], r[2], l[2], l[3]), near(l[0].clone().lerp(l[1], 0.5), l[1], r[0].clone().lerp(r[1], 0.5), r[1]));
      one.cross = 100 * ((r[2].x - l[2].x) * c - (r[2].z - l[2].z) * s);
      one.off = Math.max(...legs.map(({ f }) => (feet.on ? Math.abs(f.off) * 57.3 : 0)));
      one.low = 100 * (player.position.y - body.position.y);
      let slid = 0;
      for (const leg of legs) {
        const down = leg.at[3].y < leg.f.low + player.position.y + 0.015;
        if (down && leg.was) slid = Math.max(slid, 100 * Math.hypot(leg.at[3].x - leg.was.x, leg.at[3].z - leg.was.z));
        leg.was = down ? { x: leg.at[3].x, z: leg.at[3].z } : null;
      }
      pictures++;
      if (one.stretch > 0.985) out.straight++;
      if (one.near < 10) out.below10++;
      if (one.near < out.legs_cm) worst[name] = `${t.toFixed(2)} ${legs.map(({ f }) => `${f.side} ${feet.on ? f.mode + " " + f.kind + " u" + f.u?.toFixed(2) + " off" + (57.3 * f.off).toFixed(0) : "clip"}`).join(" | ")} speed ${player.velocity.length().toFixed(1)} spin ${player.spin.toFixed(1)}`;
      out.stretch = Math.max(out.stretch, one.stretch), out.tilt = Math.max(out.tilt, one.tilt), out.split_cm = Math.max(out.split_cm, one.split), out.legs_cm = Math.min(out.legs_cm, one.near), out.cross_cm = Math.min(out.cross_cm, one.cross), out.low_cm = Math.max(out.low_cm, one.low), out.slide_cm = Math.max(out.slide_cm, slid), out.off = Math.max(out.off, one.off);
      all.push(player.velocity.length());
      each?.(name, t, one, legs);
    }
    out.straight = (100 * out.straight) / pictures, out.below10 = (100 * out.below10) / pictures, out.speed = all.slice(all.length >> 1).reduce((x, y) => x + y, 0) / (all.length - (all.length >> 1));
    report[name] = Object.values(out).map((n) => +n.toFixed(n > 20 ? 0 : 2)).join("  ");
  }
  still();
  return { form, says: "stretch of a leg (1 = straight), % of pictures nearly straight, most tilt of a leg, feet apart cm, legs closest cm, % closer than 10 cm, ankles side by side cm, hips down cm, slide cm a picture, shoe turned off, mean speed", ...report, worst };
}


// ---------------------------------------------------------------- the puzzle
const wrapped = (a) => Math.atan2(Math.sin(a), Math.cos(a));
// Plays the whole puzzle with the stick and the buttons, as a player would. Returns when everything happened and what went wrong.
// order: which lock after which, the one front left is the rusty one. each(t, mode): called for every picture.
// until: a mode of the puzzle to stop at ("tearing", "free", "going", "done"), or "key"
export function freeing({ seed = 1, order = ["front_right", "back_right", "back_left", "front_left"], until = "done", each = null, dt = 1 / 60 } = {}) {
  const chance = dice(seed), out = { log: [], bad: [], stretch: 0, jump: 0, deepest: 0, hits: 0 }, said = [];
  let t = 0, last = null, before = null;
  const note = (what) => out.log.push(`${t.toFixed(1)} s ${what}`), wrong = (what) => out.bad.length < 8 && out.bad.push(`${t.toFixed(1)} s ${what}`);
  const stop = () => (until === "key" ? captive.key.state === "taken" : captive.mode === until);
  const tick = () => {
    step(dt);
    t += dt;
    const text = document.getElementById("say").textContent;
    if (text !== last) note(`says: ${(last = text)}`);
    if (![player.position.x, player.position.z, player.turn, captive.beast.position.x, captive.beast.turn].every(Number.isFinite)) wrong("not a number");
    if (t > 0.2 && (sinks(BODY[player.form], player.position) || (captive.mode === "chained" && sinks(haddad, captive.beast.position)))) wrong("stands in the floor or over it");
    for (const s of solids) {
      if (s.thin || s.box.max.y <= player.position.y + STEP_UP) continue;
      const deep = FORMS[player.form].radius - gap(s, player.position);
      if (deep > 0.03) out.deepest = Math.max(out.deepest, deep), s.role !== "waiting" && wrong(`stands ${Math.round(deep * 100)} cm inside ${s.object.name || s.role}`);
    }
    captive.locks.forEach(({ rope, name }) => {
      for (let i = 1; i < rope.points.length; i++) {
        if (i - 1 === rope.cut) continue;
        const long = rope.points[i].distanceTo(rope.points[i - 1]) / rope.rest[i - 1];
        if (!Number.isFinite(long)) return wrong(`${name} is not a number`);
        if (long > out.stretch) (out.stretch = long), (out.where = `${name} link ${i} at ${t.toFixed(1)} s`);
      }
    });
    const chest = haddad.fist.getWorldPosition(new THREE.Vector3());
    if (before && captive.mode !== "going" && captive.mode !== "done") chest.distanceTo(before) / dt > out.jump && ((out.jump = chest.distanceTo(before) / dt), (out.jumpAt = `${t.toFixed(2)} s, ${captive.mode}${haddad.swinging ? ", he strikes" : ""}`));
    before = chest;
    if (player.thrown && !player.thrown.counted) (player.thrown.counted = true), out.hits++, note("is knocked back");
    each?.(t, captive.mode);
  };
  const wait = (seconds) => { for (let i = 0; i < seconds / dt && !stop(); i++) tick(); };
  const go = (x, z, near = 0.25, most = 9) => {
    for (let i = 0; i < most / dt && !stop(); i++) {
      const dx = x - player.position.x, dz = z - player.position.z;
      if (Math.hypot(dx, dz) < near) return still(), true;
      look.yaw += wrapped(Math.atan2(-dx, -dz) - look.yaw) * 0.2;
      (input.x = 0), (input.y = Math.min(1, 0.2 + Math.hypot(dx, dz) * 0.6) * Math.max(0.15, Math.cos(wrapped(Math.atan2(-dx, -dz) - player.turn))));
      tick();
    }
    still();
    if (!stop()) wrong(`did not get to ${x}, ${z}, stands at ${player.position.x.toFixed(2)}, ${player.position.z.toFixed(2)}`);
    return false;
  };
  const mode = () => captive.mode;
  let was = mode();
  go(4.6, 2.6), go(4.75, -1), go(4.7, -4.6), go(3.3, -5.4);
  for (let n = 0; n < 8 && captive.key.state === "hidden" && !stop(); n++) {
    const crate = solids.filter((s) => s.role === "crate").sort((a, b) => gap(a, player.position) - gap(b, player.position))[0];
    if (!crate) break;
    const c = crate.box.getCenter(new THREE.Vector3());
    go(c.x + (chance() - 0.5) * 0.4, crate.box.max.z + 0.75, 0.2);
    look.yaw = 0;
    for (let i = 0; i < 0.4 / dt; i++) (input.y = 1), tick(); // up against the crate
    still();
    game.hit();
    wait(1.3);
  }
  note(`key ${captive.key.state} after ${4 - solids.filter((s) => s.role === "crate").length} crates`);
  wait(2);
  if (captive.key.state === "dropped") go(captive.key.goal.x, captive.key.goal.z, 0.5), wait(1);
  if (captive.key.state !== "taken" && !stop()) wrong("has no key");
  const side = () => Math.sign(player.position.x);
  for (const name of order) {
    if (stop()) break;
    const lock = captive.locks.find((l) => l.name === `chain_${name}`), x = lock.at.x < 0 ? -4.45 : 4.9;
    if (side() !== Math.sign(x)) go(player.position.x * 0.9, -5.2, 0.4), go(x * 0.9, -5.2, 0.4);
    if (Math.abs(lock.at.z - player.position.z) > 1.5) go(x, player.position.z + 0.8 * Math.sign(lock.at.z - player.position.z), 0.4), go(x, (lock.at.z + player.position.z) / 2, 0.4);
    go(x, lock.at.z, 0.3);
    wait(0.3);
    const offer = captive.offer();
    if (!offer || offer.lock !== lock) wrong(`no offer at ${lock.name}`);
    game.use();
    wait(1.3);
    note(`${lock.name} ${lock.open ? "open" : "closed"}`);
    if (mode() !== was) note(`mode ${(was = mode())}`);
  }
  for (let i = 0; i < 30 / dt && !stop() && mode() !== "done"; i++) {
    if (mode() !== was) note(`mode ${(was = mode())}, ${captive.far.toFixed(2)} m apart`);
    if (mode() === "free" && captive.near && captive.time > 3 && captive.offer()) game.use();
    tick();
  }
  note(`mode ${mode()}`);
  if (until === "done") wait(0), (() => { for (let i = 0; i < 1.5 / dt; i++) tick(); })();
  return { ...out, stretch: `${((out.stretch - 1) * 100).toFixed(0)}% (${out.where})`, jump: `${out.jump.toFixed(1)} m/s`, deepest: `${(out.deepest * 100).toFixed(1)} cm`, seconds: +t.toFixed(1) };
}

// Straight up to him, from many sides. He has to knock the player back, and the player has to land on his feet, inside the room and outside of everything.
export function tooClose(times = 10, seed = 1, each = null) {
  const chance = dice(seed), out = { knocked: 0, far: [], bad: [], after: [] };
  for (let n = 0; n < times; n++) {
    const a = (chance() - 0.5) * 2.6, x = Math.sin(a) * 4.4, z = Math.cos(a) * 4.4; // in front of him and beside him
    place(x, z, 0);
    player.turn = look.yaw = Math.atan2(x, z);
    captive.cooldown = 0;
    let t = 0, hit = 0;
    input.y = 0.6 + 0.4 * chance();
    for (; t < 7 && !player.thrown; t += 1 / 60) step(1 / 60), each?.(n, t);
    if (!player.thrown) { out.bad.push([n, "was not knocked back", +captive.far.toFixed(2), +player.position.x.toFixed(2), +player.position.z.toFixed(2), +a.toFixed(2)]); still(); continue; }
    out.knocked++;
    out.after.push(+t.toFixed(1));
    still();
    const from = captive.far;
    for (; hit < 1.2; hit += 1 / 60) {
      step(1 / 60);
      each?.(n, t + hit);
      if (hero.body.position.y < -0.06 || !Number.isFinite(hero.body.position.y)) out.bad.push([n, "under the floor"]);
    }
    out.far.push(+(captive.far - from).toFixed(2));
    if (player.thrown || hero.curl) out.bad.push([n, "still in the air"]);
    const edge = Math.abs(Math.hypot(player.position.x, player.position.z) - 2.83) < 0.3 ? 0.33 : 0; // his feet may still be on the edge of the platform
    if (hero.body.position.y > Math.max(edge, player.position.y) + 0.06) out.bad.push([n, "floats", hero.body.position.y]);
    for (const s of solids) if (!s.thin && s.box.max.y > player.position.y + STEP_UP && FORMS.hero.radius - gap(s, player.position) > 0.03) out.bad.push([n, "stands inside something", s.object.name]);
  }
  return out;
}

// A strip of pictures over the page. Call shoot() while a test runs, then show()
export class Film {
  constructor(columns = 4, wide = 300, high = 260) {
    Object.assign(this, { columns, wide, high, shots: [] });
  }

  // from, at: where the camera stands and looks. Without them: the picture the player sees
  shoot(label, from = null, at = null, fov = 40) {
    const { renderer, scene, camera } = game, eye = from ? new THREE.PerspectiveCamera(fov, this.wide / this.high, 0.05, 60) : camera;
    if (from) eye.position.set(...from), eye.lookAt(...at);
    renderer.render(scene, eye);
    const shot = Object.assign(document.createElement("canvas"), { width: this.wide, height: this.high }), pen = shot.getContext("2d"), { width, height } = renderer.domElement;
    if (from) pen.drawImage(renderer.domElement, 0, 0, this.wide, this.high);
    else {
      const k = Math.max(this.wide / width, this.high / height);
      pen.drawImage(renderer.domElement, (this.wide - width * k) / 2, (this.high - height * k) / 2, width * k, height * k);
    }
    pen.font = "14px sans-serif";
    pen.fillStyle = "#fff";
    pen.fillText(label, 6, 16);
    this.shots.push(shot);
  }

  show() {
    document.getElementById("film")?.remove();
    const all = Object.assign(document.createElement("canvas"), { id: "film", width: this.columns * this.wide, height: Math.ceil(this.shots.length / this.columns) * this.high });
    this.shots.forEach((shot, i) => all.getContext("2d").drawImage(shot, (i % this.columns) * this.wide, Math.floor(i / this.columns) * this.high));
    all.style.cssText = "position:fixed;inset:0;width:100%;height:100%;object-fit:contain;background:#000;z-index:9";
    document.body.append(all);
    return this.shots.length;
  }
}
