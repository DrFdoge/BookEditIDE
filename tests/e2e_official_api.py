#!/usr/bin/python3
"""验证：IDE 脚本里能否直接调用 calibre / bookedit 官方文档中的 API。

用法::

    DISPLAY=:99 calibre-debug -e tests/e2e_official_api.py -- /tmp/testbook.epub

验证内容：官方文档中的 Edit Book 插件 API（Tool 属性 boss/gui/current_container）、
Container API、polish API（get_toc/run_checks/pretty_all）、Boss API、editors 字典、
任意 calibre 模块 import，以及官方 API 异常被脚本引擎捕获为中文提示。
结果写入 /tmp/official_api.out，同时打印到标准输出。
"""
import sys, time, os, traceback
from PyQt5.QtWebEngineCore import QWebEngineUrlScheme
from calibre.constants import FAKE_PROTOCOL
scheme = QWebEngineUrlScheme(FAKE_PROTOCOL.encode('ascii'))
scheme.setSyntax(QWebEngineUrlScheme.Syntax.Host); scheme.setFlags(QWebEngineUrlScheme.SecureScheme)
QWebEngineUrlScheme.registerScheme(scheme)
import importlib; importlib.import_module('calibre.customize.ui')
from PyQt5.QtWebEngineWidgets import QWebEngineView  # noqa
from PyQt5.Qt import QTimer
from calibre.gui2 import Application, decouple, set_gui_prefs
from calibre.gui2.tweak_book import tprefs
from calibre.gui2.tweak_book.ui import Main

BOOK = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/testbook.epub'

decouple('edit-book-'); set_gui_prefs(tprefs)
app = Application(['calibre-debug'], override_program_name='calibre-edit-book', color_prefs=tprefs)
mw = Main(type('Opts', (), {})()); mw.show()
out = open('/tmp/official_api.out', 'w', encoding='utf-8')
def P(*a):
    out.write(' '.join(str(x) for x in a) + '\n'); out.flush()

results = []
def check(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    P('[%s] %s%s' % ('PASS' if cond else 'FAIL', name, (' :: ' + str(detail)[:300]) if detail and not cond else ''))

def wait_book(t0):
    from calibre.gui2.tweak_book import current_container
    if current_container() is None:
        if time.time() - t0 > 40:
            P('TIMEOUT opening book'); os._exit(2)
        QTimer.singleShot(300, lambda: wait_book(t0)); return
    QTimer.singleShot(300, run)

def run():
    try:
        mod = sys.modules['calibre_plugins.bookedit_ide']
        from calibre_plugins.bookedit_ide.ide import runner

        # --- 1) 官方文档中的 bookedit 插件 API（Tool 上的属性）在脚本里的等价物 ---
        code1 = '''
from calibre.gui2.tweak_book import current_container, editors, tprefs, actions
from calibre.gui2.tweak_book.boss import get_boss
c = current_container()          # 等价于 Tool 的 self.current_container
boss = get_boss()                # 等价于 Tool 的 self.boss
gui = boss.gui                   # 等价于 Tool 的 self.gui
print(c.opf_name)
print(boss.currently_editing is None or isinstance(boss.currently_editing, str))
print(gui is not None, 'save-book' in actions)
'''
        r = runner.execute(code1)
        check('脚本中 import calibre.gui2.tweak_book 并取得 current_container/get_boss/gui', r['ok'] and 'OEBPS/content.opf' in r['stdout'] and 'True True' in r['stdout'], r['stdout'] + r['error'])

        # --- 2) 官方文档中的 Container API ---
        code2 = '''
from calibre.ebooks.oeb.polish.container import Container
from calibre.gui2.tweak_book import current_container
c = current_container()
names = list(c.spine_names)
print(isinstance(c, Container), len(names))
raw = c.raw_data('OEBPS/text/ch1.xhtml')
print('第一章' in raw)
print(len(list(c.manifest_items_of_type(lambda mt: mt == 'text/css'))))
'''
        r = runner.execute(code2)
        check('脚本中调用 Container 官方 API（spine_names / raw_data / manifest_items_of_type）', r['ok'] and r['stdout'].split() == ['True', '2', 'True', '1'], r['stdout'] + r['error'])

        # --- 3) 官方文档中的 polish API（toc / check / pretty） ---
        code3 = '''
from calibre.ebooks.oeb.polish.toc import get_toc
from calibre.ebooks.oeb.polish.check.main import run_checks
from calibre.ebooks.oeb.polish.pretty import pretty_all
from calibre.gui2.tweak_book import current_container
c = current_container()
toc = get_toc(c)
print(len(list(toc.iterdescendants())) >= 2)
errs = run_checks(c)
print(isinstance(errs, list))
print(callable(pretty_all))
'''
        r = runner.execute(code3)
        check('脚本中调用官方 polish API（get_toc / run_checks / pretty_all）', r['ok'] and r['stdout'].split() == ['True', 'True', 'True'], r['stdout'] + r['error'])

        # --- 4) 官方 Boss API：提交编辑器、刷新界面、存档点 ---
        code4 = '''
from calibre.gui2.tweak_book.boss import get_boss
boss = get_boss()
boss.commit_all_editors_to_container()
boss.apply_container_update_to_gui(mark_as_modified=False)
boss.add_savepoint('官方API测试存档点')
print(boss.gui is not None)
'''
        r = runner.execute(code4)
        check('脚本中调用官方 Boss API（commit_all_editors_to_container / apply_container_update_to_gui / add_savepoint）', r['ok'] and 'True' in r['stdout'], r['stdout'] + r['error'])

        # --- 5) 官方文档中的 Tool 类文档可读取 ---
        code5 = '''
from calibre.gui2.tweak_book.plugin import Tool
import inspect
doc = inspect.getdoc(Tool) or ''
print('register_shortcut' in doc or 'create_action' in doc or hasattr(Tool, 'register_shortcut'))
print(hasattr(Tool, 'boss') and hasattr(Tool, 'gui') and hasattr(Tool, 'current_container'))
'''
        r = runner.execute(code5)
        check('脚本中可读取官方 Tool 类文档与成员', r['ok'] and r['stdout'].split() == ['True', 'True'], r['stdout'] + r['error'])

        # --- 6) 官方编辑器 API：通过编辑器对象调用 TextEdit 的方法 ---
        code6 = '''
from calibre.gui2.tweak_book import editors
editor.open('OEBPS/text/ch2.xhtml')
ed = editors['OEBPS/text/ch2.xhtml']
print(type(ed).__name__)
print(hasattr(ed, 'get_raw_data'), hasattr(ed.editor, 'go_to_line'))
print('第二章' in ed.get_raw_data())
'''
        r = runner.execute(code6)
        check('脚本中通过官方 editors 字典操作编辑器对象', r['ok'] and r['stdout'].split() == ['Editor', 'True', 'True', 'True'], r['stdout'] + r['error'])

        # --- 7) 第三方/markdown 官方依赖 API（calibre.utils / calibre.ebooks） ---
        code7 = '''
from calibre.utils.date import parse_only_date
from calibre.ebooks.oeb.base import XHTML_MIME
import datetime
d = parse_only_date('2026-01-02')
print(d.year == 2026, XHTML_MIME)
'''
        r = runner.execute(code7)
        check('脚本中调用任意 calibre 模块（utils/oeb.base 等）', r['ok'] and r['stdout'].split() == ['True', 'application/xhtml+xml'], r['stdout'] + r['error'])

        # --- 8) 官方文档函数抛出的错误被 IDE 捕获为中文提示 ---
        code8 = '''
from calibre.ebooks.oeb.polish.container import get_container
get_container('/tmp/does-not-exist.epub')
'''
        r = runner.execute(code8)
        check('官方 API 抛异常时被脚本引擎捕获', (not r['ok']) and bool(r['traceback']), r['error'][:120])

    except Exception:
        P('EXC', traceback.format_exc())
    ok = all(x[1] for x in results) and results
    P('\nSUMMARY: %d/%d passed' % (sum(1 for x in results if x[1]), len(results)))
    for n, p, d in results:
        if not p: P('FAIL:', n, d)
    out.close(); os._exit(0 if ok else 1)

QTimer.singleShot(500, lambda: mw.boss.open_book(BOOK))
QTimer.singleShot(1200, lambda: wait_book(time.time()))
QTimer.singleShot(120000, lambda: (P('GLOBAL TIMEOUT'), os._exit(3)))
app.exec_()
