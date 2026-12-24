// Takes the place of models.js in the version behind a link (scripts/60_make_link_version.mjs). Not every host hands out .glb files
// to everyone, so there a model is a glTF text file with its numbers inside, and its pictures lie next to it.
import * as THREE from "three";

export async function loadModel(loader, url) {
  const gltf = JSON.parse(await new THREE.FileLoader().loadAsync(url.replace(/\.glb$/, ".json")));
  const packed = atob(gltf.buffers[0].uri.split(",")[1]), numbers = new Uint8Array(packed.length);
  for (let i = 0; i < packed.length; i++) numbers[i] = packed.charCodeAt(i);
  delete gltf.buffers[0].uri;
  // Put together as one .glb in memory
  const text = new TextEncoder().encode(JSON.stringify(gltf)), textLong = Math.ceil(text.length / 4) * 4, long = Math.ceil(numbers.length / 4) * 4;
  const file = new Uint8Array(28 + textLong + long).fill(32, 20, 20 + textLong), view = new DataView(file.buffer);
  [0x46546c67, 2, file.length, textLong, 0x4e4f534a].forEach((n, i) => view.setUint32(i * 4, n, true));
  file.set(text, 20);
  view.setUint32(20 + textLong, long, true);
  view.setUint32(24 + textLong, 0x004e4942, true);
  file.set(numbers, 28 + textLong);
  return loader.parseAsync(file.buffer, THREE.LoaderUtils.extractUrlBase(url));
}
