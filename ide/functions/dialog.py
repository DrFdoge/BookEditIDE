#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
交互对话框函数库（命名空间 ``dialog``）。

提供一组标准 Qt 对话框与选择窗口，让脚本可以和用户交互：文本输入、数字输入、
单选/多选列表、勾选列表、拖拽排序列表、文件/目录选择、表单、确认与消息提示。
用户点「取消」（或关闭窗口）时统一返回 ``None``，确认框返回 ``False``。

典型用法（选择图片 -> 调整顺序 -> 添加进书籍）::

    import os
    paths = dialog.pick_files("选择要添加的图片", "图片 (*.png *.jpg *.jpeg);;所有文件 (*)")
    if paths:
        paths = dialog.reorder("调整图片顺序", paths)   # 可拖拽，或点上移/下移按钮
        if paths is not None:
            for i, path in enumerate(paths):
                files.add("OEBPS/images/img_%02d%s" % (i, os.path.splitext(path)[1]),
                          open(path, 'rb').read())

这些对话框在 Qt 主线程中以模态方式弹出，脚本会暂停并等待用户操作完成后再继续。
"""

from __future__ import absolute_import, division, print_function, unicode_literals
from ..i18n import _

import os

from .. import runtime
from ..i18n import retranslate
from ..registry import Param, function, register_group
from ..runtime import IdeError

register_group(
    'dialog', _([{'kind': 'en', 'text': 'Interactive dialog'}, {'kind': 'zh_cn', 'text': '交互对话框'}]),
    _([{'kind': 'en', 'text': 'Pop up a Qt dialog and selection window: text/number input, single/multi-select list, checklist, drag-sort list, file/directory selection, form, confirmation and message prompt. Returns None if canceled.'}, {'kind': 'zh_cn', 'text': '弹出 Qt 对话框与选择窗口：文本/数字输入、单选/多选列表、勾选列表、拖拽排序列表、文件/目录选择、表单、确认与消息提示。取消时返回 None。'}]))


# ---------------------------------------------------------------------------
# 内部辅助
# ---------------------------------------------------------------------------

def _enum(owner, enum_name, member):
    """取 Qt 枚举值，兼容 PyQt5 旧式写法与 PyQt6 作用域枚举写法。"""
    from ..qt_compat import qt_enum
    return qt_enum(owner, enum_name, member)


def _ensure_app():
    from ..qt_compat import QApplication
    app = QApplication.instance()
    if app is None:
        raise IdeError(_([{'kind': 'en', 'text': 'There is currently no running Qt application, unable to pop up a dialog'}, {'kind': 'zh_cn', 'text': '当前没有运行中的 Qt 应用，无法弹出对话框'}]))
    return app


def _parent():
    """对话框的父窗口：优先当前活动窗口，其次 bookedit 主窗口。"""
    try:
        from ..qt_compat import QApplication
        app = QApplication.instance()
        if app is not None:
            w = app.activeWindow()
            if w is not None:
                try:
                    w.windowTitle()   # 确认 C++ 对象仍存活
                    return w
                except Exception:
                    pass
    except Exception:
        pass
    try:
        gui = runtime.get_gui()
        if gui is not None:
            return gui
    except Exception:
        pass
    return None


def _run(dlg):
    """执行模态对话框，兼容 PyQt5 的 exec_() 与 PyQt6 的 exec()。"""
    _ensure_app()
    fn = getattr(dlg, 'exec', None) or getattr(dlg, 'exec_', None)
    return fn()


def _accepted(rc):
    from ..qt_compat import QDialog, enum_value
    try:
        return enum_value(rc) == enum_value(_enum(QDialog, 'DialogCode', 'Accepted'))
    except Exception:
        return bool(rc)


def _buttons(dlg, ok_text=_([{'kind': 'en', 'text': 'OK'}, {'kind': 'zh_cn', 'text': '确定'}]), cancel_text=_([{'kind': 'en', 'text': 'Cancel'}, {'kind': 'zh_cn', 'text': '取消'}])):
    """在 dlg 中添加「确定 / 取消」按钮框，返回 (按钮框, 确定按钮)。"""
    from ..qt_compat import QDialogButtonBox
    box = QDialogButtonBox(dlg)
    ok_std = _enum(QDialogButtonBox, 'StandardButton', 'Ok')
    cancel_std = _enum(QDialogButtonBox, 'StandardButton', 'Cancel')
    box.setStandardButtons(ok_std | cancel_std)
    ok_btn = box.button(ok_std)
    cancel_btn = box.button(cancel_std)
    if ok_btn is not None and ok_text:
        ok_btn.setText(retranslate(ok_text))
    if cancel_btn is not None and cancel_text:
        cancel_btn.setText(retranslate(cancel_text))
    ok_btn.setDefault(True)
    box.accepted.connect(dlg.accept)
    box.rejected.connect(dlg.reject)
    return box, ok_btn


def _prompt_label(dlg, layout, prompt):
    from ..qt_compat import QLabel
    if prompt:
        lab = QLabel(str(prompt), dlg)
        lab.setWordWrap(True)
        layout.addWidget(lab)
        return lab
    return None


def _normalize_items(items):
    """把 items 转成列表（支持字符串、元组、其它可迭代对象）。"""
    if items is None:
        raise IdeError(_([{'kind': 'en', 'text': 'items cannot be empty'}, {'kind': 'zh_cn', 'text': 'items 不能为空'}]))
    if isinstance(items, (str, bytes)):
        raise IdeError(_([{'kind': 'en', 'text': 'items needs to be a list or tuple; a string cannot be passed directly'}, {'kind': 'zh_cn', 'text': 'items 需要是列表或元组，不能直接传字符串'}]))
    return list(items)


def _user_role():
    from ..qt_compat import Qt
    return _enum(Qt, 'ItemDataRole', 'UserRole')


def _fill_list(list_widget, items, checked=None):
    """
    把 items 填入 QListWidget：每项显示 str(item)，原始值存在 UserRole，
    便于返回值保留原始类型（数字、元组等）。
    """
    from ..qt_compat import QListWidgetItem, Qt
    role = _user_role()
    checkable = _enum(Qt, 'ItemFlag', 'ItemIsUserCheckable')
    unchecked = _enum(Qt, 'CheckState', 'Unchecked')
    checked_state = _enum(Qt, 'CheckState', 'Checked')
    checked_list = list(checked) if checked is not None else []
    checked_set = set()
    for v in checked_list:
        checked_set.add(v)
        try:
            checked_set.add(str(v))
        except Exception:
            pass
    for v in items:
        item = QListWidgetItem(str(v))
        item.setData(role, v)
        if checked is not None:
            item.setFlags(item.flags() | checkable)
            on = (v in checked_set) or (str(v) in checked_set)
            item.setCheckState(checked_state if on else unchecked)
        list_widget.addItem(item)


# ---------------------------------------------------------------------------
# 文本 / 数字输入
# ---------------------------------------------------------------------------

@function(
    'dialog.text_input', _([{'kind': 'en', 'text': 'Text input box'}, {'kind': 'zh_cn', 'text': '文本输入框'}]),
    _([{'kind': 'en', 'text': 'Pop up a single-line text input box for the user to enter a text and return it; returns None if canceled.'}, {'kind': 'zh_cn', 'text': '弹出单行文本输入框，让用户输入一段文本并返回；取消返回 None。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Standard dialog using QLineEdit with \'OK / Cancel\' buttons:\n  title       Dialog title\n  prompt      Prompt text under the title (optional)\n  default     Initial text in the input box\n  placeholder Placeholder text shown in gray when the input box is empty\n  password=True Hides the input content with dots (password box)\nRequired packages (already imported inside the function, can also be used directly in scripts with Qt):\n  from PyQt5.QtWidgets import QDialog, QLineEdit,\n      QDialogButtonBox, QVBoxLayout, QLabel          # calibre 4.x\n  from qt.core import QDialog, QLineEdit,\n      QDialogButtonBox, QVBoxLayout, QLabel          # calibre 5 / 9.x\nNote: When the user clicks \'OK\', it returns "" (an empty string) even if the content is empty; only clicking \'Cancel\' or closing the window returns None. In the script, use `if name is not None:` to check.'}, {'kind': 'zh_cn', 'text': '使用 QLineEdit 加「确定 / 取消」按钮的标准对话框：\n  title       对话框标题\n  prompt      标题下方的提示文字（可选）\n  default     输入框里的初始文本\n  placeholder 输入框为空时显示的灰色占位提示\n  password=True 时输入内容以圆点隐藏（密码框）\n需要的包（函数内部已导入，脚本中也可直接用 Qt 自己写）：\n  from PyQt5.QtWidgets import QDialog, QLineEdit,\n      QDialogButtonBox, QVBoxLayout, QLabel          # calibre 4.x\n  from qt.core import QDialog, QLineEdit,\n      QDialogButtonBox, QVBoxLayout, QLabel          # calibre 5+ / 9.x\n说明：用户点「确定」时即使内容为空也会返回 ""（空字符串）；只有点「取消」或关闭窗口才返回 None，脚本里请用 `if name is not None:` 判断。'}])),
    signature='dialog.text_input(title: str, prompt: str = None, default: str = "", placeholder: str = "", password: bool = False) -> str | None',
    params=[
        Param('title', 'str', _([{'kind': 'en', 'text': 'Dialog title.'}, {'kind': 'zh_cn', 'text': '对话框标题。'}])),
        Param('prompt', 'str', _([{'kind': 'en', 'text': 'Hint text below the title, default is none.'}, {'kind': 'zh_cn', 'text': '标题下方的提示文字，默认无。'}]), default=None, required=False),
        Param('default', 'str', _([{'kind': 'en', 'text': 'Initial text, default is an empty string.'}, {'kind': 'zh_cn', 'text': '初始文本，默认空字符串。'}]), default='', required=False),
        Param('placeholder', 'str', _([{'kind': 'en', 'text': 'Placeholder text in an empty input box, default is none.'}, {'kind': 'zh_cn', 'text': '空输入框中的占位提示文字，默认无。'}]), default='', required=False),
        Param('password', 'bool', _([{'kind': 'en', 'text': 'Whether to hide input as password, default False.'}, {'kind': 'zh_cn', 'text': '是否以密码方式隐藏输入内容，默认 False。'}]), default=False, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'User inputs text (str); returns None if "Cancel" is clicked or window is closed.'}, {'kind': 'zh_cn', 'text': '用户输入的文本（str）；点击取消或关闭窗口时返回 None。'}]),
    returns_type='str | None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when there is no running Qt application.'}, {'kind': 'zh_cn', 'text': '没有运行中的 Qt 应用时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'name = dialog.text_input("Rename Chapter", "Please enter a new chapter title:",\n                         default="Chapter 1", placeholder="For example: Prologue")\nif name is not None:\n    print("New title:", name)\nelse:\n    print("Cancelled")'}, {'kind': 'zh_cn', 'text': 'name = dialog.text_input("重命名章节", "请输入新的章节标题：",\n                         default="第一章", placeholder="例如：序章")\nif name is not None:\n    print("新标题:", name)\nelse:\n    print("已取消")'}])),
    keywords=('输入框', '文本框', '输入', 'text_input', 'lineedit', '对话框', 'dialog'),
)

def dialog_text_input(title, prompt=None, default='', placeholder='', password=False):
    from ..qt_compat import QDialog, QVBoxLayout, QLineEdit
    _ensure_app()
    dlg = QDialog(_parent())
    dlg.setWindowTitle(str(title))
    dlg.setMinimumWidth(460)
    lay = QVBoxLayout(dlg)
    _prompt_label(dlg, lay, prompt)
    edit = QLineEdit(dlg)
    edit.setText('' if default is None else str(default))
    if placeholder:
        edit.setPlaceholderText(str(placeholder))
    if password:
        edit.setEchoMode(_enum(QLineEdit, 'EchoMode', 'Password'))
    lay.addWidget(edit)
    box, _ok = _buttons(dlg)
    lay.addWidget(box)
    edit.setFocus()
    edit.selectAll()
    if not _accepted(_run(dlg)):
        return None
    return edit.text()


@function(
    'dialog.text_area', _([{'kind': 'en', 'text': 'Multi-line text input box'}, {'kind': 'zh_cn', 'text': '多行文本输入框'}]),
    _([{'kind': 'en', 'text': 'Pop up a multi-line text input box (QPlainTextEdit), allowing the user to input or edit large text; return None if canceled.'}, {'kind': 'zh_cn', 'text': '弹出多行文本输入框（QPlainTextEdit），让用户输入或编辑大段文本；取消返回 None。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Similar to dialog.text_input, but uses a multiline text box, suitable for letting users enter a description, an HTML snippet, or edit multiline text.\n  title    Dialog title\n  prompt   Prompt text below the title (optional)\n  default  Initial content of the text box\n  rows     Approximate number of lines shown in the text box (determines height), default is 8\nRequired packages:\n  from PyQt5.QtWidgets import QPlainTextEdit      # calibre 4.x\n  from qt.core import QPlainTextEdit      # calibre 5 / 9.x\nNote: Clicking "OK" returns all the text in the text box (may be an empty string); clicking "Cancel" or closing the window returns None.'}, {'kind': 'zh_cn', 'text': '与 dialog.text_input 类似，但使用多行文本框，适合让用户输入一段说明、一段 HTML 片段或编辑多行文本。\n  title    对话框标题\n  prompt   标题下方的提示文字（可选）\n  default  文本框初始内容\n  rows     文本框显示的约略行数（决定高度），默认 8\n需要的包：\n  from PyQt5.QtWidgets import QPlainTextEdit      # calibre 4.x\n  from qt.core import QPlainTextEdit              # calibre 5+ / 9.x\n说明：用户点「确定」返回文本框中的全部文本（可能为空字符串）；点「取消」或关闭窗口返回 None。'}])),
    signature='dialog.text_area(title: str, prompt: str = None, default: str = "", rows: int = 8) -> str | None',
    params=[
        Param('title', 'str', _([{'kind': 'en', 'text': 'Dialog title.'}, {'kind': 'zh_cn', 'text': '对话框标题。'}])),
        Param('prompt', 'str', _([{'kind': 'en', 'text': 'Hint text below the title, default is none.'}, {'kind': 'zh_cn', 'text': '标题下方的提示文字，默认无。'}]), default=None, required=False),
        Param('default', 'str', _([{'kind': 'en', 'text': 'Initial text, default is an empty string.'}, {'kind': 'zh_cn', 'text': '初始文本，默认空字符串。'}]), default='', required=False),
        Param('rows', 'int', _([{'kind': 'en', 'text': 'Approximate number of lines shown in the text box, default is 8.'}, {'kind': 'zh_cn', 'text': '文本框约略显示的行数，默认 8。'}]), default=8, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'User inputs text (str); returns None if "Cancel" is clicked or window is closed.'}, {'kind': 'zh_cn', 'text': '用户输入的文本（str）；点击取消或关闭窗口时返回 None。'}]),
    returns_type='str | None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when there is no running Qt application.'}, {'kind': 'zh_cn', 'text': '没有运行中的 Qt 应用时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'html = dialog.text_area("Edit HTML snippet", "You can directly modify the content below:",\n                        default=files.read("OEBPS/text/ch1.xhtml"), rows=12)\nif html is not None:\n    files.write("OEBPS/text/ch1.xhtml", html)'}, {'kind': 'zh_cn', 'text': 'html = dialog.text_area("编辑 HTML 片段", "可以直接修改下面的内容：",\n                        default=files.read("OEBPS/text/ch1.xhtml"), rows=12)\nif html is not None:\n    files.write("OEBPS/text/ch1.xhtml", html)'}])),
    keywords=('多行', '文本域', '文本区', 'textarea', 'text_area', '对话框'),
)

def dialog_text_area(title, prompt=None, default='', rows=8):
    from ..qt_compat import QDialog, QVBoxLayout, QPlainTextEdit
    _ensure_app()
    dlg = QDialog(_parent())
    dlg.setWindowTitle(str(title))
    rows = max(1, int(rows or 8))
    dlg.resize(560, min(720, 120 + rows * 22))
    lay = QVBoxLayout(dlg)
    _prompt_label(dlg, lay, prompt)
    edit = QPlainTextEdit(dlg)
    edit.setPlainText('' if default is None else str(default))
    lay.addWidget(edit, 1)
    box, _ok = _buttons(dlg)
    lay.addWidget(box)
    edit.setFocus()
    if not _accepted(_run(dlg)):
        return None
    return edit.toPlainText()


@function(
    'dialog.number_input', _([{'kind': 'en', 'text': 'Number input box'}, {'kind': 'zh_cn', 'text': '数字输入框'}]),
    _([{'kind': 'en', 'text': 'Pop up a number input box (integer or decimal), and return the number entered by the user; return None if canceled.'}, {'kind': 'zh_cn', 'text': '弹出数字输入框（整数或小数），返回用户输入的数字；取消返回 None。'}]),
    details=(
        _([{'kind': 'en', 'text': "Use QSpinBox (decimals=0, integer) or QDoubleSpinBox (decimals>0, decimal).\n  title    Dialog title\n  prompt   Prompt text below the title (optional)\n  default  Initial value\n  minimum / maximum  Allowed minimum / maximum values (if not provided, Qt's default range is used)\n  decimals Number of decimal places; 0 means integer input box, >0 means decimal input box (default 0)\nRequired packages:\n  from PyQt5.QtWidgets import QSpinBox, QDoubleSpinBox   # calibre 4.x\n  from qt.core import QSpinBox, QDoubleSpinBox   # calibre 5 / 9.x"}, {'kind': 'zh_cn', 'text': '使用 QSpinBox（decimals=0，整数）或 QDoubleSpinBox（decimals>0，小数）。\n  title    对话框标题\n  prompt   标题下方的提示文字（可选）\n  default  初始数值\n  minimum / maximum  允许的最小 / 最大值（不传则使用 Qt 默认范围）\n  decimals 小数位数；0 表示整数输入框，>0 表示小数输入框（默认 0）\n需要的包：\n  from PyQt5.QtWidgets import QSpinBox, QDoubleSpinBox   # calibre 4.x\n  from qt.core import QSpinBox, QDoubleSpinBox           # calibre 5+ / 9.x'}])),
    signature='dialog.number_input(title: str, prompt: str = None, default: float = 0, minimum: float = None, maximum: float = None, decimals: int = 0) -> int | float | None',
    params=[
        Param('title', 'str', _([{'kind': 'en', 'text': 'Dialog title.'}, {'kind': 'zh_cn', 'text': '对话框标题。'}])),
        Param('prompt', 'str', _([{'kind': 'en', 'text': 'Hint text below the title, default is none.'}, {'kind': 'zh_cn', 'text': '标题下方的提示文字，默认无。'}]), default=None, required=False),
        Param('default', 'float', _([{'kind': 'en', 'text': 'Initial value, default is 0.'}, {'kind': 'zh_cn', 'text': '初始数值，默认 0。'}]), default=0, required=False),
        Param('minimum', 'float', _([{'kind': 'en', 'text': "Minimum allowed value, no limit by default (uses Qt's default range)."}, {'kind': 'zh_cn', 'text': '允许的最小值，默认不限制（使用 Qt 默认范围）。'}]), default=None, required=False),
        Param('maximum', 'float', _([{'kind': 'en', 'text': "Maximum allowed value, no limit by default (uses Qt's default range)."}, {'kind': 'zh_cn', 'text': '允许的最大值，默认不限制（使用 Qt 默认范围）。'}]), default=None, required=False),
        Param('decimals', 'int', _([{'kind': 'en', 'text': 'Decimal places; 0 for integer input box, >0 for decimal input box, default 0.'}, {'kind': 'zh_cn', 'text': '小数位数；0 为整数输入框，>0 为小数输入框，默认 0。'}]), default=0, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'User inputs an int (decimals=0) or float (decimals>0); returns None if canceled.'}, {'kind': 'zh_cn', 'text': '用户输入的 int（decimals=0）或 float（decimals>0）；取消时返回 None。'}]),
    returns_type='int | float | None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when there is no running Qt application.'}, {'kind': 'zh_cn', 'text': '没有运行中的 Qt 应用时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'count = dialog.number_input("Please enter the number of chapters to split", "Range 2~20:",\n                            default=2, minimum=2, maximum=20)\nif count is not None:\n    print("Each chapter is split into", count, "parts")\nratio = dialog.number_input("Scaling ratio", default=1.0, minimum=0.1, maximum=2.0, decimals=2)'}, {'kind': 'zh_cn', 'text': 'count = dialog.number_input("请输入要拆分的章节数", "范围 2~20：",\n                            default=2, minimum=2, maximum=20)\nif count is not None:\n    print("每章拆成", count, "份")\nratio = dialog.number_input("缩放比例", default=1.0, minimum=0.1, maximum=2.0, decimals=2)'}])),
    keywords=('数字', '数值', '整数', '小数', 'number_input', 'spinbox', '对话框'),
)

def dialog_number_input(title, prompt=None, default=0, minimum=None, maximum=None, decimals=0):
    from ..qt_compat import QDialog, QVBoxLayout, QSpinBox, QDoubleSpinBox
    _ensure_app()
    decimals = max(0, int(decimals or 0))
    dlg = QDialog(_parent())
    dlg.setWindowTitle(str(title))
    dlg.setMinimumWidth(380)
    lay = QVBoxLayout(dlg)
    _prompt_label(dlg, lay, prompt)
    if decimals == 0:
        spin = QSpinBox(dlg)
        lo = -2147483647 if minimum is None else int(minimum)
        hi = 2147483647 if maximum is None else int(maximum)
        if hi < lo:
            lo, hi = hi, lo
        spin.setRange(lo, hi)
        try:
            spin.setValue(max(lo, min(hi, int(default))))
        except Exception:
            spin.setValue(lo)
        spin.setFocus()
        lay.addWidget(spin)
        box, _ok = _buttons(dlg)
        lay.addWidget(box)
        if not _accepted(_run(dlg)):
            return None
        return int(spin.value())
    spin = QDoubleSpinBox(dlg)
    lo = -1e12 if minimum is None else float(minimum)
    hi = 1e12 if maximum is None else float(maximum)
    if hi < lo:
        lo, hi = hi, lo
    spin.setDecimals(decimals)
    spin.setRange(lo, hi)
    try:
        spin.setValue(max(lo, min(hi, float(default))))
    except Exception:
        spin.setValue(lo)
    spin.setFocus()
    lay.addWidget(spin)
    box, _ok = _buttons(dlg)
    lay.addWidget(box)
    if not _accepted(_run(dlg)):
        return None
    return float(spin.value())


# ---------------------------------------------------------------------------
# 列表选择 / 勾选列表 / 排序列表
# ---------------------------------------------------------------------------

@function(
    'dialog.choose', _([{'kind': 'en', 'text': 'List selection'}, {'kind': 'zh_cn', 'text': '列表选择'}]),
    _([{'kind': 'en', 'text': 'Pop up a list window for the user to choose one or more items from the list, returns the selected items; returns None if canceled.'}, {'kind': 'zh_cn', 'text': '弹出一个列表窗口，让用户从列表中选择一项或多项，返回选择的项；取消返回 None。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Using QListWidget to display candidate items:\n  title   Window title\n  items   List of candidate items (can be strings, numbers, or any values; original values are preserved when returned)\n  prompt  Prompt text below the title (optional)\n  multi   False Single selection (returns one value); True Multiple selection (hold Ctrl/Shift to select, returns a list)\n  default Default selected item (matches by value in single selection; if not provided, the first item is selected by default)\n  allow_empty  Whether to allow confirming without selecting any items when multi=True, default False\nDouble-clicking an item in single selection is equivalent to clicking "OK".\nRequired packages:\n  from PyQt5.QtWidgets import QListWidget, QAbstractItemView   # calibre 4.x\n  from qt.core import QListWidget, QAbstractItemView           # calibre 5 / 9.x'}, {'kind': 'zh_cn', 'text': '使用 QListWidget 展示候选项：\n  title   窗口标题\n  items   候选项列表（可以是字符串，也可以是数字等任意值，返回时保留原值）\n  prompt  标题下方的提示文字（可选）\n  multi   False 单选（返回一个值）；True 多选（按住 Ctrl/Shift 选择，返回列表）\n  default 默认选中的项（单选时按值匹配；不传则默认选中第一项）\n  allow_empty  multi=True 时是否允许不选任何项就确定，默认 False\n单选时双击条目等同于点击「确定」。\n需要的包：\n  from PyQt5.QtWidgets import QListWidget, QAbstractItemView   # calibre 4.x\n  from qt.core import QListWidget, QAbstractItemView           # calibre 5+ / 9.x'}])),
    signature='dialog.choose(title: str, items: list | tuple, prompt: str = None, multi: bool = False, default=None, allow_empty: bool = False) -> str | list | None',
    params=[
        Param('title', 'str', _([{'kind': 'en', 'text': 'Window title.'}, {'kind': 'zh_cn', 'text': '窗口标题。'}])),
        Param('items', 'list | tuple', _([{'kind': 'en', 'text': 'Candidate list.'}, {'kind': 'zh_cn', 'text': '候选项列表。'}])),
        Param('prompt', 'str', _([{'kind': 'en', 'text': 'Hint text below the title, default is none.'}, {'kind': 'zh_cn', 'text': '标题下方的提示文字，默认无。'}]), default=None, required=False),
        Param('multi', 'bool', _([{'kind': 'en', 'text': 'Whether to allow multiple selection, default False (single selection).'}, {'kind': 'zh_cn', 'text': '是否允许多选，默认 False（单选）。'}]), default=False, required=False),
        Param('default', _([{'kind': 'en', 'text': 'Arbitrary'}, {'kind': 'zh_cn', 'text': '任意'}]), _([{'kind': 'en', 'text': 'Default selected item (valid for single selection), default is unspecified.'}, {'kind': 'zh_cn', 'text': '默认选中的项（单选时有效），默认不指定。'}]), default=None, required=False),
        Param('allow_empty', 'bool', _([{'kind': 'en', 'text': 'Whether to allow selecting nothing in multi-select, default False.'}, {'kind': 'zh_cn', 'text': '多选时是否允许不选任何项，默认 False。'}]), default=False, required=False),
    ],
    returns=(_([{'kind': 'en', 'text': 'Returns the selected item for single selection (preserves the original value in items); for multiple selection, returns the list of selected items (in list order); clicking cancel or closing the window returns None.'}, {'kind': 'zh_cn', 'text': '单选时返回选中项（保留 items 中的原值）；多选时返回选中项列表（按列表顺序）；点击取消或关闭窗口返回 None。'}])),
    returns_type='str | list | None',
    raises=_([{'kind': 'en', 'text': 'IdeError is raised if items is empty or a string instead of a list. IdeError is raised if there is no running Qt application.'}, {'kind': 'zh_cn', 'text': 'items 为空或传了字符串而非列表时抛出 IdeError。没有运行中的 Qt 应用时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'chapter = dialog.choose("Select the chapter to jump to",\n                        [c["title"] for c in book.chapters()])\nif chapter:\n    print("Selected:", chapter)\n# Multi-selection example\nchosen = dialog.choose("Select the chapters to process", book.files(), multi=True)'}, {'kind': 'zh_cn', 'text': 'chapter = dialog.choose("选择要跳转的章节",\n                        [c["title"] for c in book.chapters()])\nif chapter:\n    print("选择了:", chapter)\n# 多选示例\nchosen = dialog.choose("选择要处理的章节", book.files(), multi=True)'}])),
    keywords=('列表', '选择', '单选', '多选', 'choose', 'list', '对话框'),
)

def dialog_choose(title, items, prompt=None, multi=False, default=None, allow_empty=False):
    from ..qt_compat import (QDialog, QVBoxLayout, QListWidget, QAbstractItemView)
    items = _normalize_items(items)
    if not items:
        raise IdeError(_([{'kind': 'en', 'text': 'The items of dialog.choose cannot be an empty list'}, {'kind': 'zh_cn', 'text': 'dialog.choose 的 items 不能为空列表'}]))
    _ensure_app()
    dlg = QDialog(_parent())
    dlg.setWindowTitle(str(title))
    dlg.resize(520, min(640, 140 + 24 * len(items)))
    lay = QVBoxLayout(dlg)
    _prompt_label(dlg, lay, prompt)
    lw = QListWidget(dlg)
    lw.setAlternatingRowColors(True)
    if multi:
        lw.setSelectionMode(_enum(QAbstractItemView, 'SelectionMode', 'ExtendedSelection'))
    else:
        lw.setSelectionMode(_enum(QAbstractItemView, 'SelectionMode', 'SingleSelection'))
    _fill_list(lw, items)
    lay.addWidget(lw, 1)
    box, ok_btn = _buttons(dlg)
    lay.addWidget(box)
    if not multi:
        target = 0
        if default is not None:
            for i, v in enumerate(items):
                if v == default or str(v) == str(default):
                    target = i
                    break
        lw.setCurrentRow(target)
        lw.itemDoubleClicked.connect(lambda _it: dlg.accept())
    else:
        if default is not None:
            defaults = default if isinstance(default, (list, tuple, set)) else [default]
            for i, v in enumerate(items):
                if any(v == d or str(v) == str(d) for d in defaults):
                    lw.item(i).setSelected(True)
        def _update_ok():
            ok_btn.setEnabled(bool(allow_empty) or bool(lw.selectedItems()))
        lw.itemSelectionChanged.connect(_update_ok)
        _update_ok()
    lw.setFocus()
    if not _accepted(_run(dlg)):
        return None
    chosen = lw.selectedItems()
    if not multi:
        if not chosen:
            return None
        return chosen[0].data(_user_role())
    return [it.data(_user_role()) for it in chosen]


@function(
    'dialog.checklist', _([{'kind': 'en', 'text': 'Checklist'}, {'kind': 'zh_cn', 'text': '勾选列表'}]),
    _([{'kind': 'en', 'text': 'Pop up a list with checkboxes, allowing the user to select the required items, and return the list of selected items; return None if canceled.'}, {'kind': 'zh_cn', 'text': '弹出带复选框的列表，让用户勾选需要的项，返回被勾选的项列表；取消返回 None。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Each list item has a checkbox in front of it and can be checked individually; buttons for "Select All" and "Deselect All" are provided at the top of the window.\n  title    Window title\n  items    List of candidate items (strings or any values, original values are preserved when returned)\n  prompt   Prompt text below the title (optional)\n  checked  Initially checked items (list of values or strings, optional)\nRequired packages:\n  from PyQt5.QtWidgets import QListWidget, QListWidgetItem   # calibre 4.x\n  from qt.core import QListWidget, QListWidgetItem   # calibre 5 / 9.x\n  from PyQt5.QtCore import Qt                              # calibre 4.x\n  from qt.core import Qt                              # calibre 5 / 9.x\n  item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)\n  item.setCheckState(Qt.CheckState.Checked)'}, {'kind': 'zh_cn', 'text': '每个列表项前有复选框，可逐项勾选；窗口上方提供「全选」「取消全选」按钮。\n  title    窗口标题\n  items    候选项列表（字符串或任意值，返回时保留原值）\n  prompt   标题下方的提示文字（可选）\n  checked  初始已勾选的项（值或字符串形式的列表，可选）\n需要的包：\n  from PyQt5.QtWidgets import QListWidget, QListWidgetItem   # calibre 4.x\n  from qt.core import QListWidget, QListWidgetItem           # calibre 5+ / 9.x\n  from PyQt5.QtCore import Qt                                # calibre 4.x\n  from qt.core import Qt                                     # calibre 5+ / 9.x\n  item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)\n  item.setCheckState(Qt.CheckState.Checked)'}])),
    signature='dialog.checklist(title: str, items: list | tuple, prompt: str = None, checked: list = None) -> list | None',
    params=[
        Param('title', 'str', _([{'kind': 'en', 'text': 'Window title.'}, {'kind': 'zh_cn', 'text': '窗口标题。'}])),
        Param('items', 'list | tuple', _([{'kind': 'en', 'text': 'Candidate list.'}, {'kind': 'zh_cn', 'text': '候选项列表。'}])),
        Param('prompt', 'str', _([{'kind': 'en', 'text': 'Hint text below the title, default is none.'}, {'kind': 'zh_cn', 'text': '标题下方的提示文字，默认无。'}]), default=None, required=False),
        Param('checked', 'list', _([{'kind': 'en', 'text': 'Initially checked items (value or string form), default is none checked.'}, {'kind': 'zh_cn', 'text': '初始已勾选的项（值或字符串形式），默认没有勾选。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'List of checked items (in the original order of the list, retaining the original values in items; can be an empty list); returns None if canceled.'}, {'kind': 'zh_cn', 'text': '被勾选的项列表（按列表原顺序，保留 items 中的原值；可以为空列表）；取消时返回 None。'}]),
    returns_type='list | None',
    raises=_([{'kind': 'en', 'text': 'IdeError is raised if items is empty or a string instead of a list. IdeError is raised if there is no running Qt application.'}, {'kind': 'zh_cn', 'text': 'items 为空或传了字符串而非列表时抛出 IdeError。没有运行中的 Qt 应用时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'chapters = [c["name"] for c in book.chapters()]\npicked = dialog.checklist("Select chapters to clean", chapters, checked=chapters[:1])\nif picked is not None:\n    for name in picked:\n        print("Will clean:", name)'}, {'kind': 'zh_cn', 'text': 'chapters = [c["name"] for c in book.chapters()]\npicked = dialog.checklist("选择要清理的章节", chapters, checked=chapters[:1])\nif picked is not None:\n    for name in picked:\n        print("将清理:", name)'}])),
    keywords=('勾选', '复选框', '多选', 'checklist', 'checkbox', '对话框'),
)

def dialog_checklist(title, items, prompt=None, checked=None):
    from ..qt_compat import QDialog, QVBoxLayout, QHBoxLayout, QListWidget, QPushButton, Qt
    items = _normalize_items(items)
    if not items:
        raise IdeError(_([{'kind': 'en', 'text': 'The items of dialog.checklist cannot be an empty list'}, {'kind': 'zh_cn', 'text': 'dialog.checklist 的 items 不能为空列表'}]))
    _ensure_app()
    dlg = QDialog(_parent())
    dlg.setWindowTitle(str(title))
    dlg.resize(520, min(680, 180 + 24 * len(items)))
    lay = QVBoxLayout(dlg)
    _prompt_label(dlg, lay, prompt)
    lw = QListWidget(dlg)
    lw.setAlternatingRowColors(True)
    _fill_list(lw, items, checked=checked if checked is not None else [])
    lay.addWidget(lw, 1)
    row = QHBoxLayout()
    btn_all = QPushButton(_([{'kind': 'en', 'text': 'Select All'}, {'kind': 'zh_cn', 'text': '全选'}]), dlg)
    btn_none = QPushButton(_([{'kind': 'en', 'text': 'Deselect all'}, {'kind': 'zh_cn', 'text': '取消全选'}]), dlg)
    row.addWidget(btn_all)
    row.addWidget(btn_none)
    row.addStretch(1)
    lay.addLayout(row)
    checked_state = _enum(Qt, 'CheckState', 'Checked')
    unchecked_state = _enum(Qt, 'CheckState', 'Unchecked')
    def _check_all():
        for i in range(lw.count()):
            lw.item(i).setCheckState(checked_state)
    def _clear_all():
        for i in range(lw.count()):
            lw.item(i).setCheckState(unchecked_state)
    btn_all.clicked.connect(_check_all)
    btn_none.clicked.connect(_clear_all)
    box, _ok = _buttons(dlg)
    lay.addWidget(box)
    lw.setFocus()
    if not _accepted(_run(dlg)):
        return None
    ans = []
    for i in range(lw.count()):
        it = lw.item(i)
        if it.checkState() == checked_state:
            ans.append(it.data(_user_role()))
    return ans


@function(
    'dialog.reorder', _([{'kind': 'en', 'text': 'Element sorting list'}, {'kind': 'zh_cn', 'text': '元素排序列表'}]),
    _([{'kind': 'en', 'text': 'Pop up a sortable list window, allowing the user to drag or use buttons to adjust the order of elements, and return the adjusted list; return None if canceled.'}, {'kind': 'zh_cn', 'text': '弹出可排序的列表窗口，让用户拖拽或用按钮调整元素顺序，返回调整后的列表；取消返回 None。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Using a draggable and sortable QListWidget:\n  title   Window title\n  items   List of elements to sort (strings or any value, original values are preserved when returned)\n  prompt  Operation prompt text below the title (optional)\nOperation methods:\n  1. Drag the list item to a new position directly with the mouse;\n  2. Select an item and then click the "Move Up", "Move Down", "Top", "Bottom" buttons;\n  3. Click "OK" to return the adjusted order, click "Cancel" to return None.\nIf items are fewer than 2, the window will not pop up and a copy of the original list is returned directly.\nRequired packages:\n  from PyQt5.QtWidgets import QListWidget, QAbstractItemView   # calibre 4.x\n  from qt.core import QListWidget, QAbstractItemView           # calibre 5 / 9.x\n  lw.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)  # PyQt6 usage\n  lw.setDragDropMode(QAbstractItemView.InternalMove)               # PyQt5 legacy usage'}, {'kind': 'zh_cn', 'text': '使用可拖拽排序的 QListWidget：\n  title   窗口标题\n  items   要排序的元素列表（字符串或任意值，返回时保留原值）\n  prompt  标题下方的操作提示文字（可选）\n操作方式：\n  1. 直接用鼠标拖拽列表项到新的位置；\n  2. 选中一项后点击「上移」「下移」「置顶」「置底」按钮；\n  3. 点「确定」返回调整后的顺序，点「取消」返回 None。\nitems 少于 2 个时不会弹出窗口，直接返回原列表的副本。\n需要的包：\n  from PyQt5.QtWidgets import QListWidget, QAbstractItemView   # calibre 4.x\n  from qt.core import QListWidget, QAbstractItemView           # calibre 5+ / 9.x\n  lw.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)  # PyQt6 写法\n  lw.setDragDropMode(QAbstractItemView.InternalMove)               # PyQt5 旧版写法'}])),
    signature='dialog.reorder(title: str, items: list | tuple, prompt: str = None) -> list | None',
    params=[
        Param('title', 'str', _([{'kind': 'en', 'text': 'Window title.'}, {'kind': 'zh_cn', 'text': '窗口标题。'}])),
        Param('items', 'list | tuple', _([{'kind': 'en', 'text': 'The list of elements to be sorted (displayed in initial order).'}, {'kind': 'zh_cn', 'text': '要排序的元素列表（按初始顺序显示）。'}])),
        Param('prompt', 'str', _([{'kind': 'en', 'text': 'Action hint text below the title, default shows drag/button operation hint.'}, {'kind': 'zh_cn', 'text': '标题下方的操作提示文字，默认显示拖拽/按钮操作提示。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'List of elements arranged in a new order (retain the original values in items); click Cancel or close the window to return None.'}, {'kind': 'zh_cn', 'text': '按新顺序排列的元素列表（保留 items 中的原值）；点击取消或关闭窗口返回 None。'}]),
    returns_type='list | None',
    raises=_([{'kind': 'en', 'text': 'IdeError is raised when items is a string instead of a list. IdeError is raised if there is no running Qt application.'}, {'kind': 'zh_cn', 'text': 'items 为字符串而非列表时抛出 IdeError。没有运行中的 Qt 应用时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'import os\npaths = dialog.pick_files("Select Images", "Images (*.png *.jpg *.jpeg *.gif *.webp);;All Files (*)")\nif paths:\n    paths = dialog.reorder("Reorder Images (drag to reorder)", paths)\n    if paths is not None:\n        for i, p in enumerate(paths):\n            print(i + 1, os.path.basename(p))\n            # Add to book in new order:\n            # files.add("OEBPS/images/img_%02d%s" % (i, os.path.splitext(p)[1]),\n            #           open(p, "rb").read())'}, {'kind': 'zh_cn', 'text': 'import os\npaths = dialog.pick_files("选择图片", "图片 (*.png *.jpg *.jpeg *.gif *.webp);;所有文件 (*)")\nif paths:\n    paths = dialog.reorder("调整图片顺序（可拖拽）", paths)\n    if paths is not None:\n        for i, p in enumerate(paths):\n            print(i + 1, os.path.basename(p))\n            # 按新顺序添加进书籍：\n            # files.add("OEBPS/images/img_%02d%s" % (i, os.path.splitext(p)[1]),\n            #           open(p, "rb").read())'}])),
    keywords=('排序', '调整顺序', '拖拽', 'reorder', 'order', 'dialog'),
)

def dialog_reorder(title, items, prompt=None):
    from ..qt_compat import (QDialog, QVBoxLayout, QHBoxLayout, QListWidget,
                             QAbstractItemView, QPushButton, Qt)
    items = _normalize_items(items)
    if len(items) < 2:
        return list(items)
    _ensure_app()
    dlg = QDialog(_parent())
    dlg.setWindowTitle(str(title))
    dlg.resize(560, min(680, 200 + 24 * len(items)))
    lay = QVBoxLayout(dlg)
    _prompt_label(dlg, lay, prompt or _([{'kind': 'en', 'text': 'Drag list items to adjust the order, or use the buttons below to move up/down; click "OK" when done.'}, {'kind': 'zh_cn', 'text': '拖动列表项调整顺序，或用下方按钮上移/下移；完成后点击「确定」。'}]))
    lw = QListWidget(dlg)
    lw.setAlternatingRowColors(True)
    lw.setSelectionMode(_enum(QAbstractItemView, 'SelectionMode', 'SingleSelection'))
    lw.setDragDropMode(_enum(QAbstractItemView, 'DragDropMode', 'InternalMove'))
    lw.setDefaultDropAction(_enum(Qt, 'DropAction', 'MoveAction'))
    lw.setDragEnabled(True)
    lw.setAcceptDrops(True)
    lw.setDropIndicatorShown(True)
    _fill_list(lw, items)
    lay.addWidget(lw, 1)
    def _move_to(new_row):
        row = lw.currentRow()
        if row < 0:
            return
        new_row = max(0, min(lw.count() - 1, new_row))
        if new_row == row:
            return
        it = lw.takeItem(row)
        lw.insertItem(new_row, it)
        lw.setCurrentRow(new_row)
    def _move_by(delta):
        row = lw.currentRow()
        if row >= 0:
            _move_to(row + delta)
    btn_row = QHBoxLayout()
    buttons = [
        (_([{'kind': 'en', 'text': 'Move up'}, {'kind': 'zh_cn', 'text': '上移'}]), lambda: _move_by(-1)),
        (_([{'kind': 'en', 'text': 'Move down'}, {'kind': 'zh_cn', 'text': '下移'}]), lambda: _move_by(1)),
        (_([{'kind': 'en', 'text': 'Pinned'}, {'kind': 'zh_cn', 'text': '置顶'}]), lambda: _move_to(0)),
        (_([{'kind': 'en', 'text': 'Pin to bottom'}, {'kind': 'zh_cn', 'text': '置底'}]), lambda: _move_to(lw.count() - 1)),
    ]
    for text, handler in buttons:
        b = QPushButton(text, dlg)
        b.clicked.connect(handler)
        btn_row.addWidget(b)
    btn_row.addStretch(1)
    lay.addLayout(btn_row)
    box, _ok = _buttons(dlg)
    lay.addWidget(box)
    if lw.count():
        lw.setCurrentRow(0)
    lw.setFocus()
    if not _accepted(_run(dlg)):
        return None
    ans = []
    for i in range(lw.count()):
        it = lw.item(i)
        ans.append(it.data(_user_role()))
    return ans


# ---------------------------------------------------------------------------
# 文件 / 目录选择器
# ---------------------------------------------------------------------------

def _selected_files(dlg):
    """
    读取 QFileDialog 当前选中的文件列表。

    正常用户操作下 ``selectedFiles()`` 已包含结果；部分平台/自动化场景下
    点「确定」时它可能为空但文件名输入框里有内容，这里做一次兜底读取，
    并把相对路径解析为绝对路径。
    """
    files = [str(p) for p in dlg.selectedFiles() if p]
    if files:
        return files
    try:
        from ..qt_compat import QLineEdit
        for e in dlg.findChildren(QLineEdit):
            if e.objectName() != 'fileNameEdit':
                continue
            text = e.text().strip()
            if not text:
                continue
            if os.path.isabs(text):
                files = [text]
            else:
                try:
                    base = dlg.directory().absolutePath()
                except Exception:
                    base = ''
                files = [os.path.join(base, text) if base else text]
            break
    except Exception:
        pass
    return files


def _make_file_dialog(title, filters, start_dir, accept_mode, file_mode, show_dirs_only=False):
    from ..qt_compat import QFileDialog
    dlg = QFileDialog(_parent(), str(title))
    dlg.setOption(_enum(QFileDialog, 'Option', 'DontUseNativeDialog'), True)
    if show_dirs_only:
        dlg.setOption(_enum(QFileDialog, 'Option', 'ShowDirsOnly'), True)
    dlg.setAcceptMode(_enum(QFileDialog, 'AcceptMode', accept_mode))
    dlg.setFileMode(_enum(QFileDialog, 'FileMode', file_mode))
    if filters:
        dlg.setNameFilter(str(filters))
    if start_dir:
        d = os.path.expanduser(str(start_dir))
        if os.path.isfile(d):
            d = os.path.dirname(d)
        if d and os.path.isdir(d):
            dlg.setDirectory(d)
    return dlg


@function(
    'dialog.pick_files', _([{'kind': 'en', 'text': 'Multi-file selector'}, {'kind': 'zh_cn', 'text': '多文件选择器'}]),
    _([{'kind': 'en', 'text': 'Pop up a file selector (multiple files allowed), and return the list of file paths selected by the user; return None if canceled.'}, {'kind': 'zh_cn', 'text': '弹出文件选择器（可多选），返回用户选择的文件路径列表；取消返回 None。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Use QFileDialog to open a file selection window, with Ctrl/Shift multi-select enabled by default.\n  title     Window title\n  filters   File type filters, Qt syntax, separated by ";;" for multiple groups, e.g.,\n            "Images (*.png *.jpg *.jpeg);;All files (*)"\n  start_dir Initial directory when opening (optional)\n  multiple  Whether to allow multiple selection, default True; when False returns a single path string\n  native    True to use the system native file dialog, default False (uses Qt drawn dialog,\n            more stable in bookedit/IDE Web interface)\nRequired packages:\n  from PyQt5.QtWidgets import QFileDialog              # calibre 4.x\n  from qt.core import QFileDialog                      # calibre 5 / 9.x\nNative interface usage:\n  paths, _ = QFileDialog.getOpenFileNames(self, "Select File", "/home", "Images (*.png)")'}, {'kind': 'zh_cn', 'text': '使用 QFileDialog 打开文件选择窗口，默认允许按住 Ctrl/Shift 多选。\n  title     窗口标题\n  filters   文件类型过滤器，Qt 语法，用 ";;" 分隔多组，例如\n            "图片 (*.png *.jpg *.jpeg);;所有文件 (*)"\n  start_dir 打开时的初始目录（可选）\n  multiple  是否允许多选，默认 True；False 时返回单个路径字符串\n  native    True 时使用系统原生文件对话框，默认 False（使用 Qt 自绘对话框，\n            在 bookedit/IDE 的 Web 界面里更稳定）\n需要的包：\n  from PyQt5.QtWidgets import QFileDialog              # calibre 4.x\n  from qt.core import QFileDialog                      # calibre 5+ / 9.x\n原生接口写法：\n  paths, _ = QFileDialog.getOpenFileNames(self, "选择文件", "/home", "图片 (*.png)")'}])),
    signature=_([{'kind': 'en', 'text': 'dialog.pick_files(title: str = "Select File", filters: str = "All Files (*)", start_dir: str = None, multiple: bool = True, native: bool = False) -> list[str] | str | None'}, {'kind': 'zh_cn', 'text': 'dialog.pick_files(title: str = "选择文件", filters: str = "所有文件 (*)", start_dir: str = None, multiple: bool = True, native: bool = False) -> list[str] | str | None'}]),
    params=[
        Param('title', 'str', _([{'kind': 'en', 'text': 'Window title, default is "Select File".'}, {'kind': 'zh_cn', 'text': '窗口标题，默认 "选择文件"。'}]), default=_([{'kind': 'en', 'text': 'Select file'}, {'kind': 'zh_cn', 'text': '选择文件'}]), required=False),
        Param('filters', 'str', _([{'kind': 'en', 'text': 'File type filter, Qt syntax (e.g., "Images (*.png *.jpg);;All Files (*)"), default is "All Files (*)".'}, {'kind': 'zh_cn', 'text': '文件类型过滤器，Qt 语法（如 "图片 (*.png *.jpg);;所有文件 (*)"），默认 "所有文件 (*)"。'}]), default=_([{'kind': 'en', 'text': 'All files (*)'}, {'kind': 'zh_cn', 'text': '所有文件 (*)'}]), required=False),
        Param('start_dir', 'str', _([{'kind': 'en', 'text': 'Initial directory, default None (determined by the system).'}, {'kind': 'zh_cn', 'text': '初始目录，默认 None（由系统决定）。'}]), default=None, required=False),
        Param('multiple', 'bool', _([{'kind': 'en', 'text': 'Whether to allow multiple selection, default True.'}, {'kind': 'zh_cn', 'text': '是否允许多选，默认 True。'}]), default=True, required=False),
        Param('native', 'bool', _([{'kind': 'en', 'text': 'Whether to use the native system dialog, default False (Qt custom-drawn, more stable).'}, {'kind': 'zh_cn', 'text': '是否使用系统原生对话框，默认 False（Qt 自绘，更稳定）。'}]), default=False, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'List of multiple paths (multiple=True); when multiple=False returns a single path string; returns None if canceled.'}, {'kind': 'zh_cn', 'text': '多个路径的列表（multiple=True）；multiple=False 时返回单个路径字符串；取消时返回 None。'}]),
    returns_type='list[str] | str | None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when there is no running Qt application.'}, {'kind': 'zh_cn', 'text': '没有运行中的 Qt 应用时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'import os\npaths = dialog.pick_files("Select images to add",\n                          "Images (*.png *.jpg *.jpeg *.gif);;All files (*)",\n                          start_dir=os.path.expanduser("~"))\nif paths:\n    for p in paths:\n        print(p)'}, {'kind': 'zh_cn', 'text': 'import os\npaths = dialog.pick_files("选择要添加的图片",\n                          "图片 (*.png *.jpg *.jpeg *.gif);;所有文件 (*)",\n                          start_dir=os.path.expanduser("~"))\nif paths:\n    for p in paths:\n        print(p)'}])),
    keywords=('文件', '文件选择', '多选', 'pick_files', 'filedialog', '对话框'),
)

def dialog_pick_files(title=_([{'kind': 'en', 'text': 'Select file'}, {'kind': 'zh_cn', 'text': '选择文件'}]), filters=_([{'kind': 'en', 'text': 'All files (*)'}, {'kind': 'zh_cn', 'text': '所有文件 (*)'}]), start_dir=None, multiple=True, native=False):
    from ..qt_compat import QFileDialog
    _ensure_app()
    title = retranslate(title) or _([{'kind': 'en', 'text': 'Select file'}, {'kind': 'zh_cn', 'text': '选择文件'}])
    if native:
        if multiple:
            paths, _f = QFileDialog.getOpenFileNames(_parent(), title, start_dir or '', filters or '')
            return list(paths) if paths else None
        path, _f = QFileDialog.getOpenFileName(_parent(), title, start_dir or '', filters or '')
        return path or None
    dlg = _make_file_dialog(
        title, filters, start_dir, 'AcceptOpen',
        'ExistingFiles' if multiple else 'ExistingFile')
    if not _accepted(_run(dlg)):
        return None
    files = _selected_files(dlg)
    if not files:
        return None
    if multiple:
        return files
    return files[0]


@function(
    'dialog.pick_file', _([{'kind': 'en', 'text': 'Single file selector'}, {'kind': 'zh_cn', 'text': '单文件选择器'}]),
    _([{'kind': 'en', 'text': 'Pop up a file selector (single file only), and return the selected file path; return None if canceled.'}, {'kind': 'zh_cn', 'text': '弹出文件选择器（只能选一个文件），返回选中的文件路径；取消返回 None。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Same as dialog.pick_files, but only allows selecting one file, returning a single path string.\n  title     Window title\n  filters   File type filters, Qt syntax, e.g., "EPUB eBooks (*.epub);;All files (*)"\n  start_dir Initial directory (optional)\n  native    Use the system native file dialog when True, default False\nRequired packages:\n  from PyQt5.QtWidgets import QFileDialog              # calibre 4.x\n  from qt.core import QFileDialog                      # calibre 5 / 9.x\nNative interface usage:\n  path, _ = QFileDialog.getOpenFileName(self, "Select File", "/home", "EPUB (*.epub)")'}, {'kind': 'zh_cn', 'text': '与 dialog.pick_files 相同，但只允许选择一个文件，返回单个路径字符串。\n  title     窗口标题\n  filters   文件类型过滤器，Qt 语法，例如 "EPUB 电子书 (*.epub);;所有文件 (*)"\n  start_dir 初始目录（可选）\n  native    True 时使用系统原生文件对话框，默认 False\n需要的包：\n  from PyQt5.QtWidgets import QFileDialog              # calibre 4.x\n  from qt.core import QFileDialog                      # calibre 5+ / 9.x\n原生接口写法：\n  path, _ = QFileDialog.getOpenFileName(self, "选择文件", "/home", "EPUB (*.epub)")'}])),
    signature=_([{'kind': 'en', 'text': 'dialog.pick_file(title: str = "Select File", filters: str = "All Files (*)", start_dir: str = None, native: bool = False) -> str | None'}, {'kind': 'zh_cn', 'text': 'dialog.pick_file(title: str = "选择文件", filters: str = "所有文件 (*)", start_dir: str = None, native: bool = False) -> str | None'}]),
    params=[
        Param('title', 'str', _([{'kind': 'en', 'text': 'Window title, default is "Select File".'}, {'kind': 'zh_cn', 'text': '窗口标题，默认 "选择文件"。'}]), default=_([{'kind': 'en', 'text': 'Select file'}, {'kind': 'zh_cn', 'text': '选择文件'}]), required=False),
        Param('filters', 'str', _([{'kind': 'en', 'text': 'File type filter, default is "All Files (*)".'}, {'kind': 'zh_cn', 'text': '文件类型过滤器，默认 "所有文件 (*)"。'}]), default=_([{'kind': 'en', 'text': 'All files (*)'}, {'kind': 'zh_cn', 'text': '所有文件 (*)'}]), required=False),
        Param('start_dir', 'str', _([{'kind': 'en', 'text': 'Initial directory, default None.'}, {'kind': 'zh_cn', 'text': '初始目录，默认 None。'}]), default=None, required=False),
        Param('native', 'bool', _([{'kind': 'en', 'text': 'Whether to use the native system dialog, default False.'}, {'kind': 'zh_cn', 'text': '是否使用系统原生对话框，默认 False。'}]), default=False, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Selected file path string; returns None if canceled.'}, {'kind': 'zh_cn', 'text': '选中的文件路径字符串；取消时返回 None。'}]),
    returns_type='str | None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when there is no running Qt application.'}, {'kind': 'zh_cn', 'text': '没有运行中的 Qt 应用时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'path = dialog.pick_file("Select cover image", "Images (*.png *.jpg *.jpeg)")\nif path:\n    print("Cover selected:", path)'}, {'kind': 'zh_cn', 'text': 'path = dialog.pick_file("选择封面图片", "图片 (*.png *.jpg *.jpeg)")\nif path:\n    print("已选择封面:", path)'}])),
    keywords=('文件', '文件选择', '单选', 'pick_file', 'filedialog', '对话框'),
)

def dialog_pick_file(title=_([{'kind': 'en', 'text': 'Select file'}, {'kind': 'zh_cn', 'text': '选择文件'}]), filters=_([{'kind': 'en', 'text': 'All files (*)'}, {'kind': 'zh_cn', 'text': '所有文件 (*)'}]), start_dir=None, native=False):
    return dialog_pick_files(title=title, filters=filters, start_dir=start_dir,
                             multiple=False, native=native)


@function(
    'dialog.save_file', _([{'kind': 'en', 'text': 'Save File Selector'}, {'kind': 'zh_cn', 'text': '保存文件选择器'}]),
    _([{'kind': 'en', 'text': "Pop up 'Save As' file selector, returns the path specified by the user; returns None if canceled."}, {'kind': 'zh_cn', 'text': '弹出「另存为」文件选择器，返回用户指定的保存路径；取消返回 None。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Using QFileDialog in save mode allows you to enter or select a save location.\n  title     Window title\n  filename  Default file name (can be just the file name or include a directory or full path)\n  filters   File type filters, Qt syntax, for example "Python Script (*.py);;All files (*)"\n  start_dir Initial directory (optional; if filename includes a directory, filename takes precedence)\n  native    Use the system native file dialog when True, default is False\nNote: The function does not write files automatically, it only returns the path; to write files use Python\'s open() or files.write().\nRequired packages:\n  from PyQt5.QtWidgets import QFileDialog              # calibre 4.x\n  from qt.core import QFileDialog                      # calibre 5 / 9.x\nNative interface usage:\n  path, _ = QFileDialog.getSaveFileName(self, "Save", "out.txt", "Text (*.txt)")'}, {'kind': 'zh_cn', 'text': '使用 QFileDialog 的保存模式，允许输入或选择保存位置。\n  title     窗口标题\n  filename  默认文件名（可只写文件名，也可带目录或完整路径）\n  filters   文件类型过滤器，Qt 语法，例如 "Python 脚本 (*.py);;所有文件 (*)"\n  start_dir 初始目录（可选；filename 带目录时以 filename 为准）\n  native    True 时使用系统原生文件对话框，默认 False\n注意：函数不会自动写文件，只返回路径；写文件请用 Python 的 open() 或 files.write()。\n需要的包：\n  from PyQt5.QtWidgets import QFileDialog              # calibre 4.x\n  from qt.core import QFileDialog                      # calibre 5+ / 9.x\n原生接口写法：\n  path, _ = QFileDialog.getSaveFileName(self, "保存", "out.txt", "文本 (*.txt)")'}])),
    signature=_([{'kind': 'en', 'text': 'dialog.save_file(title: str = "Save File", filename: str = "", filters: str = "All Files (*)", start_dir: str = None, native: bool = False) -> str | None'}, {'kind': 'zh_cn', 'text': 'dialog.save_file(title: str = "保存文件", filename: str = "", filters: str = "所有文件 (*)", start_dir: str = None, native: bool = False) -> str | None'}]),
    params=[
        Param('title', 'str', _([{'kind': 'en', 'text': 'Window title, default is "Save File".'}, {'kind': 'zh_cn', 'text': '窗口标题，默认 "保存文件"。'}]), default=_([{'kind': 'en', 'text': 'Save File'}, {'kind': 'zh_cn', 'text': '保存文件'}]), required=False),
        Param('filename', 'str', _([{'kind': 'en', 'text': 'Default file name (can include directory), default is empty.'}, {'kind': 'zh_cn', 'text': '默认文件名（可带目录），默认空。'}]), default='', required=False),
        Param('filters', 'str', _([{'kind': 'en', 'text': 'File type filter, default is "All Files (*)".'}, {'kind': 'zh_cn', 'text': '文件类型过滤器，默认 "所有文件 (*)"。'}]), default=_([{'kind': 'en', 'text': 'All files (*)'}, {'kind': 'zh_cn', 'text': '所有文件 (*)'}]), required=False),
        Param('start_dir', 'str', _([{'kind': 'en', 'text': 'Initial directory, default None.'}, {'kind': 'zh_cn', 'text': '初始目录，默认 None。'}]), default=None, required=False),
        Param('native', 'bool', _([{'kind': 'en', 'text': 'Whether to use the native system dialog, default False.'}, {'kind': 'zh_cn', 'text': '是否使用系统原生对话框，默认 False。'}]), default=False, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'User-specified save path string; returns None if canceled.'}, {'kind': 'zh_cn', 'text': '用户指定的保存路径字符串；取消时返回 None。'}]),
    returns_type='str | None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when there is no running Qt application.'}, {'kind': 'zh_cn', 'text': '没有运行中的 Qt 应用时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'path = dialog.save_file("Export Chapter Text", "chapter.txt", "Text Files (*.txt);;All Files (*)")\nif path:\n    with open(path, "w", encoding="utf-8") as f:\n        f.write(text.strip_tags(files.read("OEBPS/text/ch1.xhtml")))'}, {'kind': 'zh_cn', 'text': 'path = dialog.save_file("导出章节文本", "chapter.txt", "文本文件 (*.txt);;所有文件 (*)")\nif path:\n    with open(path, "w", encoding="utf-8") as f:\n        f.write(text.strip_tags(files.read("OEBPS/text/ch1.xhtml")))'}])),
    keywords=('保存', '另存为', 'save_file', 'filedialog', '导出', '对话框'),
)

def dialog_save_file(title=_([{'kind': 'en', 'text': 'Save File'}, {'kind': 'zh_cn', 'text': '保存文件'}]), filename='', filters=_([{'kind': 'en', 'text': 'All files (*)'}, {'kind': 'zh_cn', 'text': '所有文件 (*)'}]), start_dir=None, native=False):
    from ..qt_compat import QFileDialog
    _ensure_app()
    title = str(title or _([{'kind': 'en', 'text': 'Save File'}, {'kind': 'zh_cn', 'text': '保存文件'}]))
    if native:
        initial = filename or ''
        if start_dir and filename and not os.path.isabs(str(filename)):
            initial = os.path.join(str(start_dir), str(filename))
        elif not initial and start_dir:
            initial = str(start_dir)
        path, _f = QFileDialog.getSaveFileName(_parent(), title, initial, filters or '')
        return path or None
    dlg = _make_file_dialog(title, filters, start_dir, 'AcceptSave', 'AnyFile')
    if filename:
        fname = str(filename)
        if os.path.isabs(fname) or os.sep in fname or '/' in fname:
            dlg.selectFile(fname)
        else:
            dlg.selectFile(fname)
    if not _accepted(_run(dlg)):
        return None
    files = _selected_files(dlg)
    return files[0] if files else None


@function(
    'dialog.pick_dir', _([{'kind': 'en', 'text': 'Folder selector'}, {'kind': 'zh_cn', 'text': '文件夹选择器'}]),
    _([{'kind': 'en', 'text': 'Pop up a directory selection window and return the folder path selected by the user; return None if canceled.'}, {'kind': 'zh_cn', 'text': '弹出目录选择窗口，返回用户选择的文件夹路径；取消返回 None。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Using QFileDialog in directory mode (showing directories only), you can only select one folder.\n  title     Window title\n  start_dir Initial directory (optional)\n  native    Use the system native directory dialog when True, default is False\nRequired packages:\n  from PyQt5.QtWidgets import QFileDialog              # calibre 4.x\n  from qt.core import QFileDialog                      # calibre 5 / 9.x\nNative interface usage:\n  QFileDialog.getExistingDirectory(self, "Select Folder", "/home")'}, {'kind': 'zh_cn', 'text': '使用 QFileDialog 的目录模式（只显示目录），只能选择一个文件夹。\n  title     窗口标题\n  start_dir 初始目录（可选）\n  native    True 时使用系统原生目录对话框，默认 False\n需要的包：\n  from PyQt5.QtWidgets import QFileDialog              # calibre 4.x\n  from qt.core import QFileDialog                      # calibre 5+ / 9.x\n原生接口写法：\n  QFileDialog.getExistingDirectory(self, "选择文件夹", "/home")'}])),
    signature=_([{'kind': 'en', 'text': 'dialog.pick_dir(title: str = "Select Folder", start_dir: str = None, native: bool = False) -> str | None'}, {'kind': 'zh_cn', 'text': 'dialog.pick_dir(title: str = "选择文件夹", start_dir: str = None, native: bool = False) -> str | None'}]),
    params=[
        Param('title', 'str', _([{'kind': 'en', 'text': 'Window title, default is "Select Folder".'}, {'kind': 'zh_cn', 'text': '窗口标题，默认 "选择文件夹"。'}]), default=_([{'kind': 'en', 'text': 'Select folder'}, {'kind': 'zh_cn', 'text': '选择文件夹'}]), required=False),
        Param('start_dir', 'str', _([{'kind': 'en', 'text': 'Initial directory, default None.'}, {'kind': 'zh_cn', 'text': '初始目录，默认 None。'}]), default=None, required=False),
        Param('native', 'bool', _([{'kind': 'en', 'text': 'Whether to use the native system dialog, default False.'}, {'kind': 'zh_cn', 'text': '是否使用系统原生对话框，默认 False。'}]), default=False, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Selected folder path string; returns None if canceled.'}, {'kind': 'zh_cn', 'text': '选中的文件夹路径字符串；取消时返回 None。'}]),
    returns_type='str | None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when there is no running Qt application.'}, {'kind': 'zh_cn', 'text': '没有运行中的 Qt 应用时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'folder = dialog.pick_dir("Select the folder containing images", start_dir="/home")\nif folder:\n    print("Folder:", folder)'}, {'kind': 'zh_cn', 'text': 'folder = dialog.pick_dir("选择图片所在文件夹", start_dir="/home")\nif folder:\n    print("文件夹:", folder)'}])),
    keywords=('文件夹', '目录', '选择目录', 'pick_dir', 'filedialog', '对话框'),
)

def dialog_pick_dir(title=_([{'kind': 'en', 'text': 'Select folder'}, {'kind': 'zh_cn', 'text': '选择文件夹'}]), start_dir=None, native=False):
    from ..qt_compat import QFileDialog
    _ensure_app()
    title = str(title or _([{'kind': 'en', 'text': 'Select folder'}, {'kind': 'zh_cn', 'text': '选择文件夹'}]))
    if native:
        d = QFileDialog.getExistingDirectory(_parent(), title, start_dir or '')
        return d or None
    dlg = _make_file_dialog(title, None, start_dir, 'AcceptOpen', 'Directory', show_dirs_only=True)
    if not _accepted(_run(dlg)):
        return None
    files = _selected_files(dlg)
    return files[0] if files else None


# ---------------------------------------------------------------------------
# 确认 / 消息 / 表单
# ---------------------------------------------------------------------------

@function(
    'dialog.confirm', _([{'kind': 'en', 'text': 'Confirmation dialog'}, {'kind': 'zh_cn', 'text': '确认对话框'}]),
    _([{'kind': 'en', 'text': "Pop up 'OK / Cancel' confirmation box, returns True if the user clicks OK, False if Cancel or closed."}, {'kind': 'zh_cn', 'text': '弹出「确定 / 取消」确认框，用户点确定返回 True，点取消或关闭返回 False。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Use QMessageBox to display a confirmation question.\n  title        Window title\n  message      Confirmation content\n  ok_text      OK button text, default is "OK"\n  cancel_text  Cancel button text, default is "Cancel"\nRequired packages:\n  from PyQt5.QtWidgets import QMessageBox               # calibre 4.x\n  from qt.core import QMessageBox                       # calibre 5 / 9.x\nNative interface usage:\n  box = QMessageBox(self); box.setWindowTitle("Confirm")\n  box.setText("Are you sure you want to delete?")\n  box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)\n  if box.exec_() == QMessageBox.Yes: ...'}, {'kind': 'zh_cn', 'text': '使用 QMessageBox 显示确认问题。\n  title        窗口标题\n  message      确认内容\n  ok_text      确定按钮文字，默认「确定」\n  cancel_text  取消按钮文字，默认「取消」\n需要的包：\n  from PyQt5.QtWidgets import QMessageBox               # calibre 4.x\n  from qt.core import QMessageBox                       # calibre 5+ / 9.x\n原生接口写法：\n  box = QMessageBox(self); box.setWindowTitle("确认")\n  box.setText("确定要删除吗？")\n  box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)\n  if box.exec_() == QMessageBox.Yes: ...'}])),
    signature=_([{'kind': 'en', 'text': 'dialog.confirm(title: str, message: str, ok_text: str = "OK", cancel_text: str = "Cancel") -> bool'}, {'kind': 'zh_cn', 'text': 'dialog.confirm(title: str, message: str, ok_text: str = "确定", cancel_text: str = "取消") -> bool'}]),
    params=[
        Param('title', 'str', _([{'kind': 'en', 'text': 'Window title.'}, {'kind': 'zh_cn', 'text': '窗口标题。'}])),
        Param('message', 'str', _([{'kind': 'en', 'text': 'Confirm the content.'}, {'kind': 'zh_cn', 'text': '确认内容。'}])),
        Param('ok_text', 'str', _([{'kind': 'en', 'text': "Text for the OK button, defaults to 'OK'."}, {'kind': 'zh_cn', 'text': '确定按钮文字，默认 "确定"。'}]), default=_([{'kind': 'en', 'text': 'OK'}, {'kind': 'zh_cn', 'text': '确定'}]), required=False),
        Param('cancel_text', 'str', _([{'kind': 'en', 'text': 'Cancel button text, default is "Cancel".'}, {'kind': 'zh_cn', 'text': '取消按钮文字，默认 "取消"。'}]), default=_([{'kind': 'en', 'text': 'Cancel'}, {'kind': 'zh_cn', 'text': '取消'}]), required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'User clicks "OK", returning True; clicks "Cancel" or closes the window, returning False.'}, {'kind': 'zh_cn', 'text': '用户点击「确定」返回 True；点击「取消」或关闭窗口返回 False。'}]),
    returns_type='bool',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when there is no running Qt application.'}, {'kind': 'zh_cn', 'text': '没有运行中的 Qt 应用时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'if dialog.confirm("Confirm deletion", "Are you sure you want to delete all unused CSS?", ok_text="Delete"):\n    polish.remove_unused_css()'}, {'kind': 'zh_cn', 'text': 'if dialog.confirm("确认删除", "确定要删除所有未使用的 CSS 吗？", ok_text="删除"):\n    polish.remove_unused_css()'}])),
    keywords=('确认', '确认框', '提问', 'confirm', 'messagebox', '对话框'),
)

def dialog_confirm(title, message, ok_text=_([{'kind': 'en', 'text': 'OK'}, {'kind': 'zh_cn', 'text': '确定'}]), cancel_text=_([{'kind': 'en', 'text': 'Cancel'}, {'kind': 'zh_cn', 'text': '取消'}])):
    from ..qt_compat import QMessageBox
    _ensure_app()
    box = QMessageBox(_parent())
    box.setWindowTitle(str(title))
    box.setText(str(message))
    box.setIcon(_enum(QMessageBox, 'Icon', 'Question'))
    ok_btn = box.addButton(str(ok_text or _([{'kind': 'en', 'text': 'OK'}, {'kind': 'zh_cn', 'text': '确定'}])), _enum(QMessageBox, 'ButtonRole', 'AcceptRole'))
    cancel_btn = box.addButton(str(cancel_text or _([{'kind': 'en', 'text': 'Cancel'}, {'kind': 'zh_cn', 'text': '取消'}])),
                               _enum(QMessageBox, 'ButtonRole', 'RejectRole'))
    box.setDefaultButton(ok_btn)
    box.setEscapeButton(cancel_btn)
    state = {'accepted': False}

    def _on_accepted():
        state['accepted'] = True

    box.accepted.connect(_on_accepted)
    _run(box)
    try:
        if state['accepted'] or box.clickedButton() is ok_btn:
            return True
    except Exception:
        pass
    return bool(state['accepted'])


@function(
    'dialog.message', _([{'kind': 'en', 'text': 'Message prompt box'}, {'kind': 'zh_cn', 'text': '消息提示框'}]),
    _([{'kind': 'en', 'text': 'Pop up a message box (information / warning / error) and wait for the user to click OK before returning.'}, {'kind': 'zh_cn', 'text': '弹出消息提示框（信息 / 警告 / 错误），等待用户点击确定后返回。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Use QMessageBox to display a notification message.\n  title    Window title\n  message  Message content\n  level    Icon level: "info" (default), "warning", "error", "question"\nRequired packages:\n  from PyQt5.QtWidgets import QMessageBox               # calibre 4.x\n  from qt.core import QMessageBox                       # calibre 5 / 9.x\nNative interface usage:\n  QMessageBox.information(self, "Notification", "Processing completed")'}, {'kind': 'zh_cn', 'text': '使用 QMessageBox 显示一条提示消息。\n  title    窗口标题\n  message  消息内容\n  level    图标级别："info"（默认）、"warning"、"error"、"question"\n需要的包：\n  from PyQt5.QtWidgets import QMessageBox               # calibre 4.x\n  from qt.core import QMessageBox                       # calibre 5+ / 9.x\n原生接口写法：\n  QMessageBox.information(self, "提示", "处理完成")'}])),
    signature='dialog.message(title: str, message: str, level: str = "info") -> None',
    params=[
        Param('title', 'str', _([{'kind': 'en', 'text': 'Window title.'}, {'kind': 'zh_cn', 'text': '窗口标题。'}])),
        Param('message', 'str', _([{'kind': 'en', 'text': 'Message content.'}, {'kind': 'zh_cn', 'text': '消息内容。'}])),
        Param('level', 'str', _([{'kind': 'en', 'text': 'Icon level: "info", "warning", "error", "question", default is "info".'}, {'kind': 'zh_cn', 'text': '图标级别："info"、"warning"、"error"、"question"，默认 "info"。'}]), default='info', required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'No return value (None).'}, {'kind': 'zh_cn', 'text': '无返回值（None）。'}]),
    returns_type='None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when there is no running Qt application.'}, {'kind': 'zh_cn', 'text': '没有运行中的 Qt 应用时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'dialog.message("Processing complete", "A total of 3 chapters were modified.", "info")\ndialog.message("Notice", "2 files could not be read.", "warning")'}, {'kind': 'zh_cn', 'text': 'dialog.message("处理完成", "共修改了 3 个章节。", "info")\ndialog.message("注意", "有 2 个文件无法读取。", "warning")'}])),
    keywords=('消息', '提示', '警告', '错误', 'message', 'messagebox', '对话框'),
)

def dialog_message(title, message, level='info'):
    from ..qt_compat import QMessageBox
    _ensure_app()
    box = QMessageBox(_parent())
    box.setWindowTitle(str(title))
    box.setText(str(message))
    level = str(level or 'info').lower()
    icon_name = {
        'info': 'Information',
        'warning': 'Warning',
        'warn': 'Warning',
        'error': 'Critical',
        'question': 'Question',
    }.get(level, 'Information')
    try:
        box.setIcon(_enum(QMessageBox, 'Icon', icon_name))
    except Exception:
        pass
    box.setStandardButtons(_enum(QMessageBox, 'StandardButton', 'Ok'))
    _run(box)
    return None


@function(
    'dialog.form', _([{'kind': 'en', 'text': 'Form dialog'}, {'kind': 'zh_cn', 'text': '表单对话框'}]),
    _([{'kind': 'en', 'text': 'Pop up a form window containing multiple fields (text, multi-line text, number, checkbox, dropdown, password), and return a dictionary of the filled values; return None if canceled.'}, {'kind': 'zh_cn', 'text': '弹出由多个字段组成的表单窗口（文本、多行文本、数字、勾选、下拉选择、密码），返回填写的字典；取消返回 None。'}]),
    details=(
        _([{'kind': 'en', 'text': 'fields is a list, each element is a dictionary describing a field:\n  name      The field key name (key in the returned dictionary, required)\n  label     The label displayed on the left (defaults to name)\n  type      Field type (default "text"):\n              "text"       Single-line text (QLineEdit)\n              "password"   Password input box (QLineEdit, content hidden)\n              "multiline"  Multi-line text (QPlainTextEdit)\n              "int"        Integer (QSpinBox)\n              "float"      Decimal (QDoubleSpinBox)\n              "bool"       Checkbox (QCheckBox)\n              "choice"     Dropdown selection (QComboBox)\n  default   Default value (optional)\n  choices   Option list when type="choice": ["A", "B"] or [("value", "display text"), ...]\n  min / max Value range when type="int"/"float" (optional)\n  decimals  Number of decimal places when type="float" (default 2)\n  rows      Approximate number of rows for type="multiline" text box (default 4)\n  required  Field must be filled/non-empty when True, otherwise the "OK" button cannot be clicked\n  help      Field hint (displayed as control tooltip)\n\nPackages to import (if you want to write a similar form in a script):\n  from PyQt5.QtWidgets import (QDialog, QFormLayout, QLineEdit, QPlainTextEdit,\n      QCheckBox, QComboBox, QSpinBox, QDoubleSpinBox, QDialogButtonBox)  # calibre 4.x\n  from qt.core import (QDialog, QFormLayout, QLineEdit, QPlainTextEdit,\n      QCheckBox, QComboBox, QSpinBox, QDoubleSpinBox, QDialogButtonBox)  # calibre 5 / 9.x'}, {'kind': 'zh_cn', 'text': 'fields 是一个列表，每个元素是一个字段描述字典：\n  name      字段键名（返回字典中的键，必填）\n  label     显示在左侧的标签（默认用 name）\n  type      字段类型（默认 "text"）：\n              "text"       单行文本（QLineEdit）\n              "password"   密码输入框（QLineEdit，内容隐藏）\n              "multiline"  多行文本（QPlainTextEdit）\n              "int"        整数（QSpinBox）\n              "float"      小数（QDoubleSpinBox）\n              "bool"       复选框（QCheckBox）\n              "choice"     下拉选择（QComboBox）\n  default   默认值（可选）\n  choices   type="choice" 时的选项列表：["A", "B"] 或 [("值", "显示文本"), ...]\n  min / max type="int"/"float" 时的取值范围（可选）\n  decimals  type="float" 时的小数位数（默认 2）\n  rows      type="multiline" 时文本框约略行数（默认 4）\n  required  True 时该项必须填写/非空，否则「确定」按钮不可点\n  help      字段提示（显示为控件的鼠标悬停提示）\n需要引入的包（脚本中若想自己写类似表单时需要）：\n  from PyQt5.QtWidgets import (QDialog, QFormLayout, QLineEdit, QPlainTextEdit,\n      QCheckBox, QComboBox, QSpinBox, QDoubleSpinBox, QDialogButtonBox)  # calibre 4.x\n  from qt.core import (QDialog, QFormLayout, QLineEdit, QPlainTextEdit,\n      QCheckBox, QComboBox, QSpinBox, QDoubleSpinBox, QDialogButtonBox)  # calibre 5+ / 9.x'}])),
    signature=_([{'kind': 'en', 'text': 'dialog.form(title: str, fields: list[dict], prompt: str = None, ok_text: str = "OK") -> dict | None'}, {'kind': 'zh_cn', 'text': 'dialog.form(title: str, fields: list[dict], prompt: str = None, ok_text: str = "确定") -> dict | None'}]),
    params=[
        Param('title', 'str', _([{'kind': 'en', 'text': 'Window title.'}, {'kind': 'zh_cn', 'text': '窗口标题。'}])),
        Param('fields', 'list[dict]', _([{'kind': 'en', 'text': 'List of field descriptions, each field contains keys name, label, type, default, choices, etc.'}, {'kind': 'zh_cn', 'text': '字段描述列表，每个字段含 name、label、type、default、choices 等键。'}])),
        Param('prompt', 'str', _([{'kind': 'en', 'text': 'Hint text below the title, default is none.'}, {'kind': 'zh_cn', 'text': '标题下方的提示文字，默认无。'}]), default=None, required=False),
        Param('ok_text', 'str', _([{'kind': 'en', 'text': "Text for the OK button, defaults to 'OK'."}, {'kind': 'zh_cn', 'text': '确定按钮文字，默认 "确定"。'}]), default=_([{'kind': 'en', 'text': 'OK'}, {'kind': 'zh_cn', 'text': '确定'}]), required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Dictionary, keys are the names of the fields, values are the content filled/selected by the user; returns None if canceled.'}, {'kind': 'zh_cn', 'text': '字典，键为各字段的 name，值为用户填写/选择的内容；取消时返回 None。'}]),
    returns_type='dict | None',
    raises=_([{'kind': 'en', 'text': 'Raise IdeError if fields are empty or missing name/type or unsupported. Raise IdeError if no running Qt application.'}, {'kind': 'zh_cn', 'text': 'fields 为空或缺少 name、type 不支持时抛出 IdeError。没有运行中的 Qt 应用时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'res = dialog.form("Insert New Chapter", [\n    {"name": "title", "label": "Chapter Title", "default": "New Chapter", "required": True},\n    {"name": "author", "label": "Author", "default": ""},\n    {"name": "content", "label": "Content", "type": "multiline", "rows": 6},\n    {"name": "level", "label": "Heading Level", "type": "choice",\n     "choices": [("h1", "Level 1 Heading"), ("h2", "Level 2 Heading")], "default": "h1"},\n    {"name": "append", "label": "Append to End of Book", "type": "bool", "default": True},\n    {"name": "count", "label": "Number of Repetitions", "type": "int", "default": 1, "min": 1, "max": 10},\n])\nif res is not None:\n    print(res["title"], res["append"], res["count"])'}, {'kind': 'zh_cn', 'text': 'res = dialog.form("插入新章节", [\n    {"name": "title", "label": "章节标题", "default": "新章节", "required": True},\n    {"name": "author", "label": "作者", "default": ""},\n    {"name": "content", "label": "正文内容", "type": "multiline", "rows": 6},\n    {"name": "level", "label": "标题级别", "type": "choice",\n     "choices": [("h1", "一级标题"), ("h2", "二级标题")], "default": "h1"},\n    {"name": "append", "label": "追加到书末", "type": "bool", "default": True},\n    {"name": "count", "label": "重复次数", "type": "int", "default": 1, "min": 1, "max": 10},\n])\nif res is not None:\n    print(res["title"], res["append"], res["count"])'}])),
    keywords=('表单', '多字段', '输入', 'form', 'dialog', '对话框'),
)

def dialog_form(title, fields, prompt=None, ok_text=_([{'kind': 'en', 'text': 'OK'}, {'kind': 'zh_cn', 'text': '确定'}])):
    from ..qt_compat import (
        QDialog, QVBoxLayout, QFormLayout, QLineEdit, QPlainTextEdit, QCheckBox,
        QComboBox, QSpinBox, QDoubleSpinBox, QWidget,
    )
    if not fields or not isinstance(fields, (list, tuple)):
        raise IdeError(_([{'kind': 'en', 'text': 'The fields of dialog.form need to be a non-empty list of field descriptions'}, {'kind': 'zh_cn', 'text': 'dialog.form 的 fields 需要是非空的字段描述列表'}]))
    _ensure_app()
    dlg = QDialog(_parent())
    dlg.setWindowTitle(str(title))
    dlg.setMinimumWidth(500)
    outer = QVBoxLayout(dlg)
    _prompt_label(dlg, outer, prompt)
    form = QFormLayout()
    outer.addLayout(form)
    editors = []   # (field, widget, getter)
    for i, raw in enumerate(fields):
        if not isinstance(raw, dict):
            raise IdeError(_([{'kind': 'en', 'text': 'Each field of dialog.form should be a dict'}, {'kind': 'zh_cn', 'text': 'dialog.form 的每个字段都应该是 dict'}]))
        name = str(raw.get('name') or ('field%d' % (i + 1)))
        ftype = str(raw.get('type') or 'text').lower()
        label = str(raw.get('label') if raw.get('label') is not None else name)
        default = raw.get('default')
        help_text = raw.get('help')
        if ftype in ('text', 'password'):
            w = QLineEdit(dlg)
            if default is not None:
                w.setText(str(default))
            if raw.get('placeholder'):
                w.setPlaceholderText(str(raw['placeholder']))
            if ftype == 'password':
                w.setEchoMode(_enum(QLineEdit, 'EchoMode', 'Password'))
            getter = lambda w=w: w.text()
        elif ftype == 'multiline':
            w = QPlainTextEdit(dlg)
            rows = max(1, int(raw.get('rows') or 4))
            w.setMinimumHeight(rows * 22)
            if default is not None:
                w.setPlainText(str(default))
            getter = lambda w=w: w.toPlainText()
        elif ftype == 'bool':
            w = QCheckBox('', dlg)
            w.setChecked(bool(default))
            getter = lambda w=w: bool(w.isChecked())
        elif ftype == 'int':
            w = QSpinBox(dlg)
            lo = -2147483647 if raw.get('min') is None else int(raw['min'])
            hi = 2147483647 if raw.get('max') is None else int(raw['max'])
            if hi < lo:
                lo, hi = hi, lo
            w.setRange(lo, hi)
            try:
                w.setValue(max(lo, min(hi, int(default if default is not None else 0))))
            except Exception:
                w.setValue(lo)
            getter = lambda w=w: int(w.value())
        elif ftype == 'float':
            w = QDoubleSpinBox(dlg)
            lo = -1e12 if raw.get('min') is None else float(raw['min'])
            hi = 1e12 if raw.get('max') is None else float(raw['max'])
            if hi < lo:
                lo, hi = hi, lo
            w.setDecimals(max(0, int(raw.get('decimals') if raw.get('decimals') is not None else 2)))
            w.setRange(lo, hi)
            try:
                w.setValue(max(lo, min(hi, float(default if default is not None else 0))))
            except Exception:
                w.setValue(lo)
            getter = lambda w=w: float(w.value())
        elif ftype == 'choice':
            w = QComboBox(dlg)
            for ch in (raw.get('choices') or []):
                if isinstance(ch, (list, tuple)) and len(ch) >= 2:
                    w.addItem(str(ch[1]), ch[0])
                else:
                    w.addItem(str(ch), ch)
            if default is not None:
                idx = w.findData(default)
                if idx < 0:
                    idx = w.findText(str(default))
                if idx >= 0:
                    w.setCurrentIndex(idx)
            def _get_choice(w=w):
                data = w.currentData()
                return data if data is not None else w.currentText()
            getter = _get_choice
        else:
            raise IdeError(_([{'kind': 'en', 'text': 'Unsupported field type: %s (available: text/password/multiline/int/float/bool/choice)'}, {'kind': 'zh_cn', 'text': 'dialog.form 不支持的字段类型：%s（可用 text/password/multiline/int/float/bool/choice）'}]) % ftype)
        if help_text:
            try:
                w.setToolTip(str(help_text))
            except Exception:
                pass
        if ftype == 'bool':
            form.addRow('', w)
            # 复选框没有左侧文字，把标签放在右侧显示
            w.setText(label)
        else:
            form.addRow(label + (' *' if raw.get('required') else ''), w)
        required = bool(raw.get('required'))
        editors.append((name, ftype, w, getter, required))
    box, ok_btn = _buttons(dlg, ok_text=ok_text or _([{'kind': 'en', 'text': 'OK'}, {'kind': 'zh_cn', 'text': '确定'}]))
    outer.addWidget(box)
    def _validate():
        valid = True
        for _name, ftype, w, getter, required in editors:
            if not required:
                continue
            if ftype in ('text', 'password', 'multiline'):
                if not str(getter()).strip():
                    valid = False
                    break
            elif ftype == 'choice':
                if w.currentIndex() < 0:
                    valid = False
                    break
        ok_btn.setEnabled(valid)
    if any(e[4] for e in editors):
        for _name, ftype, w, getter, required in editors:
            if not required:
                continue
            if ftype in ('text', 'password'):
                w.textChanged.connect(lambda _t: _validate())
            elif ftype == 'multiline':
                w.textChanged.connect(lambda: _validate())
            elif ftype == 'choice':
                try:
                    w.currentIndexChanged.connect(lambda _i: _validate())
                except Exception:
                    pass
        _validate()
    dlg.resize(560, min(720, 160 + 34 * len(editors)))
    # 把焦点放在第一个可编辑控件上
    for _name, ftype, w, getter, _req in editors:
        try:
            w.setFocus()
            break
        except Exception:
            continue
    if not _accepted(_run(dlg)):
        return None
    ans = {}
    for name, ftype, w, getter, required in editors:
        try:
            ans[name] = getter()
        except Exception:
            ans[name] = None
    return ans
