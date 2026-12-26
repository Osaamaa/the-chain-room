// The hall of the guard, behind the exit of the power room. Built from grey boxes (parts/guard_hall.parts.json) like the corridor and the power room, and
// hall_look.js lays the finished look on top of them, after the one of the power room.
// The gate at its end has no power, a hand lever in the far corner opens it, and between them a guard walks his round (guard.js). His torch lights
// up exactly what he sees, with the shadows of the blocks and lockers. The hero has to stay out of it: the baton stuns him, and he wakes up
// in the passage. The monsters are the end of the guard: one blow of Haddad, or one shock of Saeq, and he falls and never gets up again (stays_down).
import * as THREE from "three";
import { GreyPlace, at, boxOf, smooth } from "./grey.js";
import { asLine } from "./ground.js";
import { Guard } from "./guard.js";
import { HallLook, beam } from "./hall_look.js";

const RED = [1, 0.09, 0.05], PALE = [1, 0.86, 0.62], DAY = [0.62, 0.8, 1], NIGHT = [0.42, 0.56, 0.78]; // the emergency lamps, the lamps at lever and gate, what comes from outside, and the windows in the roof
const LIFT = 1.1; // metres a second: the gate
const GLASS = [6, 2.6, 1.6, 1.1]; // how bright the lamps themselves are in the finished look
const NUMB = 1.15; // seconds the baton holds Haddad
const SLEEP = { fades: 0.35, dark: 1, wakes: 1.6, light: 1.8, long: 2.8 }; // seconds after the baton: the screen gets dark, he is carried away, it gets light again
const OUTSIDE = [0.29, 0.38]; // metres: a way of the guard keeps this far from things, and goes round their corners at this distance
const v = new THREE.Vector3(), w = new THREE.Vector3(), flat = new THREE.Vector3();
const touch = () => document.body.classList.contains("touch");

export class GuardHall extends GreyPlace {
  static load() {
    return new THREE.FileLoader().setResponseType("json").loadAsync(new URL("../parts/guard_hall.parts.json", import.meta.url).href);
  }

  // game: what power.js gets, and { power, pushOut, wakeHero(place, turn): he comes to himself there, closeWheel, makeShadow }
  constructor(plan, game) {
    const hides = plan.parts.filter((p) => p.hides).map(boxOf), { sees } = plan.guard, half = Math.cos(THREE.MathUtils.degToRad(sees.half));
    const light = {
      torchAt: { value: new THREE.Vector3() }, torchWay: { value: new THREE.Vector3(0, 0, -1) }, torch: { value: new THREE.Vector3(0, half, sees.far) },
      things: { value: hides.map(({ min, max }) => new THREE.Vector4(min.x, min.z, max.x, max.z)) }, tall: { value: hides.map(({ max }) => max.y) },
    };
    super(plan, game, [RED, PALE, DAY, NIGHT], {
      uniforms: light, head: beam(hides.length),
      lit: `if (torch.x > 0.0) {
    float much = cone(vWorld);
    if (much > 0.0) lit += vec3(1.0, 0.95, 0.84) * torch.x * much * reaches(vWorld) * (0.3 + 0.7 * max(dot(n, normalize(torchAt - vWorld)), 0.0));
  }`,
    });
    Object.assign(this, { light, hides, began: false, done: false, watch: 0, caught: null, times: 0, flew: false });
    this.wakes = at([...plan.safe.wakes, 0]);
    this.build();
    this.guard = new Guard(this, plan.guard, plan.route, plan.starts_at, this.watchman, this.makeShadow(0.42));
    this.group.add(this.guard.figure.body);
    this.night = document.getElementById("dark");
    this.paint();
    this.ready = this.power.ready.then(() => this.dressUp()).catch((error) => console.warn("The hall of the guard keeps its grey boxes:", error));
  }

  // The finished look takes the place of the grey boxes. It can come at any moment, also when the player is already in here
  async dressUp() {
    this.watchman.dress(); // the pictures of the guard: nobody waits for them
    const looks = await HallLook.load(this, this.power.borrow());
    await looks.warmUp(this.scene, new THREE.PerspectiveCamera());
    const { group, grey, gate, hand: { lever } } = this, { pieces } = looks, holder = (piece, place, ...more) => {
      const one = new THREE.Group().add(piece, ...more);
      if (place) one.position.copy(place), piece.position.set(0, 0, 0);
      group.add(one);
      return one;
    };
    gate.mesh = holder(pieces.hall_gate);
    gate.mesh.position.y = gate.up;
    const lean = lever.mesh.rotation.x;
    lever.mesh = holder(pieces.lever_hall, lever.foot, lever.shine);
    lever.mesh.rotation.x = lean;
    for (const lamp of this.lamps) lamp.glass = pieces[`lamp_${lamp.name}`];
    group.add(looks.group);
    group.remove(grey);
    grey.traverse((o) => (o.geometry?.dispose(), o.material?.map?.dispose()));
    this.looks = looks;
    this.paint();
  }

  // ---------------------------------------------------------------- building
  build() {
    const { plan } = this;
    this.buildParts();
    this.gate = this.makeGate({ name: "hall_gate", ...plan.exit });
    this.hand = { lever: plan.lever, on: true };
    this.makeLever(this.hand);
    for (const sign of plan.signs) this.makeSign({ colour: "#8A4A10", ...sign });
    for (const lamp of this.lamps) {
      if (lamp.channel === 2) continue;
      lamp.glass = new THREE.Mesh(lamp.channel === 3 ? new THREE.BoxGeometry(1.9, 0.05, 1.1) : new THREE.CylinderGeometry(0.17, 0.17, 0.07, 16), new THREE.MeshBasicMaterial());
      lamp.glass.position.copy(lamp.place).y += 0.12;
      this.grey.add(lamp.glass);
    }
    this.makeBeam();
    this.makeWays();
  }

  // The light in the air: a faint cone that ends at the first thing in its way
  makeBeam() {
    const { far, half } = this.plan.guard.sees, wide = Math.tan(THREE.MathUtils.degToRad(half * 0.96)) * far, shape = new THREE.ConeGeometry(wide, far, 40, 14, true).translate(0, -far / 2, 0).rotateX(Math.PI / 2); // its tip is the torch, it opens towards -z
    this.beam = new THREE.Mesh(shape, new THREE.ShaderMaterial({
      uniforms: this.light, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      vertexShader: "varying vec3 vWorld, vLooks; void main() { vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; vLooks = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * viewMatrix * world; }",
      fragmentShader: `varying vec3 vWorld, vLooks; ${beam(this.hides.length)}
void main() {
  float far = distance(vWorld, torchAt), side = abs(dot(normalize(vLooks), normalize(cameraPosition - vWorld)));
  gl_FragColor = vec4(vec3(0.9, 0.95, 1.0) * torch.x * 0.028 * pow(side, 1.5) * exp(-0.22 * far) * smoothstep(torch.z, torch.z * 0.4, far) * reaches(vWorld), 1.0);
}`,
    }));
    this.beam.frustumCulled = false;
    this.beam.renderOrder = 5;
    this.group.add(this.beam);
  }

  // The ways of the guard run round the corners of what stands in the hall. Worked out once: which corner can be reached from which in a straight line
  makeWays() {
    const { min, max } = this.plan.room, [close, round] = OUTSIDE;
    this.edges = [min[0] + 0.45, max[0] - 0.45, -max[1] + 0.4, -min[1] - 0.4]; // he stays inside of these
    this.bodies = this.plan.parts.filter((p) => p.solid === "box").map((p) => boxOf(p).expandByVector(v.set(close, 0, close)));
    this.corners = this.bodies.flatMap(({ min, max }) => {
      const more = round - close;
      return [[min.x - more, min.z - more], [min.x - more, max.z + more], [max.x + more, min.z - more], [max.x + more, max.z + more]];
    }).filter(([x, z]) => x > this.edges[0] && x < this.edges[1] && z > this.edges[2] && z < this.edges[3] && !this.bodies.some((b) => x > b.min.x && x < b.max.x && z > b.min.z && z < b.max.z)).map(([x, z]) => new THREE.Vector3(x, 0, z));
    this.links = this.corners.map((a) => this.corners.map((b) => (a !== b && this.straight(a, b) ? a.distanceTo(b) : Infinity)));
  }

  // Can he walk straight from one place to another?
  straight(a, b) {
    const dx = b.x - a.x || 1e-9, dz = b.z - a.z || 1e-9;
    return this.bodies.every(({ min, max }) => {
      const x1 = (min.x - a.x) / dx, x2 = (max.x - a.x) / dx, z1 = (min.z - a.z) / dz, z2 = (max.z - a.z) / dz, enters = Math.max(Math.min(x1, x2), Math.min(z1, z2)), leaves = Math.min(Math.max(x1, x2), Math.max(z1, z2));
      return !(enters < leaves && leaves > 1e-3 && enters < 0.999);
    });
  }

  // The shortest way from one place to another, as a list of places. When nothing leads there: straight ahead
  wayTo(from, to) {
    if (this.straight(from, to)) return [to.clone()];
    const { corners, links } = this, far = corners.map((c) => (this.straight(from, c) ? from.distanceTo(c) : Infinity)), before = corners.map(() => -1), open = new Set(corners.keys());
    let best = Infinity, last = -1;
    while (open.size) {
      let i = -1;
      for (const k of open) if (i < 0 || far[k] < far[i]) i = k;
      if (far[i] >= best) break;
      open.delete(i);
      const rest = far[i] + corners[i].distanceTo(to);
      if (rest < best && this.straight(corners[i], to)) (best = rest), (last = i);
      for (const k of open) if (far[i] + links[i][k] < far[k]) (far[k] = far[i] + links[i][k]), (before[k] = i);
    }
    const way = [to.clone()];
    for (let i = last; i >= 0; i = before[i]) way.unshift(corners[i].clone());
    return way;
  }

  // The nearest place where the guard can stand
  inside(place) {
    const [x0, x1, z0, z1] = this.edges;
    (place.x = Math.max(x0, Math.min(x1, place.x))), (place.z = Math.max(z0, Math.min(z1, place.z)));
    for (const { min, max } of this.bodies) {
      if (place.x <= min.x || place.x >= max.x || place.z <= min.z || place.z >= max.z) continue;
      const [, axis, value] = [[place.x - min.x, "x", min.x], [max.x - place.x, "x", max.x], [place.z - min.z, "z", min.z], [max.z - place.z, "z", max.z]].filter(([, axis, value]) => (axis === "x" ? value > x0 && value < x1 : value > z0 && value < z1)).sort((a, b) => a[0] - b[0])[0] ?? [0, "x", place.x];
      place[axis] = value;
    }
    return place;
  }

  // ---------------------------------------------------------------- what main.js and the guard ask
  get here() { return this.player.position.x > this.plan.safe.to_x; }
  get hidden() { return !this.here || this.done || Boolean(this.caught); } // nobody he could see or hear
  open({ eye }) { return this.sees(eye, v.copy(this.player.position).setY(this.player.position.y + 1.1)); } // nothing between him and the player
  loud({ x, z }, far) { return Math.max(0, 1 - Math.hypot(x - this.player.position.x, z - this.player.position.z) / far) ** 1.5; } // how loud something is from here, 0 to 1
  touches({ position: { x, z }, form }) { return Math.hypot(x - this.player.position.x, z - this.player.position.z) < form.radius + this.form().radius; }

  offer() {
    const { player, hand, caught } = this, { x, z } = player.position, { foot } = hand.lever;
    if (!this.group.visible || !hand.on || caught || player.form !== "hero" || player.busy || player.thrown) return null;
    const dz = (z - foot.z) * hand.lever.towards;
    return Math.abs(x - foot.x) < 1 && dz > -0.1 && dz < 1.25 ? { kind: "lever", text: "Pull the lever" } : null;
  }

  use() {
    if (!this.offer()) return false;
    this.pullLever(this.hand.lever, () => this.openGate());
    return true;
  }

  // One line that says what to do next
  get task() {
    if (!this.began || this.done || this.caught) return "";
    if (this.guard.mode === "chases" && this.player.form === "hero") return "He sees you! Get out of his light";
    return this.hand.on ? "Find the hand lever for the gate" : "Go through the gate";
  }

  // What a spark can jump to (power.js): the torch on his chest, if nothing is in between
  plugs() { return this.group.visible && this.guard.awake && this.open(this.guard) ? [this.guard.eye] : []; }

  // Lamps that reach the bodies, for corridor.js
  bodyLamps() {
    const all = {}, { guard } = this;
    for (const { name, place, channel, power } of this.lamps) all[`hall_${name}`] = { place, colour: this.shine[channel].colour, much: 1.3 * power * this.shine[channel].much };
    if (guard.seen > 0 && guard.power > 0) { // his torch: the lamp stands between the two, so that it does not burn the guard himself white
      const place = (this.between ??= new THREE.Vector3()).copy(this.player.position).setY(this.player.position.y + 1.25), far = place.distanceTo(guard.eye), near = Math.min(1.4, far / 2);
      all.torch = { place: place.lerp(guard.eye, near / Math.max(far, 1e-3)), colour: this.white ??= new THREE.Color(1, 0.95, 0.84), much: 2.4 * near * near * guard.power * guard.seen };
    }
    all.glow = this.power.bodyLamps(true).glow;
    return all;
  }

  // ---------------------------------------------------------------- what happens here
  openGate() {
    const { hand, gate, sound, guard } = this;
    hand.on = false;
    gate.goal = gate.high;
    this.watch = 1.3;
    sound.play("motor", 0.15);
    this.answer(guard.gone ? "The gate is going up!" : "The gate is going up! He has heard that too.", 3.5);
    guard.hear(this.player.position, 99);
  }

  // Something in here met a fist. from: where it came from
  struck(solid, form) {
    if (solid === this.gate.solid) return this.answer(form === "haddad" ? "Two tons of steel. Not even he can lift that. There must be a hand lever." : "The gate has no power. There must be a hand lever."), true;
    this.guard.hear(this.player.position, this.plan.guard.hears.blow);
    return false;
  }

  // A fist met the guard. Returns true when he falls
  punched(form) {
    const { guard, player, sound } = this;
    if (form === "haddad") {
      guard.knock(player.position);
      sound.play("thud");
      if (guard.gone) sound.play("zap", 0.12), sound.play("powerdown", 0.5);
      this.answer(guard.gone ? "He is down, and he will not get up again." : `He is down! He will be on his feet again in ${Math.round(this.plan.guard.down)} seconds.`, 3);
      return true;
    }
    if (guard.awake && guard.mode !== "chases") guard.last.copy(player.position), guard.spot();
    this.answer(guard.numbers.stays_down ? "His vest takes the blow. One hit from a monster is the end of him." : "His vest takes the blow. That is a job for Haddad.", 3);
    return false;
  }

  // The spark of Saeq met his torch
  sparked() {
    this.guard.short();
    this.sound.play("powerdown", 0.05);
    this.shake(0.3);
    this.answer(this.guard.gone ? "The shock goes right through him. He will not get up again." : `His torch and his baton are dead, for ${Math.round(this.plan.guard.dark)} seconds.`, 3.5);
  }

  // The guard has seen the player, or has given up looking for him
  spotted() {
    const { form } = this.player;
    if (form === "hero") this.answer("He sees you! Run, and get out of his light.", 2.5);
    else this.once(form === "haddad" ? "He is not afraid of Haddad. Hit him before his baton hits you." : "His baton runs on electricity. That is food for Saeq.", 4);
  }
  lost() { if (this.here && !this.hidden) this.once("He has lost you, and goes back to his round.", 3); }

  // His baton comes down on the player
  batonHits(guard) {
    const { player, sound } = this;
    if (player.form === "saeq") {
      sound.play("zap");
      guard.short();
      this.shake(0.5);
      return this.answer(guard.gone ? "The baton only feeds him, and its current strikes back. The guard will not get up again." : "The baton only feeds him! Now the guard stands in the dark.", 3.5);
    }
    if (player.form === "haddad") {
      if (player.stun > 0 || this.changing()) return;
      sound.play("zap");
      if (this.creature().swinging && !this.creature().struck) return this.shake(0.4); // his fist is on its way already, and nothing stops it
      player.stun = NUMB;
      player.aim = player.turn;
      this.shake(0.8);
      return this.once("Even Haddad feels the baton. Hit the guard first!", 3);
    }
    this.throwHero(flat.subVectors(player.position, guard.position).setY(0).normalize());
    if (!player.thrown) return; // in the middle of a change: the light saves him
    this.closeWheel();
    sound.play("zap");
    this.caught = { time: 0, woke: false };
    this.times++;
  }

  // Nobody dies: the screen gets dark, and he wakes up in the passage
  sleep(dt) {
    const { caught, player } = this, { fades, dark, wakes, light, long } = SLEEP;
    caught.time += dt;
    player.stun = Math.max(player.stun, 0.12); // he can do nothing while it is dark
    if (!caught.woke && caught.time > wakes) {
      caught.woke = true;
      this.wakeHero(this.wakes, -Math.PI / 2);
      this.guard.reset();
      this.words.length = 0;
    }
    this.cover(smooth((caught.time - fades) / (dark - fades)) * (1 - smooth((caught.time - light) / (long - light))));
    if (caught.time < long) return;
    this.caught = null;
    this.answer(this.times > 2 ? "Wait here until his light has gone past, then walk softly behind him." : "The baton knocked you out. You are back in the passage, and he is back on his round.", 4.5);
  }

  cover(much) {
    if (this.covered === much) return;
    this.covered = much;
    this.night.style.opacity = much.toFixed(3);
  }

  // What the player does can be heard: running, landing, and everything about Haddad
  listen() {
    const { player, guard, plan: { guard: { hears } } } = this, fast = Math.hypot(player.velocity.x, player.velocity.z), { flies } = this.creature().jump;
    if (this.flew && !flies && !player.thrown) guard.hear(player.position, player.form === "haddad" ? hears.haddad : hears.land);
    this.flew = flies;
    if (player.form === "haddad" ? fast > 0.5 : fast > 2.3) guard.hear(player.position, player.form === "haddad" ? hears.haddad : hears.run);
  }

  // Whoever lies here for good is something to step over, like a chain on the floor: a line from his head to his boots
  layDown() {
    const { guard, lines } = this, lies = guard.gone && guard.mode === "down" && guard.time > 1.5;
    if (lies === Boolean(this.body)) return;
    if (!lies) return lines.splice(lines.indexOf(this.body), 1), (this.body = null);
    const { Head, Spine2, Hips, LeftFoot, RightFoot } = guard.figure.bones, spot = ({ bone }) => bone.getWorldPosition(new THREE.Vector3()).setY(0.05);
    this.body = Object.assign(asLine([spot(Head), spot(Spine2), spot(Hips), spot(LeftFoot).add(spot(RightFoot)).multiplyScalar(0.5)], 0.17), { refresh() {} });
    lines.push(this.body);
  }

  // Everything in here is as it was before anybody came, for tests and for /game/?guard
  begin() {
    this.began = true;
    this.guard.reset();
    this.answer("Footsteps… a guard! His torch is his eye: stay out of its light.", 4.5);
    this.quiet = this.time + 3.2;
    this.tell(touch() ? "He hears you run. Push the stick lightly to walk softly." : "He hears you run. Hold Shift to walk softly.", 4.5);
  }

  // ---------------------------------------------------------------- every picture
  update(dt) {
    const { player, power, plan, gate, hand, guard } = this, { x } = player.position;
    this.group.visible = power.exit.goal > 0;
    if (!this.group.visible) return;
    this.time += dt;
    if (!this.began && power.done && x > 36) this.begin();
    if (this.caught) this.sleep(dt);
    if (this.began && !this.done) {
      if (!this.hidden) this.listen();
      guard.update(dt);
      this.layDown();
    }
    if (hand.on && !hand.lever.pull && player.busy === null) hand.lever.mesh.rotation.x += (hand.lever.towards * -0.12 - hand.lever.mesh.rotation.x) * (1 - Math.exp(-dt * 8)); // somebody let go of it too early
    this.moveLever(hand.lever);
    if (gate.up < gate.goal) this.lift(gate, Math.min(gate.goal, gate.up + LIFT * dt));
    if (this.watch > 0) (this.watch -= dt), this.lookAt(w.copy(gate.mesh.position).set(plan.exit.min[0], 1.4, -(plan.exit.min[1] + plan.exit.max[1]) / 2), dt);

    // What he might need to hear
    if (this.began && !this.done) {
      if (!this.here && guard.mode === "chases" && guard.knows <= 0) this.once("He does not leave his hall. In the passage you are safe.", 4);
      if (hand.on && player.form !== "hero" && x > 54.6 && player.position.z < -10) this.once("This lever is made for a hand, not for a paw. Turn back into yourself.", 4);
      if (x > plan.ends_at_x) {
        this.done = true;
        this.answer("You are out of his hall, and there is fresh air. To be continued.", 9);
      }
    }
    this.speak();
    this.paint();
  }

  // Lamps, torch and beam: what changes with time
  paint() {
    const { time: t, shine, guard, light, beam, hand, glow, power } = this, quiet = this.calm.matches;
    shine[0].much = quiet ? 0.5 : 0.42 + 0.16 * Math.sin(t * 2.4);
    shine[1].much = 0.75;
    shine[2].much = 1;
    shine[3].much = 0.8;
    for (const { colour, much, seen } of shine) seen.copy(colour).multiplyScalar(much);
    for (const { glass, channel } of this.lamps) glass?.material.color.copy(shine[channel].seen).multiplyScalar(this.looks ? GLASS[channel] : channel === 3 ? 0.35 : 2.2);
    this.looks?.show();
    const beat = quiet ? 0.7 : 0.55 + 0.45 * Math.sin(t * 5);
    hand.lever.shine.visible = hand.on;
    hand.lever.shine.material.color.setRGB(1, 0.32, 0.03).multiplyScalar(0.7 + 0.9 * beat);
    glow.at.copy(power.glow.at), glow.colour.copy(power.glow.colour); // the light of Saeq and of his sparks
    light.torch.value.x = 2.6 * guard.power;
    light.torchAt.value.copy(guard.eye);
    light.torchWay.value.copy(guard.ray);
    beam.visible = guard.power > 0;
    beam.position.copy(guard.eye);
    beam.lookAt(v.copy(guard.eye).sub(guard.ray)); // a mesh looks with its +z, the cone opens towards -z
  }
}
