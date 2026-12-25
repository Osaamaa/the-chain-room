// Checks of the wheel of the watch (wheel.js). Not loaded by the game. In the console of http://localhost:8123/game/?both (a fresh page for each):
// (await import("./test_wheel.js")).choices()
import { Wheel } from "./wheel.js";

const game = window.game, { player, wheel } = game;
const button = document.getElementById("change"), canvas = document.getElementById("view");
const run = (seconds, dt = 1 / 60) => {
  for (let t = 0; t < seconds; t += dt) game.step(dt * wheel.pace), game.followWheel(dt);
};
const centre = (name) => {
  const { x, y, width, height } = wheel.faces[name].face.getBoundingClientRect();
  return [x + width / 2, y + height / 2];
};
const send = (kind, target, [x, y], { id = 7, touch = false, button = 0, time } = {}) => {
  const event = new PointerEvent(kind, { bubbles: true, cancelable: true, pointerId: id, pointerType: touch ? "touch" : "mouse", clientX: x, clientY: y, button, isPrimary: true });
  if (time !== undefined) Object.defineProperty(event, "timeStamp", { value: time });
  target.dispatchEvent(event);
};
const key = (kind, code, time) => {
  const event = new KeyboardEvent(kind, { code, bubbles: true });
  if (time !== undefined) Object.defineProperty(event, "timeStamp", { value: time });
  dispatchEvent(event);
};
const under = ([x, y]) => document.elementFromPoint(x, y) ?? canvas; // what a real finger would touch there

// Every way to choose, from every body to every other one. Says what did not lead to the right body
export function choices() {
  const out = { tried: 0, wrong: [], not_closed: 0 };
  const ways = {
    // tap E, then a click on the face
    click: (name) => (key("keydown", "KeyE", 0), key("keyup", "KeyE", 90), run(0.6), send("pointermove", under(centre(name)), centre(name)), send("pointerdown", under(centre(name)), centre(name)), send("pointerup", under(centre(name)), centre(name))),
    // hold E, point, let go
    hold: (name) => (key("keydown", "KeyE", 0), run(0.6), send("pointermove", under(centre(name)), centre(name)), key("keyup", "KeyE", 900), name === "hero" && (wheel.on ? wheel.take() : out.wrong.push("a long press closed it"))), // the middle needs a click
    // the mouse is held by the page: only its movements count
    held: (name) => {
      key("keydown", "KeyE", 0), key("keyup", "KeyE", 90), run(0.6);
      const [x, y] = centre(name);
      wheel.turn(0.2, 0.1), wheel.turn(0.7 * (x - wheel.x), 0.7 * (y - wheel.y));
      wheel.take();
    },
    number: (name) => (key("keydown", "KeyE", 0), key("keyup", "KeyE", 90), run(0.6), name === "hero" ? wheel.take("hero") : key("keydown", `Digit${wheel.names.indexOf(name) + 1}`)),
    straight: (name) => (name === "hero" ? game.pick("hero") : key("keydown", `Digit${wheel.names.indexOf(name) + 1}`)), // without the wheel
    tap: (name) => { // a finger: tap Change, tap the face
      const at = [button.getBoundingClientRect().x + 20, button.getBoundingClientRect().y + 20];
      send("pointerdown", button, at, { touch: true, time: 0 }), send("pointerup", button, at, { touch: true, time: 90 }), run(0.6);
      if (!wheel.on) return out.wrong.push("a tap on Change did not leave it open");
      send("pointerdown", under(centre(name)), centre(name), { touch: true, time: 1000 }), send("pointerup", under(centre(name)), centre(name), { touch: true, time: 1080 });
    },
    slide: (name) => { // the finger goes down on Change, slides to the face and comes up
      const at = [button.getBoundingClientRect().x + 20, button.getBoundingClientRect().y + 20];
      send("pointerdown", button, at, { touch: true, time: 0 }), run(0.6);
      send("pointermove", button, centre(name), { touch: true, time: 500 }), send("pointerup", button, centre(name), { touch: true, time: 700 });
    },
  };
  const touch = document.body.classList.contains("touch");
  for (const [way, go] of Object.entries(ways)) {
    document.body.classList.toggle("touch", way === "tap" || way === "slide");
    for (const [from, to] of [["hero", "haddad"], ["haddad", "saeq"], ["saeq", "hero"], ["hero", "saeq"], ["saeq", "haddad"], ["haddad", "hero"]]) {
      if (player.form !== from) game.pick(from), run(2.6);
      out.tried++;
      go(to);
      if (wheel.on) out.not_closed++;
      run(2.6);
      if (player.form !== to || wheel.out || game.hero.hands || document.body.classList.contains("choosing")) out.wrong.push(`${way}: ${from} to ${to} gave ${player.form}`), wheel.close(), run(0.5);
    }
  }
  document.body.classList.toggle("touch", touch);
  return out;
}

// Presses that lost the wheel on 2026-12-25: a little too long, the mouse still moving, or while he was still busy with a change
export function presses() {
  const out = [], shut = () => (wheel.close(), run(0.5)), form = player.form;
  for (const code of ["KeyE", "KeyQ"]) for (const [long, move] of [[60, 0], [200, 60], [300, 0], [300, 120], [420, -120], [900, 0]]) {
    key("keydown", code, 0), run(long / 2000), wheel.turn(move, 0), run(long / 2000), key("keyup", code, long), run(0.3);
    if (!wheel.on || wheel.shown.length !== 2) out.push(`${code} for ${long} ms, mouse ${move}, as ${form}: not out`);
    shut();
  }
  for (const wait of [0.05, 0.4, 0.9]) { // E while he changes: it comes out as soon as that is over
    game.pick(player.form === "hero" ? "haddad" : "hero"), run(wait), key("keydown", "KeyE", 0), key("keyup", "KeyE", 60), run(2);
    if (!wheel.on) out.push(`E ${wait} s into a change: not out`);
    shut();
  }
  const at = [button.getBoundingClientRect().x + 20, button.getBoundingClientRect().y + 20], touch = document.body.classList.contains("touch");
  document.body.classList.add("touch");
  for (const long of [80, 700]) { // a finger that rests on Change
    send("pointerdown", button, at, { touch: true, time: 0 }), run(long / 1000), send("pointerup", button, at, { touch: true, time: long }), run(0.3);
    if (!wheel.on) out.push(`a finger on Change for ${long} ms: not out`);
    shut();
  }
  document.body.classList.toggle("touch", touch);
  return out;
}

// Every way to leave it without choosing
export function closing() {
  const out = {}, form = player.form, open = () => (key("keydown", "KeyE", 0), key("keyup", "KeyE", 90), run(0.6));
  const side = [8, innerHeight - 8];
  const ways = {
    again: () => (key("keydown", "KeyE", 2000), key("keyup", "KeyE", 2090)),
    escape: () => key("keydown", "Escape"),
    beside: () => (send("pointermove", under(side), side), send("pointerdown", under(side), side), send("pointerup", under(side), side)),
    right_click: () => send("pointerdown", under(centre("haddad")), centre("haddad"), { button: 2 }),
    finger_beside: () => (send("pointerdown", under(side), side, { touch: true }), send("pointerup", under(side), side, { touch: true })),
    blur: () => dispatchEvent(new Event("blur")),
  };
  for (const [name, go] of Object.entries(ways)) {
    open();
    const was = wheel.on;
    go(), run(1);
    out[name] = was && !wheel.on && !wheel.out && player.form === form && wheel.pace === 1;
  }
  return out;
}

// The wheel with `many` monsters in the watch, although there are only two so far: borrowed faces
export function many(many = 10, now = "hero", aimed = null) {
  const names = Array.from({ length: many }, (_, i) => (i < 2 ? ["haddad", "saeq"][i] : `monster_${i + 1}`)), root = document.createElement("div");
  root.id = "wheel";
  document.getElementById("wheel").replaceWith(root);
  root.hidden = true;
  const one = new Wheel(root, names, { label: (name) => name[0].toUpperCase() + name.slice(1).replace("_", " "), choose: () => {}, sound: game.sound, calm: wheel.calm });
  names.slice(2).forEach((name, i) => (one.faces[name].face.querySelector("img").src = `faces/${i % 2 ? "saeq" : "haddad"}.webp`));
  one.open(now, names, () => false);
  if (aimed) one.aim(one.faces[aimed]);
  const creature = game[now];
  for (let i = 0; i < 60; i++) one.update(1 / 60, game.camera, creature.heart, creature.body.visible);
  // Do two faces touch, or does one leave the screen?
  const at = one.shown.map(({ face }) => face.getBoundingClientRect()), gaps = at.map((a, i) => (at.length < 2 ? Infinity : Math.min(...at.filter((_, j) => j !== i).map((b) => Math.hypot(a.x + a.width / 2 - b.x - b.width / 2, a.y + a.height / 2 - b.y - b.height / 2) - (a.width + b.width) / 2))));
  return { face_px: Math.round(one.width), smallest_gap_px: Math.round(Math.min(...gaps)), inside: at.every((a) => a.x >= 0 && a.y >= 0 && a.right <= innerWidth && a.bottom <= innerHeight) };
}
