#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
元素审查器的拾取器（GUI 部分）。

工作原理（类似浏览器 DevTools 的「元素审查」）：

1. 在 ``QApplication`` 上安装事件过滤器；
2. 鼠标移动时用 ``QApplication.widgetAt()`` 找到光标下的控件，在屏幕上方绘制
   一个半透明的提示框（显示类名、文本、选择器），并把控件描述通过回调发给前端；
3. 鼠标左键按下时吞掉这次点击（不让按钮真正被按下），停止拾取并把控件描述
   交给回调；
4. 按 Esc 或右键取消拾取。

拾取期间，对 IDE 窗口自身的鼠标事件不做拦截，用户可以正常操作 IDE 界面
（例如点击前端的「取消」按钮）。
"""

from __future__ import absolute_import, division, print_function, unicode_literals
from .i18n import _

import time

from .qt_compat import (
    QApplication, QCursor, QEvent, QLabel, QObject, QPainter, QPen, QRect, Qt,
    QWidget,
)
from .qt_compat import QColor
from . import qt_compat

from . import selector

# 高亮框的边距（像素）
_BOX_PAD = 4


class PickerOverlay(QWidget):
    """覆盖在被拾取控件上方的透明提示框（不接收鼠标事件）。"""

    def __init__(self):
        QWidget.__init__(self, None, Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowTransparentForInput)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.target_rect = QRect()
        self.title = ''
        self.hint = _([{'kind': 'en', 'text': 'Click to select this control, Esc or right-click to deselect'}, {'kind': 'zh_cn', 'text': '单击选中该控件，Esc 或右键取消'}])
        self.hide()

    def update_target(self, rect, title):
        """把提示框移动到目标控件上方并刷新文字。"""
        self.target_rect = rect
        self.title = title or ''
        # 提示条放在目标下方（放不下则放在上方）
        screen = qt_compat.screen_geometry_at(QCursor.pos())
        w = max(260, min(620, len(self.title) * 9 + 40))
        h = 26
        x = rect.x()
        y = rect.bottom() + 2
        if y + h > screen.bottom():
            y = rect.y() - h - 2
        x = max(0, min(x, screen.right() - w))
        self.setGeometry(x, y, w, h + 60)
        self.overlay_rect = QRect(x, y, w, h)
        self.update()
        if not self.isVisible():
            self.show()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        # 高亮边框（使用全局坐标换算到本窗口坐标）
        if not self.target_rect.isEmpty():
            local = QRect(self.mapFromGlobal(self.target_rect.topLeft()),
                          self.target_rect.size())
            pen = QPen(QColor(255, 140, 0), 2)
            p.setPen(pen)
            p.setBrush(QColor(255, 140, 0, 40))
            p.drawRect(local.adjusted(-1, -1, 1, 1))
        # 提示条
        bar = getattr(self, 'overlay_rect', QRect(0, 0, self.width(), 26))
        bar = QRect(self.mapFromGlobal(bar.topLeft()), bar.size())
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(32, 32, 32, 230))
        p.drawRect(bar)
        p.setPen(QColor(255, 255, 255))
        p.drawText(bar.adjusted(6, 0, -6, 0), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                   self.title + '   —   ' + self.hint)


class Picker(QObject):
    """
    控件拾取器单例。

    继承 ``QObject`` 是必需的：事件过滤器（``installEventFilter``）只接受 QObject。

    :meth:`start` 启动拾取，``on_finish`` 在选中控件（收到控件描述字典）或取消
    （收到 None）时被调用一次。``on_hover`` 在鼠标悬停时被频繁调用（已节流）。
    """

    def __init__(self):
        QObject.__init__(self, None)
        self.active = False
        self.overlay = None
        self.on_finish = None
        self.on_hover = None
        self.ignore_widget = None
        self._last_hover_time = 0.0
        self._last_hover_key = None
        self._over = None
        # 轮询定时器：不用依赖 MouseMove 事件（未开启 mouseTracking 的控件收不到），
        # 改为定时读取全局光标下的控件，高亮就能稳定跟随鼠标。
        self._poll_timer = None

    # ---- 生命周期 -------------------------------------------------------
    def is_active(self):
        return self.active

    def start(self, on_finish, on_hover=None, ignore_widget=None):
        """开始拾取。若已有拾取在进行，先取消它。"""
        if self.active:
            self.cancel()
        self.on_finish = on_finish
        self.on_hover = on_hover
        self.ignore_widget = ignore_widget
        self._over = None
        self._last_hover_key = None
        self._last_hover_time = 0.0
        self.active = True
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)
        self.overlay = PickerOverlay()
        self.overlay.show()
        # 启动轮询（60ms），跟踪光标下的控件
        QTimer = qt_compat.QTimer
        self._poll_timer = QTimer()
        self._poll_timer.timeout.connect(self._poll_cursor)
        self._poll_timer.start(60)

    def _poll_cursor(self):
        """定时读取光标下的控件并触发悬停高亮。"""
        if not self.active:
            return
        try:
            widget = QApplication.widgetAt(QCursor.pos())
        except Exception:
            widget = None
        if widget is not None and not self._is_ignored(widget):
            if widget is not self._over:
                self._over = widget
                self._hover(widget)
            else:
                self._hover(widget)

    def cancel(self):
        """取消拾取（不吞掉任何事件）。"""
        if not self.active:
            return
        self._stop()
        cb = self.on_finish
        if cb is not None:
            try:
                cb(None)
            except Exception:
                import traceback
                traceback.print_exc()

    def _stop(self):
        self.active = False
        app = QApplication.instance()
        if app is not None:
            app.removeEventFilter(self)
        if self._poll_timer is not None:
            try:
                self._poll_timer.stop()
                self._poll_timer.deleteLater()
            except Exception:
                pass
            self._poll_timer = None
        if self.overlay is not None:
            try:
                self.overlay.close()
                self.overlay.deleteLater()
            except Exception:
                pass
            self.overlay = None
        self.on_finish = None
        self.on_hover = None
        self.ignore_widget = None
        self._over = None

    def _finish(self, widget):
        """选中某个控件，通知回调并结束。"""
        desc = selector.describe(widget) if widget is not None else None
        cb = self.on_finish
        self._stop()
        if cb is not None:
            try:
                cb(desc)
            except Exception:
                import traceback
                traceback.print_exc()

    # ---- 事件过滤 -------------------------------------------------------
    def _is_ignored(self, widget):
        """判断某个控件是否属于我们不该拾取的范围（IDE 窗口自身、overlay）。"""
        if widget is None:
            return True
        if widget is self.overlay:
            return True
        ig = self.ignore_widget
        if ig is not None:
            try:
                if widget is ig or ig.isAncestorOf(widget):
                    return True
            except Exception:
                pass
        return False

    def _hover(self, widget):
        """处理鼠标悬停：更新高亮框并通知前端（节流）。"""
        if widget is None:
            return
        try:
            g = widget.frameGeometry()
        except Exception:
            return
        try:
            title = '%s  %s' % (type(widget).__name__, selector.display_text(widget) or '')
            title = title.strip()
            if self.overlay is not None:
                self.overlay.update_target(g, title)
        except Exception:
            pass
        now = time.time()
        key = (type(widget).__name__, selector.object_name(widget), id(widget))
        if key != self._last_hover_key and now - self._last_hover_time >= 0.08:
            self._last_hover_key = key
            self._last_hover_time = now
            if self.on_hover is not None:
                try:
                    self.on_hover(selector.describe(widget))
                except Exception:
                    pass

    def eventFilter(self, obj, ev):
        if not self.active:
            return False
        etype = ev.type()
        if etype == QEvent.Type.MouseMove:
            try:
                pos = QCursor.pos()
                widget = QApplication.widgetAt(pos)
            except Exception:
                widget = None
            if widget is not None and not self._is_ignored(widget):
                self._over = widget
                self._hover(widget)
            return False
        if etype == QEvent.Type.MouseButtonPress:
            # 优先使用事件实际到达的控件（obj）；真实鼠标点击时它就是光标下的控件，
            # 且不依赖 QCursor/widgetAt 在某些平台上的缓存行为。
            QWidget = qt_compat.QWidget
            widget = None
            if isinstance(obj, QWidget):
                widget = obj
            if widget is None or self._is_ignored(widget):
                try:
                    widget = QApplication.widgetAt(QCursor.pos())
                except Exception:
                    widget = None
            # 仍忽略 IDE 窗口内部的事件，避免影响前端界面
            if widget is None or self._is_ignored(widget):
                return False
            button = ev.button() if hasattr(ev, 'button') else Qt.MouseButton.LeftButton
            if button == Qt.MouseButton.LeftButton:
                self._finish(widget)
                return True   # 吞掉这次点击，不让原按钮动作触发
            if button == Qt.MouseButton.RightButton:
                self._finish(None)
                return True
            return True
        if etype == QEvent.Type.KeyPress:
            key = ev.key() if hasattr(ev, 'key') else None
            if key == Qt.Key.Key_Escape:
                self._finish(None)
                return True
            return False
        return False


# 模块级单例
_picker = None


def get_picker():
    """返回全局唯一的拾取器实例。"""
    global _picker
    if _picker is None:
        _picker = Picker()
    return _picker
