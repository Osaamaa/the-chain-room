// Jumping. He bends his knees, pushes himself off, pulls his legs up in the air and lands softly. Out of a run he leaves the floor
// with one foot and runs on with the other. This file keeps the time and the height, and says what legs, back and arms do then.
// main.js moves the body, feet.js puts the legs where they are wanted (fly, touch).
const PULL = 9.8; // metres a second faster every second on the way down
const clamp = (t) => Math.max(0, Math.min(1, t)), smooth = (t) => ((t = clamp(t)), t * t * (3 - 2 * t)), round = (t) => t - Math.floor(t);

// The way through the air as shares: -1 = he leaves the floor, 0 = highest, 1 = he is down again. In between, each value goes gently from one line to the next
function between(rows, s) {
  const i = rows.findIndex(([at]) => at > s);
  if (i < 0) return rows.at(-1).slice(1);
  if (!i) return rows[0].slice(1);
  const [a, b] = [rows[i - 1], rows[i]], t = smooth((s - a[0]) / (b[0] - a[0]));
  return a.slice(1).map((v, k) => v + (b[k + 1] - v) * t);
}
// Share of the way, how long the leg is (1 = straight, 0 = as far up as it is pulled, "tuck"), radians it swings forwards, radians the toes point down
const BOTH = [[-1, 1, -0.1, 0.95], [-0.5, 0.45, 0.14, 0.6], [0.1, 0, 0.2, 0.35], [0.7, 0.72, 0.1, 0.16], [1, 0.9, 0.03, 0.04]];
const PUSHED = [[-1, 1, -0.42, 0.85], [-0.4, 0.2, -0.6, 0.8], [0.3, 0, -0.34, 0.6], [1, 0.1, 0.02, 0.4]]; // the foot he left the floor with
const LEADS = [[-1, 0, 0.72, 0.3], [-0.3, 0, 0.7, 0.3], [0.45, 0.6, 0.5, 0.12], [1, 0.92, 0.28, -0.08]]; // the one he comes down on
// Radians: how far the arms swing forwards and up, how far they go out, how far the back bends forwards
const ARMS = [[-1, 1.5, 0.15, -0.06], [-0.4, 1.35, 0.4, 0.06], [0.3, 0.8, 0.5, 0.14], [1, 0.45, 0.3, 0.2]];
const RUNS = [[-1, 0.15, 0.05, 0.02], [0, 0.3, 0.35, 0.06], [1, 0.05, 0.15, 0.12]];

export class Jump {
  // high: metres his body rises, tuck: metres he pulls his feet up on top of that. bends, pushes: seconds down and up again before he
  // leaves the floor, sinks: metres he goes down for it. soft: how softly his knees take the landing (small = soft, a stiff leg has 13),
  // rests: seconds until he can do something else after it. swings: how much of the swing of the arms he makes.
  constructor(creature, numbers) {
    Object.assign(this, { creature, soft: 8, swings: 1 }, numbers);
    this.stop();
  }

  stop() {
    Object.assign(this, { stage: null, time: 0, up: 0, left: 0, runs: false, first: null, sink: 0, bow: 0, arms: 0, out: 0, hard: 0 });
  }

  get flies() { return this.stage === "air"; }
  get on() { return this.stage === "bend" || this.stage === "air" || (this.stage === "land" && this.time < this.rests); } // he cannot do anything else now
  get speed() { return Math.sqrt(2 * PULL * this.high); } // metres a second upwards when he leaves the floor
  get share() { return this.flies ? Math.min(1, (2 * this.time) / Math.max(1e-3, this.time + this.left) - 1) : -1; }

  // runs: he jumps out of a run
  start(runs) {
    Object.assign(this, { stage: "bend", time: 0, up: 0, runs, first: null });
    [this.down, this.upwards, this.deep] = [this.bends, this.pushes, this.sinks];
    if (runs) this.pickFoot();
  }

  // He went over an edge. left: seconds until he is down
  fall(runs, left) {
    Object.assign(this, { stage: "air", time: left, left, up: 0, runs, first: null });
    if (runs) this.pickFoot(true);
  }

  // The foot that carries him now, or the next one that does, is the one he pushes himself off with. at: the round of the legs he is in,
  // off: where that foot leaves the floor, lands: where the other one comes down
  pickFoot(already = false) {
    const { walk, feet, tempo, runSpeed, run } = this.creature, now = round(walk.time / walk.getClip().duration);
    const until = feet.both.map((f) => (round(now - f.run.land) < f.run.carries ? 0 : 1) - round(now - f.run.land) + f.run.carries); // of a round
    const k = until[0] < until[1] ? 0 : 1, rounds = Math.max(1, tempo / (runSpeed * run.getClip().duration));
    this.first = feet.both[1 - k].side;
    this.at = now;
    this.off = already ? now : now + until[k];
    this.lands = this.off + round(feet.both[1 - k].run.land - this.off);
    if (already) return;
    const long = Math.max(0.07, Math.min(0.13, until[k] / rounds));
    [this.down, this.upwards, this.deep] = [long * 0.5, long * 0.5, Math.min(0.05, this.sinks)];
  }

  // How far the legs are in their round, while he jumps out of a run
  get phase() {
    if (this.flies) return this.off + (this.lands - this.off) * clamp((this.share + 1) / 2);
    return this.at + (this.off - this.at) * clamp(this.time / (this.down + this.upwards));
  }

  // One moment. y: how high he is, floor: what is under him, most: how high he can get here. Gives back how high he is now
  move(dt, y, floor, most) {
    this.time += dt;
    if (this.stage === "bend") {
      const { time, down, upwards, deep } = this;
      this.sink = deep * (time < down ? smooth(time / down) : 1 - clamp((time - down) / upwards) ** 2);
      if (time < down + upwards) return floor;
      Object.assign(this, { stage: "air", time: 0, up: this.speed, sink: 0 });
    }
    if (!this.flies) {
      if (this.stage === "land" && this.time > 0.6 + this.rests) this.stage = null;
      return floor;
    }
    this.up -= PULL * dt;
    y += this.up * dt;
    if (y > most) (y = Math.max(floor, most)), (this.up = Math.min(0, this.up)); // his head is at the ceiling
    if (this.up <= 0 && y <= floor) {
      Object.assign(this, { stage: "land", time: 0, hard: -this.up });
      return floor;
    }
    this.left = (this.up + Math.sqrt(Math.max(0, this.up ** 2 + 2 * PULL * (y - floor)))) / PULL;
    return Math.max(y, floor - this.tuck);
  }

  // What back and arms do now. They follow a little late, as in a real body
  pose(dt) {
    let arms = 0, out = 0, bow = 0;
    const { stage, time, runs, share } = this;
    if (stage === "bend" && !runs) {
      const back = time < this.down ? smooth(time / this.down) : 1 - 1.6 * smooth((time - this.down) / this.upwards);
      [arms, out, bow] = [-0.95 * back, 0.12, 0.42 * clamp(back)];
    } else if (stage === "air") [arms, out, bow] = between(runs ? RUNS : ARMS, share);
    else if (stage === "land") {
      const much = 1 - smooth(time / (runs ? 0.25 : 0.3 + this.rests)), hard = Math.min(1.4, this.hard / 4);
      [arms, out, bow] = [0.25 * much, 0.2 * much, (runs ? 0.14 : 0.42) * hard * much];
    }
    const k = 1 - Math.exp(-dt * (stage === "bend" ? 26 : 13));
    this.arms += (this.swings * arms - this.arms) * k;
    this.out += (this.swings * out - this.out) * k;
    this.bow += (bow - this.bow) * k;
  }

  // Where a leg is wanted in the air: { long: share of its whole length, swing, tip }. least: how short it is when it is pulled up
  leg(f) {
    const [long, swing, tip] = between(!this.runs ? BOTH : f.side === this.first ? LEADS : PUSHED, this.share), least = 0.985 - this.tuck / f.long;
    return { long: least + (0.99 - least) * long, swing, tip };
  }
}
