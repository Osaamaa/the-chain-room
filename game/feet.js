// Feet that find their own ground. The clips walk on a flat floor. Near a step or a wall this file takes over the legs: a foot
// that carries stays where it is, a foot in the air is led to a place where all of it fits (on the step, or in front of it) and
// lifted high enough to get there, and the hips follow as far as the legs reach. When the body turns, the feet step round with
// it, one after the other, so that no leg is ever twisted.
// ground: { things(x, z, reach): what is near, floor(x, z): how high the bare floor is } from ground.js
import * as THREE from "three";

const TOUCH = 0.012; // metres above its lowest point: the ball of the foot still carries
const GAP = 0.035; // between a shoe and the side of a step
const clamp = (t) => Math.max(0, Math.min(1, t));
const smooth = (t) => ((t = clamp(t)), t * t * (3 - 2 * t));
const mix = (a, b, t) => a + (b - a) * t;
const round = (t) => t - Math.floor(t);
const LEAD = 0.45; // radians a foot is put down ahead of the body in a turn
const TWISTED = 0.3; // radians from there on a foot has to follow the turn
const MOST = 0.9; // radians the hips can turn away from a foot that carries
const UP = new THREE.Vector3(0, 1, 0);
const p2 = new THREE.Vector2(), v1 = new THREE.Vector3(), v2 = new THREE.Vector3(), v3 = new THREE.Vector3(), out = new THREE.Vector3();
const q1 = new THREE.Quaternion(), q2 = new THREE.Quaternion(), q3 = new THREE.Quaternion(), turn = new THREE.Quaternion();

export class Feet {
  constructor(creature, model) {
    this.creature = creature;
    const bone = (name) => model.getObjectByName(`mixamorig${name}`);
    this.both = ["Left", "Right"].map((side) => {
      const bones = [bone(`${side}UpLeg`), bone(`${side}Leg`), bone(`${side}Foot`), bone(`${side}ToeBase`)];
      return { side, bones, clip: bones.map((b) => b.quaternion.clone()), at: new THREE.Vector3(), late: new THREE.Vector3(), from: new THREE.Vector3(), goal: new THREE.Vector3(), ball: new THREE.Vector3(), ankle: new THREE.Vector3(), hip: new THREE.Vector3(), target: new THREE.Vector3(), sole: new THREE.Quaternion() };
    });
    this.measure(model);
    this.reset();
  }

  // What the clips do with the feet, and how big the feet are. Once, when the file has loaded
  measure(model) {
    const { creature } = this, { body } = creature, clips = ["idle", "walk", "run", "hit"].filter((name) => creature[name]);
    const pose = (name, share) => {
      for (const other of clips) (creature[other].enabled = true), creature[other].setEffectiveWeight(other === name ? 1 : 0);
      creature[name].play().time = share * creature[name].getClip().duration;
      creature.mixer.update(0);
      body.updateMatrixWorld(true);
    };
    const N = 60;
    for (const name of ["walk", "run"]) {
      if (!creature[name]) continue;
      const way = this.both.map(() => []);
      for (let i = 0; i < N; i++) pose(name, i / N), this.both.forEach((f, k) => way[k].push(f.bones[3].getWorldPosition(new THREE.Vector3())));
      this.both.forEach((f, k) => {
        const low = Math.min(...way[k].map((p) => p.y)), down = way[k].map((p) => p.y < low + TOUCH), first = down.findIndex((d, i) => d && !down[(i + N - 1) % N]);
        let long = 0;
        while (down[(first + long) % N]) long++;
        f[name] = { land: first / N, carries: (long - 1) / N, x: way[k][first].x, z: way[k][first].z, low };
      });
    }
    for (const f of this.both) {
      f.run ??= f.walk;
      pose("walk", round(f.walk.land + f.walk.carries * 0.4)); // the whole sole is on the floor
      const [thigh, shin, foot, toe] = f.bones, ankle = foot.getWorldPosition(new THREE.Vector3()), ball = toe.getWorldPosition(new THREE.Vector3());
      f.flat = foot.getWorldQuaternion(new THREE.Quaternion());
      f.flatToe = toe.quaternion.clone();
      f.low = f.walk.low;
      f.way = Math.atan2(-(ball.x - ankle.x), -(ball.z - ankle.z)); // where the shoe points, next to where the body looks
      const x = -Math.sin(f.way), z = -Math.cos(f.way);
      Object.assign(f, { heel: 0, tip: 0, wide: 0 });
      model.traverse((o) => {
        if (!o.isSkinnedMesh) return;
        const { skinIndex, skinWeight, position } = o.geometry.attributes, mine = o.skeleton.bones.map((b) => b === foot || b === toe);
        for (let i = 0; i < position.count; i++) {
          if (!mine[skinIndex.getX(i)] || skinWeight.getX(i) < 0.6) continue;
          o.getVertexPosition(i, v1).applyMatrix4(o.matrixWorld).sub(ball);
          if (v1.y > ankle.y - ball.y) continue;
          const far = v1.x * x + v1.z * z;
          (f.heel = Math.min(f.heel, far)), (f.tip = Math.max(f.tip, far)), (f.wide = Math.max(f.wide, Math.abs(v1.x * z - v1.z * x) * 0.8));
        }
      });
      f.long = thigh.getWorldPosition(v1).distanceTo(shin.getWorldPosition(v2)) + v2.distanceTo(ankle);
    }
    pose("idle", 0);
    for (const f of this.both) f.bones[3].getWorldPosition(v1), (f.idle = { x: v1.x, z: v1.z });
    this.reach = Math.max(...this.both.map((f) => f.tip + Math.abs(f.walk.z))) + 0.2; // how far from the middle of the body a foot can meet something
  }

  reset() {
    Object.assign(this, { on: false, root: null, speed: 0, last: null, vx: 0, vz: 0, turning: 0, sense: 0, x: 0, z: 0 });
    for (const f of this.both) f.late.set(0, 0, 0), Object.assign(f, { lateYaw: 0, off: 0, mode: "free", flatness: 0, load: 1, ground: 0, to: 0, choice: null, special: false });
  }

  // How far the body can turn before a leg that carries him is twisted. sense: 1 = to his left, -1 = to his right
  room(sense) {
    let least = 9;
    if (this.on) for (const f of this.both) if (f.mode !== "free") least = Math.min(least, MOST + (f.mode === "down" ? 0 : 0.2) + sense * Math.atan2(Math.sin(f.yaw - this.creature.body.rotation.y), Math.cos(f.yaw - this.creature.body.rotation.y)));
    return Math.max(0, least);
  }

  // Before the clips move the bones: give them back their own legs
  release() {
    if (this.on) for (const f of this.both) f.bones.forEach((b, i) => b.quaternion.copy(f.clip[i]));
  }

  // How far the outline of a shoe is from a thing: less than 0 = over it
  gap(f, thing, x, z, yaw) {
    const dx = -Math.sin(yaw + f.way), dz = -Math.cos(yaw + f.way);
    let least = 9;
    for (const k of [f.heel, f.heel * 0.45, 0, f.tip]) least = Math.min(least, thing.far(x + dx * k, z + dz * k));
    return least - f.wide;
  }

  // The nearest place where the whole shoe fits. chosen: null = still open, false = beside every step, or the thing to stand on
  fit(f, things, x, z, yaw, chosen = null) {
    const dx = -Math.sin(yaw + f.way), dz = -Math.cos(yaw + f.way), under = f.heel * 0.4, to = { x, z, ground: this.ground.floor(x, z), on: false };
    for (let again = 0; again < 3; again++) {
      for (const thing of things) {
        if (again === 2 && thing.thin) continue; // the last word is with the steps and walls: a loose chain gives way, concrete does not
        const outside = GAP - this.gap(f, thing, to.x, to.z, yaw);
        if (outside <= 0 || to.on === thing) continue;
        if (thing.thin) {
          this.across(f, thing, to, dx, dz, chosen);
          continue;
        }
        thing.way(to.x + dx * under, to.z + dz * under, out);
        if (thing.climb && (chosen !== false || outside > 0.35)) {
          const inside = Math.max(0, thing.far(to.x, to.z) + 0.04, thing.far(to.x + dx * under, to.z + dz * under) + 0.02), arriving = this.vx * out.x + this.vz * out.z < -0.1;
          if (chosen === thing || inside < 0.001 || inside * (arriving ? 0.6 : 1.4) < outside) {
            if (to.on?.thin && to.ground > thing.top && inside < 0.001) continue; // he stands on a chain that lies on this step
            (to.x -= out.x * inside), (to.z -= out.z * inside);
            (to.ground = thing.top), (to.on = thing);
            continue;
          }
        }
        (to.x += out.x * outside), (to.z += out.z * outside);
        if (thing.climb && to.on?.thin) (to.on = false), (to.ground = this.ground.floor(to.x, to.z)); // off the step, and off the chain that lay on it
      }
    }
    return to;
  }

  // A chain on the floor: the whole shoe goes to one side of it, whichever is easier. Where that is too far to reach, he stands on it.
  across(f, thing, to, dx, dz, chosen) {
    const { x, y, z, nx, nz } = thing.near(to.x + dx * f.heel * 0.4, to.z + dz * f.heel * 0.4), top = y + thing.radius - 0.02, room = thing.radius + f.wide + GAP, speed = nx * this.vx + nz * this.vz;
    if (to.on && top < to.ground) return; // on the platform, above the end of the chain
    let low = 9, high = -9;
    for (const k of [f.heel, 0, f.tip]) {
      const s = (to.x + dx * k - x) * nx + (to.z + dz * k - z) * nz;
      (low = Math.min(low, s)), (high = Math.max(high, s));
    }
    const easy = (v) => (v > 0.1 ? 0.2 : v < -0.1 ? 0.47 : 0.33) * f.long; // a step can get much shorter, but only a little longer
    const plus = (room - low) / easy(speed), minus = (room + high) / easy(-speed);
    if (Math.min(plus, minus) > (chosen === thing ? 0.85 : 1)) return void ((to.ground = top), (to.on = thing));
    const shift = plus < minus ? room - low : -(room + high);
    (to.x += nx * shift), (to.z += nz * shift);
  }

  // The first step down lands close to the edge, or the other knee would have to bend too far
  shorter(f, things, to, yaw) {
    for (const thing of things) {
      if (!thing.climb || thing.top < to.ground + 0.05) continue;
      const extra = Math.min(0.3, this.gap(f, thing, to.x, to.z, yaw) - 0.1);
      if (extra <= 0) continue;
      thing.way(to.x, to.z, out);
      (to.x -= out.x * extra), (to.z -= out.z * extra);
    }
  }

  // Where a foot in the air is over the floor, t: 0 to 1. In a turn it goes round the body instead of straight through under it
  path(f, t) {
    const { from, goal } = f;
    if (f.kind !== "round") return p2.set(mix(from.x, goal.x, t), mix(from.z, goal.z, t));
    const ax = from.x - this.x, az = from.z - this.z, bx = goal.x - this.x, bz = goal.z - this.z, start = Math.atan2(ax, az);
    let way = Math.atan2(bx, bz) - start;
    way = Math.atan2(Math.sin(way), Math.cos(way));
    if (way * this.sense < -2) way += 2 * Math.PI * this.sense; // nearly half a round: the way the body goes
    const far = mix(Math.hypot(ax, az), Math.hypot(bx, bz), t), at = start + way * t;
    return p2.set(this.x + far * Math.sin(at), this.z + far * Math.cos(at));
  }

  // Lead a foot through the air. u: 0 to 1
  carry(f, things, u, yaw, lift) {
    const { from, goal } = f, up = f.to > from.y + 0.05, down = f.to < from.y - 0.05;
    const along = (t) => smooth(up ? (t - 0.18) / 0.82 : down ? t / 0.68 : t), here = along(u);
    const ends = smooth(u / 0.15) * smooth((1 - u) / 0.12); // it starts and ends on the ground, whatever lies next to it
    let high = mix(from.y, f.to, smooth(u));
    f.special = up || down;
    for (const thing of things) {
      if (!thing.climb && !thing.thin) continue;
      let first = null, last = null, height = thing.thin ? 0 : thing.top;
      for (let i = 0; i <= 20; i++) {
        const t = along(i / 20), { x: px, y: pz } = this.path(f, t);
        if (this.gap(f, thing, px, pz, mix(f.yawFrom, yaw, t)) > 0.02) continue;
        (first ??= i / 20), (last = i / 20);
        if (thing.thin) height = Math.max(height, thing.height(px, pz));
      }
      if (first === null) continue;
      f.special ||= height > Math.max(from.y, f.to) + 0.02;
      const low = Math.min(from.y, f.to), top = height + 0.02 * Math.min(1, u * 5, (1 - u) * 5);
      const before = u < first ? smooth(1 - (first - u) / Math.max(0.05, Math.min(first, 0.5))) : 1;
      const after = u > last ? smooth(1 - (u - last) / Math.max(0.05, Math.min(1 - last, 0.45))) : 1;
      high = Math.max(high, mix(low, top, before * after * ends));
    }
    const { x, y: z } = this.path(f, here);
    f.at.set(x, high + lift, z);
    f.yaw = mix(f.yawFrom, yaw, here);
  }

  begin(f, kind) {
    f.from.copy(f.at);
    Object.assign(f, { mode: "air", kind, u: 0, yawFrom: f.yaw, choice: null, settled: false });
  }

  // After the clips. phase: share of the walk, hurry: how much of it is running, rounds: walks a second, walking: he is on his way,
  // floor: where the middle of the body stands. Moves the body up and down with the feet.
  // later(seconds): where the middle of the body will be then, and where he looks. aim: where he wants to look in the end,
  // spin: radians a second he turns now, pace: seconds for one step of a turn.
  // shuffle: the body is pushed about without walking, so the feet stay planted and follow with small steps.
  place(dt, ground, { phase, hurry, rounds, walking, floor, later, aim, spin, pace, shuffle }) {
    this.ground = ground;
    const { body } = this.creature, { x, z } = body.position, yaw = body.rotation.y;
    if (this.last && dt) {
      const k = 1 - Math.exp(-dt * 16);
      (this.vx += ((x - this.last.x) / dt - this.vx) * k), (this.vz += ((z - this.last.z) / dt - this.vz) * k);
    }
    this.last = { x, z };
    this.root ??= floor;
    const left = aim - yaw; // what is left of the turn
    this.turning = Math.abs(spin) > 0.3 || Math.abs(left) > 0.15 ? 0.15 : Math.max(0, this.turning - dt);
    this.sense = Math.sign(Math.abs(left) > 0.02 ? left : spin);
    if (Math.abs(left) > 0.8) walking = false; // he turns on the spot first: steps of a turn, not of a walk
    (this.x = x), (this.z = z);
    const things = ground.things(x, z, this.reach + 0.35 * Math.hypot(this.vx, this.vz)), open = !things.length, away = open && !this.turning && !shuffle; // open: the floor is flat here, as high as where he stands
    // Where a foot belongs that lands in so many seconds: a little further round than the body will be then, but never past the end
    const landing = (seconds) => yaw + this.sense * Math.min(Math.abs(left), Math.abs(spin) * seconds + LEAD);
    if (!this.on && away) {
      this.root = Math.abs(this.root - floor) < 0.002 ? floor : mix(this.root, floor, 1 - Math.exp(-dt * 14));
      body.position.y = this.root;
      return;
    }
    const was = (body.position.y = this.root), c = Math.cos(yaw), s = Math.sin(yaw);
    const world = (p, px, pz, to = yaw) => ({ x: px + p.x * Math.cos(to) + p.z * Math.sin(to), z: pz - p.x * Math.sin(to) + p.z * Math.cos(to), yaw: to });
    body.updateMatrixWorld(true);
    this.both.forEach((f, k) => {
      f.bones.forEach((b, i) => f.clip[i].copy(b.quaternion));
      f.bones[0].getWorldPosition(f.hip);
      f.bones[2].getWorldPosition(f.ankle);
      f.bones[3].getWorldPosition(f.ball);
      f.bones[2].getWorldQuaternion(f.sole);
      f.reach = Math.max(0.985 * f.long, f.hip.distanceTo(f.ankle));
      f.lift = Math.max(0, f.ball.y - was - f.low);
      const carries = mix(f.walk.carries, f.run.carries, hurry), since = round(phase - mix(f.walk.land, f.run.land, hurry)); // of a round, from the moment it lands
      const down = since < carries, share = (since - carries) / (1 - carries), other = this.both[1 - k], after = (1 - since) / Math.max(0.2, rounds);
      if (f.mode === "free" && away) return;
      const missed = down && since < 0.5 * carries; // the clip has put this foot down already
      const there = f.mode === "air" && f.kind === "round" ? (1 - f.u) * pace : pace, soon = f.kind === "round" || (this.turning && !walking) ? later(there) : { x, z };
      const rest = world(f.idle, soon.x, soon.z, this.turning ? landing(there) : yaw);
      const then = walking && !missed ? later(after) : { x, z, yaw }, step = missed ? { x: f.ball.x, z: f.ball.z, yaw } : world({ x: mix(f.walk.x, f.run.x, hurry), z: mix(f.walk.z, f.run.z, hurry) }, then.x, then.z, then.yaw);
      if (f.mode === "free" || (f.mode === "leaving" && !away)) { // something is near again
        if (f.mode === "free") f.late.set(0, 0, 0), (f.lateYaw = 0);
        f.at.set(f.ball.x, floor, f.ball.z);
        f.target.copy(f.ankle);
        Object.assign(f, { yaw, ground: floor, load: 1, mode: "down" });
        if (walking && !down) (f.at.y += f.lift), this.begin(f, "clip");
      }
      if (f.mode === "down") {
        f.load = Math.min(1, f.load + dt * Math.max(1, rounds) * 5);
        if (walking) {
          // A step up or down takes longer, so the foot leaves a little earlier
          const early = down && since > carries - 0.07 && things.some((t) => t.climb) && Math.abs(this.fit(f, things, step.x, step.z, yaw).ground - f.ground) > 0.05;
          const overdue = other.mode !== "air" && (f.target.distanceTo(f.hip) > 0.997 * f.long || Math.abs(yaw - f.yaw) > 0.8); // the body has left it behind, or turned away from it
          if ((!down && share < 0.8) || early || overdue) this.begin(f, "clip");
        } else if (other.mode !== "air" && this.turning && Math.abs(aim - f.yaw) > TWISTED) {
          // The foot on the inside of the turn opens it, then always the one that is further behind
          const behind = Math.abs(aim - f.yaw) - Math.abs(aim - other.yaw);
          if (behind > 0.05 || (behind > -0.05 && (f.side === "Left") === this.sense > 0)) this.begin(f, "round");
        } else if (other.mode !== "air" && Math.abs(spin) < 1) {
          const want = open ? { ...rest, ground: floor } : this.fit(f, things, rest.x, rest.z, yaw);
          if (Math.hypot(want.x - f.at.x, want.z - f.at.z) > (away ? 0.03 : 0.09) || Math.abs(want.ground - f.ground) > 0.01 || Math.abs(yaw - f.yaw) > 0.15) this.begin(f, "settle");
          else if (away) f.mode = "leave";
        }
      }
      if (f.mode === "air") {
        v3.copy(f.at);
        if (!walking && (f.kind === "clip" || (f.kind === "settle" && this.turning))) this.begin(f, this.turning ? "round" : "settle");
        const settle = f.kind !== "clip", to = settle ? rest : step;
        // The time left until the clip puts the foot down is shared out evenly. If the clip is there first, the foot hurries
        const share1 = settle ? dt / (f.kind === "round" ? pace : 0.34) : missed ? dt / (f.special ? 0.16 : 0.06) : ((1 - f.u) * dt) / Math.max(dt, after);
        f.u += f.settled ? Math.min(share1, (mix(6, 9, hurry) * dt) / Math.max(0.1, Math.hypot(f.goal.x - f.from.x, f.goal.z - f.from.z))) : share1; // but never faster than a leg can swing
        if (f.u > 0.9 && walking && f.u < 1 && f.target.distanceTo(f.hip) > 1.01 * f.long) f.u = 0.9; // the body is not there yet
        if (f.u > 0.97) f.u = 1;
        if (f.u < 1 || !f.settled) {
          const best = open ? { ...to, ground: floor, on: null } : this.fit(f, things, to.x, to.z, to.yaw, f.settled && f.u > 0.35 ? f.choice : null);
          if (best.ground < f.from.y - 0.05) this.shorter(f, things, best, to.yaw);
          const k2 = f.settled ? 1 - Math.exp(-dt * 22) : 1;
          (f.goal.x = mix(f.goal.x, best.x, k2)), (f.goal.z = mix(f.goal.z, best.z, k2));
          Object.assign(f, { to: best.ground, choice: best.on, yawTo: f.settled ? mix(f.yawTo, to.yaw, k2) : to.yaw, settled: true });
        }
        const lift = 0.05 * Math.sin(Math.PI * f.u);
        this.carry(f, things, Math.min(1, f.u), f.yawTo, f.u >= 1 ? 0 : settle ? lift : Math.max(f.lift, (lift * this.turning) / 0.15));
        const far = v3.distanceTo(f.at), most = mix(8, 12, hurry) * dt;
        if (far > most && f.u < 1) f.late.addScaledVector(v3.sub(f.at), 1 - most / far), v3.add(f.at); // it changed its mind about the place: no jump, it swings there
        f.load = Math.max(0, f.load - dt * Math.max(1, rounds) * 7);
        if (f.u >= 1) {
          // The clip gets the leg back only when its own foot is in the same place, or the shoe would slide there
          const same = Math.hypot(f.at.x - f.ball.x, f.at.z - f.ball.z) < 0.025 && Math.abs(f.yaw - yaw) < 0.06;
          Object.assign(f, { mode: away && walking && same ? "leave" : "down", ground: f.to });
          f.late.add(v3).sub(f.at); // what is still missing is made up in the next pictures, so nothing jumps
        }
      }
      if (f.mode === "leave" || f.mode === "leaving") {
        if (f.mode === "leave") f.late.add(f.at).sub(v1.set(f.ball.x, floor, f.ball.z)), (f.lateYaw = f.yaw - yaw);
        f.lateYaw *= Math.exp(-dt * 14);
        f.mode = f.late.length() < 0.002 && Math.abs(f.lateYaw) < 0.01 && Math.abs(this.root - floor) < 0.003 ? "free" : "leaving"; // not before the hips have arrived too
        f.at.set(f.ball.x, floor, f.ball.z);
        f.yaw = yaw + f.lateYaw;
      }
      f.late.multiplyScalar(Math.exp(-dt * 22));
      const flat = f.mode === "air" && f.special ? 1 : 0;
      f.flatness += (flat - f.flatness) * (1 - Math.exp(-dt * (flat ? 16 : 9)));
    });

    // Where the ankles go, and how high the hips can be with that
    let wanted = 0, all = 0, most = Infinity;
    for (const f of this.both) {
      const off = (f.off = f.mode === "free" ? 0 : Math.atan2(Math.sin(f.yaw - yaw), Math.cos(f.yaw - yaw)));
      f.target.copy(f.ankle);
      if (f.mode !== "free") {
        f.sole.premultiply(turn.setFromAxisAngle(UP, off));
        if (f.flatness > 0.01) f.sole.slerp(q1.copy(f.flat).premultiply(turn.setFromAxisAngle(UP, yaw + off)), f.flatness);
        f.target.copy(f.bones[3].position).applyQuaternion(f.sole).negate().add(f.at).add(f.late);
        f.target.y += f.low + (f.mode === "air" ? 0 : f.lift);
      }
      const inAir = f.mode === "air", below = inAir && f.to < f.from.y - 0.05 ? smooth((f.u - 0.15) / 0.6) * 1.5 : 0, load = Math.max(f.load, 0.001);
      const stands = f.mode === "down" ? f.ground : inAir ? f.from.y : floor;
      wanted += load * stands + below * f.to;
      all += load + below;
      const flat = Math.hypot(f.target.x - f.hip.x, f.target.z - f.hip.z);
      const lies = f.mode === "down" ? f.ground : inAir ? Math.min(f.from.y, f.to) : floor; // a foot that is left behind is pulled along, the body does not sink for it
      const slack = inAir ? 0.5 * (1 - smooth((f.u - 0.35) / 0.45)) : 0; // a foot in the air does not pull the body down before it is about to land
      most = Math.min(most, Math.max(lies - 0.05, slack + f.target.y + Math.sqrt(Math.max(0.01, f.reach * f.reach - flat * flat)) - (f.hip.y - was)));
    }
    const stiff = 13;
    this.speed += (stiff * stiff * (Math.min(wanted / all, most) - this.root) - 2 * stiff * this.speed) * dt;
    this.root += this.speed * dt;
    if (this.root > most) (this.root = most), (this.speed = Math.min(this.speed, 0));
    body.position.y = this.root;
    body.updateMatrixWorld(true);
    for (const f of this.both) if (f.mode !== "free") this.bend(f, s, c);
    this.on = this.both.some((f) => f.mode !== "free");
  }

  // Hip, knee and ankle, so that the ankle ends at f.target. The knee keeps pointing where it pointed, but follows half of
  // what the foot is turned away from the body: in a real leg that turn starts at the hip and ends at the ankle.
  bend(f, s, c) {
    const [thigh, shin, foot, toe] = f.bones, hip = thigh.getWorldPosition(f.hip), knee = shin.getWorldPosition(v1), ankle = foot.getWorldPosition(v2);
    const a = hip.distanceTo(knee), b = knee.distanceTo(ankle), to = f.target.clone().sub(hip), far = Math.max(Math.abs(a - b) + 0.02, Math.min((a + b) * 0.9995, to.length()));
    to.normalize();
    const line = ankle.clone().sub(hip).normalize(), pole = knee.clone().sub(hip);
    pole.addScaledVector(line, -pole.dot(line));
    (pole.x -= s * 0.04), (pole.z -= c * 0.04); // a straight leg has no direction of its own: forwards
    if (f.off) {
      pole.normalize().applyAxisAngle(UP, f.off * 0.5);
      const yaw = Math.atan2(s, c) + f.off * 0.5, much = 2 * Math.min(1, Math.abs(f.off) / 0.3); // in a turn the knee looks where the hip and the shoe look
      (pole.x -= Math.sin(yaw) * much), (pole.z -= Math.cos(yaw) * much);
    }
    pole.addScaledVector(to, -pole.dot(to)).normalize();
    const cos = Math.max(-1, Math.min(1, (a * a + far * far - b * b) / (2 * a * far)));
    const bent = hip.clone().addScaledVector(to, a * cos).addScaledVector(pole, a * Math.sqrt(1 - cos * cos)), end = hip.clone().addScaledVector(to, far);
    q1.setFromUnitVectors(knee.clone().sub(hip).normalize(), bent.clone().sub(hip).normalize());
    q2.setFromUnitVectors(ankle.clone().sub(knee).applyQuaternion(q1).normalize(), end.sub(bent).normalize()).multiply(q1); // from here on, end is the way from the knee to the ankle
    const upper = thigh.getWorldQuaternion(new THREE.Quaternion()).premultiply(q1), lower = shin.getWorldQuaternion(new THREE.Quaternion()).premultiply(q2);
    if (f.off) {
      upper.premultiply(turn.setFromAxisAngle(v1.copy(hip).sub(bent).normalize(), f.off * 0.5));
      lower.premultiply(turn.setFromAxisAngle(v1.copy(end).negate(), f.off * 0.75));
    }
    thigh.quaternion.copy(thigh.parent.getWorldQuaternion(q3).invert()).multiply(upper);
    shin.quaternion.copy(upper).invert().multiply(lower);
    foot.quaternion.copy(lower).invert().multiply(f.sole);
    if (f.flatness > 0.01) toe.quaternion.slerp(f.flatToe, f.flatness);
  }
}
