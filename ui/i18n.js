/* BookEdit IDE 前端国际化：全局 _() 与静态文本表（由 scripts/i18n_convert.py 生成） */
(function (global) {
  'use strict';
  var DEFAULT_LANG = 'zh_cn';
  var lang = DEFAULT_LANG;

  /* _()：输入 [{kind, text}, ...]，返回当前语言对应的文本 */
  function _(items) {
    var fallback = '';
    var hasFallback = false;
    if (!items) return '';
    for (var i = 0; i < items.length; i++) {
      var item = items[i];
      if (!item || typeof item.text !== 'string') continue;
      var kind = item.kind;
      if (typeof kind === 'string') {
        kind = kind.replace('-', '_').toLowerCase();
        if (kind.indexOf('zh') === 0) kind = 'zh_cn';
        else if (kind.indexOf('en') === 0) kind = 'en';
      }
      if (!hasFallback) { fallback = item.text; hasFallback = true; }
      if (kind === lang) return item.text;
    }
    return fallback;
  }

  function currentLanguage() { return lang; }
  function setUiLanguage(next) {
    var v = String(next || '').toLowerCase();
    if (v.indexOf('zh') === 0) lang = 'zh_cn';
    else if (v.indexOf('en') === 0) lang = 'en';
    else lang = DEFAULT_LANG;
    return lang;
  }

  /* 静态文本表：key -> [{kind, text}, ...] */
  var HTML_TEXTS = {
    "at0": [{kind: "en", text: "Run script (Ctrl+Enter)"}, {kind: "zh_cn", text: "运行脚本 (Ctrl+Enter)"}],
    "at1": [{kind: "en", text: "Create a new blank script"}, {kind: "zh_cn", text: "新建一个空白脚本"}],
    "at10": [{kind: "en", text: "Save the script in the current editor as \"My Functions\"."}, {kind: "zh_cn", text: "把当前编辑器里的脚本保存为「我的函数」"}],
    "at11": [{kind: "en", text: "Modified"}, {kind: "zh_cn", text: "已修改"}],
    "at12": [{kind: "en", text: "Action parameters"}, {kind: "zh_cn", text: "动作参数"}],
    "at2": [{kind: "en", text: "Open a script from a local file (Ctrl+O)"}, {kind: "zh_cn", text: "从本地文件打开脚本 (Ctrl+O)"}],
    "at3": [{kind: "en", text: "Save script to local file (Ctrl+S)"}, {kind: "zh_cn", text: "保存脚本到本地文件 (Ctrl+S)"}],
    "at4": [{kind: "en", text: "Word wrap toggle"}, {kind: "zh_cn", text: "自动换行开关"}],
    "at5": [{kind: "en", text: "Indentation guide toggle (show dotted line at indentation)"}, {kind: "zh_cn", text: "缩进参考线开关（在缩进处显示虚线）"}],
    "at6": [{kind: "en", text: "Load sample script"}, {kind: "zh_cn", text: "载入示例脚本"}],
    "at7": [{kind: "en", text: "Enter element inspection mode: pick a button/input/action of bookedit"}, {kind: "zh_cn", text: "进入元素审查模式：拾取 bookedit 的按钮/输入框/动作"}],
    "at8": [{kind: "en", text: "Refresh function library list"}, {kind: "zh_cn", text: "刷新函数库列表"}],
    "at9": [{kind: "en", text: "Search Function (Name / Chinese Description)"}, {kind: "zh_cn", text: "搜索函数（名称 / 中文说明）"}],
    "tx0": [{kind: "en", text: "calibre e-book editor script console"}, {kind: "zh_cn", text: "calibre 电子书编辑器脚本工作台"}],
    "tx1": [{kind: "en", text: "▶ run"}, {kind: "zh_cn", text: "▶ 运行"}],
    "tx11": [{kind: "en", text: "Cancel"}, {kind: "zh_cn", text: "取消"}],
    "tx12": [{kind: "en", text: "＋ Save the current script as My Function"}, {kind: "zh_cn", text: "＋ 把当前脚本存为我的函数"}],
    "tx14": [{kind: "en", text: "Ctrl+Enter Run · Ctrl+S Save · Ctrl+O Open · Ctrl+Space Autocomplete"}, {kind: "zh_cn", text: "Ctrl+Enter 运行 · Ctrl+S 保存 · Ctrl+O 打开 · Ctrl+Space 补全"}],
    "tx15": [{kind: "en", text: "Output"}, {kind: "zh_cn", text: "输出"}],
    "tx16": [{kind: "en", text: "Result"}, {kind: "zh_cn", text: "结果"}],
    "tx17": [{kind: "en", text: "Error"}, {kind: "zh_cn", text: "错误"}],
    "tx18": [{kind: "en", text: "Clear"}, {kind: "zh_cn", text: "清除"}],
    "tx2": [{kind: "en", text: "New"}, {kind: "zh_cn", text: "新建"}],
    "tx21": [{kind: "en", text: "🧭 Element Inspection"}, {kind: "zh_cn", text: "🧭 元素审查"}],
    "tx23": [{kind: "en", text: "Close"}, {kind: "zh_cn", text: "关闭"}],
    "tx24": [{kind: "en", text: "No control picked yet. Click \"Inspect Element\" at the top, then click the target control on the bookedit interface."}, {kind: "zh_cn", text: "尚未拾取控件。点击顶部「审查元素」，然后在 bookedit 界面上单击目标控件。"}],
    "tx25": [{kind: "en", text: "Selector"}, {kind: "zh_cn", text: "选择器"}],
    "tx26": [{kind: "en", text: "Action"}, {kind: "zh_cn", text: "动作"}],
    "tx27": [{kind: "en", text: "click — Click / Trigger"}, {kind: "zh_cn", text: "click — 点击 / 触发"}],
    "tx28": [{kind: "en", text: "trigger — trigger action (QAction)"}, {kind: "zh_cn", text: "trigger — 触发动作 (QAction)"}],
    "tx29": [{kind: "en", text: "set_text — set text"}, {kind: "zh_cn", text: "set_text — 设置文本"}],
    "tx3": [{kind: "en", text: "📂 Open"}, {kind: "zh_cn", text: "📂 打开"}],
    "tx30": [{kind: "en", text: "type_text — simulate typing"}, {kind: "zh_cn", text: "type_text — 模拟键入"}],
    "tx31": [{kind: "en", text: "send_key — send key"}, {kind: "zh_cn", text: "send_key — 发送按键"}],
    "tx32": [{kind: "en", text: "set_checked — set checked"}, {kind: "zh_cn", text: "set_checked — 设置勾选"}],
    "tx33": [{kind: "en", text: "focus — Focus"}, {kind: "zh_cn", text: "focus — 聚焦"}],
    "tx34": [{kind: "en", text: "Parameters"}, {kind: "zh_cn", text: "参数"}],
    "tx35": [{kind: "en", text: "Execute"}, {kind: "zh_cn", text: "执行"}],
    "tx36": [{kind: "en", text: "Insert Code into Editor"}, {kind: "zh_cn", text: "插入代码到编辑器"}],
    "tx38": [{kind: "en", text: "OK"}, {kind: "zh_cn", text: "确定"}],
    "tx4": [{kind: "en", text: "💾 Save"}, {kind: "zh_cn", text: "💾 保存"}],
    "tx5": [{kind: "en", text: "↵ automatic line break"}, {kind: "zh_cn", text: "↵ 自动换行"}],
    "tx6": [{kind: "en", text: "≣ indent line"}, {kind: "zh_cn", text: "≣ 缩进线"}],
    "tx7": [{kind: "en", text: "Example ▾"}, {kind: "zh_cn", text: "示例 ▾"}],
    "tx8": [{kind: "en", text: "☚ inspect element"}, {kind: "zh_cn", text: "☚ 审查元素"}],
    "tx9": [{kind: "en", text: "Refresh"}, {kind: "zh_cn", text: "刷新"}],
  };

  /* 应用静态文本到 DOM：data-i18n（textContent）、data-i18n-title、data-i18n-placeholder */
  function applyStaticI18n(root) {
    var scope = root || document;
    var nodes = scope.querySelectorAll('[data-i18n]');
    for (var i = 0; i < nodes.length; i++) {
      var key = nodes[i].getAttribute('data-i18n');
      if (HTML_TEXTS[key]) nodes[i].textContent = _(HTML_TEXTS[key]);
    }
    for (var a = 0; a < 2; a++) {
      var attr = a === 0 ? 'title' : 'placeholder';
      var sel = '[data-i18n-' + attr + ']';
      var list = scope.querySelectorAll(sel);
      for (var j = 0; j < list.length; j++) {
        var k2 = list[j].getAttribute('data-i18n-' + attr);
        if (HTML_TEXTS[k2]) list[j].setAttribute(attr, _(HTML_TEXTS[k2]));
      }
    }
  }

  global._ = _;
  global.__ideI18n = {
    currentLanguage: currentLanguage,
    setUiLanguage: setUiLanguage,
    applyStaticI18n: applyStaticI18n,
    texts: HTML_TEXTS
  };
})(window);
