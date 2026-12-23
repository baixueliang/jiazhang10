/* AI 能力探测 · probe.js
   只做一件事：在真实容器里验证平台 AI（window.xhs.AI）是否可用、是否接受图片输入。
   结论会写进页面底部的「结论」区。
*/
(function () {
  'use strict';

  var MODEL = 'DeepSeek-V4.1-Flash-1017';
  var listEl = document.getElementById('list');
  var envEl = document.getElementById('env');
  var verdictEl = document.getElementById('verdict');
  var runBtn = document.getElementById('run');
  var againBtn = document.getElementById('again');

  var nodes = {};
  var busy = false;

  /* ---------- 结果渲染 ---------- */

  function ensure(key, name, note) {
    if (nodes[key]) return nodes[key];
    var row = document.createElement('div');
    row.className = 'row';

    var dot = document.createElement('span');
    dot.className = 'dot';

    var body = document.createElement('div');
    body.className = 'body';

    var nm = document.createElement('div');
    nm.className = 'name';
    nm.textContent = name;

    var dt = document.createElement('div');
    dt.className = 'detail';
    dt.textContent = note || '待检测';

    body.appendChild(nm);
    body.appendChild(dt);
    row.appendChild(dot);
    row.appendChild(body);
    listEl.appendChild(row);

    nodes[key] = { dot: dot, detail: dt };
    return nodes[key];
  }

  function set(key, status, text, mono) {
    var n = ensure(key, key);
    n.dot.className = 'dot' + (status && status !== 'pending' ? ' ' + status : '');
    n.detail.textContent = text;
    n.detail.className = 'detail' + (mono ? ' mono' : '');
  }

  function setNamed(key, name, status, text, mono) {
    ensure(key, name);
    set(key, status, text, mono);
  }

  function showVerdict(html) {
    verdictEl.hidden = false;
    verdictEl.innerHTML = html;
  }

  /* ---------- 工具 ---------- */

  function describe(err) {
    if (!err) return '无返回';
    var parts = [];
    if (err.errMsg) parts.push(String(err.errMsg));
    if (err.errCode !== undefined && err.errCode !== null) parts.push('errCode=' + err.errCode);
    if (!parts.length && err.message) parts.push(String(err.message));
    if (!parts.length) parts.push(String(err).slice(0, 240));
    return parts.join(' ');
  }

  function pickText(res) {
    try {
      var c = res && res.choices && res.choices[0];
      var m = c && c.message;
      if (m && typeof m.content === 'string') return m.content.trim();
    } catch (e) {}
    return '';
  }

  function codeOf(err) {
    var s = describe(err);
    if (s.indexOf('AI_NOT_ALLOWED') >= 0) return 'AI_NOT_ALLOWED';
    if (s.indexOf('AI_QUOTA_EXCEEDED') >= 0) return 'AI_QUOTA_EXCEEDED';
    if (s.indexOf('AI_CONTENT_BLOCKED') >= 0) return 'AI_CONTENT_BLOCKED';
    return '';
  }

  function withTimeout(promise, ms) {
    return new Promise(function (resolve, reject) {
      var done = false;
      var timer = setTimeout(function () {
        if (done) return;
        done = true;
        reject({ errMsg: 'timeout：超过 ' + Math.round(ms / 1000) + ' 秒没有返回' });
      }, ms);
      promise.then(function (v) {
        if (done) return;
        done = true;
        clearTimeout(timer);
        resolve(v);
      }, function (e) {
        if (done) return;
        done = true;
        clearTimeout(timer);
        reject(e);
      });
    });
  }

  function makeTestImage() {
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

  function readBuildVersion() {
    try {
      var xhs = window.xhs;
      var env = xhs && xhs.launchOptions && xhs.launchOptions.miniToolEnv;
      var v = env && env.buildVersion;
      if (typeof v === 'number' || typeof v === 'string') return String(v);
    } catch (e) {}
    return '未知';
  }

  function renderEnv() {
    var ua = '';
    try { ua = String(navigator.userAgent || ''); } catch (e) {}
    envEl.textContent = '客户端 buildVersion：' + readBuildVersion() + '\nUA：' + ua.slice(0, 150);
  }

  /* ---------- 检测流程 ---------- */

  function reset() {
    listEl.innerHTML = '';
    nodes = {};
    verdictEl.hidden = true;
    verdictEl.innerHTML = '';
  }

  function stepEnv() {
    var hasXhs = !!(window.xhs);
    var hasAI = !!(window.xhs && window.xhs.AI);
    var hasCreate = !!(window.xhs && window.xhs.AI && typeof window.xhs.AI.createModel === 'function');
    var hasStorage = !!(window.xhs && window.xhs.miniTool && typeof window.xhs.miniTool.getStorage === 'function');

    setNamed('xhs', 'window.xhs（容器 SDK）', hasXhs ? 'ok' : 'fail',
      hasXhs ? '已注入' : '没找到，可能不在小工具容器里，或客户端版本过低');
    setNamed('ai', 'window.xhs.AI（平台对话模型）', hasAI ? 'ok' : 'fail',
      hasAI ? '已注入' : '没找到这个命名空间');
    setNamed('create', 'AI.createModel', hasCreate ? 'ok' : 'fail',
      hasCreate ? '是函数' : '不是函数或不存在');
    setNamed('storage', 'miniTool.getStorage（顺带）', hasStorage ? 'ok' : 'warn',
      hasStorage ? '可用，后面存记录有地方放' : '不可用或版本低于 9.46');

    return { hasXhs: hasXhs, hasAI: hasAI, hasCreate: hasCreate };
  }

  async function testText(ai) {
    var model;
    try {
      model = ai.createModel(MODEL);
    } catch (e) {
      setNamed('model', 'createModel("' + MODEL + '")', 'fail', describe(e));
      return { ok: false, code: '', model: null };
    }
    setNamed('model', 'createModel("' + MODEL + '")', 'ok', '模型对象已创建');

    var t0 = Date.now();
    try {
      var res = await withTimeout(model.generateText({
        messages: [
          { role: 'system', content: '你是测试助手，回答极简。' },
          { role: 'user', content: '只回复两个字：通了' }
        ],
        max_output_tokens: 20
      }), 45000);
      var ms = Date.now() - t0;
      var text = pickText(res);
      var rid = (res && res.request_id) ? String(res.request_id) : '无';
      if (text) {
        setNamed('text', '文本调用 generateText', 'ok',
          '返回「' + text.slice(0, 40) + '」· ' + ms + 'ms\nrequest_id: ' + rid);
        return { ok: true, code: '', model: model };
      }
      setNamed('text', '文本调用 generateText', 'warn',
        '调用成功但 choices 为空 · ' + ms + 'ms\nrequest_id: ' + rid);
      return { ok: true, code: '', model: model };
    } catch (e) {
      var code = codeOf(e);
      var hint = '';
      if (code === 'AI_NOT_ALLOWED') hint = '\n→ 这个 appId 还没加白，内测接口调不通';
      else if (code === 'AI_QUOTA_EXCEEDED') hint = '\n→ 当天次数用完了（每人每天 100 次）';
      else if (code === 'AI_CONTENT_BLOCKED') hint = '\n→ 内容审核挡了，链路其实是通的';
      setNamed('text', '文本调用 generateText', 'fail',
        describe(e) + ' · ' + (Date.now() - t0) + 'ms' + hint, true);
      return { ok: false, code: code, model: model };
    }
  }

  async function tryImage(model, label, messages, key) {
    var t0 = Date.now();
    try {
      var res = await withTimeout(model.generateText({
        messages: messages,
        max_output_tokens: 30
      }), 45000);
      var text = pickText(res);
      setNamed(key, label, 'ok',
        '有返回：「' + (text || '(空)').slice(0, 40) + '」· ' + (Date.now() - t0) + 'ms');
      return { ok: true, text: text };
    } catch (e) {
      setNamed(key, label, 'fail', describe(e) + ' · ' + (Date.now() - t0) + 'ms', true);
      return { ok: false, text: '' };
    }
  }

  async function run() {
    if (busy) return;
    busy = true;
    runBtn.disabled = true;
    againBtn.disabled = true;
    runBtn.textContent = '正在检测…';
    againBtn.disabled = true;
    reset();
    renderEnv();

    var env = stepEnv();

    if (!env.hasAI || !env.hasCreate) {
      setNamed('text', '文本调用 generateText', 'fail', '前置不满足，跳过');
      setNamed('imgA', '图片测试（OpenAI 风格 image_url）', 'warn', '前置不满足，跳过');
      setNamed('imgB', '图片测试（base64 source 风格）', 'warn', '前置不满足，跳过');
      setNamed('imgC', '图片测试（message.images 风格）', 'warn', '前置不满足，跳过');
      showVerdict('<b>这个容器里没有 window.xhs.AI。</b>要么当前不是小工具容器，要么客户端版本过低。请在小红书 App 内重新打开本工具再测。');
      busy = false;
      runBtn.disabled = true;
      runBtn.textContent = '检测完成';
      againBtn.disabled = false;
      return;
    }

    var t = await testText(window.xhs.AI);

    var canTryImage = t.ok || t.code === 'AI_CONTENT_BLOCKED';
    if (!canTryImage) {
      setNamed('imgA', '图片测试（OpenAI 风格 image_url）', 'warn', '文本调用都没通，图片更不可能，跳过');
      setNamed('imgB', '图片测试（base64 source 风格）', 'warn', '跳过');
      setNamed('imgC', '图片测试（message.images 风格）', 'warn', '跳过');
      var why = t.code === 'AI_NOT_ALLOWED'
        ? 'AI 接口还没给这个 appId 加白（AI_NOT_ALLOWED），现在测图片没有意义。<b>先找平台加白</b>，加完再跑一次这个页面。'
        : (t.code === 'AI_QUOTA_EXCEEDED'
          ? '今天这台设备的调用次数用完了（AI_QUOTA_EXCEEDED），明天再跑一次。'
          : '文本调用失败，原因见上。把截图发我，我按错误码判断下一步。');
      showVerdict(why);
      busy = false;
      runBtn.disabled = true;
      runBtn.textContent = '检测完成';
      againBtn.disabled = false;
      return;
    }

    var dataUrl = makeTestImage();
    var pure = dataUrl.replace(/^data:image\/jpeg;base64,/, '');

    var probeMsg = '这张图里是什么字？只回一个字。';

    var mA = [{ role: 'user', content: [
      { type: 'text', text: probeMsg },
      { type: 'image_url', image_url: { url: dataUrl } }
    ] }];

    var mB = [{ role: 'user', content: [
      { type: 'text', text: probeMsg },
      { type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: pure } }
    ] }];

    var mC = [{ role: 'user', content: probeMsg, images: [dataUrl] }];

    var a = await tryImage(t.model, '图片测试 A：content[].image_url（data URI）', mA, 'imgA');
    var b = await tryImage(t.model, '图片测试 B：content[].image.source.base64', mB, 'imgB');
    var c = await tryImage(t.model, '图片测试 C：message.images[]', mC, 'imgC');

    var anyImage = a.ok || b.ok || c.ok;

    if (anyImage) {
      showVerdict('<b>图片输入可能可用。</b>至少有一种格式拿到了返回，把这张截图发我，我按能用的那种格式写正式方案。注意：即便参数不被拒，也要确认返回内容是否真的认出了图里的「错」字。');
    } else if (t.ok) {
      showVerdict('<b>结论：只能用文本，喂不了图片。</b>三种图片格式全被拒，说明这个模型接口只接受纯文本。所以「拍照识别错题」这条路走不通，得改成让家长输入文字（或者自己选错因）。');
    } else {
      showVerdict('文本能通、图片全拒的组合没出现，先看上面每一项的错误码。');
    }

    busy = false;
    runBtn.disabled = true;
    runBtn.textContent = '检测完成';
    againBtn.disabled = false;
  }

  runBtn.addEventListener('click', function () { run(); });
  againBtn.addEventListener('click', function () { if (!busy) run(); });

  /* 静态首屏：先铺出待检测项，JS 跑起来再改状态 */
  ensure('xhs', 'window.xhs（容器 SDK）', '待检测');
  ensure('ai', 'window.xhs.AI（平台对话模型）', '待检测');
  ensure('create', 'AI.createModel', '待检测');
  ensure('model', 'createModel("' + MODEL + '")', '待检测');
  ensure('text', '文本调用 generateText', '待检测');
  ensure('imgA', '图片测试 A：content[].image_url（data URI）', '待检测');
  ensure('imgB', '图片测试 B：content[].image.source.base64', '待检测');
  ensure('imgC', '图片测试 C：message.images[]', '待检测');
  ensure('storage', 'miniTool.getStorage（顺带）', '待检测');
  renderEnv();
})();