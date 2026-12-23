"use strict";
/* Música do bar (melhoria "Som ambiente"): um sambinha/bossa original,
   sintetizado na hora, sem arquivos de áudio. Cada nível acrescenta camadas:
   1 = violão e baixo, 2 = chocalho, 3+ = melodia. */
(function () {
  const BEAT = 0.5;                       // 120 bpm
  const NOTE = m => 440 * Math.pow(2, (m - 69) / 12);
  // um compasso por acorde: Cmaj7, Am7, Dm7, G7
  const CHORDS = [[36, 60, 64, 67, 71], [33, 60, 64, 67, 69], [38, 60, 62, 65, 69], [31, 59, 62, 65, 67]];
  const MELODY = [[76, 0, 79, 76], [72, 0, 76, 0], [74, 77, 0, 74], [71, 74, 79, 0]];
  let ctx = null, out = null, timer = null, next = 0, bar = 0, level = 0, on = false, touched = false;

  function tone(midi, at, dur, type, vol) {
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = type; o.frequency.value = NOTE(midi);
    g.gain.setValueAtTime(0.0001, at);
    g.gain.exponentialRampToValueAtTime(vol, at + 0.015);
    g.gain.exponentialRampToValueAtTime(0.0001, at + dur);
    o.connect(g); g.connect(out); o.start(at); o.stop(at + dur + 0.02);
  }
  function shaker(at, vol) {
    const n = Math.floor(ctx.sampleRate * 0.05), buf = ctx.createBuffer(1, n, ctx.sampleRate);
    const d = buf.getChannelData(0);
    for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / n);
    const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    s.buffer = buf; f.type = "highpass"; f.frequency.value = 6000; g.gain.value = vol;
    s.connect(f); f.connect(g); g.connect(out); s.start(at);
  }
  function playBar(at) {
    const [bass, ...chord] = CHORDS[bar % 4];
    [0, 2].forEach((b, i) => tone(bass + (i ? 7 : 0), at + b * BEAT, BEAT * 1.4, "triangle", 0.09));
    [0.5, 1.5, 2, 3.5].forEach(b => chord.forEach(n => tone(n, at + b * BEAT, BEAT * 0.6, "sine", 0.022)));
    if (level >= 2) for (let h = 0; h < 8; h++) shaker(at + h * BEAT / 2, h % 2 ? 0.05 : 0.025);
    if (level >= 3) MELODY[bar % 4].forEach((n, b) => { if (n) tone(n, at + b * BEAT, BEAT * 0.9, "triangle", 0.035); });
    bar++;
  }
  function schedule() {
    if (document.hidden) return;
    if (next < ctx.currentTime) next = ctx.currentTime + 0.05;
    while (next < ctx.currentTime + 1.2) { playBar(next); next += BEAT * 4; }
  }
  function refresh() {
    const want = on && level > 0 && touched;   // navegador só libera áudio após um toque/tecla
    if (want && !timer) {
      ctx = ctx || new (window.AudioContext || window.webkitAudioContext)();
      ctx.resume();
      out = ctx.createGain(); out.gain.value = 0.7; out.connect(ctx.destination);
      next = ctx.currentTime + 0.05;
      timer = setInterval(schedule, 250); schedule();
    } else if (!want && timer) {
      clearInterval(timer); timer = null; out.disconnect();
    }
  }
  ["pointerdown", "keydown"].forEach(ev =>
    document.addEventListener(ev, () => { if (!touched) { touched = true; refresh(); } }, true));
  window.barMusic = (lv, enabled) => {
    level = lv; on = enabled;
    try { refresh(); } catch (e) { console.warn("Sem áudio:", e); }
  };
})();
