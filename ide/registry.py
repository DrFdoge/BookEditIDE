#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
函数库注册表。

所有可供用户脚本调用的函数（命名空间.成员）都通过 :func:`function` 装饰器注册。
每个注册项都带有完整的中文文档（标题、摘要、详细说明、参数、返回值、示例、异常），
IDE 前端通过 :mod:`ide.catalog` 读取这些文档用于补全和弹出提示。
"""

from __future__ import absolute_import, division, print_function, unicode_literals

from collections import OrderedDict
from types import SimpleNamespace

from .i18n import retranslate


class Param(object):
    """函数参数的文档描述。"""

    __slots__ = ('name', 'type', 'desc', 'default', 'required')

    def __init__(self, name, type, desc, default=None, required=True):
        self.name = name
        self.type = type
        self.desc = desc
        self.default = default
        self.required = required

    def to_dict(self):
        return {
            'name': self.name,
            'type': self.type,
            'desc': retranslate(self.desc),
            'default': self.default,
            'required': self.required,
        }


class FunctionSpec(object):
    """一个已注册函数的完整元数据。"""

    __slots__ = (
        'name', 'namespace', 'member', 'group', 'func', 'title', 'summary',
        'details', 'signature', 'params', 'returns', 'returns_type',
        'example', 'raises', 'keywords', 'modifies',
    )

    def __init__(self, name, namespace, member, group, func, title, summary,
                 details='', signature='', params=(), returns='',
                 returns_type='', example='', raises='', keywords=(),
                 modifies=False):
        self.name = name
        self.namespace = namespace
        self.member = member
        self.group = group
        self.func = func
        self.title = title
        self.summary = summary
        self.details = details or summary
        self.signature = signature or (name + '()')
        self.params = list(params)
        self.returns = returns
        self.returns_type = returns_type
        self.example = example
        self.raises = raises
        self.keywords = list(keywords)
        self.modifies = bool(modifies)

    def to_catalog_dict(self):
        """用于函数库列表（目录）的精简信息。"""
        return {
            'name': self.name,
            'namespace': self.namespace,
            'member': self.member,
            'group': self.group,
            'group_title': retranslate(GROUPS_BY_ID.get(self.group, {}).get('title', self.group)),
            'title': retranslate(self.title),
            'summary': retranslate(self.summary),
            'is_user': False,
            'modifies': self.modifies,
        }

    def to_doc_dict(self):
        """用于右侧文档面板与补全提示的完整文档。"""
        ans = self.to_catalog_dict()
        ans.update({
            'details': retranslate(self.details),
            'signature': retranslate(self.signature),
            'params': [p.to_dict() for p in self.params],
            'returns': retranslate(self.returns),
            'returns_type': retranslate(self.returns_type),
            'example': retranslate(self.example),
            'raises': retranslate(self.raises),
            'keywords': [retranslate(k) for k in self.keywords],
        })
        return ans


# 完整函数名（如 'book.info'） -> FunctionSpec
REGISTRY = OrderedDict()

# 分组 id -> {'id', 'title', 'description', 'functions': [FunctionSpec, ...]}
GROUPS = OrderedDict()

# 分组 id -> 分组信息（供快速查询标题）
GROUPS_BY_ID = GROUPS

# 分组展示顺序。未列出的分组排在最后。
GROUP_ORDER = [
    'book', 'files', 'editor', 'ui', 'inspect', 'preview', 'toc',
    'check', 'polish', 'text', 'html', 'app', 'native', 'dialog',
]


def register_group(group_id, title, description='', details=''):
    """
    登记（或更新）一个函数分组的显示名称和说明。

    :param details: 可选的分组级详细说明（例如树对象结构说明）。
                    它会原样写入 docs/FUNCTIONS.md 对应分组的章节。
    """
    g = GROUPS.get(group_id)
    if g is None:
        g = GROUPS[group_id] = {
            'id': group_id,
            'title': title,
            'description': description,
            'details': details or '',
            'functions': [],
        }
    else:
        g['title'] = title
        if description:
            g['description'] = description
        if details:
            g['details'] = details
    return g


def function(name, title, summary, details='', signature='', params=(),
             returns='', returns_type='', example='', raises='',
             keywords=(), modifies=False, group=None):
    """
    函数注册装饰器。

    :param name: 函数全名，形如 ``'book.info'``（命名空间.成员）；
                 不包含 ``.`` 时视为 ``app`` 命名空间下的顶层函数。
    :param title: 中文标题（显示在补全列表右侧和文档面板顶部）。
    :param summary: 一句话中文摘要（用于补全提示和文档面板）。
    :param details: 多段详细中文说明。
    :param signature: 调用签名，例如 ``book.read(name) -> str``。
    :param params: :class:`Param` 列表。
    :param returns: 返回值的中文说明。
    :param returns_type: 返回值类型描述。
    :param example: 示例代码（可直接插入编辑器运行）。
    :param raises: 可能抛出的异常中文说明。
    :param keywords: 搜索关键词。
    :param modifies: 该函数是否会修改书籍内容（前端会显示警示徽标）。
    :param group: 所属分组，默认取 ``name`` 第一段。
    """
    if '.' in name:
        prefix, member = name.split('.', 1)
    else:
        prefix, member = None, name
    group_id = group or prefix or 'app'
    namespace = group_id

    def decorator(func):
        spec = FunctionSpec(
            name=name, namespace=namespace, member=member, group=group_id,
            func=func, title=title, summary=summary, details=details,
            signature=signature, params=params, returns=returns,
            returns_type=returns_type, example=example, raises=raises,
            keywords=keywords, modifies=modifies,
        )
        g = GROUPS.get(group_id)
        if g is None:
            g = register_group(group_id, group_id)
        # 替换同名的旧注册项（热重载/重复导入时保持幂等）
        old = REGISTRY.get(name)
        if old is not None:
            try:
                g['functions'].remove(old)
            except ValueError:
                pass
        REGISTRY[name] = spec
        g['functions'].append(spec)
        return func

    return decorator


def iter_groups():
    """按展示顺序返回所有分组（仅包含非空分组）。"""
    seen = set()
    for gid in GROUP_ORDER:
        g = GROUPS.get(gid)
        if g and g['functions']:
            seen.add(gid)
            yield g
    for gid, g in GROUPS.items():
        if gid not in seen and g['functions']:
            yield g


def build_namespaces():
    """
    构造用户脚本可用的命名空间对象，例如 ``book.info`` 对应
    ``namespaces['book'].info``。
    """
    ns = {}
    for gid, g in GROUPS.items():
        members = {spec.member: spec.func for spec in g['functions']}
        ns[gid] = SimpleNamespace(**members)
    return ns


def reset_registry():
    """清空注册表（仅供测试使用）。"""
    REGISTRY.clear()
    GROUPS.clear()
