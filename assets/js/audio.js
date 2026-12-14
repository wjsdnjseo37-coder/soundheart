/* 사운드하트 — Web Audio 앰비언트 엔진 + 한국어 낭독(TTS) + 시각화 */
window.SH_AUDIO = (() => {
  'use strict';

  function makeNoiseBuffer(ctx, seconds, color) {
    const len = Math.floor(ctx.sampleRate * seconds);
    const buf = ctx.createBuffer(1, len, ctx.sampleRate);
    const d = buf.getChannelData(0);
    let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0, last = 0;
    for (let i = 0; i < len; i++) {
      const white = Math.random() * 2 - 1;
      if (color === 'pink') {
        b0 = 0.99886 * b0 + white * 0.0555179;
        b1 = 0.99332 * b1 + white * 0.0750759;
        b2 = 0.96900 * b2 + white * 0.1538520;
        b3 = 0.86650 * b3 + white * 0.3104856;
        b4 = 0.55000 * b4 + white * 0.5329522;
        b5 = -0.7616 * b5 - white * 0.0168980;
        d[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + white * 0.5362) * 0.11;
        b6 = white * 0.115926;
      } else if (color === 'brown') {
        last = (last + 0.02 * white) / 1.02;
        d[i] = last * 3.2;
      } else {
        d[i] = white * 0.6;
      }
    }
    return buf;
  }

  class SoundEngine {
    constructor() {
      this.ctx = null; this.master = null; this.analyser = null;
      this.nodes = []; this.timers = []; this.scene = null; this.volume = 0.9; this.muted = false;
    }
    ensure() {
      if (this.ctx) return this.ctx;
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      this.ctx = new AC();
      this.master = this.ctx.createGain();
      this.master.gain.value = 0;
      this.analyser = this.ctx.createAnalyser();
      this.analyser.fftSize = 512;
      this.analyser.smoothingTimeConstant = 0.85;
      this.master.connect(this.analyser);
      this.analyser.connect(this.ctx.destination);
      return this.ctx;
    }
    _buf(color, seconds = 4) {
      if (!this._cache) this._cache = {};
      if (!this._cache[color]) this._cache[color] = makeNoiseBuffer(this.ctx, seconds, color);
      return this._cache[color];
    }
    _noise(color, gainVal, filterType, freq, q = 1) {
      const src = this.ctx.createBufferSource();
      src.buffer = this._buf(color);
      src.loop = true;
      const flt = this.ctx.createBiquadFilter();
      flt.type = filterType; flt.frequency.value = freq; flt.Q.value = q;
      const g = this.ctx.createGain();
      g.gain.value = gainVal;
      src.connect(flt); flt.connect(g); g.connect(this.master);
      src.start();
      this.nodes.push(src, flt, g);
      return { src, flt, g };
    }
    _osc(type, freq, gainVal, detune = 0) {
      const o = this.ctx.createOscillator();
      o.type = type; o.frequency.value = freq; o.detune.value = detune;
      const g = this.ctx.createGain(); g.gain.value = gainVal;
      o.connect(g); g.connect(this.master); o.start();
      this.nodes.push(o, g);
      return { o, g };
    }
    _lfo(freq, depth, target, base) {
      const l = this.ctx.createOscillator();
      l.frequency.value = freq;
      const g = this.ctx.createGain();
      g.gain.value = depth;
      l.connect(g); g.connect(target);
      if (base !== undefined) target.value = base;
      l.start();
      this.nodes.push(l, g);
      return l;
    }
    _later(fn, minMs, maxMs) {
      const loop = () => {
        const t = setTimeout(() => { try { fn(); } catch (e) {} loop(); }, minMs + Math.random() * (maxMs - minMs));
        this.timers.push(t);
      };
      loop();
    }

    build(scene) {
      const c = this.ctx;
      switch (scene) {
        case 'rain': {
          this._noise('white', .26, 'lowpass', 2100, .7);
          this._noise('white', .07, 'highpass', 4200, .5);
          this._noise('pink', .1, 'bandpass', 900, .6);
          // 바람이 지나가는 듯한 아주 느린 변화
          this._lfo(.06, .05, this.nodes[this.nodes.length - 1].gain, .1);
          break;
        }
        case 'cafe': {
          this._noise('brown', .3, 'lowpass', 520, .8);
          this._osc('sine', 174, .012);
          this._osc('sine', 261.6, .008, 4);
          const b = this._noise('pink', .06, 'bandpass', 1200, 1.4);
          this._lfo(.18, .035, b.g.gain, .06);
          break;
        }
        case 'fire': {
          this._noise('brown', .34, 'lowpass', 700, .7);
          const cr = this._noise('white', .001, 'bandpass', 1800, 4);
          this._later(() => {
            const t = c.currentTime;
            cr.g.gain.cancelScheduledValues(t);
            cr.g.gain.setValueAtTime(0.0001, t);
            cr.g.gain.exponentialRampToValueAtTime(.05 + Math.random() * .09, t + .01);
            cr.g.gain.exponentialRampToValueAtTime(.0001, t + .07 + Math.random() * .1);
          }, 260, 1400);
          this._osc('sine', 62, .015);
          break;
        }
        case 'forest': {
          this._noise('pink', .2, 'lowpass', 900, .6);
          this._noise('pink', .06, 'bandpass', 2400, .8);
          this._later(() => {
            const t = c.currentTime;
            const o = this.ctx.createOscillator();
            const g = this.ctx.createGain();
            o.type = 'sine';
            const base = 1900 + Math.random() * 1400;
            o.frequency.setValueAtTime(base, t);
            o.frequency.exponentialRampToValueAtTime(base * 1.5, t + .09);
            o.frequency.exponentialRampToValueAtTime(base * .85, t + .22);
            g.gain.setValueAtTime(.0001, t);
            g.gain.exponentialRampToValueAtTime(.05, t + .02);
            g.gain.exponentialRampToValueAtTime(.0001, t + .3);
            o.connect(g); g.connect(this.master);
            o.start(t); o.stop(t + .35);
          }, 1400, 5200);
          break;
        }
        case 'ocean': {
          const w = this._noise('pink', .3, 'lowpass', 680, .5);
          this._lfo(.08, .16, w.g.gain, .28);
          this._noise('white', .04, 'highpass', 3000, .6);
          break;
        }
        case 'night': {
          this._noise('pink', .08, 'lowpass', 700, .5);
          this._osc('sine', 110, .02);
          this._osc('sine', 164.8, .014, -3);
          this._osc('sine', 220, .01, 5);
          this._lfo(.03, .008, this.nodes[this.nodes.length - 1].gain, .01);
          break;
        }
        case 'library': {
          this._noise('brown', .12, 'lowpass', 420, .7);
          this._osc('sine', 130.8, .008);
          const pg = this._noise('white', .001, 'bandpass', 1500, 3);
          this._later(() => {
            const t = c.currentTime;
            pg.g.gain.cancelScheduledValues(t);
            pg.g.gain.setValueAtTime(.0001, t);
            pg.g.gain.exponentialRampToValueAtTime(.045, t + .02);
            pg.g.gain.exponentialRampToValueAtTime(.0001, t + .18);
          }, 4200, 9000);
          break;
        }
        case 'snow': {
          const n = this._noise('white', .2, 'lowpass', 1100, .6);
          this._lfo(.05, .1, n.g.gain, .2);
          this._noise('pink', .05, 'highpass', 2600, .5);
          break;
        }
        case 'city': {
          this._noise('brown', .22, 'lowpass', 480, .6);
          this._noise('white', .04, 'bandpass', 1600, 1.2);
          this._osc('sine', 98, .01);
          break;
        }
        case 'aurora':
        default: {
          this._noise('pink', .14, 'lowpass', 800, .5);
          this._osc('sine', 146.8, .016);
          this._osc('sine', 220, .01, 6);
          this._osc('sine', 293.7, .006, -4);
          break;
        }
      }
    }

    async start(scene) {
      const ctx = this.ensure();
      if (!ctx) return false;
      if (ctx.state === 'suspended') { try { await ctx.resume(); } catch (e) {} }
      this.clearNodes();
      this.scene = scene || 'aurora';
      this.build(this.scene);
      const t = ctx.currentTime;
      this.master.gain.cancelScheduledValues(t);
      this.master.gain.setValueAtTime(Math.max(.0001, this.master.gain.value), t);
      this.master.gain.linearRampToValueAtTime(this.muted ? 0 : this.volume, t + 1.1);
      return true;
    }
    clearNodes() {
      this.timers.forEach((t) => clearTimeout(t));
      this.timers = [];
      this.nodes.forEach((n) => {
        try { if (n.stop) n.stop(0); } catch (e) {}
        try { n.disconnect(); } catch (e) {}
      });
      this.nodes = [];
    }
    stop(fade = .5) {
      if (!this.ctx) return;
      const t = this.ctx.currentTime;
      try {
        this.master.gain.cancelScheduledValues(t);
        this.master.gain.setValueAtTime(this.master.gain.value, t);
        this.master.gain.linearRampToValueAtTime(0, t + fade);
      } catch (e) {}
      const old = this.nodes, oldTimers = this.timers;
      this.nodes = []; this.timers = [];
      setTimeout(() => {
        oldTimers.forEach((x) => clearTimeout(x));
        old.forEach((n) => { try { if (n.stop) n.stop(0); } catch (e) {} try { n.disconnect(); } catch (e) {} });
      }, fade * 1000 + 80);
    }
    setMuted(m) {
      this.muted = m;
      if (!this.ctx) return;
      const t = this.ctx.currentTime;
      this.master.gain.cancelScheduledValues(t);
      this.master.gain.linearRampToValueAtTime(m ? 0 : this.volume, t + .2);
    }
    /** 낭독이 나오는 동안 배경음을 낮춥니다 — 목소리가 또렷하게 들리도록. */
    duck(on) {
      if (!this.ctx || this.muted) return;
      const t = this.ctx.currentTime;
      const target = on ? this.volume * 0.22 : this.volume;
      try {
        this.master.gain.cancelScheduledValues(t);
        this.master.gain.setValueAtTime(Math.max(.0001, this.master.gain.value), t);
        this.master.gain.linearRampToValueAtTime(Math.max(.0001, target), t + (on ? .35 : .8));
      } catch (e) {}
    }
    level() {
      if (!this.analyser) return null;
      const arr = new Uint8Array(this.analyser.frequencyBinCount);
      this.analyser.getByteFrequencyData(arr);
      return arr;
    }
  }

  // ---- 신경망 음성(서버 /api/tts) ----
  // 기기 음성(speechSynthesis) 대신 서버에서 만든 자연스러운 한국어 MP3 를 재생합니다.
  // 휴대폰 브라우저는 "사용자 터치" 없이는 소리를 막으므로, 화면의 첫 터치에서 조용한 오디오로
  // 한 번 풀어 두고(unlock) 이후에는 같은 오디오 요소를 계속 씁니다. 막히면 스스로 다시 시도하고,
  // 그래도 안 될 때만 기기 음성으로 내려갑니다.
  const SILENT = 'data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=';
  let reported = false;
  function ttsReport(path, ok, err) {
    try {
      // 성공은 세션당 한 번만, 실패는 그때그때 남깁니다(휴대폰에서 무슨 소리가 났는지 확인용).
      if (path === 'neural' && ok && reported) return;
      if (path === 'neural' && ok) reported = true;
      fetch('/api/tts/report', {
        method: 'POST', credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path, ok: !!ok, err: String(err || '').slice(0, 110) }),
      }).catch(() => {});
    } catch (e) {}
  }

  const NEURAL = {
    on: true, el: null, pre: new Map(), fails: 0, quietUntil: 0,
    enable(v) { this.on = !!v; },
    available() { return this.on; },
    url(text, o) {
      o = o || {};
      const p = new URLSearchParams();
      p.set('text', String(text || '').replace(/\*/g, ' ').trim());
      if (o.voice) p.set('voice', o.voice);
      if (o.tone) p.set('tone', o.tone);
      if (o.rateStr) p.set('rate', o.rateStr);
      if (o.pitch) p.set('pitch', o.pitch);
      return '/api/tts?' + p.toString();
    },
    element() {
      if (this.el) return this.el;
      const a = (window.document || document).createElement('audio');
      a.preload = 'auto';
      a.setAttribute('playsinline', '');
      a.setAttribute('webkit-playsinline', '');
      a.setAttribute('x-webkit-airplay', 'allow');
      a.style.display = 'none';
      document.body.appendChild(a);
      this.el = a;
      return a;
    },
    /** 화면 첫 터치에서 무음으로 한 번 재생해 두면 이후 자동재생이 막히지 않습니다. */
    unlock() {
      const a = this.element();
      if (a.dataset.unlocked === '1') return a;
      a.dataset.unlocked = '1';
      try {
        a.src = SILENT;
        const p = a.play();
        if (p && p.catch) p.catch(() => { a.dataset.unlocked = ''; });
      } catch (e) { a.dataset.unlocked = ''; }
      return a;
    },
    stop() {
      this._seq = (this._seq || 0) + 1;   // 진행 중이던 재생은 무효
      this._finish();
      const a = this.el;
      if (!a) return;
      try { a.pause(); a.removeAttribute('src'); a.load(); } catch (e) {}
    },
    async play(text, o) {
      o = o || {};
      const sentence = String(text || '').replace(/\*/g, ' ').replace(/\s+/g, ' ').trim();
      if (!sentence || !this.on) return false;
      if (Date.now() < this.quietUntil) return false;
      const url = this.url(sentence, o);
      const a = this.element();
      // 새 줄이 시작되면 이전 줄의 대기·완료 처리는 모두 무효로 합니다(겹쳐 나지 않게).
      this._seq = (this._seq || 0) + 1;
      const seq = this._seq;
      this._finish();
      if ('speechSynthesis' in window) { try { speechSynthesis.cancel(); } catch (e) {} }
      let done = false;
      const finish = () => { if (done) return; done = true; this._cur = null; if (o.engine && o.engine.duck) o.engine.duck(false); };
      this._cur = finish;
      const live = () => this._seq === seq;
      try { a.pause(); } catch (e) {}
      a.src = url;
      // 배속은 서버에서 다시 합성하지 않고 재생 속도로 즉시 적용합니다(끊김 없음, 음높이 유지).
      try {
        a.preservesPitch = true;
        a.mozPreservesPitch = true;
        a.playbackRate = Math.min(2, Math.max(0.5, Number(o.playbackRate) || 1));
      } catch (e) {}
      a.onended = () => { if (live()) finish(); };
      a.onerror = () => { if (live()) { finish(); ttsReport('neural', false, 'media-error'); } };
      if (o.engine && o.engine.duck) o.engine.duck(true);
      try {
        await a.play();
        if (!live()) return false;
        this.fails = 0;
        ttsReport('neural', true);
        return true;
      } catch (e) {
        if (!live()) return false;
        // 아직 사용자 터치가 없거나 로딩이 덜 된 경우 — 한 번 더 시도합니다.
        this.unlock();
        try {
          a.src = url;
          await new Promise((res) => {
            const t = setTimeout(res, 1200);
            a.addEventListener('canplay', () => { clearTimeout(t); res(); }, { once: true });
            try { a.load(); } catch (x) {}
          });
          if (!live()) return false;
          await a.play();
          if (!live()) return false;
          this.fails = 0;
          ttsReport('neural', true);
          return true;
        } catch (e2) {
          this.fails += 1;
          if (this.fails >= 4) this.quietUntil = Date.now() + 60000;  // 한동안은 기기 음성
          ttsReport('neural', false, (e2 && (e2.name || e2.message)) || String(e2));
          finish();
          return false;
        }
      }
    },
    _finish() { try { if (this._cur) this._cur(); } catch (e) {} this._cur = null; },
    /** 재생 중인 줄의 배속만 바꿉니다(다시 받지 않음). */
    rate(r) {
      const a = this.el;
      if (!a) return;
      try { a.preservesPitch = true; a.playbackRate = Math.min(2, Math.max(0.5, Number(r) || 1)); } catch (e) {}
    },
    /** 다음 줄을 미리 받아 두어 줄 사이 침묵을 줄입니다. */
    prefetch(text, o) {
      if (!this.on) return;
      const sentence = String(text || '').replace(/\*/g, ' ').replace(/\s+/g, ' ').trim();
      if (!sentence) return;
      const url = this.url(sentence, o || {});
      if (this.pre.has(url)) return;
      while (this.pre.size > 5) {
        const k = this.pre.keys().next().value;
        const old = this.pre.get(k);
        this.pre.delete(k);
        try { old.removeAttribute('src'); old.load(); } catch (e) {}
      }
      const a = new Audio();
      a.preload = 'auto';
      a.src = url;
      try { a.load(); } catch (e) {}
      this.pre.set(url, a);
    },
  };

  // 첫 터치·키 입력에서 오디오를 풀어 둡니다(휴대폰 자동재생 제한 회피).
  function primeOnce() {
    NEURAL.unlock();
    ['pointerdown', 'touchstart', 'keydown'].forEach((ev) =>
      document.removeEventListener(ev, primeOnce, true));
  }
  if (typeof document !== 'undefined') {
    ['pointerdown', 'touchstart', 'keydown'].forEach((ev) =>
      document.addEventListener(ev, primeOnce, true));
  }

  // ---- 한국어 낭독(기기 음성) ----
  let koVoice = null;
  function pickVoice() {
    if (!('speechSynthesis' in window)) return;
    const vs = speechSynthesis.getVoices() || [];
    koVoice = vs.find((v) => /ko[-_]KR/i.test(v.lang) && /female|여성|Yuna|Heami/i.test(v.name)) ||
      vs.find((v) => /ko[-_]/i.test(v.lang)) || null;
  }
  if ('speechSynthesis' in window) {
    pickVoice();
    speechSynthesis.addEventListener('voiceschanged', pickVoice);
  }
  let speakTimer = null;
  function legacySpeak(text, rate = 1) {
    if (!('speechSynthesis' in window) || !text) { ttsReport('browser', false, 'no-speech'); return false; }
    ttsReport('browser', true);
    try {
      speechSynthesis.cancel();
      clearTimeout(speakTimer);
      const u = new SpeechSynthesisUtterance(text);
      u.lang = 'ko-KR';
      if (koVoice) u.voice = koVoice;
      u.rate = Math.min(1.6, Math.max(.5, .94 * rate));
      u.pitch = 1.0;
      u.volume = 1;
      speakTimer = setTimeout(() => { try { speechSynthesis.speak(u); } catch (e) {} }, 60);
      return true;
    } catch (e) { return false; }
  }
  /**
   * 낭독. opts: { voice, tone, engine, volume, rateStr }
   *  - 서버 음성이 있으면 MP3 재생, 네트워크·자동재생이 계속 막힐 때만 기기 음성으로 내려갑니다.
   */
  function speak(text, rate = 1, opts) {
    const o = Object.assign({}, opts || {});
    if (!o.tone) o.tone = 'warm';
    // 배속은 받아 둔 음성의 재생 속도로 넘깁니다(서버 재합성 없음).
    if (o.playbackRate == null && rate && Math.abs(rate - 1) > .01) o.playbackRate = rate;
    if (NEURAL.on) {
      NEURAL.play(text, o).then((ok) => {
        // 첫 실패는 다음 줄에서 다시 시도하고, 같은 일이 반복될 때만 기기 음성으로 내려갑니다.
        if (!ok && (NEURAL.fails >= 2 || Date.now() < NEURAL.quietUntil)) legacySpeak(text, rate);
      });
      return true;
    }
    return legacySpeak(text, rate);
  }
  function cancelSpeech() {
    NEURAL.stop();
    clearTimeout(speakTimer);
    if ('speechSynthesis' in window) { try { speechSynthesis.cancel(); } catch (e) {} }
  }
  function speechAvailable() { return NEURAL.on || ('speechSynthesis' in window && 'SpeechSynthesisUtterance' in window); }

  // ---- 시각화: 잔잔한 파형 ----
  function drawWave(canvas, analyser, colorA = '#d9506c', colorB = '#7a6bd8') {
    if (!canvas || !analyser) return;
    const ctx2d = canvas.getContext('2d');
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    const w = Math.max(1, Math.floor(rect.width * dpr));
    const h = Math.max(1, Math.floor(rect.height * dpr));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    const data = new Uint8Array(analyser.fftSize);
    analyser.getByteTimeDomainData(data);
    ctx2d.clearRect(0, 0, w, h);
    const mid = h * .56, amp = h * .42;
    const pts = [];
    const n = 96;
    for (let i = 0; i <= n; i++) {
      const idx = Math.floor(i / n * (data.length - 1));
      const v = (data[idx] - 128) / 128;
      const x = (i / n) * w;
      const y = mid + v * amp;
      pts.push([x, y]);
    }
    // smooth
    const path = new Path2D();
    path.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length - 1; i++) {
      const xc = (pts[i][0] + pts[i + 1][0]) / 2;
      const yc = (pts[i][1] + pts[i + 1][1]) / 2;
      path.quadraticCurveTo(pts[i][0], pts[i][1], xc, yc);
    }
    const grad = ctx2d.createLinearGradient(0, 0, w, 0);
    grad.addColorStop(0, 'rgba(255,45,120,0)');
    grad.addColorStop(.2, colorA);
    grad.addColorStop(.8, colorB);
    grad.addColorStop(1, 'rgba(139,92,246,0)');
    // soft mirror fill
    const fill = new Path2D(path);
    fill.lineTo(w, mid); fill.lineTo(0, mid); fill.closePath();
    const fg = ctx2d.createLinearGradient(0, mid - amp, 0, mid + amp);
    fg.addColorStop(0, 'rgba(255,45,120,.26)');
    fg.addColorStop(1, 'rgba(139,92,246,.02)');
    ctx2d.fillStyle = fg;
    ctx2d.fill(fill);
    ctx2d.strokeStyle = grad;
    ctx2d.lineWidth = 2.4 * dpr;
    ctx2d.shadowColor = 'rgba(255,45,120,.55)';
    ctx2d.shadowBlur = 14 * dpr;
    ctx2d.stroke(path);
    ctx2d.shadowBlur = 0;
    // faint second line
    ctx2d.globalAlpha = .28;
    ctx2d.strokeStyle = grad;
    ctx2d.lineWidth = 1 * dpr;
    ctx2d.save();
    ctx2d.translate(0, mid * 2);
    ctx2d.scale(1, -1);
    ctx2d.stroke(path);
    ctx2d.restore();
    ctx2d.globalAlpha = 1;
  }

  function debug() {
    const e = this.engine;
    const a = e && e.analyser;
    let level = 0;
    if (a) { const d = new Uint8Array(a.frequencyBinCount); a.getByteFrequencyData(d); level = Math.round(d.reduce((x, y) => x + y, 0) / d.length); }
    return {
      ctx: e && e.ctx ? e.ctx.state : 'none',
      level,
      scene: e ? e.scene : null,
      speaking: speechAvailable() ? speechSynthesis.speaking : false,
      koVoice: !!koVoice,
      voices: speechAvailable() ? speechSynthesis.getVoices().length : 0,
    };
  }

  return {
    engine: new SoundEngine(),
    shortsEngine: new SoundEngine(),
    speak, cancelSpeech, speechAvailable, drawWave, drawBars: drawWave, debug,
    neural: NEURAL, setNeural: (v) => NEURAL.enable(v), ttsUrl: (t, o) => NEURAL.url(t, o),
    get hasKorean() { return !!koVoice; },
  };
})();
