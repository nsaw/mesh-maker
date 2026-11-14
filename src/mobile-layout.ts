import { STATE } from './state';
import { resizeCanvas } from './render';
import { captureSidebarView, restoreSidebarView, showSidebarPane } from './sidebar-state';

type Pane = 'shape' | 'generator' | 'view' | 'export' | 'sponsors';
type Snap = 'peek' | 'half' | 'full';
const panes: Pane[] = ['shape', 'generator', 'view', 'export', 'sponsors'];
const snaps: Snap[] = ['peek', 'half', 'full'];
const views = new Map<Pane, { scroll: number; focus: string | null }>();
let active: Pane = 'shape';
let snap: Snap = 'peek';
let installed = false;
const mobile = (): boolean => matchMedia('(max-width: 900px)').matches;

/** Only presentation state lives here. Generation controls remain their original DOM nodes. */
export function syncMobilePanes(): void {
  if (!installed) return;
  const label = STATE.mode === 'noise' ? STATE.noiseType === 'voronoi-relief' ? 'Relief' : 'Noise' : STATE.mode === 'depthmap' ? 'Image' : 'Drape';
  document.getElementById('tab-generator')!.textContent = label;
  document.getElementById('sidebar')!.dataset.summary = `${label} · ${Number(STATE.meshX.toFixed(3))} x ${Number(STATE.meshY.toFixed(3))} in`;

  document.querySelectorAll<HTMLElement>('[data-control-pane]').forEach(pane => {
    const selected = pane.dataset.controlPane === active;
    pane.dataset.mobileHidden = String(!selected);
    if (mobile()) {
      pane.setAttribute('role', 'tabpanel');
      pane.setAttribute('aria-labelledby', `tab-${pane.dataset.controlPane}`);
    } else {
      pane.removeAttribute('role');
      pane.removeAttribute('aria-labelledby');
    }
  });
  for (const pane of panes) {
    const tab = document.getElementById(`tab-${pane}`)!;
    tab.setAttribute('aria-selected', String(active === pane));
    tab.tabIndex = active === pane ? 0 : -1;
  }
  const sponsors = document.getElementById('sponsorsPane')!;
  if (mobile()) {
    sponsors.setAttribute('role', 'tabpanel');
    sponsors.setAttribute('aria-labelledby', 'tab-sponsors');
  } else {
    sponsors.removeAttribute('role');
    sponsors.setAttribute('aria-labelledby', 'sponsorsHeading');
  }
}

export function selectMobilePane(pane: Pane, focus = false): void {
  const sidebar = document.getElementById('sidebar')!;
  const focused = document.activeElement;
  views.set(active, { scroll: sidebar.scrollTop, focus: focused instanceof HTMLElement && sidebar.contains(focused) ? focused.id : null });
  active = pane;
  showSidebarPane(pane === 'sponsors' ? 'sponsors' : 'controls', false);
  syncMobilePanes();
  const view = views.get(pane);
  sidebar.scrollTop = view?.scroll ?? 0;
  if (focus && view?.focus) document.getElementById(view.focus)?.focus({ preventScroll: true });
  if (mobile() && pane === 'export') setSheetSnap('full');
  else if (mobile() && snap === 'peek') setSheetSnap('half');
}

function availableHeight(): number {
  return Math.max(0, (window.visualViewport?.height ?? innerHeight) - document.querySelector<HTMLElement>('.header')!.getBoundingClientRect().height);
}

function snapHeight(value: Snap): number {
  const available = availableHeight();
  return Math.min(available, value === 'peek' ? 120 : value === 'half' ? Math.max(120, available * 0.52) : available);
}

export function setSheetSnap(value: Snap): void {
  snap = value;
  document.body.dataset.sheetSnap = snap;
  document.getElementById('sheetHandle')!.setAttribute('aria-expanded', String(value !== 'peek'));
  document.getElementById('sheetPosition')!.textContent = value === 'peek' ? 'Controls' : value === 'half' ? 'Controls, half height' : 'Controls, full height';
  layoutSheet();
}

function layoutSheet(height = snapHeight(snap)): void {
  const viewport = window.visualViewport;
  document.documentElement.style.setProperty('--app-height', `${viewport?.height ?? innerHeight}px`);
  document.documentElement.style.setProperty('--app-top', `${viewport?.offsetTop ?? 0}px`);
  document.documentElement.style.setProperty('--sheet-height', `${height}px`);
  requestAnimationFrame(resizeCanvas);
}

export function setupMobileLayout(): void {
  installed = true;
  const sidebar = document.getElementById('sidebar')!;
  const toolbar = document.getElementById('viewportToolbar')!;
  const exportBar = document.querySelector<HTMLElement>('.export-bar')!;
  const exportHome = exportBar.parentElement!;
  const overflow = document.getElementById('btnOverflow')!;
  const handle = document.getElementById('sheetHandle')!;
  const media = matchMedia('(max-width: 900px)');
  let overflowOpen = false;
  const closeOverflow = (): void => {
    overflowOpen = false;
    toolbar.classList.remove('overflow-open');
    overflow.setAttribute('aria-expanded', 'false');
  };
  overflow.addEventListener('click', () => {
    overflowOpen = !overflowOpen;
    toolbar.classList.toggle('overflow-open', overflowOpen);
    overflow.setAttribute('aria-expanded', String(overflowOpen));
  });
  toolbar.addEventListener('click', event => { if ((event.target as HTMLElement).closest('button')) closeOverflow(); });
  document.addEventListener('pointerdown', event => {
    if (!toolbar.contains(event.target as Node) && !overflow.contains(event.target as Node)) closeOverflow();
  });
  document.addEventListener('keydown', event => { if (event.key === 'Escape' && overflowOpen) { closeOverflow(); overflow.focus(); } });
  document.querySelectorAll<HTMLButtonElement>('[role="tab"][data-pane]').forEach(tab => {
    tab.addEventListener('click', () => selectMobilePane(tab.dataset.pane as Pane));
    tab.addEventListener('keydown', event => {
      const index = panes.indexOf(tab.dataset.pane as Pane);
      const next = event.key === 'Home' ? 0 : event.key === 'End' ? panes.length - 1 : event.key === 'ArrowRight' ? (index + 1) % panes.length : event.key === 'ArrowLeft' ? (index + panes.length - 1) % panes.length : null;
      if (next === null) return;
      event.preventDefault();
      selectMobilePane(panes[next]);
      document.getElementById(`tab-${panes[next]}`)!.focus();
    });
  });
  document.getElementById('btnSponsorsBack')!.addEventListener('click', () => { active = 'shape'; syncMobilePanes(); });
  document.querySelectorAll('.mode-tab').forEach(tab => tab.addEventListener('click', () => {
    if (active === 'sponsors') active = 'generator';
    syncMobilePanes();
  }));
  let drag: { id: number; startY: number; startHeight: number; moved: boolean } | null = null;
  let suppressClick = false;
  handle.addEventListener('pointerdown', event => {
    if (!mobile() || !event.isPrimary || event.button !== 0) return;
    drag = { id: event.pointerId, startY: event.clientY, startHeight: snapHeight(snap), moved: false };
    handle.setPointerCapture(event.pointerId);
  });
  handle.addEventListener('pointermove', event => {
    if (!drag || event.pointerId !== drag.id) return;
    const delta = drag.startY - event.clientY;
    drag.moved ||= Math.abs(delta) > 5;
    if (drag.moved) layoutSheet(Math.max(Math.min(120, availableHeight()), Math.min(availableHeight(), drag.startHeight + delta)));
  });
  const endDrag = (event: PointerEvent): void => {
    if (!drag || event.pointerId !== drag.id) return;
    const cancelled = event.type === 'pointercancel';
    if (drag.moved && !cancelled) {
      const height = Math.max(0, drag.startHeight + drag.startY - event.clientY);
      setSheetSnap(snaps.reduce((best, candidate) => Math.abs(snapHeight(candidate) - height) < Math.abs(snapHeight(best) - height) ? candidate : best));
    } else layoutSheet();
    suppressClick = drag.moved;
    drag = null;
  };
  handle.addEventListener('pointerup', endDrag);
  handle.addEventListener('pointercancel', endDrag);
  handle.addEventListener('click', () => {
    if (!suppressClick) setSheetSnap(snaps[(snaps.indexOf(snap) + 1) % snaps.length]);
    suppressClick = false;
  });
  handle.addEventListener('keydown', event => {
    const index = snaps.indexOf(snap);
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? 2 : event.key === 'ArrowUp' ? Math.min(2, index + 1) : event.key === 'ArrowDown' ? Math.max(0, index - 1) : null;
    if (next === null) return;
    event.preventDefault();
    setSheetSnap(snaps[next]);
  });
  const breakpoint = (): void => {
    const focus = captureSidebarView();
    if (mobile()) document.getElementById('mobileExportHost')!.append(exportBar);
    else exportHome.append(exportBar);
    closeOverflow();
    syncMobilePanes();
    layoutSheet();
    restoreSidebarView(focus);
  };
  media.addEventListener('change', breakpoint);
  window.addEventListener('resize', () => layoutSheet());
  window.visualViewport?.addEventListener('resize', () => layoutSheet());
  window.visualViewport?.addEventListener('scroll', () => layoutSheet());
  new ResizeObserver(() => resizeCanvas()).observe(document.getElementById('canvasWrap')!);
  new ResizeObserver(() => resizeCanvas()).observe(sidebar);
  setSheetSnap('peek');
  breakpoint();
}
