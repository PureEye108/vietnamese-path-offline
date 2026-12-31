
// The voices of the first level lie inside the program; the page asks for them by name: await VNPACK("A1-nf-....bin") gives a Blob, or null when the program does not have it.
(() => { const W = {}, P = {}; window.VNPACK = (n) => new Promise((ok) => { (W[n] = W[n] || []).push(ok); if (W[n].length === 1) window.ipc.postMessage("pack:" + n); setTimeout(() => ok(null), 40000); });
  window.VNPACKED = (n, i, all, d) => { if (all) { const t = atob(d), b = new Uint8Array(t.length); for (let k = 0; k < t.length; k++) b[k] = t.charCodeAt(k); (P[n] = P[n] || [])[i] = b; if (i < all - 1) return; }
    const b = all && P[n].length === all && !P[n].includes(undefined) ? new Blob(P[n]) : null; delete P[n]; (W[n] || []).forEach((ok) => ok(b)); delete W[n]; }; })();
