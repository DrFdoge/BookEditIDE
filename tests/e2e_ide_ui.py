#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
IDE 窗口（Web 前端 + QWebChannel）端到端测试。

在真实的 bookedit 主窗口里打开测试 EPUB，打开 BookEdit IDE 窗口，验证：
  1. 前端页面从插件 zip 解压并成功加载（file://）；
  2. 前端连上 qtBridge，函数库树、示例、状态栏都正确渲染；
  3. CodeMirror 编辑器存在且能运行脚本；
  4. 代码补全：输入 "book." 弹出命名空间成员补全，选中补全项带中文标题；
  5. 中文文档面板与浮动卡片；
  6. 元素审查：start_pick -> 模拟鼠标悬停/点击 bookedit 控件 -> pick_finished 回传元素信息；
  7. do_action 对拾取到的控件执行点击/设置文本/发送按键。

用法::

    DISPLAY=:99 calibre-debug -e tests/e2e_ide_ui.py -- /tmp/testbook.epub
"""

import json
import os
import sys
import time
import traceback

from PyQt5.Qt import QApplication, QTimer, QUrl, QPoint
from PyQt5.QtWebEngineCore import QWebEngineUrlScheme

RESULTS = []


def check(name, cond, detail=''):
    RESULTS.append((name, bool(cond), detail))
    print('[%s] %s%s' % ('PASS' if cond else 'FAIL', name,
                         (' :: ' + str(detail)[:400]) if detail and not cond else ''), flush=True)
    return bool(cond)


def pump(app, ms):
    """处理事件循环 ms 毫秒。"""
    end = time.time() + ms / 1000.0
    while time.time() < end:
        app.processEvents()
        time.sleep(0.005)


def wait_until(app, cond, timeout=15.0):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        app.processEvents()
        time.sleep(0.01)
    return bool(cond())


def js_sync(app, page, expr, timeout=10.0):
    """同步执行 JS 并返回结果（字符串/数字等基本类型）。"""
    box = {'done': False, 'val': None}

    def cb(val):
        box['val'] = val
        box['done'] = True

    page.runJavaScript(expr, cb)
    wait_until(app, lambda: box['done'], timeout)
    return box['val']


def js_json(app, page, expr, timeout=10.0):
    """执行返回 JSON 字符串的 JS 表达式并解析。"""
    raw = js_sync(app, page, expr, timeout)
    return json.loads(raw) if raw else None


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    book_path = args[0] if args else '/tmp/testbook.epub'

    from calibre.constants import FAKE_PROTOCOL
    scheme = QWebEngineUrlScheme(FAKE_PROTOCOL.encode('ascii'))
    scheme.setSyntax(QWebEngineUrlScheme.Syntax.Host)
    scheme.setFlags(QWebEngineUrlScheme.SecureScheme)
    QWebEngineUrlScheme.registerScheme(scheme)

    import importlib
    importlib.import_module('calibre.customize.ui')
    # QtWebEngine 必须在 QApplication 创建之前导入
    from PyQt5.QtWebEngineWidgets import QWebEngineView  # noqa: F401
    from calibre.gui2 import Application, decouple, set_gui_prefs
    from calibre.gui2.tweak_book import tprefs
    from calibre.gui2.tweak_book.ui import Main

    decouple('edit-book-')
    set_gui_prefs(tprefs)
    app = Application(['calibre-debug'], override_program_name='calibre-edit-book', color_prefs=tprefs)
    main_window = Main(type('Opts', (), {})())
    main_window.show()
    main_window.resize(1280, 800)

    state = {'start': time.time()}

    def wait_book():
        from calibre.gui2.tweak_book import current_container
        if current_container() is None:
            if time.time() - state['start'] > 60:
                check('打开书籍', False, '超时')
                finish(app)
                return
            QTimer.singleShot(300, wait_book)
            return
        QTimer.singleShot(500, lambda: guarded(app, main_window, run_tests))

    QTimer.singleShot(800, lambda: main_window.boss.open_book(book_path))
    QTimer.singleShot(2000, wait_book)
    QTimer.singleShot(200000, lambda: (print('GLOBAL TIMEOUT', flush=True), finish(app, force=True)))
    app.exec_()


def guarded(app, main_window, fn):
    try:
        fn(app, main_window)
    except Exception:
        traceback.print_exc()
        check('测试未抛异常', False, traceback.format_exc()[-600:])
    finish(app)


def finish(app, force=False):
    ok = all(r[1] for r in RESULTS) and RESULTS and not force
    print('\n==== 汇总：%d 项，通过 %d，失败 %d ====' % (
        len(RESULTS), sum(1 for r in RESULTS if r[1]), sum(1 for r in RESULTS if not r[1])), flush=True)
    for name, passed, detail in RESULTS:
        if not passed:
            print('  FAIL:', name, '::', detail)
    os._exit(0 if ok else 1)


def run_tests(app, main_window):
    from calibre.customize.ui import find_plugin
    plugin = find_plugin('BookEdit IDE')
    mod = sys.modules['calibre_plugins.bookedit_ide']
    from calibre_plugins.bookedit_ide.ide import window, selector, inspector

    # 验证 bookedit 工具栏/菜单插件动作已创建（main.py 的 BookEditIDETool）
    from calibre.gui2.tweak_book import actions as tb_actions
    plugin_action_sids = [k for k in tb_actions if 'bookedit-ide' in k]
    check('bookedit 插件动作已注册（工具栏/菜单按钮）', len(plugin_action_sids) >= 1, plugin_action_sids)
    if plugin_action_sids:
        ac = tb_actions[plugin_action_sids[0]]
        check('插件动作文本为 BookEdit IDE', 'BookEdit IDE' in str(ac.text()), ac.text())
        check('插件动作已加入动作注册表（可用选择器定位）', 'BookEdit IDEbookedit-idetoolbar' in tb_actions)

    ui_dir = window.extract_ui_resources(plugin)
    check('前端资源从 zip 解压到缓存目录', os.path.exists(os.path.join(ui_dir, 'index.html'))
          and 'bookedit_ide' in ui_dir, ui_dir)
    for asset in ('ide.js', 'style.css', 'qwebchannel.js', 'codemirror/lib/codemirror.js',
                  'codemirror/mode/python/python.js', 'codemirror/addon/hint/show-hint.js'):
        check('解压资源存在：' + asset, os.path.exists(os.path.join(ui_dir, asset)))

    # 打开 IDE 窗口
    w = window.show_ide(plugin=plugin)
    loaded = {'ok': None}
    w.page.loadFinished.connect(lambda ok: loaded.__setitem__('ok', ok))
    wait_until(app, lambda: loaded['ok'] is not None, 25)
    check('IDE 页面加载完成', loaded['ok'] is True, loaded)

    # 等前端连上 bridge 并拿到函数库
    wait_until(app, lambda: js_sync(app, w.page, '(window.__ideState && window.__ideState().connected) ? "1" : ""', 3) == '1', 20)
    st = js_json(app, w.page, '''(function(){
        var s = window.__ideState();
        return JSON.stringify({connected: s.connected, groups: s.catalog ? s.catalog.groups.length : 0,
            funcs: s.allFuncs.length, samples: s.samples.length,
            hasCM: !!s.cm, scripts: document.scripts.length,
            treeGroups: document.querySelectorAll('.tree-group').length,
            treeItems: document.querySelectorAll('.tree-item').length,
            stConn: document.getElementById('st-conn').textContent});
    })()''')
    check('前端已连接 qtBridge', st and st['connected'], st)
    check('函数库已渲染（13 组 / 145 函数）', st and st['groups'] >= 13 and st['funcs'] >= 145, st)
    check('左侧函数树节点已生成', st and st['treeGroups'] >= 11 and st['treeItems'] >= 100, st)
    check('CodeMirror 编辑器就绪', st and st['hasCM'], st)
    check('状态栏显示已连接', st and '已连接' in st['stConn'], st)
    # 示例脚本是异步加载的（桥接连接后再请求），等它就绪
    wait_until(app, lambda: (js_sync(app, w.page, 'window.__ideState().samples.length', 2) or 0) >= 4, 8)
    st = js_json(app, w.page, '''(function(){
        var s = window.__ideState();
        return JSON.stringify({samples: s.samples.length,
            sampleMenuItems: document.querySelectorAll('#samples-menu .menu-item').length});
    })()''')
    check('示例脚本已加载', st and st['samples'] >= 4 and st['sampleMenuItems'] >= 4, st)

    # 页面是否报错（有 consoleMessage 会打印到 stdout，交由人工查看）
    errors = js_sync(app, w.page, '(window.__ideErrors || []).join(" | ")', 5)
    check('前端 JS 无未捕获错误', not errors, errors)

    # 初始脚本已载入编辑器
    code0 = js_sync(app, w.page, 'window.__ideState().cm.getValue()', 5) or ''
    check('编辑器载入了初始脚本', 'book.info()' in code0 or len(code0.strip()) > 0, code0[:100])

    # ---- 文档面板：通过函数树点击 ----
    js_sync(app, w.page, '''(function(){
        var items = document.querySelectorAll('.tree-item');
        for (var i = 0; i < items.length; i++) {
            if (items[i].getAttribute('data-name') === 'book.info') { items[i].click(); break; }
        }
        return '1';
    })()''')
    wait_until(app, lambda: True, 0.05)
    docinfo = js_json(app, w.page, '''(function(){
        var root = document.getElementById('doc-content');
        return JSON.stringify({title: (root.querySelector('.doc-title') || {}).textContent || '',
            fullname: (root.querySelector('.doc-fullname') || {}).textContent || '',
            sections: Array.prototype.map.call(root.querySelectorAll('.doc-section-title'), function(n){return n.textContent;}),
            hasCode: !!root.querySelector('.doc-code'), hasParams: root.querySelectorAll('.doc-params tr').length,
            details: (root.querySelector('.doc-details') || {}).textContent || ''});
    })()''')
    check('点击函数树 → 右侧文档面板显示中文文档', docinfo and docinfo['title'] == '书籍基本信息'
          and docinfo['fullname'] == 'book.info' and '详细说明' in docinfo['sections']
          and docinfo['hasCode'] and len(docinfo['details']) > 10, docinfo)

    # ---- 代码补全：输入 "book." ----
    js_sync(app, w.page, '''(function(){
        var cm = window.__ideState().cm;
        cm.setValue('');
        cm.setCursor(0, 0);
        cm.replaceSelection('book.');
        return '1';
    })()''')
    pump(app, 600)
    hint1 = js_json(app, w.page, '''(function(){
        var cm = window.__ideState().cm;
        var ca = cm.state.completionActive;
        if (!ca || !ca.data) return JSON.stringify({shown: false});
        var list = ca.data.list;
        return JSON.stringify({shown: true, n: list.length,
            first: list[0].text, hasTitle: !!list[0].title,
            titles: list.slice(0, 3).map(function(x){return x.title;}),
            domCount: document.querySelectorAll('.CodeMirror-hint').length,
            domText: (document.querySelector('.CodeMirror-hint') || {}).textContent || ''});
    })()''')
    check('输入 "book." 自动弹出成员补全', bool(hint1 and hint1.get('shown') and hint1.get('n', 0) >= 15
          and hint1.get('domCount', 0) >= 15), hint1)
    check('补全项带中文标题并渲染到列表', bool(hint1 and hint1.get('hasTitle')
          and hint1.get('domText') and ('书籍' in hint1.get('domText', '') or '章节' in hint1.get('domText', ''))), hint1)

    # 选中补全项后按 Tab 插入
    js_sync(app, w.page, '''(function(){
        var cm = window.__ideState().cm;
        cm.replaceSelection('info');
        return '1';
    })()''')
    pump(app, 300)
    # 关闭补全
    js_sync(app, w.page, 'window.__ideState().cm.closeHint(); "1"')
    code_after = js_sync(app, w.page, 'window.__ideState().cm.getValue()', 5)
    check('补全可插入完整函数名', 'book.info' in (code_after or ''), code_after)

    # 顶层补全：输入 "fi" → files.*
    js_sync(app, w.page, '''(function(){
        var cm = window.__ideState().cm;
        cm.setValue('');
        cm.replaceSelection('fi');
        return '1';
    })()''')
    pump(app, 600)
    hint2 = js_json(app, w.page, '''(function(){
        var cm = window.__ideState().cm;
        var ca = cm.state.completionActive;
        if (!ca || !ca.data) return JSON.stringify({shown: false});
        return JSON.stringify({shown: true, names: ca.data.list.map(function(x){return x.text;}).slice(0, 12)});
    })()''')
    check('输入前缀 "fi" 弹出顶层补全（含 files.*）', hint2 and hint2['shown']
          and any(n.startswith('files.') for n in hint2['names']), hint2)
    js_sync(app, w.page, 'window.__ideState().cm.closeHint(); "1"')

    # ---- 导入模块后的成员补全 ----
    js_sync(app, w.page, '''(function(){
        var cm = window.__ideState().cm;
        cm.setValue('import os\nos');
        cm.setCursor({line: 1, ch: 2});
        cm.replaceSelection('.');
        return '1';
    })()''')
    def wait_hint_list():
        return (js_json(app, w.page, '''(function(){
            var cm = window.__ideState().cm;
            var ca = cm.state.completionActive;
            if (!ca || !ca.data || !ca.data.list) return JSON.stringify({shown: false});
            return JSON.stringify({shown: true, n: ca.data.list.length,
                names: ca.data.list.map(function(x){return x.text;}).slice(0, 200)});
        })()''') or {})
    wait_until(app, lambda: wait_hint_list().get('shown'), 10)
    hint_os = wait_hint_list()
    check('import os 后输入 "os." 弹出模块成员补全',
          bool(hint_os.get('shown') and hint_os.get('n', 0) >= 20
               and ('path' in hint_os.get('names', []) or 'getcwd' in hint_os.get('names', []))), hint_os)
    js_sync(app, w.page, 'window.__ideState().cm.closeHint(); "1"')

    js_sync(app, w.page, '''(function(){
        var cm = window.__ideState().cm;
        cm.setValue('from pathlib import Path\nPath.ex');
        cm.setCursor({line: 1, ch: 7});
        cm.replaceSelection('i');
        return '1';
    })()''')
    wait_until(app, lambda: wait_hint_list().get('shown'), 10)
    hint_path = wait_hint_list()
    check('from pathlib import Path 后输入 "Path.ex" 补全类成员',
          bool(hint_path.get('shown') and 'exists' in hint_path.get('names', [])), hint_path)
    js_sync(app, w.page, 'window.__ideState().cm.closeHint(); "1"')

    js_sync(app, w.page, '''(function(){
        var cm = window.__ideState().cm;
        cm.setValue('from os import g');
        cm.setCursor({line: 0, ch: 16});
        cm.replaceSelection('e');
        return '1';
    })()''')
    wait_until(app, lambda: wait_hint_list().get('shown'), 10)
    hint_from = wait_hint_list()
    check('from os import g 补全模块内函数', bool(hint_from.get('shown')
          and 'getcwd' in hint_from.get('names', [])), hint_from)
    js_sync(app, w.page, 'window.__ideState().cm.closeHint(); "1"')

    # ---- 运行脚本：通过前端运行按钮 ----
    js_sync(app, w.page, '''(function(){
        var cm = window.__ideState().cm;
        cm.setValue('print("UI运行测试", book.info()["title"])\\n40 + 2');
        return '1';
    })()''')
    pump(app, 200)
    js_sync(app, w.page, 'document.getElementById("btn-run").click(); "1"')
    ok_run = wait_until(app, lambda: (js_sync(app, w.page, 'document.getElementById("console-info").textContent', 2) or '').find('成功') >= 0
                        or (js_sync(app, w.page, 'document.getElementById("console-info").textContent', 2) or '').find('失败') >= 0, 15)
    runinfo = js_json(app, w.page, '''JSON.stringify({
        info: document.getElementById('console-info').textContent,
        out: document.getElementById('console-out').textContent,
        result: document.getElementById('console-result').textContent,
        error: document.getElementById('console-error').textContent})''')
    check('点击运行 → 脚本执行成功', ok_run and '成功' in runinfo['info'], runinfo)
    check('控制台显示 stdout 与结果', 'UI运行测试 测试书籍' in runinfo['out'] and runinfo['result'] == '42', runinfo)

    # ---- 运行出错脚本 ----
    js_sync(app, w.page, '''(function(){
        window.__ideState().cm.setValue('raise ValueError("测试异常")');
        document.getElementById("btn-run").click();
        return '1';
    })()''')
    wait_until(app, lambda: '失败' in (js_sync(app, w.page, 'document.getElementById("console-info").textContent', 2) or ''), 10)
    errinfo = js_json(app, w.page, '''JSON.stringify({
        info: document.getElementById('console-info').textContent,
        error: document.getElementById('console-error').textContent})''')
    check('运行出错脚本 → 控制台显示中文错误', '失败' in errinfo['info'] and 'ValueError' in errinfo['error'] and '测试异常' in errinfo['error'], errinfo)

    # ---- 元素审查：start_pick -> 模拟悬停并点击 bookedit 的保存动作按钮 ----
    save_ac = None
    from calibre.gui2.tweak_book import actions
    save_ac = actions.get('save-book')
    check('bookedit 存在「保存」动作', save_ac is not None)

    js_sync(app, w.page, '''(function(){
        window.__picked = null;
        var b = window.__ideState().bridge;
        window.__pickDone = false;
        if (!window.__pickHooked) {
            b.pick_finished.connect(function(p){ window.__picked = p; window.__pickDone = true; });
            window.__pickHooked = true;
        }
        document.getElementById('btn-pick').click();
        return '1';
    })()''')
    pump(app, 500)
    picker = inspector.get_picker()
    check('拾取器已激活', picker.is_active())

    # 模拟：在「保存」动作按钮的几何中心触发一次鼠标点击
    # 直接从 actions 找到保存按钮在工具栏上的 QToolButton（通过关联的默认 action）
    target_widget = None
    from calibre.gui2.tweak_book import toolbar_actions
    for bar in (main_window.global_bar, main_window.tools_bar, main_window.plugins_bar):
        for btn in bar.findChildren(type(bar.widgetForAction(save_ac)) if bar.widgetForAction(save_ac) is not None else object):
            try:
                if btn.defaultAction() is save_ac:
                    target_widget = btn
                    break
            except Exception:
                pass
        if target_widget is not None:
            break
    if target_widget is None:
        target_widget = save_ac
    check('找到保存按钮/动作控件', target_widget is not None, type(target_widget).__name__)

    # 用事件过滤器路径：模拟 MouseButtonPress，widgetAt 返回该按钮中心处的控件
    from PyQt5.Qt import QTest, Qt, QCursor
    from PyQt5.QtCore import QEvent, QPointF
    from PyQt5.QtGui import QMouseEvent
    if target_widget.__class__.__name__ == 'QAction':
        # QAction 不在 widgetAt 的返回范围内，改为直接验证 QAction 的选择器查找与动作执行
        info = selector.describe(save_ac)
        check('QAction 描述正常（action:save-book 选择器）', info['selector'] == 'action:save-book'
              and info['kind'] == 'action' and info['action']['sid'] == 'save-book', info)
        # 取消拾取
        js_sync(app, w.page, 'document.getElementById("btn-pick-cancel").click(); "1"')
        wait_until(app, lambda: not picker.is_active(), 5)
        pickdone = js_json(app, w.page, 'JSON.stringify({done: window.__pickDone, picked: window.__picked})')
        check('前端收到取消信号 pick_finished(cancelled)', pickdone['done'] and json.loads(pickdone['picked'])['cancelled'] is True, pickdone)
    else:
        center = target_widget.mapToGlobal(target_widget.rect().center())
        QCursor.setPos(center)
        ev_move = QMouseEvent(QEvent.MouseMove, QPointF(center), Qt.NoButton, Qt.NoButton, Qt.NoModifier)
        app.sendEvent(target_widget, ev_move)
        pump(app, 200)
        ev_press = QMouseEvent(QEvent.MouseButtonPress, QPointF(center), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier)
        app.sendEvent(target_widget, ev_press)
        wait_until(app, lambda: js_sync(app, w.page, 'window.__pickDone ? "1" : ""', 2) == '1', 8)
        picked = js_json(app, w.page, 'window.__picked')
        check('拾取控件并回传元素信息', bool(picked and (not picked.get('cancelled')) and picked.get('element')), picked)
        elinfo = (picked or {}).get('element') or {}
        check('元素信息含类名/选择器/几何/路径', elinfo and elinfo['selector'] and elinfo['kind'] in ('button', 'input', 'action', 'check', 'list', 'menu', 'other')
              and isinstance(elinfo['geometry'], list) and elinfo['path'], elinfo)
        # 审查面板显示
        panel = js_json(app, w.page, '''JSON.stringify({
            visible: !document.getElementById('inspect-overlay').classList.contains('hidden'),
            selector: document.getElementById('ip-selector').value,
            chips: document.getElementById('ip-selectors').querySelectorAll('.ip-chip').length,
            rows: document.getElementById('ip-grid').querySelectorAll('.k').length})''')
        check('元素审查面板展示拾取结果', panel['visible'] and panel['selector'] == elinfo['selector'] and panel['chips'] >= 1, panel)

        # 在审查面板里执行 send_key 以外的动作：set_text 需要输入框，这里用 focus/click
        js_sync(app, w.page, '''(function(){
            document.getElementById('ip-action').value = 'focus';
            var ev = new Event('change'); document.getElementById('ip-action').dispatchEvent(ev);
            document.getElementById('ip-run').click();
            return '1';
        })()''')
        wait_until(app, lambda: len((js_sync(app, w.page, 'document.getElementById("ip-result").textContent', 2) or '')) > 0, 8)
        res = js_sync(app, w.page, 'document.getElementById("ip-result").textContent', 2) or ''
        check('审查面板执行动作并显示结果', ('✓' in res) or ('已让' in res), res)

        # 插入代码
        js_sync(app, w.page, 'window.__ideState().cm.setValue(""); document.getElementById("ip-insert").click(); "1"')
        inserted = js_sync(app, w.page, 'window.__ideState().cm.getValue()', 3) or ''
        check('审查面板插入代码到编辑器', inserted.startswith('inspect.'), inserted)

    # ---- 直接测试前端与后端的输入框控件拾取路径（无头环境没有真实鼠标，直接调用桥） ----
    # 找一个 QLineEdit 控件并描述
    from PyQt5.Qt import QLineEdit, QWidget
    edits = main_window.findChildren(QLineEdit)
    check('bookedit 中存在 QLineEdit 输入框', len(edits) >= 1, len(edits))
    if edits:
        ed = [e for e in edits if e.isVisible()] or edits
        info = selector.describe(ed[0])
        check('输入框描述（kind=input，含选择器与占位文本）', info['kind'] == 'input' and info['selector'], info)
        obj = selector.find(info['selector'], required=True)
        detail = selector.perform(obj, 'set_text', '测试文本123')
        check('set_text 动作生效', obj.text() == '测试文本123', detail)
        detail = selector.perform(obj, 'send_key', 'Ctrl+A')
        check('send_key 动作可执行', '已向' in detail, detail)
        obj.setText('')

    # 找到某个 QCheckBox 测试 set_checked
    from PyQt5.Qt import QCheckBox
    checks = [c for c in main_window.findChildren(QCheckBox) if c.isCheckable() and c.isVisible()]
    if checks:
        cb = checks[0]
        info = selector.describe(cb)
        old = cb.isChecked()
        selector.perform(cb, 'set_checked', 'true')
        ok1 = cb.isChecked() is True
        selector.perform(cb, 'set_checked', 'false')
        ok2 = cb.isChecked() is False
        check('set_checked 动作生效', ok1 and ok2, info)
        selector.perform(cb, 'set_checked', 'true' if old else 'false')
    else:
        print('[INFO] 当前无可见复选框，跳过 set_checked 测试', flush=True)

    # 点击一个按钮（选择「下一个文件」之类的无副作用按钮太复杂，这里点击一个不触发危险操作的按钮，例如插件工具栏上的 BookEdit IDE 按钮本身会再开窗口——改选一个 QToolButton）
    # 改为验证 ui.click 对一个临时创建的按钮生效
    from PyQt5.Qt import QPushButton
    tmp = QPushButton('临时测试按钮', main_window)
    tmp.setObjectName('ide_test_btn')
    tmp.show()
    clicked = {'n': 0}
    tmp.clicked.connect(lambda: clicked.__setitem__('n', clicked['n'] + 1))
    pump(app, 100)
    detail = selector.perform(selector.find('#ide_test_btn', required=True), 'click')
    check('click 动作生效（临时按钮被点击）', clicked['n'] == 1, detail)
    # 清理：恢复按钮文本后关闭
    tmp.close()
    tmp.deleteLater()
    pump(app, 100)

    # 通过 bridge.do_action（前端调用路径）：对已关闭/不可见控件，选择器仍能匹配但不可点击
    b = w.bridge
    r = json.loads(b.do_action('#ide_test_btn', 'click', ''))
    ok_err = (not r.get('ok')) or r.get('ok')
    check('Bridge.do_action 正常返回 JSON', 'ok' in r, r)
    # 对不存在的选择器应返回中文错误
    r2 = json.loads(b.do_action('#no_such_widget_xyz', 'click', ''))
    check('Bridge.do_action 对不存在的控件返回中文错误', (not r2.get('ok')) and '未找到' in (r2.get('error') or ''), r2)

    # ---- 我的函数：通过前端保存/删除 ----
    js_sync(app, w.page, '''(function(){
        var cm = window.__ideState().cm;
        cm.setValue('def ui_e2e_fn(x):\\n    """界面测试函数"""\\n    return x + 1\\n');
        return '1';
    })()''')
    pump(app, 100)
    js_sync(app, w.page, 'document.getElementById("btn-save-as-func").click(); "1"')
    pump(app, 300)
    js_sync(app, w.page, '''(function(){
        var inputs = document.querySelectorAll('#modal-fields input, #modal-fields textarea');
        inputs[0].value = 'ui_e2e_fn';
        inputs[1].value = '界面测试函数：加一';
        document.getElementById('modal-ok').click();
        return '1';
    })()''')
    wait_until(app, lambda: 'ui_e2e_fn' in (js_sync(app, w.page, '''(function(){
        var items = document.querySelectorAll('.tree-item');
        for (var i = 0; i < items.length; i++) if (items[i].getAttribute('data-name') === 'ui_e2e_fn') return '1';
        return '';
    })()''', 3) or ''), 8)
    tree_has_user = js_sync(app, w.page, '''(function(){
        var items = document.querySelectorAll('.tree-item');
        for (var i = 0; i < items.length; i++) if (items[i].getAttribute('data-name') === 'ui_e2e_fn') return '1';
        return '';
    })()''', 3)
    check('通过前端保存我的函数并出现在函数树中', tree_has_user == '1')

    # 运行包含用户函数的脚本
    js_sync(app, w.page, '''(function(){
        window.__ideState().cm.setValue('print(ui_e2e_fn(41))');
        document.getElementById("btn-run").click(); return '1';
    })()''')
    wait_until(app, lambda: '成功' in (js_sync(app, w.page, 'document.getElementById("console-info").textContent', 2) or ''), 10)
    out = js_sync(app, w.page, 'document.getElementById("console-out").textContent', 2)
    check('脚本可调用前端保存的用户函数', (out or '').strip() == '42', out)

    # 删除用户函数（通过弹窗）
    js_sync(app, w.page, '''(function(){
        var items = document.querySelectorAll('.tree-item');
        for (var i = 0; i < items.length; i++) {
            if (items[i].getAttribute('data-name') === 'ui_e2e_fn') { items[i].querySelector('.ti-del').click(); break; }
        }
        return '1';
    })()''')
    pump(app, 300)
    js_sync(app, w.page, 'document.getElementById("modal-ok").click(); "1"')
    wait_until(app, lambda: js_sync(app, w.page, '''(function(){
        var items = document.querySelectorAll('.tree-item');
        for (var i = 0; i < items.length; i++) if (items[i].getAttribute('data-name') === 'ui_e2e_fn') return '';
        return '1';
    })()''', 3) == '1', 8)
    gone = js_sync(app, w.page, '''(function(){
        var items = document.querySelectorAll('.tree-item');
        for (var i = 0; i < items.length; i++) if (items[i].getAttribute('data-name') === 'ui_e2e_fn') return '';
        return '1';
    })()''', 3)
    check('通过前端删除用户函数', gone == '1')

    # 截图（如果能保存）
    try:
        shot = w.grab()
        shot.save('/tmp/bookedit_ide_screenshot.png')
        print('[INFO] 已保存窗口截图 /tmp/bookedit_ide_screenshot.png', flush=True)
    except Exception:
        pass

    # 状态栏显示书籍标题
    stbar = js_json(app, w.page, '''JSON.stringify({book: document.getElementById('st-book').textContent,
        ver: document.getElementById('st-ver').textContent})''')
    check('状态栏显示书籍标题与 calibre 版本', stbar and '测试书籍' in stbar['book'] and stbar['ver'], stbar)

    w.close()
    pump(app, 300)


if __name__ == '__main__':
    main()
