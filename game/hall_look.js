// What the hall of the guard looks like: tiles, peeling paint, steel containers, blue lockers, milky windows in the roof. It lies on top of the grey
// boxes of guard_hall.js, which stay what bodies, the camera and the light of the torch bump into. Shapes, light and pictures come from scripts/76, 69,
// 70, 65 and 71. Tiles, old paint and wear are borrowed from the corridor, concrete and iron from the first room. It loads last of all.
import * as THREE from "three";
import { GLTFLoader } from "../viewer/vendor/three/addons/loaders/GLTFLoader.js";
import { CorridorLook, FLAT, THINGS, flatShader, lights as corridorLights, thingShader, vertexShader } from "./corridor_look.js";
import { loadModel } from "./models.js";

const FOLDER = new URL("../models/guard_hall_look/", import.meta.url).href;
const PAGES = ["long", "short", "floor", "ceiling"];
const colour = (r, g, b) => new THREE.Color(r, g, b);
const REST = colour(0.034, 0.036, 0.039); // what is left in the darkest corner
const STRENGTH = [5, 4.2, 2.4, 9]; // how bright the four lights are on walls and things: red lamps, pale lamps, the day behind the way out, the windows in the roof
const TORCH = 1.5; // the torch of the guard, compared with the grey hall: these walls are darker than grey boxes
const DAYLIGHT = colour(1.16, 1, 0.8); // the windows are less blue than in the grey hall
const KINDS = { ...THINGS, iron: { ...THINGS.iron, tint: colour(1.5, 1.62, 1.8) }, signs: { ...THINGS.signs, tint: colour(0.85, 0.85, 0.85) } };
const SURFACES = { ...FLAT, plaster: { ...FLAT.plaster, tint: colour(0.185, 0.18, 0.168) }, ceiling: { ...FLAT.ceiling, tint: colour(0.62, 0.62, 0.6) }, floor: { ...FLAT.floor, tint: colour(0.27, 0.285, 0.3) }, tiles: { ...FLAT.tiles, tint: colour(0.68, 0.67, 0.64) } };

// What the torch lights up: a cone that ends where he stops seeing, and the boxes throw shadows. The same for walls, floor and air, and for the grey boxes
export const beam = (things) => /* glsl */ `
uniform vec3 torchAt, torchWay;
uniform vec3 torch; // how bright, the cosine of half its cone, how far
uniform vec4 things[${things}]; // seen from above: from x, z to x, z
uniform float tall[${things}];
bool free(vec3 from, vec3 way, float stops) { // false = a box stands on this way
  vec3 one = 1.0 / (way + vec3(1e-5));
  for (int i = 0; i < ${things}; i++) {
    vec3 a = (vec3(things[i].x, 0.0, things[i].y) - from) * one, b = (vec3(things[i].z, tall[i], things[i].w) - from) * one, near = min(a, b), far = max(a, b);
    float enters = max(max(near.x, near.y), near.z), leaves = min(min(far.x, far.y), far.z);
    if (enters < leaves && leaves > 0.0 && enters < stops) return false;
  }
  return true;
}
float reaches(vec3 p) { return free(torchAt, p - torchAt, 0.993) ? 1.0 : 0.0; } // 0 = something stands between the torch and this place
float cone(vec3 p) {
  vec3 way = p - torchAt;
  float far = length(way), middle = dot(way / far, torchWay);
  return smoothstep(torch.y - 0.012, torch.y + 0.03, middle) * smoothstep(torch.z + 0.3, torch.z - 1.2, far) * (0.55 + 0.45 * smoothstep(torch.y, 1.0, middle));
}`;

// lampAt: two red lamps, two pale ones, the grille at the end, four windows. Bumps are lit from the side of whichever is near
const OF = [[0, 1], [2, 3], [4], [5, 6, 7, 8]];
const lights = (things) => /* glsl */ `
uniform vec3 lamps[4], lampAt[9], rest, haze;
uniform vec4 top;
uniform vec3 flashAt, flashColour, glowAt, glowColour; // the light of a transformation (change.js), and one lamp that moves about
uniform vec2 wave;
${beam(things)}
#ifdef FLAT
const float OUT = 0.0;
#else
const float OUT = 0.09; // grooves and doors lie a little inside of the box that throws the shadow: they must not be in the shadow of their own box
#endif
float turned(vec3 n, vec3 smoothN, vec3 to) { return (max(dot(n, to), 0.0) + 0.25) / (max(dot(smoothN, to), 0.0) + 0.25); }
float sharpness(float rough) { float r = rough * rough; return min(2.0 / (r * r + 0.002), 700.0); }
float glint(vec3 n, vec3 v, vec3 to, float power, float shine) {
  vec3 h = normalize(v + to);
  float e = 1.0 - max(dot(v, h), 0.0), ee = e * e;
  return (shine + (1.0 - shine) * ee * ee * e) * (power + 2.0) * 0.125 * pow(max(dot(n, h), 0.0), power) / max(max(dot(n, v), dot(n, to)), 0.15);
}
vec3 near(vec3 at) { vec3 a = at - vWorld; float f = 1.0 / dot(a, a); return a * f * f; }
void light(vec3 n, vec3 smoothN, vec3 v, vec4 much, float rough, float shine, out vec3 lit, out vec3 shining) {
  float power = sharpness(rough), wide = sharpness(max(rough, 0.42)); // a window is no point: what it throws back is soft
  vec3 to;
  lit = rest;
  shining = vec3(0.0);
  ${OF.map((lamps, i) => `to = normalize(${lamps.map((k) => `near(lampAt[${k}])`).join(" + ")});
  lit += lamps[${i}] * much[${i}] * turned(n, smoothN, to);
  shining += lamps[${i}] * much[${i}] * glint(n, v, to, ${i < 2 ? "power" : "wide"}, shine);`).join("\n  ")}
  #ifdef CEILING
  shining = vec3(0.0); // lamps and windows hang in it: at this angle every bump would glitter
  #endif
  if (torch.x > 0.0) {
    float there = cone(vWorld);
    if (there > 0.0) {
      to = normalize(torchAt - vWorld);
      vec3 falls = vec3(1.0, 0.95, 0.84) * torch.x * ${TORCH.toFixed(2)} * there * reaches(vWorld + smoothN * OUT);
      lit += falls * (0.3 + 0.7 * max(dot(n, to), 0.0));
      shining += falls * 0.5 * glint(n, v, to, wide, shine);
    }
  }
  if (flashColour.r > 0.0) {
    to = flashAt - vWorld;
    float far = length(to), ring = (far - wave.x) * 2.4;
    to /= far;
    vec3 flash = flashColour * (1.0 + wave.y * exp(-ring * ring)) / (1.0 + far * far);
    lit += flash * (0.12 + 0.88 * max(dot(n, to), 0.0));
    shining += flash * glint(n, v, to, sharpness(max(rough, 0.35)), shine);
  }
  if (glowColour.b > 0.0) {
    to = glowAt - vWorld;
    float far = length(to);
    to /= far;
    vec3 glow = glowColour / (1.0 + far * far);
    lit += glow * (0.2 + 0.8 * max(dot(n, to), 0.0));
    shining += glow * glint(n, v, to, sharpness(max(rough, 0.3)), shine);
  }
}
void show(vec3 colour) {
  gl_FragColor = vec4(mix(haze, colour, exp(-0.022 * distance(cameraPosition, vWorld))), 1.0);
}`;
const end = /* glsl */ `
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

// Smooth concrete that thousands of boots have polished. The windows in the roof lie in it as soft pale patches: worked out, not drawn a second time
const floorShader = (things) => /* glsl */ `
uniform sampler2D colourMap, reliefMap, lightMap, marksMap;
uniform vec3 tint, pane;
uniform vec4 windows[4]; // middle x, z and half of their size
uniform float roof;
varying vec2 vTile, vPlace;
varying vec3 vWorld, vLooks;
varying vec4 vLight;
${lights(things)}
void main() {
  vec3 v = normalize(cameraPosition - vWorld), up = vec3(0.0, 1.0, 0.0);
  vec3 relief = texture2D(reliefMap, vTile).rgb, marks = texture2D(marksMap, vPlace).rgb, colour = texture2D(colourMap, vTile).rgb * tint;
  vec4 much = texture2D(lightMap, vPlace);
  much = much * much * much * top;
  float damp = smoothstep(0.36, 0.6, marks.g);
  colour *= marks.r * 1.7 * mix(vec3(1.0), vec3(0.43, 0.235, 0.105), min(1.0, marks.b * 1.2)) * (1.0 - 0.4 * damp);
  vec2 slope = (relief.rg * 2.0 - 1.0) * vec2(1.5, -1.5);
  float rough = mix(0.5, 0.34, damp) + 0.25 * (relief.b - 0.5);
  vec3 n = normalize(vec3(slope.x, 1.0, slope.y)), lit, shining;
  light(n, up, v, much, rough, 0.045, lit, shining);
  colour = colour * lit + shining * 0.55;

  vec3 r = reflect(-v, normalize(vec3(slope.x * 0.16, 1.0, slope.y * 0.16)));
  float way = (roof - vWorld.y) / max(r.y, 0.02), soft = 0.12 + rough * rough * way * 0.62, sum = 0.0;
  vec2 hit = vWorld.xz + r.xz * way;
  for (int i = 0; i < 4; i++) {
    vec2 q = abs(hit - windows[i].xy) - windows[i].zw, size = windows[i].zw;
    vec2 inside = smoothstep(vec2(soft), vec2(-soft), q) * min(vec2(1.0), size / soft);
    sum += inside.x * inside.y;
  }
  float e = 1.0 - max(dot(up, v), 0.0), ee = e * e;
  if (sum > 0.004) colour += pane * sum * (0.04 + 0.6 * ee * ee * e) * (0.55 + 0.9 * marks.r) * (free(vWorld, r * way, 1.0) ? 1.0 : 0.12);
  show(colour);
${end}`;

// Milky glass with wire in it, and rain and dirt on the other side. Bulbs are brightest where one looks straight at them
const paneShader = /* glsl */ `
uniform vec3 colour;
uniform sampler2D dirtMap;
varying vec2 vTile;
varying vec3 vWorld, vLooks;
void main() {
  float grain = texture2D(dirtMap, vTile * vec2(0.9, 0.55)).b, fine = texture2D(dirtMap, vTile * vec2(3.1, 1.9)).b;
  vec2 edge = smoothstep(vec2(0.0), vec2(0.07, 0.11), vTile) * smoothstep(vec2(1.0), vec2(0.93, 0.89), vTile);
  gl_FragColor = vec4(colour * (0.22 + 1.25 * grain + 0.55 * (fine - 0.4)) * (0.4 + 0.6 * edge.x * edge.y), 1.0);
${end}`;
const bulbShader = /* glsl */ `
uniform vec3 colour;
varying vec2 vTile;
varying vec3 vWorld, vLooks;
void main() {
  float facing = max(dot(normalize(vLooks), normalize(cameraPosition - vWorld)), 0.0), wire = exp(-18.0 * (vTile.y - 0.52) * (vTile.y - 0.52));
  gl_FragColor = vec4(colour * (0.3 + 0.7 * facing + 1.3 * facing * facing * facing * wire), 1.0);
${end}`;

export class HallLook {
  // hall: the GuardHall of guard_hall.js, borrowed: the pictures of the corridor
  static async load(hall, borrowed) {
    const pictures = new THREE.TextureLoader(), names = ["signs", ...PAGES.flatMap((page) => [`marks_${page}`, `light_${page}`])];
    const picture = async (name) => {
      const map = await pictures.loadAsync(`${FOLDER}${name}.webp`);
      if (name === "signs") (map.colorSpace = THREE.SRGBColorSpace), (map.anisotropy = 4);
      if (name.startsWith("light_")) (map.minFilter = map.magFilter = THREE.NearestFilter), (map.generateMipmaps = false);
      await map.image.decode?.().catch(() => {});
      return [name, map];
    };
    const [file, ...maps] = await Promise.all([loadModel(new GLTFLoader(), `${FOLDER}room.glb`), ...names.map(picture)]);
    return new HallLook(hall, file.scene, Object.fromEntries(maps), borrowed);
  }

  constructor(hall, scene, maps, borrowed) {
    const { dress, plan, light } = hall, { flashAt, flashColour, wave, haze } = dress.shared, { jars, windows, grille } = plan.look, { height } = plan.room;
    Object.assign(this, { hall, dress, maps, borrowed, renderer: dress.renderer, group: new THREE.Group(), pieces: {}, light: {}, things: hall.hides.length });
    const jar = (name) => { const [x, y, z] = jars[name]; return new THREE.Vector3(x, z - 0.2, -y); }, roof = plan.lamps.filter(({ name }) => name.startsWith("roof")).map(({ at: [x, y] }) => new THREE.Vector3(x, height, -y));
    const day = new THREE.Vector3(plan.parts.find(({ name }) => name === "out_end").min[0], (grille.min[1] + grille.max[1]) / 2, -(grille.min[0] + grille.max[0]) / 2);
    this.shared = {
      ...light, flashAt, flashColour, wave, haze, rest: { value: REST }, top: { value: new THREE.Vector4(...scene.userData.tops.p) }, lamps: { value: STRENGTH.map(() => new THREE.Color(0, 0, 0)) },
      lampAt: { value: [jar("red_in"), jar("red_middle"), jar("lever"), jar("gate"), day, ...roof] }, glowAt: { value: hall.glow.at }, glowColour: { value: hall.glow.colour },
    };
    this.pane = { value: new THREE.Color(0, 0, 0) };
    this.windows = { value: roof.map(({ x, z }) => new THREE.Vector4(x, z, windows.size[0] / 2, windows.size[1] / 2)) };
    this.roof = { value: height };
    const meshes = [];
    scene.traverse((o) => o.isMesh && meshes.push(o));
    for (const mesh of meshes) {
      const { material: name, page, zone, tile_low: low, tile_size: size } = mesh.userData;
      mesh.material = this.paint(name, page, mesh.name, new THREE.Vector4(...low, ...size));
      mesh.renderOrder = { floor: 3, ceiling: 3, tiles: 2, plaster: 2 }[name] ?? 0; // small things first: what they cover of the walls need not be worked out
      if (zone === "m") this.pieces[mesh.name] = mesh;
      if (zone !== "m" || /^(lamp|signs)/.test(mesh.name)) {
        this.group.add(mesh);
        mesh.matrixAutoUpdate = false;
        mesh.updateMatrix();
      }
    }
    this.addAir([["red_in", 0, 0.75], ["red_middle", 0, 0.75], ["lever", 1, 0.8], ["gate", 1, 0.6]].map(([name, channel, wide]) => ({ at: jar(name), channel, wide })));
  }

  paint(name, page, thing, tile) {
    const { maps, borrowed, dress, things } = this, mine = (shader) => shader.replace(corridorLights, () => lights(things));
    const find = (map) => (map === "signs" ? { colour: maps.signs, relief: maps.signs } : borrowed[`${map}_colour`] ? { colour: borrowed[`${map}_colour`], relief: borrowed[`${map}_relief`] } : dress.maps[map] ?? { colour: borrowed[map], relief: borrowed[map] });
    if (name === "lamp") {
      const shines = { value: new THREE.Color(0, 0, 0) };
      return Object.assign(new THREE.ShaderMaterial({ uniforms: { colour: shines, dirtMap: { value: borrowed.plaster }, tile: { value: tile } }, vertexShader, fragmentShader: /roof|outside/.test(thing) ? paneShader : bulbShader }), { color: shines.value });
    }
    const flat = SURFACES[name], { map, tint, bump, shine, kind, wear } = flat ?? KINDS[name], { colour: colourMap, relief } = find(map);
    const uniforms = { ...this.shared, ...(thing.startsWith("h_") && { top: { value: this.shared.top.value.clone().multiplyScalar(0.1) } }), tile: { value: tile }, colourMap: { value: colourMap }, reliefMap: { value: relief }, tint: { value: tint }, bump: { value: bump }, shine: { value: shine } };
    if (!flat) return new THREE.ShaderMaterial({ defines: kind ? { [kind]: 1 } : {}, uniforms: { ...uniforms, wearMap: { value: borrowed[wear ?? "wear"] } }, vertexShader, fragmentShader: mine(thingShader) });
    Object.assign(uniforms, { lightMap: (this.light[page] ??= { value: null }), marksMap: { value: maps[`marks_${page}`] } });
    if (name === "floor") return new THREE.ShaderMaterial({ defines: { FLAT: 1 }, uniforms: { ...uniforms, pane: this.pane, windows: this.windows, roof: this.roof }, vertexShader, fragmentShader: floorShader(things) });
    if (kind === "TILES") uniforms.underMap = { value: borrowed.plaster };
    return new THREE.ShaderMaterial({ defines: { FLAT: 1, [kind]: 1, ...(name === "ceiling" && { CEILING: 1 }) }, uniforms, vertexShader, fragmentShader: mine(flatShader).replace("0.12 + 2.1 * relief.b", "0.1 + 1.32 * relief.b") }); // the flakes stand out less than in the corridor
  }

  // The air around the lamps
  addAir(spots) {
    const air = new THREE.BufferGeometry();
    air.setAttribute("position", new THREE.Float32BufferAttribute(spots.flatMap(({ at }) => at.toArray()), 3));
    air.setAttribute("color", (this.air = new THREE.Float32BufferAttribute(new Float32Array(spots.length * 3), 3)));
    air.setAttribute("wide", new THREE.Float32BufferAttribute(spots.map(({ wide }) => wide), 1));
    this.spots = spots;
    this.big = { value: 700 };
    this.halos = new THREE.Points(air, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { big: this.big }, vertexShader: `attribute vec3 color; attribute float wide; uniform float big; varying vec3 shines;
void main() { vec4 eye = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * eye; gl_PointSize = min(700.0, 2.0 * big * wide / max(0.6, -eye.z)); shines = color * smoothstep(0.2, 1.6, -eye.z); }`,
      fragmentShader: `varying vec3 shines; void main() { float g = max(0.0, 1.0 - 2.0 * length(gl_PointCoord - 0.5)); gl_FragColor = vec4(shines * g * g * (0.3 + 0.7 * g), 1.0);
${end}` }));
    this.halos.frustumCulled = false;
    this.halos.renderOrder = 7;
    this.group.add(this.halos);
  }

  // Bring everything to the graphics card in small bites, so that the game does not stop
  async warmUp(scene, camera) {
    const { renderer, maps } = this, pause = (ms = 30) => new Promise((done) => setTimeout(done, ms));
    for (const page of PAGES) (this.light[page].value = CorridorLook.prototype.gather.call(this, maps[`light_${page}`])), await pause();
    for (const [name, map] of Object.entries(maps)) if (!name.startsWith("light_")) renderer.initTexture(map), await pause();
    const all = new THREE.Group().add(this.group, ...Object.values(this.pieces).filter((o) => !o.parent));
    await renderer.compileAsync(all, camera, scene);
    all.remove(...all.children);
  }

  // How bright everything is right now. guard_hall.js works it out in paint()
  show() {
    const { hall: { shine }, shared, air, spots, pane } = this;
    shine.forEach(({ seen }, i) => shared.lamps.value[i].copy(seen).multiplyScalar(STRENGTH[i]));
    shared.lamps.value[3].multiply(DAYLIGHT);
    pane.value.copy(shine[3].seen).multiply(DAYLIGHT).multiplyScalar(7.5);
    spots.forEach(({ channel }, i) => {
      const { r, g, b } = shine[channel].seen, k = channel ? 0.16 : 0.3;
      air.setXYZ(i, r * k, g * k, b * k);
    });
    air.needsUpdate = true;
    this.big.value = 0.866 * this.renderer.domElement.height;
  }
}
