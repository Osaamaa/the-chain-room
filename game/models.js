// How a model file gets into the game. scripts/71_pack_for_game.py packs models/NAME.glb into models/play/NAME.json: text, because not every
// host hands out model files to everyone. Here it becomes an ordinary .glb in memory again. The pictures of a body lie next to it.
import * as THREE from "three";

const PHONE = matchMedia("(pointer: coarse)").matches && Math.min(screen.width, screen.height) < 600; // a small screen gets by with smaller pictures
const TYPES = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5126: Float32Array };

// later: do not wait for the pictures. Whoever needs the body calls dress() first
export async function loadModel(loader, url, later = false) {
  const file = url.replace("/models/", "/models/play/").replace(/\.glb$/, ".json"), packed = atob(JSON.parse(await new THREE.FileLoader().loadAsync(file))), bytes = new Uint8Array(packed.length);
  for (let i = 0; i < packed.length; i++) bytes[i] = packed.charCodeAt(i);
  const whole = await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer(), long = new DataView(whole).getUint32(0, true);
  const gltf = JSON.parse(new TextDecoder().decode(new Uint8Array(whole, 4, long))), data = new Uint8Array(whole, 4 + long), parts = [];
  let at = 0;
  for (const view of gltf.bufferViews) {
    const part = data.subarray(view.byteOffset, view.byteOffset + view.byteLength), ready = view.extras ? unpack(part, view) : part;
    parts.push([at, ready]);
    (view.byteOffset = at), (view.byteLength = ready.length);
    at += Math.ceil(ready.length / 4) * 4;
  }
  gltf.buffers[0].byteLength = at;
  const pictures = (gltf.materials ?? []).map(({ name, normalTexture: slopes, pbrMetallicRoughness: { baseColorTexture: colour } = {} }) => ({ name, colour, slopes })).filter(({ colour, slopes }) => colour || slopes), fileOf = ({ index }) => { const { uri, extras } = gltf.images[gltf.textures[index].source]; return (PHONE && extras?.small) || uri; };
  for (const one of pictures) for (const kind of ["colour", "slopes"]) one[kind] &&= fileOf(one[kind]);
  for (const material of gltf.materials ?? []) delete material.normalTexture, delete material.pbrMetallicRoughness?.baseColorTexture;
  delete gltf.images, delete gltf.textures;
  const text = new TextEncoder().encode(JSON.stringify(gltf)), textLong = Math.ceil(text.length / 4) * 4;
  const glb = new Uint8Array(28 + textLong + at).fill(32, 20, 20 + textLong), head = new DataView(glb.buffer);
  [0x46546c67, 2, glb.length, textLong, 0x4e4f534a].forEach((n, i) => head.setUint32(i * 4, n, true));
  glb.set(text, 20);
  head.setUint32(20 + textLong, at, true);
  head.setUint32(24 + textLong, 0x004e4942, true);
  for (const [from, part] of parts) glb.set(part, 28 + textLong + from);
  const model = await loader.parseAsync(glb.buffer, "");
  if (!pictures.length) return model;
  // The materials get their pictures at once, still empty, and dress() fills them
  const folder = THREE.LoaderUtils.extractUrlBase(file), fill = [];
  model.scene.traverse(({ material }) => {
    const one = pictures.find(({ name }) => name === material?.name);
    if (!one) return;
    for (const [kind, slot] of [["colour", "map"], ["slopes", "normalMap"]]) if (one[kind]) {
      const map = (material[slot] = one[`${kind}_map`] ??= Object.assign(new THREE.Texture(), { flipY: false, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, colorSpace: kind === "colour" ? THREE.SRGBColorSpace : THREE.NoColorSpace }));
      if (!fill.some((other) => other.map === map)) fill.push({ map, from: folder + one[kind] });
    }
  });
  model.dress = () => (model.dressed ??= Promise.all(fill.map(async ({ map, from }) => {
    map.image = await new THREE.ImageLoader().loadAsync(from);
    await map.image.decode?.().catch(() => {});
    map.needsUpdate = true;
    return map;
  })));
  if (!later) await model.dress();
  return model;
}

// n points with c numbers of b bytes each. Every number is the difference to the point before (small ones have small bytes: 0, -1, 1, -2, ...),
// and the bytes lie apart: first all low bytes of the first number, then its high bytes, and so on. t: the kind of number the game gets
function unpack(from, view) {
  const { n, c, b, t, low, step, corners } = view.extras, Kind = TYPES[t], tight = c * Kind.BYTES_PER_ELEMENT, wide = Math.ceil(tight / 4) * 4, each = corners ? 1 : wide / Kind.BYTES_PER_ELEMENT, out = new Kind(n * each);
  delete view.extras;
  if (corners) { // of triangles: how far behind the newest point
    for (let i = 0, top = 0; i < n; i++) if ((out[i] = top - (from[i] | (from[n + i] << 8))) === top) top++;
  } else {
    if (wide !== tight) view.byteStride = wide;
    for (let k = 0; k < c; k++) for (let i = 0, last = 0, p = k * b * n; i < n; i++) {
      const z = b === 1 ? from[p + i] : from[p + i] | (from[p + n + i] << 8);
      last += (z >> 1) ^ -(z & 1);
      out[i * each + k] = low ? low[k] + (last & 65535) * step[k] : last;
    }
  }
  return new Uint8Array(out.buffer);
}
