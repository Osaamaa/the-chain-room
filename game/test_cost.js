// What a picture costs, and what each part of it costs. Not loaded by the game.
// In the console of the game page, a fresh page for each: await (await import("./test_cost.js")).cost(), and with the tab in front: await ....frames()
import { place, run } from "./test_room.js";

const wait = (ms) => new Promise((done) => setTimeout(done, ms)), middle = (l) => [...l].sort((a, b) => a - b)[Math.floor(l.length / 2)];

// How long the graphics card needs for draw(), in ms
async function clock(renderer, draw) {
  const gl = renderer.getContext(), timer = gl.getExtension("EXT_disjoint_timer_query_webgl2"), query = gl.createQuery();
  gl.beginQuery(timer.TIME_ELAPSED_EXT, query);
  draw();
  gl.endQuery(timer.TIME_ELAPSED_EXT);
  gl.flush();
  for (let n = 0; n < 300 && !gl.getQueryParameter(query, gl.QUERY_RESULT_AVAILABLE); n++) await wait(1);
  return gl.getQueryParameter(query, gl.QUERY_RESULT) / 1e6;
}

// ways: { name: () => undo }. This graphics card changes its speed all the time, so the ways take turns, and each one is compared with the plain picture right before it
export async function turns(ways, draw, rounds = 14) {
  const { renderer } = window.game, plain = [], out = {};
  renderer.setAnimationLoop(null);
  for (let i = 0; i < rounds; i++) for (const [name, begin] of Object.entries(ways)) {
    const before = await clock(renderer, draw), undo = begin(), other = await clock(renderer, draw);
    undo?.();
    plain.push(before);
    (out[name] ??= []).push(other / before);
  }
  return { plain_ms: +middle(plain).toFixed(1), quickest_ms: +Math.min(...plain).toFixed(1), ...Object.fromEntries(Object.entries(out).map(([name, l]) => [name, `${Math.round(100 * middle(l))}%`])) };
}

const hide = (list) => () => {
  const was = list.map((o) => o.visible);
  list.forEach((o) => (o.visible = false));
  return () => list.forEach((o, i) => (o.visible = was[i]));
};

// The power room from the spot `from`: how much of the picture is left when a part is not drawn
export async function cost(rounds = 14, from = [21.3, -9.6, -Math.PI / 2]) {
  const { renderer, scene, camera, power, bodies } = window.game, looks = power.looks, by = (name) => looks.group.children.filter((o) => o.userData.material === name);
  place(...from), run(1);
  const draw = () => (power.clear(camera), renderer.render(scene, camera)), all = scene.children.slice();
  return turns({
    "same again": () => {}, nothing: hide(all), "no mirror": () => { const { mirrorNow } = looks; looks.mirrorNow = () => {}; return () => (looks.mirrorNow = mirrorNow); },
    "no floor": hide(by("floor")), "no walls": hide([...by("tiles"), ...by("plaster"), ...by("ceiling")]), "no iron": hide([...by("iron"), ...by("coil"), ...by("cable")]), "no glass, no air": hide([looks.halos, looks.beam, power.tube]), "no bodies": hide(Object.values(bodies)),
  }, draw, rounds);
}

// Real pictures a second, and how long the processor works for each. The tab has to be in front
export async function frames(seconds = 4) {
  if (document.hidden) return "the tab is in the back";
  const { renderer, scene, camera, step } = window.game, work = [], gaps = [];
  renderer.setAnimationLoop(null);
  let last = 0;
  await new Promise((done) => {
    const one = (now) => {
      if (last) gaps.push(now - last);
      last = now;
      const t = performance.now();
      step(1 / 60);
      renderer.render(scene, camera);
      work.push(performance.now() - t);
      gaps.reduce((a, b) => a + b, 0) < seconds * 1000 ? requestAnimationFrame(one) : done();
    };
    requestAnimationFrame(one);
  });
  return { fps: +(1000 / (gaps.reduce((a, b) => a + b, 0) / gaps.length)).toFixed(1), gap_ms: +middle(gaps).toFixed(1), worst_ms: +[...gaps].sort((a, b) => b - a)[Math.floor(gaps.length / 20)].toFixed(1), processor_ms: +middle(work).toFixed(1), size: `${renderer.domElement.width}x${renderer.domElement.height}` };
}

// What the pictures take up on the graphics card right now, in MB (four bytes a point, a third more for the smaller copies of each picture)
export function memory() {
  const { renderer, scene, power, corridor, dress } = window.game, seen = new Map(), add = (value, who) => {
    if (Array.isArray(value)) return value.forEach((one) => add(one, who));
    if (!value?.isTexture || seen.has(value) || !renderer.properties.get(value).__webglTexture) return;
    const image = [value.image].flat()[0], width = image?.width ?? 0, height = image?.height ?? 0;
    seen.set(value, { who, size: `${width}x${height}`, mb: (width * height * 4 * (value.isCubeTexture ? 6 : 1) * (value.generateMipmaps ? 4 / 3 : 1)) / 1048576 });
  };
  scene.traverse((o) => [o.material].flat().forEach((material) => {
    for (const [name, value] of Object.entries(material ?? {})) add(value, `${o.name}.${name}`);
    for (const [name, { value }] of Object.entries(material?.uniforms ?? {})) add(value, `${o.name}.${name}`);
  }));
  for (const looks of [power.looks, corridor.looks]) for (const [name, map] of Object.entries(looks?.maps ?? {})) add(map, name);
  for (const { colour, relief } of Object.values(dress.maps)) add(colour, "first room"), add(relief, "first room");
  const list = [...seen.values()].sort((a, b) => b.mb - a.mb);
  return { mb: Math.round(list.reduce((sum, { mb }) => sum + mb, 0)), pictures: list.length, biggest: list.slice(0, 8).map(({ who, size, mb }) => `${who} ${size} ${mb.toFixed(1)}`) };
}
