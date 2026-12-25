// The change from one body to the other: he pushes the dial, light runs from the watch over his body, a flash, and the other
// body stands there and cools down. main.js says when and swaps the bodies, this file keeps the time and draws the light.
// It costs nothing while nobody changes: everything is switched off by one number.
import * as THREE from "three";

const ORANGE = new THREE.Color(1, 0.25, 0.025); // the dial of the watch, a little redder: bright light turns it yellow on the screen
const LONG = { // seconds. swap: when the bodies change places. free: how long after that he can move again
  first: { swap: 2.4, free: 0.7 }, // a monster is pulled into the watch
  haddad: { swap: 0.92, free: 0.5 },
  hero: { swap: 0.45, free: 0.55 },
};
LONG.saeq = LONG.haddad;
LONG.watch = LONG.first; // he stays who he is, only the monster goes
const BIG = ["hero", "saeq", "haddad"]; // from small to big
const FADE = 1.1; // seconds until the last light is gone
const smooth = (t) => (t = Math.max(0, Math.min(1, t))) * t * (3 - 2 * t);

// The glow of a body: it starts at one place and spreads from there. Every material of the body shares the same numbers.
export class Glow {
  constructor() {
    this.uniforms = { glowFrom: { value: new THREE.Vector3() }, glowReach: { value: 0 }, glowHeat: { value: new THREE.Color(0, 0, 0) } };
  }

  // Lets a material of three.js glow, whatever else it does
  wear(material) {
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, this.uniforms);
      shader.vertexShader = shader.vertexShader
        .replace("void main() {", "varying vec3 vGlowAt;\nvoid main() {")
        .replace("#include <project_vertex>", "#include <project_vertex>\nvGlowAt = (modelMatrix * vec4(transformed, 1.0)).xyz;");
      shader.fragmentShader = shader.fragmentShader
        .replace("void main() {", "varying vec3 vGlowAt;\nuniform vec3 glowFrom, glowHeat;\nuniform float glowReach;\nvoid main() {")
        .replace("#include <emissivemap_fragment>", `#include <emissivemap_fragment>
if (glowHeat.r > 0.0) {
  float far = distance(vGlowAt, glowFrom);
  float rim = 1.0 - abs(dot(normalize(vViewPosition), normal));
  float edge = smoothstep(glowReach - 0.26, glowReach - 0.08, far); // the front of the light is the brightest
  totalEmissiveRadiance += glowHeat * (1.0 - smoothstep(glowReach - 0.12, glowReach, far)) * (0.06 + 1.5 * rim * rim + 1.6 * edge + 0.07 * glowHeat.r * glowHeat.r);
}`);
    };
    return material;
  }

  set(from, reach, heat) {
    this.uniforms.glowFrom.value.copy(from);
    this.uniforms.glowReach.value = reach;
    this.uniforms.glowHeat.value.copy(ORANGE).multiplyScalar(heat);
  }
}

const additive = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending };

export class Change {
  constructor(scene, dress, renderer, calm, sound) {
    Object.assign(this, { dress, renderer, calm, sound, heard: true, on: false, time: FADE + 9, swap: 0, free: 0, view: 0, scale: 1, first: false, swapped: true, presses: true, grows: true });
    this.at = new THREE.Vector3(); // where the light comes from
    this.source = new THREE.Vector3(); // where the sparks come from
    this.halo = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({
      ...additive,
      depthTest: false, // like a glare in the eye, it also covers what stands in front of it
      uniforms: { colour: { value: new THREE.Color() } },
      vertexShader: "varying vec2 at; void main() { at = uv - 0.5; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
      fragmentShader: "varying vec2 at; uniform vec3 colour; void main() { float g = max(0.0, 1.0 - 2.0 * length(at)); gl_FragColor = vec4(colour * (0.55 * g * g * g + 1.2 * pow(g, 9.0)), 1.0); }",
    }));
    this.halo.renderOrder = 11;

    // Sparks: the graphics card moves them, so here they are only a list of directions
    const count = 90, way = new THREE.Vector3(), ways = [], own = [];
    for (let i = 0; i < count; i++) ways.push(...way.randomDirection().multiplyScalar(0.45 + 0.55 * Math.random()).toArray()), own.push(Math.random());
    const dots = new THREE.BufferGeometry();
    dots.setAttribute("position", new THREE.Float32BufferAttribute(ways, 3));
    dots.setAttribute("own", new THREE.Float32BufferAttribute(own, 1));
    this.sparks = new THREE.Points(dots, new THREE.ShaderMaterial({
      ...additive,
      uniforms: { from: { value: this.source }, to: { value: this.at }, spread: { value: 1 }, gather: { value: 0 }, burst: { value: -1 }, big: { value: 1 }, colour: { value: ORANGE.clone().multiplyScalar(2.2) } },
      vertexShader: `attribute float own; uniform vec3 from, to; uniform float spread, gather, burst, big; varying float lit;
void main() {
  vec3 p;
  if (burst < 0.0) { // drawn into the watch, one after the other
    float k = clamp(gather * 1.7 - own * 0.7, 0.0, 1.0);
    p = mix(from + position * spread * vec3(1.0, 1.3, 1.0), to, k * k);
    p += cross(normalize(to - p + 0.001), position) * 0.5 * sin(3.1416 * k);
    lit = smoothstep(0.0, 0.25, k) * (1.0 - step(0.999, k));
  } else { // thrown out by the flash, then falling
    p = to + position * (4.5 + 3.0 * own) * (1.0 - exp(-3.2 * burst)) / 3.2;
    p.y = max(0.03, p.y - 2.2 * burst * burst);
    lit = pow(max(0.0, 1.0 - burst / (0.45 + 0.6 * own)), 1.5);
  }
  vec4 eye = modelViewMatrix * vec4(p, 1.0);
  gl_Position = projectionMatrix * eye;
  gl_PointSize = lit > 0.0 ? big * (0.6 + own) * min(0.6, 1.0 / max(0.3, -eye.z)) : 0.0; // not too big right in front of the eye
}`,
      fragmentShader: "uniform vec3 colour; varying float lit; void main() { float g = max(0.0, 1.0 - 2.0 * length(gl_PointCoord - 0.5)); gl_FragColor = vec4(colour * lit * (g + 2.0 * g * g * g * g), 1.0); }",
    }));
    this.sparks.frustumCulled = false;
    this.sparks.renderOrder = 10;
    this.halo.visible = this.sparks.visible = false;
    scene.add(this.halo, this.sparks);
  }

  // Seconds since the bodies changed places, less than 0 before
  get since() { return this.time - this.swap; }
  get live() { return this.on || this.since < FADE; }

  // to: the form he gets, or "watch": he stays the hero. first: the monster still stands in the room and goes into the watch
  // from: who he is now. Only the hero pushes the dial: out of a monster the light starts in the chest, and it is quicker
  start(to, first, pressAt, from = "hero") {
    const { swap, free } = LONG[first ? "first" : from === "hero" ? to : "hero"];
    Object.assign(this, { on: true, swapped: false, heard: false, time: 0, to, first, swap, free, presses: from === "hero", grows: BIG.indexOf(to) > BIG.indexOf(from), pressAt: from === "hero" ? pressAt : 0 });
  }

  stop() {
    if (this.live) this.sound.hush();
    Object.assign(this, { on: false, swapped: true, heard: true, time: this.swap + FADE + 9, view: 0, scale: 1 });
  }

  // 0 when the light starts to run, 1 when the bodies change places
  get charge() { return Math.max(0, Math.min(1, (this.time - this.pressAt) / (this.swap - this.pressAt))); }

  // Moves the clock on. swapBodies() is called once, at the brightest moment
  update(dt, swapBodies) {
    if (!this.live) return;
    this.time += dt;
    if (!this.heard && this.time >= this.pressAt) {
      this.heard = true;
      this.sound.start(this.to, this.swap - this.time);
    }
    if (!this.swapped && this.since >= 0) {
      this.swapped = true;
      this.sound.flash(this.to);
      swapBodies();
    }
    if (this.on && this.since > this.free) this.on = false;
    const s = this.since, c = this.charge;
    // The camera goes to the watch and back
    const { grows, presses } = this, near = presses ? 0.5 : 0.8;
    this.view = this.calm.matches ? 0 : (presses ? 1 : 0.6) * smooth(Math.min(this.time, this.swap) / near) * (1 - smooth(s / 0.75));
    // The old body swells or shrinks into the light, the new one comes out of it a little too small or too big
    if (this.to === "watch") this.scale = 1;
    else if (s < 0) this.scale = 1 + (grows ? 0.12 : -0.22) * c ** 3;
    else this.scale = 1 + (grows ? -0.32 : 0.3) * Math.exp(-s * 11) * Math.cos(s * 13);
  }

  // Draws the light. old and now: the creatures. Call it when both stand where they belong
  show(camera, now, waiting, middle) {
    const { flashAt, flashColour, wave } = this.dress.shared;
    if (!this.live) {
      if (!this.halo.visible) return;
      this.halo.visible = this.sparks.visible = false;
      flashColour.value.setRGB(0, 0, 0);
      this.renderer.toneMappingExposure = 1;
      for (const creature of [now, waiting]) creature.glow.set(this.at, 0, 0);
      return;
    }
    const s = this.since, c = this.charge, taken = this.to === "watch", soft = (this.calm.matches ? 0.35 : 1) * (taken ? 0.45 : 1);
    this.halo.visible = this.sparks.visible = true;
    let light, glare, size;
    if (s < 0) {
      now.heart.getWorldPosition(this.at);
      now.glow.set(this.at, taken ? 0.08 + 0.2 * c : 0.1 + 2.1 * c ** 1.3 * (this.presses ? 1 : 1.4), c > 0 ? 0.6 + 2.6 * c ** 4 : 0);
      light = 1.5 * smooth(c * 4) + 9 * c ** 4;
      glare = 0.5 * smooth(c * 4) + 1.1 * c ** 5;
      size = 0.5 + 2.2 * c ** 3;
      if (this.first) this.source.copy(waiting.body.position).y += 1.2 * waiting.body.scale.y;
      else this.source.copy(this.at);
      wave.value.set(0, 0);
    } else {
      if (taken) now.heart.getWorldPosition(this.at);
      else this.at.copy(middle);
      now.glow.set(this.at, taken ? 0.3 : 9, 3.6 * Math.exp(-s * 4.5) * soft);
      light = 26 * Math.exp(-s * 5) * soft;
      glare = 3.2 * Math.exp(-s * 9) * soft;
      size = 3.4 + 3 * Math.min(1, s * 4);
      wave.value.set(13 * s, 5 * Math.exp(-s * 3.2) * soft); // a ring of light runs over floor and walls: metres from the flash, strength
    }
    const end = 1 - smooth((s - FADE * 0.6) / (FADE * 0.4)); // nothing goes off with a jump
    flashAt.value.copy(this.at);
    flashColour.value.copy(ORANGE).multiplyScalar(light * end);
    this.halo.position.copy(this.at);
    this.halo.quaternion.copy(camera.quaternion);
    this.halo.scale.setScalar(size);
    this.halo.material.uniforms.colour.value.copy(ORANGE).multiplyScalar(glare * end);
    this.renderer.toneMappingExposure = this.calm.matches ? 1 : 1 + (s < 0 ? 0.35 * c ** 6 : 0.9 * Math.exp(-s * 9)) * end;
    const { uniforms } = this.sparks.material;
    uniforms.gather.value = c;
    uniforms.burst.value = s < 0 ? -1 : s;
    uniforms.spread.value = this.first ? 0.9 : 1.5;
    uniforms.big.value = 0.042 * this.renderer.domElement.height;
  }
}
