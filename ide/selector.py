#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
控件选择器与控件操作（bookedit IDE 的「元素审查」核心）。

提供一套独立的、面向测试/脚本的选择器语法，用于在 bookedit 主窗口中定位
按钮、输入框、菜单动作等控件，并对它们执行点击、输入文本、发送按键等操作。

选择器语法（按优先级）::

    action:<sid 或 文本>        按 QAction 的 sid（如 action:save-book）或菜单文本
    #objectName                 按 objectName 精确匹配（如 #action-save-book）
    .QPushButton                按类名匹配（含子类，如 .QLineEdit）
    QLineEdit[placeholder=搜索]  按类名 + 属性匹配（属性：text/title/tooltip/objectName/placeholder/name）
    text:保存                   在按钮/标签/动作中按显示文本包含匹配
    kind:button                 按控件类别匹配（button/input/check/list/menu/action/other）
    裸字符串                     依次尝试 objectName、文本包含、类名

控件信息由 :func:`describe` 返回，供前端展示与生成脚本代码。
"""

from __future__ import absolute_import, division, print_function, unicode_literals
from .i18n import _

import re

from .runtime import IdeError, get_gui, require_gui

# 文本型控件（可读写文本的输入控件）
TEXT_INPUT_CLASSES = (
    'QLineEdit', 'QTextEdit', 'QPlainTextEdit', 'QComboBox', 'QSpinBox',
    'QDoubleSpinBox', 'QTextBrowser', 'QAbstractSpinBox',
)
# 文本类控件里真正用于编辑的（排除只读浏览类）
EDITABLE_INPUT_CLASSES = (
    'QLineEdit', 'QTextEdit', 'QPlainTextEdit', 'QComboBox', 'QSpinBox',
    'QDoubleSpinBox', 'QAbstractSpinBox',
)


def _qwidgets():
    """导入 Qt 里的控件基类（延后导入，避免插件加载阶段依赖 Qt）。"""
    from .qt_compat import (
        QAbstractButton, QAction, QCheckBox, QComboBox, QDoubleSpinBox,
        QLabel, QLineEdit, QListWidget, QMenu, QMenuBar, QPlainTextEdit,
        QPushButton, QRadioButton, QSpinBox, QTabBar, QTextEdit,
        QToolButton, QTreeWidget, QWidget,
    )
    from .qt_compat import QAbstractSpinBox
    return {
        'QAbstractButton': QAbstractButton, 'QAction': QAction,
        'QCheckBox': QCheckBox, 'QComboBox': QComboBox,
        'QDoubleSpinBox': QDoubleSpinBox, 'QLabel': QLabel,
        'QLineEdit': QLineEdit, 'QListWidget': QListWidget, 'QMenu': QMenu,
        'QMenuBar': QMenuBar, 'QPlainTextEdit': QPlainTextEdit,
        'QPushButton': QPushButton, 'QRadioButton': QRadioButton,
        'QSpinBox': QSpinBox, 'QTabBar': QTabBar, 'QTextEdit': QTextEdit,
        'QToolButton': QToolButton, 'QTreeWidget': QTreeWidget,
        'QWidget': QWidget, 'QAbstractSpinBox': QAbstractSpinBox,
    }


def _primary_window():
    """
    返回用于搜索的主窗口：优先 bookedit 主窗口，其次当前活动窗口。
    """
    gui = get_gui()
    if gui is not None:
        return gui
    from .qt_compat import QApplication
    return QApplication.activeWindow()


def window_title(widget):
    """返回控件所在顶层窗口的标题。"""
    try:
        w = widget.window()
        return w.windowTitle() if w is not None else ''
    except Exception:
        return ''


def _is_action(obj):
    from .qt_compat import QAction
    return isinstance(obj, QAction)


def widget_kind(obj):
    """判定控件的类别字符串：button/input/check/list/menu/action/other。"""
    if _is_action(obj):
        return 'action'
    q = _qwidgets()
    for base in ('QCheckBox', 'QRadioButton'):
        if isinstance(obj, q[base]):
            return 'check'
    if isinstance(obj, q['QAbstractButton']):
        return 'button'
    for base in EDITABLE_INPUT_CLASSES:
        if isinstance(obj, q[base]):
            return 'input'
    for base in ('QListWidget', 'QTreeWidget', 'QTabBar'):
        if isinstance(obj, q[base]):
            return 'list'
    for base in ('QMenu', 'QMenuBar'):
        if isinstance(obj, q[base]):
            return 'menu'
    return 'other'


def object_name(obj):
    """控件的 objectName（无则空串）。"""
    try:
        return str(obj.objectName() or '')
    except Exception:
        return ''


def display_text(obj):
    """控件的显示文本（动作取 text()，输入框取当前文本，其它取可读文本）。"""
    try:
        if _is_action(obj):
            return re.sub(r'&(?!&)', '', str(obj.text() or '')).replace('&&', '&')
        q = _qwidgets()
        if isinstance(obj, q['QLineEdit']):
            return str(obj.text() or '')
        if isinstance(obj, (q['QTextEdit'], q['QPlainTextEdit'])):
            return str(obj.toPlainText() or '')
        if isinstance(obj, q['QComboBox']):
            return str(obj.currentText() or '')
        if isinstance(obj, (q['QSpinBox'], q['QDoubleSpinBox'])):
            return str(obj.value())
        if isinstance(obj, q['QLabel']):
            return str(obj.text() or '')
        if isinstance(obj, q['QAbstractButton']):
            return re.sub(r'&(?!&)', '', str(obj.text() or '')).replace('&&', '&')
        return ''
    except Exception:
        return ''


def tooltip_text(obj):
    """控件的工具提示文本（去掉 HTML 标签）。"""
    try:
        t = str(obj.toolTip() or '')
        return re.sub(r'<[^>]+>', '', t).strip()
    except Exception:
        return ''


def action_meta(obj):
    """
    若控件是 QAction，返回 ``{'sid': sid, 'text': 文本}``；否则返回 None。
    动作的 sid 记录在 ``obj.sid`` 或 ``objectName`` 上的 ``action-<sid>`` 里。
    """
    if not _is_action(obj):
        return None
    sid = getattr(obj, 'sid', None)
    if not sid:
        on = object_name(obj)
        if on.startswith('action-'):
            sid = on[len('action-'):]
        else:
            sid = on or None
    try:
        text = re.sub(r'&(?!&)', '', str(obj.text() or '')).replace('&&', '&')
    except Exception:
        text = ''
    return {'sid': sid or '', 'text': text}


def is_enabled(obj):
    try:
        return bool(obj.isEnabled())
    except Exception:
        return True


def is_visible(obj):
    try:
        if _is_action(obj):
            return True
        return bool(obj.isVisible())
    except Exception:
        return False


def geometry_list(obj):
    """返回 [x, y, w, h]（全局坐标）；无法取得时返回 [0, 0, 0, 0]。"""
    try:
        if _is_action(obj):
            return [0, 0, 0, 0]
        g = obj.frameGeometry()
        return [int(g.x()), int(g.y()), int(g.width()), int(g.height())]
    except Exception:
        return [0, 0, 0, 0]


def _sanitize_attr(value, limit=40):
    """把属性值裁剪为适合展示在一行里的简短文本。"""
    value = (value or '').strip()
    if len(value) > limit:
        value = value[:limit] + '…'
    return value


def selectors_for(obj):
    """为控件生成候选选择器列表（按优先级从高到低）。"""
    ans = []
    kind = widget_kind(obj)
    cls = type(obj).__name__

    if _is_action(obj):
        meta = action_meta(obj) or {}
        sid = meta.get('sid') or ''
        if sid:
            ans.append({'label': _([{'kind': 'en', 'text': 'Action ID (recommended)'}, {'kind': 'zh_cn', 'text': '动作 ID（推荐）'}]), 'selector': 'action:' + sid})
        text = meta.get('text') or ''
        if text:
            ans.append({'label': _([{'kind': 'en', 'text': 'Action text'}, {'kind': 'zh_cn', 'text': '动作文本'}]), 'selector': 'action:' + _sanitize_attr(text)})
        if sid:
            ans.append({'label': _([{'kind': 'en', 'text': 'Object name'}, {'kind': 'zh_cn', 'text': '对象名'}]), 'selector': '#' + ('action-' + sid)})
        ans.append({'label': _([{'kind': 'en', 'text': 'Class name'}, {'kind': 'zh_cn', 'text': '类名'}]), 'selector': '.' + cls})
        return ans

    on = object_name(obj)
    if on:
        ans.append({'label': _([{'kind': 'en', 'text': 'Object name (recommended)'}, {'kind': 'zh_cn', 'text': '对象名（推荐）'}]), 'selector': '#' + on})
    text = display_text(obj)
    if text and kind in ('button', 'check', 'other'):
        ans.append({'label': _([{'kind': 'en', 'text': 'Text'}, {'kind': 'zh_cn', 'text': '文本'}]), 'selector': 'text:' + _sanitize_attr(text, 30)})
    try:
        ph = obj.placeholderText() if hasattr(obj, 'placeholderText') else ''
    except Exception:
        ph = ''
    if ph:
        ans.append({'label': _([{'kind': 'en', 'text': 'Placeholder text'}, {'kind': 'zh_cn', 'text': '占位文本'}]), 'selector': '%s[placeholder=%s]' % (cls, _sanitize_attr(ph, 30))})
    if on:
        ans.append({'label': _([{'kind': 'en', 'text': 'Class name   Object name'}, {'kind': 'zh_cn', 'text': '类名 + 对象名'}]), 'selector': '%s[objectName=%s]' % (cls, on)})
    ans.append({'label': _([{'kind': 'en', 'text': 'Class name'}, {'kind': 'zh_cn', 'text': '类名'}]), 'selector': '.' + cls})
    return ans


def widget_path(obj):
    """返回控件在父链中的路径，形如 ``MainWindow/QDockWidget/QPushButton[2]``。"""
    parts = []
    cur = obj
    guard = 0
    while cur is not None and guard < 30:
        guard += 1
        cls = type(cur).__name__
        name = ''
        try:
            name = cur.objectName() or ''
        except Exception:
            pass
        parent = None
        try:
            parent = cur.parent()
        except Exception:
            pass
        if name:
            parts.append('%s#%s' % (cls, name))
        else:
            # 统计同名兄弟中的序号
            idx = 0
            if parent is not None:
                try:
                    same = [c for c in parent.children() if type(c).__name__ == cls]
                    idx = same.index(cur) if cur in same else 0
                except Exception:
                    idx = 0
            parts.append('%s[%d]' % (cls, idx))
        cur = parent
    return '/'.join(reversed(parts))


def describe(obj):
    """
    把一个控件对象描述成前端可用的字典::

        {
          'class': 'QPushButton', 'objectName': 'action-save-book',
          'text': '保存', 'tooltip': '', 'kind': 'action', 'enabled': True,
          'visible': True, 'geometry': [x, y, w, h], 'value': '',
          'selector': 'action:save-book', 'selectors': [...],
          'path': 'MainWindow/...', 'action': {'sid': ..., 'text': ...},
          'window': '编辑书籍', 'placeholder': '',
        }
    """
    kind = widget_kind(obj)
    sels = selectors_for(obj)
    q = _qwidgets()
    value = ''
    if isinstance(obj, (q['QLineEdit'], q['QTextEdit'], q['QPlainTextEdit'], q['QComboBox'])):
        value = display_text(obj)
    placeholder = ''
    try:
        if hasattr(obj, 'placeholderText'):
            placeholder = str(obj.placeholderText() or '')
    except Exception:
        placeholder = ''
    checked = None
    if kind in ('check', 'button') and hasattr(obj, 'isCheckable') and hasattr(obj, 'isChecked'):
        try:
            if obj.isCheckable():
                checked = bool(obj.isChecked())
        except Exception:
            checked = None
    return {
        'class': type(obj).__name__,
        'objectName': object_name(obj),
        'text': display_text(obj),
        'tooltip': tooltip_text(obj),
        'kind': kind,
        'enabled': is_enabled(obj),
        'visible': is_visible(obj),
        'geometry': geometry_list(obj),
        'selector': sels[0]['selector'] if sels else '.' + type(obj).__name__,
        'selectors': sels,
        'path': widget_path(obj),
        'value': value,
        'placeholder': placeholder,
        'checked': checked,
        'action': action_meta(obj),
        'window': window_title(obj),
    }


def _iter_actions(root):
    """遍历 root（含 QApplication）下的所有 QAction。"""
    from .qt_compat import QAction, QApplication
    seen = set()
    for r in (root, QApplication.instance()):
        if r is None:
            continue
        for ac in r.findChildren(QAction):
            if id(ac) not in seen:
                seen.add(id(ac))
                yield ac
    # bookedit 的 actions 注册表
    try:
        from calibre.gui2.tweak_book import actions
        for sid, ac in list(actions.items()):
            if id(ac) not in seen:
                seen.add(id(ac))
                yield ac
    except Exception:
        pass


def _iter_widgets(root):
    """遍历 root 下的所有子控件。"""
    from .qt_compat import QWidget
    if root is None:
        return
    try:
        yield root
    except Exception:
        pass
    for w in root.findChildren(QWidget):
        yield w


def _all_candidates():
    """
    列出所有可被选择的元素：bookedit 主窗口控件、活动窗口控件、所有 QAction。
    """
    from .qt_compat import QApplication
    root = _primary_window()
    seen = set()
    widget_list = []
    for w in _iter_widgets(root):
        if id(w) not in seen:
            seen.add(id(w))
            widget_list.append(w)
    # 当前活动窗口（可能是 bookedit 弹出的对话框）
    active = QApplication.activeWindow()
    if active is not None and active is not root:
        for w in _iter_widgets(active):
            if id(w) not in seen:
                seen.add(id(w))
                widget_list.append(w)
    # 所有可见的顶层窗口（对话框）
    for w in QApplication.topLevelWidgets():
        if id(w) not in seen and w.isVisible():
            seen.add(id(w))
            widget_list.append(w)
    actions = list(_iter_actions(root))
    return widget_list, actions


def _match_attr(obj, key, value):
    """按属性名比较控件属性。"""
    if key == 'text':
        return value in display_text(obj)
    if key == 'title':
        try:
            return value in str(obj.windowTitle() or '')
        except Exception:
            return False
    if key == 'tooltip':
        return value in tooltip_text(obj)
    if key == 'objectName':
        return object_name(obj) == value
    if key == 'name':
        return object_name(obj) == value
    if key == 'placeholder':
        try:
            return value in str(obj.placeholderText() or '')
        except Exception:
            return False
    if key == 'class':
        return type(obj).__name__ == value
    return False


_ATTR_RE = re.compile(r'^([A-Za-z_][A-Za-z0-9_]*)\[(.+?)=(.+)\]$')


def _match_class(obj, cls_name):
    """按类名匹配（含子类）。"""
    cls = type(obj)
    if cls.__name__ == cls_name:
        return True
    try:
        return any(c.__name__ == cls_name for c in cls.__mro__)
    except Exception:
        return False


def _query(selector):
    """
    解析选择器并返回匹配的元素列表（控件在前、动作在后）。
    """
    sel = (selector or '').strip()
    widgets, actions = _all_candidates()
    if not sel:
        return []

    # 1. action:<sid 或文本>
    if sel.startswith('action:'):
        key = sel[len('action:'):].strip()
        ans = []
        for ac in actions:
            meta = action_meta(ac) or {}
            sid = meta.get('sid') or ''
            if sid and (sid == key or sid == key.lower()):
                return [ac]
            text = meta.get('text') or ''
            if text and (text == key or key in text):
                ans.append(ac)
        return ans

    # 2. 属性匹配 类名[属性=值]
    m = _ATTR_RE.match(sel)
    if m:
        cls_name, attr, val = m.group(1), m.group(2), m.group(3)
        ans = []
        for w in widgets:
            if _match_class(w, cls_name) and _match_attr(w, attr, val):
                ans.append(w)
        if not ans:
            for ac in actions:
                if _match_class(ac, cls_name) and _match_attr(ac, attr, val):
                    ans.append(ac)
        return ans

    # 3. #objectName
    if sel.startswith('#'):
        key = sel[1:].strip()
        return [w for w in widgets if object_name(w) == key] + [
            ac for ac in actions if object_name(ac) == key]

    # 4. .类名
    if sel.startswith('.'):
        cls_name = sel[1:].strip()
        return [w for w in widgets if _match_class(w, cls_name)] + [
            ac for ac in actions if _match_class(ac, cls_name)]

    # 5. text:<文本>
    if sel.startswith('text:'):
        key = sel[len('text:'):].strip()
        ans = [w for w in widgets if display_text(w) and key in display_text(w)]
        if not ans:
            for ac in actions:
                meta = action_meta(ac) or {}
                if meta.get('text') and key in meta['text']:
                    ans.append(ac)
        return ans

    # 6. kind:<类别>
    if sel.startswith('kind:'):
        kind = sel[len('kind:'):].strip()
        return [w for w in widgets if widget_kind(w) == kind]

    # 7. 裸字符串：objectName 精确 → 动作 sid → 文本包含 → 类名
    ans = [w for w in widgets if object_name(w) == sel]
    if ans:
        return ans
    for ac in actions:
        meta = action_meta(ac) or {}
        if meta.get('sid') == sel:
            return [ac]
    ans = [w for w in widgets if display_text(w) and sel in display_text(w)]
    if ans:
        return ans
    ans = [w for w in widgets if _match_class(w, sel)]
    return ans


def find(selector, required=False):
    """返回第一个匹配的元素；未找到且 ``required=True`` 时抛出 :class:`IdeError`。"""
    matches = _query(selector)
    if not matches:
        if required:
            raise IdeError(_([{'kind': 'en', 'text': 'No matching control found: %s (You can first use ui.widgets() / ui.actions() to view available controls)'}, {'kind': 'zh_cn', 'text': '未找到匹配的控件：%s（可先用 ui.widgets() / ui.actions() 查看可用控件）'}]) % selector)
        return None
    return matches[0]


def find_all(selector):
    """返回所有匹配的元素（控件在前、动作在后）。"""
    return _query(selector)


def parse_key_sequence(keys):
    """
    把 ``'Ctrl+Shift+S'`` / ``'F5'`` / ``'Return'`` 解析为
    ``(Qt.Key, Qt.KeyboardModifier)``。

    PyQt5 与 PyQt6 的 ``QKeySequence`` 索引返回类型不同：
    PyQt5 返回 int 组合值，PyQt6 返回 ``QKeyCombination``（带 key() 方法），
    统一交给 :func:`ide.qt_compat.split_key_combination` 处理。
    """
    from .qt_compat import QKeySequence
    from . import qt_compat
    seq = QKeySequence(keys)
    if seq.isEmpty():
        raise IdeError(_([{'kind': 'en', 'text': 'Unrecognized key sequence: %s (examples: Ctrl+S, F5, Return, Tab, Escape)'}, {'kind': 'zh_cn', 'text': '无法识别的按键序列：%s（示例：Ctrl+S、F5、Return、Tab、Escape）'}]) % keys)
    # 取序列的第一个组合键
    combo = seq[0] if hasattr(seq, '__getitem__') else int(seq)
    return qt_compat.split_key_combination(combo)


def perform(obj, action='click', arg=None):
    """
    对一个控件（或 QAction）执行动作，返回结果说明字符串；失败抛出 :class:`IdeError`。

    支持的动作：click / trigger / set_text / type_text / send_key /
    set_checked / focus。
    """
    from .qt_compat import QApplication
    from . import qt_compat
    q = _qwidgets()
    action = (action or 'click').lower()
    if obj is None:
        raise IdeError(_([{'kind': 'en', 'text': 'Target control does not exist'}, {'kind': 'zh_cn', 'text': '目标控件不存在'}]))

    if not is_enabled(obj):
        raise IdeError(_([{'kind': 'en', 'text': 'The control is currently disabled and cannot perform %s: %s.'}, {'kind': 'zh_cn', 'text': '控件当前处于禁用状态，无法执行 %s：%s'}]) % (action, describe(obj)['selector']))

    if action in ('click', 'trigger'):
        if _is_action(obj):
            if not obj.isEnabled():
                raise IdeError(_([{'kind': 'en', 'text': 'The action is currently disabled and cannot be triggered: %s'}, {'kind': 'zh_cn', 'text': '动作当前处于禁用状态，无法触发：%s'}]) % (action_meta(obj) or {}).get('sid'))
            obj.trigger()
            return _([{'kind': 'en', 'text': 'Action %s triggered'}, {'kind': 'zh_cn', 'text': '已触发动作 %s'}]) % (action_meta(obj) or {}).get('sid')
        if isinstance(obj, q['QAbstractButton']):
            if action == 'click':
                obj.click()
            else:
                obj.click()
            QApplication.processEvents()
            return _([{'kind': 'en', 'text': 'Clicked %s %r'}, {'kind': 'zh_cn', 'text': '已点击 %s %r'}]) % (type(obj).__name__, display_text(obj))
        raise IdeError(_([{'kind': 'en', 'text': '%s Not a button or action, cannot perform %s (available actions: focus/set_text/type_text/send_key)'}, {'kind': 'zh_cn', 'text': '%s 不是按钮或动作，无法执行 %s（可用动作：focus/set_text/type_text/send_key）'}]) % (type(obj).__name__, action))

    if action == 'set_text':
        text = '' if arg is None else str(arg)
        if isinstance(obj, q['QLineEdit']):
            obj.setText(text)
        elif isinstance(obj, q['QTextEdit']):
            obj.setPlainText(text)
        elif isinstance(obj, q['QPlainTextEdit']):
            obj.setPlainText(text)
        elif isinstance(obj, q['QComboBox']):
            idx = obj.findText(text)
            if idx >= 0:
                obj.setCurrentIndex(idx)
            else:
                obj.setEditText(text)
        elif isinstance(obj, q['QSpinBox']):
            obj.setValue(int(text))
        elif isinstance(obj, q['QDoubleSpinBox']):
            obj.setValue(float(text))
        else:
            raise IdeError(_([{'kind': 'en', 'text': '%s Setting text not supported (requires input widgets like QLineEdit/QTextEdit/QPlainTextEdit/QComboBox)'}, {'kind': 'zh_cn', 'text': '%s 不支持设置文本（需要 QLineEdit/QTextEdit/QPlainTextEdit/QComboBox 等输入控件）'}]) % type(obj).__name__)
        QApplication.processEvents()
        return _([{'kind': 'en', 'text': 'Set the text of %s to %r'}, {'kind': 'zh_cn', 'text': '已把 %s 的文本设置为 %r'}]) % (type(obj).__name__, text[:60])

    if action == 'type_text':
        text = '' if arg is None else str(arg)
        if not isinstance(obj, (q['QLineEdit'], q['QTextEdit'], q['QPlainTextEdit'])):
            raise IdeError(_([{'kind': 'en', 'text': '%s Not a text input control, cannot simulate typing text (available: set_text or focus first)'}, {'kind': 'zh_cn', 'text': '%s 不是文本输入控件，无法模拟键入文本（可用 set_text 或先 focus）'}]) % type(obj).__name__)
        obj.setFocus()
        QApplication.processEvents()
        ok = qt_compat.simulate_key_clicks(obj, text)
        QApplication.processEvents()
        if not ok:
            raise IdeError(_([{'kind': 'en', 'text': 'Cannot simulate typing text to %s (key event sending failed)'}, {'kind': 'zh_cn', 'text': '无法向 %s 模拟键入文本（按键事件发送失败）'}]) % type(obj).__name__)
        return _([{'kind': 'en', 'text': '%s: typed %d characters'}, {'kind': 'zh_cn', 'text': '已向 %s 键入 %d 个字符'}]) % (type(obj).__name__, len(text))

    if action == 'send_key':
        keys = str(arg or '')
        if not keys:
            raise IdeError(_([{'kind': 'en', 'text': 'send_key requires a key sequence parameter, such as "Ctrl+S", "F5", "Return"'}, {'kind': 'zh_cn', 'text': 'send_key 需要按键序列参数，例如 "Ctrl+S"、"F5"、"Return"'}]))
        key, mods = parse_key_sequence(keys)
        target = None if _is_action(obj) else obj
        if target is not None and hasattr(target, 'setFocus') and not _is_action(obj):
            try:
                target.setFocus()
            except Exception:
                pass
        # 对 QAction 发键盘事件没有意义，改为在其所在窗口（或主窗口）上发送
        if _is_action(obj):
            target = _primary_window()
        if target is None:
            target = _primary_window()
        if target is None:
            raise IdeError(_([{'kind': 'en', 'text': 'Cannot find a window control that can receive keystrokes'}, {'kind': 'zh_cn', 'text': '找不到可以接收按键的窗口控件'}]))
        QApplication.processEvents()
        ok = qt_compat.simulate_key_click(target, key, mods)
        QApplication.processEvents()
        if not ok:
            raise IdeError(_([{'kind': 'en', 'text': 'Cannot send key %s to %s'}, {'kind': 'zh_cn', 'text': '无法向 %s 发送按键 %s'}]) % (type(target).__name__, keys))
        return _([{'kind': 'en', 'text': 'Sent key %s to %s'}, {'kind': 'zh_cn', 'text': '已向 %s 发送按键 %s'}]) % (type(target).__name__, keys)

    if action == 'set_checked':
        if not isinstance(obj, q['QAbstractButton']):
            raise IdeError(_([{'kind': 'en', 'text': '%s Not a checkable control (requires QCheckBox/QRadioButton/QPushButton, etc.)'}, {'kind': 'zh_cn', 'text': '%s 不是可勾选控件（需要 QCheckBox/QRadioButton/QPushButton 等）'}]) % type(obj).__name__)
        if not obj.isCheckable():
            raise IdeError(_([{'kind': 'en', 'text': '%s Checkable state not supported (isCheckable is False)'}, {'kind': 'zh_cn', 'text': '%s 不支持勾选状态（isCheckable 为 False）'}]) % type(obj).__name__)
        val = arg
        if isinstance(val, str):
            val = val.strip().lower() in ('1', 'true', 'yes', 'on', 'checked', '是', '真')
        obj.setChecked(bool(val))
        QApplication.processEvents()
        return _([{'kind': 'en', 'text': 'Set the checked state of %s to %s'}, {'kind': 'zh_cn', 'text': '已把 %s 的勾选状态设为 %s'}]) % (type(obj).__name__, bool(val))

    if action == 'focus':
        if _is_action(obj):
            raise IdeError(_([{'kind': 'en', 'text': 'QAction cannot gain focus'}, {'kind': 'zh_cn', 'text': 'QAction 不能获得焦点'}]))
        obj.setFocus()
        QApplication.processEvents()
        return _([{'kind': 'en', 'text': 'Focus has been given to %s'}, {'kind': 'zh_cn', 'text': '已让 %s 获得焦点'}]) % type(obj).__name__

    raise IdeError(_([{'kind': 'en', 'text': 'Unknown action: %s (supports click/trigger/set_text/type_text/send_key/set_checked/focus)'}, {'kind': 'zh_cn', 'text': '未知动作：%s（支持 click/trigger/set_text/type_text/send_key/set_checked/focus）'}]) % action)


def visible_windows():
    """返回所有可见的顶层窗口列表。"""
    from .qt_compat import QApplication
    return [w for w in QApplication.topLevelWidgets() if w.isVisible()]


def window_summary(w):
    """顶层窗口的简要描述。"""
    return {
        'class': type(w).__name__,
        'title': window_title(w),
        'selector': '#' + (object_name(w) or type(w).__name__),
        'enabled': is_enabled(w),
        'geometry': geometry_list(w),
    }
