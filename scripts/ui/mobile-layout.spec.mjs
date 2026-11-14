import assert from 'node:assert/strict';
import { chromium } from 'playwright';
import { preview } from 'vite';
import { Vector3, Quaternion } from 'three';
import { mkdir } from 'node:fs/promises';

const range = async (page, key, value) => page.locator(`#sl_${key}`).evaluate((element, number) => {
  element.value = String(number);
  element.dispatchEvent(new Event('input', { bubbles: true }));
  element.dispatchEvent(new Event('change', { bubbles: true }));
}, value);
const pane = (page, name) => page.locator(`#tab-${name}`).click();
const open = async (page, name) => {
  const button = page.locator(`#${name}-section-body-toggle`);
  if (await button.getAttribute('aria-expanded') === 'false') await button.click();
};
async function copyState(page) {
  await page.evaluate(() => Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async text => { document.documentElement.dataset.copied = text; } } }));
  if (page.viewportSize().width <= 900) await page.locator('#btnOverflow').click();
  await page.locator('#btnCopyLink').click();
  const link = await page.evaluate(() => document.documentElement.dataset.copied);
  const encoded = new URL(link).searchParams.get('c');
  return encoded ? JSON.parse(Buffer.from(encoded, 'base64url').toString()) : {};
}
async function fit(page) {
  if (page.viewportSize().width <= 900) await page.locator('#btnOverflow').click();
  await page.locator('#btnZoomExtents').click();
  await page.waitForTimeout(100);
}
async function checkTargets(page) {
  const controls = page.locator('button, select, input:not([type="file"]), [role="button"], .editable-value, .check-row label, a');
  for (const control of await controls.all()) {
    if (!(await control.isVisible())) continue;
    const box = await control.boundingBox();
    assert(box && box.height >= 43.99 && box.width >= 43.99, `44 px target ${await control.evaluate(e => e.id || e.className)}: ${JSON.stringify(box)}`);
    await control.scrollIntoViewIfNeeded();
    const receivesPointer = await control.evaluate(element => {
      const box = element.getBoundingClientRect();
      const hit = document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2);
      return hit === element || element.contains(hit);
    });
    assert(receivesPointer, `target receives pointer ${await control.evaluate(e => e.id || e.className)}`);
  }
  const small = await page.evaluate(() => {
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    const found = [];
    while (walker.nextNode()) {
      const node = walker.currentNode, element = node.parentElement;
      if (!element || !node.textContent.trim() || element.closest('option,script,style')) continue;
      const rect = element.getBoundingClientRect(), style = getComputedStyle(element);
      if (rect.width && rect.height && style.visibility === 'visible' && parseFloat(style.fontSize) < 13) found.push([node.textContent.trim(), style.fontSize]);
    }
    return found;
  });
  assert.deepEqual(small, [], 'visible mobile text is at least 13 px with fallback fonts');
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), page.viewportSize().width);
}
async function checkProjectedFit(page, source) {
  const state = { orbit: 235, tilt: -25, roll: 0, zoom: 1, panX: 0, panY: 0, ...await copyState(page) };
  const canvas = await page.locator('#canvasWrap').boundingBox();
  const dims = await page.locator('#dimsOverlay').boundingBox(), stats = await page.locator('#statsOverlay').boundingBox();
  const top = Math.max(96, dims.y + dims.height - canvas.y + 8), bottom = canvas.y + canvas.height - stats.y + 8;
  const frame = { left: 16, right: canvas.width - 16, top, bottom: canvas.height - bottom };
  const phi = (90 + state.tilt) * Math.PI / 180, theta = state.orbit * Math.PI / 180;
  const back = new Vector3(Math.sin(phi) * Math.cos(theta), Math.sin(phi) * Math.sin(theta), Math.cos(phi));
  const forward = back.clone().negate();
  const right = new Vector3().crossVectors(forward, new Vector3(0, 0, 1)).normalize();
  const up = new Vector3().crossVectors(right, forward).normalize();
  if (state.roll) up.applyQuaternion(new Quaternion().setFromAxisAngle(forward, state.roll * Math.PI / 180));
  right.crossVectors(forward, up).normalize();
  const radius = Math.max(source.x, source.y) * 1.2 * Math.max(1, canvas.height / canvas.width) / state.zoom;
  const scale = canvas.height / (2 * Math.tan(Math.PI / 6));
  for (const x of [0, source.x]) for (const y of [0, source.y]) for (const z of [0, source.stock]) {
    const point = new Vector3(x - source.x / 2, y - source.y / 2, z - source.stock / 2);
    const depth = radius - point.dot(back);
    const px = canvas.width / 2 + (point.dot(right) * scale + state.panX * radius) / depth;
    const py = canvas.height / 2 + (-point.dot(up) * scale + state.panY * radius) / depth;
    assert(px >= frame.left - 1 && px <= frame.right + 1 && py >= frame.top - 1 && py <= frame.bottom + 1, `source corner ${px},${py} inside ${JSON.stringify(frame)}`);
  }
}

let server, browser;
try {
  let origin = process.env.MESHCRAFT_UI_ORIGIN;
  if (!origin) {
    server = await preview({ preview: { host: '127.0.0.1', port: 0, strictPort: true } });
    const address = server.httpServer.address();
    assert(address && typeof address !== 'string');
    origin = `http://127.0.0.1:${address.port}`;
  }
  browser = await chromium.launch();
  const receipts = [];
  const output = process.env.MESHCRAFT_SCREENSHOTS;
  if (output) await mkdir(output, { recursive: true });
  for (const [width, height] of [[390, 664], [430, 932], [834, 1112], [1440, 900]]) {
    const context = await browser.newContext({ viewport: { width, height }, hasTouch: width <= 900, acceptDownloads: true });
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.route(/^https:\/\//, route => route.abort());
    await page.goto(origin);
    await page.waitForSelector('#selPreset', { state: 'attached' });
    await page.waitForTimeout(300);
    const initialCanvas = await page.locator('#canvasWrap').boundingBox();
    if (width === 390) assert(initialCanvas.height >= height * 0.7, 'peek gives the visible scene at least 70% of screen height');
    if (output) await page.screenshot({ path: `${output}/${width}-peek.png` });
    if (width > 900) {
      assert.equal(await page.locator('#sidebar').evaluate(e => e.clientWidth), 320);
      assert.equal(await page.locator('#sheetChrome').isVisible(), false);
      assert.equal(await page.locator('.export-bar').evaluate(e => e.parentElement.className), 'viewport');
      const small = await page.locator('body *').evaluateAll(elements => elements.filter(e => e.getBoundingClientRect().width && e.getBoundingClientRect().height && getComputedStyle(e).visibility === 'visible' && parseFloat(getComputedStyle(e).fontSize) < 11).map(e => e.className));
      assert.deepEqual(small, []);
      await context.close();
      receipts.push({ width, desktopSidebar: true });
      continue;
    }
    await checkTargets(page);
    // Export tab plus Export button is the complete file action path.
    await pane(page, 'export');
    const exportBox = await page.locator('#btnExport').boundingBox();
    assert(exportBox.y >= 132 && exportBox.y + exportBox.height <= height);
    const download = page.waitForEvent('download');
    await page.locator('#btnExport').click();
    assert.match((await download).suggestedFilename(), /\.stl$/);
    await checkTargets(page);
    await pane(page, 'shape');
    await range(page, 'resolution', 40);
    await pane(page, 'generator');
    await page.selectOption('#selNoiseType', 'voronoi-relief');
    assert.equal(await page.locator('#tab-generator').textContent(), 'Relief');
    await page.locator('.relief-controls').evaluateAll(sections => sections.forEach(section => {
      section.classList.remove('collapsed'); section.querySelector('.section-header').setAttribute('aria-expanded', 'true');
    }));
    await page.selectOption('#sl_reliefAttractorMode', 'none');
    await range(page, 'reliefRadialFociCount', 0);
    await range(page, 'reliefPillow', 0);
    await page.selectOption('#sl_reliefBaseMode', 'flat');
    await range(page, 'reliefAttractorNoise', 0);
    const count = await page.locator('.relief-controls input, .relief-controls select').evaluateAll(elements => elements.filter(e => e.getBoundingClientRect().width && e.getBoundingClientRect().height).length);
    assert(count <= 22, `all four open relief sections expose ${count} active controls`);
    assert.equal(await page.locator('#sl_reliefInvertProfile').getAttribute('type'), 'checkbox');
    await page.locator('#sl_reliefInvertProfile').check();
    assert.equal(await page.locator('#sl_reliefPillow').isVisible(), false);
    await page.locator('#sl_reliefInvertProfile').uncheck();
    await range(page, 'reliefPillow', 0.4);
    assert.equal(await page.locator('#sl_reliefPillowCoverage').isVisible(), true);
    for (const [mode, x, y, radiusVisible] of [['vertical', false, true, false], ['horizontal', true, false, false], ['radial', true, true, true], ['point', true, true, true]]) {
      await page.selectOption('#sl_reliefAttractorMode', mode);
      assert.equal(await page.locator('#sl_reliefAttractorX').isVisible(), x);
      assert.equal(await page.locator('#sl_reliefAttractorY').isVisible(), y);
      assert.equal(await page.locator('#sl_reliefAttractorRadius').isVisible(), radiusVisible);
    }
    await range(page, 'reliefRadialFociCount', 2);
    assert.equal(await page.locator('#sl_reliefRadialFocus2X').isVisible(), true);
    assert.equal(await page.locator('#sl_reliefRadialFocus3X').isVisible(), false);
    await page.selectOption('#sl_reliefBaseMode', 'wave');
    assert.equal(await page.locator('#sl_reliefBaseAmplitude').isVisible(), true);
    await checkTargets(page);
    if (output) for (const section of ['cells', 'walls-floors', 'layout', 'base']) {
      await page.locator(`#${section}-section-body-toggle`).scrollIntoViewIfNeeded();
      await page.screenshot({ path: `${output}/${width}-${section}.png` });
    }
    // Actual task-tab keyboard navigation uses one tab stop and linked panel roles.
    await page.locator('#tab-generator').focus();
    await page.keyboard.press('ArrowRight');
    assert.equal(await page.evaluate(() => document.activeElement.id), 'tab-view');
    await page.keyboard.press('End');
    assert.equal(await page.evaluate(() => document.activeElement.id), 'tab-sponsors');
    assert.equal(await page.locator('#sponsorsPane').isVisible(), true);
    await page.keyboard.press('Home');
    assert.equal(await page.evaluate(() => document.activeElement.id), 'tab-shape');
    assert.equal(await page.locator('[role="tab"][tabindex="0"]').count(), 1);
    // Snaps do not change camera settings or reconstruct control nodes.
    const cameraBefore = await copyState(page);
    await page.locator('#sl_meshX').evaluate(element => { element.dataset.identity = 'retained'; });
    await page.locator('#sheetHandle').focus();
    await page.keyboard.press('Home');
    await page.keyboard.press('ArrowUp');
    await page.waitForTimeout(50);
    assert.equal(await page.locator('body').getAttribute('data-sheet-snap'), 'half');
    assert.equal(await page.locator('#sl_meshX').getAttribute('data-identity'), 'retained');
    assert.deepEqual(await copyState(page), cameraBefore);
    // Range and canvas pointer gestures cannot start a sheet drag.
    await open(page, 'mesh-dimensions');
    const snapBefore = await page.locator('body').getAttribute('data-sheet-snap');
    const rangeBox = await page.locator('#sl_resolution').boundingBox();
    await page.mouse.move(rangeBox.x + 30, rangeBox.y + 22); await page.mouse.down(); await page.mouse.move(rangeBox.x + 60, rangeBox.y + 22); await page.mouse.up();
    assert.equal(await page.locator('body').getAttribute('data-sheet-snap'), snapBefore);
    // Wide and tall sources fit at peek without overlapping the fixed overlays.
    for (const source of [{ x: 36, y: 4, stock: 0.75 }, { x: 3, y: 24, stock: 0.75 }]) {
      await range(page, 'meshX', source.x); await range(page, 'meshY', source.y); await range(page, 'baseThickness', source.stock);
      await page.locator('#sheetHandle').focus(); await page.keyboard.press('Home');
      await page.waitForTimeout(400);
      await fit(page);
      await checkProjectedFit(page, source);
      await pane(page, 'shape');
    }
    // Real handle pointer movement settles a snap without a browser resize.
    await page.locator('#sheetHandle').focus(); await page.keyboard.press('Home');
    const handle = await page.locator('#sheetHandle').boundingBox();
    await page.mouse.move(handle.x + 100, handle.y + 22); await page.mouse.down(); await page.mouse.move(handle.x + 100, 70, { steps: 12 }); await page.mouse.up();
    assert.equal(await page.locator('body').getAttribute('data-sheet-snap'), 'full');
    await page.locator('#sheetHandle').press('Home');
    // Model keyboard occlusion without resizing the browser. Exercise zero available scene too.
    const beforeKeyboard = await copyState(page);
    await page.evaluate(() => {
      const viewport = window.visualViewport;
      Object.defineProperty(viewport, 'height', { configurable: true, value: 300 });
      viewport.dispatchEvent(new Event('resize'));
    });
    await page.waitForTimeout(100);
    assert.equal(await page.evaluate(() => window.innerHeight), height);
    assert.equal(await page.locator('body').evaluate(e => e.getBoundingClientRect().height), 300);
    assert.deepEqual(await copyState(page), beforeKeyboard);
    await page.evaluate(() => {
      Object.defineProperty(window.visualViewport, 'height', { configurable: true, value: 44 });
      window.visualViewport.dispatchEvent(new Event('resize'));
    });
    await page.waitForTimeout(100);
    assert.equal(await page.locator('#canvasWrap').evaluate(e => e.clientHeight), 0);
    await page.evaluate(() => {
      delete window.visualViewport.height;
      window.visualViewport.dispatchEvent(new Event('resize'));
    });
    await page.waitForTimeout(100);
    const cdp = await context.newCDPSession(page);
    await cdp.send('Emulation.setSafeAreaInsets', { insets: { top: 0, right: 0, bottom: 34, left: 0 } });
    await pane(page, 'export');
    assert.equal(await page.locator('#sidebar').evaluate(e => getComputedStyle(e).paddingBottom), '34px');
    assert((await page.locator('#btnExport').boundingBox()).y + 44 <= height - 34);
    await cdp.send('Emulation.setSafeAreaInsets', { insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    await cdp.detach();
    // Every generation mode keeps its mode-aware task label and leaves Sponsors independent.
    for (const [mode, label] of [['depthmap', 'Image'], ['drape', 'Drape'], ['noise', 'Relief']]) {
      await page.locator(`.mode-tab[data-mode="${mode}"]`).click();
      await pane(page, 'generator');
      assert.equal(await page.locator('#tab-generator').textContent(), label);
      await pane(page, 'sponsors');
      assert.equal(await page.locator('body').getAttribute('class'), `mode-${mode}`);
      await checkTargets(page);
    }
    assert.deepEqual(errors, []);
    receipts.push({ width, visibleCanvas: initialCanvas.height, allOpenReliefControls: count, targets: true, fit: true, snaps: true, modes: true });
    await context.close();
  }
  process.stdout.write(JSON.stringify(receipts) + '\n');
} finally {
  await browser?.close();
  if (server) await new Promise((resolve, reject) => server.httpServer.close(error => error ? reject(error) : resolve()));
}
