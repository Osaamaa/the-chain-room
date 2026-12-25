// The corridor of the lab behind the broken wall. All places and sizes come from parts/lab_corridor.parts.json: change a number there and
// refresh the page. The player needs both bodies here: only Haddad stands the steam and breaks the last door, only the hero fits through
// the small passage. main.js moves the player and hands in what this file needs from the game.
// It is built from grey boxes, and those stay what bodies and the camera bump into. corridor_look.js lays the finished look on top of them
// as soon as it is loaded, a little after the first room has started.
import * as THREE from "three";
import { CorridorLook } from "./corridor_look.js";
import { LIGHT } from "./room_look.js";

const CUT = 0.45; // metres: surfaces are cut into pieces of this size, because the light sits in their corners
const BRIGHTEST = 8; // the light that is stored as 255
const WHITE = [0.8, 0.93, 1], ALARM = [1.9, 0.1, 0.05]; // the first lamp before and after the gate falls
const COLOURS = [WHITE, WHITE, [0.16, 0.45, 1], [0.78, 0.96, 0.98]]; // of the four lights, see "channel" in the file
const LATER = 1500; // milliseconds after the start of the game: then the finished look begins to load
const WARNING = 0.35, FALL = 11, RISE = 1.25; // the gates: seconds of alarm before the first one falls, metres a second in every second, and metres a second
const PULL = { long: 1.3, from: 0.42, gate: 0.8, back: -0.12, down: 0.95 }; // the lever: seconds, and how far it leans before and after (radians)
const smooth = (t) => (t = Math.max(0, Math.min(1, t))) * t * (3 - 2 * t);
const v = new THREE.Vector3(), w = new THREE.Vector3(), out = new THREE.Vector3();

// The numbers have z up, the game has y up
const at = ([x, y, z]) => new THREE.Vector3(x, z, -y);
const boxOf = ({ min, max }) => new THREE.Box3(new THREE.Vector3(min[0], min[2], -max[1]), new THREE.Vector3(max[0], max[2], -min[1]));
const cuts = (long) => Math.max(1, Math.ceil(long / CUT));
function block(box, thin = 0) { // thin: metres taken off on every side
  const size = box.getSize(v).subScalar(2 * thin), { x, y, z } = size;
  return new THREE.BoxGeometry(x, y, z, cuts(x), cuts(y), cuts(z)).translate(...box.getCenter(v).toArray());
}
function shapeOf(part) {
  if (part.shape !== "cylinder") return block(boxOf(part));
  const { axis, at: [a, b], from, to, radius } = part, middle = (from + to) / 2, bar = new THREE.CylinderGeometry(radius, radius, to - from, 14, cuts(to - from));
  if (axis === "x") return bar.rotateZ(Math.PI / 2).translate(middle, b, -a);
  return axis === "y" ? bar.rotateX(Math.PI / 2).translate(a, b, -middle) : bar.translate(a, middle, -b);
}

const vertexShader = /* glsl */ `
attribute vec4 light;
attribute vec3 tint;
varying vec4 vLight;
varying vec3 vTint, vWorld, vLooks;
void main() {
  vLight = light;
  vTint = tint;
  vec4 world = modelMatrix * vec4(position, 1.0);
  vWorld = world.xyz;
  vLooks = mat3(modelMatrix) * normal;
  gl_Position = projectionMatrix * viewMatrix * world;
}`;
const fragmentShader = /* glsl */ `
uniform vec3 lamps[4], haze, flashAt, flashColour;
uniform vec2 wave;
varying vec4 vLight;
varying vec3 vTint, vWorld, vLooks;
void main() {
  vec3 n = normalize(vLooks);
  vec4 bright = vLight * vLight * vLight * ${BRIGHTEST.toFixed(1)};
  vec3 lit = lamps[0] * bright.r + lamps[1] * bright.g + lamps[2] * bright.b + lamps[3] * bright.a + vec3(0.07, 0.075, 0.085);
  if (flashColour.r > 0.0) { // the light of a transformation (change.js)
    vec3 to = flashAt - vWorld;
    float far = length(to), ring = (far - wave.x) * 2.4;
    lit += flashColour * (1.0 + wave.y * exp(-ring * ring)) / (1.0 + far * far) * (0.12 + 0.88 * max(dot(n, to / far), 0.0));
  }
  // A thin line at every metre: grey walls alone do not show how big a place is
  vec3 step1 = max(fwidth(vWorld), 1e-4), off = abs(fract(vWorld - 0.5) - 0.5) / step1 + 1e3 * step(0.5, abs(n));
  float far = distance(cameraPosition, vWorld), line = clamp(1.4 - min(off.x, min(off.y, off.z)), 0.0, 1.0) * exp(-0.12 * far);
  vec3 colour = vTint * lit * (1.0 - 0.35 * line);
  gl_FragColor = vec4(mix(haze, colour, exp(-0.022 * far)), 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

export class Corridor {
  static load() {
    return new THREE.FileLoader().setResponseType("json").loadAsync(new URL("../parts/lab_corridor.parts.json", import.meta.url).href);
  }

  // game: { scene, dress, player, hero, sound, calm, blockers, grounds, addSolid, say, throwHero, lookAt, shake, leaveFirstRoom }
  constructor(plan, game) {
    Object.assign(this, game, { plan, time: 0, shut: false, falling: 0, steam: 1, steamOn: true, watch: 0, broken: false, done: false, told: new Set(), words: [], quiet: 0, mine: new Set() });
    this.group = new THREE.Group();
    this.group.visible = false; // until the wall in front of it is broken
    this.grey = new THREE.Group(); // what one sees until the finished look is here
    this.group.add(this.grey);
    this.scene.add(this.group);
    this.shine = COLOURS.map((colour) => ({ colour: new THREE.Color(...colour), much: 1, seen: new THREE.Color() }));
    const { haze, flashAt, flashColour, wave } = this.dress.shared;
    this.material = new THREE.ShaderMaterial({ uniforms: { lamps: { value: this.shine.map(({ seen }) => seen) }, haze, flashAt, flashColour, wave }, vertexShader, fragmentShader });
    this.lamps = plan.lamps.map((lamp) => ({ ...lamp, place: at(lamp.at) }));
    this.walls = plan.parts.filter((p) => p.shape !== "cylinder").map((p) => boxOf(p).expandByScalar(-0.01)); // what throws a shadow
    this.colour = Object.fromEntries(Object.entries(plan.colours).map(([name, colour]) => [name, new THREE.Color(colour)]));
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
  // How bright the lamps make a place: straight from the lamp, and a little thrown back by the walls. One number for each of the four lights
  lightOn(p, n) {
    const sum = [0, 0, 0, 0];
    for (const { place, power, channel } of this.lamps) {
      const far = w.subVectors(place, p).length();
      if (far > 15) continue;
      const faces = w.dot(n) / far;
      if (faces > 0 && this.sees(v.copy(p).addScaledVector(n, 0.02), place)) sum[channel] += (power * faces) / (far * far + 0.2);
      if (this.sees(v.copy(p).addScaledVector(n, 0.5), place)) sum[channel] += (power * 0.16) / (far * far + 1.5);
    }
    return sum;
  }

  sees(from, to) {
    const dx = to.x - from.x || 1e-9, dy = to.y - from.y || 1e-9, dz = to.z - from.z || 1e-9;
    for (const { min, max } of this.walls) {
      const x1 = (min.x - from.x) / dx, x2 = (max.x - from.x) / dx, y1 = (min.y - from.y) / dy, y2 = (max.y - from.y) / dy, z1 = (min.z - from.z) / dz, z2 = (max.z - from.z) / dz;
      const enters = Math.max(Math.min(x1, x2), Math.min(y1, y2), Math.min(z1, z2)), leaves = Math.min(Math.max(x1, x2), Math.max(y1, y2), Math.max(z1, z2));
      if (enters < leaves && leaves > 0 && enters < 1) return false;
    }
    return true;
  }

  // One mesh from many shapes: [[geometry, name of a colour], ...]. middle: the place it turns around
  mesh(shapes, middle = null) {
    const position = [], normal = [], tint = [], light = [], index = [], p = new THREE.Vector3(), n = new THREE.Vector3();
    for (const [shape, colour] of shapes) {
      const { position: places, normal: looks } = shape.attributes, first = position.length / 3, { r, g, b } = this.colour[colour];
      for (let i = 0; i < places.count; i++) {
        p.fromBufferAttribute(places, i), n.fromBufferAttribute(looks, i);
        position.push(p.x - (middle?.x ?? 0), p.y - (middle?.y ?? 0), p.z - (middle?.z ?? 0));
        normal.push(n.x, n.y, n.z);
        tint.push(r, g, b);
        for (const much of this.lightOn(p, n)) light.push(Math.round(255 * Math.cbrt(Math.min(1, much / BRIGHTEST))));
      }
      for (const i of shape.index.array) index.push(first + i);
    }
    const all = new THREE.BufferGeometry();
    all.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
    all.setAttribute("normal", new THREE.Float32BufferAttribute(normal, 3));
    all.setAttribute("tint", new THREE.Float32BufferAttribute(tint, 3));
    all.setAttribute("light", new THREE.BufferAttribute(new Uint8Array(light), 4, true));
    all.setIndex(index);
    const mesh = new THREE.Mesh(all, this.material);
    if (middle) mesh.position.copy(middle);
    this.grey.add(mesh);
    return mesh;
  }

  // Something bodies bump into, and the camera too if it hides what is behind it
  solid(name, box, role = null, camera = false) {
    const object = Object.assign(new THREE.Object3D(), { name }), solid = this.addSolid(object, "box", role, box);
    this.mine.add(solid);
    if (camera) this.blockers.push((solid.blocker = { box: box.clone().expandByScalar(0.18), object, corridor: true }));
    return solid;
  }

  build() {
    const { plan, grey } = this, still = [];
    for (const part of plan.parts) {
      const shape = shapeOf(part);
      still.push([shape, part.colour]);
      shape.computeBoundingBox();
      const box = shape.boundingBox.clone();
      if (part.solid === "ground") this.grounds.push(box);
      else if (part.solid === "box") this.solid(part.name, box, null, part.camera);
      else if (part.camera) this.blockers.push({ box: box.expandByScalar(0.18), object: Object.assign(new THREE.Object3D(), { name: part.name }), corridor: true });
    }
    this.mesh(still);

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
    // The blue light: a bright field on the last wall, and what gets out under the door
    const { min, max } = gates.power_door;
    this.field = new THREE.Mesh(new THREE.PlaneGeometry(2.2, 1.9), new THREE.MeshBasicMaterial());
    this.field.position.set(19.98, 1.5, -(min[1] + max[1]) / 2);
    this.field.rotation.y = -Math.PI / 2;
    this.leak = new THREE.Mesh(new THREE.PlaneGeometry(1.1, max[1] - min[1]), new THREE.ShaderMaterial({
      uniforms: { much: { value: 1 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: "varying vec2 at; void main() { at = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
      fragmentShader: "varying vec2 at; uniform float much; void main() { float side = smoothstep(0.0, 0.12, at.y) * smoothstep(1.0, 0.88, at.y); gl_FragColor = vec4(vec3(0.12, 0.42, 1.0) * much * side * (0.55 * pow(at.x, 3.0) + 1.6 * pow(at.x, 40.0)), 1.0); }",
    }));
    this.leak.rotation.x = -Math.PI / 2;
    this.leak.position.set(min[0] - 0.55, 0.012, -(min[1] + max[1]) / 2);
    grey.add(this.field, this.leak);
  }

  // A slab with bars across, so that one sees it move
  makeGate(gate) {
    const box = boxOf(gate), { min, max } = box, slab = box.clone(), shapes = [];
    (slab.min.x += 0.08), (slab.max.x -= 0.08);
    shapes.push([block(slab), "gate"]);
    for (let y = min.y + 0.12; y < max.y - 0.1; y += 0.62) shapes.push([block(new THREE.Box3(new THREE.Vector3(min.x, y, min.z + 0.02), new THREE.Vector3(max.x, y + 0.16, max.z - 0.02))), "metal"]);
    const solid = this.solid(gate.name, box, gate.name, true);
    return { mesh: this.mesh(shapes), solid, low: min.y, high: max.y - min.y, up: 0, goal: 0, speed: 0 };
  }

  lift(gate, up) {
    const { mesh, solid: { box, blocker }, low, high } = gate;
    gate.up = mesh.position.y = up;
    (box.min.y = low + up), (box.max.y = low + high + up);
    (blocker.box.min.y = box.min.y - 0.18), (blocker.box.max.y = box.max.y + 0.18);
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
    this.spin = 0;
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

  makeSign({ text, at: place, size: [wide, high], looks, colour }) {
    const paper = Object.assign(document.createElement("canvas"), { width: 512, height: Math.round((512 * high) / wide) }), pen = paper.getContext("2d"), lines = text.split("|");
    pen.fillStyle = colour;
    pen.fillRect(0, 0, paper.width, paper.height);
    pen.fillStyle = "#e9e6dc";
    pen.textAlign = "center";
    pen.textBaseline = "middle";
    lines.forEach((line, i) => {
      const tall = lines.length > 1 ? (i ? 0.17 : 0.34) : 0.62;
      pen.font = `700 ${paper.height * tall}px "Segoe UI", sans-serif`;
      pen.fillText(line, 256, paper.height * (lines.length > 1 ? [0.34, 0.72][i] : 0.53), 480);
    });
    const map = new THREE.CanvasTexture(paper);
    map.colorSpace = THREE.SRGBColorSpace;
    const sign = new THREE.Mesh(new THREE.PlaneGeometry(wide, high), new THREE.MeshBasicMaterial({ map }));
    sign.position.copy(at(place));
    if (looks === "back") sign.rotation.y = Math.PI;
    this.grey.add(sign);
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
    if (!this.group.visible || player.form !== "hero" || player.busy || player.thrown) return null;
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
      if (form === "hero") this.answer("The wheel is stuck. This needs much more power.");
      else this.shutValve();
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
  shutValve() {
    this.steamOn = false;
    for (const solid of this.valves) solid.role = null;
    this.spin = 1.1;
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

  // What the player hears at once, because he did something
  answer(text, seconds = 3) {
    this.words.length = 0;
    this.quiet = this.time + 1.5;
    this.say(text, seconds);
  }
  // What happens around him waits for its turn, so that nothing is wiped away before one can read it
  tell(text, seconds = 3) {
    if (this.words.at(-1)?.text !== text) this.words.push({ text, seconds });
  }
  once(text, seconds) {
    if (!this.told.has(text)) this.told.add(text), this.tell(text, seconds);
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
    this.steam = Math.max(0, Math.min(1, this.steam + (this.steamOn ? dt : -dt / 1.4)));
    if (this.hot(player.position)) {
      if (haddad) this.once("The steam does not even hurt him.", 3);
      else if (!player.thrown) {
        const back = x - plan.steam.from_x < plan.steam.to_x - x ? -1 : 1;
        this.throwHero(out.set(back, 0, 0));
        if (player.thrown) sound.play("hiss"), this.tell("Too hot for you! Haddad's skin can take it.", 3.5);
      }
    }
    if (this.spin > 0) (this.spin = Math.max(0, this.spin - dt)), (this.wheel.rotation.z = -9 * smooth(this.spin / 1.1));

    // The lever goes down with his hand
    if (this.pull) {
      this.lever.rotation.x = -(PULL.back + (PULL.down - PULL.back) * smooth((this.pull.time - PULL.from) / (PULL.gate - PULL.from)));
      this.knob(this.pull.at);
      if (player.busy !== this.pull) this.pull = null;
    }

    if (haddad && !this.steamOn && Math.abs(x - 10) < 1 && z < -9.95) this.once("He is too big for this door. You are not.", 4);
    if (x > 14.2 && z > -11.4) this.once("Cell 02 is empty. Whatever was in there broke the glass.", 4.5);
    if (this.broken && x > 18.2 && !this.done) {
      this.done = true;
      this.answer("You reached the Power Room. To be continued…", 9);
    }
    if (this.words.length && this.time > this.quiet) {
      const { text, seconds } = this.words.shift();
      this.quiet = this.time + Math.min(2.2, seconds);
      this.say(text, seconds);
    }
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
      this.field.material.color.copy(power.colour).multiplyScalar(4 * blue);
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
    const { player: { position: { x, z } }, dress, shine } = this, inside = x > 1.4 && z < -7.7, side = z < -11.55;
    this.sky = Math.max(0, Math.min(1, (this.sky ?? 1) + (inside ? -dt : dt) * 2.5)); // the light through the grate of the first room knows no walls
    dress.skyLight.intensity = 4.6 * Math.PI * this.sky;
    const all = { hatch: { place: dress.exitAt, colour: LIGHT.exit, much: 4.5 * dress.open } };
    if (!inside) all.first = { place: dress.lampAt, colour: LIGHT.lamp, much: 2.5 * dress.lit };
    else for (const lamp of this.lamps) if ((lamp.in === "side") === side || (lamp.name === "flicker" && z > -12.6)) all[lamp.name] = { place: lamp.place, colour: shine[lamp.channel].colour, much: lamp.power * shine[lamp.channel].much };
    if (this.shut) delete all.hatch;
    const reach = ({ place, much }) => much / (1.5 + (place.x - x) ** 2 + (place.z - z) ** 2);
    const best = inside ? Object.keys(all).sort((a, b) => reach(all[b]) - reach(all[a])).slice(0, 2) : ["first", "hatch"];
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
