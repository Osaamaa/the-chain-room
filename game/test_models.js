// Is what scripts/71_pack_for_game.py packed still the same as the good files in models/? Not loaded by the game.
// In the console of the game page: await (await import("./test_models.js")).compare()
import * as THREE from "three";
import { GLTFLoader } from "../viewer/vendor/three/addons/loaders/GLTFLoader.js";
import { loadModel } from "./models.js";

const NAMES = ["chain_room", "hero", "haddad", "saeq", "chain_room_look/props", "chain_room_look/room", "lab_corridor_look/corridor", "power_room_look/room", "guard", "guard_hall_look/room"];
const v = Array.from({ length: 3 }, () => new THREE.Vector3());

// Every corner of every triangle, starting with its lowest one, as a list of numbers. grid: how fine places are rounded
function corners(mesh, grid) {
  const { index, attributes } = mesh.geometry, names = Object.keys(attributes).sort(), out = [];
  for (let i = 0; i < index.count; i += 3) {
    const three = [0, 1, 2].map((k) => index.getX(i + k)), key = three.map((p) => ["getX", "getY", "getZ"].map((get) => Math.round(attributes.position[get](p) / grid)).join());
    const first = key.indexOf([...key].sort()[0]);
    out.push({ key: [0, 1, 2].map((k) => key[(first + k) % 3]).join("|"), points: [0, 1, 2].map((k) => three[(first + k) % 3]) });
  }
  return { names, out: out.sort((a, b) => (a.key < b.key ? -1 : a.key > b.key ? 1 : 0)) };
}

export async function compare(names = NAMES) {
  const loader = new GLTFLoader(), all = {};
  for (const name of names) {
    const url = new URL(`../models/${name}.glb`, import.meta.url).href, [good, packed] = await Promise.all([loader.loadAsync(url), loadModel(loader, url)]), found = [[], []];
    [good, packed].forEach(({ scene }, i) => (scene.updateMatrixWorld(true), scene.traverse((o) => o.isMesh && found[i].push(o))));
    const seen = (all[name] = { meshes: found.map((l) => l.length).join(" = "), triangles: 0, others: 0 });
    found[0].forEach((mesh, m) => {
      const other = found[1][m];
      if (mesh.name !== other.name || JSON.stringify(mesh.userData) !== JSON.stringify(other.userData)) seen.differs = mesh.name;
      const a = mesh.geometry.attributes, b = other.geometry.attributes, count = [mesh, other].map((o) => o.geometry.index.count / 3);
      seen.triangles += count[0];
      if (count[0] !== count[1]) seen.differs = mesh.name;
      const exact = a.position.normalized, list = exact ? [corners(mesh, 1e-6), corners(other, 1e-6)] : null;
      if (exact) list[0].out.forEach((one, i) => one.key !== list[1].out[i].key && seen.others++);
      else { // the places moved by less than a step: look at the points of the same triangle, found by its middle
        const middles = (o) => { const { index, attributes: { position } } = o.geometry, l = []; for (let i = 0; i < index.count; i += 3) { [0, 1, 2].forEach((k) => v[k].fromBufferAttribute(position, index.getX(i + k))); l.push([(v[0].x + v[1].x + v[2].x) / 3, (v[0].y + v[1].y + v[2].y) / 3, (v[0].z + v[1].z + v[2].z) / 3, i]); } return l; };
        const cells = new Map(), size = 0.002, at = (p, d) => p.slice(0, 3).map((n, k) => Math.floor(n / size) + d[k]).join(), around = [-1, 0, 1].flatMap((x) => [-1, 0, 1].flatMap((y) => [-1, 0, 1].map((z) => [x, y, z])));
        for (const p of middles(other)) { const key = at(p, [0, 0, 0]); cells.has(key) ? cells.get(key).push(p) : cells.set(key, [p]); }
        for (const p of middles(mesh)) {
          let best = 1;
          for (const d of around) for (const q of cells.get(at(p, d)) ?? []) best = Math.min(best, Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]));
          best > 0.0002 ? seen.others++ : (seen.furthest_mm = Math.max(seen.furthest_mm ?? 0, best * 1000));
        }
      }
      if (mesh.isSkinnedMesh && mesh.skeleton.bones.map((o) => o.name).join() !== other.skeleton.bones.map((o) => o.name).join()) seen.differs = "bones";
    });
    // The clips: every bone at many moments
    seen.clips = good.animations.length;
    for (const [i, clip] of good.animations.entries()) {
      const other = packed.animations[i];
      if (clip.name !== other.name || Math.abs(clip.duration - other.duration) > 1e-6 || clip.tracks.length !== other.tracks.length) { seen.differs = clip.name; continue; }
      clip.tracks.forEach((track, t) => {
        const same = other.tracks[t], one = track.createInterpolant(), two = same.createInterpolant();
        if (track.name !== same.name) seen.differs = track.name;
        for (let s = 0; s <= 40; s++) { const x = one.evaluate((clip.duration * s) / 40), y = two.evaluate((clip.duration * s) / 40); for (let k = 0; k < x.length; k++) seen.clip_off = Math.max(seen.clip_off ?? 0, Math.abs(x[k] - y[k])); }
      });
    }
  }
  return all;
}
