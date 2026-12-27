#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
函数库目录：把注册表中的函数与文档整理成前端所需的 JSON 结构。

前端调用 :func:`get_catalog` 拿到全部函数列表（用于左侧函数库树、补全），
鼠标悬停/补全选中时调用 :func:`get_doc` 拿到完整文档（用于右侧面板与弹出卡片）。
"""

from __future__ import absolute_import, division, print_function, unicode_literals

import importlib
import json
import threading

from . import registry, userscripts

# 函数实现模块的加载状态（只加载一次）
_loaded = False
_load_errors = []
_load_lock = threading.Lock()

# 函数实现模块清单。新增函数库时在这里登记模块名即可。
_MODULES = (
    'book', 'files', 'editor', 'ui', 'inspect', 'preview', 'toc',
    'check', 'polish', 'text', 'app',
)


def load_functions():
    """
    导入所有函数实现模块（触发 ``@function`` 装饰器完成注册）。

    导入失败不会抛出异常，而是记录到 :func:`load_errors` 中，便于排查。
    """
    global _loaded
    with _load_lock:
        if _loaded:
            return
        del _load_errors[:]
        for mod in _MODULES:
            try:
                # 使用相对导入，兼容插件以 calibre_plugins.<name>.ide 的形式加载
                importlib.import_module('.functions.' + mod, package=__package__)
            except Exception:
                import traceback
                _load_errors.append('functions.%s: %s' % (mod, traceback.format_exc()))
        _loaded = True


def load_errors():
    """返回加载函数库时遇到的错误列表（正常时为空）。"""
    load_functions()
    return list(_load_errors)


def get_catalog():
    """返回函数库目录（dict，可直接 json.dumps）。"""
    load_functions()
    groups = []
    for g in registry.iter_groups():
        groups.append({
            'id': g['id'],
            'title': g['title'],
            'description': g.get('description', ''),
            'functions': [spec.to_catalog_dict() for spec in g['functions']],
        })
    return {
        'groups': groups,
        'user_functions': userscripts.list_functions(),
        'load_errors': load_errors(),
    }


def get_doc(name):
    """返回某个函数的完整文档；不存在时返回 ``{'error': ...}``。"""
    load_functions()
    spec = registry.REGISTRY.get(name)
    if spec is not None:
        return spec.to_doc_dict()
    # 用户函数
    for item in userscripts.user_function_specs():
        if item['name'] == name:
            return item
    return {'error': '未找到函数：%s' % name}


def find_by_prefix(prefix):
    """
    按前缀查找内置函数（供 Python 补全用）。

    ``prefix`` 形如 ``'book.'`` 返回该命名空间下所有函数；形如 ``'bo'``
    返回名称以 bo 开头的全部函数。
    """
    load_functions()
    ans = []
    for name, spec in registry.REGISTRY.items():
        if name.startswith(prefix):
            ans.append(spec.to_catalog_dict())
    return ans
