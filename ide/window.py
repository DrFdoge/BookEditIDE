#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
IDE 主窗口。

用 ``QWebEngineView`` 承载 ``ui/index.html``（CodeMirror 代码编辑器的 Web IDE），
通过 ``QWebChannel`` 与 Python 端的 :class:`ide.bridge.Bridge` 双向通信。

前端资源来源：插件既可能是开发目录，也可能是 calibre 打包后的 zip 文件
（``plugin.plugin_path``）。后一种情况下，这里会把 zip 中的 ``ui/`` 目录解压到
calibre 配置目录下的缓存文件夹，再用 ``file://`` 加载 —— 因为 QWebEngine 的
自定义 URL scheme 必须在 QApplication 创建前注册，而插件是在应用运行后才加载的。
"""

from __future__ import absolute_import, division, print_function, unicode_literals

import hashlib
import json
import os
import shutil
import sys
import zipfile

from .qt_compat import (
    QTimer, QUrl, QVBoxLayout, QWebChannel, QWebEnginePage, QWebEngineProfile,
    QWebEngineSettings, QWebEngineUrlRequestInterceptor, QWebEngineView, QWidget,
)

from calibre.utils.config import config_dir

from . import bridge as bridge_module
from .i18n import _

WINDOW_TITLE = 'BookEdit IDE'

_ide_window = None


# ---------------------------------------------------------------------------
# 前端资源定位 / 解压
# ---------------------------------------------------------------------------

def _cache_root():
    """插件缓存目录：配置目录/plugins/bookedit_ide/ui/"""
    return os.path.join(config_dir, 'plugins', 'bookedit_ide', 'ui')


def find_plugin_path(plugin=None):
    """
    返回插件的 zip 路径（如果插件是打包安装的），否则返回 None。
    """
    if plugin is not None:
        return getattr(plugin, 'plugin_path', None)
    try:
        from calibre.customize.ui import find_plugin
        p = find_plugin('BookEdit IDE')
        if p is None:
            # 尝试按插件类查找
            from calibre.customize.ui import _initialized_plugins
            for cand in _initialized_plugins:
                if type(cand).__name__ == 'BookEditIDEPlugin':
                    p = cand
                    break
        if p is not None:
            return getattr(p, 'plugin_path', None)
    except Exception:
        pass
    return None


def extract_ui_resources(plugin=None):
    """
    确保前端资源在磁盘上可用，返回可以 file:// 加载的 ui 目录绝对路径。

    - 开发目录运行时：直接返回包旁边的 ``ui/`` 目录；
    - zip 安装运行时：把 ``ui/`` 解压到缓存目录（按 zip 内容哈希分版本）。
    """
    plugin_path = find_plugin_path(plugin)
    if plugin_path and os.path.exists(plugin_path) and zipfile.is_zipfile(plugin_path):
        with open(plugin_path, 'rb') as f:
            digest = hashlib.sha1(f.read()).hexdigest()[:12]
        dest = os.path.join(_cache_root(), digest)
        stamp = os.path.join(dest, '.extracted')
        if os.path.exists(stamp) and os.path.isdir(dest):
            return dest
        # 清理旧版本缓存
        root = _cache_root()
        if os.path.isdir(root):
            for name in os.listdir(root):
                old = os.path.join(root, name)
                if old != dest and os.path.isdir(old):
                    shutil.rmtree(old, ignore_errors=True)
        if os.path.isdir(dest):
            shutil.rmtree(dest, ignore_errors=True)
        os.makedirs(dest)
        with zipfile.ZipFile(plugin_path) as zf:
            for info in zf.infolist():
                if not info.filename.startswith('ui/') or info.is_dir():
                    continue
                rel = info.filename[len('ui/'):]
                if not rel or '..' in rel.split('/'):
                    continue
                target = os.path.join(dest, *rel.split('/'))
                parent = os.path.dirname(target)
                if not os.path.isdir(parent):
                    os.makedirs(parent)
                with zf.open(info) as src, open(target, 'wb') as out:
                    shutil.copyfileobj(src, out)
        with open(stamp, 'w') as f:
            f.write(digest)
        return dest
    # 开发目录运行：包目录的上一级就是插件根目录
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.normpath(os.path.join(here, '..', 'ui'))


# ---------------------------------------------------------------------------
# 页面与网络拦截
# ---------------------------------------------------------------------------

class IdePage(QWebEnginePage):
    """自定义页面：把 JS 控制台消息转到 Python 标准输出，便于排查前端问题。"""

    def __init__(self, profile, parent=None):
        QWebEnginePage.__init__(self, profile, parent)

    def javaScriptConsoleMessage(self, level, msg, linenumber, source_id):
        try:
            sys.stdout.write('[BookEditIDE %s:%s] %s\n' % (os.path.basename(str(source_id)), linenumber, msg))
            sys.stdout.flush()
        except Exception:
            pass


class NetworkInterceptor(QWebEngineUrlRequestInterceptor):
    """只允许加载本地 file:// 资源，拒绝一切外部网络请求。"""

    def interceptRequest(self, info):
        try:
            url = info.requestUrl()
            if url.scheme() not in ('file', 'data', 'about', 'blob'):
                info.block(True)
        except Exception:
            pass


class _PageHolder(QWidget):
    """持有页面对象的容器（QWebEnginePage 必须保持引用，否则会被回收）。"""


# ---------------------------------------------------------------------------
# IDE 主窗口
# ---------------------------------------------------------------------------

def _create_profile():
    """创建（或复用）IDE 专用的离屏配置。"""
    profile = _create_profile.cache
    if profile is not None:
        return profile
    profile = QWebEngineProfile()  # 无父对象：离屏配置，不落盘缓存
    profile.setHttpUserAgent('BookEditIDE/1.0')
    s = profile.settings()
    # 枚举使用作用域写法（Qt 6 / PyQt6 只支持这种写法，PyQt5 5.14 也兼容）
    wa = QWebEngineSettings.WebAttribute
    s.setAttribute(wa.JavascriptEnabled, True)
    s.setAttribute(wa.PluginsEnabled, False)
    s.setAttribute(wa.JavascriptCanOpenWindows, False)
    s.setAttribute(wa.LocalContentCanAccessFileUrls, True)
    s.setAttribute(wa.LocalContentCanAccessRemoteUrls, False)
    s.setDefaultTextEncoding('utf-8')
    interceptor = None
    try:
        interceptor = NetworkInterceptor()
        profile.setUrlRequestInterceptor(interceptor)
    except Exception:
        interceptor = None
    _create_profile.cache = profile
    # 保持拦截器引用，避免被 Python 垃圾回收后 C++ 侧悬空
    _create_profile.cache_interceptor = interceptor
    return profile


_create_profile.cache = None
_create_profile.cache_interceptor = None


class IdeWindow(QWidget):
    """承载 Web IDE 的独立窗口。"""

    def __init__(self, plugin=None, parent=None):
        QWidget.__init__(self, parent)
        self.plugin = plugin
        self.setWindowTitle(WINDOW_TITLE)
        self.resize(1280, 820)
        self.setMinimumSize(900, 600)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        ui_dir = extract_ui_resources(plugin)
        self.ui_dir = ui_dir

        profile = _create_profile()
        self.page = IdePage(profile, self)
        self.view = QWebEngineView(self)
        self.view.setPage(self.page)
        layout.addWidget(self.view)

        # 桥接对象：parent 设为窗口，保证生命周期与窗口一致
        self.bridge = bridge_module.Bridge(self)
        self.channel = QWebChannel(self.page)
        self.channel.registerObject('bridge', self.bridge)
        # worldId 显式传 0（主世界），兼容 Qt 5 / Qt 6 的 setWebChannel 签名
        try:
            self.page.setWebChannel(self.channel, 0)
        except TypeError:
            self.page.setWebChannel(self.channel)

        # 页面加载完成后把当前脚本语言等配置告知前端（可选，前端有默认值）
        self.page.loadFinished.connect(self._on_load_finished)

        index = QUrl.fromLocalFile(os.path.join(ui_dir, 'index.html'))
        missing = not os.path.exists(os.path.join(ui_dir, 'index.html'))
        if missing:
            self.page.setHtml(
                _([{'kind': 'en', 'text': '<html><body style="background:#1e1e1e;color:#ddd;font-family:sans-serif;padding:20px"><h3>BookEdit IDE Front-end resource missing </h3><p> not found %s. Please reinstall the plugin, or ensure the plugin directory contains ui/index.html. </p></body></html>'}, {'kind': 'zh_cn', 'text': '<html><body style="background:#1e1e1e;color:#ddd;font-family:sans-serif;padding:20px"><h3>BookEdit IDE 前端资源缺失</h3><p>未找到 %s。请重新安装插件，或确认插件目录中包含 ui/index.html。</p></body></html>'}]) % index.toString())
        else:
            # 用 file:// 加载时附带一个查询串，避免 WebEngine 使用旧缓存
            self.page.load(index)

    def _on_load_finished(self, ok):
        if not ok:
            print(_([{'kind': 'en', 'text': 'BookEdit IDE: Front-end page load failed:'}, {'kind': 'zh_cn', 'text': 'BookEdit IDE: 前端页面加载失败：'}]), os.path.join(self.ui_dir, 'index.html'))

    def closeEvent(self, ev):
        # 关闭窗口时：结束元素拾取与调试会话。
        # 注意：不要在这里 deleteLater 页面 —— 之前那样做会导致再次点击
        # 「BookEdit IDE」时 show_ide 复用同一个窗口，但页面已被销毁，界面白屏。
        # 现在关闭只是隐藏窗口，页面与脚本状态保持不变；show_ide 再次显示
        # 即可恢复到关闭前的脚本。若脚本从未保存过，再通过 last_session
        # 文件在重启 calibre 后也能恢复。
        try:
            from . import inspector
            p = inspector.get_picker()
            if p.is_active():
                p.cancel()
        except Exception:
            pass
        try:
            self.bridge._picker_active = False
        except Exception:
            pass
        # 关闭前同步把会话（脚本内容/名称/换行偏好/关联路径）写入 last_session.json。
        # 前端平时是防抖保存（400ms），刚改完立刻关窗口可能来不及写入，这里补一次。
        self._flush_session()
        QWidget.closeEvent(self, ev)

    def _flush_session(self):
        """从页面同步取回当前脚本并保存为上次会话（失败时静默忽略）。"""
        try:
            from .qt_compat import QEventLoop
            box = {}
            loop = QEventLoop()

            def _cb(val):
                box['val'] = val
                loop.quit()

            self.page.runJavaScript(
                '(function(){ try { var s = window.__ideState && window.__ideState();'
                ' if (!s || !s.cm) return "";'
                ' return JSON.stringify({code: s.cm.getValue(), name: s.scriptName || "",'
                ' wrap: s.lineWrapping ? "1" : "0", path: s.currentPath || "",'
                ' indent: s.indentGuides ? "1" : "0"}); }'
                ' catch (e) { return ""; } })()', _cb)
            QTimer.singleShot(2000, loop.quit)
            # PyQt5 提供 exec_()，PyQt6 只保留 exec()
            run = getattr(loop, 'exec', None) or getattr(loop, 'exec_', None)
            if run is not None:
                run()
            raw = box.get('val')
            if not raw:
                return
            data = json.loads(raw) if isinstance(raw, str) else raw
            if isinstance(data, dict):
                from . import scripts
                scripts.save_last_script(
                    data.get('code') or '', data.get('name') or '',
                    str(data.get('wrap', '1')) == '1', data.get('path') or '',
                    str(data.get('indent', '1')) == '1')
        except Exception:
            pass


def show_ide(plugin=None):
    """打开（或激活）全局唯一的 IDE 窗口。"""
    global _ide_window
    if _ide_window is not None:
        try:
            _ide_window.show()
            _ide_window.raise_()
            _ide_window.activateWindow()
            return _ide_window
        except Exception:
            _ide_window = None
    _ide_window = IdeWindow(plugin=plugin)
    _ide_window.show()
    _ide_window.raise_()
    _ide_window.activateWindow()
    return _ide_window


def close_ide():
    """关闭 IDE 窗口（供测试/插件卸载使用）。"""
    global _ide_window
    if _ide_window is not None:
        try:
            _ide_window.close()
            _ide_window.deleteLater()
        except Exception:
            pass
        _ide_window = None
