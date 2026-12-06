/* 사운드하트 — AI 캐릭터 채팅 (하트챗 스타일) */
(() => {
  'use strict';
  const D = window.SH_CHAT_DATA;
  const APP = () => window.SH_APP;
  const AUD = () => window.SH_AUDIO;
  const esc = (s) => APP().esc(s);
  const icon = (n, s) => APP().icon(n, s);
  const fmtNum = (n) => APP().fmtNum(n);

  const IC = {
    chat: '<path d="M21 11.5a7.5 7.5 0 0 1-7.5 7.5H8l-4 3v-5.2A7.5 7.5 0 0 1 11.5 4h2A7.5 7.5 0 0 1 21 11.5z"/><path d="M9 10h6M9 13h4"/>',
    send: '<path d="M4.2 11.4 20 4l-5.6 16-3-6.4z"/><path d="M11.6 13.6 20 4"/>',
    speaker: '<path d="M4 9.5v5h3l4 3.5v-12L7 9.5z"/><path d="M15 9a4.5 4.5 0 0 1 0 6M17.5 6.5a8 8 0 0 1 0 11"/>',
    star: '<path d="m12 4 2.2 5.2 5.6.5-4.2 3.7 1.2 5.5-4.8-2.9-4.8 2.9 1.2-5.5L4.2 9.7l5.6-.5z"/>',
    sparkle: '<path d="M12 3l1.7 4.8 4.8 1.7-4.8 1.7L12 16l-1.7-4.8L5.5 9.5l4.8-1.7z"/><path d="M18 15l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8z"/>',
    image: '<rect x="3" y="4" width="18" height="16" rx="3"/><circle cx="8.5" cy="9.5" r="1.6"/><path d="m4 17 5-4.5 4 3.5 3-2.5 4 3.5"/>',
    refresh: '<path d="M20 12a8 8 0 1 1-2.3-5.6"/><path d="M20 4v4.5h-4.5"/>',
    chevron: '<path d="m6 9 6 6 6-6"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    close: '<path d="M6 6l12 12M18 6 6 18"/>',
    check: '<path d="m5 12.5 4.5 4.5L19 7"/>',
    heart: '<path d="M12 20s-7-4.3-7-9.1A4 4 0 0 1 12 8a4 4 0 0 1 7 2.9C19 15.7 12 20 12 20z"/>',
    share: '<circle cx="18" cy="5" r="2.6"/><circle cx="6" cy="12" r="2.6"/><circle cx="18" cy="19" r="2.6"/><path d="M8.4 10.8 15.6 6.4M8.4 13.2l7.2 4.4"/>',
    back: '<path d="M15 5l-7 7 7 7"/>',
    lock: '<rect x="5" y="10.5" width="14" height="10" rx="2.4"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"/>',
    user: '<circle cx="12" cy="8" r="3.6"/><path d="M4.5 20c1.2-3.8 4-5.6 7.5-5.6s6.3 1.8 7.5 5.6"/>',
    clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3"/>',
    book: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21.5z"/><path d="M4 5.5v16"/>',
    pin: '<path d="M12 21s6.5-5.6 6.5-10.4A6.5 6.5 0 0 0 5.5 10.6C5.5 15.4 12 21 12 21z"/><circle cx="12" cy="10.5" r="2.3"/>',
    coin: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5v9M9.5 10h4a1.8 1.8 0 0 1 0 3.6h-3.2a1.8 1.8 0 0 0 0 3.6h4"/>',
    play: '<path d="M8 5.5v13l11-6.5z" fill="currentColor" stroke="none"/>',
    list: '<path d="M4 6h16M4 12h16M4 18h11"/>',
  };
  const ic = (n, s = 17) => `<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${IC[n] || ''}</svg>`;

  // ---------------- state ----------------
  const DEF = () => ({
    fav: [], affinity: {}, unlocked: {}, sessions: {}, active: {}, custom: [], comments: {},
    persona: { name: '', role: '' }, notes: {},
    commentLikes: {}, settings: { chips: true, auto: false, voice: true, tone: 'warm', emotion: true },
  });
  function cs() {
    const S = APP().state;
    if (!S.chat || typeof S.chat !== 'object') S.chat = DEF();
    const c = S.chat;
    const d = DEF();
    for (const k in d) {
      if (k === 'settings') continue;
      if (c[k] === undefined) c[k] = d[k];
      else if (Array.isArray(d[k]) && !Array.isArray(c[k])) c[k] = d[k];
      else if (typeof d[k] === 'object' && !Array.isArray(d[k]) && (typeof c[k] !== 'object' || c[k] === null)) c[k] = d[k];
    }
    // 설정 객체는 참조를 유지해야 토글 상태가 저장된다
    if (typeof c.settings !== 'object' || c.settings === null) c.settings = {};
    for (const k in d.settings) if (c.settings[k] === undefined) c.settings[k] = d.settings[k];
    return c;
  }
  const save = () => APP().save();
  const toast = (m) => APP().toast(m);

  const customAsChar = (x) => ({
    id: x.id, name: x.name, role: x.role || x.rel || '나만의 캐릭터', genre: x.genre || 'healing',
    custom: true, voice: false, views: 0, chats: 0, quote: x.greeting || '안녕하세요, 오늘 처음 뵙네요.',
    tags: x.tags && x.tags.length ? x.tags : ['나만의', '커스텀'], rel: x.rel || '나만의 캐릭터',
    tone: '내가 정한 대로', stats: [40, 50, 50, 50, 50], chips: x.chips || [],
    theme: x.theme || 'rain', prompt: x.prompt || '', greeting: x.greeting || '',
    voiceId: x.voiceId || '', art: x.art || '', tone: x.tone || '내가 정한 대로',
    intro: x.intro || '',
    sc: [
      { title: '첫 만남', desc: x.intro || x.rel || '처음 마주한 순간.', intro: ['*' + (x.themeName || '조용한 공간') + '에 잠시 고요가 흐른다*', x.greeting || '안녕하세요. 오늘은 어떤 하루였어요?'], beats: [['*천천히 고개를 든다*', '이야기를 들려주세요. 여기서는 서두르지 않아도 괜찮아요.'], ['*작게 웃는다*', '오늘 이렇게 만나서 다행이에요. 내일도 같은 자리에서 기다릴게요.']] },
    ],
    cards: [
      { t: '첫 장면', d: (x.themeName || '조용한 공간') + '에서 처음 나눈 대화.', tier: '일상', need: 10, price: 15, hint: '먼저 인사를 건네면 만날 수 있어요.' },
      { t: '가까워진 거리', d: '조금 더 가까이 앉아 나눈 이야기.', tier: '프리미엄', need: 45, price: 30, hint: '두근두근... 아직은 비밀!' },
      { t: '마음이 머문 자리', d: '오래 기억하고 싶은, 아주 특별한 순간.', tier: '익스클루시브', need: 90, price: 50, hint: '대화 많이 하면 좋은 일이 생길걸?' },
    ],
    comments: [],
  });
  function allChars() { return D.CHARACTERS.concat(cs().custom.map(customAsChar)); }
  const charById = (id) => allChars().find((c) => c.id === id) || null;
  const portraitOf = (c) => {
    if (!c) return 'assets/chat/portrait-rain.jpg';
    if (c.art) return `assets/v2/covers/${c.art}.jpg`;
    if (c.custom) return `assets/chat/portrait-${c.theme || 'rain'}.jpg`;
    return `assets/chars/${c.id}.jpg`;
  };
  const GENRE_ART = {
    fantasy: ['star-gardener', 'moonlit-library', 'galaxy-train', 'herb-witch'],
    romance: ['umbrella-promise', 'first-snow', 'bookmark-letter', 'after-spring-rain'],
    thriller: ['missing-letter', 'foggy-harbor', 'old-camera', 'midnight-store'],
    drama: ['dawn-radio', 'sleepless-night', 'city-dawn-walk', 'first-snow'],
    comic: ['midnight-store', 'cat-afternoon', 'grandma-recipe', 'city-dawn-walk'],
    healing: ['room-by-the-sea', 'cat-afternoon', 'forest-recorder', 'campfire-stories'],
  };
  const cardArtOf = (c, i) => {
    const list = GENRE_ART[c.genre] || GENRE_ART.healing;
    const k = (String(c.id).split('').reduce((a, ch) => a + ch.charCodeAt(0), 0) + i * 3) % list.length;
    return `assets/v2/covers/${list[k]}.jpg`;
  };
  const affOf = (id) => cs().affinity[id] || 0;
  const unlockedOf = (id) => cs().unlocked[id] || {};
  const collectionPct = (c) => Math.round((Object.keys(unlockedOf(c.id)).length / c.cards.length) * 100);
  // 이번 주 컬렉션 할인 — 매주 바뀌는 캐릭터(결정적 계산)
  function weekNo() { return Math.floor(Date.now() / 604800000); }
  function discountOf(c) {
    if (!c) return 1;
    const key = String(c.id) + weekNo();
    let n = 0;
    for (let i = 0; i < key.length; i++) n = (n + key.charCodeAt(i) * (i + 5)) % 101;
    return n % 4 === 0 ? 0.7 : 1;
  }
  const salePrice = (c, price) => Math.max(1, Math.round(price * discountOf(c)));
  const stageOf = (a) => (a >= 75 ? '깊은 신뢰' : a >= 45 ? '특별한 사이' : a >= 20 ? '친근함' : '처음 만난 사이');
  const stageIdx = (a) => (a >= 75 ? 3 : a >= 45 ? 2 : a >= 20 ? 1 : 0);
  // 캐릭터의 속마음 — 관계 단계에 따라 한 줄
  function innerThought(c) {
    const a = affOf(c.id);
    const st = stageIdx(a);
    const pool = [
      ['아직 낯설지만, 이 사람과 이야기하는 시간이 조금 기다려져요.',
       '오늘은 무슨 말을 꺼낼까, 하고 미리 생각했어요.',
       '처음엔 조용한 사람인가 했는데, 알고 보니 참 다정하네요.'],
      ['요즘은 이 시간이 하루의 끝에 제일 먼저 떠올라요.',
       '말하지 않아도 기분이 어떤지 조금은 알 것 같아요.',
       '조금 더 가까워지고 싶은데, 서두르면 놓칠까 봐 천천히 가는 중이에요.'],
      ['이 사람 앞에서는 평소의 제 말투가 조금 달라져요. 나도 모르게요.',
       '다음에 오면 꼭 먼저 안녕이라고 말하고 싶어요.',
       '다른 사람에게는 안 하는 이야기를, 이 사람에게는 하게 되네요.'],
      ['이제는 이 사람이 없는 하루를 상상하기 어려워요.',
       '하고 싶은 말이 아직 남아 있어요. 오늘은 그중 하나만 꺼내 볼게요.',
       '당신이 웃으면 저도 모르게 같이 웃게 돼요. 그게 참 좋아요.'],
    ][st];
    const k = (c.id + st).split('').reduce((x, ch) => x + ch.charCodeAt(0), 0) % pool.length;
    return pool[k];
  }

  // ---------------- dialogue engine ----------------
  const lastPick = {};
  function intentOf(text) {
    const t = String(text || '');
    if (/잘\s*자|자러|굿나잇|안녕히|이제\s*갈|다음에\s*봐|끊을|바이/.test(t)) return 'bye';
    if (/안녕|반가|하이|ㅎㅇ|왔어|왔네|왔어요/.test(t)) return 'greet';
    if (/힘들|피곤|지쳐|우울|슬퍼|외로|속상|불안|걱정|무서|아파|잠이\s*안|잠\s*못/.test(t)) return 'sad';
    if (/좋아|기뻐|행복|설레|신나|즐거|웃|기분\s*좋|잘\s*됐/.test(t)) return 'happy';
    if (/비가|비\s*오|눈이|날씨|바람|춥|더워|하늘|별|안개|파도/.test(t)) return 'weather';
    if (/배고|밥|먹|커피|차\s*한|라떼|간식|과자|라면|국물/.test(t)) return 'food';
    if (/사랑|좋아해|보고\s*싶|두근|심장|설레요/.test(t)) return 'love';
    if (/고마워|감사|고맙/.test(t)) return 'thanks';
    if (/너는|너의|네가|이름|누구|뭐\s*하는|어떤\s*사람|소개|직업|일이\s*뭐/.test(t)) return 'me';
    if (/뭐\s*해|뭐해|지금|오늘|요즘/.test(t)) return 'now';
    if (/그때|그\s*별|그\s*시계|그\s*편지|여기|이\s*곳|분위기|장소/.test(t)) return 'motif';
    if (/[?？]\s*$|까요|나요|어때요|뭐예요|무엇|어디|언제|왜/.test(t)) return 'question';
    return 'default';
  }
  function pickFrom(c, key) {
    const lines = D.linesFor(c);
    let pool = (lines[key] && lines[key].length) ? lines[key] : null;
    if (!pool && c.custom) pool = [[null, customLine(c, key)]];
    if (!pool) pool = (lines.default && lines.default.length) ? lines.default : [[null, '…']];
    const k = c.id + '|' + key;
    let i = Math.floor(Math.random() * pool.length);
    if (pool.length > 1 && i === lastPick[k]) i = (i + 1) % pool.length;
    lastPick[k] = i;
    const p = pool[i];
    return { n: p[0] || '', t: p[1] || '' };
  }
  function customLine(c, key) {
    const nm = c.name;
    const theme = c.theme || 'rain';
    const place = (D.THEMES.find((x) => x.id === theme) || { name: '조용한 곳' }).name;
    const map = {
      greet: `어서 와요. 오늘도 ${place}에 앉아서 기다렸어요.`,
      sad: '그런 날도 있어요. 여기서는 천천히 말해도 다 들어 줄게요.',
      happy: '그거 정말 좋은 일이네요. 저도 괜히 기분이 좋아져요.',
      love: '그런 말은 조금 천천히 해요. 마음이 오래 머물 수 있게요.',
      me: `저는 ${nm}예요. ${c.role}이고, 여기 ${place}에서 당신 이야기를 듣고 있어요.`,
      motif: `${place} 말이죠? 저도 이 자리가 좋아요. 조금만 더 있어요.`,
      thanks: '고맙다는 말은 제가 더 하고 싶었는데요.',
      question: '그건… 조금 생각해 봐야겠어요. 대신 제가 먼저 말해 볼게요. 저는 여기서 당신 이야기를 듣는 시간이 좋아요.',
      bye: '오늘 이야기 고마웠어요. 내일도 같은 자리에서 기다릴게요.',
      default: '그 얘기, 조금 더 들려줄래요? 저는 아직 듣고 싶은 게 남았어요.',
    };
    return map[key] || map.default;
  }
  function chipsFor(c, intent) {
    const genre = D.GENRE_LINES[c.genre] || D.GENRE_LINES.healing;
    const base = (genre.chips || []).slice();
    const mine = c.chips || [];
    let pool = mine.concat(base);
    const idx = { sad: 4, happy: 3, weather: 2, food: 2, love: 4, me: 1, now: 2, default: 0 }[intent] || 0;
    // 의도에 맞춰 조금씩 다른 칩을 고른다
    const rot = pool.slice(idx).concat(pool.slice(0, idx));
    const out = [];
    for (const x of rot) { if (out.indexOf(x) < 0) out.push(x); if (out.length === 3) break; }
    return out;
  }

  // ---------------- sessions ----------------
  function newSession(c, scenarioIdx) {
    const sc = c.sc && c.sc[scenarioIdx || 0] ? c.sc[scenarioIdx || 0] : c.sc[0];
    const sess = {
      id: 's' + Date.now().toString(36) + Math.floor(Math.random() * 999).toString(36),
      ts: Date.now(), title: sc.title, scenario: c.sc[scenarioIdx || 0] ? (scenarioIdx || 0) : 0, beat: 0, done: false, msgs: [],
    };
    sess.msgs.push({ r: 'c', n: sc.intro[0], t: sc.intro[1], ts: Date.now(), intro: true });
    if (window.SH_API && SH_API.online()) {
      SH_API.newSession({ id: sess.id, char_id: c.id, char_name: c.name, title: sc.title,
        scenario: sess.scenario, intro: { n: sc.intro[0], t: sc.intro[1] } }).catch(() => {});
    }
    return sess;
  }
  function sessionsOf(id) { const s = cs(); return s.sessions[id] || (s.sessions[id] = []); }
  function activeSession(c) {
    const s = cs();
    const list = sessionsOf(c.id);
    let sess = list.find((x) => x.id === s.active[c.id]);
    if (!sess) { sess = list[0]; if (!sess) { sess = newSession(c, 0); list.unshift(sess); } s.active[c.id] = sess.id; save(); }
    return sess;
  }
  function startSession(c, scenarioIdx) {
    const list = sessionsOf(c.id);
    const sess = newSession(c, scenarioIdx || 0);
    list.unshift(sess);
    if (list.length > 12) list.length = 12;
    cs().active[c.id] = sess.id;
    save();
    const target = '#/chatroom/' + c.id;
    if (location.hash === target) APP().render();
    else location.hash = target;
  }

  function addAffinity(c, n) {
    const s = cs();
    const before = affOf(c.id);
    const after = Math.max(0, Math.min(100, before + n));
    s.affinity[c.id] = after;
    save();
    const newly = [];
    (c.cards || []).forEach((card, i) => {
      if (!unlockedOf(c.id)[i] && after >= card.need) {
        s.unlocked[c.id] = Object.assign({}, s.unlocked[c.id], { [i]: true });
        newly.push(i);
      }
    });
    if (newly.length) {
      save();
      const card = c.cards[newly[0]];
      toast(`새 장면이 해금되었어요 · ${card.t}`);
    }
    return after;
  }

  // ---------------- views: lobby ----------------
  let lobbyTimer = null;
  function bannerHTML() {
    return `<div class="cl-banner" id="chHero">
      ${D.BANNERS.map((b, i) => {
        const c = charById(b.c);
        return `<a class="ch-slide ${i === 0 ? 'on' : ''}" href="#/char/${c.id}" data-slide="${i}" style="position:absolute;inset:0">
          <img src="${b.art ? `assets/v2/banners/${b.art}.jpg${APP().ASSET_V}` : portraitOf(c) + APP().ASSET_V}" alt="${esc(c.name)}" loading="${i ? 'lazy' : 'eager'}" style="width:100%;height:100%;object-fit:cover;object-position:${b.art ? '60% 42%' : '50% 18%'}">
          <div class="bgs"></div>
          <div class="bcopy">
            <span class="btag">${esc(b.kicker)}</span>
            <div class="bq">${esc(b.quote)}</div>
            <div class="bn">${esc(c.name)} · ${esc(c.role)}</div>
          </div>
        </a>`;
      }).join('')}
      <div class="bdots" id="chDots">${D.BANNERS.map((_, i) => `<button data-dot="${i}" class="${i === 0 ? 'on' : ''}" aria-label="배너 ${i + 1}" style="width:${i === 0 ? 12 : 4}px;height:4px;border-radius:99px;background:${i === 0 ? '#fff' : 'rgba(255,255,255,.4)'}"></button>`).join('')}</div>
    </div>`;
  }
  function charCardHTML(c) {
    return `<article class="ch-card">
      <a class="ch-card-art" href="#/char/${c.id}">
        <img src="${portraitOf(c)}${APP().ASSET_V}" alt="${esc(c.name)}" loading="lazy">
        <span class="ch-card-voice">${c.voice ? ic('mic', 11) + ' 보이스톡' : '텍스트'}</span>
        ${c.custom ? '<span class="ch-card-new mine">MY</span>' : '<span class="ch-card-new">NEW</span>'}
        ${discountOf(c) < 1 ? '<span class="ch-card-sale">컬렉션 30%</span>' : ''}
      </a>
      <div class="ch-card-body">
        <a class="ch-card-name" href="#/char/${c.id}">${esc(c.name)}<span>${esc(c.role)}</span></a>
        <p class="ch-card-line">${esc(c.quote)}</p>
        <div class="ch-card-meta">대화 ${fmtNum(c.chats)} · 조회 ${fmtNum(c.views)}</div>
        <div class="ch-card-tags">${c.tags.slice(0, 3).map((t) => `<span>#${esc(t)}</span>`).join('')}</div>
        <a class="ch-card-go" href="#/chatroom/${c.id}">${ic('chat', 14)} 대화하기</a>
      </div>
    </article>`;
  }
  function liveRowsHTML(page, genre) {
    const list = listFor(genre);
    const rows = [];
    list.forEach((c, i) => {
      const beat = (c.sc && c.sc[0] && c.sc[0].beats[0]) || ['', ''];
      rows.push({ c, i });
    });
    const per = 6;
    const start = (page - 1) * per;
    return rows.slice(start, start + per).map(({ c }) => {
      const q = (c.sc && c.sc[0] ? c.sc[0].intro : ['', c.quote]);
      return `<a class="ch-live-row" href="#/chatroom/${c.id}">
        <img src="${portraitOf(c)}${APP().ASSET_V}" alt="" loading="lazy">
        <span class="clr-body">
          <span class="clr-name">${esc(c.name)} <em>${esc(c.role)}</em></span>
          <span class="clr-line"><i>${esc(q[0].replace(/\*/g, ''))}</i> ${esc(q[1])}</span>
        </span>
        <span class="clr-go">대화하기</span>
      </a>`;
    }).join('') || '<div class="empty-state">해당 장르의 캐릭터가 아직 없어요.</div>';
  }
  function listFor(genre) {
    const list = allChars();
    return genre && genre !== 'all' ? list.filter((c) => c.genre === genre) : list;
  }
  function hpHead(title, href, sub, em) {
    return `<div class="hp-head">
      <div><h2>${em ? `<span class="em">${em}</span>` : ''}${title}</h2>${sub ? `<div class="sub">${sub}</div>` : ''}</div>
      ${href ? `<a class="hp-more" href="${href}">더보기 ${ic('next', 12)}</a>` : ''}
    </div>`;
  }

  function viewLobby(params) {
    const g = params.get('g') || 'all';
    const list = listFor(g);
    const custom = cs().custom;
    const featured = D.BANNERS.map((b) => charById(b.c)).filter(Boolean);
    const rank = [...list].sort((a, b) => (b.chats || 0) - (a.chats || 0)).slice(0, 5);
    const sale = list.filter((c) => discountOf(c) < 1).slice(0, 4);
    return `<div class="cl">
      <div class="cl-tabs" id="clTabs">
        <a href="javascript:void(0)" data-cs="clNew" class="on">신규 캐릭터</a>
        <a href="javascript:void(0)" data-cs="clRank">랭킹</a>
        <a href="javascript:void(0)" data-cs="clSale">할인관</a>
        <a href="javascript:void(0)" data-cs="clLive">실시간</a>
        <a href="javascript:void(0)" data-cs="clMine">내 채팅</a>
      </div>

      ${bannerHTML()}

      <div class="cl-toolbar">
        <div class="cl-genres" id="chTabs">
          <button data-g="all" class="${g === 'all' ? 'on' : ''}">전체</button>
          ${D.GENRES.filter((x) => x.id !== 'all').map((x) => `<button data-g="${x.id}" class="${x.id === g ? 'on' : ''}">${x.icon} ${x.name}</button>`).join('')}
        </div>
        <button class="cl-add" id="chCreate">${ic('plus', 12)} 내 캐릭터</button>
      </div>

      <section class="cl-sec" id="clNew">
        ${hpHead('신규 캐릭터', '', `${list.length}명의 캐릭터가 기다리고 있어요`, '✨')}
        <div class="cl-list">${list.map(charRowHTML).join('') || '<div class="empty-state">해당 장르의 캐릭터가 아직 없어요.</div>'}</div>
      </section>

      <section class="cl-sec" id="clRank">
        ${hpHead('대화 랭킹 TOP 5', '', 'DB에 쌓인 실제 대화 수 기준', '🔥')}
        <div class="cl-list">${rank.map((c, i) => charRowHTML(c, i + 1)).join('')}</div>
        <div class="hp-head" style="margin:16px 0 8px">
          <div><h2 style="font-size:13px">이번 주 실제 대화 랭킹</h2><div class="sub" id="chRankNote">최근 7일 DB 집계</div></div>
        </div>
        <div class="ch-live-list cl-live" id="chRanking"><div class="clf-skel">랭킹을 불러오는 중…</div></div>
      </section>

      <section class="cl-sec" id="clSale">
        ${hpHead('이번 주 컬렉션 할인', '', '매주 월요일 바뀌어요 · 30%', '🎁')}
        <div class="cl-list">${sale.map(charRowHTML).join('') || '<div class="empty-state">이번 주는 이 장르에 할인 캐릭터가 없어요.</div>'}</div>
      </section>

      <section class="cl-sec" id="clLive">
        ${hpHead('캐릭터들의 실시간 대화', '', '방금 오간 대사', '💬')}
        <div class="ch-live-list cl-live" id="chLiveFeed"><div class="clf-skel">대화를 불러오는 중…</div></div>
      </section>

      <section class="cl-sec" id="clMine">
        ${hpHead('내 채팅 · 내가 만든 캐릭터', '', custom.length ? `${custom.length}명` : '아직 만든 캐릭터가 없어요', '🎨')}
        ${custom.length
          ? `<div class="cl-list">${custom.map(customAsChar).map(charRowHTML).join('')}</div>`
          : `<button class="cl-createbox" id="chCreate2">
               <span class="cb-ic">${ic('plus', 18)}</span>
               <span><b>내 캐릭터 만들기</b><span>이름·성격·말투·첫 상황·일러스트를 정하면 바로 대화할 수 있어요</span></span>
             </button>`}
      </section>

      <section class="cl-sec">
        <div class="ch-info-cards">
          <div class="ch-info-card"><b>${ic('chat', 16)} 몰입형 대화</b><p>지문과 대사가 나뉜 비주얼 노블 화면. 다시 생성·추천 선택지 3개로 이어 갈 수 있어요.</p></div>
          <div class="ch-info-card"><b>${ic('heart', 16)} 호감도 · 속마음</b><p>대화로 호감도가 오르면 관계 단계가 바뀌고, 캐릭터의 속마음과 시크릿 컬렉션이 열립니다.</p></div>
          <div class="ch-info-card"><b>${ic('speaker', 16)} 보이스톡</b><p>감정과 호흡을 살린 신경망 음성. 지문은 읽지 않고 대사만, 문장 사이에 숨을 고릅니다.</p></div>
        </div>
      </section>
      ${APP().footer ? APP().footer() : ''}
    </div>`;
  }

  function charRowHTML(c, rankNo) {
    const aff = affOf(c.id);
    return `<article class="cl-row">
      <a class="cimg" href="#/char/${c.id}">
        <img src="${portraitOf(c)}${APP().ASSET_V}" alt="${esc(c.name)}" loading="lazy">
        ${rankNo ? `<span class="vtag">${rankNo}위</span>` : (c.voice ? '<span class="vtag">보이스</span>' : '')}
      </a>
      <div class="cinfo">
        <a class="cname" href="#/char/${c.id}">${esc(c.name)}
          <span class="genre">${esc((D.GENRES.find((x) => x.id === c.genre) || { name: '힐링' }).name)}</span>
          ${c.custom ? '<span class="genre" style="color:#9be7d6;background:rgba(94,234,212,.12)">MY</span>' : ''}
        </a>
        <div class="cquote">${esc(c.role)} · “${esc(c.quote || '')}”</div>
        <div class="cmeta">조회 ${fmtNum(c.views)} · 대화 ${fmtNum(c.chats)}</div>
        <div class="cl-aff"><span>${esc(stageOf(aff))}</span><span class="bar"><i style="width:${aff}%"></i></span><b>${aff}%</b></div>
        <div class="cbtns">
          <a class="cl-say" href="#/chatroom/${c.id}">${ic('chat', 12)} 대화하기</a>
          <a class="cl-detail" href="#/char/${c.id}">${ic('info', 12)} 정보</a>
        </div>
      </div>
    </article>`;
  }

  function initLobby() {
    const hero = document.getElementById('chHero');
    if (hero) {
      const slides = Array.from(hero.querySelectorAll('.ch-slide'));
      const dots = Array.from(hero.querySelectorAll('.bdots button'));
      let idx = 0;
      const show = (i) => {
        idx = (i + slides.length) % slides.length;
        slides.forEach((s, k) => s.classList.toggle('on', k === idx));
        dots.forEach((d, k) => {
          d.classList.toggle('on', k === idx);
          d.style.width = k === idx ? '12px' : '4px';
          d.style.background = k === idx ? '#fff' : 'rgba(255,255,255,.4)';
        });
      };
      const tick = () => { clearInterval(lobbyTimer); lobbyTimer = setInterval(() => show(idx + 1), 6000); };
      hero.addEventListener('click', (e) => {
        if (e.target.closest('a')) return;
        show(idx + 1); tick();
      });
      tick();
    }
    const tabs = document.getElementById('chTabs');
    if (tabs) tabs.addEventListener('click', (e) => {
      const b = e.target.closest('[data-g]'); if (!b) return;
      const target = '#/chat' + (b.dataset.g === 'all' ? '' : '?g=' + b.dataset.g);
      if (location.hash === target) renderSoon();
      else location.hash = target;
    });
    const topTabs = document.getElementById('clTabs');
    if (topTabs) topTabs.addEventListener('click', (e) => {
      const a = e.target.closest('[data-cs]'); if (!a) return;
      topTabs.querySelectorAll('a').forEach((x) => x.classList.toggle('on', x === a));
      const sec = document.getElementById(a.dataset.cs);
      if (sec) sec.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
    const cr = document.getElementById('chCreate');
    if (cr) cr.addEventListener('click', openCreate);
    const cr2 = document.getElementById('chCreate2');
    if (cr2) cr2.addEventListener('click', openCreate);
    loadLiveFeed();
    loadRanking();
  }
  async function loadRanking() {
    const box = document.getElementById('chRanking');
    if (!box || !window.SH_API || !SH_API.online()) return;
    try {
      const r = await SH_API.chatRanking();
      const rows = (r && r.ranking) || [];
      if (!rows.length) {
        box.innerHTML = '<div class="empty-state">아직 쌓인 대화가 없어요. 첫 대화의 주인공이 되어 보세요.</div>';
        return;
      }
      const note = document.getElementById('chRankNote');
      if (note && r.total) note.textContent = `최근 7일 전체 ${fmtNum(r.total)}회`;
      box.innerHTML = rows.map((x, i) => {
        const c = charById(x.charId);
        const name = c ? c.name : (x.name || '캐릭터');
        const role = c ? c.role : '나만의 캐릭터';
        const av = c ? portraitOf(c) : 'assets/chat/portrait-rain.jpg';
        return `<a class="ch-live-row rank" href="${c ? '#/char/' + c.id : '#/chat'}">
          <span class="rank-no ${i < 3 ? 'top' : ''}">${i + 1}</span>
          <img src="${av}${APP().ASSET_V}" alt="" loading="lazy">
          <span class="clr-body">
            <span class="clr-name">${esc(name)} <em>${esc(role)}</em></span>
            <span class="clr-line">이번 주 대화 <b>${fmtNum(x.messages)}</b>회</span>
          </span>
          <span class="clr-go">대화하기</span>
        </a>`;
      }).join('');
    } catch (e) {
      box.innerHTML = '<div class="empty-state">랭킹을 불러오지 못했어요.</div>';
    }
  }
  let liveTimer = null;
  function loadLiveFeed() {
    const feed = document.getElementById('chLiveFeed');
    if (!feed) return;
    clearTimeout(liveTimer);
    const run = async () => {
      if (!window.SH_API || !SH_API.online()) { feed.innerHTML = '<div class="empty-state">서버에 연결되면 캐릭터들의 대화가 보여요.</div>'; return; }
      try {
        const r = await SH_API.chatLive(8);
        const rows = (r && r.live) || [];
        if (!rows.length) { feed.innerHTML = '<div class="empty-state">아직 오간 대화가 없어요. 첫 대화를 시작해 보세요.</div>'; return; }
        feed.innerHTML = rows.map((x) => {
          const c = charById(x.charId);
          const av = c ? portraitOf(c) : 'assets/chat/portrait-rain.jpg';
          const name = c ? c.name : (x.name || '캐릭터');
          const role = c ? c.role : '나만의 캐릭터';
          return `<a class="ch-live-row" href="#/chatroom/${esc(x.charId)}">
            <img src="${av}${APP().ASSET_V}" alt="" loading="lazy">
            <span class="clr-body">
              <span class="clr-name">${esc(name)} <em>${esc(role)}</em></span>
              <span class="clr-line">${x.narr ? `<i>${esc(String(x.narr).replace(/\*/g, ''))}</i> ` : ''}${esc(x.text)}</span>
            </span>
            <span class="clr-go">대화 참여</span>
          </a>`;
        }).join('');
      } catch (e) {
        feed.innerHTML = '<div class="empty-state">대화를 불러오지 못했어요.</div>';
      }
      liveTimer = setTimeout(() => { if (document.getElementById('chLiveFeed')) run(); }, 20000);
    };
    run();
  }
  function renderSoon() { setTimeout(() => APP().render(), 0); }

  // ---------------- views: detail ----------------
  const STAT_NAMES = ['친밀도', '말투', '유머감각', '자신감', '신비로움'];
  function statBars(c) {
    return `<div class="stat-bars">${STAT_NAMES.map((n, i) => `
      <div class="stat-row"><span class="stat-name">${n}</span>
        <span class="stat-track"><i style="width:${c.stats[i] || 50}%"></i></span>
        <span class="stat-val">${c.stats[i] || 50}%</span></div>`).join('')}</div>`;
  }
  function collectionCardsHTML(c, compact) {
    const un = unlockedOf(c.id);
    return c.cards.map((card, i) => {
      const open = !!un[i];
      return `<div class="col-card ${open ? 'open' : 'locked'} ${compact ? 'mini' : ''}" data-card="${i}">
        <div class="col-art">
          <img src="${cardArtOf(c, i)}${APP().ASSET_V}" alt="${esc(card.t)}" loading="lazy">
          ${open ? '' : `<div class="col-veil">${ic('lock', 18)}<span>${esc(card.hint)}</span></div>`}
          <span class="col-tier ${card.tier === '익스클루시브' ? 'ex' : card.tier === '프리미엄' ? 'pr' : ''}">${esc(card.tier)}</span>
        </div>
        <div class="col-body">
          <b>${esc(open ? card.t : '???')}</b>
          <p>${esc(open ? card.d : card.hint)}</p>
          ${open ? '<span class="col-open-tag">해금 완료</span>' : `<button class="col-unlock" data-unlock="${i}">${affinityOfCard(c, i)}</button>`}
        </div>
      </div>`;
    }).join('');
  }
  function affinityOfCard(c, i) {
    const card = c.cards[i];
    const a = affOf(c.id);
    if (a >= card.need) return '해금하기';
    const p = salePrice(c, card.price);
    return `🔒 호감도 ${card.need}% · ${p}코인으로 열기${p < card.price ? ' (30% 할인)' : ''}`;
  }

  function viewDetail(id) {
    const c = charById(id);
    if (!c) return notFound();
    const g = D.genreOf(c.genre);
    const fav = cs().fav.indexOf(c.id) >= 0;
    const work = c.work ? APP().workById(c.work) : null;
    const pct = collectionPct(c);
    const comments = (c.comments || []).concat(cs().comments[c.id] || []);
    return `<div class="chd">
      <a class="back-link" href="#/chat">${ic('back', 15)} 채팅 로비</a>
      <div class="chd-hero">
        <div class="chd-art"><img src="${portraitOf(c)}${APP().ASSET_V}" alt="${esc(c.name)}">
          <div class="chd-art-shade"></div>
          <span class="chd-badge">#${esc(g.name)}</span>
          ${c.voice ? `<span class="chd-badge voice">${ic('mic', 11)} 보이스톡</span>` : ''}
        </div>
        <div class="chd-info">
          <div class="chd-top">
            <h1>${esc(c.name)}</h1>
            <span class="chd-role">${esc(c.role)}</span>
          </div>
          <div class="chd-meta">대화 ${fmtNum(c.chats)} · 조회 ${fmtNum(c.views)} · ${stageOf(affOf(c.id))}</div>
          <p class="chd-quote">${esc(c.quote)}</p>
          <div class="chd-tags">${c.tags.map((t) => `<span>#${esc(t)}</span>`).join('')}</div>
          <div class="chd-btns">
            <button class="btn-pink" id="chdStart">${ic('chat', 15)} 대화 시작하기</button>
            <button class="btn-line ${fav ? 'on' : ''}" id="chdFav">${ic('star', 15)} ${fav ? '즐겨찾기 됨' : '즐겨찾기'}</button>
            <button class="btn-line" id="chdShare">${ic('share', 15)} 공유</button>
          </div>
        </div>
      </div>

      <div class="chd-grid">
        <div class="chd-main">
          ${work ? `<a class="ch-work" href="#/play/${work.id}">
            <img src="assets/v2/covers/${work.cover}.jpg${APP().ASSET_V}" alt="">
            <span class="cw-body">
              <span class="cw-kicker">원작 오디오툰 보러가기</span>
              <span class="cw-title">${esc(work.title)}</span>
              <span class="cw-sub">${esc(D.genreOf(work.genre).name)} · 전 ${work.episodes.length}화</span>
            </span>
            <span class="cw-go">${ic('play', 16)}</span>
          </a>` : ''}

          <div class="panel">
            <h3>${ic('sparkle', 16)} 성격 스탯</h3>
            ${statBars(c)}
            <p class="stat-note">대화를 이어가면 친밀도가 오르고, 친밀도에 따라 컬렉션이 열려요.</p>
          </div>

          <div class="panel">
            <h3>${ic('chat', 16)} 첫 메시지 미리보기 <span class="num">시나리오 ${c.sc.length}종</span></h3>
            <div class="sc-tabs" id="scTabs">
              ${c.sc.map((s, i) => `<button data-sc="${i}" class="${i === 0 ? 'on' : ''}">${esc(s.title)}</button>`).join('')}
            </div>
            <div class="sc-preview" id="scPreview">${scPreviewHTML(c, 0)}</div>
            <button class="btn-pink sc-start" id="scStart">이 시나리오로 시작</button>
          </div>

          <div class="panel">
            <h3>${ic('user', 16)} 댓글 <span class="num">${comments.length}</span></h3>
            <div class="cm-form">
              <input id="cmName" type="text" maxlength="12" placeholder="닉네임" value="${esc(APP().state.loggedIn ? APP().state.name : '')}">
              <input id="cmText" type="text" maxlength="120" placeholder="이 캐릭터와의 대화는 어땠나요?">
              <button class="btn-pink" id="cmSend">등록</button>
            </div>
            <div id="cmList">${commentsHTML(c)}</div>
          </div>
        </div>

        <aside class="chd-side">
          <div class="panel">
            <h3>${ic('image', 16)} 컬렉션 <span class="num">${pct}%</span></h3>
            <div class="col-progress"><i style="width:${pct}%"></i></div>
            <div class="col-cards">${collectionCardsHTML(c, true)}</div>
          </div>
          <div class="panel">
            <h3>${ic('heart', 16)} 관계</h3>
            <div class="rel-box">
              <div class="rel-stage">${esc(stageOf(affOf(c.id)))}</div>
              <div class="aff-bar"><i id="affBar" style="width:${affOf(c.id)}%"></i></div>
              <div class="rel-num">호감도 <b id="affNum">${affOf(c.id)}</b>%</div>
              <p>${esc(c.rel)}</p>
            </div>
          </div>
          <div class="panel ch-tip">
            <h3>${ic('info', 16)} 대화 팁</h3>
            <p>${esc(c.tone)} 말투로 이야기해요. 추천답변을 켜면 상황에 맞는 빠른 답장을 골라 보낼 수 있어요.</p>
          </div>
        </aside>
      </div>
      ${APP().footer ? APP().footer() : ''}
    </div>`;
  }
  function scPreviewHTML(c, i) {
    const s = c.sc[i] || c.sc[0];
    return `<div class="sc-box">
      <div class="sc-narr">${esc(s.intro[0].replace(/\*/g, ''))}</div>
      <div class="sc-say"><img src="${portraitOf(c)}${APP().ASSET_V}" alt=""><span>${esc(s.intro[1])}</span></div>
      <div class="sc-desc">${esc(s.desc)}</div>
    </div>`;
  }
  function commentsHTML(c) {
    const server = (APP().commentsOf() || {})[c.id] || [];
    const local = cs().comments[c.id] || [];
    const list = (server.length ? server : local).concat(c.comments || []);
    return list.map((x, i) => {
      const liked = x.id ? !!x.liked : !!cs().commentLikes[c.id + ':' + i];
      const base = x.id ? (x.l || 0) : (x.l || 0) + (liked ? 1 : 0);
      return `<div class="cm-row">
        <span class="cm-av">${esc((x.n || '?').slice(0, 1))}</span>
        <span class="cm-body"><b>${esc(x.n)}${x.mine ? ' <em class="cm-mine">나</em>' : ''}</b><span>${esc(x.t)}</span></span>
        <button class="cm-like ${liked ? 'on' : ''}" data-like="${i}" ${x.id ? `data-cid="${x.id}"` : ''}>${ic('heart', 13)} ${base}</button>
      </div>`;
    }).join('') || '<div class="empty-state">첫 댓글을 남겨 보세요.</div>';
  }
  function initDetail(id) {
    const c = charById(id);
    if (!c) return;
    let scIdx = 0;
    const startBtn = document.getElementById('chdStart');
    if (startBtn) startBtn.addEventListener('click', () => startSession(c, scIdx));
    const fav = document.getElementById('chdFav');
    if (fav) fav.addEventListener('click', () => {
      const s = cs();
      const on = s.fav.indexOf(c.id) >= 0;
      s.fav = on ? s.fav.filter((x) => x !== c.id) : s.fav.concat(c.id);
      save();
      fav.classList.toggle('on', !on);
      fav.innerHTML = `${ic('star', 15)} ${!on ? '즐겨찾기 됨' : '즐겨찾기'}`;
      toast(!on ? '즐겨찾기에 추가했어요' : '즐겨찾기를 해제했어요');
    });
    const sh = document.getElementById('chdShare');
    if (sh) sh.addEventListener('click', async () => {
      const url = location.href;
      try {
        if (navigator.share) { await navigator.share({ title: `${c.name} · 사운드하트 채팅`, text: c.quote, url }); return; }
        await navigator.clipboard.writeText(url); toast('링크를 복사했어요');
      } catch (e) { toast('주소창의 링크를 복사해 주세요'); }
    });
    const tabs = document.getElementById('scTabs');
    if (tabs) tabs.addEventListener('click', (e) => {
      const b = e.target.closest('[data-sc]'); if (!b) return;
      scIdx = Number(b.dataset.sc);
      Array.from(tabs.children).forEach((x) => x.classList.toggle('on', x === b));
      document.getElementById('scPreview').innerHTML = scPreviewHTML(c, scIdx);
    });
    const scSt = document.getElementById('scStart');
    if (scSt) scSt.addEventListener('click', () => startSession(c, scIdx));
    // collection unlock
    const wrap = document.querySelector('.col-cards');
    if (wrap) wrap.addEventListener('click', (e) => {
      const b = e.target.closest('[data-unlock]'); if (!b) return;
      unlockCard(c, Number(b.dataset.unlock), () => APP().render());
    });
    // comments
    const send = document.getElementById('cmSend');
    if (send) send.addEventListener('click', async () => {
      const nameEl = document.getElementById('cmName');
      const textEl = document.getElementById('cmText');
      const t = textEl.value.trim();
      if (!t) { toast('댓글 내용을 입력해 주세요'); textEl.focus(); return; }
      const name = (nameEl.value || '').trim() || (APP().state.loggedIn ? APP().state.name : '익명');
      send.disabled = true;
      try {
        if (window.SH_API && SH_API.online()) {
          const r = await SH_API.addComment(c.id, t, name.slice(0, 12));
          APP().setCharComments(c.id, r.comments || []);
        } else {
          const arr = cs().comments[c.id] || (cs().comments[c.id] = []);
          arr.unshift({ n: name.slice(0, 12), t: t.slice(0, 120), l: 0 });
          save();
        }
        textEl.value = '';
        document.getElementById('cmList').innerHTML = commentsHTML(c);
        bindCommentLikes(c);
        toast('댓글을 등록했어요');
      } catch (e) {
        toast(e.message || '댓글을 등록하지 못했어요');
      } finally { send.disabled = false; }
    });
    bindCommentLikes(c);
  }
  function bindCommentLikes(c) {
    const list = document.getElementById('cmList');
    if (!list || list.dataset.bound) return;
    list.dataset.bound = '1';
    list.addEventListener('click', async (e) => {
      const b = e.target.closest('[data-like]'); if (!b) return;
      const cid = b.dataset.cid;
      if (cid && window.SH_API && SH_API.online()) {
        b.disabled = true;
        try {
          const r = await SH_API.likeComment(cid);
          const map = APP().commentsOf() || {};
          const item = (map[c.id] || []).find((x) => x.id === cid);
          if (item) { item.liked = !!r.liked; item.l = r.likes; }
        } catch (err) { toast(err.message || '좋아요를 저장하지 못했어요'); }
        list.innerHTML = commentsHTML(c);
        return;
      }
      const key = c.id + ':' + b.dataset.like;
      const s = cs();
      s.commentLikes[key] = !s.commentLikes[key];
      save();
      list.innerHTML = commentsHTML(c);
    });
  }
  function unlockCard(c, i, done) {
    const card = c.cards[i];
    const s = cs();
    if (unlockedOf(c.id)[i]) { toast('이미 해금된 장면이에요'); return; }
    const aff = affOf(c.id);
    if (aff >= card.need) {
      s.unlocked[c.id] = Object.assign({}, s.unlocked[c.id], { [i]: true });
      save(); toast(`‘${card.t}’ 장면을 해금했어요`); done && done(); return;
    }
    // 코인 해금
    APP().openModal(`<button class="modal-close" data-close>${ic('close', 18)}</button>
      <h3>${esc(card.t)}</h3>
      <p>이 장면은 아직 잠겨 있어요. 대화로 호감도를 <b>${card.need}%</b>까지 올리면 무료로 열리고, 지금은 <b>${salePrice(c, card.price)}코인</b>으로 바로 열 수 있어요.${discountOf(c) < 1 ? ' 이번 주 30% 할인 중!' : ''}</p>
      <div class="unlock-row">
        <div>현재 호감도<div class="u-bal">${aff}%</div></div>
        <div class="u-price">${discountOf(c) < 1 ? `<s style="color:var(--dim);font-weight:400;margin-right:6px">${card.price}</s>` : ''}${salePrice(c, card.price)}코인</div>
      </div>
      <div class="modal-actions">
        <button class="btn-pink" id="colCoin">${salePrice(c, card.price)}코인으로 해금</button>
        <button class="btn-line" data-close>나중에</button>
      </div>`);
    const btn = document.getElementById('colCoin');
    if (btn) btn.addEventListener('click', async () => {
      btn.disabled = true;
      try {
        if (window.SH_API && SH_API.online()) {
          const r = await SH_API.spend(salePrice(c, card.price), 'collection', c.id + ':' + i);
          APP().applyCoins(r.coins);
        } else {
          if (!APP().state.loggedIn) { APP().closeModal(); toast('코인으로 해금하려면 로그인이 필요해요'); location.hash = '#/login'; return; }
          if (APP().state.coins < salePrice(c, card.price)) { toast('코인이 부족해요. 출석체크로 30코인을 받아보세요'); btn.disabled = false; return; }
          APP().state.coins -= salePrice(c, card.price);
        }
        const s2 = cs();
        s2.unlocked[c.id] = Object.assign({}, s2.unlocked[c.id], { [i]: true });
        save(); APP().closeModal();
        toast(`‘${card.t}’ 장면을 해금했어요`);
        done && done();
      } catch (e) {
        btn.disabled = false;
        toast(e.status === 402 ? '코인이 부족해요. 출석체크로 30코인을 받아보세요' : (e.message || '해금하지 못했어요'));
      }
    });
  }

  // ---------------- views: room ----------------
  let room = null; // { c, sess, el, typing, timers:[], auto:0 }
  function msgHTML(m, c, isLast) {
    if (m.r === 'u') return `<div class="msg u"><div class="bubble">${esc(m.t)}</div></div>`;
    return `<div class="msg c ${m.intro ? 'intro-msg' : ''}">
      <img class="msg-av" src="${portraitOf(c)}${APP().ASSET_V}" alt="">
      <div class="msg-body">
        ${m.n ? `<div class="vn-narr">${esc(String(m.n).replace(/\*/g, '').trim())}</div>` : ''}
        <div class="bubble">${esc(m.t)}</div>
        <div class="msg-tools">
          <button class="msg-say" data-say="${esc((m.t || '').slice(0, 300))}" title="음성으로 듣기">${ic('speaker', 13)}</button>
          ${isLast ? `<button class="msg-re" data-re title="이 답장 다시 생성">${ic('refresh', 11)} 다시 생성</button>` : ''}
        </div>
      </div>
    </div>`;
  }
  function sessionListHTML(c, sess) {
    return sessionsOf(c.id).map((x) => `<button class="rh-item ${x.id === sess.id ? 'on' : ''}" data-sess="${x.id}">
      <span class="rh-title">${esc(x.title)}</span>
      <span class="rh-meta">${timeAgo(x.ts)} · ${x.msgs.length}개</span>
    </button>`).join('');
  }
  function sessScenarioPick(c) {
    const used = sessionsOf(c.id).map((x) => x.scenario || 0);
    for (let i = 0; i < c.sc.length; i++) if (used.indexOf(i) < 0) return i;
    return (used[0] + 1) % c.sc.length;
  }
  function timeAgo(ts) {
    const d = Math.floor((Date.now() - ts) / 60000);
    if (d < 1) return '방금';
    if (d < 60) return d + '분 전';
    if (d < 1440) return Math.floor(d / 60) + '시간 전';
    return Math.floor(d / 1440) + '일 전';
  }
  function viewRoom(id) {
    const c = charById(id);
    if (!c) return notFound();
    const sess = activeSession(c);
    const pct = collectionPct(c);
    const s = cs().settings;
    const theme = c.theme || ({ fantasy: 'forest', romance: 'rain', thriller: 'night', drama: 'cafe', comic: 'cafe', healing: 'garden' }[c.genre] || 'night');
    return `<div class="room" data-theme-bg="${theme}">
      <div class="vn-bg"><img src="assets/v2/themes/${theme}.jpg${APP().ASSET_V}" alt=""></div>
      <aside class="room-hist" id="roomHist">
        <div class="rh-head"><b>대화 내역</b><button id="rhNew">${ic('plus', 13)} 새 대화</button></div>
        <div class="rh-list" id="rhList">${sessionListHTML(c, sess)}</div>
        <a class="rh-link" href="#/char/${c.id}">${ic('info', 14)} 캐릭터 정보 · 컬렉션</a>
      </aside>

      <section class="room-main">
        <div class="room-top">
          <button class="icon-btn rt-hist" id="roomHistBtn" aria-label="대화 내역">${ic('list', 18)}</button>
          <button class="icon-btn rt-back" id="roomBack" aria-label="뒤로">${ic('back', 19)}</button>
          <img class="rt-av" src="${portraitOf(c)}${APP().ASSET_V}" alt="">
          <div class="rt-name">${esc(c.name)}<span>${esc(c.role)}</span></div>
          <button class="rt-aff" id="rtAffBtn" title="호감도 · 관계 단계">
            <span class="lab"><span id="rtStage">${esc(stageOf(affOf(c.id)))}</span><b id="affNum">${affOf(c.id)}%</b></span>
            <span class="bar"><i id="affBar" style="width:${affOf(c.id)}%"></i></span>
          </button>
          <button class="icon-btn rt-info" id="roomPersona" aria-label="내 페르소나 · 기억 노트">${ic('user', 18)}</button>
          <button class="icon-btn rt-info" id="roomInfo" aria-label="캐릭터 정보">${ic('info', 19)}</button>
        </div>

        <div class="chat-scroll" id="chatScroll">
          <div class="chat-day">${sess.scenario != null ? esc(c.sc[sess.scenario].title) : '자유 대화'} · ${new Date(sess.ts).getMonth() + 1}월 ${new Date(sess.ts).getDate()}일</div>
          <div class="chat-intro-box">
            <span class="ci-kicker">${ic('pin', 12)} 도입 상황</span>
            <p>${esc(c.sc[sess.scenario || 0].desc)}</p>
          </div>
          ${sess.msgs.map((m, i) => msgHTML(m, c, i === sess.msgs.length - 1 && m.r === 'c')).join('')}
        </div>

        <div class="room-composer">
          <div class="chips chat-chips ${s.chips ? '' : 'off'}" id="chatChips"></div>
          <div class="composer-row">
            <textarea id="chatInput" rows="1" placeholder="${esc(c.name)}에게 말을 걸어 보세요…" maxlength="300"></textarea>
            <button class="send-btn" id="chatSend" aria-label="보내기">${ic('send', 19)}</button>
          </div>
          <div class="composer-note">
            <button class="cn-btn" id="cnPersona">${ic('user', 11)} 내 페르소나</button>
            <button class="cn-btn" id="cnNotes">${ic('book', 11)} 기억 노트${noteCount(c.id) ? ` <b>${noteCount(c.id)}</b>` : ''}</button>
            <span class="cn-tip">${esc((cs().persona.name || '당신'))} ↔ ${esc(c.name)}</span>
          </div>
          <div class="composer-tools">
            <button class="tool-tg ${s.voice ? 'on' : ''}" id="tgVoice">${ic('speaker', 14)} 보이스톡</button>
            <label class="tone-pick">톤
              <select id="toneSel">
                <option value="warm" ${s.tone === 'warm' ? 'selected' : ''}>다정하게</option>
                <option value="calm" ${s.tone === 'calm' ? 'selected' : ''}>차분하게</option>
                <option value="play" ${s.tone === 'play' ? 'selected' : ''}>장난스럽게</option>
                <option value="sleepy" ${s.tone === 'sleepy' ? 'selected' : ''}>나른하게</option>
              </select>
            </label>
            <button class="tool-tg ${s.chips ? 'on' : ''}" id="tgChips">${ic('chat', 14)} 추천답변</button>
            <button class="tool-tg ${s.auto ? 'on' : ''}" id="tgAuto">${ic('refresh', 14)} 자동대화</button>
          </div>
        </div>
      </section>

      <aside class="room-side" id="roomSide">
        <div class="rs-close" id="rsClose">${ic('close', 18)}</div>        <div class="rs-hero">
          <img src="${portraitOf(c)}${APP().ASSET_V}" alt="">
          <div class="rs-hero-shade"></div>
          <div class="rs-hero-copy"><b>${esc(c.name)}</b><span>${esc(c.role)}</span></div>
        </div>
        <div class="rs-body">
          <div class="rs-stage">${esc(stageOf(affOf(c.id)))}</div>
          <div class="rs-aff"><span>호감도</span><span class="aff-bar"><i id="affBar" style="width:${affOf(c.id)}%"></i></span><b id="affNum">${affOf(c.id)}</b></div>
          ${statBars(c)}
          <button class="rs-think" id="rsThinkBtn">
            <span class="ic">${ic('sparkle', 14)}</span>
            <span><b>속마음 엿보기</b><span id="rsThinkText">${esc(innerThought(c))}</span></span>
            <span class="tb">${esc(stageOf(affOf(c.id)))}</span>
          </button>
          <div class="rs-sec">
            <div class="rs-sec-head"><b>${ic('image', 14)} 시크릿 컬렉션</b><span>${pct}%</span></div>
            <div class="col-cards">${collectionCardsHTML(c, true)}</div>
          </div>
          <div class="rs-favrow">
            <button class="btn-line rs-fav ${cs().fav.indexOf(c.id) >= 0 ? 'on' : ''}" id="rsFav">${ic('star', 14)} ${cs().fav.indexOf(c.id) >= 0 ? '즐겨찾기 됨' : '즐겨찾기'}</button>
            <button class="btn-line rs-share" id="rsShare">${ic('share', 14)} 공유</button>
          </div>
        </div>
      </aside>
      <div class="room-side-bg" id="roomSideBg"></div>
    </div>`;
  }

  function initRoom(id) {
    const c = charById(id);
    if (!c) return;
    const sess = activeSession(c);
    const scroll = document.getElementById('chatScroll');
    const input = document.getElementById('chatInput');
    const s = cs().settings;
    room = { c, sess, typing: 0, timers: [], auto: 0, leave: false };
    scrollToBottom(false);
    setTimeout(() => { if (room) scrollToBottom(false); }, 220);
    setTimeout(() => { if (room) scrollToBottom(false); }, 700);
    renderChips();

    const sendBtn = document.getElementById('chatSend');
    sendBtn.addEventListener('click', () => sendCurrent());
    input.addEventListener('input', () => { input.style.height = 'auto'; input.style.height = Math.min(120, input.scrollHeight) + 'px'; });
    input.addEventListener('keydown', (e) => {
      if (e.isComposing || e.keyCode === 229) return;
      if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendCurrent(); }
    });

    document.getElementById('roomBack').addEventListener('click', () => { location.hash = '#/char/' + c.id; });
    document.getElementById('rhNew').addEventListener('click', () => {
      const list = sessionsOf(c.id);
      const sess = newSession(c, sessScenarioPick(c));
      list.unshift(sess);
      if (list.length > 12) list.length = 12;
      cs().active[c.id] = sess.id;
      save();
      APP().render();
      toast('새 대화를 시작했어요');
    });
    const rh = document.getElementById('rhList');
    rh.addEventListener('click', (e) => {
      const b = e.target.closest('[data-sess]'); if (!b) return;
      cs().active[c.id] = b.dataset.sess; save();
      APP().render();
    });

    // toggles
    const tgVoice = document.getElementById('tgVoice');
    tgVoice.addEventListener('click', () => {
      s.voice = !s.voice; save();
      tgVoice.classList.toggle('on', s.voice);
      toast(s.voice ? '보이스톡을 켰어요. 새 대사부터 음성으로 읽어 드려요' : '보이스톡을 껐어요');
      if (s.voice) speakLast();
    });
    document.getElementById('tgChips').addEventListener('click', (e) => {
      s.chips = !s.chips; save();
      e.currentTarget.classList.toggle('on', s.chips);
      document.getElementById('chatChips').classList.toggle('off', !s.chips);
      if (s.chips) renderChips();
    });
    document.getElementById('tgAuto').addEventListener('click', (e) => {
      s.auto = !s.auto; save();
      e.currentTarget.classList.toggle('on', s.auto);
      toast(s.auto ? '자동대화를 켰어요. 추천답변으로 대화를 이어 갈게요' : '자동대화를 껐어요');
      if (s.auto) scheduleAuto();
    });
    document.getElementById('toneSel').addEventListener('change', (e) => {
      s.tone = e.target.value; save();
      toast('대화 톤을 바꿨어요 · ' + e.target.selectedOptions[0].textContent);
    });

    document.getElementById('roomInfo').addEventListener('click', openRoomSide);
    document.getElementById('rsClose').addEventListener('click', closeRoomSide);
    document.getElementById('roomSideBg').addEventListener('click', () => { closeRoomSide(); closeRoomHist(); });
    const histBtn = document.getElementById('roomHistBtn');
    if (histBtn) histBtn.addEventListener('click', () => {
      const h = document.getElementById('roomHist');
      const on = !h.classList.contains('open');
      h.classList.toggle('open', on);
      document.getElementById('roomSideBg').classList.toggle('open', on);
    });

    const fav = document.getElementById('rsFav');
    fav.addEventListener('click', () => {
      const st = cs();
      const on = st.fav.indexOf(c.id) >= 0;
      st.fav = on ? st.fav.filter((x) => x !== c.id) : st.fav.concat(c.id);
      save();
      fav.classList.toggle('on', !on);
      fav.innerHTML = `${ic('star', 14)} ${!on ? '즐겨찾기 됨' : '즐겨찾기'}`;
      toast(!on ? '즐겨찾기에 추가했어요' : '즐겨찾기를 해제했어요');
    });
    document.getElementById('rsShare').addEventListener('click', async () => {
      try {
        if (navigator.share) { await navigator.share({ title: `${c.name} · 사운드하트 채팅`, text: c.quote, url: location.href }); return; }
        await navigator.clipboard.writeText(location.href); toast('링크를 복사했어요');
      } catch (e) { toast('주소창의 링크를 복사해 주세요'); }
    });

    document.getElementById('roomPersona').addEventListener('click', () => openPersonaModal(c));
    document.getElementById('cnPersona').addEventListener('click', () => openPersonaModal(c));
    document.getElementById('cnNotes').addEventListener('click', () => openNotesModal(c));
    const think = document.getElementById('rsThinkBtn');
    if (think) think.addEventListener('click', () => {
      const t = document.getElementById('rsThinkText');
      if (t) { t.textContent = innerThought(c); t.style.opacity = '.5'; setTimeout(() => { t.style.opacity = '1'; }, 260); }
    });
    scroll.addEventListener('click', (e) => {
      const re = e.target.closest('[data-re]');
      if (re) { rerollLast(); return; }
      const b = e.target.closest('[data-say]'); if (!b) return;
      speakText(b.dataset.say);
      b.classList.add('ring');
      setTimeout(() => b.classList.remove('ring'), 900);
    });
    // 컬렉션 카드 해금 (우측 패널)
    const side = document.getElementById('roomSide');
    side.addEventListener('click', (e) => {
      const b = e.target.closest('[data-unlock]'); if (!b) return;
      unlockCard(c, Number(b.dataset.unlock), () => APP().render());
    });
    if (s.auto) scheduleAuto();
  }
  function scrollToBottom(smooth = true) {
    const el = document.getElementById('chatScroll');
    if (!el) return;
    el.scrollTo({ top: el.scrollHeight, behavior: smooth ? 'smooth' : 'auto' });
  }
  function openRoomSide() {
    const side = document.getElementById('roomSide');
    const bg = document.getElementById('roomSideBg');
    if (side) side.classList.add('open');
    if (bg) bg.classList.add('open');
  }
  function closeRoomSide() {
    const side = document.getElementById('roomSide');
    const bg = document.getElementById('roomSideBg');
    if (side) side.classList.remove('open');
    if (bg) bg.classList.remove('open');
  }
  function closeRoomHist() {
    const h = document.getElementById('roomHist');
    if (h) h.classList.remove('open');
  }
  function renderChips() {
    if (!room) return;
    const box = document.getElementById('chatChips');
    if (!box) return;
    if (!cs().settings.chips) { box.innerHTML = ''; return; }
    const lastC = [...room.sess.msgs].reverse().find((m) => m.r === 'c');
    const intent = room.lastIntent || (lastC ? intentOf(lastC.t) : 'greet');
    const chips = (room.chips && room.chips.length) ? room.chips : chipsFor(room.c, intent);
    box.innerHTML = chips.map((t) => `<button class="chip-btn" data-chip="${esc(t)}">${esc(t)}</button>`).join('');
    box.querySelectorAll('[data-chip]').forEach((b) => b.addEventListener('click', () => {
      sendText(b.dataset.chip);
    }));
  }
  function noteCount(cid) {
    const n = cs().notes[cid];
    return n ? String(n).split('\n').filter((x) => x.trim()).length : 0;
  }
  function openPersonaModal(c) {
    const p = cs().persona;
    APP().openModal(`<button class="modal-close" data-close>${ic('close', 18)}</button>
      <h3>${ic('user', 18)} 내 페르소나</h3>
      <p class="cc-sub">대화에서 ‘나’를 어떻게 불러 줄지 정해요. 저장하면 ${esc(c ? c.name : '캐릭터')}가 매 턴 기억합니다.</p>
      <div class="cc-form">
        <div class="field"><label>내 이름 · 호칭</label><input id="psName" maxlength="16" placeholder="예: 지우" value="${esc(p.name || '')}"></div>
        <div class="field"><label>내 역할 · 캐릭터와의 관계</label><input id="psRole" maxlength="60" placeholder="예: 오래된 단골 손님, 같은 회사 후배" value="${esc(p.role || '')}"></div>
      </div>
      <div class="modal-actions">
        <button class="btn-pink" id="psSave">저장하기</button>
        <button class="btn-line" data-close>취소</button>
      </div>`);
    const btn = document.getElementById('psSave');
    if (btn) btn.addEventListener('click', () => {
      cs().persona.name = (document.getElementById('psName').value || '').trim().slice(0, 16);
      cs().persona.role = (document.getElementById('psRole').value || '').trim().slice(0, 60);
      save(); APP().closeModal();
      const tip = document.querySelector('.cn-tip, .rt-persona');
      if (tip) tip.textContent = `${cs().persona.name || '당신'} ↔ ${c ? c.name : '캐릭터'}`;
      toast('내 페르소나를 저장했어요. 다음 대화부터 반영됩니다');
    });
  }
  function openNotesModal(c) {
    const cur = cs().notes[c.id] || '';
    APP().openModal(`<button class="modal-close" data-close>${ic('close', 18)}</button>
      <h3>${ic('book', 18)} 기억 노트</h3>
      <p class="cc-sub">${esc(c.name)}가 꼭 기억해야 할 설정·사건을 적어 두세요. 매 턴 프롬프트에 함께 전달됩니다.<br>
      <span style="color:var(--dim);font-size:11px">예: 나는 매주 금요일에 이 정원에 온다 / 지난주에 함께 별 이름을 지었다</span></p>
      <div class="cc-form">
        <div class="field"><label>기억 노트</label><textarea id="ntBody" maxlength="600" rows="5" placeholder="한 줄에 하나씩 적으면 좋아요">${esc(cur)}</textarea></div>
      </div>
      <div class="modal-actions">
        <button class="btn-pink" id="ntSave">저장하기</button>
        <button class="btn-line" data-close>취소</button>
      </div>`);
    const btn = document.getElementById('ntSave');
    if (btn) btn.addEventListener('click', () => {
      const v = (document.getElementById('ntBody').value || '').trim().slice(0, 600);
      if (v) cs().notes[c.id] = v; else delete cs().notes[c.id];
      save(); APP().closeModal();
      const b = document.getElementById('cnNotes');
      if (b) b.innerHTML = `${ic('book', 11)} 기억 노트${noteCount(c.id) ? ` <b>${noteCount(c.id)}</b>` : ''}`;
      toast(v ? '기억 노트를 저장했어요' : '기억 노트를 비웠어요');
    });
  }
  function requestReply(c, sess, text, sc, localReply) {
    if (!window.SH_API || !SH_API.online()) return localReply();
    const history = sess.msgs.slice(-12).map((x) => ({ r: x.r, n: x.n || '', t: x.t }));
    return SH_API.chatSend({
      text,
      char: {
        id: c.id, name: c.name, role: c.role, genre: c.genre, rel: c.rel, tone: c.tone,
        quote: c.quote, prompt: c.prompt || '', custom: !!c.custom,
      },
      scenario: { title: sc.title || '자유 대화', desc: sc.desc || '' },
      tone: cs().settings.tone,
      persona: cs().persona,
      memory: cs().notes[c.id] || '',
      affinity: affOf(c.id),
      session: { id: sess.id, title: sess.title, scenario: sess.scenario || 0, beat: sess.beat || 0, done: !!sess.done, msgs: history },
    }).then((r) => {
      if (r && r.reply && r.reply.t) {
        if (r.chips && r.chips.length) room.chips = r.chips.slice(0, 3);
        return { n: r.reply.n || '', t: r.reply.t };
      }
      return localReply();
    }).catch(() => localReply());
  }
  function rerollLast() {
    if (!room) return;
    const msgs = room.sess.msgs;
    let ci = msgs.length - 1;
    while (ci >= 0 && msgs[ci].r !== 'c') ci--;
    if (ci < 0) { toast('다시 만들 대사가 없어요'); return; }
    let ui = ci - 1;
    while (ui >= 0 && msgs[ui].r !== 'u') ui--;
    if (ui < 0) { toast('다시 만들 대사가 없어요'); return; }
    const text = msgs[ui].t;
    msgs.splice(ci, 1);
    save();
    const scroll = document.getElementById('chatScroll');
    if (scroll) {
      const nodes = scroll.querySelectorAll('.msg.c:not(.typing)');
      const last = nodes[nodes.length - 1];
      if (last) last.remove();
    }
    const sc = room.c.sc[room.sess.scenario || 0] || {};
    room.chips = null;
    toast('답장을 다시 만들고 있어요');
    typingThen(requestReply(room.c, room.sess, text, sc, () => pickFrom(room.c, intentOf(text))));
  }

  function sendCurrent() {
    const input = document.getElementById('chatInput');
    if (!input) return;
    const t = input.value.trim();
    if (!t) { input.focus(); return; }
    input.value = '';
    input.style.height = 'auto';
    sendText(t);
  }
  function appendMsg(m, isLast) {
    const scroll = document.getElementById('chatScroll');
    if (!scroll || !room) return;
    const div = document.createElement('div');
    div.innerHTML = msgHTML(m, room.c, !!isLast);
    const node = div.firstElementChild;
    scroll.appendChild(node);
    return node;
  }
  function sendText(text, fromAuto) {
    if (!room) return;
    const { c, sess } = room;
    if (room.leave) return;
    const m = { r: 'u', t: text, ts: Date.now() };
    sess.msgs.push(m);
    if (sess.msgs.length > 90) sess.msgs.splice(0, sess.msgs.length - 90);
    save();
    appendMsg(m);
    if (!fromAuto) room.auto = 0;
    scrollToBottom();
    addAffinity(c, 4 + (text.length > 24 ? 2 : 0));
    updateAffUI();
    // 다음 답장
    const beats = (c.sc[sess.scenario || 0] || c.sc[0] || {}).beats || [];
    const intent = intentOf(text);
    let reply;
    const emotional = ['sad', 'love', 'happy', 'thanks'].indexOf(intent) >= 0;
    room.chips = null;
    if (!sess.done && sess.beat < beats.length && !emotional) {
      const b = beats[sess.beat];
      reply = { n: b[0], t: b[1] };
      sess.beat += 1;
      if (sess.beat >= beats.length) {
        sess.done = true;
        addAffinity(c, 10);
        toast('시나리오를 마쳤어요 · 호감도 +10');
      }
      save();
      typingThen(reply);
      return;
    }
    room.lastIntent = intent;
    const sc = c.sc[sess.scenario || 0] || c.sc[0] || {};
    const localReply = () => pickFrom(c, intent);
    save();
    typingThen(requestReply(c, sess, text, sc, localReply));
  }
  function typingThen(reply) {
    if (!room) return;
    const scroll = document.getElementById('chatScroll');
    const typing = document.createElement('div');
    typing.className = 'msg c typing';
    typing.innerHTML = `<img class="msg-av" src="${portraitOf(room.c)}${APP().ASSET_V}" alt=""><div class="msg-body"><div class="bubble"><span></span><span></span><span></span></div></div>`;
    scroll.appendChild(typing);
    scrollToBottom();
    const finish = (r) => {
      if (!r) { typing.remove(); renderChips(); return; }
      typing.remove();
      if (!room || room.leave) return;
      const m = { r: 'c', n: r.n || '', t: r.t, ts: Date.now() };
      room.sess.msgs.push(m);
      save();
      const prevRe = scroll.querySelectorAll('.msg-re');
      prevRe.forEach((x) => x.remove());
      appendMsg(m, true);
      scrollToBottom();
      if (cs().settings.voice) speakText(r.t);
      renderChips();
      updateAffUI();
      scheduleAuto();
    };
    if (reply && typeof reply.then === 'function') {
      reply.then(finish).catch(() => { typing.remove(); });
      return;
    }
    const delay = Math.min(900, reply.t.length * 14);
    const t = setTimeout(() => finish(reply), delay);
    room.timers.push(t);
  }
  function scheduleAuto() {
    if (!room || room.leave) return;
    if (!cs().settings.auto) return;
    if (room.auto >= 12) { toast('자동대화를 잠시 멈췄어요. 계속하려면 다시 눌러 주세요'); cs().settings.auto = false; save(); return; }
    const chips = chipsFor(room.c, room.lastIntent || 'default');
    if (!chips.length) return;
    const pick = chips[room.auto % chips.length];
    const t = setTimeout(() => {
      if (!room || room.leave || !cs().settings.auto) return;
      room.auto += 1;
      sendText(pick, true);
    }, 2600);
    room.timers.push(t);
  }
  function updateAffUI() {
    if (!room) return;
    const c = room.c;
    const a = affOf(c.id);
    const bar = document.getElementById('affBar');
    const num = document.getElementById('affNum');
    if (bar) bar.style.width = a + '%';
    if (num) num.textContent = a;
    const pct = collectionPct(c);
    const col = document.querySelector('.rt-col span');
    if (col) col.textContent = `컬렉션 ${pct}%`;
    const cb = document.querySelector('.rt-col-bar i');
    if (cb) cb.style.width = pct + '%';
    const stage = document.querySelector('.rs-stage');
    if (stage) stage.textContent = stageOf(a);
    const rtStage = document.getElementById('rtStage');
    if (rtStage) rtStage.textContent = stageOf(a);
    const tb = document.querySelector('.rs-think .tb');
    if (tb) tb.textContent = stageOf(a);
  }
  function emotionTone(t) {
    const s = String(t || '');
    if (/(힘들|슬퍼|슬프|미안|울|외로|아파|걱정|불안)/.test(s)) return 'sad';
    if (/(사랑|좋아해|설레|보고\s*싶|두근)/.test(s)) return 'love';
    if (/(ㅋㅋ|히히|장난|웃기|신나|재밌)/.test(s)) return 'play';
    if (/(자요|잘\s*자|밤|꿈|조용)/.test(s) && s.length < 60) return 'sleepy';
    return cs().settings.tone;
  }
  function speakText(t) {
    // 지문은 소리 내지 않는다 — 대사만, 문장부호로 끊어 호흡을 준다(서버가 문장별로 처리)
    const clean = String(t || '')
      .replace(/\*[^*]*\*/g, ' ')
      .replace(/\([^)]{0,40}\)/g, ' ')
      .replace(/[“”"]/g, '')
      .replace(/\s+/g, ' ')
      .trim();
    if (!clean) return;
    const tone = emotionTone(clean);
    const rate = { warm: 0.97, calm: 0.9, play: 1.05, sleepy: 0.85, sad: 0.88, love: 0.93 }[tone] || 0.97;
    try { AUD().speak(clean, rate, { voice: voiceOf(room ? room.c : null), tone }); } catch (e) {}
  }
  // 캐릭터별 목소리(서버 신경망 음성). 나만의 캐릭터는 만들 때 고른 목소리를 쓴다.
  const CHAR_VOICES = {
    seoha: 'ko-KR-SunHiNeural', haru: 'ko-KR-InJoonNeural', doyun: 'ko-KR-InJoonNeural',
    arin: 'ko-KR-SunHiNeural', taeyo: 'ko-KR-HyunsuMultilingualNeural', eunchae: 'ko-KR-SunHiNeural',
    iseul: 'ko-KR-SunHiNeural', mido: 'ko-KR-SunHiNeural', reo: 'ko-KR-HyunsuMultilingualNeural',
    moa: 'ko-KR-SunHiNeural', seojin: 'ko-KR-InJoonNeural', haram: 'ko-KR-InJoonNeural',
    sion: 'ko-KR-HyunsuMultilingualNeural', jun: 'ko-KR-InJoonNeural',
  };
  function voiceOf(c) {
    if (!c) return 'ko-KR-SunHiNeural';
    if (c.voiceId) return c.voiceId;
    return CHAR_VOICES[c.id] || 'ko-KR-SunHiNeural';
  }
  function speakLast() {
    if (!room) return;
    const last = [...room.sess.msgs].reverse().find((m) => m.r === 'c');
    if (last) speakText(last.t);
  }
  function destroyRoom() {
    if (lobbyTimer) { clearInterval(lobbyTimer); lobbyTimer = null; }
    if (liveTimer) { clearTimeout(liveTimer); liveTimer = null; }
    if (room) {
      room.leave = true;
      room.timers.forEach((t) => clearTimeout(t));
      room = null;
    }
    try { AUD().cancelSpeech(); } catch (e) {}
    closeRoomSide();
    closeRoomHist();
  }

  // ---------------- views: collection ----------------
  function viewCollection() {
    const chars = allChars();
    const total = chars.length * 3;
    const open = chars.reduce((a, c) => a + Object.keys(unlockedOf(c.id)).length, 0);
    const pct = Math.round((open / total) * 100);
    return `<div class="chd">
      <a class="back-link" href="#/chat">${ic('back', 15)} 채팅 로비</a>
      <div class="page-head"><div class="crumb">홈 › 채팅 › 컬렉션</div><h1>시크릿 컬렉션</h1>
        <p>대화로 호감도를 쌓으면 캐릭터의 일러스트 장면이 하나씩 열립니다. 지금까지 ${open} / ${total}장을 모았어요.</p></div>
      <div class="col-total"><span>전체 진행도</span><div class="col-progress"><i style="width:${pct}%"></i></div><b>${pct}%</b></div>
      ${chars.map((c) => {
        const un = Object.keys(unlockedOf(c.id)).length;
        return `<section class="col-char" data-char="${c.id}">
          <div class="col-char-head">
            <img src="${portraitOf(c)}${APP().ASSET_V}" alt="">
            <div><b>${esc(c.name)}</b><span>${esc(c.role)}</span></div>
            <em>${un}/3 해금</em>
            <a class="more-link" href="#/char/${c.id}">캐릭터 보기 ${icon('next', 12)}</a>
          </div>
          <div class="col-cards wide">${collectionCardsHTML(c, false)}</div>
        </section>`;
      }).join('')}
      ${APP().footer ? APP().footer() : ''}
    </div>`;
  }
  function initCollection() {
    document.querySelectorAll('.col-cards').forEach((wrap) => {
      wrap.addEventListener('click', (e) => {
        const b = e.target.closest('[data-unlock]'); if (!b) return;
        const host = b.closest('.col-char');
        const id = widOfChar(host);
        const c = charById(id);
        if (c) unlockCard(c, Number(b.dataset.unlock), () => APP().render());
      });
    });
  }
  function widOfChar(host) {
    if (!host) return '';
    return host.dataset.char || '';
  }

  // ---------------- create character ----------------
  function openCreate() {
    const themes = D.THEMES;
    const arts = [
      ['rainy-bookshop', '빗소리 서점'], ['star-gardener', '별빛 정원'], ['dawn-radio', '새벽 라디오'],
      ['moonlit-library', '달빛 도서관'], ['umbrella-promise', '우산 골목'], ['room-by-the-sea', '바닷가 방'],
      ['cat-afternoon', '고양이 오후'], ['first-snow', '첫눈 거리'], ['galaxy-train', '은하수 기차'],
      ['herb-witch', '약초 가게'], ['city-dawn-walk', '새벽 산책'], ['campfire-stories', '모닥불'],
    ];
    APP().openModal(`<button class="modal-close" data-close>${ic('close', 18)}</button>
      <h3>${ic('sparkle', 18)} 내 캐릭터 만들기</h3>
      <p class="cc-sub">이름·성격·말투·첫 상황을 정하면 바로 대화를 시작할 수 있어요. 만든 캐릭터는 DB에 저장되어 다시 열어도 남습니다.</p>
      <div class="cc-form">
        <div class="cc-row">
          <div class="field"><label>캐릭터 이름</label><input id="ccName" maxlength="10" placeholder="예: 하늘"></div>
          <div class="field"><label>장르</label>
            <select id="ccGenre">${D.GENRES.filter((g) => g.id !== 'all').map((g) => `<option value="${g.id}">${g.icon} ${g.name}</option>`).join('')}</select>
          </div>
        </div>
        <div class="field"><label>한 줄 소개</label><input id="ccQuote" maxlength="60" placeholder="예: 밤에만 문을 여는 작은 서점의 주인"></div>
        <div class="field"><label>나와의 관계</label><input id="ccRel" maxlength="30" placeholder="예: 매일 마주치는 옥상 이웃"></div>
        <div class="cc-row">
          <div class="field"><label>성격</label><input id="ccPrompt" maxlength="200" placeholder="예: 말수가 적고 관찰이 세밀함"></div>
          <div class="field"><label>말투</label><input id="ccTone" maxlength="40" placeholder="예: 낮게, 천천히, 다정하게"></div>
        </div>
        <div class="field"><label>첫 상황(도입부)</label><textarea id="ccIntro" maxlength="160" rows="2" placeholder="예: 비 오는 밤, 서점 불을 끄려는데 문이 열린다."></textarea></div>
        <div class="field"><label>첫 인사말</label><input id="ccGreet" maxlength="80" placeholder="예: 또 왔네요. 오늘은 바람이 좋아요."></div>
        <div class="field"><label>대표 일러스트</label>
          <div class="cc-arts" id="ccArts">
            ${arts.map(([id, nm], i) => `<button type="button" class="cc-art ${i === 0 ? 'on' : ''}" data-art="${id}">
              <img src="assets/v2/covers/${id}.jpg" alt=""><span>${nm}</span></button>`).join('')}
          </div>
        </div>
        <div class="cc-row">
          <div class="field"><label>목소리</label>
            <select id="ccVoice">
              <option value="ko-KR-SunHiNeural">다정한 여성 (SunHi)</option>
              <option value="ko-KR-InJoonNeural">차분한 남성 (InJoon)</option>
              <option value="ko-KR-HyunsuMultilingualNeural">낮고 깊은 남성 (Hyunsu)</option>
            </select>
          </div>
          <div class="field"><label>&nbsp;</label>
            <button type="button" class="btn-line" id="ccVoiceTry">${ic('speaker', 13)} 목소리 미리듣기</button>
          </div>
        </div>
      </div>
      <div class="modal-actions">
        <button class="btn-pink" id="ccSave">캐릭터 만들고 대화하기</button>
        <button class="btn-line" data-close>취소</button>
      </div>`);
    const voiceSel = document.getElementById('ccVoice');
    let pickedArt = arts[0][0];
    document.getElementById('ccArts').addEventListener('click', (e) => {
      const b = e.target.closest('[data-art]'); if (!b) return;
      pickedArt = b.dataset.art;
      document.querySelectorAll('.cc-art').forEach((x) => x.classList.toggle('on', x === b));
    });
    const tryBtn = document.getElementById('ccVoiceTry');
    if (tryBtn) tryBtn.addEventListener('click', () => {
      const greet = (document.getElementById('ccGreet').value || '').trim() || '또 왔네요. 오늘은 바람이 좋아요.';
      try { AUD().speak(greet, .95, { voice: voiceSel.value, tone: 'warm' }); } catch (e) {}
    });
    document.getElementById('ccSave').addEventListener('click', () => {
      const name = (document.getElementById('ccName').value || '').trim();
      if (!name) { toast('캐릭터 이름을 입력해 주세요'); document.getElementById('ccName').focus(); return; }
      const rel = (document.getElementById('ccRel').value || '').trim();
      const greet = (document.getElementById('ccGreet').value || '').trim();
      const theme = ({ romance: 'rain', fantasy: 'forest', thriller: 'night', drama: 'cafe', comic: 'cafe', healing: 'garden' })[document.getElementById('ccGenre').value] || 'rain';
      const themeName = (D.THEMES.find((t) => t.id === theme) || {}).name || '조용한 곳';
      const item = {
        id: 'my' + Date.now().toString(36), name: name.slice(0, 10),
        rel: rel.slice(0, 30) || '나만의 캐릭터', role: rel.slice(0, 30) || '나만의 캐릭터',
        greeting: greet.slice(0, 80) || '안녕하세요. 오늘은 어떤 하루였어요?',
        quote: (document.getElementById('ccQuote').value || '').trim().slice(0, 60) || greet.slice(0, 60) || '나만의 캐릭터',
        prompt: (document.getElementById('ccPrompt').value || '').trim().slice(0, 200),
        tone: (document.getElementById('ccTone').value || '').trim().slice(0, 40) || '내가 정한 대로',
        intro: (document.getElementById('ccIntro').value || '').trim().slice(0, 160),
        genre: document.getElementById('ccGenre').value, theme, themeName,
        voiceId: voiceSel.value, art: pickedArt,
        tags: ['나만의', themeName], createdAt: Date.now(),
      };
      const st = cs();
      st.custom.unshift(item);
      save();
      APP().closeModal();
      toast(`‘${item.name}’ 캐릭터를 만들었어요`);
      startSession(customAsChar(item), 0);
    });
  }

  // ---------------- home / work hooks ----------------
  function homeSection() {
    const picks = ['doyun', 'seoha', 'mido', 'eunchae', 'jun'].map(charById).filter(Boolean);
    return `<section class="section">
      <div class="section-head">
        <div><h2 class="section-title"><span class="dot"></span>인기 AI 캐릭터와 대화하기 <span class="count">NEW</span></h2>
        <p class="section-sub">지문과 대사로 이어지는 건전한 상황극 · 보이스톡 지원</p></div>
        <a class="more-link" href="#/chat">채팅 로비 ${icon('next', 13)}</a>
      </div>
      <div class="ch-home-rail">
        ${picks.map((c) => `<a class="ch-home-card" href="#/char/${c.id}">
          <img src="${portraitOf(c)}${APP().ASSET_V}" alt="${esc(c.name)}" loading="lazy">
          <div class="chc-shade"></div>
          <span class="chc-voice">${ic('mic', 10)} 보이스톡</span>
          <div class="chc-copy"><b>${esc(c.name)}</b><span>${esc(c.role)}</span><em>“${esc(c.quote)}”</em></div>
        </a>`).join('')}
      </div>
    </section>`;
  }
  function workButton(w) {
    const id = D.WORK_CHAT[w.id];
    const c = id ? charById(id) : null;
    if (!c) return '';
    return `<a class="btn-chat-play" href="#/char/${c.id}">
      <span class="bcp-ic">${ic('chat', 16)}</span>
      <span class="bcp-body"><b>이 캐릭터와 대화하기</b><span>${esc(c.name)} · ${esc(c.role)}</span></span>
      <span class="bcp-go">${ic('next', 14)}</span>
    </a>`;
  }
  function notFound() {
    return `<div class="empty-state" style="padding:90px 10px"><div class="emoji">💬</div><p>캐릭터를 찾을 수 없어요.</p><a class="btn-pink" href="#/chat" style="display:inline-flex;margin-top:14px">채팅 로비로</a></div>`;
  }

  window.SH_CHAT = {
    viewLobby, initLobby, viewDetail, initDetail, viewRoom, initRoom,
    viewCollection, initCollection, homeSection, workButton, openCreate,
    destroy: destroyRoom, charForWork: (w) => charById(D.WORK_CHAT[w.id]),
  };
})();
