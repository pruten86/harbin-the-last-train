const q = new URLSearchParams(location.search);
(async () => {
  if (q.has('viewer')) { const m = await import('./viewer'); await m.viewer(q); return; }
  if (q.has('shot')) { const m = await import('./shot'); await m.shot(q); return; }
})().catch(e => { console.error(e); (window as any).__error = String(e?.stack ?? e); });
