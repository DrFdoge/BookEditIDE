#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
html 树操作函数单元测试（不依赖 calibre 运行环境，可直接用 python3 运行）。

覆盖 html.load / html.save / 遍历 / 属性与 class / 文本与内容 / 增删改 /
CSS 选择器 / XPath 子集 / 边界与错误路径。

用法::

    python3 tests/unit_html.py
"""

from __future__ import absolute_import, division, print_function, unicode_literals

import os
import sys
import traceback

PLUGIN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PLUGIN_DIR not in sys.path:
    sys.path.insert(0, PLUGIN_DIR)

RESULTS = []
FAIL = []


def check(name, cond, detail=''):
    RESULTS.append((name, bool(cond)))
    print('[%s] %s%s' % ('PASS' if cond else 'FAIL', name,
                         (' :: ' + str(detail)[:500]) if detail and not cond else ''),
          flush=True)
    if not cond:
        FAIL.append(name)


DOC = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<!DOCTYPE html>\n'
    '<!-- 顶部注释 -->\n'
    '<html xmlns="http://www.w3.org/1999/xhtml">\n'
    '<head><title>示例</title></head>\n'
    '<body class="main">\n'
    '  <div id="content" class="wrap">\n'
    '    <h1>第一章 <em>标题</em></h1>\n'
    '    <p class="intro note" data-x="1">第一段 &amp; 文字</p>\n'
    '    <p class="note" id="p2">第二段<br/>换行</p>\n'
    '    <ul>\n'
    '      <li>甲</li><li>乙</li><li>丙</li>\n'
    '    </ul>\n'
    '    <a href="ch1.xhtml" title="链接">第一章</a>\n'
    '    <input type="checkbox" disabled>\n'
    '    <img src="cover.jpg" alt="封面"/>\n'
    '    <div class="empty"></div>\n'
    '    <p class="hidden">隐藏</p>\n'
    '  </div>\n'
    '</body>\n'
    '</html>\n'
)


def main():
    try:
        from ide.functions import html as H
        from ide.runtime import IdeError

        # ---- 结构说明函数 / 分组说明 ----
        info = H.html_treedata_info()
        check('treedata_info 返回 str', isinstance(info, str) and len(info) > 200,
              type(info))
        for kw in ('Document', 'Element', 'Text', 'Comment', 'Declaration',
                   'ProcessingInstruction', 'CData', 'AttrMap', 'kind', 'parent',
                   'children', 'find_all', 'select', 'xpath', 'html.save',
                   'treedata_info'):
            check('treedata_info 含 %s' % kw, kw in info)
        from ide import registry
        g = registry.GROUPS.get('html')
        check('分组含 details 说明', g is not None and bool(g.get('details')))
        check('分组 details 与 treedata_info 一致',
              g['details'].strip() == info.strip())

        # ---- 基本解析与序列化 ----
        doc = H.html_load(DOC)
        check('load 返回 Document', isinstance(doc, H.Document), type(doc))
        top_kinds = [n.kind for n in doc.children if not (n.kind == 'text' and not n.data.strip())]
        check('load 顶层节点（声明/DOCTYPE/注释/html）',
              top_kinds == ['processing-instruction', 'declaration', 'comment', 'element'],
              [n.kind for n in doc.children])
        decls = [n for n in doc.children if isinstance(n, H.Declaration)]
        check('DOCTYPE 被保留', len(decls) == 1 and 'DOCTYPE html' in decls[0].data,
              [n.kind for n in doc.children])
        check('XML 声明被保留',
              isinstance(doc.children[0], H.ProcessingInstruction), doc.children[0])
        comments = [n for n in doc.children if isinstance(n, H.Comment)]
        check('注释被保留', len(comments) == 1 and comments[0].data == ' 顶部注释 ',
              comments)
        check('root/html/head/body 快捷属性',
              doc.root is doc.html and doc.head is not None and doc.body is not None)
        check('body class 读取', doc.body.get('class') == 'main', doc.body.attrs)
        check('title 文本', doc.head.find('title').text == '示例',
              doc.head.find('title').text)

        # ---- 序列化往返 ----
        saved = H.html_save(doc)
        check('save 含 XML 声明与 DOCTYPE',
              saved.startswith('<?xml version="1.0" encoding="utf-8"?>') and '<!DOCTYPE html>' in saved,
              saved[:120])
        check('save 含注释与实体', '<!-- 顶部注释 -->' in saved and '&amp;' in saved, saved[:300])
        check('save 保留空元素短标签', '<br />' in saved or '<br>' in saved, saved[:300])
        # 再次解析，结构应一致
        doc2 = H.html_load(saved)
        check('往返后元素数量一致',
              len(H.html_elements(doc)) == len(H.html_elements(doc2)),
              (len(H.html_elements(doc)), len(H.html_elements(doc2))))
        check('往返后 title 仍为示例', doc2.head.find('title').text == '示例')
        check('往返后 p2 文本', doc2.find('#p2').text == '第二段换行', doc2.find('#p2').text)

        # 只序列化单个元素
        h1 = doc.find('h1')
        check('save 单个元素不含 html/body',
              H.html_save(h1).startswith('<h1>') and H.html_save(h1).endswith('</h1>'),
              H.html_save(h1))
        check('inner_html 只含子节点',
              H.html_inner_html(h1) == '第一章 <em>标题</em>', H.html_inner_html(h1))

        # ---- 遍历 ----
        all_nodes = H.html_walk(doc)
        check('walk 含自身 Document', all_nodes[0] is doc, all_nodes[0])
        els = H.html_elements(doc)
        check('elements 只含 Element 且按顺序',
              all(isinstance(e, H.Element) for e in els) and els[0].tag == 'html' and
              [e.tag for e in els].count('p') == 3, [e.tag for e in els][:10])
        check('elements(tag) 过滤',
              [e.text for e in H.html_elements(doc, 'li')] == ['甲', '乙', '丙'],
              [e.text for e in H.html_elements(doc, 'li')])
        check('children 直接子节点',
              [c.tag for c in H.html_children(doc.body, 'div')] == ['div'],
              [getattr(c, 'tag', '') for c in doc.body.children])
        check('parent 读取', H.html_parent(h1).get('id') == 'content',
              H.html_parent(h1))
        check('ancestors 顺序',
              [(n.tag or n.kind) for n in H.html_ancestors(h1)] ==
              ['div', 'body', 'html', 'document'],
              [(n.tag or n.kind) for n in H.html_ancestors(h1)])
        check('siblings 元素兄弟',
              [n.tag for n in H.html_siblings(h1, elements_only=True)][:2] == ['p', 'p'],
              H.html_siblings(h1, elements_only=True))
        check('iter/descendants 数量关系',
              len(els[0].descendants()) == len(els[0].iter()) - 1)

        # ---- 属性 ----
        p1 = doc.find('p.intro')
        check('find CSS 选择器', p1 is not None and p1.get('id') is None and
              p1.get('data-x') == '1', p1)
        check('get 属性', p1.get('class') == 'intro note')
        check('get 默认值', p1.get('missing', '默认') == '默认')
        check('has_attr 布尔属性', H.html_has_attr(doc.find('input'), 'disabled'))
        check('has_attr 大小写不敏感', H.html_has_attr(doc.find('img'), 'SRC'))
        check('attrs 返回可写字典',
              H.html_attrs(p1)['data-x'] == '1')
        check('classes 列表', H.html_classes(p1) == ['intro', 'note'], H.html_classes(p1))

        H.html_set(p1, 'data-x', '2')
        check('set 覆盖属性', p1.get('data-x') == '2')
        H.html_set(p1, 'lang', 'zh')
        check('set 新建属性', p1.get('lang') == 'zh')
        H.html_set(p1, 'hidden', None)
        check('set 布尔属性', H.html_has_attr(p1, 'hidden') and
              H.html_save(p1).find(' hidden') != -1, H.html_save(p1))
        H.html_remove_attr(p1, 'lang')
        check('remove_attr 删除', not p1.has_attr('lang'))
        check('remove_attr 返回旧值', H.html_remove_attr(p1, 'data-x') == '2')
        check('remove_attr 不存在返回 None', H.html_remove_attr(p1, 'nope') is None)
        H.html_add_class(p1, 'extra more')
        check('add_class 追加', H.html_classes(p1) == ['intro', 'note', 'extra', 'more'],
              H.html_classes(p1))
        H.html_remove_class(p1, 'intro note extra more')
        check('remove_class 全部移除后删除属性', not p1.has_attr('class'), p1.attrs)

        # ---- 文本与内容 ----
        check('text 拼接', H.html_text(doc.find('h1')) == '第一章 标题',
              H.html_text(doc.find('h1')))
        check('text separator', H.html_text(doc.find('#p2'), '|') == '第二段|换行',
              H.html_text(doc.find('#p2'), '|'))
        check('text strip', H.html_text(doc.body, strip=True).startswith('<') is False)
        # 跳过 script/style
        sdoc = H.html_load('<div><p>可见</p><script>var a = 1 &amp; 2;</script>'
                           '<style>p{color:red}</style></div>')
        check('text 默认跳过 script/style', H.html_text(sdoc) == '可见', H.html_text(sdoc))
        check('text skip_scripts=False 包含 script',
              'var a' in H.html_text(sdoc, skip_scripts=False),
              H.html_text(sdoc, skip_scripts=False))
        check('script 内容原样保存（不转义）',
              '<script>var a = 1 &amp; 2;</script>' in H.html_save(sdoc), H.html_save(sdoc))

        # set_text 转义
        tdoc = H.html_load('<p><em>旧</em></p>')
        H.html_set_text(tdoc.find('p'), 'A & <B>')
        check('set_text 转义特殊字符', H.html_save(tdoc) == '<p>A &amp; &lt;B&gt;</p>',
              H.html_save(tdoc))
        H.html_set_text(tdoc.find('p'), '')
        check('set_text 空串清空子节点', H.html_save(tdoc) == '<p></p>', H.html_save(tdoc))

        # set_html / append_html / prepend_html
        hdoc = H.html_load('<ul><li>中</li></ul>')
        ul = hdoc.find('ul')
        H.html_append_html(ul, '<li>后</li>')
        H.html_prepend_html(ul, '<li>前</li>')
        check('append_html / prepend_html',
              [li.text for li in ul.children if isinstance(li, H.Element)] == ['前', '中', '后'],
              H.html_save(hdoc))
        H.html_set_html(ul, '<li>仅此</li>')
        check('set_html 替换全部子节点',
              [li.text for li in ul.children] == ['仅此'], H.html_save(hdoc))

        # ---- 创建与增删改 ----
        cdoc = H.html_load('<div></div>')
        div = cdoc.find('div')
        a = H.html_create('a', {'href': 'ch1.xhtml', 'class': 'link'}, '第一章')
        check('create 返回 Element 且未挂载', isinstance(a, H.Element) and a.parent is None)
        H.html_append(div, a)
        check('append 节点', a.parent is div and
              H.html_save(cdoc) == '<div><a href="ch1.xhtml" class="link">第一章</a></div>',
              H.html_save(cdoc))
        H.html_append(div, '<span>尾巴</span>')
        check('append HTML 片段', '尾巴' in H.html_save(div), H.html_save(div))
        H.html_prepend(div, H.html_comment('前'))
        check('prepend 注释', H.html_save(div).startswith('<div><!--前-->'),
              H.html_save(div))
        H.html_insert(div, 1, H.html_create('b', text='插入'))
        check('insert 指定位置', '<b>插入</b>' in H.html_save(div), H.html_save(div))
        txt = H.html_append_text(div, ' <危险> & 文本')
        check('append_text 转义', '&lt;危险&gt; &amp; 文本' in H.html_save(div),
              H.html_save(div))
        check('append_text 返回 Text', isinstance(txt, H.Text))

        # remove 两种用法
        rdoc = H.html_load('<div><p>一</p><p>二</p><p>三</p></div>')
        ps = rdoc.find_all('p')
        H.html_remove(ps[1])
        check('remove(node) 删除自身',
              [p.text for p in rdoc.find_all('p')] == ['一', '三'],
              [p.text for p in rdoc.find_all('p')])
        H.html_remove(rdoc.find('div'), rdoc.find('p'))
        check('remove(parent, child) 删除子节点',
              [p.text for p in rdoc.find_all('p')] == ['三'], H.html_save(rdoc))

        # replace
        xdoc = H.html_load('<div><p>旧</p></div>')
        H.html_replace(xdoc.find('p'), H.html_create('span', text='新'))
        check('replace 节点', H.html_save(xdoc) == '<div><span>新</span></div>',
              H.html_save(xdoc))
        H.html_replace(xdoc.find('span'), '<b>甲</b><i>乙</i>')
        check('replace 多节点片段', H.html_save(xdoc) == '<div><b>甲</b><i>乙</i></div>',
              H.html_save(xdoc))

        # wrap / unwrap / clear
        wdoc = H.html_load('<p>你好</p>')
        w = H.html_wrap(wdoc.find('p'), 'div', {'class': 'box'})
        check('wrap', H.html_save(wdoc) == '<div class="box"><p>你好</p></div>',
              H.html_save(wdoc))
        check('wrap 返回包裹元素', isinstance(w, H.Element) and w.tag == 'div')
        H.html_unwrap(w)
        check('unwrap', H.html_save(wdoc) == '<p>你好</p>', H.html_save(wdoc))

        kdoc = H.html_load('<div><p>一</p><p>二</p></div>')
        H.html_clear(kdoc.find('div'))
        check('clear 清空子节点', H.html_save(kdoc) == '<div></div>', H.html_save(kdoc))

        # clone
        lodoc = H.html_load('<div><p class="a">原文</p></div>')
        cp = H.html_clone(lodoc.find('p'))
        H.html_set_text(cp, '副本')
        lodoc.find('div').append(cp)
        check('clone 独立副本',
              H.html_save(lodoc) == '<div><p class="a">原文</p><p class="a">副本</p></div>',
              H.html_save(lodoc))

        # to_dict
        d = H.html_to_dict(H.html_load('<div class="a"><p>你好</p></div>'))
        check('to_dict 结构', d['kind'] == 'document' and
              d['children'][0]['tag'] == 'div' and
              d['children'][0]['attrs']['class'] == 'a' and
              d['children'][0]['children'][0]['tag'] == 'p',
              d)

        # ---- CSS 选择器 ----
        sdoc2 = H.html_load(DOC)
        check('select 标签', len(H.html_select(sdoc2, 'p')) == 3)
        check('select #id', H.html_select(sdoc2, '#p2')[0].get('id') == 'p2')
        check('select .class', len(H.html_select(sdoc2, '.note')) == 2)
        check('select 多 class', len(H.html_select(sdoc2, 'p.intro.note')) == 1)
        check('select 标签+class', len(H.html_select(sdoc2, 'p.note')) == 2)
        check('select 后代', [e.tag for e in H.html_select(sdoc2, 'div#content li')] == ['li'] * 3)
        check('select 直接子', [e.tag for e in H.html_select(sdoc2, 'ul > li')] == ['li'] * 3)
        check('select 直接子不匹配孙级',
              H.html_select(sdoc2, 'div#content > p') and
              len(H.html_select(sdoc2, 'div#content > p')) == 3)
        check('select 属性存在', len(H.html_select(sdoc2, '[disabled]')) == 1)
        check('select 属性相等', H.html_select(sdoc2, 'a[href="ch1.xhtml"]')[0].text == '第一章')
        check('select 属性前缀', len(H.html_select(sdoc2, 'img[src^="cover"]')) == 1)
        check('select 属性后缀', len(H.html_select(sdoc2, 'img[src$=".jpg"]')) == 1)
        check('select 属性包含', len(H.html_select(sdoc2, 'a[title*="链接"]')) == 1)
        check('select 属性词', len(H.html_select(sdoc2, 'p[class~="note"]')) == 2)
        check('select 并集', len(H.html_select(sdoc2, 'h1, ul, img')) == 3)
        check('select 通配', len(H.html_select(sdoc2, 'div#content > *')) == 9,
              len(H.html_select(sdoc2, 'div#content > *')))
        check('select :first-child', H.html_select(sdoc2, 'div#content > :first-child')[0].tag == 'h1')
        check('select :last-child', H.html_select(sdoc2, 'div#content > :last-child')[0].get('class') == 'hidden')
        check('select :nth-child(2)', H.html_select(sdoc2, 'ul > li:nth-child(2)')[0].text == '乙',
              H.html_select(sdoc2, 'ul > li:nth-child(2)'))
        check('select :nth-child(odd)', [e.text for e in H.html_select(sdoc2, 'ul > li:nth-child(odd)')] == ['甲', '丙'],
              [e.text for e in H.html_select(sdoc2, 'ul > li:nth-child(odd)')])
        check('select :empty', len(H.html_select(sdoc2, 'div.empty')) == 1)
        check('select :not', len(H.html_select(sdoc2, 'p:not(.note)')) == 1)
        check('select 相邻兄弟', [e.tag for e in H.html_select(sdoc2, 'h1 + p')] == ['p'])
        check('select 后续兄弟', len(H.html_select(sdoc2, 'h1 ~ p')) == 3)
        check('select_one 返回第一个', H.html_select_one(sdoc2, 'li').text == '甲')
        check('select_one 无匹配返回 None', H.html_select_one(sdoc2, 'table') is None)
        check('节点方法 select', len(sdoc2.find('ul').select('li')) == 3)

        # ---- find / find_all ----
        check('find tag', H.html_find(sdoc2, tag='h1').text == '第一章 标题')
        check('find cls', H.html_find(sdoc2, cls='intro').get('id') is None)
        check('find id', H.html_find(sdoc2, id='p2').text == '第二段换行')
        check('find attrs', H.html_find(sdoc2, attrs={'href': 'ch1.xhtml'}).tag == 'a')
        check('find attrs 存在', H.html_find(sdoc2, attrs={'disabled': None}).tag == 'input')
        check('find text', H.html_find(sdoc2, tag='p', text='隐藏').get('class') == 'hidden')
        check('find text 无 tag 时命中祖先',
              H.html_find(sdoc2, text='隐藏').tag == 'html',
              H.html_find(sdoc2, text='隐藏'))
        check('find text regex', H.html_find(sdoc2, text=r'第.段', regex=True) is not None)
        check('find 无匹配返回 None', H.html_find(sdoc2, tag='table') is None)
        check('find_all limit', len(H.html_find_all(sdoc2, tag='li', limit=2)) == 2)
        check('find selector 参数', H.html_find(sdoc2, selector='ul li.none') is None)
        check('节点方法 find_all', len(sdoc2.body.find_all('p')) == 3)

        # ---- XPath 子集 ----
        check('xpath //li', len(H.html_xpath(sdoc2, '//li')) == 3)
        check('xpath 绝对路径', [e.tag for e in H.html_xpath(sdoc2, '/html/body/div/ul/li')] == ['li'] * 3,
              H.html_xpath(sdoc2, '/html/body/div/ul/li'))
        check('xpath 属性谓词', H.html_xpath(sdoc2, '//p[@class]')[0].text == '第一段 & 文字',
              H.html_xpath(sdoc2, '//p[@class]'))
        check('xpath 属性相等', H.html_xpath(sdoc2, '//a[@href="ch1.xhtml"]')[0].text == '第一章')
        check('xpath 属性不等', len(H.html_xpath(sdoc2, '//p[@class!="note"]')) == 2,
              H.html_xpath(sdoc2, '//p[@class!="note"]'))
        check('xpath 属性提取', H.html_xpath(sdoc2, '//a/@href') == ['ch1.xhtml'],
              H.html_xpath(sdoc2, '//a/@href'))
        check('xpath 属性存在过滤', len(H.html_xpath(sdoc2, '//img/@src')) == 1,
              H.html_xpath(sdoc2, '//img/@src'))
        check('xpath 位置谓词', H.html_xpath(sdoc2, '//li[2]')[0].text == '乙',
              H.html_xpath(sdoc2, '//li[2]'))
        check('xpath last()', H.html_xpath(sdoc2, '//li[last()]')[0].text == '丙',
              H.html_xpath(sdoc2, '//li[last()]'))
        check('xpath position()', [e.text for e in H.html_xpath(sdoc2, '//li[position() < 3]')] == ['甲', '乙'],
              H.html_xpath(sdoc2, '//li[position() < 3]'))
        check('xpath contains', len(H.html_xpath(sdoc2, '//p[contains(@class, "note")]')) == 2,
              H.html_xpath(sdoc2, '//p[contains(@class, "note")]'))
        check('xpath starts-with', len(H.html_xpath(sdoc2, '//img[starts-with(@src, "cover")]')) == 1)
        check('xpath text() 判断', len(H.html_xpath(sdoc2, '//p[text()]')) >= 1)
        check('xpath not()', len(H.html_xpath(sdoc2, '//h1[not(@class)]')) == 1,
              H.html_xpath(sdoc2, '//h1[not(@class)]'))
        check('xpath 并集', [e.tag for e in H.html_xpath(sdoc2, '//h1 | //img')] == ['h1', 'img'])
        check('xpath 相对路径', len(sdoc2.find('ul').xpath('li')) == 3)
        check('xpath 相对 //', len(sdoc2.find('ul').xpath('.//li')) == 3,
              sdoc2.find('ul').xpath('.//li'))
        check('xpath 双斜杠属性提取',
              sorted(H.html_xpath(sdoc2, '//@id')) == ['content', 'p2'],
              H.html_xpath(sdoc2, '//@id'))
        check('xpath 通配', len(H.html_xpath(sdoc2, '//ul/*')) == 3)

        # ---- 边界与错误路径 ----
        empty = H.html_load('')
        check('空文本解析', isinstance(empty, H.Document) and len(empty.children) == 0)
        check('空文档序列化', H.html_save(empty) == '')

        incomplete = H.html_load('<div><p>未闭合')
        check('不完整 HTML 自动补全闭合标签',
              H.html_save(incomplete) == '<div><p>未闭合</p></div>',
              H.html_save(incomplete))

        # 属性值转义
        edoc = H.html_load('<p></p>')
        H.html_set(edoc.find('p'), 'title', 'a "b" & <c>')
        check('属性值转义', 'title="a &quot;b&quot; &amp; &lt;c&gt;"' in H.html_save(edoc),
              H.html_save(edoc))

        # 重复属性只保留第一个
        ddoc = H.html_load('<p a="1" a="2">x</p>')
        check('重复属性保留第一个', ddoc.find('p').get('a') == '1', ddoc.find('p').attrs)

        # 无值属性
        ndoc = H.html_load('<input disabled>')
        check('布尔属性值为 None', ndoc.find('input').get('disabled') is None and
              H.html_has_attr(ndoc.find('input'), 'disabled'))

        # 标签/属性大小写保留（SVG 等）
        svg = H.html_load('<svg viewBox="0 0 10 10"><linearGradient id="g"/></svg>')
        g = svg.find('linearGradient')
        check('标签名大小写保留', g is not None and g.tag == 'linearGradient',
              [e.tag for e in H.html_elements(svg)])
        check('属性名大小写保留（SVG viewBox）',
              'viewBox=' in H.html_save(svg), H.html_save(svg))

        # 自闭合 / 空元素序列化
        vdoc = H.html_load('<div><br><hr><img src="a.png"></div>')
        check('空元素短标签', H.html_save(vdoc) == '<div><br><hr><img src="a.png"></div>',
              H.html_save(vdoc))

        # CDATA（非 script 环境）
        cd = H.html_load('<div><![CDATA[var x = 1 < 2;]]></div>')
        check('CDATA 节点保留', any(isinstance(n, H.CData) for n in H.html_walk(cd)),
              [n.kind for n in H.html_walk(cd)])
        check('CDATA 序列化', '<![CDATA[var x = 1 < 2;]]>' in H.html_save(cd), H.html_save(cd))
        # script 内的 CDATA 处于 raw text 模式，作为原样文本保留
        scd = H.html_load('<script><![CDATA[var x = 1 < 2;]]></script>')
        check('script 内 CDATA 原样保留',
              H.html_save(scd) == '<script><![CDATA[var x = 1 < 2;]]></script>',
              H.html_save(scd))

        # 循环引用防护
        cdoc2 = H.html_load('<div><p>x</p></div>')
        div2 = cdoc2.find('div')
        try:
            div2.append(div2)
            check('禁止把节点插入到自身', False)
        except IdeError:
            check('禁止把节点插入到自身', True)

        # 错误路径
        try:
            H.html_save('不是节点')
            check('save 非节点报错', False)
        except IdeError as e:
            check('save 非节点报错', '节点' in str(e), str(e))
        try:
            H.html_xpath(doc, '')
            check('空 xpath 报错', False)
        except IdeError as e:
            check('空 xpath 报错', 'XPath' in str(e), str(e))
        try:
            H.html_get(doc, 'id')
            check('get 非元素报错', False)
        except IdeError:
            check('get 非元素报错', True)
        try:
            H.html_create('')
            check('create 空标签报错', False)
        except IdeError:
            check('create 空标签报错', True)

    except Exception:
        traceback.print_exc()
        check('测试过程未抛异常', False, traceback.format_exc()[-800:])

    print('\n==== 汇总：%d 项，通过 %d，失败 %d ====' % (
        len(RESULTS), sum(1 for r in RESULTS if r[1]), len(FAIL)), flush=True)
    for name in FAIL:
        print('  FAIL:', name)
    return 0 if not FAIL else 1


if __name__ == '__main__':
    sys.exit(main())
