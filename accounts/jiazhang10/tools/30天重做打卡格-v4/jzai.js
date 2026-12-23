/* 错题重做打卡格 · jzai.js
   用途：平台 AI 的一层薄封装。
   四条规矩：① 同一个输入只调一次（本地缓存）；② 只在人点了按钮时调，不自动跑；
   ③ 每天自己设软上限，别把平台的 100 次刷光；④ 失败不重试，直接回落文案。
   不接收自由提问：调用方给的 prompt 全是按模板拼的固定句式。 */
(function () {
  'use strict';

  var MODEL = 'DeepSeek-V4.1-Flash-1017';
  var CKEY = 'jz10-ai-cache', QKEY = 'jz10-ai-quota';
  var DAY_CAP = 12, CACHE_MAX = 60, TIMEOUT = 40000;

  var dead = false, model = null;

  function pad(n) { return n < 10 ? '0' + n : '' + n; }
  function today() { var d = new Date(); return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function rd(k, def) { try { var v = JSON.parse(localStorage.getItem(k) || 'null'); return v == null ? def : v; } catch (e) { return def; } }
  function wr(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }

  /* ---------- 缓存 ---------- */

  function cacheGet(k) {
    var a = rd(CKEY, []);
    if (!a || !a.length) return '';
    for (var i = a.length - 1; i >= 0; i--) if (a[i] && a[i].k === k) return a[i].v || '';
    return '';
  }
  function cachePut(k, v) {
    var a = rd(CKEY, []);
    if (!Array.isArray(a)) a = [];
    a = a.filter(function (x) { return x && x.k !== k; });
    a.push({ k: k, v: v, at: Date.now() });
    if (a.length > CACHE_MAX) a = a.slice(a.length - CACHE_MAX);
    wr(CKEY, a);
  }

  /* ---------- 次数 ---------- */

  function quota() {
    var q = rd(QKEY, null);
    if (!q || q.d !== today()) { q = { d: today(), n: 0 }; wr(QKEY, q); }
    return q;
  }
  function left() {
    var q = quota();
    return Math.max(0, DAY_CAP - (Number(q.n) || 0));
  }

  /* ---------- 模型 ---------- */

  function ai() { try { return (window.xhs && window.xhs.AI) || null; } catch (e) { return null; } }
  function getModel() {
    if (model) return model;
    var a = ai();
    if (!a || typeof a.createModel !== 'function') return null;
    try { model = a.createModel(MODEL); } catch (e) { model = null; }
    return model;
  }
  function codeOf(err) {
    if (!err) return '';
    return String(err.errCode || err.code || err.errorCode || err.error_code || '');
  }
  function pickText(res) {
    try {
      var c = res && res.choices && res.choices[0], m = c && c.message;
      if (m && typeof m.content === 'string') return m.content.trim();
      if (m && m.content && m.content.length) {
        var out = '';
        for (var i = 0; i < m.content.length; i++) if (m.content[i] && typeof m.content[i].text === 'string') out += m.content[i].text;
        return out.trim();
      }
      if (res && typeof res.text === 'string') return res.text.trim();
    } catch (e) {}
    return '';
  }
  function withTimeout(p, ms) {
    return new Promise(function (resolve, reject) {
      var done = false;
      var t = setTimeout(function () {
        if (done) return; done = true;
        reject({ code: 'AI_TIMEOUT' });
      }, ms);
      p.then(function (v) { if (done) return; done = true; clearTimeout(t); resolve(v); },
             function (e) { if (done) return; done = true; clearTimeout(t); reject(e); });
    });
  }

  /* ---------- 对外 ---------- */

  function ask(o) {
    o = o || {};
    return new Promise(function (resolve, reject) {
      var key = o.key || ('h' + (o.system || '').length + '-' + (o.user || '').length);
      if (!o.fresh) {
        var hit = cacheGet(key);
        if (hit) return resolve({ text: hit, cached: true });
      }
      if (dead) return reject({ code: 'AI_NA' });
      var m = getModel();
      if (!m) { dead = true; return reject({ code: 'AI_NA' }); }
      if (left() <= 0) return reject({ code: 'LOCAL_CAP' });

      var q = quota(); q.n = (Number(q.n) || 0) + 1; wr(QKEY, q);

      var msgs = [];
      if (o.system) msgs.push({ role: 'system', content: String(o.system) });
      msgs.push({ role: 'user', content: String(o.user || '') });

      var req;
      try {
        req = m.generateText({
          messages: msgs,
          max_output_tokens: Math.max(32, Math.min(2048, o.max || 400)),
          temperature: typeof o.temperature === 'number' ? o.temperature : 0.7
        });
      } catch (e) {
        return reject({ code: codeOf(e) || 'AI_FAIL', err: e });
      }

      withTimeout(Promise.resolve(req), o.timeout || TIMEOUT).then(function (res) {
        var txt = pickText(res);
        if (!txt) return reject({ code: 'AI_EMPTY' });
        cachePut(key, txt);
        resolve({ text: txt, cached: false });
      }, function (err) {
        var code = codeOf(err);
        if (code === 'AI_NOT_ALLOWED' || code === 'AI_NOT_ALLOW') dead = true;
        reject({ code: code || 'AI_FAIL', err: err });
      });
    });
  }

  window.JZAI = {
    ask: ask,
    left: left,
    cap: DAY_CAP,
    used: function () { return Number(quota().n) || 0; },
    available: function () { return !dead && !!getModel(); }
  };
})();