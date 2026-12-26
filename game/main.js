// The chain room, the corridor behind it, the power room and the hall of the guard: walk, look, hit, transform, on a keyboard and mouse or by touch.
// What bodies bump into comes from models/chain_room.glb (scripts/20_build_chain_room.py) and is never drawn.
// What the eye sees is room_look.js (scripts/21 to 24). The corridor is corridor.js, the power room power.js, the hall guard_hall.js (all from their numbers in parts/). The hero and the monsters come from models/play (packed by scripts/71)
// (scripts/44_export_rigged.py), creature.js moves their limbs.
import * as THREE from "three";
import { GLTFLoader } from "../viewer/vendor/three/addons/loaders/GLTFLoader.js";
import { Captive } from "./captive.js";
import { Change } from "./change.js";
import { Corridor } from "./corridor.js";
import { Creature } from "./creature.js";
import { makeGround } from "./ground.js";
import { GuardHall } from "./guard_hall.js";
import { RADIUS } from "./chains.js";
import { loadModel } from "./models.js";
import { PowerRoom } from "./power.js";
import { RoomLook } from "./room_look.js";
import { Sound } from "./sound.js";
import { HOLD, Wheel } from "./wheel.js";
import { lightLines } from "./charge.js";

const $ = (id) => document.getElementById(id);
const sound = new Sound();
// radius: how close the middle of the body comes to a wall. Haddad needs the room for his arms and head. slim: the same for a hanging chain. hand: how far its skin is from its bones.
// ducks: he bends down and goes through under a chain that hangs at least this high.
// quick: how fast he starts, stops and turns. hide: the camera is so close that his own back would fill the screen.
// side: radians, how far to the right of where he looks his fist lands (less than 0: to the left). low: he bends down to things lower than his blow.
// step: he takes the last bit towards a crate by himself, up to this far (metres) from it.
// climb: metres a second over the edge of a step. edge: how far from the edge (metres, in front of it and past it) he goes that slowly.
// brake: metres a second he can lose every second on the way there.
// spin: radians a second he turns at most, pace: seconds for one step of the feet while he turns.
// heavy: how much slower he turns at full speed (0 to 1). keeps: faster than this (metres a second) he goes on running while he turns.
// slows: how fast he brakes when he turns right round. bend: metres a second times radians a second he can take on a bend.
// girth: how wide his legs are next to the ones of the hero, cadence: how fast his steps are next to his. jump: see jump.js.
const FORMS = {
  hero: { label: "Hero", height: 1.65, ducks: 1.36, radius: 0.3, slim: 0.27, hand: 0.06, speed: 3.6, quick: 12, reach: 1.1, camera: 3, eye: 1.5, shoulder: 0.5, hide: 0.65, side: -0.11, low: true, step: 0.66, climb: 1.2, edge: [0.45, 0.45], brake: 9, spin: 9, pace: 0.15, heavy: 0.3, keeps: 0.5, slows: 8, bend: 9, jump: { high: 0.7, tuck: 0.25, bends: 0.11, pushes: 0.08, sinks: 0.14, soft: 9, rests: 0.08 } },
  haddad: { label: "Haddad", height: 2.4, radius: 1.25, slim: 1, hand: 0.13, speed: 2.9, quick: 7, reach: 1.9, camera: 4.4, eye: 2.2, shoulder: 0.85, hide: 0.9, side: 0.17, step: 1.55, climb: 1.15, edge: [0.9, 0.8], brake: 5.5, spin: 4, pace: 0.25, heavy: 0.45, keeps: 0.5, slows: 6, bend: 4.5, girth: 1.9, cadence: 0.6, jump: { high: 0.35, tuck: 0.1, bends: 0.2, pushes: 0.13, sinks: 0.2, soft: 5.5, rests: 0.35, swings: 0.7 } },
  // The electric one: fast, light, breaks nothing. His blow is a spark (power.js). His name is only a working name
  saeq: { label: "Saeq", height: 1.9, radius: 0.34, slim: 0.3, hand: 0.05, speed: 5, quick: 12, reach: 1.2, camera: 3.3, eye: 1.72, shoulder: 0.55, hide: 0.65, side: 0, climb: 1.4, edge: [0.45, 0.45], brake: 10, spin: 9, pace: 0.14, heavy: 0.3, keeps: 0.5, slows: 10, bend: 10, jump: { high: 0.8, tuck: 0.25, bends: 0.1, pushes: 0.08, sinks: 0.15, soft: 9, rests: 0.08 } },
};
const MONSTERS = ["haddad", "saeq"]; // in the order of their keys, 1 and 2. Their faces for the wheel are in faces/ (scripts/72_cut_faces.py)
const FIST_SIZE = 0.07;
const AT_THE_GUARD = 0.32; // metres: somebody who runs is hard to hit, so Haddad's fist may pass him this closely
const STEP_UP = 0.4; // the platform (33 cm) can be walked onto, a crate (80 cm) can not
const LOOK_SPEED = { mouse: 0.0024, touch: 0.0052 };

// ---------------------------------------------------------------- picture
const canvas = $("view");
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
const SHARPEST = Math.min(devicePixelRatio, 1.5), BLURRIEST = 0.7; // phones have more pixels than they can fill quickly
renderer.setPixelRatio(SHARPEST);
const scene = new THREE.Scene();
renderer.toneMapping = THREE.ACESFilmicToneMapping;
scene.background = new THREE.Color("#020304");
const camera = new THREE.PerspectiveCamera(60, 1, 0.1, 60);

function resize() {
  renderer.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight;
  camera.fov = camera.aspect < 1 ? 74 : 60; // a phone held upright needs a wider view
  camera.updateProjectionMatrix();
}
addEventListener("resize", () => (resize(), wheel.on && wheel.fit()));
resize();

// ---------------------------------------------------------------- room
const solids = []; // { box, radius?, centre?, object, role }
const grounds = []; // floors you can stand on
const lines = []; // chains on the floor
const ground = makeGround(solids, grounds, STEP_UP, lines); // what the feet can meet
const bare = makeGround(solids, grounds, STEP_UP); // the same without chains: for the one who wears them
const blockers = []; // boxes the camera must stay in front of
const starts = {};
const pieces = []; // bits flying off something that broke
const shadows = {}; // under the crates
let dress; // the finished room
let change; // the light of a transformation, and its clock
let captive; // the puzzle: Haddad in his chains, the key and the locks
let corridor; // the way behind the broken wall
let power; // the room at its end
let hall; // and behind that the hall of the guard

function addSolid(object, kind, role, box = new THREE.Box3().setFromObject(object)) {
  const solid = { box, object, role, round: kind === "cylinder" };
  if (solid.round) {
    solid.centre = box.getCenter(new THREE.Vector3());
    solid.radius = (box.max.x - box.min.x) / 2;
  }
  solids.push(solid);
  return solid;
}

// The part of a chain that hangs is in the way of bodies, the part on the floor only of feet (captive.js, chains.js)
const roomFor = (solid, form) => (solid.thin ? form.slim : form.radius);

async function loadRoom() {
  const loader = new GLTFLoader();
  const [room, boy, monster, electric, watchman, props, finished, plan, powerPlan, hallPlan] = await Promise.all([...["chain_room", "hero", "haddad", "saeq", "guard", "chain_room_look/props"].map((name) => loadModel(loader, new URL(`../models/${name}.glb`, import.meta.url).href, name === "saeq" || name === "guard")), RoomLook.load(loader, renderer), Corridor.load(), PowerRoom.load(), GuardHall.load()]);
  dress = finished;
  scene.add(dress.scene);
  dress.addLights(scene);
  room.scene.updateMatrixWorld(true);
  const crates = [], chained = [];
  room.scene.traverse((o) => {
    const { solid, role } = o.userData;
    if (role?.startsWith("start_")) starts[role.slice(6)] = o.position.clone();
    if (role === "crate") crates.push(o);
    if (solid === "ground") grounds.push(new THREE.Box3().setFromObject(o));
    else if (solid === "box" || solid === "cylinder") addSolid(o, solid, role);
    else if (solid === "chain") chained.push(o);
    if (/^(wall|ceiling|cracked|exit|door|grate)/.test(o.name) && o.isMesh) blockers.push({ box: new THREE.Box3().setFromObject(o).expandByScalar(0.18), object: o });
  });
  for (const place of crates) {
    const { x, y, z } = place.position;
    addSolid(place, "box", "crate", new THREE.Box3(new THREE.Vector3(x - 0.6, y, z - 0.4), new THREE.Vector3(x + 0.6, y + 0.8, z + 0.4)));
    if (y > 0.1) continue;
    const shadow = makeShadow(1); // goes away with the crate, so it is not part of the light picture of the floor
    shadow.scale.set(0.95, 0.72, 1);
    shadow.position.set(x, 0.008, z);
    scene.add(shadow);
    shadows[place.name] = shadow;
  }

  hero = new Creature(boy, FORMS.hero);
  hero.body.add((hero.shadow = makeShadow(0.48)));
  bodies.hero = hero.body;
  haddad = new Creature(monster, FORMS.haddad);
  haddad.body.add((haddad.shadow = makeShadow(1.15)));
  haddad.body.position.copy(starts.haddad);
  haddad.body.rotation.y = Math.PI; // he waits on the platform and looks at the hero
  bodies.haddad = haddad.body;
  saeq = new Creature(electric, FORMS.saeq);
  saeq.body.add((saeq.shadow = makeShadow(0.5)));
  bodies.saeq = saeq.body;
  scene.add(bodies.hero, bodies.haddad, bodies.saeq);
  hero.lamps.light(0); // nobody is in the watch yet
  change = new Change(scene, dress, renderer, calm, sound);
  player.position.copy(starts.hero);
  const { centre, radius, box } = solids.find((s) => s.object.name === "platform");
  Object.assign(platform, { x: centre.x, z: centre.z, y: box.max.y, radius });
  captive = new Captive({
    scene, dress, hero, haddad, player, solids, lines, platform, ground: bare, form: FORMS.haddad, shadow: shadowMaterial, sound, say,
    groundUnder, pushOut, turnTo, drive, later, lookAt, throwHero, showForm, shake: shakeBy, now: () => ({ player, hero, change, beast: captive.beast }),
  }, props, chained, crates.map((o) => o.name));
  const shared = { scene, dress, player, hero, sound, calm, blockers, grounds, addSolid, say, throwHero, lookAt, shake: shakeBy };
  corridor = new Corridor(plan, { ...shared, haddad, lookFrom, leaveFirstRoom });
  power = corridor.next = new PowerRoom(powerPlan, {
    ...shared, haddad, saeq, solids, before: corridor.ready, pictures: () => electric.dress(), borrow: () => corridor.looks.maps, isClear, charged: lightLines(saeq), form: () => FORMS[player.form], creature: me, changing: () => change.on, open: () => corridor.broken,
    watchTakes() { // the hero holds out the watch, and the light of the change does the rest
      player.goal = null;
      partner = "saeq";
      change.start("watch", true, hero.pressTime);
      hero.pushDial();
      hero.hands = (arm) => (arm.side === "Left" ? captive.holdOut(arm) : null);
    },
    swallow() {
      player.choice = "saeq";
      showForm();
    },
  });
  hall = power.next = new GuardHall(hallPlan, { ...shared, power, watchman, solids, lines, pushOut, wakeHero, makeShadow, closeWheel: () => wheel.close(), form: () => FORMS[player.form], creature: me, changing: () => change.on });
}

// The gate of the corridor has fallen. Nobody sees the first room again, so it costs nothing any more
function leaveFirstRoom() {
  dress.scene.visible = false;
  captive.close();
  for (const shadow of Object.values(shadows)) shadow.visible = false;
  for (const list of [solids, blockers]) list.splice(0, list.length, ...list.filter((one) => one.corridor || [corridor, power, hall].some((place) => place.mine.has(one))));
  lines.length = 0;
}

// ---------------------------------------------------------------- bodies
const softSpot = document.createElement("canvas");
softSpot.width = softSpot.height = 64;
const ink = softSpot.getContext("2d"), fade = ink.createRadialGradient(32, 32, 4, 32, 32, 32);
fade.addColorStop(0, "rgb(0 0 0 / .62)");
fade.addColorStop(1, "rgb(0 0 0 / 0)");
ink.fillStyle = fade;
ink.fillRect(0, 0, 64, 64);
const shadowMaterial = new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(softSpot), transparent: true, depthWrite: false });
function makeShadow(radius) {
  const shadow = new THREE.Mesh(new THREE.PlaneGeometry(radius * 2, radius * 2), shadowMaterial);
  shadow.rotation.x = -Math.PI / 2;
  shadow.position.y = 0.012;
  return shadow;
}

const bodies = {};
let hero, haddad, saeq; // the creatures themselves, once their files are here
const creatureOf = (form) => (form === "hero" ? hero : form === "saeq" ? saeq : haddad), me = () => creatureOf(player.form);
const owns = (form) => (form === "saeq" ? power.met : player.met); // is this monster in the watch?
const player = { get legs() { return me().feet; }, busy: null, goes: null, thrown: null, form: "hero", position: new THREE.Vector3(), velocity: new THREE.Vector3(), turn: 0, spin: 0, aim: 0, goal: null, met: false, out: false, choice: "haddad", stun: 0 }; // goes: the last steps to something he will take hold of, choice: the monster he was last, stun: seconds a shock still holds him
const look = { yaw: 0, pitch: -0.16 }; // yaw 0 looks at the cracked wall
const input = { x: 0, y: 0 };
const keys = new Set();

// What the Use button would do here, and what to do next
let hint = null, task = null;
function showHint() {
  const text = change.on ? "" : (captive.offer() ?? corridor.offer() ?? power.offer() ?? hall.offer())?.text ?? "", next = hall.task || power.task || captive.task || corridor.task;
  if (text !== hint) {
    hint = text;
    $("hint").dataset.hidden = String(!text);
    if (text) $("hintText").textContent = text;
    $("use").classList.toggle("ready", Boolean(text));
  }
  if (next !== task) {
    task = next;
    $("task").textContent = next;
  }
}

function showForm() {
  $("form").textContent = FORMS[player.form].label;
  document.body.classList.toggle("two", MONSTERS.filter(owns).length > 1);
  bodies.hero.visible = player.form === "hero";
  bodies.haddad.visible = player.form === "haddad" || !player.met; // he waits on the platform until the first change
  if (power.met) bodies.saeq.visible = player.form === "saeq";
}

// The monsters in the watch. With one of them the watch turns him into it at once, with more its wheel comes out (wheel.js) and the player
// chooses: also straight from one monster to the next. A number does it without the wheel; the one he is already turns him back into the hero
let picked = null; // { form, left }: a choice counts for a moment, in case he still has to finish a blow or a jump
function pick(form) {
  if (form === "hero" ? player.form === "hero" : !owns(form)) return;
  wheel.close();
  wheelWish = null; // he has chosen
  sound.play("ding", 0, 0.4);
  if (form !== "hero") player.choice = form;
  picked = { form, left: 2 };
}
function followPick(dt) {
  if (busyNow()) return void ((picked.left -= dt) < 0 && (picked = null));
  const { form } = picked;
  picked = null;
  transform(form === player.form ? "hero" : form);
}

const wheel = new Wheel($("wheel"), MONSTERS, { label: (name) => FORMS[name].label, choose: pick, sound, calm: matchMedia("(prefers-reduced-motion: reduce)") });
let wheelWish = null; // { left, after, newest }: the wheel is to come out as soon as he is free. A key pressed a moment too early counts, and a new monster asks by itself
// press: the touch that opened it, so the same finger can slide on to a face
function openWatch(press, newest = wheelWish?.newest ?? null) {
  if (wheel.on) return wheel.close();
  if (hall.caught) return; // it is dark, and time must not slow down now
  if (change.on || player.busy || player.goes || player.thrown || power.holds) return void (wheelWish ??= { left: 2, after: 0, newest });
  wheelWish = null;
  const team = MONSTERS.filter(owns);
  if (team.length < 2) return pick(player.form === "hero" ? team[0] : "hero");
  wheel.open(player.form, team, (name) => Boolean(whyNot(name)), press, newest);
  if (player.form === "hero") hero.hands = raiseWatch;
}
function followAsk(dt) {
  if (wheel.on || (wheelWish.left -= dt) < 0) return void (wheelWish = null);
  if ((wheelWish.after -= dt) < 0 && !(change.on || player.busy || player.goes || player.thrown || power.holds)) openWatch(null, wheelWish.newest);
}
// The arm with the watch comes up beside him while the wheel is out
function raiseWatch(arm) {
  if (arm.side !== "Left") return null;
  const x = -Math.sin(player.turn), z = -Math.cos(player.turn);
  return { at: arm.upper.getWorldPosition(raised).add(spot.set(0.27 * x + 0.2 * z, 0.06, 0.27 * z - 0.2 * x)), much: smooth(wheel.out * 1.5) };
}
const raised = new THREE.Vector3();

let sayTimer;
function say(text, seconds = 3) {
  $("say").textContent = text;
  $("say").dataset.hidden = "false";
  clearTimeout(sayTimer);
  sayTimer = setTimeout(() => ($("say").dataset.hidden = "true"), seconds * 1000);
}

// ---------------------------------------------------------------- moving without passing through things
function pushOut(position, form, own = null) { // own: the solid that is this body itself. It wears the chains, so they do not stop it
  for (const solid of solids) {
    const { box } = solid;
    if (solid === own || (own && solid.thin) || !inTheWay(solid, position, form)) continue;
    if (solid.round) {
      const dx = position.x - solid.centre.x, dz = position.z - solid.centre.z;
      const distance = Math.hypot(dx, dz), wanted = solid.radius + roomFor(solid, form);
      if (distance >= wanted) continue;
      const k = distance ? wanted / distance : 0;
      position.x = solid.centre.x + (distance ? dx * k : wanted);
      position.z = solid.centre.z + dz * k;
      continue;
    }
    const nearX = Math.max(box.min.x, Math.min(position.x, box.max.x)), nearZ = Math.max(box.min.z, Math.min(position.z, box.max.z));
    const dx = position.x - nearX, dz = position.z - nearZ, distance = Math.hypot(dx, dz);
    if (distance >= form.radius) continue;
    if (distance > 1e-6) {
      position.x = nearX + (dx / distance) * form.radius;
      position.z = nearZ + (dz / distance) * form.radius;
    } else {
      // The middle is inside the box: leave by the nearest side
      const ways = [[position.x - box.min.x, "x", box.min.x - form.radius], [box.max.x - position.x, "x", box.max.x + form.radius], [position.z - box.min.z, "z", box.min.z - form.radius], [box.max.z - position.z, "z", box.max.z + form.radius]];
      const [, axis, value] = ways.sort((a, b) => a[0] - b[0])[0];
      position[axis] = value;
    }
  }
}

const inTheWay = (solid, position, form) => solid.box.max.y > position.y + (form.up ?? STEP_UP) && solid.box.min.y < position.y + ((solid.thin && form.ducks) || form.height);
function isClear(position, form) {
  return solids.every((solid) => {
    if (!inTheWay(solid, position, form)) return true;
    const { box } = solid;
    const gap = solid.round ? Math.hypot(position.x - solid.centre.x, position.z - solid.centre.z) - solid.radius : Math.hypot(Math.max(box.min.x - position.x, 0, position.x - box.max.x), Math.max(box.min.z - position.z, 0, position.z - box.max.z));
    return gap > roomFor(solid, form) - (solid.thin ? 0.12 : 0.01); // a chain moves, and gives way a little
  });
}

// The nearest place where a bigger body fits, without going through anything to get there
function findRoom(from, form) {
  const place = from.clone(), way = new THREE.Vector3(), line = new THREE.Ray(), cut = new THREE.Vector3();
  for (let far = 0; far < 2.2; far += 0.1) {
    for (let i = 0; i < (far ? 32 : 1); i++) {
      way.set(Math.sin((i * Math.PI) / 16), 0, Math.cos((i * Math.PI) / 16));
      place.copy(from).addScaledVector(way, far);
      if (!isClear(place, form)) continue;
      const free = solids.every((solid) => {
        if (!inTheWay(solid, from, form)) return true;
        line.set(from, way).origin.y = (solid.box.min.y + solid.box.max.y) / 2;
        return !line.intersectBox(solid.box, cut) || cut.distanceTo(line.origin) > far;
      });
      if (free) return place;
    }
  }
  return null;
}

function groundUnder(position, up = STEP_UP) {
  let height = -Infinity;
  const inside = (box) => position.x >= box.min.x && position.x <= box.max.x && position.z >= box.min.z && position.z <= box.max.z;
  for (const box of grounds) if (inside(box)) height = Math.max(height, box.max.y);
  for (const solid of solids) {
    if (solid.thin || solid.box.max.y > position.y + up) continue; // nobody stands on a hanging chain
    const on = solid.round ? Math.hypot(position.x - solid.centre.x, position.z - solid.centre.z) <= solid.radius : inside(solid.box);
    if (on) height = Math.max(height, solid.box.max.y);
  }
  return height;
}

// ---------------------------------------------------------------- the three actions
function breakUp(solid, from = player.position) {
  solids.splice(solids.indexOf(solid), 1);
  const i = blockers.findIndex((b) => b.object === solid.object);
  if (i >= 0) blockers.splice(i, 1);
  const { name } = solid.object;
  if (shadows[name]) shadows[name].visible = false;
  for (const bit of ([corridor, power].find((place) => place.mine.has(solid)) ?? dress).shatter(name, from)) {
    pieces.push(bit);
    scene.add(bit.piece);
  }
  if (solid.role === "crate") captive.crateBroke(name, solid.box.getCenter(new THREE.Vector3()));
}

// The place on a thing that is nearest to somebody
function nearestOn({ box, round, centre, radius }, from, to) {
  if (!round) return box.clampPoint(from, to);
  const x = from.x - centre.x, z = from.z - centre.z, far = Math.hypot(x, z) || 1, k = Math.min(1, radius / far);
  return to.set(centre.x + x * k, Math.max(box.min.y, Math.min(box.max.y, from.y)), centre.z + z * k);
}

// The nearest thing that can break, in front of him or in front of the camera: a body that stands still does not turn with the view,
// but the blow goes to what the player looks at. In a pile of crates the top one goes first, so none is left hanging in the air.
function findTarget(form) {
  const facing = new THREE.Vector3(-Math.sin(player.turn), 0, -Math.cos(player.turn)), looking = new THREE.Vector3(-Math.sin(look.yaw), 0, -Math.cos(look.yaw));
  const found = [];
  for (const solid of solids) {
    if (!["crate", "breakable_by_haddad", "valve", "guard"].includes(solid.role) || solid.box.min.y > player.position.y + form.height || solid.box.max.y < player.position.y + 0.1) continue; // not what he stands on
    const near = nearestOn(solid, player.position, new THREE.Vector3()).setY(player.position.y);
    const way = near.clone().sub(player.position);
    const distance = way.length();
    if (distance > form.reach + (solid.role === "guard" && player.form === "haddad" ? 1.2 : 0)) continue; // he runs towards him
    if (distance > form.radius * 0.5 && way.normalize().dot(facing) < 0.35 && way.dot(looking) < 0.6) continue;
    found.push({ solid, near, distance });
  }
  return found.sort((a, b) => Math.round((a.distance - b.distance) * 100) || b.solid.box.max.y - a.solid.box.max.y)[0];
}

function hit() {
  if (change.on || player.busy || player.goes || player.thrown || player.stun || me().jump.on) return;
  if (player.form === "saeq") {
    if (!saeq.swing()) return;
    const plug = power.target(player.position, player.turn) ?? power.target(player.position, look.yaw);
    player.goal = null;
    player.aim = plug ? Math.atan2(player.position.x - plug.x, player.position.z - plug.z) : player.turn;
    return;
  }
  const form = FORMS[player.form];
  const target = findTarget(form), creature = me();
  if (target ? target.solid.role === "valve" : corridor.offer()?.kind === "wheel" && Math.cos(player.turn) < -0.4) return corridor.turnWheel(); // nobody shuts a valve with his fist
  let lean = 0;
  if (target && form.low) {
    const { min, max } = target.solid.box, from = player.position.y + creature.hitHeight;
    lean = Math.min(0.65, Math.max(0, from - Math.max(max.y - 0.1, min.y)) / creature.hitReach);
  }
  if (!creature.swing(lean)) return;
  player.goal = null;
  if (!target) return void (player.aim = player.turn);
  const at = target.solid.role === "crate" ? target.solid.box.getCenter(new THREE.Vector3()) : target.near;
  player.aim = Math.atan2(player.position.x - at.x, player.position.z - at.z) + form.side;
  if (form.step) player.goal = target.solid;
  // what breaks, and when, is up to the fist: see strike
}

// Called along the path of the fist during a blow. True = it met something, and the blow has landed.
let shake = 0;
const shakeBy = (much) => (shake = Math.max(shake, much));
const calm = matchMedia("(prefers-reduced-motion: reduce)");
function strike(fist) {
  const touched = solids.filter((s) => !s.thin && !(s.role === "guard" && player.form === "saeq") && s.box.max.y > player.position.y + STEP_UP && (s.round ? Math.max(Math.hypot(fist.x - s.centre.x, fist.z - s.centre.z) - s.radius, fist.y - s.box.max.y) : s.box.distanceToPoint(fist)) < (s.role === "guard" && player.form === "haddad" ? AT_THE_GUARD : FIST_SIZE));
  if (!touched.length) return false;
  if (touched.some((s) => s.role === "guard")) { // Haddad's fist goes on through him, the one of the hero comes back
    shake = player.form === "haddad" ? 1 : 0.25;
    if (!hall.punched(player.form)) me().recoil();
    return true;
  }
  const wall = touched.find((s) => s.role === "breakable_by_haddad"), crate = touched.find((s) => s.role === "crate"), places = [corridor, power, hall], own = touched.find((s) => s.role && places.some((place) => place.mine.has(s)));
  if (player.form === "saeq") return saeq.recoil(), true; // his hand is not made for that
  shake = 1;
  if (wall && player.form === "hero") {
    shake = 0.25;
    me().recoil();
    say(wall.talk?.strong ?? (player.met ? "This wall is too strong for you. Transform into Haddad first." : "This wall is too strong for you. But not for him."));
  } else if (wall) {
    breakUp(wall, fist);
    const down = wall.talk?.down ?? "The wall is down! Get out through the gap.";
    if (down) say(down); // the power room says it itself
  } else if (crate) {
    const pile = solids.filter((s) => s.role === "crate" && s.box.min.x < crate.box.max.x && s.box.max.x > crate.box.min.x && s.box.min.z < crate.box.max.z && s.box.max.z > crate.box.min.z);
    breakUp(pile.sort((a, b) => b.box.max.y - a.box.max.y)[0], fist);
  } else {
    shake = 0.4;
    me().recoil();
    if (own) places.find((place) => place.mine.has(own)).struck(own, player.form);
  }
  return true;
}

// How a body keeps its hands out of walls: the way back out for an arm from `from` to `tip`, or null when nothing is in its way
const arm = new THREE.Ray(), entry = new THREE.Vector3(), out = new THREE.Vector3();
function wayOut(from, tip) {
  const far = arm.set(from, out.subVectors(tip, from).normalize()).origin.distanceTo(tip);
  const { hand } = FORMS[player.form];
  let most = 0;
  for (const { box, thin, round, centre, radius } of solids) {
    if (thin) { // a hanging chain: sideways, away from it
      const x = tip.x - centre.x, z = tip.z - centre.z, near = Math.hypot(x, z), deep = radius + hand - near;
      if (deep > most && near > 1e-4 && tip.y > box.min.y - hand && tip.y < box.max.y + hand) (most = deep), out.set(x / near, 0, z / near);
      continue;
    }
    if (box.max.y <= STEP_UP) { // the platform: up
      const deep = box.max.y + hand * 0.4 - tip.y;
      if (deep > most && (round ? Math.hypot(tip.x - centre.x, tip.z - centre.z) < radius + hand * 0.4 : box.distanceToPoint(tip) < hand * 0.4)) (most = deep), out.set(0, 1, 0);
      continue;
    }
    if (box.max.y < tip.y || box.containsPoint(from) || !arm.intersectBox(box, entry) || entry.distanceTo(from) > far) continue;
    box.clampPoint(from, entry); // the place on this thing that is nearest to the shoulder
    const x = from.x - entry.x, z = from.z - entry.z, near = Math.hypot(x, z);
    if (near < 1e-4) continue;
    const deep = ((entry.x - tip.x) * x + (entry.z - tip.z) * z) / near + 0.05;
    if (deep > most) (most = deep), out.set(x / near, 0, z / near);
  }
  return most ? out.multiplyScalar(most) : null;
}

const other = () => (player.form === "hero" ? player.choice : "hero");
let partner = "haddad"; // the monster of the last change. From one monster to the next: the one he was
// Where the other body would stand if they changed now. The bigger one may need a step away from a wall
function placeForOther(to = other()) {
  const waiting = solids.findIndex((s) => s.role === "waiting");
  const kept = waiting >= 0 ? solids.splice(waiting, 1) : []; // he is about to become the player
  const place = findRoom(player.position, FORMS[to]);
  solids.push(...kept);
  return place;
}

// The bodies change places at once
function swapBodies(place = placeForOther(), to = other()) {
  if (!place) return false;
  const waiting = solids.findIndex((s) => s.role === "waiting");
  if (waiting >= 0) solids.splice(waiting, 1);
  player.form = to;
  if (to !== "hero") player.choice = to;
  player.met = true;
  player.goal = null;
  for (const creature of [hero, haddad, saeq]) creature === saeq && !power.met || creature.stop();
  player.position.copy(place);
  player.velocity.set(0, 0, 0);
  player.spin = 0;
  showForm();
  return true;
}

// The change as the player sees it: he pushes the dial, the light runs over him, a flash, and the other body stands there
let changePlace, slipping = false;
const busyNow = () => Boolean(me().swinging || change.on || player.busy || player.goes || player.thrown || player.stun || power.holds || me().jump.on);
// What stands in the way of this body here, or null
function whyNot(to) {
  if (!player.met) return "Your watch is empty.";
  if (to === "haddad" && player.position.y > STEP_UP) return "This will not hold Haddad. Get down first.";
  if (player.form === "haddad" && corridor.hot(player.position, 0.35)) return "Not in the steam! Only Haddad can stand it.";
  if (placeForOther(to)) return null;
  return to === "haddad" && (corridor.small(player.position) || power.small(player.position)) ? "This place is too small for Haddad." : "Not enough space to transform. Step away from the wall.";
}
function transform(to = other()) {
  if (busyNow()) return; // finish the blow first
  const no = whyNot(to);
  if (no) return say(no);
  changePlace = placeForOther(to);
  player.goal = null;
  player.aim = player.turn;
  partner = player.form === "hero" ? to : player.form;
  change.start(to, false, hero.pressTime, player.form);
  if (player.form === "hero") hero.pushDial();
}

function inTheFlash() {
  if (change.to === "watch") {
    if (partner === "saeq") hero.letGo(), power.taken();
    else captive.taken();
    if (MONSTERS.filter(owns).length > 1) wheelWish = { left: 6, after: 1.4, newest: partner }; // who does he want to be now?
    return;
  }
  swapBodies(placeForOther(change.to) ?? changePlace, change.to);
  slipping = true;
  if (player.form === "hero") hero.letGo(true); // his finger is still on the watch
  else shake = player.form === "haddad" ? 1 : 0.4;
}

// What the bodies do in the light: the monster bends over it, or leaves its place and goes into the watch
function moveInTheLight() {
  if (!change.live) return;
  const { charge, since, first } = change, inside = MONSTERS.filter(owns).length, monster = creatureOf(partner);
  if (player.form !== "hero") me().bow = since < 0 ? 0.55 * smooth(charge * 1.4) : 0.6 * (1 - smooth(since / 0.6));
  hero.lamps.light(player.form === "hero" ? inside + Math.round((10 - inside) * (since < 0 ? charge : 1 - smooth(since / 0.5))) : inside);
  if (!first || owns(partner)) return;
  const gone = smooth((charge - 0.22) / 0.7);
  hero.heart.getWorldPosition(spot);
  monster.body.position.lerp(spot, gone * gone).y += 0.9 * Math.sin(Math.PI * gone) * (1 - gone);
  monster.body.scale.setScalar(Math.max(0.01, 1 - gone));
  monster.heart.getWorldPosition(spot);
  monster.glow.set(spot, 0.2 + 3.4 * smooth(charge * 2.2), charge ? 0.6 + 3 * charge : 0);
}

// He comes to himself somewhere else, while the screen is dark (guard_hall.js)
function wakeHero(place, turn) {
  wheel.close();
  wheelWish = picked = null;
  hero.stop();
  hero.curl = hero.bow = 0;
  hero.hands = null;
  Object.assign(player, { thrown: null, busy: null, goes: null, goal: null, spin: 0, turn, aim: turn });
  player.velocity.set(0, 0, 0);
  player.position.copy(place);
  Object.assign(look, { yaw: turn, pitch: -0.16 });
  slip.set(0, 0, 0);
}

// Knocked back through the air. way: a flat direction
function throwHero(way) {
  if (player.thrown || player.form !== "hero" || change.on) return;
  hero.stop();
  hero.hands = player.busy = player.goes = player.goal = null;
  player.aim = player.turn;
  player.velocity.set(0, 0, 0);
  const front = -way.x * -Math.sin(player.turn) - way.z * -Math.cos(player.turn); // does he see it coming?
  player.thrown = { way: way.clone(), y: hero.body.position.y, up: 1.75, time: 0, landed: 0, fold: front > -0.2 ? 1 : -0.45 };
  shake = 1;
}

function fly(dt) {
  const { thrown } = player;
  thrown.time += dt;
  if (thrown.landed) {
    thrown.landed += dt;
    hero.curl = thrown.fold * (1 - smooth(thrown.landed / 0.4));
    if (thrown.landed > 0.4) (player.thrown = null), (hero.curl = 0);
  } else {
    thrown.up -= 9.8 * dt;
    thrown.y += thrown.up * dt;
    hero.curl = thrown.fold * smooth(thrown.time / 0.12);
    if (thrown.up < 0 && thrown.y <= player.position.y) (thrown.landed = 1e-4), (shake = 0.4);
  }
  hero.bow = 0.55 * hero.curl;
}

// ---------------------------------------------------------------- jumping
let asked = 0; // seconds a press of the button still counts: a moment too early is right too
const jumpUp = () => (asked = 0.2);
function tryJump(dt) {
  asked -= dt;
  const creature = me(), { jump } = creature;
  if (change.on || player.busy || player.goes || player.thrown || player.stun || jump.on || !creature.free) return;
  asked = 0;
  player.goal = null;
  creature.swinging = false;
  jump.from = player.position.y;
  jump.start(Boolean(creature.run) && player.velocity.length() > 2);
}

// How high he can get before his head is at a ceiling or a lintel
function headroom({ x, y, z }, { height, radius }) {
  const wide = Math.min(radius, 0.5) - 0.18; // a blocker is 18 cm bigger than what it stands for
  let top = Infinity;
  for (const { box: { min, max } } of blockers) if (min.y + 0.18 > y + height - 0.15 && x + wide > min.x && x - wide < max.x && z + wide > min.z && z - wide < max.z) top = Math.min(top, min.y + 0.18);
  return top - height - 0.03;
}

// He comes down beside something: away from it, before its side is in the way
function slideOff(dt, { radius }, base) {
  const { position } = player;
  for (const { box, round, centre, radius: thick, thin } of solids) {
    if (thin || box.max.y < base + STEP_UP || box.max.y > position.y + 0.35) continue;
    const dx = position.x - (round ? centre.x : Math.max(box.min.x, Math.min(position.x, box.max.x))), dz = position.z - (round ? centre.z : Math.max(box.min.z, Math.min(position.z, box.max.z)));
    const long = Math.hypot(dx, dz), far = long - (round ? thick : 0);
    if (far <= 1e-6 || far >= radius) continue;
    const much = Math.min(radius - far, 1.6 * dt) / long;
    (position.x += dx * much), (position.z += dz * much);
  }
}
const high = { floor: () => player.position.y, things: (x, z, reach) => ground.things(x, z, reach).filter((thing) => thing.top > player.position.y + 0.05) }; // what the feet meet on top of a crate
// A gap too narrow for him, like the one between a desk and a wall, does not swallow him: he stays on the edge of what is next to it
const below = new THREE.Vector3();
function footing(position, form, up) {
  const under = groundUnder(position, up);
  if (position.y - under <= STEP_UP) return under;
  let edge = under;
  for (const { box, round, centre, radius, thin } of solids) {
    if (thin || box.max.y <= edge + STEP_UP || box.max.y > position.y + up) continue;
    const far = round ? Math.hypot(position.x - centre.x, position.z - centre.z) - radius : Math.hypot(Math.max(box.min.x - position.x, 0, position.x - box.max.x), Math.max(box.min.z - position.z, 0, position.z - box.max.z));
    if (far < form.radius) edge = box.max.y;
  }
  if (edge === under) return under;
  below.copy(position).y = under;
  for (let i = 0; i < 3; i++) pushOut(below, form);
  return isClear(below, form) ? under : edge;
}

let lowered = 0; // metres: the camera does not go up and down with all of a jump

// The camera turns to something that must not be missed. The player can still look away
function lookAt(at, dt) {
  const k = 1 - Math.exp(-dt * 3);
  look.yaw += wrap(Math.atan2(player.position.x - at.x, player.position.z - at.z) - look.yaw) * k;
  look.pitch += (-0.12 - look.pitch) * k;
}

// The camera goes round to one side while his hands are at work
function lookFrom(yaw, pitch, dt) {
  const k = 1 - Math.exp(-dt * 3.2);
  look.yaw += wrap(yaw - look.yaw) * k;
  look.pitch += (pitch - look.pitch) * k;
}

function use() {
  if (change.on || me().swinging || player.busy || player.goes || player.thrown || me().jump.on) return;
  if (captive.use() || corridor.use() || power.use() || hall.use()) {
    if (player.busy) player.aim = player.busy.aim;
    return;
  }
  const door = solids.find((s) => s.role === "door");
  if (door && door.box.distanceToPoint(player.position.clone().setY(1)) < 1.4) say("The door is locked from outside. Find another way out.");
  else say("Nothing to use here.", 1.5);
}

// ---------------------------------------------------------------- one step of the game
const wish = new THREE.Vector3(), wanted = new THREE.Vector3(), eye = new THREE.Vector3(), back = new THREE.Vector3(), ray = new THREE.Ray(), spot = new THREE.Vector3();
const slip = new THREE.Vector3(), lastEye = new THREE.Vector3(), middleOf = new THREE.Vector3();
let zoom = FORMS.hero.camera, wishFar = zoom; // metres from the eye to the camera: as it is, and as it would be without walls
const ELBOW = 0.25; // metres the eye keeps from a wall beside it. Any closer, and the camera has no way back from there
let share = 1; // how much of the way to his right shoulder the camera takes: in a narrow place it looks over his head
const smooth = (t) => (t = Math.max(0, Math.min(1, t))) * t * (3 - 2 * t), wrap = (angle) => Math.atan2(Math.sin(angle), Math.cos(angle));

function freeWay(from, direction, far) {
  ray.set(from, direction);
  for (const { box } of blockers) if (!box.containsPoint(from) && ray.intersectBox(box, spot)) far = Math.min(far, spot.distanceTo(from));
  return Math.max(0, far - 0.06); // never quite touching, or the next look from there would start inside the wall
}

// How far the camera may stand from the eye. room: up to the nearest wall or the floor. calm: the same, but it also looks to both
// sides, so that it begins to come closer before the corner of a wall is in the way. Then it glides and does not jump.
const ASIDE = [0.05, 0.1, 0.16, 0.23, 0.31, 0.4, 0.5, 0.62, 0.76, 0.92, 1.1], GLIDE = 3; // radians, and metres it may come closer in a radian
const platform = { x: 0, z: 0, y: 0, radius: 0 }, aside = new THREE.Vector3(); // y: its top. Filled when the room has loaded
function cameraRoom(from, yaw, pitch, far) {
  const flat = Math.cos(pitch), towards = (yaw) => aside.set(Math.sin(yaw) * flat, -Math.sin(pitch), Math.cos(yaw) * flat);
  const way = towards(yaw);
  let soft = far;
  if (way.y < 0) { // looking up: it stays over the floor, and over the platform
    const { x, z } = platform, t = Math.max(0, Math.min(1, ((x - from.x) * way.x + (z - from.z) * way.z) / (flat * flat * far)));
    const near = Math.hypot(from.x + way.x * far * t - x, from.z + way.z * far * t - z) - platform.radius;
    const high = from.y - platform.y * smooth(1 - near / 1.5);
    (soft = Math.min(far, Math.max(0.3, (high - 0.22) / -way.y))), (far = Math.min(far, Math.max(0.3, (high - 0.08) / -way.y)));
  }
  const room = freeWay(from, way, far);
  let calm = Math.min(room, soft);
  for (const k of ASIDE) {
    if (GLIDE * k + 0.3 >= calm) break;
    calm = Math.min(calm, GLIDE * k + freeWay(from, towards(yaw + k), far), GLIDE * k + freeWay(from, towards(yaw - k), far));
  }
  return { room, calm };
}

// Over the edge of a step he goes slowly, and along the edge he keeps to one side instead of limping with one foot up
function mindTheStep(wish, { x, z }, form) {
  for (const thing of ground.things(x, z, form.edge[0] + (form.speed ** 2 - form.climb ** 2) / 2 / form.brake)) {
    if (!thing.climb) continue;
    const far = thing.far(x, z), fast = wish.length();
    thing.way(x, z, spot);
    const off = wish.x * spot.x + wish.z * spot.z, ahead = off < 0 ? far : -far; // metres to the edge, less than 0 once he is past it
    if (Math.abs(off) < 0.35 * fast) {
      if (Math.abs(far) < form.radius) wish.addScaledVector(spot, (far < 0 ? -0.5 : 0.5) * fast);
    } else if (ahead > -form.edge[1]) wish.setLength(Math.min(fast, Math.sqrt(form.climb ** 2 + 2 * form.brake * Math.max(0, ahead - form.edge[0]))));
  }
}

// Turn towards a direction, slowly at first and at the end, and only as far as his legs allow. Returns what is left of the way
function turnTo(who, target, dt, most, legs = null) {
  let left = wrap(target - who.turn);
  const side = who.round || who.spin;
  if (Math.abs(left) > 2.4 && left * side < 0) left += 2 * Math.PI * Math.sign(side); // straight behind him: go on the way he began
  const change = (most * dt) / 0.12;
  if (legs) most = Math.min(most, legs.room(Math.sign(left)) * 10);
  const wants = Math.max(-most, Math.min(most, left * 8));
  who.spin += Math.max(-change, Math.min(change, wants - who.spin));
  if (Math.abs(who.spin * dt) >= Math.abs(left) && who.spin * left >= 0) (who.turn += left), (who.spin = 0), (left = 0);
  else (who.turn += who.spin * dt), (left -= who.spin * dt);
  return left;
}

// One moment of walking: he turns to where he wants to go, and goes where he looks. With his back to it he turns on the spot first.
const course = new THREE.Vector3();
function drive(who, push, dt, form) {
  course.copy(push);
  let left = 0, { quick } = form;
  if (push.lengthSq() > (0.1 * form.speed) ** 2) {
    mindTheStep(course, who.position, form);
    const fast = course.length(), now = who.velocity.length(), to = Math.atan2(-course.x, -course.z);
    if (Math.abs(wrap(to - who.turn)) < 2.4) who.round = 0;
    else if (form.slows && who.legs) who.round ||= who.legs.side(); // right round: the way that suits his feet
    left = turnTo(who, to, dt, form.spin * (1 - (form.heavy ?? 0.6) * Math.min(1, now / form.speed)), who.legs); // the faster he goes, the wider the turn
    if (Math.abs(left) > 0.03) {
      const off = Math.abs(left), share = form.slows ? (off < 1.2 ? 1 - 0.35 * (off / 1.2) ** 2 : 0.65 * (1.75 - off) / 0.55) : (Math.cos(left) - 0.15) / 0.65;
      course.set(-Math.sin(who.turn), 0, -Math.cos(who.turn)).multiplyScalar(fast * Math.max(0, Math.min(1, share)));
      if (course.lengthSq() > 0.01) mindTheStep(course, who.position, form);
      if (form.slows && off > 1.75) quick = form.slows;
    }
    if (form.bend && Math.abs(who.spin) > 1) course.setLength(Math.min(course.length(), form.bend / Math.abs(who.spin))); // nobody runs round a coin at full speed
  } else who.spin *= Math.exp(-dt * 25), (who.turn += who.spin * dt);
  who.velocity.lerp(course, 1 - Math.exp(-dt * quick));
  return left;
}

// Where he will be in a moment if he keeps going, so that a foot in the air knows where to land
const soon = { legs: null, position: new THREE.Vector3(), velocity: new THREE.Vector3(), turn: 0, spin: 0, round: 0 };
const veer = { last: 0, rate: 0, on: false }, bends = new THREE.Vector3(), upwards = new THREE.Vector3(0, 1, 0); // how fast the way he wants to go turns round by itself, radians a second: with the mouse, or with a thumb that circles
function watchTheWay(dt) {
  const goes = wanted.lengthSq() > 0.01, to = Math.atan2(-wanted.x, -wanted.z), by = goes && veer.on && dt ? wrap(to - veer.last) : 0;
  veer.rate += ((Math.abs(by) < 0.4 && dt ? Math.max(-5, Math.min(5, by / dt)) : 0) - veer.rate) * (1 - Math.exp(-dt * 12)); // another key is a new way, not a bend
  Object.assign(veer, { last: to, on: goes });
}
function later(seconds, who = player, push = wanted, form = FORMS[player.form], own = null) {
  const parts = Math.max(1, Math.ceil(seconds / 0.05)), dt = seconds / parts;
  soon.position.copy(who.position);
  soon.velocity.copy(who.velocity);
  Object.assign(soon, { turn: who.turn, spin: who.spin, round: who.round });
  for (let i = 0; i < parts; i++) {
    drive(soon, who === player && Math.abs(veer.rate) > 0.2 ? bends.copy(push).applyAxisAngle(upwards, veer.rate * dt * (i + 1)) : push, dt, form);
    soon.position.addScaledVector(soon.velocity, dt);
    pushOut(soon.position, form, own);
  }
  const { x: vx, z: vz } = soon.velocity, fast = Math.hypot(vx, vz);
  return { x: soon.position.x, z: soon.position.z, yaw: soon.turn, vx, vz, stop: form.slows && fast > 0.6 && vx * course.x + vz * course.z < 0.1 * fast * fast ? fast / form.slows : 0 }; // stop: metres until he stands, if he brakes
}

// The same for small steps to the side: he goes on as he moves now
const drift = (seconds) => ({ x: player.position.x + player.velocity.x * Math.min(seconds, 0.3), z: player.position.z + player.velocity.z * Math.min(seconds, 0.3), yaw: player.turn, vx: player.velocity.x, vz: player.velocity.z, stop: 0 });

function step(dt) {
  for (const body of Object.values(bodies)) body.scale.setScalar(1); // the change makes a body bigger or smaller only for the eye, after everything is worked out
  change.update(dt, inTheFlash);
  hero.bow = player.form === "hero" && !change.on ? hero.bow + (0.95 * captive.duck() - hero.bow) * (1 - Math.exp(-dt * 11)) : 0;
  if (player.thrown) fly(dt);
  const { busy, goes } = player, flies = player.thrown && !player.thrown.landed;
  if (busy) {
    if (busy.then && (busy.time += dt) >= busy.when) busy.then(), (busy.then = null);
    else if (!busy.then && (busy.time += dt) > busy.long) player.busy = hero.hands = haddad.hands = null;
  }
  const form = FORMS[player.form];
  let x = input.x + (keys.has("KeyD") || keys.has("ArrowRight")) - (keys.has("KeyA") || keys.has("ArrowLeft"));
  let y = input.y + (keys.has("KeyW") || keys.has("ArrowUp")) - (keys.has("KeyS") || keys.has("ArrowDown"));
  const much = Math.hypot(x, y);
  if (much > 1) (x /= much), (y /= much);
  if (keys.has("ShiftLeft") || keys.has("ShiftRight")) (x *= me().walkSpeed / form.speed), (y *= me().walkSpeed / form.speed); // a light push on the touch stick does the same
  const s = Math.sin(look.yaw), c = Math.cos(look.yaw);
  wish.set(x * c - y * s, 0, -x * s - y * c).multiplyScalar(form.speed);
  if (asked > 0) tryJump(dt);
  if (picked) followPick(dt);
  if (wheelWish) followAsk(dt);
  const creature = me(), { jump } = creature, hops = jump.on && !jump.runs, rooted = creature.swinging || change.on || busy || player.thrown || player.stun > 0; // both feet stay planted during a blow and a change
  if (rooted) {
    wish.set(0, 0, 0);
    const left = creature.hitTime - creature.hit.time; // until the fist lands
    if (player.goal && !creature.struck && left > 0.03) {
      if (player.goal.role === "guard" && left > 0.12) player.aim = Math.atan2(player.position.x - player.goal.centre.x, player.position.z - player.goal.centre.z) + form.side; // he does not stand still
      nearestOn(player.goal, player.position, spot).sub(player.position).y = 0;
      const far = spot.length() - form.step;
      if (far > 0) wish.copy(spot).setLength(far / Math.max(0.08, left));
    }
    if (busy?.stand) wish.subVectors(busy.stand, player.position).setY(0).multiplyScalar(5).clampLength(0, 1.1);
    else if (busy) { // the last bit to the lock
      const far = spot.subVectors(busy.at, player.position).setY(0).length() - 0.6;
      if (far > 0) wish.copy(spot).setLength(Math.min(1.1, far * 5));
    }
  } else if (goes) { // up to the thing, and he looks at it all the way. A new push on the stick calls it off
    wish.subVectors(goes.to, player.position).setY(0);
    const far = wish.length();
    goes.free ||= much < 0.1;
    if ((goes.free && much > 0.3) || (goes.left -= dt) < 0) player.goes = null;
    if (far < (goes.left < 0 ? 0.25 : 0.06) && Math.abs(wrap(goes.aim - player.turn)) < 0.15) (player.goes = null), goes.then();
    wish.multiplyScalar(4).clampLength(0, 1.25);
  }
  wanted.copy(wish);
  watchTheWay(dt);
  let left = 0; // of a turn, radians
  if (rooted) {
    left = turnTo(player, player.aim, dt, form.spin * 2);
    if (flies) player.velocity.copy(player.thrown.way).multiplyScalar(3.9);
    else player.velocity.lerp(wish, 1 - Math.exp(-dt * form.quick * 2));
  } else if (goes) {
    left = turnTo(player, goes.aim, dt, form.spin);
    player.velocity.lerp(wish, 1 - Math.exp(-dt * 9));
  } else if (jump.flies) { // in the air he can only steer a little
    if (much > 0.1) left = turnTo(player, Math.atan2(-wish.x, -wish.z), dt, form.spin * 0.35);
    player.velocity.lerp(wish, 1 - Math.exp(-dt * (much > 0.1 ? 1.5 : 0.3)));
  } else if (hops) { // with both feet on the floor he pushes himself off, forwards if he wants to go somewhere, or he has just landed
    if (much > 0.1 && jump.stage === "bend") left = turnTo(player, Math.atan2(-wish.x, -wish.z), dt, form.spin);
    player.velocity.lerp(spot.copy(wish).multiplyScalar(jump.stage === "land" ? 0 : jump.time < jump.down ? 0.25 : 0.85), 1 - Math.exp(-dt * (jump.stage === "land" ? 12 : 20)));
  } else if (captive.mode === "tearing" && much < 0.1) { // he watches it
    left = turnTo(player, Math.atan2(player.position.x - captive.beast.position.x, player.position.z - captive.beast.position.z), dt, form.spin * 0.5, player.legs);
    player.velocity.lerp(wish, 1 - Math.exp(-dt * form.quick));
  } else left = drive(player, wish, dt, form);
  const { x: fromX, z: fromZ } = player.position;
  player.position.addScaledVector(player.velocity, dt);
  const base = jump.base ?? 0, fits = jump.flies ? { ...form, up: Math.max(base + STEP_UP - player.position.y, form.jump.tuck) } : form; // up: how high things can be that he gets his feet over
  if (jump.flies && jump.up < 0) slideOff(dt, form, base);
  pushOut(player.position, fits);
  pushOut(player.position, fits); // a second time for corners
  if (hero.pressing && player.form === "hero") pushOut(player.position, { ...form, radius: form.radius + 0.16 * smooth(change.time / 0.15) }); // his elbows need a little more room
  if (!isClear(player.position, fits)) (player.position.x = fromX), (player.position.z = fromZ); // a gap that is too narrow: stay where you were

  const under = (jump.base = footing(player.position, form, fits.up ?? STEP_UP)), flew = jump.flies, deep = player.position.y - under;
  if (player.thrown) player.position.y = under; // the body itself follows its feet (feet.js)
  else if (!flew && deep > STEP_UP) (jump.from = player.position.y), jump.fall(Boolean(creature.run) && player.velocity.length() > 2, Math.sqrt(deep / 4.9)); // over the edge of a crate
  else player.position.y = jump.move(dt, player.position.y, under, flew ? headroom(player.position, form) : Infinity);
  if (flew && !jump.flies) {
    sound.play("land", 0, player.form === "haddad" ? 1 : 0.3);
    if (player.form === "haddad") shake = 1;
  }

  const { body } = creature;
  body.position.copy(player.position);
  if (flies) body.position.y = Math.max(player.position.y, player.thrown.y);
  body.rotation.y = player.turn;
  creature.update(dt, dt && !player.thrown && !hops && !goes ? Math.hypot(player.position.x - fromX, player.position.z - fromZ) / dt : 0, (much > 0.1 && !rooted && !hops && !goes) || (jump.flies && jump.runs), strike, wayOut, flies || jump.flies ? null : player.position.y > STEP_UP ? high : ground, player.position.y, goes ? drift : later, { shuffle: Boolean(goes), aim: player.turn + left, spin: player.spin, pace: form.pace, keeps: form.keeps, girth: form.girth, cadence: form.cadence, will: wanted.length() });
  creature.shadow.position.y = 0.012 + under - body.position.y; // it stays on the floor
  if (!captive.over) captive.update(dt);
  corridor.update(dt);
  power.update(dt);
  hall.update(dt);
  moveInTheLight();
  showHint();

  for (let i = pieces.length - 1; i >= 0; i--) {
    const p = pieces[i];
    p.speed.y -= 9.8 * dt;
    p.piece.position.addScaledVector(p.speed, dt);
    const { rotation } = p.piece;
    (rotation.x += p.spin.x * dt), (rotation.y += p.spin.y * dt), (rotation.z += p.spin.z * dt);
    if (p.piece.position.y < p.rest) (p.piece.position.y = p.rest), p.speed.multiplyScalar(0.3), p.spin.multiplyScalar(0.3);
    if (p.life < 0.4) p.piece.scale.setScalar(Math.max(0.01, p.life / 0.4));
    if ((p.life -= dt) < 0) scene.remove(p.piece), p.piece.children[0].geometry.dispose(), pieces.splice(i, 1);
  }
  if (dress.open === 1 && !dress.seen && !pieces.length && !captive.over) (dress.seen = true), dress.mirrorRoom(scene, Object.values(bodies)); // the water shows the gap too
  if (!player.out && player.position.z < -8.6) {
    player.out = true;
    say("You are out of the chain room. Now find a way out of this lab.", 5);
  }

  // The camera stands behind the right shoulder and comes closer when a wall is in the way
  // During a change it goes round to his left side, down to the watch
  const { view } = change;
  let { yaw, pitch } = look;
  if (view) {
    const from = Math.atan2(Math.sin(yaw - player.turn), Math.cos(yaw - player.turn)), side = (from > 0.6 ? from - 2 * Math.PI : from); // 0: seen from behind, less than 0: from his left
    yaw += view * Math.max(-1.1, Math.min(1.1, Math.max(-2.5, Math.min(change.first ? -0.6 : -0.95, side)) - side));
    pitch += view * (-0.34 - pitch);
  }
  lowered += ((jump.flies ? 0.55 * (body.position.y - jump.from) : 0) - lowered) * (1 - Math.exp(-dt * 10));
  eye.copy(body.position).y += form.eye - 0.2 * view - lowered;
  back.set(Math.cos(yaw), 0, -Math.sin(yaw));
  share += (Math.min(corridor.wide(body.position), power.wide(body.position)) - share) * (1 - Math.exp(-dt * 7));
  const beside = smooth(wheel.out); // while the wheel is out he stands lower and further to the left, or the faces would hide him and his watch
  if (beside) eye.y += Math.max(0, freeWay(eye, upwards, 0.24 * form.height * beside + ELBOW) - ELBOW);
  eye.addScaledVector(back, Math.max(0, freeWay(eye, back, form.shoulder * (1 - view) * share * (1 + 0.9 * beside) + ELBOW) - ELBOW));
  if (slipping) (slip.subVectors(lastEye, eye)), (slipping = false); // the other body stands somewhere else and is taller: go there, do not jump
  if (slip.lengthSq() > 1e-5) {
    slip.multiplyScalar(Math.exp(-dt * 7));
    const far = slip.length();
    eye.addScaledVector(back.copy(slip).divideScalar(far), freeWay(eye, back, far));
  }
  lastEye.copy(eye);
  back.set(Math.sin(yaw) * Math.cos(pitch), -Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch));
  wishFar += (Math.min(corridor.roomBehind(eye, back), form.camera + view * ((player.form === "haddad" ? 3.2 : change.first ? 2 : 1.4) - form.camera)) - wishFar) * (1 - Math.exp(-dt * 8));
  const { room, calm } = cameraRoom(eye, yaw, pitch, wishFar);
  zoom = Math.min(room, zoom + (calm - zoom) * (1 - Math.exp(-dt * (calm < zoom ? 24 : 3.5))));
  camera.position.copy(eye).addScaledVector(back, zoom);
  camera.lookAt(eye);
  if (shake > 0.01) {
    shake *= Math.exp(-dt * 9);
    if (!calm.matches) camera.position.add(spot.randomDirection().multiplyScalar(0.05 * shake)); // stays far inside the 18 cm it keeps from walls
  }
  body.visible = zoom > form.hide;
  if (change.live) {
    middleOf.copy(body.position).y += form.height * 0.55;
    body.scale.setScalar(change.scale);
  }
  change.show(camera, creature, player.form === partner ? hero : creatureOf(partner), middleOf);
  dress.update(dt, camera, player.position, calm.matches);
  corridor.lightBodies(dt);
  corridor.clear(camera);
  power.clear(camera);
}

// ---------------------------------------------------------------- keyboard and mouse
const turnBy = (dx, dy, speed) => {
  look.yaw -= dx * speed;
  look.pitch = Math.max(-1.1, Math.min(0.55, look.pitch - dy * speed));
};
const ACTIONS = { hit, change: openWatch, use, jump: jumpUp };
const showSound = () => ($("sound").textContent = sound.off ? "Sound off" : "Sound on");
function mute(off) {
  sound.turn(off);
  showSound();
}
showSound();
$("sound").addEventListener("click", (event) => {
  mute(!sound.off);
  event.currentTarget.blur(); // or the space bar would press it again
});
addEventListener("keydown", (event) => {
  if (event.ctrlKey || event.metaKey || event.altKey) return;
  if (/^Arrow|^Space$/.test(event.code)) event.preventDefault();
  if (event.repeat) return;
  keys.add(event.code); // the place of the key, so an Arabic keyboard works too
  if (WATCH_KEYS.has(event.code)) (watchKey = wheel.on ? null : event.timeStamp), event.code === "KeyQ" || MONSTERS.some(owns) ? openWatch() : use(); // nobody in the watch yet: then E may as well be a hand
  if (event.code === "KeyF" || event.code === "Enter") use();
  if (event.code === "Escape") wheel.close();
  if (event.code === "Space") jumpUp();
  if (event.code === "KeyM") mute(!sound.off);
  const number = /^(Digit|Numpad)\d$/.test(event.code) && MONSTERS[(Number(event.code.at(-1)) + 9) % 10]; // 0 is the tenth
  if (number) pick(number);
});
const WATCH_KEYS = new Set(["KeyE", "KeyQ"]); // Q was the key before there was a wheel, and hands remember it
let watchKey = null; // since when one of them is down, if it opened the wheel
addEventListener("keyup", (event) => {
  keys.delete(event.code);
  if (WATCH_KEYS.has(event.code) && wheel.on && wheel.aimed && wheel.aimed !== "hero" && watchKey !== null && event.timeStamp - watchKey > HOLD) wheel.take(); // held, pointed, let go. Without pointing at a monster it stays open: in the middle is where everybody starts
});
addEventListener("blur", () => (keys.clear(), wheel.close()));

let noLock = !canvas.requestPointerLock; // some browsers refuse to hold the mouse: then dragging turns the view
let drag = null;
document.addEventListener("pointerlockerror", () => (noLock = true));
document.addEventListener("mousemove", (event) => document.pointerLockElement === canvas && (wheel.on ? wheel.turn(event.movementX, event.movementY) : turnBy(event.movementX, event.movementY, LOOK_SPEED.mouse)));

// ---------------------------------------------------------------- touch
const stick = { id: null, x: 0, y: 0 };
const REACH = 46;
function moveStick(event) {
  let dx = event.clientX - stick.x, dy = event.clientY - stick.y;
  const far = Math.hypot(dx, dy);
  if (far > REACH) (dx *= REACH / far), (dy *= REACH / far);
  $("knob").style.transform = `translate(${dx}px, ${dy}px)`;
  const strength = Math.min(1, far / REACH);
  const live = strength < 0.15 ? 0 : 1;
  input.x = (live * dx) / REACH;
  input.y = (live * -dy) / REACH;
}
function dropStick() {
  stick.id = null;
  input.x = input.y = 0;
  $("knob").style.transform = "";
  $("stick").removeAttribute("style");
}

canvas.addEventListener("pointerdown", (event) => {
  if (event.pointerType === "touch") {
    document.body.classList.add("touch");
    if (event.clientX < innerWidth * 0.45 && stick.id === null) {
      Object.assign(stick, { id: event.pointerId, x: event.clientX, y: event.clientY });
      Object.assign($("stick").style, { left: `${event.clientX}px`, top: `${event.clientY}px` });
      return moveStick(event);
    }
    if (!drag) drag = { id: event.pointerId, x: event.clientX, y: event.clientY, speed: LOOK_SPEED.touch };
    return;
  }
  canvas.focus({ preventScroll: true });
  if (wheel.on) return event.button ? wheel.close() : wheel.aimed || wheel.out === 1 ? wheel.take() : undefined; // a blow that was meant for something else does not close it
  if (event.button !== 0) return;
  if (document.pointerLockElement === canvas) return hit();
  drag = { id: event.pointerId, x: event.clientX, y: event.clientY, speed: LOOK_SPEED.mouse * 1.6, moved: 0 };
  if (!noLock) Promise.resolve(canvas.requestPointerLock()).catch(() => (noLock = true));
});
addEventListener("pointermove", (event) => {
  if (event.pointerId === stick.id) return moveStick(event);
  if (event.pointerId !== drag?.id || document.pointerLockElement) return;
  const dx = event.clientX - drag.x, dy = event.clientY - drag.y;
  drag.moved += Math.abs(dx) + Math.abs(dy);
  turnBy(dx, dy, drag.speed);
  (drag.x = event.clientX), (drag.y = event.clientY);
});
for (const kind of ["pointerup", "pointercancel"]) {
  addEventListener(kind, (event) => {
    if (event.pointerId === stick.id) return dropStick();
    if (event.pointerId !== drag?.id) return;
    if (kind === "pointerup" && noLock && event.pointerType !== "touch" && drag.moved < 5) hit(); // a click without a drag
    drag = null;
  });
}
for (const [id, action] of Object.entries(ACTIONS)) {
  $(id).addEventListener("pointerdown", (event) => {
    event.preventDefault();
    action(event);
  });
}
addEventListener("contextmenu", (event) => event.preventDefault());
if (matchMedia("(pointer: coarse)").matches) document.body.classList.add("touch");

// ---------------------------------------------------------------- run
// As sharp as the device can keep up with. Two slow seconds take away some pixels. If that made it no quicker, the pixels
// were not the reason and come back. Five quick seconds give a few back, but for a minute not as many as were too much.
const sharp = { slow: 0, quick: 0, most: SHARPEST, forget: 0, from: 0, fps: 0, rest: 0 };
function keepUp(fps, now) {
  const at = renderer.getPixelRatio();
  if (now > sharp.forget) sharp.most = SHARPEST;
  sharp.slow = fps < 45 ? sharp.slow + 1 : 0;
  sharp.quick = fps > 56 ? sharp.quick + 1 : 0;
  if (sharp.slow >= 2) {
    sharp.slow = 0;
    if (sharp.from && fps < sharp.fps * 1.08) {
      renderer.setPixelRatio(sharp.from);
      (sharp.from = 0), (sharp.rest = now + 30000);
    } else if (at > BLURRIEST && now > sharp.rest) {
      (sharp.from = at), (sharp.fps = fps), (sharp.most = at * 0.95), (sharp.forget = now + 60000);
      renderer.setPixelRatio(Math.max(BLURRIEST, at * 0.85));
    }
  } else if (sharp.quick >= 5) {
    (sharp.quick = 0), (sharp.from = 0);
    if (at * 1.08 <= sharp.most) renderer.setPixelRatio(at * 1.08);
  }
}

// dt: real seconds, also while the game stands still for the wheel
function followWheel(dt) {
  const { body, heart } = me();
  wheel.update(dt, camera, heart, body.visible);
  if (!wheel.out && hero.hands === raiseWatch) hero.hands = null;
}

let frames = 0, since = 0, before = 0;
function frame(now) {
  if (now - before < 9.5) return; // a screen with 120 pictures a second: every second one is enough, and a phone stays cool
  const dt = Math.min(0.05, (now - before) / 1000 || 0);
  before = now;
  step(dt * wheel.pace);
  followWheel(dt);
  renderer.render(scene, camera);
  frames++;
  if (now - since > 1000) {
    const fps = (frames * 1000) / (now - since);
    if (now - since < 1500) keepUp(fps, now); // a longer second means the page was in the back
    $("stats").textContent = `${Math.round(fps)} fps · ${renderer.info.render.triangles.toLocaleString("en-US")} tris · ${renderer.info.render.calls} draws`;
    (frames = 0), (since = now);
  }
}

try {
  say("Loading…", 600);
  THREE.DefaultLoadingManager.onProgress = (file, done, all) => say(`Loading… ${Math.round((100 * done) / Math.max(all, 28))}%`, 600); // counts files, not bytes
  await loadRoom();
  THREE.DefaultLoadingManager.onProgress = undefined;
  captive.begin();
  showForm();
  dress.mirrorRoom(scene, Object.values(bodies));
  renderer.compile(scene, camera); // the light of the change too, so the first one does not stop the picture
  const start = new URLSearchParams(location.search), both = start.has("both"), caught = start.has("guard"), later = both || caught || start.has("power"), straight = later || start.has("corridor"); // /game/?corridor starts after the puzzle: Haddad in front of the cracked wall. /game/?power: the last door is down. /game/?both: the same with both monsters in the watch. /game/?guard: in the passage in front of the hall of the guard, with both monsters
  if (straight) {
    captive.skip();
    if (later) {
      for (const name of ["cracked_wall", "power_door"]) breakUp(solids.find((s) => s.object.name === name));
      for (const { piece } of pieces.splice(0)) scene.remove(piece);
      corridor.skip();
      player.out = true;
    }
    swapBodies(later ? new THREE.Vector3(18.6, 0, -9.6) : new THREE.Vector3(-0.5, 0, -5.9));
    look.yaw = player.turn = player.aim = later ? -Math.PI / 2 : 0;
    if (both) {
      for (const one of power.generators) power.shutDown(one);
      power.taken();
    }
    if (caught) {
      breakUp(solids.find((s) => s.object.name === "capsule_glass"));
      for (const { piece } of pieces.splice(0)) scene.remove(piece);
      power.skip();
      swapBodies(hall.wakes, "hero");
      wakeHero(hall.wakes, -Math.PI / 2);
    }
  }
  window.game = { dress, player, look, input, keys, solids, grounds, lines, captive, corridor, power, hall, pick, wheel, openWatch, followWheel, chains: captive.locks.map(({ rope }) => ({ name: rope.name, dots: rope.points, radius: RADIUS, rope })), blockers, starts, bodies, camera, renderer, scene, step, hit, jump: jumpUp, transform, swapBodies, change, use, hero, haddad, saeq, pieces, sound, FORMS, keepUp, SHARPEST, BLURRIEST, get zoom() { return zoom; }, get eye() { return lastEye; } }; // for tests from the console
  renderer.setAnimationLoop(frame);
  if (!later) say(straight ? "This wall is cracked. Hit it." : "Something is chained up in here. Find a way to free it.", 6);
} catch (error) {
  say("The room could not load. Check that the server is running, then refresh the page.", 60);
  console.error(error);
}
