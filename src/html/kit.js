/* Helpers of the "html" scenes (src/html_clips.py), available in every scene:
   D duration (s), W, H, PORTRAIT, HOOK (Shorts, scene 0: the hook text covers the subject until then)
   tl           the GSAP timeline, already registered: tl.to(target, {...}, seconds)
   cue("word")  second at which the word is spoken, minus a short lead (next match after the previous call)
   sfx("pop", t, db)   sound effect (src/sfx.py) at second t
   rnd()        random number 0-1, the same at every render (never Math.random) */
const KIT = window.__KIT;
const D = KIT.duration, W = KIT.w, H = KIT.h, PORTRAIT = H > W, HOOK = KIT.hook;
const tl = gsap.timeline({ paused: true });
const __report = { sounds: [], notes: [], errors: [] };
window.addEventListener("error", (e) => __report.errors.push(String(e.message || e)));
let __i = 0, __seed = 7;
const __norm = (w) => w.toLowerCase().replace(/[^\p{L}\p{N}_]/gu, "");
function cue(word, lead = 0.15) {
  for (let i = __i; i < KIT.words.length; i++) {
    if (__norm(KIT.words[i][0]).startsWith(__norm(word))) {
      __i = i + 1;
      return Math.max(0, KIT.words[i][1] - lead);
    }
  }
  __report.notes.push(`[cue] word not found: '${word}'`);
  return D / 2;
}
function sfx(name, t = 0, db = 0) { __report.sounds.push([Math.round(t * 1000) / 1000, name, db]); }
function rnd() { // mulberry32
  __seed = (__seed + 0x6d2b79f5) | 0;
  let t = Math.imul(__seed ^ (__seed >>> 15), 1 | __seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}
function __finish() { // called after the scene's own code
  if (tl.duration() > D + 0.05) __report.notes.push(`[timing] animation ${tl.duration().toFixed(1)} s > narration ${D.toFixed(1)} s`);
  tl.set({}, {}, D);
  window.__timelines = window.__timelines || {};
  window.__timelines["main"] = tl;
  if (KIT.at !== null) tl.seek(KIT.at, false); // one still picture
  if (!KIT.report) return;
  const [l, t, r, b] = KIT.safe, seen = new Set(); // texts that leave the safe area ([data-free] = on purpose)
  const shown = (e) => { for (; e && e.nodeType === 1; e = e.parentElement) {
    const s = getComputedStyle(e);
    if (s.display === "none" || s.visibility === "hidden" || +s.opacity < 0.1) return false; } return true; };
  for (let k = 0; k <= 24; k++) {
    tl.seek((D * k) / 24, false);
    const walk = document.createTreeWalker(document.getElementById("root"), NodeFilter.SHOW_TEXT);
    while (walk.nextNode()) {
      const n = walk.currentNode, p = n.parentElement, text = n.textContent.trim();
      if (!text || seen.has(text) || p.closest("script,style,[data-free]") || !shown(p)) continue;
      const g = document.createRange(); g.selectNodeContents(n);
      const q = g.getBoundingClientRect();
      if (q.width && (q.left < l - 2 || q.right > r + 2 || q.top < t - 2 || q.bottom > b + 2)) {
        seen.add(text); __report.notes.push(`[safe] text outside the safe area: '${text.slice(0, 40)}'`);
      }
    }
  }
  const out = document.createElement("script");
  out.type = "application/json"; out.id = "kit-report";
  out.textContent = JSON.stringify(__report).replace(/</g, "\\u003c");
  document.body.appendChild(out);
}
