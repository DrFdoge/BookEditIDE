#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
元素审查器函数库（命名空间 ``inspect``）。

让脚本可以进入「元素审查」模式拾取 bookedit 的控件，并对拾取到的控件执行
动作；也可以在已知选择器时直接执行动作（等价于 :mod:`ide.functions.ui`）。

拾取是阻塞式的：调用 :func:`inspect.pick` 后会等待用户在 bookedit 界面上点击
一个控件（或按 Esc 取消）才返回。因此该函数适合在 IDE 中交互式运行；
不建议在批量脚本中调用。
"""

from __future__ import absolute_import, division, print_function, unicode_literals
from ..i18n import _

from .. import inspector, selector
from ..registry import Param, function, register_group
from ..runtime import IdeError, require_gui

register_group(
    'inspect', _([{'kind': 'en', 'text': 'Element inspection'}, {'kind': 'zh_cn', 'text': '元素审查'}]),
    _([{'kind': 'en', 'text': 'Pick buttons/input boxes/menus like in browser developer tools bookedit and perform actions such as clicking, entering text, sending keys, etc.'}, {'kind': 'zh_cn', 'text': '像浏览器开发者工具那样拾取 bookedit 的按钮/输入框/菜单动作，并执行点击、输入文本、发送按键等动作。'}]))


@function(
    'inspect.pick', _([{'kind': 'en', 'text': 'Pick control (element inspection)'}, {'kind': 'zh_cn', 'text': '拾取控件（元素审查）'}]),
    _([{'kind': 'en', 'text': 'Enter element inspection mode: hover the mouse over a control on the bookedit interface to highlight it, click to select the control.'}, {'kind': 'zh_cn', 'text': '进入元素审查模式：鼠标在 bookedit 界面上的控件悬停时高亮，单击即选中该控件。'}]),
    details=(
        _([{'kind': 'en', 'text': 'After calling, the cursor tool will enter pick-up mode:\n  - When the mouse moves over a button/input box/menu action, the control will be highlighted with a box;\n  - Click the left button to select it (this will not trigger its original click action);\n  - Press Esc or right-click to cancel.\nReturns a dictionary describing the control (including recommended selector, list of candidate selectors, class name, text, etc.), and returns None if canceled. This selector can be directly passed to functions like ui.click / inspect.click.\nNote: This function will block the script until you select a control or cancel.'}, {'kind': 'zh_cn', 'text': '调用后光标工具会进入拾取状态：\n  - 鼠标移动到某个按钮/输入框/菜单动作上时，该控件会被高亮框标出；\n  - 单击左键选中它（不会触发它原本的点击动作）；\n  - 按 Esc 或单击右键取消。\n返回该控件的描述字典（包含推荐选择器 selector、候选选择器列表、类名、文本等），取消时返回 None。这个选择器可以直接传给 ui.click / inspect.click 等函数。\n注意：本函数会阻塞脚本直到你选中控件或取消。'}])),
    signature='inspect.pick() -> dict | None',
    returns=_([{'kind': 'en', 'text': 'Control description dictionary; returns None if the user cancels. The "selector" key in the dictionary is the recommended selector.'}, {'kind': 'zh_cn', 'text': '控件描述字典；用户取消时返回 None。字典中的 "selector" 键即推荐选择器。'}]),
    returns_type='dict | None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'el = inspect.pick()\nif el:\n    print("Selected control:", el["class"], el["text"])\n    inspect.click(el["selector"])'}, {'kind': 'zh_cn', 'text': 'el = inspect.pick()\nif el:\n    print("选中的控件:", el["class"], el["text"])\n    inspect.click(el["selector"])'}]),
    keywords=('审查', '拾取', '元素', 'pick', 'inspect', '选择器'),
)

def inspect_pick():
    require_gui()
    result = {'done': False, 'value': None}

    def on_finish(desc):
        result['value'] = desc
        result['done'] = True

    picker = inspector.get_picker()
    picker.start(on_finish=on_finish)
    # 阻塞式等待：处理 Qt 事件直到用户选中或取消
    from ..qt_compat import QApplication
    import time as _time
    app = QApplication.instance()
    deadline = _time.time() + 300   # 最多等待 5 分钟，防止脚本永远挂起
    while not result['done'] and _time.time() < deadline:
        if app is not None:
            app.processEvents()
        _time.sleep(0.02)
    if not result['done']:
        picker.cancel()
        return None
    return result['value']


@function(
    'inspect.click', _([{'kind': 'en', 'text': 'Click the control'}, {'kind': 'zh_cn', 'text': '点击控件'}]),
    _([{'kind': 'en', 'text': 'Click the button located by the selector; if a QAction is matched, trigger that action.'}, {'kind': 'zh_cn', 'text': '点击选择器定位到的按钮；若匹配到 QAction 则触发该动作。'}]),
    details=_([{'kind': 'en', 'text': 'Same as ui.click, but categorized under the "Element Review" group, making it easier to execute actions immediately after review.'}, {'kind': 'zh_cn', 'text': '与 ui.click 相同，但归类在「元素审查」分组下，便于审查后紧跟着执行动作。'}]),
    signature='inspect.click(selector: str) -> str',
    params=[Param('selector', 'str', _([{'kind': 'en', 'text': 'The selector of the control (can be obtained from the return value of inspect.pick).'}, {'kind': 'zh_cn', 'text': '控件的选择器（可由 inspect.pick 的返回值获得）。'}]))],
    returns=_([{'kind': 'en', 'text': 'Explanation of operation results.'}, {'kind': 'zh_cn', 'text': '操作结果说明。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when the matching control cannot be found (or is unavailable).'}, {'kind': 'zh_cn', 'text': '找不到匹配的控件（或控件不可用时）抛出 IdeError。'}]),
    example='inspect.click("action:save-book")',
    keywords=('点击', 'click', '审查'),
)

def inspect_click(selector_):
    obj = selector.find(selector_, required=True)
    return selector.perform(obj, 'click')


@function(
    'inspect.trigger', _([{'kind': 'en', 'text': 'Trigger action'}, {'kind': 'zh_cn', 'text': '触发动作'}]),
    _([{'kind': 'en', 'text': 'Trigger the QAction (menu item/toolbar command) located by the selector.'}, {'kind': 'zh_cn', 'text': '触发选择器定位到的 QAction（菜单项/工具栏命令）。'}]),
    details=_([{'kind': 'en', 'text': 'Only selectors that can be parsed as QAction are accepted (such as action:save-book or action:保存), and their trigger is called; if a regular widget is matched, an IdeError will be thrown, and inspect.click should be used instead.'}, {'kind': 'zh_cn', 'text': '只接受能解析为 QAction 的选择器（如 action:save-book 或 action:保存），调用其 trigger；如果匹配到普通控件会抛出 IdeError，需改用 inspect.click。'}]),
    signature='inspect.trigger(selector: str) -> str',
    params=[Param('selector', 'str', _([{'kind': 'en', 'text': 'Selector pointing to QAction (e.g., "action:save-book").'}, {'kind': 'zh_cn', 'text': '指向 QAction 的选择器（如 "action:save-book"）。'}]))],
    returns=_([{'kind': 'en', 'text': 'Explanation of operation results.'}, {'kind': 'zh_cn', 'text': '操作结果说明。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when conditions are not met (see detailed description).'}, {'kind': 'zh_cn', 'text': '条件不满足时抛出 IdeError（详见详细说明）。'}]),
    example='inspect.trigger("action:save-book")',
    keywords=('触发', '动作', 'trigger'),
)

def inspect_trigger(selector_):
    obj = selector.find(selector_, required=True)
    if not selector._is_action(obj):
        raise IdeError(_([{'kind': 'en', 'text': 'inspect.trigger A QAction is required, but %s matched %s (you can use inspect.click instead)'}, {'kind': 'zh_cn', 'text': 'inspect.trigger 需要一个 QAction，但 %s 匹配到的是 %s（可改用 inspect.click）'}]) % (selector_, type(obj).__name__))
    return selector.perform(obj, 'trigger')


@function(
    'inspect.set_text', _([{'kind': 'en', 'text': 'Set input box text'}, {'kind': 'zh_cn', 'text': '设置输入框文本'}]),
    _([{'kind': 'en', 'text': 'Directly write text into input controls (QLineEdit / QTextEdit / QPlainTextEdit / QComboBox, etc.).'}, {'kind': 'zh_cn', 'text': '把文本直接写入输入控件（QLineEdit/QTextEdit/QPlainTextEdit/QComboBox 等）。'}]),
    details=_([{'kind': 'en', 'text': "Directly call the control's setText/setPlainText (QComboBox selects by item), does not depend on focus, faster than type_text; suitable for QLineEdit / QTextEdit / QPlainTextEdit / QComboBox, etc."}, {'kind': 'zh_cn', 'text': '直接调用控件 setText/setPlainText（QComboBox 按条目选择），不依赖焦点，速度比 type_text 快；适用于 QLineEdit / QTextEdit / QPlainTextEdit / QComboBox 等。'}]),
    signature='inspect.set_text(selector: str, text: str) -> str',
    params=[
        Param('selector', 'str', _([{'kind': 'en', 'text': 'Selector of the input control.'}, {'kind': 'zh_cn', 'text': '输入控件的选择器。'}])),
        Param('text', 'str', _([{'kind': 'en', 'text': 'Text to write.'}, {'kind': 'zh_cn', 'text': '要写入的文本。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'Explanation of operation results.'}, {'kind': 'zh_cn', 'text': '操作结果说明。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when the matching control cannot be found (or is unavailable).'}, {'kind': 'zh_cn', 'text': '找不到匹配的控件（或控件不可用时）抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'inspect.set_text("#search-input", "Chapter")'}, {'kind': 'zh_cn', 'text': 'inspect.set_text("#search-input", "章节")'}]),
    keywords=('输入', '设置文本', 'set_text'),
)

def inspect_set_text(selector_, text):
    obj = selector.find(selector_, required=True)
    return selector.perform(obj, 'set_text', text)


@function(
    'inspect.type_text', _([{'kind': 'en', 'text': 'Simulate typing text'}, {'kind': 'zh_cn', 'text': '模拟键入文本'}]),
    _([{'kind': 'en', 'text': 'Simulate typing text character by character into an input control (will trigger signals such as live search).'}, {'kind': 'zh_cn', 'text': '向输入控件逐字模拟键盘输入文本（会触发实时搜索等信号）。'}]),
    details=_([{'kind': 'en', 'text': 'Use simulate_key_clicks to synthesize keyboard events character by character, which will trigger input box signals such as textChanged, suitable for real-time search scenarios that need to simulate real input.'}, {'kind': 'zh_cn', 'text': '使用 simulate_key_clicks 逐字合成键盘事件，会触发输入框的 textChanged 等信号，适合需要模拟真实输入的实时搜索场景。'}]),
    signature='inspect.type_text(selector: str, text: str) -> str',
    params=[
        Param('selector', 'str', _([{'kind': 'en', 'text': 'Selector of the input control.'}, {'kind': 'zh_cn', 'text': '输入控件的选择器。'}])),
        Param('text', 'str', _([{'kind': 'en', 'text': 'Text to type.'}, {'kind': 'zh_cn', 'text': '要键入的文本。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'Explanation of operation results.'}, {'kind': 'zh_cn', 'text': '操作结果说明。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when the matching control cannot be found (or is unavailable).'}, {'kind': 'zh_cn', 'text': '找不到匹配的控件（或控件不可用时）抛出 IdeError。'}]),
    example='inspect.type_text("#search-input", "abc")',
    keywords=('键入', '模拟输入', 'type_text'),
)

def inspect_type_text(selector_, text):
    obj = selector.find(selector_, required=True)
    return selector.perform(obj, 'type_text', text)


@function(
    'inspect.send_key', _([{'kind': 'en', 'text': 'Send keystroke'}, {'kind': 'zh_cn', 'text': '发送按键'}]),
    _([{'kind': 'en', 'text': 'Send a key/shortcut once to the specified control (or main window).'}, {'kind': 'zh_cn', 'text': '向指定控件（或主窗口）发送一次按键/快捷键。'}]),
    details=_([{'kind': 'en', 'text': 'Key sequence notation is consistent with Qt, e.g., "Ctrl+S", "F5", "Return", "Tab", "Escape", "Up", "Down".'}, {'kind': 'zh_cn', 'text': '按键序列写法与 Qt 一致，如 "Ctrl+S"、"F5"、"Return"、"Tab"、"Escape"、"Up"、"Down"。'}]),
    signature='inspect.send_key(selector: str | None, keys: str) -> str',
    params=[
        Param('selector', 'str', _([{'kind': 'en', 'text': 'Target control selector; passing None means sending to the main window.'}, {'kind': 'zh_cn', 'text': '目标控件选择器；传 None 表示向主窗口发送。'}]), default=None, required=False),
        Param('keys', 'str', _([{'kind': 'en', 'text': 'Key sequences, such as "Ctrl+S".'}, {'kind': 'zh_cn', 'text': '按键序列，如 "Ctrl+S"。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'Explanation of operation results.'}, {'kind': 'zh_cn', 'text': '操作结果说明。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。'}]),
    example='inspect.send_key(None, "Ctrl+S")',
    keywords=('按键', '快捷键', 'send_key'),
)

def inspect_send_key(selector_, keys):
    obj = selector.find(selector_, required=True) if selector_ else None
    if obj is None:
        obj = require_gui()
    return selector.perform(obj, 'send_key', keys)


@function(
    'inspect.set_checked', _([{'kind': 'en', 'text': 'Set checked state'}, {'kind': 'zh_cn', 'text': '设置勾选状态'}]),
    _([{'kind': 'en', 'text': 'Set the checked state of a checkbox / radio button / checkable button.'}, {'kind': 'zh_cn', 'text': '设置复选框 / 单选按钮 / 可勾选按钮的勾选状态。'}]),
    details=_([{'kind': 'en', 'text': 'Call the set_checked action of selector.perform to set the checked state of a QCheckBox, QRadioButton, or checkable button; throws IdeError if the selector does not match any control.'}, {'kind': 'zh_cn', 'text': '调用 selector.perform 的 set_checked 动作，设置 QCheckBox、QRadioButton 或可勾选按钮的勾选状态；选择器没有匹配到控件时抛出 IdeError。'}]),
    signature='inspect.set_checked(selector: str, checked: bool) -> str',
    params=[
        Param('selector', 'str', _([{'kind': 'en', 'text': 'Selectable control selector.'}, {'kind': 'zh_cn', 'text': '可勾选控件的选择器。'}])),
        Param('checked', 'bool', _([{'kind': 'en', 'text': 'Check True, uncheck False.'}, {'kind': 'zh_cn', 'text': 'True 勾选，False 取消勾选。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'Explanation of operation results.'}, {'kind': 'zh_cn', 'text': '操作结果说明。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when the matching control cannot be found (or is unavailable).'}, {'kind': 'zh_cn', 'text': '找不到匹配的控件（或控件不可用时）抛出 IdeError。'}]),
    example='inspect.set_checked("#auto-reload-preview", True)',
    keywords=('勾选', '复选框', 'set_checked'),
)

def inspect_set_checked(selector_, checked):
    obj = selector.find(selector_, required=True)
    return selector.perform(obj, 'set_checked', checked)


@function(
    'inspect.focus', _([{'kind': 'en', 'text': 'Give focus to the widget'}, {'kind': 'zh_cn', 'text': '让控件获得焦点'}]),
    _([{'kind': 'en', 'text': 'Give keyboard focus to the control targeted by the selector.'}, {'kind': 'zh_cn', 'text': '把键盘焦点交给选择器定位到的控件。'}]),
    details=_([{'kind': 'en', 'text': 'Locate a control with a selector and let it gain keyboard focus (equivalent to ui.focus).'}, {'kind': 'zh_cn', 'text': '通过选择器定位控件并让它获得键盘焦点（等价于 ui.focus）。'}]),
    signature='inspect.focus(selector: str) -> str',
    params=[Param('selector', 'str', _([{'kind': 'en', 'text': 'Selector of the target control.'}, {'kind': 'zh_cn', 'text': '目标控件的选择器。'}]))],
    returns=_([{'kind': 'en', 'text': 'Explanation of operation results.'}, {'kind': 'zh_cn', 'text': '操作结果说明。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when the matching control cannot be found (or is unavailable).'}, {'kind': 'zh_cn', 'text': '找不到匹配的控件（或控件不可用时）抛出 IdeError。'}]),
    example='inspect.focus("#search-input")',
    keywords=('焦点', 'focus'),
)

def inspect_focus(selector_):
    obj = selector.find(selector_, required=True)
    return selector.perform(obj, 'focus')


@function(
    'inspect.describe', _([{'kind': 'en', 'text': 'View control details'}, {'kind': 'zh_cn', 'text': '查看控件详情'}]),
    _([{'kind': 'en', 'text': 'Returns the complete information of the control located by the selector (without performing any operation).'}, {'kind': 'zh_cn', 'text': '返回选择器定位到的控件的完整信息（不做任何操作）。'}]),
    details=_([{'kind': 'en', 'text': 'Similar to ui.find, but returns the full control description dictionary (class, objectName, text, value, geometry, path, selectors, etc.); Returns None if not found.'}, {'kind': 'zh_cn', 'text': '与 ui.find 类似，但返回完整的控件描述字典（class、objectName、text、value、geometry、path、selectors 等）；找不到时返回 None。'}]),
    signature='inspect.describe(selector: str) -> dict | None',
    params=[Param('selector', 'str', _([{'kind': 'en', 'text': 'Control selector.'}, {'kind': 'zh_cn', 'text': '控件选择器。'}]))],
    returns=_([{'kind': 'en', 'text': 'Control description dictionary; returns None if not found.'}, {'kind': 'zh_cn', 'text': '控件描述字典；找不到返回 None。'}]),
    returns_type='dict | None',
    example='print(inspect.describe("action:save-book"))',
    keywords=('描述', '详情', 'describe', '查看'),
)

def inspect_describe(selector_):
    obj = selector.find(selector_)
    return selector.describe(obj) if obj is not None else None
