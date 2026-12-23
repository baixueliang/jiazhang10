/* 错题重做打卡格 · jzplus.js（4.0 功能层）
   管四件事：错因四选（算错/看错题/没懂/没做完）、复做队列、本周小结、换手机进度码，外加一个回访提示条。
   AI 只在一个地方按规则调用（本周小结换个说法），不接自由提问，不自动跑。 */
(function () {
  'use strict';

  function J() { return window.JZ || {}; }
  function $(id) { return document.getElementById(id); }
  function ce(t, c, x) { var d = document.createElement(t); if (c) d.className = c; if (x != null) d.textContent = x; return d; }
  function md(d) { return (d.getMonth() + 1) + '.' + d.getDate(); }

  var ERRS = [
    { k: 'calc',  n: '算错',   d: '思路对，数算错了' },
    { k: 'read',  n: '看错题', d: '条件看漏或看反' },
    { k: 'dunno', n: '没懂',   d: '这一步本来就不会' },
    { k: 'unfin', n: '没做完', d: '会，写一半停了' }
  ];
  var ECOLOR = { calc: '#B0593C', read: '#C08A3E', dunno: '#5E6E8C', unfin: '#7E8A66' };
  function errOf(k) { for (var i = 0; i < ERRS.length; i++) if (ERRS[i].k === k) return ERRS[i]; return null; }

  var rqFilter = 'all';

  function cells() { return (J().getCells && J().getCells()) || []; }
  function bk() { return J().book ? J().book() : null; }
  function isDateBook() { var b = bk(); return !!(b && J().isDate && J().isDate(b) && b.start); }

  /* ---------- 抽屉：错因四选 ---------- */

  function showErrs(i) {
    var wrap = $('ecWrap'), box = $('ecs');
    if (!wrap || !box) return;
    var c = cells()[i], cur = c && c.e;
    box.innerHTML = '';
    ERRS.forEach(function (e) {
      var b = ce('button', 'ec' + (cur === e.k ? ' on' : ''), e.n);
      b.type = 'button';
      b.appendChild(ce('small', '', e.d));
      b.addEventListener('click', function () {
        wrap.hidden = true;
        if (J().setStatus) J().setStatus('again', e.k);
      });
      box.appendChild(b);
    });
    wrap.hidden = false;
    var h = $('sheetHint');
    if (h) h.textContent = '选一个，选完就记下';
    try { wrap.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); } catch (e) {}
  }

  /* ---------- 格子上的标记：错因点 + 又错次数 ---------- */

  function decorate() {
    var g = $('grid'); if (!g) return;
    var cs = cells(), list = g.querySelectorAll('.cell[data-i]');
    for (var i = 0; i < list.length; i++) {
      var cell = list[i], idx = +cell.getAttribute('data-i'), c = cs[idx];
      if (!c || !c.s) continue;
      if (c.s === 'again' && c.e) {
        var dot = cell.querySelector('.edot');
        if (!dot) { dot = ce('i', 'edot'); cell.appendChild(dot); }
        dot.style.background = ECOLOR[c.e] || '#B0593C';
      }
      if (c.n >= 2) {
        var tag = cell.querySelector('.en');
        if (!tag) { tag = ce('span', 'en'); cell.appendChild(tag); }
        tag.textContent = '×' + c.n;
      }
    }
  }

  /* ---------- 复做队列 ---------- */

  function queue() {
    var cs = cells(), out = [];
    for (var i = 0; i < cs.length; i++) { var c = cs[i]; if (c && c.s === 'again') out.push({ i: i, c: c }); }
    out.sort(function (a, b) {
      var ta = a.c.t || '', tb = b.c.t || '';
      if (ta && tb && ta !== tb) return ta < tb ? -1 : 1;
      return a.i - b.i;
    });
    return out;
  }

  function posLabel(i) {
    var b = bk();
    if (isDateBook()) {
      var d = J().addDays(J().parseYmd(b.start), i);
      return (d.getMonth() + 1) + '.' + d.getDate();
    }
    return '第' + (i + 1) + '格';
  }

  function renderRedo() {
    var box = $('redoCard'); if (!box) return;
    var q = queue();
    box.innerHTML = '';

    var head = ce('div', 'rqh');
    head.appendChild(ce('b', '', q.length ? ('还压着 ' + q.length + ' 道') : '没有压着的题'));
    var lk = ce('button', 'lk', '本周小结 ›');
    lk.type = 'button';
    lk.addEventListener('click', openWeek);
    head.appendChild(lk);
    box.appendChild(head);

    if (!q.length) {
      box.appendChild(ce('div', 'rqe', cells().some(function (c) { return c && c.s; })
        ? '这本里没有压着的题了。点日历上任意一格，还能补记。'
        : '先点日历上今天那一格，记第一道。又错的题会自己排到这里。'));
      return;
    }

    /* 按错因筛 */
    var cnt = {};
    q.forEach(function (x) { if (x.c.e) cnt[x.c.e] = (cnt[x.c.e] || 0) + 1; });
    var fr = ce('div', 'rqf');
    [['all', '全部', q.length]].concat(ERRS.map(function (e) { return [e.k, e.n, cnt[e.k] || 0]; }))
      .forEach(function (row) {
        if (row[0] !== 'all' && !row[2]) return;
        var b = ce('button', (rqFilter === row[0] ? 'on' : ''), row[1]);
        b.type = 'button';
        var u = ce('u', '', String(row[2]));
        b.appendChild(u);
        b.addEventListener('click', function () { rqFilter = row[0]; renderRedo(); });
        fr.appendChild(b);
      });
    box.appendChild(fr);

    var list = q.filter(function (x) { return rqFilter === 'all' || x.c.e === rqFilter; });
    if (!list.length) {
      box.appendChild(ce('div', 'rqe', '这一类现在没有压着的题。'));
    }
    list.slice(0, 6).forEach(function (it) {
      var row = ce('div', 'rqi');
      row.appendChild(ce('div', 'dd', posLabel(it.i)));
      var m = ce('div', 'mm');
      var e = errOf(it.c.e);
      var m1 = ce('div', 'm1', e ? e.n : '还没选错因');
      if (e && it.c.n >= 2) m1.appendChild(ce('span', 'tg', '第 ' + it.c.n + ' 次'));
      m.appendChild(m1);
      m.appendChild(ce('div', 'm2', e ? e.d : '点进去补一个，下次好对'));
      row.appendChild(m);
      row.appendChild(ce('div', 'gg', '去记 ›'));
      row.addEventListener('click', function () { if (J().openSheet) J().openSheet(it.i); });
      box.appendChild(row);
    });

    if (list.length > 6) box.appendChild(ce('div', 'rqm', '还有 ' + (list.length - 6) + ' 道，先做上面这几道。'));
    if (q.length) box.appendChild(ce('div', 'rqm', '做对了就点那条，记成「做对了」它自己就移出去。'));
  }

  /* ---------- 最近七天 ---------- */

  function window7() {
    var b = new Date(); b.setHours(0, 0, 0, 0);
    var a = new Date(b.getTime()); a.setDate(a.getDate() - 6);
    return { a: a, b: b };
  }

  function stats() {
    var cs = cells(), w = window7(), b = bk(), dated = isDateBook();
    var s = { n: 0, ok: 0, again: 0, none: 0, e: {} };
    for (var i = 0; i < cs.length; i++) {
      var c = cs[i]; if (!c || !c.s) continue;
      var d = null;
      if (c.t) d = J().parseYmd(c.t);
      else if (dated) d = J().addDays(J().parseYmd(b.start), i);
      if (d) { d.setHours(0, 0, 0, 0); if (d < w.a || d > w.b) continue; }
      s.n++;
      if (c.s === 'ok') s.ok++;
      else if (c.s === 'again') { s.again++; if (c.e) s.e[c.e] = (s.e[c.e] || 0) + 1; }
      else s.none++;
    }
    s.q = queue().length;
    return s;
  }

  function weekText(s) {
    var b = bk(), w = window7(), L = [];
    L.push('最近七天（' + md(w.a) + '–' + md(w.b) + '）' + (b && b.name ? '「' + b.name + '」' : '') + (s.n ? ('动了 ' + s.n + ' 格。') : '一格没动。'));
    if (s.n) L.push('做对放下 ' + s.ok + ' 道，又错 ' + s.again + ' 道' + (s.none ? ('，没轮到 ' + s.none + ' 道') : '') + '。');
    var k;
    var ks = [];
    for (k in s.e) ks.push([k, s.e[k]]);
    ks.sort(function (a, b) { return b[1] - a[1]; });
    if (ks.length) {
      var tip = ks.slice(0, 2).map(function (x) { return '「' + errOf(x[0]).n + '」' + x[1] + ' 道'; }).join('、');
      L.push('错在哪：' + tip + (ks.length > 2 ? '，还有别的' : '') + '。');
    }
    var worst = null;
    queue().forEach(function (x) { if (x.c.n >= 2 && (!worst || x.c.n > worst.c.n)) worst = x; });
    if (worst) L.push('最该盯的是 ' + posLabel(worst.i) + '，已经又错 ' + worst.c.n + ' 次。');
    if (s.q) L.push('现在还有 ' + s.q + ' 道压着，今晚挑一道重做就够。');
    else if (s.n) L.push('没有压着的题了，这本可以歇两天。');
    return L.join('\n');
  }

  /* ---------- AI：把上面那段换个说法（规则调用，不接提问） ---------- */

  function quotaLine() {
    if (!window.JZAI) return '这个版本的客户端没有 AI，先用上面这段。';
    var l = window.JZAI.left();
    if (l <= 0) return '今天的 AI 次数用完了，明天再来。';
    return 'AI 今天还能用 ' + l + ' 次。';
  }
  function aiErrMsg(code) {
    if (code === 'AI_NOT_ALLOWED' || code === 'AI_NA') return '这个工具还没开通 AI，先用上面那段。';
    if (code === 'AI_QUOTA_EXCEEDED') return '平台今天的次数用完了，明天再来。';
    if (code === 'AI_CONTENT_BLOCKED') return '这段内容被审核挡了，先用上面那段。';
    if (code === 'LOCAL_CAP') return '今天自己设的 ' + (window.JZAI ? window.JZAI.cap : 12) + ' 次已经用完，先用上面那段。';
    if (code === 'AI_TIMEOUT') return 'AI 半天没回，先用上面那段。';
    return 'AI 这次没接上，先用上面那段。';
  }

  function parseTwo(t) {
    var out = { w: '', one: '' };
    String(t || '').split(/[\n\r]+/).forEach(function (ln) {
      ln = ln.replace(/^[\s\-•·*]+/, '').trim();
      if (/^周报\s*[:：]/.test(ln)) out.w = ln.replace(/^周报\s*[:：]\s*/, '').trim();
      else if (/^一句\s*[:：]/.test(ln)) out.one = ln.replace(/^一句\s*[:：]\s*/, '').trim();
    });
    if (!out.w) out.w = String(t || '').replace(/\s+/g, '').slice(0, 120);
    return out;
  }

  function weekAi() {
    var s = stats(), base = weekText(s);
    var btn = $('weekAiBtn'), out = $('weekAi'), meta = $('weekMeta');
    if (!btn || !out) return;
    if (!window.JZAI) { if (meta) meta.textContent = quotaLine(); return; }
    btn.disabled = true; btn.textContent = '正在写…';
    var sys = '你在帮一个小学家长整理错题本记录。只做改写：不评价孩子，不打分，不诊断，不提学习建议，不说教，不提问。短句，像邻居说话。';
    var usr = '把下面这份记录改写成两句，数字必须照抄，不许新增任何数据：\n' + base +
      '\n格式：第一行以「周报：」开头，不超过 70 字；第二行以「一句：」开头，不超过 28 字，只写这周还能做的一件小事。不要感叹号，不要问号。';
    var key = 'wk|' + J().ymd(window7().a) + '|' + s.n + '.' + s.ok + '.' + s.again + '.' + s.q + '|' + JSON.stringify(s.e);
    window.JZAI.ask({ key: key, system: sys, user: usr, max: 400, temperature: 0.6 }).then(function (r) {
      var two = parseTwo(r.text);
      out.hidden = false;
      out.textContent = '周报：' + two.w + (two.one ? ('\n一句：' + two.one) : '');
      if (meta) meta.textContent = r.cached ? '这段上次就写好了，没再花次数。' : quotaLine();
    }, function (err) {
      out.hidden = true;
      out.textContent = '';
      if (meta) meta.textContent = aiErrMsg(err && err.code);
    }).then(function () {
      btn.disabled = false; btn.textContent = '换个说法';
    });
  }

  /* ---------- 本周小结抽屉 ---------- */

  function openWeek() {
    var m = $('weekMask'); if (!m) return;
    var s = stats();
    var t = $('weekText'); if (t) t.textContent = weekText(s);
    var ai = $('weekAi'); if (ai) { ai.hidden = true; ai.textContent = ''; }
    var meta = $('weekMeta'); if (meta) meta.textContent = quotaLine();
    m.classList.add('on');
  }

  function copyText(t, cb) {
    var ok = false;
    try {
      var ta = document.createElement('textarea');
      ta.value = t;
      ta.style.position = 'fixed'; ta.style.left = '-9999px'; ta.style.top = '0';
      document.body.appendChild(ta);
      ta.focus(); ta.select();
      ok = document.execCommand('copy');
      document.body.removeChild(ta);
    } catch (e) { ok = false; }
    if (!ok && navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(t).then(function () { cb && cb(true); }, function () { cb && cb(false); });
      return;
    }
    cb && cb(ok);
  }

  /* ---------- 换手机：进度码 ---------- */

  function migCode() {
    if (!J().buildArchive) return '';
    var arc = J().buildArchive();
    if (!arc) return '';
    try {
      return 'JZ1-' + btoa(unescape(encodeURIComponent(JSON.stringify(arc))));
    } catch (e) { return ''; }
  }

  function migRead(v) {
    var code = String(v || '').replace(/\s+/g, '');
    if (!code) return { ok: false, msg: '先把另一台手机的码粘进来' };
    if (code.indexOf('JZ1-') !== 0) return { ok: false, msg: '这串码不对，开头应该是 JZ1-' };
    var o;
    try {
      o = JSON.parse(decodeURIComponent(escape(atob(code.slice(4)))));
    } catch (e) { return { ok: false, msg: '这串码读不出来，可能少了几位' }; }
    if (!o || !o.books || !o.books.length) return { ok: false, msg: '这串码里没有记录' };
    var ok = J().applyArchive ? J().applyArchive(o) : false;
    if (ok) { try { J().renderAll(); J().save(); } catch (e) {} }
    return { ok: !!ok, msg: ok ? '读进去了 · 照片要重新拍' : '读进去失败' };
  }

  /* ---------- 回访提示条 ---------- */

  var bar = null;
  function showBar(msg, go) {
    if (!bar) { bar = ce('div', 'backbar'); bar.id = 'backBar'; document.body.appendChild(bar); }
    bar.innerHTML = '';
    var bb = ce('div', 'bb');
    bb.appendChild(ce('span', '', msg));
    var b = ce('button', '', '去看看'); b.type = 'button';
    b.addEventListener('click', function () { bar.classList.remove('on'); go(); });
    var x = ce('button', 'x', '×'); x.type = 'button';
    x.addEventListener('click', function () { bar.classList.remove('on'); });
    bb.appendChild(b); bb.appendChild(x);
    bar.appendChild(bb);
    setTimeout(function () { bar.classList.add('on'); }, 60);
  }

  function boot() {
    var d = J().data; if (!d) return;
    var today = J().ymd(new Date()), last = d.lastOpen || '';
    if (last === today) return;
    d.lastOpen = today;
    try { localStorage.setItem(J().KEY || 'jz10-v4', JSON.stringify(d)); } catch (e) {}
    var q = queue();
    if (!last || !q.length) return;
    var gap = J().dayDiff(J().parseYmd(last), new Date());
    if (gap < 3) return;
    setTimeout(function () {
      showBar('上次来是 ' + md(J().parseYmd(last)) + ' · 还压着 ' + q.length + ' 道，先挑一道', function () {
        var q2 = queue();
        if (q2.length && J().openSheet) J().openSheet(q2[0].i);
        else window.scrollTo({ top: 0, behavior: 'smooth' });
      });
    }, 3200);
  }

  /* ---------- 启动 ---------- */

  function init() {
    var rq = $('redoCard'); if (rq) rq.hidden = false;
    renderRedo();

    var wc = $('weekClose');
    if (wc) wc.addEventListener('click', function () { $('weekMask').classList.remove('on'); });

    var wcp = $('weekCopy');
    if (wcp) wcp.addEventListener('click', function () {
      var t = ($('weekText') ? $('weekText').textContent : '');
      var ai = $('weekAi');
      if (ai && !ai.hidden && ai.textContent) t += '\n' + ai.textContent;
      copyText(t, function (ok) { if (J().toast) J().toast(ok ? '复制好了，粘到记事本里' : '这台手机不让复制，长按选中也行'); });
    });

    var wab = $('weekAiBtn');
    if (wab) wab.addEventListener('click', weekAi);

    var mg = $('migBtn');
    if (mg) mg.addEventListener('click', function () {
      var m = $('migMask'); if (!m) return;
      $('migTa').value = '';
      m.classList.add('on');
    });
    var mgc = $('migClose');
    if (mgc) mgc.addEventListener('click', function () { $('migMask').classList.remove('on'); });

    var mgo = $('migOut');
    if (mgo) mgo.addEventListener('click', function () {
      var code = migCode();
      if (!code) { if (J().toast) J().toast('这台手机上没有可搬的记录'); return; }
      var ta = $('migTa');
      ta.value = code;
      try { ta.scrollTop = 0; } catch (e) {}
      copyText(code, function (ok) {
        if (J().toast) J().toast(ok ? '码复制好了，粘到另一台手机' : '长按这串码全选复制');
      });
    });

    var mgi = $('migIn');
    if (mgi) mgi.addEventListener('click', function () {
      var r = migRead($('migTa').value);
      if (J().toast) J().toast(r.msg);
      if (r.ok) $('migMask').classList.remove('on');
    });

    boot();
  }

  window.JZPLUS = {
    showErrs: showErrs,
    afterRender: function () { decorate(); renderRedo(); },
    boot: boot
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();