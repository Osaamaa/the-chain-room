// The body of a guard, for any room: models/guard.glb with his clips from recordings of real people (scripts/78), his torch and his baton.
// This file only moves the body. What he does is in guard.js: whoever wants a guard somewhere else gives that class his numbers and his round,
// and every guard gets a body of his own out of the one loaded model. On top of idle, walk, run and hit (creature.js) he can
//   be on his guard ("alert": knees bent, the baton ready), fall on his back ("fall") and get up again ("rise"), and shiver when a current runs through him.
import * as THREE from "three";
import { clone } from "../viewer/vendor/three/addons/utils/SkeletonUtils.js";
import { Creature } from "./creature.js";

const FALLS = 1.25; // how fast the clip of the fall runs: he is on the floor after half a second
const INTO = 0.1, OVER = 0.3, OUT = 0.4; // seconds: from what he did into the fall, from lying to getting up, and from there back to standing
const FLAT = { floor: () => 0, things: () => [] }; // for his feet: nothing to step on where he walks
const LEGS = { pace: 0.2, keeps: 0.5, girth: 1.15, cadence: 0.9 }; // like FORMS in main.js
const TURNS = { Spine: 0.2, Spine1: 0.25, Spine2: 0.3, Neck: 0.08, Head: 0.1 }; // the torch hangs on his chest, so his chest turns to where he looks, not only his head
const CHEST = 0.75; // the first three together
const SHIVERS = { Spine: 0.03, Spine2: 0.05, Head: 0.09, LeftArm: 0.12, RightArm: 0.12, LeftForeArm: 0.14, RightForeArm: 0.14 }; // radians
const SEEN = [1.7, 0.26]; // his cloth is nearly black: how much more light it takes than it would, and how much of it one sees without any lamp. Or he is only a shadow in a dark hall
const GLOW = { tip: ["#3fa9ff", 0.34], lens: ["#fff3d8", 0.3] }; // the light round the tip of the baton and round the glass of the torch: colour, metres
const v = new THREE.Vector3(), q = new THREE.Quaternion(), turn = new THREE.Quaternion();
const clamp = (t) => Math.max(0, Math.min(1, t)), smooth = (t) => ((t = clamp(t)), t * t * (3 - 2 * t)), wrap = (angle) => Math.atan2(Math.sin(angle), Math.cos(angle));

let soft = null; // one little picture for all of them
function halo(colour, size) {
  if (!soft) {
    const paper = Object.assign(document.createElement("canvas"), { width: 64, height: 64 }), pen = paper.getContext("2d"), fade = pen.createRadialGradient(32, 32, 0, 32, 32, 32);
    for (const [at, much] of [[0, 1], [0.12, 0.6], [0.35, 0.16], [1, 0]]) fade.addColorStop(at, `rgb(255 255 255 / ${much})`);
    pen.fillStyle = fade;
    pen.fillRect(0, 0, 64, 64);
    soft = new THREE.CanvasTexture(paper);
  }
  const one = new THREE.Sprite(new THREE.SpriteMaterial({ map: soft, color: colour, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, toneMapped: false }));
  one.scale.setScalar(size);
  return one;
}

export const LIES = 1; // metres behind the place where he stood: his neck, when he lies on his back. There has to be room for it (guard.js)

export class GuardBody extends Creature {
  // model: from loadModel(). shadow: a flat dark spot
  constructor(model, shadow) {
    super({ scene: clone(model.scene), animations: model.animations }, { jump: { high: 0.5, tuck: 0.2, bends: 0.1, pushes: 0.08, sinks: 0.12, rests: 0.1 } });
    const action = (name) => this.mixer.clipAction(model.animations.find((clip) => clip.name === name));
    [this.alert, this.fall, this.rise] = ["alert", "fall", "rise"].map(action);
    this.alert.play().setEffectiveWeight(0);
    for (const one of [this.fall, this.rise]) one.setLoop(THREE.LoopOnce).play().setEffectiveWeight(0).setEffectiveTimeScale(0); // their time is set by hand, from the moment he was hit
    this.getsUp = this.rise.getClip().duration; // seconds
    for (const part of this.waist) part.look = TURNS[part.bone.name.replace("mixamorig", "")];
    this.body.traverse(({ material }) => {
      if (material?.map && material.isMeshLambertMaterial) Object.assign(material, { emissiveMap: material.map }), material.color.setScalar(SEEN[0]), material.emissive.set("#d3d8de").multiplyScalar(SEEN[1]);
      else if (material?.isMeshPhongMaterial) material.color.setScalar(1.2);
    });
    const { lens, tip } = this.gear, { skeleton, bindMatrix } = lens, bones = Object.fromEntries(skeleton.bones.map((bone, i) => [bone.name.replace("mixamorig", ""), { bone, i }]));
    this.bones = bones;
    this.hips = bones.Hips.bone;
    this.chestWay = new THREE.Vector3(0, 0, 1).transformDirection(bindMatrix).transformDirection(skeleton.boneInverses[bones.Spine2.i]); // "forwards", seen from the bone of his chest
    const carry = (part, name) => { // a point that a bone carries along: the middle of this piece
      part.geometry.computeBoundingBox();
      const at = new THREE.Object3D();
      part.geometry.boundingBox.getCenter(at.position).applyMatrix4(bindMatrix).applyMatrix4(skeleton.boneInverses[bones[name].i]);
      bones[name].bone.add(at);
      return at;
    };
    this.torch = carry(lens, "Spine2");
    this.spark = carry(tip, "RightHand");
    this.halos = Object.fromEntries(Object.entries(GLOW).map(([name, [colour, size]]) => [name, halo(colour, size)]));
    this.torch.add(this.halos.lens);
    this.spark.add(this.halos.tip);
    this.body.add((this.shadow = shadow));
    this.calmDown();
  }

  // Standing, as if nothing had been
  calmDown() {
    this.stop();
    Object.assign(this, { own: 0, up: 0, tense: 0, lies: 0, gazes: 0, phase: 0 });
    this.body.position.y = 0;
  }

  // The baton comes down, and lands after so many seconds
  strike(seconds) {
    if (this.swing()) this.hit.setEffectiveTimeScale(this.hitTime / seconds);
  }

  // Falling and getting up take what they need, the others share the rest. On his guard he stands in another way
  weigh(much) {
    const { own, up, tense } = this;
    for (const name in much) much[name] *= 1 - own;
    this.alert.setEffectiveWeight(much.idle * tense);
    much.idle *= 1 - tense;
    this.fall.setEffectiveWeight(own * (1 - up));
    this.rise.setEffectiveWeight(own * up);
    super.weigh(much);
  }

  // His chest goes exactly where he looks, whatever the clip does with it: his torch is his eye. Not in a blow and not on the floor
  bend() {
    this.body.updateMatrixWorld(true);
    v.copy(this.chestWay).transformDirection(this.bones.Spine2.bone.matrixWorld);
    const steady = (1 - this.own) * (1 - smooth(this.blow)), clip = wrap(Math.atan2(-v.x, -v.z) - this.body.rotation.y);
    this.look = (steady * (this.gazes - clip)) / CHEST;
    super.bend();
  }

  // speed: metres a second over the floor. gaze: how far he looks to the side. tense: he is on his guard. knocked: seconds since somebody knocked him down, or null,
  // long: after how many he stands again. shivers: 0 to 1, time: any clock. way: { aim, spin, later, will } for his feet (creature.js). Returns true when a boot comes down
  act(dt, { speed, gaze, tense, knocked = null, long = 9, shivers = 0, time = 0, way }) {
    const was = this.own, { body } = this;
    if (knocked !== null) {
      const since = knocked - (long - this.getsUp);
      this.fall.time = Math.min(this.fall.getClip().duration, knocked * FALLS);
      this.rise.time = Math.max(0, Math.min(this.getsUp, since));
      this.up = smooth(since / OVER);
      this.own = smooth(knocked / INTO);
      if (this.swinging) this.swinging = false;
    } else this.own = Math.max(0, this.own - dt / OUT);
    if (this.own && !was) this.feet.release(), this.feet.reset(), (body.position.y = 0);
    this.tense += ((tense ? 1 : 0) - this.tense) * (1 - Math.exp(-dt * 5));
    this.gazes = gaze;
    const lands = this.phase, { walk } = this;
    this.update(dt, this.own ? 0 : speed, !this.own && way.will > 0.15, null, null, this.own ? null : FLAT, 0, way.later, { ...LEGS, ...way });
    this.phase = walk.time / walk.getClip().duration;
    if (shivers > 0.01) Object.entries(SHIVERS).forEach(([name, much], i) => this.bones[name].bone.quaternion.multiply(turn.setFromAxisAngle(v.set(Math.sin(i * 2.4), 0, Math.cos(i * 2.4)), shivers * much * Math.sin(time * (57 + 6 * i) + i))));
    body.updateMatrixWorld(true);
    // The shadow lies under his hips, and is longer when he does
    this.hips.getWorldPosition(v);
    this.lies = clamp((0.72 - v.y) / 0.5);
    body.worldToLocal(v);
    this.shadow.position.set(v.x, 0.012 - body.position.y, v.z);
    this.shadow.scale.setScalar(1 + 0.9 * this.lies);
    if (this.own || this.stride < 0.3) return false;
    return this.feet.both.some((f) => (this.phase - f.walk.land + 1) % 1 < (lands - f.walk.land + 1) % 1);
  }

  // Where his torch is, and where it points
  eye(at) { return this.torch.getWorldPosition(at); }
  ray(way) { return way.copy(this.chestWay).transformDirection(this.bones.Spine2.bone.matrixWorld); }

  // How much current there is in torch and baton, 0 to 1. hot: he is about to use it
  shine(power, hot) {
    const { tip, lens } = this.gear;
    lens.material.color.setRGB(1, 0.97, 0.9).multiplyScalar(0.04 + 2.2 * power);
    tip.material.color.setRGB(0.25, 0.65, 1).multiplyScalar(0.05 + power * hot);
    this.halos.lens.material.opacity = 0.75 * power;
    this.halos.tip.material.opacity = Math.min(1, 0.55 * power * hot);
  }
}
