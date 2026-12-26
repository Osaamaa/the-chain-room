// A guard and everything he does. He walks his round, and his torch is his eye: what it lights up he sees.
// He hears people run. Whoever he is sure about he chases, and when he loses sight he looks at the last place before he goes back to his round.
// guard_body.js moves his body. This file belongs to no room: a room gives him his numbers and his round (parts/guard_hall.parts.json), tells him
// where walls are, and does what his baton does (guard_hall.js: solid, sees, open, inside, wayTo, pushOut, touches, form, loud, batonHits, spotted, lost).
import * as THREE from "three";
import { at } from "./grey.js";
import { GuardBody, LIES } from "./guard_body.js";

const DOWNWARDS = 0.07; // radians: the torch points a little to the floor
const WINDS = 32; // radians a second faster every second: how his turns begin and end
const SHOCK = 0.8, DIES = 0.9; // seconds he stands and shakes before he falls, and seconds his lights flicker after a blow, when it is the end of him (stays_down)
const SWEEP = 0.95; // radians he turns his chest to each side when he looks round
const v = new THREE.Vector3(), w = new THREE.Vector3();
const wrap = (angle) => Math.atan2(Math.sin(angle), Math.cos(angle)), mix = (a, b, t) => a + (b - a) * Math.max(0, Math.min(1, t)), smooth = (t) => ((t = Math.max(0, Math.min(1, t))), t * t * (3 - 2 * t));

// ? and ! over his head, also through a wall
class Sign extends THREE.Sprite {
  constructor() {
    super(new THREE.SpriteMaterial({ depthTest: false, depthWrite: false, toneMapped: false, transparent: true }));
    this.letters = Object.fromEntries([["?", "#ffc24a"], ["!", "#ff4a38"]].map(([letter, colour]) => [letter, this.draw(letter, colour)]));
    this.material.map = this.letters["?"];
    this.scale.setScalar(0.5);
    this.position.y = 2.2;
    this.renderOrder = 9;
  }

  draw(text, colour) {
    const paper = Object.assign(document.createElement("canvas"), { width: 128, height: 128 }), pen = paper.getContext("2d");
    pen.font = '800 112px "Segoe UI", sans-serif';
    pen.textAlign = "center";
    pen.textBaseline = "middle";
    pen.lineWidth = 14;
    pen.strokeStyle = "rgb(12 13 15 / .85)";
    pen.strokeText(text, 64, 70);
    pen.fillStyle = colour;
    pen.fillText(text, 64, 70);
    const map = new THREE.CanvasTexture(paper);
    map.colorSpace = THREE.SRGBColorSpace;
    return map;
  }

  show(letter) {
    this.visible = Boolean(letter);
    if (!letter || this.material.map === this.letters[letter]) return;
    this.material.map = this.letters[letter];
    this.material.needsUpdate = true;
  }
}

// ---------------------------------------------------------------- what he does
// mode: walks (his round), wonders (something was there: he stops and turns to it), checks (he goes there), looks (round, at the last place),
// chases, down (Haddad hit him), dark (Saeq took the current from his torch and his baton)
export class Guard {
  // hall: guard_hall.js, numbers: "guard" in the parts file, route: his round, model: models/guard.glb
  constructor(hall, numbers, route, first, model, shadow) {
    Object.assign(this, { hall, numbers, first, route: route.map((stop) => ({ ...stop, at: at([...stop.at, 0]) })) });
    this.form = { radius: numbers.radius, height: numbers.height };
    this.figure = new GuardBody(model, shadow);
    this.sign = new Sign();
    this.figure.body.add(this.sign);
    this.later = this.later.bind(this);
    this.position = this.figure.body.position;
    this.velocity = new THREE.Vector3();
    this.eye = new THREE.Vector3(); // the torch
    this.ray = new THREE.Vector3(0, 0, -1); // where it points
    this.last = new THREE.Vector3(); // where he saw or heard somebody last
    this.goal = new THREE.Vector3();
    this.way = [];
    this.solid = hall.solid("guard", new THREE.Box3(new THREE.Vector3(-numbers.radius, 0, -numbers.radius), new THREE.Vector3(numbers.radius, numbers.height, numbers.radius)), "guard", false, "cylinder");
    this.reset();
  }

  // Back on his round, as if nothing had been. stop: which place of it he has just reached
  reset(stop = this.first) {
    const from = this.route[stop % this.route.length].at, to = this.route[(stop + 1) % this.route.length].at;
    Object.assign(this, { mode: "walks", time: 0, clock: 0, stop: (stop + 1) % this.route.length, pause: 0, notice: 0, seen: 0, knows: 0, gaze: 0, turn: Math.atan2(from.x - to.x, from.z - to.z), blow: null, wait: 0, lies: 0, power: 1, shakes: 0, planned: 0, aim: 0, spin: 0, quick: 0, hurt: 0 });
    this.aim = this.turn;
    this.figure.calmDown();
    this.position.copy(from);
    this.velocity.set(0, 0, 0);
    this.way.length = 0;
    this.stand(true);
    this.pose(0);
  }

  get gone() { return this.numbers.stays_down && !this.awake; } // he will not get up again
  get awake() { return this.mode !== "down" && this.mode !== "dark"; }
  get says() { return !this.awake ? null : this.mode === "chases" ? "!" : this.mode === "walks" ? null : "?"; }
  get yaw() { return this.turn + this.gaze; }

  go(mode) {
    this.mode = mode;
    this.time = 0;
    this.way.length = 0;
  }

  // ---------------------------------------------------------------- eyes and ears
  // How much of the player his torch shows him, 0 to 1. The same cone, the same length and the same shadows as the light one sees (guard_hall.js)
  look() {
    const { hall, numbers: { sees }, eye } = this, { player } = hall, { x, y, z } = player.position, { height, radius } = hall.form(), dx = x - eye.x, dz = z - eye.z, far = Math.hypot(dx, dz);
    this.far = far;
    if (!this.awake || hall.hidden || far > sees.far + radius) return 0;
    const off = Math.abs(wrap(Math.atan2(-dx, -dz) - this.yaw)), half = THREE.MathUtils.degToRad(sees.half), side = radius * 0.7;
    if (off > half + Math.atan2(side, far) && !(far < sees.near + radius && off < 1.5)) return 0;
    let open = 0;
    for (const [aside, high] of [[0, 0.88], [0, 0.55], [0, 0.2], [-side, 0.6], [side, 0.6]]) if (hall.sees(eye, v.set(x + (dz / far) * aside, y + height * high, z - (dx / far) * aside))) open++;
    return open / 5;
  }

  // Somebody runs, lands or breaks something. radius: how far one hears it
  hear(place, radius) {
    if (!this.awake || this.mode === "chases" || Math.hypot(place.x - this.position.x, place.z - this.position.z) > radius) return;
    this.last.copy(place).y = 0;
    if (this.mode !== "wonders" && this.mode !== "checks") this.wonder(); // on his way already: only the place is new
  }

  wonder() {
    this.go("wonders");
    this.hall.sound.play("huh", 0, this.hall.loud(this.position, 14));
  }

  spot() {
    this.go("chases");
    this.notice = 1;
    this.knows = this.numbers.chase.knows;
    this.hall.sound.play("spotted");
    this.hall.spotted();
  }

  // ---------------------------------------------------------------- what others do to him
  // A blow that nobody stands. from: where it came from
  knock(from) {
    const { x, z } = this.position;
    this.turn = this.aim = Math.atan2(x - from.x, z - from.z); // he looks at whoever it was, and falls on his back
    this.velocity.set(x - from.x, 0, z - from.z).setLength(4.6);
    this.last.copy(from).y = 0;
    this.fall();
  }

  fall() {
    if (this.awake) this.hurt = 0;
    this.go("down");
    Object.assign(this, { blow: null, notice: 0, seen: 0, knows: 0, gaze: 0 });
    this.stand(false);
  }

  // The current leaves his torch and his baton. When it is the end of him, it goes through him first
  short() {
    if (this.mode === "down" || this.gone) return;
    this.hurt = 0;
    this.go("dark");
    Object.assign(this, { blow: null, notice: 0, seen: 0, knows: 0 });
  }

  // Whether bodies bump into him: not while he lies on the floor
  stand(up) {
    const { solids } = this.hall, i = solids.indexOf(this.solid);
    if (up && i < 0) solids.push(this.solid);
    else if (!up && i >= 0) solids.splice(i, 1);
  }

  // ---------------------------------------------------------------- moving
  // One moment on the way to a place, round everything that stands there. Returns how far it still is
  walkTo(place, speed, turn, dt) {
    const { position, hall, way } = this, to = hall.inside(this.goal.copy(place));
    if (!way.length || (this.planned -= dt) < 0 || way.at(-1).distanceToSquared(to) > 0.3) (this.way = hall.wayTo(position, to)), (this.planned = 0.5);
    this.way.at(-1).copy(to);
    while (this.way.length > 1 && Math.hypot(this.way[0].x - position.x, this.way[0].z - position.z) < 0.12) this.way.shift();
    const next = this.way[0], dx = next.x - position.x, dz = next.z - position.z, far = Math.hypot(dx, dz), left = Math.hypot(to.x - position.x, to.z - position.z);
    if (left < 0.1) return this.halt(dt), left;
    const off = this.turnTo(Math.atan2(-dx, -dz), turn, dt), fast = speed * Math.max(0, Math.min(1, 1.25 - Math.abs(off))) * (this.way.length > 1 ? 1 : Math.min(1, 0.25 + left)); // with his back to it he turns first
    this.velocity.lerp(v.set(dx / far, 0, dz / far).multiplyScalar(fast), 1 - Math.exp(-dt * 9));
    return left;
  }

  halt(dt) { this.velocity.multiplyScalar(Math.exp(-dt * 12)); }

  // Where he wants to look, and how fast he may turn there. steer() does it, once a picture
  turnTo(yaw, speed) {
    this.aim = yaw;
    this.quick = speed;
    return wrap(yaw - this.turn);
  }

  // No body turns at full speed at once: his legs would have to jump after it
  steer(dt) {
    if (!dt) return;
    const left = this.quick ? wrap(this.aim - this.turn) : 0, wish = Math.sign(left) * Math.min(this.quick, Math.sqrt(2 * WINDS * 0.7 * Math.abs(left)), Math.abs(left) / dt), most = WINDS * dt;
    this.spin += Math.max(-most, Math.min(most, wish - this.spin));
    this.turn += this.spin * dt;
    if (!this.quick) this.aim = this.turn;
    this.quick = 0;
  }

  // Where he will be in so many seconds, for his feet
  later(seconds) {
    const { position: { x, z }, velocity: { x: vx, z: vz }, turn, spin, aim } = this, left = wrap(aim - turn), goes = spin * seconds;
    return { x: x + vx * seconds, z: z + vz * seconds, yaw: turn + (Math.abs(goes) > Math.abs(left) ? left : goes), vx, vz, stop: 0 };
  }

  gazeTo(goal, dt, quick = 4) { this.gaze += (goal - this.gaze) * (1 - Math.exp(-dt * quick)); }

  // Never into somebody, and never into a wall
  move(dt) {
    const { position, velocity, hall, form } = this, { player } = hall, near = form.radius + hall.form().radius + 0.06, dx = player.position.x - position.x, dz = player.position.z - position.z, far = Math.hypot(dx, dz);
    if (far < near + 0.1 && far > 1e-3 && this.solid && this.mode !== "down") {
      const into = (velocity.x * dx + velocity.z * dz) / far;
      if (into > 0) (velocity.x -= (into * dx) / far), (velocity.z -= (into * dz) / far);
      if (this.mode !== "chases" && this.awake && !hall.hidden) (this.notice = 1), this.last.copy(player.position); // he has walked into somebody
    }
    const { x, z } = position;
    position.addScaledVector(velocity, dt);
    hall.pushOut(position, form, this.solid);
    hall.inside(position);
    if (this.mode === "down") { // he falls on his back: not through a wall, it pushes him forwards again
      v.set(position.x + LIES * Math.sin(this.turn), 0, position.z + LIES * Math.cos(this.turn));
      position.add(hall.inside(w.copy(v)).sub(v).multiplyScalar(1 - Math.exp(-dt * 14)));
      hall.inside(position);
    }
    return dt ? Math.hypot(position.x - x, position.z - z) / dt : 0;
  }

  // ---------------------------------------------------------------- every picture
  update(dt) {
    const { numbers, hall } = this, { sees, speed, turn, chase } = numbers, { player } = hall;
    if (this.gone && this.mode === "down" && this.time > 4) return; // he lies there, and nothing about him changes any more
    this.time += dt;
    this.hurt += dt;
    this.clock += dt;
    this.wait = Math.max(0, this.wait - dt);
    this.seen = this.look();
    if (this.seen > 0.25) {
      const near = Math.max(0, Math.min(1, (this.far - 1.5) / (sees.far - 1.5)));
      this.notice = Math.min(1, this.notice + (dt * this.seen) / mix(...sees.seconds, near));
      this.last.copy(player.position).y = 0;
      this.knows = chase.knows;
    } else if ((this.knows -= dt) > 0 && this.mode === "chases" && !hall.hidden) this.last.copy(player.position).y = 0; // round the corner, but he still knows
    else if (this.mode !== "chases") this.notice = Math.max(0, this.notice - dt / sees.forgets);
    if (this.awake && this.mode !== "chases") {
      if (this.notice >= 1) this.spot();
      else if (this.notice > sees.wonders && (this.mode === "walks" || this.mode === "looks")) this.wonder();
    }

    const towards = (place) => Math.atan2(this.position.x - place.x, this.position.z - place.z), round = SWEEP * Math.sin(this.time * 1.9);
    if (this.mode === "walks") {
      const stop = this.route[this.stop];
      if (this.pause > 0) {
        this.halt(dt);
        this.gazeTo(stop.looks ? SWEEP * Math.sin(((stop.looks - this.pause) / stop.looks) * 2 * Math.PI) : 0, dt, 6);
        if ((this.pause -= dt) <= 0) this.stop = (this.stop + 1) % this.route.length;
      } else {
        this.gazeTo(0.1 * Math.sin(this.clock * 0.9), dt); // no more, or his light gets into the gaps between the lockers
        if (this.walkTo(stop.at, speed.walk, turn.walk, dt) < 0.25) stop.looks ? (this.pause = stop.looks) : (this.stop = (this.stop + 1) % this.route.length);
      }
    } else if (this.mode === "wonders") {
      this.halt(dt);
      this.gazeTo(0, dt, 8);
      this.turnTo(towards(this.last), turn.walk * 1.4, dt);
      if (this.time > 1.2) this.go("checks");
    } else if (this.mode === "checks") {
      this.gazeTo(0.3 * Math.sin(this.time * 2.2), dt);
      if (this.walkTo(this.last, speed.check, turn.walk * 1.4, dt) < 0.7 || this.time > 14) this.go("looks");
    } else if (this.mode === "looks") {
      this.halt(dt);
      this.gazeTo(round, dt, 6);
      this.turnTo(this.turn + 1.2, 0.8, dt);
      if (this.time > chase.looks) this.go("walks"), hall.lost();
    } else if (this.mode === "chases") this.hunt(dt);
    else if (this.mode === "down") {
      this.velocity.multiplyScalar(Math.exp(-dt * 3.2));
      if (this.time > numbers.down && !this.gone) this.go("looks");
    } else if (this.mode === "dark") {
      this.halt(dt);
      this.gazeTo(0.5 * Math.sin(this.time * 3), dt);
      if (this.gone) this.time > SHOCK && this.fall();
      else if (this.time > numbers.dark) this.go("looks");
    }
    if (this.awake && !hall.touches(this)) this.stand(true); // back on his feet, as soon as nobody stands where he stands

    // His lamp and his baton: they flicker out, and come back after two short tries
    const t = this.time, dies = this.mode === "dark", back = numbers.dark - 0.7;
    this.power = !dies ? 1 : t < 0.35 ? Number(Math.sin(t * 55) > 0.2) : t > back && (t - back) % 0.3 < 0.1 ? 0.7 : 0;
    this.shakes = dies ? 1 - smooth((t - 0.5) / 0.6) : 0;
    if (this.gone) { // a blow of Haddad breaks his baton, and its current goes through him too
      if (this.mode === "down") this.power = this.hurt === this.time && t < DIES ? Number(Math.sin(t * 55) > 0.2) : 0;
      this.shakes = 1 - smooth((this.hurt - SHOCK) / 0.9);
    }
    this.steer(dt);
    this.pose(dt, this.move(dt));
  }

  // He has seen somebody: after him, and the baton as soon as he is close enough
  hunt(dt) {
    const { numbers: { speed, turn, baton }, hall, position } = this, { player } = hall, near = Math.hypot(player.position.x - position.x, player.position.z - position.z) - hall.form().radius - this.form.radius, off = Math.abs(wrap(Math.atan2(position.x - player.position.x, position.z - player.position.z) - this.turn));
    this.gazeTo(0, dt, 10);
    const left = this.walkTo(this.last, speed.run, turn.run, dt);
    if (near < 0.5 && this.knows > 0) this.turnTo(Math.atan2(position.x - player.position.x, position.z - player.position.z), turn.run, dt);
    if (this.blow) {
      const before = this.blow.time;
      this.blow.time += dt;
      if (before < baton.lift && this.blow.time >= baton.lift) {
        const heavy = player.form === "haddad";
        this.wait = heavy ? baton.again_haddad : baton.again;
        if (near < baton.hits && off < 0.9 && !hall.hidden && hall.open(this)) hall.batonHits(this);
        else hall.sound.play("swish", 0, hall.loud(position, 9));
      }
      if (this.mode !== "chases") return; // his own baton has run dry
      if (this.blow.time > baton.lift) this.halt(dt * 0.6);
      if (this.blow.time > baton.lift + baton.rest) this.blow = null;
    } else if (near < baton.from && off < 0.7 && !this.wait && this.knows > 0 && !hall.hidden && hall.open(this)) (this.blow = { time: 0 }), this.figure.strike(baton.lift);
    if (this.knows <= 0 && (left < 0.6 || this.time > 25)) this.go("looks"), (this.notice = 0.3);
  }

  pose(dt, speed = 0) {
    const { figure, hall, mode, turn } = this;
    figure.body.rotation.y = turn;
    const boot = figure.act(dt, { speed, gaze: this.gaze, tense: mode !== "walks", knocked: mode === "down" ? this.time : null, long: this.gone ? Infinity : this.numbers.down, shivers: this.shakes, time: this.clock, way: { aim: this.aim, spin: this.spin, later: this.later, will: Math.hypot(this.velocity.x, this.velocity.z) } });
    if (boot) hall.sound.play("boot", 0, hall.loud(this.position, mode === "chases" ? 16 : 11));
    this.lies = figure.lies;
    figure.eye(this.eye);
    this.ray.set(-Math.sin(this.yaw), -Math.tan(DOWNWARDS), -Math.cos(this.yaw)).normalize(); // steady, whatever his chest does: the light is what he sees
    if (mode === "down" || figure.own) this.ray.lerp(figure.ray(v), figure.own).normalize(); // but when he falls it goes with him
    figure.shine(this.power, this.gone ? 3 : mode === "chases" ? 1.9 + 0.7 * Math.sin(this.clock * 47) : 0.9);
    this.sign.show(this.says);
    this.sign.position.y = 2.2 - figure.body.position.y;
    const { box, centre } = this.solid, { x, z } = this.position, r = this.form.radius;
    centre.set(x, this.form.height / 2, z);
    box.min.set(x - r, 0, z - r), box.max.set(x + r, this.form.height, z + r);
  }
}
