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

from .. import runtime, selector
from ..registry import Param, function, register_group
from ..runtime import IdeError, require_gui

register_group(
    'ui', '界面控件',
    '用选择器定位 bookedit 的按钮、输入框、菜单动作等控件，并执行点击、输入、按键等操作。')

_KEY_NOTE = ('按键序列写法与 Qt 一致，例如 "Ctrl+S"、"F5"、"Return"、"Tab"、'
             '"Escape"、"Up"、"Down"、"Ctrl+Shift+F7"。')


@function(
    'ui.find', '查找控件',
    '按选择器查找控件，返回第一个匹配控件的详细信息（字典）。',
    details=(
        '选择器语法：\n'
        '  action:save-book          按 QAction 的 sid 查找（菜单/工具栏动作）\n'
        '  action:保存               按动作显示文本查找\n'
        '  #objectName               按 objectName 精确查找\n'
        '  .QPushButton              按控件类名查找（含子类）\n'
        '  QLineEdit[placeholder=搜索]  按类名 + 属性查找\n'
        '  text:保存                 按按钮/标签的显示文本查找\n'
        '  kind:button               按类别查找（button/input/check/list/menu/action/other）\n'
        '找不到时返回 None。'),
    signature='ui.find(selector: str) -> dict | None',
    params=[Param('selector', 'str', '选择器字符串。')],
    returns='控件信息字典（class、objectName、text、tooltip、selector、geometry 等），'
            '找不到返回 None。',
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
    'ui.find_all', '查找所有匹配控件',
    '按选择器返回所有匹配控件的详细信息列表。',
    details='与 ui.find 使用相同的选择器语法，但返回所有匹配控件；适合批量检查按钮/输入框等同类控件。',
    signature='ui.find_all(selector: str) -> list[dict]',
    params=[Param('selector', 'str', '选择器字符串。')],
    returns='控件信息字典列表（可能为空）。',
    returns_type='list[dict]',
    example='for w in ui.find_all(".QLineEdit"):\n    print(w["objectName"], w["placeholder"])',
    keywords=('查找', '全部', 'find_all'),
)

def ui_find_all(selector_):
    return [selector.describe(o) for o in selector.find_all(selector_)]


@function(
    'ui.click', '点击按钮（或触发动作）',
    '用选择器定位按钮并点击它；若匹配到的是 QAction 则触发该动作。',
    details=(
        '这是最常用的界面操作函数。例如：\n'
        '  ui.click("action:save-book")   # 触发「保存」动作\n'
        '  ui.click("text:确定")           # 点击文本为「确定」的按钮\n'
        '  ui.click("#open-button")       # 按 objectName 点击\n'
        '如果控件被禁用，会抛出错误并提示当前状态。'),
    signature='ui.click(selector: str) -> str',
    params=[Param('selector', 'str', '目标控件或动作的选择器。')],
    returns='操作结果说明。',
    returns_type='str',
    example='ui.click("action:save-book")',
    raises='找不到控件、控件被禁用、或控件不可点击时抛出 IdeError。',
    keywords=('点击', '按钮', 'click', '触发', '动作'),
)

def ui_click(selector_):
    obj = selector.find(selector_, required=True)
    return selector.perform(obj, 'click')


@function(
    'ui.set_text', '设置输入框文本',
    '把文本写入输入控件（QLineEdit / QTextEdit / QPlainTextEdit / QComboBox 等）。',
    details=(
        '与模拟键盘输入不同，本函数直接调用控件的 setText/setPlainText，'
        '速度快且不受焦点影响；适合填写搜索框、重命名对话框等。'
        '对于 QComboBox，会优先按文本选择已有条目。'),
    signature='ui.set_text(selector: str, text: str) -> str',
    params=[
        Param('selector', 'str', '输入控件的选择器。'),
        Param('text', 'str', '要写入的文本。'),
    ],
    returns='操作结果说明。',
    returns_type='str',
    example='ui.set_text("#search-input", "章节标题")',
    raises='找不到控件、控件被禁用、或控件不是文本输入控件时抛出 IdeError。',
    keywords=('输入', '文本框', 'set_text', 'lineedit'),
)

def ui_set_text(selector_, text):
    obj = selector.find(selector_, required=True)
    return selector.perform(obj, 'set_text', text)


@function(
    'ui.type_text', '模拟键盘输入文本',
    '像用户打字一样向输入控件逐字键入文本（会先让控件获得焦点）。',
    details=(
        '使用 Qt 的 QTest.keyClicks 模拟真实键盘事件，适合需要触发输入框'
        '信号（如实时搜索、自动补全）的场景。若只需赋值，请用 ui.set_text。'),
    signature='ui.type_text(selector: str, text: str) -> str',
    params=[
        Param('selector', 'str', '输入控件的选择器。'),
        Param('text', 'str', '要键入的文本。'),
    ],
    returns='操作结果说明。',
    returns_type='str',
    raises='找不到匹配的控件（或控件不可用时）抛出 IdeError。',
    example='ui.type_text("#search-input", "abc")',
    keywords=('键入', '模拟输入', 'type_text', '键盘'),
)

def ui_type_text(selector_, text):
    obj = selector.find(selector_, required=True)
    return selector.perform(obj, 'type_text', text)


@function(
    'ui.send_key', '发送按键',
    '向指定控件（或当前窗口）发送一次按键/快捷键。',
    details=(
        '先让目标控件获得焦点，然后发送按键事件。selector 传 None 时向'
        'bookedit 主窗口发送（适合触发全局快捷键）。\n'
        + _KEY_NOTE),
    signature='ui.send_key(selector: str | None, keys: str) -> str',
    params=[
        Param('selector', 'str', '目标控件的选择器；传 None 表示主窗口。', default=None, required=False),
        Param('keys', 'str', '按键序列，如 "Ctrl+S"、"F5"、"Return"。'),
    ],
    returns='操作结果说明。',
    returns_type='str',
    example='ui.send_key(None, "Ctrl+S")      # 触发保存快捷键\nui.send_key("#search-input", "Return")  # 在搜索框里按回车',
    raises='按键序列无法识别时抛出 IdeError。',
    keywords=('按键', '快捷键', 'send_key', 'key', '键盘'),
)

def ui_send_key(selector_, keys):
    obj = selector.find(selector_, required=True) if selector_ else None
    if obj is None:
        obj = runtime.require_gui()
    return selector.perform(obj, 'send_key', keys)


@function(
    'ui.set_checked', '设置勾选状态',
    '设置复选框 / 单选按钮 / 可勾选按钮的勾选状态。',
    details='调用 selector.perform 的 set_checked 动作，适用于 QCheckBox、QRadioButton 与可勾选按钮；控件不存在或不可勾选时抛出 IdeError。',
    signature='ui.set_checked(selector: str, checked: bool) -> str',
    params=[
        Param('selector', 'str', '可勾选控件的选择器。'),
        Param('checked', 'bool', 'True 勾选，False 取消勾选。'),
    ],
    returns='操作结果说明。',
    returns_type='str',
    raises='找不到匹配的控件（或控件不可用时）抛出 IdeError。',
    example='ui.set_checked("#auto-reload-preview", True)',
    keywords=('勾选', '复选框', 'checkbox', 'set_checked'),
)

def ui_set_checked(selector_, checked):
    obj = selector.find(selector_, required=True)
    return selector.perform(obj, 'set_checked', checked)


@function(
    'ui.focus', '让控件获得焦点',
    '把键盘焦点交给指定控件。',
    details='通过选择器定位控件并调用 focus 动作，使其获得键盘输入焦点。',
    signature='ui.focus(selector: str) -> str',
    params=[Param('selector', 'str', '目标控件的选择器。')],
    returns='操作结果说明。',
    returns_type='str',
    raises='找不到匹配的控件（或控件不可用时）抛出 IdeError。',
    example='ui.focus("#search-input")',
    keywords=('焦点', 'focus'),
)

def ui_focus(selector_):
    obj = selector.find(selector_, required=True)
    return selector.perform(obj, 'focus')


@function(
    'ui.trigger', '触发动作',
    '触发一个 QAction（菜单项/工具栏动作），相当于点击它。',
    details=(
        '与 ui.click 的区别：ui.trigger 只接受 QAction（按 sid 或文本匹配），'
        '不匹配普通控件。'),
    signature='ui.trigger(sid: str) -> str',
    params=[Param('sid', 'str', '动作的 sid（如 "save-book"）或显示文本（如 "保存"）。')],
    returns='操作结果说明。',
    returns_type='str',
    example='ui.trigger("save-book")',
    raises='动作不存在或被禁用时抛出 IdeError。',
    keywords=('动作', 'trigger', '菜单'),
)

def ui_trigger(sid):
    obj = selector.find('action:' + str(sid), required=True)
    if not selector._is_action(obj):
        raise IdeError('ui.trigger 需要一个 QAction，但 %s 匹配到的是 %s（可改用 ui.click）' % (sid, type(obj).__name__))
    return selector.perform(obj, 'trigger')


@function(
    'ui.buttons', '列出按钮',
    '列出当前界面中所有按钮（QPushButton / QToolButton 等）及其文本与选择器。',
    details=(
        '适合在不知道选择器时先「探路」：打印出所有按钮的 selector 与文本，'
        '再决定点击哪个。返回值可直接传给 ui.click。'),
    signature='ui.buttons(visible_only: bool = True) -> list[dict]',
    params=[Param('visible_only', 'bool', '是否只列出当前可见的按钮，默认 True。', default=True, required=False)],
    returns='列表，每项含 selector、text、objectName、class、enabled、tooltip。',
    returns_type='list[dict]',
    raises='未找到 bookedit 主窗口时抛出 IdeError。',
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
    'ui.inputs', '列出输入控件',
    '列出当前界面中所有文本输入控件及其选择器。',
    details='遍历界面控件树，筛选 QLineEdit / QTextEdit / QPlainTextEdit / QComboBox 等可编辑输入控件并返回描述列表，默认只列可见控件。',
    signature='ui.inputs(visible_only: bool = True) -> list[dict]',
    params=[Param('visible_only', 'bool', '是否只列出当前可见的输入控件，默认 True。', default=True, required=False)],
    returns='列表，每项含 selector、class、objectName、value、placeholder、enabled。',
    returns_type='list[dict]',
    raises='未找到 bookedit 主窗口时抛出 IdeError。',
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
    'ui.actions', '列出动作（菜单/工具栏命令）',
    '列出 bookedit 中所有 QAction 动作及其 sid 与文本。',
    details=(
        'bookedit 的每个菜单项、工具栏按钮背后都是一个 QAction，并有一个唯一的 sid'
        '（如 save-book、check-book、edit-toc）。用本函数可以查看全部 sid，然后'
        '用 ui.trigger("save-book") 或 ui.click("action:save-book") 触发。'),
    signature='ui.actions(keyword: str = None) -> list[dict]',
    params=[Param('keyword', 'str', '可选的关键词过滤（匹配 sid 或文本）。', default=None, required=False)],
    returns='列表，每项含 sid、text、enabled、selector。',
    returns_type='list[dict]',
    raises='未找到 bookedit 主窗口时抛出 IdeError。',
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
    'ui.status', '在状态栏显示消息',
    '在 bookedit 底部状态栏显示一条提示消息。',
    details='调用主窗口的 show_status_message() 在底部状态栏显示消息，timeout 为显示秒数（默认 5）。',
    signature='ui.status(message: str, timeout: float = 5) -> None',
    returns='无返回值（None）。',
    returns_type='None',
    raises='未找到 bookedit 主窗口时抛出 IdeError。',
    params=[
        Param('message', 'str', '要显示的消息文本。'),
        Param('timeout', 'float', '显示秒数，默认 5 秒。', default=5, required=False),
    ],
    example='ui.status("脚本执行完毕")',
    keywords=('状态栏', '消息', 'status'),
)

def ui_status(message, timeout=5):
    gui = require_gui()
    try:
        gui.show_status_message(str(message), float(timeout))
    except Exception:
        pass


@function(
    'ui.dialogs', '列出当前对话框',
    '列出当前界面中所有可见的顶层窗口（包括消息框、设置对话框等）。',
    details=(
        '用于确认某个对话框是否已经弹出，或获取它的标题。'
        '如果某个操作弹出了阻塞式对话框，脚本会停在对话框处等待用户操作；'
        '若要让脚本自动处理它，可以先通过定时/线程方式调用本函数——'
        '但更推荐用 ui.send_key / ui.click 在对话框弹出前就安排好。'),
    signature='ui.dialogs() -> list[dict]',
    returns='列表，每项含 class、title、selector、enabled、geometry。',
    returns_type='list[dict]',
    example='for w in ui.dialogs():\n    print(w["title"], w["class"])',
    keywords=('对话框', '窗口', 'dialogs'),
)

def ui_dialogs():
    return [selector.window_summary(w) for w in selector.visible_windows()]


@function(
    'ui.process_events', '处理待处理的界面事件',
    '立即处理 Qt 事件队列，让刚触发的界面操作（如点击）生效。',
    details=(
        '某些界面操作是异步的（例如点击后才会弹出对话框）。在脚本里可以调用'
        ' ui.process_events() 或 app.sleep(0.2) 让界面事件得到处理。'),
    signature='ui.process_events() -> None',
    returns='无返回值（None）。',
    returns_type='None',
    example='ui.click("action:check-book")\nui.process_events()',
    keywords=('事件', '刷新', 'process_events'),
)

def ui_process_events():
    from ..qt_compat import QApplication
    QApplication.processEvents()
