// Unpacked bolt records from data/bolts.bin. Positions use 1/32 of a cell.
function readTrace([event, stage, stages, record]) {
  const bytes = Uint8Array.from(atob(record), c => c.charCodeAt(0));
  const data = new DataView(bytes.buffer);
  let offset = 0, points = 0;
  const paths = [];
  for (;;) {
    const n = data.getUint16(offset, true);
    offset += 2;
    if (!n) break;
    const path = [];
    for (let j = 0; j < n; ++j, offset += 6) {
      path.push([data.getUint16(offset, true) / 32, data.getUint16(offset + 2, true) / 32,
                 bytes[offset + 4], bytes[offset + 5]]);
    }
    paths.push(path);
    points += n;
  }
  if (offset !== bytes.length || !points) throw Error('Incomplete path data');
  const id = String(event).padStart(3, '0') + (stages === 1 ? '' : '-' + stage);
  return {id, event, stage, stages, points, paths, bytes: 940 + bytes.length};
}

// Use the same window for the source, the coordinates and the reconstruction.
// Padding outside the 512 × 238 field keeps tall bolts at the original scale.
function traceWindow(trace, maps) {
  if (trace.event === 5) return [99, 60, 100, 60];
  let left = 512, right = 0, top = 238, bottom = 0;
  for (let i = 0; i < 512 * 238; ++i) {
    if (maps[i] <= 16 && maps[512 * 238 + i] <= 16) continue;
    const x = i % 512, y = Math.floor(i / 512);
    left = Math.min(x, left);
    right = Math.max(x, right);
    top = Math.min(y, top);
    bottom = Math.max(y, bottom);
  }
  const w = 5 * Math.ceil(Math.max((right - left + 1) / 5, (bottom - top + 1) / 3, 6) * 1.15);
  const h = w * 3 / 5;
  return [Math.floor((left + right + 1 - w) / 2), Math.floor((top + bottom + 1 - h) / 2), w, h];
}

function tracePanels(trace, maps) {
  if (maps.length !== 512 * 238 * 2) throw Error('Incomplete light maps');
  const [x0, y0, w, h] = traceWindow(trace, maps);
  const canvas = body => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 360" width="600" height="360">
    <rect width="600" height="360" fill="#080d14"/>${body}</svg>`;
  function light(start) {
    const levels = Array.from({length: 256}, () => []);
    for (let y = Math.max(0, y0); y < Math.min(y0 + h, 238); ++y) {
      for (let x = Math.max(0, x0); x < Math.min(x0 + w, 512); ++x) {
        const v = maps[start + 512 * y + x];
        if (v) levels[v].push(`M${x-x0} ${y-y0}h1v1h-1z`);
      }
    }
    const lines = levels.map((pixels, value) => pixels.length ?
      `<path opacity="${Math.min(1, value / 165).toFixed(4)}" d="${pixels.join('')}"/>` : '').join('');
    return canvas(`<g fill="#e8dcff" shape-rendering="crispEdges" transform="scale(${600 / w})">${lines}</g>`);
  }
  const grid = '<defs><pattern id="grid" width="60" height="60" patternUnits="userSpaceOnUse"><path d="M60 0H0V60" fill="none" stroke="#233042" stroke-width="2"/></pattern></defs><rect width="600" height="360" fill="url(#grid)"/>';
  const r = Math.max(2.15, Math.min(4.7, 740 / w));
  const lines = trace.paths.map((path, k) => {
    const color = ['#8acaff','#ffc17a','#65ddc3','#f0f6fc'][k % 4];
    const pts = path.map(([x,y]) => [((x-x0+.5)*600/w).toFixed(2), ((y-y0+.5)*360/h).toFixed(2)]);
    const dots = pts.map(([x,y]) => `<circle cx="${x}" cy="${y}" r="${r}"/>`).join('');
    return `<g fill="${color}"><polyline stroke="${color}" stroke-width="${Math.max(1,r*.48)}" fill="none" points="${pts.join(' ')}"/>${dots}</g>`;
  }).join('');
  return [light(0), canvas(grid + lines), light(512 * 238)];
}

if (typeof module !== 'undefined') module.exports = {readTrace, tracePanels};
