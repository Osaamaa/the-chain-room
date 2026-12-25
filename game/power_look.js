// What the power room looks like: old machines, copper, a glass capsule, and dark water that mirrors all of it. It lies on top of the grey boxes of
// power.js, which stay what bodies and the camera bump into. Shapes, light and pictures come from scripts/68 to 71. Tiles, old paint and wear are
// borrowed from the corridor, concrete and iron from the first room. It loads after the corridor, while the player is still far away.
import * as THREE from "three";
import { GLTFLoader } from "../viewer/vendor/three/addons/loaders/GLTFLoader.js";
import { CorridorLook, FLAT, THINGS, flatShader, lights as corridorLights, thingShader, vertexShader } from "./corridor_look.js";
import { loadModel } from "./models.js";

const FOLDER = new URL("../models/power_room_look/", import.meta.url).href;
const PAGES = ["long", "short", "floor", "ceiling"];
const colour = (r, g, b) => new THREE.Color(r, g, b);
const REST = colour(0.022, 0.027, 0.032); // what is left in the darkest corner
const STRENGTH = [2, 2, 2, 3.6]; // how bright the four lights are on the walls and things: the lamps of the three generators, and the capsule
const TEAL = colour(1, 1.2, 0.78); // the light of the capsule is a little greener than lightning
const MIRROR = 0.42; // the picture in the water, as a share of the screen
const RIBS = { coil: "300.0", cable: "209.0" }; // how tight the wire of the coils and the armour of the cables is wound
const KINDS = {
  ...THINGS,
  iron: { ...THINGS.iron, tint: colour(1.7, 1.85, 2.05) },
  coil: { map: "iron", tint: colour(1, 1, 1), bump: 0.4, shine: 0.35 },
  cable: { map: "iron", tint: colour(1, 1, 1), bump: 0.5, shine: 0.12 },
  door: { ...THINGS.door, tint: colour(0.5, 0.5, 0.52), kind: null },
};

// Every generator has two lamps, so each of the first three lights comes from two places. The nearer one counts more
const lights = /* glsl */ `
uniform vec3 lamps[4], lampAt[8], rest, haze;
uniform vec4 top;
uniform vec3 flashAt, flashColour, glowAt, glowColour; // the light of a transformation (change.js), and one lamp that moves about
uniform vec2 wave;
float turned(vec3 n, vec3 smoothN, vec3 to) { return (max(dot(n, to), 0.0) + 0.25) / (max(dot(smoothN, to), 0.0) + 0.25); }
float sharpness(float rough) { float r = rough * rough; return min(2.0 / (r * r + 0.002), 700.0); }
float glint(vec3 n, vec3 v, vec3 to, float power, float shine) {
  vec3 h = normalize(v + to);
  float e = 1.0 - max(dot(v, h), 0.0), ee = e * e;
  return (shine + (1.0 - shine) * ee * ee * e) * (power + 2.0) * 0.125 * pow(max(dot(n, h), 0.0), power) / max(max(dot(n, v), dot(n, to)), 0.15);
}
void light(vec3 n, vec3 smoothN, vec3 v, vec4 much, float rough, float shine, out vec3 lit, out vec3 shining) {
  float power = sharpness(rough);
  lit = rest;
  shining = vec3(0.0);
  for (int i = 0; i < 4; i++) {
    vec3 colour = lamps[i] * much[i], a = lampAt[2 * i] - vWorld, b = lampAt[2 * i + 1] - vWorld;
    float fa = dot(a, a), fb = dot(b, b), share = fb / (fa + fb);
    a *= inversesqrt(fa), b *= inversesqrt(fb);
    lit += colour * mix(turned(n, smoothN, b), turned(n, smoothN, a), share);
    shining += colour * glint(n, v, share > 0.5 ? a : b, power, shine) * (0.4 + 1.2 * abs(share - 0.5)); // only the nearer one, and it fades where the two change places
  }
  if (flashColour.r > 0.0) {
    vec3 to = flashAt - vWorld;
    float far = length(to), ring = (far - wave.x) * 2.4;
    to /= far;
    vec3 flash = flashColour * (1.0 + wave.y * exp(-ring * ring)) / (1.0 + far * far);
    lit += flash * (0.12 + 0.88 * max(dot(n, to), 0.0));
    shining += flash * glint(n, v, to, sharpness(max(rough, 0.35)), shine);
  }
  if (glowColour.b > 0.0) {
    vec3 to = glowAt - vWorld;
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
const mine = (shader) => shader.replace(corridorLights, () => lights);
const end = /* glsl */ `
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

// Concrete, water, mats and lightning in one. Where the water is and when it is live is the same as in power.js
const floorShader = ({ pools, dry, feeds, cables, wet }) => /* glsl */ `
uniform sampler2D colourMap, reliefMap, lightMap, marksMap, mirrorMap;
uniform vec3 tint, live;
uniform vec2 screen;
uniform float time, charge, warn;
varying vec2 vTile, vPlace;
varying vec3 vWorld, vLooks;
varying vec4 vLight;
${lights}
${wet}
float along(vec2 p, vec2 a, vec2 b) { vec2 d = b - a; return distance(p, a + d * clamp(dot(p - a, d) / dot(d, d), 0.0, 1.0)); }
void main() {
  vec3 v = normalize(cameraPosition - vWorld), up = vec3(0.0, 1.0, 0.0);
  vec2 p = vWorld.xz;
  float d = -1.0, m = 9.0, away = distance(cameraPosition, vWorld);
  ${pools}
  ${dry}
  d += 0.05 * (soft(p * 2.3) - 0.5) + 0.018 * (soft(p * 9.0) - 0.5);
  float water = smoothstep(0.0, 0.006 + 0.001 * away, d), damp = smoothstep(-0.1, 0.0, d), mat = 1.0 - smoothstep(-0.004, 0.002 + 0.001 * away, m);
  water *= 1.0 - mat;

  vec3 relief = texture2D(reliefMap, vTile).rgb, marks = texture2D(marksMap, vPlace).rgb, colour = texture2D(colourMap, vTile).rgb * tint;
  vec4 much = texture2D(lightMap, vPlace);
  much = much * much * much * top;
  colour *= marks.r * 1.9 * mix(vec3(1.0), vec3(0.43, 0.235, 0.105), min(1.0, marks.b * 1.2));
  float wetter = max(damp, smoothstep(0.42, 0.6, marks.g)), rough = mix(0.62, 0.3, wetter);
  colour *= 1.0 - 0.5 * wetter;
  vec2 slope = (relief.rg * 2.0 - 1.0) * vec2(1.6, -1.6);
  float shine = 0.04;

  // Rubber with fine ribs, and a worn band of yellow and black around it
  if (mat > 0.0) {
    float ribs = p.y * 190.0, seen = clamp(1.5 - fwidth(ribs) * 0.6, 0.0, 1.0), band = smoothstep(-0.085, -0.08, m), worn = soft(p * 21.0) * 0.6 + soft(p * 57.0) * 0.4;
    vec3 rubber = vec3(0.022, 0.023, 0.025) * (0.65 + 0.7 * soft(p * 3.1)) * (1.0 - 0.55 * (0.5 + 0.5 * sin(ribs)) * mix(0.6, 1.0, seen));
    float stripe = smoothstep(0.0, 0.06, abs(fract((p.x + p.y) * 3.2) - 0.5) - 0.25);
    vec3 paint = mix(vec3(0.021), mix(vec3(0.4, 0.25, 0.02), vec3(0.018), stripe) * (0.55 + 0.7 * worn), smoothstep(0.2, 0.34, worn));
    colour = mix(colour, mix(rubber, paint, band), mat);
    slope = mix(slope, vec2(0.0, cos(ribs) * 0.8 * seen * (1.0 - band)) + (relief.rg - 0.5) * 0.5, mat);
    rough = mix(rough, 0.42, mat);
    colour *= 1.0 - 0.7 * smoothstep(-0.012, -0.002, m) * mat;
  }
  colour *= 1.0 - 0.6 * exp(-max(m, 0.0) * 26.0) * (1.0 - mat); // it throws a thin shadow

  // The water stands almost still
  vec2 ripple = vec2(soft(p * 5.0 + time * 0.35) - soft(p * 5.0 + vec2(0.4, 0.0) + time * 0.35), soft(p * 5.0 - time * 0.3) - soft(p * 5.0 + vec2(0.0, 0.4) - time * 0.3));
  colour = mix(colour, vec3(0.004, 0.0065, 0.007) + colour * 0.08, water);
  slope = mix(slope, ripple * 0.05, water);
  rough = mix(rough, 0.08, water);
  shine = mix(shine, 0.05, water);

  vec3 n = normalize(vec3(slope.x, 1.0, slope.y)), lit, shining;
  light(n, up, v, much, max(rough, 0.3), shine, lit, shining);
  colour = colour * lit + shining * 0.3 * (1.0 - water);

  // What is mirrored: a small picture of the room seen from below the floor. Rough ground smears it, most of all up and down
  vec2 at = gl_FragCoord.xy / screen;
  at.x = 1.0 - at.x;
  at += vec2(-1.0, 1.0) * mix(slope * 0.05, ripple * vec2(0.014, 0.035), water) / (0.4 + 0.25 * away);
  at.y += (soft(vec2(p.x * 3.0, p.y * 9.0) + time * 0.2) - 0.5) * 0.02 * water;
  float smear = mix(0.05, 0.04, water) * (0.6 + 0.8 * soft(p * 3.3)), blur = mix(3.2, 0.7, water);
  vec3 seen = 0.4 * texture2D(mirrorMap, at, blur).rgb + 0.3 * texture2D(mirrorMap, at + vec2(0.0, smear), blur + 0.6).rgb + 0.3 * texture2D(mirrorMap, at - vec2(0.0, smear), blur + 0.6).rgb;
  seen *= 0.45 + min(1.3, dot(seen, vec3(0.5))); // dark walls hardly show, lamps do
  float e = 1.0 - max(dot(up, v), 0.0), ee = e * e;
  colour += seen * mix((0.012 + 0.2 * ee * ee * e) * (0.35 + 0.65 * wetter) * (1.0 - 0.6 * mat), 0.16 + 0.8 * ee * e, water);
  colour += (lit * 0.03) * water * (1.0 - water) * 4.0; // where the water ends it curves up and catches the light

  // Which generator feeds this place, and the current in it
  vec3 far = vec3(distance(p, ${feeds[0]}), distance(p, ${feeds[1]}), distance(p, ${feeds[2]})), own = far.x < far.y && far.x < far.z ? vec3(1, 0, 0) : far.y < far.z ? vec3(0, 1, 0) : vec3(0, 0, 1);
  float on = dot(own, live) * water;
  vec3 near = vec3(${cables});
  colour += vec3(0.02, 0.09, 0.2) * dot(live, 1.0 / (1.0 + near * near * 60.0)) * mix(0.35, 0.12, water);
  if (on * (charge + warn) > 0.0) {
    vec2 q = p * 1.5 + vec2(time * 0.7, -time * 0.5);
    float a = abs(soft(q + 1.7 * soft(q * 1.9 + time)) - 0.5), b = abs(soft(q * 1.7 + 9.0 - time * 1.3) - 0.5), bolts = 0.02 / (a + 0.014) + 0.012 / (b + 0.014), rim = smoothstep(0.05, 0.0, abs(d - 0.02));
    colour += vec3(0.12, 0.42, 1.0) * on * (charge * (0.05 + 0.75 * bolts) + warn * (0.025 + 0.12 * bolts * bolts + 0.9 * rim));
  }
  show(colour);
${end}`;

const lampShader = /* glsl */ `
uniform vec3 colour;
varying vec2 vTile;
varying vec3 vWorld, vLooks;
void main() {
  float facing = max(dot(normalize(vLooks), normalize(cameraPosition - vWorld)), 0.0), middle = 1.0 - 2.0 * distance(vTile, vec2(0.5));
  gl_FragColor = vec4(colour * (0.35 + 0.9 * facing * facing + 0.9 * max(middle, 0.0)), 1.0);
${end}`;

// The windows in the cables: the current runs from the capsule to the generator
const glowShader = /* glsl */ `
uniform float time, much;
varying vec2 vTile;
varying vec3 vWorld, vLooks;
void main() {
  float run = pow(0.5 + 0.5 * sin(vTile.x * 9.0 - time * 7.0), 4.0), facing = max(dot(normalize(vLooks), normalize(cameraPosition - vWorld)), 0.0), ribs = 0.8 + 0.2 * sin(vTile.x * 1900.0);
  gl_FragColor = vec4(vec3(0.01, 0.014, 0.02) + vec3(0.05, 0.42, 1.0) * much * ribs * (0.5 + 1.5 * run) * (0.35 + 1.2 * facing * facing) + vec3(0.4, 0.7, 0.8) * much * run * pow(facing, 5.0), 1.0);
${end}`;

// Thick glass: one sees its sides, dust that ran down, and the lamps in it
const glassShader = /* glsl */ `
uniform vec3 inner;
uniform float solid;
varying vec2 vTile;
varying vec3 vWorld, vLooks;
varying vec4 vLight;
${lights}
uniform sampler2D dirtMap;
void main() {
  vec3 v = normalize(cameraPosition - vWorld), n = normalize(vLooks);
  float inside = gl_FrontFacing ? 0.0 : 1.0;
  if (dot(n, v) < 0.0) n = -n;
  float e = 1.0 - max(dot(n, v), 0.0), ee = e * e, low = smoothstep(1.3, 0.5, vWorld.y) + 0.7 * smoothstep(2.6, 3.0, vWorld.y);
  float runs = texture2D(dirtMap, vec2(vTile.x * 3.0, vTile.y * 0.12)).b, dust = clamp(0.35 * low * texture2D(dirtMap, vTile * vec2(4.0, 1.7)).b + max(0.0, runs - 0.55) * 0.5, 0.0, 1.0);
  vec3 lit, shining;
  light(n, n, v, vec4(0.12, 0.12, 0.12, 0.1), 0.2, 0.05, lit, shining);
  float cover = clamp((0.05 + 0.5 * dust + 0.4 * ee * e) * (1.0 - 0.45 * inside) * solid, 0.0, 0.9);
  vec3 colour = (vec3(0.25, 0.3, 0.3) * (lit * 1.5 + inner * 0.25) * (dust + 0.1) + inner * vec3(0.1, 0.13, 0.1) * (ee * 0.55 + 0.03)) * solid + shining * (1.0 - 0.5 * inside);
  gl_FragColor = vec4(colour, cover);
${end}`;

export class PowerLook {
  // room: the PowerRoom of power.js, borrowed: the pictures of the corridor
  static async load(room, borrowed) {
    const pictures = new THREE.TextureLoader(), names = ["signs", ...PAGES.flatMap((page) => [`marks_${page}`, `light_${page}`])];
    const picture = async (name) => {
      const map = await pictures.loadAsync(`${FOLDER}${name}.webp`);
      if (name === "signs") (map.colorSpace = THREE.SRGBColorSpace), (map.anisotropy = 4);
      if (name.startsWith("light_")) (map.minFilter = map.magFilter = THREE.NearestFilter), (map.generateMipmaps = false);
      await map.image.decode?.().catch(() => {});
      return [name, map];
    };
    const [file, ...maps] = await Promise.all([loadModel(new GLTFLoader(), `${FOLDER}room.glb`), ...names.map(picture)]);
    return new PowerLook(room, file.scene, Object.fromEntries(maps), borrowed);
  }

  constructor(room, scene, maps, borrowed) {
    const { dress, plan } = room, { flashAt, flashColour, wave, haze } = dress.shared;
    Object.assign(this, { room, dress, maps, borrowed, renderer: dress.renderer, group: new THREE.Group(), pieces: {}, light: {} });
    const lampAt = (name) => { const { at: [x, y] } = plan.lamps.find((lamp) => lamp.name === name); return new THREE.Vector3(x, plan.look.lamp_z - 0.12, -y); }, [cx, cy] = plan.capsule.at;
    const half = this.renderer.extensions.has("EXT_color_buffer_half_float") || this.renderer.extensions.has("EXT_color_buffer_float");
    this.mirror = new THREE.WebGLRenderTarget(16, 16, { type: half ? THREE.HalfFloatType : THREE.UnsignedByteType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    this.below = Object.assign(new THREE.PerspectiveCamera(), { matrixAutoUpdate: false, matrixWorldAutoUpdate: false });
    this.shared = {
      flashAt, flashColour, wave, haze, rest: { value: REST }, top: { value: new THREE.Vector4(...scene.userData.tops.p) }, lamps: { value: STRENGTH.map(() => new THREE.Color(0, 0, 0)) },
      lampAt: { value: [...["one_a", "one_b", "two_a", "two_b", "three_a", "three_b"].map(lampAt), new THREE.Vector3(cx, 2.9, -cy), new THREE.Vector3(cx, 1.2, -cy)] }, glowAt: { value: room.glow.at }, glowColour: { value: room.glow.colour },
    };
    this.screen = { value: new THREE.Vector2(1, 1) };
    const meshes = [];
    scene.traverse((o) => o.isMesh && meshes.push(o));
    for (const mesh of meshes) {
      const { material: name, page, zone, tile_low: low, tile_size: size } = mesh.userData;
      mesh.material = this.paint(name, page, mesh.name, new THREE.Vector4(...low, ...size));
      mesh.renderOrder = { floor: 3, ceiling: 3, tiles: 2, plaster: 2 }[name] ?? 0;
      if (zone === "m") this.pieces[mesh.name] = mesh;
      if (zone !== "m" || /^(glow|lamp|signs)/.test(mesh.name)) {
        this.group.add(mesh);
        mesh.matrixAutoUpdate = false;
        mesh.updateMatrix();
      }
    }
    this.floors = this.group.children.filter((o) => o.userData.material === "floor");
    this.high = this.group.children.filter((o) => o.userData.zone === "h");
    this.addGlass();
    this.addAir();
  }

  paint(name, page, thing, tile) {
    const { maps, borrowed, dress, room } = this, find = (map) => (map === "signs" ? { colour: maps.signs, relief: maps.signs } : borrowed[`${map}_colour`] ? { colour: borrowed[`${map}_colour`], relief: borrowed[`${map}_relief`] } : dress.maps[map] ?? { colour: borrowed[map] ?? maps[map], relief: borrowed[map] ?? maps[map] });
    if (name === "lamp") {
      const shines = { value: new THREE.Color(0, 0, 0) };
      return Object.assign(new THREE.ShaderMaterial({ uniforms: { colour: shines, tile: { value: tile } }, vertexShader, fragmentShader: lampShader }), { color: shines.value });
    }
    if (name === "glow") return new THREE.ShaderMaterial({ uniforms: { tile: { value: tile }, time: room.water.time, much: room.generators[thing.at(-1) - 1].glow }, vertexShader, fragmentShader: glowShader });
    const flat = name === "ceiling" ? { ...FLAT.ceiling, tint: colour(0.23, 0.25, 0.265) } : FLAT[name], { map, tint, bump, shine, kind, wear } = flat ?? KINDS[name], { colour: colourMap, relief } = find(map);
    const uniforms = { ...this.shared, tile: { value: tile }, colourMap: { value: colourMap }, reliefMap: { value: relief }, tint: { value: tint }, bump: { value: bump }, shine: { value: shine } };
    if (!flat) return new THREE.ShaderMaterial({ defines: { ...(kind && { [kind]: 1 }), ...(RIBS[name] && { RIBS: RIBS[name] }), ...(name === "coil" && { COPPER: 1 }) }, uniforms: { ...uniforms, wearMap: { value: borrowed[wear ?? "wear"] } }, vertexShader, fragmentShader: mine(thingShader) });
    Object.assign(uniforms, { lightMap: (this.light[page] ??= { value: null }), marksMap: { value: maps[`marks_${page}`] } });
    if (name === "floor") {
      const { time, live, charge, warn } = room.water;
      return new THREE.ShaderMaterial({ defines: { FLAT: 1 }, uniforms: { ...uniforms, time, live, charge, warn, screen: this.screen, mirrorMap: { value: this.mirror.texture } }, vertexShader, fragmentShader: floorShader(room.shapesOfWater()) });
    }
    if (kind === "TILES") uniforms.underMap = { value: borrowed.plaster };
    return new THREE.ShaderMaterial({ defines: { FLAT: 1, [kind]: 1 }, uniforms, vertexShader, fragmentShader: mine(flatShader).replace("0.12 + 2.1 * relief.b", "0.06 + 1.55 * relief.b") }); // the flakes stand out less than in the corridor
  }

  addGlass() {
    const { room, shared, borrowed } = this, { x, z } = room.middle, { base, glass: { top, radius } } = room.plan.capsule, inner = { value: room.shine[3].seen };
    this.glass = new THREE.ShaderMaterial({
      uniforms: { ...shared, inner, solid: { value: 1 }, dirtMap: { value: borrowed.plaster }, tile: { value: new THREE.Vector4(0, 0, 1, 1) } }, vertexShader, fragmentShader: glassShader, defines: { FLAT: 1 },
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    });
    // Light that falls from the lamp in the cap
    this.beam = new THREE.Mesh(new THREE.CylinderGeometry(0.6, 0.86, top - base.height - 0.05, 28, 1, true).translate(x, (top + base.height) / 2, z), new THREE.ShaderMaterial({
      uniforms: { inner, much: { value: 1 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, vertexShader: "varying float high; varying vec3 vWorld, vLooks; void main() { high = uv.y; vLooks = mat3(modelMatrix) * normal; vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; gl_Position = projectionMatrix * viewMatrix * world; }",
      fragmentShader: `uniform vec3 inner; uniform float much; varying float high; varying vec3 vWorld, vLooks; void main() { float facing = abs(dot(normalize(vLooks), normalize(cameraPosition - vWorld))); gl_FragColor = vec4(inner * vec3(0.6, 1.0, 0.9) * 0.02 * much * facing * facing * (0.12 + high * high), 1.0);
${end}` }));
    this.beam.renderOrder = 5;
    this.group.add(this.beam);
  }

  // The air around the lamps
  addAir() {
    const { room } = this, spots = room.lamps.map(({ name, channel, place }) => ({ name, channel, at: name === "capsule" ? [place.x, 2.86, place.z] : name === "two_gap" ? [place.x, place.y, -3.72] : [place.x, room.plan.look.lamp_z - 0.12, place.z] })), air = new THREE.BufferGeometry();
    air.setAttribute("position", new THREE.Float32BufferAttribute(spots.flatMap(({ at }) => at), 3));
    air.setAttribute("color", (this.air = new THREE.Float32BufferAttribute(new Float32Array(spots.length * 3), 3)));
    air.setAttribute("wide", new THREE.Float32BufferAttribute(spots.map(({ name }) => (name === "two_gap" ? 0.6 : 1.5)), 1));
    this.spots = spots;
    this.big = { value: 700 };
    this.halos = new THREE.Points(air, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { big: this.big }, vertexShader: `attribute vec3 color; attribute float wide; uniform float big; varying vec3 shines;
void main() { vec4 eye = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * eye; gl_PointSize = min(900.0, 2.0 * big * wide / max(0.6, -eye.z)); shines = color * smoothstep(0.2, 1.6, -eye.z); }`,
      fragmentShader: `varying vec3 shines; void main() { float g = max(0.0, 1.0 - 2.0 * length(gl_PointCoord - 0.5)); gl_FragColor = vec4(shines * g * g * (0.3 + 0.7 * g), 1.0);
${end}` }));
    this.halos.frustumCulled = false;
    this.halos.renderOrder = 7;
    this.group.add(this.halos);
  }

  // The passage behind the exit was closed when this was built (scripts/68). The hall of the guard begins there now: its end wall goes
  openEnd() {
    const x = new THREE.Vector3();
    this.group.updateMatrixWorld(true);
    this.group.traverse((mesh) => {
      const index = mesh.geometry?.index, places = mesh.geometry?.attributes.position, kept = [];
      if (!index) return;
      for (let i = 0; i < index.count; i += 3) {
        const three = [0, 1, 2].map((k) => index.getX(i + k));
        if (!three.every((p) => mesh.localToWorld(x.fromBufferAttribute(places, p)).x > 38.96)) kept.push(...three);
      }
      if (kept.length < index.count) mesh.geometry.setIndex(kept);
    });
  }

  // Bring everything to the graphics card in small bites, so that the game does not stop
  async warmUp(scene, camera) {
    const { renderer, maps } = this, pause = (ms = 30) => new Promise((done) => setTimeout(done, ms));
    for (const page of PAGES) (this.light[page].value = CorridorLook.prototype.gather.call(this, maps[`light_${page}`])), await pause();
    for (const [name, map] of Object.entries(maps)) if (!name.startsWith("light_")) renderer.initTexture(map), await pause();
    const tube = new THREE.Mesh(new THREE.PlaneGeometry(), this.glass), all = new THREE.Group().add(this.group, tube, ...Object.values(this.pieces).filter((o) => !o.parent));
    renderer.setRenderTarget(this.mirror); // the picture in the water needs programs of its own: without the tones of the screen
    const below = renderer.compileAsync(all, camera, scene);
    renderer.setRenderTarget(null);
    await below;
    await renderer.compileAsync(all, camera, scene);
    all.remove(...all.children);
  }

  // How bright everything is right now. power.js works it out in paint()
  show() {
    const { room, shared } = this, { shine } = room;
    shine.forEach(({ seen }, i) => shared.lamps.value[i].copy(seen).multiplyScalar(STRENGTH[i] * (seen.r > 3 * seen.g && i < 3 ? 2.2 : 1))); // the red light has to be enough to find one's way
    shared.lamps.value[3].multiply(TEAL);
    this.spots.forEach(({ channel }, i) => {
      const { r, g, b } = shine[channel].seen, k = 0.075;
      this.air.setXYZ(i, r * k, g * k, b * k);
    });
    this.air.needsUpdate = true;
    this.beam.visible = room.tube.visible;
    this.glass.uniforms.solid.value = room.tube.visible ? 1 : 2.4;
    this.big.value = 0.866 * this.renderer.domElement.height;
  }

  // Right before a picture is drawn: the room as the water sees it. The camera goes as far below the floor as it is above it. That turns left and
  // right of every triangle round, so the picture is flipped once more, and the program of the floor flips it back
  mirrorNow(scene, camera, hide, share = MIRROR) {
    const { renderer, below, mirror } = this, size = renderer.getDrawingBufferSize(this.screen.value), wide = Math.max(16, Math.round(size.x * share)), high = Math.max(16, Math.round(size.y * share));
    if (mirror.width !== wide || mirror.height !== high) mirror.setSize(wide, high);
    camera.updateMatrixWorld();
    below.matrixWorld.copy(camera.matrixWorld).premultiply(FLOOR);
    below.matrixWorldInverse.copy(camera.matrixWorldInverse).multiply(FLOOR);
    below.projectionMatrix.copy(camera.projectionMatrix).premultiply(FLIP);
    below.projectionMatrixInverse.copy(below.projectionMatrix).invert();
    const hidden = [...this.floors, ...this.high, this.halos, ...hide], seen = hidden.map((o) => o.visible), was = renderer.getRenderTarget();
    hidden.forEach((o) => (o.visible = false));
    this.beam.material.uniforms.much.value = 9; // still water shows what shines better than what does not
    renderer.setRenderTarget(mirror);
    renderer.render(scene, below);
    renderer.setRenderTarget(was);
    this.beam.material.uniforms.much.value = 1;
    hidden.forEach((o, i) => (o.visible = seen[i]));
  }
}
const FLOOR = new THREE.Matrix4().makeScale(1, -1, 1), FLIP = new THREE.Matrix4().makeScale(-1, 1, 1);
