// Small local server for the model viewer and the game. Only this computer can open it.
// Run: node viewer/serve.mjs   then open http://localhost:8123/viewer/ or http://localhost:8123/game/
// To play on a phone in the same Wi-Fi: node viewer/serve.mjs wifi   It uses another port, gives out only the files of the game,
// answers only devices of a home network, and prints the address to open. Stop it with Ctrl+C when you are done.
import { createReadStream, readFileSync, statSync } from "node:fs";
import { createServer } from "node:http";
import { networkInterfaces } from "node:os";
import { dirname, extname, join, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";

const WIFI = process.argv[2] === "wifi", HOST = WIFI ? process.argv[3] ?? "0.0.0.0" : "127.0.0.1"; // "wifi 127.0.0.1" tries it out without opening it to others
const PORT = WIFI ? 8124 : 8123;
const HOME = /^(::ffff:)?(127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/; // addresses that exist only inside a home network
const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const allowed = WIFI
  ? [...["game", "viewer/vendor", "models/chain_room_look", "models/lab_corridor_look", "models/power_room_look"].map((folder) => join(root, folder) + sep), ...["chain_room", "hero", "haddad", "saeq"].map((name) => join(root, "models", `${name}.glb`)), ...["lab_corridor", "power_room"].map((name) => join(root, "parts", `${name}.parts.json`))]
  : ["viewer", "models", "game", "parts"].map((folder) => join(root, folder) + sep);
const types = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".glb": "model/gltf-binary",
  ".webp": "image/webp",
  ".txt": "text/plain; charset=utf-8",
};

// The running build (scripts/live_view.py) adds one event per line. The page asks for the ones it has not seen yet.
const liveFile = join(root, "viewer", "live", "build.jsonl");
let live = { stamp: "", run: null, lines: [], changed: 0 };
function readLive() {
  try {
    const { size, mtimeMs } = statSync(liveFile);
    const stamp = `${size}-${mtimeMs}`;
    if (stamp !== live.stamp) {
      const text = readFileSync(liveFile, "utf8");
      const lines = text.slice(0, text.lastIndexOf("\n") + 1).split("\n").filter(Boolean); // skip a half-written line
      if (lines.length) live = { stamp, run: JSON.parse(lines[0]).run, lines, changed: mtimeMs };
    }
  } catch {
    // no build yet, or the file is being replaced right now: keep what we have
  }
  return live;
}

const server = createServer((request, response) => {
  const fail = (code) => response.writeHead(code, { "content-type": "text/plain" }).end(String(code));
  if (WIFI && !HOME.test(request.socket.remoteAddress ?? "")) return request.socket.destroy();
  let path;
  try {
    path = decodeURIComponent(new URL(request.url, "http://localhost").pathname);
  } catch {
    return fail(400);
  }
  if (WIFI && path === "/") return response.writeHead(302, { location: "/game/" }).end();
  if (path === "/live" && !WIFI) {
    const { run, lines, changed } = readLive();
    const query = new URL(request.url, "http://localhost").searchParams;
    const after = query.get("run") === run ? Math.max(0, Number.parseInt(query.get("after"), 10) || 0) : 0;
    response.writeHead(200, { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" });
    return response.end(`{"run":${JSON.stringify(run)},"quiet_ms":${Math.round(Date.now() - changed)},"events":[${lines.slice(after).join(",")}]}`);
  }
  if (path === "/" || path === "/viewer") return response.writeHead(302, { location: "/viewer/" }).end();
  if (path === "/game") return response.writeHead(302, { location: "/game/" }).end();
  if (path.endsWith("/")) path += "index.html";
  const file = resolve(join(root, path));
  if (!allowed.some((folder) => file.startsWith(folder))) return fail(404);
  let info;
  try {
    info = statSync(file);
  } catch {
    return fail(404);
  }
  if (!info.isFile()) return fail(404);
  response.writeHead(200, {
    "content-type": types[extname(file)] ?? "application/octet-stream",
    "content-length": info.size,
    "cache-control": "no-store",
  });
  createReadStream(file).pipe(response);
});

server.on("error", (error) => {
  console.error(error.code === "EADDRINUSE" ? `Port ${PORT} is busy: the ${WIFI ? "game" : "viewer"} may already be running.` : error.message);
  process.exit(1);
});
server.listen(PORT, HOST, () => {
  if (!WIFI) return console.log(`Viewer ready: http://localhost:${PORT}/viewer/`);
  const addresses = Object.values(networkInterfaces()).flat().filter((a) => a.family === "IPv4" && !a.internal && HOME.test(a.address)).map((a) => a.address);
  console.log(addresses.length ? `Open this on your phone (same Wi-Fi):\n${addresses.map((a) => `  http://${a}:${PORT}`).join("\n")}` : "This computer is not in a home network right now.");
});
