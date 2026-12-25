// The same pictures of the game from fixed places, to compare it before and after a change that nobody should see. Not loaded by the game.
// In the console, a fresh page for each: (await import("./test_views.js")).views("chain" at /game/, "corridor" at /game/?corridor, "power" or "bodies" at /game/?power).
// Returns { name: picture as a Blob }
import * as THREE from "three";
import { become, place, run } from "./test_room.js";
import { likeThePicture as corridorPicture } from "./test_corridor.js";
import { goTo } from "./test_power.js";

const WIDE = 1280, HIGH = 720;

export async function views(what) {
  const { game } = window, { renderer, scene, camera, power, corridor, bodies, dress } = game, out = {};
  renderer.setAnimationLoop(null);
  await corridor.ready, await power.ready;
  const lens = new THREE.PerspectiveCamera(60, WIDE / HIGH, 0.05, 60);
  const take = async (name, eye, at, fov) => {
    lens.fov = fov;
    lens.updateProjectionMatrix();
    lens.position.set(...eye), lens.lookAt(...at), lens.updateMatrixWorld();
    renderer.setPixelRatio(1), renderer.setSize(WIDE, HIGH, false);
    power.looks?.show();
    for (let i = 0; i < 2; i++) power.clear(lens);
    renderer.render(scene, lens);
    out[name] = await new Promise((done) => renderer.domElement.toBlob(done, "image/png"));
  };
  if (what === "chain") {
    run(1);
    await take("chain_wide", [0, 1.722, 6.6], [0, 1.4, -4], 50);
    await take("chain_near", [2.4, 1.5, 1.2], [-1.5, 1.2, -4], 55);
  }
  if (what === "corridor") for (const n of [1, 2]) out[`corridor_${n}`] = (await corridorPicture(n)).blob;
  if (what === "power") {
    place(21, -9.6, -Math.PI / 2), run(1.2);
    const { water } = power, still = () => ((water.time.value = 5), (water.charge.value = water.warn.value = 0));
    bodies.haddad.visible = false;
    still(), await take("power_1", [20.6, 2.3, -9.1], [28.5, 1.55, -11.0], 66);
    still(), await take("power_2", [33.9, 2.3, -6.4], [25, 1.55, -9.3], 68);
    still(), await take("power_floor", [24.6, 1.5, -12.6], [27.4, 0, -9.4], 60);
    still(), await take("power_iron", [30.4, 1.7, -11.6], [32.6, 2, -14.3], 50);
    still(), (water.charge.value = 1), await take("power_shock", [20.6, 2.3, -9.1], [28.5, 1.55, -11.0], 66);
    goTo(3, "haddad"), run(2.5), (bodies.haddad.visible = false);
    still(), await take("power_dark", [33.9, 2.3, -6.4], [25, 1.55, -9.3], 68);
  }
  if (what === "bodies") for (const [form, high, far] of [["hero", 1.5, 0.75], ["haddad", 1.9, 1.7], ["saeq", 1.65, 0.9]]) {
    form === "saeq" ? goTo(6, "saeq") : become(form); // he has to be in the watch first
    place(22.4, -7.2, 0.6), run(1.5);
    power.water.time.value = 5, power.water.charge.value = power.water.warn.value = 0;
    const { x, z } = bodies[form].position, to = (away, side) => [x + Math.sin(0.6 + side) * away, z + Math.cos(0.6 + side) * away], look = (away, side, y, name, fov) => { const [a, b] = to(away, side); return take(name, [a, y, b], [x, y - 0.05, z], fov); };
    await look(far, Math.PI - 0.5, high, `${form}_face`, 40);
    await look(3.4, Math.PI - 0.4, 1.3, `${form}_front`, 48);
    await look(2.6, 0.75, 1.6, `${form}_back`, 48);
  }
  return out;
}

export async function send(what, folder) {
  const all = await views(what), sent = [];
  for (const [name, blob] of Object.entries(all)) {
    await fetch(`http://127.0.0.1:8199/${folder}/${name}.${blob.type.endsWith("png") ? "png" : "jpg"}`, { method: "POST", body: new Blob([blob], { type: "text/plain" }) });
    sent.push(name);
  }
  return sent;
}
