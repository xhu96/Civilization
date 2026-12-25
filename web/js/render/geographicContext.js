// Geographic label positions are data. The source map has no country-context labels.
import { smoothstep } from "../color.js";
import { LABEL_FONT } from "../world.js";
import { translate, currentLanguage } from "../i18n/index.js";

const cachedBoundaries = new WeakMap();

function municipalityPath(w, owner) {
  let path = cachedBoundaries.get(owner);
  if (path) return path;
  const { county } = w.raw;
  const { grid } = w;
  path = new Path2D();
  for (let i = 0; i < grid.size; i++) {
    if (county[i] < 0) continue;
    for (let d = 0; d < 3; d++) {
      const j = grid.neighbour(i, d);
      if (j < 0 || county[j] < 0 || county[j] === county[i] || owner[j] !== owner[i]) continue;
      const a = grid.corners[d], b = grid.corners[d + 1];
      const x = grid.cx(i), y = grid.cy(i);
      path.moveTo(x + a[0], y + a[1]);
      path.lineTo(x + b[0], y + b[1]);
    }
  }
  cachedBoundaries.set(owner, path);
  return path;
}

export function drawMunicipalityBorders(ctx, w, s, Rpx, lens) {
  if (!w.raw.municipalBoundaries || Rpx < 7) return;
  const alpha = smoothstep(7, 16, Rpx) * (lens ? 0.56 : 0.45);
  ctx.save();
  ctx.strokeStyle = `rgba(42,36,23,${alpha})`;
  ctx.lineWidth = 1.3 / s;
  ctx.setLineDash([3.4 / s, 2.6 / s]);
  ctx.stroke(municipalityPath(w, lens?.geography?.owner || w.raw.owner));
  ctx.restore();
}

export function drawGeographicLabels(ctx, vp, w, Rpx) {
  if (!w.raw.geographicLabels || Rpx > 16) return;
  ctx.save();
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.lineJoin = "round";
  for (const label of w.raw.geographicLabels) {
    const sea = label.kind === "sea";
    const alpha = 1 - smoothstep(sea ? 9 : 6, sea ? 16 : 12, Rpx);
    if (alpha <= 0.02) continue;
    const x = (label.x - vp.x0) * vp.s, y = (label.y - vp.y0) * vp.s;
    if (x < -120 || x > vp.cssW + 120 || y < -40 || y > vp.cssH + 40) continue;
    const px = Math.max(12, Math.min(21, 10 + Rpx * 1.15));
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(label.angle * Math.PI / 180);
    ctx.font = `${sea ? "italic" : "normal"} ${px}px ${LABEL_FONT}`;
    if ("letterSpacing" in ctx) ctx.letterSpacing = (sea ? 1.8 : 2) + "px";
    ctx.strokeStyle = `rgba(14,22,24,${0.48 * alpha})`;
    ctx.fillStyle = sea ? `rgba(206,226,230,${0.77 * alpha})` : `rgba(224,218,190,${0.74 * alpha})`;
    ctx.lineWidth = 2.5;
    const native = label.name.toLowerCase().replace(/\b[a-z]/g, c => c.toUpperCase());
    const display = translate(native).toLocaleUpperCase(currentLanguage());
    ctx.strokeText(display, 0, 0);
    ctx.fillText(display, 0, 0);
    ctx.restore();
  }
  ctx.restore();
}


// At map scale the long arms of several Kosovo reservoirs are narrower than an illustrated hex.
const reservoirPaths = new WeakMap();
export function drawReservoirOutlines(ctx, w, s, Rpx) {
  const outlines = w.raw.reservoirOutlines;
  if (!outlines?.length) return;
  let path = reservoirPaths.get(outlines);
  if (!path) {
    path = new Path2D();
    for (const feature of outlines) {
      for (const ring of feature.rings) {
        path.moveTo(ring[0], ring[1]);
        for (let i = 2; i < ring.length; i += 2) path.lineTo(ring[i], ring[i + 1]);
        path.closePath();
      }
    }
    reservoirPaths.set(outlines, path);
  }
  ctx.save();
  ctx.fillStyle = "#337e9a";
  ctx.strokeStyle = "#80b5bd";
  ctx.lineWidth = (Rpx < 11 ? 0.45 : 0.75) / s;
  ctx.fill(path, "evenodd");
  ctx.stroke(path);
  ctx.restore();
}
