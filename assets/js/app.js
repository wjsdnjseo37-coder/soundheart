/* 사운드하트 — 앱 라우터 · 화면 · 플레이어 */
(() => {
  'use strict';
  const ASSET_V = '?v=30';
  const D = window.SH_DATA;
  const A = window.SH_AUDIO;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmtNum = (n) => Number(n || 0).toLocaleString('ko-KR');
  const fmtViews = (n) => (n >= 10000 ? (n / 10000).toFixed(1).replace(/\.0$/, '') + '만' : fmtNum(n));
  const fmtTime = (s) => {
    s = Math.max(0, Math.round(s));
    const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), sec = s % 60;
    return h ? `${h}:${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')}` : `${m}:${String(sec).padStart(2, '0')}`;
  };
  const todayISO = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };

  // 업로드된 미디어(표지 이미지·회차 음원)를 작품 객체에 붙입니다.
  function applyMedia(w) {
    if (!w) return w;
    const media = w.media || [];
    const img = media.filter((m) => m.kind === 'image').pop();
    if (img) w.coverUrl = img.url || ('/api/media/' + img.id);
    const aud = {};
    media.filter((m) => m.kind === 'audio').forEach((m) => { aud[m.ep || 1] = m.url || ('/api/media/' + m.id); });
    if (Object.keys(aud).length) w.audioByEp = aud;
    return w;
  }

  // ---------------- 19+ 성인인증 상태 ----------------
  // 서버(쿠키 세션 + sh_users.adult_ok)가 진짜 상태이고, 이 값은 그 사본입니다.
  const ADULT_EMPTY = { verified: false, age: null, birth: '', method: '', verifiedAt: '', expiresAt: '' };
  const adult = () => Object.assign({}, ADULT_EMPTY, (state && state.adult) || {});
  const adultOn = () => !!adult().verified;
  function setAdult(a) {
    state.adult = Object.assign({}, ADULT_EMPTY, a || {});
    try { localStorage.setItem(SKEY, JSON.stringify(state)); } catch (e) {}
    paintAgeUI();
  }
  function paintAgeUI() {
    const on = adultOn();
    document.documentElement.setAttribute('data-adult', on ? 'on' : 'off');
    const t = $('#ageToggle');
    if (t) {
      t.classList.toggle('on', on);
      t.setAttribute('aria-label', on ? '성인인증 완료 · 19+ 전용관' : '성인인증이 필요한 19+ 전용관');
      t.setAttribute('title', on ? '성인인증 완료' : '성인인증 후 이용');
    }
  }
  // 19+ 작품은 서버에서 인증 후에만 받아오고(state.adultWorks), 인증 전에는 목록에 섞이지 않습니다.
  const visWorks = () => D.WORKS.concat(adultOn() ? D.adultWorks() : []);
  async function loadAdultWorks() {
    if (!adultOn()) { D.setAdultWorks([]); return []; }
    let list = null;
    if (window.SH_API && SH_API.online()) list = await SH_API.adultWorks();
    if (list && list.ok && Array.isArray(list.works)) D.setAdultWorks(list.works.map((w) => applyMedia(Object.assign({}, w))));
    return D.adultWorks();
  }
  function adultTeaserHTML(t) {
    return `<a class="hp-card is-adult is-locked" href="#/adult">
      <div class="hp-thumb">
        <img src="assets/v2/covers/${t.cover}.jpg${ASSET_V}" alt="19+ 전용 작품 표지" loading="lazy">
        <span class="badge adult">19+</span>
        <span class="adult-lock">${icon('lock', 18)}<em>성인인증 후 열람</em></span>
      </div>
      <div class="hp-title2">19+ 전용 작품</div>
      <div class="hp-meta2"><span>심야 전용관</span><span>·</span><span>성인인증 필요</span></div>
    </a>`;
  }
  // ---------------- icons ----------------
  const IC = {
    home: '<path d="M3 10.5 12 3l9 7.5"/><path d="M5.5 9.5V21h13V9.5"/>',
    review: '<path d="M21 12a8 8 0 0 1-8 8H7l-4 3v-6.5A8 8 0 0 1 11 4h2a8 8 0 0 1 8 8z"/><path d="M8.5 10h7M8.5 13.5h4.5"/>',
    series: '<rect x="3" y="4" width="18" height="6" rx="1.6"/><rect x="3" y="14" width="18" height="6" rx="1.6"/><path d="M7 7h.01M7 17h.01"/>',
    new: '<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"/><path d="M18.5 15.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8z"/>',
    top: '<path d="M4 17 9 11l4 3.5L20 6"/><path d="M15 6h5v5"/>',
    genre: '<rect x="3" y="3" width="7" height="7" rx="1.6"/><rect x="14" y="3" width="7" height="7" rx="1.6"/><rect x="3" y="14" width="7" height="7" rx="1.6"/><rect x="14" y="14" width="7" height="7" rx="1.6"/>',
    shorts: '<rect x="4" y="3" width="16" height="18" rx="4"/><path d="M10 9.5 15 12l-5 2.5z"/>',
    creators: '<path d="M12 3 4.5 7.5v9L12 21l7.5-4.5v-9z"/><path d="M12 12l7.5-4.5M12 12v9M12 12 4.5 7.5"/>',
    attendance: '<circle cx="12" cy="12" r="9"/><path d="m8.5 12.5 2.5 2.5 4.5-5"/>',
    notice: '<path d="M4 9v6h3l5 4V5L7 9z"/><path d="M16 8.5a5 5 0 0 1 0 7"/>',
    help: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.6 2.6 0 1 1 3.7 2.4c-.8.4-1.2 1-1.2 1.8v.3"/><path d="M12 17.2h.01"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M19.1 4.9l-1.4 1.4M6.3 17.7l-1.4 1.4"/>',
    moon: '<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.2-3.2"/>',
    user: '<circle cx="12" cy="8" r="3.6"/><path d="M4.5 20c1.2-3.8 4-5.6 7.5-5.6s6.3 1.8 7.5 5.6"/>',
    heart: '<path d="M12 20s-7-4.3-7-9.1A4 4 0 0 1 12 8a4 4 0 0 1 7 2.9C19 15.7 12 20 12 20z"/>',
    share: '<circle cx="18" cy="5" r="2.6"/><circle cx="6" cy="12" r="2.6"/><circle cx="18" cy="19" r="2.6"/><path d="M8.4 10.8 15.6 6.4M8.4 13.2l7.2 4.4"/>',
    play: '<path d="M8 5.5v13l11-6.5z" fill="currentColor" stroke="none"/>',
    pause: '<path d="M9 5v14M15 5v14" stroke-width="3"/>',
    lock: '<rect x="5" y="10.5" width="14" height="10" rx="2.4"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"/>',
    volume: '<path d="M4 9.5v5h3l4 3.5v-12L7 9.5z"/><path d="M15 9a4.5 4.5 0 0 1 0 6M17.5 6.5a8 8 0 0 1 0 11"/>',
    mute: '<path d="M4 9.5v5h3l4 3.5v-12L7 9.5z"/><path d="m15 9.5 4 5M19 9.5l-4 5"/>',
    back: '<path d="M15 5l-7 7 7 7"/>',
    next: '<path d="M9 5l7 7-7 7"/>',
    menu: '<path d="M3 6h18M3 12h18M3 18h18"/>',
    close: '<path d="M6 6l12 12M18 6 6 18"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    check: '<path d="m5 12.5 4.5 4.5L19 7"/>',
    list: '<path d="M4 6h16M4 12h16M4 18h10"/>',
    coin: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5v9M9.5 10h4a1.8 1.8 0 0 1 0 3.6h-3.2a1.8 1.8 0 0 0 0 3.6h4"/>',
    mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3"/>',
    chat: '<path d="M21 11.5a7.5 7.5 0 0 1-7.5 7.5H8l-4 3v-5.2A7.5 7.5 0 0 1 11.5 4h2A7.5 7.5 0 0 1 21 11.5z"/><path d="M9 10h6M9 13h4"/>',
    clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
  };
  const icon = (n, s = 18) => `<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${IC[n] || ''}</svg>`;

  // ---------------- state ----------------
  const SKEY = 'soundheart.state.v1';
  const DEFAULT_STATE = {
    loggedIn: false, name: '게스트', avatar: 'byeolbam', coins: 0,
    likes: [], follows: [], unlocks: {}, reviews: {}, shortsLikes: [],
    attendance: { last: null, streak: 0, days: [] },
    gifts: [], events: [], usedCoupons: [], artistWorks: [], account: null,
    adult: Object.assign({}, ADULT_EMPTY),
    chat: {
      fav: [], affinity: {}, unlocked: {}, sessions: {}, active: {}, custom: [], comments: {},
      commentLikes: {}, settings: { chips: true, auto: false, voice: false, tone: 'warm' },
    },
  };
  let state = loadState();
  function loadState() {
    try {
      const raw = localStorage.getItem(SKEY);
      if (!raw) return JSON.parse(JSON.stringify(DEFAULT_STATE));
      const s = JSON.parse(raw);
      return Object.assign(JSON.parse(JSON.stringify(DEFAULT_STATE)), s, {
        attendance: Object.assign({ last: null, streak: 0, days: [] }, s.attendance || {}),
      });
    } catch (e) { return JSON.parse(JSON.stringify(DEFAULT_STATE)); }
  }
  function save() {
    try { localStorage.setItem(SKEY, JSON.stringify(state)); } catch (e) {}
    if (window.SH_API) { try { SH_API.save(state); } catch (e) {} }
  }

  // ---------------- 서버 상태 반영 ----------------
  // 로그인·체험 계정으로 들어오면 서버(DB)에 쌓인 내 기록을 화면 상태에 합칩니다.
  function applyMe(me) {
    if (!me || !me.user) return;
    state.loggedIn = true;
    state.name = me.user.name || state.name;
    state.avatar = me.user.avatar || state.avatar;
    state.coins = Number(me.user.coins || 0);
    state.likes = me.likes || [];
    state.follows = me.follows || [];
    state.shortsLikes = me.shortsLikes || [];
    state.unlocks = me.unlocks || {};
    state.attendance = me.attendance || { last: null, streak: 0, days: [] };
    if (me.reviews) state.reviews = me.reviews;
    serverComments = me.comments || {};
    state.gifts = me.gifts || [];
    state.events = me.events || [];
    state.usedCoupons = me.usedCoupons || [];
    state.artistWorks = me.artistWorks || [];
    state.account = me.user;
    if (me.user.adult) setAdult(me.user.adult);
    if (!state.chat || typeof state.chat !== 'object') state.chat = {};
    const chat = me.chat || {};
    state.chat.affinity = chat.affinity || {};
    state.chat.unlocked = chat.unlocked || {};
    state.chat.fav = chat.fav || [];
    state.chat.custom = chat.custom || [];
    if (chat.persona) state.chat.persona = chat.persona;
    if (chat.notes) state.chat.notes = Object.assign({}, chat.notes);
    if (chat.settings && Object.keys(chat.settings).length) {
      state.chat.settings = Object.assign({ chips: true, auto: false, voice: false, tone: 'warm' }, chat.settings);
    }
    if (chat.sessions) {
      const merged = Object.assign({}, state.chat.sessions || {});
      Object.keys(chat.sessions).forEach((cid) => {
        const fromServer = chat.sessions[cid] || [];
        const local = merged[cid] || [];
        const ids = {};
        const out = [];
        fromServer.forEach((s) => { ids[s.id] = true; out.push(s); });
        local.forEach((s) => { if (!ids[s.id]) out.push(s); });
        merged[cid] = out;
      });
      state.chat.sessions = merged;
      const active = state.chat.active || {};
      Object.keys(chat.sessions).forEach((cid) => {
        if (!active[cid] && chat.sessions[cid][0]) active[cid] = chat.sessions[cid][0].id;
      });
      state.chat.active = active;
    }
    try { localStorage.setItem(SKEY, JSON.stringify(state)); } catch (e) {}
    refreshHeader();
    renderNav();
    mergeUserWorks(me.artistWorks || []);
  }
  let serverComments = {};
  function commentsFor(charId) { return serverComments[charId] || null; }
  function commentsOf() { return serverComments; }
  function setServerComments(map) { serverComments = map || {}; }
  function setCharComments(charId, list) { serverComments = Object.assign({}, serverComments, { [charId]: list || [] }); }
  function applyCoins(n) { state.coins = Number(n || 0); refreshHeader(); }
  function meLoaded() { return !!(window.SH_API && SH_API.loggedIn()); }

  /** 크리에이터 스튜디오에서 올린 작품을 목록(신작·검색·장르·TOP100)에 합칩니다. */
  const USER_WORKS = [];
  function mergeUserWorks(list) {
    (list || []).forEach((w) => {
      if (!w || !w.episodes || !w.episodes.length) return;
      if (D.byId(w.id)) return;
      const dur = String(w.episodes[0].minutes || 8) === '0' ? 480 : (w.episodes[0].minutes || 8) * 60;
      applyMedia(w);
      const work = {
        id: w.id, title: w.title, genre: w.genre || 'asmr', type: '음성', creator: 'studio',
        media: w.media || [], coverUrl: w.coverUrl || '', audioByEp: w.audioByEp || null,
        cover: w.cover || 'after-spring-rain', scene: 'room',
        desc: w.desc || '크리에이터 스튜디오에서 등록한 작품입니다.',
        tags: w.adult ? ['창작', '스튜디오', '19+'] : ['창작', '스튜디오'], views: 0, likes: 0, dur: dur, price: 0,
        createdAt: new Date().toISOString().slice(0, 10), badge: w.adult ? '19' : 'NEW', studio: true,
        adult: !!w.adult, authorName: w.author || '',
        episodes: w.episodes.map((e, i) => ({
          n: e.n, title: e.title, dur: Math.max(60, (e.minutes || 8) * 60), price: 0,
        })),
        script: (w.episodes[0].body || w.desc || '').split(/(?<=[.!?。])\s+/).filter(Boolean)
          .map((text, k, arr) => ({ at: Math.round((k / Math.max(1, arr.length)) * dur), text })),
        sceneLabel: '방 안 · 난로',
      };
      if (!work.script.length) work.script = [{ at: 0, text: work.desc }];
      D.WORKS.unshift(work);
      USER_WORKS.push(work);
    });
  }
  async function loadStudioWorks() {
    if (!window.SH_API || !SH_API.online()) return;
    try {
      const list = await SH_API.listWorks();
      if (list && list.length) mergeUserWorks(list);
    } catch (e) {}
  }
  const THEME_KEY = 'soundheart.theme';
  function applyTheme(t) {
    document.documentElement.setAttribute('data-theme', t);
    try { localStorage.setItem(THEME_KEY, t); } catch (e) {}
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', t === 'light' ? '#f4f4f8' : '#08080b');
  }
  applyTheme(localStorage.getItem(THEME_KEY) || 'dark');
  const toggleTheme = () => {
    const t = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    applyTheme(t);
    renderNav();
    toast(t === 'dark' ? '다크 모드로 전환했어요' : '라이트 모드로 전환했어요');
  };

  function toast(msg) {
    const wrap = $('#toastWrap');
    const el = document.createElement('div');
    el.className = 'toast';
    el.textContent = msg;
    wrap.appendChild(el);
    setTimeout(() => { el.classList.add('out'); setTimeout(() => el.remove(), 300); }, 2300);
  }

  // ---------------- nav ----------------
  const NAV = [
    { label: '둘러보기', items: [
      { id: 'home', label: '홈', icon: 'home', href: '#/home' },
      { id: 'series', label: '시리즈', icon: 'series', href: '#/series' },
      { id: 'new', label: '신작', icon: 'new', href: '#/new' },
      { id: 'top100', label: 'TOP100', icon: 'top', href: '#/top100' },
      { id: 'genres', label: '장르', icon: 'genre', href: '#/genres' },
      { id: 'shorts', label: '쇼츠', icon: 'shorts', href: '#/shorts', pill: 'NEW', pillClass: 'mint' },
      { id: 'chat', label: '채팅', icon: 'chat', href: '#/chat', pill: 'AI', pillClass: '' },
      { id: 'adult', label: '19+ 전용관', icon: 'lock', href: '#/adult', pill: '19+', pillClass: 'adult' },
      { id: 'discount', label: '할인관', icon: 'coin', href: '#/discount', pill: '~50%', pillClass: 'mint' },
      { id: 'creators', label: '크리에이터', icon: 'creators', href: '#/creators' },
      { id: 'studio', label: '스튜디오', icon: 'mic', href: '#/studio', pill: 'OPEN', pillClass: '' },
    ]},
    { label: '나의 활동', items: [
      { id: 'attendance', label: '출석체크', icon: 'attendance', href: '#/attendance', pill: '+30', pillClass: '' },
      { id: 'gifts', label: '선물함', icon: 'heart', href: '#/gifts' },
      { id: 'coupons', label: '쿠폰 등록', icon: 'coin', href: '#/coupons' },
      { id: 'my', label: '내 서재', icon: 'user', href: '#/my' },
    ]},
    { label: '소식', items: [
      { id: 'events', label: '이벤트', icon: 'new', href: '#/events' },
      { id: 'notices', label: '공지사항', icon: 'notice', href: '#/notices' },
      { id: 'help', label: '고객센터', icon: 'help', href: '#/help' },
    ]},
  ];
  let currentRoute = 'home';
  function renderNav() {
    const theme = document.documentElement.getAttribute('data-theme');
    const itemsHtml = (mobile) => NAV.map((g) => `
      <div class="side-group">
        <div class="side-label">${g.label}</div>
        ${g.items.map((it) => `
          <a class="nav-item ${currentRoute === it.id ? 'active' : ''}" href="${it.href}" data-nav="${it.id}">
            ${icon(it.icon, 18)}<span>${it.label}</span>
            ${it.pill ? `<span class="pill ${it.pillClass || ''}">${it.pill}</span>` : ''}
          </a>`).join('')}
      </div>`).join('');
    const bottom = `
      <div class="side-bottom">
        <button class="theme-row" id="themeToggle" type="button">
          <span style="display:flex;align-items:center;gap:9px">${icon(theme === 'dark' ? 'sun' : 'moon', 18)} ${theme === 'dark' ? '라이트모드' : '다크모드'}</span>
          <span class="switch" aria-hidden="true"></span>
        </button>
        <div class="side-cta">
          ${state.loggedIn
            ? `<button class="btn-main" type="button" onclick="location.hash='#/attendance'">출석하고 30코인 받기</button>`
            : `<a class="btn-main" href="#/login" style="display:grid;place-items:center">로그인</a>`}
          <button class="btn-ghost" type="button" data-act="login-switch">${state.loggedIn ? '계정 전환' : '무료로 시작하기'}</button>
        </div>
      </div>`;
    $('#sidebar').innerHTML = itemsHtml() + bottom;
    $('#drawer').innerHTML = `
      <div class="drawer-head">
        <a class="brand" href="#/home" style="width:auto">
          <svg class="brand-mark" viewBox="0 0 40 40" fill="none" aria-hidden="true">
            <path d="M20 34s-12.5-7.6-12.5-16.2C7.5 12.6 11 9.5 15 9.5c2.2 0 4 1.1 5 2.7 1-1.6 2.8-2.7 5-2.7 4 0 7.5 3.1 7.5 8.3C32.5 26.4 20 34 20 34z" fill="#d9506c"/>
            <path d="M9 17.5v-2.2a11 11 0 0 1 22 0v2.2" stroke="#fff" stroke-width="2.4" stroke-linecap="round" fill="none"/>
            <rect x="6.6" y="16.4" width="4.6" height="7.4" rx="2.2" fill="#fff"/>
            <rect x="28.8" y="16.4" width="4.6" height="7.4" rx="2.2" fill="#fff"/>
          </svg>
          <span class="brand-name" style="font-size:17px">사운드<b>하트</b></span>
          <span class="brand-tag">19+</span>
        </a>
        <button class="drawer-close" id="drawerCloseBtn" aria-label="메뉴 닫기">${icon('close', 20)}</button>
      </div>` + itemsHtml(true) + bottom;
    $$('.nav-item').forEach((a) => a.addEventListener('click', () => closeDrawer()));
    $$('#sidebar #themeToggle, #drawer #themeToggle').forEach((b) => b.addEventListener('click', toggleTheme));
    $$('[data-act="login-switch"]').forEach((b) => b.addEventListener('click', () => {
      closeDrawer();
      location.hash = state.loggedIn ? '#/login?switch=1' : '#/login';
    }));
    const dc = $('#drawerCloseBtn'); if (dc) dc.addEventListener('click', closeDrawer);
  }
  function openDrawer() { $('#drawer').classList.add('open'); $('#drawerBackdrop').classList.add('open'); document.body.style.overflow = 'hidden'; }
  function closeDrawer() { $('#drawer').classList.remove('open'); $('#drawerBackdrop').classList.remove('open'); document.body.style.overflow = ''; }

  function refreshHeader() {
    $('#coinText').textContent = fmtNum(state.coins) + ' 코인';
    const loginBtn = $('#loginBtn'), avatarBtn = $('#avatarBtn');
    if (state.loggedIn) {
      loginBtn.classList.add('hide');
      avatarBtn.classList.remove('hide');
      $('#avatarImg').src = `assets/avatars/${state.avatar}.svg${ASSET_V}`;
    } else {
      loginBtn.classList.remove('hide');
      avatarBtn.classList.add('hide');
    }
  }
  function setActiveNav(r) {
    currentRoute = r;
    $$('[data-nav]').forEach((a) => a.classList.toggle('active', a.dataset.nav === r));
    const map = { home: 'home', shorts: 'shorts', chat: 'chat', char: 'chat', chatroom: 'chat', collection: 'chat', hot: 'top100', top100: 'top100', search: 'search', my: 'my', login: 'my' };
    const tab = map[r] || '';
    $$('.bn-item').forEach((b) => b.classList.toggle('on', b.dataset.tab === tab));
    const sub = { new: 'new', chat: 'chat', char: 'chat', chatroom: 'chat', collection: 'chat', series: 'series', top100: 'top100', hot: 'top100', genres: 'genres', genre: 'genres', shorts: 'shorts', reviews: 'new' }[r] || '';
    $$('[data-sub]').forEach((a) => a.classList.toggle('on', a.dataset.sub === sub));
  }

  // ---------------- cards ----------------
  const COVER = (w) => `assets/v2/covers/${w.cover}.jpg`;
  function badge(w) {
    if (w.price === 0) return '<span class="badge free">FREE</span>';
    return `<span class="badge coin">${icon('coin', 10)} ${w.price}코인</span>`;
  }
  function cardHTML(w) {
    const c = D.creatorById(w.creator);
    const locked = D.isAdult(w) && !adultOn();
    const href = locked ? '#/adult' : `#/play/${w.id}`;
    return `<a class="hp-card${D.isAdult(w) ? ' is-adult' : ''}${locked ? ' is-locked' : ''}" href="${href}">
      <div class="hp-thumb">
        <img src="${w.coverUrl || (COVER(w) + ASSET_V)}" alt="${esc(w.title)} 표지" loading="lazy">
        ${D.isAdult(w) ? '<span class="badge adult">19+</span>' : ''}
        ${locked ? `<span class="adult-lock">${icon('lock', 18)}<em>성인인증 후 열람</em></span>` : ''}
        ${badge(w)}
        ${w.badge && w.badge !== '19' ? `<span class="badge new">${w.badge}</span>` : ''}
        <span class="hp-dur">${fmtTime(w.dur)}</span>
      </div>
      <div class="hp-title2">${esc(w.title)}</div>
      <div class="hp-meta2"><span>${esc(c ? c.name : '')}</span><span>·</span><span>${locked ? '19+ 전용' : '조회 ' + fmtViews(w.views)}</span></div>
    </a>`;
  }
  function chatMixHTML(c) {
    return `<a class="hp-chat" href="#/char/${c.id}">
      <img src="assets/chars/${c.id}.jpg${ASSET_V}" alt="${esc(c.name)}" loading="lazy">
      <span class="chg"></span>
      <span class="ctag">CHAT</span>
      <span class="cbody">
        <span class="cname">${esc(c.name)} <em>AI 캐릭터</em></span>
        <span class="cquote">“${esc(c.quote || '')}”</span>
        <span class="cbtn">${icon('chat', 10)} ${esc(c.name)}와 대화하기</span>
      </span>
    </a>`;
  }
  function shortCardHTML(s) {
    return `<a class="short-card" href="#/shorts" data-short="${s.id}">
      <img src="assets/v2/shorts/${s.art}.jpg${ASSET_V}" alt="${esc(s.title)}" loading="lazy">
      <div class="sc-shade"></div>
      <span class="sc-play">${icon('play', 12)}</span>
      <div class="sc-copy">
        <div class="sc-title">${esc(s.title)}</div>
        <div class="sc-meta">조회 ${fmtViews(s.views)}</div>
      </div>
      <span class="sc-dur">0:${String(s.dur).padStart(2, '0')}</span>
    </a>`;
  }
  function creatorCell(c) {
    const on = state.follows.includes(c.id);
    return `<div class="creator-cell">
      <a class="creator-avatar" href="#/creator/${c.id}" aria-label="${esc(c.name)} 채널">
        <img src="assets/v2/avatars/${c.avatar}.jpg${ASSET_V}" alt="${esc(c.name)}" loading="lazy">
      </a>
      <button class="follow-mini ${on ? 'on' : ''}" data-follow="${c.id}" aria-label="${esc(c.name)} 팔로우" title="${on ? '팔로우 취소' : '팔로우'}">
        ${icon(on ? 'check' : 'plus', 12)}
      </button>
      <a class="creator-name" href="#/creator/${c.id}">${esc(c.name)}</a>
      <div class="creator-fans">팔로워 ${fmtNum(c.followers + (on ? 1 : 0))}명</div>
    </div>`;
  }
  const PL_IC = {
    sleep: '<path d="M20.2 14.3A8.3 8.3 0 0 1 9.7 3.8 8.4 8.4 0 1 0 20.2 14.3z"/>',
    commute: '<rect x="5" y="4" width="14" height="13" rx="4"/><rect x="7.5" y="14.5" width="9" height="3.5" rx="1.6"/><path d="M8.5 20l1.2-2M15.5 20l-1.2-2M9 9h6"/>',
    romance: '<path d="M12 20s-7-4.3-7-9.1A4 4 0 0 1 12 8a4 4 0 0 1 7 2.9C19 15.7 12 20 12 20z"/>',
    focus: '<circle cx="12" cy="12" r="3.4"/><path d="M12 2.5v2.6M12 18.9v2.6M2.5 12h2.6M18.9 12h2.6M5.2 5.2l1.9 1.9M16.9 16.9l1.9 1.9M18.8 5.2l-1.9 1.9M7.1 16.9l-1.9 1.9"/>',
  };
  function plIcon(id) {
    return `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${PL_IC[id] || PL_IC.sleep}</svg>`;
  }
  function hpCreator(c) {
    return `<a class="hp-creator" href="#/creator/${c.id}">
      <span class="ca"><img src="assets/v2/avatars/${c.avatar}.jpg${ASSET_V}" alt="${esc(c.name)}" loading="lazy"></span>
      <span class="cn">${esc(c.name)}</span>
      <span class="cf">팔로워 ${fmtNum(c.followers)}</span>
    </a>`;
  }

  // ---------------- views ----------------
  let heroTimer = null, activePlayer = null, shortsTimer = null, carouselOpen = null;

  function heroHTML() {
    return `<section class="hp-hero" id="hpHero">
      ${D.HERO.map((h, i) => {
        const href = h.adultOnly && !adultOn() ? '#/adult' : `#/play/${h.work}`;
        return `<div class="hp-slide ${i === 0 ? 'on' : ''}" data-slide="${i}">
        <img src="assets/v2/banners/${h.art}.jpg${ASSET_V}" alt="${esc(h.title)}" ${i === 0 ? '' : 'loading="lazy"'}>
        <div class="hp-shade"></div>
        <div class="hp-copy">
          <span class="hp-eyebrow${h.adultOnly ? ' is19' : ''}">${h.adultOnly ? '<b class="e19">19+</b>' : icon('sparkle', 10)} ${esc(h.eyebrow)}</span>
          <h2 class="hp-title">${esc(h.title)}</h2>
          <p class="hp-desc">${esc(h.desc)}</p>
          <a class="hp-cta" href="${href}">${icon(h.adultOnly && !adultOn() ? 'lock' : 'play', 11)} ${esc(h.cta || '지금 듣기')}</a>
        </div>
      </div>`;
      }).join('')}
      <span class="hp-count" id="hpCount">1 / ${D.HERO.length}</span>
      <div class="hp-dots" id="hpDots">${D.HERO.map((_, i) => `<button data-dot="${i}" class="${i === 0 ? 'on' : ''}" aria-label="배너 ${i + 1}"></button>`).join('')}</div>
    </section>
    <div class="hp-plays" id="hpPlays">
      ${D.PLAYLISTS.map((p) => `<button class="hp-play" data-play="${p.id}"><span class="ic">${plIcon(p.id)}</span>${esc(p.label)}</button>`).join('')}
    </div>`;
  }

  function sectionHead(title, href, extra = '') {
    return `<div class="section-head">
      <div>
        <h2 class="section-title"><span class="dot"></span>${title}${extra}</h2>
      </div>
      ${href ? `<a class="more-link" href="${href}">더보기 ${icon('next', 13)}</a>` : ''}
    </div>`;
  }

  function hpHead(title, href, sub, em) {
    return `<div class="hp-head">
      <div><h2>${em ? `<span class="em">${em}</span>` : ''}${title}</h2>${sub ? `<div class="sub">${sub}</div>` : ''}</div>
      ${href ? `<a class="hp-more" href="${href}">더보기 ${icon('next', 12)}</a>` : ''}
    </div>`;
  }

  function starsHTML(n) {
    return `<span class="hp-stars">${'★'.repeat(n)}${'☆'.repeat(5 - n)}</span>`;
  }

  function reviewCardHTML(r) {
    const w = D.byId(r.work);
    if (!w) return '';
    return `<a class="hp-review" href="#/play/${w.id}">
      <div class="hp-rv-top">
        ${starsHTML(r.stars)}
        <span class="hp-rv-user">${esc(r.user)} 님</span>
        ${r.owned ? '<span class="hp-rv-owned">소장 완료</span>' : ''}
        <span class="hp-rv-ago">${esc(r.ago)}</span>
      </div>
      <div class="hp-rv-text">${esc(r.text)}</div>
      <div class="hp-rv-work">
        <img src="assets/v2/covers/${w.cover}.jpg${ASSET_V}" alt="" loading="lazy">
        <span>${esc(w.title)}</span>
      </div>
    </a>`;
  }

  function recCardHTML(r) {
    const w = D.byId(r.work);
    if (!w) return '';
    return `<a class="hp-rec" href="#/play/${w.id}">
      <div class="rt">
        <img src="assets/v2/covers/${w.cover}.jpg${ASSET_V}" alt="${esc(w.title)}" loading="lazy">
        <span class="rbadge">${esc(r.tag)}</span>
        <span class="rtitle">${esc(w.title)}</span>
      </div>
      <div class="rwhy"><b>${icon('sparkle', 9)} AI</b> · ${esc(r.reason)}</div>
    </a>`;
  }

  function hotRowHTML(filter, limit = 10) {
    let list = [...visWorks()].sort((a, b) => b.views - a.views);
    if (filter === 'voice') list = list.filter((w) => w.type === '음성');
    if (filter === 'ani') list = list.filter((w) => w.type === '애니');
    list = list.slice(0, limit);
    return list.map((w, i) => {
      const c = D.creatorById(w.creator);
      const dur = fmtTime(w.dur).replace(/^00:/, '0:');
      return `<a class="hp-hotrow" href="#/play/${w.id}">
        <span class="hp-hotrank ${i < 3 ? 'top' : ''}">${i + 1}</span>
        <span class="hp-hotthumb">
          <img src="assets/v2/covers/${w.cover}.jpg${ASSET_V}" alt="" loading="lazy">
          <span class="hp-dur">${dur}</span>
        </span>
        <span class="hp-hottxt">
          <span class="hp-hottitle">${esc(w.title)}</span>
          <span class="hp-hotmeta">
            <span class="cr">${esc(c ? c.name : '')}</span><span>·</span>
            <span>조회 ${fmtViews(w.views)}</span><span>·</span>
            <span class="heart">♥ ${fmtNum(w.likes)}</span>
          </span>
        </span>
      </a>`;
    }).join('');
  }

  function viewHome() {
    const fresh = [...visWorks()].sort((a, b) => b.createdAt.localeCompare(a.createdAt)).slice(0, 6);
    const chats = ['seoha', 'doyun', 'haru', 'moa'].map((id) => (window.SH_CHAT_DATA ? SH_CHAT_DATA.CHARACTERS.find((c) => c.id === id) : null)).filter(Boolean);
    // 신작 그리드에 CHAT 카드를 섞는다 (hearheart 특유의 믹스 그리드)
    const mix = [];
    fresh.forEach((w, i) => {
      mix.push(cardHTML(w));
      if (i === 1 || i === 4) {
        const ch = chats.shift();
        if (ch) mix.push(chatMixHTML(ch));
      }
    });
    const hot = [...visWorks()].sort((a, b) => b.views - a.views).slice(0, 3);
    const popular = [...visWorks()].sort((a, b) => b.likes - a.likes).slice(0, 6);
    const adults = D.adultWorks().slice(0, 4);
    const adultLocked = !adultOn() || !adults.length;
    return `<div class="hp">
      ${heroHTML()}

      <section class="hp-sec hp-adultsec" id="hpAdult">
        <div class="hp-head">
          <div><h2><span class="em e19">19+</span>심야 전용관</h2><div class="sub">${adultOn() ? `성인인증 완료 · ${esc(adult().birth || '')} 기준` : '성인인증을 마치면 열리는 어른의 밤'}</div></div>
          <a class="hp-more" href="#/adult">${adultOn() ? '전체 보기' : '인증하고 열기'} ${icon('next', 12)}</a>
        </div>
        <div class="hp-grid">${adultLocked ? D.adultTeasers().slice(0, 4).map(adultTeaserHTML).join('') : adults.map(cardHTML).join('')}</div>
      </section>

      <section class="hp-sec">
        ${hpHead('이번 주 신작', '#/new', '새로 올라온 심야 오디오툰과 대화 카드', '🌙')}
        <div class="hp-grid">${mix.join('')}</div>
      </section>

      <section class="hp-sec">
        ${hpHead('회원님의 실시간 리뷰', '#/reviews', '지금 막 소장하고 한 줄 남긴 이야기', '💬')}
        <div class="hp-rail">${D.REVIEWS.slice(0, 8).map(reviewCardHTML).join('')}</div>
      </section>

      <section class="hp-sec">
        ${hpHead('취향 저격 AI 추천', '#/new', '듣는 습관으로 고른 오늘의 작품', '✨')}
        <div class="hp-rail">${D.AI_RECS.map(recCardHTML).join('')}</div>
      </section>

      <section class="hp-sec">
        <div class="hp-head">
          <div><h2><span class="em">🔥</span>실시간 HOT</h2><div class="sub">지금 가장 많이 듣는 작품</div></div>
          <div class="hp-tabs" id="hotTabs">
            <button class="on" data-hot="all">전체</button>
            <button data-hot="voice">음성</button>
            <button data-hot="ani">애니</button>
          </div>
        </div>
        <div class="hp-hot" id="hotList">${hotRowHTML('all')}</div>
        <a class="hp-more" href="#/hot" style="margin-top:8px;display:inline-flex">랭킹 1~10위 전체 보기 ${icon('next', 12)}</a>
      </section>

      <section class="hp-sec">
        ${hpHead('맞춤 키워드', '#/genres', '끌리는 단어로 바로 찾아보세요', '#')}
        <div class="hp-chips" id="hpKeywords">
          ${D.KEYWORDS.map((k) => `<button class="hp-chip" data-kw="${esc(k)}">#${esc(k)}</button>`).join('')}
        </div>
      </section>

      <section class="hp-sec">
        ${hpHead('추천 크리에이터', '#/creators', '목소리로 채널을 만드는 사람들', '🎙')}
        <div class="hp-creators">${D.CREATORS.slice(0, 10).map(hpCreator).join('')}</div>
      </section>

      <section class="hp-sec" id="hpPopular">
        ${hpHead('인기 작품', '#/top100', '지금 가장 사랑받는 이야기', '🏆')}
        <div class="hp-grid" id="hpPopularGrid">${popular.map((w, i) => cardHTML(w).replace('<div class="hp-thumb">', `<div class="hp-thumb"><span class="hp-rank">${i + 1}</span>`)).join('')}</div>
      </section>

      <section class="hp-sec">
        ${hpHead('공지사항', '#/notices', '', '📢')}
        <div class="hp-notice">
          ${D.NOTICES.slice(0, 3).map((n) => `<a class="hp-nrow" href="#/notice/${n.id}">
            ${n.isNew ? '<span class="nf">NEW</span>' : ''}
            <span class="nt">${esc(n.title)}</span>
            <span class="nd">${esc(n.date)}</span>
          </a>`).join('')}
        </div>
      </section>

      <footer class="hp-foot">
        <div class="flogo">사운드<b>♥</b></div>
        <div class="flinks">
          <a href="#/help">이용약관</a><a href="#/help">개인정보처리방침</a><a href="#/help">청소년 보호정책</a>
          <a href="#/adult">성인인증 정책</a><a href="#/help">고객센터</a>
        </div>
        <div class="fcomp">사운드하트 · 20~40대를 위한 심야 ASMR · 오디오툰 · AI 캐릭터 채팅<br>
        19+ 전용 작품은 만 19세 이상 성인인증을 마친 계정에만 공개되며, 노골적인 성적 묘사 없이 분위기와 서사 중심으로 제작됩니다.<br>
        © 2026 SoundHeart. All Rights Reserved.</div>
      </footer>
    </div>`;
  }

  function viewHot() {
    return `${pageHead('실시간 HOT', '지금 가장 많이 듣는 작품 1위부터 10위까지. 매시간 업데이트됩니다.', '실시간 HOT')}
      <div class="hot-page">
        <div class="hp-tabs" id="hotPageTabs">
          <button class="on" data-hot="all">전체</button>
          <button data-hot="voice">음성</button>
          <button data-hot="ani">애니</button>
        </div>
        <div class="hp-hot" id="hotPageList">${hotRowHTML('all')}</div>
      </div>
      ${footerHTML()}`;
  }

  function initHome() {
    const main = $('#hpHero'); if (!main) return;
    let idx = 0;
    const slides = $$('.hp-slide', main), dots = $$('#hpDots button', main);
    const count = $('#hpCount');
    const show = (i) => {
      idx = (i + slides.length) % slides.length;
      slides.forEach((s, k) => s.classList.toggle('on', k === idx));
      dots.forEach((d, k) => d.classList.toggle('on', k === idx));
      if (count) count.textContent = `${idx + 1} / ${slides.length}`;
    };
    const next = () => show(idx + 1);
    dots.forEach((d) => d.addEventListener('click', () => show(Number(d.dataset.dot))));
    main.addEventListener('click', (e) => {
      if (e.target.closest('a')) return;
      show(idx + 1);
    });
    clearInterval(heroTimer);
    heroTimer = setInterval(next, 5200);

    const tabs = $('#hotTabs');
    if (tabs) tabs.addEventListener('click', (e) => {
      const b = e.target.closest('button'); if (!b) return;
      $$('#hotTabs button').forEach((x) => x.classList.toggle('on', x === b));
      $('#hotList').innerHTML = hotRowHTML(b.dataset.hot);
    });

    // 플레이리스트 → 인기 작품을 취향으로 다시 고른다
    const plays = $('#hpPlays');
    if (plays) plays.addEventListener('click', (e) => {
      const b = e.target.closest('[data-play]'); if (!b) return;
      $$('#hpPlays .hp-play').forEach((x) => x.classList.toggle('on', x === b));
      const p = D.PLAYLISTS.find((x) => x.id === b.dataset.play);
      if (p) filterPopular(p.q, p.label);
    });

    const kws = $('#hpKeywords');
    if (kws) kws.addEventListener('click', (e) => {
      const b = e.target.closest('[data-kw]'); if (!b) return;
      const on = b.classList.contains('on');
      $$('#hpKeywords .hp-chip').forEach((x) => x.classList.remove('on'));
      if (on) { filterPopular('', ''); return; }
      b.classList.add('on');
      filterPopular(b.dataset.kw, '#' + b.dataset.kw);
    });
  }

  function filterPopular(q, label) {
    const grid = $('#hpPopularGrid'); if (!grid) return;
    const key = (q || '').toLowerCase();
    let list = [...visWorks()].sort((a, b) => b.likes - a.likes);
    if (key) {
      list = list.filter((w) => {
        const g = D.genreById(w.genre);
        const hay = [w.title, w.desc, g ? g.name : '', ...(w.tags || [])].join(' ').toLowerCase();
        return hay.indexOf(key) >= 0;
      });
    }
    list = list.slice(0, 6);
    if (!list.length) {
      grid.innerHTML = '<div class="empty-state" style="grid-column:1/-1;padding:28px 0">이 키워드의 작품은 아직 없어요.</div>';
      return;
    }
    grid.innerHTML = list.map((w, i) => cardHTML(w).replace('<div class="hp-thumb">', `<div class="hp-thumb"><span class="hp-rank">${i + 1}</span>`)).join('');
    if (label) {
      const head = $('#hpPopular .hp-head .sub');
      if (head) head.textContent = `‘${label}’ 로 다시 고른 추천`;
      toast(`‘${label}’ 취향으로 추천을 다시 골랐어요`);
      const sec = $('#hpPopular');
      if (sec) sec.scrollIntoView({ behavior: 'smooth', block: 'start' });
    } else {
      const head = $('#hpPopular .hp-head .sub');
      if (head) head.textContent = '지금 가장 사랑받는 이야기';
    }
  }

  function viewNew() {
    const list = [...visWorks()].sort((a, b) => b.createdAt.localeCompare(a.createdAt));
    return `${pageHead('신작', '새로 올라온 이야기부터 천천히 들어보세요.', '신작')}
      <div class="chips" id="newChips">
        <button class="chip on" data-g="all">전체</button>
        ${D.GENRES.map((g) => `<button class="chip" data-g="${g.id}">${g.name}</button>`).join('')}
      </div>
      <div class="grid-cards" id="newGrid">${list.map(cardHTML).join('')}</div>${footerHTML()}`;
  }
  function viewSeries() {
    const list = [...visWorks()].sort((a, b) => b.episodes.length - a.episodes.length || b.views - a.views);
    return `${pageHead('시리즈', '회차로 이어지는 오디오툰을 모았습니다. 1화는 언제나 무료예요.', '시리즈')}
      <div class="grid-cards">
        ${list.map((w) => `<div>${cardHTML(w)}<div class="card-meta" style="margin-top:4px">${icon('list', 11)} 전 ${w.episodes.length}화</div></div>`).join('')}
      </div>${footerHTML()}`;
  }
  function viewTop100() {
    const list = [...visWorks()].sort((a, b) => b.views - a.views);
    return `${pageHead('TOP100', '지금 가장 많이 듣는 작품 순위입니다.', 'TOP100')}
      <div class="hot-tabs" id="topTabs" style="width:max-content;margin-bottom:18px">
        <button class="on" data-top="all">전체</button>
        <button data-top="voice">음성</button>
        <button data-top="ani">애니</button>
      </div>
      <div class="hot-list" id="topList">${topListHTML('all', list)}</div>${footerHTML()}`;
  }
  function topListHTML(filter, src) {
    let list = src || [...visWorks()].sort((a, b) => b.views - a.views);
    if (filter === 'voice') list = list.filter((w) => w.type === '음성');
    if (filter === 'ani') list = list.filter((w) => w.type === '애니');
    return list.map((w, i) => {
      const c = D.creatorById(w.creator);
      return `<a class="hot-row" href="#/play/${w.id}">
        <span class="hot-rank">${i + 1}</span>
        <span class="hot-thumb"><img src="assets/v2/covers/${w.cover}.jpg${ASSET_V}" alt="" loading="lazy"></span>
        <span class="hot-info">
          <span class="hot-title">${esc(w.title)}</span>
          <span class="hot-creator">${esc(c ? c.name : '')}</span>
          <span class="hot-meta">
            <span>조회 ${fmtViews(w.views)}</span><span>·</span>
            <span class="heart">${icon('heart', 10)}${fmtNum(w.likes)}</span><span>·</span>
            <span>${fmtTime(w.dur)}</span>
            <span class="coin-tag">${w.price === 0 ? 'FREE' : `${icon('coin', 10)}${w.price}코인`}</span>
          </span>
        </span>
      </a>`;
    }).join('');
  }
  function viewGenres() {
    return `${pageHead('장르', '오늘의 기분에 맞는 장르를 골라보세요.', '장르')}
      <div class="grid-cards" style="grid-template-columns:repeat(3,minmax(0,1fr))">
        ${D.GENRES.map((g) => {
          const n = visWorks().filter((w) => w.genre === g.id).length;
          return `<a class="creator-card genre-card" href="#/genre/${g.id}" style="flex-direction:column;align-items:flex-start;gap:8px">
            <div style="font-size:26px">${g.icon}</div>
            <div class="cc-name">${g.name}</div>
            <div class="cc-tag">${g.desc}</div>
            <div class="cc-fans">${n}개 작품</div>
          </a>`;
        }).join('')}
      </div>${footerHTML()}`;
  }
  function viewGenre(id) {
    const g = D.genreById(id) || D.GENRES[0];
    const list = visWorks().filter((w) => w.genre === g.id);
    return `${pageHead(g.name, g.desc, '장르')}
      <div class="chips">
        ${D.GENRES.map((x) => `<a class="chip ${x.id === g.id ? 'on' : ''}" href="#/genre/${x.id}">${x.name}</a>`).join('')}
      </div>
      <div class="grid-cards">${list.map(cardHTML).join('')}</div>${footerHTML()}`;
  }
  // ---------------- 19+ 전용관 & 성인인증 게이트 ----------------
  function ageText(a) {
    const bits = [];
    if (a.birth) bits.push(`생년월일 ${a.birth}`);
    if (a.age) bits.push(`만 ${a.age}세`);
    return bits.join(' · ');
  }

  function gateFormHTML() {
    return `<div class="gate">
      <div class="gate-badge">19<span>+</span></div>
      <h2 class="gate-title">성인인증이 필요합니다</h2>
      <p class="gate-desc">심야 전용관은 만 19세 이상 이용자만 볼 수 있습니다.<br>생년월일을 확인하고 아래 항목에 동의해 주세요.</p>
      <div class="field"><label>생년월일</label>
        <div class="gate-dob">
          <select id="adultY" aria-label="출생 연도"><option value="">년</option>${Array.from({ length: 92 }, (_, i) => new Date().getFullYear() - i).map((y) => `<option value="${y}">${y}</option>`).join('')}</select>
          <select id="adultM" aria-label="출생 월"><option value="">월</option>${Array.from({ length: 12 }, (_, i) => `<option value="${i + 1}">${i + 1}</option>`).join('')}</select>
          <select id="adultD" aria-label="출생 일"><option value="">일</option>${Array.from({ length: 31 }, (_, i) => `<option value="${i + 1}">${i + 1}</option>`).join('')}</select>
        </div>
        <span class="gate-hint">만 나이 기준으로 확인합니다. 만 19세 미만은 인증할 수 없습니다.</span>
      </div>
      <label class="gate-check"><input type="checkbox" id="adultAge"><span>본인은 <b>만 19세 이상</b>이며, 타인의 정보를 도용하지 않았습니다.</span></label>
      <label class="gate-check"><input type="checkbox" id="adultTerms"><span>성인인증 및 19+ 콘텐츠 이용을 위한 <b>이용약관·개인정보 처리</b>에 동의합니다.</span></label>
      <div class="gate-err" id="adultErr" role="alert" aria-live="polite"></div>
      <button class="btn-pink gate-submit" id="adultSubmit">성인인증하고 열기</button>
      <p class="gate-note">인증 정보는 생년월일의 일(day)을 가린 형태로만 보관하며, 유효기간은 1년입니다. 만 19세 미만은 19+ 콘텐츠를 이용할 수 없습니다.</p>
    </div>`;
  }

  function gateStatusHTML(a) {
    return `<div class="gate gate-ok">
      <div class="gate-badge ok">${icon('check', 22)}</div>
      <h2 class="gate-title">성인인증 완료</h2>
      <p class="gate-desc">${esc(ageText(a) || '만 19세 이상 확인')}</p>
      <dl class="gate-info">
        <div><dt>인증 방식</dt><dd>${a.method === 'provider' ? '본인인증사 연동' : '생년월일 확인'}</dd></div>
        <div><dt>인증일</dt><dd>${esc(a.verifiedAt || '-')}</dd></div>
        <div><dt>유효기간</dt><dd>${esc(a.expiresAt || '-')} 까지</dd></div>
      </dl>
      <div class="gate-actions">
        <a class="btn-pink" href="#/adult" data-close>19+ 전용관 들어가기</a>
        <button class="btn-line" id="adultRevoke">성인인증 해제</button>
      </div>
      <p class="gate-note">성인인증은 계정에 저장됩니다. 공용 기기에서는 사용 후 해제해 주세요.</p>
    </div>`;
  }

  function openAdultGate(nextHash) {
    const a = adult();
    openModal(`<button class="modal-close" data-close>${icon('close', 18)}</button>${a.verified ? gateStatusHTML(a) : gateFormHTML()}`, 'modal-gate');
    const rev = document.getElementById('adultRevoke');
    if (rev) rev.addEventListener('click', async () => {
      rev.disabled = true;
      try {
        if (window.SH_API && SH_API.online()) await SH_API.adultRevoke();
        setAdult(null); D.setAdultWorks([]);
        closeModal(); render();
        toast('성인인증을 해제했어요');
      } catch (e) {
        rev.disabled = false;
        toast('해제하지 못했어요. 잠시 후 다시 시도해 주세요');
      }
    });
    const btn = document.getElementById('adultSubmit');
    if (btn) bindGateSubmit(btn, nextHash);
    const b = document.getElementById('adultY');
    if (b) setTimeout(() => { try { b.focus(); } catch (e) {} }, 80);
  }

  function ageFromBirth(iso) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || '');
    if (!m) return -1;
    const d = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
    if (isNaN(d.getTime())) return -1;
    const t = new Date();
    let age = t.getFullYear() - d.getFullYear();
    if (t.getMonth() < d.getMonth() || (t.getMonth() === d.getMonth() && t.getDate() < d.getDate())) age -= 1;
    return age;
  }

  function bindGateSubmit(btn, nextHash) {
    btn.addEventListener('click', async () => {
      const y = ($('#adultY') || {}).value || '';
      const mo = ($('#adultM') || {}).value || '';
      const dy = ($('#adultD') || {}).value || '';
      const birth = (y && mo && dy) ? `${y}-${String(mo).padStart(2, '0')}-${String(dy).padStart(2, '0')}` : '';
      const okAge = !!($('#adultAge') || {}).checked;
      const okTerms = !!($('#adultTerms') || {}).checked;
      const err = $('#adultErr');
      const fail = (msg) => { if (err) { err.textContent = msg; err.classList.add('on'); } toast(msg); };
      if (!birth) return fail('생년월일을 입력해 주세요');
      const age = ageFromBirth(birth);
      if (age < 0 || age > 120) return fail('생년월일을 정확히 입력해 주세요');
      if (!okAge || !okTerms) return fail('만 19세 이상 확인과 약관 동의에 체크해 주세요');
      if (age < 19) return fail('만 19세 미만은 19+ 전용 콘텐츠를 이용할 수 없습니다');
      btn.disabled = true; btn.textContent = '확인 중…';
      try {
        if (!window.SH_API || !SH_API.online()) {
          btn.disabled = false; btn.textContent = '성인인증하고 열기';
          return fail('지금은 서버에 연결할 수 없어 성인인증을 진행할 수 없습니다. 잠시 후 다시 시도해 주세요');
        }
        const r = await SH_API.adultVerify(birth, true);
        setAdult(r.adult);
        toast('성인인증이 완료됐어요');
        closeModal();
        await loadAdultWorks();
        if (nextHash && nextHash !== location.hash) location.hash = nextHash;
        render();
      } catch (e) {
        btn.disabled = false; btn.textContent = '성인인증하고 열기';
        const msg = (e && e.message) || '성인인증에 실패했어요';
        if (msg === 'login_required') {
          fail('로그인 후 성인인증할 수 있어요');
          if (err) err.innerHTML = '로그인 후 성인인증할 수 있어요 · <a href="#/login" data-close style="color:var(--pink-2);text-decoration:underline">로그인하기</a>';
        } else fail(msg);
      }
    });
  }

  function viewAdult() {
    const a = adult();
    const list = D.adultWorks();
    const head = pageHead('19+ 심야 전용관', '만 19세 이상 성인인증을 마친 계정에만 열리는 심야 로맨스 · 느와르 · 스릴러 컬렉션입니다.', '19+');
    const policy = `<div class="adult-policy">
      <b>19+ 전용관 운영 기준</b>
      <ul>
        <li>성인인증을 마치면 목록·재생·리뷰가 모두 열립니다.</li>
        <li>인증 유효기간은 1년이며, 만료되면 다시 인증해야 합니다.</li>
        <li>19+ 작품은 노골적인 성적 묘사 없이 분위기·서사 중심으로 제작됩니다.</li>
        <li>인증 정보는 생년월일의 일(day)을 가린 형태로만 보관합니다.</li>
      </ul>
    </div>`;
    if (!a.verified) {
      return `${head}
      <div class="adult-gate-wrap">
        <div class="gate">
          <div class="gate-badge">19<span>+</span></div>
          <h2 class="gate-title">아직 성인인증을 하지 않았어요</h2>
          <p class="gate-desc">생년월일 확인과 약관 동의 한 번이면<br>심야 전용 작품 전체가 열립니다.</p>
          <button class="btn-pink gate-submit" id="adultStart">성인인증 시작</button>
          <p class="gate-note">만 19세 미만은 이용할 수 없습니다. 인증 없이는 19+ 목록도 보이지 않습니다.</p>
        </div>
        <div class="adult-locked-grid">
          ${D.adultTeasers().map((t) => `<div class="adult-locked"><img src="assets/v2/covers/${t.cover}.jpg${ASSET_V}" alt=""><span class="lk">${icon('lock', 16)} 19+</span></div>`).join('')}
        </div>
      </div>
      ${policy}${footerHTML()}`;
    }
    return `${head}
      <div class="adult-status">
        <span class="as-dot"></span>
        <span>성인인증 완료 · ${esc(ageText(a) || '만 19세 이상')}${a.expiresAt ? ` · ${esc(a.expiresAt)} 까지` : ''}</span>
        <button class="as-revoke" id="adultRevoke">인증 해제</button>
      </div>
      ${list.length ? `<div class="hp-grid adult-grid">${list.map(cardHTML).join('')}</div>` : `<div class="empty-state"><div class="emoji">🔒</div><p>19+ 작품을 불러오는 중입니다.<br>잠시 후 다시 열어 주세요.</p></div>`}
      ${policy}${footerHTML()}`;
  }

  function initAdult() {
    const start = $('#adultStart');
    if (start) start.addEventListener('click', () => openAdultGate('#/adult'));
    const blocked = $('#adultStartBlocked');
    if (blocked) blocked.addEventListener('click', () => openAdultGate(location.hash));
    const rev = $('#adultRevoke');
    if (rev) rev.addEventListener('click', async () => {
      if (!confirm('성인인증을 해제할까요? 19+ 작품이 다시 잠깁니다.')) return;
      rev.disabled = true;
      try {
        if (window.SH_API && SH_API.online()) await SH_API.adultRevoke();
        setAdult(null); D.setAdultWorks([]); render(); toast('성인인증을 해제했어요');
      } catch (e) { rev.disabled = false; toast('해제하지 못했어요'); }
    });
  }

  function adultBlockedView(w) {
    return `${pageHead('19+ 전용 작품', '이 작품은 만 19세 이상 성인인증이 필요한 19+ 전용작입니다.', '19+')}
      <div class="adult-gate-wrap">
        <div class="gate">
          <div class="gate-badge">19<span>+</span></div>
          <h2 class="gate-title">${esc(w.title)}</h2>
          <p class="gate-desc">성인인증을 마치면 바로 재생할 수 있습니다.<br><span class="dim">${esc((D.genreById(w.genre) || {}).name || '')} · ${w.episodes.length}회차</span></p>
          <button class="btn-pink gate-submit" id="adultStartBlocked">성인인증하고 듣기</button>
          <p class="gate-note">만 19세 미만은 이용할 수 없습니다.</p>
        </div>
      </div>${footerHTML()}`;
  }

  function viewShorts() {
    return `${pageHead('쇼츠', '세로로 짧게 듣는 오디오 클립. 눌러서 바로 재생하세요.', '쇼츠')}
      <div class="shorts-grid">${D.SHORTS.map(shortCardHTML).join('')}</div>${footerHTML()}`;
  }
  function viewCreators() {
    return `${pageHead('크리에이터', '목소리로 밤을 지켜주는 사람들.', '크리에이터')}
      <div class="creator-grid">
        ${D.CREATORS.map((c) => {
          const on = state.follows.includes(c.id);
          return `<div class="creator-card">
            <a class="creator-avatar" href="#/creator/${c.id}"><img src="assets/v2/avatars/${c.avatar}.jpg${ASSET_V}" alt="${esc(c.name)}"></a>
            <div class="cc-info">
              <a class="cc-name" href="#/creator/${c.id}">${esc(c.name)}</a>
              <div class="cc-tag">${esc(c.tagline)}</div>
              <div class="cc-fans">팔로워 ${fmtNum(c.followers + (on ? 1 : 0))}명 · 작품 ${visWorks().filter((w) => w.creator === c.id).length}개</div>
            </div>
            <button class="follow-btn ${on ? 'on' : ''}" data-follow="${c.id}">${on ? '팔로잉' : '팔로우'}</button>
          </div>`;
        }).join('')}
      </div>${footerHTML()}`;
  }
  function viewCreator(id) {
    const c = D.creatorById(id);
    if (!c) return viewNotFound();
    const works = visWorks().filter((w) => w.creator === c.id);
    const on = state.follows.includes(c.id);
    return `${pageHead('크리에이터', c.tagline, '크리에이터')}
      <div class="cd-hero">
        <div class="creator-avatar"><img src="assets/v2/avatars/${c.avatar}.jpg${ASSET_V}" alt="${esc(c.name)}"></div>
        <div class="cd-info">
          <div class="cd-name">${esc(c.name)}</div>
          <div class="cd-tag">${esc(c.tagline)}</div>
          <div class="cd-bio">${esc(c.bio)}</div>
          <div class="cd-stats">
            <div><b>${fmtNum(c.followers + (on ? 1 : 0))}</b>팔로워</div>
            <div><b>${works.length}</b>작품</div>
            <div><b>${c.since}</b>시작</div>
          </div>
        </div>
        <button class="follow-btn ${on ? 'on' : ''}" data-follow="${c.id}" style="height:38px;padding:0 18px">${on ? '팔로잉' : '팔로우'}</button>
      </div>
      <section class="section" style="margin-top:26px">
        ${sectionHead('이 크리에이터의 작품', '')}
        <div class="grid-cards">${works.map(cardHTML).join('')}</div>
      </section>${footerHTML()}`;
  }
  function viewAttendance() {
    const att = state.attendance;
    const t = todayISO();
    const checkedToday = att.last === t;
    const labels = ['일', '월', '화', '수', '목', '금', '토'];
    const days = [];
    for (let i = 6; i >= 0; i--) {
      const d = new Date(); d.setDate(d.getDate() - i);
      const iso = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
      days.push({ iso, label: labels[d.getDay()], done: att.days.includes(iso), today: iso === t });
    }
    return `${pageHead('출석체크', '매일 들러서 코인을 받아가세요.', '출석체크')}
      <div class="attend-wrap">
        <div class="attend-main">
          <div style="display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:10px">
            <div>
              <div style="font-size:13px;color:var(--muted)">연속 출석</div>
              <div style="font-size:30px;font-weight:800;letter-spacing:-.03em">${att.streak}일째 <span style="font-size:14px;color:var(--dim);font-weight:600">· 7일 달성 시 100코인 보너스</span></div>
            </div>
            <div class="big-coin"><span class="coin-dot"></span>${fmtNum(state.coins)}</div>
          </div>
          <div class="attend-days">
            ${days.map((d) => `<div class="day ${d.done ? 'done' : ''} ${d.today ? 'today' : ''}">
              ${d.today ? '<span class="d-today-tag">오늘</span>' : ''}
              <span class="d-label">${d.label}</span>
              <span class="d-coin">${d.done ? '✓' : (d.today ? '+30' : '–')}</span>
            </div>`).join('')}
          </div>
          <button class="attend-btn" id="attendBtn" ${checkedToday ? 'disabled' : ''}>
            ${checkedToday ? '오늘 출석 완료 · 내일 또 만나요' : '오늘 출석하고 30코인 받기'}
          </button>
          <p style="font-size:11.5px;color:var(--dim);margin:12px 0 0">출석은 하루 한 번, 자정에 초기화됩니다. 체험 계정은 실제 결제 없이 코인을 사용합니다.</p>
        </div>
        <div class="attend-side">
          <div class="side-card">
            <h3>출석 혜택</h3>
            <ol>
              <li>매일 출석 +30코인</li>
              <li>7일 연속 출석 +100코인</li>
              <li>코인으로 잠긴 회차 해금</li>
            </ol>
          </div>
          <div class="side-card">
            <h3>코인 사용처</h3>
            <p style="font-size:12.5px;color:var(--muted);line-height:1.8;margin:0">2화부터 잠긴 회차를 열람할 때 사용합니다. 1화는 모든 작품이 무료입니다.</p>
          </div>
        </div>
      </div>${footerHTML()}`;
  }
  function viewNotices() {
    return `${pageHead('공지사항', '사운드하트의 새로운 소식입니다.', '공지사항')}
      <div class="notice-card notice-list-page">
        ${D.NOTICES.map((n) => `<a class="notice-row" href="#/notice/${n.id}">
          ${n.isNew ? '<span class="flag">NEW</span>' : ''}
          <span class="nt">${esc(n.title)}</span>
          <span class="nd">${n.date}</span>
        </a>`).join('')}
      </div>${footerHTML()}`;
  }
  function viewNotice(id) {
    const n = D.NOTICES.find((x) => String(x.id) === String(id));
    if (!n) return viewNotFound();
    return `<div class="notice-detail">
      <div class="page-head"><div class="crumb"><a href="#/notices">공지사항</a> ${icon('next', 12)} ${n.isNew ? 'NEW' : '안내'}</div>
      <h1>${esc(n.title)}</h1>
      <div class="meta">${n.date} · 사운드하트 운영팀</div></div>
      <div class="body">${esc(n.body)}</div>
      <a class="btn-line" href="#/notices" style="display:inline-flex;align-items:center;margin-top:24px">목록으로</a>
    </div>${footerHTML()}`;
  }
  function viewHelp() {
    const faqs = [
      ['작품은 어떻게 들어요?', '작품을 누르면 재생 화면으로 이동합니다. 가운데 재생 버튼을 누르면 빗소리·모닥불 같은 배경음과 낭독이 함께 시작됩니다.'],
      ['코인은 어떻게 받나요?', '매일 출석체크로 30코인을 받을 수 있고, 7일 연속 출석하면 100코인이 추가로 지급됩니다.'],
      ['2화부터 잠겨 있어요.', '1화는 모든 작품이 무료입니다. 2화부터는 코인으로 해금할 수 있고, 한 번 해금한 회차는 계속 들을 수 있습니다.'],
      ['자막과 속도 조절이 되나요?', '재생 화면 오른쪽 위 자막 버튼으로 자막을 켜고 끌 수 있고, 하단에서 1.0x / 1.25x / 1.5x 배속을 선택할 수 있습니다.'],
      ['19+ 전용관은 어떻게 이용하나요?', '상단의 19 토글을 누르고 생년월일과 약관에 동의하면 성인인증이 완료됩니다. 만 19세 이상만 이용할 수 있고, 인증은 1년간 유효합니다.'],
      ['성인인증 정보는 어떻게 보관하나요?', '인증은 계정에 저장되며, 생년월일은 일(day)을 가린 형태(예: 1991.03.**)로만 보관합니다. 공용 기기에서는 인증을 해제할 수 있습니다.'],
      ['19+ 작품도 선정적인가요?', '아니요. 19+ 전용관은 성인 취향의 심야 로맨스·느와르·스릴러를 다루지만, 노골적인 성적 묘사 없이 분위기와 서사 중심으로 제작됩니다.'],
    ];
    return `${pageHead('고객센터', '자주 묻는 질문을 모았습니다.', '고객센터')}
      <div class="panel" style="margin-top:0">
        ${faqs.map(([q, a]) => `<details style="border-bottom:1px solid var(--line);padding:14px 0">
          <summary style="cursor:pointer;font-size:14px;font-weight:700">${esc(q)}</summary>
          <p style="font-size:13px;color:var(--muted);line-height:1.8;margin:10px 0 0">${esc(a)}</p>
        </details>`).join('')}
      </div>${footerHTML()}`;
  }

  function pageHead(title, sub, crumb) {
    return `<div class="page-head">
      <div class="crumb">홈 ${icon('next', 12)} ${esc(crumb || title)}</div>
      <h1>${esc(title)}</h1>
      ${sub ? `<p>${esc(sub)}</p>` : ''}
    </div>`;
  }
  function footerHTML() {
    return `<footer class="footer">
      <div class="footer-top">
        <div class="footer-brand">
          <div class="brand">
            <svg class="brand-mark" viewBox="0 0 40 40" fill="none" aria-hidden="true">
              <path d="M20 34s-12.5-7.6-12.5-16.2C7.5 12.6 11 9.5 15 9.5c2.2 0 4 1.1 5 2.7 1-1.6 2.8-2.7 5-2.7 4 0 7.5 3.1 7.5 8.3C32.5 26.4 20 34 20 34z" fill="#d9506c"/>
              <path d="M9 17.5v-2.2a11 11 0 0 1 22 0v2.2" stroke="#fff" stroke-width="2.4" stroke-linecap="round" fill="none"/>
              <rect x="6.6" y="16.4" width="4.6" height="7.4" rx="2.2" fill="#fff"/>
              <rect x="28.8" y="16.4" width="4.6" height="7.4" rx="2.2" fill="#fff"/>
            </svg>
            <span class="brand-name">사운드<b>하트</b></span>
          </div>
          <p>자정 이후, 목소리로 남는 밤.<br>20~40대를 위한 심야 로맨스·느와르·ASMR·오디오 드라마 플랫폼입니다.</p>
        </div>
        <div class="footer-links">
          <a href="#/genres">장르</a><a href="#/new">신작</a><a href="#/top100">TOP100</a>
          <a href="#/shorts">쇼츠</a><a href="#/adult">19+ 전용관</a><a href="#/creators">크리에이터</a><a href="#/studio">스튜디오</a>
          <a href="#/discount">할인관</a><a href="#/gifts">선물함</a><a href="#/events">이벤트</a>
          <a href="#/attendance">출석체크</a><a href="#/notices">공지사항</a><a href="#/help">고객센터</a>
        </div>
      </div>
      <div class="footer-bottom">
        <b>사운드하트</b> · 심야 ASMR 오디오툰 · AI 캐릭터 채팅 플랫폼<br>
        19+ 전용 작품은 만 19세 이상 성인인증을 마친 계정에만 공개되며, 노골적인 성적 묘사 없이 분위기·서사 중심으로 운영됩니다. AI 캐릭터의 대사는 생성형 AI가 만들며, 부적절한 내용은 필터로 막습니다.<br>
        © 2026 SoundHeart. 음성은 신경망 음성 합성으로 제공됩니다.
      </div>
    </footer>`;
  }
  function viewReviews() {
    const all = D.REVIEWS.slice().sort((a, b) => b.stars - a.stars);
    return `<div class="hp">
      ${pageHead('회원님의 실시간 리뷰', '방금 소장한 작품에 남긴 한 줄 리뷰를 모았습니다.', '리뷰')}
      <div class="hp-grid" style="grid-template-columns:1fr">${all.map((r) => reviewCardHTML(r).replace('class="hp-review"', 'class="hp-review" style="flex:none;width:100%"')).join('')}</div>
      ${footerHTML()}
    </div>`;
  }

  function viewNotFound() {
    return `<div class="empty-state" style="padding:90px 10px">
      <div class="emoji">🎧</div>
      <p>찾으시는 페이지가 없습니다.</p>
      <a class="btn-pink" href="#/home" style="display:inline-flex;align-items:center;margin-top:14px;text-decoration:none">홈으로</a>
    </div>`;
  }

  // ---------------- search ----------------
  function searchWorks(q) {
    q = (q || '').trim().toLowerCase();
    if (!q) return [];
    return visWorks().filter((w) => {
      const c = D.creatorById(w.creator);
      return w.title.toLowerCase().includes(q) || (c && c.name.toLowerCase().includes(q)) ||
        w.tags.some((t) => t.toLowerCase().includes(q)) || D.GENRES.find((g) => g.id === w.genre && g.name.includes(q));
    });
  }
  function viewSearch(q) {
    q = q || '';
    const res = searchWorks(q);
    const creators = D.CREATORS.filter((c) => c.name.toLowerCase().includes(q.toLowerCase()) && q);
    return `${pageHead('검색', '작품, 채널, 태그로 찾아보세요.', '검색')}
      <div class="search-page-box mobile-only">
        <div class="search-box" style="height:44px">
          ${icon('search', 17)}
          <input id="mobileSearch" type="search" placeholder="작품, 채널, 태그 검색..." value="${esc(q)}" autocomplete="off">
        </div>
      </div>
      ${q ? `<div class="chips">
        <span class="chip on">‘${esc(q)}’ 검색 결과 ${res.length}개</span>
        ${['빗소리', '모닥불', '판타지', '로맨스', '별'].map((t) => `<a class="chip" href="#/search?q=${encodeURIComponent(t)}">${t}</a>`).join('')}
      </div>` : `<div class="chips">
        <span style="font-size:12.5px;color:var(--dim);padding:8px 4px">추천 검색어</span>
        ${['빗소리', '모닥불', '판타지', '로맨스', '별', '잠자리', '서점', '바다'].map((t) => `<a class="chip" href="#/search?q=${encodeURIComponent(t)}">${t}</a>`).join('')}
      </div>`}
      ${creators.length ? `<section class="section" style="margin-top:6px">
        <h2 class="section-title" style="margin-bottom:14px"><span class="dot"></span>채널</h2>
        <div class="creator-grid">${creators.map((c) => `<a class="creator-card" href="#/creator/${c.id}">
          <div class="creator-avatar"><img src="assets/v2/avatars/${c.avatar}.jpg${ASSET_V}" alt=""></div>
          <div class="cc-info"><div class="cc-name">${esc(c.name)}</div><div class="cc-tag">${esc(c.tagline)}</div></div>
        </a>`).join('')}</div>
      </section>` : ''}
      ${q && !res.length ? `<div class="empty-state"><div class="emoji">🔍</div><p>‘${esc(q)}’에 대한 작품이 없습니다.<br>다른 검색어로 찾아보세요.</p></div>`
        : `<div class="grid-cards" style="margin-top:8px">${(q ? res : visWorks().slice(0, 10)).map(cardHTML).join('')}</div>`}
      ${footerHTML()}`;
  }

  // ---------------- play ----------------
  const SEED_REVIEWS = [
    { name: '밤하늘', stars: 5, text: '빗소리가 진짜 창밖에서 나는 것 같아요. 어제는 듣다가 그대로 잠들었습니다.', date: '2026.12.04' },
    { name: '조용한방', stars: 5, text: '목소리가 너무 다정해서 마음이 편해져요. 자기 전에 매일 듣습니다.', date: '2026.12.02' },
    { name: '초코라떼', stars: 4, text: '자막이 같이 나와서 좋아요. 배속 1.25로 들으면 딱 좋습니다.', date: '2026.11.30' },
    { name: '산책하는사람', stars: 5, text: '이런 건전한 오디오툰을 찾고 있었어요. 가족과 함께 들어도 좋네요.', date: '2026.11.28' },
    { name: '달빛산책', stars: 5, text: '배경음이랑 낭독이 자연스럽게 어우러져요. 다음 화도 기대됩니다.', date: '2026.11.26' },
    { name: '잠의정원', stars: 4, text: '10분만 듣고 자려다가 끝까지 들었어요. 2화도 바로 해금했습니다.', date: '2026.11.24' },
  ];
  function reviewsFor(w) {
    const num = Number(String(w.id).replace(/\D/g, '').slice(0, 6)) || 0;
    const idx = Math.abs(num) % SEED_REVIEWS.length;
    const seeds = [SEED_REVIEWS[idx], SEED_REVIEWS[(idx + 2) % SEED_REVIEWS.length],
      SEED_REVIEWS[(idx + 4) % SEED_REVIEWS.length]].filter(Boolean);
    return [...(state.reviews[w.id] || []), ...seeds];
  }

  function voiceBarHTML(w) {
    const v = voiceForWork(w);
    const t = toneForScene(w.scene);
    return `<div class="voice-bar" id="voiceBar">
      <button class="voice-chip" id="voiceChip" type="button" aria-label="AI 성우 목소리 바꾸기">
        <span class="vc-ico">${icon('mic', 14)}</span>
        <span class="vc-text"><span class="vc-kicker">AI 성우</span><b>${esc(voiceName(v))}</b><span class="vc-dot">·</span><span class="vc-tone">${esc(toneLabel(t))}</span></span>
        <span class="vc-go">목소리 변경</span>
      </button>
    </div>`;
  }

  function openVoicePicker(work) {
    const v = voiceForWork(work);
    const t = toneForScene(work.scene);
    const sample = (work.script && work.script[0] && work.script[0].text) || '오늘 밤도 조용히, 목소리로 함께 있겠습니다.';
    openModal(`<button class="modal-close" data-close>${icon('close', 18)}</button>
      <h3>AI 성우 목소리</h3>
      <p class="vp-desc">작품과 밤의 분위기에 맞춰 고르세요. 고른 목소리는 다음 재생부터 이 기기에 남습니다.</p>
      <div class="vp-list" id="vpVoices">
        ${VOICE_LIST.map((x) => `<button class="vp-item ${x.id === v ? 'on' : ''}" type="button" data-voice="${x.id}">
          <span class="vp-name">${esc(x.name)}</span>
          <span class="vp-hint">${esc(x.hint)}</span>
          <span class="vp-check">${x.id === v ? icon('check', 15) : ''}</span>
        </button>`).join('')}
      </div>
      <div class="vp-tones" id="vpTones">
        ${TONE_LIST.map((x) => `<button class="vp-tone ${x.id === t ? 'on' : ''}" type="button" data-tone="${x.id}">${esc(x.label)}</button>`).join('')}
      </div>
      <div class="vp-actions">
        <button class="btn-ghost" id="vpPreview" type="button">미리 듣기</button>
        <button class="btn-pink" id="vpDone" type="button">이 목소리로 들을게요</button>
      </div>`);
    const pick = { voice: v, tone: t };
    // 고른 목소리로 지금 줄을 미리 받아 두어, 적용할 때 침묵 없이 바로 이어지게 합니다.
    const warmNow = () => {
      try {
        const cur = activePlayer && activePlayer.currentLine ? activePlayer.currentLine() : null;
        if (cur && cur.idx >= 0 && cur.s[cur.idx]) {
          A.neural.prefetch(cur.s[cur.idx].text, { voice: pick.voice, tone: pick.tone });
        }
      } catch (e) {}
    };
    const paint = () => {
      $$('#vpVoices [data-voice]').forEach((b) => {
        const on = b.dataset.voice === pick.voice;
        b.classList.toggle('on', on);
        const c = b.querySelector('.vp-check');
        if (c) c.innerHTML = on ? icon('check', 15) : '';
      });
      $$('#vpTones [data-tone]').forEach((b) => b.classList.toggle('on', b.dataset.tone === pick.tone));
    };
    $$('#vpVoices [data-voice]').forEach((b) => b.addEventListener('click', () => {
      pick.voice = b.dataset.voice; paint(); warmNow();
      A.speak(sample, 1, { voice: pick.voice, tone: pick.tone });
    }));
    $$('#vpTones [data-tone]').forEach((b) => b.addEventListener('click', () => {
      pick.tone = b.dataset.tone; paint(); warmNow();
      A.speak(sample, 1, { voice: pick.voice, tone: pick.tone });
    }));
    $('#vpPreview').addEventListener('click', () => A.speak(sample, 1, { voice: pick.voice, tone: pick.tone }));
    $('#vpDone').addEventListener('click', () => {
      setVoicePref({ voice: pick.voice, tone: pick.tone });
      closeModal();
      const bar = $('#voiceBar');
      if (bar && work) bar.outerHTML = voiceBarHTML(work);
      bindVoiceChip(work);
      if (activePlayer && activePlayer.playing) { A.cancelSpeech(); activePlayer.speakLine(); }
      toast(`AI 성우 · ${voiceName(pick.voice)} (${toneLabel(pick.tone)})로 들려드릴게요`);
    });
  }

  function bindVoiceChip(work) {
    const b = $('#voiceChip');
    if (b) b.addEventListener('click', () => openVoicePicker(work));
  }

  function playView(w, epIdx) {
    const ep = w.episodes[epIdx] || w.episodes[0];
    const c = D.creatorById(w.creator) || {
      id: w.creator, name: w.authorName || '크리에이터 스튜디오', avatar: 'byeolbam',
      tagline: '사운드하트 크리에이터', followers: 0, since: '', bio: '',
    };
    const liked = state.likes.includes(w.id);
    const followed = state.follows.includes(c.id);
    const unlocked = ep.price === 0 || state.unlocks[`${w.id}:${ep.n}`];
    const related = visWorks().filter((x) => x.genre === w.genre && x.id !== w.id).slice(0, 4);
    return `<div class="play-page">
      <div class="play-top">
        <a class="back-link" href="#/home">${icon('back', 16)} 작품으로 돌아가기</a>
        <div class="pt-title">${esc(w.title)}</div>
        <span></span>
      </div>
      <div class="play-grid">
        <div>
          ${(w.audioByEp && w.audioByEp[ep.n]) ? `<div class="stage file-stage" id="stage">
            <img class="stage-bg" src="${w.coverUrl || (COVER(w) + ASSET_V)}" alt="">
            <div class="stage-shade"></div>
            <div class="stage-top">
              <span class="scene-chip"><span class="pulse"></span>${esc(w.sceneLabel)} · ${ep.n}화</span>
              <span class="scene-chip">크리에이터 음원</span>
            </div>
            <div class="file-audio">
              <div class="fa-kicker">업로드된 음원으로 재생됩니다</div>
              <div class="fa-title">${esc(ep.title)}</div>
              <audio id="fileAudio" controls preload="metadata" src="${w.audioByEp[ep.n]}"></audio>
              <div class="fa-note">업로드된 음원 · ${esc(w.authorName || '크리에이터')}</div>
            </div>
          </div>` : `<div class="stage" id="stage">
            <img class="stage-bg" src="${w.coverUrl || (COVER(w) + ASSET_V)}" alt="">
            <div class="stage-shade"></div>
            <div class="stage-top">
              <span class="scene-chip"><span class="pulse"></span>${esc(w.sceneLabel)} · ${ep.n}화</span>
              <button class="stage-toggle on" id="subToggle" type="button">자막 ON</button>
            </div>
            <div class="stage-center">
              <button class="big-play" id="bigPlay" aria-label="재생">${icon('play', 30)}</button>
            </div>
            <div class="subtitle" id="subtitle"></div>
            <canvas class="viz" id="viz"></canvas>
            <div class="play-controls">
              <button class="pc-btn primary" id="pcPlay" aria-label="재생/일시정지">${icon('play', 18)}</button>
              <span class="pc-time" id="pcTime">0:00 / ${fmtTime(ep.dur)}</span>
              <div class="seek"><input type="range" id="seek" min="0" max="${ep.dur}" step="0.5" value="0" aria-label="재생 위치"></div>
              <div class="speed-group" id="speedGroup">
                <button data-rate="1" class="on">1.0x</button>
                <button data-rate="1.25">1.25x</button>
                <button data-rate="1.5">1.5x</button>
              </div>
              <button class="pc-vol" id="pcMute" aria-label="음소거">${icon('volume', 18)}</button>
            </div>
          </div>`}

          ${(w.audioByEp && w.audioByEp[ep.n]) ? '' : voiceBarHTML(w)}

          <div class="play-info">
            <h1>${esc(w.title)}</h1>
            <div class="play-sub">${D.genreById(w.genre).name} · ${w.type} · 전 ${w.episodes.length}화 · ${ep.title}</div>
            <div class="play-creator-row">
              <a class="pc-avatar" href="#/creator/${c.id}"><img src="assets/v2/avatars/${c.avatar}.jpg${ASSET_V}" alt=""></a>
              <div>
                <a class="pc-name" href="#/creator/${c.id}">${esc(c.name)}</a>
                <div class="pc-fans">팔로워 ${fmtNum(c.followers + (followed ? 1 : 0))}명</div>
              </div>
              <button class="btn-follow ${followed ? 'on' : ''}" data-follow="${c.id}">${followed ? '팔로잉' : '팔로우'}</button>
              <div class="play-actions">
                <button class="act-btn ${liked ? 'liked' : ''}" id="likeBtn">${icon('heart', 15)} <span id="likeCount">${fmtNum(w.likes + (liked ? 1 : 0))}</span></button>
                <button class="act-btn" id="shareBtn">${icon('share', 15)} 공유</button>
              </div>
            </div>
            <p class="play-desc clamp" id="descText">${esc(w.desc)}</p>
            <button class="more-desc" id="descMore" type="button">더보기</button>
            <div class="tag-row">
              ${w.tags.map((t) => `<a class="tag" href="#/search?q=${encodeURIComponent(t)}">#${esc(t)}</a>`).join('')}
            </div>
            ${window.SH_CHAT ? window.SH_CHAT.workButton(w) : ''}
          </div>

          <div class="panel">
            <h3>${icon('review', 16)} 리뷰 <span class="num" id="rvCount">${reviewsFor(w).length}</span></h3>
            <div class="review-form">
              <div class="stars" id="stars">
                ${[1, 2, 3, 4, 5].map((i) => `<button data-star="${i}" class="${i <= 5 ? 'on' : ''}" aria-label="${i}점">★</button>`).join('')}
              </div>
              <div class="review-input-row">
                <textarea id="reviewText" placeholder="이 작품은 어땠나요? 서로에게 도움이 되는 리뷰를 남겨주세요."></textarea>
                <button class="btn-pink" id="reviewSubmit">등록</button>
              </div>
            </div>
            <div id="reviewList">${reviewListHTML(w)}</div>
          </div>

          <section class="related">
            <h2 class="section-title" style="margin-bottom:14px"><span class="dot"></span>이런 작품은 어때요</h2>
            <div class="related-grid">${related.map(cardHTML).join('')}</div>
          </section>
        </div>

        <aside class="ep-panel">
          <div class="ep-head">
            <h2>회차 목록</h2>
            <span class="ep-count">총 ${w.episodes.length}화</span>
          </div>
          <div class="ep-list">
            ${w.episodes.map((e, i) => {
              const open = e.price === 0 || state.unlocks[`${w.id}:${e.n}`];
              return `<button class="ep-item ${i === epIdx ? 'on' : ''} ${open ? '' : 'locked'}" data-ep="${i}" type="button">
                <span class="ep-thumb"><img src="assets/v2/covers/${w.cover}.jpg${ASSET_V}" alt=""></span>
                <span class="ep-info">
                  <span class="ep-title">${esc(e.title)}</span>
                  <span class="ep-meta">
                    <span>${fmtTime(e.dur)}</span><span>·</span>
                    ${open ? `<span class="ep-price ${e.price === 0 ? 'free' : ''}">${e.price === 0 ? '무료' : '해금됨'}</span>` : `<span class="ep-price">${icon('coin', 10)}${e.price}코인</span>`}
                  </span>
                </span>
                <span class="ep-lock">${open ? '' : icon('lock', 15)}</span>
              </button>`;
            }).join('')}
          </div>
        </aside>
      </div>
    </div>`;
  }
  function reviewListHTML(w) {
    const list = reviewsFor(w);
    if (!list.length) return '<div class="empty-state">첫 리뷰를 남겨보세요.</div>';
    return list.map((r, i) => `<div class="review">
      <div class="rv-avatar">${esc((r.name || '?').slice(0, 1))}</div>
      <div class="rv-body">
        <div class="rv-top">
          <span class="rv-name">${esc(r.name)}</span>
          <span class="rv-stars">${'★'.repeat(r.stars)}${'☆'.repeat(5 - r.stars)}</span>
          <span class="rv-date">${esc(r.date)}</span>
          ${r.mine ? `<button class="rv-del" data-delreview="${i}">삭제</button>` : ''}
        </div>
        <div class="rv-text">${esc(r.text)}</div>
      </div>
    </div>`).join('');
  }

  class Player {
    constructor(work, epIdx) {
      this.work = work; this.epIdx = epIdx;
      this.ep = work.episodes[epIdx];
      this.time = 0; this.rate = 1; this.playing = false; this.subs = true;
      this.lineIdx = -1; this.raf = null; this.last = 0; this.muted = false;
      this.stage = $('#stage');
      this.seek = $('#seek'); this.timeEl = $('#pcTime'); this.subEl = $('#subtitle');
      this.viz = $('#viz');
      this.bind();
      this.renderTime();
    }
    bind() {
      $('#bigPlay').addEventListener('click', () => this.toggle());
      $('#pcPlay').addEventListener('click', () => this.toggle());
      this.seek.addEventListener('input', () => { this.seekTo(Number(this.seek.value)); });
      $$('#speedGroup button').forEach((b) => b.addEventListener('click', () => this.setRate(Number(b.dataset.rate))));
      $('#subToggle').addEventListener('click', () => this.toggleSubs());
      $('#pcMute').addEventListener('click', () => this.toggleMute());
      this._script = this.buildScript();
      document.addEventListener('keydown', this.keyHandler = (e) => {
        if (currentRoute !== 'play') return;
        const tag = (document.activeElement || {}).tagName;
        if (tag === 'INPUT' || tag === 'TEXTAREA') return;
        if (e.code === 'Space') { e.preventDefault(); this.toggle(); }
        if (e.code === 'ArrowRight') { this.seekTo(this.time + 10); }
        if (e.code === 'ArrowLeft') { this.seekTo(this.time - 10); }
      });
    }
    async play() {
      if (this.playing) return;
      this._script = this.buildScript();
      this.playing = true;
      this.stage.classList.add('playing');
      $('#bigPlay').innerHTML = icon('pause', 28);
      $('#pcPlay').innerHTML = icon('pause', 18);
      await A.engine.start(this.work.scene);
      A.engine.setMuted(this.muted);
      this.speakLine();
      this.last = performance.now();
      const loop = (ts) => {
        if (!this.playing) return;
        const dt = Math.min(0.5, (ts - this.last) / 1000);
        this.last = ts;
        this.time += dt * this.rate;
        if (this.time >= this.ep.dur) { this.time = this.ep.dur; this.onEnd(); return; }
        this.renderTime();
        this.syncLine();
        this.draw();
        this.raf = requestAnimationFrame(loop);
      };
      this.raf = requestAnimationFrame(loop);
    }
    pause() {
      this.playing = false;
      this.stage.classList.remove('playing');
      $('#bigPlay').innerHTML = icon('play', 30);
      $('#pcPlay').innerHTML = icon('play', 18);
      if (this.raf) cancelAnimationFrame(this.raf);
      A.engine.stop(.35);
      A.cancelSpeech();
    }
    toggle() { this.playing ? this.pause() : this.play(); }
    onEnd() {
      this.pause();
      this.draw(true);
      const next = this.epIdx + 1;
      if (next < this.work.episodes.length) {
        const ne = this.work.episodes[next];
        const open = ne.price === 0 || state.unlocks[`${this.work.id}:${ne.n}`];
        if (open) { toast('다음 화를 이어서 재생합니다'); goPlay(this.work.id, next, true); }
        else { toast(`${ne.n}화는 코인으로 해금할 수 있어요`); openUnlock(this.work, next); }
      } else {
        toast('마지막 화까지 들었어요. 오늘 밤도 편안하게');
      }
    }
    seekTo(t) {
      this.time = Math.max(0, Math.min(this.ep.dur, t));
      this.lineIdx = -1;
      this.renderTime();
      this.syncLine(true);
    }
    setRate(r) {
      this.rate = r;
      $$('#speedGroup button').forEach((b) => b.classList.toggle('on', Number(b.dataset.rate) === r));
      // 이미 받은 음성을 다시 받지 않고 재생 속도만 바꿉니다(1.25·1.5배속에서도 끊김 없음).
      if (this.playing) {
        if (window.SH_AUDIO && A.neural && A.neural.rate) A.neural.rate(r);
        else { A.cancelSpeech(); this.speakLine(); }
      }
    }
    toggleSubs() {
      this.subs = !this.subs;
      const b = $('#subToggle');
      b.classList.toggle('on', this.subs);
      b.textContent = this.subs ? '자막 ON' : '자막 OFF';
      this.subEl.style.opacity = this.subs ? '1' : '0';
      if (!this.subs) this.subEl.textContent = '';
      else this.syncLine(true);
    }
    toggleMute() {
      this.muted = !this.muted;
      A.engine.setMuted(this.muted);
      $('#pcMute').innerHTML = icon(this.muted ? 'mute' : 'volume', 18);
      this.toggleMutedSpeech();
    }
    toggleMutedSpeech() {
      if (this.muted) A.cancelSpeech();
      else if (this.playing) this.speakLine();
    }
    buildScript() {
      const base = this.work.script;
      // 회차가 올라갈수록 시작 문장을 조금씩 바꿔 같은 작품도 다르게 들리도록
      const shift = base.length ? (this.epIdx * 2) % base.length : 0;
      return base.map((l, i) => ({ at: l.at, text: base[(i + shift) % base.length].text }))
        .sort((a, b) => a.at - b.at);
    }
    script() { return this._script; }
    currentLine() {
      const s = this.script();
      let idx = -1;
      for (let i = 0; i < s.length; i++) if (s[i].at <= this.time) idx = i;
      return { s, idx };
    }
    syncLine(force) {
      if (!this.subs) return;
      const { s, idx } = this.currentLine();
      if (idx < 0) { this.subEl.textContent = ''; this.lineIdx = -1; return; }
      if (idx !== this.lineIdx || force) {
        this.lineIdx = idx;
        this.subEl.textContent = s[idx].text;
        if (this.playing) this.speakText(s[idx].text);
      }
    }
    speakLine() {
      const { s, idx } = this.currentLine();
      if (idx >= 0) this.speakText(s[idx].text);
    }
    speakText(t) {
      A.speak(t, this.rate, {
        voice: voiceForWork(this.work),
        tone: toneForScene(this.work.scene),
        playbackRate: this.rate,
        engine: A.engine,
      });
      const { s, idx } = this.currentLine();
      if (idx >= 0 && s[idx + 1]) {
        A.neural.prefetch(s[idx + 1].text, { voice: voiceForWork(this.work), tone: toneForScene(this.work.scene) });
      }
    }
    renderTime() {
      this.seek.value = String(this.time);
      this.timeEl.textContent = `${fmtTime(this.time)} / ${fmtTime(this.ep.dur)}`;
      if (this.seek.max !== String(this.ep.dur)) this.seek.max = String(this.ep.dur);
    }
    draw(clear) {
      if (!this.viz) return;
      if (clear) { const c = this.viz.getContext('2d'); c && c.clearRect(0, 0, this.viz.width, this.viz.height); return; }
      const analyser = A.engine.analyser;
      if (analyser) A.drawWave(this.viz, analyser, '#d9506c', '#7a6bd8');
    }
    destroy() {
      this.pause();
      if (this.keyHandler) document.removeEventListener('keydown', this.keyHandler);
    }
  }

  let pendingAutoplay = false;
  // 작품·장면에 맞는 목소리와 분위기(실서비스 음성)
  const NARRATOR_VOICES = ['ko-KR-SunHiNeural', 'ko-KR-SunHiNeural', 'ko-KR-InJoonNeural'];
  const VOICE_KEY = 'soundheart.voice.v1';
  const VOICE_LIST = [
    { id: 'ko-KR-SunHiNeural', name: '선희', hint: '차분한 심야톤' },
    { id: 'ko-KR-InJoonNeural', name: '인준', hint: '낮게 깔리는 서사톤' },
    { id: 'ko-KR-HyunsuMultilingualNeural', name: '현수', hint: '깊고 느린 낭독톤' },
  ];
  const TONE_LIST = [
    { id: 'sleepy', label: '나른하게' }, { id: 'calm', label: '차분하게' }, { id: 'warm', label: '다정하게' },
    { id: 'narrate', label: '낭독' }, { id: 'love', label: '설레는' }, { id: 'sad', label: '가라앉아' },
    { id: 'play', label: '장난스럽게' },
  ];
  function voicePref() {
    try { return JSON.parse(localStorage.getItem(VOICE_KEY) || '{}') || {}; } catch (e) { return {}; }
  }
  function setVoicePref(v) {
    const p = Object.assign(voicePref(), v || {});
    try { localStorage.setItem(VOICE_KEY, JSON.stringify(p)); } catch (e) {}
  }
  function voiceName(id) {
    const v = VOICE_LIST.find((x) => x.id === id) || VOICE_LIST[0];
    return v.name;
  }
  function voiceHint(id) {
    const v = VOICE_LIST.find((x) => x.id === id) || VOICE_LIST[0];
    return v.hint;
  }
  function toneLabel(id) {
    const t = TONE_LIST.find((x) => x.id === id);
    return t ? t.label : '차분하게';
  }
  function voiceForWork(w) {
    const pref = voicePref();
    if (pref.voice) return pref.voice;
    // 장르에 어울리는 성우를 기본으로 둡니다(ASMR·드라마 = 선희, 로맨스·느와르·스릴러 = 인준).
    const byGenre = { asmr: 'ko-KR-SunHiNeural', drama: 'ko-KR-SunHiNeural',
      romance: 'ko-KR-InJoonNeural', noir: 'ko-KR-InJoonNeural', thriller: 'ko-KR-InJoonNeural' };
    if (w && byGenre[w.genre]) return byGenre[w.genre];
    return NARRATOR_VOICES[0];
  }
  function toneForScene(scene) {
    const pref = voicePref();
    if (pref.tone) return pref.tone;
    return ({ rain: 'sleepy', night: 'sleepy', snow: 'sleepy', library: 'calm',
      fire: 'calm', ocean: 'calm', forest: 'warm', aurora: 'calm',
      cafe: 'warm', city: 'calm', room: 'warm', garden: 'warm' }[scene]) || 'calm';
  }
  function goPlay(workId, epIdx, autoplay) {
    const target = `#/play/${workId}?ep=${epIdx}`;
    pendingAutoplay = !!autoplay;
    if (location.hash === target) { render(); return; }
    location.hash = target;
  }

  function initPlay(work, epIdx) {
    // 업로드된 음원이 있는 회차는 브라우저 기본 플레이어(<audio>)로 재생합니다.
    const fileMode = !!(work.audioByEp && work.audioByEp[(work.episodes[epIdx] || {}).n]);
    if (!fileMode) {
      const p = new Player(work, epIdx);
      activePlayer = p;
      bindVoiceChip(work);
    }

    $('#likeBtn').addEventListener('click', () => {
      const on = state.likes.includes(work.id);
      if (on) state.likes = state.likes.filter((x) => x !== work.id);
      else state.likes.push(work.id);
      save(); refreshHeader();
      $('#likeBtn').classList.toggle('liked', !on);
      $('#likeCount').textContent = fmtNum(work.likes + (on ? 0 : 1));
      toast(on ? '좋아요를 취소했어요' : '좋아요를 눌렀어요');
    });
    $('#shareBtn').addEventListener('click', async () => {
      const url = location.href;
      try {
        if (navigator.share) { await navigator.share({ title: work.title, text: `${work.title} · 사운드하트`, url }); return; }
        await navigator.clipboard.writeText(url);
        toast('링크를 복사했어요');
      } catch (e) { toast('주소창의 링크를 복사해 주세요'); }
    });
    const more = $('#descMore');
    if (more) more.addEventListener('click', () => {
      const d = $('#descText');
      const c = d.classList.toggle('clamp');
      more.textContent = c ? '더보기' : '접기';
    });
    $$('[data-ep]').forEach((b) => b.addEventListener('click', () => {
      const i = Number(b.dataset.ep);
      const e = work.episodes[i];
      const open = e.price === 0 || state.unlocks[`${work.id}:${e.n}`];
      if (!open) { openUnlock(work, i); return; }
      goPlay(work.id, i, true);
    }));
    // reviews
    let stars = 5;
    const starsEl = $('#stars');
    starsEl.addEventListener('click', (e) => {
      const b = e.target.closest('[data-star]'); if (!b) return;
      stars = Number(b.dataset.star);
      $$('[data-star]', starsEl).forEach((x) => x.classList.toggle('on', Number(x.dataset.star) <= stars));
    });
    $('#reviewSubmit').addEventListener('click', async () => {
      const ta = $('#reviewText');
      const text = ta.value.trim();
      if (!text) { toast('리뷰 내용을 입력해 주세요'); ta.focus(); return; }
      const btn = $('#reviewSubmit');
      if (window.SH_API && SH_API.online()) {
        btn.disabled = true;
        try {
          const r = await SH_API.addReview(work.id, stars, text);
          state.reviews[work.id] = r.reviews || [];
          save();
          ta.value = '';
          $('#reviewList').innerHTML = reviewListHTML(work);
          $('#rvCount').textContent = reviewsFor(work).length;
          bindReviewDelete(work);
          toast('리뷰를 등록했어요');
        } catch (e) {
          toast(e.message || '리뷰를 등록하지 못했어요');
        } finally { btn.disabled = false; }
        return;
      }
      const d = new Date();
      const item = { name: state.loggedIn ? state.name : '게스트', stars, text, date: `${d.getFullYear()}.${String(d.getMonth() + 1).padStart(2, '0')}.${String(d.getDate()).padStart(2, '0')}`, mine: true };
      state.reviews[work.id] = [item, ...(state.reviews[work.id] || [])];
      save();
      ta.value = '';
      $('#reviewList').innerHTML = reviewListHTML(work);
      $('#rvCount').textContent = reviewsFor(work).length;
      bindReviewDelete(work);
      toast('리뷰를 등록했어요');
    });
    bindReviewDelete(work);
  }
  function bindReviewDelete(work) {
    $$('[data-delreview]').forEach((b) => b.addEventListener('click', async () => {
      const i = Number(b.dataset.delreview);
      const item = reviewsFor(work)[i];
      b.disabled = true;
      if (item && item.id && window.SH_API && SH_API.online()) {
        try {
          await SH_API.delReview(item.id);
          state.reviews[work.id] = (state.reviews[work.id] || []).filter((x) => x.id !== item.id);
        } catch (e) { toast(e.message || '리뷰를 삭제하지 못했어요'); b.disabled = false; return; }
      } else {
        state.reviews[work.id] = (state.reviews[work.id] || []).filter((_, k) => k !== i);
      }
      save();
      $('#reviewList').innerHTML = reviewListHTML(work);
      $('#rvCount').textContent = reviewsFor(work).length;
      bindReviewDelete(work);
      toast('리뷰를 삭제했어요');
    }));
  }

  function openUnlock(work, epIdx) {
    const ep = work.episodes[epIdx];
    if (!state.loggedIn) {
      openModal(`<button class="modal-close" data-close>${icon('close', 18)}</button>
        <h3>로그인이 필요해요</h3>
        <p>${ep.n}화를 해금하려면 로그인해 주세요. 체험 계정으로 바로 시작할 수 있습니다.</p>
        <div class="modal-actions"><a class="btn-pink" href="#/login" data-close style="display:grid;place-items:center;text-decoration:none">로그인하기</a>
        <button class="btn-line" data-close>나중에</button></div>`);
      return;
    }
    const enough = state.coins >= ep.price;
    openModal(`<button class="modal-close" data-close>${icon('close', 18)}</button>
      <h3>${ep.n}화를 해금할까요?</h3>
      <p>한 번 해금한 회차는 언제든 다시 들을 수 있어요.</p>
      <div class="unlock-row">
        <div>${esc(ep.title)}<div class="u-bal">보유 코인 ${fmtNum(state.coins)}</div></div>
        <div class="u-price">${icon('coin', 13)} ${ep.price}코인</div>
      </div>
      ${enough ? '' : '<p style="color:var(--pink-2);margin-top:12px">코인이 부족해요. 출석체크로 30코인을 받아보세요.</p>'}
      <div class="modal-actions">
        ${enough ? `<button class="btn-pink" id="doUnlock">${ep.price}코인으로 해금</button>`
          : `<a class="btn-pink" href="#/attendance" data-close style="display:grid;place-items:center;text-decoration:none">출석체크 하러 가기</a>`}
        <button class="btn-line" data-close>취소</button>
      </div>`);
    const doBtn = $('#doUnlock');
    if (doBtn) doBtn.addEventListener('click', async () => {
      if (window.SH_API && SH_API.online()) {
        doBtn.disabled = true;
        try {
          const r = await SH_API.spend(ep.price, 'episode', `${work.id}:${ep.n}`);
          applyCoins(r.coins);
          state.unlocks[`${work.id}:${ep.n}`] = true;
          save(); closeModal();
          toast(`${ep.n}화를 해금했어요`);
          goPlay(work.id, epIdx, true);
        } catch (e) {
          doBtn.disabled = false;
          toast(e.status === 402 ? '코인이 부족해요. 출석체크로 30코인을 받아보세요' : (e.message || '해금하지 못했어요'));
        }
        return;
      }
      state.coins -= ep.price;
      state.unlocks[`${work.id}:${ep.n}`] = true;
      save(); refreshHeader(); closeModal();
      toast(`${ep.n}화를 해금했어요`);
      goPlay(work.id, epIdx, true);
    });
  }

  // ---------------- attendance ----------------
  async function checkIn() {
    if (window.SH_API && SH_API.online() && SH_API.loggedIn()) {
      const btn = $('#attendBtn');
      if (btn) { btn.disabled = true; btn.textContent = '출석 처리 중…'; }
      try {
        const r = await SH_API.attendance();
        state.attendance = { last: (r.days || []).slice(-1)[0] || todayISO(), streak: r.streak || 1, days: r.days || [] };
        applyCoins(r.coins);
        save();
        render();
        toast(r.already ? '오늘은 이미 출석했어요' : `출석 완료! ${r.got || 30}코인을 받았어요${(r.got || 0) > 30 ? ' (7일 연속 보너스)' : ''}`);
      } catch (e) {
        toast(e.message || '출석을 저장하지 못했어요. 잠시 후 다시 시도해 주세요');
        render();
      }
      return;
    }
    if (!state.loggedIn) { toast('로그인하면 출석체크를 할 수 있어요'); location.hash = '#/login'; return; }
    const t = todayISO();
    const att = state.attendance;
    if (att.last === t) { toast('오늘은 이미 출석했어요'); return; }
    const yd = new Date(); yd.setDate(yd.getDate() - 1);
    const yISO = `${yd.getFullYear()}-${String(yd.getMonth() + 1).padStart(2, '0')}-${String(yd.getDate()).padStart(2, '0')}`;
    const continuous = att.last === yISO;
    att.last = t;
    att.days = [...new Set([...att.days, t])].slice(-30);
    att.streak = continuous ? (att.streak || 0) + 1 : 1;
    let got = 30;
    if (att.streak % 7 === 0) got += 100;
    state.coins += got;
    save(); refreshHeader();
    render();
    toast(`출석 완료! ${got}코인을 받았어요${got > 30 ? ' (7일 연속 보너스)' : ''}`);
  }

  // ---------------- auth ----------------
  // ---------------- 할인관 · 선물함 · 이벤트 · 쿠폰 · 스튜디오 ----------------
  function workFullPrice(w) { return (w.episodes || []).reduce((a, e) => a + (e.price || 0), 0); }
  function ownsAll(w) { return (w.episodes || []).every((e) => e.price === 0 || state.unlocks[`${w.id}:${e.n}`]); }
  function viewDiscount() {
    const list = visWorks().filter((w) => workFullPrice(w) > 0).sort((a, b) => b.views - a.views).slice(0, 24);
    return `${pageHead('할인관', '이번 주 특가 — 작품 전체를 한 번에 반값으로.', '할인관')}
      <div class="dc-hero panel">
        <div>
          <span class="dc-tag">주간 특가</span>
          <h2>전체 회차 50% 할인</h2>
          <p>코인으로 작품을 통째로 열면 남은 회차를 모두 들을 수 있어요. 기간 한정입니다.</p>
        </div>
        <div class="dc-coin"><span class="coin-dot"></span>${fmtNum(state.coins)}</div>
      </div>
      <div class="grid">
        ${list.map((w) => {
          const full = workFullPrice(w);
          const sale = Math.max(5, Math.round(full * 0.5));
          const owned = ownsAll(w);
          return `<div class="dc-card panel">
            <a class="dc-art" href="#/play/${w.id}"><img src="assets/v2/covers/${w.cover}.jpg${ASSET_V}" alt="${esc(w.title)}"><span class="dc-off">50%</span></a>
            <div class="dc-body">
              <a class="dc-title" href="#/play/${w.id}">${esc(w.title)}</a>
              <div class="dc-meta">${esc(D.genreById(w.genre).name)} · ${w.episodes.length}회차</div>
              <div class="dc-price"><s>${full}코인</s> <b>${sale}코인</b></div>
              ${owned ? '<span class="dc-owned">전체 보유</span>' : `<button class="btn-pink dc-buy" data-buy="${w.id}" data-price="${sale}">코인으로 전체 해금</button>`}
            </div>
          </div>`;
        }).join('')}
      </div>${footerHTML()}`;
  }
  function buyWork(workId, price) {
    const w = D.byId(workId);
    if (!w) return;
    openModal(`<button class="modal-close" data-close>${icon('close', 18)}</button>
      <h3>${esc(w.title)} 전체 해금</h3>
      <p>${w.episodes.length}개 회차를 모두 열람할 수 있어요. 보유 코인 ${fmtNum(state.coins)}코인.</p>
      <div class="unlock-row"><div>할인가<div class="u-bal">정가 ${workFullPrice(w)}코인</div></div><div class="u-price">${icon('coin', 13)} ${price}코인</div></div>
      <div class="modal-actions"><button class="btn-pink" id="dcConfirm">${price}코인으로 해금</button><button class="btn-line" data-close>나중에</button></div>`);
    const btn = $('#dcConfirm');
    if (btn) btn.addEventListener('click', async () => {
      btn.disabled = true;
      try {
        if (window.SH_API && SH_API.online()) {
          const r = await SH_API.spend(price, 'work', workId);
          applyCoins(r.coins);
        } else {
          if (state.coins < price) throw Object.assign(new Error('코인이 부족해요'), { status: 402 });
          state.coins -= price;
        }
        w.episodes.forEach((e) => { state.unlocks[`${w.id}:${e.n}`] = true; });
        save(); closeModal(); render();
        toast(`${w.title} 전체를 해금했어요`);
      } catch (e) {
        btn.disabled = false;
        toast(e.status === 402 ? '코인이 부족해요. 출석체크로 30코인을 받아보세요' : (e.message || '해금하지 못했어요'));
      }
    });
  }
  function viewGifts() {
    const list = state.gifts || [];
    return `${pageHead('선물함', '받은 선물과 코인을 확인하고 바로 받아가세요.', '선물함')}
      ${list.length ? `<div class="gift-grid">${list.map((g) => `<div class="gift-card panel ${g.claimed ? 'claimed' : ''}">
        <div class="gift-ico">${g.claimed ? '🎁' : '💝'}</div>
        <div class="gift-body"><b>${esc(g.label)}</b><span>${fmtNum(g.amount)}코인</span>
          <small>${(g.created_at || '').slice(0, 10)}</small></div>
        ${g.claimed ? '<span class="gift-done">받음</span>' : `<button class="btn-pink gift-claim" data-gift="${g.id}">받기</button>`}
      </div>`).join('')}</div>`
        : `<div class="empty-state">${state.loggedIn ? '아직 받은 선물이 없어요.' : '로그인하면 가입 축하 선물이 도착해요.'}</div>`}
      ${footerHTML()}`;
  }
  function viewEvents() {
    const list = state.events || [];
    return `${pageHead('이벤트', '코인을 모으는 가장 쉬운 방법.', '이벤트')}
      <div class="ev-grid">
        ${(list.length ? list : [{ id: 'ev-launch', title: '오픈 기념 코인 이벤트', summary: '지금 참여하면 200코인을 바로 드려요.', reward: 200, joined: false }]).map((e) => `
          <div class="ev-card panel ${e.joined ? 'joined' : ''}">
            <span class="ev-kicker">${e.kind === 'creator' ? '크리에이터' : e.kind === 'quiz' ? '퀴즈' : '출석·오픈'}</span>
            <h3>${esc(e.title)}</h3>
            <p>${esc(e.summary)}</p>
            <div class="ev-foot">
              <span class="ev-reward">${icon('coin', 13)} ${e.reward ? '+' + fmtNum(e.reward) + '코인' : '매일 참여'}</span>
              ${e.joined ? '<span class="ev-done">참여 완료</span>' : `<button class="btn-pink ev-join" data-event="${e.id}">${e.reward ? '참여하고 받기' : '참여하기'}</button>`}
            </div>
          </div>`).join('')}
      </div>${footerHTML()}`;
  }
  function viewCoupons() {
    const used = state.usedCoupons || [];
    return `${pageHead('쿠폰 등록', '쿠폰 코드를 입력하면 바로 코인으로 바뀝니다.', '쿠폰')}
      <div class="coupon-wrap">
        <div class="panel coupon-form">
          <h3>${icon('coin', 17)} 쿠폰 코드 등록</h3>
          <p>가입 환영 쿠폰 <b>WELCOME500</b> 을 등록해 보세요. 쿠폰은 계정당 한 번만 쓸 수 있어요.</p>
          <div class="coupon-row">
            <input id="couponCode" type="text" placeholder="쿠폰 코드 (예: WELCOME500)" maxlength="24" autocomplete="off">
            <button class="btn-pink" id="couponSubmit">등록</button>
          </div>
          <div class="coupon-owned">보유 코인 <b>${fmtNum(state.coins)}</b>코인</div>
        </div>
        <div class="panel coupon-list">
          <h3>사용한 쿠폰</h3>
          ${used.length ? used.map((c) => `<div class="coupon-used"><b>${esc(c)}</b><span>사용 완료</span></div>`).join('') : '<div class="empty-state">아직 사용한 쿠폰이 없어요.</div>'}
        </div>
      </div>${footerHTML()}`;
  }
  function viewStudio() {
    const mine = state.artistWorks || [];
    const covers = [
      ['after-spring-rain', '봄비 내린 뒤'], ['dawn-radio', '새벽 라디오'], ['rainy-bookshop', '비 오는 서점'],
      ['star-gardener', '별을 심는 정원'], ['moonlit-library', '달빛 도서관'], ['campfire-stories', '모닥불 이야기'],
      ['first-snow', '첫눈'], ['room-by-the-sea', '바다가 들리는 방'],
      ['midnight-call', '미드나잇 콜 (심야)'], ['velvet-noir', '벨벳 느와르 (느와르)'], ['last-train', '마지막 열차 (스릴러)'],
      ['slow-burn', '느린 연소 (로맨스)'], ['silent-witness', '창문 너머의 목격자'], ['night-studio', '심야 방송국'],
    ];
    const on = adultOn();
    return `${pageHead('크리에이터 스튜디오', '내 목소리로 만든 심야 오디오툰을 올려 보세요. 19+ 전용 작품은 성인인증을 마친 크리에이터만 등록할 수 있습니다.', '스튜디오')}
      <div class="studio-wrap">
        <div class="panel studio-form">
          <h3>새 작품 등록</h3>
          <div class="field"><label for="stTitle">작품 제목</label><input id="stTitle" maxlength="40" placeholder="예: 새벽 두 시의 편지"></div>
          <div class="field"><label for="stDesc">소개</label><textarea id="stDesc" maxlength="300" placeholder="어떤 이야기인지 한두 줄로 적어 주세요."></textarea></div>
          <div class="st-row">
            <div class="field"><label for="stGenre">장르</label><select id="stGenre">${D.GENRES.filter((g) => g.id !== 'all').map((g) => `<option value="${g.id}">${g.name}</option>`).join('')}</select></div>
            <div class="field"><label for="stCover">표지</label><select id="stCover">${covers.map((c) => `<option value="${c[0]}">${c[1]}</option>`).join('')}</select></div>
          </div>
          <div class="st-row">
            <div class="field"><label for="stCoverFile">표지 이미지 올리기 (선택)</label><input id="stCoverFile" type="file" accept="image/jpeg,image/png,image/webp,image/gif"></div>
            <div class="field"><label for="stAudioFile">1화 음원 올리기 (선택)</label><input id="stAudioFile" type="file" accept="audio/mpeg,audio/mp4,audio/wav,audio/ogg"></div>
          </div>
          <p class="st-note" style="margin:-4px 0 12px">이미지·음원은 각 5MB 이하. 음원을 올리면 1화는 업로드한 음원으로 재생됩니다.</p>
          <label class="st-adult ${on ? '' : 'locked'}">
            <input type="checkbox" id="stAdult" ${on ? '' : 'disabled'}>
            <span class="sa19">19+</span>
            <span class="sa-txt"><b>19+ 전용 작품으로 등록</b><em>${on ? '성인인증 완료 · 등록 후 19+ 전용관에만 노출됩니다' : '성인인증을 마친 뒤 선택할 수 있습니다'}</em></span>
            ${on ? '' : `<a class="sa-link" href="#/adult">인증하기</a>`}
          </label>
          <h4>회차 (1화부터)</h4>
          <div class="field"><label>1화 제목</label><input id="stEp1" maxlength="40" placeholder="1화 · 첫 번째 밤"></div>
          <div class="field"><label>1화 대사·본문</label><textarea id="stBody1" maxlength="2000" placeholder="낭독할 문장을 적어 주세요. 화면 자막으로도 나옵니다."></textarea></div>
          <div class="field"><label>2화 제목 (선택)</label><input id="stEp2" maxlength="40" placeholder="2화 · 두 번째 밤"></div>
          <div class="field"><label>2화 본문 (선택)</label><textarea id="stBody2" maxlength="2000"></textarea></div>
          <button class="btn-pink st-publish" id="stPublish">${icon('plus', 15)} 작품 올리기</button>
          <p class="st-note">올린 작품은 신작·검색·장르·TOP100 목록에 바로 나타나고, 1화는 무료로 재생됩니다. 19+ 작품은 19+ 전용관에만 노출됩니다.</p>
        </div>
        <div class="panel studio-list">
          <h3>내가 올린 작품 <span class="num">${mine.length}</span></h3>
          ${mine.length ? mine.map((w) => `<div class="st-item">
            <a href="${w.adult && !on ? '#/adult' : '#/play/' + w.id}" style="display:flex;align-items:center;gap:11px;flex:1;min-width:0">
              <img src="${w.coverUrl || (ASSET_V ? 'assets/v2/covers/' + (w.cover || 'after-spring-rain') + '.jpg' + ASSET_V : '')}" alt="">
              <span><b>${esc(w.title)}${w.adult ? ' <span class="mini19">19+</span>' : ''}</b><em>${w.episodes ? w.episodes.length : 0}회차 · ${esc((D.genreById(w.genre) || { name: '장르' }).name)}</em></span>
            </a>
            <button class="st-del" data-delwork="${w.id}" aria-label="작품 내리기">내리기</button>
          </div>`).join('') : '<div class="empty-state">아직 올린 작품이 없어요.</div>'}
        </div>
      </div>${footerHTML()}`;
  }

  function viewLogin(params) {
    const switching = params.get('switch');
    const mode = params.get('mode') === 'join' ? 'join' : 'login';
    const online = !!(window.SH_API && SH_API.online());
    const account = state.account;
    return `<div class="auth-wrap">
      <div class="auth-card">
        <h1 class="auth-title">${state.loggedIn ? (switching ? '계정 전환' : '내 계정') : '사운드하트 시작하기'}</h1>
        <p class="auth-sub">로그인하면 코인, 좋아요, 해금한 회차, 캐릭터 대화가 서버에 저장되어 다른 기기에서도 이어집니다.</p>
        ${state.loggedIn && account ? `<div class="auth-me">
          <b>${esc(account.name)}</b>
          <span>${account.guest ? '체험 계정' : esc(account.email || '')} · 보유 ${fmtNum(state.coins)}코인</span>
        </div>` : ''}
        <div class="auth-tabs" id="authTabs">
          <button class="auth-tab ${mode === 'login' ? 'on' : ''}" data-mode="login">로그인</button>
          <button class="auth-tab ${mode === 'join' ? 'on' : ''}" data-mode="join">회원가입</button>
        </div>
        <div class="field" id="nameField" ${mode === 'login' ? 'style="display:none"' : ''}><label for="loginName">닉네임</label><input id="loginName" type="text" placeholder="예: 밤하늘" maxlength="12" value="${state.loggedIn ? esc(state.name) : ''}"></div>
        <div class="field"><label for="loginEmail">이메일</label><input id="loginEmail" type="email" placeholder="you@example.com" autocomplete="email"></div>
        <div class="field"><label for="loginPw">비밀번호</label><input id="loginPw" type="password" placeholder="6자 이상" autocomplete="current-password"></div>
        <button class="auth-btn" id="loginSubmit">${mode === 'join' ? '가입하고 시작하기' : '로그인'}</button>
        <div class="auth-divider">또는 체험 계정으로 바로 시작</div>
        <div class="demo-list">
          <button class="demo-btn" data-demo="fast">
            <span class="db-av"><img src="assets/avatars/byeolbam.svg${ASSET_V}" alt=""></span>
            <span><span class="db-t">1초 체험 계정</span><span class="db-s">보유 코인 500 · 바로 대화 가능</span></span>
            <span class="db-go">체험하기</span>
          </button>
          <button class="demo-btn" data-demo="guest">
            <span class="db-av"><img src="assets/avatars/dalbit.svg${ASSET_V}" alt=""></span>
            <span><span class="db-t">게스트로 계속</span><span class="db-s">보유 코인 200 · 이메일 없이</span></span>
            <span class="db-go">시작하기</span>
          </button>
        </div>
        ${state.loggedIn ? `<button class="btn-line" id="logoutBtn" style="width:100%;margin-top:16px">로그아웃</button>` : ''}
        <p class="auth-note">${online ? '계정과 기록은 사운드하트 서버(PostgreSQL)에 저장됩니다. 19+ 전용관은 성인인증 후 이용할 수 있습니다.' : '지금은 서버에 연결되지 않아 이 브라우저에만 저장됩니다.'}</p>
      </div>
    </div>${footerHTML()}`;
  }
  function doLogin(profile) {
    state.loggedIn = true;
    state.name = profile.name;
    state.avatar = profile.avatar;
    state.coins = profile.coins;
    save(); refreshHeader(); renderNav();
    toast(`${profile.name} 님, 환영합니다`);
    location.hash = '#/home';
  }
  function initLogin() {
    const tabs = $('#authTabs');
    if (tabs) tabs.addEventListener('click', (e) => {
      const b = e.target.closest('[data-mode]'); if (!b) return;
      location.hash = '#/login?mode=' + b.dataset.mode;
    });
    const submit = $('#loginSubmit');
    const mode = (location.hash.split('mode=')[1] || 'login') === 'join' ? 'join' : 'login';
    if (submit) submit.addEventListener('click', async () => {
      const name = (($('#loginName') || {}).value || '').trim();
      const email = ($('#loginEmail').value || '').trim();
      const pw = ($('#loginPw').value || '').trim();
      if (!window.SH_API || !SH_API.online()) { toast('서버에 연결되지 않아 로그인할 수 없어요'); return; }
      if (!email || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) { toast('이메일 주소를 확인해 주세요'); $('#loginEmail').focus(); return; }
      if (pw.length < 6) { toast('비밀번호는 6자 이상으로 입력해 주세요'); $('#loginPw').focus(); return; }
      submit.disabled = true;
      submit.textContent = mode === 'join' ? '가입 중…' : '로그인 중…';
      try {
        if (mode === 'join') await SH_API.register(email, pw, name || '밤하늘');
        else await SH_API.login(email, pw);
        toast(`${state.name} 님, 환영합니다`);
        location.hash = '#/home';
      } catch (e) {
        toast(e.message || '로그인하지 못했어요');
        submit.disabled = false;
        submit.textContent = mode === 'join' ? '가입하고 시작하기' : '로그인';
      }
    });
    const pwInput = $('#loginPw');
    if (pwInput) pwInput.addEventListener('keydown', (e) => { if (e.key === 'Enter' && submit) submit.click(); });
    $$('[data-demo]').forEach((b) => b.addEventListener('click', async () => {
      if (!window.SH_API || !SH_API.online()) { doLogin({ name: '별빛여행자', avatar: 'byeolbam', coins: 500 }); return; }
      b.disabled = true;
      try {
        if (b.dataset.demo === 'guest') await SH_API.ensure();
        else await SH_API.demo();
        toast(`${state.name} 님, 환영합니다`);
        location.hash = '#/home';
      } catch (e) {
        b.disabled = false;
        toast(e.message || '체험 계정을 만들지 못했어요');
      }
    }));
    const lo = $('#logoutBtn');
    if (lo) lo.addEventListener('click', async () => {
      if (!confirm('로그아웃할까요? 기록은 서버에 그대로 남습니다.')) return;
      if (window.SH_API) await SH_API.logout();
      state.loggedIn = false;
      state.account = null;
      save(); refreshHeader(); renderNav();
      toast('로그아웃했어요');
      location.hash = '#/home';
    });
  }

  // ---------------- my ----------------
  function viewMy() {
    const liked = visWorks().filter((w) => state.likes.includes(w.id));
    const unlocked = Object.keys(state.unlocks).length;
    const myReviews = Object.values(state.reviews).reduce((a, b) => a + b.length, 0);
    const follows = state.follows.length;
    return `${pageHead('내 서재', state.loggedIn ? `${state.name} 님의 서재입니다.` : '로그인하면 서재가 저장됩니다.', '내 서재')}
      <div class="my-grid">
        <div class="my-card">
          <div class="my-avatar"><img src="assets/avatars/${state.avatar}.svg${ASSET_V}" alt=""></div>
          <div class="my-name">${esc(state.loggedIn ? state.name : '게스트')}</div>
          <div class="my-role">${state.loggedIn ? (adultOn() ? '성인인증 완료 · 심야 청취자' : '심야 청취자 · 19+ 미인증') : '로그인하고 코인을 받아보세요'}</div>
          <div class="my-stats">
            <div class="my-stat"><b>${fmtNum(state.coins)}</b><span>코인</span></div>
            <div class="my-stat"><b>${liked.length}</b><span>좋아요</span></div>
            <div class="my-stat"><b>${follows}</b><span>팔로우</span></div>
          </div>
          <div class="my-menu">
            <a href="#/attendance">${icon('attendance', 17)} 출석체크 · ${state.attendance.streak || 0}일 연속</a>
            <a href="#/shorts">${icon('shorts', 17)} 쇼츠 보기</a>
            <a href="#/adult">${icon('lock', 17)} 19+ 전용관 · ${adultOn() ? '인증 완료' : '성인인증 필요'}</a>
            <button id="myTheme">${icon('moon', 17)} 테마 전환</button>
            ${state.loggedIn ? `<a href="#/login?switch=1">${icon('user', 17)} 계정 전환</a>` : `<a href="#/login">${icon('user', 17)} 로그인</a>`}
            <button id="resetData" class="danger">${icon('close', 17)} 화면 데이터 초기화</button>
          </div>
        </div>
        <div>
          <div class="panel" style="margin-top:0">
            <h3>${icon('heart', 16)} 좋아요한 작품 <span class="num">${liked.length}</span></h3>
            ${liked.length ? `<div class="grid-cards" style="grid-template-columns:repeat(4,minmax(0,1fr));gap:20px 14px">${liked.map(cardHTML).join('')}</div>` : '<div class="empty-state"><div class="emoji">🤍</div><p>아직 좋아요한 작품이 없어요.<br>마음에 드는 작품에 하트를 눌러보세요.</p></div>'}
          </div>
          <div class="panel">
            <h3>${icon('mic', 16)} 나의 활동</h3>
            <div class="my-stats" style="margin-top:0">
              <div class="my-stat"><b>${unlocked}</b><span>해금한 회차</span></div>
              <div class="my-stat"><b>${myReviews}</b><span>작성한 리뷰</span></div>
              <div class="my-stat"><b>${state.attendance.days.length}</b><span>출석한 날</span></div>
            </div>
            <div style="margin-top:16px;font-size:12.5px;color:var(--dim)">팔로우한 크리에이터: ${follows ? D.CREATORS.filter((c) => state.follows.includes(c.id)).map((c) => c.name).join(', ') : '없음'}</div>
          </div>
        </div>
      </div>${footerHTML()}`;
  }

  // ---------------- modals ----------------
  function openModal(html, cls) {
    const m = $('#modal');
    m.className = 'modal' + (cls ? ' ' + cls : '');
    m.innerHTML = html;
    $('#modalBackdrop').classList.add('open');
    document.body.style.overflow = 'hidden';
    $$('#modal [data-close]').forEach((b) => b.addEventListener('click', () => { closeModal(); }));
    $$('#modal .modal-close').forEach((b) => b.addEventListener('click', closeModal));
  }
  function closeModal() {
    $('#modalBackdrop').classList.remove('open');
    if (!document.querySelector('.modal-backdrop.open')) document.body.style.overflow = '';
  }
  function openShare(work) {
    openModal(`<button class="modal-close" data-close>${icon('close', 18)}</button>
      <h3>공유하기</h3><p>${esc(work.title)}</p>
      <div class="unlock-row" style="word-break:break-all;font-size:12px;color:var(--muted)">${esc(location.href)}</div>
      <div class="modal-actions"><button class="btn-pink" id="copyLink">링크 복사</button><button class="btn-line" data-close>닫기</button></div>`);
    $('#copyLink').addEventListener('click', async () => {
      try { await navigator.clipboard.writeText(location.href); toast('링크를 복사했어요'); closeModal(); }
      catch (e) { toast('길게 눌러 링크를 복사해 주세요'); }
    });
  }

  // shorts player
  let smState = null;
  function openShorts(s) {
    const c = D.creatorById(s.creator);
    const w = D.byId(s.work);
    const liked = state.shortsLikes.includes(s.id);
    $('#shortsModal').innerHTML = `
      <div class="sm-stage">
        <img src="assets/v2/shorts/${s.art}.jpg${ASSET_V}" alt="${esc(s.title)}">
        <div class="sm-shade"></div>
        <div class="sm-top">
          <span class="scene-chip"><span class="pulse"></span>${esc(w.sceneLabel)}</span>
          <button class="icon-btn" data-smclose style="color:#fff" aria-label="쇼츠 닫기">${icon('close', 20)}</button>
        </div>
        <button class="sm-bigplay" id="smPlay" aria-label="쇼츠 재생">${icon('play', 26)}</button>
        <div class="sm-wave" id="smWave">${Array.from({ length: 28 }, () => '<i></i>').join('')}</div>
        <div class="sm-actions">
          <button class="sm-act ${liked ? 'liked' : ''}" id="smLike"><span class="ic">${icon('heart', 18)}</span><span id="smLikeN">${fmtNum(Math.round(s.views * .013) + (liked ? 1 : 0))}</span></button>
          <a class="sm-act" href="#/play/${w.id}" data-smclose><span class="ic">${icon('play', 16)}</span><span>원작</span></a>
        </div>
        <div class="sm-copy">
          <div class="sm-title">${esc(s.title)}</div>
          <div class="sm-sub">${esc(c.name)} · 조회 ${fmtViews(s.views)}</div>
        </div>
        <div class="sm-progress"><i id="smProgress"></i></div>
      </div>`;
    $('#shortsBackdrop').classList.add('open');
    document.body.style.overflow = 'hidden';
    const st = { playing: false, t: 0, raf: null, last: 0 };
    smState = st;
    const dur = Math.min(30, Math.max(12, s.dur));
    const prog = $('#smProgress');
    $('#smPlay').addEventListener('click', () => toggleShort());
    $('#smLike').addEventListener('click', () => {
      const on = state.shortsLikes.includes(s.id);
      state.shortsLikes = on ? state.shortsLikes.filter((x) => x !== s.id) : [...state.shortsLikes, s.id];
      save();
      $('#smLike').classList.toggle('liked', !on);
      $('#smLikeN').textContent = fmtNum(Math.round(s.views * .013) + (!on ? 1 : 0));
      toast(on ? '좋아요를 취소했어요' : '좋아요를 눌렀어요');
    });
    async function toggleShort() {
      if (st.playing) { pauseShort(); return; }
      st.playing = true;
      st.last = performance.now();
      $('#smPlay').innerHTML = icon('pause', 24);
      $('#smWave').classList.add('play');
      await A.shortsEngine.start(w.scene);
      A.speak(`${w.title}. ${c.name}의 쇼츠입니다.`, 1, {
        voice: voiceForWork(w), tone: 'warm', engine: A.shortsEngine,
      });
      const loop = (ts) => {
        if (!st.playing) return;
        const dt = (ts - st.last) / 1000;
        st.last = ts;
        st.t += dt;
        prog.style.width = Math.min(100, (st.t / dur) * 100) + '%';
        if (st.t >= dur) { pauseShort(); prog.style.width = '100%'; return; }
        st.raf = requestAnimationFrame(loop);
      };
      st.raf = requestAnimationFrame(loop);
    }
    function pauseShort() {
      st.playing = false;
      if (st.raf) cancelAnimationFrame(st.raf);
      A.shortsEngine.stop(.3);
      A.cancelSpeech();
      $('#smPlay').innerHTML = icon('play', 26);
      $('#smWave').classList.remove('play');
    }
    st.pause = pauseShort;
    $$('[data-smclose]').forEach((b) => b.addEventListener('click', () => closeShorts()));
    if (window.innerWidth <= 1080) toggleShort();
  }
  function closeShorts() {
    if (smState) { smState.pause(); smState = null; }
    $('#shortsBackdrop').classList.remove('open');
    if (!document.querySelector('.modal-backdrop.open')) document.body.style.overflow = '';
  }

  // ---------------- router ----------------
  function parseHash() {
    const raw = location.hash.replace(/^#/, '') || '/home';
    const [path, qs] = raw.split('?');
    const segs = path.split('/').filter(Boolean);
    return { route: segs[0] || 'home', param: segs[1] || '', params: new URLSearchParams(qs || '') };
  }

  function render() {
    const { route, param, params } = parseHash();
    clearInterval(heroTimer); heroTimer = null;
    if (window.SH_CHAT) window.SH_CHAT.destroy();
    if (activePlayer) { activePlayer.destroy(); activePlayer = null; }
    if (smState && route !== 'shorts') closeShorts();
    const fa = document.querySelector('#fileAudio'); if (fa) fa.pause();
    A.engine.stop(.2); A.cancelSpeech();
    closeDrawer();

    let html = '', navKey = route;
    switch (route) {
      case 'home': html = viewHome(); break;
      case 'new': html = viewNew(); navKey = 'new'; break;
      case 'series': html = viewSeries(); break;
      case 'top100': html = viewTop100(); break;
      case 'hot': html = viewHot(); break;
      case 'reviews': html = viewReviews(); break;
      case 'genres': html = viewGenres(); navKey = 'genres'; break;
      case 'adult': html = viewAdult(); navKey = 'adult'; break;
      case 'genre': html = viewGenre(param); navKey = 'genres'; break;
      case 'shorts': html = viewShorts(); break;
      case 'chat': html = window.SH_CHAT ? window.SH_CHAT.viewLobby(params) : viewNotFound(); navKey = 'chat'; break;
      case 'char': html = window.SH_CHAT ? window.SH_CHAT.viewDetail(param) : viewNotFound(); navKey = 'chat'; break;
      case 'chatroom': html = window.SH_CHAT ? window.SH_CHAT.viewRoom(param) : viewNotFound(); navKey = 'chat'; break;
      case 'collection': html = window.SH_CHAT ? window.SH_CHAT.viewCollection() : viewNotFound(); navKey = 'chat'; break;
      case 'creators': html = viewCreators(); break;
      case 'creator': html = viewCreator(param); navKey = 'creators'; break;
      case 'discount': html = viewDiscount(); navKey = 'discount'; break;
      case 'gifts': html = viewGifts(); navKey = 'gifts'; break;
      case 'events': html = viewEvents(); navKey = 'events'; break;
      case 'coupons': html = viewCoupons(); navKey = 'coupons'; break;
      case 'studio': html = viewStudio(); navKey = 'studio'; break;
      case 'attendance': html = viewAttendance(); break;
      case 'notices': html = viewNotices(); break;
      case 'notice': html = viewNotice(param); navKey = 'notices'; break;
      case 'help': html = viewHelp(); break;
      case 'search': html = viewSearch(params.get('q') || ''); break;
      case 'my': html = viewMy(); break;
      case 'login': html = viewLogin(params); break;
      case 'play': {
        const w = D.byId(param);
        if (!w && D.isAdultId(param)) { html = adultBlockedView({ title: '19+ 전용 작품', genre: '', episodes: [], adult: true }); navKey = 'adult'; break; }
        if (!w) { html = viewNotFound(); break; }
        if (D.isAdult(w) && !adultOn()) { html = adultBlockedView(w); navKey = 'adult'; break; }
        const epIdx = Math.max(0, Math.min(w.episodes.length - 1, Number(params.get('ep') || 0) || 0));
        const ep = w.episodes[epIdx];
        const open = ep.price === 0 || state.unlocks[`${w.id}:${ep.n}`];
        if (!open) { html = lockedView(w, epIdx); break; }
        html = playView(w, epIdx);
        navKey = '';
        break;
      }default: html = viewNotFound(); navKey = '';
    }
    $('#view').innerHTML = html;
    setActiveNav(navKey);
    window.scrollTo({ top: 0, behavior: 'instant' in window ? 'instant' : 'auto' });

    if (route === 'home') initHome();
    if (route === 'adult') initAdult();
    if (route === 'chat' && window.SH_CHAT) window.SH_CHAT.initLobby();
    if (route === 'char' && window.SH_CHAT) window.SH_CHAT.initDetail(param);
    if (route === 'chatroom' && window.SH_CHAT) window.SH_CHAT.initRoom(param);
    if (route === 'collection' && window.SH_CHAT) window.SH_CHAT.initCollection();
    if (route === 'search') {
      const ms = $('#mobileSearch');
      if (ms) {
        ms.addEventListener('keydown', (e) => {
          if (e.key === 'Enter') location.hash = `#/search?q=${encodeURIComponent(ms.value.trim())}`;
        });
      }
    }
    if (route === 'new') {
      $('#newChips').addEventListener('click', (e) => {
        const b = e.target.closest('.chip'); if (!b) return;
        $$('#newChips .chip').forEach((x) => x.classList.toggle('on', x === b));
        const g = b.dataset.g;
        const list = [...visWorks()].sort((a, b2) => b2.createdAt.localeCompare(a.createdAt)).filter(( w ) => g === 'all' || w.genre === g);
        $('#newGrid').innerHTML = list.map(cardHTML).join('');
      });
    }
    if (route === 'top100') {
      $('#topTabs').addEventListener('click', (e) => {
        const b = e.target.closest('button'); if (!b) return;
        $$('#topTabs button').forEach((x) => x.classList.toggle('on', x === b));
        $('#topList').innerHTML = topListHTML(b.dataset.top);
      });
    }
    if (route === 'attendance') {
      const btn = $('#attendBtn');
      if (btn && !btn.disabled) btn.addEventListener('click', checkIn);
    }
    if (route === 'discount') {
      $$('[data-buy]').forEach((b) => b.addEventListener('click', () => buyWork(b.dataset.buy, Number(b.dataset.price))));
    }
    if (route === 'gifts') {
      $$('[data-gift]').forEach((b) => b.addEventListener('click', async () => {
        b.disabled = true;
        try {
          const r = await SH_API.claimGift(b.dataset.gift);
          applyCoins(r.coins);
          state.gifts = (state.gifts || []).map((g) => g.id === b.dataset.gift ? Object.assign({}, g, { claimed: true }) : g);
          save(); render();
          toast(r.already ? '이미 받은 선물이에요' : `${fmtNum(r.amount)}코인을 받았어요`);
        } catch (e) { b.disabled = false; toast(e.message || '선물을 받지 못했어요'); }
      }));
    }
    if (route === 'events') {
      $$('[data-event]').forEach((b) => b.addEventListener('click', async () => {
        b.disabled = true;
        try {
          const r = await SH_API.joinEvent(b.dataset.event);
          if (r.coins !== undefined) applyCoins(r.coins);
          state.events = (state.events || []).map((e) => e.id === b.dataset.event ? Object.assign({}, e, { joined: true }) : e);
          save(); render();
          toast(r.reward ? `${fmtNum(r.reward)}코인을 받았어요` : '이벤트에 참여했어요');
        } catch (e) { b.disabled = false; toast(e.message || '이벤트에 참여하지 못했어요'); }
      }));
    }
    if (route === 'coupons') {
      const submit = $('#couponSubmit');
      if (submit) submit.addEventListener('click', async () => {
        const input = $('#couponCode');
        const code = (input.value || '').trim().toUpperCase();
        if (!code) { toast('쿠폰 코드를 입력해 주세요'); input.focus(); return; }
        submit.disabled = true;
        try {
          const r = await SH_API.redeemCoupon(code);
          applyCoins(r.coins);
          state.usedCoupons = [...(state.usedCoupons || []), code];
          save(); render();
          toast(`${r.label} · ${fmtNum(r.amount)}코인을 받았어요`);
        } catch (e) { submit.disabled = false; toast(e.message || '쿠폰을 등록하지 못했어요'); }
      });
    }
    if (route === 'studio') {
      $$('[data-delwork]').forEach((b) => b.addEventListener('click', async () => {
        const id = b.dataset.delwork;
        if (!confirm('이 작품을 내릴까요? 목록에서 사라집니다.')) return;
        b.disabled = true;
        try {
          if (window.SH_API && SH_API.online()) {
            await fetch('/api/works/' + encodeURIComponent(id), { method: 'DELETE', credentials: 'same-origin' });
          }
          state.artistWorks = (state.artistWorks || []).filter((w) => w.id !== id);
          const idx = D.WORKS.findIndex((w) => w.id === id);
          if (idx >= 0) D.WORKS.splice(idx, 1);
          render();
          toast('작품을 내렸어요');
        } catch (e) { b.disabled = false; toast('내리지 못했어요'); }
      }));
      const btn = $('#stPublish');
      if (btn) btn.addEventListener('click', async () => {
        const title = ($('#stTitle').value || '').trim();
        const episodes = [];
        const t1 = ($('#stEp1').value || '').trim() || '1화 · 첫 번째 밤';
        const b1 = ($('#stBody1').value || '').trim();
        if (b1) episodes.push({ title: t1, body: b1, minutes: 8 });
        const t2 = ($('#stEp2').value || '').trim();
        const b2 = ($('#stBody2').value || '').trim();
        if (t2 || b2) episodes.push({ title: t2 || '2화 · 두 번째 밤', body: b2 || t2, minutes: 8 });
        if (title.length < 2) { toast('작품 제목을 입력해 주세요'); $('#stTitle').focus(); return; }
        if (!episodes.length) { toast('1화 본문을 적어 주세요'); $('#stBody1').focus(); return; }
        const adultFlag = !!($('#stAdult') || {}).checked;
        if (adultFlag && !adultOn()) { toast('19+ 전용 작품은 성인인증 후 등록할 수 있어요'); return; }
        if (!window.SH_API || !SH_API.online()) { toast('서버에 연결되어야 작품을 올릴 수 있어요'); return; }
        btn.disabled = true;
        btn.textContent = '올리는 중…';
        try {
          const r = await SH_API.publishWork({
            title, desc: ($('#stDesc').value || '').trim(), genre: $('#stGenre').value,
            cover: $('#stCover').value, episodes, adult: adultFlag,
          });
          // 표지 이미지·1화 음원 업로드(선택)
          const files = [
            ['image', 1, ($('#stCoverFile') || {}).files, '표지 이미지'],
            ['audio', 1, ($('#stAudioFile') || {}).files, '음원'],
          ];
          const uploaded = [];
          for (const [kind, epNo, list, label] of files) {
            const f = list && list[0];
            if (!f) continue;
            if (f.size > 5 * 1024 * 1024) { toast(`${label}은 5MB 이하만 올릴 수 있어요`); continue; }
            try {
              const b64 = await new Promise((resolve, reject) => {
                const fr = new FileReader();
                fr.onload = () => resolve(String(fr.result).split(',')[1] || '');
                fr.onerror = reject;
                fr.readAsDataURL(f);
              });
              const up = await SH_API.uploadMedia(r.work.id, { kind, ep: epNo, name: f.name, mime: f.type, data: b64 });
              if (up && up.media) uploaded.push(up.media);
            } catch (e) { toast(`${label}을 올리지 못했어요`); }
          }
          if (uploaded.length) r.work.media = uploaded;
          applyMedia(r.work);
          state.artistWorks = [r.work, ...(state.artistWorks || [])];
          mergeUserWorks([r.work]);
          toast(adultFlag ? '19+ 작품을 올렸어요. 19+ 전용관에서 만나 보세요' : '작품을 올렸어요. 신작 목록에서 만나 보세요');
          location.hash = adultFlag ? '#/adult' : '#/play/' + r.work.id;
        } catch (e) {
          btn.disabled = false;
          btn.textContent = '작품 올리기';
          toast(e.message || '작품을 올리지 못했어요');
        }
      });
    }
    if (route === 'play') {
      const w = D.byId(param);
      const blocked = !w || (D.isAdult(w) && !adultOn());
      if (blocked) {
        pendingAutoplay = false;
      } else {
        const epIdx = Math.max(0, Math.min(w.episodes.length - 1, Number(params.get('ep') || 0) || 0));
        const ep = w.episodes[epIdx];
        if (ep.price === 0 || state.unlocks[`${w.id}:${ep.n}`]) {
          initPlay(w, epIdx);
          if (pendingAutoplay && activePlayer) { pendingAutoplay = false; activePlayer.play(); }
        } else {
          const ub = $('#lockedUnlock');
          if (ub) ub.addEventListener('click', () => openUnlock(w, epIdx));
        }
        pendingAutoplay = false;
      }
    }
    if (route === 'login') initLogin();
    if (route === 'my') {
      $('#myTheme').addEventListener('click', toggleTheme);
      $('#resetData').addEventListener('click', () => {
        if (!confirm('이 브라우저에 저장된 화면 설정과 임시 기록을 지울까요? 서버에 저장된 계정 기록은 그대로 남습니다.')) return;
        localStorage.removeItem(SKEY);
        state = loadState();
        save(); refreshHeader(); renderNav(); render();
        toast('화면 데이터를 초기화했어요');
      });
    }
    bindFollows();
    bindShortCards();
    window.scrollTo(0, 0);
  }

  function lockedView(w, epIdx) {
    const ep = w.episodes[epIdx];
    return `${pageHead(w.title, `${ep.n}화는 코인으로 해금할 수 있어요.`, '작품')}
      <div class="panel" style="max-width:520px;margin:0 auto;text-align:center;padding:40px 24px">
        <div style="font-size:40px;margin-bottom:10px">🔒</div>
        <h2 style="font-size:18px;font-weight:800;margin:0 0 8px">${esc(ep.title)}</h2>
        <p style="color:var(--muted);font-size:13px;margin-bottom:18px">1화는 무료입니다. 이 회차를 해금하려면 ${ep.price}코인이 필요합니다.</p>
        <div class="big-coin" style="justify-content:center"><span class="coin-dot"></span>${fmtNum(state.coins)}</div>
        <div style="display:flex;gap:8px;margin-top:20px;justify-content:center">
          <button class="btn-pink" id="lockedUnlock">${ep.price}코인으로 해금</button>
          <a class="btn-line" href="#/play/${w.id}" style="display:grid;place-items:center;text-decoration:none">1화 듣기</a>
        </div>
      </div>`;
  }

  function bindFollows() {
    $$('[data-follow]').forEach((b) => b.addEventListener('click', (e) => {
      e.preventDefault(); e.stopPropagation();
      const id = b.dataset.follow;
      const on = state.follows.includes(id);
      if (on) state.follows = state.follows.filter((x) => x !== id);
      else state.follows.push(id);
      save();
      const c = D.creatorById(id) || { name: '크리에이터', followers: 0 };
      toast(on ? `${c.name} 팔로우를 취소했어요` : `${c.name} 님을 팔로우했어요`);
      // refresh buttons + counts in place
      $$(`[data-follow="${id}"]`).forEach((el) => {
        const now = state.follows.includes(id);
        if (el.classList.contains('follow-btn')) {
          el.classList.toggle('on', now);
          el.textContent = now ? '팔로잉' : '팔로우';
        } else {
          el.classList.toggle('on', now);
          el.innerHTML = icon(now ? 'check' : 'plus', 12);
        }
      });
      $$('.creator-cell').forEach((cell) => {
        const link = cell.querySelector('.creator-name');
        if (link && link.getAttribute('href') === `#/creator/${id}`) {
          const fans = cell.querySelector('.creator-fans');
          if (fans && c) fans.textContent = `팔로워 ${fmtNum(c.followers + (state.follows.includes(id) ? 1 : 0))}명`;
        }
      });
      const pcRow = b.closest('.play-creator-row');
      if (pcRow) {
        const fans = pcRow.querySelector('.pc-fans');
        if (fans && c) fans.textContent = `팔로워 ${fmtNum(c.followers + (state.follows.includes(id) ? 1 : 0))}명`;
      }
    }));
  }
  function bindShortCards() {
    $$('[data-short]').forEach((a) => a.addEventListener('click', (e) => {
      e.preventDefault();
      const s = D.SHORTS.find((x) => x.id === a.dataset.short);
      if (s) openShorts(s);
    }));
  }

  // ---------------- global events ----------------
  function initGlobal() {
    $('#menuBtn').addEventListener('click', openDrawer);
    // 모바일 검색: 아이콘을 누르면 검색 줄이 내려온다
    const st = $('#searchToggle');
    if (st) st.addEventListener('click', () => {
      document.body.classList.add('searching');
      setTimeout(() => { const i = $('#searchInput'); if (i) i.focus(); }, 60);
    });
    const sc = $('#searchClose');
    if (sc) sc.addEventListener('click', () => { document.body.classList.remove('searching'); closeSearchDrop(); });
    // 19 토글 — 실제 성인인증 게이트(생년월일 + 약관 동의, 서버 세션·DB 반영)
    const age = $('#ageToggle');
    if (age) age.addEventListener('click', () => openAdultGate(adultOn() ? '' : '#/adult'));
    paintAgeUI();
    $('#drawerBackdrop').addEventListener('click', closeDrawer);
    $('#modalBackdrop').addEventListener('click', (e) => { if (e.target.id === 'modalBackdrop') closeModal(); });
    $('#shortsBackdrop').addEventListener('click', (e) => { if (e.target.id === 'shortsBackdrop') closeShorts(); });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') { closeModal(); closeShorts(); closeDrawer(); closeSearchDrop(); }
      const tag = (document.activeElement || {}).tagName;
      if (e.key === '/' && tag !== 'INPUT' && tag !== 'TEXTAREA') { e.preventDefault(); $('#searchInput').focus(); }
    });
    const input = $('#searchInput'), drop = $('#searchDrop');
    const renderDrop = () => {
      const q = input.value.trim();
      if (!q) { drop.classList.remove('open'); return; }
      const res = searchWorks(q).slice(0, 6);
      const cr = D.CREATORS.filter((c) => c.name.includes(q)).slice(0, 2);
      drop.innerHTML = `<div class="sd-head">‘${esc(q)}’ 검색 결과</div>` +
        (res.length || cr.length ? '' : '<div class="sd-empty">일치하는 작품이 없습니다</div>') +
        res.map((w) => `<a class="sd-item" href="#/play/${w.id}">
          <img src="assets/v2/covers/${w.cover}.jpg${ASSET_V}" alt="">
          <span><span class="t">${esc(w.title)}</span><br><span class="m">${esc((D.creatorById(w.creator) || { name: w.authorName || '크리에이터' }).name)} · ${D.genreById(w.genre).name}</span></span>
        </a>`).join('') +
        cr.map((c) => `<a class="sd-item" href="#/creator/${c.id}">
          <img src="assets/v2/avatars/${c.avatar}.jpg${ASSET_V}" alt="" style="width:32px;height:32px;border-radius:50%">
          <span><span class="t">${esc(c.name)}</span><br><span class="m">채널 · 팔로워 ${fmtNum(c.followers)}명</span></span>
        </a>`).join('') +
        `<a class="sd-item" href="#/search?q=${encodeURIComponent(q)}" style="justify-content:center;color:var(--pink-2);font-size:12px;font-weight:700">전체 결과 보기</a>`;
      drop.classList.add('open');
    };
    input.addEventListener('input', renderDrop);
    input.addEventListener('focus', renderDrop);
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') { location.hash = `#/search?q=${encodeURIComponent(input.value.trim())}`; closeSearchDrop(); input.blur(); }
    });
    document.addEventListener('click', (e) => {
      if (!e.target.closest('.topbar-search')) closeSearchDrop();
    });
    drop.addEventListener('click', () => closeSearchDrop());
    window.addEventListener('hashchange', () => { closeSearchDrop(); render(); });
    window.addEventListener('beforeunload', () => { if (activePlayer) activePlayer.pause(); });
  }
  function closeSearchDrop() { $('#searchDrop').classList.remove('open'); }

  // ---------------- boot ----------------
  // 다른 모듈(채팅 등)에서 쓰는 공용 API
  window.SH_APP = {
    get state() { return state; },
    save, refreshHeader, render, toast, openModal, closeModal,
    esc, icon, fmtNum, fmtTime, footer: footerHTML, ASSET_V,
    workById: (id) => D.byId(id),
    go: (hash) => { location.hash = hash; },
    applyMe, applyCoins, commentsOf, setServerComments, setCharComments, mergeUserWorks, doLogin, meLoaded,
    renderSoon: () => setTimeout(render, 0),
  };
  renderNav();
  refreshHeader();
  initGlobal();
  render();

  // ---------------- 서버 연결(아이디·기록 불러오기) ----------------
  if (window.SH_API) {
    SH_API.onMe = (me) => {
      applyMe(me);
      const { route } = parseHash();
      if (route !== 'chatroom' && route !== 'play') render();
    };
    // 서버 연결이 첫 화면보다 늦게 확인된 경우(익명 방문) 한 번 다시 그립니다.
    let bootRendered = false;
    SH_API.onReady = (me) => {
      if (bootRendered) return;
      bootRendered = true;
      const { route } = parseHash();
      if (route === 'chatroom' || route === 'play') return;
      if (!(me && me.loggedIn)) render();
    };
    SH_API.boot().then((me) => {
      if (window.SH_AUDIO) { try { A.setNeural(SH_API.online()); } catch (e) {} }
      if (me && me.loggedIn) {
        const { route } = parseHash();
        if (route !== 'chatroom' && route !== 'play') render();
      }
      loadStudioWorks();
      if (adultOn()) {
        loadAdultWorks().then(() => {
          const { route } = parseHash();
          if (route !== 'chatroom' && route !== 'play') render();
        });
      }
    }).catch(() => {});
  }
})();
