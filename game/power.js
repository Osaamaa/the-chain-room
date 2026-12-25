// The power room behind the last door of the corridor. It is built from grey boxes, and those stay what bodies and the camera bump into;
// power_look.js lays the finished look on top of them, after the one of the corridor. All places, sizes and times come from parts/power_room.parts.json: change a
// number there and refresh the page. The electric monster hangs in a capsule, three generators drain him, and the water on the floor is live
// in a steady beat. Haddad breaks the cover of the first generator, the hero reaches the levers of the other two (a gap too narrow for Haddad, a
// platform one has to jump onto). Then the lab is dark, Haddad breaks the glass, the hero wakes the monster with his watch, and the monster
// opens the way out with a spark. main.js moves the player and hands in what this file needs from the game.
import * as THREE from "three";
import { GreyPlace, at, block, boxOf, smooth } from "./grey.js";
import { PowerLook } from "./power_look.js";

const WHITE = [1, 0.95, 0.84], RED = [1, 0.07, 0.04], BLUE = [0.16, 0.5, 1];
const PULL = { long: 1.3, from: 0.42, off: 0.8, back: -0.12, down: 0.95 }; // a lever: seconds, and how far it leans before and after (radians)
const GIVE = { long: 1.9, from: 0.35, wakes: 0.8 }; // the hero holds the watch to him: seconds
const RISES = 1.5, LOOKS = 1.1; // seconds he needs to get up, and then looks at the hero
const DROP = 0.55; // seconds he falls out of the capsule
const LIFT = 1.25; // metres a second: the exit
const SPARK = { far: 4.5, long: 0.32, again: 0.035 }; // metres it reaches, seconds it is seen, seconds until it takes another way
const NUMB = 1.15; // seconds a shock holds Haddad
const v = new THREE.Vector3(), w = new THREE.Vector3(), flat = new THREE.Vector3(), over = new THREE.Vector3();
const wet = `
float ragged(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float soft(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(ragged(i), ragged(i + vec2(1, 0)), f.x), mix(ragged(i + vec2(0, 1)), ragged(i + vec2(1, 1)), f.x), f.y); }`;

export class PowerRoom extends GreyPlace {
  static load() {
    return new THREE.FileLoader().setResponseType("json").loadAsync(new URL("../parts/power_room.parts.json", import.meta.url).href);
  }

  // game: what corridor.js gets, and { saeq, pictures(): fetches what his skin looks like, charged(much): how bright his lines are, form(): the numbers of the body the player has now, isClear, swallow(): the watch takes him }
  constructor(plan, game) {
    super(plan, game, [WHITE, WHITE, WHITE, BLUE]);
    Object.assign(this, { mode: "waiting", since: 0, beat: 0, entered: false, off: 0, watch: 0, power: 0.75, taking: false, met: false, spark: null, sparked: false, done: false, hurt: 0, sinks: 0 });
    this.middle = at([...plan.capsule.at, 0]);
    this.home = new THREE.Vector3(); // where he lies after the fall
    this.build();
    this.saeq.body.position.copy(this.middle).y = 0.62;
    this.saeq.body.rotation.y = Math.PI / 2; // he looks at the door
    this.saeq.body.visible = false;
    this.paint();
    this.ready = this.before.then(() => this.dressUp()).catch((error) => console.warn("The power room keeps its grey boxes:", error));
  }

  // The finished look takes the place of the grey boxes. It can come at any moment, also when the player is already in here
  async dressUp() {
    for (const picture of await this.pictures()) this.dress.renderer.initTexture(picture), await new Promise((done) => setTimeout(done, 30)); // the monster, nobody has seen him before
    const looks = await PowerLook.load(this, this.borrow());
    await looks.warmUp(this.scene, new THREE.PerspectiveCamera());
    const { group, grey, plan, exit, tube } = this, { pieces } = looks, holder = (piece, place, ...more) => {
      const one = new THREE.Group().add(piece, ...more);
      if (place) one.position.copy(place), piece.position.set(0, 0, 0);
      group.add(one);
      return one;
    };
    const gate = holder(pieces.exit_gate);
    gate.position.y = exit.up;
    exit.mesh = gate;
    for (const { i, lever } of this.generators) if (lever) {
      const lean = lever.mesh.rotation.x;
      lever.mesh = holder(pieces[`lever_${i + 1}`], lever.foot, lever.shine);
      lever.mesh.rotation.x = lean;
    }
    if (this.generators[0].on) {
      const [, tall] = plan.cover.panels;
      this.panels = this.panels.map((_, i) => pieces[`panel_${Math.floor(i / tall)}_${i % tall}`]);
      group.add(...this.panels);
    }
    for (const lamp of this.lamps) lamp.glass = pieces[`lamp_${lamp.name}`];
    tube.material = this.pane = looks.glass;
    this.eye.scale.setScalar(0.62); // the rest of it is a ring of copper now
    group.add(looks.group, this.eye, ...this.arrows);
    group.remove(grey);
    grey.traverse((o) => (o.geometry?.dispose(), o.material?.map?.dispose()));
    this.looks = looks;
    this.paint();
  }

  // Right before a picture is drawn: what the water mirrors
  clear(camera) {
    if (this.looks && this.group.visible && (this.inside || camera.position.x > 12.5)) this.looks.mirrorNow(this.scene, camera, [...this.arrows, this.bolt], this.inside ? undefined : 0.25); // seen through the door a smaller picture is enough
  }

  // ---------------------------------------------------------------- building
  build() {
    const { plan } = this;
    this.buildParts();
    this.generators = plan.generators.map((one, i) => ({ ...one, i, on: true, lit: 1, feeds: at([...one.feeds, 0]) }));
    for (const one of this.generators) if (one.lever) this.makeLever(one);
    this.makeCover();
    this.makeCapsule();
    this.exit = this.makeGate({ name: "exit_gate", ...plan.exit });
    this.makeSocket();
    this.makeWater();
    this.makeCables();
    for (const one of this.generators) this.makeSign({ text: `GENERATOR ${one.i + 1}`, at: one.sign, size: [1.5, 0.3], looks: one.looks ?? "front", colour: "#5A4A12" });
    for (const sign of plan.signs) this.makeSign({ colour: "#8A4A10", ...sign });
    this.makeArrows();
    // The lamps hang from the ceiling, far enough down to be seen
    for (const lamp of this.lamps) {
      if (lamp.channel > 2) continue;
      lamp.glass = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.34, 0.06, 20), new THREE.MeshBasicMaterial());
      lamp.glass.position.copy(lamp.place).y += 0.12;
      this.grey.add(lamp.glass);
    }
    this.bolt = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial({ color: new THREE.Color(1.6, 2.6, 4), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }));
    this.bolt.frustumCulled = this.bolt.visible = false;
    this.group.add(this.bolt);
  }

  // The first generator stands behind a cover that is made of the pieces it breaks into
  makeCover() {
    const { cover } = this.plan, box = boxOf(cover), [wide, tall] = cover.panels, size = box.getSize(new THREE.Vector3());
    this.panels = [];
    for (let i = 0; i < wide; i++) for (let k = 0; k < tall; k++) {
      const one = box.clone();
      (one.min.x = box.min.x + (size.x * i) / wide), (one.max.x = box.min.x + (size.x * (i + 1)) / wide);
      (one.min.y = box.min.y + (size.y * k) / tall), (one.max.y = box.min.y + (size.y * (k + 1)) / tall);
      this.panels.push(this.mesh([[block(one, 0.012), "cover"]], one.getCenter(new THREE.Vector3())));
    }
    this.cover = this.solid("generator_cover", box, "breakable_by_haddad", true);
    this.cover.talk = { strong: "This cover is too strong for you. Transform into Haddad first.", down: "" };
  }

  makeCapsule() {
    const { base, glass } = this.plan.capsule, { x, z } = this.middle, tall = glass.top - base.height, middle = (glass.top + base.height) / 2;
    this.pane = new THREE.MeshBasicMaterial({ color: "#7fb6d8", transparent: true, opacity: 0.2, side: THREE.DoubleSide, depthWrite: false });
    this.tube = new THREE.Mesh(new THREE.CylinderGeometry(glass.radius, glass.radius, tall, 24, 1, true), this.pane);
    this.tube.position.set(x, middle, z);
    this.tube.renderOrder = 6;
    this.group.add(this.tube);
    this.glass = this.solid("capsule_glass", new THREE.Box3(new THREE.Vector3(x - glass.radius, base.height, z - glass.radius), new THREE.Vector3(x + glass.radius, glass.top, z + glass.radius)), "capsule", false, "cylinder");
    this.glass.talk = { strong: "The glass is too thick for you. Transform into Haddad first.", down: "" };
    this.blockers.push({ box: new THREE.Box3(new THREE.Vector3(x - 0.62, 0, z - 0.62), new THREE.Vector3(x + 0.62, 3.2, z + 0.62)), object: this.glass.object, corridor: true });
  }

  makeLever(one) {
    const { at: place, towards } = one.lever, foot = at(place), long = this.plan.lever_long, bar = new THREE.CylinderGeometry(0.018, 0.022, long, 10).translate(foot.x, foot.y + long / 2, foot.z), knob = new THREE.SphereGeometry(0.05, 12, 8).translate(foot.x, foot.y + long, foot.z);
    Object.assign(one.lever, { foot, towards: -towards, mesh: this.mesh([[bar, "metal"], [knob, "lever"]], foot), pull: null }); // towards: 1 = down towards +z of the game
    one.lever.mesh.rotation.x = one.lever.towards * PULL.back;
    one.lever.shine = new THREE.Mesh(new THREE.SphereGeometry(0.058, 14, 10).translate(0, long, 0), new THREE.MeshBasicMaterial({ toneMapped: false })); // the knob shines until it is pulled
    one.lever.mesh.add(one.lever.shine);
  }

  // Yellow arrows on the floor that lead to a lever one can not see from the door. A light runs along them until it is pulled
  makeArrows() {
    const { size: s, at: places } = this.plan.arrows, shape = new THREE.Shape([[-0.5, -0.45], [0, 0], [0.5, -0.45], [0.5, -0.05], [0, 0.4], [-0.5, -0.05]].map(([x, y]) => new THREE.Vector2(x * s, y * s)));
    this.arrows = places.map((place, i) => {
      const [a, b] = i ? [places[i - 1], place] : [place, places[1]], arrow = new THREE.Mesh(new THREE.ShapeGeometry(shape).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, toneMapped: false }));
      arrow.position.copy(at([...place, 0.014]));
      arrow.rotation.y = Math.atan2(a[0] - b[0], b[1] - a[1]);
      arrow.renderOrder = 2; // on top of the water
      this.grey.add(arrow);
      return arrow;
    });
  }

  // Where the wrist has to be to hold the knob
  knob({ foot, towards, mesh }, to) {
    const { lever_long: long } = this.plan, lean = mesh.rotation.x;
    return to.copy(foot).add(v.set(0, Math.cos(lean) * long + 0.02, Math.sin(lean) * long + 0.09 * towards));
  }

  makeSocket() {
    const { at: place, size } = this.plan.socket, middle = at(place), box = new THREE.Box3().setFromCenterAndSize(middle, new THREE.Vector3(size[0], size[2], size[1]));
    this.mesh([[block(box), "socket"]]);
    this.eye = new THREE.Mesh(new THREE.CircleGeometry(0.13, 20), new THREE.MeshBasicMaterial({ toneMapped: false }));
    this.eye.position.copy(middle).x -= size[0] / 2 + 0.01;
    this.eye.rotation.y = -Math.PI / 2;
    this.grey.add(this.eye);
    this.socket = this.eye.position.clone();
  }

  // Where the water, the mats and the cables are, for a program of the graphics card. The same shapes as in deep()
  shapesOfWater() {
    const { water, mats, generators } = this.plan, n = (value) => value.toFixed(3), spot = ([x, y]) => `vec2(${n(x)}, ${n(-y)})`;
    return {
      wet,
      pools: water.map(([x, y, a, b]) => `d = max(d, 1.0 - length((p - ${spot([x, y])}) / vec2(${n(a)}, ${n(b)})));`).join("\n  "),
      dry: mats.at.map(([x, y]) => `m = min(m, max(abs(p.x - ${n(x)}) - ${n(mats.size[0] / 2)}, abs(p.y - ${n(-y)}) - ${n(mats.size[1] / 2)}));`).join("\n  "),
      feeds: generators.map(({ feeds }) => spot(feeds)),
      cables: generators.map(({ cable }) => cable.slice(1).map((p, i) => `along(p, ${spot(cable[i])}, ${spot(p)})`).reduce((all, one) => `min(${all}, ${one})`)).join(", "),
    };
  }

  // Dark water, the mats on it, and the lightning that runs over it
  makeWater() {
    const { room } = this.plan, [x0, y0] = room.min, [x1, y1] = room.max, { pools, dry, feeds } = this.shapesOfWater();
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(x1 - x0, y1 - y0).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({
      uniforms: { time: { value: 0 }, live: { value: new THREE.Vector3(1, 1, 1) }, charge: { value: 0 }, warn: { value: 0 }, lamps: { value: this.shine.map(({ seen }) => seen) } }, transparent: true, depthWrite: false,
      vertexShader: "varying vec3 vWorld; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }",
      fragmentShader: `varying vec3 vWorld; uniform float time, charge, warn; uniform vec3 live, lamps[4]; ${wet}
void main() {
  vec2 p = vWorld.xz;
  float d = -1.0, m = 9.0;
  ${pools}
  ${dry}
  d += 0.035 * (soft(p * 2.3) - 0.5);
  float water = smoothstep(0.0, 0.012, d);
  vec3 far = vec3(distance(p, ${feeds[0]}), distance(p, ${feeds[1]}), distance(p, ${feeds[2]})), mine = far.x < far.y && far.x < far.z ? vec3(1, 0, 0) : far.y < far.z ? vec3(0, 1, 0) : vec3(0, 0, 1);
  float on = dot(mine, live);
  vec3 lit = lamps[0] * mine.x + lamps[1] * mine.y + lamps[2] * mine.z + lamps[3] * 0.5;
  // lightning: thin lines where two slow fields cross their middle
  vec2 q = p * 1.5 + vec2(time * 0.7, -time * 0.5);
  float a = abs(soft(q + 1.7 * soft(q * 1.9 + time)) - 0.5), b = abs(soft(q * 1.7 + 9.0 - time * 1.3) - 0.5);
  float bolts = 0.02 / (a + 0.014) + 0.012 / (b + 0.014);
  float rim = smoothstep(0.05, 0.0, abs(d - 0.02));
  vec3 colour = vec3(0.012, 0.02, 0.028) * (0.4 + lit) + vec3(0.12, 0.42, 1.0) * on * (charge * (0.35 + 1.5 * bolts) + warn * (0.12 + 0.5 * bolts * bolts * 0.3 + 0.9 * rim));
  float mat = step(m, 0.0), edge = step(-0.07, m) * mat;
  vec3 rubber = mix(vec3(0.02), mix(vec3(0.02), vec3(0.5, 0.36, 0.03), step(0.5, fract((p.x + p.y) * 3.0))), edge) * (0.25 + 0.9 * lit);
  gl_FragColor = vec4(mix(colour, rubber, mat), max(mat, water * (0.72 + 0.28 * on * charge)));
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`,
    }));
    floor.position.set((x0 + x1) / 2, 0.009, -(y0 + y1) / 2);
    floor.renderOrder = 1;
    this.water = floor.material.uniforms;
    this.grey.add(floor);
  }

  // What drains him runs along the floor, and one sees it run
  makeCables() {
    for (const one of this.generators) {
      const path = new THREE.CurvePath(), points = one.cable.map(([x, y]) => at([x, y, 0.03]));
      for (let i = 1; i < points.length; i++) path.add(new THREE.LineCurve3(points[i - 1], points[i]));
      const cable = new THREE.Mesh(new THREE.TubeGeometry(path, 24, 0.055, 6), new THREE.ShaderMaterial({
        uniforms: { time: this.water.time, much: { value: 1 } },
        vertexShader: "varying float at; void main() { at = uv.x; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
        fragmentShader: `varying float at; uniform float time, much; void main() { float run = pow(0.5 + 0.5 * sin(at * 14.0 - time * 7.0), 6.0); gl_FragColor = vec4(vec3(0.012) + vec3(0.1, 0.4, 1.0) * much * (0.15 + 1.6 * run), 1.0);
#include <colorspace_fragment>
}`,
      }));
      one.glow = cable.material.uniforms.much;
      this.grey.add(cable);
    }
  }

  // ---------------------------------------------------------------- what main.js and the others ask
  // How far this place is inside the water, less than 0 = dry. The whole number says nothing, only the sign and "more or less"
  deep(x, z) {
    const { water, mats } = this.plan;
    for (const [mx, my] of mats.at) if (Math.abs(x - mx) < mats.size[0] / 2 && Math.abs(z + my) < mats.size[1] / 2) return -1;
    return Math.max(...water.map(([a, b, wide, long]) => 1 - Math.hypot((x - a) / wide, (z + b) / long)));
  }
  feeder(x, z) { // the generator that makes this place live
    const far = ({ feeds }) => Math.hypot(x - feeds.x, z - feeds.z);
    return this.generators.reduce((best, one) => (far(one) < far(best) ? one : best));
  }
  live({ x, z }) { return this.deep(x, z) > 0 && this.feeder(x, z).on; }
  get shocking() { return this.entered && this.off < 3 && this.beat > this.plan.shock.calm; }
  get inside() { return this.player.position.x > 20.1; }
  get holds() { return this.mode === "wakes" || this.mode === "looks"; } // no change now: he looks at the hero and goes into the watch
  small({ x, z }) { return x > 22.6 && x < 27.2 && z > -4.8; } // the gap behind the second generator
  // How far the camera may stand to his side, see corridor.js
  wide({ x, z }) { return x > 22 && x < 27.6 ? smooth((-z - 4.5) / 0.9) : 1; }

  offer() {
    const { player, mode } = this, { x, y, z } = player.position;
    if (!this.group.visible || !this.inside || player.form !== "hero" || player.busy || player.thrown) return null;
    for (const one of this.generators) if (one.lever && one.on) {
      const { foot } = one.lever, dz = (z - foot.z) * one.lever.towards;
      if (Math.abs(x - foot.x) < 1 && dz > -0.1 && dz < 1.25 && Math.abs(foot.y - y - 0.92) < 0.3) return { kind: "lever", one, text: "Pull the lever" };
    }
    if (mode === "fallen" && Math.hypot(x - this.home.x, z - this.home.z) < 1.7) return { kind: "give", text: "Share the power of the watch" };
    return null;
  }

  // One line that says what to do next
  get task() {
    const { mode, player } = this;
    if (!this.group.visible || !this.inside || this.done) return "";
    if (mode === "waiting" || mode === "drained") return `Shut down the generators  ${this.off}/3`;
    if (mode === "dark") return "Break the glass";
    if (mode === "drops" || mode === "fallen") return "Hold the watch to the monster";
    if (mode === "wakes" || mode === "looks") return "";
    if (this.exit.goal) return "Get out of here";
    return player.form === "saeq" ? "Hit the socket next to the exit" : "Turn into Saeq and open the exit";
  }

  use() {
    const offer = this.offer(), { player, hero } = this;
    if (!offer) return false;
    if (offer.kind === "give") return this.give(), true;
    const { one } = offer, { lever } = one, { x, z } = lever.foot;
    const busy = (lever.pull = player.busy = { time: 0, long: PULL.long, at: this.knob(lever, new THREE.Vector3()), aim: Math.atan2(player.position.x - x, player.position.z - z), when: PULL.off, then: () => (this.sound.play("lever"), this.shutDown(one)) });
    hero.hands = (arm) => (arm.side === "Right" && player.busy === busy ? { at: busy.at, much: smooth(busy.time / 0.36) * (1 - smooth((busy.time - 0.95) / 0.3)) } : null);
    return true;
  }

  // A fist met something in here that does not break
  struck(solid, form) {
    if (solid === this.glass) return this.answer(form === "haddad" ? "The glass is charged. Not even he gets through while the generators run." : "The glass is charged. Shut down the generators first."), true;
    if (solid === this.exit.solid) return this.answer(form === "saeq" ? "The door has no power. Hit the socket next to it." : "The exit is dead without power."), true;
    return false;
  }

  // Something breaks: the cover of the first generator, or the glass. The same list as from room_look.js
  shatter(name, from) {
    if (name === "generator_cover") {
      this.shutDown(this.generators[0]);
      return this.panels.map((panel) => this.fling(panel, from, 3, 0.14, true));
    }
    this.free(from);
    this.tube.visible = false;
    const { base, glass } = this.plan.capsule, pieces = [], wide = (2 * glass.radius * Math.PI) / 11;
    for (let i = 0; i < 11; i++) for (let k = 0; k < 4; k++) {
      const a = ((i + 0.5 * (k % 2)) / 11) * 2 * Math.PI, tall = (glass.top - base.height) / 4, shard = new THREE.Mesh(new THREE.CircleGeometry(wide * (0.5 + 0.2 * Math.random()), 3 + Math.floor(Math.random() * 3)), this.pane);
      shard.position.set(this.middle.x + Math.sin(a) * glass.radius, base.height + tall * (k + 0.5), this.middle.z + Math.cos(a) * glass.radius);
      shard.rotation.y = a;
      pieces.push(this.fling(shard, from, 1.6, 0.03));
    }
    this.pane.opacity = 0.42; // of the grey glass
    return pieces;
  }

  // A piece that flies away from a blow. hard: metres a second right where the fist is, into: out into the room, there is a machine behind it
  fling(mesh, from, hard, rest, into = false) {
    const piece = new THREE.Group(), away = mesh.position.clone().sub(from), near = 1 / (0.6 + away.length());
    piece.position.copy(mesh.position);
    mesh.position.set(0, 0, 0);
    piece.add(mesh);
    const speed = away.setY(0).normalize().multiplyScalar(0.8 + hard * near).setY(0.6 + hard * 0.6 * near + Math.random());
    if (into) speed.z += 2.2 + hard * near;
    return { piece, speed, spin: new THREE.Vector3().randomDirection().multiplyScalar(1 + 4 * near), life: 2.6 + Math.random(), rest };
  }

  // Lamps that reach the bodies, for corridor.js
  bodyLamps() {
    const all = {};
    for (const { name, place, channel, power } of this.lamps) all[`power_${name}`] = { place, colour: this.shine[channel].colour, much: (this.looks ? 0.95 : 1.5) * power * this.shine[channel].much };
    // His own light comes from inside of him: for himself it hangs over his head, or it would burn his arms white
    const own = this.player.form === "saeq";
    all.glow = own ? { place: over.copy(this.player.position).setY(this.player.position.y + 3.4), colour: this.glow.colour, much: this.spark ? 0.35 : 1.1 } : { place: this.glow.at, colour: this.glow.colour, much: 1.2 };
    return all;
  }

  // Where a spark would go from here: the nearest thing with a plug in front of him. at: a place, looks: radians
  target(from, looks) {
    flat.subVectors(this.socket, from).setY(0);
    const far = flat.length();
    return far < SPARK.far && (far < 1 || flat.divideScalar(far).dot(v.set(-Math.sin(looks), 0, -Math.cos(looks))) > 0.3) ? this.socket : null;
  }

  // ---------------------------------------------------------------- what happens here
  shutDown(one) {
    if (!one.on) return;
    one.on = false;
    this.off++;
    this.power = 0.75 - 0.17 * this.off;
    this.sound.play("powerdown");
    if (this.off < 3) return void (this.mode = "drained"), this.answer(`Generator ${one.i + 1} is down. ${3 - this.off === 1 ? "One" : "Two"} to go, and less of the water is live.`, 4);
    this.mode = "dark";
    this.since = 0;
    this.watch = 2.4;
    this.glass.role = "breakable_by_haddad";
    this.answer("Lights out! The whole lab is dark. The capsule has no power now: break the glass.", 5);
  }

  // The glass is gone. He falls to the side where nobody stands
  free(from) {
    const { player, middle, home } = this, best = { far: -1 };
    for (let i = 0; i < 16; i++) {
      const a = (i / 16) * 2 * Math.PI, x = middle.x + Math.sin(a) * 2, z = middle.z + Math.cos(a) * 2, far = Math.min(2.6, Math.hypot(x - player.position.x, z - player.position.z)) + 0.3 * (z > middle.z) + 0.2 * (x < middle.x);
      if (far > best.far) Object.assign(best, { far, x, z });
    }
    home.set(best.x, 0, best.z);
    Object.assign(this, { mode: "drops", since: 0, power: 0.1 });
    this.sound.play("glass");
    this.shake(0.7);
  }

  give() {
    const { player, hero, home } = this, chest = home.clone().setY(1.0);
    const busy = (player.busy = { time: 0, long: GIVE.long, at: chest, aim: Math.atan2(player.position.x - home.x, player.position.z - home.z), when: GIVE.wakes, then: () => this.wake() });
    hero.hands = (arm) => (arm.side === "Left" && player.busy === busy ? { at: chest, much: smooth(busy.time / GIVE.from) * (1 - smooth((busy.time - 1.4) / 0.4)) } : null);
  }

  wake() {
    Object.assign(this, { mode: "wakes", since: 0 });
    this.sound.play("wake");
    this.answer("It is waking up!", 2);
  }

  // The flash: he is in the watch
  taken() {
    this.keep();
    this.answer(document.body.classList.contains("touch") ? "Saeq is in your watch! Tap Change and choose who you want to be." : "Saeq is in your watch! Press E and choose who you want to be.", 7);
  }
  // He belongs to the player now
  keep() {
    Object.assign(this, { mode: "with", taking: false, met: true, power: 1 });
    this.kneel(0);
    this.saeq.stop();
    this.saeq.body.position.y = 0;
    this.saeq.body.visible = false;
    if (this.own) this.solids.splice(this.solids.indexOf(this.own), 1), (this.own = null);
    this.swallow();
  }

  // He is on his knees, 1 = all the way. Hips and head go down, the shins lie behind him
  kneel(much) {
    this.saeq.knees = much;
    this.saeq.bow = 0.85 * much;
  }

  // Everybody who stands in live water gets it. The hero flies back to a dry place, Haddad is numb for a moment, Saeq likes it
  shock(dt) {
    const { player, sound } = this;
    this.hurt = Math.max(0, this.hurt - dt);
    if (player.stun > 0) {
      player.stun = Math.max(0, player.stun - dt);
      this.haddad.curl = player.stun ? 0.12 + 0.07 * Math.sin(this.time * 55) : 0;
    }
    if (!this.shocking || this.hurt || !this.inside || player.position.y > 0.1 || player.form === "saeq" || player.thrown || !this.live(player.position)) return;
    if (this.creature().jump.flies) return; // in the air nothing gets him
    if (player.form === "haddad") {
      if (player.stun > 0 || this.changing()) return;
      this.hurt = 1.2;
      player.stun = NUMB;
      player.aim = player.turn;
      sound.play("zap");
      this.shake(0.8);
      return void this.tell("Even Haddad feels that. Keep off the water when it lights up.", 3.5);
    }
    this.throwHero(this.wayToDry());
    if (!player.thrown) return;
    this.hurt = 1.2;
    sound.play("zap");
    this.tell("The water is live! Wait until it goes dark, or stay on the mats.", 4);
  }

  // The direction in which he lands on something dry, if there is one
  wayToDry() {
    const { x, z } = this.player.position, form = this.form(), best = { score: -9 };
    for (let i = 0; i < 24; i++) {
      const a = (i / 24) * 2 * Math.PI, dx = Math.sin(a), dz = Math.cos(a), lands = v.set(x + dx * 1.6, 0, z + dz * 1.6), clear = this.isClear(lands, form) && this.isClear(w.set(x + dx * 0.8, 0, z + dz * 0.8), form);
      const score = (clear ? 2 : 0) - Math.max(-0.2, this.deep(lands.x, lands.z)) * 2 - 0.2 * (dx > 0);
      if (score > best.score) Object.assign(best, { score, dx, dz });
    }
    return flat.set(best.dx, 0, best.dz).clone();
  }

  // ---------------------------------------------------------------- the spark of the monster
  fire() {
    const { saeq, player } = this, from = saeq.fist.getWorldPosition(new THREE.Vector3()), plug = this.target(player.position, player.turn);
    const to = plug ? plug.clone() : from.clone().add(v.set(-Math.sin(player.turn), -0.1, -Math.cos(player.turn)).multiplyScalar(2.2));
    this.spark = { from, to, time: 0, next: 0, plug };
    this.sound.play("zap", 0, plug ? 1 : 0.6);
    if (!plug || this.exit.goal) return;
    this.exit.goal = this.exit.high;
    this.watch = 0;
    this.shake(0.4);
    this.sound.play("motor", 0.2);
    this.answer("The exit is opening!", 3);
  }

  drawSpark(dt) {
    const { saeq, player, spark } = this;
    if (player.form === "saeq" && saeq.swinging) {
      if (!this.sparked && saeq.hit.time >= saeq.hitTime - 0.02) (this.sparked = true), this.fire();
    } else this.sparked = false;
    this.bolt.visible = Boolean(this.spark);
    if (!spark) return;
    if ((spark.time += dt) > SPARK.long) return void ((this.spark = null), (this.bolt.visible = false));
    if (spark.time < spark.next) return;
    spark.next = spark.time + SPARK.again;
    if (player.form === "saeq") saeq.fist.getWorldPosition(spark.from);
    const far = spark.from.distanceTo(spark.to), points = Array.from({ length: 9 }, (_, i) => spark.from.clone().lerp(spark.to, i / 8).add(v.randomDirection().multiplyScalar(i % 8 ? 0.07 * far * Math.random() : 0))), path = new THREE.CurvePath();
    for (let i = 1; i < points.length; i++) path.add(new THREE.LineCurve3(points[i - 1], points[i]));
    this.bolt.geometry.dispose();
    this.bolt.geometry = new THREE.TubeGeometry(path, 24, 0.013, 4);
  }

  // ---------------------------------------------------------------- the monster before he is in the watch
  act(dt) {
    const { saeq, mode, middle, home, player } = this, { body } = saeq;
    if (this.met) return;
    body.visible = this.group.visible;
    if (!body.visible) return;
    this.since += dt;
    const t = this.since;
    if (mode === "waiting" || mode === "drained" || mode === "dark") { // he hangs in the capsule, and every beat hurts him
      const jerk = this.shocking ? 0.12 * Math.sin(this.time * 47) : 0;
      saeq.curl = 0.34 + 0.04 * Math.sin(this.time * 1.3) + jerk * 0.5;
      saeq.bow = 0.42 + jerk;
      body.position.copy(middle).y = 0.72 + 0.03 * Math.sin(this.time * 0.9);
    } else if (mode === "drops") {
      const k = smooth(t / DROP);
      saeq.curl = 0.34 * (1 - k);
      this.kneel(k);
      body.position.lerpVectors(middle, home, k).y = 0.72 * (1 - k * k) + 0.25 * Math.sin(Math.PI * k);
      body.rotation.y += Math.atan2(Math.sin(this.faces() - body.rotation.y), Math.cos(this.faces() - body.rotation.y)) * (1 - Math.exp(-dt * 6));
      if (t > DROP) {
        saeq.curl = 0;
        this.mode = "fallen";
        this.sound.play("thud");
        this.own = this.solid("saeq", new THREE.Box3(new THREE.Vector3(home.x - 0.35, 0, home.z - 0.35), new THREE.Vector3(home.x + 0.35, 1.2, home.z + 0.35)), null, false, "cylinder");
        this.answer("It has no power left. Hold your watch to it.", 4);
      }
    } else if (mode === "fallen") saeq.bow = 0.85 + 0.03 * Math.sin(this.time * 1.7);
    else if (mode === "wakes") {
      this.power = Math.max(this.power, smooth(t / RISES));
      this.kneel(1 - smooth((t - 0.35) / (RISES - 0.35)));
      if (t > RISES) (this.mode = "looks"), (this.since = 0);
    } else if (mode === "looks" && !this.taking) {
      saeq.bow = 0.1 * Math.sin(Math.PI * Math.min(1, t / LOOKS)); // he nods
      if (t > LOOKS && player.form === "hero" && !player.busy && !player.thrown && !this.changing()) {
        player.aim = Math.atan2(player.position.x - home.x, player.position.z - home.z);
        this.taking = true;
        this.watchTakes();
      }
    }
    if (mode !== "drops" && home.lengthSq()) {
      const turn = this.faces() - body.rotation.y;
      if (mode === "wakes" || mode === "looks") body.rotation.y += Math.atan2(Math.sin(turn), Math.cos(turn)) * (1 - Math.exp(-dt * 4));
      body.position.copy(home).y = this.sinks;
    }
    saeq.update(dt, 0, false);
    if (saeq.knees) { // his knees or his toes carry him
      body.updateMatrixWorld(true);
      const down = saeq.lowest();
      if (mode === "drops") body.position.y -= down * smooth(t / DROP);
      else this.sinks -= down, (body.position.y -= down);
      if (mode === "drops") this.sinks = body.position.y;
    } else this.sinks = 0;
  }
  faces() { return Math.atan2(this.saeq.body.position.x - this.player.position.x, this.saeq.body.position.z - this.player.position.z); }

  // ---------------------------------------------------------------- every picture
  update(dt) {
    this.group.visible = this.open(); // the last door of the corridor is broken
    if (!this.group.visible) return;
    this.time += dt;
    const { player, plan, sound, exit } = this, { x, y, z } = player.position, { calm, warning, long } = plan.shock;
    if (!this.entered && this.inside) {
      this.entered = true;
      this.tell("So this is what powers the lab. They are draining it!", 4);
      this.watch = 1.8;
    }
    if (this.entered && this.off < 3) {
      const before = this.beat;
      this.beat = (this.beat + dt) % (calm + long);
      const near = this.inside ? 1 : 0.3;
      if (before < calm - warning && this.beat >= calm - warning) sound.play("buzz", 0, near);
      if (before < calm && this.beat >= calm) sound.play("crackle", 0, near);
    }
    if (this.watch > 0) (this.watch -= dt), this.lookAt(w.copy(this.middle).setY(1.5), dt);
    this.shock(dt);

    for (const one of this.generators) if (one.lever?.pull) {
      const { lever } = one;
      lever.mesh.rotation.x = lever.towards * (PULL.back + (PULL.down - PULL.back) * smooth((lever.pull.time - PULL.from) / (PULL.off - PULL.from)));
      this.knob(lever, lever.pull.at);
      if (player.busy !== lever.pull) lever.pull = null;
    }
    if (exit.up < exit.goal) this.lift(exit, Math.min(exit.goal, exit.up + LIFT * dt));
    this.act(dt);
    this.drawSpark(dt);

    // What he might need to hear
    const { mode } = this, hero = player.form === "hero";
    if (this.inside && this.off < 3) {
      if (this.generators[1].on && x > 20.8 && x < 28 && z > -7.4 && !this.small(player.position)) this.once(hero ? "The lever is in the narrow gap behind this generator. Follow the yellow arrows." : "The lever is in the narrow gap behind this generator. Too narrow for Haddad, but not for you.", 4.5);
      if (hero && this.generators[2].on && x > 28.6 && z < -11.6 && y < 0.1) this.once("Up there is a lever. Jump onto the case first.", 4);
      if (player.form === "haddad" && this.generators[2].on && x > 29 && z < -11.2) this.once("He is too heavy to jump up there.", 3.5);
    }
    if (mode === "dark" && hero && this.since > 7) this.once("Glass that thick? That is a job for Haddad.", 4);
    if (mode === "with" && !exit.goal && player.form === "saeq") this.once("Fast, and full of electricity. The socket next to the exit!", 4.5);
    if (exit.goal && x > plan.ends_at_x && !this.done) {
      this.done = true;
      this.since = 0;
      sound.play("steps");
      this.answer("Footsteps. Somebody noticed that the lights went out… To be continued.", 9);
    } else if (this.done) this.since += dt;
    this.speak();
    this.paint();
  }

  // Lamps, water, cables: what changes with time
  paint() {
    const { time: t, shine, water, plan, player, saeq } = this, { calm, warning, long } = plan.shock, quiet = this.calm.matches, dark = this.off === 3;
    for (const one of this.generators) {
      one.lit = Math.max(0, Math.min(1, one.lit + (one.on ? 0.05 : -0.05)));
      const lamp = shine[one.i], dies = !one.on && one.lit > 0 && !quiet && Math.sin(one.lit * 40) > 0.2;
      if (one.lit) lamp.colour.setRGB(...WHITE), (lamp.much = dies ? 0.15 : one.lit);
      else lamp.colour.setRGB(...RED), (lamp.much = quiet ? 0.42 : 0.34 + 0.14 * Math.sin(t * 2.4)); // the emergency light comes on
      water.live.value.setComponent(one.i, one.on ? 1 : 0);
      one.glow.value = one.on ? 1 : 0;
    }
    const beat = quiet ? 0.7 : 0.55 + 0.45 * Math.sin(t * 5);
    for (const { on, lever } of this.generators) if (lever) (lever.shine.visible = on), lever.shine.material.color.setRGB(1, 0.32, 0.03).multiplyScalar(0.7 + 0.9 * beat);
    this.arrows.forEach((arrow, i) => {
      arrow.visible = this.generators[plan.arrows.of].on;
      arrow.material.color.setRGB(1, 0.62, 0.05).multiplyScalar(quiet ? 0.7 : 0.4 + 0.75 * Math.max(0, Math.sin(t * 4 - i * 0.8)) ** 3);
    });
    const into = this.beat - calm, warns = this.entered && !dark && this.beat > calm - warning && into < 0;
    water.time.value = t;
    water.warn.value = warns ? (quiet ? 0.5 : 0.35 + 0.65 * Math.abs(Math.sin(t * 17))) : 0;
    water.charge.value = this.shocking ? smooth(into / 0.06) * smooth((long - into) / 0.15) * (quiet ? 0.6 : 0.75 + 0.25 * Math.sin(t * 61)) : 0;
    shine[3].much = this.mode === "waiting" || this.mode === "drained" || this.mode === "dark" ? this.power * (quiet ? 1 : 0.9 + 0.1 * Math.sin(t * 9)) + 0.7 * water.charge.value : 0;
    for (const { colour, much, seen } of shine) seen.copy(colour).multiplyScalar(much);
    for (const { glass, channel } of this.lamps) glass?.material.color.copy(shine[channel].seen).multiplyScalar(2.4);
    this.looks?.show();
    this.eye.material.color.setRGB(0.1, 0.5, 1).multiplyScalar(this.exit.goal ? 1.6 : this.mode === "with" ? (quiet ? 0.8 : 0.5 + 0.5 * Math.sin(t * 5)) : 0.06);

    // The lamp that moves about: his own light, his spark, and at the end the torches of the guards
    const { glow, spark } = this, own = player.form === "saeq", seen = own || (!this.met && !["waiting", "drained", "dark"].includes(this.mode));
    if (this.done) glow.at.set(38.3, 1.5 + 0.2 * Math.sin(t * 3.1), -7.9 + 0.9 * Math.sin(t * 1.7)), glow.colour.setRGB(1, 0.94, 0.8).multiplyScalar(2.6 * smooth((this.since - 0.8) / 1.6));
    else if (spark) glow.at.copy(spark.from).lerp(spark.to, 0.6), glow.colour.setRGB(...BLUE).multiplyScalar(16 * (1 - spark.time / SPARK.long));
    else if (seen) glow.at.copy(saeq.body.position).y += 1.2, glow.colour.setRGB(...BLUE).multiplyScalar(2.6 * (own ? 1 : this.power));
    else glow.colour.setRGB(0, 0, 0);
    this.charged(own ? (saeq.swinging ? 1.25 : 0.9 + 0.1 * Math.sin(t * 3)) : this.power * (quiet ? 1 : 0.88 + 0.12 * Math.sin(t * 7)) + 0.4 * water.charge.value);
  }
}
