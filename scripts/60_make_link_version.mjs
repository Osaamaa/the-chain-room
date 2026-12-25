// Collects the files a player needs into link/, ready to go behind a link: node scripts/60_make_link_version.mjs
// index.html stands at the top there, everything else keeps its folder. No tests, no pictures of the work, no working files.
import { execFileSync } from "node:child_process";
import { cpSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), ".."), out = join(root, "link");
const files = [
  ...readdirSync(join(root, "game")).filter((name) => name.endsWith(".js") && !name.startsWith("test_")).map((name) => `game/${name}`),
  ...readdirSync(join(root, "game/faces")).map((name) => `game/faces/${name}`), // for the wheel of the watch
  "parts/lab_corridor.parts.json", // the corridor and the power room are built from their numbers
  "parts/power_room.parts.json",
  "parts/guard_hall.parts.json",
  ...["", "chain_room_look/", "lab_corridor_look/", "power_room_look/", "guard_hall_look/"].flatMap((folder) => readdirSync(join(root, "models/play", folder)).filter((name) => /\.(json|webp)$/.test(name)).map((name) => `models/play/${folder}${name}`)), // from scripts/71
  ...["models/chain_room_look", "models/lab_corridor_look", "models/power_room_look", "models/guard_hall_look"].flatMap((folder) => readdirSync(join(root, folder)).filter((name) => name.endsWith(".webp")).map((name) => `${folder}/${name}`)),
  ...["addons/loaders/GLTFLoader.js", "addons/utils/BufferGeometryUtils.js", "addons/utils/SkeletonUtils.js", "build/three.core.js", "build/three.module.js"].map((name) => `viewer/vendor/three/${name}`),
];
// Programs without the lines that are only notes, and without the space at the start of a line. Everything else stays letter by letter
const bare = (text) => {
  const top = text.match(/^\s*\/\*(?:(?!\*\/)[\s\S])*\*\/\s*\n/)?.[0] ?? ""; // the licence
  return top + text.slice(top.length).replace(/^[ \t]*\/\*(?:(?!\*\/)[\s\S])*\*\/[ \t]*\r?\n/gm, "").replace(/^[ \t]*\/\/.*\r?\n/gm, "").replace(/^[ \t]+/gm, "").replace(/(\r?\n)+/g, "\n");
};
const LICENCE = "viewer/vendor/three/LICENSE.txt"; // a host goes by the ending of a name
for (const file of files) {
  mkdirSync(dirname(join(out, file)), { recursive: true });
  if (file.endsWith(".js")) writeFileSync(join(out, file), bare(readFileSync(join(root, file), "utf8")));
  else cpSync(join(root, file), join(out, file));
}

cpSync(join(root, "viewer/vendor/three/LICENSE"), join(out, LICENCE));
files.push(LICENCE);

const about = "A realistic 3D puzzle game in the browser. A boy finds a huge monster chained up in an old laboratory, frees it, and can then turn into it with his watch. He gets through a corridor with steam and heavy gates, finds a second, electric monster in a flooded power room, and sneaks past a guard whose torch shows what he sees. Third person view, dark concrete and rusty iron, keyboard and mouse or touch.";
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
for (const file of found.filter((file) => file.endsWith(".js") && wanted.has(file))) execFileSync(process.execPath, ["--check", "--input-type=module", "-"], { input: readFileSync(join(out, file)) }); // still a program?
const old = found.filter((file) => !wanted.has(file));
if (old.length) console.log("Left from before, no longer needed:", old.join(", "));
console.log(`${wanted.size} files, ${(found.reduce((sum, file) => sum + statSync(join(out, file)).size, 0) / 1e6).toFixed(2)} MB in link/`);
console.log(JSON.stringify([...wanted].map((file) => ({ as: file, path: join(out, file).replaceAll("\\", "/") }))));
