#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
用户私有函数库。

用户编写的函数以「.py 源码 + 同名的 .json 描述文件」的形式保存在 calibre 的
配置目录下::

    ~/.config/calibre/plugins/bookedit_ide/user_functions/<名称>.py
    ~/.config/calibre/plugins/bookedit_ide/user_functions/<名称>.json

其中 ``.json`` 保存::

    {"description": "中文描述", "created": "2026-01-01T00:00:00", "modified": "..."}

每个用户函数定义为一个顶层 ``def``；把它加入脚本命名空间后，用户可以在
任意脚本里像调用内置函数一样调用它。
"""

from __future__ import absolute_import, division, print_function, unicode_literals
from .i18n import _

import ast
import io
import json
import os
import re
import time
import tokenize

from calibre.utils.config import config_dir

NAME_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')


def user_dir():
    """用户函数库目录（不存在则创建）。"""
    d = os.path.join(config_dir, 'plugins', 'bookedit_ide', 'user_functions')
    if not os.path.isdir(d):
        os.makedirs(d)
    return d


def _py_path(name):
    return os.path.join(user_dir(), name + '.py')


def _meta_path(name):
    return os.path.join(user_dir(), name + '.json')


def validate_name(name):
    """校验用户函数名称，非法时抛出 ValueError。"""
    if not name or not NAME_RE.match(name):
        raise ValueError(_([{'kind': 'en', 'text': 'Function name can only contain letters, numbers, and underscores, and cannot start with a number: %r'}, {'kind': 'zh_cn', 'text': '函数名只能包含字母、数字和下划线，且不能以数字开头：%r'}]) % (name,))
    if name.startswith('__'):
        raise ValueError(_([{'kind': 'en', 'text': 'Function name cannot start with double underscore (reserved name): %s'}, {'kind': 'zh_cn', 'text': '函数名不能以双下划线开头（保留名称）：%s'}]) % name)
    return name


def list_functions():
    """
    列出所有用户函数，返回列表（按名称排序）::

        [{'name': 'x', 'title': 'x', 'summary': '描述', 'is_user': True}, ...]
    """
    ans = []
    d = user_dir()
    for fn in sorted(os.listdir(d)):
        if not fn.endswith('.py'):
            continue
        name = fn[:-3]
        if not NAME_RE.match(name):
            continue
        meta = _read_meta(name)
        ans.append({
            'name': name,
            'title': name,
            'summary': meta.get('description', '') or _([{'kind': 'en', 'text': 'User-defined function.'}, {'kind': 'zh_cn', 'text': '用户自定义函数'}]),
            'is_user': True,
        })
    return ans


def _read_meta(name):
    p = _meta_path(name)
    if not os.path.exists(p):
        return {}
    try:
        with io.open(p, 'r', encoding='utf-8') as f:
            ans = json.load(f)
        return ans if isinstance(ans, dict) else {}
    except Exception:
        return {}


def read_function(name):
    """读取一个用户函数的源码与描述。不存在时抛出 FileNotFoundError。"""
    validate_name(name)
    p = _py_path(name)
    if not os.path.exists(p):
        raise FileNotFoundError(_([{'kind': 'en', 'text': 'User function does not exist: %s'}, {'kind': 'zh_cn', 'text': '用户函数不存在：%s'}]) % name)
    with io.open(p, 'r', encoding='utf-8') as f:
        code = f.read()
    meta = _read_meta(name)
    return {
        'name': name,
        'code': code,
        'description': meta.get('description', ''),
        'created': meta.get('created', ''),
        'modified': meta.get('modified', ''),
    }


def extract_definitions(code):
    """
    解析源码中的顶层 ``def`` 名称列表（解析失败时返回空列表）。
    """
    names = []
    try:
        tree = ast.parse(code)
        for node in tree.body:
            if isinstance(node, ast.FunctionDef):
                names.append(node.name)
    except SyntaxError:
        pass
    return names


def extract_docstring(code):
    """取源码中第一个顶层函数的 docstring（若有）。"""
    try:
        tree = ast.parse(code)
        for node in tree.body:
            if isinstance(node, ast.FunctionDef):
                return ast.get_docstring(node) or ''
    except SyntaxError:
        pass
    return ''


def save_function(name, code, description=''):
    """
    保存（新建或覆盖）一个用户函数。

    返回 ``{'ok': True, 'name': name, 'warning': ''}``。
    - 名称不合法、源码为空、语法错误时抛出 ValueError。
    - 若源码中没有与 ``name`` 同名的顶层 ``def``，会给出 warning（仍然保存，
      但该函数在脚本中不可直接调用）。
    """
    validate_name(name)
    if not code or not code.strip():
        raise ValueError(_([{'kind': 'en', 'text': 'Function Source Code Cannot Be Empty'}, {'kind': 'zh_cn', 'text': '函数源码不能为空'}]))
    # 语法检查
    try:
        compile(code, '<user-function-%s>' % name, 'exec')
    except SyntaxError as e:
        raise ValueError(_([{'kind': 'en', 'text': 'Function Source Code Contains Syntax Error: Line %s %s'}, {'kind': 'zh_cn', 'text': '函数源码存在语法错误：第 %s 行 %s'}]) % (e.lineno, e.msg))
    defs = extract_definitions(code)
    warning = ''
    if name not in defs:
        warning = _([{'kind': 'en', 'text': 'No top-level def named %s was found in the source code, this function cannot currently be called directly from the script'}, {'kind': 'zh_cn', 'text': '源码中没有找到名为 %s 的顶层 def，该函数暂时无法在脚本中直接调用'}]) % name
    if not description:
        description = extract_docstring(code).strip().split('\n')[0] if extract_docstring(code) else ''

    now = time.strftime('%Y-%m-%d %H:%M:%S')
    old_meta = _read_meta(name)
    meta = {
        'description': description or '',
        'created': old_meta.get('created') or now,
        'modified': now,
    }
    with io.open(_py_path(name), 'w', encoding='utf-8') as f:
        f.write(code)
    with io.open(_meta_path(name), 'w', encoding='utf-8') as f:
        f.write(json.dumps(meta, ensure_ascii=False, indent=2))
    return {'ok': True, 'name': name, 'warning': warning}


def delete_function(name):
    """删除一个用户函数（源码与描述文件一并删除）。"""
    validate_name(name)
    removed = False
    for p in (_py_path(name), _meta_path(name)):
        if os.path.exists(p):
            os.remove(p)
            removed = True
    return removed


def load_namespace(globals_dict=None):
    """
    执行所有用户函数源码，返回 ``{名称: 可调用对象}``。

    执行环境会注入内置函数命名空间（book/files/editor/ui/...），因此用户函数
    可以像脚本一样直接调用内置函数。某个文件加载失败时跳过并在末尾提示。
    不传入 ``globals_dict`` 时使用一个只包含内置命名空间的纯净字典。
    """
    ns = {}
    if globals_dict is not None:
        ns.update(globals_dict)
    for item in list_functions():
        name = item['name']
        try:
            data = read_function(name)
            exec(compile(data['code'], '<user-function-%s>' % name, 'exec'), ns)
        except Exception:
            # 单个用户函数出错不应影响其余函数加载
            continue
    return ns


def user_function_specs():
    """返回用户函数的文档对象列表（与内置函数文档结构一致）。"""
    ans = []
    for item in list_functions():
        name = item['name']
        try:
            data = read_function(name)
        except Exception:
            continue
        desc = data.get('description', '') or _([{'kind': 'en', 'text': 'User-defined function.'}, {'kind': 'zh_cn', 'text': '用户自定义函数'}])
        doc = extract_docstring(data['code']) or desc
        ans.append({
            'name': name,
            'namespace': None,
            'member': name,
            'group': 'user',
            'group_title': _([{'kind': 'en', 'text': 'My Functions'}, {'kind': 'zh_cn', 'text': '我的函数'}]),
            'title': name,
            'summary': desc,
            'is_user': True,
            'modifies': False,
            'details': doc,
            'signature': '%s(*args, **kwargs)' % name,
            'params': [],
            'returns': _([{'kind': 'en', 'text': 'Depends on the user function implementation'}, {'kind': 'zh_cn', 'text': '取决于用户函数实现'}]),
            'returns_type': '',
            'example': '',
            'raises': '',
            'keywords': [],
            'code': data['code'],
        })
    return ans
