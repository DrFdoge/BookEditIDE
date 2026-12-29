#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
脚本持久化与脚本文件读写。

1. **上次会话**：编辑器的脚本内容、脚本名、自动换行偏好自动保存到
   calibre 配置目录下的 ``plugins/bookedit_ide/last_session.json``。
   IDE 窗口关闭后再打开（甚至重启 calibre）时据此恢复上次的脚本，
   不依赖 QWebEngine 的 localStorage。
2. **脚本文件**：把编辑器里的脚本保存为本地 ``.py`` 文件，或从本地文件
   导入脚本。文件选择路径由 :mod:`ide.bridge` 用文件对话框获取，本模块
   只负责实际的读写。
"""

from __future__ import absolute_import, division, print_function, unicode_literals
from .i18n import _

import io
import json
import os
import time

from calibre.utils.config import config_dir


def base_dir():
    """插件配置目录：配置目录/plugins/bookedit_ide/"""
    d = os.path.join(config_dir, 'plugins', 'bookedit_ide')
    if not os.path.isdir(d):
        os.makedirs(d)
    return d


def session_path():
    return os.path.join(base_dir(), 'last_session.json')


def scripts_dir():
    """脚本文件对话框的默认目录：配置目录/plugins/bookedit_ide/scripts/"""
    d = os.path.join(base_dir(), 'scripts')
    if not os.path.isdir(d):
        os.makedirs(d)
    return d


# ---------------------------------------------------------------------------
# 上次会话（自动保存 / 恢复）
# ---------------------------------------------------------------------------

def load_last_script():
    """
    读取上次保存的会话。

    返回 ``{'ok': bool, 'code': str, 'name': str, 'line_wrapping': bool,
    'indent_guides': bool, 'path': str, 'saved': str}``；没有保存过时 ``ok=False``、``code=''``。
    """
    default = {'ok': False, 'code': '', 'name': _([{'kind': 'en', 'text': 'Untitled script.py'}, {'kind': 'zh_cn', 'text': '未命名脚本.py'}]),
               'line_wrapping': True, 'indent_guides': True,
               'path': '', 'saved': ''}
    try:
        with io.open(session_path(), 'r', encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get('code'), str):
            ans = dict(default)
            ans.update({
                'ok': True,
                'code': data.get('code') or '',
                'name': data.get('name') or _([{'kind': 'en', 'text': 'Untitled script.py'}, {'kind': 'zh_cn', 'text': '未命名脚本.py'}]),
                'line_wrapping': bool(data.get('line_wrapping', True)),
                'indent_guides': bool(data.get('indent_guides', True)),
                'path': data.get('path') or '',
                'saved': data.get('saved') or '',
            })
            return ans
    except Exception:
        pass
    return default


def save_last_script(code, name='', line_wrapping=True, path='', indent_guides=True):
    """保存当前会话（原子写入：先写临时文件再替换，避免写一半损坏）。"""
    data = {
        'code': code or '',
        'name': name or _([{'kind': 'en', 'text': 'Untitled script.py'}, {'kind': 'zh_cn', 'text': '未命名脚本.py'}]),
        'line_wrapping': bool(line_wrapping),
        'indent_guides': bool(indent_guides),
        'path': path or '',
        'saved': time.strftime('%Y-%m-%d %H:%M:%S'),
    }
    target = session_path()
    tmp = target + '.tmp'
    with io.open(tmp, 'w', encoding='utf-8') as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2))
    try:
        os.replace(tmp, target)
    except AttributeError:
        # Python 2 兼容（理论上不会走到）
        if os.path.exists(target):
            os.remove(target)
        os.rename(tmp, target)
    return True


# ---------------------------------------------------------------------------
# 脚本文件（保存 / 导入）
# ---------------------------------------------------------------------------

def read_script_file(path):
    """
    读取本地脚本文件，返回 ``{'ok': True, 'code': str, 'path': str, 'name': str}``。
    读取失败时返回 ``{'ok': False, 'error': '...'}``。
    """
    if not path:
        return {'ok': False, 'error': _([{'kind': 'en', 'text': 'Script file path not specified'}, {'kind': 'zh_cn', 'text': '未指定脚本文件路径'}])}
    if not os.path.isfile(path):
        return {'ok': False, 'error': _([{'kind': 'en', 'text': 'File does not exist: %s'}, {'kind': 'zh_cn', 'text': '文件不存在：%s'}]) % path}
    try:
        with io.open(path, 'r', encoding='utf-8-sig') as f:
            code = f.read()
    except UnicodeDecodeError:
        try:
            with io.open(path, 'r', encoding='gbk') as f:
                code = f.read()
        except Exception as e:
            return {'ok': False, 'error': _([{'kind': 'en', 'text': 'Cannot decode script file (please use UTF-8 encoding): %s'}, {'kind': 'zh_cn', 'text': '无法解码脚本文件（请使用 UTF-8 编码）：%s'}]) % e}
    except Exception as e:
        return {'ok': False, 'error': _([{'kind': 'en', 'text': 'Failed to read script file: %s'}, {'kind': 'zh_cn', 'text': '读取脚本文件失败：%s'}]) % e}
    return {'ok': True, 'code': code, 'path': path, 'name': os.path.basename(path)}


def write_script_file(path, code):
    """
    把脚本写入本地文件（UTF-8）。路径没有 .py 后缀时自动补上。
    返回 ``{'ok': True, 'path': str, 'name': str}``。
    """
    if not path:
        return {'ok': False, 'error': _([{'kind': 'en', 'text': 'Save path not specified'}, {'kind': 'zh_cn', 'text': '未指定保存路径'}])}
    if not os.path.splitext(path)[1]:
        path = path + '.py'
    parent = os.path.dirname(os.path.abspath(path))
    if parent and not os.path.isdir(parent):
        try:
            os.makedirs(parent)
        except Exception:
            pass
    try:
        with io.open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(code or '')
    except Exception as e:
        return {'ok': False, 'error': _([{'kind': 'en', 'text': 'Failed to save script file: %s'}, {'kind': 'zh_cn', 'text': '保存脚本文件失败：%s'}]) % e}
    return {'ok': True, 'path': path, 'name': os.path.basename(path)}
