// What a place of grey boxes is made of: its numbers come from a file in parts/ (metres, z up), its light is worked out once while the page
// loads and sits in the corners of the boxes. corridor.js, power.js and guard_hall.js build on this.
import * as THREE from "three";

const CUT = 0.45; // metres: surfaces are cut into pieces of this size, because the light sits in their corners
const BRIGHTEST = 8; // the light that is stored as 255
const PULL = { long: 1.3, from: 0.42, off: 0.8, back: -0.12, down: 0.95 }; // a lever: seconds, and how far it leans before and after (radians)
export const smooth = (t) => (t = Math.max(0, Math.min(1, t))) * t * (3 - 2 * t);
const v = new THREE.Vector3(), w = new THREE.Vector3();

// The numbers have z up, the game has y up
export const at = ([x, y, z]) => new THREE.Vector3(x, z, -y);
export const boxOf = ({ min, max }) => new THREE.Box3(new THREE.Vector3(min[0], min[2], -max[1]), new THREE.Vector3(max[0], max[2], -min[1]));
const cuts = (long) => Math.max(1, Math.ceil(long / CUT));
export function block(box, thin = 0) { // thin: metres taken off on every side
  const size = box.getSize(v).subScalar(2 * thin), { x, y, z } = size;
  return new THREE.BoxGeometry(x, y, z, cuts(x), cuts(y), cuts(z)).translate(...box.getCenter(v).toArray());
}
export function shapeOf(part) {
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
// more: { head, lit } what one place adds to the light of all the others, see guard_hall.js
const fragmentShader = ({ head = "", lit = "" } = {}) => /* glsl */ `
uniform vec3 lamps[4], haze, flashAt, flashColour, glowAt, glowColour;
uniform vec2 wave;
varying vec4 vLight;
varying vec3 vTint, vWorld, vLooks;
${head}
void main() {
  vec3 n = normalize(vLooks);
  vec4 bright = vLight * vLight * vLight * ${BRIGHTEST.toFixed(1)};
  vec3 lit = lamps[0] * bright.r + lamps[1] * bright.g + lamps[2] * bright.b + lamps[3] * bright.a + vec3(0.07, 0.075, 0.085);
  if (flashColour.r > 0.0) { // the light of a transformation (change.js)
    vec3 to = flashAt - vWorld;
    float far = length(to), ring = (far - wave.x) * 2.4;
    lit += flashColour * (1.0 + wave.y * exp(-ring * ring)) / (1.0 + far * far) * (0.12 + 0.88 * max(dot(n, to / far), 0.0));
  }
  if (glowColour.b > 0.0) { // one lamp that moves about
    vec3 to = glowAt - vWorld;
    float far = length(to);
    lit += glowColour / (1.0 + far * far) * (0.2 + 0.8 * max(dot(n, to / far), 0.0));
  }
  ${lit}
  // A thin line at every metre: grey walls alone do not show how big a place is
  vec3 step1 = max(fwidth(vWorld), 1e-4), off = abs(fract(vWorld - 0.5) - 0.5) / step1 + 1e3 * step(0.5, abs(n));
  float far = distance(cameraPosition, vWorld), line = clamp(1.4 - min(off.x, min(off.y, off.z)), 0.0, 1.0) * exp(-0.12 * far);
  vec3 colour = vTint * lit * (1.0 - 0.35 * line);
  gl_FragColor = vec4(mix(haze, colour, exp(-0.022 * far)), 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

export class GreyPlace {
  // game: { scene, dress, blockers, grounds, addSolid, say, ... }, colours: [red, green, blue] of the four lights, see "channel" in the file
  // more: { uniforms, head, lit } for the program that draws the boxes
  constructor(plan, game, colours, more = {}) {
    Object.assign(this, game, { plan, time: 0, told: new Set(), words: [], quiet: 0, mine: new Set() });
    this.group = new THREE.Group();
    this.group.visible = false; // until somebody can see it
    this.grey = new THREE.Group(); // what one sees until there is a finished look
    this.group.add(this.grey);
    this.scene.add(this.group);
    this.shine = colours.map((colour) => ({ colour: new THREE.Color(...colour), much: 1, seen: new THREE.Color() }));
    this.glow = { at: new THREE.Vector3(), colour: new THREE.Color(0, 0, 0) };
    const { haze, flashAt, flashColour, wave } = this.dress.shared;
    this.material = new THREE.ShaderMaterial({ uniforms: { lamps: { value: this.shine.map(({ seen }) => seen) }, haze, flashAt, flashColour, wave, glowAt: { value: this.glow.at }, glowColour: { value: this.glow.colour }, ...more.uniforms }, vertexShader, fragmentShader: fragmentShader(more) });
    this.lamps = plan.lamps.map((lamp) => ({ ...lamp, place: at(lamp.at) }));
    this.walls = plan.parts.filter((p) => p.shape !== "cylinder").map((p) => boxOf(p).expandByScalar(-0.01)); // what throws a shadow
    this.colour = Object.fromEntries(Object.entries(plan.colours).map(([name, colour]) => [name, new THREE.Color(colour)]));
  }

  // Everything in "parts" of the file: what one sees, what bodies bump into, and what the camera stays in front of
  buildParts() {
    const still = [];
    for (const part of this.plan.parts) {
      const shape = shapeOf(part);
      still.push([shape, part.colour]);
      shape.computeBoundingBox();
      const box = shape.boundingBox.clone();
      if (part.solid === "ground") this.grounds.push(box);
      else if (part.solid) this.solid(part.name, box, null, part.camera, part.solid);
      else if (part.camera) this.blockers.push({ box: box.expandByScalar(0.18), object: Object.assign(new THREE.Object3D(), { name: part.name }), corridor: true });
    }
    this.mesh(still);
  }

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
  solid(name, box, role = null, camera = false, kind = "box") {
    const object = Object.assign(new THREE.Object3D(), { name }), solid = this.addSolid(object, kind, role, box);
    this.mine.add(solid);
    if (camera) this.blockers.push((solid.blocker = { box: box.clone().expandByScalar(0.18), object, corridor: true }));
    return solid;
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

  // A lever one pulls towards oneself. one: { lever: { at, towards } }, towards: -1 = he stands in front of it (smaller y), 1 = behind it
  makeLever(one) {
    const { at: place, towards } = one.lever, foot = at(place), long = this.plan.lever_long, bar = new THREE.CylinderGeometry(0.018, 0.022, long, 10).translate(foot.x, foot.y + long / 2, foot.z), knob = new THREE.SphereGeometry(0.05, 12, 8).translate(foot.x, foot.y + long, foot.z);
    Object.assign(one.lever, { foot, towards: -towards, mesh: this.mesh([[bar, "metal"], [knob, "lever"]], foot), pull: null }); // towards: 1 = down towards +z of the game
    one.lever.mesh.rotation.x = one.lever.towards * PULL.back;
    one.lever.shine = new THREE.Mesh(new THREE.SphereGeometry(0.058, 14, 10).translate(0, long, 0), new THREE.MeshBasicMaterial({ toneMapped: false })); // the knob shines until it is pulled
    one.lever.mesh.add(one.lever.shine);
  }

  // Where the wrist has to be to hold the knob
  knob({ foot, towards, mesh }, to) {
    const { lever_long: long } = this.plan, lean = mesh.rotation.x;
    return to.copy(foot).add(v.set(0, Math.cos(lean) * long + 0.02, Math.sin(lean) * long + 0.09 * towards));
  }

  // His right hand takes the knob and pulls it down. then: what it does
  pullLever(lever, then) {
    const { player, hero } = this, { x, z } = lever.foot;
    const busy = (lever.pull = player.busy = { time: 0, long: PULL.long, at: this.knob(lever, new THREE.Vector3()), aim: Math.atan2(player.position.x - x, player.position.z - z), when: PULL.off, then: () => (this.sound.play("lever"), then()) });
    hero.hands = (arm) => (arm.side === "Right" && player.busy === busy ? { at: busy.at, much: smooth(busy.time / 0.36) * (1 - smooth((busy.time - 0.95) / 0.3)) } : null);
  }

  // Called for every picture: the lever goes down with his hand
  moveLever(lever) {
    if (!lever.pull) return;
    lever.mesh.rotation.x = lever.towards * (PULL.back + (PULL.down - PULL.back) * smooth((lever.pull.time - PULL.from) / (PULL.off - PULL.from)));
    this.knob(lever, lever.pull.at);
    if (this.player.busy !== lever.pull) lever.pull = null;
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
    sign.rotation.y = { front: 0, back: Math.PI, left: -Math.PI / 2, right: Math.PI / 2 }[looks]; // left: seen by somebody who walks to the right
    this.grey.add(sign);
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

  // Called for every picture: the next thing that waits to be said
  speak() {
    if (!this.words.length || this.time <= this.quiet) return;
    const { text, seconds } = this.words.shift();
    this.quiet = this.time + Math.min(2.2, seconds);
    this.say(text, seconds);
  }
}
