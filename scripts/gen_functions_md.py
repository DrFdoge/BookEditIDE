#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
根据函数注册表生成 docs/FUNCTIONS.md（完整的中文函数库参考）。

文档内容全部来自 ``ide.functions.*`` 中的 ``@function(...)`` 元数据：

* 分组说明与分组内函数索引；
* 每个函数的标题、摘要、完整签名、详细说明、参数表、返回值、异常、
  是否修改书籍、关键词与示例代码；
* 按字母排序的全函数索引、关键词索引、选择器语法与导入补全说明。

用法::

    calibre-debug -e scripts/gen_functions_md.py
    calibre-debug -e scripts/gen_functions_md.py -- --out docs/FUNCTIONS.md
    calibre-debug -e scripts/gen_functions_md.py -- --check   # 仅检查是否最新

（函数实现模块依赖 calibre 运行时，因此需要用 calibre-debug 运行。）
"""

import argparse
import io
import os
import sys

PLUGIN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PLUGIN_DIR not in sys.path:
    sys.path.insert(0, PLUGIN_DIR)

from ide import catalog, registry  # noqa: E402


def esc_cell(text):
    """转义 Markdown 表格单元格内容（竖线、换行）。"""
    s = '' if text is None else str(text)
    return s.replace('|', '\\|').replace('\r', '').replace('\n', '<br>')


def esc_code(text):
    """把文本放进单行反引号时避免内容含反引号破坏格式。"""
    s = '' if text is None else str(text)
    if '`' not in s:
        return '`%s`' % s
    return '`` %s ``' % s


def esc_code_cell(text):
    """表格单元格中的代码：转义竖线并包成反引号。"""
    s = '' if text is None else str(text)
    return esc_code(s.replace('|', '\\|'))


def fn_anchor(name):
    return 'fn-' + name.replace('.', '-')


def group_anchor(gid):
    return 'group-' + gid


def render_param_table(params):
    if not params:
        return ['（无参数）', '']
    lines = [
        '| 参数 | 类型 | 必填 | 默认值 | 说明 |',
        '|---|---|---|---|---|',
    ]
    for p in params:
        default = p.get('default')
        if default is None:
            default_txt = '—'
        else:
            default_txt = esc_code(default)
        required = '是' if p.get('required', True) else '否'
        type_txt = p.get('type') or '—'
        lines.append('| %s | %s | %s | %s | %s |' % (
            esc_code(p.get('name', '')),
            esc_code_cell(type_txt) if p.get('type') else esc_cell(type_txt),
            required,
            default_txt,
            esc_cell(p.get('desc', '')),
        ))
    lines.append('')
    return lines


def render_function(doc):
    lines = []
    name = doc['name']
    title = doc.get('title') or ''
    lines.append('<a id="%s"></a>' % fn_anchor(name))
    lines.append('')
    lines.append('### `%s` — %s' % (name, title))
    lines.append('')
    summary = doc.get('summary') or ''
    if summary:
        lines.append('**摘要**：%s' % summary)
        lines.append('')
    lines.append('**签名**：')
    lines.append('')
    lines.append('```python')
    lines.append(doc.get('signature') or (name + '()'))
    lines.append('```')
    lines.append('')
    details = doc.get('details') or ''
    if details:
        lines.append('**详细说明**：%s' % details)
        lines.append('')

    lines.append('**参数**：')
    lines.append('')
    lines.extend(render_param_table(doc.get('params') or []))

    ret_type = doc.get('returns_type') or ''
    ret_desc = doc.get('returns') or ''
    if ret_desc or ret_type:
        if ret_type:
            lines.append('**返回值**：%s %s' % (esc_code(ret_type), ret_desc))
        else:
            lines.append('**返回值**：%s' % ret_desc)
        lines.append('')

    raises = doc.get('raises') or ''
    if raises:
        lines.append('**异常**：%s' % raises)
        lines.append('')

    if doc.get('modifies'):
        lines.append('**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 '
                     '`book.save()` 保存（或在 bookedit 界面中确认保存）。')
        lines.append('')

    keywords = doc.get('keywords') or []
    if keywords:
        lines.append('**关键词**：%s' % '、'.join(esc_code(k) for k in keywords))
        lines.append('')

    example = doc.get('example') or ''
    if example:
        lines.append('**示例**：')
        lines.append('')
        lines.append('```python')
        lines.append(example)
        lines.append('```')
        lines.append('')

    lines.append('---')
    lines.append('')
    return lines


def render_doc(groups, docs_by_name):
    all_docs = []
    for g in groups:
        for f in g['functions']:
            all_docs.append(docs_by_name[f['name']])

    lines = []
    lines.append('# BookEdit IDE 函数库参考')
    lines.append('')
    lines.append('> 本文件由 `scripts/gen_functions_md.py` 根据函数注册表自动生成，请勿手工修改。')
    lines.append('> 要补充或修正文档，请编辑 `ide/functions/*.py` 中对应 `@function(...)` 的元数据后重新生成：')
    lines.append('>')
    lines.append('> ```bash')
    lines.append('> calibre-debug -e scripts/gen_functions_md.py')
    lines.append('> ```')
    lines.append('')
    lines.append('在 IDE 左侧函数库中单击任意函数可查看同样的中文文档；输入函数前缀、'
                 '输入 `book.`、`files.` 等命名空间前缀，或导入 Python 模块后输入 `模块.`，'
                 '补全列表都会给出对应成员。')
    lines.append('')
    lines.append('共 **%d** 个内置函数，分为 **%d** 个命名空间。' % (len(all_docs), len(groups)))
    lines.append('')

    # 分组速查
    lines.append('## 目录')
    lines.append('')
    for g in groups:
        lines.append('- [%s（`%s`）](#%s) — %d 个函数%s' % (
            g.get('title') or g['id'], g['id'], group_anchor(g['id']),
            len(g['functions']),
            ('：' + g['description']) if g.get('description') else ''))
    lines.append('- [全部函数索引（按字母排序）](#alphabetical-index)')
    lines.append('- [关键词索引](#keyword-index)')
    lines.append('- [选择器语法（`ui.*` / `inspect.*` 通用）](#selectors)')
    lines.append('- [通用约定与错误提示](#conventions)')
    lines.append('')

    # 各分组
    for g in groups:
        lines.append('<a id="%s"></a>' % group_anchor(g['id']))
        lines.append('')
        lines.append('## %s（`%s`）' % (g.get('title') or g['id'], g['id']))
        lines.append('')
        if g.get('description'):
            lines.append(g['description'])
            lines.append('')
        if g.get('details'):
            lines.append('**本组详细说明**：')
            lines.append('')
            lines.append('```text')
            lines.append(str(g['details']).rstrip('\n'))
            lines.append('```')
            lines.append('')
        lines.append('**本组函数索引**：')
        lines.append('')
        lines.append('| 函数 | 说明 | 修改书籍 |')
        lines.append('|---|---|---|')
        for f in g['functions']:
            d = docs_by_name[f['name']]
            lines.append('| [`%s`](#%s) | %s | %s |' % (
                d['name'], fn_anchor(d['name']), esc_cell(d.get('title') or ''),
                '是' if d.get('modifies') else '—'))
        lines.append('')
        for f in g['functions']:
            lines.extend(render_function(docs_by_name[f['name']]))

    # 字母索引
    lines.append('<a id="alphabetical-index"></a>')
    lines.append('')
    lines.append('## 全部函数索引（按字母排序）')
    lines.append('')
    lines.append('| 函数 | 中文名 | 分组 | 一句说明 | 修改书籍 |')
    lines.append('|---|---|---|---|---|')
    for d in sorted(all_docs, key=lambda x: x['name']):
        lines.append('| [`%s`](#%s) | %s | %s | %s | %s |' % (
            d['name'], fn_anchor(d['name']), esc_cell(d.get('title') or ''),
            esc_cell(d.get('group_title') or d.get('group') or ''),
            esc_cell(d.get('summary') or ''),
            '是' if d.get('modifies') else '—'))
    lines.append('')

    # 关键词索引
    kw_map = {}
    for d in all_docs:
        for kw in d.get('keywords') or []:
            kw_map.setdefault(str(kw), []).append(d)
    lines.append('<a id="keyword-index"></a>')
    lines.append('')
    lines.append('## 关键词索引')
    lines.append('')
    lines.append('按中文/英文关键词查找函数，便于在脚本里快速定位 API：')
    lines.append('')
    lines.append('| 关键词 | 相关函数 |')
    lines.append('|---|---|')
    for kw in sorted(kw_map, key=lambda x: x.lower()):
        funcs = sorted(kw_map[kw], key=lambda x: x['name'])
        refs = ', '.join('[`%s`](#%s)' % (d['name'], fn_anchor(d['name'])) for d in funcs)
        lines.append('| %s | %s |' % (esc_cell(kw), esc_cell(refs)))
    lines.append('')

    # 选择器语法
    lines.append('<a id="selectors"></a>')
    lines.append('')
    lines.append('## 选择器语法（`ui.*` 与 `inspect.*` 通用）')
    lines.append('')
    lines.append('```text')
    lines.append('action:save-book              按 QAction 的 sid（菜单/工具栏动作）')
    lines.append('action:保存                    按动作显示文本')
    lines.append('#objectName                   按 objectName 精确匹配')
    lines.append('.QPushButton                  按类名（含子类）')
    lines.append('QLineEdit[placeholder=搜索]    按类名 + 属性（text/title/tooltip/objectName/placeholder）')
    lines.append('text:保存                      按显示文本包含匹配')
    lines.append('kind:button                   按类别（button/input/check/list/menu/action/other）')
    lines.append('```')
    lines.append('')
    lines.append('多个选择器条件之间可以用空格组合；匹配不到控件时相关函数会抛出 `IdeError`。')
    lines.append('')

    # 通用约定
    lines.append('<a id="conventions"></a>')
    lines.append('')
    lines.append('## 通用约定与错误提示')
    lines.append('')
    lines.append('- **命名空间注入**：脚本运行时自动注入 `book`、`files`、`editor`、`ui`、`inspect`、'
                 '`preview`、`toc`、`check`、`polish`、`text`、`html`、`app` 以及「我的函数」，无需手动导入。')
    lines.append('- **导入模块的补全**：在脚本中执行 `import os`、`from pathlib import Path`、'
                 '`import calibre.ebooks as eb` 等导入后，输入 `os.`、`Path.`、`eb.` 时补全列表'
                 '会通过 `catalog.get_module_members()` 列出模块内的函数、类、子模块与常量，'
                 '并显示签名或 docstring 摘要。')
    lines.append('- **错误提示**：在 bookedit 之外调用、未打开书籍、找不到控件、文件不存在等情况会抛出 '
                 '`IdeError`（中文说明）；脚本异常会显示在 IDE 底部控制台的「错误」标签页中，'
                 '并附带 traceback。')
    lines.append('- **标记为修改书籍**：标注「⚠ 修改书籍」的函数会改动当前书籍的内容（内存中的容器），'
                 '记得用 `book.save()` 保存。')
    lines.append('- **最后一个表达式**：脚本最后一个顶层表达式会被求值并显示在「结果」标签页中。')
    lines.append('')
    lines.append('---')
    lines.append('')
    lines.append('共 %d 个内置函数。' % len(all_docs))
    lines.append('')
    return '\n'.join(lines)


def generate():
    catalog.load_functions()
    errs = catalog.load_errors()
    if errs:
        raise SystemExit('函数库加载出错：\n' + '\n'.join(errs))
    groups = []
    docs_by_name = {}
    for g in registry.iter_groups():
        gd = {
            'id': g['id'],
            'title': g.get('title', g['id']),
            'description': g.get('description', ''),
            'details': g.get('details', ''),
            'functions': [spec.to_catalog_dict() for spec in g['functions']],
        }
        groups.append(gd)
        for spec in g['functions']:
            docs_by_name[spec.name] = catalog.get_doc(spec.name)
    return render_doc(groups, docs_by_name)


def main():
    ap = argparse.ArgumentParser(description='生成 BookEdit IDE 函数库参考文档')
    ap.add_argument('--out', default=os.path.join(PLUGIN_DIR, 'docs', 'FUNCTIONS.md'),
                    help='输出路径（默认 docs/FUNCTIONS.md）')
    ap.add_argument('--check', action='store_true',
                    help='只检查输出文件是否与生成结果一致（不一致时返回非零退出码）')
    args = ap.parse_args()

    content = generate()
    out = os.path.abspath(args.out)
    if args.check:
        old = ''
        if os.path.isfile(out):
            with io.open(out, 'r', encoding='utf-8') as f:
                old = f.read()
        if old == content:
            print('文档已是最新：%s' % out)
            return 0
        print('文档不是最新，请重新生成：%s' % out)
        return 1
    parent = os.path.dirname(out)
    if parent and not os.path.isdir(parent):
        os.makedirs(parent)
    with io.open(out, 'w', encoding='utf-8') as f:
        f.write(content)
    print('已生成：%s（%d 行）' % (out, content.count('\n') + 1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
