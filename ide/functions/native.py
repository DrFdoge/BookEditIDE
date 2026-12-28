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
from ..runtime import IdeError, require_boss, require_container, require_gui

register_group(
    'native', 'calibre 原生 API',
    '直接访问 calibre / bookedit 的原生对象与模块（Boss、主窗口、Container、QAction 等），'
    '文档中给出对应的 import 包与用法示例。')


@function(
    'native.version', 'calibre 与 Qt 环境版本',
    '返回 calibre、Python、Qt 绑定（PyQt5/PyQt6）的版本信息。',
    details=(
        '不依赖任何 calibre 内部对象，可用于判断当前运行环境，便于在脚本中做版本分支。\n'
        '需要的包（在函数内部已导入，脚本中若想直接用可照抄）：\n'
        '  from calibre.constants import __version__\n'
        '  import sys\n'
        '  from PyQt6.QtCore import QT_VERSION_STR  # calibre 5+；calibre 4.x 用 PyQt5'),
    signature='native.version() -> dict',
    returns='字典，包含 calibre（calibre 版本号）、python（Python 版本）、qt（Qt 版本字符串，可能为空）、'
            'qt_binding（"PyQt6" / "PyQt5" / 未知）。',
    returns_type='dict',
    raises='不会抛出异常：无法获取的字段返回空字符串或“未知”。',
    example=(
        'info = native.version()\n'
        'print(info["calibre"], info["qt_binding"], info["qt"])\n'
        '# 原生写法（同样效果）：\n'
        '# from calibre.constants import __version__\n'
        '# print(__version__)'),
    keywords=('版本', '环境', 'calibre', 'qt', 'PyQt', 'version'),
)

def native_version():
    import sys
    try:
        from calibre.constants import __version__ as calibre_version
    except Exception:
        calibre_version = ''
    qt_version = ''
    binding = '未知'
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
    'native.boss', '获取 bookedit 的 Boss 单例',
    '返回 bookedit 的核心控制器 Boss 对象（拥有 save_book、edit_file_requested 等方法）。',
    details=(
        'Boss 是 bookedit 的主控制器，几乎所有书籍操作都经由它完成。\n'
        '需要的包 / 原生写法：\n'
        '  from calibre.gui2.tweak_book.boss import get_boss\n'
        '  boss = get_boss()   # calibre 4.x ~ 9.5 也可用 get_boss.boss（本插件已做兼容）\n'
        '常用方法（不同版本可能略有增减）：\n'
        '  boss.save_book() / boss.is_modified() / boss.gui\n'
        '  boss.edit_file_requested(name) / boss.close_editor(name)\n'
        '  boss.add_savepoint(msg) / boss.rewind_savepoint()\n'
        '  boss.commit_all_editors_to_container() / boss.apply_container_update_to_gui()\n'
        '  boss.do_global_undo() / boss.do_global_redo() / boss.check_requested()\n'
        '  boss.reorder_spine(items) / boss.delete_requested(spine_items, other_items)\n'
        '注意：直接调用原生方法后，若修改了书籍内容，请自行刷新界面（见示例中的\n'
        'boss.apply_container_update_to_gui()）。'),
    signature='native.boss() -> Boss',
    returns='bookedit 的 Boss 单例对象。',
    returns_type='Boss',
    raises='不在 bookedit 窗口中运行时抛出 IdeError。',
    example=(
        'boss = native.boss()\n'
        '# 原生写法（等价）：\n'
        '# from calibre.gui2.tweak_book.boss import get_boss\n'
        '# boss = get_boss()\n'
        'print(type(boss).__name__, boss.currently_editing)\n'
        'boss.add_savepoint("脚本存档点")\n'
        'print("当前是否有未保存修改:", book.is_modified())'),
    keywords=('boss', '原生', '原生API', '控制器', 'bookedit'),
)

def native_boss():
    return require_boss()


@function(
    'native.gui', '获取 bookedit 主窗口',
    '返回 bookedit 主窗口（calibre.gui2.tweak_book.ui.Main）对象。',
    details=(
        '主窗口对象包含预览面板（gui.preview）、文件列表（gui.file_list）、\n'
        '中心编辑区（gui.central）、主工具栏动作（gui.action_save 等）。\n'
        '需要的包 / 原生写法：\n'
        '  from calibre.gui2.tweak_book.ui import Main\n'
        '  gui = get_boss().gui\n'
        '常用属性：\n'
        '  gui.preview           预览面板（Preview）\n'
        '  gui.file_list         左侧文件列表\n'
        '  gui.central           中间编辑器容器（current_editor 为当前编辑器）\n'
        '  gui.action_save       保存动作（isEnabled() 表示是否有未保存修改）\n'
        '  gui.actions           全部动作对象（dict：sid -> QAction）'),
    signature='native.gui() -> Main',
    returns='bookedit 主窗口对象。',
    returns_type='Main',
    raises='不在 bookedit 窗口中运行时抛出 IdeError。',
    example=(
        'gui = native.gui()\n'
        '# 原生写法（等价）：\n'
        '# from calibre.gui2.tweak_book.boss import get_boss\n'
        '# gui = get_boss().gui\n'
        'print(gui.windowTitle())\n'
        'print("保存按钮可用:", gui.action_save.isEnabled())\n'
        'preview = gui.preview\n'
        'print("预览面板:", type(preview).__name__)'),
    keywords=('gui', '主窗口', 'Main', '原生', '窗口'),
)

def native_gui():
    return require_gui()


@function(
    'native.container', '获取当前书籍容器 Container',
    '返回当前正在编辑的书籍容器 Container（直接访问文件、OPF、spine 的原生对象）。',
    details=(
        'Container 是 calibre 对 EPUB/AZW3 的内部表示，提供大量原生方法：\n'
        '  c.opfs / c.opf_name / c.opf_version / c.opf_version_parsed\n'
        '  c.mime_map / c.spine_names / c.name_path_map\n'
        '  c.has_name(name) / c.has_name_case_insensitive(name)\n'
        '  c.raw_data(name, decode=False) / c.open(name) / c.parsed(name)\n'
        '  c.add_file(name, data) / c.dirty(name) / c.commit(name)\n'
        '  c.remove_from_xml(elem)\n'
        '需要的包 / 原生写法：\n'
        '  from calibre.gui2.tweak_book import current_container\n'
        '  c = current_container()\n'
        '  from calibre.ebooks.oeb.polish.container import Container\n'
        '修改容器内容后请调用 c.dirty(name) 并刷新界面（boss.apply_container_update_to_gui()）。'),
    signature='native.container() -> Container',
    returns='当前书籍的 Container 对象。',
    returns_type='Container',
    raises='未打开书籍时抛出 IdeError。',
    example=(
        'c = native.container()\n'
        '# 原生写法（等价）：\n'
        '# from calibre.gui2.tweak_book import current_container\n'
        '# c = current_container()\n'
        'print("OPF:", c.opf_name, "版本:", c.opf_version)\n'
        'print("文件数:", len(c.mime_map), "spine:", len(list(c.spine_names)))\n'
        'raw = c.raw_data(c.opf_name, decode=False)\n'
        'print("OPF 字节数:", len(raw))'),
    keywords=('container', '容器', '原生', '当前书籍'),
)

def native_container():
    return require_container()


@function(
    'native.editors', '获取已打开编辑器的映射',
    '返回 bookedit 的 editors 字典：{书内文件名: 编辑器控件}。',
    details=(
        'editors 是 bookedit 的模块级字典，保存当前所有已打开的编辑器标签页。\n'
        '每个编辑器控件的常用属性/方法：\n'
        '  ed.editor            底层 TextEdit（QPlainTextEdit 子类）\n'
        '  ed.syntax            语法（"html" / "css" / "xml" / ...）或 None\n'
        '  ed.selected_text     当前选中的文本（属性，不同版本可能是方法）\n'
        '  ed.is_modified / ed.is_synced_to_container\n'
        '  ed.replace_data(text) / ed.get_raw_data()\n'
        '需要的包 / 原生写法：\n'
        '  from calibre.gui2.tweak_book import editors\n'
        '  eds = editors'),
    signature='native.editors() -> dict[str, Editor]',
    returns='字典：键为书内文件名，值为编辑器控件。',
    returns_type='dict',
    raises='不在 bookedit 中运行时返回空字典。',
    example=(
        'eds = native.editors()\n'
        '# 原生写法（等价）：\n'
        '# from calibre.gui2.tweak_book import editors as eds\n'
        'for name, ed in sorted(eds.items()):\n'
        '    print(name, getattr(ed, "syntax", None))'),
    keywords=('editors', '编辑器', '映射', '原生'),
)

def native_editors():
    return runtime.get_editors()


@function(
    'native.action', '获取 bookedit 的 QAction 动作',
    '按动作 sid（如 "save-book"、"check-book"）返回 QAction 对象。',
    details=(
        'bookedit 的所有菜单/工具栏动作都注册在 calibre.gui2.tweak_book.actions 中，\n'
        '每个动作有一个唯一的 sid。可用 ui.actions() 查看全部 sid。\n'
        'QAction 常用方法：trigger()、isEnabled()、isChecked()、setChecked(bool)、\n'
        'setEnabled(bool)、setText(str)、isVisible()、setVisible(bool)。\n'
        '需要的包 / 原生写法：\n'
        '  from calibre.gui2.tweak_book import actions\n'
        '  ac = actions.get("save-book")\n'
        '  ac = actions["check-book"]\n'
        '注意：calibre 4.x 中 actions 也是模块级字典/注册表，接口基本一致。'),
    signature='native.action(sid: str) -> QAction',
    params=[Param('sid', 'str', '动作的 sid，例如 "save-book"、"check-book"、"edit-toc"。')],
    returns='对应的 QAction 对象。',
    returns_type='QAction',
    raises='找不到该 sid 对应的动作时抛出 IdeError。',
    example=(
        'ac = native.action("save-book")\n'
        '# 原生写法（等价）：\n'
        '# from calibre.gui2.tweak_book import actions\n'
        '# ac = actions.get("save-book")\n'
        'print("保存按钮是否可用:", ac.isEnabled())\n'
        '# 触发动作（等同点击按钮）：\n'
        '# ac.trigger()'),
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
        raise IdeError('未找到动作：%s（可用 ui.actions() 查看全部可用 sid）' % sid)
    return ac


@function(
    'native.import_module', '导入任意 calibre / Python 模块',
    '按完整模块路径导入模块并返回模块对象（可导入 calibre 内部模块）。',
    details=(
        '用于在脚本中动态访问 calibre 的内部实现，例如 calibre.ebooks.oeb.polish.pretty、\n'
        'calibre.ebooks.oeb.polish.toc、calibre.gui2.tweak_book.boss 等。\n'
        '也可以传入以点分隔的对象路径（如 "calibre.ebooks.oeb.polish.container.Container"）\n'
        '返回模块中的类/函数。\n'
        '支持的包：任何已安装的 calibre 内部模块与 Python 标准库/第三方库；\n'
        '常用写法：\n'
        '  import calibre.ebooks.oeb.polish.pretty as pretty\n'
        '  from calibre.ebooks.oeb.polish.toc import get_toc\n'
        '  from calibre.ebooks.oeb.polish.check.main import run_checks, fix_errors'),
    signature='native.import_module(name: str) -> module | object',
    params=[Param('name', 'str', '模块路径、模块内对象路径，或预置别名（见详细说明）。')],
    returns='导入得到的模块或对象。',
    returns_type='module | object',
    raises='导入失败时抛出 IdeError，附带失败原因。',
    example=(
        'pretty = native.import_module("calibre.ebooks.oeb.polish.pretty")\n'
        'c = native.container()\n'
        'pretty.pretty_all(c)   # 美化全书 HTML/CSS/OPF\n'
        'native.boss().apply_container_update_to_gui()\n'
        '\n'
        '# 原生写法（等价）：\n'
        '# from calibre.ebooks.oeb.polish import pretty\n'
        '# pretty.pretty_all(current_container())\n'
        '\n'
        'get_toc = native.import_module("calibre.ebooks.oeb.polish.toc.get_toc")'),
    keywords=('import', '模块', '原生', 'calibre', '导入', 'pretty', 'toc'),
)

def native_import_module(name):
    name = (name or '').strip()
    if not name:
        raise IdeError('模块名不能为空')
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
        raise IdeError('导入失败：%s（%s）' % (name, e))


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
    'native.call', '按路径调用 calibre 原生函数/方法',
    '用“模块路径.函数名”或“对象路径.方法名”的形式调用 calibre 原生 API。',
    details=(
        '可调用任意模块函数，例如：\n'
        '  native.call("calibre.ebooks.oeb.polish.pretty.pretty_all", c)\n'
        '  native.call("calibre.ebooks.oeb.polish.images.remove_unused_images", c)\n'
        '  native.call("calibre.ebooks.oeb.polish.toc.get_toc", c, verify_destinations=False)\n'
        '也可以调用对象方法，例如传入对象实例：\n'
        '  native.call("boss.save_book")  # 自动以 native.boss() 为对象\n'
        '特殊前缀：boss.<方法> / gui.<方法> / container.<方法> 会自动绑定对应对象。\n'
        '参数依次作为位置参数传入，keyword 参数用 params 字典传入。\n'
        '需要的包：按被调用函数所在模块自动导入（内部使用 importlib）。'),
    signature='native.call(path: str, *args, params: dict = None) -> Any',
    params=[
        Param('path', 'str', '点分路径，如 "calibre.ebooks.oeb.polish.pretty.pretty_all" 或 "container.add_file"。'),
        Param('args', 'Any', '按顺序传给目标函数的位置参数。', required=False),
        Param('params', 'dict', '关键字参数字典，默认 None。', default=None, required=False),
    ],
    returns='目标函数的返回值。',
    returns_type='Any',
    raises='路径无法解析、目标不可调用或调用出错时抛出异常（包装为 IdeError 或原异常）。',
    example=(
        '# 调用 calibre 原生美化函数\n'
        'native.call("calibre.ebooks.oeb.polish.pretty.pretty_all", native.container())\n'
        'native.boss().apply_container_update_to_gui()\n'
        '\n'
        '# 删除未使用图片\n'
        'report = []\n'
        'native.call("calibre.ebooks.oeb.polish.images.remove_unused_images", native.container(), report)\n'
        'print(report)\n'
        '\n'
        '# 等价的 import 写法：\n'
        '# from calibre.ebooks.oeb.polish.images import remove_unused_images\n'
        '# from calibre.gui2.tweak_book import current_container\n'
        '# remove_unused_images(current_container(), report)'),
    keywords=('call', '调用', '原生', 'calibre', '函数', '方法'),
)

def native_call(path, *args, **kwargs):
    params = kwargs.pop('params', None)
    if kwargs:
        raise IdeError('native.call 只接受 params=... 作为关键字参数，收到了：%s' % ', '.join(kwargs))
    path = (path or '').strip()
    if not path:
        raise IdeError('路径不能为空')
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
            raise IdeError('无法解析路径：%s' % path)
        obj = func
    else:
        cur = obj
        for attr in path.split('.'):
            try:
                cur = getattr(cur, attr)
            except Exception as e:
                raise IdeError('对象没有属性 %s：%s' % (path, e))
        obj = cur
    if not callable(obj):
        raise IdeError('%s 不可调用' % path)
    return obj(*args, **(params or {}))


@function(
    'native.describe', '查看 calibre 模块/对象的成员与签名',
    '列出某个 calibre 模块或对象的公开成员（函数、类、常量），用于发现可用原生 API。',
    details=(
        '当你不确定 calibre 内部模块有哪些函数时，可用本函数查看（类似 IDE 补全）：\n'
        '  native.describe("calibre.ebooks.oeb.polish.pretty")\n'
        '返回列表，每项为 {"name": 成员名, "signature": 调用签名, "summary": 首行说明}。\n'
        '可传入模块路径或对象路径（如 "calibre.ebooks.oeb.polish.container.Container"）。\n'
        '需要的包：由函数内部用 importlib + inspect 导入并解析。'),
    signature='native.describe(name: str) -> list[dict]',
    params=[Param('name', 'str', '模块或对象路径。')],
    returns='成员列表，每项含 name / signature / summary。',
    returns_type='list[dict]',
    raises='路径无法导入时抛出 IdeError。',
    example=(
        'for m in native.describe("calibre.ebooks.oeb.polish.pretty"):\n'
        '    print(m["signature"] or m["name"], "-", m["summary"])\n'
        '\n'
        '# 等价的原生写法：\n'
        '# import inspect, calibre.ebooks.oeb.polish.pretty as pretty\n'
        '# print([n for n in dir(pretty) if not n.startswith("_")])'),
    keywords=('describe', '成员', '帮助', 'API', '原生'),
)

def native_describe(name):
    from .. import catalog
    name = _NATIVE_ALIASES.get((name or '').strip(), name)
    res = catalog.get_module_members(name)
    if not res.get('ok'):
        raise IdeError(res.get('error') or ('无法查看：%s' % name))
    return [
        {'name': m.get('name', ''), 'signature': m.get('signature', ''), 'summary': m.get('summary', '')}
        for m in res.get('members', [])
    ]


@function(
    'native.metadata', '获取 calibre 原生 Metadata 对象',
    '返回当前书籍的 calibre Metadata 对象（mi），可直接读写其属性。',
    details=(
        '当前书籍容器 c.mi 是一个 calibre.ebooks.metadata.book.base.Metadata 对象，\n'
        '包含 title、authors、publisher、tags、languages、series、identifiers、comments 等字段。\n'
        '本函数返回该对象本身（不是字典），修改其属性后需写回 OPF 并保存才会生效；\n'
        '通常更推荐使用 book.metadata()/book.set_title() 等封装函数。\n'
        '需要的包（原生写法）：\n'
        '  from calibre.gui2.tweak_book import current_container\n'
        '  mi = current_container().mi'),
    signature='native.metadata() -> Metadata',
    returns='calibre 的 Metadata 对象。',
    returns_type='Metadata',
    raises='未打开书籍时抛出 IdeError。',
    example=(
        'mi = native.metadata()\n'
        '# 原生写法（等价）：\n'
        '# from calibre.gui2.tweak_book import current_container\n'
        '# mi = current_container().mi\n'
        'print(mi.title, list(mi.authors), mi.publisher)\n'
        'print("语言:", mi.languages, "标签:", mi.tags)'),
    keywords=('metadata', '元数据', 'Metadata', 'mi', '原生'),
)

def native_metadata():
    c = require_container()
    return c.mi
