#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
编辑器增强端到端测试（真实 bookedit 窗口 + 真实 Web IDE）。

验证：
  A. 代码高亮：深色主题 bookedit 生效，关键字/字符串/注释/函数库函数有不同颜色 class；
  B. 自动换行：默认开启，切换按钮可开关并持久化到会话；
  C. 双击函数库插入：不再额外多出换行；
  D. 脚本保存 / 导入：bridge.save_script_file / open_script_file / read / write；
  E. 关闭 IDE 窗口再打开：不白屏，脚本保持；
  F. 调试模式已移除：界面上不再有调试按钮 / 工具条 / 变量面板。

用法::

    DISPLAY=:99 calibre-debug -e tests/e2e_editor_debug.py -- /tmp/testbook.epub
"""

import json
import os
import sys
import time
import traceback

from PyQt5.Qt import QApplication, QTimer
from PyQt5.QtWebEngineCore import QWebEngineUrlScheme

RESULTS = []


def check(name, cond, detail=''):
    RESULTS.append((name, bool(cond), detail))
    print('[%s] %s%s' % ('PASS' if cond else 'FAIL', name,
                         (' :: ' + str(detail)[:500]) if detail and not cond else ''), flush=True)
    return bool(cond)


def pump(app, ms):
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
    box = {'done': False, 'val': None}

    def cb(val):
        box['val'] = val
        box['done'] = True

    page.runJavaScript(expr, cb)
    wait_until(app, lambda: box['done'], timeout)
    return box['val']


def js_json(app, page, expr, timeout=10.0):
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


def connect_ide(app, w):
    loaded = {'ok': None}
    w.page.loadFinished.connect(lambda ok: loaded.__setitem__('ok', ok))
    wait_until(app, lambda: loaded['ok'] is not None, 25)
    wait_until(app, lambda: js_sync(app, w.page, '(window.__ideState && window.__ideState().connected) ? "1" : ""', 3) == '1', 20)
    wait_until(app, lambda: (js_sync(app, w.page, 'window.__ideState().allFuncs.length', 3) or 0) > 100, 10)
    return loaded['ok'] is True


def run_tests(app, main_window):
    from calibre.customize.ui import find_plugin
    from calibre_plugins.bookedit_ide.ide import window, scripts
    plugin = find_plugin('BookEdit IDE')

    # 清掉可能遗留的会话，保证初始状态可预期
    try:
        if os.path.exists(scripts.session_path()):
            os.remove(scripts.session_path())
    except Exception:
        pass

    w = window.show_ide(plugin=plugin)
    ok = connect_ide(app, w)
    check('IDE 页面加载并连接桥', ok)
    pump(app, 400)

    # ---------- A. 代码高亮 ----------
    hl = js_json(app, w.page, '''(function(){
        var s = window.__ideState();
        var cm = s.cm;
        cm.setValue('def foo(x):\\n    # 注释\\n    return "hi" + str(x)\\nbook.info()\\nx = 1');
        var wrap = cm.getWrapperElement();
        return JSON.stringify({
            theme: cm.getOption('theme'),
            hasBookeditClass: /(?:^|\\s)cm-s-bookedit(?:\\s|$)/.test(wrap.className),
            keyword: wrap.querySelectorAll('span.cm-keyword').length,
            comment: wrap.querySelectorAll('span.cm-comment').length,
            string: wrap.querySelectorAll('span.cm-string').length,
            number: wrap.querySelectorAll('span.cm-number').length,
            def: wrap.querySelectorAll('span.cm-def').length,
            ideFunc: wrap.querySelectorAll('span.cm-ide-func').length,
            ideNs: wrap.querySelectorAll('span.cm-ide-ns').length,
            kwColor: (function(){ var n = wrap.querySelector('span.cm-keyword'); return n ? getComputedStyle(n).color : ''; })(),
            cmColor: (function(){ var n = wrap.querySelector('span.cm-comment'); return n ? getComputedStyle(n).color : ''; })(),
            strColor: (function(){ var n = wrap.querySelector('span.cm-string'); return n ? getComputedStyle(n).color : ''; })()
        });
    })()''')
    check('使用深色语法高亮主题 bookedit', bool(hl and hl['theme'] == 'bookedit' and hl['hasBookeditClass']), hl)
    check('关键字/注释/字符串/数字/函数名均被着色', bool(hl and hl['keyword'] >= 2 and hl['comment'] >= 1
          and hl['string'] >= 1 and hl['number'] >= 1 and hl['def'] >= 1), hl)
    check('高亮颜色互不相同（关键字/注释/字符串）', bool(hl and hl['kwColor'] and hl['cmColor'] and hl['strColor']
          and len(set([hl['kwColor'], hl['cmColor'], hl['strColor']])) == 3), hl)
    check('函数库函数 book.info 被叠加高亮', bool(hl and (hl['ideFunc'] >= 1 or hl['ideNs'] >= 1)), hl)

    # ---------- B. 自动换行 ----------
    wrap0 = js_sync(app, w.page, 'String(window.__ideState().cm.getOption("lineWrapping"))', 3)
    check('默认开启自动换行', wrap0 == 'true', wrap0)
    js_sync(app, w.page, 'document.getElementById("btn-wrap").click(); "1"')
    pump(app, 200)
    wrap1 = js_sync(app, w.page, 'String(window.__ideState().cm.getOption("lineWrapping"))', 3)
    wrapState1 = js_sync(app, w.page, 'String(window.__ideState().lineWrapping)', 3)
    check('点击换行按钮可关闭自动换行', wrap1 == 'false' and wrapState1 == 'false', (wrap1, wrapState1))
    js_sync(app, w.page, 'document.getElementById("btn-wrap").click(); "1"')
    pump(app, 200)
    wrap2 = js_sync(app, w.page, 'String(window.__ideState().cm.getOption("lineWrapping"))', 3)
    check('再次点击恢复自动换行', wrap2 == 'true', wrap2)

    # ---------- B2. 缩进参考线 ----------
    ind0 = js_json(app, w.page, '''(function(){
        var s = window.__ideState();
        var wrap = s.cm.getWrapperElement();
        return JSON.stringify({
            on: !!s.indentGuides,
            guides: wrap.querySelectorAll('.cm-indent-guide').length,
            off: document.getElementById('btn-indent').classList.contains('active-off')
        });
    })()''')
    check('默认开启缩进参考线并渲染虚线', bool(ind0 and ind0['on'] and ind0['guides'] >= 2
          and not ind0['off']), ind0)
    js_sync(app, w.page, 'document.getElementById("btn-indent").click(); "1"')
    pump(app, 300)
    ind1 = js_json(app, w.page, '''(function(){
        var s = window.__ideState();
        var wrap = s.cm.getWrapperElement();
        return JSON.stringify({
            on: !!s.indentGuides,
            guides: wrap.querySelectorAll('.cm-indent-guide').length,
            off: document.getElementById('btn-indent').classList.contains('active-off')
        });
    })()''')
    check('点击缩进线按钮可关闭缩进参考线', bool(ind1 and (not ind1['on']) and ind1['guides'] == 0
          and ind1['off']), ind1)
    # 关闭状态应保存到会话
    ind_saved = wait_until(app, lambda: not json.loads(w.bridge.get_last_script()).get('indent_guides', True), 5)
    check('缩进参考线开关状态持久化到会话', ind_saved)
    js_sync(app, w.page, 'document.getElementById("btn-indent").click(); "1"')
    pump(app, 300)
    ind2 = js_json(app, w.page, '''(function(){
        var s = window.__ideState();
        var wrap = s.cm.getWrapperElement();
        return JSON.stringify({
            on: !!s.indentGuides,
            guides: wrap.querySelectorAll('.cm-indent-guide').length,
            off: document.getElementById('btn-indent').classList.contains('active-off')
        });
    })()''')
    check('再次点击恢复缩进参考线', bool(ind2 and ind2['on'] and ind2['guides'] >= 2
          and not ind2['off']), ind2)

    # ---------- C. 双击函数库插入不再多出换行 ----------
    js_sync(app, w.page, '''(function(){
        var cm = window.__ideState().cm;
        cm.setValue('x = 1');
        cm.setCursor({line: 0, ch: 5});
        return '1';
    })()''')
    pump(app, 120)
    js_sync(app, w.page, '''(function(){
        var it = document.querySelector('.tree-item[data-name="book.info"]');
        it.dispatchEvent(new MouseEvent('dblclick', {bubbles: true, cancelable: true, view: window}));
        return '1';
    })()''')
    pump(app, 250)
    v_ins = js_sync(app, w.page, 'window.__ideState().cm.getValue()', 3)
    check('双击函数树插入不再附加换行', v_ins == 'x = 1book.info()', v_ins)
    # 空文档插入
    js_sync(app, w.page, '(function(){ var cm = window.__ideState().cm; cm.setValue(""); cm.setCursor(0,0); return "1"; })()')
    pump(app, 100)
    js_sync(app, w.page, '''(function(){
        var it = document.querySelector('.tree-item[data-name="book.info"]');
        it.dispatchEvent(new MouseEvent('dblclick', {bubbles: true, cancelable: true, view: window}));
        return '1';
    })()''')
    pump(app, 250)
    v_ins2 = js_sync(app, w.page, 'window.__ideState().cm.getValue()', 3)
    check('空文档双击插入只有函数调用本身', v_ins2 == 'book.info()', v_ins2)

    # ---------- D. 脚本文件保存 / 导入 ----------
    tmp_dir = '/tmp/bookedit_ide_scripts_test'
    if not os.path.isdir(tmp_dir):
        os.makedirs(tmp_dir)
    script_path = os.path.join(tmp_dir, 'saved_by_ide.py')
    if os.path.exists(script_path):
        os.remove(script_path)
    code_saved = 'print("保存测试")\nx = 1 + 2\nx'
    r = json.loads(w.bridge.save_script_file(script_path, code_saved))
    check('保存脚本到本地文件成功', r.get('ok') and os.path.exists(script_path), r)
    with open(script_path, 'r', encoding='utf-8') as f:
        disk_code = f.read()
    check('磁盘文件内容与编辑器一致', disk_code == code_saved, disk_code)
    r = json.loads(w.bridge.open_script_file(script_path))
    check('从本地文件读取脚本成功', r.get('ok') and r.get('code') == code_saved and r.get('name') == 'saved_by_ide.py', r)
    r_bad = json.loads(w.bridge.open_script_file('/tmp/__no_such_script__.py'))
    check('读取不存在文件返回中文错误', (not r_bad.get('ok')) and '不存在' in (r_bad.get('error') or ''), r_bad)
    # 通过前端事件路径：导入后编辑器内容与名称更新（不弹对话框，直接走 applyLoadedScript 等价路径）
    js_sync(app, w.page, 'window.__ideState().bridge.open_script_file("%s", window.__ideFrameNoop = function(){}); "1"' % script_path)
    pump(app, 200)
    # 前端 importScriptFile 走对话框，测试中改用等价逻辑验证：applyLoadedScript
    js_sync(app, w.page, '''(function(){
        var s = window.__ideState();
        window.__ideOpenRes = null;
        s.bridge.open_script_file(%s, function(reply){
            var res = JSON.parse(reply);
            window.__ideOpenRes = res;
            s.currentPath = res.path || '';
            s.cm.setValue(res.code || '');
            s.cm.clearHistory();
            s.cm.setCursor(0, 0);
            s.scriptName = res.name || '未命名脚本.py';
            document.getElementById('script-name').textContent = s.scriptName;
            document.getElementById('script-modified').classList.add('hidden');
        });
        return '1';
    })()''' % json.dumps(script_path))
    pump(app, 400)
    opened = js_json(app, w.page, '''JSON.stringify({
        res: window.__ideOpenRes ? {ok: window.__ideOpenRes.ok} : null,
        value: window.__ideState().cm.getValue(),
        name: document.getElementById('script-name').textContent,
        path: window.__ideState().currentPath
    })''')
    check('前端导入脚本后编辑器内容/名称/关联路径更新', bool(opened and opened['res'] and opened['res']['ok']
          and opened['value'] == code_saved and opened['name'] == 'saved_by_ide.py'
          and opened['path'] == script_path), opened)

    # ---------- E. 关闭窗口再打开：不白屏，脚本保持 ----------
    keep_code = '# 关闭重开测试\nprint("keep")\n'
    js_sync(app, w.page, '(function(){ window.__ideState().cm.setValue(%s); return "1"; })()' % json.dumps(keep_code))
    pump(app, 700)   # 等防抖保存（400ms）落盘
    saved_sess = scripts.load_last_script()
    check('会话已自动保存到 last_session.json', saved_sess.get('ok') and saved_sess.get('code') == keep_code, saved_sess)
    w.close()
    pump(app, 400)
    w2 = window.show_ide(plugin=plugin)
    check('再次打开复用同一个 IDE 窗口', w2 is w)
    pump(app, 600)
    alive = js_sync(app, w2.page, '(document.body && document.body.innerHTML.length > 1000) ? "1" : "0"', 5)
    conn2 = js_sync(app, w2.page, '(window.__ideState && window.__ideState().connected) ? "1" : "0"', 5)
    val2 = js_sync(app, w2.page, 'window.__ideState().cm.getValue()', 5)
    check('关闭后重新打开界面正常（不白屏）', alive == '1' and conn2 == '1', (alive, conn2))
    check('重新打开后保持关闭前的脚本', val2 == keep_code, val2)

    # 模拟重启 calibre：新建页面加载时从 last_session.json 恢复
    scripts.save_last_script('x = 12345\n# 重启恢复\n', '重启恢复脚本.py', False, '')
    w3 = window.IdeWindow(plugin=plugin)
    w3.show()
    connect_ide(app, w3)
    pump(app, 600)
    val3 = js_sync(app, w3.page, 'window.__ideState().cm.getValue()', 5)
    name3 = js_sync(app, w3.page, 'document.getElementById("script-name").textContent', 5)
    wrap3 = js_sync(app, w3.page, 'String(window.__ideState().cm.getOption("lineWrapping"))', 5)
    check('新窗口从 last_session.json 恢复脚本与偏好', val3 == 'x = 12345\n# 重启恢复\n'
          and name3 == '重启恢复脚本.py' and wrap3 == 'false', (val3, name3, wrap3))
    w3.close()
    pump(app, 300)

    # ---------- F. 调试模式已移除 ----------
    dbg_refs = js_json(app, w.page, '''JSON.stringify({
        debugBtns: document.querySelectorAll('#btn-debug, #btn-stop-debug, #dbg-continue, #dbg-next, #dbg-step, #dbg-stepout, #dbg-stop').length,
        debugBar: !!document.getElementById('debug-bar'),
        debugVars: !!document.getElementById('debug-vars'),
        varTooltip: !!document.getElementById('var-tooltip')
    })''')
    check('调试模式已移除（无调试按钮/工具条/变量面板）', bool(dbg_refs) and dbg_refs.get('debugBtns') == 0
          and not dbg_refs.get('debugBar') and not dbg_refs.get('debugVars') and not dbg_refs.get('varTooltip'), dbg_refs)

    errors = js_sync(app, w.page, '(window.__ideErrors || []).join(" | ")', 5)
    check('前端 JS 无未捕获错误', not errors, errors)

    w.close()
    pump(app, 300)


if __name__ == '__main__':
    main()
