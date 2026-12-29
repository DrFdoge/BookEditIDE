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
from ..i18n import _

from .. import runtime
from ..registry import Param, function, register_group
from ..runtime import IdeError, require_boss, require_container, require_gui

register_group(
    'editor', _([{'kind': 'en', 'text': 'Editor operations'}, {'kind': 'zh_cn', 'text': '编辑器操作'}]),
    _([{'kind': 'en', 'text': 'Operation bookedit Built-in code editor: open file, read/replace text, cursor and selection, insert, format, undo.'}, {'kind': 'zh_cn', 'text': '操作 bookedit 自带的代码编辑器：打开文件、读取/替换文本、光标与选区、插入、格式化、撤销。'}]))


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
                raise IdeError(_([{'kind': 'en', 'text': 'The file does not exist in the book: %s'}, {'kind': 'zh_cn', 'text': '书内文件不存在：%s'}]) % name)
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
    'editor.open', _([{'kind': 'en', 'text': 'Open a file in the editor'}, {'kind': 'zh_cn', 'text': '在编辑器中打开文件'}]),
    _([{'kind': 'en', 'text': 'Open the specified in-book file in the editor tab of bookedit and switch to it.'}, {'kind': 'zh_cn', 'text': '在 bookedit 的编辑器标签页中打开指定书内文件并切换过去。'}]),
    details=(
        _([{'kind': 'en', 'text': 'If the file is already open in the editor, it will just switch to its tab; otherwise, it reads the file content and creates a new tab. Only text-based files (HTML/CSS/OPF, etc.) can be opened with the editor.'}, {'kind': 'zh_cn', 'text': '如果该文件已经在编辑器中打开，则只是切换到它的标签页；否则读取文件内容并新建一个标签页。文本类文件（HTML/CSS/OPF 等）才能用编辑器打开。'}])),
    signature='editor.open(name: str) -> str',
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'File name in the book.'}, {'kind': 'zh_cn', 'text': '书内文件名。'}]))],
    returns=_([{'kind': 'en', 'text': 'The actual opened file name.'}, {'kind': 'zh_cn', 'text': '实际打开的文件名。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found. Throws IdeError if the book is not open.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。'}]),
    example='editor.open("OEBPS/chapter1.xhtml")',
    keywords=('打开', 'open', '标签页'),
)

def editor_open(name):
    boss = require_boss()
    c = require_container()
    name = runtime.resolve_name(c, name)
    if not c.has_name(name):
        raise IdeError(_([{'kind': 'en', 'text': 'The file does not exist in the book: %s'}, {'kind': 'zh_cn', 'text': '书内文件不存在：%s'}]) % name)
    ed = boss.edit_file_requested(name)
    if ed is None:
        raise IdeError(_([{'kind': 'en', 'text': 'This file type is not supported for opening in the editor: %s (%s)'}, {'kind': 'zh_cn', 'text': '该文件类型不支持在编辑器中打开：%s（%s）'}]) % (name, c.mime_map.get(name, _([{'kind': 'en', 'text': 'Unknown type'}, {'kind': 'zh_cn', 'text': '未知类型'}]))))
    return name


@function(
    'editor.close', _([{'kind': 'en', 'text': 'Close Editor Tab'}, {'kind': 'zh_cn', 'text': '关闭编辑器标签页'}]),
    _([{'kind': 'en', 'text': 'Close the editor tab of the specified file (if no file name is passed, close the current tab).'}, {'kind': 'zh_cn', 'text': '关闭指定文件的编辑器标签页（不传文件名则关闭当前标签页）。'}]),
    details=_([{'kind': 'en', 'text': 'Call bookedit to close the editor tab corresponding to the specified file; if name is omitted, close the current tab. Does nothing if the file is not open in the editor.'}, {'kind': 'zh_cn', 'text': '调用 bookedit 关闭指定文件对应的编辑器标签页；省略 name 时关闭当前标签页。文件当前没有在编辑器中打开时什么也不做。'}]),
    signature='editor.close(name: str = None) -> None',
    returns=_([{'kind': 'en', 'text': 'No return value (None).'}, {'kind': 'zh_cn', 'text': '无返回值（None）。'}]),
    returns_type='None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found. Throws IdeError if the book is not open.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。'}]),
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'Filename to close; if omitted, closes the current file.'}, {'kind': 'zh_cn', 'text': '要关闭的文件名；省略则关闭当前文件。'}]), default=None, required=False)],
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
    'editor.current', _([{'kind': 'en', 'text': 'Currently edited file name'}, {'kind': 'zh_cn', 'text': '当前编辑的文件名'}]),
    _([{'kind': 'en', 'text': 'Returns the file name within the book currently being edited in the tab; returns None if no file is opened.'}, {'kind': 'zh_cn', 'text': '返回当前标签页正在编辑的书内文件名；没有打开文件时返回 None。'}]),
    details=_([{'kind': 'en', 'text': 'Read bookedit currently being edited file (boss.currently_editing); returns None if no editor is open.'}, {'kind': 'zh_cn', 'text': '读取 bookedit 当前正在编辑的文件（boss.currently_editing）；没有打开任何编辑器时返回 None。'}]),
    signature='editor.current() -> str | None',
    returns=_([{'kind': 'en', 'text': 'File name in the book or None.'}, {'kind': 'zh_cn', 'text': '书内文件名或 None。'}]),
    returns_type='str | None',
    example=_([{'kind': 'en', 'text': 'print("Editing:", editor.current())'}, {'kind': 'zh_cn', 'text': 'print("正在编辑:", editor.current())'}]),
    keywords=('当前', 'current', '文件名'),
)

def editor_current():
    return runtime.current_file_name()


@function(
    'editor.list', _([{'kind': 'en', 'text': 'List of opened editors'}, {'kind': 'zh_cn', 'text': '已打开的编辑器列表'}]),
    _([{'kind': 'en', 'text': 'List all filenames currently open in editor tabs.'}, {'kind': 'zh_cn', 'text': '列出当前在编辑器标签页中打开的所有文件名。'}]),
    details=_([{'kind': 'en', 'text': 'Returns the file names within the book corresponding to the currently opened editor tabs, sorted alphabetically.'}, {'kind': 'zh_cn', 'text': '返回当前已打开编辑器标签页对应的书内文件名，按字母排序。'}]),
    signature='editor.list() -> list[str]',
    returns=_([{'kind': 'en', 'text': 'List of file names.'}, {'kind': 'zh_cn', 'text': '文件名列表。'}]),
    returns_type='list[str]',
    example='print(editor.list())',
    keywords=('列表', '打开', 'tabs'),
)

def editor_list():
    return sorted(runtime.get_editors().keys())


@function(
    'editor.text', _([{'kind': 'en', 'text': 'Read the text in the editor'}, {'kind': 'zh_cn', 'text': '读取编辑器中的文本'}]),
    _([{'kind': 'en', 'text': 'Read the text currently being edited in the editor (including unsaved changes).'}, {'kind': 'zh_cn', 'text': '读取编辑器中正在编辑的文本（包含尚未保存的修改）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'If no filename is provided, read the current tab; if a filename is provided, read the corresponding editor. If the specified file is not open in the editor, it will be opened automatically.'}, {'kind': 'zh_cn', 'text': '不传文件名时读取当前标签页；传入文件名时读取对应编辑器。若指定的文件未在编辑器中打开，会自动打开它。'}])),
    signature='editor.text(name: str = None) -> str',
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted the current editor is used.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则取当前编辑器。'}]), default=None, required=False)],
    returns=_([{'kind': 'en', 'text': 'Full text in the editor.'}, {'kind': 'zh_cn', 'text': '编辑器中的完整文本。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'text = editor.text()\nprint("The current document has", len(text), "characters")'}, {'kind': 'zh_cn', 'text': 'text = editor.text()\nprint("当前文档共", len(text), "个字符")'}]),
    keywords=('文本', 'text', '内容', '读取'),
)

def editor_text(name=None):
    ed = _ed(name)
    if ed is None:
        raise IdeError(_([{'kind': 'en', 'text': 'No editor is currently open.'}, {'kind': 'zh_cn', 'text': '当前没有打开任何编辑器'}]))
    return ed.get_raw_data()


@function(
    'editor.set_text', _([{'kind': 'en', 'text': 'Replace all text in the editor.'}, {'kind': 'zh_cn', 'text': '替换编辑器中的全部文本'}]),
    _([{'kind': 'en', 'text': 'Replace the content in the editor with the given text as a whole (undoable).'}, {'kind': 'zh_cn', 'text': '用给定文本整体替换编辑器中的内容（可撤销）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'The replaced content only takes effect in the editor and has not yet been written to the container; calling editor.commit() or book.save() will write it back to the book.'}, {'kind': 'zh_cn', 'text': '替换后的内容只在编辑器中生效，尚未写入容器；调用 editor.commit() 或 book.save() 才会写回书籍。'}])),
    signature='editor.set_text(text: str, name: str = None) -> str',
    params=[
        Param('text', 'str', _([{'kind': 'en', 'text': 'New text content.'}, {'kind': 'zh_cn', 'text': '新的文本内容。'}])),
        Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted operate on the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则操作当前编辑器。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Number of characters actually modified.'}, {'kind': 'zh_cn', 'text': '实际修改后的字符数。'}]),
    returns_type='int',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
    example='editor.set_text("<html><body><p>Hello</p></body></html>")',
    modifies=True,
    keywords=('替换', '设置', 'set', '文本'),
)

def editor_set_text(text, name=None):
    ed = _ed(name)
    ed.replace_data(str(text), only_if_different=False)
    return len(str(text))


@function(
    'editor.insert', _([{'kind': 'en', 'text': 'Insert text at the cursor position.'}, {'kind': 'zh_cn', 'text': '在光标处插入文本'}]),
    _([{'kind': 'en', 'text': 'Insert a piece of text at the current cursor position in the editor (will replace the currently selected content).'}, {'kind': 'zh_cn', 'text': '在编辑器当前光标位置插入一段文本（会替换掉当前选中的内容）。'}]),
    details=_([{'kind': 'en', 'text': 'Insert text at the cursor through QTextCursor.insertText; if there is a current selection, it will replace it; unlike editor.set_text, only changes content near the cursor position.'}, {'kind': 'zh_cn', 'text': '通过 QTextCursor.insertText 在光标处插入文本，当前有选区时会替换选区；与 editor.set_text 不同，只改动光标位置附近的内容。'}]),
    signature='editor.insert(text: str, name: str = None) -> str',
    params=[
        Param('text', 'str', _([{'kind': 'en', 'text': 'The text to be inserted.'}, {'kind': 'zh_cn', 'text': '要插入的文本。'}])),
        Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted operate on the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则操作当前编辑器。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Explanation of the number of characters inserted.'}, {'kind': 'zh_cn', 'text': '插入的字符数说明。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'editor.insert("<p>New Paragraph</p>")'}, {'kind': 'zh_cn', 'text': 'editor.insert("<p>新段落</p>")'}]),
    modifies=True,
    keywords=('插入', 'insert', '光标'),
)

def editor_insert(text, name=None):
    ed = _ed(name)
    te = ed.editor
    c = te.textCursor()
    c.insertText(str(text))
    te.setTextCursor(c)
    return _([{'kind': 'en', 'text': 'Inserted %d characters'}, {'kind': 'zh_cn', 'text': '已插入 %d 个字符'}]) % len(str(text))


@function(
    'editor.goto_line_col', _([{'kind': 'en', 'text': 'Jump to the specified line'}, {'kind': 'zh_cn', 'text': '跳转到指定行'}]),
    _([{'kind': 'en', 'text': 'Move the cursor to a specified line (optionally specifying the column) and scroll it into view.'}, {'kind': 'zh_cn', 'text': '把光标移动到指定行（可指定列），并滚动到可见位置。'}]),
    details=_([{'kind': 'en', 'text': 'Line numbers start from 1. When passing ``col``, column numbers start from 0.'}, {'kind': 'zh_cn', 'text': '行号从 1 开始。传入 ``col`` 时列号从 0 开始。'}]),
    signature='editor.goto_line_col(line: int, col: int = None, name: str = None) -> str',
    params=[
        Param('line', 'int', _([{'kind': 'en', 'text': 'Target line number (starting from 1).'}, {'kind': 'zh_cn', 'text': '目标行号（从 1 开始）。'}])),
        Param('col', 'int', _([{'kind': 'en', 'text': 'Optional target column number (starting from 0).'}, {'kind': 'zh_cn', 'text': '可选的目标列号（从 0 开始）。'}]), default=None, required=False),
        Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted operate on the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则操作当前编辑器。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Prompt information.'}, {'kind': 'zh_cn', 'text': '提示信息。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
    example='editor.goto_line_col(10)\neditor.goto_line_col(10, 4)',
    keywords=('跳转', '行号', 'goto', '定位'),
)

def editor_goto_line_col(line, col=None, name=None):
    ed = _ed(name)
    ed.go_to_line(int(line), col=col)
    ed.set_focus()
    return _([{'kind': 'en', 'text': 'Cursor moved to line %d'}, {'kind': 'zh_cn', 'text': '光标已移动到第 %d 行'}]) % int(line)


@function(
    'editor.goto_offset', _([{'kind': 'en', 'text': 'Jump to the specified line'}, {'kind': 'zh_cn', 'text': '跳转到指定行'}]),
    _([{'kind': 'en', 'text': 'Move the cursor to a specified offset and scroll it into view.'}, {'kind': 'zh_cn', 'text': '把光标移动到指定偏移，并滚动到可见位置。'}]),
    details=_([{'kind': 'en', 'text': 'Offset starts from 0.'}, {'kind': 'zh_cn', 'text': '偏移从 0 开始。'}]),
    signature='editor.goto_offset(offset: int, name: str = None) -> str',
    params=[
        Param('offset', 'int', _([{'kind': 'en', 'text': 'Offset starts at 0).'}, {'kind': 'zh_cn', 'text': '偏移 0 开始）。'}])),
        Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted operate on the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则操作当前编辑器。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Prompt information.'}, {'kind': 'zh_cn', 'text': '提示信息。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
    example='editor.goto_offset(10)\neditor.goto_offset(10, 4)',
    keywords=('跳转', '偏移', 'goto', '定位'),
)

def editor_goto_offset(offset, name=None):
    ed = _ed(name)
    c=ed.editor.textCursor()
    c.setPosition(int(offset))
    ed.editor.setTextCursor(c)
    ed.set_focus()
    return _([{'kind': 'en', 'text': 'Cursor moved to offset %d'}, {'kind': 'zh_cn', 'text': '光标已移动到偏移 %d'}]) % int(offset)


@function(
    'editor.cursor_line_col', _([{'kind': 'en', 'text': 'Get cursor line and column position'}, {'kind': 'zh_cn', 'text': '获取光标行列位置'}]),
    _([{'kind': 'en', 'text': 'Returns the line number and column number where the current cursor is located.'}, {'kind': 'zh_cn', 'text': '返回当前光标所在的行号与列号。'}]),
    details=_([{'kind': 'en', 'text': "Read the blockNumber of the editor's QTextCursor (converted to a line number starting from 1). You can use use_columnNumber to choose between columnNumber (line number relative to the editor) and positionInBlock (default, character offset relative to the beginning of this block)."}, {'kind': 'zh_cn', 'text': '读取编辑器 QTextCursor 的 blockNumber（转为从 1 开始的行号）。\n可通过use_columnNumber选择使用columnNumber（相对编辑器的行数） positionInBlock（默认。相对这一段句子开头的字符偏移）。'}]),
    signature='editor.cursor_line_col(name: str = None, use_columnNumber: bool = False) -> dict',
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted operate on the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则操作当前编辑器。'}]), default=None, required=False),Param('use_columnNumber', 'bool', _([{'kind': 'en', 'text': 'Optional toggle control, if omitted positionInBlock is used.'}, {'kind': 'zh_cn', 'text': '可选的切换控制，省略则使用positionInBlock。'}]), default=None, required=False)],
    returns=_([{'kind': 'en', 'text': 'Dictionary {"line": line number (starting from 1), "col": column number (starting from 0)}.'}, {'kind': 'zh_cn', 'text': '字典 {"line": 行号(从1开始), "col": 列号(从0开始)}。'}]),
    returns_type='dict',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'pos = editor.cursor_line_col()\nprint("The cursor is at line", pos["line"], "column", pos["col"])'}, {'kind': 'zh_cn', 'text': 'pos = editor.cursor_line_col()\nprint("光标在", pos["line"], "行", pos["col"], "列")'}]),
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
    'editor.cursor_position', _([{'kind': 'en', 'text': 'Get cursor position offset'}, {'kind': 'zh_cn', 'text': '获取光标位置偏移'}]),
    _([{'kind': 'en', 'text': 'Returns the current cursor offset.'}, {'kind': 'zh_cn', 'text': '返回当前光标偏移量。'}]),
    details=_([{'kind': 'en', 'text': 'Read the position() of the editor QTextCursor.'}, {'kind': 'zh_cn', 'text': '读取编辑器 QTextCursor 的 position()。'}]),
    signature='editor.cursor_position(name: str = None) -> int',
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted operate on the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则操作当前编辑器。'}]), default=None, required=False)],
    returns=_([{'kind': 'en', 'text': 'int value offset'}, {'kind': 'zh_cn', 'text': 'int 数值 offset'}]),
    returns_type='int',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'offset = editor.cursor_position()\nprint("Cursor is at offset", offset)'}, {'kind': 'zh_cn', 'text': 'offset = editor.cursor_position()\nprint("光标在偏移量",offset)'}]),
    keywords=('光标', 'cursor_position', '位置'),
)

def editor_cursor_position(name=None):
    ed = _ed(name)
    c = ed.editor.textCursor()
    return int(c.position())



@function(
    'editor.selection', _([{'kind': 'en', 'text': 'Get selected text'}, {'kind': 'zh_cn', 'text': '获取选中的文本'}]),
    _([{'kind': 'en', 'text': 'Returns the text currently selected in the editor; returns an empty string if nothing is selected.'}, {'kind': 'zh_cn', 'text': '返回编辑器当前选中的文本；没有选中时返回空字符串。'}]),
    details=_([{'kind': 'en', 'text': 'Read the text selected in the current editor; compatible with bookedit differences in the selected_text property/method across different versions; returns an empty string if no selection.'}, {'kind': 'zh_cn', 'text': '读取当前编辑器中选中的文本；兼容 bookedit 不同版本中 selected_text 属性/方法的差异，没有选区时返回空字符串。'}]),
    signature='editor.selection(name: str = None) -> str',
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted operate on the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则操作当前编辑器。'}]), default=None, required=False)],
    returns=_([{'kind': 'en', 'text': 'Selected text.'}, {'kind': 'zh_cn', 'text': '选中的文本。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'print("Selected:", repr(editor.selection()))'}, {'kind': 'zh_cn', 'text': 'print("选中了:", repr(editor.selection()))'}]),
    keywords=('选区', 'selection', '选中'),
)

def editor_selection(name=None):
    return _selected_text(_ed(name))


@function(
    'editor.select_all', _([{'kind': 'en', 'text': 'Select All'}, {'kind': 'zh_cn', 'text': '全选'}]),
    _([{'kind': 'en', 'text': 'Select all text in the editor.'}, {'kind': 'zh_cn', 'text': '选中编辑器中的全部文本。'}]),
    details=_([{'kind': 'en', 'text': 'Call the editor control’s select_all() to select the entire document.'}, {'kind': 'zh_cn', 'text': '调用编辑器控件的 select_all()，选中整个文档。'}]),
    signature='editor.select_all(name: str = None) -> None',
    returns=_([{'kind': 'en', 'text': 'No return value (None).'}, {'kind': 'zh_cn', 'text': '无返回值（None）。'}]),
    returns_type='None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted operate on the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则操作当前编辑器。'}]), default=None, required=False)],
    example='editor.select_all()',
    keywords=('全选', 'select_all'),
)

def editor_select_all(name=None):
    _ed(name).editor.select_all()


@function(
    'editor.select_area_offset', _([{'kind': 'en', 'text': 'Select text by absolute character offset'}, {'kind': 'zh_cn', 'text': '按字符绝对偏移选中文本'}]),
    _([{'kind': 'en', 'text': 'Select text from start to end (character offsets, starting from 0).'}, {'kind': 'zh_cn', 'text': '选中从 start 到 end（字符偏移，从 0 开始）之间的文本。'}]),
    details=_([{'kind': 'en', 'text': 'Set the selection through QTextCursor: first go to start, then move with KeepAnchor to end; return the actually selected text.'}, {'kind': 'zh_cn', 'text': '通过 QTextCursor 设置选区：先定位到 start，再用 KeepAnchor 移动到 end；返回实际选中的文本。'}]),
    signature='editor.select_area_offset(start: int, end: int, name: str = None) -> str',
    params=[
        Param('start', 'int', _([{'kind': 'en', 'text': 'Selection start point (character offset, starting from 0).'}, {'kind': 'zh_cn', 'text': '选区起点（字符偏移，从 0 开始）。'}])),
        Param('end', 'int', _([{'kind': 'en', 'text': 'Selection end point (character offset, exclusive).'}, {'kind': 'zh_cn', 'text': '选区终点（字符偏移，不含）。'}])),
        Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted operate on the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则操作当前编辑器。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Selected text.'}, {'kind': 'zh_cn', 'text': '选中的文本。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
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
    'editor.select_cursor_offset', _([{'kind': 'en', 'text': 'Select text by relative pointer offset.'}, {'kind': 'zh_cn', 'text': '按相对指针偏移选中文本'}]),
    _([{'kind': 'en', 'text': 'Select text from the current pointer position to offset (positive moves right).'}, {'kind': 'zh_cn', 'text': '选中从指针当前位置到偏移（正数向右）之间的文本。'}]),
    details=_([{'kind': 'en', 'text': 'Set the selection through QTextCursor and then move with KeepAnchor to the offset; return the actually selected text.'}, {'kind': 'zh_cn', 'text': '通过 QTextCursor 设置选区再用 KeepAnchor 移动到 offset；返回实际选中的文本。'}]),
    signature='editor.select_cursor_offset(offset: int, name: str = None) -> str',
    params=[
        Param('offset', 'int', _([{'kind': 'en', 'text': 'Selection offset.'}, {'kind': 'zh_cn', 'text': '选区偏移量。'}])),
        Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted operate on the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则操作当前编辑器。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Selected text.'}, {'kind': 'zh_cn', 'text': '选中的文本。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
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
    'editor.wrap', _([{'kind': 'en', 'text': 'Wrap the selected text'}, {'kind': 'zh_cn', 'text': '包裹选中的文本'}]),
    _([{'kind': 'en', 'text': 'Wrap the currently selected text with a prefix and suffix (for example, use <b>…</b> to bold).'}, {'kind': 'zh_cn', 'text': '用前缀和后缀包裹当前选中的文本（例如用 <b>…</b> 加粗）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'If no text is currently selected, inserts "prefix suffix" at the cursor position and places the cursor in the middle for continued input.'}, {'kind': 'zh_cn', 'text': '若当前没有选中任何文本，会在光标处插入「前缀+后缀」并把光标放到中间，方便继续输入。'}])),
    signature='editor.wrap(prefix: str, suffix: str, name: str = None) -> str',
    params=[
        Param('prefix', 'str', _([{'kind': 'en', 'text': 'Text before the selection wrapped.'}, {'kind': 'zh_cn', 'text': '包裹在选区前面的文本。'}])),
        Param('suffix', 'str', _([{'kind': 'en', 'text': 'Text after the selection wrapped.'}, {'kind': 'zh_cn', 'text': '包裹在选区后面的文本。'}])),
        Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted operate on the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则操作当前编辑器。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Description of the processed text.'}, {'kind': 'zh_cn', 'text': '处理后的文本说明。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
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
    return _([{'kind': 'en', 'text': 'Wrapped %d characters'}, {'kind': 'zh_cn', 'text': '已包裹 %d 个字符'}]) % len(sel)


@function(
    'editor.find', _([{'kind': 'en', 'text': 'Find text in the editor'}, {'kind': 'zh_cn', 'text': '在编辑器中查找文本'}]),
    _([{'kind': 'en', 'text': 'Find specified text in the editor and place (select) the cursor at the first match.'}, {'kind': 'zh_cn', 'text': '在编辑器中查找指定文本并把光标定位（选中）到第一个匹配处。'}]),
    details=(
        _([{'kind': 'en', 'text': "Use the editor's built-in find function to search forward from the current cursor position; it will automatically wrap around when finished. Returns True and selects matching text if found, False if not found."}, {'kind': 'zh_cn', 'text': '使用编辑器自带的查找实现，从当前光标位置向后查找；找完会自动回绕。找到返回 True 并选中匹配文本，找不到返回 False。'}])),
    signature='editor.find(text: str, regex: bool = False, name: str = None) -> bool',
    params=[
        Param('text', 'str', _([{'kind': 'en', 'text': 'The text or regular expression to find.'}, {'kind': 'zh_cn', 'text': '要查找的文本或正则表达式。'}])),
        Param('regex', 'bool', _([{'kind': 'en', 'text': 'When True, treat text as a regular expression.'}, {'kind': 'zh_cn', 'text': '为 True 时把 text 视为正则表达式。'}]), default=False, required=False),
        Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted operate on the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则操作当前编辑器。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Returns True if found, otherwise returns False.'}, {'kind': 'zh_cn', 'text': '找到返回 True，否则返回 False。'}]),
    returns_type='bool',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'if editor.find("chapter"):\n    print("Found it")'}, {'kind': 'zh_cn', 'text': 'if editor.find("chapter"):\n    print("找到了")'}]),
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
    'editor.undo', _([{'kind': 'en', 'text': 'Undo in editor'}, {'kind': 'zh_cn', 'text': '编辑器撤销'}]),
    _([{'kind': 'en', 'text': 'Undo the most recent input in the editor.'}, {'kind': 'zh_cn', 'text': '撤销编辑器中最近一次输入。'}]),
    details=_([{'kind': 'en', 'text': "Call bookedit's do_editor_undo to undo the most recent input in the current active editor (not a book-level undo)."}, {'kind': 'zh_cn', 'text': '调用 bookedit 的 do_editor_undo，撤销当前活动编辑器最近一次输入（不是书籍级撤销）。'}]),
    signature='editor.undo() -> None',
    returns=_([{'kind': 'en', 'text': 'No return value (None).'}, {'kind': 'zh_cn', 'text': '无返回值（None）。'}]),
    returns_type='None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。'}]),
    example='editor.undo()',
    keywords=('撤销', 'undo'),
)

def editor_undo():
    require_boss().do_editor_undo()


@function(
    'editor.redo', _([{'kind': 'en', 'text': 'Redo in editor'}, {'kind': 'zh_cn', 'text': '编辑器重做'}]),
    _([{'kind': 'en', 'text': 'Redo the most recently undone input in the editor.'}, {'kind': 'zh_cn', 'text': '重做编辑器中最近一次被撤销的输入。'}]),
    details=_([{'kind': 'en', 'text': "Call bookedit's do_editor_redo to redo the most recently undone input in the current active editor."}, {'kind': 'zh_cn', 'text': '调用 bookedit 的 do_editor_redo，重做当前活动编辑器最近一次被撤销的输入。'}]),
    signature='editor.redo() -> None',
    returns=_([{'kind': 'en', 'text': 'No return value (None).'}, {'kind': 'zh_cn', 'text': '无返回值（None）。'}]),
    returns_type='None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。'}]),
    example='editor.redo()',
    keywords=('重做', 'redo'),
)

def editor_redo():
    require_boss().do_editor_redo()


@function(
    'editor.cut', _([{'kind': 'en', 'text': 'Cut'}, {'kind': 'zh_cn', 'text': '剪切'}]),
    _([{'kind': 'en', 'text': 'Cut the currently selected text in the editor to the clipboard.'}, {'kind': 'zh_cn', 'text': '剪切编辑器中当前选中的文本到剪贴板。'}]),
    details=_([{'kind': 'en', 'text': "Call bookedit's cut action to put the currently selected text in the editor into the system clipboard."}, {'kind': 'zh_cn', 'text': '调用 bookedit 的剪切动作，把当前编辑器选中的文本放入系统剪贴板。'}]),
    signature='editor.cut() -> None',
    returns=_([{'kind': 'en', 'text': 'No return value (None).'}, {'kind': 'zh_cn', 'text': '无返回值（None）。'}]),
    returns_type='None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。'}]),
    example='editor.cut()',
    keywords=('剪切', 'cut'),
)

def editor_cut():
    require_boss().do_editor_cut()


@function(
    'editor.copy', _([{'kind': 'en', 'text': 'Copy'}, {'kind': 'zh_cn', 'text': '复制'}]),
    _([{'kind': 'en', 'text': 'Copy the currently selected text in the editor to the clipboard.'}, {'kind': 'zh_cn', 'text': '复制编辑器中当前选中的文本到剪贴板。'}]),
    details=_([{'kind': 'en', 'text': 'Call the copy action of bookedit to put the text currently selected in the editor into the system clipboard.'}, {'kind': 'zh_cn', 'text': '调用 bookedit 的复制动作，把当前编辑器选中的文本放入系统剪贴板。'}]),
    signature='editor.copy() -> None',
    returns=_([{'kind': 'en', 'text': 'No return value (None).'}, {'kind': 'zh_cn', 'text': '无返回值（None）。'}]),
    returns_type='None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。'}]),
    example='editor.copy()',
    keywords=('复制', 'copy'),
)

def editor_copy():
    require_boss().do_editor_copy()


@function(
    'editor.paste', _([{'kind': 'en', 'text': 'Paste'}, {'kind': 'zh_cn', 'text': '粘贴'}]),
    _([{'kind': 'en', 'text': "Paste the clipboard content at the editor's cursor position."}, {'kind': 'zh_cn', 'text': '把剪贴板内容粘贴到编辑器光标处。'}]),
    details=_([{'kind': 'en', 'text': 'Call the paste action of bookedit to insert the clipboard content at the current cursor position in the editor.'}, {'kind': 'zh_cn', 'text': '调用 bookedit 的粘贴动作，把剪贴板内容插入编辑器当前光标位置。'}]),
    signature='editor.paste() -> None',
    returns=_([{'kind': 'en', 'text': 'No return value (None).'}, {'kind': 'zh_cn', 'text': '无返回值（None）。'}]),
    returns_type='None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。'}]),
    example='editor.paste()',
    keywords=('粘贴', 'paste'),
)

def editor_paste():
    require_boss().do_editor_paste()


@function(
    'editor.format', _([{'kind': 'en', 'text': 'Format selected text'}, {'kind': 'zh_cn', 'text': '格式化选中文本'}]),
    _([{'kind': 'en', 'text': 'Apply rich text formatting (bold, italic, underline, etc.) to the selected text in the HTML editor.'}, {'kind': 'zh_cn', 'text': '对 HTML 编辑器中选中的文本应用富文本格式（加粗、斜体、下划线等）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Only effective in the HTML editor. Supported formats: bold, italic, underline, strikethrough, superscript, subscript, justify-left, justify-center, justify-right, justify-fill. color and background-color will open a color picker dialog; it is not recommended to use in scripts.'}, {'kind': 'zh_cn', 'text': '仅在 HTML 编辑器中有效。支持的格式：bold、italic、underline、strikethrough、superscript、subscript、justify-left、justify-center、justify-right、justify-fill。color 与 background-color 会弹出取色对话框，不建议在脚本中使用。'}])),
    signature='editor.format(kind: str, name: str = None) -> str',
    params=[
        Param('kind', 'str', _([{'kind': 'en', 'text': 'Format name, such as "bold", "italic", "underline".'}, {'kind': 'zh_cn', 'text': '格式名称，如 "bold"、"italic"、"underline"。'}])),
        Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted operate on the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则操作当前编辑器。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Prompt information.'}, {'kind': 'zh_cn', 'text': '提示信息。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
    example='editor.format("bold")',
    modifies=True,
    keywords=('格式', '加粗', '斜体', 'format', 'bold'),
)

def editor_format(kind, name=None):
    ed = _ed(name)
    if getattr(ed, 'syntax', None) != 'html':
        raise IdeError(_([{'kind': 'en', 'text': 'editor.format Only HTML editor is supported (current editor syntax: %s)'}, {'kind': 'zh_cn', 'text': 'editor.format 只支持 HTML 编辑器（当前编辑器语法：%s）'}]) % getattr(ed, 'syntax', _([{'kind': 'en', 'text': 'Unknown'}, {'kind': 'zh_cn', 'text': '未知'}])))
    kind = str(kind)
    allowed = {'bold', 'italic', 'underline', 'strikethrough', 'superscript',
               'subscript', 'justify_left', 'justify_center', 'justify_right',
               'justify_fill', 'justify-left', 'justify-center', 'justify-right', 'justify-fill'}
    if kind not in allowed:
        raise IdeError(_([{'kind': 'en', 'text': 'Unsupported format: %s (available: %s)'}, {'kind': 'zh_cn', 'text': '不支持的格式：%s（可用：%s）'}]) % (kind, ', '.join(sorted(allowed))))
    key = kind.replace('-', '_')
    # format_text 对 justify_xxx 会取最后一个下划线后的部分作为 text-align 属性值，
    # HTML 中两端对齐的值是 justify 而不是 fill。
    if key == 'justify_fill':
        key = 'justify_justify'
    ed.editor.format_text(key)
    return _([{'kind': 'en', 'text': 'Format %s applied'}, {'kind': 'zh_cn', 'text': '已应用格式 %s'}]) % kind


@function(
    'editor.insert_tag', _([{'kind': 'en', 'text': 'Insert HTML Tag'}, {'kind': 'zh_cn', 'text': '插入 HTML 标签'}]),
    _([{'kind': 'en', 'text': 'Insert an HTML tag with a specified name (e.g., p, div, h2) at the cursor position.'}, {'kind': 'zh_cn', 'text': '在光标处插入指定名称的 HTML 标签（如 p、div、h2）。'}]),
    details=_([{'kind': 'en', 'text': 'Call the editor’s insert_tag(), inserting the corresponding tag according to the current syntax (in the HTML editor, insert like <p></p>), and place the cursor in the middle of the tag.'}, {'kind': 'zh_cn', 'text': '调用编辑器的 insert_tag()，根据当前语法插入对应标签（HTML 编辑器中插入如 <p></p>），并把光标放到标签中间。'}]),
    signature='editor.insert_tag(tag: str, name: str = None) -> str',
    params=[
        Param('tag', 'str', _([{'kind': 'en', 'text': 'Tag name, for example "p".'}, {'kind': 'zh_cn', 'text': '标签名，例如 "p"。'}])),
        Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted operate on the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则操作当前编辑器。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Prompt information.'}, {'kind': 'zh_cn', 'text': '提示信息。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
    example='editor.insert_tag("blockquote")',
    modifies=True,
    keywords=('标签', 'tag', '插入'),
)

def editor_insert_tag(tag, name=None):
    ed = _ed(name)
    ed.editor.insert_tag(str(tag))
    return _([{'kind': 'en', 'text': 'Inserted tag <%s>'}, {'kind': 'zh_cn', 'text': '已插入标签 <%s>'}]) % tag


@function(
    'editor.smart_comment', _([{'kind': 'en', 'text': 'Toggle Comment'}, {'kind': 'zh_cn', 'text': '切换注释'}]),
    _([{'kind': 'en', 'text': 'Toggle comment state for the selected content or current line (HTML/CSS uses <!-- … -->, others follow language syntax).'}, {'kind': 'zh_cn', 'text': '对选中内容或当前行切换注释状态（HTML/CSS 为 <!-- … -->，其它按语言语法）。'}]),
    details=_([{'kind': 'en', 'text': 'Call the editor’s built-in smart_comment() to toggle block or line comments for the selected text or current line (HTML/CSS uses the corresponding comment syntax).'}, {'kind': 'zh_cn', 'text': '调用编辑器自带的 smart_comment()，对选中文本或当前行切换块注释/行注释（HTML/CSS 使用对应注释语法）。'}]),
    signature='editor.smart_comment(name: str = None) -> None',
    returns=_([{'kind': 'en', 'text': 'No return value (None).'}, {'kind': 'zh_cn', 'text': '无返回值（None）。'}]),
    returns_type='None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted operate on the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则操作当前编辑器。'}]), default=None, required=False)],
    example='editor.smart_comment()',
    keywords=('注释', 'comment'),
)

def editor_smart_comment(name=None):
    _ed(name).editor.smart_comment()


@function(
    'editor.sort_css', _([{'kind': 'en', 'text': 'Sort CSS rules.'}, {'kind': 'zh_cn', 'text': '排序 CSS 规则'}]),
    _([{'kind': 'en', 'text': 'Sort the selected rule(s) in the CSS editor (or the entire stylesheet) by selector.'}, {'kind': 'zh_cn', 'text': '对 CSS 编辑器中选中的规则（或整个样式表）按选择器排序。'}]),
    details=_([{'kind': 'en', 'text': 'Only effective in the CSS editor: call editor sort_css() to rearrange style rules in selector order; will throw IdeError if the current editor is not CSS syntax.'}, {'kind': 'zh_cn', 'text': '仅在 CSS 编辑器中有效：调用编辑器 sort_css() 按选择器顺序重排样式规则；当前编辑器不是 CSS 语法时会抛出 IdeError。'}]),
    signature='editor.sort_css(name: str = None) -> None',
    returns=_([{'kind': 'en', 'text': 'No return value (None).'}, {'kind': 'zh_cn', 'text': '无返回值（None）。'}]),
    returns_type='None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted operate on the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则操作当前编辑器。'}]), default=None, required=False)],
    example='editor.sort_css()',
    keywords=('css', '排序', 'sort'),
)

def editor_sort_css(name=None):
    ed = _ed(name)
    if getattr(ed, 'syntax', None) != 'css':
        raise IdeError(_([{'kind': 'en', 'text': 'editor.sort_css Only CSS editor is supported (current editor syntax: %s)'}, {'kind': 'zh_cn', 'text': 'editor.sort_css 只支持 CSS 编辑器（当前编辑器语法：%s）'}]) % getattr(ed, 'syntax', _([{'kind': 'en', 'text': 'Unknown'}, {'kind': 'zh_cn', 'text': '未知'}])))
    ed.editor.sort_css()


@function(
    'editor.change_case', _([{'kind': 'en', 'text': 'Change the case of the selected text'}, {'kind': 'zh_cn', 'text': '转换选中文本大小写'}]),
    _([{'kind': 'en', 'text': 'Convert the selected text to lowercase, uppercase, capitalize, etc.'}, {'kind': 'zh_cn', 'text': '把选中的文本转换为小写、大写、首字母大写等。'}]),
    details=_([{'kind': 'en', 'text': 'action options: lower (lowercase), upper (uppercase), capitalize (capitalize first letter of sentence), title (capitalize first letter of each word), swap (swap case).'}, {'kind': 'zh_cn', 'text': 'action 可取：lower（小写）、upper（大写）、capitalize（句首大写）、title（每词首字母大写）、swap（反转大小写）。'}]),
    signature='editor.change_case(action: str, name: str = None) -> str',
    params=[
        Param('action', 'str', _([{'kind': 'en', 'text': '"lower", "upper", "capitalize", "title" or "swap".'}, {'kind': 'zh_cn', 'text': '"lower"、"upper"、"capitalize"、"title" 或 "swap"。'}])),
        Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted operate on the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则操作当前编辑器。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Prompt information.'}, {'kind': 'zh_cn', 'text': '提示信息。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
    example='editor.change_case("upper")',
    modifies=True,
    keywords=('大小写', 'case', '转换'),
)

def editor_change_case(action, name=None):
    ed = _ed(name)
    action = str(action).lower()
    if action not in ('lower', 'upper', 'capitalize', 'title', 'swap'):
        raise IdeError(_([{'kind': 'en', 'text': 'Unsupported case conversion: %s (available: lower/upper/capitalize/title/swap)'}, {'kind': 'zh_cn', 'text': '不支持的大小写转换：%s（可用：lower/upper/capitalize/title/swap）'}]) % action)
    ed.editor.change_case(action)
    return _([{'kind': 'en', 'text': 'Case conversion completed: %s'}, {'kind': 'zh_cn', 'text': '已转换大小写：%s'}]) % action


@function(
    'editor.modified', _([{'kind': 'en', 'text': 'Whether the editor has unsubmitted changes'}, {'kind': 'zh_cn', 'text': '编辑器是否有未提交修改'}]),
    _([{'kind': 'en', 'text': 'Check if the text in the editor has been modified (inconsistent with the content in the container).'}, {'kind': 'zh_cn', 'text': '判断编辑器中的文本是否被修改过（与容器中的内容不一致）。'}]),
    details=_([{'kind': 'en', 'text': "Check the editor's is_synced_to_container / is_modified status; returns True if the content is inconsistent with the container or has unsubmitted changes."}, {'kind': 'zh_cn', 'text': '检查编辑器的 is_synced_to_container / is_modified 状态；内容与容器不一致或有未提交修改时返回 True。'}]),
    signature='editor.modified(name: str = None) -> bool',
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted the current editor is used.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则取当前编辑器。'}]), default=None, required=False)],
    returns=_([{'kind': 'en', 'text': 'Modified return True.'}, {'kind': 'zh_cn', 'text': '已修改返回 True。'}]),
    returns_type='bool',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'print("Modified" if editor.modified() else "Not Modified")'}, {'kind': 'zh_cn', 'text': 'print("有修改" if editor.modified() else "未修改")'}]),
    keywords=('修改', '同步', 'modified'),
)

def editor_modified(name=None):
    ed = _ed(name)
    return not bool(getattr(ed, 'is_synced_to_container', True)) or bool(getattr(ed, 'is_modified', False))


@function(
    'editor.commit', _([{'kind': 'en', 'text': 'Submit the editor content to the container.'}, {'kind': 'zh_cn', 'text': '把编辑器内容提交到容器'}]),
    _([{'kind': 'en', 'text': 'Write unapplied changes in the editor back to the book container (without saving to disk).'}, {'kind': 'zh_cn', 'text': '把编辑器里尚未提交的修改写回书籍容器（不保存到磁盘）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'After submission, files.read() can read the latest content; it will mark the modifications as "unsaved" in the book. To also save to disk, call book.save().'}, {'kind': 'zh_cn', 'text': '提交后，files.read() 就能读到最新内容；它会把修改计入书籍的「未保存」状态。若想同时保存到磁盘，请再调用 book.save()。'}])),
    signature='editor.commit(name: str = None) -> str',
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted submit the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则提交当前编辑器。'}]), default=None, required=False)],
    returns=_([{'kind': 'en', 'text': 'Prompt information.'}, {'kind': 'zh_cn', 'text': '提示信息。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found. Throws IdeError if the book is not open.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。'}]),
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
            raise IdeError(_([{'kind': 'en', 'text': 'No editor is currently open.'}, {'kind': 'zh_cn', 'text': '当前没有打开任何编辑器'}]))
    name = runtime.resolve_name(require_container(), name)
    if name not in runtime.get_editors():
        raise IdeError(_([{'kind': 'en', 'text': 'File %s is currently not open in the editor'}, {'kind': 'zh_cn', 'text': '文件 %s 当前没有在编辑器中打开'}]) % name)
    boss.commit_editor_to_container(name)
    runtime.sync_gui(boss)
    return _([{'kind': 'en', 'text': 'Submitted %s to container'}, {'kind': 'zh_cn', 'text': '已提交 %s 到容器'}]) % name


@function(
    'editor.focus', _([{'kind': 'en', 'text': 'Focus Editor'}, {'kind': 'zh_cn', 'text': '聚焦编辑器'}]),
    _([{'kind': 'en', 'text': 'Give keyboard focus to the current (or specified) editor.'}, {'kind': 'zh_cn', 'text': '把键盘焦点交给当前（或指定）编辑器。'}]),
    details=_([{'kind': 'en', 'text': 'Call the editor control’s set_focus() to focus the keyboard on the editor (applies to the current editor if name is omitted).'}, {'kind': 'zh_cn', 'text': '调用编辑器控件的 set_focus()，把键盘焦点切到编辑器（省略 name 时作用于当前编辑器）。'}]),
    signature='editor.focus(name: str = None) -> None',
    returns=_([{'kind': 'en', 'text': 'No return value (None).'}, {'kind': 'zh_cn', 'text': '无返回值（None）。'}]),
    returns_type='None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the specified file does not exist, no book is open, or the editor cannot be opened.'}, {'kind': 'zh_cn', 'text': '指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。'}]),
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'Optional filename, if omitted focus on the current editor.'}, {'kind': 'zh_cn', 'text': '可选的文件名，省略则聚焦当前编辑器。'}]), default=None, required=False)],
    example='editor.focus()',
    keywords=('聚焦', '焦点', 'focus'),
)

def editor_focus(name=None):
    _ed(name).set_focus()
