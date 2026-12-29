/* BookEdit IDE 前端逻辑
 * 运行在 Qt 5.12 QWebEngine（Chromium 69）中，通过 QWebChannel 与 Python 后端通信。
 * 仅使用 ES2018 语法，避免可选链、空值合并等新特性。
 */
(function () {
  'use strict';

  /* ======================== 基础工具 ======================== */
  function $(id) { return document.getElementById(id); }

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function clear(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function parseJSON(s) {
    if (s === null || s === undefined) return null;
    if (typeof s !== 'string') return s;
    try { return JSON.parse(s); } catch (e) { return null; }
  }

  /* 使用临时 textarea + execCommand 复制文本（兼容 QtWebEngine） */
  function copyText(text) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.left = '-9999px';
      ta.style.top = '0';
      document.body.appendChild(ta);
      ta.focus();
      ta.select();
      var ok = document.execCommand('copy');
      document.body.removeChild(ta);
      return ok;
    } catch (e) {
      return false;
    }
  }

  var toastTimer = null;
  function showToast(msg, kind) {
    var t = $('toast');
    if (!t) {
      t = el('div');
      t.id = 'toast';
      document.body.appendChild(t);
    }
    t.textContent = msg;
    t.className = 'show' + (kind ? ' ' + kind : '');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.className = ''; }, 2600);
  }

  /* ======================== 界面语言 ======================== */
  /* 后端持有当前语言（i18n.py），前端启动时通过 get_language 同步；
   * 切换语言后重新读取函数库、重绘静态文本与动态区域。 */
  function syncUiLanguage() {
    var i18n = window.__ideI18n;
    if (!i18n) return;
    try { i18n.setUiLanguage(state.language || 'zh_cn'); } catch (e) { }
  }

  /* ======================== 全局状态 ======================== */
  var state = {
    language: 'zh_cn',
    languages: [],
    currentDocName: null,
    bridge: null,
    connected: false,
    catalog: null,
    groupsById: {},
    funcByName: {},
    allFuncs: [],
    userNames: {},
    docCache: {},
    cm: null,
    samples: [],
    collapsed: {},
    running: false,
    runSeq: 0,
    currentRunId: null,
    picking: false,
    pickedElement: null,
    modal: null,
    saveTimer: null,
    hintTimer: null,
    popupTimer: null,
    popupName: null,
    pollTimer: null,
    docReqSeq: 0,
    /* ---- 编辑器偏好与脚本文件 ---- */
    lineWrapping: true,      // 自动换行（默认开启）
    indentGuides: true,      // 缩进参考线（默认开启）
    scriptName: '',
    scriptNameDefault: true,
    currentPath: '',         // 当前脚本关联的本地文件路径（空 = 尚未保存到文件）
    /* ---- 导入模块补全缓存 ---- */
    importAliases: {},       // 绑定名 -> 模块/对象路径（来自 import / from ... import）
    starImports: [],         // from xxx import * 的模块名列表
    localDefs: [],           // 当前脚本顶层的 def / class
    localDefMap: {},         // name -> true（用于高亮）
    localDefKinds: {},       // name -> '函数' | '类'
    moduleMembers: {},       // 模块路径 -> get_module_members 返回结果
    moduleFetching: {},      // 模块路径 -> Promise（正在请求）
    moduleWaiters: {},       // 模块路径 -> 等待回调列表
    importScanTimer: null,
    _importSig: null,
    _importDirty: true,
    _charW: null,
    hintAwaiting: false,     // 补全正在等待后端返回模块成员
  };

  /* ======================== 后端桥接调用 ======================== */
  function bcall(name) {
    var args = Array.prototype.slice.call(arguments, 1);
    return new Promise(function (resolve, reject) {
      if (!state.bridge) { reject(new Error(_([{kind: 'en', text: "Backend not connected yet"}, {kind: 'zh_cn', text: "后端尚未连接"}]))); return; }
      var fn = state.bridge[name];
      if (typeof fn !== 'function') { reject(new Error(_([{kind: 'en', text: "Backend is missing method:"}, {kind: 'zh_cn', text: "后端缺少方法："}]) + name)); return; }
      try {
        fn.apply(state.bridge, args.concat([function (reply) { resolve(parseJSON(reply)); }]));
      } catch (e) {
        reject(e);
      }
    });
  }

  function connectBridge() {
    if (state.connected) return;
    if (typeof QWebChannel === 'undefined' || typeof qt === 'undefined' || !qt.webChannelTransport) {
      setTimeout(connectBridge, 120);
      return;
    }
    new QWebChannel(qt.webChannelTransport, function (channel) {
      var b = channel.objects && channel.objects.bridge;
      if (!b) { setTimeout(connectBridge, 200); return; }
      state.bridge = b;
      state.connected = true;
      setupBridgeSignals();
      setConnectionState('ok', _([{kind: 'en', text: "Backend connected"}, {kind: 'zh_cn', text: "已连接后端"}]));
      initAfterBridge();
    });
  }

  function setupBridgeSignals() {
    state.bridge.run_finished.connect(function (payload) {
      onRunFinished(parseJSON(payload));
    });
    state.bridge.pick_hover.connect(function (payload) {
      onPickHover(parseJSON(payload));
    });
    state.bridge.pick_finished.connect(function (payload) {
      onPickFinished(parseJSON(payload));
    });
    state.bridge.state_changed.connect(function (payload) {
      applyState(parseJSON(payload));
    });
  }

  function setConnectionState(kind, text) {
    var node = $('st-conn');
    node.className = kind || '';
    node.textContent = text;
  }

  /* 从后端读取当前界面语言并应用到前端（启动与切换语言时调用） */
  function syncLanguageFromBackend() {
    if (!state.bridge) return Promise.resolve(state.language);
    return bcall('get_language').then(function (res) {
      if (res && res.ok) {
        state.language = res.language || 'zh_cn';
        state.languages = res.languages || [];
        syncUiLanguage();
        if (window.__ideI18n && window.__ideI18n.applyStaticI18n) {
          try { window.__ideI18n.applyStaticI18n(document); } catch (e) { }
        }
        renderLanguagePicker();
        renderWelcome();
      }
      return state.language;
    }).catch(function () { return state.language; });
  }

  /* 切换界面语言：先写后端（持久化），再重绘前端 */
  function changeLanguage(code) {
    if (!code || code === state.language) return;
    state.language = code;
    syncUiLanguage();
    if (window.__ideI18n && window.__ideI18n.applyStaticI18n) {
      try { window.__ideI18n.applyStaticI18n(document); } catch (e) { }
    }
    renderWelcome();
    if (state.scriptNameDefault) setScriptName('');
    if (state.connected) {
      setConnectionState('ok', _([{kind: 'en', text: "Backend connected"}, {kind: 'zh_cn', text: "已连接后端"}]));
    }
    if (!state.bridge) return;
    bcall('set_language', code).then(function () {
      state.docCache = {};
      refreshCatalog().then(function () {
        renderTree();
        if (state.currentDocName) showDocInPanel(state.currentDocName);
      });
      loadSamples();
      renderLanguagePicker();
      pollState();
    }).catch(function (e) { showToast(String(e), 'warn'); });
  }

  /* 工具栏语言选择列表（由后端 languages 构建） */
  function renderLanguagePicker() {
    var wrap = $('lang-menu');
    if (!wrap) return;
    var list = state.languages && state.languages.length ? state.languages : [
      { kind: 'zh_cn', name: '简体中文' }, { kind: 'en', name: 'English' }
    ];
    clear(wrap);
    list.forEach(function (item) {
      var node = el('div', 'menu-item' + (item.kind === state.language ? ' active' : ''),
        item.name || item.kind);
      node.setAttribute('data-kind', item.kind);
      node.addEventListener('click', function (ev) {
        ev.stopPropagation();
        wrap.classList.add('hidden');
        changeLanguage(item.kind);
      });
      wrap.appendChild(node);
    });
    var btn = $('btn-lang');
    if (btn) {
      var cur = null;
      list.forEach(function (item) { if (item.kind === state.language) cur = item; });
      btn.title = _([{kind: 'en', text: 'Switch interface language'},
                     {kind: 'zh_cn', text: '切换界面语言'}]);
      //btn.textContent = '🌐 ' + ((cur && cur.name) || state.language);
      btn.textContent = '🌐 ' + 'language';
    }
  }

  function initAfterBridge() {
    syncLanguageFromBackend().then(function () {
      return refreshCatalog();
    }).then(function () {
      restoreLastSession().then(function (restored) {
        loadSamples();
        if (!restored && !state.cm.getValue().trim()) {
          // 没有任何上次会话时才从示例里取初始脚本
          setTimeout(function () {
            if (!state.cm.getValue().trim() && state.samples.length) {
              applyLoadedScript(state.samples[0].code,
                _([{kind: 'en', text: "Example:"}, {kind: 'zh_cn', text: "示例："}]) + (state.samples[0].title || state.samples[0].id), '');
            }
          }, 200);
        }
      });
    });
    if (state.cm) scanImportsNow();
    pollState();
    if (state.pollTimer) clearInterval(state.pollTimer);
    state.pollTimer = setInterval(pollState, 1500);
  }

  /* 恢复上次会话：优先读取后端保存的 last_session.json（窗口关闭、重启
   * calibre 后都有效），没有时回退到浏览器 localStorage（旧版保存方式）。
   * 返回值 resolve(true/false) 表示是否恢复了内容。 */
  function restoreLastSession() {
    return bcall('get_last_script').then(function (sess) {
      if (sess && sess.ok && typeof sess.code === 'string' && sess.code.length) {
        applyLoadedScript(sess.code, sess.name || _([{kind: 'en', text: "Untitled script.py"}, {kind: 'zh_cn', text: "未命名脚本.py"}]), sess.path || '');
        setLineWrapping(sess.line_wrapping !== false, true);
        setIndentGuides(sess.indent_guides !== false, true);
        return true;
      }
      var saved = loadSavedScript();
      if (saved) {
        state.cm.setValue(saved);
        state.cm.clearHistory();
        markModified(false);
        return true;
      }
      return false;
    }).catch(function () {
      var saved = loadSavedScript();
      if (saved) {
        state.cm.setValue(saved);
        state.cm.clearHistory();
        markModified(false);
        return true;
      }
      return false;
    });
  }

  /* ======================== 函数库目录 ======================== */
  function refreshCatalog() {
    return bcall('get_catalog').then(function (cat) {
      if (!cat) return;
      state.catalog = cat;
      state.docCache = {};
      rebuildIndexes();
      renderTree();
      if (cat.load_errors && cat.load_errors.length) {
        console.error(_([{kind: 'en', text: "Function Library Load Error:"}, {kind: 'zh_cn', text: "函数库加载错误："}]), cat.load_errors.join('\n'));
      }
    }).catch(function (e) {
      console.error(_([{kind: 'en', text: "Failed to get function library"}, {kind: 'zh_cn', text: "获取函数库失败"}]), e);
    });
  }

  function rebuildIndexes() {
    state.groupsById = {};
    state.funcByName = {};
    state.allFuncs = [];
    state.userNames = {};
    var cat = state.catalog;
    if (!cat) return;
    (cat.groups || []).forEach(function (g) {
      state.groupsById[g.id] = g;
      g.functions.forEach(function (f) {
        state.funcByName[f.name] = f;
        state.allFuncs.push(f);
      });
    });
    (cat.user_functions || []).forEach(function (u) {
      state.userNames[u.name] = u;
    });
    refreshEditorOverlay();
  }

  /* 函数库更新后重建语法高亮 overlay（新增/删除了我的函数时颜色要跟着变） */
  function refreshEditorOverlay() {
    if (!state.cm) return;
    try {
      if (state._overlay) state.cm.removeOverlay(state._overlay);
    } catch (e) { }
    state._overlay = {
      token: function (stream) {
        var base = stream.baseToken();
        var btype = (base && base.type) || '';
        if (btype && (btype.indexOf('comment') >= 0 || btype.indexOf('string') >= 0)) {
          stream.next();
          return null;
        }
        var ch = stream.peek();
        if (ch && /[A-Za-z_]/.test(ch)) {
          var rest = stream.string.slice(stream.pos);
          var nsMatch = /^([A-Za-z_][A-Za-z0-9_]*)\s*\.\s*([A-Za-z_][A-Za-z0-9_]*)?/.exec(rest);
          if (nsMatch && (state.groupsById[nsMatch[1]] ||
              (state.importAliases && Object.prototype.hasOwnProperty.call(state.importAliases, nsMatch[1])))) {
            if (nsMatch[2] && state.funcByName[nsMatch[1] + '.' + nsMatch[2]]) {
              stream.pos += nsMatch[0].length;
              return 'ide-func';
            }
            stream.pos += nsMatch[0].length;
            return 'ide-ns';
          }
          var wordMatch = /^[A-Za-z_][A-Za-z0-9_]*/.exec(rest);
          if (wordMatch) {
            stream.pos += wordMatch[0].length;
            if (state.userNames[wordMatch[0]]) return 'ide-userfunc';
            if (state.localDefMap && state.localDefMap[wordMatch[0]]) return 'ide-userfunc';
            if (state.importAliases && Object.prototype.hasOwnProperty.call(state.importAliases, wordMatch[0])) {
              var boundTarget = state.importAliases[wordMatch[0]];
              if (boundTarget && (state.funcByName[boundTarget] || state.groupsById[boundTarget])) return 'ide-func';
              return 'ide-ns';
            }
            return null;
          }
        }
        stream.next();
        return null;
      },
      priority: 1
    };
    try { state.cm.addOverlay(state._overlay); } catch (e) { console.error(_([{kind: 'en', text: "addOverlay error"}, {kind: 'zh_cn', text: "addOverlay 出错"}]), e); }
  }

  function funcMatches(f, q) {
    if (!q) return true;
    var hay = (f.name + ' ' + f.title + ' ' + f.summary + ' ' + (f.group_title || '')).toLowerCase();
    return hay.indexOf(q) >= 0;
  }

  function renderTree() {
    var root = $('func-tree');
    var scrollTop = root.scrollTop;
    clear(root);
    var cat = state.catalog;
    if (!cat) {
      root.appendChild(el('div', 'tree-empty', _([{kind: 'en', text: "Loading function library…"}, {kind: 'zh_cn', text: "正在载入函数库…"}])));
      return;
    }
    var q = ($('func-search').value || '').trim().toLowerCase();
    var shown = 0;

    (cat.groups || []).forEach(function (g) {
      var funcs = g.functions.filter(function (f) { return funcMatches(f, q); });
      if (!funcs.length) return;
      shown += funcs.length;
      var collapsed = !q && state.collapsed[g.id];
      root.appendChild(buildGroupNode(g.id, g.title, funcs, collapsed, false));
    });

    // 我的函数
    var users = (cat.user_functions || []).filter(function (u) {
      if (!q) return true;
      return (u.name + ' ' + (u.summary || '')).toLowerCase().indexOf(q) >= 0;
    });
    shown += users.length;
    root.appendChild(buildUserGroupNode(users, !q && state.collapsed['__user__']));

    if (!shown) {
      root.appendChild(el('div', 'tree-empty', _([{kind: 'en', text: "No matching function"}, {kind: 'zh_cn', text: "没有匹配的函数"}])));
    }
    root.scrollTop = scrollTop;
  }

  function buildGroupNode(gid, title, funcs, collapsed, isUser) {
    var group = el('div', 'tree-group' + (collapsed ? ' collapsed' : ''));
    group.setAttribute('data-gid', gid);
    var head = el('div', 'tree-group-head');
    var caret = el('span', 'caret', collapsed ? '▸' : '▾');
    head.appendChild(caret);
    head.appendChild(el('span', 'g-title', title));
    head.appendChild(el('span', 'g-count', String(funcs.length)));
    if (isUser) {
      var add = el('span', 'g-add', '＋');
      add.title = _([{kind: 'en', text: "Create a new user function"}, {kind: 'zh_cn', text: "新建用户函数"}]);
      add.addEventListener('click', function (ev) { ev.stopPropagation(); newUserFunction(); });
      head.appendChild(add);
    }
    head.addEventListener('click', function () {
      var key = isUser ? '__user__' : gid;
      state.collapsed[key] = !state.collapsed[key];
      group.classList.toggle('collapsed');
      caret.textContent = group.classList.contains('collapsed') ? '▸' : '▾';
    });
    group.appendChild(head);

    var items = el('div', 'tree-items');
    funcs.forEach(function (f) {
      var item = el('div', 'tree-item');
      item.setAttribute('data-name', f.name);
      item.appendChild(el('span', 'ti-name', isUser ? f.name : (f.namespace + '.' + f.member)));
      item.appendChild(el('span', 'ti-title', f.title || ''));
      if (isUser) {
        var edit = el('span', 'ti-edit', '✎');
        edit.title = _([{kind: 'en', text: "Edit this function"}, {kind: 'zh_cn', text: "编辑此函数"}]);
        edit.addEventListener('click', function (ev) { ev.stopPropagation(); editUserFunction(f.name); });
        item.appendChild(edit);
        var del = el('span', 'ti-del', '×');
        del.title = _([{kind: 'en', text: "Delete this function"}, {kind: 'zh_cn', text: "删除此函数"}]);
        del.addEventListener('click', function (ev) { ev.stopPropagation(); deleteUserFunction(f.name); });
        item.appendChild(del);
      }
      item.addEventListener('click', function () {
        markSelectedFunction(f.name);
        showDocInPanel(f.name);
      });
      item.addEventListener('dblclick', function () {
        insertIntoEditor(f.name + '()');
      });
      items.appendChild(item);
    });
    group.appendChild(items);
    return group;
  }

  function buildUserGroupNode(users, collapsed) {
    var group = el('div', 'tree-group' + (collapsed ? ' collapsed' : ''));
    group.setAttribute('data-gid', '__user__');
    var head = el('div', 'tree-group-head');
    var caret = el('span', 'caret', collapsed ? '▸' : '▾');
    head.appendChild(caret);
    head.appendChild(el('span', 'g-title', _([{kind: 'en', text: "My Functions"}, {kind: 'zh_cn', text: "我的函数"}])));
    var add = el('span', 'g-add', '＋');
    add.title = _([{kind: 'en', text: "Create a new user function"}, {kind: 'zh_cn', text: "新建用户函数"}]);
    add.addEventListener('click', function (ev) { ev.stopPropagation(); newUserFunction(); });
    head.appendChild(add);
    head.appendChild(el('span', 'g-count', String(users.length)));
    head.addEventListener('click', function () {
      state.collapsed['__user__'] = !state.collapsed['__user__'];
      group.classList.toggle('collapsed');
      caret.textContent = group.classList.contains('collapsed') ? '▸' : '▾';
    });
    group.appendChild(head);

    var items = el('div', 'tree-items');
    if (!users.length) {
      items.appendChild(el('div', 'tree-empty', _([{kind: 'en', text: "No user functions yet: click ＋ or \"Save current script as my function\""}, {kind: 'zh_cn', text: "还没有用户函数：点击 ＋ 或「把当前脚本存为我的函数」"}])));
    }
    users.forEach(function (u) {
      var item = el('div', 'tree-item');
      item.setAttribute('data-name', u.name);
      item.appendChild(el('span', 'ti-name', u.name));
      item.appendChild(el('span', 'ti-title', u.summary || ''));
      var edit = el('span', 'ti-edit', '✎');
      edit.title = _([{kind: 'en', text: "Edit this function"}, {kind: 'zh_cn', text: "编辑此函数"}]);
      edit.addEventListener('click', function (ev) { ev.stopPropagation(); editUserFunction(u.name); });
      item.appendChild(edit);
      var del = el('span', 'ti-del', '×');
      del.title = _([{kind: 'en', text: "Delete this function"}, {kind: 'zh_cn', text: "删除此函数"}]);
      del.addEventListener('click', function (ev) { ev.stopPropagation(); deleteUserFunction(u.name); });
      item.appendChild(del);
      item.addEventListener('click', function () {
        markSelectedFunction(u.name);
        showDocInPanel(u.name);
      });
      item.addEventListener('dblclick', function () {
        insertIntoEditor(u.name + '()');
      });
      items.appendChild(item);
    });
    group.appendChild(items);
    return group;
  }

  function markSelectedFunction(name) {
    var items = $('func-tree').querySelectorAll('.tree-item');
    for (var i = 0; i < items.length; i++) {
      items[i].classList.toggle('selected', items[i].getAttribute('data-name') === name);
    }
  }

  /* ======================== 文档面板 ======================== */
  function getDoc(name) {
    if (state.docCache[name]) return Promise.resolve(state.docCache[name]);
    return bcall('get_doc', name).then(function (doc) {
      if (doc && !doc.error) state.docCache[name] = doc;
      return doc;
    }).catch(function () { return null; });
  }

  function showDocInPanel(name) {
    var seq = ++state.docReqSeq;
    state.currentDocName = name;
    return getDoc(name).then(function (doc) {
      if (seq !== state.docReqSeq) return;   // 丢弃过期响应
      if (!doc) return;
      if (doc.error) { renderDocError(doc.error); return; }
      renderDoc(doc);
    });
  }

  function renderDocError(msg) {
    var root = $('doc-content');
    clear(root);
    root.appendChild(el('div', 'doc-details', msg));
    $('doc-panel').scrollTop = 0;
  }

  function codeBlock(text, showCopy) {
    var box = el('div', 'doc-code');
    box.appendChild(document.createTextNode(text));
    if (showCopy) {
      var b = el('button', 'copy-btn', _([{kind: 'en', text: "Copy"}, {kind: 'zh_cn', text: "复制"}]));
      b.addEventListener('click', function (ev) {
        ev.stopPropagation();
        if (copyText(text)) {
          b.textContent = _([{kind: 'en', text: "Copied"}, {kind: 'zh_cn', text: "已复制"}]);
          setTimeout(function () { b.textContent = _([{kind: 'en', text: "Copy"}, {kind: 'zh_cn', text: "复制"}]); }, 1200);
        } else {
          b.textContent = _([{kind: 'en', text: "Failed"}, {kind: 'zh_cn', text: "失败"}]);
          setTimeout(function () { b.textContent = _([{kind: 'en', text: "Copy"}, {kind: 'zh_cn', text: "复制"}]); }, 1200);
        }
      });
      box.appendChild(b);
    }
    return box;
  }

  function renderDoc(doc) {
    var root = $('doc-content');
    clear(root);
    var wrap = el('div');

    var head = el('div', 'doc-head');
    head.appendChild(el('span', 'doc-title', doc.title || doc.name));
    if (doc.group_title) head.appendChild(el('span', 'doc-badge', doc.group_title));
    if (doc.is_user) head.appendChild(el('span', 'doc-badge user', _([{kind: 'en', text: "My Functions"}, {kind: 'zh_cn', text: "我的函数"}])));
    if (doc.modifies) head.appendChild(el('span', 'doc-badge warn', _([{kind: 'en', text: "⚠ Will modify the book"}, {kind: 'zh_cn', text: "⚠ 会修改书籍"}])));
    wrap.appendChild(head);
    wrap.appendChild(el('div', 'doc-fullname', doc.name));

    if (doc.signature) {
      wrap.appendChild(el('div', 'doc-section-title', _([{kind: 'en', text: "Signature"}, {kind: 'zh_cn', text: "签名"}])));
      wrap.appendChild(codeBlock(doc.signature, true));
    }
    if (doc.summary) {
      wrap.appendChild(el('div', 'doc-section-title', _([{kind: 'en', text: "Summary"}, {kind: 'zh_cn', text: "摘要"}])));
      wrap.appendChild(el('div', 'doc-details', doc.summary));
    }
    if (doc.details && doc.details !== doc.summary) {
      wrap.appendChild(el('div', 'doc-section-title', _([{kind: 'en', text: "Detailed Description"}, {kind: 'zh_cn', text: "详细说明"}])));
      wrap.appendChild(el('div', 'doc-details', doc.details));
    }
    if (doc.params && doc.params.length) {
      wrap.appendChild(el('div', 'doc-section-title', _([{kind: 'en', text: "Parameters"}, {kind: 'zh_cn', text: "参数"}])));
      var table = el('table', 'doc-params');
      var trh = el('tr');
      trh.appendChild(el('th', null, _([{kind: 'en', text: "Parameters"}, {kind: 'zh_cn', text: "参数"}])));
      trh.appendChild(el('th', null, _([{kind: 'en', text: "Type"}, {kind: 'zh_cn', text: "类型"}])));
      trh.appendChild(el('th', null, _([{kind: 'en', text: "Instructions"}, {kind: 'zh_cn', text: "说明"}])));
      table.appendChild(trh);
      doc.params.forEach(function (p) {
        var tr = el('tr');
        var td1 = el('td', 'p-name', p.name);
        tr.appendChild(td1);
        var td2 = el('td');
        td2.appendChild(el('span', 'p-type', p.type || ''));
        if (!p.required) {
          td2.appendChild(document.createTextNode(' '));
          td2.appendChild(el('span', 'p-opt', _([{kind: 'en', text: "Optional"}, {kind: 'zh_cn', text: "可选"}]) + (p.default !== null && p.default !== undefined ? _([{kind: 'en', text: "Default "}, {kind: 'zh_cn', text: "，默认 "}]) + JSON.stringify(p.default) : '')));
        }
        tr.appendChild(td2);
        tr.appendChild(el('td', null, p.desc || ''));
        table.appendChild(tr);
      });
      wrap.appendChild(table);
    }
    if (doc.returns || doc.returns_type) {
      wrap.appendChild(el('div', 'doc-section-title', _([{kind: 'en', text: "Return value"}, {kind: 'zh_cn', text: "返回值"}])));
      var ret = el('div', 'doc-ret');
      if (doc.returns_type) ret.appendChild(el('span', 'rt', doc.returns_type));
      if (doc.returns_type && doc.returns) ret.appendChild(document.createTextNode('  '));
      if (doc.returns) ret.appendChild(document.createTextNode(doc.returns));
      wrap.appendChild(ret);
    }
    if (doc.example) {
      wrap.appendChild(el('div', 'doc-section-title', _([{kind: 'en', text: "Example"}, {kind: 'zh_cn', text: "示例"}])));
      wrap.appendChild(codeBlock(doc.example, true));
      var ins = el('button', 'btn doc-inline-btn', _([{kind: 'en', text: "Insert into Editor"}, {kind: 'zh_cn', text: "插入到编辑器"}]));
      ins.addEventListener('click', function () { insertIntoEditor(doc.example); });
      wrap.appendChild(ins);
    }
    if (doc.raises) {
      wrap.appendChild(el('div', 'doc-section-title', _([{kind: 'en', text: "Exceptions that may be thrown"}, {kind: 'zh_cn', text: "可能抛出的异常"}])));
      wrap.appendChild(el('div', 'doc-details', doc.raises));
    }
    if (doc.code) {
      wrap.appendChild(el('div', 'doc-section-title', _([{kind: 'en', text: "Function Source Code"}, {kind: 'zh_cn', text: "函数源码"}])));
      wrap.appendChild(codeBlock(doc.code, true));
      var loadBtn = el('button', 'btn doc-inline-btn', _([{kind: 'en', text: "Load into editor"}, {kind: 'zh_cn', text: "载入到编辑器"}]));
      loadBtn.addEventListener('click', function () {
        applyLoadedScript(doc.code, doc.name + '.py', '');
      });
      wrap.appendChild(loadBtn);
    }
    root.appendChild(wrap);
    $('doc-panel').scrollTop = 0;
  }

  function renderWelcome() {
    var root = $('doc-content');
    clear(root);
    var w = el('div', 'doc-welcome');
    w.appendChild(el('h2', null, _([{kind: 'en', text: "BookEdit IDE Function documentation"}, {kind: 'zh_cn', text: "BookEdit IDE 函数文档"}])));
    w.appendChild(el('p', null, _([{kind: 'en', text: "Click a function in the function library on the left to view the full Chinese documentation here; in the editor, hover over the function name or bring up the autocomplete list, the documentation will also display automatically."}, {kind: 'zh_cn', text: "在左侧函数库中单击函数可在此查看完整中文文档；在编辑器中把光标停在函数名上，或调出补全列表时，也会自动显示文档。"}])));
    w.appendChild(el('div', 'doc-section-title', _([{kind: 'en', text: "Common operations"}, {kind: 'zh_cn', text: "常用操作"}])));
    var col = el('div', 'kcol');
    var rows = [
      ['Ctrl+Enter', _([{kind: 'en', text: "Run current script"}, {kind: 'zh_cn', text: "运行当前脚本"}])],
      ['Ctrl+S / Ctrl+O', _([{kind: 'en', text: "Save script to local file / Open script from local file"}, {kind: 'zh_cn', text: "保存脚本到本地文件 / 从本地文件打开脚本"}])],
      ['Ctrl+Space', _([{kind: 'en', text: "Manually trigger code completion"}, {kind: 'zh_cn', text: "手动调出代码补全"}])],
      ['Ctrl+/', _([{kind: 'en', text: "Comment / Uncomment selected lines"}, {kind: 'zh_cn', text: "注释 / 取消注释选中行"}])],
      ['Ctrl+F', _([{kind: 'en', text: "Search in the current script."}, {kind: 'zh_cn', text: "在当前脚本中查找"}])],
      [_([{kind: 'en', text: "Double-click function"}, {kind: 'zh_cn', text: "双击函数"}]), _([{kind: 'en', text: "Insert a function call at the cursor position."}, {kind: 'zh_cn', text: "在光标处插入函数调用"}])],
      [_([{kind: 'en', text: "Inspect Element"}, {kind: 'zh_cn', text: "审查元素"}]), _([{kind: 'en', text: "Pick the button/input box/action of bookedit and perform click, input, or send key"}, {kind: 'zh_cn', text: "拾取 bookedit 的按钮/输入框/动作，并执行点击、输入、发送按键"}])],
      [_([{kind: 'en', text: "My Functions"}, {kind: 'zh_cn', text: "我的函数"}]), _([{kind: 'en', text: "Save the script as a private function, which can later be called directly from any script."}, {kind: 'zh_cn', text: "把脚本保存为私有函数，之后可在任意脚本中直接调用"}])]
    ];
    rows.forEach(function (r) {
      var row = el('div', 'krow');
      row.appendChild(el('kbd', null, r[0]));
      row.appendChild(el('span', null, r[1]));
      col.appendChild(row);
    });
    w.appendChild(col);
    w.appendChild(el('div', 'doc-section-title', _([{kind: 'en', text: "Prompt."}, {kind: 'zh_cn', text: "提示"}])));
    w.appendChild(el('p', null, _([{kind: 'en', text: "Scripts can directly use the namespaces book, files, editor, ui, inspect, preview, toc, check, polish, text, html, app, native, dialog. For example: book.info(), files.read(name), native.boss(), html.load(text), dialog.pick_files(), dialog.reorder(...)."}, {kind: 'zh_cn', text: "脚本可直接使用 book、files、editor、ui、inspect、preview、toc、check、polish、text、html、app、native、dialog 这些命名空间。例如：book.info()、files.read(name)、native.boss()、html.load(text)、dialog.pick_files()、dialog.reorder(...)。"}])));
    root.appendChild(w);
    $('doc-panel').scrollTop = 0;
  }

  /* ======================== 编辑器 ======================== */
  var PY_KEYWORDS = [
    'and', 'as', 'assert', 'break', 'class', 'continue', 'def', 'del', 'elif', 'else',
    'except', 'False', 'finally', 'for', 'from', 'global', 'if', 'import', 'in', 'is',
    'lambda', 'None', 'nonlocal', 'not', 'or', 'pass', 'raise', 'return', 'True',
    'try', 'while', 'with', 'yield', 'print', 'range', 'len', 'enumerate', 'zip',
    'sorted', 'list', 'dict', 'set', 'tuple', 'str', 'int', 'float', 'bool', 'open',
    'isinstance', 'min', 'max', 'sum', 'any', 'all'
  ];

  function initEditor() {
    state.cm = CodeMirror.fromTextArea($('code'), {
      mode: 'python',
      theme: 'bookedit',
      lineNumbers: true,
      gutters: ['CodeMirror-linenumbers'],
      indentUnit: 4,
      tabSize: 4,
      indentWithTabs: false,
      matchBrackets: true,
      autoCloseBrackets: true,
      styleActiveLine: true,
      lineWrapping: state.lineWrapping,
      extraKeys: {
        'Ctrl-Enter': function () { runScript(); },
        'Cmd-Enter': function () { runScript(); },
        'Ctrl-Space': function (cm) { showHintNow(); },
        'Cmd-Space': function (cm) { showHintNow(); },
        'Ctrl-S': function (cm) { saveScriptToFile(); },
        'Cmd-S': function (cm) { saveScriptToFile(); },
        'Ctrl-O': function (cm) { importScriptFile(); },
        'Cmd-O': function (cm) { importScriptFile(); },
        'Ctrl-/': 'toggleComment',
        'Cmd-/': 'toggleComment',
        'Ctrl-F': 'find',
        'Cmd-F': 'find',
        'Tab': function (cm) {
          if (cm.somethingSelected()) cm.indentSelection('add');
          else cm.replaceSelection('    ', 'end');
        }
      }
    });

    state.cm.on('change', function (cm, change) {
      markModified(true);
      saveScriptSoon();
      hidePopup();
      scanImportsSoon();
      // 代码补全：基于同步触发的 change 事件（origin === '+input' 表示用户输入）。
      // 注意：不要依赖 inputRead 事件 —— 它由 CodeMirror 的 signalLater 通过
      // setTimeout 延迟派发，在 QtWebEngine 窗口失焦时会被节流，导致补全弹出很慢
      // 甚至不弹出。
      if (change && change.origin === '+input' && change.text && change.text.length) {
        var text = change.text[0] || '';
        if (text) {
          var last = text.charAt(text.length - 1);
          if (last === '.') {
            // 输入点号：立即弹出命名空间成员补全
            showHintNow();
          } else if (/[A-Za-z_]/.test(last)) {
            // 输入标识符字符：首次弹出补全；已有补全列表时由 show-hint 自行更新。
            // 若上次补全因等待后端返回模块成员而没显示出列表，需要重新触发以更新前缀
            var ca = cm.state.completionActive;
            if (!ca || (state.hintAwaiting && !ca.widget)) showHintNow();
          }
        }
      }
    });

    state.cm.on('renderLine', onRenderLine);
    state.cm.on('cursorActivity', onCursorActivity);
    state.cm.on('blur', function () { hidePopup(); });
    state.cm.on('endCompletion', function () { });

    var saved = loadSavedScript();
    if (saved) state.cm.setValue(saved);
  }

  function setScriptName(name) {
    state.scriptNameDefault = !name;
    state.scriptName = name || _([{kind: 'en', text: "Untitled script.py"}, {kind: 'zh_cn', text: "未命名脚本.py"}]);
    $('script-name').textContent = state.scriptName;
    $('script-name').title = state.currentPath || state.scriptName;
  }
  function markModified(flag) {
    var m = $('script-modified');
    if (flag) m.classList.remove('hidden'); else m.classList.add('hidden');
  }

  var STORAGE_KEY = 'bookedit_ide_script';
  function loadSavedScript() {
    try { return window.localStorage.getItem(STORAGE_KEY); } catch (e) { return null; }
  }
  var sessionSaveTimer = null;
  function saveScriptSoon() {
    clearTimeout(state.saveTimer);
    state.saveTimer = setTimeout(function () {
      try { window.localStorage.setItem(STORAGE_KEY, state.cm.getValue()); } catch (e) { /* 忽略 */ }
    }, 300);
    // 同时把会话保存到后端（窗口关闭后重新打开、重启 calibre 都能恢复）
    clearTimeout(sessionSaveTimer);
    sessionSaveTimer = setTimeout(function () {
      if (!state.bridge || !state.cm) return;
      bcall('save_last_script', state.cm.getValue(), state.scriptName,
            state.lineWrapping ? '1' : '0', state.currentPath,
            state.indentGuides ? '1' : '0').catch(function () { });
    }, 400);
  }

  /* 把一段脚本载入编辑器（不标记修改） */
  function applyLoadedScript(code, name, path) {
    state.currentPath = path || '';
    state.cm.setValue(code || '');
    state.cm.clearHistory();
    state.cm.setCursor(0, 0);
    setScriptName(name || _([{kind: 'en', text: "Untitled script.py"}, {kind: 'zh_cn', text: "未命名脚本.py"}]));
    markModified(false);
    scanImportsNow();
    saveScriptSoon();
  }

  /* 在光标处插入代码。
   * 按要求：不再自动在插入内容前面加换行（以前只要光标所在行有内容就会
   * 多出一个 '\n'，用户反馈双击函数库插入后“凭空多了一行”）。
   * 现在只把代码原样插在光标位置，需不需要换行由用户自己把光标移到目标行。
   */
  function insertIntoEditor(code) {
    if (!code) return;
    var cm = state.cm;
    cm.replaceSelection(code, 'end');
    cm.focus();
  }

  /* ======================== 自动换行 ======================== */
  function setLineWrapping(on, silent) {
    state.lineWrapping = !!on;
    state._charW = null;
    if (state.cm) state.cm.setOption('lineWrapping', !!on);
    var b = $('btn-wrap');
    if (b) b.classList.toggle('active-off', !on);
    if (!silent) {
      showToast(on ? _([{kind: 'en', text: "Word wrap enabled"}, {kind: 'zh_cn', text: "已开启自动换行"}]) : _([{kind: 'en', text: "Word wrap turned off"}, {kind: 'zh_cn', text: "已关闭自动换行"}]));
      saveScriptSoon();
    }
  }
  function toggleLineWrapping() {
    setLineWrapping(!state.lineWrapping, false);
  }

  /* ======================== 缩进参考线 ======================== */
  function lineIndentCols(text) {
    var cols = 0;
    var tabSize = 4;
    for (var i = 0; i < text.length; i++) {
      var ch = text.charAt(i);
      if (ch === ' ') cols++;
      else if (ch === '\t') cols += tabSize - (cols % tabSize);
      else break;
    }
    return cols;
  }

  function clearIndentGuides() {
    if (!state.cm) return;
    var wrap = state.cm.getWrapperElement();
    var nodes = wrap.querySelectorAll('.cm-indent-guide');
    for (var i = nodes.length - 1; i >= 0; i--) {
      if (nodes[i].parentNode) nodes[i].parentNode.removeChild(nodes[i]);
    }
  }

  function hasIndentGuide() {
    if (!state.cm) return false;
    return state.cm.getWrapperElement().querySelectorAll('.cm-indent-guide').length > 0;
  }

  /* CodeMirror 每次重建一行（renderLine）时，按该行缩进层级在 pre 中
   * 追加绝对定位的虚线参考线。只画到当前缩进之前的整层位置。 */
  function onRenderLine(cm, line, elt) {
    if (!state.indentGuides || !elt) return;
    var old = elt.querySelectorAll('.cm-indent-guide');
    for (var k = old.length - 1; k >= 0; k--) {
      if (old[k].parentNode) old[k].parentNode.removeChild(old[k]);
    }
    var text = line && line.text ? line.text : '';
    if (!text || !/\S/.test(text)) return;
    var cols = lineIndentCols(text);
    if (cols <= 0) return;
    var tabSize = cm.getOption('tabSize') || 4;
    if (!state._charW) state._charW = cm.defaultCharWidth();
    var charW = state._charW;
    var padLeft = 4; // codemirror.css 中 pre.CodeMirror-line 的左右内边距
    var frag = document.createDocumentFragment();
    for (var col = tabSize; col <= cols; col += tabSize) {
      var g = document.createElement('span');
      g.className = 'cm-indent-guide';
      g.style.left = (padLeft + col * charW - 1) + 'px';
      frag.appendChild(g);
    }
    elt.appendChild(frag);
  }

  function setIndentGuides(on, silent) {
    state.indentGuides = !!on;
    var b = $('btn-indent');
    if (b) b.classList.toggle('active-off', !on);
    if (state.cm) {
      if (!state.indentGuides) clearIndentGuides();
      // 在重绘前先测好等宽字符宽度，renderLine 里就不用再触发测量
      try { state._charW = state.cm.defaultCharWidth(); } catch (e) { state._charW = null; }
      state.cm.refresh();
    }
    if (!silent) {
      showToast(on ? _([{kind: 'en', text: "Indentation guide enabled"}, {kind: 'zh_cn', text: "已开启缩进参考线"}]) : _([{kind: 'en', text: "Indent guide turned off"}, {kind: 'zh_cn', text: "已关闭缩进参考线"}]));
      saveScriptSoon();
    }
  }
  function toggleIndentGuides() {
    setIndentGuides(!state.indentGuides, false);
  }

  /* ======================== 脚本文件：保存 / 导入 ======================== */
  function saveScriptToFile() {
    if (!state.bridge) { showToast(_([{kind: 'en', text: "Backend not connected yet"}, {kind: 'zh_cn', text: "后端尚未连接"}])); return; }
    var code = state.cm.getValue();
    var suggested = state.scriptName || _([{kind: 'en', text: "Untitled script.py"}, {kind: 'zh_cn', text: "未命名脚本.py"}]);
    if (state.currentPath) {
      // 已关联本地文件：直接覆盖保存
      bcall('save_script_file', state.currentPath, code).then(function (res) {
        if (!res || !res.ok) { showToast(_([{kind: 'en', text: "Save failed:"}, {kind: 'zh_cn', text: "保存失败："}]) + ((res && res.error) || _([{kind: 'en', text: "Unknown error"}, {kind: 'zh_cn', text: "未知错误"}])), 'warn'); return; }
        state.currentPath = res.path || state.currentPath;
        setScriptName(res.name || suggested);
        markModified(false);
        saveScriptSoon();
        showToast(_([{kind: 'en', text: "Saved to "}, {kind: 'zh_cn', text: "已保存到 "}]) + res.path);
      }).catch(function (e) { showToast(_([{kind: 'en', text: "Save failed:"}, {kind: 'zh_cn', text: "保存失败："}]) + e, 'warn'); });
      return;
    }
    bcall('export_script_dialog', code, suggested).then(function (res) {
      if (!res || res.cancelled) return;
      if (!res.ok) { showToast(_([{kind: 'en', text: "Save failed:"}, {kind: 'zh_cn', text: "保存失败："}]) + ((res && res.error) || _([{kind: 'en', text: "Unknown error"}, {kind: 'zh_cn', text: "未知错误"}])), 'warn'); return; }
      state.currentPath = res.path || '';
      setScriptName(res.name || suggested);
      markModified(false);
      saveScriptSoon();
      showToast(_([{kind: 'en', text: "Saved to "}, {kind: 'zh_cn', text: "已保存到 "}]) + res.path);
    }).catch(function (e) { showToast(_([{kind: 'en', text: "Save failed:"}, {kind: 'zh_cn', text: "保存失败："}]) + e, 'warn'); });
  }

  function importScriptFile() {
    if (!state.bridge) { showToast(_([{kind: 'en', text: "Backend not connected yet"}, {kind: 'zh_cn', text: "后端尚未连接"}])); return; }
    bcall('import_script_dialog').then(function (res) {
      if (!res || res.cancelled) return;
      if (!res.ok) { showToast(_([{kind: 'en', text: "Import failed:"}, {kind: 'zh_cn', text: "导入失败："}]) + ((res && res.error) || _([{kind: 'en', text: "Unknown error"}, {kind: 'zh_cn', text: "未知错误"}])), 'warn'); return; }
      applyLoadedScript(res.code || '', res.name || _([{kind: 'en', text: "Imported script.py"}, {kind: 'zh_cn', text: "导入的脚本.py"}]), res.path || '');
      showToast(_([{kind: 'en', text: "Imported "}, {kind: 'zh_cn', text: "已导入 "}]) + (res.path || res.name));
    }).catch(function (e) { showToast(_([{kind: 'en', text: "Import failed:"}, {kind: 'zh_cn', text: "导入失败："}]) + e, 'warn'); });
  }

  /* ======================== 代码补全 ======================== */
  /* 立刻弹出补全列表。
   * 注意：不能依赖 setTimeout 延迟触发 —— 在 QtWebEngine 中，窗口失焦时
   * 计时器会被节流（可能延迟 1 秒以上），补全弹出会明显变慢。
   * inputRead 事件由 CodeMirror 的 signalLater 在当前 operation 结束后发出，
   * 此时同步调用 showHint 是安全的。 */
  function showHintNow() {
    if (!state.cm || state.cm.somethingSelected()) return;
    try {
      state.cm.showHint({ hint: ideHint, completeSingle: false });
    } catch (e) { console.error(_([{kind: 'en', text: "showHint error"}, {kind: 'zh_cn', text: "showHint 出错"}]), e); }
  }

  function scheduleHint(delay) {
    clearTimeout(state.hintTimer);
    if (!delay) { showHintNow(); return; }
    state.hintTimer = setTimeout(showHintNow, delay);
  }

  function makeHintItem(text, title, docName, kind) {
    return {
      text: text,
      displayText: text,
      title: title || '',
      docName: docName || '',
      kind: kind || '',
      render: function (elt, data, cur) {
        var nameSpan = document.createElement('span');
        nameSpan.className = 'hint-name';
        nameSpan.textContent = cur.text;
        elt.appendChild(nameSpan);
        if (cur.kind) {
          var k = document.createElement('span');
          k.className = 'hint-kind';
          k.textContent = cur.kind;
          elt.appendChild(k);
        }
        if (cur.title) {
          var t = document.createElement('span');
          t.className = 'hint-title';
          t.textContent = cur.title;
          elt.appendChild(t);
        }
      }
    };
  }

  function hasVisibleCompletion() {
    var cm = state.cm;
    var ca = cm && cm.state && cm.state.completionActive;
    return !!(ca && ca.widget && ca.data && ca.data.list && ca.data.list.length);
  }

  /* ======================== 导入解析（import / from ... import） ======================== */
  function parseImportStmt(stmt, aliases, stars) {
    var m = /^import\s+(.+)$/.exec(stmt);
    if (m) {
      m[1].split(',').forEach(function (part) {
        part = part.trim();
        if (!part) return;
        var ma = /^([A-Za-z_][A-Za-z0-9_.]*?)(?:\s+as\s+([A-Za-z_][A-Za-z0-9_]*))?$/.exec(part);
        if (!ma) return;
        var mod = ma[1];
        if (ma[2]) aliases[ma[2]] = mod;
        else aliases[mod.split('.')[0]] = mod.split('.')[0];
      });
      return;
    }
    var mf = /^from\s+([A-Za-z_][A-Za-z0-9_.]*)\s+import\s+(.+)$/.exec(stmt);
    if (mf) {
      var pkg = mf[1];
      var names = mf[2].trim().replace(/^\(/, '').replace(/\)\s*$/, '');
      names.split(',').forEach(function (part) {
        part = part.trim();
        if (!part) return;
        if (part === '*') {
          if (stars.indexOf(pkg) < 0) stars.push(pkg);
          return;
        }
        var ma2 = /^([A-Za-z_][A-Za-z0-9_]*)(?:\s+as\s+([A-Za-z_][A-Za-z0-9_]*))?$/.exec(part);
        if (!ma2) return;
        var bind = ma2[2] || ma2[1];
        aliases[bind] = pkg + '.' + ma2[1];
      });
    }
  }

  function scanImportsNow() {
    if (!state.cm) return;
    var code = state.cm.getValue();
    var lines = code.split(/\r?\n/);
    var aliases = {};
    var stars = [];
    var localDefs = [];
    var localDefMap = {};
    var localDefKinds = {};
    var i = 0;
    while (i < lines.length) {
      var raw = lines[i];
      var stripped = raw.replace(/^\s+/, '');
      var md = /^\s*(?:async\s+)?def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(/.exec(raw);
      if (md && !localDefMap[md[1]]) {
        localDefs.push(md[1]); localDefMap[md[1]] = true; localDefKinds[md[1]] = _([{kind: 'en', text: "Function"}, {kind: 'zh_cn', text: "函数"}]);
      }
      var mc = /^\s*class\s+([A-Za-z_][A-Za-z0-9_]*)\s*[:(]/.exec(raw);
      if (mc && !localDefMap[mc[1]]) {
        localDefs.push(mc[1]); localDefMap[mc[1]] = true; localDefKinds[mc[1]] = _([{kind: 'en', text: "Class"}, {kind: 'zh_cn', text: "类"}]);
      }
      if (/^(?:import|from)\s/.test(stripped)) {
        var stmt = stripped;
        var guard = 0;
        while (i + 1 < lines.length && guard < 200 &&
               (stmt.indexOf('(') > stmt.lastIndexOf(')') || /\\\s*$/.test(stmt))) {
          i++;
          stmt = stmt.replace(/\\\s*$/, ' ') + ' ' + lines[i].replace(/^\s+/, '');
          guard++;
        }
        stmt = stmt.replace(/#.*$/, '').trim();
        try { parseImportStmt(stmt, aliases, stars); } catch (e) { }
      }
      i++;
    }
    var sig = JSON.stringify([aliases, stars, localDefs]);
    if (sig !== state._importSig) {
      state._importSig = sig;
      state.importAliases = aliases;
      state.starImports = stars;
      state.localDefs = localDefs;
      state.localDefMap = localDefMap;
      state.localDefKinds = localDefKinds;
      refreshEditorOverlay();
    }
    prefetchImports();
  }

  function scanImportsSoon() {
    state._importDirty = true;
    clearTimeout(state.importScanTimer);
    state.importScanTimer = setTimeout(function () {
      state._importDirty = false;
      scanImportsNow();
    }, 120);
  }

  /* ======================== 模块成员缓存请求 ======================== */
  function finishModuleFetch(target, res) {
    state.moduleMembers[target] = res || { ok: false, members: [], error: _([{kind: 'en', text: "Failed to read module members"}, {kind: 'zh_cn', text: "读取模块成员失败"}]) };
    delete state.moduleFetching[target];
    state.hintAwaiting = false;
    var ws = state.moduleWaiters[target] || [];
    delete state.moduleWaiters[target];
    for (var i = 0; i < ws.length; i++) {
      try { ws[i](state.moduleMembers[target]); } catch (e) { console.error(e); }
    }
  }

  function requestModuleMembers(target, onReady) {
    if (!target) return null;
    if (Object.prototype.hasOwnProperty.call(state.moduleMembers, target)) {
      return state.moduleMembers[target];
    }
    if (!state.bridge) return null;
    if (onReady) {
      if (!state.moduleWaiters[target]) state.moduleWaiters[target] = [];
      state.moduleWaiters[target].push(onReady);
    }
    if (!state.moduleFetching[target]) {
      state.moduleFetching[target] = true;
      bcall('get_module_members', target).then(function (res) {
        finishModuleFetch(target, res);
      }).catch(function (err) {
        finishModuleFetch(target, { ok: false, members: [], error: String(err || _([{kind: 'en', text: "Failed to read module members"}, {kind: 'zh_cn', text: "读取模块成员失败"}])) });
      });
    }
    return null;
  }

  function prefetchImports() {
    if (!state.bridge) return;
    var targets = [];
    Object.keys(state.importAliases).forEach(function (b) {
      var t = state.importAliases[b];
      if (t && targets.indexOf(t) < 0) targets.push(t);
    });
    state.starImports.forEach(function (p) {
      if (p && targets.indexOf(p) < 0) targets.push(p);
    });
    targets.slice(0, 32).forEach(function (t) {
      if (state.groupsById[t]) return;
      if (Object.prototype.hasOwnProperty.call(state.moduleMembers, t)) return;
      requestModuleMembers(t, null);
    });
  }

  function memberItemTitle(m) {
    if (m.summary) return m.summary;
    return m.signature || '';
  }

  function hintListFromGroup(group, prefixVal) {
    var prefixLow = prefixVal.toLowerCase();
    var out = [];
    group.functions.forEach(function (f) {
      var memberLow = f.member.toLowerCase();
      if (prefixLow && memberLow.indexOf(prefixLow) !== 0 && memberLow.indexOf(prefixLow) < 0) return;
      out.push(makeHintItem(f.member, f.title || '', f.name, ''));
    });
    out.sort(function (a, b) {
      var sa = a.text.toLowerCase().indexOf(prefixLow) === 0 ? 0 : 1;
      var sb = b.text.toLowerCase().indexOf(prefixLow) === 0 ? 0 : 1;
      if (sa !== sb) return sa - sb;
      return a.text < b.text ? -1 : (a.text > b.text ? 1 : 0);
    });
    return out.slice(0, 100);
  }

  function hintListFromModuleMembers(res, prefixVal) {
    if (!res || !res.ok || !res.members) return [];
    var prefixLow = prefixVal.toLowerCase();
    var entries = [];
    res.members.forEach(function (m) {
      var name = String(m.name || '');
      if (!name) return;
      var low = name.toLowerCase();
      if (prefixLow) {
        if (low.indexOf(prefixLow) !== 0 && low.indexOf(prefixLow) < 0) return;
      } else if (low.charAt(0) === '_') {
        return;
      }
      entries.push({ low: low, item: makeHintItem(name, memberItemTitle(m), '', m.kind || '') });
    });
    entries.sort(function (a, b) {
      var sa = a.low.indexOf(prefixLow) === 0 ? 0 : 1;
      var sb = b.low.indexOf(prefixLow) === 0 ? 0 : 1;
      if (sa !== sb) return sa - sb;
      return a.low < b.low ? -1 : (a.low > b.low ? 1 : 0);
    });
    return entries.slice(0, 200).map(function (x) { return x.item; });
  }

  /* 针对某个模块/命名空间/对象生成补全；成员尚未缓存时先发起异步请求，
   * 请求返回且光标位置未变时自动重新弹出补全列表。 */
  function hintForTarget(target, prefixVal, cur) {
    state.hintAwaiting = false;
    var fromPos = CodeMirror.Pos(cur.line, cur.ch - prefixVal.length);
    if (state.groupsById[target]) {
      var list0 = hintListFromGroup(state.groupsById[target], prefixVal);
      return list0.length ? { list: list0, from: fromPos, to: cur } : null;
    }
    if (Object.prototype.hasOwnProperty.call(state.moduleMembers, target)) {
      var list1 = hintListFromModuleMembers(state.moduleMembers[target], prefixVal);
      return list1.length ? { list: list1, from: fromPos, to: cur } : null;
    }
    if (!state.bridge) return null;
    state.hintAwaiting = true;
    requestModuleMembers(target, function () {
      var cm = state.cm;
      if (!cm) return;
      var c2 = cm.getCursor();
      if (c2.line !== cur.line) return;
      var before2 = (cm.getLine(c2.line) || '').slice(0, c2.ch);
      var ctx = enclosingFromImport(cm, c2, before2);
      if (ctx) {
        var mf = FROM_IMPORT_RE.exec(ctx);
        if (!mf || (mf[1] + '.' + (mf[2] || '')).indexOf(target.split('.')[0]) !== 0) {
          // 括号多行 from 导入：目标模块名相同即可
          if (!mf || mf[1] !== target.split('.')[0]) return;
        }
      } else {
        var ma = /([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)\s*\.\s*[A-Za-z0-9_]*$/.exec(before2);
        if (!ma) return;
        var chain2 = ma[1].split('.');
        var base2 = state.importAliases[chain2[0]];
        if (!base2) {
          if (chain2[0] !== target) return;
        } else if ((base2 + (chain2.length > 1 ? '.' + chain2.slice(1).join('.') : '')) !== target) {
          return;
        }
      }
      if (hasVisibleCompletion()) return;
      showHintNow();
    });
    return null;
  }

  var FROM_IMPORT_RE = /^\s*from\s+([A-Za-z_][A-Za-z0-9_.]*)\s+import\s+\(?\s*(?:[A-Za-z_][A-Za-z0-9_]*(?:\s+as\s+[A-Za-z_][A-Za-z0-9_]*)?\s*,\s*)*([A-Za-z_][A-Za-z0-9_]*)?$/;

  /* 处理多行括号导入：
     from os import (
         getcwd,
         ge
     )
     光标在括号内部时，把从 from 行到光标的文本拼成单行返回。 */
  function enclosingFromImport(cm, cur, before) {
    if (/^\s*from\s+/.test(before)) return before;
    var pieces = [before];
    for (var ln = cur.line - 1, steps = 0; ln >= 0 && steps < 40; ln--, steps++) {
      var lt = cm.getLine(ln) || '';
      pieces.unshift(lt);
      var m = /^\s*from\s+([A-Za-z_][A-Za-z0-9_.]*)\s+import\s*\(/.exec(lt);
      if (m) {
        var joined = pieces.join('\n');
        var open = 0;
        for (var k = 0; k < joined.length; k++) {
          var ch = joined.charAt(k);
          if (ch === '(') open++;
          else if (ch === ')') open--;
        }
        if (open > 0) return 'from ' + m[1] + ' import (' + joined.slice(m[0].length);
        return null;
      }
      if (/^\s*(?:import|from)\s/.test(lt) || /\S/.test(lt)) return null;
    }
    return null;
  }

  function ideHint(cm, options) {
    state.hintAwaiting = false;
    if (state._importDirty) {
      state._importDirty = false;
      clearTimeout(state.importScanTimer);
      scanImportsNow();
    }
    var cur = cm.getCursor();
    var line = cm.getLine(cur.line);
    var before = line.slice(0, cur.ch);
    var token = cm.getTokenAt(cur, true);
    if (token && token.type && (token.type.indexOf('comment') >= 0 || token.type.indexOf('string') >= 0)) {
      return null;
    }

    // 0) from pkg import 的成员补全（含括号多行写法）
    var mFromCtx = enclosingFromImport(cm, cur, before);
    if (mFromCtx) {
      var mFrom = FROM_IMPORT_RE.exec(mFromCtx);
      if (mFrom) return hintForTarget(mFrom[1], mFrom[2] || '', cur);
      return null;
    }

    // 1) 属性成员补全：内置命名空间 book.xxx，或导入模块/别名链 os.path.xxx
    var mAttr = /([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)\s*\.\s*([A-Za-z0-9_]*)$/.exec(before);
    if (mAttr) {
      var chain = mAttr[1].split('.');
      var prefixAttr = mAttr[2];
      if (chain.length === 1 && state.groupsById[chain[0]]) {
        return hintForTarget(chain[0], prefixAttr, cur);
      }
      var head = chain[0];
      if (Object.prototype.hasOwnProperty.call(state.importAliases, head)) {
        var base = state.importAliases[head];
        var target = base + (chain.length > 1 ? '.' + chain.slice(1).join('.') : '');
        return hintForTarget(target, prefixAttr, cur);
      }
      // 点在未知命名空间之后 → 不补全
      return null;
    }
    if (/\.\s*$/.test(before)) return null;

    // import 语句本身不做顶层补全（避免把模块名补成函数名）
    if (/^\s*(?:import|from)\s/.test(before)) return null;

    // 2) 顶层补全：内置完整名 + 用户函数 + 导入绑定 + 本地 def/class + 关键字
    var mTop = /([A-Za-z_][A-Za-z0-9_]*)$/.exec(before);
    var prefix = mTop ? mTop[1] : '';
    var prefixLow = prefix.toLowerCase();
    var fromTop = CodeMirror.Pos(cur.line, cur.ch - prefix.length);
    var listTop = [];

    state.allFuncs.forEach(function (f) {
      var nameLow = f.name.toLowerCase();
      var memberLow = (f.member || '').toLowerCase();
      var score;
      if (!prefixLow) score = 0;
      else if (nameLow.indexOf(prefixLow) === 0) score = 0;
      else if (memberLow.indexOf(prefixLow) === 0) score = 1;
      else if (nameLow.indexOf(prefixLow) >= 0) score = 2;
      else return;
      listTop.push({ score: score, name: nameLow, item: makeHintItem(f.name, f.title || '', f.name, '') });
    });
    (state.catalog && state.catalog.user_functions || []).forEach(function (u) {
      var nameLow = u.name.toLowerCase();
      var score;
      if (!prefixLow) score = 3;
      else if (nameLow.indexOf(prefixLow) === 0) score = 0;
      else if (nameLow.indexOf(prefixLow) >= 0) score = 2;
      else return;
      listTop.push({ score: score, name: nameLow, item: makeHintItem(u.name, u.summary || _([{kind: 'en', text: "My Functions"}, {kind: 'zh_cn', text: "我的函数"}]), u.name, '') });
    });
    // 导入绑定的名称（import xxx as yyy / from pkg import name as yyy）
    Object.keys(state.importAliases).forEach(function (bind) {
      var target = state.importAliases[bind];
      var low = bind.toLowerCase();
      var score;
      if (!prefixLow) score = 1;
      else if (low.indexOf(prefixLow) === 0) score = 0;
      else if (low.indexOf(prefixLow) >= 0) score = 2;
      else return;
      var known = state.funcByName[target];
      if (known) {
        listTop.push({ score: score, name: low, item: makeHintItem(bind, known.title || '', target, _([{kind: 'en', text: "Function"}, {kind: 'zh_cn', text: "函数"}])) });
      } else {
        listTop.push({ score: score, name: low, item: makeHintItem(bind, target, '', _([{kind: 'en', text: "Import"}, {kind: 'zh_cn', text: "导入"}])) });
      }
    });
    // 当前脚本里的顶层 def / class
    state.localDefs.forEach(function (name) {
      var low = name.toLowerCase();
      var score;
      if (!prefixLow) score = 2;
      else if (low.indexOf(prefixLow) === 0) score = 0;
      else if (low.indexOf(prefixLow) >= 0) score = 2;
      else return;
      listTop.push({ score: score, name: low, item: makeHintItem(name, _([{kind: 'en', text: "Current script"}, {kind: 'zh_cn', text: "当前脚本"}]), '', state.localDefKinds[name] || '') });
    });
    // from pkg import * 导入的成员
    state.starImports.forEach(function (pkg) {
      var members = [];
      if (state.groupsById[pkg]) {
        state.groupsById[pkg].functions.forEach(function (f) {
          members.push({ name: f.member, summary: f.title || '', kind: _([{kind: 'en', text: "Function"}, {kind: 'zh_cn', text: "函数"}]) });
        });
      } else {
        var res = state.moduleMembers[pkg];
        if (res && res.ok && res.members) members = res.members;
      }
      members.forEach(function (m) {
        var name = String(m.name || '');
        if (!name) return;
        if (!prefixLow && name.charAt(0) === '_') return;
        var low = name.toLowerCase();
        var score;
        if (!prefixLow) score = 3;
        else if (low.indexOf(prefixLow) === 0) score = 0;
        else if (low.indexOf(prefixLow) >= 0) score = 2;
        else return;
        listTop.push({ score: score, name: low, item: makeHintItem(name, memberItemTitle(m), '', m.kind || '') });
      });
    });
    if (prefixLow) {
      PY_KEYWORDS.forEach(function (kw) {
        if (kw.toLowerCase().indexOf(prefixLow) === 0) {
          listTop.push({ score: 4, name: kw, item: makeHintItem(kw, '', '', _([{kind: 'en', text: "Keyword"}, {kind: 'zh_cn', text: "关键字"}])) });
        }
      });
    }
    if (!listTop.length) return null;

    listTop.sort(function (a, b) {
      if (a.score !== b.score) return a.score - b.score;
      return a.name < b.name ? -1 : (a.name > b.name ? 1 : 0);
    });
    var seen = {};
    var list = [];
    for (var li = 0; li < listTop.length && list.length < 90; li++) {
      var it = listTop[li].item;
      if (seen[it.text]) continue;
      seen[it.text] = true;
      list.push(it);
    }
    if (!list.length) return null;
    return { list: list, from: fromTop, to: cur };
  }

  /* 补全列表导航时更新文档面板 */
  function showDocForActiveHint() {
    var cm = state.cm;
    if (!cm || !cm.state || !cm.state.completionActive) return;
    var ca = cm.state.completionActive;
    if (!ca.widget || !ca.data) return;
    var idx = ca.widget.selectedHint;
    if (idx === undefined || idx === null) return;
    var item = ca.data.list[idx];
    if (item && item.docName) {
      showDocInPanel(item.docName);
    }
  }

  /* ======================== 光标停留文档弹窗 ======================== */
  function wordAtCursor() {
    var cm = state.cm;
    if (!cm) return null;
    var cur = cm.getCursor();
    var line = cm.getLine(cur.line);
    if (!line) return null;
    var ch = cur.ch;
    var wend = ch;
    while (wend < line.length && /[A-Za-z0-9_]/.test(line.charAt(wend))) wend++;
    var wstart = ch;
    while (wstart > 0 && /[A-Za-z0-9_]/.test(line.charAt(wstart - 1))) wstart--;
    var word = line.slice(wstart, wend);
    if (!word) return null;

    var i = wstart - 1;
    while (i >= 0 && (line.charAt(i) === ' ' || line.charAt(i) === '\t')) i--;
    if (i >= 0 && line.charAt(i) === '.') {
      var j = i - 1;
      while (j >= 0 && (line.charAt(j) === ' ' || line.charAt(j) === '\t')) j--;
      var nsEnd = j + 1;
      while (j >= 0 && /[A-Za-z0-9_]/.test(line.charAt(j))) j--;
      var ns = line.slice(j + 1, nsEnd);
      var full = ns + '.' + word;
      if (state.funcByName[full]) return full;
    }
    if (state.userNames[word]) return word;
    return null;
  }

  function onCursorActivity() {
    clearTimeout(state.popupTimer);
    hidePopup();
    state.popupTimer = setTimeout(function () {
      if (!state.cm.hasFocus()) return;
      if (state.cm.state && state.cm.state.completionActive) return;
      var name = wordAtCursor();
      if (!name) { state.popupName = null; return; }
      if (state.popupName === name && !$('doc-popup').classList.contains('hidden')) return;
      getDoc(name).then(function (doc) {
        if (!doc || doc.error) return;
        if (wordAtCursor() !== name) return;
        state.popupName = name;
        showPopup(doc);
        showDocInPanel(name);
        markSelectedFunction(name);
      });
    }, 350);
  }

  function hidePopup() {
    var p = $('doc-popup');
    if (p) p.classList.add('hidden');
  }

  function showPopup(doc) {
    var popup = $('doc-popup');
    clear(popup);
    var head = el('div', 'dp-head');
    head.appendChild(el('span', 'dp-title', doc.title || doc.name));
    if (doc.group_title) head.appendChild(el('span', 'dp-group', doc.group_title));
    if (doc.modifies) head.appendChild(el('span', 'dp-warn', _([{kind: 'en', text: "⚠ Will modify the book"}, {kind: 'zh_cn', text: "⚠ 会修改书籍"}])));
    popup.appendChild(head);
    popup.appendChild(el('div', 'dp-sig', doc.signature || ''));
    popup.appendChild(el('div', 'dp-summary', doc.summary || ''));
    if (doc.details && doc.details !== doc.summary) {
      var more = doc.details;
      if (more.length > 240) more = more.slice(0, 240) + '…';
      popup.appendChild(el('div', 'dp-more', more));
    }
    popup.classList.remove('hidden');

    // 定位：光标下方，放不下则放到上方
    var cm = state.cm;
    var coords = cm.cursorCoords(null, 'local');
    var rect = cm.getWrapperElement().getBoundingClientRect();
    var pw = popup.offsetWidth;
    var ph = popup.offsetHeight;
    var x = rect.left + coords.left + 16;
    var y = rect.top + coords.bottom + 8;
    if (x + pw > window.innerWidth - 8) x = window.innerWidth - pw - 8;
    if (x < 4) x = 4;
    if (y + ph > window.innerHeight - 26) y = rect.top + coords.top - ph - 8;
    if (y < 4) y = 4;
    popup.style.left = Math.round(x) + 'px';
    popup.style.top = Math.round(y) + 'px';
  }

  /* ======================== 运行与控制台 ======================== */
  function switchConsoleTab(name) {
    var tabs = document.querySelectorAll('.ctab');
    for (var i = 0; i < tabs.length; i++) {
      tabs[i].classList.toggle('active', tabs[i].getAttribute('data-tab') === name);
    }
    var panes = document.querySelectorAll('.console-pane');
    for (var j = 0; j < panes.length; j++) {
      panes[j].classList.toggle('active', panes[j].id === 'console-' + name);
    }
  }

  function setRunning(flag) {
    state.running = flag;
    var b = $('btn-run');
    b.disabled = flag;
    b.textContent = flag ? _([{kind: 'en', text: "Running…"}, {kind: 'zh_cn', text: "运行中…"}]) : _([{kind: 'en', text: "▶ run"}, {kind: 'zh_cn', text: "▶ 运行"}]);
  }

  function runScript() {
    if (!state.bridge) { showToast(_([{kind: 'en', text: "Backend not connected yet"}, {kind: 'zh_cn', text: "后端尚未连接"}])); return; }
    if (state.running) return;
    var code = state.cm.getValue();
    state.runSeq += 1;
    state.currentRunId = String(state.runSeq);
    setRunning(true);
    var info = $('console-info');
    info.className = 'console-info';
    info.textContent = _([{kind: 'en', text: "Running…"}, {kind: 'zh_cn', text: "运行中…"}]);
    bcall('run_code', code, state.currentRunId).catch(function (e) {
      onRunFinished({ id: state.currentRunId, ok: false, stdout: '', result: '', error: String(e), traceback: '', duration: 0, warnings: [] });
    });
  }

  function onRunFinished(payload) {
    if (!payload) return;
    if (state.currentRunId && payload.id !== undefined && String(payload.id) !== String(state.currentRunId)) return;
    setRunning(false);

    var out = payload.stdout || '';
    if (payload.warnings && payload.warnings.length) {
      var ws = payload.warnings.map(function (w) { return _([{kind: 'en', text: "[Tip] "}, {kind: 'zh_cn', text: "[提示] "}]) + w; }).join('\n');
      out = out ? (out + (out.slice(-1) === '\n' ? '' : '\n') + ws) : ws;
    }
    $('console-out').textContent = out;
    $('console-result').textContent = payload.result || '';
    var errText = '';
    if (!payload.ok) {
      if (payload.error) errText += payload.error;
      if (payload.traceback) errText += (errText ? '\n\n' : '') + payload.traceback;
      if (payload.stderr) errText += '\n\n' + payload.stderr;
    } else if (payload.stderr) {
      errText = payload.stderr;
    }
    $('console-error').textContent = errText;

    var info = $('console-info');
    var dur = (typeof payload.duration === 'number') ? (' ' + payload.duration.toFixed(2) + 's') : '';

    // 标签上的错误/结果徽标
    var errTab = document.querySelector('.ctab[data-tab="error"]');
    var resTab = document.querySelector('.ctab[data-tab="result"]');
    errTab.textContent = _([{kind: 'en', text: "Error"}, {kind: 'zh_cn', text: "错误"}]);
    resTab.textContent = _([{kind: 'en', text: "Result"}, {kind: 'zh_cn', text: "结果"}]);
    if (!payload.ok) {
      info.className = 'console-info fail';
      info.textContent = (payload.stopped ? _([{kind: 'en', text: "⏹ debugging stopped"}, {kind: 'zh_cn', text: "⏹ 调试已停止"}]) : _([{kind: 'en', text: "✗ Execution failed"}, {kind: 'zh_cn', text: "✗ 执行失败"}])) + dur;
      if (errText && !payload.stopped) errTab.appendChild(el('span', 'ctab-badge', '!'));
      if (!payload.stopped) switchConsoleTab('error');
    } else {
      info.className = 'console-info ok';
      info.textContent = _([{kind: 'en', text: "✓ Execution successful"}, {kind: 'zh_cn', text: "✓ 执行成功"}]) + dur;
      if (payload.result) resTab.appendChild(el('span', 'ctab-badge', '•'));
      if (payload.result) switchConsoleTab('result');
      else switchConsoleTab('out');
    }
  }

  function clearConsole() {
    $('console-out').textContent = '';
    $('console-result').textContent = '';
    $('console-error').textContent = '';
    $('console-info').textContent = '';
    $('console-info').className = 'console-info';
  }

  /* ======================== 元素审查 ======================== */
  function startPick() {
    if (!state.bridge) { showToast(_([{kind: 'en', text: "Backend not connected yet"}, {kind: 'zh_cn', text: "后端尚未连接"}])); return; }
    if (state.picking) return;
    state.picking = true;
    $('pick-bar').classList.remove('hidden');
    $('btn-pick').classList.add('active');
    $('pick-bar').querySelector('.pick-text').textContent = _([{kind: 'en', text: "Picking up controls in bookedit... Move the mouse over the target control and click; press Esc or click \"Cancel\" to exit"}, {kind: 'zh_cn', text: "正在拾取 bookedit 中的控件…… 将鼠标移到目标控件上并单击；按 Esc 或点击「取消」退出"}]);
    bcall('start_pick').then(function (res) {
      if (res && res.ok === false) {
        state.picking = false;
        hidePickBar();
        showToast(_([{kind: 'en', text: "Cannot start picking:"}, {kind: 'zh_cn', text: "无法开始拾取："}]) + (res.error || _([{kind: 'en', text: "Unknown error"}, {kind: 'zh_cn', text: "未知错误"}])));
      }
    }).catch(function (e) {
      state.picking = false;
      hidePickBar();
      showToast(_([{kind: 'en', text: "Cannot start picking:"}, {kind: 'zh_cn', text: "无法开始拾取："}]) + e);
    });
  }

  function cancelPick() {
    if (!state.bridge) return;
    bcall('cancel_pick').catch(function () { });
  }

  function hidePickBar() {
    $('pick-bar').classList.add('hidden');
    $('btn-pick').classList.remove('active');
  }

  function onPickHover(payload) {
    if (!state.picking || !payload || !payload.element) return;
    var e = payload.element;
    var text = _([{kind: 'en', text: "Hover:"}, {kind: 'zh_cn', text: "悬停："}]) + e['class'];
    if (e.text) text += '  「' + String(e.text).slice(0, 30) + '」';
    text += '  →  ' + e.selector;
    var node = $('pick-bar').querySelector('.pick-text');
    if (node) node.textContent = text + _([{kind: 'en', text: "   (Click to select, Esc or right-click to cancel)"}, {kind: 'zh_cn', text: "   （单击选中，Esc 或右键取消）"}]);
  }

  function onPickFinished(payload) {
    state.picking = false;
    hidePickBar();
    if (!payload || payload.cancelled || !payload.element) {
      return;
    }
    state.pickedElement = payload.element;
    renderInspectElement(payload.element);
    $('inspect-overlay').classList.remove('hidden');
  }

  function renderInspectElement(e) {
    $('ip-empty').classList.add('hidden');
    $('ip-element').classList.remove('hidden');
    $('ip-sub').textContent = e['class'] + (e.text ? '  「' + String(e.text).slice(0, 24) + '」' : '');

    var grid = $('ip-grid');
    clear(grid);
    function row(k, v, hl) {
      if (v === undefined || v === null || v === '') return;
      grid.appendChild(el('span', 'k', k));
      grid.appendChild(el('span', 'v' + (hl ? ' hl' : ''), String(v)));
    }
    row(_([{kind: 'en', text: "Class name"}, {kind: 'zh_cn', text: "类名"}]), e['class'], true);
    row(_([{kind: 'en', text: "Object name"}, {kind: 'zh_cn', text: "对象名"}]), e.objectName);
    row(_([{kind: 'en', text: "Text"}, {kind: 'zh_cn', text: "文本"}]), e.text);
    row(_([{kind: 'en', text: "Current value"}, {kind: 'zh_cn', text: "当前值"}]), e.value);
    row(_([{kind: 'en', text: "Prompt."}, {kind: 'zh_cn', text: "提示"}]), e.tooltip);
    row(_([{kind: 'en', text: "Window"}, {kind: 'zh_cn', text: "窗口"}]), e.window);
    row(_([{kind: 'en', text: "Type"}, {kind: 'zh_cn', text: "类型"}]), e.kind);
    if (e.action) row(_([{kind: 'en', text: "Action"}, {kind: 'zh_cn', text: "动作"}]), 'sid=' + (e.action.sid || '') + _([{kind: 'en', text: "  Text="}, {kind: 'zh_cn', text: "  文本="}]) + (e.action.text || ''));
    row(_([{kind: 'en', text: "Geometry"}, {kind: 'zh_cn', text: "几何"}]), e.geometry ? e.geometry.join(', ') : '');
    row(_([{kind: 'en', text: "Status"}, {kind: 'zh_cn', text: "状态"}]), (e.enabled ? _([{kind: 'en', text: "Available"}, {kind: 'zh_cn', text: "可用"}]) : _([{kind: 'en', text: "Disabled"}, {kind: 'zh_cn', text: "已禁用"}])) + ' / ' + (e.visible ? _([{kind: 'en', text: "Visible"}, {kind: 'zh_cn', text: "可见"}]) : _([{kind: 'en', text: "Invisible"}, {kind: 'zh_cn', text: "不可见"}])));
    row(_([{kind: 'en', text: "Path"}, {kind: 'zh_cn', text: "路径"}]), e.path);

    $('ip-selector').value = e.selector || '';

    var chips = $('ip-selectors');
    clear(chips);
    (e.selectors || []).forEach(function (s) {
      var chip = el('span', 'ip-chip' + (s.selector === e.selector ? ' active' : ''), s.label + '：' + s.selector);
      chip.title = _([{kind: 'en', text: "Use this selector"}, {kind: 'zh_cn', text: "使用该选择器"}]);
      chip.addEventListener('click', function () {
        $('ip-selector').value = s.selector;
        var all = chips.querySelectorAll('.ip-chip');
        for (var i = 0; i < all.length; i++) all[i].classList.remove('active');
        chip.classList.add('active');
      });
      chips.appendChild(chip);
    });

    // 默认动作：按钮/动作 → click；输入控件 → set_text；其它 → focus
    var actionSel = $('ip-action');
    if (e.kind === 'input') actionSel.value = 'set_text';
    else if (e.kind === 'check') actionSel.value = 'click';
    else if (e.kind === 'action' || e.kind === 'button') actionSel.value = 'click';
    else actionSel.value = 'focus';
    $('ip-arg').value = e.kind === 'input' ? (e.value || '') : '';
    updateInspectArgUI();
    $('ip-result').textContent = '';
    $('ip-result').className = '';
  }

  function updateInspectArgUI() {
    var action = $('ip-action').value;
    var argField = $('ip-arg-field');
    var keyChips = $('ip-key-chips');
    clear(keyChips);
    var argInput = $('ip-arg');
    if (action === 'click' || action === 'trigger' || action === 'focus') {
      argField.classList.add('hidden');
      keyChips.classList.add('hidden');
      return;
    }
    argField.classList.remove('hidden');
    if (action === 'send_key') {
      argInput.placeholder = _([{kind: 'en', text: "Key sequence, e.g., Ctrl+S"}, {kind: 'zh_cn', text: "按键序列，例如 Ctrl+S"}]);
      keyChips.classList.remove('hidden');
      ['Ctrl+S', 'Ctrl+Z', 'Ctrl+Y', 'Ctrl+F', 'Ctrl+T', 'F5', 'F7', 'Alt+F7',
       'Return', 'Tab', 'Escape', 'Up', 'Down', 'Left', 'Right', 'Backspace', 'Delete'].forEach(function (k) {
        var chip = el('span', 'ip-chip', k);
        chip.addEventListener('click', function () { argInput.value = k; });
        keyChips.appendChild(chip);
      });
    } else if (action === 'set_checked') {
      argInput.placeholder = _([{kind: 'en', text: "true or false"}, {kind: 'zh_cn', text: "true 或 false"}]);
      keyChips.classList.remove('hidden');
      ['true', 'false'].forEach(function (k) {
        var chip = el('span', 'ip-chip', k);
        chip.addEventListener('click', function () { argInput.value = k; });
        keyChips.appendChild(chip);
      });
    } else {
      argInput.placeholder = action === 'set_text' ? _([{kind: 'en', text: "Text to set"}, {kind: 'zh_cn', text: "要设置的文本"}]) : _([{kind: 'en', text: "Text to type"}, {kind: 'zh_cn', text: "要键入的文本"}]);
      keyChips.classList.add('hidden');
    }
  }

  function inspectResult(text, ok) {
    var node = $('ip-result');
    node.textContent = text;
    node.className = ok ? 'ok' : 'fail';
  }

  function inspectRunAction() {
    var sel = $('ip-selector').value.trim();
    var action = $('ip-action').value;
    var arg = $('ip-arg').value;
    if (!sel) { inspectResult(_([{kind: 'en', text: "Please enter a selector"}, {kind: 'zh_cn', text: "请输入选择器"}]), false); return; }
    bcall('do_action', sel, action, arg).then(function (res) {
      if (res && res.ok) inspectResult('✓ ' + (res.detail || _([{kind: 'en', text: "Executed"}, {kind: 'zh_cn', text: "已执行"}])), true);
      else inspectResult('✗ ' + ((res && res.error) || _([{kind: 'en', text: "Execution failed"}, {kind: 'zh_cn', text: "执行失败"}])), false);
    }).catch(function (e) {
      inspectResult('✗ ' + e, false);
    });
  }

  function inspectInsertCode() {
    var sel = $('ip-selector').value.trim();
    var action = $('ip-action').value;
    var arg = $('ip-arg').value;
    if (!sel) { showToast(_([{kind: 'en', text: "Please pick a control or fill in the selector first"}, {kind: 'zh_cn', text: "请先拾取控件或填写选择器"}])); return; }
    var selLit = JSON.stringify(sel);
    var code;
    if (action === 'click') code = 'inspect.click(' + selLit + ')';
    else if (action === 'trigger') code = 'inspect.trigger(' + selLit + ')';
    else if (action === 'set_text') code = 'inspect.set_text(' + selLit + ', ' + JSON.stringify(arg) + ')';
    else if (action === 'type_text') code = 'inspect.type_text(' + selLit + ', ' + JSON.stringify(arg) + ')';
    else if (action === 'send_key') code = 'inspect.send_key(' + selLit + ', ' + JSON.stringify(arg) + ')';
    else if (action === 'set_checked') {
      var truthy = /^(true|1|yes|on|是|真)$/i.test(String(arg).trim());
      code = 'inspect.set_checked(' + selLit + ', ' + (truthy ? 'True' : 'False') + ')';
    }
    else if (action === 'focus') code = 'inspect.focus(' + selLit + ')';
    else return;
    insertIntoEditor(code);
    showToast(_([{kind: 'en', text: "Inserted code into editor"}, {kind: 'zh_cn', text: "已插入代码到编辑器"}]));
  }

  function closeInspect() {
    $('inspect-overlay').classList.add('hidden');
  }

  /* ======================== 我的函数 ======================== */
  function openModal(opts) {
    $('modal-title').textContent = opts.title || '';
    var fieldsRoot = $('modal-fields');
    clear(fieldsRoot);
    var inputs = {};
    (opts.fields || []).forEach(function (f) {
      var wrap = el('div', 'mfield');
      wrap.appendChild(el('label', null, f.label || f.key));
      var input = (f.type === 'textarea') ? document.createElement('textarea') : document.createElement('input');
      if (f.type !== 'textarea') input.type = f.type || 'text';
      input.value = f.value || '';
      if (f.placeholder) input.placeholder = f.placeholder;
      input.spellcheck = false;
      wrap.appendChild(input);
      if (f.hint) wrap.appendChild(el('div', 'mhint', f.hint));
      fieldsRoot.appendChild(wrap);
      inputs[f.key] = input;
    });
    var errNode = $('modal-error');
    errNode.classList.add('hidden');
    errNode.textContent = '';
    $('modal-ok').textContent = opts.okText || _([{kind: 'en', text: "OK"}, {kind: 'zh_cn', text: "确定"}]);
    $('modal-ok').disabled = false;
    $('modal-mask').classList.remove('hidden');
    state.modal = { opts: opts, inputs: inputs };
    var first = fieldsRoot.querySelector('input, textarea');
    if (first) { first.focus(); if (first.select) first.select(); }
  }

  function closeModal() {
    $('modal-mask').classList.add('hidden');
    state.modal = null;
  }

  function showModalError(msg) {
    var n = $('modal-error');
    n.textContent = msg;
    n.classList.remove('hidden');
  }

  function confirmModal() {
    if (!state.modal) return;
    var m = state.modal;
    var vals = {};
    Object.keys(m.inputs).forEach(function (k) { vals[k] = m.inputs[k].value; });
    var res;
    try {
      res = m.opts.onOk ? m.opts.onOk(vals) : null;
    } catch (e) {
      showModalError(String(e));
      return;
    }
    if (res && typeof res.then === 'function') {
      var okBtn = $('modal-ok');
      okBtn.disabled = true;
      res.then(function (err) {
        okBtn.disabled = false;
        if (err) showModalError(String(err)); else closeModal();
      }, function (e) {
        okBtn.disabled = false;
        showModalError(String(e));
      });
    } else if (res) {
      showModalError(String(res));
    } else {
      closeModal();
    }
  }

  function newUserFunction() {
    openModal({
      title: _([{kind: 'en', text: "Create a new user function"}, {kind: 'zh_cn', text: "新建用户函数"}]),
      fields: [
        { key: 'name', label: _([{kind: 'en', text: "Function Name"}, {kind: 'zh_cn', text: "函数名称"}]), type: 'text', value: '', placeholder: _([{kind: 'en', text: "For example, my_helper"}, {kind: 'zh_cn', text: "例如 my_helper"}]),
          hint: _([{kind: 'en', text: "Can only contain letters, numbers, and underscores, and cannot start with a number; the script must have a top-level def with the same name"}, {kind: 'zh_cn', text: "只能包含字母、数字、下划线，且不能以数字开头；脚本中必须有同名顶层 def"}]) },
        { key: 'desc', label: _([{kind: 'en', text: "Chinese description"}, {kind: 'zh_cn', text: "中文描述"}]), type: 'textarea', value: '', placeholder: _([{kind: 'en', text: "What this function does (will appear in the function library)"}, {kind: 'zh_cn', text: "这个函数做什么（会显示在函数库中）"}]) }
      ],
      okText: _([{kind: 'en', text: "Create"}, {kind: 'zh_cn', text: "创建"}]),
      onOk: function (vals) {
        var name = vals.name.trim();
        if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(name) || name.indexOf('__') === 0) {
          return _([{kind: 'en', text: "Invalid function name: can only contain letters, numbers, and underscores, cannot start with a number or double underscore."}, {kind: 'zh_cn', text: "函数名不合法：只能包含字母、数字、下划线，不能以数字或双下划线开头"}]);
        }
        if (state.userNames[name]) {
          return _([{kind: 'en', text: "A user function with the same name already exists:"}, {kind: 'zh_cn', text: "已存在同名用户函数："}]) + name + _([{kind: 'en', text: "(Can click ✎ to edit it in \"My Functions\" on the left)"}, {kind: 'zh_cn', text: "（可在左侧「我的函数」中点击 ✎ 编辑它）"}]);
        }
        var desc = vals.desc.trim() || _([{kind: 'en', text: "User-defined function."}, {kind: 'zh_cn', text: "用户自定义函数"}]);
        var tpl = 'def ' + name + '(*args, **kwargs):\n' +
          '    """' + desc.replace(/"""/g, '\'\'\'') + '"""\n' +
          _([{kind: 'en', text: "    # Write your functions here (you can directly call functions under book / files / editor / ui / inspect / preview / toc / check / polish / text / html / app)\n"}, {kind: 'zh_cn', text: "    # 在这里编写你的函数（可直接调用 book / files / editor / ui / inspect / preview / toc / check / polish / text / html / app 下的函数）\n"}]) +
          '    return None\n';
        state.cm.setValue(tpl);
        state.cm.clearHistory();
        state.currentPath = '';
        setScriptName(name + '.py');
        markModified(false);
        saveScriptSoon();
        showToast(_([{kind: 'en', text: "Template loaded: After finishing the function, click 'Save Current Script as My Function'"}, {kind: 'zh_cn', text: "已载入模板：写完函数后点击「把当前脚本存为我的函数」"}]));
        return null;
      }
    });
  }

  function saveCurrentAsFunction() {
    var code = state.cm.getValue();
    if (!code.trim()) { showToast(_([{kind: 'en', text: "No script content in the editor"}, {kind: 'zh_cn', text: "编辑器里没有脚本内容"}])); return; }
    var m = /^def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(/m.exec(code);
    var suggested = m ? m[1] : '';
    var currentName = ($('script-name').textContent || '').replace(/\.py$/, '');
    if (!suggested && /^[A-Za-z_][A-Za-z0-9_]*$/.test(currentName)) suggested = currentName;

    openModal({
      title: _([{kind: 'en', text: "Save as my function"}, {kind: 'zh_cn', text: "保存为我的函数"}]),
      fields: [
        { key: 'name', label: _([{kind: 'en', text: "Function Name"}, {kind: 'zh_cn', text: "函数名称"}]), type: 'text', value: suggested, placeholder: _([{kind: 'en', text: "For example, my_helper"}, {kind: 'zh_cn', text: "例如 my_helper"}]),
          hint: _([{kind: 'en', text: "Name of the user function; the script must include a top-level def with the same name (otherwise, after saving it cannot be directly called in the script)."}, {kind: 'zh_cn', text: "用户函数的名称；脚本中必须包含同名顶层 def（否则保存后无法在脚本中直接调用）"}]) },
        { key: 'desc', label: _([{kind: 'en', text: "Chinese description"}, {kind: 'zh_cn', text: "中文描述"}]), type: 'textarea', value: '', placeholder: _([{kind: 'en', text: "What this function does (will appear in the function library)"}, {kind: 'zh_cn', text: "这个函数做什么（会显示在函数库中）"}]) }
      ],
      okText: _([{kind: 'en', text: "Save"}, {kind: 'zh_cn', text: "保存"}]),
      onOk: function (vals) {
        var name = vals.name.trim();
        if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(name) || name.indexOf('__') === 0) {
          return _([{kind: 'en', text: "Invalid function name: can only contain letters, numbers, and underscores, cannot start with a number or double underscore."}, {kind: 'zh_cn', text: "函数名不合法：只能包含字母、数字、下划线，不能以数字或双下划线开头"}]);
        }
        var desc = vals.desc.trim();
        return bcall('save_user_function', name, code, desc).then(function (res) {
          if (!res || !res.ok) return (res && res.error) || _([{kind: 'en', text: "Save failed"}, {kind: 'zh_cn', text: "保存失败"}]);
          return refreshCatalog().then(function () {
            setScriptName(name + '.py');
            markModified(false);
            showToast(res.warning ? (_([{kind: 'en', text: "Saved, but:"}, {kind: 'zh_cn', text: "已保存，但："}]) + res.warning) : _([{kind: 'en', text: "Saved to 'My Functions'"}, {kind: 'zh_cn', text: "已保存到「我的函数」"}]), res.warning ? 'warn' : '');
            return null;
          });
        });
      }
    });
  }

  function editUserFunction(name) {
    bcall('read_user_function', name).then(function (res) {
      if (!res || !res.ok) { showToast(_([{kind: 'en', text: "Read failed:"}, {kind: 'zh_cn', text: "读取失败："}]) + ((res && res.error) || '')); return; }
      state.cm.setValue(res.code);
      state.cm.clearHistory();
      state.currentPath = '';
      setScriptName(name + '.py');
      markModified(false);
      saveScriptSoon();
      showToast(_([{kind: 'en', text: "User function loaded "}, {kind: 'zh_cn', text: "已载入用户函数 "}]) + name + _([{kind: 'en', text: "After modification, click \"Save as My Function\" to overwrite"}, {kind: 'zh_cn', text: "，修改后点击「存为我的函数」覆盖保存"}]));
    });
  }

  function deleteUserFunction(name) {
    openModal({
      title: _([{kind: 'en', text: "Delete user function"}, {kind: 'zh_cn', text: "删除用户函数"}]),
      fields: [],
      okText: _([{kind: 'en', text: "Delete"}, {kind: 'zh_cn', text: "删除"}]),
      onOk: function () {
        return bcall('delete_user_function', name).then(function (res) {
          if (!res || !res.ok) return (res && res.error) || _([{kind: 'en', text: "Deletion failed"}, {kind: 'zh_cn', text: "删除失败"}]);
          return refreshCatalog().then(function () {
            showToast(_([{kind: 'en', text: "Deleted user function "}, {kind: 'zh_cn', text: "已删除用户函数 "}]) + name);
            return null;
          });
        });
      }
    });
    // 在字段区显示提示文字
    var fieldsRoot = $('modal-fields');
    fieldsRoot.appendChild(el('div', 'doc-details', _([{kind: 'en', text: "Are you sure you want to delete the user function '"}, {kind: 'zh_cn', text: "确定要删除用户函数「"}]) + name + _([{kind: 'en', text: "\"? This action cannot be undone."}, {kind: 'zh_cn', text: "」吗？此操作不可撤销。"}])));
  }

  /* ======================== 示例 ======================== */
  function loadSamples() {
    return bcall('get_samples').then(function (res) {
      state.samples = (res && res.samples) || [];
      renderSamplesMenu();
    }).catch(function () { state.samples = []; renderSamplesMenu(); });
  }

  function renderSamplesMenu() {
    var menu = $('samples-menu');
    clear(menu);
    if (!state.samples.length) {
      menu.appendChild(el('div', 'menu-item', _([{kind: 'en', text: "(No example)"}, {kind: 'zh_cn', text: "（无示例）"}])));
      return;
    }
    state.samples.forEach(function (s) {
      var item = el('div', 'menu-item');
      item.appendChild(el('div', 'mi-title', s.title || s.id));
      if (s.description) item.appendChild(el('div', 'mi-desc', s.description));
      item.addEventListener('click', function () {
        menu.classList.add('hidden');
        applyLoadedScript(s.code || '', _([{kind: 'en', text: "Example:"}, {kind: 'zh_cn', text: "示例："}]) + (s.title || s.id), '');
        state.cm.focus();
      });
      menu.appendChild(item);
    });
  }

  /* ======================== 状态轮询 ======================== */
  function pollState() {
    if (!state.bridge) return;
    bcall('get_state').then(function (st) {
      if (st) applyState(st);
    }).catch(function () { });
  }

  function applyState(st) {
    if (!st) return;
    $('st-book').textContent = st.book_open ? ('📖 ' + (st.book_title || _([{kind: 'en', text: "(Untitled)"}, {kind: 'zh_cn', text: "（未命名）"}]))) : _([{kind: 'en', text: "No book is open."}, {kind: 'zh_cn', text: "未打开书籍"}]);
    $('st-file').textContent = st.current_file ? (_([{kind: 'en', text: "Edit: "}, {kind: 'zh_cn', text: "编辑: "}]) + st.current_file) : '';
    $('st-ver').textContent = st.calibre_version ? ('calibre ' + st.calibre_version) : '';
  }

  /* ======================== 新建脚本 ======================== */
  function newScript() {
    applyLoadedScript(_([{kind: 'en', text: "# New Script\n# Ctrl+Enter Run; view available functions in the function library on the left\n\n"}, {kind: 'zh_cn', text: "# 新脚本\n# Ctrl+Enter 运行；在左侧函数库中查看可用函数\n\n"}]), _([{kind: 'en', text: "Untitled script.py"}, {kind: 'zh_cn', text: "未命名脚本.py"}]), '');
    state.cm.focus();
  }

  /* ======================== 事件绑定与启动 ======================== */
  function bindEvents() {
    $('btn-run').addEventListener('click', runScript);
    $('btn-new').addEventListener('click', newScript);
    $('btn-open').addEventListener('click', importScriptFile);
    $('btn-save').addEventListener('click', saveScriptToFile);
    $('btn-wrap').addEventListener('click', toggleLineWrapping);
    $('btn-indent').addEventListener('click', toggleIndentGuides);
    $('btn-pick').addEventListener('click', function () {
      if (state.picking) cancelPick(); else startPick();
    });
    $('btn-pick-cancel').addEventListener('click', cancelPick);
    $('btn-refresh').addEventListener('click', function () {
      refreshCatalog().then(function () { showToast(_([{kind: 'en', text: "Function Library Refreshed"}, {kind: 'zh_cn', text: "函数库已刷新"}])); });
    });
    if ($('btn-lang')) {
      $('btn-lang').addEventListener('click', function (ev) {
        ev.stopPropagation();
        $('lang-menu').classList.toggle('hidden');
      });
    }
    $('btn-save-as-func').addEventListener('click', saveCurrentAsFunction);
    $('btn-clear-console').addEventListener('click', clearConsole);

    var tabs = document.querySelectorAll('.ctab');
    for (var i = 0; i < tabs.length; i++) {
      (function (tab) {
        tab.addEventListener('click', function () { switchConsoleTab(tab.getAttribute('data-tab')); });
      })(tabs[i]);
    }

    // 示例菜单
    $('btn-samples').addEventListener('click', function (ev) {
      ev.stopPropagation();
      $('samples-menu').classList.toggle('hidden');
    });
    document.addEventListener('click', function (ev) {
      var menu = $('samples-menu');
      if (!menu.classList.contains('hidden') && !menu.contains(ev.target) && ev.target !== $('btn-samples')) {
        menu.classList.add('hidden');
      }
    });
    document.addEventListener('click', function (ev) {
      var lm = $('lang-menu');
      if (lm && !lm.classList.contains('hidden') && !lm.contains(ev.target) && ev.target !== $('btn-lang')) {
        lm.classList.add('hidden');
      }
    });

    // 函数搜索
    $('func-search').addEventListener('input', function () { renderTree(); });

    // 审查元素面板
    $('ip-close').addEventListener('click', closeInspect);
    $('ip-action').addEventListener('change', updateInspectArgUI);
    $('ip-run').addEventListener('click', inspectRunAction);
    $('ip-insert').addEventListener('click', inspectInsertCode);

    // 模态框
    $('modal-ok').addEventListener('click', confirmModal);
    $('modal-cancel').addEventListener('click', closeModal);
    $('modal-mask').addEventListener('mousedown', function (ev) {
      if (ev.target === $('modal-mask')) closeModal();
    });

    // 全局按键：Esc 关闭弹窗 / 模态框；补全列表导航时更新文档
    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape') {
        if (state.modal) { closeModal(); ev.preventDefault(); return; }
        if (!$('inspect-overlay').classList.contains('hidden')) { closeInspect(); return; }
      }
      if (ev.key === 'ArrowUp' || ev.key === 'ArrowDown' || ev.key === 'PageUp' || ev.key === 'PageDown') {
        setTimeout(showDocForActiveHint, 0);
      }
      if (ev.key === 'Enter' && state.modal) {
        if (ev.target && ev.target.tagName === 'INPUT') { confirmModal(); ev.preventDefault(); }
      }
    }, true);

    window.addEventListener('resize', hidePopup);
  }

  function init() {
    // 测试/调试用钩子：暴露内部状态（不影响正常使用）
    window.__ideState = function () { return state; };
    window.__dbgHint = function (cm) { return ideHint(cm, {}); };
    // 测试/脚本钩子：直接调用编辑器的内部操作
    window.__ideDebug = {
      setLineWrapping: setLineWrapping,
      setIndentGuides: setIndentGuides,
      toggleIndentGuides: toggleIndentGuides,
      hasIndentGuide: hasIndentGuide,
      showHint: showHintNow,
      scanImports: scanImportsNow,
      saveScript: saveScriptToFile,
      importScript: importScriptFile,
      insertIntoEditor: insertIntoEditor
    };
    window.addEventListener('error', function (ev) {
      (window.__ideErrors = window.__ideErrors || []).push(String(ev.message || ev.error));
    });
    window.addEventListener('unhandledrejection', function (ev) {
      (window.__ideErrors = window.__ideErrors || []).push('unhandledrejection: ' + String(ev.reason));
    });
    initEditor();
    bindEvents();
    renderWelcome();
    setScriptName(state.scriptName);
    if (window.__ideI18n && window.__ideI18n.applyStaticI18n) {
      try { window.__ideI18n.applyStaticI18n(document); } catch (e) { }
    }
    renderLanguagePicker();
    setLineWrapping(state.lineWrapping, true);
    state._charW = null;
    setIndentGuides(state.indentGuides, true);
    setConnectionState('', _([{kind: 'en', text: "Waiting for the backend..."}, {kind: 'zh_cn', text: "等待后端…"}]));
    connectBridge();
    // 关闭窗口前尽量把会话写回后端（QWebChannel 调用与保存都是异步的，
    // 窗口只是隐藏不会销毁，事件循环仍会处理这些消息）
    window.__ideFlushSession = function () {
      try {
        if (state.bridge && state.cm) {
          bcall('save_last_script', state.cm.getValue(), state.scriptName,
                state.lineWrapping ? '1' : '0', state.currentPath,
                state.indentGuides ? '1' : '0').catch(function () { });
        }
      } catch (e) { }
    };
    window.addEventListener('beforeunload', function () { window.__ideFlushSession(); });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
