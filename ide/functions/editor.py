#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
编辑器函数库（命名空间 ``editor``）。

封装 bookedit 内置代码编辑器（``calibre.gui2.tweak_book.editor``）上的操作：
打开/关闭文件、读取与替换编辑器文本、光标与选区、插入文本、查找、格式化、
撤销/重做、提交到容器等。

与 ``files`` 命名空间的区别：``files`` 读写的是容器里已保存的内容；``editor``
操作的是编辑器中「正在编辑的文本」，包含尚未提交的修改。
"""

from __future__ import absolute_import, division, print_function, unicode_literals

from .. import runtime
from ..registry import Param, function, register_group
from ..runtime import IdeError, require_boss, require_container, require_gui

register_group(
    'editor', '编辑器操作',
    '操作 bookedit 自带的代码编辑器：打开文件、读取/替换文本、光标与选区、插入、格式化、撤销。')


def _ed(name=None, required=True):
    """取编辑器控件（未打开时按需自动打开文件）。"""
    boss = require_boss()
    if name is not None:
        name = runtime.resolve_name(require_container(), name)
        eds = runtime.get_editors()
        if name not in eds:
            if not required:
                return None
            require_container()
            if not require_container().has_name(name):
                raise IdeError('书内文件不存在：%s' % name)
            boss.edit_file_requested(name)
        return eds.get(name)
    return runtime.get_editor(None, required=required)


def _selected_text(ed):
    """读取编辑器当前选中的文本（兼容属性/方法两种实现）。"""
    try:
        val = ed.selected_text
        return val() if callable(val) else val
    except Exception:
        try:
            return ed.editor.selected_text
        except Exception:
            return ''


@function(
    'editor.open', '在编辑器中打开文件',
    '在 bookedit 的编辑器标签页中打开指定书内文件并切换过去。',
    details=(
        '如果该文件已经在编辑器中打开，则只是切换到它的标签页；否则读取文件内容并'
        '新建一个标签页。文本类文件（HTML/CSS/OPF 等）才能用编辑器打开。'),
    signature='editor.open(name: str) -> str',
    params=[Param('name', 'str', '书内文件名。')],
    returns='实际打开的文件名。',
    returns_type='str',
    raises='未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。',
    example='editor.open("OEBPS/chapter1.xhtml")',
    keywords=('打开', 'open', '标签页'),
)

def editor_open(name):
    boss = require_boss()
    c = require_container()
    name = runtime.resolve_name(c, name)
    if not c.has_name(name):
        raise IdeError('书内文件不存在：%s' % name)
    ed = boss.edit_file_requested(name)
    if ed is None:
        raise IdeError('该文件类型不支持在编辑器中打开：%s（%s）' % (name, c.mime_map.get(name, '未知类型')))
    return name


@function(
    'editor.close', '关闭编辑器标签页',
    '关闭指定文件的编辑器标签页（不传文件名则关闭当前标签页）。',
    details='调用 bookedit 关闭指定文件对应的编辑器标签页；省略 name 时关闭当前标签页。文件当前没有在编辑器中打开时什么也不做。',
    signature='editor.close(name: str = None) -> None',
    returns='无返回值（None）。',
    returns_type='None',
    raises='未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。',
    params=[Param('name', 'str', '要关闭的文件名；省略则关闭当前文件。', default=None, required=False)],
    example='editor.close("OEBPS/ch1.xhtml")',
    keywords=('关闭', 'close'),
)

def editor_close(name=None):
    boss = require_boss()
    if name is None:
        name = runtime.current_file_name()
        if not name:
            return
    name = runtime.resolve_name(require_container(), name)
    if name in runtime.get_editors():
        boss.close_editor(name)


@function(
    'editor.current', '当前编辑的文件名',
    '返回当前标签页正在编辑的书内文件名；没有打开文件时返回 None。',
    details='读取 bookedit 当前正在编辑的文件（boss.currently_editing）；没有打开任何编辑器时返回 None。',
    signature='editor.current() -> str | None',
    returns='书内文件名或 None。',
    returns_type='str | None',
    example='print("正在编辑:", editor.current())',
    keywords=('当前', 'current', '文件名'),
)

def editor_current():
    return runtime.current_file_name()


@function(
    'editor.list', '已打开的编辑器列表',
    '列出当前在编辑器标签页中打开的所有文件名。',
    details='返回当前已打开编辑器标签页对应的书内文件名，按字母排序。',
    signature='editor.list() -> list[str]',
    returns='文件名列表。',
    returns_type='list[str]',
    example='print(editor.list())',
    keywords=('列表', '打开', 'tabs'),
)

def editor_list():
    return sorted(runtime.get_editors().keys())


@function(
    'editor.text', '读取编辑器中的文本',
    '读取编辑器中正在编辑的文本（包含尚未保存的修改）。',
    details=(
        '不传文件名时读取当前标签页；传入文件名时读取对应编辑器。'
        '若指定的文件未在编辑器中打开，会自动打开它。'),
    signature='editor.text(name: str = None) -> str',
    params=[Param('name', 'str', '可选的文件名，省略则取当前编辑器。', default=None, required=False)],
    returns='编辑器中的完整文本。',
    returns_type='str',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    example='text = editor.text()\nprint("当前文档共", len(text), "个字符")',
    keywords=('文本', 'text', '内容', '读取'),
)

def editor_text(name=None):
    ed = _ed(name)
    if ed is None:
        raise IdeError('当前没有打开任何编辑器')
    return ed.get_raw_data()


@function(
    'editor.set_text', '替换编辑器中的全部文本',
    '用给定文本整体替换编辑器中的内容（可撤销）。',
    details=(
        '替换后的内容只在编辑器中生效，尚未写入容器；调用 editor.commit() 或'
        ' book.save() 才会写回书籍。'),
    signature='editor.set_text(text: str, name: str = None) -> str',
    params=[
        Param('text', 'str', '新的文本内容。'),
        Param('name', 'str', '可选的文件名，省略则操作当前编辑器。', default=None, required=False),
    ],
    returns='实际修改后的字符数。',
    returns_type='int',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    example='editor.set_text("<html><body><p>Hello</p></body></html>")',
    modifies=True,
    keywords=('替换', '设置', 'set', '文本'),
)

def editor_set_text(text, name=None):
    ed = _ed(name)
    ed.replace_data(str(text), only_if_different=False)
    return len(str(text))


@function(
    'editor.insert', '在光标处插入文本',
    '在编辑器当前光标位置插入一段文本（会替换掉当前选中的内容）。',
    details='通过 QTextCursor.insertText 在光标处插入文本，当前有选区时会替换选区；与 editor.set_text 不同，只改动光标位置附近的内容。',
    signature='editor.insert(text: str, name: str = None) -> str',
    params=[
        Param('text', 'str', '要插入的文本。'),
        Param('name', 'str', '可选的文件名，省略则操作当前编辑器。', default=None, required=False),
    ],
    returns='插入的字符数说明。',
    returns_type='str',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    example='editor.insert("<p>新段落</p>")',
    modifies=True,
    keywords=('插入', 'insert', '光标'),
)

def editor_insert(text, name=None):
    ed = _ed(name)
    te = ed.editor
    c = te.textCursor()
    c.insertText(str(text))
    te.setTextCursor(c)
    return '已插入 %d 个字符' % len(str(text))


@function(
    'editor.goto_line_col', '跳转到指定行',
    '把光标移动到指定行（可指定列），并滚动到可见位置。',
    details='行号从 1 开始。传入 ``col`` 时列号从 0 开始。',
    signature='editor.goto_line_col(line: int, col: int = None, name: str = None) -> str',
    params=[
        Param('line', 'int', '目标行号（从 1 开始）。'),
        Param('col', 'int', '可选的目标列号（从 0 开始）。', default=None, required=False),
        Param('name', 'str', '可选的文件名，省略则操作当前编辑器。', default=None, required=False),
    ],
    returns='提示信息。',
    returns_type='str',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    example='editor.goto_line_col(10)\neditor.goto_line_col(10, 4)',
    keywords=('跳转', '行号', 'goto', '定位'),
)

def editor_goto_line_col(line, col=None, name=None):
    ed = _ed(name)
    ed.go_to_line(int(line), col=col)
    ed.set_focus()
    return '光标已移动到第 %d 行' % int(line)


@function(
    'editor.goto_offset', '跳转到指定行',
    '把光标移动到指定偏移，并滚动到可见位置。',
    details='偏移从 0 开始。',
    signature='editor.goto_offset(offset: int, name: str = None) -> str',
    params=[
        Param('offset', 'int', '偏移 0 开始）。'),
        Param('name', 'str', '可选的文件名，省略则操作当前编辑器。', default=None, required=False),
    ],
    returns='提示信息。',
    returns_type='str',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    example='editor.goto_offset(10)\neditor.goto_offset(10, 4)',
    keywords=('跳转', '偏移', 'goto', '定位'),
)

def editor_goto_offset(offset, name=None):
    ed = _ed(name)
    c=ed.editor.textCursor()
    c.setPosition(int(offset))
    ed.editor.setTextCursor(c)
    ed.set_focus()
    return '光标已移动到偏移 %d' % int(offset)


@function(
    'editor.cursor_line_col', '获取光标行列位置',
    '返回当前光标所在的行号与列号。',
    details='读取编辑器 QTextCursor 的 blockNumber（转为从 1 开始的行号）。\n可通过use_columnNumber选择使用columnNumber（相对编辑器的行数） positionInBlock（默认。相对这一段句子开头的字符偏移）。',
    signature='editor.cursor_line_col(name: str = None, use_columnNumber: bool = False) -> dict',
    params=[Param('name', 'str', '可选的文件名，省略则操作当前编辑器。', default=None, required=False),Param('use_columnNumber', 'bool', '可选的切换控制，省略则使用positionInBlock。', default=None, required=False)],
    returns='字典 {"line": 行号(从1开始), "col": 列号(从0开始)}。',
    returns_type='dict',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    example='pos = editor.cursor_line_col()\nprint("光标在", pos["line"], "行", pos["col"], "列")',
    keywords=('光标', 'cursor_line_col', '位置'),
)

def editor_cursor_line_col(name=None, use_columnNumber=False):
    ed = _ed(name)
    c = ed.editor.textCursor()
    line = c.blockNumber()
    if use_columnNumber:
        col = c.columnNumber()
    else:
        col = c.positionInBlock()
    return {'line': line + 1, 'col': col}

@function(
    'editor.cursor_position', '获取光标位置偏移',
    '返回当前光标偏移量。',
    details='读取编辑器 QTextCursor 的 position()。',
    signature='editor.cursor_position(name: str = None) -> int',
    params=[Param('name', 'str', '可选的文件名，省略则操作当前编辑器。', default=None, required=False)],
    returns='int 数值 offset',
    returns_type='int',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    example='offset = editor.cursor_position()\nprint("光标在偏移量",offset)',
    keywords=('光标', 'cursor_position', '位置'),
)

def editor_cursor_position(name=None):
    ed = _ed(name)
    c = ed.editor.textCursor()
    return int(c.position())



@function(
    'editor.selection', '获取选中的文本',
    '返回编辑器当前选中的文本；没有选中时返回空字符串。',
    details='读取当前编辑器中选中的文本；兼容 bookedit 不同版本中 selected_text 属性/方法的差异，没有选区时返回空字符串。',
    signature='editor.selection(name: str = None) -> str',
    params=[Param('name', 'str', '可选的文件名，省略则操作当前编辑器。', default=None, required=False)],
    returns='选中的文本。',
    returns_type='str',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    example='print("选中了:", repr(editor.selection()))',
    keywords=('选区', 'selection', '选中'),
)

def editor_selection(name=None):
    return _selected_text(_ed(name))


@function(
    'editor.select_all', '全选',
    '选中编辑器中的全部文本。',
    details='调用编辑器控件的 select_all()，选中整个文档。',
    signature='editor.select_all(name: str = None) -> None',
    returns='无返回值（None）。',
    returns_type='None',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    params=[Param('name', 'str', '可选的文件名，省略则操作当前编辑器。', default=None, required=False)],
    example='editor.select_all()',
    keywords=('全选', 'select_all'),
)

def editor_select_all(name=None):
    _ed(name).editor.select_all()


@function(
    'editor.select_area_offset', '按字符绝对偏移选中文本',
    '选中从 start 到 end（字符偏移，从 0 开始）之间的文本。',
    details='通过 QTextCursor 设置选区：先定位到 start，再用 KeepAnchor 移动到 end；返回实际选中的文本。',
    signature='editor.select_area_offset(start: int, end: int, name: str = None) -> str',
    params=[
        Param('start', 'int', '选区起点（字符偏移，从 0 开始）。'),
        Param('end', 'int', '选区终点（字符偏移，不含）。'),
        Param('name', 'str', '可选的文件名，省略则操作当前编辑器。', default=None, required=False),
    ],
    returns='选中的文本。',
    returns_type='str',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    example='editor.select_area_offset(0, 50)',
    keywords=('选区', 'select', '范围'),
)

def editor_select_area_offset(start, end, name=None):
    ed = _ed(name)
    te = ed.editor
    c = te.textCursor()
    c.clearSelection()
    c.setPosition(int(start))
    from ..qt_compat import QTextCursor
    c.setPosition(int(end), QTextCursor.MoveMode.KeepAnchor)
    te.setTextCursor(c)
    return _selected_text(ed)

@function(
    'editor.select_cursor_offset', '按相对指针偏移选中文本',
    '选中从指针当前位置到偏移（正数向右）之间的文本。',
    details='通过 QTextCursor 设置选区再用 KeepAnchor 移动到 offset；返回实际选中的文本。',
    signature='editor.select_cursor_offset(offset: int, name: str = None) -> str',
    params=[
        Param('offset', 'int', '选区偏移量。'),
        Param('name', 'str', '可选的文件名，省略则操作当前编辑器。', default=None, required=False),
    ],
    returns='选中的文本。',
    returns_type='str',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    example='editor.select_cursor_offset(50)',
    keywords=('选区', 'select_cursor_offset', '范围'),
)

def editor_select_cursor_offset(offset, name=None):
    ed = _ed(name)
    te = ed.editor
    c = te.textCursor()
    c.clearSelection()
    from ..qt_compat import QTextCursor
    c.setPosition(int(offset+editor_cursor_position(name)), QTextCursor.MoveMode.KeepAnchor)
    te.setTextCursor(c)
    return _selected_text(ed)



@function(
    'editor.wrap', '包裹选中的文本',
    '用前缀和后缀包裹当前选中的文本（例如用 <b>…</b> 加粗）。',
    details=(
        '若当前没有选中任何文本，会在光标处插入「前缀+后缀」并把光标放到中间，'
        '方便继续输入。'),
    signature='editor.wrap(prefix: str, suffix: str, name: str = None) -> str',
    params=[
        Param('prefix', 'str', '包裹在选区前面的文本。'),
        Param('suffix', 'str', '包裹在选区后面的文本。'),
        Param('name', 'str', '可选的文件名，省略则操作当前编辑器。', default=None, required=False),
    ],
    returns='处理后的文本说明。',
    returns_type='str',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    example='editor.wrap("<em>", "</em>")',
    modifies=True,
    keywords=('包裹', 'wrap', '标签'),
)

def editor_wrap(prefix, suffix, name=None):
    ed = _ed(name)
    te = ed.editor
    c = te.textCursor()
    sel = str(c.selectedText() or '').replace('\u2029', '\n')
    c.insertText(str(prefix) + sel + str(suffix))
    if not sel:
        # 无选区：把光标放到中间
        pos = c.position() - len(str(suffix))
        c.setPosition(pos)
    te.setTextCursor(c)
    return '已包裹 %d 个字符' % len(sel)


@function(
    'editor.find', '在编辑器中查找文本',
    '在编辑器中查找指定文本并把光标定位（选中）到第一个匹配处。',
    details=(
        '使用编辑器自带的查找实现，从当前光标位置向后查找；找完会自动回绕。'
        '找到返回 True 并选中匹配文本，找不到返回 False。'),
    signature='editor.find(text: str, regex: bool = False, name: str = None) -> bool',
    params=[
        Param('text', 'str', '要查找的文本或正则表达式。'),
        Param('regex', 'bool', '为 True 时把 text 视为正则表达式。', default=False, required=False),
        Param('name', 'str', '可选的文件名，省略则操作当前编辑器。', default=None, required=False),
    ],
    returns='找到返回 True，否则返回 False。',
    returns_type='bool',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    example='if editor.find("chapter"):\n    print("找到了")',
    keywords=('查找', 'find', '搜索'),
)

def editor_find(text, regex=False, name=None):
    # calibre 的 find_text 期望 regex 包编译出的 RegexPattern（会读取 pat.flags & regex.REVERSE），
    # 优先用 calibre / Qt 自带的 regex 包，缺失时才退回标准库 re。
    try:
        import regex as _re
    except Exception:
        import re as _re
    ed = _ed(name)
    pat = _re.compile(str(text) if regex else _re.escape(str(text)))
    ok = ed.editor.find_text(pat, wrap=True)
    if ok:
        ed.set_focus()
    return bool(ok)


@function(
    'editor.undo', '编辑器撤销',
    '撤销编辑器中最近一次输入。',
    details='调用 bookedit 的 do_editor_undo，撤销当前活动编辑器最近一次输入（不是书籍级撤销）。',
    signature='editor.undo() -> None',
    returns='无返回值（None）。',
    returns_type='None',
    raises='未找到 bookedit 主窗口时抛出 IdeError。',
    example='editor.undo()',
    keywords=('撤销', 'undo'),
)

def editor_undo():
    require_boss().do_editor_undo()


@function(
    'editor.redo', '编辑器重做',
    '重做编辑器中最近一次被撤销的输入。',
    details='调用 bookedit 的 do_editor_redo，重做当前活动编辑器最近一次被撤销的输入。',
    signature='editor.redo() -> None',
    returns='无返回值（None）。',
    returns_type='None',
    raises='未找到 bookedit 主窗口时抛出 IdeError。',
    example='editor.redo()',
    keywords=('重做', 'redo'),
)

def editor_redo():
    require_boss().do_editor_redo()


@function(
    'editor.cut', '剪切',
    '剪切编辑器中当前选中的文本到剪贴板。',
    details='调用 bookedit 的剪切动作，把当前编辑器选中的文本放入系统剪贴板。',
    signature='editor.cut() -> None',
    returns='无返回值（None）。',
    returns_type='None',
    raises='未找到 bookedit 主窗口时抛出 IdeError。',
    example='editor.cut()',
    keywords=('剪切', 'cut'),
)

def editor_cut():
    require_boss().do_editor_cut()


@function(
    'editor.copy', '复制',
    '复制编辑器中当前选中的文本到剪贴板。',
    details='调用 bookedit 的复制动作，把当前编辑器选中的文本放入系统剪贴板。',
    signature='editor.copy() -> None',
    returns='无返回值（None）。',
    returns_type='None',
    raises='未找到 bookedit 主窗口时抛出 IdeError。',
    example='editor.copy()',
    keywords=('复制', 'copy'),
)

def editor_copy():
    require_boss().do_editor_copy()


@function(
    'editor.paste', '粘贴',
    '把剪贴板内容粘贴到编辑器光标处。',
    details='调用 bookedit 的粘贴动作，把剪贴板内容插入编辑器当前光标位置。',
    signature='editor.paste() -> None',
    returns='无返回值（None）。',
    returns_type='None',
    raises='未找到 bookedit 主窗口时抛出 IdeError。',
    example='editor.paste()',
    keywords=('粘贴', 'paste'),
)

def editor_paste():
    require_boss().do_editor_paste()


@function(
    'editor.format', '格式化选中文本',
    '对 HTML 编辑器中选中的文本应用富文本格式（加粗、斜体、下划线等）。',
    details=(
        '仅在 HTML 编辑器中有效。支持的格式：bold、italic、underline、strikethrough、'
        'superscript、subscript、justify-left、justify-center、justify-right、justify-fill。'
        'color 与 background-color 会弹出取色对话框，不建议在脚本中使用。'),
    signature='editor.format(kind: str, name: str = None) -> str',
    params=[
        Param('kind', 'str', '格式名称，如 "bold"、"italic"、"underline"。'),
        Param('name', 'str', '可选的文件名，省略则操作当前编辑器。', default=None, required=False),
    ],
    returns='提示信息。',
    returns_type='str',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    example='editor.format("bold")',
    modifies=True,
    keywords=('格式', '加粗', '斜体', 'format', 'bold'),
)

def editor_format(kind, name=None):
    ed = _ed(name)
    if getattr(ed, 'syntax', None) != 'html':
        raise IdeError('editor.format 只支持 HTML 编辑器（当前编辑器语法：%s）' % getattr(ed, 'syntax', '未知'))
    kind = str(kind)
    allowed = {'bold', 'italic', 'underline', 'strikethrough', 'superscript',
               'subscript', 'justify_left', 'justify_center', 'justify_right',
               'justify_fill', 'justify-left', 'justify-center', 'justify-right', 'justify-fill'}
    if kind not in allowed:
        raise IdeError('不支持的格式：%s（可用：%s）' % (kind, ', '.join(sorted(allowed))))
    key = kind.replace('-', '_')
    # format_text 对 justify_xxx 会取最后一个下划线后的部分作为 text-align 属性值，
    # HTML 中两端对齐的值是 justify 而不是 fill。
    if key == 'justify_fill':
        key = 'justify_justify'
    ed.editor.format_text(key)
    return '已应用格式 %s' % kind


@function(
    'editor.insert_tag', '插入 HTML 标签',
    '在光标处插入指定名称的 HTML 标签（如 p、div、h2）。',
    details='调用编辑器的 insert_tag()，根据当前语法插入对应标签（HTML 编辑器中插入如 <p></p>），并把光标放到标签中间。',
    signature='editor.insert_tag(tag: str, name: str = None) -> str',
    params=[
        Param('tag', 'str', '标签名，例如 "p"。'),
        Param('name', 'str', '可选的文件名，省略则操作当前编辑器。', default=None, required=False),
    ],
    returns='提示信息。',
    returns_type='str',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    example='editor.insert_tag("blockquote")',
    modifies=True,
    keywords=('标签', 'tag', '插入'),
)

def editor_insert_tag(tag, name=None):
    ed = _ed(name)
    ed.editor.insert_tag(str(tag))
    return '已插入标签 <%s>' % tag


@function(
    'editor.smart_comment', '切换注释',
    '对选中内容或当前行切换注释状态（HTML/CSS 为 <!-- … -->，其它按语言语法）。',
    details='调用编辑器自带的 smart_comment()，对选中文本或当前行切换块注释/行注释（HTML/CSS 使用对应注释语法）。',
    signature='editor.smart_comment(name: str = None) -> None',
    returns='无返回值（None）。',
    returns_type='None',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    params=[Param('name', 'str', '可选的文件名，省略则操作当前编辑器。', default=None, required=False)],
    example='editor.smart_comment()',
    keywords=('注释', 'comment'),
)

def editor_smart_comment(name=None):
    _ed(name).editor.smart_comment()


@function(
    'editor.sort_css', '排序 CSS 规则',
    '对 CSS 编辑器中选中的规则（或整个样式表）按选择器排序。',
    details='仅在 CSS 编辑器中有效：调用编辑器 sort_css() 按选择器顺序重排样式规则；当前编辑器不是 CSS 语法时会抛出 IdeError。',
    signature='editor.sort_css(name: str = None) -> None',
    returns='无返回值（None）。',
    returns_type='None',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    params=[Param('name', 'str', '可选的文件名，省略则操作当前编辑器。', default=None, required=False)],
    example='editor.sort_css()',
    keywords=('css', '排序', 'sort'),
)

def editor_sort_css(name=None):
    ed = _ed(name)
    if getattr(ed, 'syntax', None) != 'css':
        raise IdeError('editor.sort_css 只支持 CSS 编辑器（当前编辑器语法：%s）' % getattr(ed, 'syntax', '未知'))
    ed.editor.sort_css()


@function(
    'editor.change_case', '转换选中文本大小写',
    '把选中的文本转换为小写、大写、首字母大写等。',
    details='action 可取：lower（小写）、upper（大写）、capitalize（句首大写）、title（每词首字母大写）、swap（反转大小写）。',
    signature='editor.change_case(action: str, name: str = None) -> str',
    params=[
        Param('action', 'str', '"lower"、"upper"、"capitalize"、"title" 或 "swap"。'),
        Param('name', 'str', '可选的文件名，省略则操作当前编辑器。', default=None, required=False),
    ],
    returns='提示信息。',
    returns_type='str',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    example='editor.change_case("upper")',
    modifies=True,
    keywords=('大小写', 'case', '转换'),
)

def editor_change_case(action, name=None):
    ed = _ed(name)
    action = str(action).lower()
    if action not in ('lower', 'upper', 'capitalize', 'title', 'swap'):
        raise IdeError('不支持的大小写转换：%s（可用：lower/upper/capitalize/title/swap）' % action)
    ed.editor.change_case(action)
    return '已转换大小写：%s' % action


@function(
    'editor.modified', '编辑器是否有未提交修改',
    '判断编辑器中的文本是否被修改过（与容器中的内容不一致）。',
    details='检查编辑器的 is_synced_to_container / is_modified 状态；内容与容器不一致或有未提交修改时返回 True。',
    signature='editor.modified(name: str = None) -> bool',
    params=[Param('name', 'str', '可选的文件名，省略则取当前编辑器。', default=None, required=False)],
    returns='已修改返回 True。',
    returns_type='bool',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    example='print("有修改" if editor.modified() else "未修改")',
    keywords=('修改', '同步', 'modified'),
)

def editor_modified(name=None):
    ed = _ed(name)
    return not bool(getattr(ed, 'is_synced_to_container', True)) or bool(getattr(ed, 'is_modified', False))


@function(
    'editor.commit', '把编辑器内容提交到容器',
    '把编辑器里尚未提交的修改写回书籍容器（不保存到磁盘）。',
    details=(
        '提交后，files.read() 就能读到最新内容；它会把修改计入书籍的「未保存」状态。'
        '若想同时保存到磁盘，请再调用 book.save()。'),
    signature='editor.commit(name: str = None) -> str',
    params=[Param('name', 'str', '可选的文件名，省略则提交当前编辑器。', default=None, required=False)],
    returns='提示信息。',
    returns_type='str',
    raises='未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。',
    example='editor.commit()\nbook.save()',
    modifies=True,
    keywords=('提交', 'commit', '同步'),
)

def editor_commit(name=None):
    boss = require_boss()
    require_container()
    if name is None:
        name = runtime.current_file_name()
        if name is None:
            raise IdeError('当前没有打开任何编辑器')
    name = runtime.resolve_name(require_container(), name)
    if name not in runtime.get_editors():
        raise IdeError('文件 %s 当前没有在编辑器中打开' % name)
    boss.commit_editor_to_container(name)
    runtime.sync_gui(boss)
    return '已提交 %s 到容器' % name


@function(
    'editor.focus', '聚焦编辑器',
    '把键盘焦点交给当前（或指定）编辑器。',
    details='调用编辑器控件的 set_focus()，把键盘焦点切到编辑器（省略 name 时作用于当前编辑器）。',
    signature='editor.focus(name: str = None) -> None',
    returns='无返回值（None）。',
    returns_type='None',
    raises='指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。',
    params=[Param('name', 'str', '可选的文件名，省略则聚焦当前编辑器。', default=None, required=False)],
    example='editor.focus()',
    keywords=('聚焦', '焦点', 'focus'),
)

def editor_focus(name=None):
    _ed(name).set_focus()
