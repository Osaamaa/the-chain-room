// What feet can meet: every solid thing that stands on the floor, seen from above.
// far(x, z): metres to its outline, less than 0 inside. way(x, z, out): straight away from it. climb: low enough to step onto.
// thin: a chain that lies on the floor, to step over. near(x, z): its nearest place { x, y, z } and the way across it { nx, nz }.
const HANGS = 0.6; // things that hang higher than this do not meet a foot

function asThing({ box, round, centre, radius, thin }, stepUp) {
  const top = box.max.y, climb = !thin && top <= stepUp;
  if (round) {
    return {
      top, climb,
      far: (x, z) => Math.hypot(x - centre.x, z - centre.z) - radius,
      way(x, z, out) {
        const dx = x - centre.x, dz = z - centre.z, d = Math.hypot(dx, dz);
        return d ? out.set(dx / d, 0, dz / d) : out.set(1, 0, 0);
      },
    };
  }
  const cx = (box.min.x + box.max.x) / 2, cz = (box.min.z + box.max.z) / 2, hx = (box.max.x - box.min.x) / 2, hz = (box.max.z - box.min.z) / 2;
  return {
    top, climb,
    far(x, z) {
      const dx = Math.abs(x - cx) - hx, dz = Math.abs(z - cz) - hz;
      return dx > 0 && dz > 0 ? Math.hypot(dx, dz) : Math.max(dx, dz);
    },
    way(x, z, out) {
      const dx = Math.abs(x - cx) - hx, dz = Math.abs(z - cz) - hz, sx = x < cx ? -1 : 1, sz = z < cz ? -1 : 1;
      if (dx > 0 && dz > 0) return out.set(dx * sx, 0, dz * sz).normalize();
      return dx > dz ? out.set(sx, 0, 0) : out.set(0, 0, sz);
    },
  };
}

// dots: points along the chain, radius: half as wide as its links
export function asLine(dots, radius) {
  const best = { x: 0, y: 0, z: 0, nx: 0, nz: 0, d: 0 };
  const near = (x, z) => {
    best.d = Infinity;
    for (let i = 1; i < dots.length; i++) {
      const a = dots[i - 1], b = dots[i], ex = b.x - a.x, ez = b.z - a.z, long = ex * ex + ez * ez;
      const t = Math.max(0, Math.min(1, ((x - a.x) * ex + (z - a.z) * ez) / long)), px = a.x + ex * t, pz = a.z + ez * t, d = Math.hypot(x - px, z - pz);
      if (d < best.d) (best.d = d), (best.x = px), (best.z = pz), (best.y = a.y + (b.y - a.y) * t), (best.nx = -ez / Math.sqrt(long)), (best.nz = ex / Math.sqrt(long));
    }
    return best;
  };
  return { thin: true, climb: false, radius, near, far: (x, z) => near(x, z).d - radius, height: (x, z) => near(x, z).y + radius };
}

export function makeGround(solids, grounds, stepUp, lines = []) {
  const known = new WeakMap();
  const thing = (solid) => known.get(solid) ?? known.set(solid, asThing(solid, stepUp)).get(solid);
  return {
    floor(x, z) {
      let height = 0;
      for (const box of grounds) if (x >= box.min.x && x <= box.max.x && z >= box.min.z && z <= box.max.z) height = Math.max(height, box.max.y);
      return height;
    },
    // A step counts when its edge is near, on either side
    things(x, z, reach) {
      const found = [];
      let under = null; // what he stands on, with its edge far away
      for (const solid of solids) {
        if (solid.box.min.y > HANGS || solid.lies || solid.role === "waiting") continue; // a chain that lies is one of the lines
        const t = thing(solid), far = t.far(x, z);
        if (t.climb ? Math.abs(far) < reach : far < reach) found.push(t);
        else if (t.climb && far < 0) under = t;
      }
      for (const line of lines) if (line.far(x, z) < reach) found.push(line);
      if (under && found.length) found.push(under); // a foot that looks for a place next to something else still needs to know its height
      return found;
    },
  };
}
