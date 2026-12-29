#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
运行时辅助：安全地取得 bookedit 的各个内部对象。

bookedit 的内部状态分散在若干全局变量/单例中：

* :func:`get_boss`      —— ``Boss`` 单例，几乎所有编辑操作都经由它完成
* ``gui``               —— 主窗口 ``calibre.gui2.tweak_book.ui.Main``
* :func:`current_container` —— 当前正在编辑的书籍容器 ``Container``
* ``editors``           —— 文件名 -> 编辑器控件的映射
* ``current_container()`` 在未打开书籍时返回 ``None``
"""

from __future__ import absolute_import, division, print_function, unicode_literals
from .i18n import _

import os


class IdeError(Exception):
    """脚本执行期间可预期的错误（由本插件主动抛出，信息为中文）。"""


def get_boss():
    """
    返回 bookedit 的 Boss 单例；在 bookedit 之外调用时返回 None。

    兼容 calibre 不同版本的两种实现：
      * calibre 4.x ~ 9.5：``get_boss.boss``（Boss 实例挂在函数属性上）；
      * calibre 9.21+：模块级 ``_boss``，由 ``get_boss()`` 返回
        （直接执行 ``get_boss()`` 即可，函数已无 ``.boss`` 属性）。
    """
    try:
        import importlib
        _boss_mod = importlib.import_module('calibre.gui2.tweak_book.boss')
    except Exception:
        return None
    fn = getattr(_boss_mod, 'get_boss', None)
    if callable(fn):
        try:
            b = fn()
            if b is not None:
                return b
        except Exception:
            pass
        b = getattr(fn, 'boss', None)
        if b is not None:
            return b
    return getattr(_boss_mod, '_boss', None)


def get_gui():
    """返回 bookedit 主窗口；在 bookedit 之外调用时返回 None。"""
    boss = get_boss()
    if boss is None:
        return None
    return getattr(boss, 'gui', None)


def require_boss():
    boss = get_boss()
    if boss is None:
        raise IdeError(_([{'kind': 'en', 'text': 'Did not find bookedit main window (IDE must be running in the "Edit Book" window).'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口（IDE 必须在「编辑书籍」窗口中运行）'}]))
    return boss


def require_gui():
    gui = get_gui()
    if gui is None:
        raise IdeError(_([{'kind': 'en', 'text': 'Did not find bookedit main window (IDE must be running in the "Edit Book" window).'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口（IDE 必须在「编辑书籍」窗口中运行）'}]))
    return gui


def get_container(required=True):
    """
    返回当前正在编辑的书籍容器。

    未打开书籍时：``required=True`` 抛出 :class:`IdeError`；否则返回 ``None``。
    """
    try:
        from calibre.gui2.tweak_book import current_container
        c = current_container()
    except Exception:
        c = None
    if c is None and required:
        raise IdeError(_([{'kind': 'en', 'text': "No book is currently open; please open a book first in 'Edit Book'."}, {'kind': 'zh_cn', 'text': '当前没有打开书籍，请先在「编辑书籍」中打开一本书'}]))
    return c


def require_container():
    return get_container(required=True)


def get_editors():
    """返回 ``{文件名: 编辑器控件}`` 字典（可能是空字典）。"""
    try:
        from calibre.gui2.tweak_book import editors
        return editors
    except Exception:
        return {}


def get_editor(name=None, required=True):
    """
    返回正在编辑指定文件名的编辑器控件。

    不传 ``name`` 时返回当前标签页的编辑器。文件未在编辑器中打开时：
    ``required=True`` 抛出 :class:`IdeError`。
    """
    gui = require_gui()
    eds = get_editors()
    if name is None:
        ed = gui.central.current_editor
    else:
        ed = eds.get(name)
    if ed is None and required:
        if name is None:
            raise IdeError(_([{'kind': 'en', 'text': 'No file is currently open in the editor; please double-click a file in the file list on the left first.'}, {'kind': 'zh_cn', 'text': '当前没有在编辑器中打开任何文件，请先双击左侧文件列表中的文件'}]))
        raise IdeError(_([{'kind': 'en', 'text': 'File %s is currently not open in the editor, please first call editor.open(%r)'}, {'kind': 'zh_cn', 'text': '文件 %s 当前没有在编辑器中打开，请先调用 editor.open(%r)'}]) % (name, name))
    return ed


def get_current_editor():
    """返回当前标签页的编辑器；没有打开的编辑器时返回 None。"""
    try:
        gui = get_gui()
        if gui is None:
            return None
        return gui.central.current_editor
    except Exception:
        return None


def current_file_name():
    """返回当前正在编辑的文件名（书内规范名），没有则返回 None。"""
    try:
        boss = get_boss()
        if boss is None:
            return None
        return boss.currently_editing
    except Exception:
        return None


def commit_all_editors(boss=None):
    """把编辑器里尚未同步到容器的修改提交进容器。"""
    boss = boss or get_boss()
    if boss is not None:
        try:
            boss.commit_all_editors_to_container()
        except Exception:
            pass


def sync_gui(boss=None, mark_modified=True):
    """
    在直接修改了容器内容之后，刷新 bookedit 界面（文件列表、编辑器、预览等）。

    大多数修改书籍的函数在执行完毕后会自动调用本函数，一般不需要手动调用。
    """
    boss = boss or require_boss()
    boss.apply_container_update_to_gui(mark_as_modified=mark_modified)


def is_book_dir(container):
    """容器是否以文件夹（解包后的 EPUB）形式打开。"""
    return bool(getattr(container, 'is_dir', False))


def invalidate_cache(container, name):
    """
    在直接覆盖书内文件内容（绕过 Container.parsed/commit 机制）之后，清除该文件
    在容器解析缓存中的旧对象，避免 parsed()/check 等继续使用过期内容。
    """
    if container is None:
        return
    for attr in ('parsed_cache',):
        cache = getattr(container, attr, None)
        if isinstance(cache, dict):
            try:
                cache.pop(name, None)
            except Exception:
                pass
    try:
        container.dirtied.discard(name)
    except Exception:
        pass


def safe_decode(data, encoding='utf-8'):
    """把 bytes 解码为 str（忽略解码错误的细节由调用方决定）。"""
    if isinstance(data, bytes):
        return data.decode(encoding)
    return data


def normalize_name(name):
    """规范化书内文件名：去掉开头的 '/'，把反斜杠转成正斜杠。"""
    if not name:
        return name
    name = name.replace('\\', '/')
    while name.startswith('/'):
        name = name[1:]
    return name


def resolve_name(container, name):
    """
    把用户给定的书内文件名解析为容器里的规范名。

    支持：精确名、带前导斜杠、大小写不敏感匹配、以及 ``href`` 形式。
    """
    name = normalize_name(name)
    if container is None:
        return name
    if container.has_name(name):
        return name
    if container.has_name_case_insensitive(name):
        for candidate in container.name_path_map:
            if candidate.lower() == name.lower():
                return candidate
    try:
        resolved = container.href_to_name(name)
        if resolved and container.has_name(resolved):
            return resolved
    except Exception:
        pass
    return name


def file_path(container, name):
    """返回书内文件在磁盘上的绝对路径（临时目录中）。"""
    try:
        return container.name_to_abspath(name)
    except Exception:
        return None


def ensure_path(path):
    """确保文件所在目录存在。"""
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    return path


def human_size(num):
    """把字节数格式化为易读的字符串。"""
    num = float(num)
    for unit in ('B', 'KB', 'MB', 'GB'):
        if abs(num) < 1024.0 or unit == 'GB':
            if unit == 'B':
                return '%d %s' % (int(num), unit)
            return '%.1f %s' % (num, unit)
        num /= 1024.0
    return '%.1f GB' % num
