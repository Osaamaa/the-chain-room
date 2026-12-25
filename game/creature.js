// A body with bones, from models/NAME.glb. The file brings its clips (idle, walk, hit, and run if it has one) and says how
// fast it walks and runs, so the feet stay on the floor at any speed. The game moves the body, this file only moves the limbs.
import * as THREE from "three";
import { Glow } from "./change.js";
import { Feet } from "./feet.js";
import { Jump } from "./jump.js";

const FREE_AFTER = 1.7; // times the moment the fist lands: from there on, walking ends a blow
const REBOUND = 0.8; // how fast a fist comes back from a wall, times the speed it came with
const AGAIN = 1.75; // the same: from there on he can begin the next one
const EASE = [0.3, 0.7]; // times the moment the fist lands: how long he takes from what he did into a blow, and from its end back to it
const FIST = "mixamorigRightHandMiddle2"; // the knuckles
const DIAL_DOWN = 0.002; // metres the dial goes in when he pushes it (parts/hero_watch.parts.json)
const PUSHED = 0.12, LET_GO = 0.2; // seconds after the push: the fingers rest on the dial until then, and have left it by then
const smooth = (t) => t * t * (3 - 2 * t);
const point = new THREE.Vector3(), shoulder = new THREE.Vector3(), line = new THREE.Vector3(), axis = new THREE.Vector3(), way = new THREE.Vector3();
const above = new THREE.Quaternion(), bent = new THREE.Quaternion(), aside = new THREE.Quaternion(), UP = new THREE.Vector3(0, 1, 0), SIDE = new THREE.Vector3(1, 0, 0);

// The dial of the watch and its ten lamps are one piece. The first value of its picture coordinates says which point belongs to what (scripts/53).
const LIT = new THREE.Color("#ffcc2e"), DARK = new THREE.Color("#101012");
class Lamps {
  constructor(mesh) {
    const { uv, color, position, normal } = mesh.geometry.attributes, points = color.count;
    this.which = Array.from({ length: points }, (_, i) => Math.round(uv.getX(i) * 16)); // 0 = dial, 1 to 10 = lamps
    this.colours = color;
    this.dial = this.which.flatMap((lamp, i) => (lamp ? [] : [i]));
    this.places = position;
    this.start = position.array.slice();
    this.middle = new THREE.Vector3(); // of the dial, in the building pose
    this.up = new THREE.Vector3();
    for (const i of this.dial) this.middle.add(point.fromBufferAttribute(position, i)), this.up.add(point.fromBufferAttribute(normal, i));
    this.middle.divideScalar(this.dial.length);
    this.up.normalize();
    this.colour = mesh.material.color;
    this.down = 0;
    this.light(1);
  }

  // 0 = the dial is up, 1 = pushed in
  push(deep) {
    if (deep === this.down) return;
    this.down = deep;
    const { array } = this.places, { up } = this;
    for (const i of this.dial) (array[3 * i] = this.start[3 * i] - up.x * DIAL_DOWN * deep), (array[3 * i + 1] = this.start[3 * i + 1] - up.y * DIAL_DOWN * deep), (array[3 * i + 2] = this.start[3 * i + 2] - up.z * DIAL_DOWN * deep);
    this.places.needsUpdate = true;
  }

  // One lamp for every monster in the watch
  light(count) {
    if (count === this.lit) return;
    this.lit = count;
    this.which.forEach((lamp, i) => lamp && this.colours.setXYZ(i, ...(lamp <= count ? LIT : DARK)));
    this.colours.needsUpdate = true;
  }
}

// On his knees (1) the shins lie behind him. On the way there and back he squats: knees forwards, on his toes. Radians each bone adds to the one above it
const squat = (k) => Math.sin(Math.PI * k), KNEEL = { UpLeg: (k) => -1.05 * squat(k), Leg: (k) => 1.5 * k + 1.35 * squat(k), Foot: (k) => 2.5 * k * k - 1.5 * k - 0.1 * squat(k) };

export class Creature {
  constructor({ scene: model, animations }, { jump } = {}) {
    this.body = new THREE.Group();
    this.glow = new Glow();
    model.rotation.y = Math.PI; // the files look towards +z, everything in the game towards -z
    this.body.add(model);
    model.traverse((part) => {
      this.walkSpeed ??= part.userData.walk_speed;
      this.runSpeed ??= part.userData.run_speed;
      this.hitTime ??= part.userData.hit_time;
      this.hitReach ??= part.userData.hit_reach;
      this.hitHeight ??= part.userData.hit_height;
      this.pressTime ??= part.userData.press_time;
      if (!part.isMesh) return;
      const { map, normalMap, normalScale, color, name } = part.material; // normalScale: the loader turns the wrinkles the right way up with it
      if (name === "watch_glow") {
        part.material = new THREE.MeshBasicMaterial({ vertexColors: true, toneMapped: false }); // shines by itself, and keeps its orange (the camera of the room would turn it yellow)
        this.lamps = new Lamps(part);
        const arm = part.skeleton.bones.findIndex(({ name }) => /LeftForeArm$/.test(name));
        this.heart = new THREE.Object3D(); // the middle of the dial, carried by the arm
        this.heart.position.copy(this.lamps.middle).applyMatrix4(part.bindMatrix).applyMatrix4(part.skeleton.boneInverses[arm]);
        part.skeleton.bones[arm].add(this.heart);
      } else if (name.startsWith("watch_")) part.material = new THREE.MeshPhongMaterial({ vertexColors: true, specular: name === "watch_metal" ? "#8d9098" : "#2c2c30", shininess: 40 });
      else if (name === "gear_solid") part.material = new THREE.MeshPhongMaterial({ vertexColors: true, specular: "#3a3c42", shininess: 30 }); // what the guard carries (scripts/79)
      else if (name.startsWith("gear_")) { // the tip of his baton and the glass of his torch shine by themselves
        part.material = new THREE.MeshBasicMaterial({ toneMapped: false });
        (this.gear ??= {})[name.slice(5)] = part;
      } else part.material = new THREE.MeshLambertMaterial({ map, normalMap, normalScale, color }); // old graphics cards draw it much faster
      if (!part.material.isMeshBasicMaterial) this.glow.wear(part.material);
      part.frustumCulled = false; // a blow reaches outside the box of the building pose
    });
    this.fist = model.getObjectByName(FIST);
    [this.into, this.after] = EASE.map((share) => share * this.hitTime); // a heavy arm takes longer
    this.heart ??= model.getObjectByName("mixamorigSpine2"); // without a watch the light of a change comes from the chest
    this.arms = ["Left", "Right"].map((side) => {
      const upper = model.getObjectByName(`mixamorig${side}Arm`);
      const [fore, hand] = [`${side}ForeArm`, `${side}Hand`].map((name) => model.getObjectByName(`mixamorig${name}`));
      return { side, upper, fore, hand, clipFore: fore.quaternion.clone(), tips: ["Middle", "Index", "Pinky"].map((finger) => model.getObjectByName(`mixamorig${side}Hand${finger}3`)), fingers: ["Index", "Middle", "Ring", "Pinky", "Thumb"].flatMap((finger) => [1, 2, 3].map((n) => ({ bone: model.getObjectByName(`mixamorig${side}Hand${finger}${n}`), clip: new THREE.Quaternion(), share: finger === "Thumb" ? 0.35 : 1 }))).filter(({ bone }) => bone), palm: hand.quaternion.clone(), closed: 0, clip: upper.quaternion.clone(), push: new THREE.Vector3() };
    });
    // The back bends for a low blow, and turns first when he turns: bow and look are the shares of each bone
    this.waist = Object.entries({ Spine: [1 / 3, 0.08], Spine1: [1 / 3, 0.1], Spine2: [1 / 3, 0.12], Neck: [0, 0.22], Head: [0, 0.22] }).map(([name, [bow, look]]) => ({ bone: model.getObjectByName(`mixamorig${name}`), bow, look })).map((part) => ({ ...part, clip: part.bone.quaternion.clone() }));
    // Knocked back: he folds up like a pocket knife. Radians for each bone, more than 0 = forwards and down
    this.fold = Object.entries({ LeftUpLeg: -0.85, RightUpLeg: -0.65, LeftLeg: 0.6, RightLeg: 0.75, LeftArm: -0.95, RightArm: -0.8, LeftFoot: 0, RightFoot: 0 }).map(([name, much]) => ({ bone: model.getObjectByName(`mixamorig${name}`), much, kneel: KNEEL[name.replace(/Left|Right/, "")], arm: { LeftArm: 1, RightArm: -1 }[name] ?? 0 })).map((part) => ({ ...part, clip: part.bone.quaternion.clone() }));
    this.curl = 0; // how much of that is seen
    this.knees = 0; // 1 = he is on his knees: the shins lie behind him. lowest() says how far the body has to come down for it
    this.hands = null; // (arm) => { at, much, grip, roll } or null: a place a wrist has to be at. grip: how far the fingers close (radians a joint), roll: how far the palm turns inwards
    this.mixer = new THREE.AnimationMixer(model);
    const action = (name) => animations.some((clip) => clip.name === name) && this.mixer.clipAction(animations.find((clip) => clip.name === name));
    [this.idle, this.walk, this.run, this.hit, this.press] = ["idle", "walk", "run", "hit", "press"].map(action);
    this.idle.play();
    this.walk.play().setEffectiveWeight(0);
    if (this.run) this.run.play().setEffectiveWeight(0);
    this.last = this.hit && this.mixer.clipAction(this.hit.getClip().clone()); // the blow before this one, while it fades away
    for (const blow of [this.hit, this.last]) blow.setLoop(THREE.LoopOnce).clampWhenFinished = true;
    if (this.press) this.press.setLoop(THREE.LoopOnce).clampWhenFinished = true;
    this.feet = new Feet(this, model);
    this.jump = new Jump(this, jump);
    this.walk.setEffectiveWeight(0);
    if (this.run) this.run.setEffectiveWeight(0);
    this.idle.setEffectiveWeight(1);
    this.stop();
    this.mixer.update(0);
  }

  // Back to standing at once, for example after a change of form
  stop() {
    Object.assign(this, { swinging: false, struck: false, blow: 0, lastBlow: 0, stride: 0, pace: 0, tempo: 0, held: 0, hold: 0, lean: 0, bow: 0, look: 0, pressing: false, sign: 0 });
    this.hit.stop();
    this.last.stop();
    if (this.press) this.press.stop(); // only a body with a watch has it
    this.lamps?.push(0);
    this.feet.release();
    this.feet.reset();
    this.jump.stop();
  }

  // lean: how far the chest bends down to bring the fist to something low, in radians
  swing(lean = 0) {
    if (this.swinging && this.hit.time < AGAIN * this.hitTime) return false;
    [this.hit, this.last, this.lastBlow, this.blow] = [this.last, this.hit, this.blow, 0];
    this.lean = lean;
    this.hit.reset().setEffectiveTimeScale(1).setEffectiveWeight(0).play();
    this.swinging = true;
    this.struck = false;
    return true;
  }

  // Lift the watch and push the dial. The fingers stay on it until letGo(), so that the light has time to run
  pushDial() {
    this.press.reset().setEffectiveWeight(0).play();
    this.pressing = this.waits = true;
  }

  // The fingers leave the dial and the arms come down. now: he has just appeared, so he starts with his hand on the watch
  letGo(now) {
    if (now) {
      this.pushDial();
      this.press.time = this.pressTime + PUSHED;
      this.sign = 1;
    }
    this.waits = false;
  }

  get free() { return !this.swinging || this.hit.time >= AGAIN * this.hitTime; } // a blow is over, or nearly

  // The fist met something that does not break: it bounces back the way it came
  recoil() {
    this.hit.timeScale = -REBOUND;
    this.swinging = false;
  }

  // Bend at the waist for a low blow: down while the arm goes out, up again while it comes back. bow: how far he bends during a change, radians
  bend() {
    for (const part of this.waist) part.clip.copy(part.bone.quaternion);
    if (!this.lean && !this.bow && Math.abs(this.jump.bow) < 0.002 && Math.abs(this.look) < 0.01) return;
    const t = this.hit.time / this.hitTime, down = Math.max(0, Math.min(1, (t - 0.25) / 0.6)), up = Math.max(0, Math.min(1, (t - 1.3) / 1.2));
    const much = this.lean * smooth(down) * (1 - smooth(up)) * smooth(this.blow) + this.bow + this.jump.bow;
    if (Math.abs(much) < 0.002 && Math.abs(this.look) < 0.01) return;
    this.body.updateMatrixWorld(true);
    axis.set(-1, 0, 0).applyQuaternion(this.body.quaternion);
    for (const { bone, bow, look } of this.waist) {
      bent.setFromAxisAngle(axis, much * bow).premultiply(aside.setFromAxisAngle(UP, this.look * look));
      bone.parent.getWorldQuaternion(above);
      bone.quaternion.premultiply(above).premultiply(bent).premultiply(above.invert());
      bone.updateMatrixWorld(true);
    }
  }

  // Knocked back, legs and arms fly forwards, away from what hit him. In a jump the arms swing up and out
  foldUp() {
    const { arms, out } = this.jump, swings = Math.abs(arms) + Math.abs(out) > 0.01;
    for (const part of this.fold) part.clip.copy(part.bone.quaternion);
    if (this.curl < 0.01 && !swings && !this.knees) return;
    this.body.updateMatrixWorld(true);
    axis.set(-1, 0, 0).applyQuaternion(this.body.quaternion);
    way.set(0, 0, -1).applyQuaternion(this.body.quaternion);
    for (const { bone, much, arm, kneel } of this.fold) {
      if (!arm && this.curl < 0.01 && !(kneel && this.knees)) continue;
      bone.parent.getWorldQuaternion(above);
      bent.setFromAxisAngle(axis, much * this.curl + (kneel && this.knees ? kneel(this.knees) : 0) - (arm ? arms : 0));
      if (arm && swings) bent.multiply(aside.setFromAxisAngle(way, arm * out));
      bone.quaternion.premultiply(above).premultiply(bent).premultiply(above.invert());
      bone.updateMatrixWorld(true);
    }
  }

  // How high the lowest joint of his legs is over the floor, metres, without the flesh around it
  lowest() {
    let low = Infinity;
    for (const { bones } of this.feet.both) for (const [i, flesh] of [[1, 0.06], [2, 0.07], [3, 0.03]]) low = Math.min(low, bones[i].getWorldPosition(point).y - flesh);
    return low;
  }

  // Bring a wrist to a place, as far as the arm reaches. much: 0 = where the clip has it, 1 = all the way
  grab(arm, at, much) {
    const { upper, fore, hand } = arm, s = upper.getWorldPosition(new THREE.Vector3()), e = fore.getWorldPosition(new THREE.Vector3()), h = hand.getWorldPosition(new THREE.Vector3());
    const goal = h.clone().lerp(at, much), a = s.distanceTo(e), b = e.distanceTo(h), far = Math.max(Math.abs(a - b) + 0.02, Math.min((a + b) * 0.998, goal.distanceTo(s)));
    const to = goal.sub(s).normalize(), pole = e.clone().sub(s);
    const { y: yaw } = this.body.rotation; // an elbow points down and back, also when the arm is nearly straight and has no direction of its own
    pole.y -= 0.12, (pole.x += 0.2 * Math.sin(yaw)), (pole.z += 0.2 * Math.cos(yaw));
    pole.addScaledVector(to, -pole.dot(to)).normalize();
    const cos = Math.max(-1, Math.min(1, (a * a + far * far - b * b) / (2 * a * far))), elbow = s.clone().addScaledVector(to, a * cos).addScaledVector(pole, a * Math.sqrt(1 - cos * cos)), end = s.clone().addScaledVector(to, far);
    const first = new THREE.Quaternion().setFromUnitVectors(e.clone().sub(s).normalize(), elbow.clone().sub(s).normalize());
    const second = new THREE.Quaternion().setFromUnitVectors(h.sub(e).applyQuaternion(first).normalize(), end.sub(elbow).normalize()).multiply(first);
    const high = upper.getWorldQuaternion(new THREE.Quaternion()).premultiply(first), low = fore.getWorldQuaternion(new THREE.Quaternion()).premultiply(second);
    upper.quaternion.copy(upper.parent.getWorldQuaternion(above).invert()).multiply(high);
    fore.quaternion.copy(high).invert().multiply(low);
  }

  // The hand closes around something, and the palm turns to it
  close(arm, grip, roll) {
    const { fore, hand, fingers, side } = arm, way = side === "Right" ? 1 : -1;
    arm.closed = 1;
    arm.palm.copy(hand.quaternion);
    fore.quaternion.multiply(bent.setFromAxisAngle(UP, 0.4 * roll * way));
    hand.quaternion.premultiply(bent.setFromAxisAngle(UP, 0.6 * roll * way));
    for (const { bone, clip, share } of fingers) clip.copy(bone.quaternion), bone.quaternion.multiply(bent.setFromAxisAngle(SIDE, grip * share));
  }

  open(arm) {
    if (!arm.closed) return;
    arm.closed = 0;
    arm.hand.quaternion.copy(arm.palm);
    for (const { bone, clip } of arm.fingers) bone.quaternion.copy(clip);
  }

  // Turn an arm at the shoulder until its fingers are out of the wall. wayOut(shoulder, tip) gives the way back out in metres, or null
  tuck(dt, wayOut) {
    const atTheDial = this.pressing && Math.abs(this.press.time - this.pressTime) < 0.2; // the two hands belong together
    for (const arm of this.arms) {
      if (arm.held) continue; // it has something to do
      arm.upper.getWorldPosition(shoulder);
      let most = 0;
      for (const tip of (arm.side === "Right" && this.swinging) || atTheDial ? [] : arm.tips) { // the fist of a blow is meant to touch
        const out = wayOut(shoulder, tip.getWorldPosition(axis));
        if (out && out.length() > most) (most = out.length()), way.copy(out), point.copy(axis);
      }
      if (most) arm.push.lerp(way, 1 - Math.exp(-dt * 25));
      else arm.push.multiplyScalar(Math.exp(-dt * 8));
      const far = arm.push.length();
      if (far < 0.004) continue;
      if (!most) arm.tips[0].getWorldPosition(point);
      line.subVectors(point, shoulder);
      axis.crossVectors(line, arm.push);
      const lever = axis.length() / far; // the part of the arm that this turn really moves
      if (lever < 0.2) continue;
      bent.setFromAxisAngle(axis.normalize(), Math.min(0.9, far / lever));
      arm.upper.parent.getWorldQuaternion(above);
      arm.upper.quaternion.premultiply(above).premultiply(bent).premultiply(above.invert());
    }
  }

  // The arm with the watch: how much of that clip is seen, and the dial under the fingers
  watchIt(dt) {
    const { press, pressTime } = this, end = press.getClip().duration;
    if (this.pressing && press.time > end - 0.02) this.pressing = false;
    this.sign = Math.max(0, Math.min(1, this.sign + (this.pressing ? dt / 0.12 : -dt / 0.2)));
    press.paused = this.waits && press.time >= pressTime + PUSHED; // the finger stays where it is
    const since = press.time - pressTime;
    this.lamps.push(this.pressing ? smooth(Math.max(0, Math.min(1, 1 + since / 0.04))) * (1 - smooth(Math.max(0, Math.min(1, (since - PUSHED) / (LET_GO - PUSHED))))) : 0);
  }

  // How much of each clip is seen. A body with more clips gives them their share here (guard_body.js)
  weigh(much) {
    for (const [name, share] of Object.entries(much)) if (this[name]) this[name].setEffectiveWeight(share);
  }

  // speed: how fast the body really moved over the floor. touch(point): called along the path of the fist, true = it met something
  // ground: what the feet can meet (ground.js), floor: how high the middle of the body stands
  // later(seconds): where he will be then. turn: { aim: where he wants to look, spin: radians a second, pace: seconds for a step of the turn,
  // gaze: where head and chest look if that is not the same, shuffle: his feet follow him with small steps }
  update(dt, speed, wantsToWalk, touch, wayOut, ground, floor, later, turn) {
    if (ground) this.body.position.y = this.feet.root ?? floor;
    if (this.hold > 0) return void (this.hold -= dt); // the short stop when a blow lands makes it feel heavy
    this.feet.release();
    for (const arm of this.arms) arm.upper.quaternion.copy(arm.clip), arm.fore.quaternion.copy(arm.clipFore), this.open(arm); // the clips continue from their own arms, not from the tucked ones
    if (this.swinging && (this.hit.time > this.hit.getClip().duration - this.after || (wantsToWalk && this.hit.time > FREE_AFTER * this.hitTime))) this.swinging = false;
    this.blow = Math.max(0, Math.min(1, this.blow + (this.swinging ? dt / this.into : -dt / this.after)));
    if (this.stride < 0.02) this.walk.time = 0.3 * this.walk.getClip().duration; // start with one foot flat under the body
    this.look += (Math.max(-1.2, Math.min(1.2, turn ? (turn.gaze ?? turn.aim) - this.body.rotation.y : 0)) * (this.swinging || this.pressing ? 0 : 1) - this.look) * (1 - Math.exp(-dt * 10)); // the eyes and the chest go first
    this.pace += (speed - this.pace) * (1 - Math.exp(-dt * 14));
    // In a sharp turn he gets slow, but his arms and legs keep the tempo of his run: no half a walk in the middle of it. Not for long, or he would run against a wall
    const going = this.run && wantsToWalk && turn?.will ? Math.min(turn.will, this.tempo) : 0;
    this.held = going > this.pace + 0.1 ? this.held + dt : 0;
    this.tempo = Math.max(this.pace, this.held < 0.5 ? going : 0, this.tempo * Math.exp(-dt * 8));
    this.stride += (Math.min(1, this.tempo / (0.4 * this.walkSpeed)) - this.stride) * (1 - Math.exp(-dt * 10));
    // Both feet land at the same share of the walk and of the run, so the two can be mixed. In between, the steps get longer little by little.
    const walk = this.walk.getClip().duration, run = this.run ? this.run.getClip().duration : 0;
    const hurry = this.run ? smooth(Math.max(0, Math.min(1, (this.tempo / this.walkSpeed - 1.2) / 0.9))) : 0;
    const round = this.walkSpeed * walk * (1 - hurry) + (this.run ? this.runSpeed * run * hurry : 0);
    const rounds = Math.max(0.35 / walk, this.tempo / round, this.feet.rush); // rounds of left and right in a second
    this.walk.timeScale = rounds * walk;
    if (this.run) (this.run.timeScale = rounds * run), (this.run.time = (this.walk.time / walk) * run);
    if (this.press) this.watchIt(dt);
    const { jump } = this, leaps = jump.runs && (jump.flies || jump.stage === "bend");
    jump.pose(dt);
    if (leaps) (this.walk.timeScale = this.run.timeScale = 0), (this.walk.time = (jump.phase % 1) * walk), (this.run.time = (jump.phase % 1) * run); // out of a run: the legs go on as far as the jump is
    this.lastBlow = Math.max(0, this.lastBlow - dt / this.after);
    const blow = smooth(this.blow), last = smooth(this.lastBlow) * (1 - blow), stride = smooth(this.stride), sign = smooth(this.sign), rest = (1 - blow - last) * (1 - sign);
    this.weigh({ hit: blow, last, press: sign * (1 - blow - last), walk: stride * rest * (1 - hurry), run: stride * rest * hurry, idle: (1 - stride) * rest });

    // A fist crosses half a metre between two pictures, so follow it in small steps
    const parts = this.swinging && !this.struck ? Math.max(1, Math.ceil(dt * 240)) : 1;
    for (let i = 0; i < parts; i++) {
      for (const { bone, clip } of this.waist) bone.quaternion.copy(clip); // the clips continue from their own chest, not from the bent one
      for (const { bone, clip } of this.fold) bone.quaternion.copy(clip);
      this.mixer.update(dt / parts);
      this.bend();
      this.foldUp();
      const t = this.hit.time;
      if (!touch || !this.swinging || this.struck || t < this.hitTime - 0.17 || t > this.hitTime + 0.1) continue;
      if (touch(this.fist.getWorldPosition(point))) {
        this.struck = true;
        this.hold = 0.07;
        break;
      }
    }
    const bends = jump.stage === "bend", walking = !this.swinging && this.stride > 0.25 && (wantsToWalk || this.pace > 0.3 * this.walkSpeed) && (!bends || leaps);
    if (jump.flies) this.feet.fly(dt, jump);
    else if (ground) this.feet.place(dt, ground, { phase: this.walk.time / walk, hurry, rounds, walking, floor, later, starts: bends || (!this.swinging && this.stride > 0.02 && this.stride < 0.97), tempo: this.tempo, sink: jump.sink, first: jump.runs ? jump.first : null, soft: jump.stage === "land" && jump.time < 0.8 ? (jump.runs ? 13 : jump.soft) : 13, ...turn });
    for (const arm of this.arms) {
      arm.clip.copy(arm.upper.quaternion), arm.clipFore.copy(arm.fore.quaternion);
      const place = this.hands?.(arm);
      if ((arm.held = Boolean(place) && place.much > 0)) this.grab(arm, place.at, place.much);
      if (arm.held && place.grip) this.close(arm, place.grip, place.roll);
    }
    if (wayOut) this.tuck(dt, wayOut);
  }
}
