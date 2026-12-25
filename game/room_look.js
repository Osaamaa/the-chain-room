// What the chain room looks like. The game walks into the grey boxes of models/chain_room.glb, the eye sees this.
// All light was worked out in Blender (scripts/21 to 24), so a phone only looks it up: three brightnesses per place
// (lamp, sky, way out), and this file gives them their colours. That is why the lamp can flicker for free.
import * as THREE from "three";
import { loadModel } from "./models.js";

const FOLDER = new URL("../models/chain_room_look/", import.meta.url).href;
export const LIGHT = {
  lamp: new THREE.Color(1, 0.49, 0.18).multiplyScalar(5.5),
  sky: new THREE.Color(0.46, 0.7, 1).multiplyScalar(10),
  exit: new THREE.Color(0.82, 0.92, 1).multiplyScalar(4.8),
  rest: new THREE.Color(0.035, 0.045, 0.055), // what is left in the darkest corner, so the player can still see
};
const MATERIALS = {
  concrete: { shine: 0.04, bump: 1.3 },
  floor: { shine: 0.04, bump: 1.2 },
  iron: { shine: 0.22, bump: 1 },
  rust: { shine: 0.12, bump: 1 },
  wood: { shine: 0.04, bump: 1 },
};
const TINT = { barrel: new THREE.Color(1.9, 0.45, 0.38), platform: new THREE.Color(1.3, 0.8, 0.54), crate: new THREE.Color(1.6, 1.45, 1.25) };

const vertexShader = /* glsl */ `
attribute vec4 color;
#ifdef FLAT
attribute vec2 uv1;
varying vec2 vPlace;
#endif
uniform vec4 tile;
varying vec2 vTile;
varying vec3 vWorld, vLooks;
varying vec4 vLight;
void main() {
  vTile = uv * tile.zw + tile.xy;
  #ifdef FLAT
  vPlace = uv1;
  #endif
  vLight = color;
  vec4 world = modelMatrix * vec4(position, 1.0);
  vWorld = world.xyz;
  vLooks = mat3(modelMatrix) * normal;
  gl_Position = projectionMatrix * viewMatrix * world;
}`;

const fragmentShader = /* glsl */ `
uniform sampler2D colourMap, reliefMap;
#ifdef FLAT
uniform sampler2D lightMap, marksMap;
varying vec2 vPlace;
#endif
uniform samplerCube mirror;
uniform vec3 flashAt, flashColour; // the light of a transformation (change.js)
uniform vec2 wave;
uniform vec3 tint, top, lampAt, skyAt, exitAt, moonWay, lampColour, skyColour, exitColour, restColour, roomLow, roomHigh, mirrorAt, haze;
uniform float shine, bump;
varying vec2 vTile;
varying vec3 vWorld, vLooks;
varying vec4 vLight;

// The light in the picture was worked out for a smooth surface. This makes the side of a bump that faces the light brighter.
float turned(vec3 n, vec3 smoothN, vec3 to) { return (max(dot(n, to), 0.0) + 0.25) / (max(dot(smoothN, to), 0.0) + 0.25); }
float sharpness(float rough) { float r = rough * rough; return min(2.0 / (r * r + 0.002), 400.0); }
vec3 glint(vec3 n, vec3 v, vec3 to, float power, vec3 light) {
  vec3 h = normalize(v + to);
  float e = 1.0 - max(dot(v, h), 0.0), ee = e * e;
  return light * ((shine + (1.0 - shine) * ee * ee * e) * (power + 2.0) * 0.125 * pow(max(dot(n, h), 0.0), power));
}

void main() {
  vec3 v = normalize(cameraPosition - vWorld), smoothN = normalize(vLooks);
  vec3 colour = texture2D(colourMap, vTile).rgb * tint, relief = texture2D(reliefMap, vTile).rgb;
  float rough = relief.b, wet = 0.0;
  #ifdef FLAT
  vec3 light = texture2D(lightMap, vPlace).rgb, marks = texture2D(marksMap, vPlace).rgb;
  colour *= vLight.r * 1.5 * marks.r * 1.25;
  colour = mix(colour, dot(colour, vec3(0.45)) * vec3(1.35, 0.55, 0.24), marks.b);
  wet = marks.g;
  colour *= 1.0 - 0.5 * min(wet * 1.5, 1.0);
  rough = mix(rough, 0.05, smoothstep(0.15, 0.95, wet));
  #else
  vec3 light = vLight.rgb;
  #endif
  light = light * light * light * top;

  vec3 dpx = dFdx(vWorld), dpy = dFdy(vWorld);
  vec2 dux = dFdx(vTile), duy = dFdy(vTile);
  vec3 a = cross(dpy, smoothN), b = cross(smoothN, dpx);
  vec3 t = a * dux.x + b * duy.x, s = a * dux.y + b * duy.y;
  vec2 slope = (relief.rg * 2.0 - 1.0) * bump * (1.0 - smoothstep(0.55, 0.95, wet));
  vec3 n = normalize((t * slope.x + s * slope.y) * inversesqrt(max(max(dot(t, t), dot(s, s)), 1e-12)) + smoothN);

  vec3 toLamp = normalize(lampAt - vWorld), toSky = normalize(normalize(skyAt - vWorld) + moonWay);
  vec3 lamp = lampColour * light.x, sky = skyColour * light.y;
  float soft = sharpness(max(rough, 0.35));
  vec3 lit = lamp * turned(n, smoothN, toLamp) + sky * turned(n, smoothN, toSky) + restColour;
  vec3 shining = glint(n, v, toLamp, sharpness(rough), lamp) + glint(n, v, toSky, soft, sky);
  if (exitColour.g > 0.0) { // nothing to work out before the wall is down
    vec3 toExit = normalize(exitAt - vWorld), way = exitColour * light.z;
    lit += way * turned(n, smoothN, toExit);
    shining += glint(n, v, toExit, soft, way);
  }
  if (flashColour.r > 0.0) {
    vec3 toFlash = flashAt - vWorld;
    float far = length(toFlash);
    toFlash /= far;
    float ring = (far - wave.x) * 2.4;
    vec3 flash = flashColour * (1.0 + wave.y * exp(-ring * ring)) / (1.0 + far * far);
    lit += flash * (0.12 + 0.88 * max(dot(n, toFlash), 0.0));
    shining += glint(n, v, toFlash, soft, flash);
  }
  colour = colour * lit + shining;

  #ifdef FLAT
  if (wet > 0.2) { // water shows the room: one small picture of all sides, corrected for where we stand
    vec3 r = reflect(-v, n);
    vec3 far = max((roomHigh - vWorld) / r, (roomLow - vWorld) / r);
    vec3 hit = vWorld + r * min(min(far.x, far.y), far.z) - mirrorAt;
    float edge = 0.03 + 0.97 * pow(1.0 - max(dot(n, v), 0.0), 5.0);
    colour += textureLod(mirror, hit, rough * 7.0).rgb * max(edge, shine) * smoothstep(0.2, 1.0, wet) * 1.6;
  }
  #endif
  colour = mix(haze, colour, exp(-0.022 * distance(cameraPosition, vWorld)));
  gl_FragColor = vec4(colour, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

// A soft light that adds to what is behind it: the glow around the lamp and the beams under the grate
function beamMaterial(fragment, uniforms = {}) {
  return new THREE.ShaderMaterial({
    uniforms,
    vertexShader: `varying vec2 at; varying float facing; void main() { at = uv; vec4 p = modelViewMatrix * vec4(position, 1.0); facing = abs(dot(normalize(normalMatrix * normal), normalize(p.xyz))); gl_Position = projectionMatrix * p; }`,
    fragmentShader: `varying vec2 at; varying float facing; uniform vec3 colour; void main() { ${fragment} }`,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });
}

export class RoomLook {
  static async load(loader, renderer) {
    const pictures = new THREE.TextureLoader();
    const picture = async (name, isColour) => {
      const map = await pictures.loadAsync(`${FOLDER}${name}.webp`);
      map.colorSpace = isColour ? THREE.SRGBColorSpace : THREE.NoColorSpace;
      if (name !== "marks") (map.wrapS = map.wrapT = THREE.RepeatWrapping), (map.anisotropy = Math.min(4, renderer.capabilities.getMaxAnisotropy()));
      return map;
    };
    // The three lights come as three grey pictures and share one texture: red lamp, green sky, blue way out
    const lights = async () => {
      const greys = await Promise.all(["lamp", "sky", "exit"].map((name) => new THREE.ImageLoader().loadAsync(`${FOLDER}light_${name}.webp`)));
      const { width, height } = greys[0], pen = Object.assign(document.createElement("canvas"), { width, height }).getContext("2d", { willReadFrequently: true });
      const all = new Uint8Array(width * height * 4);
      pen.setTransform(1, 0, 0, -1, 0, height); // data textures start at the bottom row
      greys.forEach((grey, channel) => {
        pen.drawImage(grey, 0, 0);
        const { data } = pen.getImageData(0, 0, width, height);
        for (let i = 0; i < data.length; i += 4) all[i + channel] = data[i + 1];
      });
      const map = new THREE.DataTexture(all, width, height);
      map.minFilter = map.magFilter = THREE.LinearFilter;
      map.needsUpdate = true;
      return map;
    };
    const names = Object.keys(MATERIALS);
    const [file, light, marks, ...rest] = await Promise.all([loadModel(loader, `${FOLDER}room.glb`), lights(), picture("marks"), ...names.flatMap((name) => [picture(`${name}_colour`, true), picture(`${name}_relief`)])]);
    const maps = Object.fromEntries(names.map((name, i) => [name, { colour: rest[2 * i], relief: rest[2 * i + 1] }]));
    return new RoomLook(renderer, file.scene, light, marks, maps);
  }

  constructor(renderer, scene, light, marks, maps) {
    Object.assign(this, { renderer, scene, maps, open: 0, opening: false, time: 0, lit: 1 });
    const { top, lamp_at: lamp, moon_way: moon } = scene.userData;
    this.lampAt = new THREE.Vector3(lamp[0], lamp[2], -lamp[1]);
    this.skyAt = new THREE.Vector3(-0.1, 5.4, -1.68);
    this.exitAt = new THREE.Vector3(-0.5, 3.9, -9.6);
    this.moonWay = new THREE.Vector3(-moon[0], -moon[2], moon[1]).normalize(); // towards the moon
    const nothing = new THREE.CubeTexture(Array(6).fill(document.createElement("canvas")).map((c) => ((c.width = c.height = 1), c)));
    nothing.needsUpdate = true;
    this.nothing = nothing;
    this.shared = {
      lightMap: { value: light }, marksMap: { value: marks }, mirror: { value: nothing },
      top: { value: new THREE.Vector3(top.lamp, top.sky, top.exit) },
      lampAt: { value: this.lampAt }, skyAt: { value: this.skyAt }, exitAt: { value: this.exitAt }, moonWay: { value: this.moonWay },
      lampColour: { value: LIGHT.lamp.clone() }, skyColour: { value: LIGHT.sky }, exitColour: { value: new THREE.Color(0, 0, 0) }, restColour: { value: LIGHT.rest },
      roomLow: { value: new THREE.Vector3(-5.5, 0, -7.5) }, roomHigh: { value: new THREE.Vector3(5.5, 5, 7.5) }, mirrorAt: { value: new THREE.Vector3(0.2, 1.5, 3) },
      haze: { value: new THREE.Color(0.012, 0.017, 0.024) },
      flashAt: { value: new THREE.Vector3() }, flashColour: { value: new THREE.Color(0, 0, 0) }, wave: { value: new THREE.Vector2() },
    };
    this.meshes = {};
    scene.traverse((o) => o.isMesh && (this.meshes[o.name] = o));
    for (const [name, mesh] of Object.entries(this.meshes)) {
      if (name === "lamp_glass") {
        mesh.material = this.glass = new THREE.MeshBasicMaterial({ color: new THREE.Color(9, 5, 2) });
        continue;
      }
      const { material, light: kind, tile_low: low, tile_size: size } = mesh.userData;
      mesh.material = new THREE.ShaderMaterial({
        name,
        defines: kind === "atlas" ? { FLAT: 1 } : {},
        uniforms: { ...this.shared, colourMap: { value: maps[material].colour }, reliefMap: { value: maps[material].relief }, tint: { value: TINT[name.replace(/_\d+$/, "")] ?? new THREE.Color(1, 1, 1) }, tile: { value: new THREE.Vector4(...low, ...size) }, shine: { value: MATERIALS[material].shine }, bump: { value: MATERIALS[material].bump } },
        vertexShader,
        fragmentShader,
      });
      // Small things first: what they cover of the walls and the floor need not be worked out
      mesh.renderOrder = { cracked_wall: 1, platform: 1, ground: 2, shell: 3 }[name] ?? 0;
      mesh.matrixAutoUpdate = false;
      mesh.updateMatrix();
    }
    this.addSky();
    this.debris = {};
    for (const name of ["concrete", "wood"]) this.debris[name] = new THREE.MeshLambertMaterial({ map: maps[name].colour, color: name === "concrete" ? new THREE.Color(0.75, 0.95, 1.15) : TINT.crate });
  }

  addSky() {
    const sky = new THREE.Mesh(new THREE.PlaneGeometry(4.6, 5.4, 10, 12), new THREE.MeshBasicMaterial({ vertexColors: true }));
    const colours = [];
    for (let i = 0; i < sky.geometry.attributes.position.count; i++) {
      const x = sky.geometry.attributes.position.getX(i), y = sky.geometry.attributes.position.getY(i);
      const cloud = 0.75 + 0.3 * Math.sin(x * 2.1 + 1.3 * Math.sin(y * 1.7)) * Math.sin(y * 2.7 + x);
      colours.push(0.13 * cloud, 0.27 * cloud, 0.5 * cloud);
    }
    sky.geometry.setAttribute("color", new THREE.Float32BufferAttribute(colours, 3));
    sky.rotation.x = Math.PI / 2;
    sky.position.set(-0.1, 5.88, -1.685);
    this.scene.add(sky);

    this.hatch = new THREE.Mesh(new THREE.PlaneGeometry(1.3, 0.95), new THREE.MeshBasicMaterial({ color: 0 }));
    this.hatch.rotation.x = Math.PI / 2;
    this.hatch.position.set(-0.5, 4.19, -10.25);
    this.scene.add(this.hatch);

    // Dust in the moonlight: three slanted sheets, each fading towards its edges, its foot and when seen from the side
    const beam = beamMaterial(`float strips = 0.55 + 0.45 * sin(at.x * 31.0 + sin(at.x * 11.0) * 2.0); gl_FragColor = vec4(colour * strips * smoothstep(0.0, 0.25, at.x) * smoothstep(1.0, 0.75, at.x) * pow(at.y, 1.5) * smoothstep(0.15, 0.8, facing), 1.0);`, { colour: { value: LIGHT.sky.clone().multiplyScalar(0.0055) } });
    this.beams = new THREE.Group();
    const tall = 4.6, lean = this.moonWay;
    for (const z of [-3.9, -2.4, -0.9]) {
      const sheet = new THREE.PlaneGeometry(4, tall);
      const p = sheet.attributes.position;
      for (let i = 0; i < p.count; i++) {
        const down = tall / 2 - p.getY(i);
        p.setX(i, p.getX(i) * (1 + down * 0.05) - (lean.x / lean.y) * down * 0.6);
        p.setZ(i, -(lean.z / lean.y) * down * 0.6);
      }
      sheet.computeVertexNormals();
      const mesh = new THREE.Mesh(sheet, beam);
      mesh.position.set(-0.1, 5 - tall / 2, z);
      this.beams.add(mesh);
    }
    this.scene.add(this.beams);

    this.halo = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 2.6), beamMaterial(`float r = length(at - 0.5) * 2.0; float g = max(0.0, 1.0 - r); gl_FragColor = vec4(colour * (g * g * g * 0.35 + 0.9 * pow(g, 12.0)), 1.0);`, { colour: { value: new THREE.Color(1, 0.5, 0.18) } }));
    this.halo.position.copy(this.lampAt).x += 0.1;
    this.scene.add(this.halo);
  }

  // Lights for everything that moves, as strong as the light in the pictures at the same place
  addLights(scene) {
    const strong = Math.PI;
    const point = (colour, power, at) => {
      const light = new THREE.PointLight(colour, power * strong, 0, 2);
      light.position.copy(at);
      scene.add(light);
      return light;
    };
    this.lampLight = point(LIGHT.lamp, 2.5, this.lampAt);
    // The sky shines straight down through the grate, so it gets weak quickly towards the walls
    this.skyLight = new THREE.SpotLight(LIGHT.sky, 4.6 * strong, 0, 1.3, 1, 2);
    this.skyLight.position.copy(this.skyAt);
    this.skyLight.target.position.copy(this.skyAt).y = 0;
    scene.add(this.skyLight, this.skyLight.target);
    this.exitLight = point(LIGHT.exit, 0, this.exitAt);
    this.moonLight = new THREE.DirectionalLight(LIGHT.sky, 0);
    this.moonLight.position.copy(this.moonWay);
    scene.add(this.moonLight, new THREE.HemisphereLight(new THREE.Color(0.17, 0.21, 0.27), new THREE.Color(0.15, 0.13, 0.115), strong));
  }

  // For chains and other small things that move: the light of a change falls on them too
  moving(material) {
    const { flashAt, flashColour } = this.shared;
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, { flashAt, flashColour });
      shader.vertexShader = shader.vertexShader.replace("void main() {", "varying vec3 vStands;\nvoid main() {").replace("#include <project_vertex>", `#include <project_vertex>
vec4 stands = vec4(transformed, 1.0);
#ifdef USE_INSTANCING
stands = instanceMatrix * stands;
#endif
vStands = (modelMatrix * stands).xyz;`);
      shader.fragmentShader = shader.fragmentShader.replace("void main() {", "varying vec3 vStands;\nuniform vec3 flashAt, flashColour;\nvoid main() {").replace("#include <emissivemap_fragment>", `#include <emissivemap_fragment>
if (flashColour.r > 0.0) { vec3 off = flashAt - vStands; totalEmissiveRadiance += diffuseColor.rgb * flashColour * 0.55 / (1.0 + dot(off, off)); }`);
    };
    return material;
  }

  // One small picture of the room from the middle, for the water to show
  mirrorRoom(scene, hide = []) {
    const half = this.renderer.extensions.has("EXT_color_buffer_half_float") || this.renderer.extensions.has("EXT_color_buffer_float");
    this.target ??= new THREE.WebGLCubeRenderTarget(128, { type: half ? THREE.HalfFloatType : THREE.UnsignedByteType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    const eye = new THREE.CubeCamera(0.05, 40, this.target);
    eye.position.copy(this.shared.mirrorAt.value);
    const was = hide.map((o) => o.visible);
    hide.forEach((o) => (o.visible = false));
    this.beams.visible = false;
    this.shared.mirror.value = this.nothing;
    eye.update(this.renderer, scene);
    this.shared.mirror.value = this.target.texture;
    this.beams.visible = true;
    hide.forEach((o, i) => (o.visible = was[i]));
  }

  update(dt, camera, player, calm) {
    this.time += dt;
    // An old lamp: steady, with a short dip now and then
    const t = this.time, dip = calm ? 0 : Math.max(0, Math.sin(t * 0.9) * Math.sin(t * 0.37 + 1) - 0.86) * 5 * (0.5 + 0.5 * Math.sin(t * 47));
    const lit = 1 - Math.min(0.6, dip) + (calm ? 0 : 0.02 * Math.sin(t * 13));
    this.shared.lampColour.value.copy(LIGHT.lamp).multiplyScalar(lit);
    this.glass.color.setRGB(9 * lit, 5 * lit, 2 * lit);
    this.halo.material.uniforms.colour.value.setRGB(lit, 0.5 * lit, 0.18 * lit);
    this.halo.quaternion.copy(camera.quaternion);
    this.lit = lit;
    this.lampLight.intensity = 2.5 * Math.PI * lit;
    if (this.opening && this.open < 1) {
      this.open = Math.min(1, this.open + dt * 1.6);
      this.shared.exitColour.value.copy(LIGHT.exit).multiplyScalar(this.open);
      this.exitLight.intensity = 4.5 * Math.PI * this.open;
      this.hatch.material.color.setRGB(3.4 * this.open, 3.8 * this.open, 4.2 * this.open);
    }
    // Is the body inside the patch of moonlight? Follow the light from the chest back up to the grate
    const up = (5.1 - player.y - 1.2) / this.moonWay.y, x = player.x + this.moonWay.x * up, z = player.z + this.moonWay.z * up;
    const inside = (value, low, high) => THREE.MathUtils.smoothstep(value, low - 0.3, low + 0.3) * (1 - THREE.MathUtils.smoothstep(value, high - 0.3, high + 0.3));
    this.moonLight.intensity = 0.5 * inside(x, -2.3, 2.1) * inside(z, -4.27, 0.9);
  }

  // Take a breakable thing apart into the pieces it was built from. Returns them, ready to fly.
  shatter(name, from) {
    const mesh = this.meshes[name], { geometry, position, scale } = mesh;
    mesh.visible = false;
    if (name === "cracked_wall") this.opening = true;
    const { material, tile_low: low, tile_size: size } = mesh.userData;
    const map = this.maps[material].colour.clone();
    map.repeat.fromArray(size);
    map.offset.fromArray(low);
    const paint = this.debris[material].clone();
    paint.map = map;
    const index = geometry.index.array, which = geometry.attributes.color, points = geometry.attributes.position;
    const pieces = [], point = new THREE.Vector3(), box = new THREE.Box3();
    for (let start = 0; start < index.length; ) {
      const id = Math.round(which.getW(index[start]) * 255);
      let end = start;
      box.makeEmpty();
      for (; end < index.length && Math.round(which.getW(index[end]) * 255) === id; end++) box.expandByPoint(point.fromBufferAttribute(points, index[end]).multiply(scale).add(position));
      if (id > 0) {
        const part = new THREE.BufferGeometry();
        for (const key of ["position", "normal", "uv"]) part.setAttribute(key, geometry.attributes[key]);
        part.setIndex(new THREE.BufferAttribute(index.slice(start, end), 1));
        part.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 2);
        const piece = new THREE.Group(), centre = box.getCenter(new THREE.Vector3()), wide = box.getSize(new THREE.Vector3());
        const shape = new THREE.Mesh(part, paint);
        shape.scale.copy(scale);
        shape.position.copy(position).sub(centre);
        shape.frustumCulled = false;
        piece.add(shape);
        piece.position.copy(centre);
        const away = centre.clone().sub(from), near = 1 / (0.6 + away.length());
        const speed = away.setY(0).normalize().multiplyScalar(1 + 3.5 * near + Math.random()).setY(0.5 + 2.2 * near + Math.random());
        pieces.push({ piece, speed, spin: new THREE.Vector3().randomDirection().multiplyScalar(1 + 5 * near), life: 2.4 + Math.random() * 0.8, rest: Math.min(wide.x, wide.y, wide.z) / 2 });
      }
      start = end;
    }
    return pieces;
  }
}
