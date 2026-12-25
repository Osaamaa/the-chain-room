// Collects the files a player needs into link/, ready to go behind a link: node scripts/60_make_link_version.mjs
// index.html stands at the top there, everything else keeps its folder. No tests, no pictures of the work, no working files.
import { cpSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), ".."), out = join(root, "link");
const files = [
  ...readdirSync(join(root, "game")).filter((name) => name.endsWith(".js") && !name.startsWith("test_") && name !== "models_link.js").map((name) => `game/${name}`),
  "parts/lab_corridor.parts.json", // the corridor and the power room are built from their numbers
  "parts/power_room.parts.json",
  ...["models/chain_room_look", "models/lab_corridor_look", "models/power_room_look"].flatMap((folder) => readdirSync(join(root, folder)).filter((name) => name.endsWith(".webp")).map((name) => `${folder}/${name}`)),
  ...["addons/loaders/GLTFLoader.js", "addons/utils/BufferGeometryUtils.js", "addons/utils/SkeletonUtils.js", "build/three.core.js", "build/three.module.js"].map((name) => `viewer/vendor/three/${name}`),
];
const LICENCE = "viewer/vendor/three/LICENSE.txt"; // a host goes by the ending of a name
for (const file of files) {
  mkdirSync(dirname(join(out, file)), { recursive: true });
  cpSync(join(root, file), join(out, file));
}

cpSync(join(root, "viewer/vendor/three/LICENSE"), join(out, LICENCE));
files.push(LICENCE);

cpSync(join(root, "game/models_link.js"), join(out, "game/models.js"));

// Models: the text form of glTF, their pictures as files of their own. Every number is compared with the .glb.
for (const name of ["chain_room", "hero", "haddad", "saeq", "chain_room_look/props", "chain_room_look/room", "lab_corridor_look/corridor", "power_room_look/room"]) {
  const file = readFileSync(join(root, `models/${name}.glb`)), long = file.readUInt32LE(12), gltf = JSON.parse(file.subarray(20, 20 + long)), data = file.subarray(28 + long);
  const views = gltf.bufferViews, bytes = (view, from) => from.subarray(view.byteOffset ?? 0, (view.byteOffset ?? 0) + view.byteLength), before = gltf.accessors.map((a) => bytes(views[a.bufferView], data));
  (gltf.images ?? []).forEach((image, i) => {
    const picture = `models/${name}_${image.name}.${image.mimeType === "image/jpeg" ? "jpg" : image.mimeType.split("/")[1]}`;
    writeFileSync(join(out, picture), bytes(views[image.bufferView], data));
    files.push(picture);
    gltf.images[i] = { name: image.name, uri: picture.split("/").at(-1) };
  });
  const used = [...new Set(gltf.accessors.map((a) => a.bufferView))].sort((a, b) => a - b), parts = [];
  let at = 0;
  gltf.bufferViews = used.map((i) => {
    const part = bytes(views[i], data), view = { ...views[i], byteOffset: at }, room = Math.ceil(part.length / 4) * 4;
    parts.push(part, Buffer.alloc(room - part.length));
    at += room;
    return view;
  });
  for (const a of gltf.accessors) {
    if (a.sparse) throw new Error(`${name}: sparse numbers are not handled here`);
    a.bufferView = used.indexOf(a.bufferView);
  }
  const numbers = Buffer.concat(parts);
  gltf.buffers = [{ byteLength: numbers.length, uri: `data:application/octet-stream;base64,${numbers.toString("base64")}` }];
  writeFileSync(join(out, `models/${name}.json`), JSON.stringify(gltf));
  files.push(`models/${name}.json`);
  const again = JSON.parse(readFileSync(join(out, `models/${name}.json`), "utf8")), back = Buffer.from(again.buffers[0].uri.split(",")[1], "base64");
  if (!again.accessors.every((a, i) => bytes(again.bufferViews[a.bufferView], back).equals(before[i]))) throw new Error(`${name}: the numbers changed`);
  console.log(`${name}: ${again.accessors.length} lists of numbers the same as in the .glb`);
}

const about = "A short realistic 3D puzzle game in the browser. A boy finds a huge monster chained up in an old laboratory room, looks for the key, opens the locks, frees the monster and can then turn into it with his watch. Third person view, dark concrete and rusty iron, keyboard and mouse or touch. Escape room, monster, action adventure.";
let page = readFileSync(join(root, "game/index.html"), "utf8");
for (const [old, now] of [
  ["<title>The Chain Room</title>", `<title>The Chain Room</title>\n<meta name="claude:search" content="${about}">`],
  ["../viewer/vendor/three/build/three.module.js", "./viewer/vendor/three/build/three.module.js"],
  ["<body>", '<body class="shared">'],
  ['src="main.js"', 'src="./game/main.js"'],
]) {
  if (page.split(old).length !== 2) throw new Error(`Expected exactly once in game/index.html: ${old}`);
  page = page.replace(old, now);
}
writeFileSync(join(out, "index.html"), page);

const wanted = new Set(["index.html", ...files]), found = [];
const walk = (folder) => { for (const name of readdirSync(folder)) { const path = join(folder, name); statSync(path).isDirectory() ? walk(path) : found.push(relative(out, path).replaceAll("\\", "/")); } };
walk(out);
const old = found.filter((file) => !wanted.has(file));
if (old.length) console.log("Left from before, no longer needed:", old.join(", "));
console.log(`${wanted.size} files, ${(found.reduce((sum, file) => sum + statSync(join(out, file)).size, 0) / 1e6).toFixed(2)} MB in link/`);
console.log(JSON.stringify([...wanted].map((file) => ({ as: file, path: join(out, file).replaceAll("\\", "/") }))));
