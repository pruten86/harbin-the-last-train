import '@fontsource/nanum-myeongjo/400.css';
import '@fontsource/nanum-myeongjo/700.css';
import '@fontsource/song-myung/400.css';
import '@fontsource/old-standard-tt/400.css';
import '@fontsource/old-standard-tt/700.css';
import '@fontsource/old-standard-tt/400-italic.css';
const q = new URLSearchParams(location.search);
(async () => {
  if (q.has('viewer')) { const m = await import('./viewer'); await m.viewer(q); return; }
  if (q.has('shot')) { const m = await import('./shot'); await m.shot(q); return; }
})().catch(e => { console.error(e); (window as any).__error = String(e?.stack ?? e); });
