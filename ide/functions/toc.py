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
from ..i18n import _

import re

from .. import runtime
from ..registry import Param, function, register_group
from ..runtime import IdeError, require_boss, require_container

register_group(
    'toc', _([{'kind': 'en', 'text': 'Table of contents'}, {'kind': 'zh_cn', 'text': '目录'}]),
    _([{'kind': 'en', 'text': 'Read and edit book table of contents (NCX/NAV): read/search TOC items, add, delete, move up/down, adjust hierarchy, modify titles and links, and generate embedded TOC pages.'}, {'kind': 'zh_cn', 'text': '读取与编辑书籍目录（NCX/NAV）：读取/搜索目录项、添加、删除、上下移动、调整层级、修改标题与指向，以及生成内嵌目录页。'}]))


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
        raise IdeError(_([{'kind': 'en', 'text': 'Failed to read directory: %s'}, {'kind': 'zh_cn', 'text': '读取目录失败：%s'}]) % e)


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
                raise IdeError(_([{'kind': 'en', 'text': 'Cannot resolve directory path: %r (should be of the form [0, 1] or "0.1")'}, {'kind': 'zh_cn', 'text': '无法解析目录路径：%r（应形如 [0, 1] 或 "0.1"）'}]) % (path,))
        return ans
    if isinstance(path, int) and not isinstance(path, bool):
        return [path]
    if isinstance(path, (list, tuple)):
        ans = []
        for x in path:
            if isinstance(x, bool):
                raise IdeError(_([{'kind': 'en', 'text': 'Cannot resolve directory path: %r (path elements should be integer indices)'}, {'kind': 'zh_cn', 'text': '无法解析目录路径：%r（路径元素应为整数索引）'}]) % (path,))
            try:
                ans.append(int(x))
            except (TypeError, ValueError):
                raise IdeError(_([{'kind': 'en', 'text': 'Cannot resolve directory path: %r (path elements should be integer indices)'}, {'kind': 'zh_cn', 'text': '无法解析目录路径：%r（路径元素应为整数索引）'}]) % (path,))
        return ans
    raise IdeError(_([{'kind': 'en', 'text': 'Cannot resolve directory path: %r (should be of the form [0, 1] or "0.1")'}, {'kind': 'zh_cn', 'text': '无法解析目录路径：%r（应形如 [0, 1] 或 "0.1"）'}]) % (path,))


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
        _([{'kind': 'en', 'text': 'The file pointed to by the directory item does not exist: %s (you can use book.chapters() or book.files() to view files within the book)'}, {'kind': 'zh_cn', 'text': '目录项指向的书内文件不存在：%s（可用 book.chapters() 或 book.files() 查看书内文件）'}]) % d)


def _check_steps(steps):
    try:
        n = int(steps)
    except (TypeError, ValueError):
        raise IdeError(_([{'kind': 'en', 'text': 'steps must be an integer'}, {'kind': 'zh_cn', 'text': 'steps 必须是整数'}]))
    if n < 0:
        raise IdeError(_([{'kind': 'en', 'text': 'steps cannot be negative (default 1)'}, {'kind': 'zh_cn', 'text': 'steps 不能为负数（默认 1）'}]))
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
            raise IdeError(_([{'kind': 'en', 'text': 'Table of contents path cannot be empty: cannot perform this operation on the root node'}, {'kind': 'zh_cn', 'text': '目录路径不能为空：不能对目录根节点执行该操作'}]))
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
                    _([{'kind': 'en', 'text': 'Table of contents path %s does not exist: level %d index %d out of range (this level has %d items)'}, {'kind': 'zh_cn', 'text': '目录路径 %s 不存在：第 %d 级索引 %d 越界（该级共 %d 项）'}])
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
                raise IdeError(_([{'kind': 'en', 'text': 'level must be an integer'}, {'kind': 'zh_cn', 'text': 'level 必须是整数'}]))
            if lvl < 0:
                raise IdeError(_([{'kind': 'en', 'text': 'level must be a non-negative integer (0 represents a top-level directory)'}, {'kind': 'zh_cn', 'text': 'level 必须是非负整数（0 表示一级目录）'}]))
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
            d, _sep, frag_in_dest = d.partition('#')
        if d:
            d = _canonical_dest(d)
        f = frag
        if f is None or str(f).strip() == '':
            if frag_in_dest is not None:
                f = frag_in_dest
        f = _clean_frag(f) if d else None
        if not title and not d:
            raise IdeError(_([{'kind': 'en', 'text': 'Adding a table of contents entry requires at least one of a title or a target file (dest) to be non-empty'}, {'kind': 'zh_cn', 'text': '添加目录项需要标题（title）或目标文件（dest）至少一个不为空'}]))
        node = parent_node.add(title, d or None, f)
        n = len(parent_node.children)
        if index is None:
            pos = n - 1
        else:
            try:
                pos = int(index)
            except (TypeError, ValueError):
                raise IdeError(_([{'kind': 'en', 'text': 'The index must be an integer'}, {'kind': 'zh_cn', 'text': 'index 必须是整数'}]))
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
                raise IdeError(_([{'kind': 'en', 'text': 'Cannot move a directory item to itself or under its subitems'}, {'kind': 'zh_cn', 'text': '不能把目录项移动到它自己或它的子项下面'}]))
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
                raise IdeError(_([{'kind': 'en', 'text': 'The index must be an integer'}, {'kind': 'zh_cn', 'text': 'index 必须是整数'}]))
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
            raise IdeError(_([{'kind': 'en', 'text': 'Cannot downgrade: this directory entry is already the first item at its level, no previous sibling available to act as parent'}, {'kind': 'zh_cn', 'text': '无法降级：该目录项已经是同级第一项，没有可以作为父项的前一个兄弟'}]))
        prev = parent.children[idx - 1]
        parent.children.remove(node)
        prev.children.append(node)
        node.parent = prev
        self._dirty = True
        return list(norm[:-1]) + [idx - 1, len(prev.children) - 1]

    def outdent(self, path):
        node, parent, norm, _idx = self._resolve(path)
        if parent is self._toc:
            raise IdeError(_([{'kind': 'en', 'text': 'Cannot upgrade: this directory entry is already a top-level directory'}, {'kind': 'zh_cn', 'text': '无法升级：该目录项已经是第一级目录'}]))
        grand = getattr(parent, 'parent', None)
        if grand is None:
            raise IdeError(_([{'kind': 'en', 'text': 'Cannot upgrade: parent directory node not found'}, {'kind': 'zh_cn', 'text': '无法升级：找不到上级目录节点'}]))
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
                d, _sep, frag_in_dest = d.partition('#')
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
    boss.add_savepoint(_([{'kind': 'en', 'text': 'Edit directory: %s'}, {'kind': 'zh_cn', 'text': '编辑目录：%s'}]) % title)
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
        raise IdeError(_([{'kind': 'en', 'text': 'Failed to write table of contents: %s'}, {'kind': 'zh_cn', 'text': '写入目录失败：%s'}]) % e)
    runtime.sync_gui(boss)
    return result


@function(
    'toc.read', _([{'kind': 'en', 'text': 'Read directory'}, {'kind': 'zh_cn', 'text': '读取目录'}]),
    _([{'kind': 'en', 'text': "Read the current book's table of contents (NCX or NAV) and return a tree structure."}, {'kind': 'zh_cn', 'text': '读取当前书籍的目录（NCX 或 NAV）并返回树状结构。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Returns a list where each element is a first-level directory entry: {"title": title, "dest": target file, "frag": anchor, "children": [subdirectory entry...]}. If there is no directory, return an empty list. To read a single directory entry by path, use toc.get(); Search for directory entries using toc.find().'}, {'kind': 'zh_cn', 'text': '返回一个列表，每个元素是一级目录项：{"title": 标题, "dest": 目标文件, "frag": 锚点, "children": [子目录项...]}。如果没有目录，返回空列表。如果要按路径读取单个目录项，用 toc.get()；搜索目录项用 toc.find()。'}])),
    signature='toc.read() -> list[dict]',
    returns=_([{'kind': 'en', 'text': 'Table of contents tree list.'}, {'kind': 'zh_cn', 'text': '目录树列表。'}]),
    returns_type='list[dict]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open.'}, {'kind': 'zh_cn', 'text': '未打开书籍时抛出 IdeError。'}]),
    example='for item in toc.read():\n    print(item["title"], "->", item["dest"])',
    keywords=('目录', 'toc', 'NCX', 'NAV'),
)

def toc_read():
    c = require_container()
    return TocEditor(_get_toc(c)).read()


@function(
    'toc.flat', _([{'kind': 'en', 'text': 'Read flattened table of contents'}, {'kind': 'zh_cn', 'text': '读取扁平化目录'}]),
    _([{'kind': 'en', 'text': 'Expand the directory tree into a flat list arranged in reading order.'}, {'kind': 'zh_cn', 'text': '把目录树展开为按阅读顺序排列的扁平列表。'}]),
    details=_([{'kind': 'en', 'text': 'For internal use, after reading the table of contents with get_toc(), recursively traverse it. Each item keeps only the keys level/title/dest/frag, suitable for looping through items in reading order.'}, {'kind': 'zh_cn', 'text': '内部用 get_toc() 读取目录后递归遍历，每项只保留 level/title/dest/frag 四个键，适合按阅读顺序循环处理目录项。'}]),
    signature='toc.flat() -> list[dict]',
    returns=_([{'kind': 'en', 'text': 'List, each item as {"level": level (starting from 0), "title": title, "dest": target file, "frag": anchor}.'}, {'kind': 'zh_cn', 'text': '列表，每项为 {"level": 层级(从0开始), "title": 标题, "dest": 目标文件, "frag": 锚点}。'}]),
    returns_type='list[dict]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open.'}, {'kind': 'zh_cn', 'text': '未打开书籍时抛出 IdeError。'}]),
    example='for item in toc.flat():\n    print("  " * item["level"] + item["title"])',
    keywords=('目录', '扁平', 'flat'),
)

def toc_flat():
    c = require_container()
    return TocEditor(_get_toc(c)).flat()


@function(
    'toc.text', _([{'kind': 'en', 'text': 'Table of contents text'}, {'kind': 'zh_cn', 'text': '目录文本'}]),
    _([{'kind': 'en', 'text': 'Convert the current directory into indented text (one item per line).'}, {'kind': 'zh_cn', 'text': '把当前目录转换为带缩进的文本（每行一项）。'}]),
    details=_([{'kind': 'en', 'text': 'Call get_toc()\'s iterdescendants() to traverse the table of contents, returning text indented with tabs according to hierarchy, each line formatted as "\\tTOC: Title --> Target File"; returns an empty string if there is no table of contents.'}, {'kind': 'zh_cn', 'text': '调用 get_toc() 的 iterdescendants() 遍历目录，返回按层级带制表符缩进的文本，每行形如 "\\tTOC: 标题 --> 目标文件"；无目录时返回空字符串。'}]),
    signature='toc.text() -> str',
    returns=_([{'kind': 'en', 'text': 'Multi-line text, each line formatted as "\\tTOC: Title --> Target File".'}, {'kind': 'zh_cn', 'text': '多行文本，每行形如 "\\tTOC: 标题 --> 目标文件"。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open.'}, {'kind': 'zh_cn', 'text': '未打开书籍时抛出 IdeError。'}]),
    example='print(toc.text())',
    keywords=('目录', '文本', 'text'),
)

def toc_text():
    c = require_container()
    return TocEditor(_get_toc(c)).text()


@function(
    'toc.get', _([{'kind': 'en', 'text': 'Read a single directory entry'}, {'kind': 'zh_cn', 'text': '读取单个目录项'}]),
    _([{'kind': 'en', 'text': 'Read a directory item by path (including its sub-items).'}, {'kind': 'zh_cn', 'text': '按路径读取一个目录项（含其子项）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'path is the directory item path: a list of indices starting from 0, e.g., [0, 1] represents the 2nd subitem of the 1st top-level directory item; string notation like "0.1" is also supported; negative indices follow Python list semantics. The return dictionary: {"path": path, "level": level (0 for top-level), "title": title, "dest": target file, "frag": anchor, "children": [child item dictionaries...]}, with children having the same structure and their respective paths.'}, {'kind': 'zh_cn', 'text': 'path 是目录项路径：从 0 开始的索引列表，如 [0, 1] 表示第 1 个一级目录项的第 2 个子项；也支持字符串 "0.1"；负索引与 Python 列表语义一致。\n返回字典：{"path": 路径, "level": 层级(0 为一级), "title": 标题, "dest": 目标文件, "frag": 锚点, "children": [子项字典...]}，子项结构相同且带各自的 path。'}])),
    signature='toc.get(path: str | list[int]) -> dict',
    params=[Param('path', 'str | list[int]', _([{'kind': 'en', 'text': 'Directory item path, for example [0, 1] or "0.1".'}, {'kind': 'zh_cn', 'text': '目录项路径，例如 [0, 1] 或 "0.1"。'}]))],
    returns=_([{'kind': 'en', 'text': 'Dictionary of directory items (including a list of children items).'}, {'kind': 'zh_cn', 'text': '目录项字典（含 children 子项列表）。'}]),
    returns_type='dict',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open or the path does not exist.'}, {'kind': 'zh_cn', 'text': '未打开书籍或路径不存在时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'item = toc.get([0])\nprint(item["title"], "->", item["dest"], item["frag"])\nprint("Number of subitems:", len(item["children"]))'}, {'kind': 'zh_cn', 'text': 'item = toc.get([0])\nprint(item["title"], "->", item["dest"], item["frag"])\nprint("子项数:", len(item["children"]))'}]),
    keywords=('目录', '读取', '单项', 'get', 'path'),
)

def toc_get(path):
    c = require_container()
    return TocEditor(_get_toc(c)).get(path)


@function(
    'toc.find', _([{'kind': 'en', 'text': 'Search Table of Contents Items'}, {'kind': 'zh_cn', 'text': '搜索目录项'}]),
    _([{'kind': 'en', 'text': 'Search directory items by title, target file, or anchor, and return the paths and contents of matching items.'}, {'kind': 'zh_cn', 'text': '按标题、目标文件或锚点搜索目录项，返回匹配项的路径与内容。'}]),
    details=(
        _([{'kind': 'en', 'text': 'The conditions are combined with an \'and\' relationship; if all are omitted, all catalog entries are returned (a flat list with paths). \nquery matches both the title and the target file; title / dest / frag match the corresponding fields respectively; level restricts the level (0 means first-level catalog); when exact=True, exact equality is required (by default, case-insensitive partial match is used).\nEach item returns {"path": path, "level": level, "title": title, "dest": target file, "frag": anchor}, and the path can be passed directly to functions toc.get / toc.set / toc.delete / toc.move.'}, {'kind': 'zh_cn', 'text': '各条件之间是「并且」关系；全部省略时返回所有目录项（带路径的扁平列表）。\nquery 同时匹配标题和目标文件；title / dest / frag 分别匹配对应字段；level 限定层级（0 表示一级目录）；exact=True 时要求完全相等（默认是不区分大小写的包含匹配）。\n每项返回 {"path": 路径, "level": 层级, "title": 标题, "dest": 目标文件, "frag": 锚点}，可直接把其中的 path 传给 toc.get / toc.set / toc.delete / toc.move 等函数。'}])),
    signature='toc.find(query: str = None, title: str = None, dest: str = None, frag: str = None, level: int = None, exact: bool = False) -> list[dict]',
    params=[
        Param('query', 'str', _([{'kind': 'en', 'text': 'Keywords to search for in both the title and target file.'}, {'kind': 'zh_cn', 'text': '同时在标题和目标文件中搜索的关键词。'}]), default=None, required=False),
        Param('title', 'str', _([{'kind': 'en', 'text': 'Search by title.'}, {'kind': 'zh_cn', 'text': '按标题搜索。'}]), default=None, required=False),
        Param('dest', 'str', _([{'kind': 'en', 'text': 'Search by target file name.'}, {'kind': 'zh_cn', 'text': '按目标文件名搜索。'}]), default=None, required=False),
        Param('frag', 'str', _([{'kind': 'en', 'text': 'Search by anchor (with or without "#").'}, {'kind': 'zh_cn', 'text': '按锚点搜索（可带不带 "#"）。'}]), default=None, required=False),
        Param('level', 'int', _([{'kind': 'en', 'text': 'Match only the specified level (0 means first-level directory).'}, {'kind': 'zh_cn', 'text': '只匹配指定层级（0 表示一级目录）。'}]), default=None, required=False),
        Param('exact', 'bool', _([{'kind': 'en', 'text': 'When True, require exact equality; by default, include match (both case-insensitive).'}, {'kind': 'zh_cn', 'text': 'True 时要求完全相等，默认包含匹配（都不区分大小写）。'}]), default=False, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'List of matching directory entries (in reading order).'}, {'kind': 'zh_cn', 'text': '匹配的目录项列表（按阅读顺序）。'}]),
    returns_type='list[dict]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open or the parameters are invalid.'}, {'kind': 'zh_cn', 'text': '未打开书籍或参数无效时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'for m in toc.find("Chapter 2"):\n    print(m["path"], m["title"], "->", m["dest"])\npath = toc.find(dest="ch2.xhtml")[0]["path"]\nprint(toc.get(path)["title"])'}, {'kind': 'zh_cn', 'text': 'for m in toc.find("第二章"):\n    print(m["path"], m["title"], "->", m["dest"])\npath = toc.find(dest="ch2.xhtml")[0]["path"]\nprint(toc.get(path)["title"])'}]),
    keywords=('目录', '搜索', '查找', 'find', '定位'),
)

def toc_find(query=None, title=None, dest=None, frag=None, level=None, exact=False):
    c = require_container()
    return TocEditor(_get_toc(c)).find(query, title, dest, frag, level, exact)


@function(
    'toc.add', _([{'kind': 'en', 'text': 'Add directory entry'}, {'kind': 'zh_cn', 'text': '添加目录项'}]),
    _([{'kind': 'en', 'text': 'Add a new entry to the table of contents, returning the path of the new entry.'}, {'kind': 'zh_cn', 'text': '在目录中添加一个新的目录项，返回新项的路径。'}]),
    details=(
        _([{'kind': 'en', 'text': 'By default, add at the end of the root level (first-level directory); use \'parent\' to specify the parent path to add a child item; use \'index\' to specify the insertion position (starting from 0, negative index counts from the end, if omitted it will be appended to the end). \n\'dest\' is the target file\'s in-book standard name (e.g., "OEBPS/text/ch3.xhtml", or it can be the href relative to the OPF); if \'dest\' contains \'#\', it will automatically be split into the target file and anchor (e.g., "ch3.xhtml#sec1"); if \'dest\' is not empty, it will check that the file exists in the book. If you only want to create a group title, leave \'dest\' empty. \nModifications are written directly back to the current book (automatically creating a save point and refreshing the interface); it returns the path of the new toc item, which can continue to be passed to other functions.'}, {'kind': 'zh_cn', 'text': '默认在根级（一级目录）末尾添加；用 parent 指定父项路径即可添加子项；用 index 指定插入位置（0 开始，负索引从末尾数，省略则追加到最后）。\ndest 是目标文件的书内规范名（如 "OEBPS/text/ch3.xhtml"，也可以用相对 OPF 的 href）；dest 中带 "#" 时会自动拆分为目标文件与锚点（如 "ch3.xhtml#sec1"）；dest 非空时会校验该文件在书中存在。只建立分组标题时 dest 留空即可。\n修改直接写回当前书籍（自动创建存档点并刷新界面）；返回新目录项的路径，可继续传给其他函数。'}])),
    signature='toc.add(title: str, dest: str = "", frag: str = "", parent: str | list[int] = None, index: int = None) -> list[int]',
    params=[
        Param('title', 'str', _([{'kind': 'en', 'text': 'Directory item title.'}, {'kind': 'zh_cn', 'text': '目录项标题。'}])),
        Param('dest', 'str', _([{'kind': 'en', 'text': 'The in-book canonical name or href of the target file, can include "#anchor"; leave empty for a group title without a link.'}, {'kind': 'zh_cn', 'text': '目标文件的书内规范名或 href，可带 "#锚点"；留空表示无链接的分组标题。'}]), default='', required=False),
        Param('frag', 'str', _([{'kind': 'en', 'text': 'Anchor name (can be with or without "#"); if dest already has "#", it can be omitted.'}, {'kind': 'zh_cn', 'text': '锚点名称（带不带 "#" 都可以）；dest 已带 "#" 时省略即可。'}]), default='', required=False),
        Param('parent', 'str | list[int]', _([{'kind': 'en', 'text': "Parent directory item's path; None or an empty list means adding to the top-level directory."}, {'kind': 'zh_cn', 'text': '父目录项的路径；None 或空列表表示添加到一级目录。'}]), default=None, required=False),
        Param('index', 'int', _([{'kind': 'en', 'text': 'Insertion position among siblings (starting at 0, negative index counts from the end); if omitted, append to the end.'}, {'kind': 'zh_cn', 'text': '在同级中的插入位置（0 开始，负索引从末尾数）；省略则追加到末尾。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Path of the new directory entry (index list).'}, {'kind': 'zh_cn', 'text': '新目录项的路径（索引列表）。'}]),
    returns_type='list[int]',
    raises=_([{'kind': 'en', 'text': 'Raises IdeError if no book is open, the parent path does not exist, the target file does not exist, or both the title and target are empty.'}, {'kind': 'zh_cn', 'text': '未打开书籍、父路径不存在、目标文件不存在或标题与目标都为空时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'chs = book.chapters()\np = toc.add("Chapter 3", chs[-1]["name"])\ntoc.add("Chapter 3 Section 1", chs[-1]["name"], "sec1", parent=p)\nprint("New item path:", p)'}, {'kind': 'zh_cn', 'text': 'chs = book.chapters()\np = toc.add("第三章", chs[-1]["name"])\ntoc.add("第三章 第一节", chs[-1]["name"], "sec1", parent=p)\nprint("新项路径:", p)'}])),
    modifies=True,
    keywords=('目录', '添加', '新增', 'add', '插入'),
)

def toc_add(title, dest='', frag='', parent=None, index=None):
    return _edit(_([{'kind': 'en', 'text': 'Add directory entry'}, {'kind': 'zh_cn', 'text': '添加目录项'}]), lambda t: t.add(title, dest, frag, parent, index))


@function(
    'toc.delete', _([{'kind': 'en', 'text': 'Delete directory item'}, {'kind': 'zh_cn', 'text': '删除目录项'}]),
    _([{'kind': 'en', 'text': 'Delete an item in the directory; optionally keep its sub-items and promote them to the original level.'}, {'kind': 'zh_cn', 'text': '删除目录中的某一项；可选择保留其子项并提升到原层级。'}]),
    details=(
        _([{'kind': 'en', 'text': 'path points to the directory entry to be deleted. By default, it deletes along with all its sub-items; when keep_children=True, only this item itself is deleted, and its sub-items are promoted to its original position in order. \nReturns the content snapshot of the deleted item (including path/title/dest/frag/children). Modifications are written directly back to the current book and the interface is refreshed.'}, {'kind': 'zh_cn', 'text': 'path 指向要删除的目录项。默认连同其所有子项一起删除；keep_children=True 时只删除这一项本身，把它的子项按原顺序提升到它所在的位置。\n返回被删除项的内容快照（含 path/title/dest/frag/children）。修改直接写回当前书籍并刷新界面。'}])),
    signature='toc.delete(path: str | list[int], keep_children: bool = False) -> dict',
    params=[
        Param('path', 'str | list[int]', _([{'kind': 'en', 'text': 'Path of the directory item to delete.'}, {'kind': 'zh_cn', 'text': '要删除的目录项路径。'}])),
        Param('keep_children', 'bool', _([{'kind': 'en', 'text': 'When True, keep child items and promote them to the position of the deleted item; by default, delete along with child items.'}, {'kind': 'zh_cn', 'text': 'True 时保留子项并把它们提升到被删除项的位置；默认连同子项一起删除。'}]), default=False, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Snapshot dictionary of deleted directory items.'}, {'kind': 'zh_cn', 'text': '被删除目录项的快照字典。'}]),
    returns_type='dict',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open or the path does not exist.'}, {'kind': 'zh_cn', 'text': '未打开书籍或路径不存在时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'removed = toc.delete([1])\nprint("Deleted:", removed["title"])\n# Only delete the group title, keep the items below:\ntoc.delete([0], keep_children=True)'}, {'kind': 'zh_cn', 'text': 'removed = toc.delete([1])\nprint("已删除:", removed["title"])\n# 只删除分组标题、保留下面的子项：\ntoc.delete([0], keep_children=True)'}]),
    modifies=True,
    keywords=('目录', '删除', '移除', 'delete', 'remove'),
)

def toc_delete(path, keep_children=False):
    return _edit(_([{'kind': 'en', 'text': 'Delete directory item'}, {'kind': 'zh_cn', 'text': '删除目录项'}]), lambda t: t.delete(path, keep_children))


@function(
    'toc.move_up', _([{'kind': 'en', 'text': 'Move table of contents item up'}, {'kind': 'zh_cn', 'text': '目录项上移'}]),
    _([{'kind': 'en', 'text': 'Move a directory item up several positions within the same level.'}, {'kind': 'zh_cn', 'text': '把目录项在同级中向上移动若干位。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Swap positions with the preceding sibling item; steps indicates the number of steps to move (default is 1), and it remains unchanged when already at the very front. This only affects the sibling order and does not change the hierarchy; for moving across levels or parents, please use toc.move(). Returns the new path after moving (same as the original path if already at the front). Modifications are written directly back to the current book and the interface is refreshed.'}, {'kind': 'zh_cn', 'text': '与它前面的同级目录项交换位置；steps 为移动步数（默认 1），已到同级最前面时保持不变。只影响同级顺序，不改变层级；跨层级或跨父项移动请用 toc.move()。\n返回移动后的新路径（已在最前时与原路径相同）。修改直接写回当前书籍并刷新界面。'}])),
    signature='toc.move_up(path: str | list[int], steps: int = 1) -> list[int]',
    params=[
        Param('path', 'str | list[int]', _([{'kind': 'en', 'text': 'The path of the directory entry to move.'}, {'kind': 'zh_cn', 'text': '要移动的目录项路径。'}])),
        Param('steps', 'int', _([{'kind': 'en', 'text': 'Number of steps to move up, default is 1.'}, {'kind': 'zh_cn', 'text': '向上移动的步数，默认 1。'}]), default=1, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'New path after moving.'}, {'kind': 'zh_cn', 'text': '移动后的新路径。'}]),
    returns_type='list[int]',
    raises=_([{'kind': 'en', 'text': 'Raises IdeError if no book is open, the path does not exist, or steps is negative.'}, {'kind': 'zh_cn', 'text': '未打开书籍、路径不存在或 steps 为负数时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'p = toc.move_up([1])\nprint("New position:", p)'}, {'kind': 'zh_cn', 'text': 'p = toc.move_up([1])\nprint("新位置:", p)'}]),
    modifies=True,
    keywords=('目录', '上移', '移动', 'move_up', '排序'),
)

def toc_move_up(path, steps=1):
    return _edit(_([{'kind': 'en', 'text': 'Move up directory item'}, {'kind': 'zh_cn', 'text': '上移目录项'}]), lambda t: t.move_up(path, steps))


@function(
    'toc.move_down', _([{'kind': 'en', 'text': 'Move table of contents item down'}, {'kind': 'zh_cn', 'text': '目录项下移'}]),
    _([{'kind': 'en', 'text': 'Move a directory item down several positions within the same level.'}, {'kind': 'zh_cn', 'text': '把目录项在同级中向下移动若干位。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Swap positions with the sibling directory item behind it; steps is the number of steps to move (default is 1), and it remains unchanged when it reaches the end of the siblings. Only affects the order among siblings and does not change the hierarchy; for moving across levels or parent items, please use toc.move(). Returns the new path after moving (same as the original path if already at the end). Modifications are written directly back to the current book and the interface is refreshed.'}, {'kind': 'zh_cn', 'text': '与它后面的同级目录项交换位置；steps 为移动步数（默认 1），已到同级最后面时保持不变。只影响同级顺序，不改变层级；跨层级或跨父项移动请用 toc.move()。\n返回移动后的新路径（已在最后时与原路径相同）。修改直接写回当前书籍并刷新界面。'}])),
    signature='toc.move_down(path: str | list[int], steps: int = 1) -> list[int]',
    params=[
        Param('path', 'str | list[int]', _([{'kind': 'en', 'text': 'The path of the directory entry to move.'}, {'kind': 'zh_cn', 'text': '要移动的目录项路径。'}])),
        Param('steps', 'int', _([{'kind': 'en', 'text': 'Number of steps to move down, default is 1.'}, {'kind': 'zh_cn', 'text': '向下移动的步数，默认 1。'}]), default=1, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'New path after moving.'}, {'kind': 'zh_cn', 'text': '移动后的新路径。'}]),
    returns_type='list[int]',
    raises=_([{'kind': 'en', 'text': 'Raises IdeError if no book is open, the path does not exist, or steps is negative.'}, {'kind': 'zh_cn', 'text': '未打开书籍、路径不存在或 steps 为负数时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'p = toc.move_down([0])\nprint("New position:", p)'}, {'kind': 'zh_cn', 'text': 'p = toc.move_down([0])\nprint("新位置:", p)'}]),
    modifies=True,
    keywords=('目录', '下移', '移动', 'move_down', '排序'),
)

def toc_move_down(path, steps=1):
    return _edit(_([{'kind': 'en', 'text': 'Move down directory item'}, {'kind': 'zh_cn', 'text': '下移目录项'}]), lambda t: t.move_down(path, steps))


@function(
    'toc.move', _([{'kind': 'en', 'text': 'Move directory item to the specified location'}, {'kind': 'zh_cn', 'text': '移动目录项到指定位置'}]),
    _([{'kind': 'en', 'text': 'Move a directory item to a specified position under a specified parent item (can cross levels and branches).'}, {'kind': 'zh_cn', 'text': '把目录项移动到指定父项下的指定位置（可跨层级、跨分支）。'}]),
    details=(
        _([{'kind': 'en', 'text': "path is the directory item to be moved; parent is the path of the target parent (None or an empty list indicates a top-level directory/root); index is the final position of the item in the target parent's children after moving (0-based, negative indices count from the end, if omitted it will be placed at the end). \n\nA directory item cannot be moved to itself or under its own children. Returns the new path after moving. Only the order or hierarchy is adjusted, titles and targets are not changed; modifications are written directly back to the current book and the interface is refreshed."}, {'kind': 'zh_cn', 'text': 'path 是要移动的目录项；parent 是目标父项的路径（None 或空列表表示一级目录/根）；index 是移动后该项在目标父项 children 中的最终位置（0 开始，负索引从末尾数，省略则放到最后）。\n不能把目录项移动到它自身或它的子项之下。返回移动后的新路径。只调整顺序或层级、不改变标题和目标；修改直接写回当前书籍并刷新界面。'}])),
    signature='toc.move(path: str | list[int], parent: str | list[int] = None, index: int = None) -> list[int]',
    params=[
        Param('path', 'str | list[int]', _([{'kind': 'en', 'text': 'The path of the directory entry to move.'}, {'kind': 'zh_cn', 'text': '要移动的目录项路径。'}])),
        Param('parent', 'str | list[int]', _([{'kind': 'en', 'text': 'Target parent item path; None or an empty list means move to the top-level directory.'}, {'kind': 'zh_cn', 'text': '目标父项路径；None 或空列表表示移到一级目录。'}]), default=None, required=False),
        Param('index', 'int', _([{'kind': 'en', 'text': 'Final position within the target parent (starting at 0, negative index counts from the end); if omitted, place at the end.'}, {'kind': 'zh_cn', 'text': '在目标父项中的最终位置（0 开始，负索引从末尾数）；省略则放到最后。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'New path after moving.'}, {'kind': 'zh_cn', 'text': '移动后的新路径。'}]),
    returns_type='list[int]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open, the path does not exist, or the target parent is itself/its child.'}, {'kind': 'zh_cn', 'text': '未打开书籍、路径不存在或目标父项是其自身/子项时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': '# Move the 2nd top-level item under the 1st top-level item as the first sub-item\ntoc.move([1], [0], 0)\n# Move back to the end of the top-level directory\ntoc.move([0, 0], None)'}, {'kind': 'zh_cn', 'text': '# 把第 2 个一级项移到第 1 个一级项之下，作为第一个子项\ntoc.move([1], [0], 0)\n# 移回一级目录末尾\ntoc.move([0, 0], None)'}]),
    modifies=True,
    keywords=('目录', '移动', 'move', '跨层级', '重排'),
)

def toc_move(path, parent=None, index=None):
    return _edit(_([{'kind': 'en', 'text': 'Move directory item'}, {'kind': 'zh_cn', 'text': '移动目录项'}]), lambda t: t.move(path, parent, index))


@function(
    'toc.indent', _([{'kind': 'en', 'text': 'Directory item downgrade (becomes a subitem)'}, {'kind': 'zh_cn', 'text': '目录项降级（变为子项）'}]),
    _([{'kind': 'en', 'text': 'Demote a directory item by one level, making it the last child of the previous sibling item.'}, {'kind': 'zh_cn', 'text': '把目录项降一级，成为前一个同级目录项的最后一个子项。'}]),
    details=(
        _([{'kind': 'en', 'text': "Equivalent to 'Indent/Outdent' in the table of contents editor: this item will become the last child of its previous sibling, increasing the level by 1. If it is already the first item at its level (no previous sibling to attach to), an IdeError will be thrown. Returns the new path after outdenting. The modification is directly written back to the current book and the interface is refreshed."}, {'kind': 'zh_cn', 'text': '相当于目录编辑器里的「缩进/降级」：该项会成为它前一个兄弟的最后一个子项，层级加 1。如果它已经是同级的第一个项（没有前一个兄弟可用于承接），会抛出 IdeError。\n返回降级后的新路径。修改直接写回当前书籍并刷新界面。'}])),
    signature='toc.indent(path: str | list[int]) -> list[int]',
    params=[Param('path', 'str | list[int]', _([{'kind': 'en', 'text': 'Path of directory entry to downgrade.'}, {'kind': 'zh_cn', 'text': '要降级的目录项路径。'}]))],
    returns=_([{'kind': 'en', 'text': 'New path after downgrade.'}, {'kind': 'zh_cn', 'text': '降级后的新路径。'}]),
    returns_type='list[int]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open, the path does not exist, or the item is already the first item at its level.'}, {'kind': 'zh_cn', 'text': '未打开书籍、路径不存在或该项已是同级第一项时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'p = toc.indent([1])\nprint("Degraded path:", p)'}, {'kind': 'zh_cn', 'text': 'p = toc.indent([1])\nprint("降级后的路径:", p)'}]),
    modifies=True,
    keywords=('目录', '降级', '子项', '缩进', 'indent', '层级'),
)

def toc_indent(path):
    return _edit(_([{'kind': 'en', 'text': 'Downgrade directory entry'}, {'kind': 'zh_cn', 'text': '降级目录项'}]), lambda t: t.indent(path))


@function(
    'toc.outdent', _([{'kind': 'en', 'text': 'Promote table of contents item (upgrade by one level)'}, {'kind': 'zh_cn', 'text': '目录项升级（提升一级）'}]),
    _([{'kind': 'en', 'text': 'Promote a directory item by one level, making it a sibling of its parent (immediately after the parent).'}, {'kind': 'zh_cn', 'text': '把目录项提升一级，成为其父项的兄弟（紧跟在父项之后）。'}]),
    details=(
        _([{'kind': 'en', 'text': "Equivalent to 'Outdent/Promote' in the directory editor: this item is moved out from the current parent item to become a sibling of the parent, directly after the parent, reducing its level by 1, while its own child items remain unchanged. If it is already a top-level item (has no parent), an IdeError will be thrown. \nReturns the new path after promotion. Modifications are written directly back to the current book and the interface is refreshed."}, {'kind': 'zh_cn', 'text': '相当于目录编辑器里的「取消缩进/升级」：该项从当前父项下移出，成为父项的兄弟并紧跟父项之后，层级减 1，其自身的子项保持不动。若它已经是一级目录项（没有父项），会抛出 IdeError。\n返回升级后的新路径。修改直接写回当前书籍并刷新界面。'}])),
    signature='toc.outdent(path: str | list[int]) -> list[int]',
    params=[Param('path', 'str | list[int]', _([{'kind': 'en', 'text': 'Path of the directory item to upgrade.'}, {'kind': 'zh_cn', 'text': '要升级的目录项路径。'}]))],
    returns=_([{'kind': 'en', 'text': 'New path after upgrade.'}, {'kind': 'zh_cn', 'text': '升级后的新路径。'}]),
    returns_type='list[int]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open, the path does not exist, or the item is already a top-level directory.'}, {'kind': 'zh_cn', 'text': '未打开书籍、路径不存在或该项已经是一级目录时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'p = toc.outdent([0, 1])\nprint("Upgraded path:", p)'}, {'kind': 'zh_cn', 'text': 'p = toc.outdent([0, 1])\nprint("升级后的路径:", p)'}]),
    modifies=True,
    keywords=('目录', '升级', '父级', '取消缩进', 'outdent', '层级'),
)

def toc_outdent(path):
    return _edit(_([{'kind': 'en', 'text': 'Upgrade directory entry'}, {'kind': 'zh_cn', 'text': '升级目录项'}]), lambda t: t.outdent(path))


@function(
    'toc.set', _([{'kind': 'en', 'text': 'Modify Catalog Entry Content'}, {'kind': 'zh_cn', 'text': '修改目录项内容'}]),
    _([{'kind': 'en', 'text': 'Modify the title, target file, or anchor of the catalog entry.'}, {'kind': 'zh_cn', 'text': '修改目录项的标题、目标文件或锚点。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Only modify the incoming non-None parameters, leaving the rest unchanged:\n  title  New title (an empty string can clear the title)\n  dest   New target file (standard name within the book or href relative to OPF, can include "#anchor"); passing an empty string clears the reference (and also clears the anchor)\n  frag   New anchor (an empty string clears the anchor)\nIf dest contains a "#" and frag is not provided, the part after "#" will automatically be used as the new anchor; if dest does not contain a "#" and frag is not provided, the original anchor is retained. When dest is not empty, it will check that the file exists in the book.\nReturns the modified table of contents item dictionary (same structure as toc.get). Modifications are written directly back to the current book and the interface is refreshed.'}, {'kind': 'zh_cn', 'text': '只修改传入的非 None 参数，其余保持不变：\n  title  新标题（空字符串可清空标题）\n  dest   新的目标文件（书内规范名或相对 OPF 的 href，可带 "#锚点"）；传空字符串表示清除指向（同时清除锚点）\n  frag   新的锚点（空字符串表示清除锚点）\ndest 带 "#" 且未同时传 frag 时，会自动把 "#" 后的部分作为新锚点；dest 不带 "#" 且未传 frag 时保留原有锚点。dest 非空时会校验文件在书中存在。\n返回修改后的目录项字典（结构同 toc.get）。修改直接写回当前书籍并刷新界面。'}])),
    signature='toc.set(path: str | list[int], title: str = None, dest: str = None, frag: str = None) -> dict',
    params=[
        Param('path', 'str | list[int]', _([{'kind': 'en', 'text': 'Path of the directory item to modify.'}, {'kind': 'zh_cn', 'text': '要修改的目录项路径。'}])),
        Param('title', 'str', _([{'kind': 'en', 'text': 'New title; None means do not modify.'}, {'kind': 'zh_cn', 'text': '新标题；None 表示不修改。'}]), default=None, required=False),
        Param('dest', 'str', _([{'kind': 'en', 'text': 'New target file; None means do not modify, empty string means clear the reference.'}, {'kind': 'zh_cn', 'text': '新目标文件；None 表示不修改，空字符串表示清除指向。'}]), default=None, required=False),
        Param('frag', 'str', _([{'kind': 'en', 'text': 'New anchor; None means do not modify, empty string means clear the anchor.'}, {'kind': 'zh_cn', 'text': '新锚点；None 表示不修改，空字符串表示清除锚点。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Modified catalog entry dictionary (same structure as toc.get).'}, {'kind': 'zh_cn', 'text': '修改后的目录项字典（结构同 toc.get）。'}]),
    returns_type='dict',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open, the path does not exist, or the target file does not exist.'}, {'kind': 'zh_cn', 'text': '未打开书籍、路径不存在或目标文件不存在时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'toc.set([0], title="Chapter 1 New Title")\ntoc.set([1], dest="OEBPS/text/ch2.xhtml", frag="sec2")\ntoc.set([1], dest="OEBPS/text/ch2.xhtml#sec2")\ntoc.set([1], frag="")  # Only clear the anchor'}, {'kind': 'zh_cn', 'text': 'toc.set([0], title="第一章 新标题")\ntoc.set([1], dest="OEBPS/text/ch2.xhtml", frag="sec2")\ntoc.set([1], dest="OEBPS/text/ch2.xhtml#sec2")\ntoc.set([1], frag="")  # 只清除锚点'}])),
    modifies=True,
    keywords=('目录', '修改', '重命名', '指向', 'set', '更新'),
)

def toc_set(path, title=None, dest=None, frag=None):
    return _edit(_([{'kind': 'en', 'text': 'Modify Catalog Entry'}, {'kind': 'zh_cn', 'text': '修改目录项'}]), lambda t: t.set(path, title, dest, frag))


@function(
    'toc.load', _([{'kind': 'en', 'text': 'Load editable directory object'}, {'kind': 'zh_cn', 'text': '载入可编辑目录对象'}]),
    _([{'kind': 'en', 'text': 'Read the current directory into an in-memory editing object (without immediately writing back), to facilitate executing multiple sequential edits.'}, {'kind': 'zh_cn', 'text': '把当前目录读入一个内存编辑对象（不立即写回），便于连续执行多步修改。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Returns a TocEditor object, whose methods are consistent with the top-level functions of the same name:\n  get(path) / find(...)  read and search\n  add(title, dest="", frag="", parent=None, index=None) -> new path\n  delete(path, keep_children=False) -> deleted item\n  move_up(path, steps=1) / move_down(path, steps=1) / move(path, parent=None, index=None)\n  indent(path) / outdent(path) / set(path, title=None, dest=None, frag=None)\n  read() / flat() / text()  view the current table of contents in memory\n  save()  write back to the book\nAll modifications only affect the in-memory table of contents; after completing all operations, call toc.save(editor) (or editor.save()) once to write back to the book. Suitable for scenarios where multiple operations are needed such as batch addition or batch reordering and only written back once; for a single-step modification, calling the top-level function of the same name is simpler.\nThe object\'s raw attribute can access the native calibre TOC object, for advanced operations.'}, {'kind': 'zh_cn', 'text': '返回 TocEditor 对象，它的方法与同名顶层函数一致：\n  get(path) / find(...)  读取与搜索\n  add(title, dest="", frag="", parent=None, index=None) -> 新路径\n  delete(path, keep_children=False) -> 被删除项\n  move_up(path, steps=1) / move_down(path, steps=1) / move(path, parent=None, index=None)\n  indent(path) / outdent(path) / set(path, title=None, dest=None, frag=None)\n  read() / flat() / text()  查看内存中的当前目录内容\n  save()  写回书籍\n所有修改只作用于内存中的目录树；完成全部操作后调用 toc.save(editor)（或 editor.save()）一次性写回书籍。适合批量添加、批量调整顺序等需要多次操作且只写回一次的场景；单独一步修改直接调用同名顶层函数更简单。\n对象的 raw 属性可取得 calibre 原生 TOC 对象，用于高级操作。'}])),
    signature='toc.load() -> TocEditor',
    returns=_([{'kind': 'en', 'text': 'Table of contents editing object (TocEditor).'}, {'kind': 'zh_cn', 'text': '目录编辑对象（TocEditor）。'}]),
    returns_type='TocEditor',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open.'}, {'kind': 'zh_cn', 'text': '未打开书籍时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 't = toc.load()\np = t.add("New Chapter", book.chapters()[-1]["name"])\nt.set(p, title="New Chapter (Revised)")\nt.move_up(p)\ntoc.save(t)'}, {'kind': 'zh_cn', 'text': 't = toc.load()\np = t.add("新章节", book.chapters()[-1]["name"])\nt.set(p, title="新章节（修订）")\nt.move_up(p)\ntoc.save(t)'}])),
    keywords=('目录', '编辑', '批量', 'load', '组合'),
)

def toc_load():
    c = require_container()
    return TocEditor(_get_toc(c))


@function(
    'toc.save', _([{'kind': 'en', 'text': 'Write back table of contents editor object'}, {'kind': 'zh_cn', 'text': '写回目录编辑对象'}]),
    _([{'kind': 'en', 'text': 'Write the catalog object returned by toc.load() back to the current book.'}, {'kind': 'zh_cn', 'text': '把 toc.load() 返回的目录编辑对象写回当前书籍。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Automatically create a save point (can be undone in bookedit), write back NCX/NAV and refresh the bookedit interface and any open directory file editors, while marking the book as unsaved (to save to disk, please call book.save() again). An IdeError is thrown if the passed-in object is not one returned by toc.load().'}, {'kind': 'zh_cn', 'text': '自动创建存档点（可在 bookedit 中撤销）、写回 NCX/NAV 并刷新 bookedit 界面与已打开的目录文件编辑器，同时把书籍标记为未保存（保存到磁盘请再调用 book.save()）。\n传入的不是 toc.load() 返回的对象时抛出 IdeError。'}])),
    signature='toc.save(editor: TocEditor) -> str',
    params=[Param('editor', 'TocEditor', _([{'kind': 'en', 'text': 'toc.load() returns the directory editor object.'}, {'kind': 'zh_cn', 'text': 'toc.load() 返回的目录编辑对象。'}]))],
    returns=_([{'kind': 'en', 'text': 'Prompt information.'}, {'kind': 'zh_cn', 'text': '提示信息。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the bookedit main window is not found, the book is not open, the parameters are invalid, or writing fails.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口、未打开书籍、参数无效或写入失败时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 't = toc.load()\nt.add("Appendix", "OEBPS/text/appendix.xhtml")\ntoc.save(t)'}, {'kind': 'zh_cn', 'text': 't = toc.load()\nt.add("附录", "OEBPS/text/appendix.xhtml")\ntoc.save(t)'}]),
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
        raise IdeError(_([{'kind': 'en', 'text': 'toc.save requires passing in the directory editor object returned by toc.load() (TocEditor)'}, {'kind': 'zh_cn', 'text': 'toc.save 需要传入 toc.load() 返回的目录编辑对象（TocEditor）'}]))
    boss = require_boss()
    boss.commit_all_editors_to_container()
    boss.add_savepoint(_([{'kind': 'en', 'text': 'Edit directory'}, {'kind': 'zh_cn', 'text': '编辑目录'}]))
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
        raise IdeError(_([{'kind': 'en', 'text': 'Failed to write table of contents: %s'}, {'kind': 'zh_cn', 'text': '写入目录失败：%s'}]) % e)
    runtime.sync_gui(boss)
    return _([{'kind': 'en', 'text': "Written back to current book's directory"}, {'kind': 'zh_cn', 'text': '已写回当前书籍的目录'}])


@function(
    'toc.insert_inline', _([{'kind': 'en', 'text': 'Insert Embedded Table of Contents Page'}, {'kind': 'zh_cn', 'text': '插入内嵌目录页'}]),
    _([{'kind': 'en', 'text': 'Generate and insert an Inline Table of Contents page in the book.'}, {'kind': 'zh_cn', 'text': '在书籍中生成并插入一个内嵌目录（Inline Table of Contents）页面。'}]),
    details=_([{'kind': 'en', 'text': "Equivalent to bookedit 'Tools → Insert Embedded Directory': generate an HTML directory page based on the current directory and add it to the book."}, {'kind': 'zh_cn', 'text': '相当于 bookedit 的「工具 → 插入内嵌目录」：根据当前目录生成一个 HTML 目录页并加入书籍。'}]),
    signature='toc.insert_inline() -> str',
    returns=_([{'kind': 'en', 'text': 'Prompt information.'}, {'kind': 'zh_cn', 'text': '提示信息。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found. Throws IdeError if the book is not open.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。'}]),
    example='toc.insert_inline()',
    modifies=True,
    keywords=('目录', '内嵌', 'inline', '生成'),
)

def toc_insert_inline():
    boss = require_boss()
    require_container()
    boss.commit_all_editors_to_container()
    boss.insert_inline_toc()
    return _([{'kind': 'en', 'text': 'Embedded table of contents page generation requested'}, {'kind': 'zh_cn', 'text': '已请求生成内嵌目录页'}])
