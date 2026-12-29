#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
JS <-> Python 桥接对象（QWebChannel）。

前端（Web IDE）通过 ``window.qtBridge`` 调用这里的槽函数，后端通过信号把
结果推回给前端。所有方法的返回值都是 JSON 字符串（QWebChannel 对复杂类型
支持有限，统一用字符串最稳妥）。

槽函数（JS 调用，最后一个参数为回调）::

    get_catalog(cb)                         -> 函数库目录 JSON
    get_doc(name, cb)                       -> 单个函数的完整文档 JSON
    get_module_members(name, cb)            -> 模块/命名空间/对象的成员列表 JSON
    run_code(code, run_id)                  -> 立即返回 {"ok": true}
    start_pick()                            -> 开始元素拾取
    cancel_pick()                           -> 取消元素拾取
    do_action(selector, action, arg, cb)    -> 执行控件动作，返回结果 JSON
    get_state(cb)                           -> 当前状态 JSON
    save_user_function(name, code, desc, cb)
    delete_user_function(name, cb)
    read_user_function(name, cb)
    get_samples(cb)
    get_last_script(cb)                     -> 上次会话（脚本内容/名称/换行偏好）
    save_last_script(code, name, wrap, path, indent_guides, cb)  -> 保存上次会话
    import_script_dialog(cb)                -> 文件对话框选择并读取脚本文件
    export_script_dialog(code, name, cb)    -> 文件对话框保存脚本文件
    open_script_file(path, cb) / save_script_file(path, code, cb)
    get_language(cb)                        -> 当前界面语言与可选语言列表 JSON
    set_language(lang, cb)                  -> 切换界面语言，返回结果 JSON

信号（Python 发给 JS）::

    run_finished(payload_json)   脚本执行结束
    pick_hover(payload_json)     拾取时鼠标悬停（节流）
    pick_finished(payload_json)  拾取结束（选中或取消）
    state_changed(payload_json)  书籍/文件状态发生变化
"""

from __future__ import absolute_import, division, print_function, unicode_literals

import json
import os
import traceback

from .qt_compat import QFileDialog, QObject, QTimer, pyqtSignal, pyqtSlot

from . import catalog, i18n, inspector, runtime, samples, scripts, selector, userscripts
from .i18n import _

def _truthy(value):
    """把 JS 传来的 '1'/'0'/'true'/'false' 等统一转成 bool。"""
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in ('1', 'true', 'yes', 'on')

def _localize(obj):
    """递归把 LocalizedText 按当前界面语言转成普通字符串。"""
    if isinstance(obj, i18n.LocalizedText):
        return i18n.retranslate(obj)
    if isinstance(obj, dict):
        return {k: _localize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_localize(v) for v in obj]
    return obj


def _dumps(obj):
    """把对象序列化为 JSON 字符串（中文不转义）。"""
    try:
        return json.dumps(_localize(obj), ensure_ascii=False, default=str)
    except Exception:
        return json.dumps({'ok': False, 'error': _([{'kind': 'en', 'text': 'Result cannot be serialized to JSON'}, {'kind': 'zh_cn', 'text': '结果无法序列化为 JSON'}])})

class Bridge(QObject):
    """供前端调用的桥接对象。"""

    run_finished = pyqtSignal(str)
    pick_hover = pyqtSignal(str)
    pick_finished = pyqtSignal(str)
    state_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        QObject.__init__(self, parent)
        self._last_state = None
        self._picker_active = False
        # 拾取悬停节流时间戳
        self._last_hover_emit = 0.0
        # 脚本文件对话框的起始目录（记住上次选择）
        self._last_script_dir = ''
        # 预先加载函数库，尽早暴露加载错误
        try:
            catalog.load_functions()
        except Exception:
            traceback.print_exc()

    # ---- 界面语言 -------------------------------------------------------
    @pyqtSlot(result=str)
    def get_language(self):
        """返回当前界面语言、可选语言列表与语言显示名。"""
        try:
            languages = []
            for code in i18n.LANGUAGES:
                languages.append({
                    'kind': code,
                    'name': i18n.LANGUAGE_NAMES.get(code, code),
                })
            return _dumps({
                'ok': True,
                'language': i18n.current_language(),
                'languages': languages,
            })
        except Exception:
            return _dumps({'ok': False, 'language': i18n.DEFAULT_LANGUAGE,
                           'languages': [], 'error': traceback.format_exc()})

    @pyqtSlot(str, result=str)
    def set_language(self, lang):
        """切换界面语言（立即生效并写入配置文件）。"""
        try:
            code = i18n.set_language(lang)
            return _dumps({'ok': True, 'language': code})
        except Exception:
            return _dumps({'ok': False, 'language': i18n.current_language(),
                           'error': traceback.format_exc()})

    # ---- 函数库 / 文档 -------------------------------------------------
    @pyqtSlot(result=str)
    def get_catalog(self):
        """返回函数库目录。"""
        try:
            return _dumps(catalog.get_catalog())
        except Exception:
            return _dumps({'groups': [], 'user_functions': [],
                           'load_errors': [traceback.format_exc()]})

    @pyqtSlot(str, result=str)
    def get_doc(self, name):
        """返回某个函数的完整文档。"""
        try:
            return _dumps(catalog.get_doc(name))
        except Exception:
            return _dumps({'error': _([{'kind': 'en', 'text': 'Failed to read function documentation:'}, {'kind': 'zh_cn', 'text': '读取函数文档失败：'}]) + traceback.format_exc()})

    @pyqtSlot(str, result=str)
    def get_module_members(self, name):
        """返回模块 / 内置命名空间 / 对象的成员列表（供导入模块后的补全）。"""
        try:
            return _dumps(catalog.get_module_members(name))
        except Exception:
            return _dumps({'ok': False, 'name': name,
                           'error': _([{'kind': 'en', 'text': 'Failed to read module members:'}, {'kind': 'zh_cn', 'text': '读取模块成员失败：'}]) + traceback.format_exc(),
                           'members': []})

    # ---- 脚本执行 ------------------------------------------------------
    @pyqtSlot(str, str, result=str)
    def run_code(self, code, run_id):
        """执行脚本；执行结束后通过 run_finished 信号把结果推给前端。"""
        from . import runner
        try:
            result = runner.execute(code or '')
        except Exception:
            result = {
                'ok': False, 'stdout': '', 'stderr': '',
                'result': '', 'error': _([{'kind': 'en', 'text': 'Internal error of the execution engine'}, {'kind': 'zh_cn', 'text': '执行引擎内部错误'}]),
                'traceback': traceback.format_exc(), 'duration': 0.0,
                'warnings': [],
            }
        result['id'] = run_id
        payload = _dumps(result)

        def emit_result():
            try:
                self.run_finished.emit(payload)
            except RuntimeError:
                # 桥接对象已被销毁（IDE 窗口已关闭）
                pass

        # 用事件循环异步发出，确保 JS 侧的调用先返回
        QTimer.singleShot(0, emit_result)
        return _dumps({'ok': True})

    # ---- 元素审查（拾取） ----------------------------------------------
    @pyqtSlot(result=str)
    def start_pick(self):
        """进入元素拾取模式。"""
        if self._picker_active:
            return _dumps({'ok': True, 'already': True})
        try:
            picker = inspector.get_picker()
            self._picker_active = True

            # 把 IDE 窗口暂时最小化，让 bookedit 主窗口露出来供用户点击；
            # 拾取结束后在 on_finish 里恢复。
            ide_window = self.parent()
            if ide_window is not None and hasattr(ide_window, 'isVisible') and ide_window.isVisible():
                try:
                    ide_window.showMinimized()
                except Exception:
                    pass
            try:
                gui = runtime.require_gui()
                gui.raise_()
                gui.activateWindow()
            except Exception:
                pass

            def restore_ide():
                if ide_window is not None:
                    try:
                        ide_window.showNormal()
                        ide_window.raise_()
                        ide_window.activateWindow()
                    except Exception:
                        pass

            def on_hover(desc):
                # 节流：每 80ms 最多发送一次悬停信息
                import time as _time
                now = _time.time()
                if now - self._last_hover_emit < 0.08:
                    return
                self._last_hover_emit = now
                try:
                    self.pick_hover.emit(_dumps({'element': desc}))
                except RuntimeError:
                    pass

            def on_finish(desc):
                self._picker_active = False
                restore_ide()
                payload = {'cancelled': desc is None, 'element': desc}
                try:
                    self.pick_finished.emit(_dumps(payload))
                except RuntimeError:
                    pass

            picker.start(on_finish=on_finish, on_hover=on_hover,
                         ignore_widget=ide_window)
            return _dumps({'ok': True})
        except Exception:
            self._picker_active = False
            return _dumps({'ok': False, 'error': traceback.format_exc()})

    @pyqtSlot(result=str)
    def cancel_pick(self):
        """取消元素拾取模式。"""
        try:
            if self._picker_active or inspector.get_picker().is_active():
                inspector.get_picker().cancel()
            self._picker_active = False
            return _dumps({'ok': True})
        except Exception:
            return _dumps({'ok': False, 'error': traceback.format_exc()})

    # ---- 控件动作 ------------------------------------------------------
    @pyqtSlot(str, str, str, result=str)
    def do_action(self, selector_text, action, arg):
        """对选择器定位到的控件执行动作。"""
        try:
            obj = selector.find(selector_text, required=True)
            detail = selector.perform(obj, action or 'click', arg)
            return _dumps({'ok': True, 'detail': detail})
        except Exception as e:
            msg = str(e) if isinstance(e, runtime.IdeError) else (
                '%s: %s' % (type(e).__name__, e))
            return _dumps({'ok': False, 'error': msg})

    # ---- 状态 ----------------------------------------------------------
    def _compute_state(self):
        info = app_info = runtime.get_container(required=False)
        title = path = ''
        book_open = info is not None
        if book_open:
            try:
                title = str(info.mi.title or '')
            except Exception:
                title = ''
            try:
                path = info.path_to_ebook or ''
            except Exception:
                path = ''
        from calibre.constants import __version__
        from calibre.utils.config import config_dir
        return {
            'book_open': bool(book_open),
            'book_title': title,
            'book_path': path,
            'current_file': runtime.current_file_name() or '',
            'calibre_version': __version__,
            'calibre_dir': config_dir,
        }

    @pyqtSlot(result=str)
    def get_state(self):
        """返回当前状态；状态有变化时顺带发出 state_changed 信号。"""
        try:
            state = self._compute_state()
            if state != self._last_state:
                self._last_state = state
                payload = _dumps(state)
                QTimer.singleShot(0, lambda: self._emit_state(payload))
            return _dumps(state)
        except Exception:
            return _dumps({'book_open': False, 'book_title': '', 'book_path': '',
                           'current_file': '', 'calibre_version': '', 'calibre_dir': ''})

    def _emit_state(self, payload):
        try:
            self.state_changed.emit(payload)
        except RuntimeError:
            pass

    # ---- 我的函数（用户私有函数库） ------------------------------------
    @pyqtSlot(str, str, str, result=str)
    def save_user_function(self, name, code, description):
        """保存（新建/覆盖）一个用户函数。"""
        try:
            res = userscripts.save_function(name, code, description or '')
            return _dumps(res)
        except Exception as e:
            return _dumps({'ok': False, 'error': str(e)})

    @pyqtSlot(str, result=str)
    def delete_user_function(self, name):
        """删除一个用户函数。"""
        try:
            removed = userscripts.delete_function(name)
            return _dumps({'ok': True, 'removed': bool(removed)})
        except Exception as e:
            return _dumps({'ok': False, 'error': str(e)})

    @pyqtSlot(str, result=str)
    def read_user_function(self, name):
        """读取一个用户函数的源码与描述。"""
        try:
            data = userscripts.read_function(name)
            data['ok'] = True
            return _dumps(data)
        except Exception as e:
            return _dumps({'ok': False, 'error': str(e)})

    # ---- 示例 ----------------------------------------------------------
    @pyqtSlot(result=str)
    def get_samples(self):
        """返回内置示例脚本列表。"""
        try:
            return _dumps({'samples': samples.get_samples()})
        except Exception:
            return _dumps({'samples': []})

    # ---- 上次会话（关闭后重新打开仍保持脚本） --------------------------
    @pyqtSlot(result=str)
    def get_last_script(self):
        """读取上次会话（脚本内容、名称、换行偏好、关联文件路径）。"""
        try:
            return _dumps(scripts.load_last_script())
        except Exception:
            return _dumps({'ok': False, 'code': '', 'name': _([{'kind': 'en', 'text': 'Untitled script.py'}, {'kind': 'zh_cn', 'text': '未命名脚本.py'}]),
                           'line_wrapping': True, 'path': '', 'saved': ''})

    @pyqtSlot(str, str, str, str, str, result=str)
    def save_last_script(self, code, name, line_wrapping, path, indent_guides):
        """保存上次会话（脚本内容、名称、换行/缩进参考线偏好、关联文件路径）。"""
        try:
            scripts.save_last_script(code or '', name or '',
                                     _truthy(line_wrapping), path or '',
                                     _truthy(indent_guides))
            return _dumps({'ok': True})
        except Exception:
            return _dumps({'ok': False, 'error': traceback.format_exc()})

    # ---- 脚本文件对话框（保存 / 导入） ---------------------------------
    def _dialog_dir(self):
        if self._last_script_dir and os.path.isdir(self._last_script_dir):
            return self._last_script_dir
        return scripts.scripts_dir()

    @pyqtSlot(result=str)
    def import_script_dialog(self):
        """弹出文件对话框，读取用户选择的脚本文件。"""
        try:
            path, _selected = QFileDialog.getOpenFileName(
                self.parent(), _([{'kind': 'en', 'text': 'Import script'}, {'kind': 'zh_cn', 'text': '导入脚本'}]), self._dialog_dir(),
                _([{'kind': 'en', 'text': 'Python Script (*.py);;All Files (*)'}, {'kind': 'zh_cn', 'text': 'Python 脚本 (*.py);;所有文件 (*)'}]))
            if not path:
                return _dumps({'ok': False, 'cancelled': True})
            res = scripts.read_script_file(path)
            if res.get('ok'):
                self._last_script_dir = os.path.dirname(path)
            return _dumps(res)
        except Exception:
            return _dumps({'ok': False, 'error': traceback.format_exc()})

    @pyqtSlot(str, str, result=str)
    def export_script_dialog(self, code, suggested_name):
        """弹出文件对话框，把脚本保存到用户选择的文件。"""
        try:
            name = os.path.basename((suggested_name or '').strip()) or 'script.py'
            if not name.lower().endswith('.py'):
                name += '.py'
            initial = os.path.join(self._dialog_dir(), name)
            path, _selected = QFileDialog.getSaveFileName(
                self.parent(), _([{'kind': 'en', 'text': 'Save Script'}, {'kind': 'zh_cn', 'text': '保存脚本'}]), initial,
                _([{'kind': 'en', 'text': 'Python Script (*.py);;All Files (*)'}, {'kind': 'zh_cn', 'text': 'Python 脚本 (*.py);;所有文件 (*)'}]))
            if not path:
                return _dumps({'ok': False, 'cancelled': True})
            res = scripts.write_script_file(path, code or '')
            if res.get('ok'):
                self._last_script_dir = os.path.dirname(res['path'])
            return _dumps(res)
        except Exception:
            return _dumps({'ok': False, 'error': traceback.format_exc()})

    @pyqtSlot(str, result=str)
    def open_script_file(self, path):
        """不弹对话框，直接读取指定路径的脚本文件（供测试/快捷调用）。"""
        try:
            res = scripts.read_script_file(path)
            if res.get('ok'):
                self._last_script_dir = os.path.dirname(path)
            return _dumps(res)
        except Exception:
            return _dumps({'ok': False, 'error': traceback.format_exc()})

    @pyqtSlot(str, str, result=str)
    def save_script_file(self, path, code):
        """不弹对话框，直接把脚本写到指定路径（供测试/快捷调用）。"""
        try:
            res = scripts.write_script_file(path, code or '')
            if res.get('ok'):
                self._last_script_dir = os.path.dirname(res['path'])
            return _dumps(res)
        except Exception:
            return _dumps({'ok': False, 'error': traceback.format_exc()})

