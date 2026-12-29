#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
Qt 兼容层：同时支持 calibre 4.x（PyQt5）与 calibre 5+ / 9.x（PyQt6）。

calibre 4.x 使用 ``PyQt5``，Qt 类分散在 ``PyQt5.QtCore`` / ``PyQt5.QtGui`` /
``PyQt5.QtWidgets`` / ``PyQt5.QtWebEngine*`` 等模块里；从 calibre 5 起，calibre
提供了自己的 ``qt`` 兼容包（``from qt.core import ...``、``from qt.webengine import ...``），
它在内部根据版本转发到 PyQt5 或 PyQt6。calibre 9.5 起全面改为 PyQt6，有几处差异：

* ``qt.core`` 不再包含 WebEngine 类（``QWebEngineView`` 等必须从 ``qt.webengine`` 导入）；
* calibre 9.5 的 ``qt.webengine`` 没有导出 ``QWebChannel``（需要直接从
  ``PyQt6.QtWebChannel`` 导入）；
* calibre 9.5 打包时没有包含 ``QtTest``，因此按键模拟需要自己合成 ``QKeyEvent``；
* PyQt6 只支持「作用域枚举」写法（``Qt.Key.Key_A``、``QEvent.Type.KeyPress``），
  不再支持 ``Qt.Key_A`` / ``QEvent.KeyPress`` 这类旧式写法。

本模块统一解决上述差异，其它模块只需要 ``from .qt_compat import ...`` 即可。
"""

from __future__ import absolute_import, division, print_function, unicode_literals
from .i18n import _

# ---------------------------------------------------------------------------
# 普通 Qt 类：优先 calibre 的 qt 统一层，失败则回退到 PyQt5（calibre 4.x）
# ---------------------------------------------------------------------------

try:  # calibre 5+ / calibre 9.x（qt 统一层）
    from qt.core import (
        QAbstractButton, QAbstractItemView, QAbstractSpinBox, QAction,
        QApplication, QCheckBox, QColor, QComboBox, QDialog,
        QDialogButtonBox, QDoubleSpinBox, QCursor, QEvent, QEventLoop,
        QFileDialog, QFormLayout, QGuiApplication, QHBoxLayout,
        QIcon, QKeyEvent, QKeySequence, QLabel, QLineEdit, QListWidget,
        QListWidgetItem, QMenu, QMessageBox, QMenuBar, QObject, QPainter,
        QPen, QPlainTextEdit, QPushButton, QRadioButton, QRect, QSpinBox,
        QTabBar, QTextCursor, QTextEdit, QTimer, QToolButton, QTreeWidget,
        Qt, QUrl, QVBoxLayout, QWidget, pyqtSignal, pyqtSlot,
    )
    USING_CALIBRE_QT = True
except ImportError:  # calibre 4.x（PyQt5）
    from PyQt5.Qt import (
        QAbstractButton, QAbstractItemView, QAbstractSpinBox, QAction,
        QApplication, QCheckBox, QColor, QComboBox, QDialog,
        QDialogButtonBox, QDoubleSpinBox, QCursor, QEvent, QEventLoop,
        QFileDialog, QFormLayout, QGuiApplication, QHBoxLayout,
        QIcon, QKeyEvent, QKeySequence, QLabel, QLineEdit, QListWidget,
        QListWidgetItem, QMenu, QMessageBox, QMenuBar, QObject, QPainter,
        QPen, QPlainTextEdit, QPushButton, QRadioButton, QRect, QSpinBox,
        QTabBar, QTextCursor, QTextEdit, QTimer, QToolButton, QTreeWidget,
        Qt, QUrl, QVBoxLayout, QWidget, pyqtSignal, pyqtSlot,
    )
    USING_CALIBRE_QT = False


# ---------------------------------------------------------------------------
# WebEngine 类：calibre 9.x 中必须从 qt.webengine 导入（qt.core 里没有）
# ---------------------------------------------------------------------------

WEBENGINE_IMPORT_ERROR = None
try:  # calibre 5+ / calibre 9.x
    from qt.webengine import (
        QWebEnginePage, QWebEngineProfile, QWebEngineSettings,
        QWebEngineUrlRequestInterceptor, QWebEngineView,
    )
except ImportError as _err:
    try:  # calibre 4.x（PyQt5）
        from PyQt5.QtWebEngineCore import QWebEngineUrlRequestInterceptor
        from PyQt5.QtWebEngineWidgets import (
            QWebEnginePage, QWebEngineProfile, QWebEngineSettings,
            QWebEngineView,
        )
    except ImportError:
        try:  # 某些 transitional 版本只有 PyQt6
            from PyQt6.QtWebEngineCore import (
                QWebEnginePage, QWebEngineProfile, QWebEngineSettings,
                QWebEngineUrlRequestInterceptor,
            )
            from PyQt6.QtWebEngineWidgets import QWebEngineView
        except ImportError:
            WEBENGINE_IMPORT_ERROR = _err
            QWebEnginePage = None
            QWebEngineProfile = None
            QWebEngineSettings = None
            QWebEngineUrlRequestInterceptor = None
            QWebEngineView = None


# ---------------------------------------------------------------------------
# QWebChannel：calibre 9.5 的 qt.webengine 没有导出它，需要直接导入 PyQt6 模块
# ---------------------------------------------------------------------------

WEBCHANNEL_IMPORT_ERROR = None
try:
    from qt.webengine import QWebChannel
except ImportError:
    try:
        from PyQt6.QtWebChannel import QWebChannel
    except ImportError:
        try:
            from qt import QtWebChannel as _QtWebChannel
            QWebChannel = _QtWebChannel.QWebChannel
        except Exception:
            try:
                from PyQt5.QtWebChannel import QWebChannel
            except ImportError as _err:
                WEBCHANNEL_IMPORT_ERROR = _err
                QWebChannel = None


# ---------------------------------------------------------------------------
# QTest：calibre 9.5 没有打包 QtTest，取不到时用合成 QKeyEvent 代替
# ---------------------------------------------------------------------------

QTest = None
for _test_mod_name in ('PyQt5.QtTest', 'PyQt6.QtTest'):
    try:
        _test_mod = __import__(_test_mod_name, fromlist=['QTest'])
        QTest = getattr(_test_mod, 'QTest', None)
        if QTest is not None:
            break
    except Exception:
        QTest = None
del _test_mod_name


# ---------------------------------------------------------------------------
# 枚举与按键模拟辅助函数
# ---------------------------------------------------------------------------

def qt_enum(owner, enum_name, member):
    """
    取 Qt 枚举成员，兼容 PyQt5 旧式写法与 PyQt6 作用域枚举写法。

    例如 ``qt_enum(Qt, 'ItemFlag', 'ItemIsUserCheckable')`` 在 PyQt6 中取
    ``Qt.ItemFlag.ItemIsUserCheckable``，在 PyQt5 5.12（没有 ``Qt.ItemFlag``）
    中回退到 ``Qt.ItemIsUserCheckable``。
    """
    sub = getattr(owner, enum_name, None)
    if sub is not None:
        try:
            return getattr(sub, member)
        except Exception:
            pass
    try:
        return getattr(owner, member)
    except Exception:
        raise AttributeError(_([{'kind': 'en', 'text': 'Qt Enumeration does not exist: %s.%s.%s'}, {'kind': 'zh_cn', 'text': 'Qt 枚举不存在：%s.%s.%s'}]) % (
            getattr(owner, '__name__', owner), enum_name, member))


def enum_value(value):
    """
    把 Qt 枚举成员（PyQt5 的 int 子类 / PyQt6 的 Enum）统一转成 int。

    PyQt5 的枚举没有 ``.value`` 属性（但本身可 ``int()``）；PyQt6 的枚举是
    ``enum.Enum`` 子类，有 ``.value`` 但不能直接 ``int()``。
    """
    v = getattr(value, 'value', None)
    if isinstance(v, int):
        return int(v)
    try:
        return int(value)
    except Exception:
        pass
    try:
        return int(value.toCombined())  # QKeyCombination
    except Exception:
        return 0


def split_key_combination(combo):
    """
    把 ``QKeySequence`` 的第 0 项拆成 ``(Qt.Key, Qt.KeyboardModifier)``。

    PyQt5 中 ``seq[0]`` 是 int；PyQt6 中 ``seq[0]`` 是 ``QKeyCombination``
    （带 ``key()`` / ``keyboardModifiers()`` 方法）。
    """
    key_fn = getattr(combo, 'key', None)
    mods_fn = getattr(combo, 'keyboardModifiers', None)
    if callable(key_fn) and callable(mods_fn):
        try:
            return key_fn(), mods_fn()
        except Exception:
            pass
    n = enum_value(combo)
    key = Qt.Key(n & 0x01FFFFFF)          # Qt 的 QKeyCombination 低 26 位是按键
    mods = Qt.KeyboardModifier(n & ~0x01FFFFFF)
    return key, mods


def _key_event(etype, key, mods, text):
    """构造 QKeyEvent（PyQt5 与 PyQt6 对 key/modifiers 参数类型要求不同）。"""
    k = enum_value(key)
    try:
        key_enum = Qt.Key(k)
    except Exception:
        key_enum = key
    try:
        mod_enum = Qt.KeyboardModifier(enum_value(mods))
    except Exception:
        mod_enum = mods
    return QKeyEvent(etype, key_enum, mod_enum, text)


def simulate_key_click(target, key, mods=None):
    """
    向控件发送一次「按键 + 松开」事件。

    优先使用 ``QTest.keyClick``（calibre 4.x 有 QtTest）；若 QtTest 不可用
    （calibre 9.5 没有打包 QtTest）或调用失败，则直接合成 ``QKeyEvent`` 发送。
    """
    if mods is None:
        mods = Qt.KeyboardModifier(0)
    if QTest is not None:
        try:
            QTest.keyClick(target, key, mods)
            return True
        except Exception:
            pass
    try:
        QApplication.sendEvent(target, _key_event(QEvent.Type.KeyPress, key, mods, ''))
        QApplication.sendEvent(target, _key_event(QEvent.Type.KeyRelease, key, mods, ''))
        return True
    except Exception:
        return False


def _char_to_key_event(ch):
    """把单个字符映射为 (Qt.Key, 事件里携带的文本)。"""
    if ch == '\n' or ch == '\r':
        return Qt.Key.Key_Return, '\r'
    if ch == '\t':
        return Qt.Key.Key_Tab, '\t'
    if ch == ' ':
        return Qt.Key.Key_Space, ' '
    lower = ch.lower()
    if 'a' <= lower <= 'z':
        try:
            base = enum_value(Qt.Key.Key_A) + (ord(lower) - ord('a'))
            return Qt.Key(base), ch
        except Exception:
            return Qt.Key.Key_unknown, ch
    if '0' <= ch <= '9':
        try:
            base = enum_value(Qt.Key.Key_0) + (ord(ch) - ord('0'))
            return Qt.Key(base), ch
        except Exception:
            return Qt.Key.Key_unknown, ch
    return Qt.Key.Key_unknown, ch


def simulate_key_clicks(widget, text):
    """
    模拟向控件键入一串文本。

    优先使用 ``QTest.keyClicks``；QtTest 不可用时逐字符合成按键事件
    （事件里带完整文本，因此中文等非 ASCII 字符也能正确输入）。
    """
    text = '' if text is None else str(text)
    if QTest is not None:
        try:
            QTest.keyClicks(widget, text)
            return True
        except Exception:
            pass
    no_mods = Qt.KeyboardModifier(0)
    try:
        for ch in text:
            key, event_text = _char_to_key_event(ch)
            QApplication.sendEvent(
                widget, _key_event(QEvent.Type.KeyPress, key, no_mods, event_text))
            QApplication.sendEvent(
                widget, _key_event(QEvent.Type.KeyRelease, key, no_mods, event_text))
        return True
    except Exception:
        return False


def screen_geometry_at(pos):
    """
    返回点 ``pos`` 所在屏幕的可用区域（``QRect``）。

    Qt 6 移除了 ``QApplication.desktop()``，改用 ``QGuiApplication.screenAt``；
    calibre 4.x 的 Qt 5.12 两个接口都有。取不到屏幕时退回 1920x1080 的占位区域。
    """
    scr = None
    try:
        scr = QGuiApplication.screenAt(pos)
    except Exception:
        scr = None
    if scr is None:
        try:
            scr = QGuiApplication.primaryScreen()
        except Exception:
            scr = None
    if scr is not None:
        try:
            return scr.availableGeometry()
        except Exception:
            pass
    app = QApplication.instance()
    if app is not None and hasattr(app, 'desktop'):
        try:
            return app.desktop().availableGeometry(pos)
        except Exception:
            pass
    return QRect(0, 0, 1920, 1080)
