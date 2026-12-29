#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
toc 目录编辑函数单元测试（不需要 bookedit 主窗口，但需要 calibre 运行环境）。

在临时目录构造一个真实 EPUB（EPUB2：NCX 目录 + 3 个章节），用 calibre 的
Container 打开，然后用假的 boss 替换 require_boss/require_container，
逐项验证 toc.get / toc.find / toc.add / toc.delete / toc.move_up /
toc.move_down / toc.move / toc.indent / toc.outdent / toc.set /
toc.load + toc.save 是否真的把修改写回了容器。

用法::

    calibre-debug -e tests/unit_toc.py
"""

from __future__ import absolute_import, division, print_function, unicode_literals

import os
import shutil
import sys
import tempfile
import traceback

PLUGIN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PLUGIN_DIR not in sys.path:
    sys.path.insert(0, PLUGIN_DIR)

RESULTS = []
FAIL = []


def check(name, cond, detail=''):
    RESULTS.append((name, bool(cond)))
    print('[%s] %s%s' % ('PASS' if cond else 'FAIL', name,
                         (' :: ' + str(detail)[:400]) if detail and not cond else ''),
          flush=True)
    if not cond:
        FAIL.append(name)


XHTML = '''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml">
<head><title>%(title)s</title></head>
<body><h1 id="top">%(title)s</h1><p>正文内容</p><h2 id="sec1">小节</h2></body>
</html>
'''

CONTAINER_XML = '''<?xml version="1.0" encoding="utf-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
'''

OPF = '''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="2.0" unique-identifier="uuid_id">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:title>测试书籍</dc:title>
    <dc:language>zh</dc:language>
    <dc:creator>测试作者</dc:creator>
    <dc:identifier id="uuid_id">urn:uuid:12345678-1234-1234-1234-123456789012</dc:identifier>
  </metadata>
  <manifest>
    <item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>
    <item id="ch1" href="text/ch1.xhtml" media-type="application/xhtml+xml"/>
    <item id="ch2" href="text/ch2.xhtml" media-type="application/xhtml+xml"/>
    <item id="ch3" href="text/ch3.xhtml" media-type="application/xhtml+xml"/>
  </manifest>
  <spine toc="ncx">
    <itemref idref="ch1"/>
    <itemref idref="ch2"/>
    <itemref idref="ch3"/>
  </spine>
</package>
'''

NCX = '''<?xml version="1.0" encoding="utf-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
  <head>
    <meta name="dtb:uid" content="urn:uuid:12345678-1234-1234-1234-123456789012"/>
    <meta name="dtb:depth" content="2"/>
    <meta name="dtb:totalPageCount" content="0"/>
    <meta name="dtb:maxPageNumber" content="0"/>
  </head>
  <docTitle><text>测试书籍</text></docTitle>
  <navMap>
    <navPoint id="n1" playOrder="1">
      <navLabel><text>第一章</text></navLabel>
      <content src="text/ch1.xhtml"/>
      <navPoint id="n2" playOrder="2">
        <navLabel><text>第一章 第一节</text></navLabel>
        <content src="text/ch1.xhtml#sec1"/>
      </navPoint>
      <navPoint id="n3" playOrder="3">
        <navLabel><text>第一章 第二节</text></navLabel>
        <content src="text/ch1.xhtml#sec1"/>
      </navPoint>
    </navPoint>
    <navPoint id="n4" playOrder="4">
      <navLabel><text>第二章</text></navLabel>
      <content src="text/ch2.xhtml"/>
    </navPoint>
    <navPoint id="n5" playOrder="5">
      <navLabel><text>第三章</text></navLabel>
      <content src="text/ch3.xhtml"/>
    </navPoint>
  </navMap>
</ncx>
'''


def build_epub(dirpath):
    """在 dirpath 构造一个解包形式的 EPUB2 目录。"""
    os.makedirs(os.path.join(dirpath, 'META-INF'))
    os.makedirs(os.path.join(dirpath, 'OEBPS', 'text'))
    with open(os.path.join(dirpath, 'mimetype'), 'w') as f:
        f.write('application/epub+zip')
    with open(os.path.join(dirpath, 'META-INF', 'container.xml'), 'w') as f:
        f.write(CONTAINER_XML)
    with open(os.path.join(dirpath, 'OEBPS', 'content.opf'), 'w') as f:
        f.write(OPF)
    with open(os.path.join(dirpath, 'OEBPS', 'toc.ncx'), 'w') as f:
        f.write(NCX)
    for i, title in enumerate(('第一章', '第二章', '第三章'), 1):
        with open(os.path.join(dirpath, 'OEBPS', 'text', 'ch%d.xhtml' % i), 'w') as f:
            f.write(XHTML % {'title': title})


class FakeBoss(object):
    """替代 bookedit 的 Boss：记录调用，不做真实界面操作。"""

    def __init__(self):
        self.savepoints = 0
        self.syncs = 0

    def commit_all_editors_to_container(self):
        return False

    def add_savepoint(self, msg):
        self.savepoints += 1

    def rewind_savepoint(self):
        pass

    def apply_container_update_to_gui(self, mark_as_modified=True):
        self.syncs += 1


def titles(nodes):
    """把 toc.read() 的树变成 (标题, 子项标题列表...) 便于比较。"""
    return [(n['title'], titles(n['children'])) for n in nodes]


def main():
    from calibre.ebooks.oeb.polish.container import get_container

    from ide.functions import toc as T
    from ide import runtime

    tmpdir = tempfile.mkdtemp(prefix='bide_toc_')
    bookdir = os.path.join(tmpdir, 'book')
    build_epub(bookdir)

    c = get_container(bookdir, tweak_mode=False)
    boss = FakeBoss()
    T.require_container = lambda: c
    T.require_boss = lambda: boss

    try:
        # ---- 读取 ----
        tree = T.toc_read()
        check('toc.read 读取初始目录', titles(tree) == [
            ('第一章', [('第一章 第一节', []), ('第一章 第二节', [])]),
            ('第二章', []), ('第三章', [])], titles(tree))

        flat = T.toc_flat()
        check('toc.flat 扁平化顺序与层级',
              [(x['level'], x['title']) for x in flat] ==
              [(0, '第一章'), (1, '第一章 第一节'), (1, '第一章 第二节'), (0, '第二章'), (0, '第三章')],
              flat)

        txt = T.toc_text()
        check('toc.text 缩进文本',
              txt.splitlines()[:2] == ['第一章 --> OEBPS/text/ch1.xhtml',
                                       '\t第一章 第一节 --> OEBPS/text/ch1.xhtml#sec1'],
              txt)

        g = T.toc_get([0, 1])
        check('toc.get 按路径读取子项',
              g['title'] == '第一章 第二节' and g['level'] == 1 and g['path'] == [0, 1]
              and g['dest'] == 'OEBPS/text/ch1.xhtml' and g['frag'] == 'sec1', g)
        check('toc.get 字符串路径与负索引', T.toc_get('0.1')['title'] == '第一章 第二节'
              and T.toc_get([-1])['title'] == '第三章')
        check('toc.get 返回包含子项',
              len(T.toc_get([0])['children']) == 2
              and T.toc_get([0])['children'][0]['path'] == [0, 0], T.toc_get([0]))

        try:
            T.toc_get([9])
            check('toc.get 越界抛 IdeError', False)
        except runtime.IdeError as e:
            check('toc.get 越界抛 IdeError', '越界' in str(e), str(e))

        found = T.toc_find('第二节')
        check('toc.find 按关键词',
              len(found) == 1 and found[0]['path'] == [0, 1] and found[0]['level'] == 1, found)
        found = T.toc_find(dest='ch2')
        check('toc.find 按目标文件', [m['title'] for m in found] == ['第二章'], found)
        found = T.toc_find(frag='sec1')
        check('toc.find 按锚点',
              [m['title'] for m in found] == ['第一章 第一节', '第一章 第二节'], found)
        found = T.toc_find(level=0)
        check('toc.find 按层级',
              [m['title'] for m in found] == ['第一章', '第二章', '第三章'], found)
        found = T.toc_find(title='章', exact=True)
        check('toc.find exact 完全匹配', found == [], found)
        found = T.toc_find()
        check('toc.find 无条件返回全部', len(found) == 5
              and len(T.toc_find(exact=True)) == 5, found)

        # ---- 添加 ----
        p = T.toc_add('第四章', 'OEBPS/text/ch3.xhtml')
        check('toc.add 根级追加', p == [3], p)
        p2 = T.toc_add('附录', 'text/ch3.xhtml#sec1')
        check('toc.add href 形式与 "#" 拆分锚点', p2 == [4], p2)
        after = T.toc_read()
        check('toc.add 写回容器',
              after[3]['title'] == '第四章' and after[3]['dest'] == 'OEBPS/text/ch3.xhtml'
              and after[4]['title'] == '附录' and after[4]['frag'] == 'sec1'
              and after[4]['dest'] == 'OEBPS/text/ch3.xhtml', after[3:])

        p3 = T.toc_add('第四章 子项', 'OEBPS/text/ch3.xhtml', 'sec1', parent=[3])
        check('toc.add 指定父项', p3 == [3, 0], p3)
        p4 = T.toc_add('插在最前', 'OEBPS/text/ch2.xhtml', index=0)
        check('toc.add 指定 index=0', p4 == [0], p4)
        check('toc.add index 生效', T.toc_read()[0]['title'] == '插在最前'
              and T.toc_read()[1]['title'] == '第一章', titles(T.toc_read())[:2])
        # 复原：删掉插在最前的那项
        T.toc_delete([0])
        check('toc.delete 删除成功', titles(T.toc_read())[0] == ('第一章',
              [('第一章 第一节', []), ('第一章 第二节', [])]), titles(T.toc_read())[:2])

        # 校验：不存在的目标文件必须报错
        try:
            T.toc_add('坏项', 'OEBPS/text/not-exist.xhtml')
            check('toc.add 校验目标文件存在', False)
        except runtime.IdeError as e:
            check('toc.add 校验目标文件存在', '不存在' in str(e), str(e))
        # 只建立分组标题（dest 留空）
        pg = T.toc_add('分组标题')
        check('toc.add 无链接分组标题',
              T.toc_get(pg)['title'] == '分组标题' and T.toc_get(pg)['dest'] == '',
              T.toc_get(pg))
        T.toc_delete(pg)

        # ---- 修改 ----
        r = T.toc_set([1], title='第二章（修订）')
        check('toc.set 改标题', r['title'] == '第二章（修订）'
              and T.toc_read()[1]['title'] == '第二章（修订）', r)
        r = T.toc_set([1], dest='OEBPS/text/ch3.xhtml', frag='sec1')
        check('toc.set 改指向与锚点', r['dest'] == 'OEBPS/text/ch3.xhtml'
              and r['frag'] == 'sec1', r)
        r = T.toc_set([1], dest='text/ch2.xhtml#sec1')
        check('toc.set dest 带 "#" 自动拆锚点', r['dest'] == 'OEBPS/text/ch2.xhtml'
              and r['frag'] == 'sec1', r)
        r = T.toc_set([1], dest='OEBPS/text/ch2.xhtml')
        check('toc.set 不带 "#" 保留原锚点', r['dest'] == 'OEBPS/text/ch2.xhtml'
              and r['frag'] == 'sec1', r)
        r = T.toc_set([1], frag='')
        check('toc.set 清除锚点', r['frag'] == '' and r['dest'] == 'OEBPS/text/ch2.xhtml', r)
        r = T.toc_set([1], title='第二章')
        check('toc.set 只改标题不动指向', r['dest'] == 'OEBPS/text/ch2.xhtml' and r['title'] == '第二章', r)
        try:
            T.toc_set([1], dest='OEBPS/text/nope.xhtml')
            check('toc.set 校验目标文件存在', False)
        except runtime.IdeError as e:
            check('toc.set 校验目标文件存在', '不存在' in str(e), str(e))

        # ---- 上下移动 ----
        before = titles(T.toc_read())
        p = T.toc_move_up([1])
        check('toc.move_up 返回新路径', p == [0], p)
        check('toc.move_up 生效', titles(T.toc_read())[:2] == [
            ('第二章', []), ('第一章', [('第一章 第一节', []), ('第一章 第二节', [])])],
            titles(T.toc_read())[:2])
        p = T.toc_move_up([0])
        check('toc.move_up 已在最前保持不变', p == [0], p)
        p = T.toc_move_down([0])
        check('toc.move_down 返回新路径', p == [1], p)
        check('toc.move_down 恢复原顺序', titles(T.toc_read()) == before, titles(T.toc_read()))
        p = T.toc_move_down([2], steps=5)
        check('toc.move_down 超界停在末尾', p == [4], p)
        p = T.toc_move_up([4], steps=2)
        check('toc.move_up 多步', p == [2], p)
        check('toc.move_up 多步结果', titles(T.toc_read())[2:] == [
            ('第三章', []), ('第四章', [('第四章 子项', [])]), ('附录', [])],
            titles(T.toc_read())[2:])
        try:
            T.toc_move_up([0], -1)
            check('toc.move_up 负步数报错', False)
        except runtime.IdeError:
            check('toc.move_up 负步数报错', True)

        # 无实际变化时不写回、不创建存档点
        sp0 = boss.savepoints
        T.toc_move_up([0])  # 已在最前，实际没变
        check('无变化时不创建存档点', boss.savepoints == sp0,
              (boss.savepoints, sp0))

        # ---- 层级（降级/升级）----
        p = T.toc_indent([1])
        check('toc.indent 返回新路径', p == [0, 2], p)
        check('toc.indent 成为前一个兄弟的末子项',
              titles(T.toc_read())[0] == (
                  '第一章', [('第一章 第一节', []), ('第一章 第二节', []), ('第二章', [])]),
              titles(T.toc_read())[0])
        # 复位：把降级的项升级回来
        p = T.toc_outdent([0, 2])
        check('toc.outdent 返回新路径', p == [1], p)
        check('toc.outdent 恢复到原顺序', titles(T.toc_read())[:2] == [
            ('第一章', [('第一章 第一节', []), ('第一章 第二节', [])]), ('第二章', [])],
            titles(T.toc_read())[:2])
        try:
            T.toc_indent([0])
            check('toc.indent 首项无法降级', False)
        except runtime.IdeError as e:
            check('toc.indent 首项无法降级', '降级' in str(e), str(e))
        try:
            T.toc_outdent([0])
            check('toc.outdent 一级项无法升级', False)
        except runtime.IdeError as e:
            check('toc.outdent 一级项无法升级', '升级' in str(e), str(e))

        # 降级检查：把 [2]（第三章）降级到 [1]（第二章）之下
        p = T.toc_indent([2])
        tree2 = titles(T.toc_read())
        check('toc.indent 语义正确',
              p == [1, 0] and tree2[1] == ('第二章', [('第三章', [])]), (p, tree2))
        T.toc_outdent([1, 0])

        # ---- move（跨分支）----
        # 此时目录：0 第一章[第一节, 第二节]，1 第二章，2 第三章，
        #           3 第四章[第四章 子项]，4 附录
        before_move = titles(T.toc_read())
        p = T.toc_move([2], parent=[0], index=0)
        tree3 = titles(T.toc_read())
        check('toc.move 跨分支到指定位置',
              p == [0, 0] and tree3[0] == ('第一章', [('第三章', []),
              ('第一章 第一节', []), ('第一章 第二节', [])]), (p, tree3[0]))
        p = T.toc_move([0, 0], parent=None)
        tree4 = titles(T.toc_read())
        check('toc.move 移回根级末尾',
              p == [4] and tree4[-1] == ('第三章', []), (p, tree4[-1]))
        p = T.toc_move([4], index=2)
        check('toc.move 按 index 插回原位', p == [2] and titles(T.toc_read()) == before_move,
              (p, titles(T.toc_read())[:3]))
        try:
            T.toc_move([0], parent=[0, 0])
            check('toc.move 不能移到自身子项', False)
        except runtime.IdeError as e:
            check('toc.move 不能移到自身子项', '自己' in str(e) or '子项' in str(e), str(e))
        try:
            T.toc_move([0], parent=[0])
            check('toc.move 不能移到自身', False)
        except runtime.IdeError:
            check('toc.move 不能移到自身', True)

        # ---- delete keep_children ----
        p = T.toc_get([0])
        removed = T.toc_delete([0], keep_children=True)
        tree5 = titles(T.toc_read())
        check('toc.delete keep_children 保留子项并提升',
              removed['title'] == '第一章' and removed['children'][0]['title'] == '第一章 第一节'
              and tree5[0] == ('第一章 第一节', []) and tree5[1] == ('第一章 第二节', []),
              (removed, tree5[:3]))
        # 重新添加一个分组项并带子项后整体删除
        p = T.toc_add('分组', parent=None, index=0)
        T.toc_add('子项A', 'OEBPS/text/ch1.xhtml', parent=p)
        removed = T.toc_delete(p)
        check('toc.delete 默认连同子项删除',
              removed['title'] == '分组' and len(removed['children']) == 1
              and '分组' not in [t[0] for t in titles(T.toc_read())],
              (removed, titles(T.toc_read())))
        try:
            T.toc_delete([99])
            check('toc.delete 越界报错', False)
        except runtime.IdeError:
            check('toc.delete 越界报错', True)

        # ---- 批量 load / save ----
        # 重建一份干净的书来测 load/save
        shutil.rmtree(bookdir)
        build_epub(bookdir)
        c3 = get_container(bookdir, tweak_mode=False)
        T.require_container = lambda: c3
        t = T.toc_load()
        before_sp = boss.savepoints
        p1 = t.add('新章', 'OEBPS/text/ch3.xhtml')
        t.set(p1, title='新章（修订）')
        p1 = t.move_up(p1)
        check('toc.load 修改只在内存中（尚未写回）',
              [n['title'] for n in T.toc_read()] == ['第一章', '第二章', '第三章'],
              [n['title'] for n in T.toc_read()])
        check('toc.load 内存读取',
              [n['title'] for n in t.read()] == ['第一章', '第二章', '新章（修订）', '第三章'],
              [n['title'] for n in t.read()])
        check('toc.load 未创建存档点', boss.savepoints == before_sp)
        msg = T.toc_save(t)
        check('toc.save 返回提示', '已写回' in msg, msg)
        check('toc.save 创建了存档点并刷新界面',
              boss.savepoints == before_sp + 1 and boss.syncs >= 1)
        check('toc.save 写回结果',
              [n['title'] for n in T.toc_read()] == ['第一章', '第二章', '新章（修订）', '第三章'],
              [n['title'] for n in T.toc_read()])

        # 组合 API：先读内存目录再写回，子项结构保持
        t2 = T.toc_load()
        t2.add('第二章 子项', 'OEBPS/text/ch2.xhtml', parent=[1], index=0)
        check('toc.load 连续 add 子项', t2.get([1])['children'][0]['title'] == '第二章 子项',
              t2.get([1]))
        t2.save()
        check('editor.save() 写回',
              T.toc_read()[1]['children'][0]['title'] == '第二章 子项', T.toc_read()[1])

        try:
            T.toc_save('不是编辑对象')
            check('toc.save 参数校验', False)
        except runtime.IdeError:
            check('toc.save 参数校验', True)

        # NCX 文件本身是否已被真正序列化
        ncx = c3.raw_data('OEBPS/toc.ncx')
        check('NCX 文件包含修改后的标题', '新章（修订）' in ncx and '第二章 子项' in ncx,
              ncx[:300])

        # ---- 错误路径 ----
        try:
            T.toc_set('abc', title='x')
            check('非法路径提示', False)
        except runtime.IdeError as e:
            check('非法路径提示', '路径' in str(e), str(e))
        try:
            T.toc_get(None)
            check('空路径报错', False)
        except runtime.IdeError as e:
            check('空路径报错', '不能为空' in str(e), str(e))
    except Exception:
        traceback.print_exc()
        check('测试过程未抛异常', False, traceback.format_exc()[-800:])
    finally:
        try:
            shutil.rmtree(tmpdir)
        except Exception:
            pass

    print('\n==== 汇总：%d 项，通过 %d，失败 %d ====' % (
        len(RESULTS), sum(1 for r in RESULTS if r[1]), len(FAIL)), flush=True)
    for name in FAIL:
        print('  FAIL:', name)
    return 0 if not FAIL else 1


if __name__ == '__main__':
    sys.exit(main())
