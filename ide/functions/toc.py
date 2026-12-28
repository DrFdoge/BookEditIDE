#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
目录（TOC）函数库（命名空间 ``toc``）。

封装 bookedit 的目录读取与生成：读取当前目录（NCX/NAV）的树状结构、
以纯文本形式打印目录、生成内嵌目录页等。
"""

from __future__ import absolute_import, division, print_function, unicode_literals

from .. import runtime
from ..registry import Param, function, register_group
from ..runtime import IdeError, require_boss, require_container

register_group(
    'toc', '目录',
    '读取书籍的目录（NCX/NAV）结构、生成内嵌目录页。')


def _toc_node_to_dict(node):
    return {
        'title': node.title or '',
        'dest': node.dest or '',
        'frag': node.frag or '',
        'children': [_toc_node_to_dict(c) for c in node.children],
    }


@function(
    'toc.read', '读取目录',
    '读取当前书籍的目录（NCX 或 NAV）并返回树状结构。',
    details=(
        '返回一个列表，每个元素是一级目录项：{"title": 标题, "dest": 目标文件, '
        '"frag": 锚点, "children": [子目录项...]}。如果没有目录，返回空列表。'),
    signature='toc.read() -> list[dict]',
    returns='目录树列表。',
    returns_type='list[dict]',
    raises='未打开书籍时抛出 IdeError。',
    example='for item in toc.read():\n    print(item["title"], "->", item["dest"])',
    keywords=('目录', 'toc', 'NCX', 'NAV'),
)

def toc_read():
    c = require_container()
    from calibre.ebooks.oeb.polish.toc import get_toc
    toc = get_toc(c, verify_destinations=False)
    return [_toc_node_to_dict(child) for child in toc.children]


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
    from calibre.ebooks.oeb.polish.toc import get_toc
    toc = get_toc(c, verify_destinations=False)
    ans = []

    def walk(node, level):
        for child in node.children:
            ans.append({
                'level': level, 'title': child.title or '',
                'dest': child.dest or '', 'frag': child.frag or '',
            })
            walk(child, level + 1)

    walk(toc, 0)
    return ans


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
    from calibre.ebooks.oeb.polish.toc import get_toc
    toc = get_toc(c, verify_destinations=False)
    lines = []
    for item in toc.iterdescendants():
        if isinstance(item, tuple):
            level, node = item
        else:
            level, node = 0, item
        frag = ('#' + node.frag) if node.frag else ''
        lines.append('%s%s --> %s%s' % ('\t' * level, node.title or '', node.dest or '', frag))
    return '\n'.join(lines)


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
