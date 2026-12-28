/* Runs in the page (HOOK= of lab/footwalk/whole_slow.cjs): writes down every word that is shown, on the page or on a canvas, and tells which still has Latin letters. For a language with letters of its own. */
(() => {
  const seen = new Map(), OK = /^(hearthlow|\d+ m|\d+ ?%|m|wavecairn games)$/i, add = (s, at) => { s = String(s).trim(); if (s && /[A-Za-z]{2,}/.test(s) && !OK.test(s) && !seen.has(s)) seen.set(s, at); };
  const fill = CanvasRenderingContext2D.prototype.fillText; CanvasRenderingContext2D.prototype.fillText = function (s, ...a) { if (this.canvas.isConnected) add(s, 'canvas'); return fill.call(this, s, ...a); };
  const look = () => { const w = document.createTreeWalker(document.body, 4); let n; while ((n = w.nextNode())) { const e = n.parentElement; if (!e || /SCRIPT|STYLE|OPTION/.test(e.nodeName) || !e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue; add(n.data, e.className || e.nodeName); } };
  addEventListener('DOMContentLoaded', () => { new MutationObserver(look).observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ['class'] }); });
  window.__report = () => (seen.size ? `ENGLISH LEFT ${seen.size}\n` + [...seen].map(([s, a]) => `  [${a}] ${s}`).join('\n') : 'no English left');
})();
