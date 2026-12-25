// The puzzle of the chain room: Haddad is locked to four chains. The key is in one of the crates behind him. The player opens
// three locks, the key breaks in the rusty fourth one, and Haddad tears that chain apart himself. Then he goes into the watch,
// because the player holds it out to him. main.js moves the player and hands in what this file needs from the game.
import * as THREE from "three";
import { asLine, Chains, RADIUS, Rope, roomOf } from "./chains.js";

const CUFFS = { // the bone that carries it, metres along that bone, and how much longer than the straight way its chain is
  RightForeArm: { at: 0.45, slack: 0.42 }, LeftForeArm: { at: 0.47, slack: 0.42 },
  RightLeg: { at: 0.41, slack: 0.55 }, LeftLeg: { at: 0.41, slack: 0.55 },
};
const CUFF = { x: 0.148, z: 0.176, reach: 0.06 }; // half as wide as a cuff is, and how far its eye stands out
const AWAKE = 6.3; // metres: closer than this he fights his chains
const TOO_CLOSE = 2.75, FAR_ENOUGH = 2.4; // metres from his middle: he strikes, and how near he comes once he is free
const ANGER = [1, 0.7, 0.3, 0.1]; // after every lock that opens he understands a little more
const FRONT = Math.PI; // he looks at the door
const TWIST = 1; // radians he can turn away from that before the chains stop him
const PULLS = [[1.3, 2.0, 0.55], [2.35, 3.15, 0.75], [3.5, 4.4, 1]], SNAP = 4.15, STANDS = 5.4; // seconds of the last chain: from, to and how hard he pulls, when it breaks, when he stands again
const UNLOCK = { long: 1.05, turn: 0.55 }; // seconds the hand is at a lock, and when the key turns
const smooth = (t) => (t = Math.max(0, Math.min(1, t))) * t * (3 - 2 * t);
const wrap = (angle) => Math.atan2(Math.sin(angle), Math.cos(angle));
const v = new THREE.Vector3(), w = new THREE.Vector3(), to = new THREE.Vector3(), q = new THREE.Quaternion(), m = new THREE.Matrix4(), n = new THREE.Matrix4(), one = new THREE.Vector3(1, 1, 1);
const UP = new THREE.Vector3(0, 1, 0);

export class Captive {
  // game: { scene, dress, hero, haddad, player, solids, lines, platform, ground, form, shadow, calm, groundUnder, pushOut, turnTo, drive, say, sound, shake, throwHero, look }
  // file: models/chain_room_look/props.glb, places: the four chains of models/chain_room.glb, crates: their names
  constructor(game, file, places, crates) {
    Object.assign(this, game, { game, mode: "chained", time: 0, open: 0, frame: 0, lunge: 1.5, cooldown: 0, side: 1, nod: 0, greeted: false, tasks: 0 });
    const home = this.haddad.body.position;
    this.home = home.clone();
    this.beast = { position: home.clone(), velocity: new THREE.Vector3(), turn: FRONT, spin: 0, legs: this.haddad.feet };
    this.wish = new THREE.Vector3();
    this.drag = { Left: new THREE.Vector3(), Right: new THREE.Vector3() }; // what the chains do to his arms, metres
    this.dt = 0;
    this.key = { state: "hidden", crate: crates[Math.floor(Math.random() * crates.length)], broken: 0, crates: crates.length, time: 0, from: new THREE.Vector3(), goal: new THREE.Vector3() };
    this.build(file, places);
    this.haddad.hands = (arm) => this.hands(arm);
    this.own = { role: "waiting", object: this.haddad.body, round: true, centre: this.beast.position, radius: 0.8, box: new THREE.Box3() };
    this.solids.push(this.own);
    this.boxes();
  }

  build(file, places) {
    const { scene, dress, haddad } = this, part = {};
    file.scene.traverse((o) => o.isMesh && (part[o.name] = o.geometry));
    const iron = (name, colour) => dress.moving(new THREE.MeshLambertMaterial({ map: dress.maps[name].colour, color: colour, vertexColors: true }));
    const rust = iron("rust", "#e8d5c8"), steel = iron("iron", "#d9d2cc");
    part.link.rotateX(Math.PI / 2); // long along x, flat in z
    this.chains = new Chains(scene, part.link, rust, this.shadow, roomOf(this.platform));
    haddad.body.position.copy(this.home);
    haddad.body.rotation.y = FRONT;
    haddad.update(0, 0);
    haddad.body.updateMatrixWorld(true);
    this.locks = places.map((object, i) => {
      const { ring, lock, holds, rusted } = object.userData, at = ([x, y, z]) => new THREE.Vector3(x, z, -y); // Blender has z up
      const bone = haddad.body.getObjectByName(`mixamorig${holds}`), { at: along, slack } = CUFFS[holds], from = at(ring);
      // The eye of the cuff sits where the chain comes from
      const way = bone.worldToLocal(v.copy(from)).setY(0).normalize().clone(), far = 1 / Math.hypot(way.x / CUFF.x, way.z / CUFF.z);
      const cuff = { bone, along, eye: way.clone().multiplyScalar(far + CUFF.reach).setY(along), turn: new THREE.Matrix4().makeRotationY(Math.atan2(-way.z, way.x)).setPosition(way.x * far, along, way.z * far), free: false, position: new THREE.Vector3(), quaternion: new THREE.Quaternion() };
      const rope = this.chains.add(new Rope(object.name, at(lock), from, bone.localToWorld(v.copy(cuff.eye)), slack));
      const left = from.x < 0;
      return { name: object.name, i, holds, side: /Arm/.test(holds) ? holds.replace("ForeArm", "") : null, rusted, at: at(lock), ring: from, rope, cuff, open: false, position: at(lock).add(v.set(0, -0.055, 0)), quaternion: new THREE.Quaternion().setFromAxisAngle(UP, left ? Math.PI / 2 : -Math.PI / 2), speed: new THREE.Vector3(), swung: 0, falls: false, rest: 0 };
    });
    const many = (geometry, material) => {
      const mesh = new THREE.InstancedMesh(geometry, material, 4);
      mesh.frustumCulled = false;
      scene.add(mesh);
      return mesh;
    };
    this.cuffs = many(part.cuff, steel);
    this.eyes = many(part.eye, steel);
    this.bodies = many(part.lock_body, steel);
    this.shackles = many(part.lock_bow, steel);
    this.key.mesh = new THREE.Mesh(part.key, dress.moving(new THREE.MeshPhongMaterial({ color: "#c8953a", specular: "#ffdf9a", shininess: 60, emissive: "#3a2205" })));
    this.key.glint = new THREE.Sprite(new THREE.SpriteMaterial({ map: this.shadow.map, color: "#ffb545", transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneFactor }));
    this.flare = this.key.glint.clone(); // where the last chain breaks
    this.flare.material = this.key.glint.material.clone();
    this.key.mesh.visible = this.key.glint.visible = this.flare.visible = false;
    scene.add(this.key.mesh, this.key.glint, this.flare);

    const floor = this.floor = (x, z) => (Math.hypot(x - this.platform.x, z - this.platform.z) < this.platform.radius ? this.platform.y : 0);
    this.chains.build(floor);
    this.chains.settle(3, this.around);
    for (const { rope } of this.locks) {
      this.lines.push(asLine(rope, floor));
      for (const centre of rope.points.slice(rope.below + 1)) this.solids.push({ box: new THREE.Box3(), role: "chain", round: true, thin: true, centre, radius: RADIUS, object: this.chains.links });
    }
  }

  // Bodies push the links that hang out of their way
  around = (p) => {
    for (const [body, wide, low, high] of [[this.beast.position, 0.36, 0.95, 2.1], [this.player.position, 0.2, 0.45, 1.6]]) {
      if (body === this.beast.position && this.mode === "done") continue;
      const x = p.x - body.x, z = p.z - body.z, far = x * x + z * z, up = p.y - body.y;
      if (far > wide * wide || up < low || up > high || far < 1e-8) continue;
      const k = (wide / Math.sqrt(far) - 1) * 0.12; // gently: a tight chain must not be torn apart
      (p.x += x * k), (p.z += z * k);
    }
  };

  // What the game bumps into follows the chains and him
  boxes() {
    const { x, y, z } = this.beast.position;
    this.own.box.min.set(x - 0.8, y, z - 0.8);
    this.own.box.max.set(x + 0.8, y + 2.4, z + 0.8);
    for (const solid of this.solids) {
      const { box, thin, centre } = solid;
      if (!thin) continue;
      const rx = centre.x - this.platform.x, rz = centre.z - this.platform.z, k = 1 - 0.3 / Math.max(0.3, Math.hypot(rx, rz));
      const floor = this.floor(this.platform.x + rx * k, this.platform.z + rz * k), lies = (solid.lies = centre.y - floor < 0.33); // a chain over the edge of the platform lies too
      box.min.set(centre.x - RADIUS, centre.y - 0.08, centre.z - RADIUS);
      box.max.set(centre.x + RADIUS, lies ? floor + 0.05 : centre.y + 0.08, centre.z + RADIUS);
    }
    this.frame++;
    for (const line of this.lines) line.refresh(this.frame);
  }

  // How far the player has to bend down here to get through under a chain: 0 to 1
  duck() {
    const { position } = this.player;
    let low = 1.8;
    if (this.player.form === "hero" && !this.over) for (const { rope } of this.locks) for (let i = rope.below + 1; i <= rope.last; i++) {
      const p = rope.points[i], y = p.y - position.y;
      if (y > 1.15 && y < low && Math.abs(p.x - position.x) < 0.5 && Math.abs(p.z - position.z) < 0.5 && Math.hypot(p.x - position.x, p.z - position.z) < 0.5) low = y;
    }
    return Math.max(0, Math.min(1, (1.8 - low) / 0.42));
  }

  get anger() { return this.mode === "chained" ? ANGER[this.open] : 0; }
  get far() { return Math.hypot(this.player.position.x - this.beast.position.x, this.player.position.z - this.beast.position.z); }
  eye(lock, out) { return lock.cuff.bone.localToWorld(out.copy(lock.cuff.eye)); }

  // Where his wrists have to be: no chain gets longer than it is, and for the last one he takes it in both hands
  hands(arm) {
    const lock = this.locks.find((l) => l.side === arm.side), at = arm.hand.getWorldPosition(w), drag = this.drag[arm.side];
    let much = 0;
    if (!lock.open) {
      const eye = this.eye(lock, v), far = eye.distanceTo(lock.ring), long = lock.rope.long + 0.03;
      to.set(0, 0, 0);
      if (far > long) to.subVectors(lock.ring, eye).multiplyScalar((far - long) / far);
      drag.lerp(to, 1 - Math.exp(-this.dt * 11)); // an arm is heavy: it does not tremble with every link
    } else drag.multiplyScalar(Math.exp(-this.dt * 7)); // the chain is loose: the arm comes down by itself, it does not jump
    if (drag.lengthSq() > 1e-5) at.add(drag), (much = 1);
    if (this.mode === "tearing" && this.grip > 0) {
      const { ring, rope, side } = this.last, along = to.subVectors(this.hold, ring).normalize();
      at.lerp(v.copy(ring).addScaledVector(along, rope.long - (arm.side === side ? 0.12 : 0.5)), this.grip);
      much = 1;
    }
    return much ? { at, much } : null;
  }

  // ---------------------------------------------------------------- what the player can do here
  // The nearest thing to use, or null: { kind, lock, text }
  offer() {
    const { player, mode } = this;
    if (mode === "done" || player.form !== "hero" || player.busy || player.thrown) return null;
    if (mode === "free") return this.far < 4.2 && this.time > 1 ? { kind: "watch", text: "Hold out the watch" } : null;
    if (mode !== "chained") return null;
    const lock = this.locks.find((l) => !l.open && Math.hypot(l.at.x - player.position.x, l.at.z - player.position.z) < 1.35);
    return lock ? { kind: "lock", lock, text: this.key.state === "taken" ? "Open the lock" : "Look at the lock" } : null;
  }

  // One line that says what to do next
  get task() {
    const { mode, key, open } = this;
    if (mode === "done") return this.dress.opening ? "" : this.player.form === "haddad" ? "Break the cracked wall" : "Transform and break the cracked wall";
    if (mode === "free") return "Hold out the watch to him";
    if (mode === "tearing") return "Stand back";
    return key.state === "taken" ? `Open the locks on the walls  ${open}/4` : key.state === "dropped" ? "Pick up the key" : "Find the key to his chains";
  }

  use() {
    const offer = this.offer(), { say, player, key } = this;
    if (!offer) return false;
    if (offer.kind === "watch") {
      this.give();
      return true;
    }
    const { lock } = offer;
    if (key.state !== "taken") return say("Locked. The key must be somewhere in this room."), this.sound.play("rattle"), true;
    const stuck = lock.rusted && this.open < 3;
    player.busy = { time: 0, long: UNLOCK.long, at: lock.position.clone().add(v.set(0, -0.09, 0)), aim: Math.atan2(player.position.x - lock.at.x, player.position.z - lock.at.z), when: UNLOCK.turn, then: null };
    const { busy } = player, { hero } = this;
    hero.hands = (arm) => (arm.side === "Right" && player.busy === busy ? { at: busy.at, much: smooth(busy.time / 0.4) * (1 - smooth((busy.time - 0.75) / 0.3)) } : null);
    busy.then = () => (stuck ? this.jam() : lock.rusted ? this.breakKey(lock) : this.unlock(lock));
    return true;
  }

  jam() {
    this.sound.play("rattle");
    this.say("This lock is full of rust. Open the others first.");
  }

  unlock(lock) {
    lock.open = lock.falls = true;
    lock.speed.set(lock.at.x < 0 ? 0.9 : -0.9, 0.6, 0);
    lock.rope.letGo(0, lock.rope.below);
    this.open++;
    this.sound.play("unlock");
    this.sound.play("fall", 0.25);
    this.lunge = 2.5;
    this.say(["", "One lock open. Three to go.", "Two locks open. He is watching you now.", "Three locks open. He understands. One more!"][this.open], 3.5);
  }

  breakKey(lock) {
    this.key.state = "broken";
    this.last = lock;
    this.mode = "tearing";
    this.time = 0;
    this.grip = 0;
    this.hold = this.eye(lock, new THREE.Vector3());
    this.sound.play("snap");
    this.say("The key broke in the rusty lock!", 2.5);
  }

  // A crate went to pieces. In one of them was the key, but never in the first
  crateBroke(name, at) {
    const { key, player } = this;
    if (key.state !== "hidden") return;
    if (name === key.crate && !key.broken++) return void (key.crate = null);
    if (key.crate && name !== key.crate) return void key.broken++;
    key.state = "dropped";
    key.time = 0;
    key.from.copy(at);
    key.goal.subVectors(at, player.position).setY(0).normalize().multiplyScalar(0.42).add(player.position).setY(0.02);
    key.mesh.visible = key.glint.visible = true;
    this.say("A key!", 2);
  }

  // He goes into the watch: the light of the change does the rest
  give() {
    const { player, hero, change, beast } = this.game.now();
    player.goal = null;
    player.aim = Math.atan2(player.position.x - beast.position.x, player.position.z - beast.position.z);
    this.mode = "going";
    this.time = 0;
    change.start("watch", true, hero.pressTime);
    hero.pushDial();
    hero.hands = (arm) => (arm.side === "Left" ? this.holdOut(arm) : null);
  }

  // The arm with the watch, stretched out to him
  holdOut(arm) {
    const { hero, player } = this, { change } = this.game.now(), since = change.time - hero.pressTime - 0.2, much = smooth(since / 0.4) * (1 - smooth((change.since - 0.15) / 0.5));
    if (change.to !== "watch" || (since > 1 && much <= 0)) hero.hands = null;
    if (!(much > 0)) return null;
    const x = -Math.sin(player.turn), z = -Math.cos(player.turn);
    return { at: arm.upper.getWorldPosition(w).add(v.set(x * 0.5 - z * 0.06, 0.02, z * 0.5 + x * 0.06)), much };
  }

  // The flash: he is in the watch
  taken() {
    this.done();
    this.hero.letGo();
    this.say(document.body.classList.contains("touch") ? "Haddad is in your watch. Tap Change to become him." : "Haddad is in your watch. Press E to become him.", 6);
  }

  done() {
    this.mode = "done";
    this.time = 0;
    this.haddad.hands = null;
    this.haddad.stop();
    this.haddad.bow = 0;
    this.player.met = true;
    const i = this.solids.indexOf(this.own);
    if (i >= 0) this.solids.splice(i, 1);
    for (const lock of this.locks) this.unhand(lock);
    this.game.showForm();
  }

  // Nobody comes back to this room: nothing of it is drawn or worked out any more
  close() {
    this.over = true;
    for (const thing of [this.chains.links, this.chains.shadows, this.cuffs, this.eyes, this.bodies, this.shackles, this.key.mesh, this.key.glint, this.flare]) thing.visible = false;
  }

  // The cuff opens and stays at the end of its chain
  unhand(lock) {
    const { cuff, rope } = lock;
    if (cuff.free) return;
    cuff.free = true;
    cuff.bone.matrixWorld.decompose(cuff.position, cuff.quaternion, v);
    rope.letGo(rope.last);
  }

  // For the tests: everything is over at once
  skip() {
    if (this.mode === "done") return;
    for (const lock of this.locks) {
      lock.open = true;
      if (lock.rusted) (lock.rope.cut = lock.rope.below + 1), lock.rope.letGo(lock.rope.below + 1, lock.rope.last);
      else (lock.falls = true), lock.rope.letGo(0, lock.rope.last);
    }
    this.open = 4;
    this.key.state = "broken";
    this.key.mesh.visible = this.key.glint.visible = false;
    this.done();
    this.chains.settle(3);
    for (let t = 0; t < 2; t += 1 / 60) this.things(1 / 60);
    this.boxes();
  }

  // Before the first picture: he takes his place and the chains come to rest on him, or they would whip through the room
  begin() {
    for (let t = 0; t < 1.5; t += 1 / 60) this.update(1 / 60);
    for (let t = 0; t < 1; t += 1 / 60) this.chains.update(1 / 60, this.around);
    this.time = 0;
  }

  // ---------------------------------------------------------------- every picture
  update(dt) {
    this.dt = dt;
    this.time += dt;
    const { mode, haddad, beast } = this;
    if (mode !== "done") {
      if (mode === "chained") this.fight(dt);
      else if (mode === "tearing") this.tear(dt);
      else if (mode === "free") this.follow(dt);
      else this.leave(dt);
      haddad.bow = this.nod;
      for (const lock of this.locks) if (!lock.cuff.free) lock.rope.hold(lock.rope.last, this.eye(lock, v));
    }
    this.chains.update(dt, this.around);
    this.things(dt);
    this.boxes();
  }

  // He stays where he is and looks at something, with small steps of his feet. push: metres a second
  stand(dt, yaw, much, push = null) {
    const { beast, haddad, form } = this;
    beast.velocity.lerp(push ?? v.set(0, 0, 0), 1 - Math.exp(-dt * 9));
    beast.position.addScaledVector(beast.velocity, dt);
    this.leash(dt);
    this.pushOut(beast.position, form, this.own);
    beast.position.y = this.groundUnder(beast.position);
    const left = this.turnTo(beast, yaw, dt, form.spin * much, haddad.feet);
    this.place(dt, 0, false, (seconds) => ({ x: beast.position.x + beast.velocity.x * Math.min(seconds, 0.3), z: beast.position.z + beast.velocity.z * Math.min(seconds, 0.3), yaw: beast.turn }), { aim: beast.turn + left, spin: beast.spin, pace: form.pace, gaze: this.gaze, shuffle: true });
  }

  // A chain that is as long as it can be pulls him back
  leash(dt) {
    const { position, velocity } = this.beast;
    for (const { open, rope, ring, cuff } of this.locks) {
      if (open || cuff.free) continue;
      const over = to.subVectors(ring, rope.points[rope.last]).length() - rope.long - 0.02;
      if (over <= 0) continue;
      to.setY(0).normalize();
      position.addScaledVector(to, over * (1 - Math.exp(-dt * 14)));
      const away = velocity.dot(to);
      if (away < 0) velocity.addScaledVector(to, -away);
    }
  }

  place(dt, speed, walks, later, turn) {
    const { haddad, beast } = this;
    haddad.body.position.copy(beast.position);
    haddad.body.rotation.y = beast.turn;
    haddad.update(dt, speed, walks, (fist) => this.touch(fist), null, this.ground, beast.position.y, later, turn);
    haddad.body.updateMatrixWorld(true);
  }

  // Which way the player is, seen from him. Behind his back he keeps looking over the same shoulder
  get towards() {
    const { beast, player } = this;
    return Math.atan2(beast.position.x - player.position.x, beast.position.z - player.position.z);
  }

  fight(dt) {
    const { beast, player, haddad, home, anger } = this, { far, towards } = this;
    let off = wrap(towards - FRONT);
    if (Math.abs(off) > 2.4 && off * this.side < 0) off += 2 * Math.PI * this.side;
    else this.side = Math.sign(off) || 1;
    const yaw = FRONT + Math.max(-TWIST, Math.min(TWIST, off)), awake = far < AWAKE;
    this.gaze = FRONT + off;
    // Again and again he throws himself against the chains
    this.lunge -= dt;
    if (this.lunge < -1.1) this.lunge = 1.2 + 1.6 / anger + Math.random();
    const pulls = awake && this.lunge < 0 && this.lunge > -0.9 ? 1 : 0;
    if (pulls && !this.pulled) this.sound.play("growl", 0, 0.35 + 0.65 * anger), this.sound.play("rattle", 0.18);
    this.pulled = pulls;
    if (awake && !this.greeted) {
      this.greeted = true;
      this.lunge = 0;
    }
    const reach = haddad.swinging ? 0.8 : (awake ? 0.22 + 0.5 * pulls : 0) * anger;
    this.wish.set(home.x - Math.sin(yaw) * reach, 0, home.z - Math.cos(yaw) * reach).sub(beast.position).setY(0).multiplyScalar(4).clampLength(0, 1.7);
    this.nod += ((awake ? 0.1 + 0.26 * pulls : 0) * anger - this.nod) * (1 - Math.exp(-dt * 6));
    this.cooldown -= dt;
    if (far < TOO_CLOSE && this.open < 2 && this.cooldown < 0 && !player.thrown && Math.abs(wrap(towards - beast.turn)) < 0.9 && haddad.swing(0.12)) {
      this.cooldown = 1.6;
      this.sound.play("growl", 0, 1);
      this.struck = false;
    }
    if (haddad.swinging && !this.struck && haddad.hit.time > haddad.hitTime && far < TOO_CLOSE + 0.1) this.knock();
    this.stand(dt, yaw, haddad.swinging ? 0.3 : 0.55, this.wish);
  }

  // His fist on its way: the player is what it can meet
  touch(fist) {
    const { position } = this.player;
    if (this.mode !== "chained" || this.struck || Math.hypot(fist.x - position.x, fist.z - position.z) > 0.42 || fist.y > position.y + 1.75) return false;
    this.knock();
    return true;
  }

  knock() {
    this.struck = true;
    const { beast, player } = this;
    this.throwHero(v.subVectors(player.position, beast.position).setY(0).normalize());
    this.sound.play("thud");
    this.say("Too close! Stay near the walls, his chains do not reach that far.", 3.5);
  }

  // The last chain: he takes it in both hands, leans back three times, and it breaks
  tear(dt) {
    const { beast, haddad, last, form, time } = this, { ring, rope } = last;
    v.subVectors(beast.position, ring).setY(0).normalize();
    const yaw = Math.atan2(v.x, v.z);
    let pull = 0;
    for (const [from, end, hard] of PULLS) if (time > from && time < end) pull = hard * smooth((time - from) / 0.3) * (end > SNAP ? 1 : 1 - smooth((time - end + 0.25) / 0.25));
    const broken = time >= SNAP, held = beast.position.y + 1.32, flat = Math.sqrt(rope.long ** 2 - (ring.y - held) ** 2);
    if (pull > 0.05 && !this.pulled && !broken) this.sound.play("strain", 0, pull), this.sound.play("growl", 0.05, 0.5 + 0.5 * pull), this.shake(0.25 * pull);
    this.pulled = pull > 0.05;
    this.gaze = yaw;
    if (!broken) {
      this.grip = smooth((time - 0.55) / 0.6);
      const back = flat + 0.58 + 0.3 * pull;
      this.wish.set(ring.x + v.x * back, 0, ring.z + v.z * back).sub(beast.position).setY(0).multiplyScalar(5).clampLength(0, 1.5);
      this.nod += (0.12 * (1 - pull) - 0.8 * pull - this.nod) * (1 - Math.exp(-dt * 7));
      // The place in front of him where the chain ends, on the straight line from the ring
      this.hold.set(ring.x + v.x * flat, held, ring.z + v.z * flat);
      this.game.lookAt(beast.position, dt);
    } else {
      if (rope.cut < 0) this.snap(v);
      const s = time - SNAP;
      this.grip = 1 - smooth(s / 0.35);
      this.flare.visible = s < 0.22;
      this.flare.scale.setScalar(0.5 + 6 * s);
      this.flare.material.opacity = Math.max(0, 1 - s / 0.2);
      this.wish.copy(v).multiplyScalar(1.5 * Math.exp(-s * 5));
      this.nod = -0.8 * (1 - smooth(s / 0.35)) + 0.3 * smooth(s / 0.45) * (1 - smooth((s - 0.5) / 0.6));
    }
    this.stand(dt, yaw, 0.8, this.wish);
    if (time > STANDS) {
      Object.assign(this, { mode: "free", time: 0, grip: 0 });
      this.say("He is free, and he is not angry with you.", 3.5);
    }
  }

  // He bows his head. When the light takes hold of him the cuffs open
  leave(dt) {
    this.nod += (0.42 - this.nod) * (1 - Math.exp(-dt * 4));
    this.gaze = this.towards;
    this.stand(dt, this.beast.turn, 0);
    this.game.lookAt(this.beast.position, dt);
    if (this.game.now().change.charge > 0.2) for (const lock of this.locks) this.unhand(lock);
  }

  snap(away) {
    const { rope } = this.last, long = rope.points.length;
    rope.cut = rope.below + 1;
    rope.letGo(rope.below + 1);
    this.last.open = true;
    this.open = 4;
    for (let i = rope.cut + 1; i < long; i++) {
      const k = 1 - (i - rope.cut) / (long - rope.cut);
      rope.kick(i, away.x * (2 + 9 * k), 0.8 + 3.4 * k, away.z * (2 + 9 * k) + 2.2 * k);
    }
    this.flare.position.copy(rope.points[rope.cut]);
    this.flare.visible = true;
    this.sound.play("break");
    this.sound.play("fall", 0.35);
    this.shake(1);
  }

  // Free: he comes to the player and waits there
  follow(dt) {
    const { beast, form, player, haddad, far, towards } = this;
    this.gaze = towards;
    const near = far < (this.near ? 3.3 : FAR_ENOUGH);
    this.near = near;
    this.nod += ((near ? 0.16 : 0.05) - this.nod) * (1 - Math.exp(-dt * 3));
    if (this.time < 0.8 || near) return this.stand(dt, towards, 0.5);
    this.wish.set(-Math.sin(towards), 0, -Math.cos(towards)).multiplyScalar(1.45 * Math.min(1, (far - FAR_ENOUGH) / 0.5 + 0.35));
    const { x, z } = beast.position, wish = this.wish, left = this.drive(beast, wish, dt, form);
    beast.position.addScaledVector(beast.velocity, dt);
    this.pushOut(beast.position, form, this.own);
    beast.position.y = this.groundUnder(beast.position);
    this.place(dt, dt ? Math.hypot(beast.position.x - x, beast.position.z - z) / dt : 0, true, (seconds) => this.game.later(seconds, beast, wish, form, this.own), { aim: beast.turn + left, spin: beast.spin, pace: form.pace, gaze: towards });
  }

  // Cuffs, padlocks and the key
  things(dt) {
    for (const lock of this.locks) {
      const { i, cuff, rope } = lock;
      if (cuff.free) { // it falls over and lies flat at the end of its chain
        cuff.position.copy(rope.points[rope.last]);
        cuff.position.y = Math.max(this.floor(cuff.position.x, cuff.position.z) + 0.056, cuff.position.y - 0.02);
        cuff.quaternion.slerp(q.setFromAxisAngle(UP, i), 1 - Math.exp(-dt * 7));
        n.compose(cuff.position, cuff.quaternion, one);
        m.makeTranslation(0, 0, 0);
        this.cuffs.setMatrixAt(i, n);
        this.eyes.setMatrixAt(i, n.multiply(m.makeTranslation(CUFF.x, 0, 0)));
      } else {
        this.cuffs.setMatrixAt(i, n.multiplyMatrices(cuff.bone.matrixWorld, m.makeTranslation(0, cuff.along, 0)));
        this.eyes.setMatrixAt(i, n.multiplyMatrices(cuff.bone.matrixWorld, cuff.turn));
      }
      if (lock.falls && lock.rest < 4) {
        lock.speed.y -= 9.8 * dt;
        lock.position.addScaledVector(lock.speed, dt);
        lock.swung = Math.min(1, lock.swung + dt * 8);
        if (lock.position.y < 0.05) (lock.position.y = 0.05), (lock.speed.y *= -0.3), (lock.speed.x *= 0.5), lock.rest++;
        lock.quaternion.slerp(q.setFromAxisAngle(v.set(1, 0, 0), lock.at.x < 0 ? 1.45 : -1.45), 1 - Math.exp(-dt * (lock.rest ? 14 : 3)));
        if (lock.rest >= 4) lock.position.y = 0.045;
      }
      n.compose(lock.position, lock.quaternion, one);
      this.bodies.setMatrixAt(i, n);
      this.shackles.setMatrixAt(i, n.multiply(m.makeRotationY(lock.swung * 1.9).setPosition(0, 0.03 * lock.swung, 0)));
    }
    for (const mesh of [this.cuffs, this.eyes, this.bodies, this.shackles]) mesh.instanceMatrix.needsUpdate = true;

    const { key, player } = this;
    if (key.state !== "dropped") return;
    key.time += dt;
    const fly = Math.min(1, key.time / 0.55), { mesh, glint } = key;
    mesh.position.lerpVectors(key.from, key.goal, fly).y += 0.7 * Math.sin(Math.PI * fly) * (1 - 0.3 * fly);
    mesh.rotation.set((1 - fly) * 9, 2.2 + key.time * 0.4 * (1 - fly), (1 - fly) * 5);
    glint.position.copy(mesh.position).y += 0.04;
    glint.scale.setScalar(0.42 + 0.1 * Math.sin(key.time * 5));
    glint.material.opacity = 0.55 + 0.25 * Math.sin(key.time * 5);
    if (key.time > 0.55 && !key.landed) (key.landed = true), this.sound.play("ding", 0, 0.4);
    if (key.time < 1.25 || Math.hypot(player.position.x - key.goal.x, player.position.z - key.goal.z) > 0.75) return;
    key.state = "taken";
    mesh.visible = glint.visible = false;
    this.sound.play("ding");
    this.say("You have the key. The locks hang on the walls, under the rings.", 4.5);
  }
}
