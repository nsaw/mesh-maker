import { noiseGeneration } from './noise/controller';
import { STATE, activeMaster } from './state';
import { setCameraFromState } from './render';
import { setDrapeFrontView } from './drape-ui';
import { gridMinMax } from './geometry';

export function zoomExtents(): void {
  if (!STATE.vertices) return;
  const { meshX, meshY, vertices, rows, cols } = STATE;
  const [zMin, zMax] = gridMinMax(vertices, rows, cols);
  const halfW = meshX / 2, halfH = meshY / 2, halfZ = (zMax - zMin) / 2;
  const radius = Math.sqrt(halfW * halfW + halfH * halfH + halfZ * halfZ);

  const fov = Math.PI / 3;
  const fitDist = radius / Math.tan(fov / 2);
  const targetZoom = Math.max(meshX, meshY) * 1.2 / fitDist;

  STATE.zoom = Math.max(0.1, Math.min(10, targetZoom * 0.85));
  STATE.panX = 0; STATE.panY = 0;
  STATE.orbit = 45; STATE.tilt = -30; STATE.roll = 0;
  // DRAPE looks straight at the carve; its default zoom frames the panel at any carve size.
  if (STATE.mode === 'drape') setDrapeFrontView();

  ['orbit','tilt','roll','zoom'].forEach(k => {
    const sl = document.getElementById('sl_' + k) as HTMLInputElement | null;
    const val = document.getElementById('val_' + k);
    const v = STATE[k as keyof typeof STATE] as number;
    if (sl) sl.value = String(v);
    if (val) val.textContent = typeof v === 'number' ?
      (Number.isInteger(v) ? String(v) : v.toFixed(2)) : String(v);
  });

  setCameraFromState();
}

export function updateStats(): void {
  const el = document.getElementById('statsOverlay')!;
  if (!STATE.vertices) { el.textContent = ''; return; }
  const { cols, rows, genTime, watertight } = STATE;

  // Build stats overlay via DOM methods -- all values are numeric STATE properties (safe)
  el.textContent = '';

  let statData: [string, string][];

  const noisePending = STATE.mode === 'noise' && noiseGeneration.displayPending;
  if (noisePending) {
    statData = [['Preview', `${cols} x ${rows}; display approximation`], ['Export', noiseGeneration.failed ? 'Generation failed; generate again' : 'Waiting for full resolution']];
  } else if (STATE.exportFormat === 'sbp') {
    statData = STATE.sbpStats ? [
      ['Grid', `${STATE.sbpStats.heightmapCols} x ${STATE.sbpStats.heightmapRows}`],
      ['Roughing', STATE.sbpStats.roughingMoves.toLocaleString()],
      ['Finishing', STATE.sbpStats.finishingMoves.toLocaleString()],
      ['SBP Lines', STATE.sbpStats.totalLines.toLocaleString()],
    ] : [];
  } else {
    // Exports read the relief master at full resolution when one is active, not the preview grid.
    const master = activeMaster();
    const ec = master ? master.cols : cols, er = master ? master.rows : rows;
    // Matches src/mesh-writer.ts: top grid, plus a wall quad per boundary edge and a bottom fan
    // from one centre vertex to every boundary node.
    const rim = 2 * (ec + er) - 4;
    const topTris = (ec - 1) * (er - 1) * 2;
    const totalTris = topTris + (watertight ? 3 * rim : 0);
    const verts = ec * er + (watertight ? rim + 1 : 0);
    const estSize = STATE.binary ? (84 + totalTris * 50) : (totalTris * 200);
    statData = [
      ['Vertices', verts.toLocaleString()],
      ['Triangles', totalTris.toLocaleString()],
      ...(master ? [['Preview', `${cols} x ${rows} of ${ec} x ${er}`] as [string, string],
        ['Preview error (p99)', `${STATE.reliefPreviewErrorIn.toFixed(4)}"`] as [string, string]] : []),
      ['Gen time', `${genTime.toFixed(0)}ms`],
      ['Est. size', formatBytes(estSize)],
    ];
  }

  if (!noisePending && STATE.mode === 'noise' && STATE.noiseType === 'voronoi-relief') {
    const [minZ, maxZ] = gridMinMax(STATE.vertices, rows, cols);
    statData.push(['Actual depth', `${(maxZ - minZ).toFixed(3)}"`]);
    if (STATE.reliefTruncatedFrom > 0) {
      statData.push(['Cells capped', `4,096 of ${STATE.reliefTruncatedFrom.toLocaleString()}; raise Cell Size`]);
    }
  }

  for (const [label, value] of statData) {
    const row = document.createElement('div');
    row.className = 'stat-row';
    const labelSpan = document.createElement('span');
    labelSpan.textContent = label;
    const valSpan = document.createElement('span');
    valSpan.className = 'stat-val';
    valSpan.textContent = value;
    row.appendChild(labelSpan);
    row.appendChild(valSpan);
    el.appendChild(row);
  }

  if (STATE.resolution > 600) {
    const warnRow = document.createElement('div');
    warnRow.className = 'stat-row';
    const warnLabel = document.createElement('span');
    warnLabel.textContent = 'Note';
    const warnVal = document.createElement('span');
    warnVal.className = 'stat-warn';
    warnVal.textContent = 'High resolution. Use \u2264600 while modeling for easier tweaking; crank up before exporting for smooth carves.';
    warnRow.appendChild(warnLabel);
    warnRow.appendChild(warnVal);
    el.appendChild(warnRow);
  }
}

export function formatBytes(b: number): string {
  if (b < 1024) return b + 'B';
  if (b < 1024*1024) return (b/1024).toFixed(1) + 'KB';
  return (b/1024/1024).toFixed(1) + 'MB';
}
