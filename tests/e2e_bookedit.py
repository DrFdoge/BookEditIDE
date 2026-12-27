#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
端到端冒烟测试：在真实的 bookedit 主窗口中运行 BookEdit IDE 后端。

用法::

    DISPLAY=:99 calibre-debug -e tests/e2e_bookedit.py -- /tmp/testbook.epub

测试内容：
  1. 打开测试 EPUB，等待书籍加载完成；
  2. 加载已安装的 BookEdit IDE 插件，校验函数库目录完整；
  3. 逐命名空间调用关键函数（book / files / editor / toc / check / text / app）；
  4. 通过 Bridge 槽函数执行脚本；
  5. 校验元素审查的选择器定位与控件动作；
  6. 输出 PASS / FAIL 汇总，退出码 0/1。
"""

import json
import os
import sys
import time
import traceback

from PyQt5.Qt import QApplication, QTimer, QUrl
from PyQt5.QtWebEngineCore import QWebEngineUrlScheme

RESULTS = []


def check(name, cond, detail=''):
    RESULTS.append((name, bool(cond), detail))
    mark = 'PASS' if cond else 'FAIL'
    print('[%s] %s%s' % (mark, name, (' :: ' + str(detail)) if detail and not cond else ''), flush=True)
    return bool(cond)


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    book_path = args[0] if args else '/tmp/testbook.epub'

    # 与 bookedit 启动流程一致：注册自定义 scheme（必须在 QApplication 之前）
    from calibre.constants import FAKE_PROTOCOL
    scheme = QWebEngineUrlScheme(FAKE_PROTOCOL.encode('ascii'))
    scheme.setSyntax(QWebEngineUrlScheme.Syntax.Host)
    scheme.setFlags(QWebEngineUrlScheme.SecureScheme)
    QWebEngineUrlScheme.registerScheme(scheme)

    import importlib
    importlib.import_module('calibre.customize.ui')
    from calibre.gui2 import Application, decouple, set_gui_prefs
    from calibre.gui2.tweak_book import tprefs
    from calibre.gui2.tweak_book.ui import Main

    decouple('edit-book-')
    set_gui_prefs(tprefs)
    app = Application(['calibre-debug'], override_program_name='calibre-edit-book', color_prefs=tprefs)
    main_window = Main(type('Opts', (), {})())
    main_window.show()

    state = {'phase': 0, 'start': time.time()}

    def run_tests_when_ready():
        boss = main_window.boss
        from calibre.gui2.tweak_book import current_container
        c = current_container()
        if c is None:
            if time.time() - state['start'] > 60:
                check('打开书籍', False, '超时：书籍未加载')
                finish(app)
                return
            QTimer.singleShot(300, run_tests_when_ready)
            return
        try:
            run_tests(app, main_window, c, book_path)
        except Exception:
            traceback.print_exc()
            check('测试过程未抛异常', False, traceback.format_exc()[-500:])
        finish(app)

    QTimer.singleShot(800, lambda: main_window.boss.open_book(book_path))
    QTimer.singleShot(2000, run_tests_when_ready)
    QTimer.singleShot(150000, lambda: (print('GLOBAL TIMEOUT', flush=True), finish(app, force=True)))
    app.exec_()


def finish(app, force=False):
    ok = all(r[1] for r in RESULTS) and RESULTS and not force
    print('\n==== 汇总：%d 项，通过 %d，失败 %d ====' % (
        len(RESULTS), sum(1 for r in RESULTS if r[1]), sum(1 for r in RESULTS if not r[1])), flush=True)
    for name, passed, detail in RESULTS:
        if not passed:
            print('  FAIL:', name, '::', detail)
    try:
        app.exit(0 if ok else 1)
    except Exception:
        pass
    os._exit(0 if ok else 1)


def load_plugin():
    """加载已安装的插件（calibre-customize -b 安装后的 zip 版本）。"""
    from calibre.customize.ui import find_plugin
    p = find_plugin('BookEdit IDE')
    return p


def run_tests(app, main_window, c, book_path):
    # 1. 插件已安装、函数库加载
    plugin = load_plugin()
    check('插件已安装', plugin is not None)
    mod = sys.modules['calibre_plugins.bookedit_ide']
    from calibre_plugins.bookedit_ide.ide import catalog, runner, selector, window, bridge, userscripts
    catalog.load_functions()
    errs = catalog.load_errors()
    check('函数库加载无错误', not errs, '\n'.join(errs)[:800])
    cat = catalog.get_catalog()
    total = sum(len(g['functions']) for g in cat['groups'])
    check('函数库数量充足（>=100）', total >= 100, total)
    names = {f['name'] for g in cat['groups'] for f in g['functions']}
    for required in ('book.info', 'book.chapters', 'files.read', 'files.write', 'editor.open',
                     'ui.click', 'ui.set_text', 'ui.send_key', 'inspect.pick', 'inspect.click',
                     'inspect.set_text', 'inspect.send_key', 'toc.read', 'check.run', 'text.count'):
        check('函数存在：' + required, required in names)
    doc = catalog.get_doc('book.info')
    check('文档含中文详情与示例', bool(doc.get('details')) and bool(doc.get('example')))

    # 2. 书籍基础函数
    r = runner.execute('info = book.info()\nprint(info["title"], info["authors"], info["chapter_count"])')
    check('book.info 可执行', r['ok'] and '测试书籍' in r['stdout'], r['stdout'] + r['error'])
    r = runner.execute('chs = book.chapters()\nprint([ch["name"] for ch in chs])')
    check('book.chapters 返回章节', r['ok'] and 'ch1.xhtml' in r['stdout'] and 'ch2.xhtml' in r['stdout'], r['stdout'] + r['error'])

    # 3. files 读写
    r = runner.execute('html = files.read("OEBPS/text/ch1.xhtml")\nprint(len(html), html.count("旧词"))')
    check('files.read 读取章节', r['ok'] and '2' in r['stdout'].split()[-1], r['stdout'] + r['error'])
    r = runner.execute('''html = files.read("OEBPS/text/ch1.xhtml")
files.write("OEBPS/text/ch1.xhtml", html.replace("旧词", "新词"))
print("replaced")
''')
    check('files.write 写回章节', r['ok'], r['error'][:300])
    r = runner.execute('h = files.read("OEBPS/text/ch1.xhtml")\nprint(h.count("新词"), h.count("旧词"))')
    check('写回内容生效', r['ok'] and r['stdout'].split() == ['2', '0'], r['stdout'] + r['error'])

    # 4. files.add / delete / rename
    r = runner.execute('''files.add("OEBPS/text/extra.xhtml", "<html><body><p>额外</p></body></html>")
print(files.exists("OEBPS/text/extra.xhtml"), files.mime_type("OEBPS/text/extra.xhtml"))
''')
    check('files.add 添加新文件', r['ok'] and 'True' in r['stdout'], r['stdout'] + r['error'])
    r = runner.execute('''files.rename("OEBPS/text/extra.xhtml", "OEBPS/text/extra2.xhtml")
print(files.exists("OEBPS/text/extra2.xhtml"), files.exists("OEBPS/text/extra.xhtml"))
''')
    check('files.rename 重命名', r['ok'] and 'True False' in r['stdout'], r['stdout'] + r['error'])
    r = runner.execute('files.delete("OEBPS/text/extra2.xhtml")\nprint(files.exists("OEBPS/text/extra2.xhtml"))')
    check('files.delete 删除', r['ok'] and 'False' in r['stdout'], r['stdout'] + r['error'])

    # 5. editor 操作
    r = runner.execute('''editor.open("OEBPS/text/ch2.xhtml")
txt = editor.text()
print("第二章" in txt, editor.current())
''')
    check('editor.open + text', r['ok'] and 'True OEBPS/text/ch2.xhtml' in r['stdout'].strip(), r['stdout'] + r['error'])
    r = runner.execute('''editor.goto(6)
pos = editor.cursor()
print(pos["line"])
editor.insert("【插入】")
print("【插入】" in editor.text())
editor.commit()
print("【插入】" in files.read("OEBPS/text/ch2.xhtml"))
editor.undo()
print("【插入】" in editor.text())
''')
    check('editor.goto/insert/commit/undo', r['ok'] and r['stdout'].split() == ['6', 'True', 'True', 'False'],
          r['stdout'] + r['error'])

    # 6. text 工具
    r = runner.execute('print(text.count_cjk("你好，世界！"), text.strip_tags("<p>a<b>b</b></p>"))')
    check('text 工具函数', r['ok'] and r['stdout'].strip() == '4 ab', r['stdout'] + r['error'])

    # 7. toc
    r = runner.execute('nodes = toc.read()\nprint([n["title"] for n in nodes])')
    check('toc.read 读取目录', r['ok'] and '第一章' in r['stdout'] and '第二章' in r['stdout'], r['stdout'] + r['error'])

    # 8. check
    r = runner.execute('probs = check.run()\nprint(type(probs).__name__, len(probs) >= 0)')
    check('check.run 运行检查', r['ok'] and 'list True' in r['stdout'], r['stdout'] + r['error'])

    # 9. polish.remove_unused_css
    r = runner.execute('res = polish.remove_unused_css()\nprint(res["changed"], isinstance(res["report"], list))')
    check('polish.remove_unused_css', r['ok'], r['stdout'] + r['error'])

    # 10. 元素审查：选择器定位 bookedit 的控件
    r = runner.execute('''a = ui.find("action:save-book")
print(a["class"], a["kind"], "保存" in a["text"], bool(a["selector"]))
''')
    check('ui.find 定位「保存」动作', r['ok'] and 'QAction action True True' in r['stdout'].strip(), r['stdout'] + r['error'])
    r = runner.execute('''acts = ui.actions("check-book")
print(len(acts) >= 1, acts[0]["sid"] if acts else "")
''')
    check('ui.actions 列出动作', r['ok'] and 'True check-book' in r['stdout'].strip(), r['stdout'] + r['error'])
    r = runner.execute('''els = ui.find_all(".QPushButton")
print(len(els) >= 1, all("selector" in e for e in els))
''')
    check('ui.find_all 列出按钮', r['ok'] and r['stdout'].strip().startswith('True'), r['stdout'] + r['error'])

    # 11. 执行控件动作：设置搜索框文本 / 切换一个动作
    r = runner.execute('''from PyQt5.Qt import QLineEdit
eds = ui.find_all(".QLineEdit")
print(len(eds) >= 1)
if eds:
    sel = eds[0]["selector"]
    print(inspect.set_text(sel, "abc"))
''')
    check('inspect.set_text 输入框', r['ok'] and '已把' in r['stdout'], r['stdout'] + r['error'])

    # 12. 动作触发（切换预览面板的工具栏复选框 / 创建一个无害的 action 触发）
    r = runner.execute('''info = ui.find("action:auto-reload-preview")
print(info is not None, info["kind"] if info else "")
''')
    check('ui.find 找到预览自动刷新动作', r['ok'] and 'True action' in r['stdout'].strip(), r['stdout'] + r['error'])

    # 13. send_key
    r = runner.execute('''print(inspect.send_key(None, "F5"))
''')
    check('inspect.send_key 发送 F5', r['ok'] and '已向' in r['stdout'], r['stdout'] + r['error'])

    # 14. 用户私有函数库
    r = runner.execute('''res = None
''')
    saved = userscripts.save_function('e2e_double', 'def e2e_double(x):\n    """翻倍"""\n    return x * 2\n', '把数字翻倍')
    check('保存用户函数', saved['ok'])
    r = runner.execute('print(e2e_double(21))')
    check('脚本可调用用户函数', r['ok'] and r['stdout'].strip() == '42', r['stdout'] + r['error'])
    r = runner.execute('print(len([f for f in app.samples()]))')
    check('内置示例脚本可获取', r['ok'] and int(r['stdout'].strip()) >= 4, r['stdout'] + r['error'])
    userscripts.delete_function('e2e_double')

    # 15. Bridge 槽函数（同步调用）
    b = bridge.Bridge()
    cat2 = json.loads(b.get_catalog())
    check('Bridge.get_catalog', len(cat2['groups']) >= 10)
    doc2 = json.loads(b.get_doc('files.write'))
    check('Bridge.get_doc', doc2.get('name') == 'files.write' and bool(doc2.get('details')))
    st = json.loads(b.get_state())
    check('Bridge.get_state 反映书籍状态', st['book_open'] and st['book_title'] == '测试书籍', st)
    act = json.loads(b.do_action('.QLineEdit', 'focus', ''))
    check('Bridge.do_action', act.get('ok') is True, act)
    smp = json.loads(b.get_samples())
    check('Bridge.get_samples', len(smp['samples']) >= 4)

    # 16. 异步 run_code 信号
    got = {}
    b.run_finished.connect(lambda payload: got.setdefault('payload', payload))
    b.run_code('print("bridge-run")', 'run-1')
    deadline = time.time() + 5
    while 'payload' not in got and time.time() < deadline:
        app.processEvents()
        time.sleep(0.01)
    payload = json.loads(got.get('payload', '{}'))
    check('Bridge.run_code 信号回传', payload.get('ok') and payload.get('id') == 'run-1' and 'bridge-run' in payload.get('stdout', ''), payload)

    # 17. 错误处理
    r = runner.execute('raise ValueError("故意出错")')
    check('异常被捕获并给出中文提示', (not r['ok']) and 'ValueError' in r['error'] and 'Traceback' in r['traceback'], r)

    # 18. 窗口创建（Web IDE 页面加载）
    ui_dir = window.extract_ui_resources(plugin)
    if os.path.exists(os.path.join(ui_dir, 'index.html')):
        w = window.IdeWindow(plugin=plugin)
        loaded = {'ok': None}
        w.page.loadFinished.connect(lambda ok: loaded.__setitem__('ok', ok))
        w.show()
        deadline = time.time() + 20
        while loaded['ok'] is None and time.time() < deadline:
            app.processEvents()
            time.sleep(0.02)
        check('IDE 窗口页面加载', loaded['ok'] is True, loaded)
        time.sleep(0.5)
        # 检查前端是否连着桥
        res = {}
        w.page.runJavaScript('(window.__ideState && window.__ideState().connected) ? 1 : 0', lambda v: res.setdefault('v', v))
        deadline = time.time() + 15
        while 'v' not in res and time.time() < deadline:
            app.processEvents()
            time.sleep(0.02)
        check('前端已连接 qtBridge', res.get('v') == 1, res)
        w.close()
    else:
        print('[SKIP] ui/index.html 尚不存在，跳过窗口加载检查', flush=True)


if __name__ == '__main__':
    main()
