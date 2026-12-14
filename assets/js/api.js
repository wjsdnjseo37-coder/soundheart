/* 사운드하트 — 서버 연결 계층
 *
 * 같은 출처의 /api 와 이야기합니다. 정적 호스팅(GitHub Pages)처럼 서버가 없는 곳에서는
 * 조용히 예전 방식(브라우저 저장 + 내장 대사 엔진)으로 내려갑니다.
 */
window.SH_API = (() => {
  'use strict';
  const state = { mode: 'offline', user: null, applying: false };
  let saveTimer = null;
  let pending = null;
  let meHandler = null;
  let readyHandler = null;
  let saveSeq = 0;

  function online() { return state.mode !== 'offline'; }
  function loggedIn() { return state.mode === 'user'; }

  async function call(path, opts) {
    opts = opts || {};
    const init = {
      method: opts.method || 'GET',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json' },
      cache: 'no-store',
    };
    if (opts.body !== undefined) init.body = JSON.stringify(opts.body);
    const r = await fetch(path, init);
    let data = null;
    try { data = await r.json(); } catch (e) { data = null; }
    if (!r.ok) {
      const err = new Error((data && (data.error || data.detail)) || ('요청 실패 (' + r.status + ')'));
      err.status = r.status;
      err.data = data;
      throw err;
    }
    return data;
  }

  function apply(me) {
    state.user = me && me.user ? me.user : null;
    state.mode = me && me.loggedIn ? 'user' : 'anon';
    if (me && me.loggedIn && meHandler) {
      state.applying = true;
      try { meHandler(me); } finally { state.applying = false; }
    }
    return me;
  }

  async function boot() {
    let me = null;
    try {
      me = await call('/api/me');
      apply(me);
    } catch (e) {
      state.mode = 'offline';
      me = null;
    }
    if (readyHandler) { try { readyHandler(me); } catch (e) {} }
    return me;
  }

  /** 로그인 없이 쓰던 사람이 처음으로 저장이 필요한 일(좋아요·출석·대화)을 할 때 게스트 계정을 만듭니다. */
  async function ensure() {
    if (!online()) return null;
    if (loggedIn()) return state.user;
    const me = await call('/api/auth/guest', { method: 'POST', body: { name: '게스트' } });
    return apply(me);
  }

  async function refresh() {
    if (!online()) return null;
    const me = await call('/api/me');
    if (me && me.loggedIn) apply(me);
    return me;
  }

  function slim(shState) {
    const chat = shState.chat || {};
    const out = {
      name: shState.name, avatar: shState.avatar,
      likes: shState.likes || [], follows: shState.follows || [],
      shortsLikes: shState.shortsLikes || [], unlocks: shState.unlocks || {},
      chat: {
        settings: chat.settings || {}, fav: chat.fav || [],
        affinity: chat.affinity || {}, unlocked: chat.unlocked || {},
        persona: chat.persona || {}, notes: chat.notes || {},
        custom: (chat.custom || []).slice(0, 30),
      },
    };
    return out;
  }

  /** 상태를 서버에 저장합니다(0.8초 모아서 한 번). 로그인 전에는 브라우저에만 저장됩니다. */
  function save(shState) {
    if (!online() || !loggedIn() || state.applying) return;
    pending = slim(shState);
    clearTimeout(saveTimer);
    saveTimer = setTimeout(flush, 800);
  }

  async function flush() {
    if (!pending) return;
    const body = pending;
    pending = null;
    const seq = ++saveSeq;
    try {
      await call('/api/state', { method: 'PUT', body });
    } catch (e) {
      if (seq === saveSeq) pending = body; // 다음 저장 때 다시 시도
    }
  }

  async function login(email, password) { return apply(await call('/api/auth/login', { method: 'POST', body: { email, password } })); }
  async function register(email, password, name) { return apply(await call('/api/auth/register', { method: 'POST', body: { email, password, name } })); }
  async function demo(name) { return apply(await call('/api/auth/demo', { method: 'POST', body: { name: name || '' } })); }
  async function logout() {
    try { await call('/api/auth/logout', { method: 'POST' }); } catch (e) {}
    state.mode = 'anon'; state.user = null;
  }

  async function attendance() {
    await ensure();
    return call('/api/attendance', { method: 'POST' });
  }
  async function redeemCoupon(code) { await ensure(); return call('/api/coupons/redeem', { method: 'POST', body: { code } }); }
  async function claimGift(id) { await ensure(); return call('/api/gifts/' + encodeURIComponent(id) + '/claim', { method: 'POST' }); }
  async function joinEvent(id) { await ensure(); return call('/api/events/' + encodeURIComponent(id) + '/join', { method: 'POST' }); }
  async function spend(amount, kind, ref) {
    await ensure();
    return call('/api/spend', { method: 'POST', body: { amount, kind, ref } });
  }
  async function chatSend(payload) { await ensure(); return call('/api/chat/send', { method: 'POST', body: payload }); }
  async function chatLive(limit) { return call('/api/chat/live?limit=' + (limit || 12)); }
  async function chatRanking() { if (!online()) return null; try { return await call('/api/chat/ranking'); } catch (e) { return null; } }
  async function newSession(body) { if (!online()) return null; try { await ensure(); return call('/api/chat/sessions', { method: 'POST', body }); } catch (e) { return null; } }
  async function addReview(workId, stars, body) { await ensure(); return call('/api/works/' + encodeURIComponent(workId) + '/reviews', { method: 'POST', body: { stars, body } }); }
  async function delReview(id) { await ensure(); return call('/api/reviews/' + encodeURIComponent(id), { method: 'DELETE' }); }
  async function addComment(charId, body, name) { await ensure(); return call('/api/chars/' + encodeURIComponent(charId) + '/comments', { method: 'POST', body: { body, name } }); }
  async function likeComment(id) { await ensure(); return call('/api/comments/' + encodeURIComponent(id) + '/like', { method: 'POST' }); }
  async function works() { try { return (await call('/api/worklist')).works; } catch (e) { return null; } }
  async function publishWork(body) { await ensure(); return call('/api/works', { method: 'POST', body }); }
  async function listWorks() { if (!online()) return []; try { return (await call('/api/works')).works || []; } catch (e) { return []; } }

  // 19+ 성인인증 — 세션(쿠키)과 DB에 남고, 생년월일은 서버가 검증합니다.
  async function adultStatus() { if (!online()) return null; try { return await call('/api/adult/status'); } catch (e) { return null; } }
  async function adultVerify(birth, agree) {
    await ensure();
    return call('/api/adult/verify', { method: 'POST', body: { birth, agree: !!agree, terms: !!agree } });
  }
  async function adultRevoke() { if (!online()) return null; return call('/api/adult/revoke', { method: 'POST' }); }
  async function uploadMedia(workId, payload) { await ensure(); return call('/api/works/' + encodeURIComponent(workId) + '/media', { method: 'POST', body: payload }); }
  async function adultWorks() { if (!online()) return null; try { return await call('/api/adult/works'); } catch (e) { return null; } }

  return {
    boot, ensure, refresh, save, flush, login, register, demo, logout,
    attendance, redeemCoupon, claimGift, joinEvent, spend, chatSend, chatLive, chatRanking, newSession,
    addReview, delReview, addComment, likeComment, publishWork, listWorks,
    adultStatus, adultVerify, adultRevoke, adultWorks, uploadMedia,
    get mode() { return state.mode; },
    get user() { return state.user; },
    online, loggedIn,
    set onMe(fn) { meHandler = fn; },
    get onMe() { return meHandler; },
    set onReady(fn) { readyHandler = fn; },
  };
})();
