/* 陪读工具箱 · app.js
   纯静态、不联网、数据只在本机 localStorage（pdtb-v1）
*/
(function () {
  'use strict';

  /* ---------- 内核能力检测（先于渲染执行） ---------- */

  /* Chrome 61 不支持 Flexbox 的 gap：不能靠 @supports 语法判断，
     实际造一个纵向 Flex 容器测量高度，不支持时给 html 加 .no-flex-gap，
     由样式表里的 margin 兜底接管取距。 */
  function supportsFlexGap() {
    var box = document.createElement('div');
    box.style.position = 'absolute';
    box.style.visibility = 'hidden';
    box.style.display = 'flex';
    box.style.flexDirection = 'column';
    box.style.rowGap = '1px';
    box.appendChild(document.createElement('div'));
    box.appendChild(document.createElement('div'));
    document.body.appendChild(box);
    var supported = box.scrollHeight === 1;
    box.parentNode.removeChild(box);
    return supported;
  }

  try {
    if (!supportsFlexGap()) {
      document.documentElement.className += ' no-flex-gap';
    }
  } catch (e) {}

  var KEY = 'pdtb-v1';
  var view = document.getElementById('view');
  var toastEl = document.getElementById('toast');
  var mask = document.getElementById('mask');
  var sheet = document.getElementById('sheet');

  /* ---------- 数据 ---------- */

  var ROLES = {
    A: {
      name: '门口监工', short: '监工', icon: 'r-door', art: './assets/role-a.png',
      line: '你不在他书桌旁，就在离他一步远的地方。',
      portrait: '他写作业的时候，你多半站着。嘴上说“我不看”，眼睛一直跟着笔尖走。你手机拿在手里，屏幕亮着，但其实一条消息都没看进去。',
      cost: '他在你面前会写，你一走就停。他学会的不是“该动了”，是“被看着才能动”。',
      act: '今晚试着把“你写吧”换成一句有边界的话：“八点四十我来收。”然后真的走开，到点再回来。那四十分钟归他。'
    },
    B: {
      name: '后勤部长', short: '部长', icon: 'r-basket', art: './assets/role-b.png',
      line: '你不碰他的题，但你清楚冰箱里有什么。',
      portrait: '你不太坐他旁边讲题，可你知道他几点会饿、要不要加件衣服、台灯够不够亮。你的战场在厨房、在阳台、在他背后那张桌子上。',
      cost: '他学会用“我饿了”“我累了”“我喝口水”换时间。你不知道他到底会不会，只知道他今天吃了什么。',
      act: '今晚他再喊饿，先问一句：“卡在第几题？”听他说完，再去切水果。'
    },
    C: {
      name: '消防员', short: '消防', icon: 'r-bucket', art: './assets/role-c.png',
      line: '平时你不在场，直到事情炸了。',
      portrait: '你很少进他的房间，直到老师电话来了、卷子要签字、十点了还没写完。你一出现，事情确实解决了——你出手快，也狠得下心。',
      cost: '他学会“不炸就没人管”。那些安安静静的晚上，他其实是空的。',
      act: '今晚什么都别问，就在他旁边坐十分钟。让他给你讲一道今天最简单的题，你只听，不评价。'
    },
    D: {
      name: '同桌', short: '同桌', icon: 'r-chair', art: './assets/role-d.png',
      line: '你是真坐下来的人，一道一道过。',
      portrait: '你会搬个凳子坐他旁边，一道一道看。他绕不过的弯，你替他绕；他讲不清的地方，你先讲一遍。你们家晚上是有“共同作业”的。',
      cost: '他一卡就抬头看你。你不在场的那张卷子，还是那张卷子。',
      act: '今晚他卡住，先别讲。只问一句：“你卡在哪一步？”然后等十五秒，等不到再开口。'
    }
  };

  // 12 题：每题三选，分别指向不同角色
  var QS = [
    { q: '晚上八点，孩子第三次说“我马上写”。这时候你在干嘛？', o: [
      { k: 'A', t: '站在旁边，心里数着这是第几次' },
      { k: 'B', t: '在厨房，想着要不要先给他弄点吃的' },
      { k: 'D', t: '已经坐下了，翻着他那本还没动的作业' }
    ]},
    { q: '老师发消息说“孩子今天上课走神”。你回的第一句是？', o: [
      { k: 'A', t: '“他上课具体在干嘛？”' },
      { k: 'B', t: '“是不是昨晚没睡好？”' },
      { k: 'C', t: '“知道了老师，我今晚说他。”' }
    ]},
    { q: '孩子考了 78 分，进门把卷子放桌上。你先看哪儿？', o: [
      { k: 'A', t: '错的那几道，是怎么错的' },
      { k: 'B', t: '他脸色，先让他吃饭' },
      { k: 'D', t: '把卷子摊开，跟他一起过一遍' }
    ]},
    { q: '他在书桌前坐了二十分钟，一个字没写。你？', o: [
      { k: 'A', t: '走过去问：“你在干嘛？”' },
      { k: 'B', t: '端盘水果进去，什么也没说' },
      { k: 'D', t: '坐下问：“卡哪道了？”' }
    ]},
    { q: '作业到十点还没完。你怎么办？', o: [
      { k: 'A', t: '继续坐着，陪到写完为止' },
      { k: 'B', t: '“先睡吧，明早再说。”' },
      { k: 'C', t: '“早干嘛去了？”' }
    ]},
    { q: '他说“老师没留这项”，但你在群里看到留了。你？', o: [
      { k: 'A', t: '把群里的消息翻出来给他看' },
      { k: 'C', t: '“你敢跟我撒谎？”' },
      { k: 'D', t: '“那你自己明天跟老师解释。”' }
    ]},
    { q: '家长会回来，今天听到的那些话，你先跟谁说？', o: [
      { k: 'A', t: '直接跟孩子说，一条一条对' },
      { k: 'B', t: '先跟伴侣说，商量怎么开口' },
      { k: 'C', t: '谁也不说，自己憋着' }
    ]},
    { q: '他写错一道你觉得“闭着眼都不该错”的题。你？', o: [
      { k: 'A', t: '“这也能错？”' },
      { k: 'C', t: '拿橡皮擦掉，让他重写一遍' },
      { k: 'D', t: '“你刚才是怎么想的？”' }
    ]},
    { q: '周末他玩了两小时手机。你？', o: [
      { k: 'A', t: '“作业写完了吗？”' },
      { k: 'B', t: '“再玩会儿，等下吃水果。”' },
      { k: 'C', t: '不说话，脸色沉下来' }
    ]},
    { q: '你发现自己刚才吼了他。之后你？', o: [
      { k: 'A', t: '当没发生，继续催作业' },
      { k: 'B', t: '给他做点好吃的，算是补偿' },
      { k: 'D', t: '“刚才我声音大了，对不起。”' }
    ]},
    { q: '他问你一道你也不会的题。你？', o: [
      { k: 'A', t: '“自己想，别一不会就问。”' },
      { k: 'C', t: '“这题超纲了，不用管。”' },
      { k: 'D', t: '一起查，查完你俩都懂了' }
    ]},
    { q: '你希望他长大后，记得家里的晚上是什么样？', o: [
      { k: 'A', t: '我在旁边坐着，一直坐着' },
      { k: 'B', t: '桌上总有吃的，灯是暖的' },
      { k: 'D', t: '我们一起搞定过一道很难的题' }
    ]}
  ];

  // 16 种组合
  var COMBO = {
    AA: '两条视线，他找不到一处不被看的地方。他会变得特别会“演”——演在写、演认真。',
    AB: '一个逼一个哄。他很快学会看谁在场：你在就写，你不在就喊饿。',
    AC: '一个盯日常，一个只管收场。他学会报喜不报忧——反正中间那段没人问。',
    AD: '一个站着，一个坐着。他写作业时背后有眼睛、旁边有手，唯独没有自己的空间。',
    BA: '吃的先到，眼睛后到。顺序不同，效果一样：他知道自己一直被盯着。',
    BB: '家里很暖，但没人碰那道题。他很舒服，也很难往前挪一步。',
    BC: '平时哄着，炸了才有人坐下来。他学会用“出大事”换关注。',
    BD: '一个管身体，一个管题目。听起来完美，代价是他从没自己试过。',
    CA: '一个不知道日常，一个盯死日常。他会在你俩之间反复横跳。',
    CB: '一个不管过程，一个只喂饱。安静的那几天，他其实是空的。',
    CC: '家里大部分时间很安静，直到同时着火。他学会把事瞒到瞒不住。',
    CD: '一个缺席，一个全包。他只会去找那个坐下来的人。',
    DA: '你坐下来了，他背后还站着一个人。他会不停抬头看后面那位。',
    DB: '你在讲题，另一个在端水果。他很幸福，也永远不用自己想办法。',
    DC: '你在，另一个不在。他一卡就只认你，你不在的那晚他就不写了。',
    DD: '两个人一起坐到桌前。题是会了，但那张卷子始终缺一个“他自己做”的版本。'
  };

  var AGES = {
    '6-7': { label: '一、二年级', good: 35, ok: 50 },
    '8-9': { label: '三、四年级', good: 30, ok: 45 },
    '10-12': { label: '五、六年级', good: 25, ok: 40 }
  };

  /* ---------- 状态 ---------- */

  var S = load();
  var route = 'test';
  var quiz = null;

  function load() {
    var d = {};
    try { d = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) { d = {}; }
    return {
      roles: d.roles || {},          // {me:{code,scores,at}, other:{...}}
      obs: d.obs || [],              // [{d,start,card,mins,fire}]
      focus: (function (f) {
        f = f || {};
        return {
          age: f.age || '8-9',
          best: f.best || 0, tries: f.tries || 0, prev: f.prev || 0,
          g: f.g || { odd: 0, oddTries: 0, gg: 0, ggTries: 0, color: 0, colorTries: 0 }
        };
      })(d.focus),
      unlocked: d.unlocked || {},     // 解锁过的角色 {A:true}
      tried: d.tried || [],           // 试过的招 [{t,d}]
      tab: d.tab || 'test'
    };
  }
  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {}
  }

  /* ---------- 小工具 ---------- */

  function svgIcon(id, cls) {
    return '<svg class="svgic' + (cls ? ' ' + cls : '') + '" aria-hidden="true"><use href="#' + id + '"/></svg>';
  }
  function el(tag, cls, html) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (html != null) n.innerHTML = html;
    return n;
  }
  function toast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.add('on');
    clearTimeout(toast._t);
    toast._t = setTimeout(function () { toastEl.classList.remove('on'); }, 1900);
  }
  function pad(n) { return n < 10 ? '0' + n : '' + n; }
  // 等级：每试 3 招升 1 级，最多 5 级
  function lvOf() {
    return Math.min(5, 1 + Math.floor((S.tried ? S.tried.length : 0) / 3));
  }
  function today() {
    var d = new Date();
    return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  }
  function md(ds) { var p = ds.split('-'); return p[1] + '/' + p[2]; }

  /* ---------- 今晚试一招 ---------- */

  var ACTS = [
    { k: 'A', t: '把“你写吧”换成“八点四十我来收”，然后真的走开。' },
    { k: 'A', t: '进他房间前先敲门，站门口说一句就走，不看写没写。' },
    { k: 'A', t: '今晚只在他开口叫你的时候才走过去，其余时间坐着不动。' },
    { k: 'B', t: '他喊饿时先问一句“卡在第几题”，问完再去切水果。' },
    { k: 'B', t: '把吃的放桌上就出来，不站在旁边看他吃。' },
    { k: 'C', t: '今晚不查作业，只问一句“今天哪道题最难”。' },
    { k: 'C', t: '老师发消息来，先别告诉孩子，自己记下来，晚上当面说。' },
    { k: 'C', t: '十点还没写完，直接说“睡吧”，明早再说。' },
    { k: 'D', t: '他卡住时你先等十五秒，一句话都不说。' },
    { k: 'D', t: '让他挑一道题讲给你听，你只负责问“然后呢”。' },
    { k: 'D', t: '他问你怎么做，你回“你先把想到的说一遍”。' },
    { k: '', t: '今晚八点以后，家里不提“作业”这两个字。' },
    { k: '', t: '他写作业时，你的手机放到另一个房间。' },
    { k: '', t: '睡前跟他说一件你今天自己没做好的事。' },
    { k: '', t: '今晚他写完，只说“写完了”，不评价写得怎么样。' }
  ];

  var curAct = null;
  function pickAct() {
    var me = S.roles.me;
    var pool = ACTS.filter(function (a) { return !me || a.k === me.code || a.k === ''; });
    if (!pool.length) pool = ACTS;
    return pool[Math.floor(Math.random() * pool.length)];
  }

  function secBar(title, back) {
    var b = el('div', 'secbar');
    b.innerHTML = '<span class="bk">‹</span><span class="st">' + title + '</span><span class="rt"></span>';
    b.querySelector('.bk').addEventListener('click', back || function () { route = 'test'; renderTest(); });
    return b;
  }

  function showFlash(text, cb, sub) {
    var f = document.getElementById('flash');
    var t = document.getElementById('flashTx');
    var sb = document.getElementById('flashSub');
    if (!f || !t) { cb && cb(); return; }
    t.textContent = text;
    if (sb) sb.textContent = sub || '';
    f.classList.add('on');
    setTimeout(function () { f.classList.remove('on'); }, 820);
    setTimeout(function () { cb && cb(); }, 1000);
  }

  function buildTryCard() {
    if (!curAct) curAct = pickAct();
    var c = el('div', 'trycard');
    var triedToday = S.tried.some(function (x) { return x.d === today(); });
    c.innerHTML = '<div class="th">' + svgIcon('i-dice') + '今晚试一招</div>' +
      '<p class="tt">' + curAct.t + '</p>' +
      '<div class="tf"><button type="button" id="tryDo">' + (triedToday ? '再试一条' : '今晚就试这个') + '</button>' +
      '<button type="button" class="alt" id="tryOther">换一条</button></div>' +
      '<p class="foot-note" style="margin:11px 0 0">' +
      (S.tried.length ? '已经试过 ' + S.tried.length + ' 招。' : '试过几次，你会发现自己其实换得动。') +
      '</p>';

    c.querySelector('#tryDo').addEventListener('click', function () {
      S.tried.push({ t: curAct.t, d: today(), k: curAct.k });
      save();
      toast('记下了 · 明天回来看看管不管用');
      curAct = pickAct();
      var nb = buildTryCard();
      c.parentNode.replaceChild(nb, c);
    });
    c.querySelector('#tryOther').addEventListener('click', function () {
      curAct = pickAct();
      var nb = buildTryCard();
      c.parentNode.replaceChild(nb, c);
    });
    return c;
  }

  /* ---------- 首页：测一测 ---------- */

  function renderTest() {
    route = 'test';
    document.body.classList.remove('inq');
    view.innerHTML = '';
    var me = S.roles.me;
    var other = S.roles.other;

    var c1 = el('div', 'card entry');
    c1.innerHTML =
      '<div class="ic">' + svgIcon('i-compass') + '</div><div class="tx">' +
      '<div class="tt">陪读角色' +
      (me ? '<span class="done">已测 · ' + ROLES[me.code].name + '</span>' : '<span class="tag12">12 题 · 2 分钟</span>') +
      '</div>' +
      '<div class="ds">' + (me ? '你已经抽到「' + ROLES[me.code].name + '」，点开看卡。' :
        '12 个晚上会真实发生的场景，看你更常站在哪个位置。') + '</div></div><div class="go">›</div>';
    c1.addEventListener('click', function () {
      if (me) { showResult('me'); } else { startQuiz('me'); }
    });

    var c2 = el('div', 'card entry');
    c2.innerHTML =
      '<div class="ic">' + svgIcon('i-pair') + '</div><div class="tx">' +
      '<div class="tt">你俩组合' + (other && me ? '<span class="done">已生成</span>' : '') + '</div>' +
      '<div class="ds">' + (me ? (other ? '点开看你们俩凑在一起，孩子会学会什么。' : '让另一个人也答一遍，看你们俩凑在一起是什么局面。') : '先把你自己那份测完。') + '</div></div><div class="go">›</div>';
    c2.addEventListener('click', function () {
      if (!me) { toast('先测你自己的那份'); return; }
      if (other) { showCombo(); } else { openWhoSheet(); }
    });

    var c3 = el('div', 'card entry');
    c3.innerHTML =
      '<div class="ic">' + svgIcon('i-grid') + '</div><div class="tx">' +
      '<div class="tt">专注力 25 格' + (S.focus.best ? '<span class="done">最好 ' + (S.focus.best / 1000).toFixed(1) + ' 秒</span>' : '') + '</div>' +
      '<div class="ds">一个小游戏：按 1 到 25 顺序点，自动计时。</div></div><div class="go">›</div>';
    c3.addEventListener('click', function () { renderFocus(); });

    var c4 = el('div', 'card entry');
    c4.innerHTML =
      '<div class="ic">' + svgIcon('i-card') + '</div><div class="tx">' +
      '<div class="tt">角色卡册 <span class="done">' + albumCount() + '/4</span></div>' +
      '<div class="ds">测一次抽一张卡。四张都在里面，看看能凑到几张。</div></div><div class="go">›</div>';
    c4.addEventListener('click', renderAlbum);

    view.appendChild(c1);
    view.appendChild(c2);
    view.appendChild(c3);
    view.appendChild(c4);

    if (!me) {
      var hero = el('div', 'herocard');
      hero.innerHTML = '<div class="himg"><img src="./assets/hero-night.png" alt=""></div>' +
        '<div class="htx"><b>书桌、台灯、九点的钟</b>' +
        '<span>这大概是你们家每天晚上那张桌子。先照见自己，再谈怎么改。</span></div>';
      view.appendChild(hero);
    }

    view.appendChild(buildTryCard());

    var how = el('div', 'card');
    how.appendChild(el('div', 'qno', '怎么玩'));
    how.appendChild(el('p', null,
      '全部只有一件事：答一遍 12 道题，抽一张卡。过一阵回来再答一遍——' +
      '同一个人的卡会变，你能看出自己挪了哪一步。'));
    how.querySelector('p').style.cssText = 'font-size:13.5px;line-height:1.7;color:#3B4A3E;margin:0';
    view.appendChild(how);

    var note = el('p', 'foot-note',
      '这里所有的结果只说明“你更常怎么做”，不诊断任何人的心理状态，也不评价孩子好坏。' +
      '想改的时候，一次只改一个动作就够了。');
    view.appendChild(note);

    var num = document.getElementById('albumNum');
    if (num) num.textContent = albumCount() + '/4';
  }

  /* ---------- 答题 ---------- */

  var GROUP = 4;   // 每关 4 题，共 3 关

  function startQuiz(who) {
    quiz = { who: who, i: 0, scores: { A: 0, B: 0, C: 0, D: 0 }, answers: [] };
    route = 'quiz';
    renderQuiz();
  }

  function renderQuiz() {
    var q = QS[quiz.i];
    view.innerHTML = '';

    var st = Math.floor(quiz.i / GROUP);
    var inner = quiz.i % GROUP;
    var segs = '';
    for (var g = 0; g < 3; g++) {
      var cls = g < st ? ' done' : (g === st ? ' on' : '');
      var pips = '';
      for (var d = 0; d < GROUP; d++) {
        var f = (g < st || (g === st && d < inner)) ? ' class="f"' : '';
        pips += '<s' + f + '></s>';
      }
      segs += '<div class="sg' + cls + '"><span class="n">' + (g < st ? '✓' : (g + 1)) +
        '</span><div class="pp">' + pips + '</div></div>';
    }

    var bar = el('div', 'stagebar');
    bar.innerHTML =
      '<span class="bk" id="qbk">‹</span>' +
      '<div class="stg">' + segs + '</div>' +
      '<span class="no">' + (quiz.i + 1) + '/' + QS.length + '</span>';
    view.appendChild(bar);

    var card = el('div', 'card qcard');
    if (quiz.who === 'other') card.appendChild(el('div', 'qno', '家里另一位'));
    card.appendChild(el('div', 'qtxt', q.q));

    q.o.forEach(function (o, oi) {
      var b = el('button', 'opt an');
      b.type = 'button';
      b.style.animationDelay = (oi * 45) + 'ms';
      b.innerHTML = '<span class="k">' + ('ABC'.charAt(oi)) + '</span>' + o.t;
      b.addEventListener('click', function () { pick(o.k, b); });
      card.appendChild(b);
    });
    view.appendChild(card);

    var tip = el('p', 'foot-note', '凭第一反应选，别先想“我应该怎么做”。');
    view.appendChild(tip);

    document.body.classList.add('inq');
    document.getElementById('qbk').addEventListener('click', function () {
      if (quiz.i === 0) { renderTest(); }
      else { quiz.i--; var last = quiz.answers.pop(); quiz.scores[last]--; renderQuiz(); }
    });

    window.scrollTo(0, 0);
  }

  function pick(k, btn) {
    if (!quiz || quiz._lock) return;
    quiz._lock = true;
    quiz.scores[k]++;
    quiz.answers.push(k);
    if (btn) btn.classList.add('sel');

    var next = quiz.i + 1;
    setTimeout(function () {
      quiz.i = next;
      if (quiz.i >= QS.length) { quiz._lock = false; finishQuiz(); return; }
      if (quiz.i % GROUP === 0) {
        quiz._lock = false;
        var passed = quiz.i / GROUP;
        showFlash('第 ' + passed + ' 关 · 过', renderQuiz,
          passed === 1 ? '还有 2 关，别停' : '最后一关，就差一点');
      } else {
        quiz._lock = false;
        renderQuiz();
      }
    }, 250);
  }

  function finishQuiz() {
    var s = quiz.scores, best = 'A', order = ['A', 'B', 'C', 'D'];
    order.forEach(function (k) { if (s[k] > s[best]) best = k; });
    // 平票：取最后一题所指向的那个
    var maxv = s[best];
    var tied = order.filter(function (k) { return s[k] === maxv; });
    if (tied.length > 1) {
      for (var i = quiz.answers.length - 1; i >= 0; i--) {
        if (tied.indexOf(quiz.answers[i]) >= 0) { best = quiz.answers[i]; break; }
      }
    }
    S.roles[quiz.who] = { code: best, scores: s, at: Date.now() };
    S.unlocked[best] = true;
    save();
    var who = quiz.who;
    quiz = null;
    runDraw(who, function () {
      if (who === 'other') { showCombo(); } else { showResult('me'); }
    });
  }

  /* ---------- 抽卡 ---------- */

  function runDraw(who, next) {
    var r = S.roles[who];
    if (!r || location.search.indexOf('nodraw') >= 0) { next(); return; }
    var R = ROLES[r.code];
    var ov = el('div', 'drawover');
    ov.innerHTML =
      '<div class="dwrap"><div class="dcard" id="dcard">' +
        '<div class="dface dback"><span>?</span></div>' +
        '<div class="dface dfront"><img src="' + R.art + '" alt=""><b>' + R.name + '</b></div>' +
      '</div></div>' +
      '<p class="dtip" id="dtip">点一下，翻开你的卡</p>';
    document.body.appendChild(ov);
    requestAnimationFrame(function () { ov.classList.add('on'); });

    var card = ov.querySelector('#dcard');
    var tip = ov.querySelector('#dtip');
    var flipped = false;

    ov.addEventListener('click', function () {
      if (!flipped) {
        flipped = true;
        card.classList.add('flip');
        setTimeout(function () {
          tip.innerHTML = '这是你今晚的位置 · <em>再点一下进去</em>';
        }, 420);
        setTimeout(function () { done(); }, 2600);
      } else {
        done();
      }
    });

    function done() {
      if (ov._done) return;
      ov._done = true;
      ov.classList.remove('on');
      setTimeout(function () {
        if (ov.parentNode) ov.parentNode.removeChild(ov);
        next();
      }, 200);
    }
  }

  /* ---------- 结果 ---------- */

  function showResult(who) {
    route = 'result';
    var r = S.roles[who];
    if (!r) { route = 'test'; renderTest(); return; }
    var R = ROLES[r.code];
    view.innerHTML = '';

    view.appendChild(secBar('你的卡'));
    var card = el('div', 'card res deal');
    card.appendChild(el('div', 'lvchip',
      '<b>Lv.' + lvOf() + '</b><span>试过 ' + S.tried.length + ' 招</span>'));
    card.appendChild(el('div', 'stamp', '已收进角色册'));
    var art = el('div', 'artframe');
    art.innerHTML = '<img src="' + R.art + '" alt="">' +
      '<span class="artno">0' + (['A', 'B', 'C', 'D'].indexOf(r.code) + 1) + '</span>';
    card.appendChild(art);
    card.appendChild(el('div', 'rk', '你的陪读角色'));
    var rtop = el('div', 'rtop');
    rtop.innerHTML = svgIcon(R.icon, 'rkic') + '<span class="rname" style="margin:0">' + R.name + '</span>';
    card.appendChild(rtop);
    card.appendChild(el('div', 'rline', R.line));
    card.appendChild(el('h4', null, '大概是这个样子'));
    card.appendChild(el('p', null, R.portrait));
    card.appendChild(el('h4', null, '代价是什么'));
    var cost = el('div', 'cost'); cost.appendChild(el('p', null, R.cost));
    card.appendChild(cost);
    card.appendChild(el('h4', null, '今晚可以换一次'));
    var act = el('div', 'act'); act.appendChild(el('p', null, R.act));
    card.appendChild(act);
    view.appendChild(card);

    // 分布
    var dist = el('div', 'card');
    dist.appendChild(el('div', 'qno', '你身上还有'));
    var wrap = el('div', 'bars');
    var CB = { A: '#D2553D', B: '#D9A419', C: '#47739B', D: '#3C7A58' };
    var tot = 0;
    ['A', 'B', 'C', 'D'].forEach(function (k) { tot += (r.scores[k] || 0); });
    ['A', 'B', 'C', 'D'].forEach(function (k) {
      var v = r.scores[k] || 0;
      var row = el('div', 'bar');
      row.innerHTML = '<span class="lb">' + (ROLES[k].short || ROLES[k].name) +
        (k === r.code ? '<i>你</i>' : '') + '</span>' +
        '<div class="tr"><i data-w="' + (tot ? Math.round(v / tot * 100) : 0) + '"' +
        ' style="width:0;background:' + CB[k] + '"></i></div>' +
        '<span class="vl">' + v + ' 题</span>';
      wrap.appendChild(row);
    });
    dist.appendChild(wrap);
    setTimeout(function () {
      [].forEach.call(wrap.querySelectorAll('.tr i'), function (n) {
        n.style.width = n.getAttribute('data-w') + '%';
      });
    }, 120);
    view.appendChild(dist);

    var b1 = el('button', 'btn', '换个人也测一遍 →');
    b1.type = 'button';
    b1.addEventListener('click', function () { openWhoSheet(); });
    view.appendChild(b1);

    var b2 = el('button', 'btn ghost mini', '重新测我自己');
    b2.type = 'button';
    b2.addEventListener('click', function () {
      showSheet('重测一次？', '上一次的结果会被覆盖。测完会重新给角色。', [
        { t: '重新开始', on: function () { startQuiz('me'); } }
      ]);
    });
    view.appendChild(b2);

    window.scrollTo(0, 0);
  }

  function openWhoSheet() {
    if (!S.roles.me) { toast('先测你自己那份'); return; }
    showSheet('这次谁答？', '同一台手机可以两个人分别答，答完才能看组合。', [
      { t: '我自己（重测）', on: function () { startQuiz('me'); } },
      { t: '家里另一个人', on: function () { startQuiz('other'); } }
    ]);
  }

  /* ---------- 组合 ---------- */

  function showCombo() {
    var me = S.roles.me, ot = S.roles.other;
    if (!me || !ot) { route = 'test'; renderTest(); return; }
    route = 'combo';
    view.innerHTML = '';

    view.appendChild(secBar('你俩的组合'));
    var key = me.code + ot.code;
    var A = ROLES[me.code], B = ROLES[ot.code];

    var card = el('div', 'card res');
    card.appendChild(el('div', 'rname', A.name + ' ＋ ' + B.name));
    var mix = el('div', 'mix');
    mix.innerHTML = '<div><b>你</b>' + svgIcon(A.icon) + '<span>' + A.name + '</span></div>' +
      '<div><b>对方</b>' + svgIcon(B.icon) + '<span>' + B.name + '</span></div>';
    [].forEach.call(mix.querySelectorAll('.svgic'), function (g) {
      g.style.cssText = 'width:20px;height:20px;display:block;margin:0 auto 5px;color:#20291F';
    });
    card.appendChild(mix);
    card.appendChild(el('h4', null, '凑在一起会怎样'));
    card.appendChild(el('p', null, COMBO[key] || ''));
    view.appendChild(card);

    var tip = el('div', 'card');
    tip.appendChild(el('div', 'qno', '一句话提醒'));
    tip.appendChild(el('p', null,
      '组合没有好坏，只有“孩子会学会什么”。' +
      '你们俩里只要有一个人偶尔换个动作，孩子那套应对方式就会松动一点。'));
    view.appendChild(tip);

    var b = el('button', 'btn ghost', '换个组合 / 重测对方');
    b.type = 'button';
    b.addEventListener('click', openWhoSheet);
    view.appendChild(b);

    window.scrollTo(0, 0);
  }

  /* ---------- 专注力 25 格 ---------- */

  /* ---------- 专注力小游戏 ---------- */

  var fstate = { board: [], next: 1, t0: 0, timer: null, running: false, errs: 0, started: false };
  var gst = { timers: [] };   // 新游戏的定时器池

  function clearGst() {
    gst.timers.forEach(function (t) { clearTimeout(t); clearInterval(t); });
    gst.timers = [];
  }
  function later(fn, ms) { gst.timers.push(setTimeout(fn, ms)); }

  function secOf(ms) { return (ms / 1000).toFixed(1); }

  function renderFocus() {
    route = 'focus';
    document.body.classList.remove('inq');
    clearGst();
    view.innerHTML = '';
    view.appendChild(secBar('专注力小游戏'));

    var g = S.focus.g || {};

    var intro = el('div', 'card');
    intro.innerHTML =
      '<div class="gtip">四个小游戏，各 20–40 秒。只跟自己的上一次比，不比孩子、不比别人。' +
      '玩之前把手机放平，一次只玩一个。</div>';
    view.appendChild(intro);

    var list = [
      {
        k: 'f25', nm: '25 格', ic: 'i-grid', sub: '1 到 25 按顺序点',
        rec: S.focus.best ? '最好 ' + secOf(S.focus.best) + ' 秒' : '还没玩过',
        on: renderF25
      },
      {
        k: 'odd', nm: '找异类', ic: 'i-spot', sub: '一堆一样的里，挑出不一样的那个',
        rec: g.odd ? '最好 ' + secOf(g.odd) + ' 秒' : '还没玩过',
        on: renderFOdd
      },
      {
        k: 'gg', nm: '红灯绿灯', ic: 'i-light', sub: '该点时点，该停时忍住',
        rec: g.gg ? '最好对 ' + g.gg + '/20' : '还没玩过',
        on: renderFGG
      },
      {
        k: 'color', nm: '认颜色', ic: 'i-palette', sub: '看字是什么颜色，不是字写什么',
        rec: g.color ? '最好对 ' + g.color + '/12' : '还没玩过',
        on: renderFColor
      }
    ];

    var wrap = el('div', 'ggrid');
    list.forEach(function (it) {
      var c = el('div', 'gcard');
      c.innerHTML =
        '<div class="gic">' + svgIcon(it.ic) + '</div>' +
        '<div class="gnm">' + it.nm + '</div>' +
        '<div class="gsub">' + it.sub + '</div>' +
        '<div class="grec">' + it.rec + '</div>';
      c.addEventListener('click', it.on);
      wrap.appendChild(c);
    });
    view.appendChild(wrap);

    view.appendChild(el('p', 'foot-note',
      '这些都是小游戏，不是测评工具：单次成绩受睡得好不好、手机卡不卡影响很大。' +
      '想知道变化，隔一两周再玩，看趋势别盯单次。'));

    window.scrollTo(0, 0);
  }

  /* --- 游戏一：25 格（舒尔特） --- */


  function renderF25() {
    document.body.classList.remove('inq');
    view.innerHTML = '';
    view.appendChild(secBar('25 格', renderFocus));
    var best = S.focus.best ? (S.focus.best / 1000).toFixed(1) + ' 秒' : '还没测过';

    var card = el('div', 'card');
    card.appendChild(el('div', 'ftime', '<span id="ft">0.0</span><small>秒</small>'));
    card.appendChild(el('div', 'fnext', '下一个：<b id="fn">1</b>　·　点错 <b id="fe">0</b> 次'));
    var grid = el('div', 'fgrid'); grid.id = 'fgrid';
    card.appendChild(grid);

    var info = el('p', 'foot-note',
      '规则：从 1 点到 25，按顺序点，越快越好。下面的参考区间是流传较广的经验值，不是诊断标准；同一个人今天和明天能差十秒。');
    card.appendChild(info);

    var ages = el('div', 'agepick'); ages.id = 'agepick';
    Object.keys(AGES).forEach(function (k) {
      var b = el('button', k === S.focus.age ? 'on' : null, AGES[k].label);
      b.type = 'button';
      b.dataset.age = k;
      b.addEventListener('click', function () {
        S.focus.age = k; save();
        [].forEach.call(ages.children, function (x) { x.classList.remove('on'); });
        b.classList.add('on');
      });
      ages.appendChild(b);
    });
    card.appendChild(ages);

    var btn = el('button', 'btn', '开始');
    btn.type = 'button';
    btn.id = 'fstart';
    btn.addEventListener('click', startFocus);
    card.appendChild(btn);

    var b2 = el('p', 'foot-note', '最好成绩：' + best + '（共测 ' + (S.focus.tries || 0) + ' 次）');
    card.appendChild(b2);

    view.appendChild(card);
    buildBoard();
    window.scrollTo(0, 0);
  }

  function buildBoard() {
    var nums = [];
    for (var i = 1; i <= 25; i++) nums.push(i);
    for (var j = nums.length - 1; j > 0; j--) {
      var k = Math.floor(Math.random() * (j + 1));
      var t = nums[j]; nums[j] = nums[k]; nums[k] = t;
    }
    fstate.board = nums;
    fstate.next = 1; fstate.errs = 0; fstate.running = false; fstate.started = false;
    clearInterval(fstate.timer);

    var grid = document.getElementById('fgrid');
    grid.innerHTML = '';
    nums.forEach(function (n) {
      var b = el('button', null, String(n));
      b.type = 'button';
      b.dataset.n = n;
      b.addEventListener('click', function () { hit(b, n); });
      grid.appendChild(b);
    });
    var fn = document.getElementById('fn'); if (fn) fn.textContent = '1';
    var fe = document.getElementById('fe'); if (fe) fe.textContent = '0';
    var ft = document.getElementById('ft'); if (ft) ft.textContent = '0.0';
    var bs = document.getElementById('fstart'); if (bs) bs.textContent = '开始';

    // 兼容不支持 aspect-ratio 的 WebView：按实际宽度算出方块高度
    var gw = grid.clientWidth || 0;
    if (gw) {
      var cell = Math.floor((gw - 24) / 5);
      [].forEach.call(grid.children, function (b) { b.style.height = cell + 'px'; });
    }
  }

  function startFocus() {
    buildBoard();
    fstate.running = true;
    fstate.started = true;
    fstate.t0 = Date.now();
    fstate.timer = setInterval(function () {
      var ft = document.getElementById('ft');
      if (ft) ft.textContent = ((Date.now() - fstate.t0) / 1000).toFixed(1);
    }, 100);
    var bs = document.getElementById('fstart'); if (bs) bs.textContent = '重来';
    S.focus.tries = (S.focus.tries || 0) + 1;
    save();
    toast('开始，从 1 点起');
  }

  function hit(btn, n) {
    if (!fstate.running) { toast('先点“开始”'); return; }
    if (n === fstate.next) {
      btn.classList.add('ok');
      btn.classList.add('hit');
      setTimeout(function () { btn.classList.remove('hit'); }, 130);
      fstate.next++;
      var fn = document.getElementById('fn');
      if (fn) fn.textContent = fstate.next > 25 ? '—' : fstate.next;
      if (fstate.next > 25) finishFocus();
    } else {
      fstate.errs++;
      var fe = document.getElementById('fe'); if (fe) fe.textContent = fstate.errs;
      btn.classList.add('err');
      setTimeout(function () { btn.classList.remove('err'); }, 220);
    }
  }

  function finishFocus() {
    fstate.running = false;
    clearInterval(fstate.timer);
    toastEl.classList.remove('on');
    var ms = Date.now() - fstate.t0;
    var sec = ms / 1000;
    var ft = document.getElementById('ft'); if (ft) ft.textContent = sec.toFixed(1);
    var bs = document.getElementById('fstart'); if (bs) bs.textContent = '再来一次';

    var prev = S.focus.best || 0;
    var isBest = !prev || ms < prev;
    if (isBest) S.focus.best = ms;
    var lastTime = S.focus.prev || 0;
    S.focus.prev = ms;
    save();

    var a = AGES[S.focus.age];
    var level, say;
    if (sec <= a.good) { level = '比较快'; say = '找得又快又稳，中间没怎么停。'; }
    else if (sec <= a.ok) { level = '中等'; say = '前半段顺，后半段有点找不着。'; }
    else { level = '偏慢'; say = '手指在格子里来回扫，说明眼睛在“找”而不是“看”。'; }

    var cmp = '';
    if (lastTime) {
      var diff = (sec - lastTime / 1000);
      cmp = Math.abs(diff) < 0.3 ? '和上次差不多。'
        : (diff < 0 ? '比上次快了 ' + Math.abs(diff).toFixed(1) + ' 秒。'
                    : '比上次慢了 ' + Math.abs(diff).toFixed(1) + ' 秒。');
    }
    showSheet('用时 ' + sec.toFixed(1) + ' 秒',
      level + '（' + a.label + '参考区间：快 ≤' + a.good + ' 秒，一般 ≤' + a.ok + ' 秒）。' + say +
      (fstate.errs ? '　中间点错 ' + fstate.errs + ' 次。' : '') + '　' + cmp +
      (isBest ? '<div class="recband">' + svgIcon('i-star') + '新纪录 · 之前最快 ' +
        (prev ? (prev / 1000).toFixed(1) + ' 秒' : '无') + '</div>' : ''),
      [{ t: '再来一次', on: function () { startFocus(); } },
       { t: '知道了', on: function () {} }], true);
  }

  /* --- 游戏二：找异类 --- */

  var odd = { round: 0, total: 8, errs: 0, t0: 0, lock: false, timer: null };

  function renderFOdd() {
    route = 'focus';
    document.body.classList.remove('inq');
    clearGst();
    view.innerHTML = '';
    view.appendChild(secBar('找异类', renderFocus));

    var card = el('div', 'card');
    card.appendChild(el('div', 'fhead',
      '<span class="fno" id="ono">第 1/8 轮</span>' +
      '<span class="ftime2" id="ot">0.0 秒</span>'));
    var grid = el('div', 'ogrid'); grid.id = 'ogrid';
    card.appendChild(grid);

    var tip = el('div', 'gtip', '点出颜色不一样的那一个。八个轮次，一轮比一轮难。');
    card.appendChild(tip);

    var btn = el('button', 'btn', '开始');
    btn.type = 'button'; btn.id = 'ostart';
    btn.addEventListener('click', startOdd);
    card.appendChild(btn);
    view.appendChild(card);

    view.appendChild(el('p', 'foot-note',
      '轮次越往后，两个颜色的差别越小。成绩只看总用时，点错不影响时间，但会记下来。'));

    buildOddGrid();
    window.scrollTo(0, 0);
  }

  function buildOddGrid() {
    var grid = document.getElementById('ogrid');
    if (!grid) return;
    var sizes = [3, 3, 4, 4, 5, 5, 5, 5];
    var n = sizes[Math.min(odd.round, sizes.length - 1)];
    var cells = n * n;
    var target = Math.floor(Math.random() * cells);
    var dl = 13 - odd.round * 1.1;                 // 亮度差，越往后越小
    var up = Math.random() < 0.5 ? 1 : -1;
    var baseL = 44;
    var oddL = baseL + dl * up;

    grid.style.gridTemplateColumns = 'repeat(' + n + ', 1fr)';
    grid.innerHTML = '';
    for (var i = 0; i < cells; i++) {
      var c = el('button', 'ocell');
      c.type = 'button';
      var l = (i === target) ? oddL : baseL;
      c.innerHTML = '<s style="background:hsl(142,25%,' + l + '%)"></s>';
      c.dataset.t = (i === target) ? '1' : '0';
      c.addEventListener('click', function () { oddHit(this); });
      grid.appendChild(c);
    }
    var on = document.getElementById('ono');
    if (on) on.textContent = '第 ' + (odd.round + 1) + '/8 轮';
  }

  function startOdd() {
    odd.round = 0; odd.errs = 0; odd.lock = false;
    buildOddGrid();
    odd.t0 = Date.now();
    clearInterval(odd.timer);
    odd.timer = setInterval(function () {
      var ot = document.getElementById('ot');
      if (!ot) { clearInterval(odd.timer); return; }
      ot.textContent = secOf(Date.now() - odd.t0) + ' 秒';
    }, 100);
    gst.timers.push(odd.timer);
    var b = document.getElementById('ostart');
    if (b) b.textContent = '重来';
    toast('开始，找不一样的那个');
  }

  function oddHit(btn) {
    if (!odd.t0 || odd.lock) return;
    var ot = document.getElementById('ot');
    if (!ot) return;                                 // 已离开页面
    if (btn.dataset.t === '1') {
      odd.lock = true;
      btn.classList.add('ok');
      later(function () {
        odd.lock = false;
        odd.round++;
        if (odd.round >= odd.total) { finishOdd(); return; }
        buildOddGrid();
      }, 200);
    } else {
      odd.errs++;
      btn.classList.add('err');
      later(function () { btn.classList.remove('err'); }, 220);
    }
  }

  function finishOdd() {
    clearInterval(odd.timer);
    clearGst();
    var ms = Date.now() - odd.t0;
    odd.t0 = 0;
    var g = S.focus.g;
    g.oddTries = (g.oddTries || 0) + 1;
    var prev = g.odd || 0;
    var isBest = !prev || ms < prev;
    if (isBest) g.odd = ms;
    save();

    var ot = document.getElementById('ot');
    if (ot) ot.textContent = secOf(ms) + ' 秒';
    var b = document.getElementById('ostart');
    if (b) b.textContent = '再来一局';

    showSheet('八个轮次 · ' + secOf(ms) + ' 秒',
      '平均每轮 ' + (ms / 1000 / 8).toFixed(1) + ' 秒' +
      (odd.errs ? '，点错 ' + odd.errs + ' 次' : '，一次没点错') + '。' +
      (prev ? (isBest ? '比之前快了 ' + secOf(prev - ms) + ' 秒。' : '之前最快 ' + secOf(prev) + ' 秒。') : '这是第一次记录。') +
      (isBest ? '<div class="recband">' + svgIcon('i-star') + '新纪录</div>' : ''),
      [{ t: '再来一局', on: startOdd }, { t: '换一个游戏', on: renderFocus }], true);
  }

  /* --- 游戏三：红灯绿灯 --- */

  var gg = { seq: [], i: 0, ok: 0, wrong: 0, rt: [], active: false, t0: 0, running: false };

  function renderFGG() {
    route = 'focus';
    document.body.classList.remove('inq');
    clearGst();
    view.innerHTML = '';
    view.appendChild(secBar('红灯绿灯', renderFocus));

    var card = el('div', 'card');
    card.appendChild(el('div', 'fhead',
      '<span class="fno" id="gno">第 0/20 次</span>' +
      '<span class="ftime2" id="gok">对 0</span>'));
    var cue = el('div', 'ggcue'); cue.id = 'ggcue';
    cue.innerHTML = '<b>准备</b><span>看到「点」就点下面的按钮，看到「停」什么都别做</span>';
    card.appendChild(cue);

    var hit = el('button', 'ggbtn'); hit.type = 'button'; hit.id = 'ggbtn';
    hit.textContent = '点这里';
    hit.addEventListener('click', ggTap);
    card.appendChild(hit);

    var btn = el('button', 'btn ghost', '开始');
    btn.type = 'button'; btn.id = 'gstart';
    btn.addEventListener('click', startGG);
    card.appendChild(btn);
    view.appendChild(card);

    view.appendChild(el('p', 'foot-note',
      '二十次判定，每次给你一秒多。急的时候手上会抢在前头，这一关练的就是那半秒。'));
    window.scrollTo(0, 0);
  }

  function startGG() {
    gg.seq = [];
    var i;
    for (i = 0; i < 14; i++) gg.seq.push('go');
    for (i = 0; i < 6; i++) gg.seq.push('stop');
    for (i = gg.seq.length - 1; i > 0; i--) {
      var k = Math.floor(Math.random() * (i + 1));
      var t = gg.seq[i]; gg.seq[i] = gg.seq[k]; gg.seq[k] = t;
    }
    gg.i = 0; gg.ok = 0; gg.wrong = 0; gg.rt = []; gg.running = true; gg.active = false;
    ggScore();
    var b = document.getElementById('gstart');
    if (b) b.textContent = '重来';
    nextGG();
  }

  function ggScore() {
    var el2 = document.getElementById('gok');
    if (el2) el2.textContent = '对 ' + gg.ok;
  }

  function nextGG() {
    if (!gg.running) return;
    if (gg.i >= gg.seq.length) { finishGG(); return; }
    var kind = gg.seq[gg.i];
    var cue = document.getElementById('ggcue');
    if (!cue) { gg.running = false; return; }

    cue.className = 'ggcue ' + (kind === 'go' ? 'go' : 'stop');
    cue.innerHTML = '<b>' + (kind === 'go' ? '点' : '停') + '</b>' +
      '<span>' + (kind === 'go' ? '现在点按钮' : '这次别碰') + '</span>';
    var gno = document.getElementById('gno');
    if (gno) gno.textContent = '第 ' + (gg.i + 1) + '/20 次';

    gg.active = true;
    gg.t0 = Date.now();
    var myTurn = gg.i;

    later(function () {
      if (!gg.running || gg.i !== myTurn) return;   // 旧题定时器，已推进，忽略
      if (gg.active) {
        gg.active = false;
        if (kind === 'go') {
          // 该点没点
          var c2 = document.getElementById('ggcue');
          if (c2) c2.classList.add('miss');
        } else {
          gg.ok++;
          ggScore();
        }
        endGGTurn();
      }
    }, 1400);
  }

  function ggTap() {
    if (!gg.running || !gg.active) return;
    var kind = gg.seq[gg.i];
    var cue = document.getElementById('ggcue');
    if (kind === 'go') {
      gg.ok++;
      ggScore();
      gg.rt.push(Date.now() - gg.t0);
      if (cue) cue.classList.add('hit');
    } else {
      gg.wrong++;
      if (cue) cue.classList.add('miss');
    }
    gg.active = false;
    endGGTurn();
  }

  function endGGTurn() {
    gg.i++;
    later(function () {
      if (!gg.running) return;
      var cue = document.getElementById('ggcue');
      if (!cue) { gg.running = false; return; }
      cue.className = 'ggcue wait';
      cue.innerHTML = '<b>·</b><span>下一题</span>';
      later(nextGG, 360);
    }, 180);
  }

  function finishGG() {
    gg.running = false;
    clearGst();
    var g = S.focus.g;
    g.ggTries = (g.ggTries || 0) + 1;
    var prev = g.gg || 0;
    var isBest = gg.ok > prev;
    if (isBest) g.gg = gg.ok;
    save();

    var cue = document.getElementById('ggcue');
    if (cue) {
      cue.className = 'ggcue done';
      cue.innerHTML = '<b>' + gg.ok + '/20</b><span>点完了</span>';
    }
    var avg = gg.rt.length
      ? (gg.rt.reduce(function (a, b) { return a + b; }, 0) / gg.rt.length / 1000).toFixed(2)
      : '—';

    showSheet('对了 ' + gg.ok + ' / 20',
      '该点的 14 次、该停的 6 次。点错 ' + gg.wrong + ' 次' +
      (gg.rt.length ? '，手按下去的平均反应 ' + avg + ' 秒' : '') + '。' +
      (prev ? (isBest ? '比之前多对了 ' + (gg.ok - prev) + ' 次。' : '之前最好 ' + prev + ' 次。') : '这是第一次记录。') +
      (isBest ? '<div class="recband">' + svgIcon('i-star') + '新纪录</div>' : ''),
      [{ t: '再来一局', on: startGG }, { t: '换一个游戏', on: renderFocus }], true);
  }

  /* --- 游戏四：认颜色 --- */

  var CCOL = [
    { k: '红', c: '#D2553D' },
    { k: '黄', c: '#D9A419' },
    { k: '蓝', c: '#47739B' },
    { k: '绿', c: '#3C7A58' }
  ];
  var col = { i: 0, total: 12, ok: 0, wrong: 0, t0: 0, lock: false };

  function renderFColor() {
    route = 'focus';
    document.body.classList.remove('inq');
    clearGst();
    view.innerHTML = '';
    view.appendChild(secBar('认颜色', renderFocus));

    var card = el('div', 'card');
    card.appendChild(el('div', 'fhead',
      '<span class="fno" id="cno">第 1/12 题</span>' +
      '<span class="ftime2" id="ct">0.0 秒</span>'));

    var word = el('div', 'cword'); word.id = 'cword';
    word.innerHTML = '<b>红</b>';
    card.appendChild(word);
    card.appendChild(el('div', 'gtip', '点这个字<b>是什么颜色</b>，不是点在写什么。'));

    var pad = el('div', 'cpad'); pad.id = 'cpad';
    CCOL.forEach(function (x) {
      var b = el('button', 'cbtn');
      b.type = 'button';
      b.dataset.k = x.k;
      b.innerHTML = '<i style="background:' + x.c + '"></i><span>' + x.k + '</span>';
      b.addEventListener('click', function () { colHit(x.k, b); });
      pad.appendChild(b);
    });
    card.appendChild(pad);

    var btn = el('button', 'btn', '开始');
    btn.type = 'button'; btn.id = 'cstart';
    btn.addEventListener('click', startColor);
    card.appendChild(btn);
    view.appendChild(card);

    view.appendChild(el('p', 'foot-note',
      '十二道题。念字和看颜色在脑子里会打架，打完了才答得对——这一下就是“专注”。'));
    window.scrollTo(0, 0);
  }

  function startColor() {
    col.i = 0; col.ok = 0; col.wrong = 0; col.lock = false;
    col.t0 = Date.now();
    clearInterval(col.timer);
    col.timer = setInterval(function () {
      var ct = document.getElementById('ct');
      if (!ct) { clearInterval(col.timer); return; }
      ct.textContent = secOf(Date.now() - col.t0) + ' 秒';
    }, 100);
    gst.timers.push(col.timer);
    var b = document.getElementById('cstart');
    if (b) b.textContent = '重来';
    nextColor();
  }

  function nextColor() {
    var word = document.getElementById('cword');
    if (!word) return;
    var a = Math.floor(Math.random() * 4);
    var bi = (a + 1 + Math.floor(Math.random() * 3)) % 4;
    word.innerHTML = '<b style="color:' + CCOL[bi].c + '">' + CCOL[a].k + '</b>';
    word.dataset.ans = CCOL[bi].k;
    var cno = document.getElementById('cno');
    if (cno) cno.textContent = '第 ' + (col.i + 1) + '/12 题';
  }

  function colHit(k, btn) {
    if (col.lock || !col.t0) return;
    var word = document.getElementById('cword');
    if (!word) return;
    var ans = word.dataset.ans;
    col.lock = true;
    if (k === ans) {
      col.ok++;
      btn.classList.add('ok');
    } else {
      col.wrong++;
      btn.classList.add('err');
      [].forEach.call(document.querySelectorAll('.cbtn'), function (x) {
        if (x.dataset.k === ans) x.classList.add('aid');
      });
    }
    later(function () {
      col.lock = false;
      col.i++;
      [].forEach.call(document.querySelectorAll('.cbtn'), function (x) {
        x.classList.remove('ok'); x.classList.remove('err'); x.classList.remove('aid');
      });
      if (col.i >= col.total) { finishColor(); return; }
      nextColor();
    }, 420);
  }

  function finishColor() {
    clearInterval(col.timer);
    clearGst();
    var ms = Date.now() - col.t0;
    col.t0 = 0;
    var g = S.focus.g;
    g.colorTries = (g.colorTries || 0) + 1;
    var prev = g.color || 0;
    var isBest = col.ok > prev;
    if (isBest) g.color = col.ok;
    save();

    var word = document.getElementById('cword');
    if (word) word.innerHTML = '<b style="font-size:42px;letter-spacing:3px">' + col.ok + '/12</b>';
    var b = document.getElementById('cstart');
    if (b) b.textContent = '再来一局';

    showSheet('对了 ' + col.ok + ' / 12',
      '十二道题用了 ' + secOf(ms) + ' 秒，答错 ' + col.wrong + ' 次。' +
      (prev ? (isBest ? '比之前多对了 ' + (col.ok - prev) + ' 道。' : '之前最好 ' + prev + ' 道。') : '这是第一次记录。') +
      (isBest ? '<div class="recband">' + svgIcon('i-star') + '新纪录</div>' : ''),
      [{ t: '再来一局', on: startColor }, { t: '换一个游戏', on: renderFocus }], true);
  }

  /* ---------- 角色卡册 ---------- */

  function albumCount() {
    var n = 0;
    ['A', 'B', 'C', 'D'].forEach(function (k) { if (S.unlocked[k]) n++; });
    return n;
  }

  function renderAlbum() {
    route = 'album';
    document.body.classList.remove('inq');
    view.innerHTML = '';

    var bar = el('div', 'secbar');
    bar.innerHTML = '<span class="bk" id="abk">‹</span><span class="st">角色卡册</span>' +
      '<span class="rt">隔一阵重测会换</span>';
    view.appendChild(bar);
    bar.querySelector('#abk').addEventListener('click', function () { route = 'test'; renderTest(); });

    var stat = el('div', 'albumstat');
    stat.innerHTML =
      '<div><b>' + albumCount() + '/4</b><span>已收角色</span></div>' +
      '<div><b>Lv.' + lvOf() + '</b><span>当前等级</span></div>' +
      '<div><b>' + S.tried.length + '</b><span>试过的招</span></div>';
    view.appendChild(stat);

    var codes = ['A', 'B', 'C', 'D'];
    var wc = el('div', 'card');
    var wall = el('div', 'wall');
    codes.forEach(function (k) {
      var on = !!S.unlocked[k];
      var w = el('div', 'wcard' + (on ? '' : ' lock'));
      var isMe = on && S.roles.me && S.roles.me.code === k;
      var lv = lvOf(), pips = '';
      for (var pi = 0; pi < (isMe ? 5 : 0); pi++) pips += '<s' + (pi < lv ? ' class="f"' : '') + '></s>';
      w.innerHTML = (isMe ? '<span class="lvtag">Lv.' + lv + '</span>' : '') +
        '<div class="wart' + (on ? '' : ' sil') + '"><img src="' + ROLES[k].art + '" alt=""></div>' +
        '<div class="nm">' + (on ? ROLES[k].name : '？？？') + '</div>' +
        '<div class="ct">' + (on ? (isMe ? '现在的你' : '收集到的') : '还没解锁') + '</div>' +
        (isMe ? '<div class="pips">' + pips + '</div>' : '');
      if (on) {
        w.addEventListener('click', function () {
          if (S.roles.me && S.roles.me.code === k) showResult('me');
          else toast('这一张不是你现在的位置 · 重测一次可能抽到它');
        });
      } else {
        w.addEventListener('click', function () {
          showSheet('还差这几张', '四个角色没有好坏，只是四个位置。想凑齐，隔一阵重新测一次就会变。', [
            { t: '现在测一次', on: function () { startQuiz('me'); } }
          ]);
        });
      }
      wall.appendChild(w);
    });
    wc.appendChild(wall);
    wc.appendChild(el('p', 'foot-note', '四个角色没有好坏，只是四个位置。同一台手机答几遍，抽到的卡会不一样。'));
    view.appendChild(wc);

    if (S.tried.length) {
      var tc = el('div', 'card');
      tc.appendChild(el('div', 'qno', '试过的招 ' + S.tried.length + ' 条'));
      S.tried.slice(-4).reverse().forEach(function (x) {
        var it = el('div', 'mine-item');
        it.innerHTML = '<span class="em">' + svgIcon('i-dice') + '</span><div class="c">' +
          '<div class="t" style="font-weight:500;font-size:13px">' + x.t + '</div>' +
          '<div class="s">' + md(x.d) + '</div></div>';
        tc.appendChild(it);
      });
      view.appendChild(tc);
    }

    var b = el('button', 'btn ghost', '回到首页');
    b.type = 'button';
    b.addEventListener('click', function () { route = 'test'; renderTest(); });
    view.appendChild(b);

    view.appendChild(el('p', 'foot-note',
      '所有记录只存在这台手机的浏览器里，不上传、不联网、不换号同步。换手机或清缓存会丢。'));
    window.scrollTo(0, 0);
  }

  /* ---------- 抽屉 ---------- */

  function openSheetRaw(html) {
    sheet.innerHTML = '<button class="x" id="sheetX" type="button" aria-label="关闭">×</button>' + html;
    var x = document.getElementById('sheetX');
    if (x) x.addEventListener('click', function (e) { e.stopPropagation(); closeSheet(); });
    sheet.classList.add('on');
    mask.classList.add('on');
    sheet.scrollTop = 0;
  }
  function showSheet(title, hint, btns, noClose) {
    var html = '<h3>' + title + '</h3>' + (hint ? '<p class="hint">' + hint + '</p>' : '');
    html += '<div id="sheetBtns"></div>';
    openSheetRaw(html);
    var box = document.getElementById('sheetBtns');
    btns.forEach(function (b, i) {
      var n = el('button', 'btn' + (i ? ' ghost' : ''), b.t);
      n.type = 'button';
      n.addEventListener('click', function () { closeSheet(); setTimeout(b.on, 60); });
      box.appendChild(n);
    });
    if (!noClose) {
      var close = el('button', 'btn ghost mini', '算了');
      close.type = 'button';
      close.addEventListener('click', closeSheet);
      box.appendChild(close);
    }
  }
  function closeSheet() {
    sheet.classList.remove('on');
    mask.classList.remove('on');
  }
  mask.addEventListener('click', closeSheet);
  sheet.addEventListener('click', function (e) { e.stopPropagation(); });

  /* ---------- 启动 ---------- */

  var albumBtn = document.getElementById('albumBtn');
  if (albumBtn) albumBtn.addEventListener('click', renderAlbum);

  renderTest();

  // 调试用：?demo=1 灌一份样例
  if (location.search.indexOf('demo=1') >= 0) {
    S.roles.me = { code: 'A', scores: { A: 6, B: 3, C: 2, D: 1 }, at: Date.now() };
    S.roles.other = { code: 'B', scores: { A: 2, B: 6, C: 3, D: 1 }, at: Date.now() };
    S.focus.best = 28400; S.focus.tries = 3;
    S.unlocked = { A: true, B: true };
    S.tried = [{ t: '把“你写吧”换成“八点四十我来收”，然后真的走开。', d: '2026-12-13', k: 'A' }];
    save();
    renderTest();
  }
})();