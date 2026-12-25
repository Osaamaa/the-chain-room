// The corridor of the lab behind the broken wall. All places and sizes come from parts/lab_corridor.parts.json: change a number there and
// refresh the page. The player needs both bodies here: only Haddad stands the steam and breaks the last door, only the hero fits through
// the small passage. main.js moves the player and hands in what this file needs from the game.
// It is built from grey boxes, and those stay what bodies and the camera bump into. corridor_look.js lays the finished look on top of them
// as soon as it is loaded, a little after the first room has started.
import * as THREE from "three";
import { CorridorLook } from "./corridor_look.js";
import { GreyPlace, at, block, boxOf, smooth } from "./grey.js";
import { LIGHT } from "./room_look.js";

const WHITE = [0.8, 0.93, 1], ALARM = [1.9, 0.1, 0.05]; // the first lamp before and after the gate falls
const COLOURS = [WHITE, WHITE, [0.16, 0.45, 1], [0.78, 0.96, 0.98]]; // of the four lights, see "channel" in the file
const LATER = 1500; // milliseconds after the start of the game: then the finished look begins to load
const WARNING = 0.35, FALL = 11, RISE = 1.25; // the gates: seconds of alarm before the first one falls, metres a second in every second, and metres a second
const PULL = { long: 1.3, from: 0.42, gate: 0.8, back: -0.12, down: 0.95 }; // the lever: seconds, and how far it leans before and after (radians)
// The wheel that shuts the steam. Both hands hold it, one on each side. pulls: [from, to, degrees], seconds; between them the hands go back for
// the next one. stuck: the share of the first pull in which nothing moves yet. grip: seconds until they hold it, high: how far above the middle
// of the wheel a hand begins (degrees), off: from the rim back to the wrist (metres), away: how far he stands from it, bow: how far he leans over, close: how far the fingers bend
const TURN = {
  haddad: { grip: 0.6, high: 38, pulls: [[0.65, 2.0, 76], [2.35, 3.05, 76], [3.4, 4.05, 76]], stuck: 0.45, long: 4.7, off: 0.24, wide: 0.02, away: 1.27, near: 2.5, bow: 0.3, close: 0.6 },
  hero: { grip: 0.4, high: 38, pulls: [[0.45, 1.05, 4], [1.2, 1.95, 5]], stuck: 0, long: 2.5, off: 0.07, wide: 0.01, away: 0.36, near: 1.4, bow: 0.12, close: 0.75 },
};
const PALM = 1.1; // radians: the thumbs point up, like on the wheel of a car
const VIEW = { yaw: -2.2, pitch: -0.2 }; // from where one sees both hands: behind his right shoulder
const v = new THREE.Vector3(), w = new THREE.Vector3(), out = new THREE.Vector3();

export class Corridor extends GreyPlace {
  static load() {
    return new THREE.FileLoader().setResponseType("json").loadAsync(new URL("../parts/lab_corridor.parts.json", import.meta.url).href);
  }

  // game: { scene, dress, player, hero, sound, calm, blockers, grounds, addSolid, say, throwHero, lookAt, lookFrom, shake, leaveFirstRoom }
  constructor(plan, game) {
    super(plan, game, COLOURS);
    Object.assign(this, { shut: false, falling: 0, steam: 1, steamOn: true, watch: 0, broken: false, done: false });
    this.build();
    this.lights = [{ light: this.dress.lampLight, lamp: "first", k: 1 }, { light: this.dress.exitLight, lamp: "hatch", k: 1 }];
    this.move();
    this.ready = new Promise((done) => setTimeout(done, LATER)).then(() => this.dressUp()).catch((error) => console.warn("The corridor keeps its grey boxes:", error));
  }

  // The finished look takes the place of the grey boxes. It can come at any moment, also when the player is already in here
  async dressUp() {
    const looks = await CorridorLook.load(this.dress);
    await looks.warmUp(this.scene, new THREE.PerspectiveCamera());
    const { group, grey, lockdown, steel, wheel, lever, plan } = this, { pieces } = looks;
    for (const [gate, mesh] of [[lockdown, looks.lockdown], [steel, looks.steel]]) {
      mesh.position.y = gate.mesh.position.y;
      mesh.visible = gate.mesh.visible;
      group.add((gate.mesh = mesh));
    }
    pieces.wheel.rotation.z = wheel.rotation.z;
    pieces.lever.rotation.x = lever.rotation.x;
    group.add(looks.group, (this.wheel = pieces.wheel), (this.lever = pieces.lever));
    if (!this.broken) {
      const [, tall] = plan.gates.find((g) => g.name === "power_door").panels;
      this.panels = this.panels.map((_, i) => pieces[`panel_${Math.floor(i / tall)}_${i % tall}`]);
      group.add(...this.panels);
    }
    group.remove(grey);
    grey.traverse((o) => (o.geometry?.dispose(), o.material?.map?.dispose()));
    this.looks = looks;
    this.move();
    looks.mirrorAgain("a"), looks.mirrorAgain("b");
  }

  // ---------------------------------------------------------------- building
  build() {
    const { plan, grey } = this;
    this.buildParts();
    const gates = Object.fromEntries(plan.gates.map((g) => [g.name, g]));
    this.lockdown = this.makeGate(gates.lockdown_gate);
    this.steel = this.makeGate(gates.steel_gate);
    this.lift(this.lockdown, this.lockdown.high);
    this.lockdown.mesh.visible = false;
    this.makeDoor(gates.power_door);
    this.makeValve();
    this.makeLever();
    this.makeSteam();
    for (const opening of plan.openings) if (opening.from) this.makeGlass(opening);
    for (const sign of plan.signs) this.makeSign(sign);
    for (const x of plan.warnings) this.makeWarning(x);

    for (const lamp of this.lamps) {
      if (lamp.name === "power") continue;
      lamp.glass = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.07, 0.2), new THREE.MeshBasicMaterial());
      lamp.glass.position.copy(lamp.place).y += 0.1;
      grey.add(lamp.glass);
    }
    // The blue light that gets out under the door
    const { min, max } = gates.power_door;
    this.leak = new THREE.Mesh(new THREE.PlaneGeometry(1.1, max[1] - min[1]), new THREE.ShaderMaterial({
      uniforms: { much: { value: 1 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: "varying vec2 at; void main() { at = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
      fragmentShader: "varying vec2 at; uniform float much; void main() { float side = smoothstep(0.0, 0.12, at.y) * smoothstep(1.0, 0.88, at.y); gl_FragColor = vec4(vec3(0.12, 0.42, 1.0) * much * side * (0.55 * pow(at.x, 3.0) + 1.6 * pow(at.x, 40.0)), 1.0); }",
    }));
    this.leak.rotation.x = -Math.PI / 2;
    this.leak.position.set(min[0] - 0.55, 0.012, -(min[1] + max[1]) / 2);
    grey.add(this.leak);
  }

  // The last door is made of the pieces it breaks into
  makeDoor(door) {
    const box = boxOf(door), [wide, tall] = door.panels, size = box.getSize(new THREE.Vector3());
    this.panels = [];
    for (let i = 0; i < wide; i++) for (let k = 0; k < tall; k++) {
      const one = box.clone();
      (one.min.z = box.min.z + (size.z * i) / wide), (one.max.z = box.min.z + (size.z * (i + 1)) / wide);
      (one.min.y = box.min.y + (size.y * k) / tall), (one.max.y = box.min.y + (size.y * (k + 1)) / tall);
      this.panels.push(this.mesh([[block(one, 0.012), "power"]], one.getCenter(new THREE.Vector3())));
    }
    this.door = this.solid(door.name, box, door.role, true);
    this.door.talk = { strong: "This door is too strong for you. Transform into Haddad first.", down: "The door is down!" };
  }

  makeValve() {
    const { min, max, wheel_at: place, across } = this.plan.valve, middle = at(place), ring = new THREE.TorusGeometry(across / 2, 0.04, 8, 20).translate(...middle.toArray());
    const spokes = [0, 1].map((i) => new THREE.BoxGeometry(across, 0.05, 0.04).rotateZ((i * Math.PI) / 2).translate(...middle.toArray()));
    this.wheel = this.mesh([ring, ...spokes].map((shape) => [shape, "valve"]), middle);
    this.valve = this.solid("valve", boxOf({ min, max }), "valve"); // no wall for the camera: beside it the camera would jump
    // The pipe that goes up stands right above it. Haddad's fist comes down from above and can meet that one first, which is just as good
    this.valves = [this.valve, [...this.mine].find((s) => s.object.name === "steam_pipe_up")];
    this.valves[1].role = "valve";
    Object.assign(this, { across, turned: 0, turning: null }); // turned: how far it is shut, 0 to 1
  }

  makeLever() {
    const { at: place, long } = this.plan.lever, foot = at(place), bar = new THREE.CylinderGeometry(0.018, 0.022, long, 10).translate(foot.x, foot.y + long / 2, foot.z), knob = new THREE.SphereGeometry(0.045, 12, 8).translate(foot.x, foot.y + long, foot.z);
    this.lever = this.mesh([[bar, "metal"], [knob, "lever"]], foot);
    this.lever.rotation.x = -PULL.back;
    this.pull = null;
  }

  // Where the wrist has to be to hold the knob
  knob(to) {
    const { at: place, long } = this.plan.lever, lean = this.lever.rotation.x;
    return to.copy(at(place)).add(v.set(0, Math.cos(lean) * long + 0.02, Math.sin(lean) * long - 0.09));
  }

  makeSteam() {
    const { jets_x: jets, height, wall_y: wall } = this.plan.steam, each = 10, places = [], own = []; // every cloud covers a big part of the screen: 16 of them cost 3 ms more a picture than 10 denser ones
    for (const x of jets) for (let i = 0; i < each; i++) places.push(x, height, -wall), own.push((i + Math.random() * 0.5) / each, Math.random(), Math.random(), Math.random());
    const dots = new THREE.BufferGeometry();
    dots.setAttribute("position", new THREE.Float32BufferAttribute(places, 3));
    dots.setAttribute("own", new THREE.Float32BufferAttribute(own, 4));
    this.cloud = new THREE.Points(dots, new THREE.ShaderMaterial({
      uniforms: { time: { value: 0 }, much: { value: 1 }, big: { value: 700 } }, transparent: true, depthWrite: false,
      vertexShader: `attribute vec4 own; uniform float time, much, big; varying float seen;
void main() {
  float t = fract(time * (0.62 + 0.2 * own.y) + own.x), way = 1.0 - (1.0 - t) * (1.0 - t);
  vec3 p = position + vec3((own.z - 0.5) * 1.3 * way, (own.w - 0.5) * 2.0 * way + 0.55 * t * t, -3.2 * way * mix(0.35, 1.0, much));
  vec4 eye = modelViewMatrix * vec4(p, 1.0);
  gl_Position = projectionMatrix * eye;
  gl_PointSize = min(520.0, big * (0.18 + 1.5 * way) / max(0.3, -eye.z));
  seen = much * smoothstep(0.0, 0.05, t) * (1.0 - t * t * t) * (0.55 + 0.45 * smoothstep(0.35, 0.0, way)) * smoothstep(0.5, 2.2, -eye.z); // right in front of the eye it would hide everything
}`,
      fragmentShader: `varying float seen;
void main() {
  float g = max(0.0, 1.0 - 2.0 * length(gl_PointCoord - 0.5));
  gl_FragColor = vec4(vec3(0.5, 0.54, 0.55), 0.74 * seen * g * g * (3.0 - 2.0 * g));
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`,
    }));
    this.cloud.frustumCulled = false;
    this.cloud.renderOrder = 5;
    this.group.add(this.cloud);
  }

  makeGlass({ name, min, max, from, height, broken }) {
    const middle = (min[1] + max[1]) / 2, box = boxOf({ min: [min[0], middle - 0.02, from], max: [max[0], middle + 0.02, height] });
    this.solid(name, box);
    this.blockers.push({ box: boxOf({ min: [...min, from], max: [...max, height] }).expandByScalar(0.18), object: Object.assign(new THREE.Object3D(), { name }), corridor: true }); // as thick as the wall, or the camera gets caught in the opening
    const pane = new THREE.MeshBasicMaterial({ color: "#8fb7c4", transparent: true, opacity: broken ? 0.34 : 0.1, side: THREE.DoubleSide, depthWrite: false });
    const wide = max[0] - min[0], tall = height - from, shape = new THREE.Shape([[0, 0], [wide, 0], [wide, tall], [0, tall]].map(([x, y]) => new THREE.Vector2(x, y)));
    if (broken) { // a hole with teeth, as if something had thrown itself against it
      const teeth = 18;
      shape.holes.push(new THREE.Path(Array.from({ length: teeth }, (_, i) => {
        const a = (2 * Math.PI * i) / teeth, far = (i % 2 ? 0.62 : 0.9) + 0.13 * Math.sin(i * 7.3);
        return new THREE.Vector2(wide * (0.5 + 0.47 * far * Math.cos(a)), tall * (0.5 + 0.47 * far * Math.sin(a)));
      })));
    }
    const mesh = new THREE.Mesh(new THREE.ShapeGeometry(shape), pane);
    mesh.position.set(min[0], from, -middle);
    this.grey.add(mesh);
  }

  // Yellow and black stripes on the floor, right across the corridor
  makeWarning(x) {
    const paper = Object.assign(document.createElement("canvas"), { width: 64, height: 64 }), pen = paper.getContext("2d");
    pen.fillStyle = "#8f7417";
    pen.fillRect(0, 0, 64, 64);
    pen.fillStyle = "#17181a";
    for (const from of [-32, 32]) pen.beginPath(), pen.moveTo(from, 64), pen.lineTo(from + 32, 64), pen.lineTo(from + 96, 0), pen.lineTo(from + 64, 0), pen.fill();
    const map = new THREE.CanvasTexture(paper), { min, max } = this.plan.places.find((p) => p.name === "corridor"), long = max[1] - min[1];
    map.colorSpace = THREE.SRGBColorSpace;
    map.wrapS = map.wrapT = THREE.RepeatWrapping;
    map.repeat.set(long / 0.3, 1);
    const stripe = new THREE.Mesh(new THREE.PlaneGeometry(long, 0.3), new THREE.MeshBasicMaterial({ map, color: "#8a8a8a" }));
    stripe.rotation.set(-Math.PI / 2, 0, Math.PI / 2);
    stripe.position.set(x, 0.006, -(min[1] + max[1]) / 2);
    this.grey.add(stripe);
  }

  // ---------------------------------------------------------------- what main.js asks
  // Is this place in the steam? more: metres around it that count too
  hot({ x, z }, more = 0) {
    const { from_x: from, to_x: to } = this.plan.steam;
    return this.steam > 0.35 && x > from - more && x < to + more && z < -7.8 && z > -11.9;
  }
  // Is he in the corridor itself? The first room is as wide as its first five metres, on the other side of the wall
  get entered() { const { x, z } = this.player.position; return x > 2.4 && z < -7.8; }

  // The two small rooms beside the corridor, where Haddad has no space
  small({ x, z }) { return z < -11.4 && x > 9 && x < 14.4; }
  // How far the camera may stand to his side: 1 = as always, 0 = straight behind him in the small passage
  wide({ x, z }) {
    if (!this.group.visible || x < 9 || x > 14.4) return 1;
    if (z < -11.4 && x > 11.2) return 0.4;
    return Math.max(smooth((z + 11) / 0.9), z > -11.4 ? smooth(Math.abs(x - 10) - 0.9) : 0); // narrower and narrower towards the little door
  }

  offer() {
    const { player, plan, steel } = this, { x, z } = player.position;
    if (!this.group.visible || player.busy || player.goes || player.thrown) return null;
    if (this.steamOn && Math.hypot(x - plan.valve.wheel_at[0], z + plan.valve.wheel_at[1]) < (TURN[player.form]?.near ?? 0)) return { kind: "wheel", text: "Turn the wheel" };
    if (player.form !== "hero") return null;
    if (!steel.goal && Math.hypot(x - plan.lever.at[0], z + plan.lever.at[1]) < 1.25) return { kind: "lever", text: "Pull the lever" };
    if (!this.shut && Math.hypot(x - plan.hatch.at[0], z + plan.hatch.at[1]) < 1) return { kind: "hatch", text: "Climb the ladder" };
    return null;
  }

  // One line that says what to do next
  get task() {
    const { x } = this.player.position;
    if (!this.group.visible || this.done) return "";
    if (!this.shut) return this.entered ? "Follow the signs to the Power Room" : "Go through the gap";
    if (this.steamOn) return "Shut off the steam";
    if (!this.steel.goal) return "Open the steel gate";
    if (this.broken) return "Go into the Power Room";
    return x > 12.7 ? "Break the last door" : "Go through the steel gate";
  }

  use() {
    const offer = this.offer(), { player, hero, sound } = this;
    if (!offer) return false;
    if (offer.kind === "wheel") return this.turnWheel();
    if (offer.kind === "hatch") {
      sound.play("rattle");
      this.answer("The hatch is locked from above. There must be another way out.");
      return true;
    }
    const { x, z } = this.lever.position, busy = (this.pull = player.busy = { time: 0, long: PULL.long, at: this.knob(new THREE.Vector3()), aim: Math.atan2(player.position.x - x, player.position.z - z), when: PULL.gate, then: () => this.openGate() });
    hero.hands = (arm) => (arm.side === "Right" && player.busy === busy ? { at: busy.at, much: smooth(busy.time / 0.36) * (1 - smooth((busy.time - 0.95) / 0.3)) } : null);
    return true;
  }

  // A fist met something of the corridor. Returns true when there was something to say or to do about it
  struck(solid, form) {
    if (this.valves.includes(solid)) {
      if (!this.steamOn) return false;
      this.answer("Hitting it will not help. Hold the wheel and turn it.");
      return true;
    }
    if (solid !== this.steel.solid && solid !== this.lockdown.solid) return false;
    this.answer(solid === this.lockdown.solid ? "This gate will not move again. The only way is forward." : form === "hero" ? "No way through. There must be a switch somewhere." : "Even he cannot break this gate. There must be a switch somewhere.");
    return true;
  }

  // The last door goes to pieces, away from him. The same list as from room_look.js
  shatter(name, from) {
    this.broken = true;
    this.leak.visible = false;
    this.looks?.mirrorAgain("b");
    return this.panels.map((panel) => {
      const piece = new THREE.Group(), away = panel.position.clone().sub(from), near = 1 / (0.6 + away.length());
      piece.position.copy(panel.position);
      panel.position.set(0, 0, 0);
      piece.add(panel);
      const speed = away.setX(0.4).setY(0).normalize().multiplyScalar(1 + 2 * near).setY(0.6 + 2 * near + Math.random());
      speed.x += 2 + 3.5 * near;
      return { piece, speed, spin: new THREE.Vector3().randomDirection().multiplyScalar(1 + 4 * near), life: 3 + Math.random(), rest: 0.14 };
    });
  }

  // ---------------------------------------------------------------- what happens here
  // He goes up to the wheel, takes it in both hands and turns it. The hero tries, and it does not move
  turnWheel() {
    const { player, plan, wheel } = this, form = player.form, how = TURN[form], body = this[form];
    if (!how || player.busy || player.goes || !this.steamOn) return false;
    const stand = new THREE.Vector3(wheel.position.x, 0, -(plan.valve.max[1] + how.away)), aim = Math.PI, all = how.pulls.reduce((sum, [, , much]) => sum + much, 0);
    player.goal = null;
    player.goes = { to: stand, aim, left: 2.2, free: false, then: () => {
      const last = how.pulls.at(-1)[1], busy = (player.busy = { time: 0, long: how.long, at: wheel.position, stand, aim, when: last, then: () => (form === "hero" ? this.answer("The wheel is stuck. This needs much more power.") : this.shutValve()) });
      player.aim = aim;
      this.turning = { busy, how, body, all, form, pull: -1, lift: 0, hands: [new THREE.Vector3(), new THREE.Vector3()] };
      body.hands = (arm) => {
        if (player.busy !== busy) return null;
        const much = smooth(busy.time / how.grip) * (1 - smooth((busy.time - last - 0.12) / 0.45)), shut = much * (1 - 0.8 * this.turning.lift);
        return { at: this.turning.hands[arm.side === "Left" ? 1 : 0], much, grip: how.close * shut, roll: PALM * much };
      };
    } };
    return true;
  }

  // Every picture while he turns it: how far the wheel is, and where his wrists are
  followHands(dt) {
    const { busy, how, body, all, form, hands } = this.turning, { player, wheel, across, sound } = this, t = busy.time, over = player.busy !== busy;
    let round = 0, held = how.high, lift = 0, effort = 0, pull = -1; // round: degrees the wheel has gone, held: degrees from the middle up to the right hand
    how.pulls.forEach(([from, to, much], i) => {
      const k = Math.max(0, Math.min(1, (t - from) / (to - from))), stuck = i ? 0 : how.stuck;
      let gone = smooth((k - stuck) / (1 - stuck)); // at first it does not move at all, then it gives in
      if (stuck) gone = gone * 0.96 + 0.04 * smooth(k / stuck);
      if (form === "hero") gone = smooth(k * 4) * (1 - smooth((k - 0.7) / 0.3)) * (0.8 + 0.2 * Math.sin(t * 38)); // it gives a little and springs back
      round += much * gone;
      if (t >= from) held = how.high - much * gone, (pull = i);
      if (k > 0 && k < 1) effort = Math.sin(Math.PI * Math.min(1, k * 1.15));
      const next = how.pulls[i + 1]?.[0];
      if (next && t > to && t < next) { // the hands let go and go back for the next pull
        const back = (t - to) / (next - to);
        held = how.high - much * gone * (1 - smooth(back)), (lift = Math.sin(Math.PI * back));
      }
    });
    if (pull !== this.turning.pull && pull >= 0) {
      const [from, to] = how.pulls[pull];
      sound.play("creak", 0, to - from), sound.play("strain", 0, 0.6);
      if (form === "haddad") sound.play("growl", 0.05, pull ? 0.5 : 0.9);
    }
    Object.assign(this.turning, { pull, lift });
    wheel.rotation.z = THREE.MathUtils.degToRad(round); // seen from in front of it: like a clock
    if (form === "haddad") {
      this.turned = Math.min(1, round / all);
      if (effort && !this.calm.matches) this.shake(0.12 * effort * (pull ? 0.6 : 1));
    }
    // He looks at the wall, so his right hand is at the smaller x
    const r = across / 2 + how.wide + 0.1 * lift * (form === "haddad" ? 1 : 0.5), a = THREE.MathUtils.degToRad(held), far = how.off + 0.16 * lift * (form === "haddad" ? 1 : 0.4);
    hands.forEach((hand, left) => hand.copy(wheel.position).add(v.set((left ? 1 : -1) * r * Math.cos(a), (left ? -1 : 1) * r * Math.sin(a), -far)));
    const much = smooth(t / how.grip) * (1 - smooth((t - how.pulls.at(-1)[1]) / 0.5));
    body.bow = over ? 0 : much * (how.bow + 0.1 * effort);
    player.aim = Math.PI - 0.13 * effort * much; // his shoulders go with it
    if (t < how.pulls.at(-1)[1]) this.lookFrom(VIEW.yaw, VIEW.pitch, dt);
    if (over) (this.turning = null), (body.hands = null);
  }

  shutValve() {
    this.steamOn = false;
    this.turned = 1;
    for (const solid of this.valves) solid.role = null;
    this.sound.play("valve");
    this.answer("The steam is off. Now somebody small could get through that little door.", 4.5);
  }

  openGate() {
    this.steel.goal = this.steel.high;
    this.watch = 2.9;
    this.sound.play("lever");
    this.sound.play("motor", 0.15);
    this.answer("The steel gate is going up!");
  }

  // Everything in here has happened, for /game/?power and for tests. main.js breaks the two walls
  skip() {
    const { lockdown, steel } = this;
    Object.assign(this, { falling: 1, steamOn: false, steam: 0 });
    for (const solid of this.valves) solid.role = null;
    lockdown.mesh.visible = true;
    lockdown.solid.box.min.y = 0;
    lockdown.speed = 99;
    this.lift(steel, (steel.goal = steel.high));
  }

  // While the first gate falls the camera comes over to this side of it. eye, back: where it looks from, and the way to the camera. Returns metres
  roomBehind(eye, back) {
    if (!this.falling || this.shut || back.x > -1e-3) return Infinity;
    return Math.max(0.3, (this.lockdown.solid.box.max.x + 0.25 - eye.x) / back.x);
  }

  update(dt) {
    const { player, dress, steel, lockdown, sound, plan } = this, { x, z } = player.position, haddad = player.form === "haddad";
    if (!dress.opening) return;
    this.group.visible = true;
    this.time += dt;

    // The gate falls behind him. Bodies stop there from the first moment, or somebody could be on the wrong side of it
    const late = this.entered && x > plan.lockdown_at_x;
    if (!this.falling && late) {
      lockdown.mesh.visible = true;
      lockdown.solid.box.min.y = 0;
      sound.play("alarm");
      this.tell("LOCKDOWN! The gate behind you is shut. The only way is forward.", 4.5);
      this.looks?.mirrorAgain("a"); // the lamp is red now
    }
    if (!this.shut && (this.falling || late) && (this.falling += dt) > WARNING) {
      lockdown.speed += FALL * dt;
      lockdown.mesh.position.y = Math.max(0, lockdown.mesh.position.y - lockdown.speed * dt);
      if (!lockdown.mesh.position.y) {
        this.lift(lockdown, 0);
        this.shut = true;
        sound.play("slam");
        this.shake(1);
        this.leaveFirstRoom();
        const { maps, shared, target } = this.dress; // the pictures that only the first room used leave the graphics card: a phone needs the space
        for (const one of [maps.wood.colour, maps.wood.relief, shared.lightMap.value, shared.marksMap.value, target]) one?.dispose();
      }
    }
    if (steel.up < steel.goal) {
      this.lift(steel, Math.min(steel.goal, steel.up + RISE * dt));
      if (steel.up === steel.goal) this.looks?.mirrorAgain("a"), this.looks?.mirrorAgain("b");
    }
    if (this.watch > 0) (this.watch -= dt), this.lookAt(w.set(steel.solid.box.min.x, 1.4, -9.7), dt);

    // The steam. It throws the hero back to the side he came from
    const most = this.steamOn ? 1 - 0.6 * this.turned : 0; // less with every pull on the wheel
    this.steam = this.steam < most ? Math.min(most, this.steam + dt) : Math.max(most, this.steam - dt / 1.4);
    if (this.hot(player.position)) {
      if (haddad) this.once("The steam does not even hurt him.", 3);
      else if (!player.thrown) {
        const back = x - plan.steam.from_x < plan.steam.to_x - x ? -1 : 1;
        this.throwHero(out.set(back, 0, 0));
        if (player.thrown) sound.play("hiss"), this.tell("Too hot for you! Haddad's skin can take it.", 3.5);
      }
    }
    if (this.turning) this.followHands(dt);

    // The lever goes down with his hand
    if (this.pull) {
      this.lever.rotation.x = -(PULL.back + (PULL.down - PULL.back) * smooth((this.pull.time - PULL.from) / (PULL.gate - PULL.from)));
      this.knob(this.pull.at);
      if (player.busy !== this.pull) this.pull = null;
    }

    if (haddad && !this.steamOn && Math.abs(x - 10) < 1 && z < -9.95) this.once("He is too big for this door. You are not.", 4);
    if (x > 14.2 && z > -11.4) this.once("Cell 02 is empty. Whatever was in there broke the glass.", 4.5);
    if (this.broken && x > 18.2) this.done = true; // the power room goes on from here (power.js)
    this.speak();
    this.move();
  }

  // Lamps, steam and sound: what changes with time
  move() {
    const { time: t, shine, dress } = this, quiet = this.calm.matches;
    const [, alarm, power, tube] = shine, since = t % 4.1;
    alarm.colour.setRGB(...(this.falling ? ALARM : WHITE));
    alarm.much = this.falling ? (quiet ? 0.75 : 0.3 + 0.7 * (0.5 + 0.5 * Math.sin(t * 4.5))) : 1;
    tube.much = quiet || !(since < 0.09 || (since > 0.32 && since < 0.4) || (since > 2.3 && since < 2.42)) ? 1 : 0.3; // an old tube: three short dips in four seconds
    const blue = quiet ? 0.85 : 0.75 + 0.25 * Math.sin(t * 2.3) * Math.sin(t * 3.9 + 1);
    power.much = this.broken ? blue : 0;
    for (const { colour, much, seen } of shine) seen.copy(colour).multiplyScalar(much);
    if (this.looks) {
      const [far, first, , tube] = shine.map(({ seen }) => seen);
      this.red ??= new THREE.Color();
      this.red.setRGB(1, 0.05, 0.03).multiplyScalar(this.falling && !quiet ? 0.2 + 0.6 * Math.max(0, Math.sin(t * 4.5 + 2)) : 0.26); // turns with the alarm, never together with the lamp
      this.looks.show({ control: far, far, first, tube, red: this.red, blue: power.colour, open: smooth(this.steel.up / this.steel.high), broken: this.broken, blink: blue, time: t });
    } else {
      for (const { glass, channel } of this.lamps) glass?.material.color.copy(shine[channel].seen).multiplyScalar(3.4);
      this.leak.material.uniforms.much.value = blue;
    }
    this.cloud.visible = this.steam > 0.01;
    const { uniforms } = this.cloud.material;
    uniforms.time.value = t;
    uniforms.much.value = this.steam;
    uniforms.big.value = 0.866 * dress.renderer.domElement.height;
    const { from_x: from, to_x: to } = this.plan.steam, { x, z } = this.player.position, far = Math.hypot(Math.max(from - x, 0, x - to), Math.max(0, z + 7.8, -11.4 - z));
    this.sound.steam(this.group.visible ? this.steam * Math.max(0, 1 - far / 9) ** 2 : 0);
  }

  // Right before a picture is drawn. A camera close to the wheel would see nothing else
  clear(camera) {
    this.wheel.visible = this.wheel.position.distanceTo(camera.position) > 0.75;
    if (!this.looks) return;
    this.looks.cull(camera, this.steel.up > 0);
    this.looks.mirrorOne(this.group, [this.cloud]);
  }

  // The bodies get their light from the two lamps that reach them best. Two lights go from lamp to lamp, so nobody costs more here than in the first room
  lightBodies(dt) {
    if (!this.group.visible) return;
    const { player: { position: { x, z } }, dress, shine } = this, further = x > 19.5 && this.next?.bodyLamps(), inside = x > 1.4 && z < -7.7, side = z < -11.55;
    this.sky = Math.max(0, Math.min(1, (this.sky ?? 1) + (inside ? -dt : dt) * 2.5)); // the light through the grate of the first room knows no walls
    dress.skyLight.intensity = 4.6 * Math.PI * this.sky;
    const all = { hatch: { place: dress.exitAt, colour: LIGHT.exit, much: 4.5 * dress.open } };
    if (further) Object.assign(all, further);
    else if (!inside) all.first = { place: dress.lampAt, colour: LIGHT.lamp, much: 2.5 * dress.lit };
    else for (const lamp of this.lamps) if ((lamp.in === "side") === side || (lamp.name === "flicker" && z > -12.6)) all[lamp.name] = { place: lamp.place, colour: shine[lamp.channel].colour, much: lamp.power * shine[lamp.channel].much };
    if (this.shut) delete all.hatch;
    const reach = ({ place, much }) => much / (1.5 + (place.x - x) ** 2 + (place.z - z) ** 2);
    const best = further || inside ? Object.keys(all).sort((a, b) => reach(all[b]) - reach(all[a])).slice(0, 2) : ["first", "hatch"];
    for (const one of this.lights) {
      const wanted = best.includes(one.lamp);
      one.k = Math.max(0, Math.min(1, one.k + (wanted ? dt : -dt) * 5));
      if (!wanted && !one.k) one.lamp = best.find((name) => this.lights.every((other) => other.lamp !== name)) ?? one.lamp;
      const lamp = all[one.lamp];
      if (!lamp) { one.light.intensity *= Math.exp(-dt * 12); continue; } // its lamp is out of reach: it fades where it is
      one.light.position.copy(lamp.place);
      one.light.color.copy(lamp.colour);
      one.light.intensity = lamp.much * Math.PI * one.k;
    }
  }
}
