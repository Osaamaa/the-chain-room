// What each part of the power room costs the graphics card, by leaving it out in turns. Not loaded by the game.
// In the console of /game/?power: await (await import("./test_cost.js")).cost()
import { place, run } from "./test_room.js";

export async function cost(rounds = 14, from = [21.3, -9.6, -Math.PI / 2]) {
  const { game } = window, { renderer, scene, camera, power } = game, gl = renderer.getContext(), timer = gl.getExtension("EXT_disjoint_timer_query_webgl2"), looks = power.looks;
  place(...from), run(1);
  renderer.setAnimationLoop(null);
  const by = (name) => looks.group.children.filter((o) => o.userData.material === name), bodies = Object.values(game.bodies).filter((o) => o.visible);
  const without = { nothing: [], floor: by("floor"), tiles: by("tiles"), plaster: by("plaster"), ceiling: by("ceiling"), iron: by("iron"), air: [looks.halos, looks.beam, power.tube], bodies }, out = {};
  const once = async (draw) => {
    const query = gl.createQuery();
    gl.beginQuery(timer.TIME_ELAPSED_EXT, query);
    draw();
    gl.endQuery(timer.TIME_ELAPSED_EXT);
    gl.flush();
    for (let n = 0; n < 200 && !gl.getQueryParameter(query, gl.QUERY_RESULT_AVAILABLE); n++) await new Promise((done) => setTimeout(done, 1));
    return gl.getQueryParameter(query, gl.QUERY_RESULT) / 1e6;
  };
  for (let i = 0; i < rounds; i++) {
    for (const [name, list] of Object.entries(without)) {
      const was = list.map((o) => o.visible);
      list.forEach((o) => (o.visible = false));
      (out[name] ??= []).push(await once(() => renderer.render(scene, camera)));
      list.forEach((o, k) => (o.visible = was[k]));
    }
    (out.mirror ??= []).push(await once(() => power.clear(camera)));
  }
  const middle = (l) => l.sort((a, b) => a - b)[Math.floor(l.length / 2)], all = middle(out.nothing);
  return Object.fromEntries(Object.entries(out).map(([name, l]) => [name, +(name === "nothing" || name === "mirror" ? middle(l) : all - middle(l)).toFixed(1)]));
}
