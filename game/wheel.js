// The wheel that comes out of the watch: a face for every monster in it. While it is open the game nearly stands still.
// With the mouse he points in a direction and clicks, a number takes its monster at once, a finger touches the face.
// Whoever holds the key (or the button on the phone) points and lets go. The face in the middle is his own: back to himself.
// main.js says when it may open, and what a choice does.
import * as THREE from "three";

export const HOLD = 450; // thousandths of a second: a key that was down longer and points at a face chooses it when it comes up. After a shorter press the wheel stays
const SLOW = 0.08, OPENS = 0.42, CLOSES = 0.16; // how fast the time goes while it is open, and the seconds it takes to come out and to go back
const WINDOW = 0.385; // the round window of a face as a share of its picture (scripts/72_cut_faces.py)
const SMALL = 0.62; // the wheel with two monsters, as a share of the full wheel with ten (Osama: the faces were huge)
const NEAR = 0.17, FAR = 0.66; // a mouse closer to the middle means the middle, further out it means nothing. Shares of the size of the wheel
const LAMPS = 10; // the watch has ten, one for every monster it can hold
const smooth = (t) => (t = Math.max(0, Math.min(1, t))) * t * (3 - 2 * t);
const springy = (t) => 1 + 2.3 * (t - 1) ** 3 + 1.3 * (t - 1) ** 2; // runs a little past its end and comes back
const SVG = "http://www.w3.org/2000/svg";
const v = new THREE.Vector3();

function draw(parent, kind, values = {}) {
  const part = document.createElementNS(SVG, kind);
  for (const [name, value] of Object.entries(values)) part.setAttribute(name, value);
  parent.append(part);
  return part;
}

export class Wheel {
  // names: all monsters in the order of their numbers. game: { label(name), choose(name), sound, calm }
  constructor(root, names, game) {
    Object.assign(this, game, { root, names, on: false, out: 0, aimed: null, at: { x: 0, y: 0 }, shown: [], finger: null });
    this.svg = draw(root, "svg", { "aria-hidden": "true" });
    const light = draw(draw(this.svg, "defs"), "linearGradient", { id: "beam", gradientUnits: "userSpaceOnUse" });
    draw(light, "stop", { offset: 0, "stop-color": "#ffb066", "stop-opacity": 0.75 });
    draw(light, "stop", { offset: 0.35, "stop-color": "#e0792f", "stop-opacity": 0.24 });
    draw(light, "stop", { offset: 1, "stop-color": "#e0792f", "stop-opacity": 0 });
    this.light = light;
    const glow = draw(this.svg.firstChild, "radialGradient", { id: "glow" });
    for (const [offset, much] of [[0, 1], [0.25, 0.8], [0.5, 0.25], [1, 0]]) draw(glow, "stop", { offset, "stop-color": offset < 0.2 ? "#fff3e2" : "#ffa851", "stop-opacity": much });
    this.beam = draw(this.svg, "path", { fill: "url(#beam)" });
    this.ring = draw(this.svg, "circle", { class: "ring" });
    this.line = draw(this.svg, "line", { class: "line" });
    this.lamps = Array.from({ length: LAMPS }, () => draw(this.svg, "path", { class: "lamp" }));
    this.source = draw(this.svg, "circle", { class: "source", fill: "url(#glow)" });
    this.dot = draw(this.svg, "circle", { class: "dot", r: 5 });
    this.help = Object.assign(document.createElement("div"), { className: "note help" });
    root.append(this.help);
    this.faces = Object.fromEntries(["hero", ...names].map((name, i) => [name, this.makeFace(name, i)]));
    root.addEventListener("pointermove", (event) => this.finger === null && event.pointerType !== "touch" && this.point(event.clientX, event.clientY));
    root.addEventListener("pointerdown", (event) => {
      event.preventDefault(); // the canvas keeps the keys
      if (!this.on || this.finger !== null) return;
      if (event.button > 0) return this.close();
      const touch = event.pointerType === "touch";
      if (!touch && document.pointerLockElement) return; // the click of a held mouse goes to the canvas (main.js)
      this.point(event.clientX, event.clientY, touch);
      if (!this.aimed) return this.close();
      Object.assign(this, { finger: event.pointerId, touch, tap: true });
    });
    addEventListener("pointermove", (event) => this.on && event.pointerId === this.finger && this.point(event.clientX, event.clientY, this.touch));
    for (const kind of ["pointerup", "pointercancel"]) addEventListener(kind, (event) => event.pointerId === this.finger && this.release(event));
  }

  makeFace(name, i) {
    const face = document.createElement("button"), picture = new Image(), title = document.createElement("span");
    Object.assign(face, { type: "button", className: "face", tabIndex: -1 }).dataset.name = name;
    face.setAttribute("aria-label", name === "hero" ? "Back to the hero" : this.label(name));
    Object.assign(picture, { alt: "", decoding: "async", draggable: false, src: new URL(`faces/${name}.webp`, import.meta.url).href });
    title.textContent = name === "hero" ? "Back" : this.label(name);
    face.append(picture, title);
    if (i) face.append(Object.assign(document.createElement("kbd"), { textContent: i % 10 }));
    face.addEventListener("click", (event) => event.detail || this.take(name)); // detail 0: not a mouse but a screen reader
    this.root.append(face);
    return { name, face, big: 0, angle: 0 };
  }

  // now: the body he has. team: the monsters in the watch. cannot(name): true when there is no place for it here. press: the finger that opened
  // it. newest: the one that has just come into the watch
  open(now, team, cannot, press = null, newest = null) {
    if (this.on) return;
    Object.assign(this, { on: true, aimed: null, now, count: team.length, finger: press?.pointerId ?? null, touch: true, tap: false });
    this.at.x = this.at.y = 0;
    this.shown = team.map((name) => this.faces[name]);
    const first = team.length === 2 ? Math.PI : -Math.PI / 2; // two stand left and right, more begin at the top and go round like a clock
    this.shown.forEach((one, i) => (one.angle = first + (i * 2 * Math.PI) / team.length));
    this.middle = now === "hero" ? null : this.faces.hero;
    for (const one of Object.values(this.faces)) {
      one.face.hidden = !this.shown.includes(one) && one !== this.middle;
      one.face.classList.toggle("now", one.name === now);
      one.face.classList.toggle("new", one.name === newest);
      one.face.classList.toggle("cannot", one.name !== now && !one.face.hidden && cannot(one.name));
      one.face.classList.remove("aimed");
      one.big = 0;
    }
    this.lamps.forEach((lamp, i) => lamp.classList.toggle("lit", i < team.length));
    const touch = document.body.classList.contains("touch"), back = this.middle ? " · the middle: back to the hero" : "";
    this.help.innerHTML = touch ? `Touch a face${back}` : `Point and click, or press ${team.map((name) => `<kbd>${(this.names.indexOf(name) + 1) % 10}</kbd>`).join(" ")}${back} · <kbd>E</kbd> Close`;
    this.fit();
    this.root.hidden = false;
    this.root.classList.add("open");
    document.body.classList.add("choosing");
    this.sound.play("wheel", 0, 1);
  }

  close() {
    if (!this.on) return;
    Object.assign(this, { on: false, finger: null });
    this.root.classList.remove("open");
    document.body.classList.remove("choosing");
  }

  // The size of everything, so that ten faces still fit next to each other
  fit() {
    const { innerWidth: w, innerHeight: h } = window, n = Math.max(2, this.count), k = 0.92 * Math.sin(Math.PI / n);
    this.size = Math.min(0.94 * w, 0.8 * h, 560) * Math.min(1, SMALL + (1 - SMALL) * (n - 2) / 8);
    this.width = this.size * Math.min(0.36, k / (1 + k));
    this.radius = (this.size - this.width) / 2;
    this.hub = Math.min(0.125 * this.size, this.radius - 0.5 * this.width - 0.012 * this.size);
    this.x = w / 2;
    this.y = h > w ? 0.42 * h : 0.46 * h;
    this.svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
    for (const one of Object.values(this.faces)) one.face.style.width = one.face.style.height = `${(one === this.middle ? 1.7 * this.hub : this.width).toFixed(1)}px`;
    this.root.style.setProperty("--window", WINDOW);
  }

  // The mouse is held by the page: its movements add up to a direction
  turn(dx, dy) {
    if (this.out < 0.5) return; // he was still looking round when it opened
    const { at } = this, most = 0.34 * this.size;
    (at.x += dx), (at.y += dy);
    const far = Math.hypot(at.x, at.y);
    if (far > most) (at.x *= most / far), (at.y *= most / far);
    this.aim(this.nearest(at.x, at.y));
  }

  // A cursor or a finger at this place. A finger has to be on a face, a mouse only on its side of the wheel
  point(x, y, touch = false) {
    const dx = x - this.x, dy = y - this.y;
    this.at.x = this.at.y = 0;
    if (!touch) return this.aim(Math.hypot(dx, dy) > FAR * this.size ? null : this.nearest(dx, dy));
    const on = this.shown.find(({ angle }) => Math.hypot(dx - this.radius * Math.cos(angle), dy - this.radius * Math.sin(angle)) < 0.58 * this.width);
    this.aim(on ?? (this.middle && Math.hypot(dx, dy) < 1.1 * this.hub ? this.middle : null));
  }

  nearest(dx, dy) {
    if (Math.hypot(dx, dy) < NEAR * this.size) return this.middle;
    const way = Math.atan2(dy, dx), off = ({ angle }) => Math.abs(Math.atan2(Math.sin(way - angle), Math.cos(way - angle)));
    return this.shown.reduce((best, one) => (off(one) < off(best) ? one : best));
  }

  aim(one) {
    const name = one?.name ?? null;
    if (name === this.aimed) return;
    this.faces[this.aimed]?.face.classList.remove("aimed");
    one?.face.classList.add("aimed");
    this.aimed = name;
    if (one) this.sound.play("tick", 0, 0.5);
  }

  take(name = this.aimed) {
    this.close();
    if (name) this.choose(name);
  }

  // The finger or the key comes up. What it points at is chosen. After a short tap on the button the wheel stays
  // The finger that opened it may come up anywhere: the wheel stays, however long the press was
  release({ type }) {
    this.finger = null;
    if (!this.on) return;
    if (type === "pointercancel") return this.aim(null);
    if (this.aimed) return this.take();
    if (this.tap) this.close();
  }

  get pace() { return this.on ? 1 - (1 - SLOW) * smooth(this.out * 2) : 1; }

  // dt: real seconds. heart: where on the body it comes from, seen: is that body in the picture
  update(dt, camera, heart, seen) {
    if (!this.on && !this.out) return;
    this.out = Math.max(0, Math.min(1, this.out + (this.on ? dt / OPENS : -dt / CLOSES)));
    if (!this.out) return void (this.root.hidden = true);
    const { innerWidth: w, innerHeight: h } = window, { x, y, radius, hub, out, on, calm } = this, still = calm.matches;
    heart.getWorldPosition(v).project(camera);
    let fromX = w / 2, fromY = 0.82 * h;
    if (seen && v.z < 1 && Math.abs(v.x) < 1 && Math.abs(v.y) < 1) (fromX = ((v.x + 1) / 2) * w), (fromY = ((1 - v.y) / 2) * h);
    if (still) (fromX = x), (fromY = y);
    const much = smooth(out * (on ? 1.6 : 1));
    this.root.style.setProperty("--much", much.toFixed(3));
    const all = this.middle ? [...this.shown, this.middle] : this.shown;
    all.forEach((one, i) => {
      const late = still ? 0 : (0.35 * i) / all.length, t = on ? Math.max(0, Math.min(1, (out - late) / (1 - 0.35))) : out, k = still ? 1 : on ? springy(t) : smooth(t);
      const far = one === this.middle ? 0 : radius * k, angle = one.angle - 1.1 * (1 - Math.min(1, k));
      one.big += ((one.name === this.aimed) - one.big) * (1 - Math.exp(-dt * 22));
      const px = fromX + (x - fromX) * Math.min(1, k) + far * Math.cos(angle), py = fromY + (y - fromY) * Math.min(1, k) + far * Math.sin(angle);
      one.face.style.transform = `translate(${px.toFixed(1)}px, ${py.toFixed(1)}px) translate(-50%, -50%) scale(${Math.max(0.02, k * (1 + (one === this.middle ? 0.1 : 0.14) * one.big)).toFixed(3)})`;
      one.face.style.opacity = Math.min(1, 1.6 * (still ? out : t)).toFixed(2);
    });
    // The light: from the watch to the wheel, the ring under the faces, and the ten lamps of the dial around the middle
    const cx = fromX + (x - fromX) * much, cy = fromY + (y - fromY) * much, long = Math.hypot(x - fromX, y - fromY), wide = 0.8 * radius * much;
    this.beam.style.display = long > 0.5 * hub ? "" : "none";
    if (long) {
      const ax = -(y - fromY) / long, ay = (x - fromX) / long;
      this.beam.setAttribute("d", `M${fromX - 3 * ax} ${fromY - 3 * ay}L${cx - wide * ax} ${cy - wide * ay}L${cx + wide * ax} ${cy + wide * ay}L${fromX + 3 * ax} ${fromY + 3 * ay}Z`);
      for (const [name, value] of [["x1", fromX], ["y1", fromY], ["x2", fromX + (cx - fromX) * 1.02 + 0.01], ["y2", fromY + (cy - fromY) * 1.02]]) this.light.setAttribute(name, value);
    }
    for (const [part, r] of [[this.ring, radius * much], [this.source, 12 + 16 * much]]) part.setAttribute("r", Math.max(0, r).toFixed(1));
    this.ring.setAttribute("cx", cx), this.ring.setAttribute("cy", cy);
    this.source.setAttribute("cx", fromX), this.source.setAttribute("cy", fromY);
    const r = 1.13 * hub * much, step = (2 * Math.PI) / LAMPS;
    this.lamps.forEach((lamp, i) => {
      const [a, b] = [i * step - Math.PI / 2 - 0.36 * step, i * step - Math.PI / 2 + 0.36 * step];
      lamp.setAttribute("d", `M${cx + r * Math.cos(a)} ${cy + r * Math.sin(a)}A${r} ${r} 0 0 1 ${cx + r * Math.cos(b)} ${cy + r * Math.sin(b)}`);
    });
    // Where a held mouse points
    const { at } = this, held = Boolean(document.pointerLockElement) && on;
    this.dot.style.display = this.line.style.display = held ? "" : "none";
    this.dot.setAttribute("cx", x + at.x), this.dot.setAttribute("cy", y + at.y);
    for (const [name, value] of [["x1", x], ["y1", y], ["x2", x + at.x], ["y2", y + at.y]]) this.line.setAttribute(name, value);
  }
}
