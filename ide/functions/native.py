#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
calibre 原生 API 函数库（命名空间 ``native``）。

本组函数的目的是让脚本能够**直接访问 calibre / bookedit 的原生对象和模块**，
而不必为每个操作等待插件封装。每个函数的文档都写明了它背后对应的原生模块
与需要引入的包（``import`` 语句），可以直接复制到脚本中使用。

常用原生模块（括号内为脚本中直接 ``import`` 的写法）：

* ``calibre.gui2.tweak_book.boss``      —— ``from calibre.gui2.tweak_book.boss import get_boss``
* ``calibre.gui2.tweak_book.ui``        —— ``Main`` 主窗口（通常通过 ``get_boss().gui`` 取得）
* ``calibre.gui2.tweak_book``           —— ``from calibre.gui2.tweak_book import current_container, editors``
* ``calibre.ebooks.oeb.polish.container`` —— ``Container`` 书籍容器类
* ``calibre.ebooks.oeb.polish.toc``     —— ``get_toc`` / ``commit_toc`` 等目录 API
* ``calibre.ebooks.oeb.polish.check.main`` —— ``run_checks`` / ``fix_errors`` 检查 API
* ``calibre.ebooks.oeb.polish.main``    —— ``tweak_polish`` 优化 API
* ``calibre.gui2.tweak_book.actions``   —— ``actions.get('save-book')`` 获取工具栏动作

注意：本组函数返回的是原生对象（如 Boss、Container），对它们做修改时请遵循
calibre 自身的约定（例如修改容器后调用 ``c.dirty(name)`` 并刷新界面，
最稳妥的方式是修改后调用 ``book.save()`` 或使用本插件的封装函数）。
"""

from __future__ import absolute_import, division, print_function, unicode_literals

from .. import runtime
from ..registry import Param, function, register_group
from ..i18n import _
from ..runtime import IdeError, require_boss, require_container, require_gui

register_group(
    'native', _([{'kind': 'en', 'text': 'calibre native API'}, {'kind': 'zh_cn', 'text': 'calibre 原生 API'}]),
    _([{'kind': 'en', 'text': 'Directly access Calibre / bookedit native objects and modules (Boss, main window, Container, QAction, etc.), with the corresponding import packages and usage examples provided in the documentation.'}, {'kind': 'zh_cn', 'text': '直接访问 calibre / bookedit 的原生对象与模块（Boss、主窗口、Container、QAction 等），文档中给出对应的 import 包与用法示例。'}]))


@function(
    'native.version', _([{'kind': 'en', 'text': 'calibre and Qt environment version'}, {'kind': 'zh_cn', 'text': 'calibre 与 Qt 环境版本'}]),
    _([{'kind': 'en', 'text': 'Returns version information for calibre, Python, and Qt bindings (PyQt5/PyQt6).'}, {'kind': 'zh_cn', 'text': '返回 calibre、Python、Qt 绑定（PyQt5/PyQt6）的版本信息。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Does not rely on any internal calibre objects, can be used to determine the current runtime environment, making it convenient to create version branches in scripts.\nRequired packages (already imported inside the function; if you want to use them directly in the script, you can just copy them):\n  from calibre.constants import __version__\n  import sys\n  from PyQt6.QtCore import QT_VERSION_STR  # calibre 5; for calibre 4.x use PyQt5'}, {'kind': 'zh_cn', 'text': '不依赖任何 calibre 内部对象，可用于判断当前运行环境，便于在脚本中做版本分支。\n需要的包（在函数内部已导入，脚本中若想直接用可照抄）：\n  from calibre.constants import __version__\n  import sys\n  from PyQt6.QtCore import QT_VERSION_STR  # calibre 5+；calibre 4.x 用 PyQt5'}])),
    signature='native.version() -> dict',
    returns=_([{'kind': 'en', 'text': 'Dictionary containing calibre (calibre version), python (Python version), qt (Qt version string, may be empty), qt_binding ("PyQt6" / "PyQt5" / unknown).'}, {'kind': 'zh_cn', 'text': '字典，包含 calibre（calibre 版本号）、python（Python 版本）、qt（Qt 版本字符串，可能为空）、qt_binding（"PyQt6" / "PyQt5" / 未知）。'}]),
    returns_type='dict',
    raises=_([{'kind': 'en', 'text': 'Will not throw an exception: fields that cannot be obtained return an empty string or "unknown".'}, {'kind': 'zh_cn', 'text': '不会抛出异常：无法获取的字段返回空字符串或“未知”。'}]),
    example=(
        _([{'kind': 'en', 'text': 'info = native.version()\nprint(info["calibre"], info["qt_binding"], info["qt"])\n# Native writing method (same effect):\n# from calibre.constants import __version__\n# print(__version__)'}, {'kind': 'zh_cn', 'text': 'info = native.version()\nprint(info["calibre"], info["qt_binding"], info["qt"])\n# 原生写法（同样效果）：\n# from calibre.constants import __version__\n# print(__version__)'}])),
    keywords=('版本', '环境', 'calibre', 'qt', 'PyQt', 'version'),
)

def native_version():
    import sys
    try:
        from calibre.constants import __version__ as calibre_version
    except Exception:
        calibre_version = ''
    qt_version = ''
    binding = _([{'kind': 'en', 'text': 'Unknown'}, {'kind': 'zh_cn', 'text': '未知'}])
    try:
        from PyQt6.QtCore import QT_VERSION_STR, PYQT_VERSION_STR
        qt_version = str(QT_VERSION_STR)
        binding = 'PyQt6 (%s)' % PYQT_VERSION_STR
    except Exception:
        try:
            from PyQt5.QtCore import QT_VERSION_STR, PYQT_VERSION_STR
            qt_version = str(QT_VERSION_STR)
            binding = 'PyQt5 (%s)' % PYQT_VERSION_STR
        except Exception:
            pass
    return {
        'calibre': calibre_version,
        'python': '%d.%d.%d' % sys.version_info[:3],
        'qt': qt_version,
        'qt_binding': binding,
    }


@function(
    'native.boss', _([{'kind': 'en', 'text': 'Get bookedit Boss singleton'}, {'kind': 'zh_cn', 'text': '获取 bookedit 的 Boss 单例'}]),
    _([{'kind': 'en', 'text': 'Return the core controller Boss object of bookedit (has methods like save_book, edit_file_requested, etc.).'}, {'kind': 'zh_cn', 'text': '返回 bookedit 的核心控制器 Boss 对象（拥有 save_book、edit_file_requested 等方法）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Boss is the main controller of bookedit, and almost all book operations are completed through it.\nRequired packages / native usage:\n  from calibre.gui2.tweak_book.boss import get_boss\n  boss = get_boss()   # calibre 4.x ~ 9.5 can also use get_boss.boss (this plugin is compatible)\nCommon methods (may vary slightly across versions):\n  boss.save_book() / boss.is_modified() / boss.gui\n  boss.edit_file_requested(name) / boss.close_editor(name)\n  boss.add_savepoint(msg) / boss.rewind_savepoint()\n  boss.commit_all_editors_to_container() / boss.apply_container_update_to_gui()\n  boss.do_global_undo() / boss.do_global_redo() / boss.check_requested()\n  boss.reorder_spine(items) / boss.delete_requested(spine_items, other_items)\nNote: After directly calling native methods, if the book content has been modified, please refresh the interface yourself (see boss.apply_container_update_to_gui() in the example).'}, {'kind': 'zh_cn', 'text': 'Boss 是 bookedit 的主控制器，几乎所有书籍操作都经由它完成。\n需要的包 / 原生写法：\n  from calibre.gui2.tweak_book.boss import get_boss\n  boss = get_boss()   # calibre 4.x ~ 9.5 也可用 get_boss.boss（本插件已做兼容）\n常用方法（不同版本可能略有增减）：\n  boss.save_book() / boss.is_modified() / boss.gui\n  boss.edit_file_requested(name) / boss.close_editor(name)\n  boss.add_savepoint(msg) / boss.rewind_savepoint()\n  boss.commit_all_editors_to_container() / boss.apply_container_update_to_gui()\n  boss.do_global_undo() / boss.do_global_redo() / boss.check_requested()\n  boss.reorder_spine(items) / boss.delete_requested(spine_items, other_items)\n注意：直接调用原生方法后，若修改了书籍内容，请自行刷新界面（见示例中的\nboss.apply_container_update_to_gui()）。'}])),
    signature='native.boss() -> Boss',
    returns=_([{'kind': 'en', 'text': 'bookedit The Boss singleton object.'}, {'kind': 'zh_cn', 'text': 'bookedit 的 Boss 单例对象。'}]),
    returns_type='Boss',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if not running in bookedit window.'}, {'kind': 'zh_cn', 'text': '不在 bookedit 窗口中运行时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'boss = native.boss()\n# Native writing (equivalent):\n# from calibre.gui2.tweak_book.boss import get_boss\n# boss = get_boss()\nprint(type(boss).__name__, boss.currently_editing)\nboss.add_savepoint("Script save point")\nprint("Are there any unsaved changes currently:", book.is_modified())'}, {'kind': 'zh_cn', 'text': 'boss = native.boss()\n# 原生写法（等价）：\n# from calibre.gui2.tweak_book.boss import get_boss\n# boss = get_boss()\nprint(type(boss).__name__, boss.currently_editing)\nboss.add_savepoint("脚本存档点")\nprint("当前是否有未保存修改:", book.is_modified())'}])),
    keywords=('boss', '原生', '原生API', '控制器', 'bookedit'),
)

def native_boss():
    return require_boss()


@function(
    'native.gui', _([{'kind': 'en', 'text': 'Get bookedit main window'}, {'kind': 'zh_cn', 'text': '获取 bookedit 主窗口'}]),
    _([{'kind': 'en', 'text': 'Return the bookedit main window (calibre.gui2.tweak_book.ui.Main) object.'}, {'kind': 'zh_cn', 'text': '返回 bookedit 主窗口（calibre.gui2.tweak_book.ui.Main）对象。'}]),
    details=(
        _([{'kind': 'en', 'text': 'The main window object contains a preview panel (gui.preview), file list (gui.file_list), central editing area (gui.central), and main toolbar actions (gui.action_save etc.).\nRequired packages / native usage:\n  from calibre.gui2.tweak_book.ui import Main\n  gui = get_boss().gui\nCommon attributes:\n  gui.preview           Preview panel\n  gui.file_list           Left file list\n  gui.central           Central editor container (current_editor is the current editor)\n  gui.action_save           Save action (isEnabled() indicates whether there are unsaved changes)\n  gui.actions           All action objects (dict: sid -> QAction)'}, {'kind': 'zh_cn', 'text': '主窗口对象包含预览面板（gui.preview）、文件列表（gui.file_list）、\n中心编辑区（gui.central）、主工具栏动作（gui.action_save 等）。\n需要的包 / 原生写法：\n  from calibre.gui2.tweak_book.ui import Main\n  gui = get_boss().gui\n常用属性：\n  gui.preview           预览面板（Preview）\n  gui.file_list         左侧文件列表\n  gui.central           中间编辑器容器（current_editor 为当前编辑器）\n  gui.action_save       保存动作（isEnabled() 表示是否有未保存修改）\n  gui.actions           全部动作对象（dict：sid -> QAction）'}])),
    signature='native.gui() -> Main',
    returns=_([{'kind': 'en', 'text': 'bookedit Main window object.'}, {'kind': 'zh_cn', 'text': 'bookedit 主窗口对象。'}]),
    returns_type='Main',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if not running in bookedit window.'}, {'kind': 'zh_cn', 'text': '不在 bookedit 窗口中运行时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'gui = native.gui()\n# Native writing (equivalent):\n# from calibre.gui2.tweak_book.boss import get_boss\n# gui = get_boss().gui\nprint(gui.windowTitle())\nprint("Save button available:", gui.action_save.isEnabled())\npreview = gui.preview\nprint("Preview panel:", type(preview).__name__)'}, {'kind': 'zh_cn', 'text': 'gui = native.gui()\n# 原生写法（等价）：\n# from calibre.gui2.tweak_book.boss import get_boss\n# gui = get_boss().gui\nprint(gui.windowTitle())\nprint("保存按钮可用:", gui.action_save.isEnabled())\npreview = gui.preview\nprint("预览面板:", type(preview).__name__)'}])),
    keywords=('gui', '主窗口', 'Main', '原生', '窗口'),
)

def native_gui():
    return require_gui()


@function(
    'native.container', _([{'kind': 'en', 'text': 'Get current book container Container'}, {'kind': 'zh_cn', 'text': '获取当前书籍容器 Container'}]),
    _([{'kind': 'en', 'text': 'Returns the book container currently being edited (the native object allowing direct access to the file, OPF, spine).'}, {'kind': 'zh_cn', 'text': '返回当前正在编辑的书籍容器 Container（直接访问文件、OPF、spine 的原生对象）。'}]),
    details=(
        _([{'kind': 'en', 'text': "Container is calibre's internal representation of EPUB/AZW3, providing a large number of native methods:\n  c.opfs / c.opf_name / c.opf_version / c.opf_version_parsed\n  c.mime_map / c.spine_names / c.name_path_map\n  c.has_name(name) / c.has_name_case_insensitive(name)\n  c.raw_data(name, decode=False) / c.open(name) / c.parsed(name)\n  c.add_file(name, data) / c.dirty(name) / c.commit(name)\n  c.remove_from_xml(elem)\nRequired packages / native usage:\n  from calibre.gui2.tweak_book import current_container\n  c = current_container()\n  from calibre.ebooks.oeb.polish.container import Container\nAfter modifying the container content, please call c.dirty(name) and refresh the interface (boss.apply_container_update_to_gui())."}, {'kind': 'zh_cn', 'text': 'Container 是 calibre 对 EPUB/AZW3 的内部表示，提供大量原生方法：\n  c.opfs / c.opf_name / c.opf_version / c.opf_version_parsed\n  c.mime_map / c.spine_names / c.name_path_map\n  c.has_name(name) / c.has_name_case_insensitive(name)\n  c.raw_data(name, decode=False) / c.open(name) / c.parsed(name)\n  c.add_file(name, data) / c.dirty(name) / c.commit(name)\n  c.remove_from_xml(elem)\n需要的包 / 原生写法：\n  from calibre.gui2.tweak_book import current_container\n  c = current_container()\n  from calibre.ebooks.oeb.polish.container import Container\n修改容器内容后请调用 c.dirty(name) 并刷新界面（boss.apply_container_update_to_gui()）。'}])),
    signature='native.container() -> Container',
    returns=_([{'kind': 'en', 'text': 'The Container object of the current book.'}, {'kind': 'zh_cn', 'text': '当前书籍的 Container 对象。'}]),
    returns_type='Container',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open.'}, {'kind': 'zh_cn', 'text': '未打开书籍时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'c = native.container()\n# Native writing (equivalent):\n# from calibre.gui2.tweak_book import current_container\n# c = current_container()\nprint("OPF:", c.opf_name, "Version:", c.opf_version)\nprint("Number of files:", len(c.mime_map), "spine:", len(list(c.spine_names)))\nraw = c.raw_data(c.opf_name, decode=False)\nprint("OPF bytes:", len(raw))'}, {'kind': 'zh_cn', 'text': 'c = native.container()\n# 原生写法（等价）：\n# from calibre.gui2.tweak_book import current_container\n# c = current_container()\nprint("OPF:", c.opf_name, "版本:", c.opf_version)\nprint("文件数:", len(c.mime_map), "spine:", len(list(c.spine_names)))\nraw = c.raw_data(c.opf_name, decode=False)\nprint("OPF 字节数:", len(raw))'}])),
    keywords=('container', '容器', '原生', '当前书籍'),
)

def native_container():
    return require_container()


@function(
    'native.editors', _([{'kind': 'en', 'text': 'Get mapping of opened editors'}, {'kind': 'zh_cn', 'text': '获取已打开编辑器的映射'}]),
    _([{'kind': 'en', 'text': 'Return the editors dictionary of bookedit: {filename in book: editor control}.'}, {'kind': 'zh_cn', 'text': '返回 bookedit 的 editors 字典：{书内文件名: 编辑器控件}。'}]),
    details=(
        _([{'kind': 'en', 'text': 'editors is a module-level dictionary of bookedit, which stores all currently opened editor tabs.\nCommon properties/methods of each editor widget:\n  ed.editor            Underlying TextEdit (QPlainTextEdit subclass)\n  ed.syntax            Syntax ("html" / "css" / "xml" / ...) or None\n  ed.selected_text     Currently selected text (property, may be a method in different versions)\n  ed.is_modified / ed.is_synced_to_container\n  ed.replace_data(text) / ed.get_raw_data()\nRequired packages / native usage:\n  from calibre.gui2.tweak_book import editors\n  eds = editors'}, {'kind': 'zh_cn', 'text': 'editors 是 bookedit 的模块级字典，保存当前所有已打开的编辑器标签页。\n每个编辑器控件的常用属性/方法：\n  ed.editor            底层 TextEdit（QPlainTextEdit 子类）\n  ed.syntax            语法（"html" / "css" / "xml" / ...）或 None\n  ed.selected_text     当前选中的文本（属性，不同版本可能是方法）\n  ed.is_modified / ed.is_synced_to_container\n  ed.replace_data(text) / ed.get_raw_data()\n需要的包 / 原生写法：\n  from calibre.gui2.tweak_book import editors\n  eds = editors'}])),
    signature='native.editors() -> dict[str, Editor]',
    returns=_([{'kind': 'en', 'text': 'Dictionary: key is the book file name, value is the editor widget.'}, {'kind': 'zh_cn', 'text': '字典：键为书内文件名，值为编辑器控件。'}]),
    returns_type='dict',
    raises=_([{'kind': 'en', 'text': 'Returns an empty dictionary if not running in bookedit.'}, {'kind': 'zh_cn', 'text': '不在 bookedit 中运行时返回空字典。'}]),
    example=(
        _([{'kind': 'en', 'text': 'eds = native.editors()\n# Native writing (equivalent):\n# from calibre.gui2.tweak_book import editors as eds\nfor name, ed in sorted(eds.items()):\n    print(name, getattr(ed, "syntax", None))'}, {'kind': 'zh_cn', 'text': 'eds = native.editors()\n# 原生写法（等价）：\n# from calibre.gui2.tweak_book import editors as eds\nfor name, ed in sorted(eds.items()):\n    print(name, getattr(ed, "syntax", None))'}])),
    keywords=('editors', '编辑器', '映射', '原生'),
)

def native_editors():
    return runtime.get_editors()


@function(
    'native.action', _([{'kind': 'en', 'text': 'Get bookedit QAction action'}, {'kind': 'zh_cn', 'text': '获取 bookedit 的 QAction 动作'}]),
    _([{'kind': 'en', 'text': 'Return QAction object by action sid (e.g., "save-book", "check-book").'}, {'kind': 'zh_cn', 'text': '按动作 sid（如 "save-book"、"check-book"）返回 QAction 对象。'}]),
    details=(
        _([{'kind': 'en', 'text': 'All menu/toolbar actions of bookedit are registered in calibre.gui2.tweak_book.actions, and each action has a unique sid. You can use ui.actions() to view all sids.\nCommon QAction methods: trigger(), isEnabled(), isChecked(), setChecked(bool), setEnabled(bool), setText(str), isVisible(), setVisible(bool).\nRequired package / native usage:\n  from calibre.gui2.tweak_book import actions\n  ac = actions.get("save-book")\n  ac = actions["check-book"]\nNote: In calibre 4.x, actions are also a module-level dictionary/registry, and the interface is basically the same.'}, {'kind': 'zh_cn', 'text': 'bookedit 的所有菜单/工具栏动作都注册在 calibre.gui2.tweak_book.actions 中，\n每个动作有一个唯一的 sid。可用 ui.actions() 查看全部 sid。\nQAction 常用方法：trigger()、isEnabled()、isChecked()、setChecked(bool)、\nsetEnabled(bool)、setText(str)、isVisible()、setVisible(bool)。\n需要的包 / 原生写法：\n  from calibre.gui2.tweak_book import actions\n  ac = actions.get("save-book")\n  ac = actions["check-book"]\n注意：calibre 4.x 中 actions 也是模块级字典/注册表，接口基本一致。'}])),
    signature='native.action(sid: str) -> QAction',
    params=[Param('sid', 'str', _([{'kind': 'en', 'text': 'The action\'s sid, such as "save-book", "check-book", "edit-toc".'}, {'kind': 'zh_cn', 'text': '动作的 sid，例如 "save-book"、"check-book"、"edit-toc"。'}]))],
    returns=_([{'kind': 'en', 'text': 'The corresponding QAction object.'}, {'kind': 'zh_cn', 'text': '对应的 QAction 对象。'}]),
    returns_type='QAction',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when the action corresponding to the sid cannot be found.'}, {'kind': 'zh_cn', 'text': '找不到该 sid 对应的动作时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'ac = native.action("save-book")\n# Native writing (equivalent):\n# from calibre.gui2.tweak_book import actions\n# ac = actions.get("save-book")\nprint("Is the save button available:", ac.isEnabled())\n# Trigger action (equivalent to clicking the button):\n# ac.trigger()'}, {'kind': 'zh_cn', 'text': 'ac = native.action("save-book")\n# 原生写法（等价）：\n# from calibre.gui2.tweak_book import actions\n# ac = actions.get("save-book")\nprint("保存按钮是否可用:", ac.isEnabled())\n# 触发动作（等同点击按钮）：\n# ac.trigger()'}])),
    keywords=('action', '动作', 'QAction', '原生', 'sid'),
)

def native_action(sid):
    from calibre.gui2.tweak_book import actions
    if hasattr(actions, 'get'):
        ac = actions.get(str(sid))
    else:
        try:
            ac = actions[str(sid)]
        except Exception:
            ac = None
    if ac is None:
        raise IdeError(_([{'kind': 'en', 'text': 'Action not found: %s (Use ui.actions() to view all available sids)'}, {'kind': 'zh_cn', 'text': '未找到动作：%s（可用 ui.actions() 查看全部可用 sid）'}]) % sid)
    return ac


@function(
    'native.import_module', _([{'kind': 'en', 'text': 'Import any calibre / Python module'}, {'kind': 'zh_cn', 'text': '导入任意 calibre / Python 模块'}]),
    _([{'kind': 'en', 'text': 'Import module by full module path and return the module object (internal calibre modules can be imported).'}, {'kind': 'zh_cn', 'text': '按完整模块路径导入模块并返回模块对象（可导入 calibre 内部模块）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Used to dynamically access calibre\'s internal implementations in scripts, such as calibre.ebooks.oeb.polish.pretty, calibre.ebooks.oeb.polish.toc, calibre.gui2.tweak_book.boss, etc. You can also pass in dot-separated object paths (like "calibre.ebooks.oeb.polish.container.Container"). Returns classes/functions from modules. Supported packages: any installed calibre internal modules and Python standard/third-party libraries; Common usage: \n  import calibre.ebooks.oeb.polish.pretty as pretty\n  from calibre.ebooks.oeb.polish.toc import get_toc\n  from calibre.ebooks.oeb.polish.check.main import run_checks, fix_errors'}, {'kind': 'zh_cn', 'text': '用于在脚本中动态访问 calibre 的内部实现，例如 calibre.ebooks.oeb.polish.pretty、\ncalibre.ebooks.oeb.polish.toc、calibre.gui2.tweak_book.boss 等。\n也可以传入以点分隔的对象路径（如 "calibre.ebooks.oeb.polish.container.Container"）\n返回模块中的类/函数。\n支持的包：任何已安装的 calibre 内部模块与 Python 标准库/第三方库；\n常用写法：\n  import calibre.ebooks.oeb.polish.pretty as pretty\n  from calibre.ebooks.oeb.polish.toc import get_toc\n  from calibre.ebooks.oeb.polish.check.main import run_checks, fix_errors'}])),
    signature='native.import_module(name: str) -> module | object',
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'Module path, object path within the module, or predefined alias (see detailed instructions).'}, {'kind': 'zh_cn', 'text': '模块路径、模块内对象路径，或预置别名（见详细说明）。'}]))],
    returns=_([{'kind': 'en', 'text': 'Module or object obtained from import.'}, {'kind': 'zh_cn', 'text': '导入得到的模块或对象。'}]),
    returns_type='module | object',
    raises=_([{'kind': 'en', 'text': 'Raise an IdeError upon import failure, attaching the failure reason.'}, {'kind': 'zh_cn', 'text': '导入失败时抛出 IdeError，附带失败原因。'}]),
    example=(
        _([{'kind': 'en', 'text': 'pretty = native.import_module("calibre.ebooks.oeb.polish.pretty")\nc = native.container()\npretty.pretty_all(c)   # Beautify the entire book HTML/CSS/OPF\nnative.boss().apply_container_update_to_gui()\n\n# Native writing method (equivalent):\n# from calibre.ebooks.oeb.polish import pretty\n# pretty.pretty_all(current_container())\n\nget_toc = native.import_module("calibre.ebooks.oeb.polish.toc.get_toc")'}, {'kind': 'zh_cn', 'text': 'pretty = native.import_module("calibre.ebooks.oeb.polish.pretty")\nc = native.container()\npretty.pretty_all(c)   # 美化全书 HTML/CSS/OPF\nnative.boss().apply_container_update_to_gui()\n\n# 原生写法（等价）：\n# from calibre.ebooks.oeb.polish import pretty\n# pretty.pretty_all(current_container())\n\nget_toc = native.import_module("calibre.ebooks.oeb.polish.toc.get_toc")'}])),
    keywords=('import', '模块', '原生', 'calibre', '导入', 'pretty', 'toc'),
)

def native_import_module(name):
    name = (name or '').strip()
    if not name:
        raise IdeError(_([{'kind': 'en', 'text': 'Module name cannot be empty'}, {'kind': 'zh_cn', 'text': '模块名不能为空'}]))
    target = _NATIVE_ALIASES.get(name, name)
    try:
        import importlib
        return importlib.import_module(target)
    except Exception as e:
        # 尝试按“模块.对象”路径逐级 getattr（例如 calibre.xxx.get_toc）
        parts = target.split('.')
        for i in range(len(parts) - 1, 0, -1):
            prefix = '.'.join(parts[:i])
            try:
                obj = importlib.import_module(prefix)
            except Exception:
                continue
            try:
                for attr in parts[i:]:
                    obj = getattr(obj, attr)
                return obj
            except Exception:
                continue
        raise IdeError(_([{'kind': 'en', 'text': 'Import failed: %s (%s)'}, {'kind': 'zh_cn', 'text': '导入失败：%s（%s）'}]) % (name, e))


# 常用模块别名：允许直接写 native.import_module("pretty") 等
_NATIVE_ALIASES = {
    'boss': 'calibre.gui2.tweak_book.boss',
    'container': 'calibre.ebooks.oeb.polish.container',
    'polish': 'calibre.ebooks.oeb.polish.main',
    'pretty': 'calibre.ebooks.oeb.polish.pretty',
    'toc': 'calibre.ebooks.oeb.polish.toc',
    'check': 'calibre.ebooks.oeb.polish.check.main',
    'images': 'calibre.ebooks.oeb.polish.images',
    'css': 'calibre.ebooks.oeb.polish.css',
    'replace': 'calibre.ebooks.oeb.polish.replace',
    'upgrade': 'calibre.ebooks.oeb.polish.upgrade',
    'jacket': 'calibre.ebooks.oeb.polish.jacket',
    'opf': 'calibre.ebooks.oeb.polish.opf',
    'subset': 'calibre.ebooks.oeb.polish.subset',
    'embed': 'calibre.ebooks.oeb.polish.embed',
    'hyphenation': 'calibre.ebooks.oeb.polish.hyphenation',
}

@function(
    'native.call', _([{'kind': 'en', 'text': 'Call Calibre native function/method by path.'}, {'kind': 'zh_cn', 'text': '按路径调用 calibre 原生函数/方法'}]),
    _([{'kind': 'en', 'text': 'Call Calibre native APIs in the form of "module_path.function_name" or "object_path.method_name".'}, {'kind': 'zh_cn', 'text': '用“模块路径.函数名”或“对象路径.方法名”的形式调用 calibre 原生 API。'}]),
    details=(
        _([{'kind': 'en', 'text': 'You can call any module function, for example:\n  native.call("calibre.ebooks.oeb.polish.pretty.pretty_all", c)\n  native.call("calibre.ebooks.oeb.polish.images.remove_unused_images", c)\n  native.call("calibre.ebooks.oeb.polish.toc.get_toc", c, verify_destinations=False)\nYou can also call object methods by passing an object instance:\n  native.call("boss.save_book")  # Automatically uses native.boss() as the object\nSpecial prefixes: boss.<method> / gui.<method> / container.<method> will automatically bind the corresponding object.\nArguments are passed as positional parameters in order, and keyword arguments are passed using the params dictionary.\nRequired packages: automatically imported according to the module where the called function resides (internally uses importlib).'}, {'kind': 'zh_cn', 'text': '可调用任意模块函数，例如：\n  native.call("calibre.ebooks.oeb.polish.pretty.pretty_all", c)\n  native.call("calibre.ebooks.oeb.polish.images.remove_unused_images", c)\n  native.call("calibre.ebooks.oeb.polish.toc.get_toc", c, verify_destinations=False)\n也可以调用对象方法，例如传入对象实例：\n  native.call("boss.save_book")  # 自动以 native.boss() 为对象\n特殊前缀：boss.<方法> / gui.<方法> / container.<方法> 会自动绑定对应对象。\n参数依次作为位置参数传入，keyword 参数用 params 字典传入。\n需要的包：按被调用函数所在模块自动导入（内部使用 importlib）。'}])),
    signature='native.call(path: str, *args, params: dict = None) -> Any',
    params=[
        Param('path', 'str', _([{'kind': 'en', 'text': 'Dot-separated path, such as "calibre.ebooks.oeb.polish.pretty.pretty_all" or "container.add_file".'}, {'kind': 'zh_cn', 'text': '点分路径，如 "calibre.ebooks.oeb.polish.pretty.pretty_all" 或 "container.add_file"。'}])),
        Param('args', 'Any', _([{'kind': 'en', 'text': 'Pass positional arguments to the target function in order.'}, {'kind': 'zh_cn', 'text': '按顺序传给目标函数的位置参数。'}]), required=False),
        Param('params', 'dict', _([{'kind': 'en', 'text': 'Dictionary of keyword arguments, default None.'}, {'kind': 'zh_cn', 'text': '关键字参数字典，默认 None。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Return value of the target function.'}, {'kind': 'zh_cn', 'text': '目标函数的返回值。'}]),
    returns_type='Any',
    raises=_([{'kind': 'en', 'text': 'Throws an exception (wrapped as IdeError or original exception) when the path cannot be resolved, the target is not callable, or the call fails.'}, {'kind': 'zh_cn', 'text': '路径无法解析、目标不可调用或调用出错时抛出异常（包装为 IdeError 或原异常）。'}]),
    example=(
        _([{'kind': 'en', 'text': '# Call calibre\'s native beautification function\nnative.call("calibre.ebooks.oeb.polish.pretty.pretty_all", native.container())\nnative.boss().apply_container_update_to_gui()\n\n# Delete unused images\nreport = []\nnative.call("calibre.ebooks.oeb.polish.images.remove_unused_images", native.container(), report)\nprint(report)\n\n# Equivalent import syntax:\n# from calibre.ebooks.oeb.polish.images import remove_unused_images\n# from calibre.gui2.tweak_book import current_container\n# remove_unused_images(current_container(), report)'}, {'kind': 'zh_cn', 'text': '# 调用 calibre 原生美化函数\nnative.call("calibre.ebooks.oeb.polish.pretty.pretty_all", native.container())\nnative.boss().apply_container_update_to_gui()\n\n# 删除未使用图片\nreport = []\nnative.call("calibre.ebooks.oeb.polish.images.remove_unused_images", native.container(), report)\nprint(report)\n\n# 等价的 import 写法：\n# from calibre.ebooks.oeb.polish.images import remove_unused_images\n# from calibre.gui2.tweak_book import current_container\n# remove_unused_images(current_container(), report)'}])),
    keywords=('call', '调用', '原生', 'calibre', '函数', '方法'),
)

def native_call(path, *args, **kwargs):
    params = kwargs.pop('params', None)
    if kwargs:
        raise IdeError(_([{'kind': 'en', 'text': 'native.call Only accepts params=... as keyword argument, received: %s'}, {'kind': 'zh_cn', 'text': 'native.call 只接受 params=... 作为关键字参数，收到了：%s'}]) % ', '.join(kwargs))
    path = (path or '').strip()
    if not path:
        raise IdeError(_([{'kind': 'en', 'text': 'Path cannot be empty'}, {'kind': 'zh_cn', 'text': '路径不能为空'}]))
    bound = None
    if '.' in path:
        head, rest = path.split('.', 1)
        if head == 'boss':
            bound, path = require_boss(), rest
        elif head == 'gui':
            bound, path = require_gui(), rest
        elif head == 'container':
            bound, path = require_container(), rest
    obj = bound
    if obj is None:
        # 分离“模块路径.函数名”：从最长前缀开始尝试
        parts = path.split('.')
        func = None
        for i in range(len(parts) - 1, 0, -1):
            try:
                mod = native_import_module('.'.join(parts[:i]))
            except Exception:
                continue
            cur = mod
            ok = True
            for attr in parts[i:]:
                try:
                    cur = getattr(cur, attr)
                except Exception:
                    ok = False
                    break
            if ok:
                func = cur
                break
        if func is None:
            raise IdeError(_([{'kind': 'en', 'text': 'Cannot resolve path: %s'}, {'kind': 'zh_cn', 'text': '无法解析路径：%s'}]) % path)
        obj = func
    else:
        cur = obj
        for attr in path.split('.'):
            try:
                cur = getattr(cur, attr)
            except Exception as e:
                raise IdeError(_([{'kind': 'en', 'text': 'The object has no attribute %s: %s'}, {'kind': 'zh_cn', 'text': '对象没有属性 %s：%s'}]) % (path, e))
        obj = cur
    if not callable(obj):
        raise IdeError(_([{'kind': 'en', 'text': '%s Cannot be called'}, {'kind': 'zh_cn', 'text': '%s 不可调用'}]) % path)
    return obj(*args, **(params or {}))


@function(
    'native.describe', _([{'kind': 'en', 'text': 'View members and signatures of calibre module/object'}, {'kind': 'zh_cn', 'text': '查看 calibre 模块/对象的成员与签名'}]),
    _([{'kind': 'en', 'text': 'List the public members (functions, classes, constants) of a Calibre module or object, used to discover available native APIs.'}, {'kind': 'zh_cn', 'text': '列出某个 calibre 模块或对象的公开成员（函数、类、常量），用于发现可用原生 API。'}]),
    details=(
        _([{'kind': 'en', 'text': 'When you are unsure which functions are in the internal modules of calibre, you can use this function to check (similar to IDE autocompletion):\n  native.describe("calibre.ebooks.oeb.polish.pretty")\nIt returns a list, each item being {"name": member name, "signature": call signature, "summary": first line description}.\nYou can pass in a module path or object path (for example, "calibre.ebooks.oeb.polish.container.Container").\nRequired packages: imported and parsed inside the function using importlib and inspect.'}, {'kind': 'zh_cn', 'text': '当你不确定 calibre 内部模块有哪些函数时，可用本函数查看（类似 IDE 补全）：\n  native.describe("calibre.ebooks.oeb.polish.pretty")\n返回列表，每项为 {"name": 成员名, "signature": 调用签名, "summary": 首行说明}。\n可传入模块路径或对象路径（如 "calibre.ebooks.oeb.polish.container.Container"）。\n需要的包：由函数内部用 importlib + inspect 导入并解析。'}])),
    signature='native.describe(name: str) -> list[dict]',
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'Module or object path.'}, {'kind': 'zh_cn', 'text': '模块或对象路径。'}]))],
    returns=_([{'kind': 'en', 'text': 'Member list, each item contains name / signature / summary.'}, {'kind': 'zh_cn', 'text': '成员列表，每项含 name / signature / summary。'}]),
    returns_type='list[dict]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the path cannot be imported.'}, {'kind': 'zh_cn', 'text': '路径无法导入时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'for m in native.describe("calibre.ebooks.oeb.polish.pretty"):\n    print(m["signature"] or m["name"], "-", m["summary"])\n\n# Equivalent native implementation:\n# import inspect, calibre.ebooks.oeb.polish.pretty as pretty\n# print([n for n in dir(pretty) if not n.startswith("_")])'}, {'kind': 'zh_cn', 'text': 'for m in native.describe("calibre.ebooks.oeb.polish.pretty"):\n    print(m["signature"] or m["name"], "-", m["summary"])\n\n# 等价的原生写法：\n# import inspect, calibre.ebooks.oeb.polish.pretty as pretty\n# print([n for n in dir(pretty) if not n.startswith("_")])'}])),
    keywords=('describe', '成员', '帮助', 'API', '原生'),
)

def native_describe(name):
    from .. import catalog
    name = _NATIVE_ALIASES.get((name or '').strip(), name)
    res = catalog.get_module_members(name)
    if not res.get('ok'):
        raise IdeError(res.get('error') or (_([{'kind': 'en', 'text': 'Cannot view: %s'}, {'kind': 'zh_cn', 'text': '无法查看：%s'}]) % name))
    return [
        {'name': m.get('name', ''), 'signature': m.get('signature', ''), 'summary': m.get('summary', '')}
        for m in res.get('members', [])
    ]


@function(
    'native.metadata', _([{'kind': 'en', 'text': 'Get calibre native Metadata object'}, {'kind': 'zh_cn', 'text': '获取 calibre 原生 Metadata 对象'}]),
    _([{'kind': 'en', 'text': "Returns the current book's calibre Metadata object (mi), which can directly read and write its properties."}, {'kind': 'zh_cn', 'text': '返回当前书籍的 calibre Metadata 对象（mi），可直接读写其属性。'}]),
    details=(
        _([{'kind': 'en', 'text': 'The current book container c.mi is a calibre.ebooks.metadata.book.base.Metadata object, containing fields such as title, authors, publisher, tags, languages, series, identifiers, comments, etc. This function returns the object itself (not a dictionary); after modifying its attributes, you need to write back to the OPF and save for the changes to take effect. Usually, it is recommended to use wrapper functions such as book.metadata()/book.set_title(). Required package (native usage):\n  from calibre.gui2.tweak_book import current_container\n  mi = current_container().mi'}, {'kind': 'zh_cn', 'text': '当前书籍容器 c.mi 是一个 calibre.ebooks.metadata.book.base.Metadata 对象，\n包含 title、authors、publisher、tags、languages、series、identifiers、comments 等字段。\n本函数返回该对象本身（不是字典），修改其属性后需写回 OPF 并保存才会生效；\n通常更推荐使用 book.metadata()/book.set_title() 等封装函数。\n需要的包（原生写法）：\n  from calibre.gui2.tweak_book import current_container\n  mi = current_container().mi'}])),
    signature='native.metadata() -> Metadata',
    returns=_([{'kind': 'en', 'text': 'calibre Metadata object.'}, {'kind': 'zh_cn', 'text': 'calibre 的 Metadata 对象。'}]),
    returns_type='Metadata',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open.'}, {'kind': 'zh_cn', 'text': '未打开书籍时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'mi = native.metadata()\n# Native writing (equivalent):\n# from calibre.gui2.tweak_book import current_container\n# mi = current_container().mi\nprint(mi.title, list(mi.authors), mi.publisher)\nprint("Language:", mi.languages, "Tag:", mi.tags)'}, {'kind': 'zh_cn', 'text': 'mi = native.metadata()\n# 原生写法（等价）：\n# from calibre.gui2.tweak_book import current_container\n# mi = current_container().mi\nprint(mi.title, list(mi.authors), mi.publisher)\nprint("语言:", mi.languages, "标签:", mi.tags)'}])),
    keywords=('metadata', '元数据', 'Metadata', 'mi', '原生'),
)

def native_metadata():
    c = require_container()
    return c.mi
