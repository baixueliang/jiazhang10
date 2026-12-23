/* 陪读测一测 · ai.js —— 平台 AI 连通性自检（不改动测评与游戏逻辑）
   入口：连点页头「陪读工具箱」5 次。
   作用：确认本机容器能否 createModel / 文本调用，以及模型能不能吃图片。
   文本通了之后，面板下方出现试用输入框，可以直接跟模型说一句话。
*/
(function () {
  'use strict';

  var MODEL = 'DeepSeek-V4.1-Flash-1017';
  var CLICKS = 0;
  var LAST = 0;
  var busy = false;
  var modelRef = null;

  /* ---------- 样式 ---------- */

  var CSS = [
    '.aip{position:fixed;left:0;top:0;right:0;bottom:0;z-index:9000;display:none;background:rgba(32,41,31,.45)}',
    '.aip.on{display:block}',
    '.aip-card{position:absolute;left:10px;right:10px;bottom:10px;max-height:84vh;overflow:auto;-webkit-overflow-scrolling:touch;',
    '  background:var(--paper,#FFFCF0);border:2px solid var(--ink,#20291F);border-radius:8px;',
    '  box-shadow:4px 4px 0 rgba(32,41,31,.35);padding:15px 14px 16px;font-size:13px;line-height:1.6;color:var(--ink,#20291F)}',
    '.aip-h{font-size:16px;font-weight:800;letter-spacing:.5px;display:flex;align-items:center;justify-content:space-between}',
    '.aip-tag{font-size:10px;font-weight:800;padding:2px 6px;border:1.5px solid var(--ink,#20291F);border-radius:4px;',
    '  background:var(--yellow,#F5C445);letter-spacing:.5px}',
    '.aip-s{font-size:11.5px;color:var(--soft,#6F7A64);margin:5px 0 10px;line-height:1.65}',
    '.aip-row{display:flex;align-items:flex-start;padding:7px 0;border-bottom:1px dashed rgba(32,41,31,.18)}',
    '.aip-row:last-child{border-bottom:0}',
    '.aip-d{width:8px;height:8px;border-radius:50%;background:#CFC6B0;margin:7px 8px 0 0;flex:0 0 8px}',
    '.aip-d.ok{background:var(--green,#3C7A58)}.aip-d.fail{background:#D2553D}.aip-d.warn{background:#C99422}',
    '.aip-b{flex:1 1 auto;min-width:0}',
    '.aip-n{font-size:12.5px;font-weight:800}',
    '.aip-v{font-size:11px;color:var(--soft,#6F7A64);margin-top:2px;word-break:break-all;white-space:pre-wrap;',
    '  font-family:Menlo,Consolas,monospace}',
    '.aip-vt{font-size:11px;color:var(--soft,#6F7A64);margin-top:2px;word-break:break-all;white-space:pre-wrap}',
    '.aip-btn{display:block;width:100%;border:2px solid var(--ink,#20291F);border-radius:6px;font-family:inherit;',
    '  font-size:14px;font-weight:800;padding:11px 0;margin-top:11px;background:var(--green,#3C7A58);color:#fff;',
    '  letter-spacing:1px;box-shadow:0 4px 0 var(--greenD,#255038);transition:transform .06s,box-shadow .06s}',
    '.aip-btn:active{transform:translateY(3px);box-shadow:0 1px 0 var(--greenD,#255038)}',
    '.aip-btn[disabled]{opacity:.55;transform:none;box-shadow:0 4px 0 var(--greenD,#255038)}',
    '.aip-btn.g{background:var(--paper,#FFFCF0);color:var(--ink,#20291F);box-shadow:0 4px 0 #D5C5A3;margin-top:8px}',
    '.aip-btn.g:active{box-shadow:0 1px 0 #D5C5A3}',
    '.aip-concl{margin-top:11px;padding:10px 11px;border-radius:6px;background:#F7EFD8;border:1.5px solid rgba(32,41,31,.25);',
    '  font-size:12px;line-height:1.75}',
    '.aip-concl b{color:#B2452C}',
    '.aip-try{margin-top:14px;padding-top:12px;border-top:2px solid rgba(32,41,31,.18)}',
    '.aip-try[hidden]{display:none}',
    '.aip-in{width:100%;box-sizing:border-box;border:2px solid var(--ink,#20291F);border-radius:6px;padding:9px 10px;',
    '  font-family:inherit;font-size:16px;background:#fff;color:var(--ink,#20291F);',
    '-webkit-user-select:text;user-select:text}',
    '.aip-out{margin-top:9px;padding:9px 10px;border-radius:6px;background:#fff;border:1.5px solid rgba(32,41,31,.25);',
    '  font-size:12.5px;line-height:1.7;white-space:pre-wrap;word-break:break-word;min-height:20px}',
    '.aip-out[hidden]{display:none}',
    '.aip-meta{font-size:10.5px;color:var(--soft,#6F7A64);margin-top:6px}'
  ].join('');

  function injectCSS() {
    if (document.getElementById('aipStyle')) return;
    var st = document.createElement('style');
    st.id = 'aipStyle';
    st.textContent = CSS;
    document.head.appendChild(st);
  }

  /* ---------- DOM ---------- */

  var root = null;
  var N = {};

  function el(tag, cls, txt) {
    var d = document.createElement(tag);
    if (cls) d.className = cls;
    if (txt !== undefined) d.textContent = txt;
    return d;
  }

  function build() {
    if (root) return;
    injectCSS();

    root = el('div', 'aip');
    root.id = 'aipRoot';

    var card = el('div', 'aip-card');

    var h = el('div', 'aip-h');
    h.appendChild(el('span', '', 'AI 自检'));
    h.appendChild(el('span', 'aip-tag', '内测能力'));

    var s = el('div', 'aip-s');
    s.textContent = '先看这台手机能不能调平台模型，再看模型认不认图。跑一次约十几秒。';

    var list = el('div', '');
    list.id = 'aipList';

    var run = el('button', 'aip-btn', '跑一遍');
    run.type = 'button';
    run.id = 'aipRun';

    var close = el('button', 'aip-btn g', '收起来');
    close.type = 'button';
    close.id = 'aipClose';

    var concl = el('div', 'aip-concl');
    concl.id = 'aipConcl';
    concl.hidden = true;

    var tryBox = el('div', 'aip-try');
    tryBox.id = 'aipTry';
    tryBox.hidden = true;

    var label = el('div', '', '跟模型说一句');
    label.style.fontSize = '12.5px';
    label.style.fontWeight = '800';
    label.style.marginBottom = '7px';

    var input = el('input', 'aip-in');
    input.type = 'text';
    input.id = 'aipInput';
    input.placeholder = '比如：孩子写作业老走神，我该先改哪一步？';

    var send = el('button', 'aip-btn', '发给模型');
    send.type = 'button';
    send.id = 'aipSend';

    var out = el('div', 'aip-out');
    out.id = 'aipOut';
    out.hidden = true;

    var meta = el('div', 'aip-meta');
    meta.id = 'aipMeta';
    meta.hidden = true;

    tryBox.appendChild(label);
    tryBox.appendChild(input);
    tryBox.appendChild(send);
    tryBox.appendChild(out);
    tryBox.appendChild(meta);

    card.appendChild(h);
    card.appendChild(s);
    card.appendChild(list);
    card.appendChild(run);
    card.appendChild(close);
    card.appendChild(concl);
    card.appendChild(tryBox);
    root.appendChild(card);
    document.body.appendChild(root);

    N.list = list;
    N.run = run;
    N.concl = concl;
    N.try = tryBox;
    N.input = input;
    N.send = send;
    N.out = out;
    N.meta = meta;

    run.addEventListener('click', runAll);
    close.addEventListener('click', closePanel);
    send.addEventListener('click', sendFree);
    input.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') sendFree();
    });
    root.addEventListener('click', function (e) {
      if (e.target === root) closePanel();
    });
  }

  function openPanel() {
    build();
    root.className = 'aip on';
    if (!N.list.childNodes.length) seedRows();
  }

  function closePanel() {
    if (root) root.className = 'aip';
  }

  /* ---------- 行 ---------- */

  var KEYS = [
    ['xhs', 'window.xhs（容器 SDK）'],
    ['model', 'createModel("' + MODEL + '")'],
    ['text', '文本调用 generateText'],
    ['imgA', '图片 A：content[].image_url'],
    ['imgB', '图片 B：content[].image.source'],
    ['imgC', '图片 C：message.images[]']
  ];
  var ROW = {};

  function seedRows() {
    for (var i = 0; i < KEYS.length; i++) addRow(KEYS[i][0], KEYS[i][1], '待跑');
  }

  function addRow(key, name, note) {
    var row = el('div', 'aip-row');
    var dot = el('span', 'aip-d');
    var body = el('div', 'aip-b');
    var n = el('div', 'aip-n', name);
    var v = el('div', 'aip-vt', note);
    body.appendChild(n);
    body.appendChild(v);
    row.appendChild(dot);
    row.appendChild(body);
    N.list.appendChild(row);
    ROW[key] = { dot: dot, val: v };
  }

  function setRow(key, status, text, mono) {
    var r = ROW[key];
    if (!r) return;
    r.dot.className = 'aip-d' + (status ? ' ' + status : '');
    r.val.textContent = text;
    r.val.className = mono ? 'aip-v' : 'aip-vt';
  }

  /* ---------- 工具 ---------- */

  function describe(err) {
    if (!err) return '无返回';
    var parts = [];
    if (err.errMsg) parts.push(String(err.errMsg));
    if (err.errCode !== undefined && err.errCode !== null) parts.push('errCode=' + err.errCode);
    if (!parts.length && err.message) parts.push(String(err.message));
    if (!parts.length) parts.push(String(err).slice(0, 200));
    return parts.join(' ');
  }

  function codeOf(err) {
    var s = describe(err);
    if (s.indexOf('AI_NOT_ALLOWED') >= 0) return 'AI_NOT_ALLOWED';
    if (s.indexOf('AI_QUOTA_EXCEEDED') >= 0) return 'AI_QUOTA_EXCEEDED';
    if (s.indexOf('AI_CONTENT_BLOCKED') >= 0) return 'AI_CONTENT_BLOCKED';
    return '';
  }

  function pickText(res) {
    try {
      var c = res && res.choices && res.choices[0];
      var m = c && c.message;
      if (m && typeof m.content === 'string') return m.content.trim();
    } catch (e) {}
    return '';
  }

  function withTimeout(p, ms) {
    return new Promise(function (resolve, reject) {
      var done = false;
      var t = setTimeout(function () {
        if (done) return;
        done = true;
        reject({ errMsg: 'timeout：' + Math.round(ms / 1000) + ' 秒没返回' });
      }, ms);
      p.then(function (v) {
        if (done) return;
        done = true;
        clearTimeout(t);
        resolve(v);
      }, function (e) {
        if (done) return;
        done = true;
        clearTimeout(t);
        reject(e);
      });
    });
  }

  function makeChart() {
    var c = document.createElement('canvas');
    c.width = 160;
    c.height = 160;
    var g = c.getContext('2d');
    g.fillStyle = '#ffffff';
    g.fillRect(0, 0, 160, 160);
    g.fillStyle = '#111111';
    g.font = 'bold 104px sans-serif';
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillText('错', 80, 86);
    return c.toDataURL('image/jpeg', 0.85);
  }

  /* ---------- 全量自检 ---------- */

  function runAll() {
    if (busy) return;
    busy = true;
    N.run.disabled = true;
    N.run.textContent = '正在跑…';
    N.concl.hidden = true;
    N.concl.textContent = '';
    N.try.hidden = true;
    modelRef = null;

    var xhs = window.xhs || null;
    var ai = xhs && xhs.AI;

    if (!xhs) {
      setRow('xhs', 'fail', '没找到 window.xhs，可能不在小工具容器里');
      ['model', 'text', 'imgA', 'imgB', 'imgC'].forEach(function (k) { setRow(k, 'warn', '跳过'); });
      conclude('<b>不在容器里。</b>请在手机上的小红书 App 里打开这个小工具再试。');
      finish();
      return;
    }
    setRow('xhs', 'ok', '已注入');

    if (!ai || typeof ai.createModel !== 'function') {
      setRow('model', 'fail', 'window.xhs.AI 不存在或 createModel 不是函数');
      ['text', 'imgA', 'imgB', 'imgC'].forEach(function (k) { setRow(k, 'warn', '跳过'); });
      conclude('<b>容器里没有 AI 模块。</b>多半是创建小工具时没勾「AI 对话能力」，或者客户端版本太低。');
      finish();
      return;
    }

    try {
      modelRef = ai.createModel(MODEL);
      setRow('model', 'ok', '模型对象已创建');
    } catch (e) {
      setRow('model', 'fail', describe(e));
      ['text', 'imgA', 'imgB', 'imgC'].forEach(function (k) { setRow(k, 'warn', '跳过'); });
      conclude('模型建不起来，原因见上。把这张截图发给作者。');
      finish();
      return;
    }

    var t0 = Date.now();
    withTimeout(modelRef.generateText({
      messages: [
        { role: 'system', content: '你是测试助手，回答极简。' },
        { role: 'user', content: '只回复两个字：通了' }
      ],
      max_output_tokens: 20
    }), 40000).then(function (res) {
      var ms = Date.now() - t0;
      var text = pickText(res);
      var rid = (res && res.request_id) ? String(res.request_id) : '无';
      setRow('text', text ? 'ok' : 'warn',
        (text ? '返回「' + text.slice(0, 30) + '」· ' : '调用成功但 choices 为空 · ') + ms + 'ms\nrequest_id: ' + rid);
      return true;
    }, function (err) {
      var code = codeOf(err);
      var hint = '';
      if (code === 'AI_NOT_ALLOWED') hint = '\n→ 这个 appId 没开 AI 白名单';
      else if (code === 'AI_QUOTA_EXCEEDED') hint = '\n→ 今天的 100 次用完了';
      else if (code === 'AI_CONTENT_BLOCKED') hint = '\n→ 审核挡了，链路其实是通的';
      setRow('text', 'fail', describe(err) + hint, true);
      return code === 'AI_CONTENT_BLOCKED';
    }).then(function (canImage) {
      if (!canImage) {
        setRow('imgA', 'warn', '文本没通，图片跳过');
        setRow('imgB', 'warn', '跳过');
        setRow('imgC', 'warn', '跳过');
        conclude('文本这一步没过，先解决它，图片才有意义。把这张截图发给作者。');
        finish();
        return;
      }
      var dataUrl = makeChart();
      var pure = dataUrl.replace(/^data:image\/jpeg;base64,/, '');
      var q = '这张图里是什么字？只回一个字。';
      var tries = [
        ['imgA', [{ role: 'user', content: [
          { type: 'text', text: q },
          { type: 'image_url', image_url: { url: dataUrl } }
        ] }]],
        ['imgB', [{ role: 'user', content: [
          { type: 'text', text: q },
          { type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: pure } }
        ] }]],
        ['imgC', [{ role: 'user', content: q, images: [dataUrl] }]]
      ];
      var anyOk = false;
      var chain = Promise.resolve();
      tries.forEach(function (item) {
        chain = chain.then(function () {
          var tk = Date.now();
          return withTimeout(modelRef.generateText({ messages: item[1], max_output_tokens: 30 }), 40000)
            .then(function (res) {
              anyOk = true;
              setRow(item[0], 'ok', '有返回：「' + (pickText(res) || '(空)').slice(0, 30) + '」· ' + (Date.now() - tk) + 'ms');
            }, function (err) {
              setRow(item[0], 'fail', describe(err) + ' · ' + (Date.now() - tk) + 'ms', true);
            });
        });
      });
      chain.then(function () {
        if (anyOk) {
          conclude('<b>图片参数可能被接受。</b>要看模型是不是真认出了那个「错」字：认出了，拍照识别就能做；答非所问，等于不支持。');
        } else {
          conclude('<b>只能吃文本，喂不了图。</b>三种图片格式全被拒，拍照识别这条路走不通。');
        }
        N.try.hidden = false;
        finish();
      });
    });
  }

  /* ---------- 试用 ---------- */

  function sendFree() {
    var text = (N.input.value || '').trim();
    if (!text || !modelRef) return;
    N.send.disabled = true;
    N.send.textContent = '等模型回…';
    N.out.hidden = false;
    N.out.textContent = '…';
    N.meta.hidden = true;
    var t0 = Date.now();
    withTimeout(modelRef.generateText({
      messages: [
        { role: 'system', content: '你是一个克制、具体、不说教的小学家长陪读助手。回答限 120 字内，先给一个能今晚就做的动作，不评价孩子，不承诺提分。' },
        { role: 'user', content: text }
      ],
      max_output_tokens: 400,
      temperature: 0.6
    }), 45000).then(function (res) {
      var out = pickText(res);
      N.out.textContent = out || '（模型返回了空内容）';
      N.meta.hidden = false;
      N.meta.textContent = '耗时 ' + (Date.now() - t0) + 'ms · request_id ' + ((res && res.request_id) || '无');
      N.send.disabled = false;
      N.send.textContent = '再发一次';
    }, function (err) {
      N.out.textContent = '调用失败：' + describe(err);
      N.meta.hidden = true;
      N.send.disabled = false;
      N.send.textContent = '发给模型';
    });
  }

  function conclude(html) {
    N.concl.hidden = false;
    N.concl.innerHTML = html;
  }

  function finish() {
    busy = false;
    N.run.disabled = false;
    N.run.textContent = '再跑一遍';
    var card = root && root.firstChild;
    if (card && N.try && !N.try.hidden) {
      setTimeout(function () { card.scrollTop = card.scrollHeight; }, 80);
    }
  }

  /* ---------- 入口 ---------- */

  function bindEntry() {
    var brand = document.querySelector('.brand');
    if (!brand) return;
    brand.addEventListener('click', function () {
      var now = Date.now();
      if (now - LAST > 900) CLICKS = 0;
      LAST = now;
      CLICKS++;
      if (CLICKS >= 5) {
        CLICKS = 0;
        openPanel();
      }
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bindEntry);
  } else {
    bindEntry();
  }
})();