#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
目录（TOC）函数库（命名空间 ``toc``）。

封装 bookedit 的目录（NCX/NAV）读取、编辑与生成：

* 读取：读取树状结构、扁平化、文本、读取单个目录项、搜索目录项；
* 编辑：按「路径」定位目录项，添加、删除、上下移动、调整层级（降级/升级）、
  修改标题与指向；每个编辑函数直接写回当前书籍并刷新界面；
* 批量组合：用 toc.load() 取得内存编辑对象，连续操作后用 toc.save() 一次写回；
* 生成：插入内嵌目录页。

目录项路径（path）是从 0 开始的索引列表，例如 ``[0, 1]`` 表示第 1 个一级目录项的
第 2 个子项；也接受字符串形式 ``"0.1"``；负索引与 Python 列表语义一致。
"""

from __future__ import absolute_import, division, print_function, unicode_literals

import re

from .. import runtime
from ..registry import Param, function, register_group
from ..runtime import IdeError, require_boss, require_container

register_group(
    'toc', '目录',
    '读取与编辑书籍目录（NCX/NAV）：读取/搜索目录项、添加、删除、上下移动、'
    '调整层级、修改标题与指向，以及生成内嵌目录页。')


def _toc_node_to_dict(node):
    return {
        'title': node.title or '',
        'dest': node.dest or '',
        'frag': node.frag or '',
        'children': [_toc_node_to_dict(c) for c in node.children],
    }


def _sync_editors():
    """把编辑器里尚未提交的修改提交进容器（没有 bookedit 主窗口时静默跳过）。"""
    boss = runtime.get_boss()
    if boss is not None:
        try:
            boss.commit_all_editors_to_container()
        except Exception:
            pass


def _get_toc(container):
    """读取当前书籍的目录树（calibre 原生 TOC 对象）。"""
    _sync_editors()
    from calibre.ebooks.oeb.polish.toc import get_toc
    try:
        return get_toc(container, verify_destinations=False)
    except Exception as e:
        raise IdeError('读取目录失败：%s' % e)


def _commit_toc(container, toc):
    """把目录树写回容器（保留原有的语言与 uid 信息）。"""
    from calibre.ebooks.oeb.polish.toc import commit_toc
    commit_toc(container, toc,
               lang=getattr(toc, 'lang', None),
               uid=getattr(toc, 'uid', None))


def _parse_path(path):
    """把目录路径（列表/元组/字符串/None）解析为整数索引列表。"""
    if path is None:
        return []
    if isinstance(path, str):
        text = path.strip()
        if not text:
            return []
        parts = [p for p in re.split(r'[./,\s]+', text) if p]
        ans = []
        for p in parts:
            try:
                ans.append(int(p))
            except ValueError:
                raise IdeError('无法解析目录路径：%r（应形如 [0, 1] 或 "0.1"）' % (path,))
        return ans
    if isinstance(path, int) and not isinstance(path, bool):
        return [path]
    if isinstance(path, (list, tuple)):
        ans = []
        for x in path:
            if isinstance(x, bool):
                raise IdeError('无法解析目录路径：%r（路径元素应为整数索引）' % (path,))
            try:
                ans.append(int(x))
            except (TypeError, ValueError):
                raise IdeError('无法解析目录路径：%r（路径元素应为整数索引）' % (path,))
        return ans
    raise IdeError('无法解析目录路径：%r（应形如 [0, 1] 或 "0.1"）' % (path,))


def _fmt_path(path):
    return '[%s]' % ', '.join(str(i) for i in path)


def _iter_nodes(root):
    """按阅读顺序遍历目录树，依次产生 (node, path, level)。"""
    def walk(parent, prefix, level):
        for i, child in enumerate(parent.children):
            path = list(prefix) + [i]
            yield child, path, level
            for item in walk(child, path, level + 1):
                yield item
    for item in walk(root, [], 0):
        yield item


def _node_info(node, path, level, deep=True):
    ans = {
        'path': list(path),
        'level': level,
        'title': node.title or '',
        'dest': node.dest or '',
        'frag': node.frag or '',
    }
    if deep:
        ans['children'] = [
            _node_info(child, list(path) + [i], level + 1, deep=True)
            for i, child in enumerate(node.children)
        ]
    return ans


def _clean_title(title):
    if title is None:
        return ''
    return str(title).strip()


def _clean_frag(frag):
    if frag is None:
        return None
    f = str(frag).strip()
    if f.startswith('#'):
        f = f[1:]
    return f or None


def _canonical_dest(dest):
    """把目标文件（书内规范名或 href）解析为规范名，并校验文件存在。"""
    d = '' if dest is None else str(dest).strip()
    if not d:
        return ''
    c = require_container()
    name = runtime.resolve_name(c, d)
    if c.has_name(name):
        return name
    try:
        name2 = c.href_to_name(d, base=c.opf_name)
    except Exception:
        name2 = None
    if name2 and c.has_name(name2):
        return name2
    raise IdeError(
        '目录项指向的书内文件不存在：%s（可用 book.chapters() 或 book.files() 查看书内文件）' % d)


def _check_steps(steps):
    try:
        n = int(steps)
    except (TypeError, ValueError):
        raise IdeError('steps 必须是整数')
    if n < 0:
        raise IdeError('steps 不能为负数（默认 1）')
    return n


class TocEditor(object):
    """
    内存中的目录编辑对象（由 toc.load() 返回，也是各编辑函数的内部实现）。

    所有修改只作用于内存中的目录树，调用 toc.save(editor)（或 editor.save()）
    才会写回书籍。路径含义见模块说明。
    """

    def __init__(self, toc):
        self._toc = toc
        self._dirty = False

    @property
    def raw(self):
        """底层 calibre 原生 TOC 对象（高级用法）。"""
        return self._toc

    # ---- 路径解析 ----

    def _resolve(self, path, allow_root=False):
        norm = _parse_path(path)
        if not norm:
            if allow_root:
                return self._toc, None, [], None
            raise IdeError('目录路径不能为空：不能对目录根节点执行该操作')
        node = self._toc
        parent = None
        idx = None
        for depth, raw_idx in enumerate(norm):
            children = node.children
            i = raw_idx
            if i < 0:
                i += len(children)
            if i < 0 or i >= len(children):
                raise IdeError(
                    '目录路径 %s 不存在：第 %d 级索引 %d 越界（该级共 %d 项）'
                    % (_fmt_path(norm), depth, raw_idx, len(children)))
            parent = node
            idx = i
            node = children[i]
            norm[depth] = i
        return node, parent, norm, idx

    # ---- 读取 ----

    def read(self):
        return [_toc_node_to_dict(child) for child in self._toc.children]

    def flat(self):
        ans = []
        for node, _path, level in _iter_nodes(self._toc):
            ans.append({
                'level': level, 'title': node.title or '',
                'dest': node.dest or '', 'frag': node.frag or '',
            })
        return ans

    def text(self):
        lines = []
        for node, _path, level in _iter_nodes(self._toc):
            frag = ('#' + node.frag) if node.frag else ''
            lines.append('%s%s --> %s%s' % (
                '\t' * level, node.title or '', node.dest or '', frag))
        return '\n'.join(lines)

    def get(self, path):
        node, _parent, norm, _idx = self._resolve(path)
        return _node_info(node, norm, len(norm) - 1, deep=True)

    def find(self, query=None, title=None, dest=None, frag=None,
             level=None, exact=False):
        q = None if query is None else str(query).strip().lower()
        t = None if title is None else str(title).strip().lower()
        d = None if dest is None else str(dest).strip().lower()
        f = None if frag is None else str(frag).strip().lstrip('#').lower()
        if level is None:
            lvl = None
        else:
            try:
                lvl = int(level)
            except (TypeError, ValueError):
                raise IdeError('level 必须是整数')
            if lvl < 0:
                raise IdeError('level 必须是非负整数（0 表示一级目录）')
        exact = bool(exact)

        def match(val, needle):
            val = (val or '').lower()
            if exact:
                return val == needle
            return needle in val

        ans = []
        for node, path, lv in _iter_nodes(self._toc):
            if lvl is not None and lv != lvl:
                continue
            if t is not None and not match(node.title, t):
                continue
            if d is not None and not match(node.dest, d):
                continue
            if f is not None and not match(node.frag, f):
                continue
            if q is not None and not (match(node.title, q) or match(node.dest, q)):
                continue
            ans.append(_node_info(node, path, lv, deep=False))
        return ans

    # ---- 编辑 ----

    def add(self, title, dest='', frag='', parent=None, index=None):
        parent_node, _p, parent_path, _i = self._resolve(parent, allow_root=True)
        title = _clean_title(title)
        d = '' if dest is None else str(dest).strip()
        frag_in_dest = None
        if '#' in d:
            d, _, frag_in_dest = d.partition('#')
        if d:
            d = _canonical_dest(d)
        f = frag
        if f is None or str(f).strip() == '':
            if frag_in_dest is not None:
                f = frag_in_dest
        f = _clean_frag(f) if d else None
        if not title and not d:
            raise IdeError('添加目录项需要标题（title）或目标文件（dest）至少一个不为空')
        node = parent_node.add(title, d or None, f)
        n = len(parent_node.children)
        if index is None:
            pos = n - 1
        else:
            try:
                pos = int(index)
            except (TypeError, ValueError):
                raise IdeError('index 必须是整数')
            if pos < 0:
                pos += n
            if pos < 0:
                pos = 0
            if pos > n - 1:
                pos = n - 1
        if pos != n - 1:
            parent_node.children.remove(node)
            parent_node.children.insert(pos, node)
        self._dirty = True
        return list(parent_path) + [pos]

    def delete(self, path, keep_children=False):
        node, parent, norm, idx = self._resolve(path)
        info = _node_info(node, norm, len(norm) - 1, deep=True)
        if keep_children and node.children:
            for offset, child in enumerate(list(node.children)):
                child.parent = parent
                parent.children.insert(idx + offset, child)
            node.children = []
        parent.children.remove(node)
        node.parent = None
        self._dirty = True
        return info

    def _move_sibling(self, path, delta):
        node, parent, norm, idx = self._resolve(path)
        children = parent.children
        target = idx + delta
        if target < 0:
            target = 0
        if target >= len(children):
            target = len(children) - 1
        if target != idx:
            children.remove(node)
            children.insert(target, node)
            self._dirty = True
        return list(norm[:-1]) + [target]

    def move_up(self, path, steps=1):
        steps = _check_steps(steps)
        return self._move_sibling(path, -steps)

    def move_down(self, path, steps=1):
        steps = _check_steps(steps)
        return self._move_sibling(path, steps)

    def move(self, path, parent=None, index=None):
        node, old_parent, _norm, _idx = self._resolve(path)
        new_parent, _p, new_parent_path, _i = self._resolve(parent, allow_root=True)
        # 不能移动到自身或自身的子项之下
        cur = new_parent
        while cur is not None:
            if cur is node:
                raise IdeError('不能把目录项移动到它自己或它的子项下面')
            cur = getattr(cur, 'parent', None)
        old_parent.children.remove(node)
        node.parent = None
        children = new_parent.children
        if index is None:
            pos = len(children)
        else:
            try:
                pos = int(index)
            except (TypeError, ValueError):
                raise IdeError('index 必须是整数')
            n = len(children) + 1  # 含将被插入的这一项
            if pos < 0:
                pos += n
            if pos < 0:
                pos = 0
            if pos > len(children):
                pos = len(children)
        children.insert(pos, node)
        node.parent = new_parent
        self._dirty = True
        return list(new_parent_path) + [pos]

    def indent(self, path):
        node, parent, norm, idx = self._resolve(path)
        if idx == 0:
            raise IdeError('无法降级：该目录项已经是同级第一项，没有可以作为父项的前一个兄弟')
        prev = parent.children[idx - 1]
        parent.children.remove(node)
        prev.children.append(node)
        node.parent = prev
        self._dirty = True
        return list(norm[:-1]) + [idx - 1, len(prev.children) - 1]

    def outdent(self, path):
        node, parent, norm, _idx = self._resolve(path)
        if parent is self._toc:
            raise IdeError('无法升级：该目录项已经是第一级目录')
        grand = getattr(parent, 'parent', None)
        if grand is None:
            raise IdeError('无法升级：找不到上级目录节点')
        p_idx = grand.children.index(parent)
        parent.children.remove(node)
        node.parent = grand
        grand.children.insert(p_idx + 1, node)
        self._dirty = True
        return list(norm[:-2]) + [p_idx + 1]

    def set(self, path, title=None, dest=None, frag=None):
        node, _parent, norm, _idx = self._resolve(path)
        if title is not None:
            node.title = _clean_title(title)
        if dest is not None:
            d = str(dest).strip()
            frag_in_dest = None
            if '#' in d:
                d, _, frag_in_dest = d.partition('#')
            if d:
                node.dest = _canonical_dest(d)
            else:
                node.dest = None
                node.frag = None
            if frag is not None:
                node.frag = _clean_frag(frag) if node.dest else None
            elif frag_in_dest is not None and node.dest:
                node.frag = _clean_frag(frag_in_dest)
            elif not node.dest:
                node.frag = None
        elif frag is not None:
            node.frag = _clean_frag(frag)
        self._dirty = True
        return _node_info(node, norm, len(norm) - 1, deep=True)

    def save(self):
        """把当前内存中的目录写回书籍（等价于 toc.save(editor)）。"""
        return toc_save(self)


def _edit(title, func):
    """
    目录编辑的通用流程：
    提交编辑器修改 -> 读取当前目录 -> 在内存目录树上执行 func -> 创建存档点 ->
    写回目录 -> 刷新界面。func 抛异常、或没有产生实际修改时不修改书籍。
    """
    boss = require_boss()
    boss.commit_all_editors_to_container()
    c = require_container()
    toc = _get_toc(c)
    editor = TocEditor(toc)
    result = func(editor)
    if not editor._dirty:
        return result
    boss.add_savepoint('编辑目录：%s' % title)
    # add_savepoint 会克隆并替换当前容器，必须重新取容器
    c = require_container()
    try:
        _commit_toc(c, toc)
    except Exception as e:
        try:
            boss.rewind_savepoint()
        except Exception:
            pass
        try:
            runtime.sync_gui(boss, mark_modified=False)
        except Exception:
            pass
        raise IdeError('写入目录失败：%s' % e)
    runtime.sync_gui(boss)
    return result


@function(
    'toc.read', '读取目录',
    '读取当前书籍的目录（NCX 或 NAV）并返回树状结构。',
    details=(
        '返回一个列表，每个元素是一级目录项：{"title": 标题, "dest": 目标文件, '
        '"frag": 锚点, "children": [子目录项...]}。如果没有目录，返回空列表。'
        '如果要按路径读取单个目录项，用 toc.get()；搜索目录项用 toc.find()。'),
    signature='toc.read() -> list[dict]',
    returns='目录树列表。',
    returns_type='list[dict]',
    raises='未打开书籍时抛出 IdeError。',
    example='for item in toc.read():\n    print(item["title"], "->", item["dest"])',
    keywords=('目录', 'toc', 'NCX', 'NAV'),
)

def toc_read():
    c = require_container()
    return TocEditor(_get_toc(c)).read()


@function(
    'toc.flat', '读取扁平化目录',
    '把目录树展开为按阅读顺序排列的扁平列表。',
    details='内部用 get_toc() 读取目录后递归遍历，每项只保留 level/title/dest/frag 四个键，适合按阅读顺序循环处理目录项。',
    signature='toc.flat() -> list[dict]',
    returns='列表，每项为 {"level": 层级(从0开始), "title": 标题, "dest": 目标文件, "frag": 锚点}。',
    returns_type='list[dict]',
    raises='未打开书籍时抛出 IdeError。',
    example='for item in toc.flat():\n    print("  " * item["level"] + item["title"])',
    keywords=('目录', '扁平', 'flat'),
)

def toc_flat():
    c = require_container()
    return TocEditor(_get_toc(c)).flat()


@function(
    'toc.text', '目录文本',
    '把当前目录转换为带缩进的文本（每行一项）。',
    details='调用 get_toc() 的 iterdescendants() 遍历目录，返回按层级带制表符缩进的文本，每行形如 "\\tTOC: 标题 --> 目标文件"；无目录时返回空字符串。',
    signature='toc.text() -> str',
    returns='多行文本，每行形如 "\\tTOC: 标题 --> 目标文件"。',
    returns_type='str',
    raises='未打开书籍时抛出 IdeError。',
    example='print(toc.text())',
    keywords=('目录', '文本', 'text'),
)

def toc_text():
    c = require_container()
    return TocEditor(_get_toc(c)).text()


@function(
    'toc.get', '读取单个目录项',
    '按路径读取一个目录项（含其子项）。',
    details=(
        'path 是目录项路径：从 0 开始的索引列表，如 [0, 1] 表示第 1 个一级目录项的第 2 个子项；'
        '也支持字符串 "0.1"；负索引与 Python 列表语义一致。\n'
        '返回字典：{"path": 路径, "level": 层级(0 为一级), "title": 标题, '
        '"dest": 目标文件, "frag": 锚点, "children": [子项字典...]}，子项结构相同且带各自的 path。'),
    signature='toc.get(path: str | list[int]) -> dict',
    params=[Param('path', 'str | list[int]', '目录项路径，例如 [0, 1] 或 "0.1"。')],
    returns='目录项字典（含 children 子项列表）。',
    returns_type='dict',
    raises='未打开书籍或路径不存在时抛出 IdeError。',
    example='item = toc.get([0])\nprint(item["title"], "->", item["dest"], item["frag"])\nprint("子项数:", len(item["children"]))',
    keywords=('目录', '读取', '单项', 'get', 'path'),
)

def toc_get(path):
    c = require_container()
    return TocEditor(_get_toc(c)).get(path)


@function(
    'toc.find', '搜索目录项',
    '按标题、目标文件或锚点搜索目录项，返回匹配项的路径与内容。',
    details=(
        '各条件之间是「并且」关系；全部省略时返回所有目录项（带路径的扁平列表）。\n'
        'query 同时匹配标题和目标文件；title / dest / frag 分别匹配对应字段；'
        'level 限定层级（0 表示一级目录）；exact=True 时要求完全相等（默认是不区分大小写的包含匹配）。\n'
        '每项返回 {"path": 路径, "level": 层级, "title": 标题, "dest": 目标文件, "frag": 锚点}，'
        '可直接把其中的 path 传给 toc.get / toc.set / toc.delete / toc.move 等函数。'),
    signature='toc.find(query: str = None, title: str = None, dest: str = None, frag: str = None, level: int = None, exact: bool = False) -> list[dict]',
    params=[
        Param('query', 'str', '同时在标题和目标文件中搜索的关键词。', default=None, required=False),
        Param('title', 'str', '按标题搜索。', default=None, required=False),
        Param('dest', 'str', '按目标文件名搜索。', default=None, required=False),
        Param('frag', 'str', '按锚点搜索（可带不带 "#"）。', default=None, required=False),
        Param('level', 'int', '只匹配指定层级（0 表示一级目录）。', default=None, required=False),
        Param('exact', 'bool', 'True 时要求完全相等，默认包含匹配（都不区分大小写）。', default=False, required=False),
    ],
    returns='匹配的目录项列表（按阅读顺序）。',
    returns_type='list[dict]',
    raises='未打开书籍或参数无效时抛出 IdeError。',
    example='for m in toc.find("第二章"):\n    print(m["path"], m["title"], "->", m["dest"])\npath = toc.find(dest="ch2.xhtml")[0]["path"]\nprint(toc.get(path)["title"])',
    keywords=('目录', '搜索', '查找', 'find', '定位'),
)

def toc_find(query=None, title=None, dest=None, frag=None, level=None, exact=False):
    c = require_container()
    return TocEditor(_get_toc(c)).find(query, title, dest, frag, level, exact)


@function(
    'toc.add', '添加目录项',
    '在目录中添加一个新的目录项，返回新项的路径。',
    details=(
        '默认在根级（一级目录）末尾添加；用 parent 指定父项路径即可添加子项；用 index 指定插入位置'
        '（0 开始，负索引从末尾数，省略则追加到最后）。\n'
        'dest 是目标文件的书内规范名（如 "OEBPS/text/ch3.xhtml"，也可以用相对 OPF 的 href）；'
        'dest 中带 "#" 时会自动拆分为目标文件与锚点（如 "ch3.xhtml#sec1"）；dest 非空时会校验'
        '该文件在书中存在。只建立分组标题时 dest 留空即可。\n'
        '修改直接写回当前书籍（自动创建存档点并刷新界面）；返回新目录项的路径，可继续传给其他函数。'),
    signature='toc.add(title: str, dest: str = "", frag: str = "", parent: str | list[int] = None, index: int = None) -> list[int]',
    params=[
        Param('title', 'str', '目录项标题。'),
        Param('dest', 'str', '目标文件的书内规范名或 href，可带 "#锚点"；留空表示无链接的分组标题。', default='', required=False),
        Param('frag', 'str', '锚点名称（带不带 "#" 都可以）；dest 已带 "#" 时省略即可。', default='', required=False),
        Param('parent', 'str | list[int]', '父目录项的路径；None 或空列表表示添加到一级目录。', default=None, required=False),
        Param('index', 'int', '在同级中的插入位置（0 开始，负索引从末尾数）；省略则追加到末尾。', default=None, required=False),
    ],
    returns='新目录项的路径（索引列表）。',
    returns_type='list[int]',
    raises='未打开书籍、父路径不存在、目标文件不存在或标题与目标都为空时抛出 IdeError。',
    example=(
        'chs = book.chapters()\n'
        'p = toc.add("第三章", chs[-1]["name"])\n'
        'toc.add("第三章 第一节", chs[-1]["name"], "sec1", parent=p)\n'
        'print("新项路径:", p)'),
    modifies=True,
    keywords=('目录', '添加', '新增', 'add', '插入'),
)

def toc_add(title, dest='', frag='', parent=None, index=None):
    return _edit('添加目录项', lambda t: t.add(title, dest, frag, parent, index))


@function(
    'toc.delete', '删除目录项',
    '删除目录中的某一项；可选择保留其子项并提升到原层级。',
    details=(
        'path 指向要删除的目录项。默认连同其所有子项一起删除；'
        'keep_children=True 时只删除这一项本身，把它的子项按原顺序提升到它所在的位置。\n'
        '返回被删除项的内容快照（含 path/title/dest/frag/children）。'
        '修改直接写回当前书籍并刷新界面。'),
    signature='toc.delete(path: str | list[int], keep_children: bool = False) -> dict',
    params=[
        Param('path', 'str | list[int]', '要删除的目录项路径。'),
        Param('keep_children', 'bool', 'True 时保留子项并把它们提升到被删除项的位置；默认连同子项一起删除。', default=False, required=False),
    ],
    returns='被删除目录项的快照字典。',
    returns_type='dict',
    raises='未打开书籍或路径不存在时抛出 IdeError。',
    example='removed = toc.delete([1])\nprint("已删除:", removed["title"])\n# 只删除分组标题、保留下面的子项：\ntoc.delete([0], keep_children=True)',
    modifies=True,
    keywords=('目录', '删除', '移除', 'delete', 'remove'),
)

def toc_delete(path, keep_children=False):
    return _edit('删除目录项', lambda t: t.delete(path, keep_children))


@function(
    'toc.move_up', '目录项上移',
    '把目录项在同级中向上移动若干位。',
    details=(
        '与它前面的同级目录项交换位置；steps 为移动步数（默认 1），已到同级最前面时保持不变。'
        '只影响同级顺序，不改变层级；跨层级或跨父项移动请用 toc.move()。\n'
        '返回移动后的新路径（已在最前时与原路径相同）。修改直接写回当前书籍并刷新界面。'),
    signature='toc.move_up(path: str | list[int], steps: int = 1) -> list[int]',
    params=[
        Param('path', 'str | list[int]', '要移动的目录项路径。'),
        Param('steps', 'int', '向上移动的步数，默认 1。', default=1, required=False),
    ],
    returns='移动后的新路径。',
    returns_type='list[int]',
    raises='未打开书籍、路径不存在或 steps 为负数时抛出 IdeError。',
    example='p = toc.move_up([1])\nprint("新位置:", p)',
    modifies=True,
    keywords=('目录', '上移', '移动', 'move_up', '排序'),
)

def toc_move_up(path, steps=1):
    return _edit('上移目录项', lambda t: t.move_up(path, steps))


@function(
    'toc.move_down', '目录项下移',
    '把目录项在同级中向下移动若干位。',
    details=(
        '与它后面的同级目录项交换位置；steps 为移动步数（默认 1），已到同级最后面时保持不变。'
        '只影响同级顺序，不改变层级；跨层级或跨父项移动请用 toc.move()。\n'
        '返回移动后的新路径（已在最后时与原路径相同）。修改直接写回当前书籍并刷新界面。'),
    signature='toc.move_down(path: str | list[int], steps: int = 1) -> list[int]',
    params=[
        Param('path', 'str | list[int]', '要移动的目录项路径。'),
        Param('steps', 'int', '向下移动的步数，默认 1。', default=1, required=False),
    ],
    returns='移动后的新路径。',
    returns_type='list[int]',
    raises='未打开书籍、路径不存在或 steps 为负数时抛出 IdeError。',
    example='p = toc.move_down([0])\nprint("新位置:", p)',
    modifies=True,
    keywords=('目录', '下移', '移动', 'move_down', '排序'),
)

def toc_move_down(path, steps=1):
    return _edit('下移目录项', lambda t: t.move_down(path, steps))


@function(
    'toc.move', '移动目录项到指定位置',
    '把目录项移动到指定父项下的指定位置（可跨层级、跨分支）。',
    details=(
        'path 是要移动的目录项；parent 是目标父项的路径（None 或空列表表示一级目录/根）；'
        'index 是移动后该项在目标父项 children 中的最终位置（0 开始，负索引从末尾数，省略则放到最后）。\n'
        '不能把目录项移动到它自身或它的子项之下。返回移动后的新路径。'
        '只调整顺序或层级、不改变标题和目标；修改直接写回当前书籍并刷新界面。'),
    signature='toc.move(path: str | list[int], parent: str | list[int] = None, index: int = None) -> list[int]',
    params=[
        Param('path', 'str | list[int]', '要移动的目录项路径。'),
        Param('parent', 'str | list[int]', '目标父项路径；None 或空列表表示移到一级目录。', default=None, required=False),
        Param('index', 'int', '在目标父项中的最终位置（0 开始，负索引从末尾数）；省略则放到最后。', default=None, required=False),
    ],
    returns='移动后的新路径。',
    returns_type='list[int]',
    raises='未打开书籍、路径不存在或目标父项是其自身/子项时抛出 IdeError。',
    example='# 把第 2 个一级项移到第 1 个一级项之下，作为第一个子项\ntoc.move([1], [0], 0)\n# 移回一级目录末尾\ntoc.move([0, 0], None)',
    modifies=True,
    keywords=('目录', '移动', 'move', '跨层级', '重排'),
)

def toc_move(path, parent=None, index=None):
    return _edit('移动目录项', lambda t: t.move(path, parent, index))


@function(
    'toc.indent', '目录项降级（变为子项）',
    '把目录项降一级，成为前一个同级目录项的最后一个子项。',
    details=(
        '相当于目录编辑器里的「缩进/降级」：该项会成为它前一个兄弟的最后一个子项，层级加 1。'
        '如果它已经是同级的第一个项（没有前一个兄弟可用于承接），会抛出 IdeError。\n'
        '返回降级后的新路径。修改直接写回当前书籍并刷新界面。'),
    signature='toc.indent(path: str | list[int]) -> list[int]',
    params=[Param('path', 'str | list[int]', '要降级的目录项路径。')],
    returns='降级后的新路径。',
    returns_type='list[int]',
    raises='未打开书籍、路径不存在或该项已是同级第一项时抛出 IdeError。',
    example='p = toc.indent([1])\nprint("降级后的路径:", p)',
    modifies=True,
    keywords=('目录', '降级', '子项', '缩进', 'indent', '层级'),
)

def toc_indent(path):
    return _edit('降级目录项', lambda t: t.indent(path))


@function(
    'toc.outdent', '目录项升级（提升一级）',
    '把目录项提升一级，成为其父项的兄弟（紧跟在父项之后）。',
    details=(
        '相当于目录编辑器里的「取消缩进/升级」：该项从当前父项下移出，成为父项的兄弟并紧跟父项之后，'
        '层级减 1，其自身的子项保持不动。若它已经是一级目录项（没有父项），会抛出 IdeError。\n'
        '返回升级后的新路径。修改直接写回当前书籍并刷新界面。'),
    signature='toc.outdent(path: str | list[int]) -> list[int]',
    params=[Param('path', 'str | list[int]', '要升级的目录项路径。')],
    returns='升级后的新路径。',
    returns_type='list[int]',
    raises='未打开书籍、路径不存在或该项已经是一级目录时抛出 IdeError。',
    example='p = toc.outdent([0, 1])\nprint("升级后的路径:", p)',
    modifies=True,
    keywords=('目录', '升级', '父级', '取消缩进', 'outdent', '层级'),
)

def toc_outdent(path):
    return _edit('升级目录项', lambda t: t.outdent(path))


@function(
    'toc.set', '修改目录项内容',
    '修改目录项的标题、目标文件或锚点。',
    details=(
        '只修改传入的非 None 参数，其余保持不变：\n'
        '  title  新标题（空字符串可清空标题）\n'
        '  dest   新的目标文件（书内规范名或相对 OPF 的 href，可带 "#锚点"）；'
        '传空字符串表示清除指向（同时清除锚点）\n'
        '  frag   新的锚点（空字符串表示清除锚点）\n'
        'dest 带 "#" 且未同时传 frag 时，会自动把 "#" 后的部分作为新锚点；'
        'dest 不带 "#" 且未传 frag 时保留原有锚点。dest 非空时会校验文件在书中存在。\n'
        '返回修改后的目录项字典（结构同 toc.get）。修改直接写回当前书籍并刷新界面。'),
    signature='toc.set(path: str | list[int], title: str = None, dest: str = None, frag: str = None) -> dict',
    params=[
        Param('path', 'str | list[int]', '要修改的目录项路径。'),
        Param('title', 'str', '新标题；None 表示不修改。', default=None, required=False),
        Param('dest', 'str', '新目标文件；None 表示不修改，空字符串表示清除指向。', default=None, required=False),
        Param('frag', 'str', '新锚点；None 表示不修改，空字符串表示清除锚点。', default=None, required=False),
    ],
    returns='修改后的目录项字典（结构同 toc.get）。',
    returns_type='dict',
    raises='未打开书籍、路径不存在或目标文件不存在时抛出 IdeError。',
    example=(
        'toc.set([0], title="第一章 新标题")\n'
        'toc.set([1], dest="OEBPS/text/ch2.xhtml", frag="sec2")\n'
        'toc.set([1], dest="OEBPS/text/ch2.xhtml#sec2")\n'
        'toc.set([1], frag="")  # 只清除锚点'),
    modifies=True,
    keywords=('目录', '修改', '重命名', '指向', 'set', '更新'),
)

def toc_set(path, title=None, dest=None, frag=None):
    return _edit('修改目录项', lambda t: t.set(path, title, dest, frag))


@function(
    'toc.load', '载入可编辑目录对象',
    '把当前目录读入一个内存编辑对象（不立即写回），便于连续执行多步修改。',
    details=(
        '返回 TocEditor 对象，它的方法与同名顶层函数一致：\n'
        '  get(path) / find(...)  读取与搜索\n'
        '  add(title, dest="", frag="", parent=None, index=None) -> 新路径\n'
        '  delete(path, keep_children=False) -> 被删除项\n'
        '  move_up(path, steps=1) / move_down(path, steps=1) / move(path, parent=None, index=None)\n'
        '  indent(path) / outdent(path) / set(path, title=None, dest=None, frag=None)\n'
        '  read() / flat() / text()  查看内存中的当前目录内容\n'
        '  save()  写回书籍\n'
        '所有修改只作用于内存中的目录树；完成全部操作后调用 toc.save(editor)（或 editor.save()）'
        '一次性写回书籍。适合批量添加、批量调整顺序等需要多次操作且只写回一次的场景；'
        '单独一步修改直接调用同名顶层函数更简单。\n'
        '对象的 raw 属性可取得 calibre 原生 TOC 对象，用于高级操作。'),
    signature='toc.load() -> TocEditor',
    returns='目录编辑对象（TocEditor）。',
    returns_type='TocEditor',
    raises='未打开书籍时抛出 IdeError。',
    example=(
        't = toc.load()\n'
        'p = t.add("新章节", book.chapters()[-1]["name"])\n'
        't.set(p, title="新章节（修订）")\n'
        't.move_up(p)\n'
        'toc.save(t)'),
    keywords=('目录', '编辑', '批量', 'load', '组合'),
)

def toc_load():
    c = require_container()
    return TocEditor(_get_toc(c))


@function(
    'toc.save', '写回目录编辑对象',
    '把 toc.load() 返回的目录编辑对象写回当前书籍。',
    details=(
        '自动创建存档点（可在 bookedit 中撤销）、写回 NCX/NAV 并刷新 bookedit 界面与'
        '已打开的目录文件编辑器，同时把书籍标记为未保存（保存到磁盘请再调用 book.save()）。\n'
        '传入的不是 toc.load() 返回的对象时抛出 IdeError。'),
    signature='toc.save(editor: TocEditor) -> str',
    params=[Param('editor', 'TocEditor', 'toc.load() 返回的目录编辑对象。')],
    returns='提示信息。',
    returns_type='str',
    raises='未找到 bookedit 主窗口、未打开书籍、参数无效或写入失败时抛出 IdeError。',
    example='t = toc.load()\nt.add("附录", "OEBPS/text/appendix.xhtml")\ntoc.save(t)',
    modifies=True,
    keywords=('目录', '保存', '写回', 'save', '提交'),
)

def toc_save(editor):
    if isinstance(editor, TocEditor):
        toc = editor.raw
    elif hasattr(editor, '_toc') and hasattr(editor._toc, 'children'):
        toc = editor._toc
    elif hasattr(editor, 'children') and hasattr(editor, 'iterdescendants'):
        # 兼容直接传入 calibre 原生 TOC 对象
        toc = editor
    else:
        raise IdeError('toc.save 需要传入 toc.load() 返回的目录编辑对象（TocEditor）')
    boss = require_boss()
    boss.commit_all_editors_to_container()
    boss.add_savepoint('编辑目录')
    c = require_container()
    try:
        _commit_toc(c, toc)
    except Exception as e:
        try:
            boss.rewind_savepoint()
        except Exception:
            pass
        try:
            runtime.sync_gui(boss, mark_modified=False)
        except Exception:
            pass
        raise IdeError('写入目录失败：%s' % e)
    runtime.sync_gui(boss)
    return '已写回当前书籍的目录'


@function(
    'toc.insert_inline', '插入内嵌目录页',
    '在书籍中生成并插入一个内嵌目录（Inline Table of Contents）页面。',
    details='相当于 bookedit 的「工具 → 插入内嵌目录」：根据当前目录生成一个 HTML 目录页并加入书籍。',
    signature='toc.insert_inline() -> str',
    returns='提示信息。',
    returns_type='str',
    raises='未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。',
    example='toc.insert_inline()',
    modifies=True,
    keywords=('目录', '内嵌', 'inline', '生成'),
)

def toc_insert_inline():
    boss = require_boss()
    require_container()
    boss.commit_all_editors_to_container()
    boss.insert_inline_toc()
    return '已请求生成内嵌目录页'
