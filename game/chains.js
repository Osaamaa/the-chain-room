// The chains of the room: they hang, get tight, fall and are dragged along. Each one is a row of points that keep their
// distance (Verlet), and one link is drawn at every point. Only the graphics card sees links, everyone else sees the points:
// main.js keeps bodies out of the part that hangs, feet.js steps over the part on the floor.
import * as THREE from "three";

export const PITCH = 0.168, RADIUS = 0.075; // metres from one link to the next, half as wide as a chain is
const LIES = 0.062; // how high the middle of a link is when it lies on the floor
const TICK = 1 / 120, SWEEPS = 9; // seconds of one step, and how often the distances are put right in it
const ASLEEP = 40; // quiet steps until a chain is left alone

const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), m = new THREE.Matrix4(), gone = new THREE.Matrix4().makeScale(0, 0, 0);

export class Rope {
  // from: where it is locked, ring: what it runs through, end: where it holds him, slack: metres it is longer than the straight way
  constructor(name, from, ring, end, slack) {
    this.name = name;
    this.below = Math.max(2, Math.round(from.distanceTo(ring) / PITCH)); // links between lock and ring
    this.long = ring.distanceTo(end) + slack;
    const links = Math.round(this.long / PITCH);
    this.points = [];
    for (let i = 0; i <= this.below; i++) this.points.push(from.clone().lerp(ring, i / this.below));
    for (let i = 1; i <= links; i++) this.points.push(ring.clone().lerp(end, i / links));
    this.old = this.points.map((p) => p.clone());
    this.rest = this.points.slice(1).map((_, i) => (i < this.below ? from.distanceTo(ring) / this.below : PITCH));
    this.pins = new Map(); // which points something else holds, and where
    for (let i = 0; i <= this.below; i++) this.pins.set(i, this.points[i].clone());
    this.cut = -1; // the link that broke
    this.quiet = 0;
    this.jitter = this.points.map((_, i) => (i % 2 ? 0.785 : -0.785) + Math.sin(i * 12.9898) * 0.14);
  }

  get last() { return this.points.length - 1; }
  hold(i, at) {
    const pin = this.pins.get(i);
    if (!pin) this.pins.set(i, at.clone());
    else if (pin.distanceToSquared(at) > 1e-8) pin.copy(at);
    else return;
    this.quiet = 0;
  }
  // The lock is open: it slips out of the ring too
  letGo(first, last = first) {
    for (let i = first; i <= last; i++) this.pins.delete(i);
    this.quiet = 0;
  }
  kick(i, x, y, z) { // metres a second
    const { x: px, y: py, z: pz } = this.points[i];
    this.old[i].set(px - x * TICK, py - y * TICK, pz - z * TICK);
    this.quiet = 0;
  }
  // How far the pull goes: 0 = it hangs loose, 1 = as tight as it can be
  get tight() {
    const from = this.points[this.below];
    return Math.max(0, Math.min(1, 1 - (this.long - from.distanceTo(this.points[this.last])) / 0.35));
  }

  tick(room, body) {
    const { points, old, rest, pins, cut, last } = this;
    let most = 0;
    for (let i = 0; i <= last; i++) {
      const p = points[i], o = old[i], pin = pins.get(i);
      if (pin) {
        o.copy(p);
        p.copy(pin);
        continue;
      }
      const vx = (p.x - o.x) * 0.992, vy = (p.y - o.y) * 0.992, vz = (p.z - o.z) * 0.992;
      most = Math.max(most, Math.abs(vx), Math.abs(vy), Math.abs(vz));
      o.copy(p);
      (p.x += vx), (p.y += vy - 9.8 * TICK * TICK), (p.z += vz);
    }
    for (let sweep = 0; sweep < SWEEPS; sweep++) {
      const back = sweep % 2;
      for (let k = 0; k < last; k++) {
        const i = back ? last - 1 - k : k;
        if (i === cut) continue;
        const p = points[i], q = points[i + 1], dx = q.x - p.x, dy = q.y - p.y, dz = q.z - p.z, far = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1e-6;
        const wp = pins.has(i) ? 0 : 1, wq = pins.has(i + 1) ? 0 : 1;
        if (!(wp + wq)) continue;
        const off = (far - rest[i]) / far / (wp + wq);
        (p.x += dx * off * wp), (p.y += dy * off * wp), (p.z += dz * off * wp);
        (q.x -= dx * off * wq), (q.y -= dy * off * wq), (q.z -= dz * off * wq);
      }
    }
    for (let i = 0; i <= last; i++) if (!pins.has(i)) room(points[i], old[i]), body && i > this.below && i < last - 3 && body(points[i]);
    this.quiet = most < 0.00035 ? this.quiet + 1 : 0;
  }
}

// What a link can lie on or lean against: floor, platform, the walls and the low pipe on the left
export function roomOf(platform) {
  const R = platform.radius + 0.05, top = platform.y + LIES;
  return (p, o) => {
    let floor = LIES;
    const x = p.x - platform.x, z = p.z - platform.z, far = Math.hypot(x, z);
    if (far < R && p.y < top) {
      if (top - p.y < (R - far) * 1.5 + 0.02 || Math.hypot(o.x - platform.x, o.z - platform.z) < R - 0.02) floor = top;
      else (p.x = platform.x + (x / far) * R), (p.z = platform.z + (z / far) * R);
    }
    if (p.y < floor) {
      p.y = floor;
      (o.x += (p.x - o.x) * 0.22), (o.z += (p.z - o.z) * 0.22), (o.y = p.y); // iron on concrete slides badly
    }
    if (p.x < -5.42) p.x = -5.42;
    else if (p.x > 5.42) p.x = 5.42;
    if (p.z > 7.42) p.z = 7.42;
    else if (p.z < -7.42 && (p.x < -3 || p.x > 2)) p.z = -7.42;
    if (p.x < -4.7 && p.z > -2.8 && p.y < 1.3) {
      const dx = p.x + 5, dy = p.y - 0.95, near = Math.hypot(dx, dy);
      if (near < 0.24 && near > 1e-4) (p.x = -5 + (dx / near) * 0.24), (p.y = 0.95 + (dy / near) * 0.24), (o.z += (p.z - o.z) * 0.2);
    }
  };
}

// For feet: the part of a chain that lies on the floor or on the platform. It moves, so it is looked up fresh every time.
export function asLine(rope, floor) {
  const best = { x: 0, y: 0, z: 0, nx: 1, nz: 0, d: 0 };
  let low = [], seen = -1;
  const line = {
    thin: true, climb: false, radius: RADIUS, rope,
    // Which links lie: worked out once for every picture
    refresh(now) {
      if (now === seen) return;
      seen = now;
      low = [];
      const { points, cut } = rope;
      for (let i = 1; i < points.length; i++) if (i - 1 !== cut && points[i].y - floor(points[i].x, points[i].z) < 0.3 && points[i - 1].y - floor(points[i - 1].x, points[i - 1].z) < 0.3) low.push(i);
    },
    near(x, z) {
      best.d = 99;
      const { points } = rope;
      for (const i of low) {
        const p = points[i - 1], q = points[i], ex = q.x - p.x, ez = q.z - p.z, long = ex * ex + ez * ez || 1e-9;
        const t = Math.max(0, Math.min(1, ((x - p.x) * ex + (z - p.z) * ez) / long)), px = p.x + ex * t, pz = p.z + ez * t, d = Math.hypot(x - px, z - pz);
        if (d < best.d) {
          const root = Math.sqrt(long);
          (best.d = d), (best.x = px), (best.z = pz), (best.y = p.y + (q.y - p.y) * t), (best.nx = -ez / root), (best.nz = ex / root);
        }
      }
      return best;
    },
    far: (x, z) => line.near(x, z).d - RADIUS,
    height: (x, z) => line.near(x, z).y + LIES,
  };
  return line;
}

// All chains together: one mesh for the links, one for the soft shadows under them
export class Chains {
  constructor(scene, link, material, shadowMaterial, room) {
    Object.assign(this, { scene, link, material, shadowMaterial, room, ropes: [], left: 0 });
  }

  add(rope) {
    this.ropes.push(rope);
    return rope;
  }

  // Once, when all ropes are there
  build(floor) {
    this.floor = floor;
    const count = this.ropes.reduce((sum, rope) => sum + rope.points.length, 0);
    this.links = new THREE.InstancedMesh(this.link, this.material, count);
    const soft = new THREE.PlaneGeometry(0.34, 0.34).rotateX(-Math.PI / 2);
    this.shadows = new THREE.InstancedMesh(soft, this.shadowMaterial, count);
    this.links.frustumCulled = this.shadows.frustumCulled = false;
    this.scene.add(this.shadows, this.links);
  }

  // Let them hang until they are calm, before anyone looks
  settle(seconds, body) {
    for (let t = 0; t < seconds; t += TICK) for (const rope of this.ropes) rope.tick(this.room, body);
    for (const rope of this.ropes) rope.quiet = 0;
    this.draw(true);
  }

  update(dt, body) {
    this.left = Math.min(this.left + dt, 0.05);
    let moved = false;
    while (this.left >= TICK) {
      this.left -= TICK;
      for (const rope of this.ropes) if (rope.quiet < ASLEEP) rope.tick(this.room, body), (moved = true);
    }
    if (moved) this.draw();
  }

  draw() {
    let n = 0;
    const { links, shadows } = this;
    for (const rope of this.ropes) {
      const { points, cut, jitter } = rope;
      c.set(1, 0, 0); // a direction across the chain, carried along from link to link so that nothing spins
      for (let i = 0; i < points.length; i++, n++) {
        const p = points[i], before = i && i - 1 !== cut ? points[i - 1] : p, after = i + 1 < points.length && i !== cut ? points[i + 1] : p;
        a.subVectors(after, before);
        if (a.lengthSq() < 1e-9) a.set(0, 1, 0);
        a.normalize();
        c.addScaledVector(a, -c.dot(a));
        if (c.lengthSq() < 1e-4) c.set(a.y, a.z, a.x).addScaledVector(a, -(a.y * a.x + a.z * a.y + a.x * a.z));
        c.normalize();
        b.crossVectors(a, c);
        const cos = Math.cos(jitter[i]), sin = Math.sin(jitter[i]);
        const yx = c.x * cos + b.x * sin, yy = c.y * cos + b.y * sin, yz = c.z * cos + b.z * sin;
        m.set(a.x, yx, a.y * yz - a.z * yy, p.x, a.y, yy, a.z * yx - a.x * yz, p.y, a.z, yz, a.x * yy - a.y * yx, p.z, 0, 0, 0, 1);
        links.setMatrixAt(n, m);
        const floor = this.floor(p.x, p.z), high = p.y - floor;
        if (high > 0.5) shadows.setMatrixAt(n, gone);
        else shadows.setMatrixAt(n, m.makeScale(1 - high * 1.6, 1, 1 - high * 1.6).setPosition(p.x, floor + 0.006 + 0.0004 * (n % 7), p.z));
      }
    }
    links.instanceMatrix.needsUpdate = shadows.instanceMatrix.needsUpdate = true;
  }
}
