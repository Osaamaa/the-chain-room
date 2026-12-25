// The sounds of the watch, made by the browser itself: no files to load. Browsers stay silent until the player has touched the
// page or pressed a key, so everything starts with the first of these (wake).
// The three sounds are plain functions of (context, out, start), so game/test_room.js can work them out without a loudspeaker.
const mixed = (a, b, t) => a + (b - a) * t;
const clampLow = 0.0001; // an exponential ramp cannot reach 0

// One tone. pitch: [from, to] in hertz, level: [[seconds, loudness], ...]
function tone(context, out, start, type, pitch, level, detune = 0) {
  const osc = context.createOscillator(), gain = context.createGain(), long = level.at(-1)[0];
  osc.type = type;
  osc.detune.value = detune;
  osc.frequency.setValueAtTime(pitch[0], start);
  osc.frequency.exponentialRampToValueAtTime(pitch[1], start + long);
  shape(gain.gain, start, level);
  osc.connect(gain).connect(out);
  osc.start(start);
  osc.stop(start + long + 0.02);
  return osc;
}

function shape(param, start, level) {
  param.setValueAtTime(clampLow, start);
  for (const [at, loud] of level) param.exponentialRampToValueAtTime(Math.max(clampLow, loud), start + at);
}

// Two seconds of noise, made once
const noises = new WeakMap();
function noiseOf(context) {
  if (!noises.has(context)) {
    const buffer = context.createBuffer(1, context.sampleRate * 2, context.sampleRate), data = buffer.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    noises.set(context, buffer);
  }
  return noises.get(context);
}

// Air or a hit: noise through a filter that moves. band: [from, to] in hertz
function air(context, out, start, type, band, q, level) {
  const source = context.createBufferSource(), filter = context.createBiquadFilter(), gain = context.createGain(), long = level.at(-1)[0];
  source.buffer = noiseOf(context);
  source.loop = true;
  filter.type = type;
  filter.Q.value = q;
  filter.frequency.setValueAtTime(band[0], start);
  filter.frequency.exponentialRampToValueAtTime(band[1], start + long);
  shape(gain.gain, start, level);
  source.connect(filter).connect(gain).connect(out);
  source.start(start, Math.random());
  source.stop(start + long + 0.02);
}

// The dial goes in: a hard click, the click of the spring behind it, and a small body to it
export function press(context, out, start) {
  air(context, out, start, "bandpass", [3400, 2600], 2.5, [[0.002, 3], [0.045, 0.0001]]);
  tone(context, out, start, "square", [230, 120], [[0.002, 0.5], [0.05, 0.0001]]);
  air(context, out, start + 0.055, "bandpass", [1700, 1200], 3, [[0.002, 2.4], [0.06, 0.0001]]);
  tone(context, out, start + 0.055, "triangle", [170, 85], [[0.003, 0.6], [0.09, 0.0001]]);
}

// The light runs over him, long: seconds until the flash. Upwards into a monster, downwards back into the hero
export function charge(context, out, start, long, to) {
  const up = to !== "hero", filter = context.createBiquadFilter();
  filter.type = "lowpass";
  filter.Q.value = 5;
  filter.frequency.setValueAtTime(up ? 220 : 2600, start);
  filter.frequency.exponentialRampToValueAtTime(up ? 3800 : 500, start + long);
  filter.connect(out);
  const pitch = up ? [62, 330] : [300, 95], level = up ? [[0.05, 0.12], [long * 0.95, 0.42], [long + 0.04, 0.0001]] : [[0.04, 0.24], [long * 0.9, 0.18], [long + 0.04, 0.0001]];
  for (const detune of [-9, 8]) tone(context, filter, start, "sawtooth", pitch, level, detune);
  tone(context, out, start, "sine", [pitch[0] * 2, pitch[1] * 2], level.map(([at, loud]) => [at, loud * 0.8]));
  air(context, out, start, "bandpass", up ? [350, 5200] : [3800, 500], 1.4, up ? [[0.08, 0.06], [long * 0.96, 0.75], [long + 0.05, 0.0001]] : [[0.05, 0.25], [long + 0.05, 0.0001]]);
  if (up) for (let lamp = 1; lamp < 10; lamp++) tone(context, out, start + ((lamp - 0.5) / 9) * long, "sine", [700 * 2 ** (lamp / 7), 710 * 2 ** (lamp / 7)], [[0.004, 0.24], [0.07, 0.0001]]); // one for every lamp of the watch
}

// The bodies change places
export function flash(context, out, start, to) {
  if (to === "saeq") SCENE.zap(context, out, start + 0.04, 0.8);
  if (to !== "haddad") {
    air(context, out, start, "lowpass", [5200, 300], 0.7, [[0.012, 0.6], [0.5, 0.0001]]);
    tone(context, out, start, "sine", [150, 60], [[0.008, 0.6], [0.3, 0.0001]]);
    for (const [note, late] of [[587, 0.03], [880, 0.1], [1175, 0.17]]) tone(context, out, start + late, "sine", [note, note * 0.998], [[0.006, 0.17], [0.7, 0.0001]]);
    return;
  }
  air(context, out, start, "lowpass", [7500, 130], 0.8, [[0.008, 0.8], [0.12, 0.42], [1, 0.0001]]);
  tone(context, out, start, "sine", [125, 31], [[0.008, 0.62], [0.25, 0.4], [1.05, 0.0001]]);
  tone(context, out, start, "triangle", [250, 62], [[0.006, 0.55], [0.35, 0.0001]]); // a phone has no deep tones: this one is heard there
  voice(context, out, start + 0.16, 0.75);
}

// The voice of the monster: a rough deep tone through a wide throat, one second long
function voice(context, out, from, loudness, high = 1) {
  const voice = context.createGain(), rough = context.createOscillator(), depth = context.createGain();
  voice.gain.value = loudness;
  depth.gain.value = 0.5;
  rough.frequency.setValueAtTime(31, from);
  rough.frequency.linearRampToValueAtTime(19, from + 1);
  rough.connect(depth).connect(voice.gain);
  rough.start(from);
  rough.stop(from + 1.1);
  voice.connect(out);
  for (const [at, q, loud] of [[290, 4, 2.2], [650, 6, 2.4], [1500, 7, 1.3]]) {
    const throat = context.createBiquadFilter(), gain = context.createGain();
    throat.type = "bandpass";
    throat.Q.value = q;
    throat.frequency.setValueAtTime(at * 0.8, from);
    throat.frequency.linearRampToValueAtTime(at * 1.15, from + 0.3);
    throat.frequency.linearRampToValueAtTime(at * 0.7, from + 1);
    gain.gain.value = loud;
    throat.connect(gain).connect(voice);
    for (const detune of [-14, 11]) tone(context, throat, from, "sawtooth", [92 * high, 56 * high], [[0.12, 0.34], [0.5, 0.26], [1.05, 0.0001]], detune);
    air(context, throat, from, "bandpass", [600, 320], 0.8, [[0.12, 0.35], [1.05, 0.0001]]);
  }
}

// Iron on iron: a short knock and the tones a bar rings with
function clink(context, out, start, pitch, loud, long = 0.12) {
  air(context, out, start, "bandpass", [pitch * 2.2, pitch * 1.6], 2, [[0.001, loud * 1.6], [0.03, 0.0001]]);
  for (const [times, share] of [[1, 0.5], [2.76, 0.34], [5.4, 0.16]]) tone(context, out, start, "sine", [pitch * times, pitch * times * 0.995], [[0.002, loud * share], [long / Math.sqrt(times), 0.0001]]);
}

// The sounds of the puzzle. Each is a function of (context, out, start, strength from 0 to 1)
export const SCENE = {
  growl: (context, out, start, hard) => voice(context, out, start, 0.25 + 0.5 * hard, 0.85 + 0.25 * hard),
  rattle(context, out, start, hard) { // a chain gets tight
    for (let i = 0; i < 7; i++) clink(context, out, start + i * 0.055 + Math.random() * 0.03, 620 + Math.random() * 900, (0.12 + 0.16 * Math.random()) * hard);
  },
  strain(context, out, start, hard) { // iron that is about to give in
    for (const [pitch, late] of [[118, 0], [171, 0.12], [254, 0.25]]) tone(context, out, start + late, "sawtooth", [pitch, pitch * 1.18], [[0.15, 0.05 * hard], [0.5, 0.07 * hard], [0.65, 0.0001]]);
    air(context, out, start, "bandpass", [900, 2100], 9, [[0.2, 0.5 * hard], [0.65, 0.0001]]);
    SCENE.rattle(context, out, start, hard);
  },
  unlock(context, out, start) {
    clink(context, out, start, 1900, 0.25, 0.05);
    clink(context, out, start + 0.11, 900, 0.5, 0.16);
    tone(context, out, start + 0.11, "square", [180, 90], [[0.002, 0.3], [0.07, 0.0001]]);
  },
  snap(context, out, start) { // the key breaks
    clink(context, out, start, 2600, 0.6, 0.2);
    air(context, out, start, "highpass", [3000, 5000], 0.7, [[0.001, 0.9], [0.05, 0.0001]]);
    clink(context, out, start + 0.42, 3300, 0.2, 0.1); // half of it on the floor
  },
  fall(context, out, start, hard) { // link after link on concrete
    for (let i = 0; i < 16; i++) {
      const at = start + 0.9 * (i / 16) ** 0.8 + Math.random() * 0.04;
      clink(context, out, at, 420 + Math.random() * 800, (0.34 - i * 0.015) * hard, 0.09);
      if (i % 4 === 0) tone(context, out, at, "sine", [130, 70], [[0.003, 0.3 * hard], [0.09, 0.0001]]);
    }
  },
  break(context, out, start) {
    air(context, out, start, "lowpass", [8000, 400], 0.8, [[0.001, 0.9], [0.25, 0.0001]]);
    clink(context, out, start, 340, 0.7, 0.9);
    clink(context, out, start + 0.02, 505, 0.4, 0.7);
    tone(context, out, start, "sine", [140, 45], [[0.004, 0.7], [0.4, 0.0001]]);
  },
  thud(context, out, start) {
    tone(context, out, start, "sine", [135, 42], [[0.004, 0.8], [0.28, 0.0001]]);
    tone(context, out, start, "triangle", [260, 90], [[0.003, 0.5], [0.12, 0.0001]]);
    air(context, out, start, "lowpass", [2600, 200], 0.8, [[0.003, 0.7], [0.22, 0.0001]]);
  },
  land(context, out, start, strength) { // two feet come down. strength: 1 = Haddad
    tone(context, out, start, "sine", [mixed(150, 72, strength), mixed(70, 28, strength)], [[0.004, 0.85 * strength], [0.12 + 0.4 * strength, 0.0001]]);
    air(context, out, start, "lowpass", [mixed(1500, 1100, strength), 110], 0.8, [[0.003, 0.7 * strength], [0.1 + 0.3 * strength, 0.0001]]);
  },
  alarm(context, out, start) { // two tones, three times
    for (let i = 0; i < 6; i++) tone(context, out, start + i * 0.27, "square", i % 2 ? [555, 555] : [740, 740], [[0.015, 0.11], [0.22, 0.11], [0.25, 0.0001]]);
  },
  slam(context, out, start) { // a gate of two tons lands
    air(context, out, start, "lowpass", [6000, 110], 0.8, [[0.002, 1], [0.12, 0.5], [1, 0.0001]]);
    tone(context, out, start, "sine", [105, 30], [[0.004, 0.8], [0.7, 0.0001]]);
    tone(context, out, start, "triangle", [230, 70], [[0.003, 0.6], [0.3, 0.0001]]);
    clink(context, out, start + 0.01, 260, 0.5, 1.1);
    clink(context, out, start + 0.13, 410, 0.25, 0.6);
  },
  hiss(context, out, start) { // a blast of steam throws him back
    air(context, out, start, "highpass", [1500, 5200], 0.5, [[0.02, 0.7], [0.6, 0.0001]]);
    tone(context, out, start, "triangle", [190, 70], [[0.004, 0.4], [0.16, 0.0001]]);
  },
  valve(context, out, start) { // the wheel is at its end, and the pressure falls
    clink(context, out, start, 260, 0.6, 0.4);
    tone(context, out, start, "square", [120, 60], [[0.002, 0.3], [0.12, 0.0001]]);
    air(context, out, start, "bandpass", [4200, 420], 0.6, [[0.05, 0.7], [1.5, 0.0001]]);
  },
  lever(context, out, start) {
    clink(context, out, start, 620, 0.5, 0.2);
    tone(context, out, start, "square", [150, 75], [[0.002, 0.4], [0.09, 0.0001]]);
  },
  motor(context, out, start) { // the steel gate goes up
    for (const detune of [-9, 8]) tone(context, out, start, "sawtooth", [58, 74], [[0.2, 0.12], [2.45, 0.12], [2.75, 0.0001]], detune);
    for (const detune of [-6, 7]) tone(context, out, start, "triangle", [176, 224], [[0.2, 0.09], [2.45, 0.09], [2.75, 0.0001]], detune);
    for (let i = 0; i < 9; i++) clink(context, out, start + 0.15 + i * 0.28, 380 + Math.random() * 140, 0.16, 0.08);
  },
  buzz(context, out, start, hard) { // the water gets ready: a hum that climbs, 0.8 seconds
    for (const detune of [-7, 9]) tone(context, out, start, "sawtooth", [100, 200], [[0.1, 0.05 * hard], [0.75, 0.14 * hard], [0.82, 0.0001]], detune);
    tone(context, out, start, "square", [400, 1200], [[0.3, 0.012 * hard], [0.78, 0.05 * hard], [0.82, 0.0001]]);
  },
  crackle(context, out, start, hard) { // the water is live, one second
    for (const detune of [-12, 12]) tone(context, out, start, "sawtooth", [100, 100], [[0.02, 0.16 * hard], [0.85, 0.12 * hard], [1, 0.0001]], detune);
    for (let i = 0; i < 16; i++) air(context, out, start + i * 0.058 + Math.random() * 0.04, "bandpass", [2500 + Math.random() * 4500, 1800], 1.5, [[0.002, (0.5 + 0.7 * Math.random()) * hard], [0.03 + 0.03 * Math.random(), 0.0001]]);
  },
  zap(context, out, start, hard) { // one spark
    air(context, out, start, "highpass", [6500, 1400], 0.8, [[0.002, 0.9 * hard], [0.06, 0.35 * hard], [0.3, 0.0001]]);
    tone(context, out, start, "sawtooth", [1900, 90], [[0.002, 0.34 * hard], [0.22, 0.0001]]);
    tone(context, out, start, "square", [120, 70], [[0.003, 0.3 * hard], [0.28, 0.0001]]);
  },
  powerdown(context, out, start) { // a big machine runs down
    for (const detune of [-8, 9]) tone(context, out, start, "sawtooth", [210, 26], [[0.04, 0.2], [1.1, 0.14], [1.9, 0.0001]], detune);
    tone(context, out, start, "triangle", [620, 60], [[0.04, 0.22], [1.7, 0.0001]]);
    clink(context, out, start, 300, 0.4, 0.5);
    tone(context, out, start + 1.5, "sine", [110, 38], [[0.005, 0.6], [0.4, 0.0001]]);
  },
  glass(context, out, start) { // thick glass bursts, and the pieces rain down
    air(context, out, start, "highpass", [2200, 5200], 0.6, [[0.001, 1], [0.1, 0.4], [0.55, 0.0001]]);
    tone(context, out, start, "sine", [170, 50], [[0.003, 0.7], [0.3, 0.0001]]);
    for (let i = 0; i < 22; i++) clink(context, out, start + 0.03 + 1.1 * Math.random() ** 1.6, 1900 + Math.random() * 3200, 0.1 + 0.14 * Math.random(), 0.12);
  },
  wake(context, out, start) { // his lines light up one after the other
    for (let i = 0; i < 9; i++) tone(context, out, start + i * 0.15, "triangle", [165 * 2 ** (i / 5), 172 * 2 ** (i / 5)], [[0.02, 0.2], [0.34, 0.0001]]);
    for (const detune of [-8, 8]) tone(context, out, start, "sawtooth", [55, 220], [[0.3, 0.05], [1.4, 0.15], [1.7, 0.0001]], detune);
    SCENE.zap(context, out, start + 1.45, 0.5);
  },
  steps(context, out, start) { // boots, far away and coming closer
    for (let i = 0; i < 12; i++) SCENE.land(context, out, start + 0.4 + i * 0.31 + Math.random() * 0.03, 0.1 + 0.025 * i);
  },
  wheel(context, out, start) { // the faces come out of the watch
    air(context, out, start, "bandpass", [500, 4600], 1.1, [[0.05, 0.12], [0.26, 0.42], [0.42, 0.0001]]);
    tone(context, out, start, "sine", [220, 660], [[0.03, 0.12], [0.3, 0.16], [0.5, 0.0001]]);
    tone(context, out, start + 0.3, "sine", [1320, 1318], [[0.004, 0.08], [0.4, 0.0001]]);
  },
  tick(context, out, start, hard) { // the dial goes one further
    air(context, out, start, "bandpass", [3200, 2500], 2.5, [[0.001, 1.6 * hard], [0.03, 0.0001]]);
    tone(context, out, start, "triangle", [420, 260], [[0.002, 0.3 * hard], [0.05, 0.0001]]);
  },
  creak(context, out, start, hard) { // two hands turn a rusty wheel. hard: seconds of the pull
    for (const [pitch, late] of [[138, 0], [171, 0.12], [152, 0.34]]) tone(context, out, start + late * hard, "sawtooth", [pitch, pitch * 1.22], [[0.05, 0.08], [0.5 * hard, 0.05], [0.72 * hard, 0.0001]]);
    air(context, out, start, "bandpass", [900, 1700], 4, [[0.06, 0.5], [0.6 * hard, 0.35], [0.9 * hard, 0.0001]]);
    for (let i = 0; i < 4; i++) clink(context, out, start + (0.1 + 0.2 * i) * hard, 340 + 40 * i, 0.22, 0.1);
  },
  boot(context, out, start, loud) { // a heavy boot on concrete. loud: how near he is
    if (loud < 0.02) return;
    tone(context, out, start, "sine", [120, 58], [[0.004, 0.42 * loud], [0.13, 0.0001]]);
    air(context, out, start, "lowpass", [1900, 260], 0.8, [[0.003, 0.5 * loud], [0.1, 0.0001]]);
    clink(context, out, start + 0.05, 1250, 0.05 * loud, 0.05);
  },
  huh(context, out, start, loud) { // he has noticed something: a short click of his radio and two low tones
    air(context, out, start, "bandpass", [2100, 1700], 2, [[0.004, 0.5 * loud], [0.09, 0.0001]]);
    for (const [note, late] of [[392, 0.1], [523, 0.24]]) tone(context, out, start + late, "triangle", [note, note], [[0.01, 0.16 + 0.12 * loud], [0.16, 0.0001]]);
  },
  spotted(context, out, start) { // he is sure
    for (const [note, late] of [[466, 0], [466, 0.13], [699, 0.26]]) {
      tone(context, out, start + late, "square", [note, note], [[0.006, 0.13], [0.1, 0.0001]]);
      tone(context, out, start + late, "sawtooth", [note / 2, note / 2], [[0.006, 0.16], [0.13, 0.0001]]);
    }
  },
  swish: (context, out, start, loud) => air(context, out, start, "bandpass", [700, 2600], 1.2, [[0.05, 0.6 * loud], [0.2, 0.0001]]), // the baton hits nothing
  ding(context, out, start, hard) {
    for (const [note, late] of [[1318, 0], [1760, 0.09], [2637, 0.18]]) tone(context, out, start + late, "sine", [note, note * 0.999], [[0.004, 0.2 * hard], [0.5, 0.0001]]);
  },
};

// What every sound goes through: the echo of a bare concrete room, and a brake for everything too loud
export function roomFor(context) {
  const into = context.createGain(), brake = context.createDynamicsCompressor(), echo = context.createConvolver(), wet = context.createGain(), end = context.createGain();
  const long = 1.5, buffer = context.createBuffer(2, context.sampleRate * long, context.sampleRate);
  for (let side = 0; side < 2; side++) {
    const data = buffer.getChannelData(side);
    let dull = 0;
    for (let i = 0; i < data.length; i++) {
      const t = i / context.sampleRate;
      dull += (Math.random() * 2 - 1 - dull) * (0.7 * Math.exp(-t * 3) + 0.08); // the echo gets duller while it dies away
      data[i] = dull * Math.exp(-t * 4.2) * Math.min(1, t / 0.012);
    }
  }
  echo.buffer = buffer;
  wet.gain.value = 0.35;
  brake.threshold.value = -14;
  brake.ratio.value = 8;
  brake.attack.value = 0.002;
  into.connect(brake);
  into.connect(echo).connect(wet).connect(brake);
  end.gain.value = 0.6; // the brake makes everything a little louder again
  brake.connect(end).connect(context.destination);
  return { into, end };
}

export class Sound {
  constructor() {
    this.context = null;
    this.running = null; // the part that can still be cut off
    try {
      this.off = localStorage.getItem("sound") === "off";
    } catch {
      this.off = false; // the browser does not let the page remember anything
    }
    const wake = () => this.wake();
    for (const kind of ["pointerdown", "pointerup", "touchend", "keydown"]) addEventListener(kind, wake, { passive: true, capture: true });
    // Nothing goes on hissing while the page is in the back
    document.addEventListener("visibilitychange", () => this.context && (document.hidden ? this.context.suspend().catch(() => {}) : wake()));
  }

  // The steam: one noise that goes on, louder the nearer the player is. much: 0 to 1
  steam(much) {
    if (this.off || this.context?.state !== "running") return;
    if (!this.hissing) {
      if (much < 0.01) return;
      const { context } = this, source = context.createBufferSource(), band = context.createBiquadFilter(), gain = context.createGain();
      source.buffer = noiseOf(context);
      source.loop = true;
      band.type = "bandpass";
      band.frequency.value = 3000;
      band.Q.value = 0.5;
      gain.gain.value = 0;
      source.connect(band).connect(gain).connect(this.room.into);
      source.start();
      this.hissing = { gain, much: 0 };
    }
    if (Math.abs(this.hissing.much - much) < 0.01 && much) return;
    if (this.hissing.much === much) return;
    this.hissing.much = much;
    this.hissing.gain.gain.setTargetAtTime(0.22 * much, this.context.currentTime, 0.08);
  }

  // Called by every touch and key. The first one starts it, later ones wake it up again after a phone call or another app
  wake() {
    if (this.off) return;
    const Context = window.AudioContext ?? window.webkitAudioContext;
    if (!this.context && Context) {
      this.context = new Context();
      this.room = roomFor(this.context);
      noiseOf(this.context); // now, not at the first press
    }
    if (this.context && this.context.state !== "running") this.context.resume().catch(() => {});
  }

  turn(off) {
    this.off = off;
    try {
      localStorage.setItem("sound", off ? "off" : "on");
    } catch {}
    if (!off) return this.wake();
    this.hush();
    this.context?.suspend().catch(() => {});
  }

  // A new part for sounds that belong together. Cuts off what still plays from the part before
  part(fade) {
    if (this.off || this.context?.state !== "running") return null;
    this.hush(fade);
    const gain = this.context.createGain();
    gain.connect(this.room.into);
    return (this.running = gain);
  }

  hush(fade = 0.03) {
    if (!this.running) return;
    this.running.gain.setTargetAtTime(0, this.context.currentTime, fade);
    this.running = null;
  }

  // The dial goes in, or the light starts by itself on the way back. long: seconds until the flash
  start(to, long) {
    const out = this.part();
    if (!out) return;
    const now = this.context.currentTime;
    if (to !== "hero") press(this.context, out, now);
    charge(this.context, out, now + (to === "hero" ? 0 : 0.03), long, to);
  }

  // One of the sounds of the puzzle. They may sound at the same time. late: seconds from now
  play(name, late = 0, strength = 1) {
    if (this.off || this.context?.state !== "running") return;
    SCENE[name](this.context, this.room.into, this.context.currentTime + late, strength);
  }

  flash(to) {
    const out = this.part(0.05);
    if (out) flash(this.context, out, this.context.currentTime, to);
  }
}
