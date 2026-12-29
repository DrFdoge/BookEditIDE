#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
界面控件函数库（命名空间 ``ui``）。

用选择器定位 bookedit 主窗口里的控件（按钮、输入框、菜单动作、面板……），
并对它们执行点击、输入文本、发送按键等操作。选择器的语法与「审查元素」生成的
选择器一致，详见 :mod:`ide.selector`。

示例::

    ui.click('action:save-book')            # 点击工具栏上的「保存」
    ui.click('#button-ok')                  # 按 objectName 点击
    ui.set_text('#search-input', '关键词')  # 往输入框里写文字
    ui.send_key(None, 'Ctrl+F')             # 向当前窗口发送快捷键
"""

from __future__ import absolute_import, division, print_function, unicode_literals
from ..i18n import _

from .. import runtime, selector
from ..registry import Param, function, register_group
from ..runtime import IdeError, require_gui

register_group(
    'ui', _([{'kind': 'en', 'text': 'Interface controls'}, {'kind': 'zh_cn', 'text': '界面控件'}]),
    _([{'kind': 'en', 'text': 'Locate controls such as buttons, input fields, menu actions, etc., in bookedit using selectors, and perform actions like clicking, typing, and keystrokes.'}, {'kind': 'zh_cn', 'text': '用选择器定位 bookedit 的按钮、输入框、菜单动作等控件，并执行点击、输入、按键等操作。'}]))

_KEY_NOTE = (_([{'kind': 'en', 'text': 'Key sequence notation is consistent with Qt, e.g., "Ctrl+S", "F5", "Return", "Tab", "Escape", "Up", "Down", "Ctrl+Shift+F7".'}, {'kind': 'zh_cn', 'text': '按键序列写法与 Qt 一致，例如 "Ctrl+S"、"F5"、"Return"、"Tab"、"Escape"、"Up"、"Down"、"Ctrl+Shift+F7"。'}]))


@function(
    'ui.find', _([{'kind': 'en', 'text': 'Find control'}, {'kind': 'zh_cn', 'text': '查找控件'}]),
    _([{'kind': 'en', 'text': 'Find control by selector, return details of the first matching control (dictionary).'}, {'kind': 'zh_cn', 'text': '按选择器查找控件，返回第一个匹配控件的详细信息（字典）。'}]),
    details=(
        _([{'kind': 'en', 'text': "Selector syntax:\n  action:save-book          Find by QAction's sid (menu/toolbar action)\n  action:保存               Find by action display text\n  #objectName               Find exactly by objectName\n  .QPushButton              Find by widget class name (including subclasses)\n  QLineEdit[placeholder=搜索]  Find by class name and attribute\n  text:保存                 Find by displayed text of button/label\n  kind:button               Find by category (button/input/check/list/menu/action/other)\nReturn None if not found."}, {'kind': 'zh_cn', 'text': '选择器语法：\n  action:save-book          按 QAction 的 sid 查找（菜单/工具栏动作）\n  action:保存               按动作显示文本查找\n  #objectName               按 objectName 精确查找\n  .QPushButton              按控件类名查找（含子类）\n  QLineEdit[placeholder=搜索]  按类名 + 属性查找\n  text:保存                 按按钮/标签的显示文本查找\n  kind:button               按类别查找（button/input/check/list/menu/action/other）\n找不到时返回 None。'}])),
    signature='ui.find(selector: str) -> dict | None',
    params=[Param('selector', 'str', _([{'kind': 'en', 'text': 'Selector string.'}, {'kind': 'zh_cn', 'text': '选择器字符串。'}]))],
    returns=_([{'kind': 'en', 'text': 'Control information dictionary (class, objectName, text, tooltip, selector, geometry, etc.); returns None if not found.'}, {'kind': 'zh_cn', 'text': '控件信息字典（class、objectName、text、tooltip、selector、geometry 等），找不到返回 None。'}]),
    returns_type='dict | None',
    example='info = ui.find("action:save-book")\nprint(info["text"], info["selector"])',
    keywords=('查找', '控件', 'find', '选择器', 'selector'),
)

def ui_find(selector_):
    obj = selector.find(selector_)
    if obj is None:
        return None
    return selector.describe(obj)


@function(
    'ui.find_all', _([{'kind': 'en', 'text': 'Find all matching controls'}, {'kind': 'zh_cn', 'text': '查找所有匹配控件'}]),
    _([{'kind': 'en', 'text': 'Return a list of details for all controls matching the selector.'}, {'kind': 'zh_cn', 'text': '按选择器返回所有匹配控件的详细信息列表。'}]),
    details=_([{'kind': 'en', 'text': 'Uses the same selector syntax as ui.find but returns all matching controls; Suitable for batch check buttons/input boxes and similar controls.'}, {'kind': 'zh_cn', 'text': '与 ui.find 使用相同的选择器语法，但返回所有匹配控件；适合批量检查按钮/输入框等同类控件。'}]),
    signature='ui.find_all(selector: str) -> list[dict]',
    params=[Param('selector', 'str', _([{'kind': 'en', 'text': 'Selector string.'}, {'kind': 'zh_cn', 'text': '选择器字符串。'}]))],
    returns=_([{'kind': 'en', 'text': 'A list of control information dictionaries (may be empty).'}, {'kind': 'zh_cn', 'text': '控件信息字典列表（可能为空）。'}]),
    returns_type='list[dict]',
    example='for w in ui.find_all(".QLineEdit"):\n    print(w["objectName"], w["placeholder"])',
    keywords=('查找', '全部', 'find_all'),
)

def ui_find_all(selector_):
    return [selector.describe(o) for o in selector.find_all(selector_)]


@function(
    'ui.click', _([{'kind': 'en', 'text': 'Click the button (or trigger the action)'}, {'kind': 'zh_cn', 'text': '点击按钮（或触发动作）'}]),
    _([{'kind': 'en', 'text': 'Locate a button using a selector and click it; if it matches a QAction, trigger that action.'}, {'kind': 'zh_cn', 'text': '用选择器定位按钮并点击它；若匹配到的是 QAction 则触发该动作。'}]),
    details=(
        _([{'kind': 'en', 'text': 'These are the most commonly used interface operation functions. For example:\n  ui.click("action:save-book")   # Trigger the "Save" action\n  ui.click("text:OK")           # Click the button with the text "OK"\n  ui.click("#open-button")       # Click by objectName\nIf the control is disabled, an error will be thrown and the current state will be indicated.'}, {'kind': 'zh_cn', 'text': '这是最常用的界面操作函数。例如：\n  ui.click("action:save-book")   # 触发「保存」动作\n  ui.click("text:确定")           # 点击文本为「确定」的按钮\n  ui.click("#open-button")       # 按 objectName 点击\n如果控件被禁用，会抛出错误并提示当前状态。'}])),
    signature='ui.click(selector: str) -> str',
    params=[Param('selector', 'str', _([{'kind': 'en', 'text': 'Selector of the target control or action.'}, {'kind': 'zh_cn', 'text': '目标控件或动作的选择器。'}]))],
    returns=_([{'kind': 'en', 'text': 'Explanation of operation results.'}, {'kind': 'zh_cn', 'text': '操作结果说明。'}]),
    returns_type='str',
    example='ui.click("action:save-book")',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when the control cannot be found, is disabled, or is not clickable.'}, {'kind': 'zh_cn', 'text': '找不到控件、控件被禁用、或控件不可点击时抛出 IdeError。'}]),
    keywords=('点击', '按钮', 'click', '触发', '动作'),
)

def ui_click(selector_):
    obj = selector.find(selector_, required=True)
    return selector.perform(obj, 'click')


@function(
    'ui.set_text', _([{'kind': 'en', 'text': 'Set input box text'}, {'kind': 'zh_cn', 'text': '设置输入框文本'}]),
    _([{'kind': 'en', 'text': 'Write text into input controls (QLineEdit / QTextEdit / QPlainTextEdit / QComboBox, etc.).'}, {'kind': 'zh_cn', 'text': '把文本写入输入控件（QLineEdit / QTextEdit / QPlainTextEdit / QComboBox 等）。'}]),
    details=(
        _([{'kind': 'en', 'text': "Unlike analog keyboard input, this function directly calls the control's setText/setPlainText, which is fast and unaffected by focus control; It is suitable for filling in search boxes, renaming dialogs, and similar tasks. For QComboBox, existing entries are selected first by text."}, {'kind': 'zh_cn', 'text': '与模拟键盘输入不同，本函数直接调用控件的 setText/setPlainText，速度快且不受焦点影响；适合填写搜索框、重命名对话框等。对于 QComboBox，会优先按文本选择已有条目。'}])),
    signature='ui.set_text(selector: str, text: str) -> str',
    params=[
        Param('selector', 'str', _([{'kind': 'en', 'text': 'Selector of the input control.'}, {'kind': 'zh_cn', 'text': '输入控件的选择器。'}])),
        Param('text', 'str', _([{'kind': 'en', 'text': 'Text to write.'}, {'kind': 'zh_cn', 'text': '要写入的文本。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'Explanation of operation results.'}, {'kind': 'zh_cn', 'text': '操作结果说明。'}]),
    returns_type='str',
    example=_([{'kind': 'en', 'text': 'ui.set_text("#search-input", "Chapter Title")'}, {'kind': 'zh_cn', 'text': 'ui.set_text("#search-input", "章节标题")'}]),
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when the control cannot be found, is disabled, or is not a text input control.'}, {'kind': 'zh_cn', 'text': '找不到控件、控件被禁用、或控件不是文本输入控件时抛出 IdeError。'}]),
    keywords=('输入', '文本框', 'set_text', 'lineedit'),
)

def ui_set_text(selector_, text):
    obj = selector.find(selector_, required=True)
    return selector.perform(obj, 'set_text', text)


@function(
    'ui.type_text', _([{'kind': 'en', 'text': 'Simulate keyboard input text'}, {'kind': 'zh_cn', 'text': '模拟键盘输入文本'}]),
    _([{'kind': 'en', 'text': 'Type text into input controls character by character like a user (the control will first receive focus).'}, {'kind': 'zh_cn', 'text': '像用户打字一样向输入控件逐字键入文本（会先让控件获得焦点）。'}]),
    details=(
        _([{'kind': 'en', 'text': "Use Qt's QTest.keyClicks to simulate real keyboard events, suitable for scenarios that require triggering input box signals (such as real-time search or autocomplete). If you only need to assign a value, please use ui.set_text."}, {'kind': 'zh_cn', 'text': '使用 Qt 的 QTest.keyClicks 模拟真实键盘事件，适合需要触发输入框信号（如实时搜索、自动补全）的场景。若只需赋值，请用 ui.set_text。'}])),
    signature='ui.type_text(selector: str, text: str) -> str',
    params=[
        Param('selector', 'str', _([{'kind': 'en', 'text': 'Selector of the input control.'}, {'kind': 'zh_cn', 'text': '输入控件的选择器。'}])),
        Param('text', 'str', _([{'kind': 'en', 'text': 'Text to type.'}, {'kind': 'zh_cn', 'text': '要键入的文本。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'Explanation of operation results.'}, {'kind': 'zh_cn', 'text': '操作结果说明。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when the matching control cannot be found (or is unavailable).'}, {'kind': 'zh_cn', 'text': '找不到匹配的控件（或控件不可用时）抛出 IdeError。'}]),
    example='ui.type_text("#search-input", "abc")',
    keywords=('键入', '模拟输入', 'type_text', '键盘'),
)

def ui_type_text(selector_, text):
    obj = selector.find(selector_, required=True)
    return selector.perform(obj, 'type_text', text)


@function(
    'ui.send_key', _([{'kind': 'en', 'text': 'Send keystroke'}, {'kind': 'zh_cn', 'text': '发送按键'}]),
    _([{'kind': 'en', 'text': 'Send a key/shortcut once to the specified control (or current window).'}, {'kind': 'zh_cn', 'text': '向指定控件（或当前窗口）发送一次按键/快捷键。'}]),
    details=(
        _([{'kind': 'en', 'text': 'First let the target control gain focus, and then send a key event. When selector passes None, it sends to the bookedit main window (suitable for triggering global shortcuts).\n'}, {'kind': 'zh_cn', 'text': '先让目标控件获得焦点，然后发送按键事件。selector 传 None 时向bookedit 主窗口发送（适合触发全局快捷键）。\n'}])
        + _KEY_NOTE),
    signature='ui.send_key(selector: str | None, keys: str) -> str',
    params=[
        Param('selector', 'str', _([{'kind': 'en', 'text': 'Selector of the target control; passing None represents the main window.'}, {'kind': 'zh_cn', 'text': '目标控件的选择器；传 None 表示主窗口。'}]), default=None, required=False),
        Param('keys', 'str', _([{'kind': 'en', 'text': 'Key sequences, such as "Ctrl+S", "F5", "Return".'}, {'kind': 'zh_cn', 'text': '按键序列，如 "Ctrl+S"、"F5"、"Return"。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'Explanation of operation results.'}, {'kind': 'zh_cn', 'text': '操作结果说明。'}]),
    returns_type='str',
    example=_([{'kind': 'en', 'text': 'ui.send_key(None, "Ctrl+S")      # Trigger the save shortcut\nui.send_key("#search-input", "Return")  # Press Enter in the search box'}, {'kind': 'zh_cn', 'text': 'ui.send_key(None, "Ctrl+S")      # 触发保存快捷键\nui.send_key("#search-input", "Return")  # 在搜索框里按回车'}]),
    raises=_([{'kind': 'en', 'text': 'Raise IdeError when key sequence is unrecognized.'}, {'kind': 'zh_cn', 'text': '按键序列无法识别时抛出 IdeError。'}]),
    keywords=('按键', '快捷键', 'send_key', 'key', '键盘'),
)

def ui_send_key(selector_, keys):
    obj = selector.find(selector_, required=True) if selector_ else None
    if obj is None:
        obj = runtime.require_gui()
    return selector.perform(obj, 'send_key', keys)


@function(
    'ui.set_checked', _([{'kind': 'en', 'text': 'Set checked state'}, {'kind': 'zh_cn', 'text': '设置勾选状态'}]),
    _([{'kind': 'en', 'text': 'Set the checked state of a checkbox / radio button / checkable button.'}, {'kind': 'zh_cn', 'text': '设置复选框 / 单选按钮 / 可勾选按钮的勾选状态。'}]),
    details=_([{'kind': 'en', 'text': 'Call the set_checked action of selector.perform, applicable to QCheckBox, QRadioButton, and checkable buttons; throws IdeError if the control does not exist or is not checkable.'}, {'kind': 'zh_cn', 'text': '调用 selector.perform 的 set_checked 动作，适用于 QCheckBox、QRadioButton 与可勾选按钮；控件不存在或不可勾选时抛出 IdeError。'}]),
    signature='ui.set_checked(selector: str, checked: bool) -> str',
    params=[
        Param('selector', 'str', _([{'kind': 'en', 'text': 'Selectable control selector.'}, {'kind': 'zh_cn', 'text': '可勾选控件的选择器。'}])),
        Param('checked', 'bool', _([{'kind': 'en', 'text': 'Check True, uncheck False.'}, {'kind': 'zh_cn', 'text': 'True 勾选，False 取消勾选。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'Explanation of operation results.'}, {'kind': 'zh_cn', 'text': '操作结果说明。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when the matching control cannot be found (or is unavailable).'}, {'kind': 'zh_cn', 'text': '找不到匹配的控件（或控件不可用时）抛出 IdeError。'}]),
    example='ui.set_checked("#auto-reload-preview", True)',
    keywords=('勾选', '复选框', 'checkbox', 'set_checked'),
)

def ui_set_checked(selector_, checked):
    obj = selector.find(selector_, required=True)
    return selector.perform(obj, 'set_checked', checked)


@function(
    'ui.focus', _([{'kind': 'en', 'text': 'Give focus to the widget'}, {'kind': 'zh_cn', 'text': '让控件获得焦点'}]),
    _([{'kind': 'en', 'text': 'Give keyboard focus to the specified control.'}, {'kind': 'zh_cn', 'text': '把键盘焦点交给指定控件。'}]),
    details=_([{'kind': 'en', 'text': 'Locate a control with a selector and call the focus action to give it keyboard input focus.'}, {'kind': 'zh_cn', 'text': '通过选择器定位控件并调用 focus 动作，使其获得键盘输入焦点。'}]),
    signature='ui.focus(selector: str) -> str',
    params=[Param('selector', 'str', _([{'kind': 'en', 'text': 'Selector of the target control.'}, {'kind': 'zh_cn', 'text': '目标控件的选择器。'}]))],
    returns=_([{'kind': 'en', 'text': 'Explanation of operation results.'}, {'kind': 'zh_cn', 'text': '操作结果说明。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when the matching control cannot be found (or is unavailable).'}, {'kind': 'zh_cn', 'text': '找不到匹配的控件（或控件不可用时）抛出 IdeError。'}]),
    example='ui.focus("#search-input")',
    keywords=('焦点', 'focus'),
)

def ui_focus(selector_):
    obj = selector.find(selector_, required=True)
    return selector.perform(obj, 'focus')


@function(
    'ui.trigger', _([{'kind': 'en', 'text': 'Trigger action'}, {'kind': 'zh_cn', 'text': '触发动作'}]),
    _([{'kind': 'en', 'text': 'Trigger a QAction (menu item/toolbar action), equivalent to clicking it.'}, {'kind': 'zh_cn', 'text': '触发一个 QAction（菜单项/工具栏动作），相当于点击它。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Difference from ui.click: ui.trigger only accepts QAction (matching by sid or text), not regular controls.'}, {'kind': 'zh_cn', 'text': '与 ui.click 的区别：ui.trigger 只接受 QAction（按 sid 或文本匹配），不匹配普通控件。'}])),
    signature='ui.trigger(sid: str) -> str',
    params=[Param('sid', 'str', _([{'kind': 'en', 'text': 'The action\'s sid (e.g., "save-book") or display text (e.g., "Save").'}, {'kind': 'zh_cn', 'text': '动作的 sid（如 "save-book"）或显示文本（如 "保存"）。'}]))],
    returns=_([{'kind': 'en', 'text': 'Explanation of operation results.'}, {'kind': 'zh_cn', 'text': '操作结果说明。'}]),
    returns_type='str',
    example='ui.trigger("save-book")',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the action does not exist or is disabled.'}, {'kind': 'zh_cn', 'text': '动作不存在或被禁用时抛出 IdeError。'}]),
    keywords=('动作', 'trigger', '菜单'),
)

def ui_trigger(sid):
    obj = selector.find('action:' + str(sid), required=True)
    if not selector._is_action(obj):
        raise IdeError(_([{'kind': 'en', 'text': 'ui.trigger requires a QAction, but %s matched %s (can alternatively use ui.click)'}, {'kind': 'zh_cn', 'text': 'ui.trigger 需要一个 QAction，但 %s 匹配到的是 %s（可改用 ui.click）'}]) % (sid, type(obj).__name__))
    return selector.perform(obj, 'trigger')


@function(
    'ui.buttons', _([{'kind': 'en', 'text': 'List Buttons'}, {'kind': 'zh_cn', 'text': '列出按钮'}]),
    _([{'kind': 'en', 'text': 'List all buttons in the current interface (QPushButton / QToolButton, etc.) and their text and selectors.'}, {'kind': 'zh_cn', 'text': '列出当前界面中所有按钮（QPushButton / QToolButton 等）及其文本与选择器。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Useful for "probing" when the selector is unknown: prints all buttons\' selectors and text, then decide which to click. The return value can be directly passed to ui.click.'}, {'kind': 'zh_cn', 'text': '适合在不知道选择器时先「探路」：打印出所有按钮的 selector 与文本，再决定点击哪个。返回值可直接传给 ui.click。'}])),
    signature='ui.buttons(visible_only: bool = True) -> list[dict]',
    params=[Param('visible_only', 'bool', _([{'kind': 'en', 'text': 'Whether to list only currently visible buttons, default True.'}, {'kind': 'zh_cn', 'text': '是否只列出当前可见的按钮，默认 True。'}]), default=True, required=False)],
    returns=_([{'kind': 'en', 'text': 'List, each item contains selector, text, objectName, class, enabled, tooltip.'}, {'kind': 'zh_cn', 'text': '列表，每项含 selector、text、objectName、class、enabled、tooltip。'}]),
    returns_type='list[dict]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。'}]),
    example='for w in ui.buttons():\n    print(w["selector"], "=>", w["text"])',
    keywords=('按钮', 'buttons', '列表', '列举'),
)

def ui_buttons(visible_only=True):
    q = selector._qwidgets()
    gui = require_gui()
    ans = []
    from ..qt_compat import QWidget
    for w in [gui] + gui.findChildren(QWidget):
        if not isinstance(w, q['QAbstractButton']):
            continue
        if visible_only and not selector.is_visible(w):
            continue
        d = selector.describe(w)
        ans.append(d)
    return ans


@function(
    'ui.inputs', _([{'kind': 'en', 'text': 'List input controls'}, {'kind': 'zh_cn', 'text': '列出输入控件'}]),
    _([{'kind': 'en', 'text': 'List all text input controls in the current interface and their selectors.'}, {'kind': 'zh_cn', 'text': '列出当前界面中所有文本输入控件及其选择器。'}]),
    details=_([{'kind': 'en', 'text': 'Traverse the interface control tree, filter for editable input controls such as QLineEdit / QTextEdit / QPlainTextEdit / QComboBox, and return a description list; by default, only visible controls are listed.'}, {'kind': 'zh_cn', 'text': '遍历界面控件树，筛选 QLineEdit / QTextEdit / QPlainTextEdit / QComboBox 等可编辑输入控件并返回描述列表，默认只列可见控件。'}]),
    signature='ui.inputs(visible_only: bool = True) -> list[dict]',
    params=[Param('visible_only', 'bool', _([{'kind': 'en', 'text': 'Whether to list only currently visible input controls, default True.'}, {'kind': 'zh_cn', 'text': '是否只列出当前可见的输入控件，默认 True。'}]), default=True, required=False)],
    returns=_([{'kind': 'en', 'text': 'List, each item contains selector, class, objectName, value, placeholder, enabled.'}, {'kind': 'zh_cn', 'text': '列表，每项含 selector、class、objectName、value、placeholder、enabled。'}]),
    returns_type='list[dict]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。'}]),
    example='for w in ui.inputs():\n    print(w["selector"], "=>", w["placeholder"])',
    keywords=('输入框', 'inputs', '列表', '列举'),
)

def ui_inputs(visible_only=True):
    q = selector._qwidgets()
    gui = require_gui()
    ans = []
    from ..qt_compat import QWidget
    for w in [gui] + gui.findChildren(QWidget):
        if not any(isinstance(w, q[c]) for c in selector.EDITABLE_INPUT_CLASSES):
            continue
        if visible_only and not selector.is_visible(w):
            continue
        ans.append(selector.describe(w))
    return ans


@function(
    'ui.actions', _([{'kind': 'en', 'text': 'List Actions (Menu/Toolbar Commands)'}, {'kind': 'zh_cn', 'text': '列出动作（菜单/工具栏命令）'}]),
    _([{'kind': 'en', 'text': 'List all QAction actions in bookedit and their sid and text.'}, {'kind': 'zh_cn', 'text': '列出 bookedit 中所有 QAction 动作及其 sid 与文本。'}]),
    details=(
        _([{'kind': 'en', 'text': 'bookedit Each menu item and toolbar button has a QAction behind it and a unique sid (e.g., save-book, check-book, edit-toc). You can use this function to view all sids, then trigger them using ui.trigger("save-book") or ui.click("action:save-book").'}, {'kind': 'zh_cn', 'text': 'bookedit 的每个菜单项、工具栏按钮背后都是一个 QAction，并有一个唯一的 sid（如 save-book、check-book、edit-toc）。用本函数可以查看全部 sid，然后用 ui.trigger("save-book") 或 ui.click("action:save-book") 触发。'}])),
    signature='ui.actions(keyword: str = None) -> list[dict]',
    params=[Param('keyword', 'str', _([{'kind': 'en', 'text': 'Optional keyword filtering (match sid or text).'}, {'kind': 'zh_cn', 'text': '可选的关键词过滤（匹配 sid 或文本）。'}]), default=None, required=False)],
    returns=_([{'kind': 'en', 'text': 'List, each item contains sid, text, enabled, selector.'}, {'kind': 'zh_cn', 'text': '列表，每项含 sid、text、enabled、selector。'}]),
    returns_type='list[dict]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。'}]),
    example='for a in ui.actions("toc"):\n    print(a["sid"], a["text"])',
    keywords=('动作', 'actions', '菜单', 'sid', '列表'),
)

def ui_actions(keyword=None):
    gui = require_gui()
    ans = []
    for ac in selector._iter_actions(gui):
        meta = selector.action_meta(ac) or {}
        sid = meta.get('sid') or ''
        text = meta.get('text') or ''
        if not sid and not text:
            continue
        if keyword and keyword.lower() not in (sid + ' ' + text).lower():
            continue
        ans.append({
            'sid': sid,
            'text': text,
            'enabled': selector.is_enabled(ac),
            'selector': ('action:' + sid) if sid else ('action:' + text),
        })
    return ans


@function(
    'ui.status', _([{'kind': 'en', 'text': 'Display a message in the status bar.'}, {'kind': 'zh_cn', 'text': '在状态栏显示消息'}]),
    _([{'kind': 'en', 'text': 'Display a hint message in the bottom status bar of bookedit.'}, {'kind': 'zh_cn', 'text': '在 bookedit 底部状态栏显示一条提示消息。'}]),
    details=_([{'kind': 'en', 'text': "Call the main window's show_status_message() to display a message in the bottom status bar, with timeout as the number of seconds to display (default 5)."}, {'kind': 'zh_cn', 'text': '调用主窗口的 show_status_message() 在底部状态栏显示消息，timeout 为显示秒数（默认 5）。'}]),
    signature='ui.status(message: str, timeout: float = 5) -> None',
    returns=_([{'kind': 'en', 'text': 'No return value (None).'}, {'kind': 'zh_cn', 'text': '无返回值（None）。'}]),
    returns_type='None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。'}]),
    params=[
        Param('message', 'str', _([{'kind': 'en', 'text': 'The message text to be displayed.'}, {'kind': 'zh_cn', 'text': '要显示的消息文本。'}])),
        Param('timeout', 'float', _([{'kind': 'en', 'text': 'Display seconds, default 5 seconds.'}, {'kind': 'zh_cn', 'text': '显示秒数，默认 5 秒。'}]), default=5, required=False),
    ],
    example=_([{'kind': 'en', 'text': 'ui.status("Script execution completed")'}, {'kind': 'zh_cn', 'text': 'ui.status("脚本执行完毕")'}]),
    keywords=('状态栏', '消息', 'status'),
)

def ui_status(message, timeout=5):
    gui = require_gui()
    try:
        gui.show_status_message(str(message), float(timeout))
    except Exception:
        pass


@function(
    'ui.dialogs', _([{'kind': 'en', 'text': 'List Current Dialog'}, {'kind': 'zh_cn', 'text': '列出当前对话框'}]),
    _([{'kind': 'en', 'text': 'List all visible top-level windows in the current interface (including message boxes, settings dialogs, etc.).'}, {'kind': 'zh_cn', 'text': '列出当前界面中所有可见的顶层窗口（包括消息框、设置对话框等）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Check if a certain dialog has popped up or get its title. If a certain operation triggers a blocking dialog, the script will stop at the dialog waiting for user action; to allow the script to handle it automatically, you can call this function via timer/thread first—but it is more recommended to arrange it using ui.send_key / ui.click before the dialog pops up.'}, {'kind': 'zh_cn', 'text': '用于确认某个对话框是否已经弹出，或获取它的标题。如果某个操作弹出了阻塞式对话框，脚本会停在对话框处等待用户操作；若要让脚本自动处理它，可以先通过定时/线程方式调用本函数——但更推荐用 ui.send_key / ui.click 在对话框弹出前就安排好。'}])),
    signature='ui.dialogs() -> list[dict]',
    returns=_([{'kind': 'en', 'text': 'List, each item contains class, title, selector, enabled, geometry.'}, {'kind': 'zh_cn', 'text': '列表，每项含 class、title、selector、enabled、geometry。'}]),
    returns_type='list[dict]',
    example='for w in ui.dialogs():\n    print(w["title"], w["class"])',
    keywords=('对话框', '窗口', 'dialogs'),
)

def ui_dialogs():
    return [selector.window_summary(w) for w in selector.visible_windows()]


@function(
    'ui.process_events', _([{'kind': 'en', 'text': 'Process the pending UI events'}, {'kind': 'zh_cn', 'text': '处理待处理的界面事件'}]),
    _([{'kind': 'en', 'text': 'Immediately process the Qt event queue, making the recently triggered interface actions (such as clicks) take effect.'}, {'kind': 'zh_cn', 'text': '立即处理 Qt 事件队列，让刚触发的界面操作（如点击）生效。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Some UI operations are asynchronous (for example, a dialog appears after a click). In the script, you can call ui.process_events() or app.sleep(0.2) to allow the UI event to be processed.'}, {'kind': 'zh_cn', 'text': '某些界面操作是异步的（例如点击后才会弹出对话框）。在脚本里可以调用 ui.process_events() 或 app.sleep(0.2) 让界面事件得到处理。'}])),
    signature='ui.process_events() -> None',
    returns=_([{'kind': 'en', 'text': 'No return value (None).'}, {'kind': 'zh_cn', 'text': '无返回值（None）。'}]),
    returns_type='None',
    example='ui.click("action:check-book")\nui.process_events()',
    keywords=('事件', '刷新', 'process_events'),
)

def ui_process_events():
    from ..qt_compat import QApplication
    QApplication.processEvents()
