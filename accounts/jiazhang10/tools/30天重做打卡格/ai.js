/* 错题重做打卡格 · ai.js（3.9.0 自检版）
   作用：在真机容器里验证平台 AI 是否可用、是否接受图片输入。
   入口：连续点页头「十分钟家长 · 错题本」5 次。
   说明：本文件不改变打卡、花房、榜单任何既有逻辑；AI 不可用时不报错、不打扰。
*/
(function () {
  'use strict';

  var MODEL = 'DeepSeek-V4.1-Flash-1017';
  var CLICKS = 0;
  var LAST = 0;
  var busy = false;

  /* ---------- 样式 ---------- */

  var CSS = [
    '.aip{position:fixed;left:0;right:0;top:0;bottom:0;z-index:9999;display:none;background:rgba(31,26,18,.42)}',
    '.aip.on{display:block}',
    '.aip-card{position:absolute;left:10px;right:10px;bottom:10px;max-height:82vh;overflow:auto;',
    '  background:#FBF3E1;border:1px solid #D8CDB4;border-radius:14px;padding:16px 15px 18px;',
    '  box-shadow:0 -8px 28px rgba(40,30,10,.18);font-size:13px;line-height:1.6;color:#2F4A3A}',
    '.aip-h{font-size:15px;font-weight:800;letter-spacing:.5px}',
    '.aip-s{font-size:11.5px;color:#6B7A6C;margin-top:4px}',
    '.aip-row{display:flex;align-items:flex-start;padding:7px 0;border-bottom:1px dashed #E7DCC3}',
    '.aip-row:last-child{border-bottom:0}',
    '.aip-d{width:8px;height:8px;border-radius:50%;background:#CFC6B0;margin:7px 8px 0 0;flex:0 0 8px}',
    '.aip-d.ok{background:#3C7A58}.aip-d.fail{background:#A8553A}.aip-d.warn{background:#D9A13B}',
    '.aip-b{flex:1 1 auto;min-width:0}',
    '.aip-n{font-size:12.5px;font-weight:700}',
    '.aip-v{font-size:11px;color:#6B7A6C;margin-top:2px;word-break:break-all;white-space:pre-wrap;font-family:Menlo,Consolas,monospace}',
    '.aip-vt{font-size:11px;color:#6B7A6C;margin-top:2px;word-break:break-all;white-space:pre-wrap}',
    '.aip-btn{display:block;width:100%;border:0;border-radius:10px;font-family:inherit;font-size:14px;font-weight:700;',
    '  padding:12px 0;margin-top:12px;background:#2F4A3A;color:#FBF3E1;letter-spacing:1px}',
    '.aip-btn:active{background:#24382C}',
    '.aip-btn[disabled]{opacity:.55}',
    '.aip-btn.g{background:transparent;color:#2F4A3A;border:1px solid #C9BFA5;font-weight:600;margin-top:8px}',
    '.aip-btn.g:active{background:#F1E8D4}',
    '.aip-concl{margin-top:12px;padding:11px 12px;border-radius:11px;background:#F3EEDC;border:1px solid #E2D8BF;font-size:12px;line-height:1.75}',
    '.aip-concl b{color:#A8553A}'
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
  var nodes = {};

  function build() {
    if (root) return;
    injectCSS();

    root = document.createElement('div');
    root.className = 'aip';
    root.id = 'aipRoot';

    var card = document.createElement('div');
    card.className = 'aip-card';

    var h = document.createElement('div');
    h.className = 'aip-h';
    h.textContent = 'AI 自检';

    var s = document.createElement('div');
    s.className = 'aip-s';
    s.textContent = '验证这台手机上的小工具能不能调平台模型，以及模型能不能读图。跑一次约十秒。';

    var list = document.createElement('div');
    list.id = 'aipList';

    var run = document.createElement('button');
    run.type = 'button';
    run.className = 'aip-btn';
    run.id = 'aipRun';
    run.textContent = '跑一遍';

    var close = document.createElement('button');
    close.type = 'button';
    close.className = 'aip-btn g';
    close.id = 'aipClose';
    close.textContent = '收起来';

    var concl = document.createElement('div');
    concl.className = 'aip-concl';
    concl.id = 'aipConcl';
    concl.hidden = true;

    card.appendChild(h);
    card.appendChild(s);
    card.appendChild(list);
    card.appendChild(run);
    card.appendChild(close);
    card.appendChild(concl);
    root.appendChild(card);
    document.body.appendChild(root);

    nodes.list = list;
    nodes.run = run;
    nodes.concl = concl;

    run.addEventListener('click', function () { runAll(); });
    close.addEventListener('click', closePanel);
    root.addEventListener('click', function (e) {
      if (e.target === root) closePanel();
    });
  }

  function openPanel() {
    build();
    root.className = 'aip on';
    if (!nodes.list.childNodes.length) seedRows();
  }

  function closePanel() {
    if (root) root.className = 'aip';
  }

  /* ---------- 行 ---------- */

  var keys = [
    ['xhs', 'window.xhs（容器 SDK）'],
    ['model', 'createModel("' + MODEL + '")'],
    ['text', '文本调用 generateText'],
    ['imgA', '图片 A：content[].image_url'],
    ['imgB', '图片 B：content[].image.source'],
    ['imgC', '图片 C：message.images[]']
  ];
  var rowMap = {};

  function seedRows() {
    for (var i = 0; i < keys.length; i++) addRow(keys[i][0], keys[i][1], '待跑');
  }

  function addRow(key, name, note) {
    var row = document.createElement('div');
    row.className = 'aip-row';
    var dot = document.createElement('span');
    dot.className = 'aip-d';
    var body = document.createElement('div');
    body.className = 'aip-b';
    var n = document.createElement('div');
    n.className = 'aip-n';
    n.textContent = name;
    var v = document.createElement('div');
    v.className = 'aip-vt';
    v.textContent = note;
    body.appendChild(n);
    body.appendChild(v);
    row.appendChild(dot);
    row.appendChild(body);
    nodes.list.appendChild(row);
    rowMap[key] = { dot: dot, val: v };
  }

  function setRow(key, status, text, mono) {
    var r = rowMap[key];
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

  function testImage() {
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

  /* ---------- 检测 ---------- */

  function runAll() {
    if (busy) return;
    busy = true;
    nodes.run.disabled = true;
    nodes.run.textContent = '正在跑…';
    nodes.concl.hidden = true;
    nodes.concl.textContent = '';

    var xhs = window.xhs || null;
    var ai = xhs && xhs.AI;

    if (!xhs) {
      setRow('xhs', 'fail', '没找到 window.xhs，可能不在小工具容器里');
      setRow('model', 'warn', '跳过');
      setRow('text', 'warn', '跳过');
      setRow('imgA', 'warn', '跳过');
      setRow('imgB', 'warn', '跳过');
      setRow('imgC', 'warn', '跳过');
      conclude('<b>不在容器里。</b>请在手机上的小红书 App 里打开这个小工具再试。');
      finish();
      return;
    }

    setRow('xhs', 'ok', '已注入');

    if (!ai || typeof ai.createModel !== 'function') {
      setRow('model', 'fail', 'window.xhs.AI 不存在或 createModel 不是函数');
      setRow('text', 'warn', '跳过');
      setRow('imgA', 'warn', '跳过');
      setRow('imgB', 'warn', '跳过');
      setRow('imgC', 'warn', '跳过');
      conclude('<b>容器里没有 AI 模块。</b>多半是创建小工具时没勾「AI 对话能力」，或者手机客户端版本太低。');
      finish();
      return;
    }

    var model;
    try {
      model = ai.createModel(MODEL);
      setRow('model', 'ok', '模型对象已创建');
    } catch (e) {
      setRow('model', 'fail', describe(e));
      setRow('text', 'warn', '跳过');
      setRow('imgA', 'warn', '跳过');
      setRow('imgB', 'warn', '跳过');
      setRow('imgC', 'warn', '跳过');
      conclude('模型建不起来，原因见上。把这张截图发给作者。');
      finish();
      return;
    }

    var t0 = Date.now();
    withTimeout(model.generateText({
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
      else if (code === 'AI_QUOTA_EXCEEDED') hint = '\n→ 今天的次数用完了';
      else if (code === 'AI_CONTENT_BLOCKED') hint = '\n→ 审核挡了，链路其实是通的';
      setRow('text', 'fail', describe(err) + hint, true);
      return code === 'AI_CONTENT_BLOCKED';
    }).then(function (canImage) {
      if (!canImage) {
        setRow('imgA', 'warn', '文本没通，图片跳过');
        setRow('imgB', 'warn', '跳过');
        setRow('imgC', 'warn', '跳过');
        conclude('先解决文本调用，图片才有意义。把这张截图发给作者。');
        finish();
        return;
      }

      var dataUrl = testImage();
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
          return withTimeout(model.generateText({
            messages: item[1],
            max_output_tokens: 30
          }), 40000).then(function (res) {
            anyOk = true;
            setRow(item[0], 'ok', '有返回：「' + (pickText(res) || '(空)').slice(0, 30) + '」· ' + (Date.now() - tk) + 'ms');
          }, function (err) {
            setRow(item[0], 'fail', describe(err) + ' · ' + (Date.now() - tk) + 'ms', true);
          });
        });
      });

      chain.then(function () {
        if (anyOk) {
          conclude('<b>图片参数可能被接受。</b>要看模型是不是真认出了那个「错」字——如果它答对了，拍照识别就能做；如果它答非所问，等于不支持。');
        } else {
          conclude('<b>只能吃文本，喂不了图。</b>三种图片格式全被拒，拍照识别这条路走不通，改成家长填答案判错因。');
        }
        finish();
      });
    });
  }

  function conclude(html) {
    nodes.concl.hidden = false;
    nodes.concl.innerHTML = html;
  }

  function finish() {
    busy = false;
    nodes.run.disabled = false;
    nodes.run.textContent = '再跑一遍';
  }

  /* ---------- 入口：连点页头 5 次 ---------- */

  function bindEntry() {
    var kicker = document.querySelector('.kicker');
    if (!kicker) return;
    kicker.addEventListener('click', function (e) {
      if (e.target && e.target.id === 'skinBtn') return;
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