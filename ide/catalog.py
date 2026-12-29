#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
函数库目录：把注册表中的函数与文档整理成前端所需的 JSON 结构。

前端调用 :func:`get_catalog` 拿到全部函数列表（用于左侧函数库树、补全），
鼠标悬停/补全选中时调用 :func:`get_doc` 拿到完整文档（用于右侧面板与弹出卡片）。
"""

from __future__ import absolute_import, division, print_function, unicode_literals

import importlib
import inspect
import json
import threading

from . import i18n, registry, userscripts
from .i18n import _, retranslate

# 函数实现模块的加载状态（只加载一次）
_loaded = False
_load_errors = []
_load_lock = threading.Lock()

# 函数实现模块清单。新增函数库时在这里登记模块名即可。
_MODULES = (
    'book', 'files', 'editor', 'ui', 'inspect', 'preview', 'toc',
    'check', 'polish', 'text', 'html', 'app', 'native', 'dialog',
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
            'title': retranslate(g['title']),
            'description': retranslate(g.get('description', '')),
            'details': retranslate(g.get('details', '')),
            'functions': [spec.to_catalog_dict() for spec in g['functions']],
        })
    return {
        'groups': groups,
        'user_functions': userscripts.list_functions(),
        'load_errors': load_errors(),
        'language': i18n.current_language(),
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
    return {'error': _([{'kind': 'en', 'text': 'Function not found: %s'}, {'kind': 'zh_cn', 'text': '未找到函数：%s'}]) % name}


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


# ---------------------------------------------------------------------------
# 模块 / 对象成员（供「导入模块后补全模块内函数」使用）
# ---------------------------------------------------------------------------

_module_members_cache = {}
_MODULE_MEMBER_LIMIT = 400


def _first_doc_line(obj):
    """取对象的 docstring 第一行（没有时返回空串）。"""
    try:
        doc = inspect.getdoc(obj) or ''
    except Exception:
        doc = ''
    for line in str(doc).splitlines():
        line = line.strip()
        if line:
            return line[:120]
    return ''


def _member_signature(name, obj):
    """尽量为模块成员生成人类可读的调用签名。"""
    if inspect.ismodule(obj):
        return ''
    try:
        if inspect.isclass(obj) or inspect.isroutine(obj):
            return '%s%s' % (name, inspect.signature(obj))
    except Exception:
        pass
    if inspect.isroutine(obj):
        return '%s(...)' % name
    return ''


def _member_kind(obj):
    if inspect.ismodule(obj):
        return _([{'kind': 'en', 'text': 'Module'}, {'kind': 'zh_cn', 'text': '模块'}])
    if inspect.isclass(obj):
        return _([{'kind': 'en', 'text': 'Class'}, {'kind': 'zh_cn', 'text': '类'}])
    if inspect.isroutine(obj):
        return _([{'kind': 'en', 'text': 'Function'}, {'kind': 'zh_cn', 'text': '函数'}])
    return _([{'kind': 'en', 'text': 'Attributes'}, {'kind': 'zh_cn', 'text': '属性'}])


def _describe_member(name, obj):
    """把 ``dir()`` 里的一个成员描述成前端补全需要的精简字典。"""
    # 解开 classmethod / staticmethod 包装，拿到真正的函数对象
    if isinstance(obj, (classmethod, staticmethod)):
        inner = getattr(obj, '__func__', None)
        if inner is not None:
            obj = inner
    elif isinstance(obj, property):
        fget = getattr(obj, 'fget', None)
        return {
            'name': name,
            'kind': _([{'kind': 'en', 'text': 'Attributes'}, {'kind': 'zh_cn', 'text': '属性'}]),
            'signature': '',
            'summary': _first_doc_line(fget) if fget is not None else '',
        }
    return {
        'name': name,
        'kind': _member_kind(obj),
        'signature': _member_signature(name, obj),
        'summary': _first_doc_line(obj),
    }


def _import_object(name):
    """
    按路径取得模块或对象（如 ``os``、``os.path``、``calibre.ebooks``、
    ``module.ClassName``）。导入失败或路径不存在时返回 ``None``。

    只允许由字母、数字、下划线、点组成的路径，避免把任意表达式当模块名。
    """
    if not name:
        return None
    for part in name.split('.'):
        if not part or not (part[0].isalpha() or part[0] == '_'):
            return None
        for ch in part:
            if not (ch.isalnum() or ch == '_'):
                return None
    try:
        return importlib.import_module(name)
    except Exception:
        pass
    # 不是可直接导入的模块路径时，尝试导入最长前缀再逐级 getattr（例如 os.path）
    parts = name.split('.')
    for i in range(len(parts) - 1, 0, -1):
        prefix = '.'.join(parts[:i])
        try:
            obj = importlib.import_module(prefix)
        except Exception:
            continue
        ok = True
        for attr in parts[i:]:
            try:
                obj = getattr(obj, attr)
            except Exception:
                ok = False
                break
        if ok:
            return obj
    return None


def _describe_object_members(obj):
    """列出对象的公开成员（跳过双下划线名称，最多 400 项）。"""
    try:
        names = dir(obj)
    except Exception:
        try:
            names = sorted(getattr(obj, '__dict__', {}).keys())
        except Exception:
            names = []
    members = []
    for name in sorted(set(names)):
        if not name or name.startswith('__'):
            continue
        try:
            # getattr_static 不会触发 property / 描述符的副作用
            value = inspect.getattr_static(obj, name)
        except Exception:
            # 动态模块（带 __getattr__）或特殊对象回退到模块字典
            try:
                value = getattr(obj, '__dict__', {}).get(name)
            except Exception:
                value = None
        if value is None:
            continue
        try:
            members.append(_describe_member(name, value))
        except Exception:
            continue
        if len(members) >= _MODULE_MEMBER_LIMIT:
            break
    return members


def _localize(obj):
    """递归把结果中的 LocalizedText 按当前界面语言转成普通字符串。"""
    if isinstance(obj, i18n.LocalizedText):
        return retranslate(obj)
    if isinstance(obj, dict):
        return {k: _localize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_localize(v) for v in obj]
    return obj


def get_module_members(name):
    """
    返回某个模块 / 命名空间 / 对象（类）的成员列表，供编辑器补全使用。

    支持三类目标：

    * 内置命名空间（``book``、``files``、``editor`` …）：返回该分组的全部函数；
    * 可导入的 Python 模块（``os``、``re``、``calibre.ebooks`` …）：
      用 ``inspect`` 列出顶层函数、类、子模块与常量；
    * 模块内的类或子对象（如 ``module.ClassName``）：返回类的方法与属性。

    返回结构::

        {
          'ok': bool,
          'name': str,
          'kind': 'namespace' | 'module' | 'class' | 'object',
          'members': [
              {'name': str, 'kind': '函数'|'类'|'模块'|'属性',
               'signature': str, 'summary': str},
              ...
          ],
          'error': str,   # 仅在 ok=False 时出现
        }

    结果会缓存，避免每次补全都重新导入模块。
    """
    load_functions()
    name = (name or '').strip()
    if not name:
        return {'ok': False, 'error': _([{'kind': 'en', 'text': 'Module name is empty'}, {'kind': 'zh_cn', 'text': '模块名为空'}]), 'members': []}

    # 1) 内置命名空间（book / files / editor / ...）
    group = registry.GROUPS.get(name)
    if group is not None:
        members = []
        for spec in group['functions']:
            members.append({
                'name': spec.member,
                'kind': _([{'kind': 'en', 'text': 'Function'}, {'kind': 'zh_cn', 'text': '函数'}]),
                'signature': spec.signature,
                'summary': spec.title,
                'full_name': spec.name,
                'modifies': bool(spec.modifies),
            })
        members.sort(key=lambda m: m['name'])
        return _localize({
            'ok': True,
            'name': name,
            'kind': 'namespace',
            'members': members,
        })

    cached = _module_members_cache.get(name)
    if cached is not None:
        return _localize(cached)

    obj = _import_object(name)
    if obj is None:
        res = {
            'ok': False,
            'name': name,
            'error': _([{'kind': 'en', 'text': 'Cannot import module or object: %s'}, {'kind': 'zh_cn', 'text': '无法导入模块或对象：%s'}]) % name,
            'members': [],
        }
        _module_members_cache[name] = res
        return _localize(res)

    kind = 'module' if inspect.ismodule(obj) else ('class' if inspect.isclass(obj) else 'object')
    res = {
        'ok': True,
        'name': name,
        'kind': kind,
        'members': _describe_object_members(obj),
    }
    _module_members_cache[name] = res
    return _localize(res)
