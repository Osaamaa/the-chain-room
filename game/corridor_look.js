// What the corridor of the lab looks like: tiles, old paint, rust, wet floor, broken glass. It lies on top of the grey boxes of corridor.js,
// which stay what bodies and the camera bump into. Shapes, light and pictures come from scripts/62 to 65.
// It loads in the background while the player is still in the first room, and borrows the concrete, iron and rust of that room.
// Every zone (a: up to the steel gate, b: behind it, c: the two small rooms) has four lights of its own. corridor.js says how bright they are.
import * as THREE from "three";
import { GLTFLoader } from "../viewer/vendor/three/addons/loaders/GLTFLoader.js";
import { loadModel } from "./models.js";

const FOLDER = new URL("../models/lab_corridor_look/", import.meta.url).href;
const PICTURES = ["tiles_colour", "tiles_relief", "plaster", "wear", "door", "signs", "glass", "marks_walls", "marks_floor", "marks_rest", "light_walls", "light_floor", "light_rest"];
const REPEATS = ["tiles_colour", "tiles_relief", "plaster", "wear", "door"];
const colour = (r, g, b, much = 1) => new THREE.Color(r, g, b).multiplyScalar(much);
const REST = colour(0.03, 0.036, 0.042); // what is left in the darkest corner, so the player can still see
const HOLDS = 0.36; // 1: paint comes off exactly as much as scripts/62 says, less: more of it holds
const HALF = 0.55; // metres: the lamps on the ceiling are tubes, this far to both sides
// name: colour and relief from the first room or from here, how much colour (tint), how strong the relief, how much it mirrors when one looks straight at it
export const FLAT = {
  tiles: { map: "tiles", tint: colour(0.74, 0.755, 0.765), bump: 1.2, shine: 0.045, kind: "TILES" },
  plaster: { map: "plaster", tint: colour(0.118, 0.122, 0.122), bump: 1.1, shine: 0.01, kind: "PLASTER" },
  ceiling: { map: "concrete", tint: colour(0.34, 0.375, 0.405), bump: 1.6, shine: 0.02, kind: "PLAIN", behind: 1.8 }, // behind: times this behind the steel gate, where the lamp is weaker
  floor: { map: "floor", tint: colour(0.72, 0.83, 0.96), bump: 1.8, shine: 0.045, kind: "FLOOR", behind: 0.62 },
};
export const THINGS = {
  iron: { map: "iron", tint: colour(0.75, 0.82, 0.9), bump: 1, shine: 0.16 },
  rust: { map: "rust", tint: colour(0.8, 0.86, 0.95), bump: 2, shine: 0.12, kind: "RUST" },
  door: { map: "iron", tint: colour(1, 1, 1), bump: 1, shine: 0.1, wear: "door", kind: "DOOR" },
  cloth: { map: "floor", tint: colour(6.4, 7, 7.8), bump: 2, shine: 0.02 },
  signs: { map: "signs", tint: colour(0.5, 0.5, 0.5), bump: 0.6, shine: 0.016, kind: "SIGN" },
};

export const vertexShader = /* glsl */ `
attribute vec4 color;
#ifdef FLAT
attribute vec2 uv1;
varying vec2 vPlace;
#else
attribute vec4 _tint;
varying vec4 vTint;
#endif
uniform vec4 tile;
varying vec2 vTile;
varying vec3 vWorld, vLooks;
varying vec4 vLight;
void main() {
  vTile = uv * tile.zw + tile.xy;
  #ifdef FLAT
  vPlace = uv1;
  #else
  vTint = vec4(_tint.rgb * _tint.rgb, _tint.a * 2.0);
  #endif
  vLight = color;
  vec4 world = modelMatrix * vec4(position, 1.0);
  vWorld = world.xyz;
  vLooks = mat3(modelMatrix) * normal;
  gl_Position = projectionMatrix * viewMatrix * world;
}`;

// The light out of the gaps of the last door. p: z of the game and height, soft: metres. Also what the wet floor mirrors of it
const gapLight = /* glsl */ `
vec3 gapLight(vec2 p, float soft) {
  float across = (p.x + 11.1) / 0.75, up = p.y / 0.9667, i = clamp(floor(across + 0.5), 0.0, 4.0), k = clamp(floor(up + 0.5), 0.0, 3.0);
  float inside = smoothstep(-0.02 - soft, 0.01, p.y) * smoothstep(2.93 + soft, 2.88, p.y) * smoothstep(-0.04 - soft * 1.3, 0.0, across) * smoothstep(4.04 + soft * 1.3, 4.0, across);
  // How bright each gap is, where it is brightest and how far it reaches from there: the plates do not fit equally well. The same places as in scripts/63
  vec3 stands = i == 1.0 ? vec3(0.6, 1.45, 0.62) : i == 3.0 ? vec3(0.2, 0.8, 0.5) : i == 2.0 ? vec3(0.03, 1.95, 0.4) : vec3(0.004, 0.4, 0.6);
  vec3 lies = k == 0.0 ? vec3(0.8, 1.7, 2.6) : k == 2.0 ? vec3(0.3, 0.8, 0.95) : k == 1.0 ? vec3(0.022, 1.0, 0.8) : vec3(0.0, 2.0, 1.0);
  float a = stands.x * (0.03 + 0.97 * smoothstep(1.35, 0.3, abs(p.y - stands.y) / stands.z)), b = lies.x * (0.03 + 0.97 * smoothstep(1.35, 0.3, abs(across - lies.y) / lies.z));
  float dx = abs(across - i) * 0.75, dy = abs(up - k) * 0.9667, w = 0.0065 + soft;
  float core = (a * exp(-dx * dx / (w * w)) + b * exp(-dy * dy / (w * w))) * 0.0065 / w;
  float halo = a * exp(-dx / (0.05 + soft)) + b * exp(-dy / (0.05 + soft));
  return (vec3(0.5, 0.86, 1.0) * core * 9.0 + vec3(0.07, 0.3, 1.0) * halo * 0.3) * inside;
}`;

export const lights = /* glsl */ `
uniform vec3 lamps[4], lampAt[4], also, alsoAt, rest, haze;
uniform float lampLong[4];
uniform vec4 top;
uniform vec2 turnOver; // in zone a the third light is the red lamp first and the far lamp further on
uniform vec3 flashAt, flashColour; // the light of a transformation (change.js)
uniform vec2 wave;
// The light was worked out for a smooth surface. This makes the side of a bump that faces the light brighter.
float turned(vec3 n, vec3 smoothN, vec3 to) { return (max(dot(n, to), 0.0) + 0.25) / (max(dot(smoothN, to), 0.0) + 0.25); }
float sharpness(float rough) { float r = rough * rough; return min(2.0 / (r * r + 0.002), 700.0); }
float glint(vec3 n, vec3 v, vec3 to, float power, float shine) {
  vec3 h = normalize(v + to);
  float e = 1.0 - max(dot(v, h), 0.0), ee = e * e;
  return (shine + (1.0 - shine) * ee * ee * e) * (power + 2.0) * 0.125 * pow(max(dot(n, h), 0.0), power) / max(max(dot(n, v), dot(n, to)), 0.15);
}
void light(vec3 n, vec3 smoothN, vec3 v, vec4 much, float rough, float shine, out vec3 lit, out vec3 shining) {
  vec3 r = reflect(-v, n);
  float power = sharpness(rough), later = smoothstep(turnOver.x, turnOver.y, vWorld.x);
  lit = rest;
  shining = vec3(0.0);
  for (int i = 0; i < 4; i++) {
    vec3 colour = lamps[i], from = lampAt[i];
    float reach = lampLong[i];
    if (i == 2) {
      colour = mix(colour, also, later);
      if (later > 0.5) (from = alsoAt), (reach = ${HALF});
    }
    colour *= much[i];
    from -= vWorld;
    vec3 to = normalize(from);
    lit += colour * turned(n, smoothN, to);
    from.x += clamp((dot(r, from) * r.x - from.x) / max(1.0 - r.x * r.x, 0.001), -reach, reach); // the place on the tube that the mirrored look comes closest to
    shining += colour * glint(n, v, normalize(from), power, shine);
  }
  if (flashColour.r > 0.0) {
    vec3 to = flashAt - vWorld;
    float far = length(to), ring = (far - wave.x) * 2.4;
    to /= far;
    vec3 flash = flashColour * (1.0 + wave.y * exp(-ring * ring)) / (1.0 + far * far);
    lit += flash * (0.12 + 0.88 * max(dot(n, to), 0.0));
    shining += flash * glint(n, v, to, sharpness(max(rough, 0.35)), shine);
  }
}
void show(vec3 colour) {
  gl_FragColor = vec4(mix(haze, colour, exp(-0.022 * distance(cameraPosition, vWorld))), 1.0);
}`;

// One small picture of all sides of the zone, corrected for where we stand
const mirrored = /* glsl */ `
uniform samplerCube mirror;
uniform vec3 roomLow, roomHigh, mirrorAt;
vec3 mirrored(vec3 r, float rough) {
  vec3 far = max((roomHigh - vWorld) / r, (roomLow - vWorld) / r);
  return textureLod(mirror, vWorld + r * min(min(far.x, far.y), far.z) - mirrorAt, rough * 7.0).rgb;
}`;

const head = /* glsl */ `
varying vec2 vTile;
varying vec3 vWorld, vLooks;
varying vec4 vLight;
${lights}
`;
const end = /* glsl */ `
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

export const flatShader = /* glsl */ `
uniform sampler2D colourMap, reliefMap, lightMap, marksMap;
#ifdef TILES
uniform sampler2D underMap;
#endif
uniform vec3 tint;
uniform float bump, shine;
varying vec2 vPlace;
${head}
#ifdef FLOOR
uniform float gaps;
uniform vec2 stripes;
${mirrored}
${gapLight}
#endif
void main() {
  vec3 v = normalize(cameraPosition - vWorld), smoothN = normalize(vLooks);
  vec3 dpx = dFdx(vWorld), dpy = dFdy(vWorld), a = cross(dpy, smoothN), b = cross(smoothN, dpx);
  vec2 dux = dFdx(vTile), duy = dFdy(vTile);
  vec3 t = a * dux.x + b * duy.x, s = a * dux.y + b * duy.y;
  vec4 much = texture2D(lightMap, vPlace);
  much = much * much * much * top;
  vec3 marks = texture2D(marksMap, vPlace).rgb, relief = texture2D(reliefMap, vTile).rgb; // marks: dirt, blots with a crisp edge, rust
  #ifdef PLASTER
  vec3 colour = vec3(relief.b);
  #else
  vec3 colour = texture2D(colourMap, vTile).rgb;
  #endif
  float rough = relief.b, mirrors = shine, gone = 0.0, dirt = marks.r * 1.25 * vLight.r * 1.5, rust = marks.b * 1.3;
  vec2 slope = (relief.rg * 2.0 - 1.0) * bump;
  float stands = 0.0; // how steep the rim of a hole or of a flake is here, below 0 = it goes down into the wall
  vec3 away = (dFdx(marks.g) * a + dFdy(marks.g) * b) * -sign(dot(dpx, a)); // from the middle of the hole or of the flake
  away *= inversesqrt(max(dot(away, away), 1e-20));
  // Water runs down in thin threads: the grain of the plaster, drawn out to long lines
  #if defined(TILES)
  float thread = clamp(texture2D(underMap, vec2(vTile.x * 1.9, vTile.y * 0.055)).b * 2.6 - 0.62, 0.0, 1.0);
  rust = smoothstep(0.0, 0.6, rust * 1.2 - (1.0 - thread) * 0.62);
  #elif defined(PLASTER)
  float thread = clamp(texture2D(reliefMap, vec2(vTile.x * 3.8, vTile.y * 0.11)).b * 2.6 - 0.62, 0.0, 1.0);
  rust = smoothstep(0.0, 0.6, rust * 1.2 - (1.0 - thread) * 0.62);
  dirt *= 0.7 + 0.6 * thread;
  #endif

  #ifdef TILES
  // Where a tile is missing one sees the rough wall behind it, and the pale broken rim of its neighbours
  vec3 wall = texture2D(underMap, vTile * 0.5).rgb;
  vec2 cell = floor(vTile * 8.0);
  float own = fract(sin(dot(cell, vec2(12.9898, 78.233))) * 43758.5453); // every tile breaks a little differently, so the hole follows the joints
  float at = marks.g + (wall.b - 0.42) * 0.5 + (own - 0.62) * 0.42 * step(0.02, marks.g), soft = clamp(fwidth(at), 0.02, 0.3);
  gone = smoothstep(0.5 - soft, 0.5 + soft, at);
  float rim = smoothstep(0.4 - soft, 0.48, at) * (1.0 - gone);
  stands = -1.1 * exp(-(at - 0.5) * (at - 0.5) / ((0.035 + soft) * (0.035 + soft)));
  colour = mix(colour * tint, vec3(0.2, 0.19, 0.17), rim * 0.6);
  colour = mix(colour, vec3(0.2, 0.193, 0.18) * wall.b, gone);
  slope = mix(slope, (wall.rg * 2.0 - 1.0) * 1.7, gone);
  rough = mix(rough, 0.9, max(gone, rim * 0.6));
  mirrors *= 1.0 - gone;
  dirt = mix(dirt, 0.8 - 0.55 * smoothstep(0.85, 0.5, at), gone); // the edge of the tiles throws a shadow into it
  #elif defined(PLASTER)
  // Old paint, dark and dirty. In some places pale flakes of it stand away from the wall, with a thin shadow below them
  float at = marks.g + (relief.b - 0.42) * 1.15, soft = clamp(fwidth(at), 0.015, 0.3);
  gone = smoothstep(0.5 - soft, 0.5 + soft, at);
  float rim = smoothstep(0.38 - soft, 0.48, at) * (1.0 - gone), curl = gone * smoothstep(0.66 + soft, 0.5, at);
  stands = 0.7 * exp(-(at - 0.52) * (at - 0.52) / ((0.03 + soft) * (0.03 + soft)));
  colour = tint * mix(relief.b, 0.12 + 2.1 * relief.b + 0.35 * curl, gone) * (1.0 - rim * clamp(0.18 - 0.7 * away.y, 0.0, 0.85));
  dirt = mix(dirt, 0.5 + 0.45 * dirt, gone);
  rough = mix(0.52, 0.72, gone);
  #elif defined(FLOOR)
  float at = marks.g + (colour.g - 0.1) * 0.7, damp = smoothstep(0.32, 0.5, at), soft = clamp(fwidth(at), 0.02, 0.3);
  gone = smoothstep(0.5 - soft, 0.5 + soft, at); // water
  colour *= tint;
  float band = min(abs(vWorld.x - stripes.x), abs(vWorld.x - stripes.y));
  if (band < 0.16) { // yellow and black, worn by many feet
    float along = fract((vWorld.z + vWorld.x * 0.9) / 0.3), black = smoothstep(0.0, 0.03, abs(along - 0.5) - 0.25);
    float left = smoothstep(0.16, 0.148, band) * smoothstep(0.03, 0.075, colour.g + 0.05 * marks.r - 0.02) * 0.92;
    colour = mix(colour, mix(vec3(0.42, 0.26, 0.022), vec3(0.018), black) * (0.45 + 5.0 * colour.g), left);
  }
  colour *= 1.0 - 0.45 * damp;
  rough = mix(0.31 - 0.05 * damp + (colour.g - 0.075) * 0.4, 0.05, gone);
  slope *= 1.0 - 0.97 * gone;
  mirrors = mix(shine, 0.022, gone);
  rust *= 0.6;
  #endif
  #if defined(PLAIN)
  colour *= tint;
  #endif
  rust = min(rust, 1.0);
  colour *= dirt * mix(vec3(1.0), vec3(0.43, 0.235, 0.105), rust);
  rough = min(1.0, rough + 0.3 * rust * (1.0 - gone));

  vec3 n = normalize((t * slope.x + s * slope.y) * inversesqrt(max(max(dot(t, t), dot(s, s)), 1e-20)) + smoothN);
  n = normalize(n + away * stands);

  vec3 lit, shining;
  light(n, smoothN, v, much, rough, mirrors, lit, shining);
  #ifdef FLOOR
  shining *= 0.5; // most of what a rough wet floor throws back misses the eye
  shining /= 1.0 + 0.9 * max(shining.g, 0.0); // and close to a lamp it does not get as white as paper
  #endif
  colour = colour * lit + shining;
  #ifdef FLOOR
  colour += (lit * 0.07 + shining * 0.05) * gone * (1.0 - gone) * 4.0 * smoothstep(0.3, 0.75, relief.b + relief.r - 0.5); // where the water ends it curves up and catches the light, here and there
  vec3 r = reflect(-v, n);
  r.y = max(r.y, 0.01);
  float e = 1.0 - max(dot(n, v), 0.0), ee = e * e, edge = mirrors + (1.0 - mirrors) * ee * ee * e * (1.0 - 0.75 * rough);
  colour += mirrored(r, rough) * edge * mix(0.8, 1.35, gone);
  if (gaps > 0.0 && r.x > 0.0) {
    float way = (17.385 - vWorld.x) / r.x;
    if (way > 0.0) colour += gapLight(vec2(vWorld.z + r.z * way, vWorld.y + r.y * way), way * rough * rough * 1.1) * gaps * edge * 1.6;
  }
  #endif
  show(colour);
${end}`;

export const thingShader = /* glsl */ `
uniform sampler2D colourMap, reliefMap;
#ifndef SIGN
uniform sampler2D wearMap;
#endif
uniform vec3 tint;
uniform float bump, shine;
varying vec4 vTint;
${head}
void main() {
  vec3 v = normalize(cameraPosition - vWorld), smoothN = normalize(vLooks);
  vec3 dpx = dFdx(vWorld), dpy = dFdy(vWorld), a = cross(dpy, smoothN), b = cross(smoothN, dpx);
  vec2 dux = dFdx(vTile), duy = dFdy(vTile);
  vec3 t = a * dux.x + b * duy.x, s = a * dux.y + b * duy.y;
  vec3 colour = texture2D(colourMap, vTile).rgb * tint;
  float mirrors = shine;
  #ifdef SIGN
  vec3 relief = vec3(0.5, 0.5, 0.42 + 0.3 * colour.r);
  #else
  vec3 relief = texture2D(reliefMap, vTile).rgb, wear = texture2D(wearMap, vTile).rgb; // wear: dirt, how early the paint comes off, scratches
  #ifdef RUST
  colour = mix(colour * 0.6, vec3(0.24, 0.085, 0.028) * (0.4 + 5.0 * colour.g), smoothstep(0.5, 0.76, wear.g) * 0.8);
  #endif
  #ifdef DOOR
  colour = vec3(0.5, 0.51, 0.5) * (0.1 + 2.4 * dot(colour, vec3(0.3, 0.6, 0.1))); // below its paint the door is grey, not brown
  #endif
  // Paint where it still holds, bare iron where it came off
  float paint = smoothstep(-0.03, 0.03, 1.0 - (1.0 - vTint.a) * ${HOLDS} - wear.g) * step(0.01, vTint.a), rim = 1.0 - abs(2.0 * paint - 1.0);
  vec3 over = vTint.rgb * (0.56 + 1.5 * min(colour.g, 0.25)) * (1.0 - 0.3 * rim);
  colour = mix(colour, over, paint);
  colour = mix(colour, vec3(0.3, 0.32, 0.33), wear.b * 0.5 * step(vTint.a, 1.5) * step(0.01, vTint.a));
  colour *= mix(vec3(1.0), vec3(0.4, 0.27, 0.18), wear.r * 0.85 * step(vTint.a, 1.5));
  #ifdef DOOR
  relief.b = mix(0.6, 0.55 + 0.25 * wear.r, paint);
  mirrors = 0.03;
  #else
  relief.b = mix(relief.b, 0.42 + 0.25 * wear.r, paint);
  mirrors = mix(shine, 0.05, paint);
  #endif
  #endif
  vec2 slope = (relief.rg * 2.0 - 1.0) * bump;
  #ifdef RIBS
  float turns = vTile.x * RIBS, seen = clamp(1.5 - fwidth(turns) * 0.6, 0.0, 1.0); // wire or armour that is wound round and round, too fine to see from far away
  slope.x += cos(turns) * seen;
  colour *= 1.0 - 0.6 * (0.5 - 0.5 * sin(turns)) * mix(0.6, 1.0, seen);
  #endif
  vec3 n = normalize((t * slope.x + s * slope.y) * inversesqrt(max(max(dot(t, t), dot(s, s)), 1e-20)) + smoothN);
  vec4 much = vLight * vLight * vLight * top;
  vec3 lit, shining;
  light(n, smoothN, v, much, relief.b, mirrors, lit, shining);
  #ifdef COPPER
  shining *= vTint.rgb * 5.0;
  #endif
  show(colour * lit + shining);
${end}`;

const glassShader = /* glsl */ `
uniform sampler2D crackMap;
uniform float broken;
varying vec4 vTint;
${head}
${mirrored}
void main() {
  vec3 v = normalize(cameraPosition - vWorld), n = normalize(vLooks);
  if (dot(n, v) < 0.0) n = -n;
  vec4 much = vLight * vLight * vLight * top;
  float pane = step(vTint.a, 0.35), edge = step(0.6, vTint.a);
  vec3 marks = texture2D(crackMap, vTile).rgb, lit, shining;
  float cracks = marks.g * pane * broken, dust = marks.r * pane;
  much.yz *= 0.15; // the glass stands beside the door: its blue light does not come back to the eye
  vec2 lean = (marks.br - 0.5) * vec2(0.05, 0.1) * pane;
  n = normalize(n + vec3(lean.x, lean.y, 0.0));
  light(n, n, v, much, 0.16, 0.04, lit, shining);
  float e = 1.0 - max(dot(n, v), 0.0), ee = e * e;
  vec3 colour = shining + mirrored(reflect(-v, n), 0.12) * (0.05 + 0.95 * ee * ee * e);
  // cracks and broken edges catch the light, the pane itself is only a little dust in front of the dark
  float cover = clamp(0.07 * pane + 0.3 * dust + 0.75 * cracks + 0.16 * (1.0 - pane) + 0.62 * edge, 0.0, 0.95);
  colour += lit * (vec3(0.16, 0.2, 0.2) * dust * 0.4 + vec3(0.55, 0.78, 0.78) * cracks * 0.95 + vTint.rgb * ((1.0 - pane) * 0.12 + edge * 0.6) + vec3(0.006, 0.014, 0.014) * pane);
  float far = exp(-0.022 * distance(cameraPosition, vWorld));
  gl_FragColor = vec4(mix(haze * cover, colour, far), cover);
${end}`;

const lampShader = /* glsl */ `
uniform vec3 colour;
varying vec2 vTile;
varying vec3 vWorld, vLooks;
varying vec4 vLight;
void main() {
  #ifdef ROUND
  vec3 v = normalize(cameraPosition - vWorld);
  float facing = max(dot(normalize(vLooks), v), 0.0);
  gl_FragColor = vec4(colour * (0.25 + 1.5 * facing * facing * facing), 1.0);
  #else
  float a = (vTile.y - 0.3) / 0.1, b = (vTile.y - 0.7) / 0.1; // two tubes behind milky glass
  float glow = 0.3 + 1.25 * (exp(-a * a) + exp(-b * b));
  glow *= smoothstep(-0.06, 0.12, vTile.x) * smoothstep(1.06, 0.88, vTile.x);
  gl_FragColor = vec4(colour * (0.12 + glow), 1.0);
  #endif
${end}`;

export const plainVertex = "varying vec2 at; varying vec3 vWorld; void main() { at = uv; vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; gl_Position = projectionMatrix * viewMatrix * world; }";

export class CorridorLook {
  // Everything is fetched and decoded here. Nothing of it stands in the way of the game that is already running
  static async load(dress) {
    const pictures = new THREE.TextureLoader();
    const picture = async (name) => {
      const map = await pictures.loadAsync(`${FOLDER}${name}.webp`);
      map.colorSpace = /_colour$|^signs$/.test(name) ? THREE.SRGBColorSpace : THREE.NoColorSpace;
      if (REPEATS.includes(name)) (map.wrapS = map.wrapT = THREE.RepeatWrapping), (map.anisotropy = Math.min(4, dress.renderer.capabilities.getMaxAnisotropy()));
      if (name.startsWith("light_")) (map.minFilter = map.magFilter = THREE.NearestFilter), (map.generateMipmaps = false);
      await map.image.decode?.().catch(() => {});
      return [name, map];
    };
    const [file, ...maps] = await Promise.all([loadModel(new GLTFLoader(), `${FOLDER}corridor.glb`), ...PICTURES.map(picture)]);
    return new CorridorLook(dress, file.scene, Object.fromEntries(maps));
  }

  constructor(dress, scene, maps) {
    Object.assign(this, { dress, maps, renderer: dress.renderer, group: new THREE.Group(), pieces: {}, waiting: [], fresh: { a: 0, b: 0 }, gate: 0, broken: false });
    const { tops, turn } = scene.userData, { flashAt, flashColour, wave, haze } = dress.shared;
    this.shared = { flashAt, flashColour, wave, haze, rest: { value: REST } };
    const place = (x, y, z) => new THREE.Vector3(x, y, z), far = place(1000, 1000, 1000);
    const [first, tube, lamp, control, red] = [place(4.9, 3.24, -9.6), place(10, 3.24, -9.7), place(15, 3.24, -9.6), place(12.5, 2.44, -13.1), place(3.4, 2.75, -11.27)];
    const zone = (letter, at, long, low, high, eye) => ({
      ...this.shared, top: { value: new THREE.Vector4(...tops[letter]) }, lamps: { value: at.map(() => new THREE.Color(0, 0, 0)) }, lampAt: { value: at }, lampLong: { value: long },
      also: { value: new THREE.Color(0, 0, 0) }, alsoAt: { value: letter === "a" ? lamp : far }, turnOver: { value: letter === "a" ? new THREE.Vector2(...turn) : new THREE.Vector2(1e5, 1e6) },
      mirror: { value: dress.nothing }, roomLow: { value: low }, roomHigh: { value: high }, mirrorAt: { value: eye }, gaps: { value: 0 }, stripes: { value: letter === "a" ? new THREE.Vector2(6.35, 12.1) : new THREE.Vector2(1e5, 1e5) },
    });
    this.zones = {
      a: zone("a", [control, first, red, tube], [HALF, HALF, 0, HALF], place(2.4, 0, -11.4), place(12.4, 3.4, -7.8), place(8, 1.5, -9.6)),
      b: zone("b", [lamp, place(17.3, 0.5, -9.6), place(19.8, 1.5, -9.6), tube], [HALF, 0, 0, HALF], place(12.7, 0, -11.4), place(17.4, 3.4, -7.8), place(15, 1.5, -9.7)),
      c: zone("c", [control, first, lamp, tube], [HALF, HALF, HALF, HALF], place(11, 0, -14.1), place(14, 2.6, -11.7), place(12.5, 1.4, -13)),
    };
    this.parts = Object.fromEntries(["a", "b", "c"].map((letter) => [letter, new THREE.Group()]));
    this.group.add(...Object.values(this.parts));
    this.lamps = {};
    const materials = {}, meshes = [];
    scene.traverse((o) => o.isMesh && meshes.push(o));
    for (const mesh of meshes) {
      const { material: name, page, zone: letter, lit, tile_low: low, tile_size: size } = mesh.userData, tile = new THREE.Vector4(...low, ...size);
      mesh.material = this.paint(name, page, lit, mesh.name, tile);
      if (letter === "m") this.pieces[mesh.name] = mesh;
      else {
        this.parts[letter].add(mesh);
        mesh.matrixAutoUpdate = false;
        mesh.updateMatrix();
      }
      // Small things first: what they cover of the walls and the floor need not be worked out
      mesh.renderOrder = { lamp: 0, glass: 6, floor: 3, ceiling: 3, tiles: 2, plaster: 2 }[name] ?? 0;
      if (name === "lamp") this.lamps[mesh.name.slice(5)] = mesh.material.uniforms.colour.value;
    }
    this.steel = new THREE.Group().add(this.pieces.steel_gate, this.pieces.steel_gate_b);
    this.lockdown = new THREE.Group().add(this.pieces.lockdown_gate);
    this.addGlow();
  }

  // One material for each thing: they differ in where their picture starts, but share their program
  paint(name, page, lit, thing, tile) {
    const { maps, dress } = this, zone = this.zones[lit], find = (map) => (maps[`${map}_colour`] ? { colour: maps[`${map}_colour`], relief: maps[`${map}_relief`] } : dress.maps[map] ?? { colour: maps[map], relief: maps[map] });
    if (name === "lamp") return new THREE.ShaderMaterial({ defines: thing === "lamp_red" ? { ROUND: 1 } : {}, uniforms: { colour: { value: new THREE.Color() }, tile: { value: tile } }, vertexShader, fragmentShader: lampShader });
    if (name === "glass") return new THREE.ShaderMaterial({
      uniforms: { ...zone, ...(lit === "c" && { mirror: this.zones.a.mirror }), tile: { value: tile }, crackMap: { value: maps.glass }, broken: { value: thing === "cell_glass" ? 1 : 0 } }, vertexShader, fragmentShader: glassShader,
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    });
    const flat = FLAT[name], { map, tint, bump, shine, kind, wear, behind = 1 } = flat ?? THINGS[name], { colour: colourMap, relief } = find(map);
    const uniforms = { ...zone, tile: { value: tile }, colourMap: { value: colourMap }, reliefMap: { value: relief }, tint: { value: lit === "b" ? tint.clone().multiplyScalar(behind) : tint }, bump: { value: bump }, shine: { value: shine } };
    if (!flat) return new THREE.ShaderMaterial({ defines: kind ? { [kind]: 1 } : {}, uniforms: { ...uniforms, wearMap: { value: maps[wear ?? "wear"] } }, vertexShader, fragmentShader: thingShader });
    Object.assign(uniforms, { lightMap: (this.light ??= {})[page] ??= { value: null }, marksMap: { value: maps[`marks_${page}`] } });
    if (kind === "TILES") Object.assign(uniforms, { underMap: { value: maps.plaster } });
    return new THREE.ShaderMaterial({ defines: { FLAT: 1, [kind]: 1 }, uniforms, vertexShader, fragmentShader: flatShader });
  }

  // Behind the last door the model still has a wall and a grille across, from before there was a power room: out with it, one looks into the room now
  openEnd() {
    const x = new THREE.Vector3(), closes = (mesh, i) => mesh.localToWorld(x.fromBufferAttribute(mesh.geometry.attributes.position, i)).x > 19.7;
    for (const mesh of this.parts.b.children) {
      const { index } = mesh.geometry;
      if (!index || mesh === this.gaps || mesh === this.field) continue;
      const kept = [];
      for (let i = 0; i < index.count; i += 3) {
        const three = [0, 1, 2].map((k) => index.getX(i + k));
        if (!three.every((p) => closes(mesh, p))) kept.push(...three);
      }
      if (kept.length < index.count) mesh.geometry.setIndex(kept);
    }
    this.field.visible = false;
  }

  // What shines by itself: the gaps of the last door, the blue field behind it, and the air around the lamps
  addGlow() {
    const { b } = this.parts, add = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending };
    this.much = { value: 1 };
    this.time = { value: 0 };
    this.gaps = new THREE.Mesh(new THREE.PlaneGeometry(3.5, 3.1), new THREE.ShaderMaterial({ ...add, uniforms: { much: this.much }, vertexShader: plainVertex, fragmentShader: `varying vec2 at; varying vec3 vWorld; uniform float much; ${gapLight}
void main() {
  gl_FragColor = vec4(gapLight(vWorld.zy, 0.0) * much, 1.0);
${end}` }));
    this.gaps.rotation.y = -Math.PI / 2;
    this.gaps.position.set(17.355, 1.51, -9.6);
    this.field = new THREE.Mesh(new THREE.PlaneGeometry(2.3, 2.15), new THREE.ShaderMaterial({ uniforms: { much: this.much, time: this.time }, vertexShader: plainVertex, fragmentShader: `varying vec2 at; varying vec3 vWorld; uniform float much, time;
float bolt(float seed, float speed) { // a flash that wanders from left to right
  float x = at.x * 6.0 + seed, y = 0.5 + 0.2 * sin(x * 1.3 + time * speed) + 0.1 * sin(x * 3.7 - time * speed * 1.9 + seed) + 0.045 * sin(x * 11.0 + time * speed * 4.3) + 0.02 * sin(x * 29.0 - time * speed * 7.0);
  return 0.006 / (abs(at.y - y) + 0.004);
}
void main() {
  float side = smoothstep(0.0, 0.1, at.x) * smoothstep(1.0, 0.9, at.x) * smoothstep(0.0, 0.1, at.y) * smoothstep(1.0, 0.9, at.y);
  float bolts = bolt(0.0, 1.7) + 0.7 * bolt(4.0, -2.3) + 0.5 * bolt(9.0, 3.1);
  gl_FragColor = vec4((vec3(0.1, 0.42, 1.5) * (0.5 + 0.9 * side) + vec3(0.7, 1.1, 1.5) * bolts * side) * much * 1.7, 1.0);
${end}` }));
    this.field.rotation.y = -Math.PI / 2;
    this.field.position.set(19.975, 1.525, -9.6);
    b.add(this.gaps, this.field);
    this.openEnd();

    const spots = [["first", 4.9, 3.22, -9.6], ["tube", 10, 3.22, -9.7], ["far", 15, 3.22, -9.6], ["control", 12.5, 2.4, -13.1], ["red", 3.4, 2.72, -11.2]], air = new THREE.BufferGeometry();
    air.setAttribute("position", new THREE.Float32BufferAttribute(spots.flatMap(([, ...p]) => p), 3));
    air.setAttribute("color", (this.air = new THREE.Float32BufferAttribute(new Float32Array(spots.length * 3), 3)));
    air.setAttribute("wide", new THREE.Float32BufferAttribute([1.5, 1.5, 1.5, 1.1, 0.62], 1));
    this.spots = spots.map(([name]) => name);
    this.big = { value: 700 };
    this.halos = new THREE.Points(air, new THREE.ShaderMaterial({ ...add, uniforms: { big: this.big }, vertexShader: `attribute vec3 color; attribute float wide; uniform float big; varying vec3 shines; varying float most;
void main() { vec4 eye = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * eye; gl_PointSize = min(900.0, 2.0 * big * wide / max(0.6, -eye.z)); shines = color * smoothstep(0.2, 1.6, -eye.z); }`,
      fragmentShader: `varying vec3 shines; void main() { float g = max(0.0, 1.0 - 2.0 * length(gl_PointCoord - 0.5)); gl_FragColor = vec4(shines * g * g * (0.3 + 0.7 * g), 1.0);
${end}` }));
    this.halos.frustumCulled = false;
    this.halos.renderOrder = 7;
    this.group.add(this.halos);
  }

  // Bring everything to the graphics card in small bites, so that the game does not stop: one picture at a time, programs in the background
  async warmUp(scene, camera) {
    const { renderer, maps } = this, pause = (ms = 30) => new Promise((done) => setTimeout(done, ms));
    for (const page of Object.keys(this.light)) (this.light[page].value = this.gather(maps[`light_${page}`])), await pause();
    for (const [name, map] of Object.entries(maps)) if (!name.startsWith("light_")) renderer.initTexture(map), await pause();
    const half = renderer.extensions.has("EXT_color_buffer_half_float") || renderer.extensions.has("EXT_color_buffer_float");
    this.eyes = Object.fromEntries(["a", "b"].map((letter) => {
      const eye = new THREE.CubeCamera(0.05, 40, new THREE.WebGLCubeRenderTarget(128, { type: half ? THREE.HalfFloatType : THREE.UnsignedByteType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }));
      eye.coordinateSystem = renderer.coordinateSystem;
      eye.updateCoordinateSystem();
      eye.position.copy(this.zones[letter].mirrorAt.value);
      eye.updateMatrixWorld(true);
      return [letter, eye];
    }));
    const all = new THREE.Group().add(this.group, this.steel, this.lockdown, ...Object.values(this.pieces).filter((o) => ![this.steel, this.lockdown].includes(o.parent)));
    renderer.setRenderTarget(this.eyes.a.renderTarget, 0); // a picture for the mirror needs programs of its own: without the tones of the screen
    const small = renderer.compileAsync(all, camera, scene);
    renderer.setRenderTarget(null);
    await small;
    await renderer.compileAsync(all, camera, scene);
    all.remove(...all.children);
  }

  // The four lights come as four quarters of one grey picture and become the four colours of one small picture
  gather(map) {
    const { renderer } = this, size = map.image.width / 2, target = new THREE.WebGLRenderTarget(size, size, { depthBuffer: false }), was = renderer.getRenderTarget();
    const sheet = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, toneMapped: false, uniforms: { map: { value: map } }, vertexShader: "varying vec2 at; void main() { at = uv * 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }", fragmentShader: "varying vec2 at; uniform sampler2D map; void main() { gl_FragColor = vec4(texture2D(map, at).g, texture2D(map, at + vec2(0.5, 0.0)).g, texture2D(map, at + vec2(0.0, 0.5)).g, texture2D(map, at + 0.5).g); }" }));
    sheet.frustumCulled = false;
    renderer.setRenderTarget(target);
    renderer.render(sheet, new THREE.Camera());
    renderer.setRenderTarget(was);
    sheet.geometry.dispose(), sheet.material.dispose(), map.dispose();
    return target.texture;
  }

  // The water and the wet floor mirror a small picture of their zone. Six sides, one of them in each picture of the game
  mirrorAgain(letter) { this.waiting = [...this.waiting.filter(([one]) => one !== letter), ...[0, 1, 2, 3, 4, 5].map((side) => [letter, side])]; }

  mirrorOne(group, hide) {
    if (!this.waiting.length) return;
    const [letter, side] = this.waiting.shift(), { renderer } = this, zone = this.zones[letter];
    const { renderTarget: target } = this.eyes[letter], was = renderer.getRenderTarget(), hidden = [...hide, this.halos, this.gaps, ...Object.values(this.parts).flatMap((part) => part.children.filter((o) => o.name.startsWith("lamp_") || o.name.endsWith("glass")))], seen = hidden.map((o) => o.visible), sides = [group, ...Object.values(this.parts), this.pieces.steel_gate, this.pieces.steel_gate_b], shown = sides.map((o) => o.visible);
    hidden.forEach((o) => (o.visible = false)); // the lamps are mirrored one by one in the program of the floor, sharper than here
    group.visible = this.pieces.steel_gate.visible = this.pieces.steel_gate_b.visible = true;
    for (const [name, part] of Object.entries(this.parts)) part.visible = name === letter || name === "c";
    zone.mirror.value = this.dress.nothing;
    target.texture.mipmapsAutoUpdate = side === 5;
    renderer.setRenderTarget(target, side);
    renderer.render(group, this.eyes[letter].children[side]);
    renderer.setRenderTarget(was);
    hidden.forEach((o, i) => (o.visible = seen[i]));
    sides.forEach((o, i) => (o.visible = shown[i]));
    if (side === 5) zone.ready = target.texture;
    if (zone.ready) zone.mirror.value = zone.ready;
  }

  // now: { control, first, red, tube, far, blue: colours as bright as they are at this moment, open: how far the steel gate is up (0 to 1), broken, blink: the blue light in the gaps, time }
  show(now) {
    const { zones: { a, b, c }, lamps } = this, set = (list, ...colours) => colours.forEach((one, i) => list.value[i].copy(one));
    set(a.lamps, now.control, now.first, now.red, now.tube);
    a.also.value.copy(now.far).multiplyScalar(now.open);
    set(b.lamps, now.far, now.blue, now.blue, now.tube);
    b.lamps.value[1].multiplyScalar(now.broken ? 0 : 0.42); // the gaps shine more than what they light
    b.lamps.value[2].multiplyScalar(now.broken ? 1 : 0);
    b.lamps.value[3].multiplyScalar(now.open);
    set(c.lamps, now.control, now.first, now.far, now.tube);
    b.gaps.value = now.broken ? 0 : now.blink;
    this.gaps.visible = !now.broken;
    this.much.value = now.blink;
    this.time.value = now.time;
    for (const [name, one] of Object.entries({ alarm: now.first, flicker: now.tube, far: now.far, control: now.control, red: now.red })) lamps[name].copy(one).multiplyScalar(4.2);
    lamps.red.setRGB(now.red.r * 4.5, now.red.r * 0.07, now.red.r * 0.04); // redder than its light, or it looks orange on the screen
    this.spots.forEach((name, i) => this.air.setXYZ(i, ...now[name].toArray().map((n) => n * 0.06)));
    this.air.needsUpdate = true;
    this.big.value = 0.866 * this.renderer.domElement.height;
  }

  // Behind the shut steel gate nothing has to be drawn, and nothing in front of it when one stands behind it
  cull(camera, open) {
    const { x, z } = camera.position, side = z < -11.45;
    // From the first room one looks in through the broken wall. Past its edge (2.1, -7.5) this is how far along the left wall one can see
    const seen = z > -7.4 ? 2.1 + (3.9 * (2.1 - x)) / (z + 7.5) : 99, { steel_gate: front, steel_gate_b: back } = this.pieces;
    this.parts.a.visible = open || side || x < 12.7;
    this.parts.b.visible = (open && seen > 12.4) || side || x > 12.4;
    this.parts.c.visible = seen > 9.3;
    front.visible = seen > 12.3;
    back.visible = this.parts.b.visible;
  }
}
