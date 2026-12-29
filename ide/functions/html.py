#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
HTML 树操作函数库（命名空间 ``html``）。

使用 Python 原生 :mod:`html.parser` 把 HTML/XHTML 文本解析为一棵可编辑的树，
所有操作都建立在树对象（:class:`Document` / :class:`Element` / :class:`Text` 等）之上：

* **载入与保存**：``html.load(text)`` 解析为 Document；``html.save(tree)`` 序列化回 HTML。
* **遍历**：``iter()``（含自身）、``descendants()``、``elements()``、``ancestors()``、
  ``siblings()``，以及顶层函数 ``html.walk`` / ``html.elements`` / ``html.children`` /
  ``html.parent`` / ``html.ancestors`` / ``html.siblings``。
* **属性**：``node.get / set / has_attr / remove_attr``、``attrs``、``classes``、
  ``add_class / remove_class``（属性名大小写不敏感，但保留原始大小写）。
* **内容**：``node.text / get_text() / set_text()``、``node.set_html()``、
  ``inner_html``、``outer_html``。
* **增删改**：``html.create`` / ``html.text_node`` / ``html.comment`` / ``html.fragment``，
  ``node.append / prepend / insert / remove / replace_with / wrap / unwrap / clear / clone``，
  以及顶层函数 ``html.append`` 等。
* **搜索**：CSS 选择器子集 ``html.select`` / ``html.select_one`` / ``html.find`` /
  ``html.find_all``，以及 XPath 子集 ``html.xpath``。
"""

from __future__ import absolute_import, division, print_function, unicode_literals
from ..i18n import _

import html as _html
import re as _re
from html.parser import HTMLParser

from ..registry import Param, function, register_group
from ..runtime import IdeError

_TREE_DATA_DOC = _([{'kind': 'en', 'text': '\n[Tree Object Structure Description]\n\n1. Overall Structure\n  html.load(text) Returns Document, where each node in the tree is a subclass of Node, \n  Forms a bidirectionally connected tree through parent/children. Node type: \n\n  Document root node (return value of html.load)\n  Element nodes, such as <p class="a">text </p>\n  Text nodes, such as "text" (raw=True temporal serialization without escape)\n  Comment node, such as <!-- comment -->\n  Declaration: Declaration nodes, such as <!DOCTYPE html>\n  ProcessingInstruction: Processing instructions, such as <?xml version="1.0"?>\n  CData CDATA nodes, such as <![CDATA[...]]>\n\n  Common properties of all nodes (read-only or maintained by methods): \n    kind Node type string: document / element / text / comment / \n                declaration / processing-instruction / cdata\n    parent parent node (Document parent is None, unmounted node is None)\n    Children direct child node list (in document order)\n    tag element node tag name (preserve original case); Other nodes are None\n    attrs Attribute dictionary (AttrMap) for element nodes; Other nodes are None\n    data Text/Comment/Declaration/Instruction/CDATA content; Document/Element is None\n\n2. Document (Document Root Node)\n  Attributes: \n    Children / Parent Same as above\n    root first element child node (usually <html>); if none, None\n    The first <html> / <head> / <body> element in the html / head / body document, \n                               When not found, None\n    text / inner_html / outer_html\n  The document\'s child nodes are, in order: XML declarations (if any), blank text, DOCTYPE, comments, \n  Blank text, <html> elements, etc. (Blanks are also retained as Text nodes during parsing). \n\n3. Element (Element Node)\n  Attributes: \n    tag / attrs / children / parent\n    classes class property list split by blank (read-only)\n    text read/set all text within the node (= get_text() / set_text())\n    inner_html Serialized HTML (assignable set_html) within nodes (child nodes)\n    outer_html The node itself contains the HTML of the child node (read-only)\n    self_closing Whether the parsing is done using <tag/> self-closed contraction\n  Method: \n    get(name, default=None) Read properties (case-insensitive)\n    set(name, value=None) sets the property and returns itself; value=None is a boolean attribute\n    has_attr (name) Whether the property exists\n    remove_attr(name) Delete the attribute and return the old value; pop_attr(name, default)\n    classes / has_class(c) / add_class(c) / remove_class(c)\n    find / find_all / select / select_one / xpath search (see below)\n    append / prepend / insert / extend / remove / replace_with\n    wrap / unwrap / clear / clone / to_dict\n    iter / descendants / elements / ancestors / siblings\n    get_text(separator, strip, skip_scripts) / set_text(t) / set_html(html)\n    append_html(html) / prepend_html(html)\n\n4. Text (Text Node)\n  Attributes: data (text content, readable and writable), text(= data), raw (True time-serialized without escape, \n        Used for script/style content)\n  Methods: set_text(t) (equivalent to node.text = t), get_text()\n\n5. Comment / Declaration / Processing Instruction / CData\n  Attributes: data(content; Comment does not include <!-- -->, Declaration does not include the beginning <! and the ending >, \n        ProcessingInstruction does not include <? ?>, CData is CDATA[...] Original content)\n  These nodes cannot be append child nodes (can_have_children=False). \n\n6. AttrMap (Attribute Dictionary)\n  Query/modify/delete property names are case-insensitive, but retain the original key case (such as SVG).\n  viewBox）； A value of None indicates a valueless boolean attribute. \n  node.attrs Returns AttrMap; directly modifying the dictionary will synchronize to the node. \n\n7. Traversal and Search (applicable to all Nodes)\n  node.iter() Document Preorder Traversal (Including Self)\n  node.descendants() All offspring (excluding the self)\n  node.elements(tag=None) All elements (including themselves, if they are Element)\n  node.ancestors() Ancestor List (Father -> Root)\n  node.siblings(elements_only) Sibling List (excluding self)\n  node.find(selector=None, tag=None, cls=None, id=None, attrs=None, \n            text=None, regex=False) The first matching descendant element\n  node.find_all (same as above, limit=None) All matching descendant elements\n  node.select(selector) / select_one(selector) CSS selector subset\n  node.xpath(expr) XPath subset (returns a list of nodes or a list of attribute value strings)\n\n8. Addition, deletion, modification, and serialization\n  node.append(child) / prepend(child) / insert(index, child)\n  node.remove(child=None) Removes itself without passing child; Removes the child node by passing to child\n  node.replace_with(new) / wrap(tag, attrs) / unwrap() / clear() / clone()\n  Node method child parameter: Node object, or a regular string (added as a text node to escape the meaning)\n  Top floor html.append / html.prepend / html.insert / html.replace / html.set_html / \n  html.append_html / html.prepend_html child parameters: Node, HTML fragment string\n  (will be parsed into nodes) or node list; If you need to transcribe plain text, use html.append_text\n  html.save(node) Serialization: text/attribute escape, script/style output as-is, \n                               Empty elements (br/img, etc.) output short labels, self-closing output <tag />; \n                               Tags not closed during resolution will automatically close at the end of resolution\n\n9. Quick Example\n  doc = html.load(files.read("OEBPS/text/ch1.xhtml"))\n  for p in doc.find_all("p"): \n      print(p.get("class"), p.text)\n  h1 = doc.find("h1")\n  h1.set("id", "title").add_class("main")\n  doc.body.append(html.create("p", text="New Paragraph"))\n  files.write("OEBPS/text/ch1.xhtml", html.save(doc))\n\n  Tip: Running html.treedata_info() in the IDE allows you to print this instruction at any time; \n        The property/method list for each node type can also be viewed using dir(node) or node.to_dict().\n'}, {'kind': 'zh_cn', 'text': '\n【树对象结构说明】\n\n一、整体结构\n  html.load(text) 返回 Document（文档根节点），树中每个节点都是 Node 的子类，\n  通过 parent / children 组成一棵双向连通的树。节点类型：\n\n  Document                 文档根节点（html.load 的返回值）\n  Element                  元素节点，如 <p class="a">文本</p>\n  Text                     文本节点，如 "文本"（raw=True 时序列化不转义）\n  Comment                  注释节点，如 <!-- 注释 -->\n  Declaration              声明节点，如 <!DOCTYPE html>\n  ProcessingInstruction    处理指令，如 <?xml version="1.0"?>\n  CData                    CDATA 节点，如 <![CDATA[...]]>\n\n  所有节点的公共属性（只读或由方法维护）：\n    kind        节点类型字符串：document / element / text / comment /\n                declaration / processing-instruction / cdata\n    parent      父节点（Document 的 parent 为 None，未挂载节点为 None）\n    children    直接子节点列表（按文档顺序）\n    tag         元素节点的标签名（保留原始大小写）；其他节点为 None\n    attrs       元素节点的属性字典（AttrMap）；其他节点为 None\n    data        文本/注释/声明/指令/CDATA 的内容；Document/Element 为 None\n\n二、Document（文档根节点）\n  属性：\n    children / parent          同上\n    root                       第一个元素子节点（通常是 <html>），没有则 None\n    html / head / body         文档中第一个 <html> / <head> / <body> 元素，\n                               找不到时为 None\n    text / inner_html / outer_html\n  文档的子节点依次是：XML 声明（如有）、空白文本、DOCTYPE、注释、\n  空白文本、<html> 元素等（解析时空白也保留为 Text 节点）。\n\n三、Element（元素节点）\n  属性：\n    tag / attrs / children / parent\n    classes                     class 属性按空白拆分后的列表（只读）\n    text                        读取/设置节点内全部文本（= get_text() / set_text()）\n    inner_html                  节点内部（子节点）序列化的 HTML（可赋值 set_html）\n    outer_html                  节点自身含子节点的 HTML（只读）\n    self_closing                解析时是否为 <tag/> 自闭合写法\n  方法：\n    get(name, default=None)     读取属性（不区分大小写）\n    set(name, value=None)       设置属性并返回自身；value=None 为布尔属性\n    has_attr(name)              是否存在属性\n    remove_attr(name)           删除属性并返回旧值；pop_attr(name, default)\n    classes / has_class(c) / add_class(c) / remove_class(c)\n    find / find_all / select / select_one / xpath    搜索（见下）\n    append / prepend / insert / extend / remove / replace_with\n    wrap / unwrap / clear / clone / to_dict\n    iter / descendants / elements / ancestors / siblings\n    get_text(separator, strip, skip_scripts) / set_text(t) / set_html(html)\n    append_html(html) / prepend_html(html)\n\n四、Text（文本节点）\n  属性：data（文本内容，可读写）、text（= data）、raw（True 时序列化不转义，\n        用于 script/style 内容）\n  方法：set_text(t)（等价于 node.text = t）、get_text()\n\n五、Comment / Declaration / ProcessingInstruction / CData\n  属性：data（内容；Comment 不含 <!-- -->，Declaration 不含开头 <! 与结尾 >，\n        ProcessingInstruction 不含 <? ?>，CData 为 CDATA[...] 原内容）\n  这些节点不能被 append 子节点（can_have_children=False）。\n\n六、AttrMap（属性字典）\n  查询/修改/删除属性名不区分大小写，但保留原始键名大小写（如 SVG 的\n  viewBox）；值为 None 表示无值的布尔属性。\n  node.attrs 返回的就是 AttrMap，直接修改字典会同步到节点。\n\n七、遍历与搜索（所有 Node 通用）\n  node.iter()                  文档顺序前序遍历（含自身）\n  node.descendants()           所有后代（不含自身）\n  node.elements(tag=None)      所有元素（含自身若自身是 Element）\n  node.ancestors()             祖先列表（父 -> 根）\n  node.siblings(elements_only) 兄弟列表（不含自身）\n  node.find(selector=None, tag=None, cls=None, id=None, attrs=None,\n            text=None, regex=False)          第一个匹配的后代元素\n  node.find_all(同上, limit=None)             所有匹配的后代元素\n  node.select(selector) / select_one(selector)  CSS 选择器子集\n  node.xpath(expr)             XPath 子集（返回节点列表或属性值字符串列表）\n\n八、增删改与序列化\n  node.append(child) / prepend(child) / insert(index, child)\n  node.remove(child=None)      不传 child 移除自身；传 child 移除该子节点\n  node.replace_with(new) / wrap(tag, attrs) / unwrap() / clear() / clone()\n  节点方法 child 参数：Node 对象，或普通字符串（作为文本节点加入，会被转义）\n  顶层 html.append / html.prepend / html.insert / html.replace / html.set_html /\n  html.append_html / html.prepend_html 的 child 参数：Node、HTML 片段字符串\n  （会被解析成节点）或节点列表；需要拼纯文本用 html.append_text\n  html.save(node)              序列化：文本/属性转义，script/style 原样输出，\n                               空元素（br/img 等）输出短标签，自闭合输出 <tag />；\n                               解析时未闭合的标签会在解析结束时自动闭合\n\n九、快速示例\n  doc = html.load(files.read("OEBPS/text/ch1.xhtml"))\n  for p in doc.find_all("p"):\n      print(p.get("class"), p.text)\n  h1 = doc.find("h1")\n  h1.set("id", "title").add_class("main")\n  doc.body.append(html.create("p", text="新增段落"))\n  files.write("OEBPS/text/ch1.xhtml", html.save(doc))\n\n  提示：在 IDE 中执行 html.treedata_info() 可随时打印本说明；\n        各节点类型的属性/方法清单也可用 dir(node) 或 node.to_dict() 查看。\n'}])

register_group(
    'html', _([{'kind': 'en', 'text': 'HTML Tree Manipulation'}, {'kind': 'zh_cn', 'text': 'HTML 树操作'}]),
    _([{'kind': 'en', 'text': 'Parse HTML into an editable tree object using the standard library html.parser: traverse, read/write attributes and content, add/delete/wrap elements, and search using a subset of CSS selectors / XPath before serializing back to HTML.'}, {'kind': 'zh_cn', 'text': '用标准库 html.parser 把 HTML 解析为可编辑的树对象：遍历、读写属性与内容、增添/删除/包裹元素，并用 CSS 选择器 / XPath 子集搜索后再序列化回 HTML。'}]),
    details=_TREE_DATA_DOC.strip())

_VOID_ELEMENTS = frozenset((
    'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
    'link', 'meta', 'param', 'source', 'track', 'wbr', 'command', 'keygen',
))
_RAW_TEXT_ELEMENTS = frozenset(('script', 'style'))
_TAG_NAME_RE = _re.compile(r'<\s*([^\s/>]+)')


def _escape_text(text):
    return _html.escape(str(text), quote=False)


def _escape_attr(value):
    return _html.escape(str(value), quote=False).replace('"', '&quot;')


def _tag_set(tag):
    """把 tag（字符串或列表）规范化为小写集合；None 返回 None。"""
    if tag is None:
        return None
    if isinstance(tag, str):
        tag = tag.strip().lower()
        return {tag} if tag else set()
    ans = set()
    for item in tag:
        if item is not None and str(item).strip():
            ans.add(str(item).strip().lower())
    return ans


def _require_node(value, where=_([{'kind': 'en', 'text': 'This function'}, {'kind': 'zh_cn', 'text': '该函数'}])):
    if not isinstance(value, Node):
        raise IdeError(_([{'kind': 'en', 'text': '%s Requires HTML node/tree object (returned by html.load or html.create), received: %r'}, {'kind': 'zh_cn', 'text': '%s 需要 HTML 节点/树对象（由 html.load 或 html.create 返回），收到：%r'}])
                       % (where, type(value).__name__))
    return value


def _require_element(value, where=_([{'kind': 'en', 'text': 'This function'}, {'kind': 'zh_cn', 'text': '该函数'}])):
    if not isinstance(value, Element):
        raise IdeError(_([{'kind': 'en', 'text': '%s Requires element node (Element), currently: %s'}, {'kind': 'zh_cn', 'text': '%s 需要元素节点（Element），当前是：%s'}])
                       % (where, getattr(value, 'kind', type(value).__name__)))
    return value


def _split_top(text, sep):
    """按顶层分隔符拆分（忽略引号、方括号与圆括号内部）。"""
    parts = []
    buf = []
    depth_b = depth_p = 0
    quote = None
    for ch in text:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in ('"', "'"):
            quote = ch
            buf.append(ch)
            continue
        if ch == '[':
            depth_b += 1
        elif ch == ']':
            depth_b -= 1
        elif ch == '(':
            depth_p += 1
        elif ch == ')':
            depth_p -= 1
        if ch == sep and depth_b <= 0 and depth_p <= 0:
            parts.append(''.join(buf))
            buf = []
            continue
        buf.append(ch)
    parts.append(''.join(buf))
    return parts


def _raw_tag_info(raw):
    """从原始开始标签文本提取 (标签名, [属性名...])，保留原始大小写。"""
    if not raw:
        return None, []
    m = _TAG_NAME_RE.match(raw)
    if not m:
        return None, []
    tag = m.group(1)
    rest = raw[m.end():].strip()
    if rest.endswith('>'):
        rest = rest[:-1]
    if rest.endswith('/'):
        rest = rest[:-1]
    names = []
    pos = 0
    n = len(rest)
    while pos < n:
        while pos < n and rest[pos].isspace():
            pos += 1
        if pos >= n:
            break
        if rest[pos] in '/>':
            pos += 1
            continue
        start = pos
        while pos < n and not rest[pos].isspace() and rest[pos] not in '=/>':
            pos += 1
        name = rest[start:pos]
        if name:
            names.append(name)
        while pos < n and rest[pos].isspace():
            pos += 1
        if pos < n and rest[pos] == '=':
            pos += 1
            while pos < n and rest[pos].isspace():
                pos += 1
            if pos < n and rest[pos] in ('"', "'"):
                q = rest[pos]
                pos += 1
                while pos < n and rest[pos] != q:
                    pos += 1
                if pos < n:
                    pos += 1
            else:
                while pos < n and not rest[pos].isspace() and rest[pos] != '>':
                    pos += 1
        if pos == start:
            pos += 1
    return tag, names


class AttrMap(dict):
    """属性字典：查询/修改/删除不区分属性名大小写，但保留原始键名大小写。"""

    def _find_key(self, key):
        if dict.__contains__(self, key):
            return key
        low = str(key).lower()
        for k in dict.keys(self):
            if str(k).lower() == low:
                return k
        return None

    def __contains__(self, key):
        return self._find_key(key) is not None

    def __getitem__(self, key):
        k = self._find_key(key)
        if k is None:
            raise KeyError(key)
        return dict.__getitem__(self, k)

    def __setitem__(self, key, value):
        k = self._find_key(key)
        dict.__setitem__(self, k if k is not None else key, value)

    def __delitem__(self, key):
        k = self._find_key(key)
        if k is None:
            raise KeyError(key)
        dict.__delitem__(self, k)

    def get(self, key, default=None):
        k = self._find_key(key)
        if k is None:
            return default
        return dict.__getitem__(self, k)

    def pop(self, key, *args):
        k = self._find_key(key)
        if k is None:
            if args:
                return args[0]
            raise KeyError(key)
        return dict.pop(self, k)

    def setdefault(self, key, default=None):
        k = self._find_key(key)
        if k is not None:
            return dict.__getitem__(self, k)
        dict.__setitem__(self, key, default)
        return default

    def update(self, *args, **kwargs):
        if args:
            other = args[0]
            items = other.items() if hasattr(other, 'items') else other
            for k, v in items:
                self[k] = v
        for k, v in kwargs.items():
            self[k] = v

    def copy(self):
        return AttrMap(self)


class Node(object):
    """HTML 树节点基类。"""

    kind = 'node'
    can_have_children = False
    tag = None
    attrs = None
    data = None

    def __init__(self, parent=None):
        self.parent = parent
        self.children = []

    def __repr__(self):
        return '<%s>' % self.__class__.__name__

    def __iter__(self):
        return iter(self.children)

    def __len__(self):
        return len(self.children)

    def __getitem__(self, index):
        return self.children[index]

    def iter(self):
        """文档顺序（深度优先前序）的全部节点列表（包含自身）。"""
        ans = []
        stack = [self]
        while stack:
            node = stack.pop()
            ans.append(node)
            if node.children:
                stack.extend(reversed(node.children))
        return ans

    def descendants(self):
        return self.iter()[1:]

    def elements(self, tag=None):
        want = _tag_set(tag)
        ans = []
        for node in self.iter():
            if isinstance(node, Element) and (want is None or node.tag.lower() in want):
                ans.append(node)
        return ans

    def ancestors(self):
        ans = []
        p = self.parent
        while p is not None:
            ans.append(p)
            p = p.parent
        return ans

    def siblings(self, elements_only=False):
        if self.parent is None:
            return []
        ans = []
        for c in self.parent.children:
            if c is self:
                continue
            if elements_only and not isinstance(c, Element):
                continue
            ans.append(c)
        return ans

    def find(self, selector=None, tag=None, cls=None, id=None, attrs=None,
             text=None, regex=False):
        ans = _find_all(self, selector=selector, tag=tag, cls=cls, id=id,
                        attrs=attrs, text=text, regex=regex, limit=1)
        return ans[0] if ans else None

    def find_all(self, selector=None, tag=None, cls=None, id=None, attrs=None,
                 text=None, regex=False, limit=None):
        return _find_all(self, selector=selector, tag=tag, cls=cls, id=id,
                         attrs=attrs, text=text, regex=regex, limit=limit)

    def select(self, selector):
        return _select(self, selector)

    def select_one(self, selector):
        ans = _select(self, selector, limit=1)
        return ans[0] if ans else None

    def xpath(self, expr):
        return _xpath(self, expr)

    # ---- 文本 ----

    def get_text(self, separator='', strip=False, skip_scripts=True):
        parts = []
        self._collect_text(parts, skip_scripts)
        text = separator.join(parts)
        return text.strip() if strip else text

    def _collect_text(self, parts, skip_scripts):
        for child in self.children:
            if isinstance(child, Text):
                if child.raw and skip_scripts:
                    continue
                if child.data:
                    parts.append(child.data)
            elif isinstance(child, Element):
                if skip_scripts and child.tag.lower() in _RAW_TEXT_ELEMENTS:
                    continue
                child._collect_text(parts, skip_scripts)
            elif isinstance(child, (Document, CData, Declaration, ProcessingInstruction)):
                child._collect_text(parts, skip_scripts)

    @property
    def text(self):
        return self.get_text()

    @text.setter
    def text(self, value):
        self.set_text(value)

    def set_text(self, text):
        """用纯文本替换全部子节点（文本会被转义）。"""
        if not self.can_have_children:
            raise IdeError(_([{'kind': 'en', 'text': '%s Nodes cannot set child content'}, {'kind': 'zh_cn', 'text': '%s 节点不能设置子内容'}]) % self.kind)
        self.clear()
        if text is not None and str(text) != '':
            self.append(Text(str(text)))
        return self

    # ---- HTML ----

    @property
    def inner_html(self):
        return ''.join(_serialize(c) for c in self.children)

    @inner_html.setter
    def inner_html(self, value):
        self.set_html(value)

    @property
    def outer_html(self):
        return _serialize(self)

    def set_html(self, html_text):
        """解析 HTML 片段并用其结果替换当前全部子节点。"""
        if not self.can_have_children:
            raise IdeError(_([{'kind': 'en', 'text': '%s Nodes cannot set child content'}, {'kind': 'zh_cn', 'text': '%s 节点不能设置子内容'}]) % self.kind)
        nodes = _parse_fragment(html_text)
        self.clear()
        for n in nodes:
            n.parent = self
            self.children.append(n)
        return self

    def append_html(self, html_text):
        """解析 HTML 片段并追加到子节点末尾，返回追加的节点列表。"""
        if not self.can_have_children:
            raise IdeError(_([{'kind': 'en', 'text': '%s Nodes cannot add child nodes'}, {'kind': 'zh_cn', 'text': '%s 节点不能添加子节点'}]) % self.kind)
        nodes = _parse_fragment(html_text)
        for n in nodes:
            n.parent = self
            self.children.append(n)
        return nodes

    def prepend_html(self, html_text):
        """解析 HTML 片段并插入到子节点开头，返回插入的节点列表。"""
        if not self.can_have_children:
            raise IdeError(_([{'kind': 'en', 'text': '%s Nodes cannot add child nodes'}, {'kind': 'zh_cn', 'text': '%s 节点不能添加子节点'}]) % self.kind)
        nodes = _parse_fragment(html_text)
        for n in nodes:
            n.parent = self
        self.children = nodes + self.children
        return nodes

    # ---- 增删改 ----

    def _check_add(self):
        if not self.can_have_children:
            raise IdeError(_([{'kind': 'en', 'text': '%s Nodes cannot have child nodes'}, {'kind': 'zh_cn', 'text': '%s 节点不能拥有子节点'}]) % self.kind)

    def _check_cycle(self, child):
        node = self
        while node is not None:
            if node is child:
                raise IdeError(_([{'kind': 'en', 'text': 'Cannot insert a node into itself or under its descendants'}, {'kind': 'zh_cn', 'text': '不能把节点插入到它自己或它的后代下面'}]))
            node = node.parent

    def _detach(self, child):
        if child.parent is not None:
            try:
                child.parent.children.remove(child)
            except ValueError:
                pass
            child.parent = None

    def append(self, child):
        """在子节点末尾追加一个节点或字符串（字符串作为文本节点）。"""
        self._check_add()
        if isinstance(child, Document):
            nodes = list(child.children)
            for n in nodes:
                self.append(n)
            return nodes
        child = _coerce_node(child)
        self._check_cycle(child)
        self._detach(child)
        child.parent = self
        self.children.append(child)
        return child

    def prepend(self, child):
        """在子节点开头插入一个节点或字符串。"""
        self._check_add()
        child = _coerce_node(child)
        self._check_cycle(child)
        self._detach(child)
        child.parent = self
        self.children.insert(0, child)
        return child

    def insert(self, index, child):
        """在子节点指定索引位置插入一个节点或字符串。"""
        self._check_add()
        child = _coerce_node(child)
        self._check_cycle(child)
        self._detach(child)
        child.parent = self
        self.children.insert(index, child)
        return child

    def extend(self, children):
        """依次追加多个节点/字符串并返回追加结果列表。"""
        return [self.append(c) for c in children]

    def remove(self, child=None):
        """不传参数：把自身从父节点移除并返回自身；传入 child：移除该子节点并返回它。"""
        if child is None:
            self._detach(self)
            return self
        if child not in self.children:
            raise IdeError(_([{'kind': 'en', 'text': 'The node to remove is not a child of the current node.'}, {'kind': 'zh_cn', 'text': '要移除的节点不是当前节点的子节点'}]))
        self.children.remove(child)
        child.parent = None
        return child

    def replace_with(self, new):
        """用新节点（或字符串文本）替换自身，返回新节点。"""
        parent = self.parent
        if parent is None:
            raise IdeError(_([{'kind': 'en', 'text': 'Node has no parent and cannot be replaced (the document root node cannot be replaced).'}, {'kind': 'zh_cn', 'text': '节点没有父节点，无法替换（文档根节点不能替换）'}]))
        new = _coerce_node(new)
        if new is self:
            return self
        self._check_cycle(new)
        self._detach(new)
        idx = parent.children.index(self)
        parent.children[idx] = new
        new.parent = parent
        self.parent = None
        return new

    def wrap(self, tag, attrs=None):
        """用一个新的元素包裹自身，返回新元素。"""
        parent = self.parent
        if parent is None:
            raise IdeError(_([{'kind': 'en', 'text': 'Node has no parent and cannot be wrapped (the document root node cannot be wrapped).'}, {'kind': 'zh_cn', 'text': '节点没有父节点，无法包裹（文档根节点不能包裹）'}]))
        wrapper = Element(tag, attrs)
        idx = parent.children.index(self)
        parent.children[idx] = wrapper
        wrapper.parent = parent
        wrapper.children = [self]
        self.parent = wrapper
        return wrapper

    def unwrap(self):
        """移除自身并把其子节点提升到原位置，返回自身。"""
        parent = self.parent
        if parent is None:
            raise IdeError(_([{'kind': 'en', 'text': 'Node has no parent and cannot be expanded (the document root node cannot be expanded).'}, {'kind': 'zh_cn', 'text': '节点没有父节点，无法展开（文档根节点不能展开）'}]))
        idx = parent.children.index(self)
        children = list(self.children)
        for c in children:
            c.parent = parent
        parent.children[idx:idx + 1] = children
        self.children = []
        self.parent = None
        return self

    def clear(self):
        """移除全部子节点并返回自身。"""
        for c in self.children:
            c.parent = None
        self.children = []
        return self

    def clone(self):
        """深拷贝该节点（及其全部子节点）。"""
        return _clone_node(self, None)

    def to_dict(self):
        """把节点树转换为嵌套字典，便于查看或调试。"""
        ans = {'kind': self.kind}
        if self.tag is not None:
            ans['tag'] = self.tag
        if self.attrs is not None:
            ans['attrs'] = dict(self.attrs)
        if self.data is not None and not isinstance(self, (Document, Element)):
            ans['data'] = self.data
        if isinstance(self, Element):
            ans['children'] = [c.to_dict() for c in self.children]
        elif isinstance(self, Document):
            ans['children'] = [c.to_dict() for c in self.children]
        return ans


class Document(Node):
    """文档根节点（html.load 的返回值）。"""

    kind = 'document'
    can_have_children = True

    def __repr__(self):
        return _([{'kind': 'en', 'text': '<Document: %d top-level nodes>'}, {'kind': 'zh_cn', 'text': '<Document: %d 个顶层节点>'}]) % len(self.children)

    @property
    def root(self):
        """第一个元素子节点（通常是 <html>）。"""
        for c in self.children:
            if isinstance(c, Element):
                return c
        return None

    def _first_tag(self, tag):
        low = tag.lower()
        for node in self.descendants():
            if isinstance(node, Element) and node.tag.lower() == low:
                return node
        return None

    @property
    def html(self):
        return self._first_tag('html')

    @property
    def head(self):
        return self._first_tag('head')

    @property
    def body(self):
        return self._first_tag('body')


class Element(Node):
    """HTML 元素节点。"""

    kind = 'element'
    can_have_children = True

    def __init__(self, tag, attrs=None, self_closing=False, parent=None):
        Node.__init__(self, parent)
        self.tag = str(tag)
        self.attrs = AttrMap()
        if attrs:
            items = attrs.items() if hasattr(attrs, 'items') else attrs
            for k, v in items:
                self.attrs[k] = v
        self.self_closing = bool(self_closing)

    def __repr__(self):
        attrs = ''
        if self.attrs:
            items = []
            for k, v in list(self.attrs.items())[:3]:
                items.append(str(k) if v is None else '%s=%r' % (k, v))
            if len(self.attrs) > 3:
                items.append('...')
            attrs = ' ' + ' '.join(items)
        return '<Element %s%s>' % (self.tag, attrs)

    @property
    def is_element(self):
        return True

    # ---- 属性 ----

    def get(self, name, default=None):
        return self.attrs.get(name, default)

    def set(self, name, value=None):
        """设置属性值并返回自身（value=None 表示无值的布尔属性）。"""
        self.attrs[name] = value
        return self

    def has_attr(self, name):
        return name in self.attrs

    def remove_attr(self, name):
        """删除属性并返回旧值；属性不存在返回 None。"""
        if name not in self.attrs:
            return None
        return self.attrs.pop(name)

    def pop_attr(self, name, default=None):
        return self.attrs.pop(name, default)

    @property
    def classes(self):
        raw = self.get('class', '') or ''
        return [c for c in str(raw).split() if c]

    def has_class(self, cls):
        wanted = [c for c in str(cls).split() if c]
        mine = set(self.classes)
        return all(c in mine for c in wanted)

    def add_class(self, cls):
        current = self.classes
        changed = False
        for c in str(cls).split():
            if c not in current:
                current.append(c)
                changed = True
        if changed:
            self.set('class', ' '.join(current))
        return self

    def remove_class(self, cls):
        remove = set(str(cls).split())
        before = self.classes
        current = [c for c in before if c not in remove]
        if len(current) != len(before):
            if current:
                self.set('class', ' '.join(current))
            else:
                self.remove_attr('class')
        return self


class Text(Node):
    """文本节点。raw=True 时序列化不转义（用于 script/style 内容）。"""

    kind = 'text'

    def __init__(self, data='', raw=False, parent=None):
        Node.__init__(self, parent)
        self.data = '' if data is None else str(data)
        self.raw = bool(raw)

    def __repr__(self):
        text = self.data if len(self.data) <= 40 else self.data[:37] + '...'
        return '<Text %r>' % text

    @property
    def is_text(self):
        return True

    def get_text(self, separator='', strip=False, skip_scripts=True):
        return self.data.strip() if strip else self.data

    @property
    def text(self):
        return self.data

    @text.setter
    def text(self, value):
        self.data = '' if value is None else str(value)

    def set_text(self, text):
        self.data = '' if text is None else str(text)
        return self


class Comment(Node):
    """注释节点 ``<!-- data -->``。"""

    kind = 'comment'

    def __init__(self, data='', parent=None):
        Node.__init__(self, parent)
        self.data = '' if data is None else str(data)

    def __repr__(self):
        return '<Comment %r>' % (self.data[:40],)


class Declaration(Node):
    """声明节点 ``<!DOCTYPE html>``（data 为 'DOCTYPE html'）。"""

    kind = 'declaration'

    def __init__(self, data='', parent=None):
        Node.__init__(self, parent)
        self.data = '' if data is None else str(data)

    def __repr__(self):
        return '<Declaration %r>' % (self.data[:40],)


class ProcessingInstruction(Node):
    """处理指令节点 ``<?xml version="1.0"?>``。"""

    kind = 'processing-instruction'

    def __init__(self, data='', parent=None):
        Node.__init__(self, parent)
        self.data = '' if data is None else str(data)

    def __repr__(self):
        return '<ProcessingInstruction %r>' % (self.data[:40],)


class CData(Node):
    """CDATA 节点 ``<![CDATA[...]]>``（data 为 CDATA[...] 原内容）。"""

    kind = 'cdata'

    def __init__(self, data='', parent=None):
        Node.__init__(self, parent)
        self.data = '' if data is None else str(data)

    def __repr__(self):
        return '<CData %r>' % (self.data[:40],)


def _clone_node(node, parent=None):
    if isinstance(node, Document):
        new = Document(parent=parent)
        for c in node.children:
            new.children.append(_clone_node(c, new))
        return new
    if isinstance(node, Element):
        el = Element(node.tag, dict(node.attrs), node.self_closing, parent=parent)
        for c in node.children:
            el.children.append(_clone_node(c, el))
        return el
    if isinstance(node, Text):
        return Text(node.data, node.raw, parent=parent)
    for cls in (Comment, Declaration, ProcessingInstruction, CData):
        if isinstance(node, cls):
            return cls(node.data, parent=parent)
    raise IdeError(_([{'kind': 'en', 'text': 'Unknown node type: %r'}, {'kind': 'zh_cn', 'text': '未知的节点类型：%r'}]) % (type(node).__name__,))


def _coerce_node(value):
    if isinstance(value, Node):
        return value
    if isinstance(value, str):
        return Text(value)
    raise IdeError(_([{'kind': 'en', 'text': 'Requires a node object or string, received: %r'}, {'kind': 'zh_cn', 'text': '需要节点对象或字符串，收到：%r'}]) % (type(value).__name__,))


class _TreeBuilder(HTMLParser):
    """用标准库 HTMLParser 构建节点树。"""

    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.root = Document()
        self.stack = [self.root]

    def _append(self, node):
        parent = self.stack[-1]
        node.parent = parent
        parent.children.append(node)
        return node

    def _append_text(self, data, raw):
        if not data:
            return
        parent = self.stack[-1]
        if parent.children and isinstance(parent.children[-1], Text):
            last = parent.children[-1]
            if last.raw == raw:
                last.data += data
                return
        t = Text(data, raw=raw)
        t.parent = parent
        parent.children.append(t)

    def _build_element(self, tag, attrs, self_closing):
        raw_tag, raw_names = _raw_tag_info(self.get_starttag_text() or '')
        name = raw_tag or tag
        am = AttrMap()
        for idx, (attr_name, attr_value) in enumerate(attrs):
            key = attr_name
            if idx < len(raw_names) and raw_names[idx].lower() == attr_name.lower():
                key = raw_names[idx]
            if key in am:
                continue
            am[key] = attr_value
        return Element(name, am, self_closing=self_closing)

    def handle_starttag(self, tag, attrs):
        el = self._build_element(tag, attrs, False)
        self._append(el)
        if el.tag.lower() not in _VOID_ELEMENTS:
            self.stack.append(el)

    def handle_startendtag(self, tag, attrs):
        self._append(self._build_element(tag, attrs, True))

    def handle_endtag(self, tag):
        low = tag.lower()
        for i in range(len(self.stack) - 1, 0, -1):
            node = self.stack[i]
            if isinstance(node, Element) and node.tag.lower() == low:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self._append_text(data, self.cdata_elem is not None)

    def handle_comment(self, data):
        self._append(Comment(data))

    def handle_decl(self, decl):
        self._append(Declaration(decl))

    def handle_pi(self, data):
        self._append(ProcessingInstruction(data))

    def unknown_decl(self, data):
        self._append(CData(data))


def _parse_html(text):
    if text is None:
        text = ''
    if isinstance(text, bytes):
        try:
            text = text.decode('utf-8')
        except UnicodeDecodeError:
            text = text.decode('utf-8', errors='replace')
    text = str(text)
    builder = _TreeBuilder()
    try:
        builder.feed(text)
        builder.close()
    except Exception as e:
        raise IdeError(_([{'kind': 'en', 'text': 'Failed to parse HTML: %s'}, {'kind': 'zh_cn', 'text': '解析 HTML 失败：%s'}]) % e)
    return builder.root


def _parse_fragment(text):
    doc = _parse_html(text)
    nodes = list(doc.children)
    for n in nodes:
        n.parent = None
    doc.children = []
    return nodes


def _serialize_attrs(attrs):
    parts = []
    for name, value in attrs.items():
        if value is None:
            parts.append(' %s' % name)
        else:
            parts.append(' %s="%s"' % (name, _escape_attr(value)))
    return ''.join(parts)


def _serialize(node):
    if isinstance(node, Document):
        return ''.join(_serialize(c) for c in node.children)
    if isinstance(node, Element):
        attrs = _serialize_attrs(node.attrs)
        tag = node.tag
        low = tag.lower()
        if node.self_closing:
            return '<%s%s />' % (tag, attrs)
        if low in _VOID_ELEMENTS and not node.children:
            return '<%s%s>' % (tag, attrs)
        inner = ''.join(_serialize(c) for c in node.children)
        return '<%s%s>%s</%s>' % (tag, attrs, inner, tag)
    if isinstance(node, Text):
        return node.data if node.raw else _escape_text(node.data)
    if isinstance(node, Comment):
        return '<!--%s-->' % node.data
    if isinstance(node, Declaration):
        return '<!%s>' % node.data
    if isinstance(node, ProcessingInstruction):
        if node.data.endswith('?'):
            return '<?%s>' % node.data
        return '<?%s?>' % node.data
    if isinstance(node, CData):
        return '<![%s]]>' % node.data
    raise IdeError(_([{'kind': 'en', 'text': 'Cannot serialize unknown node: %r'}, {'kind': 'zh_cn', 'text': '无法序列化未知节点：%r'}]) % (type(node).__name__,))


# ---------------------------------------------------------------------------
# CSS 选择器（子集）
# ---------------------------------------------------------------------------

class _Compound(object):
    """一个复合选择器（tag#id.class[attr=v]:pseudo）。"""

    __slots__ = ('tag', 'ids', 'classes', 'attrs', 'pseudos')

    def __init__(self, text):
        self.tag = None
        self.ids = []
        self.classes = []
        self.attrs = []
        self.pseudos = []
        self._parse(text)

    def _parse(self, text):
        i = 0
        n = len(text)
        while i < n:
            ch = text[i]
            if ch == '#':
                i += 1
                start = i
                while i < n and text[i] not in '#.[:':
                    i += 1
                ident = text[start:i].strip()
                if ident:
                    self.ids.append(ident)
            elif ch == '.':
                i += 1
                start = i
                while i < n and text[i] not in '#.[:':
                    i += 1
                ident = text[start:i].strip()
                if ident:
                    self.classes.append(ident)
            elif ch == '[':
                start = i + 1
                i += 1
                quote = None
                while i < n:
                    c = text[i]
                    if quote:
                        if c == quote:
                            quote = None
                    elif c in ('"', "'"):
                        quote = c
                    elif c == ']':
                        break
                    i += 1
                content = text[start:i]
                i += 1
                self.attrs.append(_parse_attr_selector(content))
            elif ch == ':':
                i += 1
                if i < n and text[i] == ':':
                    i += 1
                start = i
                while i < n and text[i] not in '([:.#':
                    i += 1
                name = text[start:i].strip().lower()
                arg = None
                if i < n and text[i] == '(':
                    i += 1
                    start = i
                    depth = 1
                    quote = None
                    while i < n:
                        c = text[i]
                        if quote:
                            if c == quote:
                                quote = None
                        elif c in ('"', "'"):
                            quote = c
                        elif c == '(':
                            depth += 1
                        elif c == ')':
                            depth -= 1
                            if depth == 0:
                                break
                        i += 1
                    arg = text[start:i]
                    i += 1
                if name:
                    self.pseudos.append((name, arg))
            else:
                start = i
                while i < n and text[i] not in '#.[:':
                    i += 1
                ident = text[start:i].strip()
                if ident:
                    self.tag = ident

    def __repr__(self):
        return '<Compound %s>' % (self.tag,)


def _unquote(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
        return value[1:-1]
    return value


def _parse_attr_selector(content):
    content = content.strip()
    m = _re.match(r'^([^\s~|^$*=]+)\s*(?:([~|^$*]?=)\s*(.*))?$', content, _re.S)
    if not m:
        return (content, None, None)
    name = m.group(1).strip()
    op = m.group(2)
    value = _unquote(m.group(3)) if op else None
    return (name, op, value)


def _split_css_groups(selector):
    return [g.strip() for g in _split_top(selector, ',') if g.strip()]


def _parse_css_chain(selector):
    """把单个选择器转换为 [(组合器, _Compound), ...]。"""
    sel = selector.strip()
    if not sel:
        return []
    parts = []
    buf = []
    pending = None
    depth_b = depth_p = 0
    quote = None
    i = 0
    n = len(sel)

    def flush():
        nonlocal pending
        text = ''.join(buf).strip()
        del buf[:]
        if text:
            parts.append((pending, _Compound(text)))
            pending = None

    while i < n:
        ch = sel[i]
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ('"', "'"):
            quote = ch
            buf.append(ch)
            i += 1
            continue
        if ch == '[':
            depth_b += 1
            buf.append(ch)
            i += 1
            continue
        if ch == ']':
            depth_b -= 1
            buf.append(ch)
            i += 1
            continue
        if ch == '(':
            depth_p += 1
            buf.append(ch)
            i += 1
            continue
        if ch == ')':
            depth_p -= 1
            buf.append(ch)
            i += 1
            continue
        if depth_b == 0 and depth_p == 0:
            if ch in ('>', '+', '~'):
                flush()
                pending = ch
                i += 1
                while i < n and sel[i].isspace():
                    i += 1
                continue
            if ch.isspace():
                j = i
                while j < n and sel[j].isspace():
                    j += 1
                if j >= n:
                    i = j
                    break
                if sel[j] in ('>', '+', '~'):
                    flush()
                    i = j
                    continue
                if buf:
                    flush()
                    pending = ' '
                    i = j
                    continue
                i = j
                continue
        buf.append(ch)
        i += 1
    if buf:
        flush()
    return parts


def _element_children(node):
    if node is None:
        return []
    return [c for c in node.children if isinstance(c, Element)]


def _parse_nth(expr):
    s = (expr or '').strip().lower().replace(' ', '')
    if not s:
        return None
    if s == 'odd':
        return (2, 1)
    if s == 'even':
        return (2, 0)
    m = _re.match(r'^([+-]?\d*)n([+-]\d+)?$', s)
    if m:
        a_txt = m.group(1)
        if a_txt in ('', '+'):
            a = 1
        elif a_txt == '-':
            a = -1
        else:
            a = int(a_txt)
        b = int(m.group(2)) if m.group(2) else 0
        return (a, b)
    if _re.match(r'^[+-]?\d+$', s):
        return (0, int(s))
    return None


def _nth_match(index, expr):
    parsed = _parse_nth(expr)
    if parsed is None:
        return False
    a, b = parsed
    if a == 0:
        return index == b
    diff = index - b
    if diff % a != 0:
        return False
    return (diff // a) >= 0


def _match_attr_selector(el, name, op, value):
    if not el.has_attr(name):
        return False
    if op is None:
        return True
    actual = el.get(name)
    actual = '' if actual is None else str(actual)
    if op == '=':
        return actual == value
    if op == '~=':
        return value in actual.split()
    if op == '^=':
        return actual.startswith(value)
    if op == '$=':
        return actual.endswith(value)
    if op == '*=':
        return value in actual
    if op == '|=':
        return actual == value or actual.startswith(value + '-')
    return False


def _match_pseudo(el, name, arg):
    parent = el.parent
    sibs = _element_children(parent) if parent is not None else []
    try:
        pos = sibs.index(el) + 1
    except ValueError:
        pos = 1
    if name == 'first-child':
        return pos == 1
    if name == 'last-child':
        return pos == len(sibs)
    if name == 'only-child':
        return len(sibs) == 1
    if name == 'empty':
        for c in el.children:
            if isinstance(c, Element):
                return False
            if isinstance(c, Text) and c.data != '':
                return False
        return True
    if name == 'root':
        return parent is None or isinstance(parent, Document)
    if name == 'nth-child':
        return _nth_match(pos, arg)
    if name == 'nth-last-child':
        return _nth_match(len(sibs) - pos + 1, arg)
    if name == 'first-of-type':
        same = [s for s in sibs if s.tag.lower() == el.tag.lower()]
        return bool(same) and same[0] is el
    if name == 'last-of-type':
        same = [s for s in sibs if s.tag.lower() == el.tag.lower()]
        return bool(same) and same[-1] is el
    if name == 'nth-of-type':
        same = [s for s in sibs if s.tag.lower() == el.tag.lower()]
        try:
            p = same.index(el) + 1
        except ValueError:
            p = 1
        return _nth_match(p, arg)
    if name == 'not':
        if arg is None:
            return True
        comp = _Compound(arg.strip())
        return not _match_compound(el, comp)
    return False


def _match_compound(el, comp):
    if not isinstance(el, Element):
        return False
    if comp.tag and comp.tag != '*' and el.tag.lower() != comp.tag.lower():
        return False
    if comp.ids:
        el_id = el.get('id')
        for wanted in comp.ids:
            if el_id != wanted:
                return False
    if comp.classes:
        mine = set(el.classes)
        for c in comp.classes:
            if c not in mine:
                return False
    for name, op, value in comp.attrs:
        if not _match_attr_selector(el, name, op, value):
            return False
    for name, arg in comp.pseudos:
        if not _match_pseudo(el, name, arg):
            return False
    return True


def _css_eval_chain(root, chain):
    if not chain:
        return []
    first_comb, first_comp = chain[0]
    if first_comb == '>':
        candidates = [c for c in root.children if isinstance(c, Element)]
    elif first_comb in ('+', '~'):
        return []
    else:
        candidates = [n for n in root.descendants() if isinstance(n, Element)]
    matched = [el for el in candidates if _match_compound(el, first_comp)]
    for comb, comp in chain[1:]:
        nxt = []
        seen = set()
        for prev in matched:
            if comb == '>':
                cand = [c for c in prev.children if isinstance(c, Element)]
            elif comb == '+':
                sibs = _element_children(prev.parent) if prev.parent is not None else []
                cand = []
                for idx, s in enumerate(sibs):
                    if s is prev:
                        cand = sibs[idx + 1:idx + 2]
                        break
            elif comb == '~':
                sibs = _element_children(prev.parent) if prev.parent is not None else []
                cand = []
                for idx, s in enumerate(sibs):
                    if s is prev:
                        cand = sibs[idx + 1:]
                        break
            else:
                cand = [n for n in prev.descendants() if isinstance(n, Element)]
            for el in cand:
                if _match_compound(el, comp) and id(el) not in seen:
                    seen.add(id(el))
                    nxt.append(el)
        matched = nxt
    return matched


def _node_order_map(root):
    top = root
    while top.parent is not None:
        top = top.parent
    order = {}
    for idx, node in enumerate(top.iter()):
        order[id(node)] = idx
    return order


def _sort_nodes(root, nodes):
    order = _node_order_map(root)
    return sorted(nodes, key=lambda n: order.get(id(n), 0))


def _select(root, selector, limit=None):
    _require_node(root, 'html.select')
    if not isinstance(selector, str):
        raise IdeError(_([{'kind': 'en', 'text': 'Selector must be a string'}, {'kind': 'zh_cn', 'text': '选择器必须是字符串'}]))
    results = []
    seen = set()
    for group in _split_css_groups(selector):
        chain = _parse_css_chain(group)
        for el in _css_eval_chain(root, chain):
            if id(el) not in seen:
                seen.add(id(el))
                results.append(el)
    results = _sort_nodes(root, results)
    if limit is not None:
        results = results[:max(0, int(limit))]
    return results


# ---------------------------------------------------------------------------
# XPath 子集
# ---------------------------------------------------------------------------

def _document_root(node):
    top = node
    while top.parent is not None:
        top = top.parent
    return top


def _split_xpath_steps(path):
    steps = []
    i = 0
    n = len(path)
    if path.startswith('//'):
        sep = '//'
        i = 2
    elif path.startswith('/'):
        sep = '/'
        i = 1
    else:
        sep = ''
    while i < n:
        start = i
        depth_b = depth_p = 0
        quote = None
        found = False
        while i < n:
            ch = path[i]
            if quote:
                if ch == quote:
                    quote = None
                i += 1
                continue
            if ch in ('"', "'"):
                quote = ch
                i += 1
                continue
            if ch == '[':
                depth_b += 1
                i += 1
                continue
            if ch == ']':
                depth_b -= 1
                i += 1
                continue
            if ch == '(':
                depth_p += 1
                i += 1
                continue
            if ch == ')':
                depth_p -= 1
                i += 1
                continue
            if depth_b == 0 and depth_p == 0 and ch == '/':
                steps.append((sep, path[start:i].strip()))
                if path.startswith('//', i):
                    sep = '//'
                    i += 2
                else:
                    sep = '/'
                    i += 1
                found = True
                break
            i += 1
        if not found:
            steps.append((sep, path[start:i].strip()))
            break
    return steps


def _split_step_predicates(step):
    step = step.strip()
    j = step.find('[')
    if j < 0:
        return step, []
    test = step[:j].strip()
    preds = []
    i = j
    n = len(step)
    while i < n:
        if step[i] != '[':
            i += 1
            continue
        depth = 0
        quote = None
        start = i
        while i < n:
            ch = step[i]
            if quote:
                if ch == quote:
                    quote = None
                i += 1
                continue
            if ch in ('"', "'"):
                quote = ch
                i += 1
                continue
            if ch == '[':
                depth += 1
                i += 1
                continue
            if ch == ']':
                depth -= 1
                i += 1
                if depth == 0:
                    preds.append(step[start + 1:i - 1].strip())
                    break
                continue
            i += 1
    return test, preds


def _xpath_match_test(node, test):
    t = test.strip()
    if t == '*':
        return isinstance(node, Element)
    if t == 'node()':
        return True
    if t == 'text()':
        return isinstance(node, Text)
    if t == 'comment()':
        return isinstance(node, Comment)
    if t == 'processing-instruction()':
        return isinstance(node, ProcessingInstruction)
    if t.startswith('@'):
        return isinstance(node, Element) and node.has_attr(t[1:].strip())
    low = t.lower()
    if isinstance(node, Element):
        return node.tag.lower() == low
    return False


def _node_direct_text(node):
    if isinstance(node, Text):
        return node.data
    if isinstance(node, (Element, Document)):
        return ''.join(c.data for c in node.children if isinstance(c, Text))
    return ''


def _node_full_text(node):
    if isinstance(node, Text):
        return node.data
    if isinstance(node, Node):
        return node.get_text(skip_scripts=True)
    return ''


def _split_comparison(text):
    depth_b = depth_p = 0
    quote = None
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if quote:
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ('"', "'"):
            quote = ch
            i += 1
            continue
        if ch == '[':
            depth_b += 1
            i += 1
            continue
        if ch == ']':
            depth_b -= 1
            i += 1
            continue
        if ch == '(':
            depth_p += 1
            i += 1
            continue
        if ch == ')':
            depth_p -= 1
            i += 1
            continue
        if depth_b == 0 and depth_p == 0:
            for two in ('!=', '<=', '>='):
                if text.startswith(two, i):
                    return text[:i].strip(), two, text[i + 2:].strip()
            if ch in ('=', '<', '>'):
                return text[:i].strip(), ch, text[i + 1:].strip()
        i += 1
    return None


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _to_number(value):
    if _is_number(value):
        return float(value)
    try:
        return float(str(value).strip())
    except Exception:
        return None


def _compare_values(lv, rv, op):
    if lv is None or rv is None:
        return False
    if _is_number(lv) or _is_number(rv):
        ln = _to_number(lv)
        rn = _to_number(rv)
        if ln is None or rn is None:
            return False
        lv, rv = ln, rn
    else:
        lv, rv = str(lv), str(rv)
    if op == '=':
        return lv == rv
    if op == '!=':
        return lv != rv
    if op == '<':
        return lv < rv
    if op == '<=':
        return lv <= rv
    if op == '>':
        return lv > rv
    if op == '>=':
        return lv >= rv
    return False


def _xpath_expr_value(node, expr, pos, size):
    e = expr.strip()
    if not e:
        return None
    if len(e) >= 2 and e[0] == e[-1] and e[0] in ('"', "'"):
        return e[1:-1]
    if e.startswith('@'):
        name = e[1:].strip()
        if isinstance(node, Element) and node.has_attr(name):
            v = node.get(name)
            return '' if v is None else v
        return None
    if e == 'text()':
        return _node_direct_text(node)
    if e == '.':
        return _node_full_text(node)
    if e == 'position()':
        return pos
    if e == 'last()':
        return size
    if _re.match(r'^[+-]?\d+(\.\d+)?$', e):
        return float(e) if '.' in e else int(e)
    return e


def _split_args(text):
    return [a.strip() for a in _split_top(text, ',')]


def _pred_match(node, pred, pos, size):
    p = pred.strip()
    if not p:
        return True
    if _re.match(r'^\d+$', p):
        return pos == int(p)
    if _re.match(r'^last\s*\(\s*\)$', p):
        return pos == size
    m = _re.match(r'^position\s*\(\s*\)\s*(<=|>=|!=|=|<|>)\s*(.+)$', p)
    if m:
        right = _xpath_expr_value(node, m.group(2), pos, size)
        return _compare_values(pos, right, m.group(1))
    if p.startswith('not(') and p.endswith(')'):
        return not _pred_match(node, p[4:-1].strip(), pos, size)
    m = _re.match(r'^(contains|starts-with|ends-with)\s*\((.*)\)$', p)
    if m:
        func = m.group(1)
        args = _split_args(m.group(2))
        if len(args) != 2:
            return False
        lv = _xpath_expr_value(node, args[0], pos, size)
        rv = _xpath_expr_value(node, args[1], pos, size)
        if lv is None or rv is None:
            return False
        lv, rv = str(lv), str(rv)
        if func == 'contains':
            return rv in lv
        if func == 'starts-with':
            return lv.startswith(rv)
        return lv.endswith(rv)
    comp = _split_comparison(p)
    if comp is not None:
        left, op, right = comp
        lv = _xpath_expr_value(node, left, pos, size)
        rv = _xpath_expr_value(node, right, pos, size)
        return _compare_values(lv, rv, op)
    if p.startswith('@'):
        return isinstance(node, Element) and node.has_attr(p[1:].strip())
    if p == 'text()':
        return bool(_node_direct_text(node))
    if p == '.':
        return bool(_node_full_text(node))
    return False


def _xpath_filter_pred(group, pred):
    ans = []
    total = len(group)
    for idx, node in enumerate(group):
        if _pred_match(node, pred, idx + 1, total):
            ans.append(node)
    return ans


def _xpath_parent_groups(node, sep):
    """返回候选子节点组（每组是一个父节点的 children）。"""
    if sep == '//':
        groups = []
        for n in node.iter():
            if n.children:
                groups.append(n.children)
        return groups
    if node.children:
        return [node.children]
    return []


def _dedupe_keep_order(items):
    ans = []
    seen = set()
    for item in items:
        key = id(item)
        if key in seen:
            continue
        seen.add(key)
        ans.append(item)
    return ans


def _xpath_apply_step(contexts, sep, test, preds):
    t = test.strip()
    if not t:
        return []
    if t.startswith('@'):
        attr_name = t[1:].strip()
        # 属性步作用于当前上下文节点本身：//a/@href、/html/body/@class、//@id
        candidates = []
        for c in contexts:
            if not isinstance(c, Node):
                continue
            if sep == '//':
                candidates.extend(n for n in c.iter() if isinstance(n, Element))
            else:
                if isinstance(c, Element):
                    candidates.append(c)
        out = []
        for el in _dedupe_keep_order(candidates):
            if el.has_attr(attr_name):
                v = el.get(attr_name)
                out.append('' if v is None else v)
        return out
    out = []
    for c in contexts:
        if t == '.':
            if sep == '//':
                out.extend(c.iter())
            else:
                out.append(c)
            continue
        if t == '..':
            if c.parent is not None:
                out.append(c.parent)
            continue
        for group in _xpath_parent_groups(c, sep):
            filtered = [n for n in group if _xpath_match_test(n, t)]
            for pred in preds:
                filtered = _xpath_filter_pred(filtered, pred)
            out.extend(filtered)
    return _dedupe_keep_order(out)


def _xpath(root, expr):
    _require_node(root, 'html.xpath')
    if not isinstance(expr, str) or not expr.strip():
        raise IdeError(_([{'kind': 'en', 'text': 'XPath expression cannot be empty'}, {'kind': 'zh_cn', 'text': 'XPath 表达式不能为空'}]))
    expr = expr.strip()
    if expr == '/':
        return [_document_root(root)]
    all_results = []
    for raw_path in _split_top(expr, '|'):
        path = raw_path.strip()
        if not path:
            continue
        steps = _split_xpath_steps(path)
        if path.startswith('/'):
            cur = [_document_root(root)]
        else:
            cur = [root]
        for step_idx, (sep, step_text) in enumerate(steps):
            test, preds = _split_step_predicates(step_text)
            cur = _xpath_apply_step(cur, sep, test, preds)
            if not cur:
                break
            if isinstance(cur[0], str):
                if step_idx < len(steps) - 1:
                    cur = []
                break
        all_results.extend(cur)
    if not all_results:
        return []
    if all(isinstance(x, Node) for x in all_results):
        return _sort_nodes(root, _dedupe_keep_order(all_results))
    return all_results


# ---------------------------------------------------------------------------
# 查找辅助
# ---------------------------------------------------------------------------

def _find_all(root, selector=None, tag=None, cls=None, id=None, attrs=None,
              text=None, regex=False, limit=None):
    _require_node(root, 'html.find_all')
    if selector is not None:
        candidates = _select(root, selector)
    else:
        candidates = [n for n in root.descendants() if isinstance(n, Element)]
    want_tags = _tag_set(tag)
    want_classes = None
    if cls is not None:
        if isinstance(cls, str):
            want_classes = [c for c in cls.split() if c]
        else:
            want_classes = [str(c) for c in cls if str(c)]
    if attrs is not None and hasattr(attrs, 'items'):
        attr_items = list(attrs.items())
    elif attrs is not None:
        attr_items = list(attrs)
    else:
        attr_items = []
    text_pat = None
    if text is not None:
        if regex:
            try:
                text_pat = _re.compile(str(text))
            except _re.error as e:
                raise IdeError(_([{'kind': 'en', 'text': 'Invalid regular expression for text search: %s'}, {'kind': 'zh_cn', 'text': '文本搜索的正则表达式无效：%s'}]) % e)
        else:
            text_pat = str(text)
    ans = []
    for el in candidates:
        if not isinstance(el, Element):
            continue
        if want_tags is not None and el.tag.lower() not in want_tags:
            continue
        if id is not None and el.get('id') != id:
            continue
        if want_classes:
            mine = set(el.classes)
            if not all(c in mine for c in want_classes):
                continue
        ok = True
        for name, value in attr_items:
            if not el.has_attr(name):
                ok = False
                break
            if value is not None and el.get(name) != value:
                ok = False
                break
        if not ok:
            continue
        if text_pat is not None:
            content = el.get_text()
            if regex:
                if not text_pat.search(content):
                    continue
            elif text_pat not in content:
                continue
        ans.append(el)
    if limit is not None:
        ans = ans[:max(0, int(limit))]
    return ans


@function(
    'html.load', _([{'kind': 'en', 'text': 'Parse HTML into a tree object'}, {'kind': 'zh_cn', 'text': '解析 HTML 为树对象'}]),
    _([{'kind': 'en', 'text': 'Parse HTML/XHTML text into an editable Document tree object.'}, {'kind': 'zh_cn', 'text': '把 HTML/XHTML 文本解析为可编辑的 Document 树对象。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Use the standard library html.parser to parse text and return a Document (the root node of the document).\nAll subsequent operations are based on this tree object. Common members:\n  children / parent          List of direct child nodes and parent node\n  iter() / descendants() / elements() / ancestors() / siblings()\n  find(...) / find_all(...) / select(sel) / select_one(sel) / xpath(expr)\n  get / set / has_attr / remove_attr / attrs / classes / add_class / remove_class\n  text / get_text(...) / set_text(t) / set_html(html)\n  inner_html / outer_html / append_html / prepend_html\n  append / prepend / insert / remove / replace_with / wrap / unwrap / clear / clone\nDocument also has root / html / head / body attributes (None if the corresponding element cannot be found).\nParsing preserves XML declaration, DOCTYPE, comments, CDATA, processing instructions, as well as the original case of tags/attributes; the internal text of script/style is preserved as is; unclosed tags during parsing are automatically closed at the end of parsing.\nComplete documentation on the tree object structure (node types, attributes, methods, examples) can be obtained by calling html.treedata_info().'}, {'kind': 'zh_cn', 'text': '使用标准库 html.parser 解析文本，返回 Document（文档根节点）。\n所有后续操作都建立在这个树对象上，常用成员：\n  children / parent          直接子节点列表与父节点\n  iter() / descendants() / elements() / ancestors() / siblings()\n  find(...) / find_all(...) / select(sel) / select_one(sel) / xpath(expr)\n  get / set / has_attr / remove_attr / attrs / classes / add_class / remove_class\n  text / get_text(...) / set_text(t) / set_html(html)\n  inner_html / outer_html / append_html / prepend_html\n  append / prepend / insert / remove / replace_with / wrap / unwrap / clear / clone\nDocument 还有 root / html / head / body 属性（找不到对应元素时为 None）。\n解析保留 XML 声明、DOCTYPE、注释、CDATA、处理指令以及标签/属性的原始大小写；script/style 的内部文本原样保存；解析时未闭合的标签会在解析结束时自动闭合。\n完整的树对象结构说明（各节点类型、属性、方法、示例）可调用 html.treedata_info() 获取。'}])),
    signature='html.load(text: str | bytes) -> Document',
    params=[Param('text', 'str | bytes', _([{'kind': 'en', 'text': 'HTML/XHTML Text (can also be an HTML fragment).'}, {'kind': 'zh_cn', 'text': 'HTML/XHTML 文本（也可以是 HTML 片段）。'}]))],
    returns=_([{'kind': 'en', 'text': 'Document tree object (can be further passed to html.save or other html.* functions).'}, {'kind': 'zh_cn', 'text': 'Document 树对象（可继续传给 html.save 或其他 html.* 函数）。'}]),
    returns_type='Document',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError on parse failure.'}, {'kind': 'zh_cn', 'text': '解析失败时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load(files.read("OEBPS/text/ch1.xhtml"))\nfor p in doc.find_all("p"):\n    print(p.get("class"), p.text)\ndoc.body.append(html.create("p", text="Add new paragraph"))\nfiles.write("OEBPS/text/ch1.xhtml", html.save(doc))'}, {'kind': 'zh_cn', 'text': 'doc = html.load(files.read("OEBPS/text/ch1.xhtml"))\nfor p in doc.find_all("p"):\n    print(p.get("class"), p.text)\ndoc.body.append(html.create("p", text="新增段落"))\nfiles.write("OEBPS/text/ch1.xhtml", html.save(doc))'}])),
    keywords=('解析', 'load', 'html', '树', 'Document', 'HTMLParser'),
)

def html_load(text):
    return _parse_html(text)


@function(
    'html.save', _([{'kind': 'en', 'text': 'Convert tree object back to HTML'}, {'kind': 'zh_cn', 'text': '树对象转回 HTML'}]),
    _([{'kind': 'en', 'text': 'Serialize a Document, Element, or other nodes into an HTML string.'}, {'kind': 'zh_cn', 'text': '把 Document、Element 或其他节点序列化为 HTML 字符串。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Output nodes and their child nodes in the order of the document: text and attribute values will be properly escaped, script/style content will be output as-is, empty elements (such as br/img) will be output as short tags, and self-closing elements (such as <path/>) will be output as <path ... />.\nWhen a Document is passed in, the entire document is output; when a specific Element is passed in, only that element (including child nodes) is output.'}, {'kind': 'zh_cn', 'text': '按文档顺序输出节点及其子节点：文本与属性值会被正确转义，script/style 内容原样输出，空元素（br/img 等）输出短标签，自闭合元素（如 <path/>）输出 <path ... />。\n传入 Document 时输出整个文档；传入某个 Element 时只输出该元素（含子节点）。'}])),
    signature='html.save(tree: Node) -> str',
    params=[Param('tree', 'Node', _([{'kind': 'en', 'text': 'Tree or node object to serialize (Document / Element / Text, etc.).'}, {'kind': 'zh_cn', 'text': '要序列化的树或节点对象（Document / Element / Text 等）。'}]))],
    returns=_([{'kind': 'en', 'text': 'HTML String.'}, {'kind': 'zh_cn', 'text': 'HTML 字符串。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the passed value is not a node object.'}, {'kind': 'zh_cn', 'text': '传入的不是节点对象时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<p>Hello</p>")\nprint(html.save(doc))      # <p>Hello</p>\nprint(html.save(doc.root)) # <p>Hello</p>'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<p>你好</p>")\nprint(html.save(doc))      # <p>你好</p>\nprint(html.save(doc.root)) # <p>你好</p>'}])),
    keywords=('序列化', 'save', '输出', 'html', '字符串'),
)

def html_save(tree):
    _require_node(tree, 'html.save')
    return _serialize(tree)


@function(
    'html.treedata_info', _([{'kind': 'en', 'text': 'Tree object structure description'}, {'kind': 'zh_cn', 'text': '树对象结构说明'}]),
    _([{'kind': 'en', 'text': 'Return a structure description text of the HTML tree objects (Document / Element / Text, etc.).'}, {'kind': 'zh_cn', 'text': '返回 HTML 树对象（Document / Element / Text 等）的结构说明文本。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Return a multi-line Chinese description listing: node types (Document / Element / Text / Comment / Declaration / ProcessingInstruction / CData), common attributes (kind / parent / children / tag / attrs / data), attributes and methods of each type of node, AttrMap attribute dictionary, traversal and search, add/delete/modify and serialization conventions, and quick examples. No need to open books, no dependency on any tree objects. Suitable for directly printing and viewing the API in an IDE.'}, {'kind': 'zh_cn', 'text': '返回一段多行中文说明，列出：节点类型（Document / Element / Text / Comment / Declaration / ProcessingInstruction / CData）、公共属性（kind / parent / children / tag / attrs / data）、各类节点的属性与方法、AttrMap 属性字典、遍历与搜索、增删改与序列化约定，以及快速示例。\n不需要打开书籍，不依赖任何树对象。适合在 IDE 中直接 print 查看 API。'}])),
    signature='html.treedata_info() -> str',
    params=[],
    returns=_([{'kind': 'en', 'text': 'Tree object structure description text (plain string).'}, {'kind': 'zh_cn', 'text': '树对象结构说明文本（纯字符串）。'}]),
    returns_type='str',
    example='print(html.treedata_info())',
    keywords=('树', '结构', '说明', '文档', 'info', 'treedata'),
)

def html_treedata_info():
    return _TREE_DATA_DOC.strip()


@function(
    'html.create', _([{'kind': 'en', 'text': 'Create element node'}, {'kind': 'zh_cn', 'text': '创建元素节点'}]),
    _([{'kind': 'en', 'text': 'Create a new element node (not yet attached to any tree), allowing you to specify the tag, attributes, and text.'}, {'kind': 'zh_cn', 'text': '创建一个新的元素节点（尚未挂载到任何树），可指定标签、属性与文本。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Returns an Element object (parent is None), which can be added to the tree using parent.append(el), parent.prepend(el), node.insert(index, el), etc.  attrs is a dictionary of attribute name -> value; a value of None indicates a boolean attribute with no value (e.g., disabled).  text is the plain text content of the element (will be escaped); if not provided or is None, no text is added.'}, {'kind': 'zh_cn', 'text': '返回 Element 对象（parent 为 None），可用 parent.append(el)、parent.prepend(el)、node.insert(index, el) 等方式加入树。\nattrs 是属性名 -> 值字典；值为 None 表示无值的布尔属性（如 disabled）。\ntext 是元素的纯文本内容（会被转义）；不传或为 None 表示不添加文本。'}])),
    signature='html.create(tag: str, attrs: dict = None, text: str = None) -> Element',
    params=[
        Param('tag', 'str', _([{'kind': 'en', 'text': 'Tag name, for example "p", "div", "span".'}, {'kind': 'zh_cn', 'text': '标签名，例如 "p"、"div"、"span"。'}])),
        Param('attrs', 'dict', _([{'kind': 'en', 'text': 'Attribute dictionary, for example {"class": "note", "id": "n1"}.'}, {'kind': 'zh_cn', 'text': '属性字典，例如 {"class": "note", "id": "n1"}。'}]), default=None, required=False),
        Param('text', 'str', _([{'kind': 'en', 'text': 'The plain text content of the element.'}, {'kind': 'zh_cn', 'text': '元素的纯文本内容。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'New Element node.'}, {'kind': 'zh_cn', 'text': '新建的 Element 节点。'}]),
    returns_type='Element',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when the tag is empty.'}, {'kind': 'zh_cn', 'text': '标签为空时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'el = html.create("a", {"href": "ch1.xhtml", "class": "link"}, "Chapter One")\ndoc = html.load("<div></div>")\ndoc.root.append(el)\nprint(html.save(doc))  # <div><a href="ch1.xhtml" class="link">Chapter One</a></div>'}, {'kind': 'zh_cn', 'text': 'el = html.create("a", {"href": "ch1.xhtml", "class": "link"}, "第一章")\ndoc = html.load("<div></div>")\ndoc.root.append(el)\nprint(html.save(doc))  # <div><a href="ch1.xhtml" class="link">第一章</a></div>'}])),
    keywords=('创建', '新建', 'create', '元素', 'Element'),
)

def html_create(tag, attrs=None, text=None):
    if tag is None or not str(tag).strip():
        raise IdeError(_([{'kind': 'en', 'text': 'html.create A non-empty tag name is required'}, {'kind': 'zh_cn', 'text': 'html.create 需要非空的标签名'}]))
    el = Element(str(tag).strip(), attrs)
    if text is not None:
        el.set_text(text)
    return el


@function(
    'html.text_node', _([{'kind': 'en', 'text': 'Create text node'}, {'kind': 'zh_cn', 'text': '创建文本节点'}]),
    _([{'kind': 'en', 'text': 'Create a text node object (not yet attached to the tree).'}, {'kind': 'zh_cn', 'text': '创建一个文本节点对象（尚未挂载到树）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Return a Text object, can be appended to an element. raw=True means do not escape when serializing (used for script/style content), normal text remains raw=False.'}, {'kind': 'zh_cn', 'text': '返回 Text 对象，可 append 到元素中。raw=True 表示序列化时不转义（用于 script/style 内容），普通文本保持 raw=False。'}])),
    signature='html.text_node(text: str, raw: bool = False) -> Text',
    params=[
        Param('text', 'str', _([{'kind': 'en', 'text': 'Text content.'}, {'kind': 'zh_cn', 'text': '文本内容。'}])),
        Param('raw', 'bool', _([{'kind': 'en', 'text': 'Whether to output as-is (without escaping), default False.'}, {'kind': 'zh_cn', 'text': '是否原样输出（不转义），默认 False。'}]), default=False, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'New Text node.'}, {'kind': 'zh_cn', 'text': '新建的 Text 节点。'}]),
    returns_type='Text',
    example=(_([{'kind': 'en', 'text': 'doc = html.load("<p></p>")\ndoc.root.append(html.text_node("Hello & World"))\nprint(html.save(doc))  # <p>Hello & World</p>'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<p></p>")\ndoc.root.append(html.text_node("你好 & 世界"))\nprint(html.save(doc))  # <p>你好 &amp; 世界</p>'}])),
    keywords=('文本', 'text', '节点', '创建'),
)

def html_text_node(text, raw=False):
    return Text('' if text is None else str(text), raw=bool(raw))


@function(
    'html.comment', _([{'kind': 'en', 'text': 'Create comment node'}, {'kind': 'zh_cn', 'text': '创建注释节点'}]),
    _([{'kind': 'en', 'text': 'Create an HTML comment node object (not yet attached to the tree).'}, {'kind': 'zh_cn', 'text': '创建一个 HTML 注释节点对象（尚未挂载到树）。'}]),
    details=_([{'kind': 'en', 'text': 'Return a Comment object (content does not include the <!-- --> delimiter), can be appended to the tree using append.'}, {'kind': 'zh_cn', 'text': '返回 Comment 对象（内容不含 <!-- --> 分隔符），可用 append 加入树。'}]),
    signature='html.comment(text: str) -> Comment',
    params=[Param('text', 'str', _([{'kind': 'en', 'text': 'Comment content.'}, {'kind': 'zh_cn', 'text': '注释内容。'}]))],
    returns=_([{'kind': 'en', 'text': 'New Comment node.'}, {'kind': 'zh_cn', 'text': '新建的 Comment 节点。'}]),
    returns_type='Comment',
    example=(_([{'kind': 'en', 'text': 'doc = html.load("<div></div>")\ndoc.root.append(html.comment("This is a comment"))\nprint(html.save(doc))  # <div><!--This is a comment--></div>'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<div></div>")\ndoc.root.append(html.comment("这里是注释"))\nprint(html.save(doc))  # <div><!--这里是注释--></div>'}])),
    keywords=('注释', 'comment', '创建'),
)

def html_comment(text):
    return Comment('' if text is None else str(text))


@function(
    'html.fragment', _([{'kind': 'en', 'text': 'Parse HTML fragment'}, {'kind': 'zh_cn', 'text': '解析 HTML 片段'}]),
    _([{'kind': 'en', 'text': 'Parse the HTML fragment into a list of top-level nodes (without wrapping any containers).'}, {'kind': 'zh_cn', 'text': '把 HTML 片段解析为顶层节点列表（不包裹任何容器）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Return the top-level node list (Text / Element / Comment, etc.), each node\'s parent is None, and can be directly added to the tree using node.extend(html.fragment("...")) or html.append(node, "...").'}, {'kind': 'zh_cn', 'text': '返回顶层节点列表（Text / Element / Comment 等），每个节点的 parent 为 None，可直接用 node.extend(html.fragment("...")) 或 html.append(node, "...") 加入树。'}])),
    signature='html.fragment(text: str) -> list[Node]',
    params=[Param('text', 'str', _([{'kind': 'en', 'text': 'HTML Fragment Text.'}, {'kind': 'zh_cn', 'text': 'HTML 片段文本。'}]))],
    returns=_([{'kind': 'en', 'text': 'Top-level node list.'}, {'kind': 'zh_cn', 'text': '顶层节点列表。'}]),
    returns_type='list[Node]',
    example=(
        _([{'kind': 'en', 'text': 'nodes = html.fragment("<b>Bold</b> Normal text")\ndoc = html.load("<p></p>")\ndoc.root.extend(nodes)\nprint(html.save(doc))  # <p><b>Bold</b> Normal text</p>'}, {'kind': 'zh_cn', 'text': 'nodes = html.fragment("<b>粗体</b> 普通文本")\ndoc = html.load("<p></p>")\ndoc.root.extend(nodes)\nprint(html.save(doc))  # <p><b>粗体</b> 普通文本</p>'}])),
    keywords=('片段', 'fragment', '解析', '节点'),
)

def html_fragment(text):
    return _parse_fragment(text)


@function(
    'html.walk', _([{'kind': 'en', 'text': 'Traverse all nodes'}, {'kind': 'zh_cn', 'text': '遍历所有节点'}]),
    _([{'kind': 'en', 'text': 'Return all nodes in the tree in document order (including the passed-in node itself).'}, {'kind': 'zh_cn', 'text': '按文档顺序返回树中的所有节点（包含传入节点自身）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Depth-first pre-order traversal, returning a list of nodes: including all types such as Document, Element, Text, Comment, etc. When a tag is passed in, only elements that match the tag are returned (equivalent to html.elements(node, tag)).'}, {'kind': 'zh_cn', 'text': '深度优先前序遍历，返回节点列表：包含 Document、Element、Text、Comment 等所有类型。\n传入 tag 时只返回标签匹配的元素（等价于 html.elements(node, tag)）。'}])),
    signature='html.walk(node: Node, tag: str = None) -> list[Node]',
    params=[
        Param('node', 'Node', _([{'kind': 'en', 'text': 'Starting node (Document or Element).'}, {'kind': 'zh_cn', 'text': '起始节点（Document 或 Element）。'}])),
        Param('tag', 'str', _([{'kind': 'en', 'text': 'Only return elements of the specified tag (optional).'}, {'kind': 'zh_cn', 'text': '只返回指定标签的元素（可选）。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'List of nodes in document order.'}, {'kind': 'zh_cn', 'text': '文档顺序的节点列表。'}]),
    returns_type='list[Node]',
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<div><p>1</p><span>2</span></div>")\nfor n in html.walk(doc):\n    print(n.kind, getattr(n, "tag", ""))'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<div><p>一</p><span>二</span></div>")\nfor n in html.walk(doc):\n    print(n.kind, getattr(n, "tag", ""))'}])),
    keywords=('遍历', 'walk', '节点', '遍历所有'),
)

def html_walk(node, tag=None):
    _require_node(node, 'html.walk')
    want = _tag_set(tag)
    ans = []
    for n in node.iter():
        if want is None:
            ans.append(n)
        elif isinstance(n, Element) and n.tag.lower() in want:
            ans.append(n)
    return ans


@function(
    'html.elements', _([{'kind': 'en', 'text': 'Read all elements'}, {'kind': 'zh_cn', 'text': '读取所有元素'}]),
    _([{'kind': 'en', 'text': 'Returns all elements in the tree (optionally filtered by tag), arranged in document order.'}, {'kind': 'zh_cn', 'text': '返回树中的所有元素（可选按标签过滤），按文档顺序排列。'}]),
    details=_([{'kind': 'en', 'text': 'Includes the incoming element itself (if it is an Element), then traverses all descendant elements in depth-first order.'}, {'kind': 'zh_cn', 'text': '包含传入的元素自身（如果它是 Element），然后依次深度优先遍历所有后代元素。'}]),
    signature='html.elements(node: Node, tag: str = None) -> list[Element]',
    params=[
        Param('node', 'Node', _([{'kind': 'en', 'text': 'Starting node (Document or Element).'}, {'kind': 'zh_cn', 'text': '起始节点（Document 或 Element）。'}])),
        Param('tag', 'str', _([{'kind': 'en', 'text': 'Only return elements of the specified tag (optional).'}, {'kind': 'zh_cn', 'text': '只返回指定标签的元素（可选）。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'List of element nodes.'}, {'kind': 'zh_cn', 'text': '元素节点列表。'}]),
    returns_type='list[Element]',
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<div><p>-</p><p class="x">-</p></div>")\nfor p in html.elements(doc, "p"):\n    print(p.text, p.get("class"))'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<div><p>一</p><p class="x">二</p></div>")\nfor p in html.elements(doc, "p"):\n    print(p.text, p.get("class"))'}])),
    keywords=('元素', 'elements', '遍历', '读取'),
)

def html_elements(node, tag=None):
    _require_node(node, 'html.elements')
    return node.elements(tag)


@function(
    'html.children', _([{'kind': 'en', 'text': 'Read direct child nodes'}, {'kind': 'zh_cn', 'text': '读取直接子节点'}]),
    _([{'kind': 'en', 'text': 'Returns the list of direct child nodes of the node (optionally returning only elements with specified tags).'}, {'kind': 'zh_cn', 'text': '返回节点的直接子节点列表（可选只返回指定标签的元素）。'}]),
    details=_([{'kind': 'en', 'text': 'Only return direct children, not recursive; when passing tag, only keep element nodes of that tag.'}, {'kind': 'zh_cn', 'text': '只返回直接子级，不递归；传入 tag 时只保留该标签的元素节点。'}]),
    signature='html.children(node: Node, tag: str = None) -> list[Node]',
    params=[
        Param('node', 'Node', _([{'kind': 'en', 'text': 'Parent node (Document or Element).'}, {'kind': 'zh_cn', 'text': '父节点（Document 或 Element）。'}])),
        Param('tag', 'str', _([{'kind': 'en', 'text': 'Only return elements of the specified tag (optional).'}, {'kind': 'zh_cn', 'text': '只返回指定标签的元素（可选）。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'List of direct child nodes.'}, {'kind': 'zh_cn', 'text': '直接子节点列表。'}]),
    returns_type='list[Node]',
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<ul><li> one </li><li> two </li></ul>")\nfor li in html.children(doc.root, "li"):\n    print(li.text)'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<ul><li>一</li><li>二</li></ul>")\nfor li in html.children(doc.root, "li"):\n    print(li.text)'}])),
    keywords=('子节点', 'children', '直接子级'),
)

def html_children(node, tag=None):
    _require_node(node, 'html.children')
    want = _tag_set(tag)
    if want is None:
        return list(node.children)
    return [c for c in node.children
            if isinstance(c, Element) and c.tag.lower() in want]


@function(
    'html.parent', _([{'kind': 'en', 'text': 'Read parent node'}, {'kind': 'zh_cn', 'text': '读取父节点'}]),
    _([{'kind': 'en', 'text': 'Returns the parent node of the node; the document root or unmounted nodes return None.'}, {'kind': 'zh_cn', 'text': '返回节点的父节点；文档根节点或未挂载节点返回 None。'}]),
    details=_([{'kind': 'en', 'text': 'The parent of Document is None; the parent of an element appended to the Document is the Document.'}, {'kind': 'zh_cn', 'text': 'Document 的 parent 为 None；被 append 到 Document 的元素 parent 是该 Document。'}]),
    signature='html.parent(node: Node) -> Node | None',
    params=[Param('node', 'Node', _([{'kind': 'en', 'text': 'Node object.'}, {'kind': 'zh_cn', 'text': '节点对象。'}]))],
    returns=_([{'kind': 'en', 'text': 'Parent node or None.'}, {'kind': 'zh_cn', 'text': '父节点或 None。'}]),
    returns_type='Node | None',
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<div><p>Hello</p></div>")\np = doc.find("p")\nprint(html.parent(p).tag)  # div'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<div><p>你好</p></div>")\np = doc.find("p")\nprint(html.parent(p).tag)  # div'}])),
    keywords=('父节点', 'parent', '上级'),
)

def html_parent(node):
    _require_node(node, 'html.parent')
    return node.parent


@function(
    'html.ancestors', _([{'kind': 'en', 'text': 'Read ancestor nodes'}, {'kind': 'zh_cn', 'text': '读取祖先节点'}]),
    _([{'kind': 'en', 'text': 'Returns the list of all ancestor nodes of the node (from the direct parent up to the document root).'}, {'kind': 'zh_cn', 'text': '返回节点的所有祖先节点列表（从直接父节点到文档根）。'}]),
    details=_([{'kind': 'en', 'text': 'The first item in the list is the direct parent node, and the last item is usually the Document (document root).'}, {'kind': 'zh_cn', 'text': '列表第一项是直接父节点，最后一项通常是 Document（文档根）。'}]),
    signature='html.ancestors(node: Node) -> list[Node]',
    params=[Param('node', 'Node', _([{'kind': 'en', 'text': 'Node object.'}, {'kind': 'zh_cn', 'text': '节点对象。'}]))],
    returns=_([{'kind': 'en', 'text': 'Ancestor node list.'}, {'kind': 'zh_cn', 'text': '祖先节点列表。'}]),
    returns_type='list[Node]',
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<html><body><div><p>Hello</p></div></body></html>")\np = doc.find("p")\nprint([getattr(n, "tag", n.kind) for n in html.ancestors(p)])'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<html><body><div><p>你好</p></div></body></html>")\np = doc.find("p")\nprint([getattr(n, "tag", n.kind) for n in html.ancestors(p)])'}])),
    keywords=('祖先', 'ancestors', '上级', '遍历'),
)

def html_ancestors(node):
    _require_node(node, 'html.ancestors')
    return node.ancestors()


@function(
    'html.siblings', _([{'kind': 'en', 'text': 'Read sibling nodes'}, {'kind': 'zh_cn', 'text': '读取兄弟节点'}]),
    _([{'kind': 'en', 'text': 'Returns the list of sibling nodes under the same parent (excluding the node itself).'}, {'kind': 'zh_cn', 'text': '返回节点在同一父节点下的兄弟节点列表（不包含自身）。'}]),
    details=_([{'kind': 'en', 'text': 'Default returns all types of sibling nodes; when elements_only=True, only return element siblings.'}, {'kind': 'zh_cn', 'text': '默认返回所有类型的兄弟节点；elements_only=True 时只返回元素兄弟。'}]),
    signature='html.siblings(node: Node, elements_only: bool = False) -> list[Node]',
    params=[
        Param('node', 'Node', _([{'kind': 'en', 'text': 'Node object.'}, {'kind': 'zh_cn', 'text': '节点对象。'}])),
        Param('elements_only', 'bool', _([{'kind': 'en', 'text': 'Only return element siblings, default False.'}, {'kind': 'zh_cn', 'text': '只返回元素兄弟，默认 False。'}]), default=False, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'List of sibling nodes.'}, {'kind': 'zh_cn', 'text': '兄弟节点列表。'}]),
    returns_type='list[Node]',
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<div><p> one </p><span> two </span></div>")\np = doc.find("p")\nprint([n.tag for n in html.siblings(p, elements_only=True)])'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<div><p>一</p><span>二</span></div>")\np = doc.find("p")\nprint([n.tag for n in html.siblings(p, elements_only=True)])'}])),
    keywords=('兄弟', 'siblings', '同级'),
)

def html_siblings(node, elements_only=False):
    _require_node(node, 'html.siblings')
    return node.siblings(elements_only=bool(elements_only))


@function(
    'html.find', _([{'kind': 'en', 'text': 'Search First Element'}, {'kind': 'zh_cn', 'text': '搜索第一个元素'}]),
    _([{'kind': 'en', 'text': 'Search the first descendant element that matches the condition, return None if not found.'}, {'kind': 'zh_cn', 'text': '在后代元素中搜索第一个匹配条件的元素，找不到返回 None。'}]),
    details=(
        _([{'kind': 'en', 'text': 'The relationship between each condition is \'and\', and all can be omitted (in this case, the first descendant element is returned). \n\nThe selector is a CSS selector (subset), for example "div.note > p", "#main a[href^=\\"ch\\"]"; you can also not use a selector, but use tag (tag name), cls (class, supports multiple classes separated by spaces), id, attrs (attribute dictionary, with a value of None meaning the attribute just needs to exist), or text (text content match, if regex=True then match by regular expression).\n\nThe search scope is the descendants of the tree (not including the tree itself). Returns an Element object.'}, {'kind': 'zh_cn', 'text': '各条件之间是「并且」关系，都可以省略（此时返回第一个后代元素）。\nselector 是 CSS 选择器（子集），例如 "div.note > p"、"#main a[href^="ch"]"；也可以不用 selector，而用 tag（标签名）、cls（class，支持空格分隔多个）、id、attrs（属性字典，值为 None 表示只要该属性存在）、text（文本包含匹配，regex=True 时按正则）。\n搜索范围是 tree 的后代（不含 tree 自身）。返回 Element 对象。'}])),
    signature='html.find(tree: Node, selector: str = None, tag: str = None, cls: str = None, id: str = None, attrs: dict = None, text: str = None, regex: bool = False) -> Element | None',
    params=[
        Param('tree', 'Node', _([{'kind': 'en', 'text': 'Starting tree node (Document or Element).'}, {'kind': 'zh_cn', 'text': '起始树节点（Document 或 Element）。'}])),
        Param('selector', 'str', _([{'kind': 'en', 'text': 'CSS Selector (Optional), e.g., "p.intro", "#main > p", "a[href]".'}, {'kind': 'zh_cn', 'text': 'CSS 选择器（可选），例如 "p.intro"、"#main > p"、"a[href]"。'}]), default=None, required=False),
        Param('tag', 'str', _([{'kind': 'en', 'text': 'Filter by tag name (optional, case-insensitive).'}, {'kind': 'zh_cn', 'text': '按标签名过滤（可选，不区分大小写）。'}]), default=None, required=False),
        Param('cls', 'str', _([{'kind': 'en', 'text': 'Filter by class (optional, space-separated indicates multiple classes must be present).'}, {'kind': 'zh_cn', 'text': '按 class 过滤（可选，空格分隔表示同时具有多个类）。'}]), default=None, required=False),
        Param('id', 'str', _([{'kind': 'en', 'text': 'Filter by exact id attribute (optional).'}, {'kind': 'zh_cn', 'text': '按 id 属性精确过滤（可选）。'}]), default=None, required=False),
        Param('attrs', 'dict', _([{'kind': 'en', 'text': 'Filter by attribute (optional), value None means the attribute just needs to exist.'}, {'kind': 'zh_cn', 'text': '按属性过滤（可选），值 None 表示该属性存在即可。'}]), default=None, required=False),
        Param('text', 'str', _([{'kind': 'en', 'text': 'Match by element text containing (optional).'}, {'kind': 'zh_cn', 'text': '按元素文本包含匹配（可选）。'}]), default=None, required=False),
        Param('regex', 'bool', _([{'kind': 'en', 'text': 'text whether it matches the regular expression, default False.'}, {'kind': 'zh_cn', 'text': 'text 是否按正则表达式匹配，默认 False。'}]), default=False, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'The first matching Element, returns None if not found.'}, {'kind': 'zh_cn', 'text': '第一个匹配的 Element，找不到返回 None。'}]),
    returns_type='Element | None',
    example=(
        'doc = html.load(files.read("OEBPS/text/ch1.xhtml"))\n'
        'p = doc.find("p.intro")\n'
        'if p is not None:\n'
        '    print(p.text)\n'
        'title = html.find(doc, tag="h1")'),
    keywords=('搜索', '查找', 'find', '选择器', 'CSS', '元素'),
)

def html_find(tree, selector=None, tag=None, cls=None, id=None, attrs=None,
              text=None, regex=False):
    ans = _find_all(tree, selector=selector, tag=tag, cls=cls, id=id,
                    attrs=attrs, text=text, regex=regex, limit=1)
    return ans[0] if ans else None


@function(
    'html.find_all', _([{'kind': 'en', 'text': 'Search All Matching Elements'}, {'kind': 'zh_cn', 'text': '搜索所有匹配元素'}]),
    _([{'kind': 'en', 'text': 'Search all descendant elements that match the condition and return a list.'}, {'kind': 'zh_cn', 'text': '在后代元素中搜索所有匹配条件的元素，返回列表。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Same filter criteria as html.find but returns all matching elements (in document order). limit limits the maximum number returned. The search scope is a descendant of the tree (excluding the tree itself).'}, {'kind': 'zh_cn', 'text': '与 html.find 相同的过滤条件，但返回全部匹配元素（按文档顺序）。limit 可限制最多返回多少个。搜索范围是 tree 的后代（不含 tree 自身）。'}])),
    signature='html.find_all(tree: Node, selector: str = None, tag: str = None, cls: str = None, id: str = None, attrs: dict = None, text: str = None, regex: bool = False, limit: int = None) -> list[Element]',
    params=[
        Param('tree', 'Node', _([{'kind': 'en', 'text': 'Starting tree node (Document or Element).'}, {'kind': 'zh_cn', 'text': '起始树节点（Document 或 Element）。'}])),
        Param('selector', 'str', _([{'kind': 'en', 'text': 'CSS Selector (Optional).'}, {'kind': 'zh_cn', 'text': 'CSS 选择器（可选）。'}]), default=None, required=False),
        Param('tag', 'str', _([{'kind': 'en', 'text': 'Filter by tag name (optional).'}, {'kind': 'zh_cn', 'text': '按标签名过滤（可选）。'}]), default=None, required=False),
        Param('cls', 'str', _([{'kind': 'en', 'text': 'Filter by class (optional).'}, {'kind': 'zh_cn', 'text': '按 class 过滤（可选）。'}]), default=None, required=False),
        Param('id', 'str', _([{'kind': 'en', 'text': 'Filter by id (optional).'}, {'kind': 'zh_cn', 'text': '按 id 过滤（可选）。'}]), default=None, required=False),
        Param('attrs', 'dict', _([{'kind': 'en', 'text': 'Filter by attribute (optional).'}, {'kind': 'zh_cn', 'text': '按属性过滤（可选）。'}]), default=None, required=False),
        Param('text', 'str', _([{'kind': 'en', 'text': 'Match by element text containing (optional).'}, {'kind': 'zh_cn', 'text': '按元素文本包含匹配（可选）。'}]), default=None, required=False),
        Param('regex', 'bool', _([{'kind': 'en', 'text': 'text whether it matches the regular expression, default False.'}, {'kind': 'zh_cn', 'text': 'text 是否按正则表达式匹配，默认 False。'}]), default=False, required=False),
        Param('limit', 'int', _([{'kind': 'en', 'text': 'Maximum number of elements to return (optional).'}, {'kind': 'zh_cn', 'text': '最多返回多少个元素（可选）。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'List of matching elements (in document order).'}, {'kind': 'zh_cn', 'text': '匹配的元素列表（按文档顺序）。'}]),
    returns_type='list[Element]',
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<div><p class="a">-</p><p> two </p></div>")\nfor p in html.find_all(doc, "p"):\n    print(p.text)\nimgs = html.find_all(doc, tag="img", attrs={"src": None})'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<div><p class="a">一</p><p>二</p></div>")\nfor p in html.find_all(doc, "p"):\n    print(p.text)\nimgs = html.find_all(doc, tag="img", attrs={"src": None})'}])),
    keywords=('搜索', '查找', 'find_all', '选择器', '元素', '列表'),
)

def html_find_all(tree, selector=None, tag=None, cls=None, id=None, attrs=None,
                  text=None, regex=False, limit=None):
    return _find_all(tree, selector=selector, tag=tag, cls=cls, id=id,
                     attrs=attrs, text=text, regex=regex, limit=limit)


@function(
    'html.select', _([{'kind': 'en', 'text': 'CSS Selector Query'}, {'kind': 'zh_cn', 'text': 'CSS 选择器查询'}]),
    _([{'kind': 'en', 'text': 'Query descendant elements using a (subset of) CSS selector, returning a list of matching elements.'}, {'kind': 'zh_cn', 'text': '用 CSS 选择器（子集）查询后代元素，返回匹配元素列表。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Supported selector syntax (subset):\n  tag / *              Tag name or any element\n  #id / .class         Match by id or class (can combine: p#id.a.b)\n  [attr] [attr=v]      Attribute exists or equals; also supports ~= ^= $= *= |=\n  space / > / + / ~     Descendant, direct child, adjacent sibling, subsequent sibling\n  comma                 Union ("p, span")\n  :first-child :last-child :only-child :empty :root\n  :nth-child(2n+1) :nth-last-child(...) :nth-of-type(...)\n  :first-of-type :last-of-type :not(selector)\nThe result is a list of elements arranged in document order (does not include the passed-in node itself).'}, {'kind': 'zh_cn', 'text': '支持的选择器语法（子集）：\n  tag / *              标签名或任意元素\n  #id / .class         按 id 或 class 匹配（可组合：p#id.a.b）\n  [attr] [attr=v]      属性存在或相等；还支持 ~= ^= $= *= |=\n  空格 / > / + / ~     后代、直接子、相邻兄弟、后续兄弟\n  逗号                 并集（"p, span"）\n  :first-child :last-child :only-child :empty :root\n  :nth-child(2n+1) :nth-last-child(...) :nth-of-type(...)\n  :first-of-type :last-of-type :not(选择器)\n结果为按文档顺序排列的元素列表（不包含传入节点自身）。'}])),
    signature='html.select(tree: Node, selector: str) -> list[Element]',
    params=[
        Param('tree', 'Node', _([{'kind': 'en', 'text': 'Starting tree node (Document or Element).'}, {'kind': 'zh_cn', 'text': '起始树节点（Document 或 Element）。'}])),
        Param('selector', 'str', _([{'kind': 'en', 'text': 'CSS Selector, e.g., "div.content > p, span.note".'}, {'kind': 'zh_cn', 'text': 'CSS 选择器，例如 "div.content > p, span.note"。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'List of matching elements (in document order).'}, {'kind': 'zh_cn', 'text': '匹配的元素列表（按文档顺序）。'}]),
    returns_type='list[Element]',
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<div id="main"><p class="a">one</p><span>two</span></div>")\nprint([el.tag for el in html.select(doc, "div#main > p.a, span")])\nfor el in html.select(doc, "p:not(.hidden)"):\n    print(el.text)'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<div id="main"><p class="a">一</p><span>二</span></div>")\nprint([el.tag for el in html.select(doc, "div#main > p.a, span")])\nfor el in html.select(doc, "p:not(.hidden)"):\n    print(el.text)'}])),
    keywords=('CSS', '选择器', 'select', '查询', '搜索'),
)

def html_select(tree, selector):
    return _select(tree, selector)


@function(
    'html.select_one', _([{'kind': 'en', 'text': 'CSS Selector Query First'}, {'kind': 'zh_cn', 'text': 'CSS 选择器查询第一个'}]),
    _([{'kind': 'en', 'text': 'Query the first matching descendant element using a (subset of) CSS selector; return None if not found.'}, {'kind': 'zh_cn', 'text': '用 CSS 选择器（子集）查询第一个匹配的后代元素，找不到返回 None。'}]),
    details=_([{'kind': 'en', 'text': 'Syntax is the same as html.select, but only returns the first matching element in document order.'}, {'kind': 'zh_cn', 'text': '语法与 html.select 相同，但只返回按文档顺序的第一个匹配元素。'}]),
    signature='html.select_one(tree: Node, selector: str) -> Element | None',
    params=[
        Param('tree', 'Node', _([{'kind': 'en', 'text': 'Starting tree node (Document or Element).'}, {'kind': 'zh_cn', 'text': '起始树节点（Document 或 Element）。'}])),
        Param('selector', 'str', _([{'kind': 'en', 'text': 'CSS Selector.'}, {'kind': 'zh_cn', 'text': 'CSS 选择器。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'The first matching Element, returns None if not found.'}, {'kind': 'zh_cn', 'text': '第一个匹配的 Element，找不到返回 None。'}]),
    returns_type='Element | None',
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<div><p class="a">-</p><p class="a">2</p></div>")\np = html.select_one(doc, "p.a")\nprint(p.text)  # 1'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<div><p class="a">一</p><p class="a">二</p></div>")\np = html.select_one(doc, "p.a")\nprint(p.text)  # 一'}])),
    keywords=('CSS', '选择器', 'select_one', '第一个'),
)

def html_select_one(tree, selector):
    ans = _select(tree, selector, limit=1)
    return ans[0] if ans else None


@function(
    'html.xpath', _([{'kind': 'en', 'text': 'XPath Subset Query'}, {'kind': 'zh_cn', 'text': 'XPath 子集查询'}]),
    _([{'kind': 'en', 'text': 'Query nodes using a subset XPath expression, returning a list of nodes (or a list of attribute values).'}, {'kind': 'zh_cn', 'text': '用 XPath 子集表达式查询节点，返回节点列表（或属性值列表）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Supported XPath Subset:\n  /html/body/p           Absolute path (starting from the document root)\n  //p                     p elements at any depth\n  //p[@class="note"]      Attribute exists / equals (= != < <= > >=)\n  //a[@href] / //@href    Attribute exists / extract attribute value (returns a list of strings)\n  //p[1] / //p[last()]    Positional predicate, also supports position() < 3\n  //p[text()] / //p[contains(@class, "x")]\n  contains() / starts-with() / not() / text() / comment() / node() / *\n  //div/p | //span        Union\n  Relative expressions p / ./p      Search starting from the passed node\nPaths without / start from the tree; paths with / start from the document root. The result is a node list in document order; attribute extraction (//@href) returns a list of attribute value strings.'}, {'kind': 'zh_cn', 'text': '支持的 XPath 子集：\n  /html/body/p           绝对路径（从文档根开始）\n  //p                     任意深度的 p 元素\n  //p[@class="note"]      属性存在/相等（= != < <= > >=）\n  //a[@href] / //@href    属性存在 / 提取属性值（返回字符串列表）\n  //p[1] / //p[last()]    位置谓词，也支持 position() < 3\n  //p[text()] / //p[contains(@class, "x")]\n  contains() / starts-with() / not() / text() / comment() / node() / *\n  //div/p | //span        并集\n  相对表达式 p / ./p      从传入节点开始查找\n不带 / 的路径从 tree 开始；带 / 的路径从文档根开始。结果为按文档顺序的节点列表；属性提取（//@href）返回的是属性值字符串列表。'}])),
    signature='html.xpath(tree: Node, expr: str) -> list[Node] | list[str]',
    params=[
        Param('tree', 'Node', _([{'kind': 'en', 'text': 'Starting tree node (Document or Element).'}, {'kind': 'zh_cn', 'text': '起始树节点（Document 或 Element）。'}])),
        Param('expr', 'str', _([{'kind': 'en', 'text': 'XPath expression (subset), for example "//p[@class]" or "//@href".'}, {'kind': 'zh_cn', 'text': 'XPath 表达式（子集），例如 "//p[@class]" 或 "//@href"。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'List of matching nodes (or list of attribute value strings).'}, {'kind': 'zh_cn', 'text': '匹配的节点列表（或属性值字符串列表）。'}]),
    returns_type='list[Node] | list[str]',
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<html><body><p class="a">-</p><p>-</p></body></html>")\nfor p in html.xpath(doc, "//p[@class]"):\n    print(p.text)\nlinks = html.xpath(doc, "//a/@href")'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<html><body><p class="a">一</p><p>二</p></body></html>")\nfor p in html.xpath(doc, "//p[@class]"):\n    print(p.text)\nlinks = html.xpath(doc, "//a/@href")'}])),
    keywords=('xpath', '查询', 'xpart', '表达式', '搜索'),
)

def html_xpath(tree, expr):
    return _xpath(tree, expr)


# ---------------------------------------------------------------------------
# 注册函数：属性
# ---------------------------------------------------------------------------

@function(
    'html.get', _([{'kind': 'en', 'text': 'Read property value'}, {'kind': 'zh_cn', 'text': '读取属性值'}]),
    _([{'kind': 'en', 'text': 'Read a certain attribute value of an element (attribute names are case-insensitive); returns default if the attribute does not exist.'}, {'kind': 'zh_cn', 'text': '读取元素的某个属性值（属性名不区分大小写）；属性不存在时返回 default。'}]),
    details=_([{'kind': 'en', 'text': 'Boolean attributes without values (such as disabled) return None. If you only want to check whether the attribute exists, use html.has_attr.'}, {'kind': 'zh_cn', 'text': '没有值的布尔属性（如 disabled）返回 None。只想判断属性是否存在请用 html.has_attr。'}]),
    signature='html.get(node: Element, name: str, default: str = None) -> str | None',
    params=[
        Param('node', 'Element', _([{'kind': 'en', 'text': 'Element node.'}, {'kind': 'zh_cn', 'text': '元素节点。'}])),
        Param('name', 'str', _([{'kind': 'en', 'text': 'Attribute name (case-insensitive).'}, {'kind': 'zh_cn', 'text': '属性名（不区分大小写）。'}])),
        Param('default', 'str', _([{'kind': 'en', 'text': 'Default value returned when attribute does not exist, default None.'}, {'kind': 'zh_cn', 'text': '属性不存在时返回的默认值，默认 None。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Attribute value or default.'}, {'kind': 'zh_cn', 'text': '属性值或 default。'}]),
    returns_type='str | None',
    raises=_([{'kind': 'en', 'text': 'IdeError is raised when the node is not an element node.'}, {'kind': 'zh_cn', 'text': 'node 不是元素节点时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<a href="ch1.xhtml" class="link">Chapter 1</a>")\na = doc.find("a")\nprint(html.get(a, "href"), html.get(a, "title", ""))'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<a href="ch1.xhtml" class="link">第一章</a>")\na = doc.find("a")\nprint(html.get(a, "href"), html.get(a, "title", ""))'}])),
    keywords=('属性', '读取', 'get', 'attr'),
)

def html_get(node, name, default=None):
    return _require_element(node, 'html.get').get(name, default)


@function(
    'html.set', _([{'kind': 'en', 'text': 'Set attribute value'}, {'kind': 'zh_cn', 'text': '设置属性值'}]),
    _([{'kind': 'en', 'text': 'Set the attribute value of the element (create if not existing, overwrite if existing), and return the element.'}, {'kind': 'zh_cn', 'text': '设置元素的属性值（不存在则新建，存在则覆盖），返回该元素。'}]),
    details=_([{'kind': 'en', 'text': 'When value is None, it indicates a boolean attribute with no value (serialized as attribute name only, like disabled). Attribute names are case-insensitive when written: if there is an existing attribute with the same name (case ignored), it will update the original attribute and retain its case.'}, {'kind': 'zh_cn', 'text': 'value 为 None 时表示无值的布尔属性（序列化为只有属性名，如 disabled）。属性名不区分大小写写入：若已有同名（忽略大小写）属性，会更新原属性并保留其大小写。'}]),
    signature='html.set(node: Element, name: str, value: str = None) -> Element',
    params=[
        Param('node', 'Element', _([{'kind': 'en', 'text': 'Element node.'}, {'kind': 'zh_cn', 'text': '元素节点。'}])),
        Param('name', 'str', _([{'kind': 'en', 'text': 'Attribute name.'}, {'kind': 'zh_cn', 'text': '属性名。'}])),
        Param('value', 'str', _([{'kind': 'en', 'text': 'Attribute value; None indicates a boolean attribute (no value).'}, {'kind': 'zh_cn', 'text': '属性值；None 表示布尔属性（无值）。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'This element node (chainable).'}, {'kind': 'zh_cn', 'text': '该元素节点（可链式调用）。'}]),
    returns_type='Element',
    raises=_([{'kind': 'en', 'text': 'IdeError is raised when the node is not an element node.'}, {'kind': 'zh_cn', 'text': 'node 不是元素节点时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<img src="a.png">")\nimg = doc.find("img")\nhtml.set(img, "alt", "Cover")\nprint(html.save(doc))  # <img src="a.png" alt="Cover">'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<img src="a.png">")\nimg = doc.find("img")\nhtml.set(img, "alt", "封面")\nprint(html.save(doc))  # <img src="a.png" alt="封面">'}])),
    keywords=('属性', '设置', '修改', 'set', 'attr'),
)

def html_set(node, name, value=None):
    return _require_element(node, 'html.set').set(name, value)


@function(
    'html.has_attr', _([{'kind': 'en', 'text': 'Check if attribute exists'}, {'kind': 'zh_cn', 'text': '判断属性是否存在'}]),
    _([{'kind': 'en', 'text': 'Check if an element has a certain attribute (attribute name is case-insensitive).'}, {'kind': 'zh_cn', 'text': '判断元素是否拥有某个属性（属性名不区分大小写）。'}]),
    details=_([{'kind': 'en', 'text': 'Unlike html.get(node, name) is not None, boolean attributes (such as disabled) also return True.'}, {'kind': 'zh_cn', 'text': '与 html.get(node, name) is not None 不同，布尔属性（如 disabled）也返回 True。'}]),
    signature='html.has_attr(node: Element, name: str) -> bool',
    params=[
        Param('node', 'Element', _([{'kind': 'en', 'text': 'Element node.'}, {'kind': 'zh_cn', 'text': '元素节点。'}])),
        Param('name', 'str', _([{'kind': 'en', 'text': 'Attribute name.'}, {'kind': 'zh_cn', 'text': '属性名。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'Whether this attribute exists.'}, {'kind': 'zh_cn', 'text': '是否存在该属性。'}]),
    returns_type='bool',
    raises=_([{'kind': 'en', 'text': 'IdeError is raised when the node is not an element node.'}, {'kind': 'zh_cn', 'text': 'node 不是元素节点时抛出 IdeError。'}]),
    example=(
        'doc = html.load("<input disabled>")\n'
        'print(html.has_attr(doc.find("input"), "disabled"))  # True'),
    keywords=('属性', '判断', 'has_attr'),
)

def html_has_attr(node, name):
    return _require_element(node, 'html.has_attr').has_attr(name)


@function(
    'html.remove_attr', _([{'kind': 'en', 'text': 'Delete attribute'}, {'kind': 'zh_cn', 'text': '删除属性'}]),
    _([{'kind': 'en', 'text': 'Delete a certain attribute of an element and return the old value that was deleted (return None if the attribute does not exist).'}, {'kind': 'zh_cn', 'text': '删除元素的某个属性，并返回被删除的旧值（属性不存在返回 None）。'}]),
    details=_([{'kind': 'en', 'text': 'Attribute name is case-insensitive. To delete multiple attributes at once, a list can be passed in.'}, {'kind': 'zh_cn', 'text': '属性名不区分大小写。同时删除多个属性可传入列表。'}]),
    signature='html.remove_attr(node: Element, name: str | list[str]) -> str | None | list',
    params=[
        Param('node', 'Element', _([{'kind': 'en', 'text': 'Element node.'}, {'kind': 'zh_cn', 'text': '元素节点。'}])),
        Param('name', 'str | list[str]', _([{'kind': 'en', 'text': 'Attribute names to delete (can pass a list to delete multiple at once).'}, {'kind': 'zh_cn', 'text': '要删除的属性名（可传列表一次删多个）。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'Returns the old value for a single attribute (returns None if it does not exist); returns a list of old values when a list is provided.'}, {'kind': 'zh_cn', 'text': '单个属性时返回旧值（不存在返回 None）；传列表时返回旧值列表。'}]),
    returns_type='str | None | list',
    raises=_([{'kind': 'en', 'text': 'IdeError is raised when the node is not an element node.'}, {'kind': 'zh_cn', 'text': 'node 不是元素节点时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<p class="a" id="x">Hello</p>")\np = doc.find("p")\nprint(html.remove_attr(p, "class"))  # a\nhtml.remove_attr(p, ["id"])\nprint(html.save(doc))  # <p>Hello</p>'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<p class="a" id="x">你好</p>")\np = doc.find("p")\nprint(html.remove_attr(p, "class"))  # a\nhtml.remove_attr(p, ["id"])\nprint(html.save(doc))  # <p>你好</p>'}])),
    keywords=('属性', '删除', 'remove_attr'),
)

def html_remove_attr(node, name):
    el = _require_element(node, 'html.remove_attr')
    if isinstance(name, (list, tuple)):
        return [el.remove_attr(n) for n in name]
    return el.remove_attr(name)


@function(
    'html.attrs', _([{'kind': 'en', 'text': 'Read all attributes'}, {'kind': 'zh_cn', 'text': '读取全部属性'}]),
    _([{'kind': 'en', 'text': 'Return all attributes of an element as a dictionary (can modify the dictionary directly to sync with the element).'}, {'kind': 'zh_cn', 'text': '以字典形式返回元素的所有属性（可直接修改字典，即会同步到元素）。'}]),
    details=(
        _([{'kind': 'en', 'text': "What is returned is the element's internal attribute dictionary (AttrMap, case-insensitive for queries/changes, original case preserved). If you just want a regular copy, use dict(html.attrs(el))."}, {'kind': 'zh_cn', 'text': '返回的是元素内部的属性字典（AttrMap，查询/修改不区分大小写，保留原始大小写）。\n如果只想看一份普通副本，用 dict(html.attrs(el))。'}])),
    signature='html.attrs(node: Element) -> dict',
    params=[Param('node', 'Element', _([{'kind': 'en', 'text': 'Element node.'}, {'kind': 'zh_cn', 'text': '元素节点。'}]))],
    returns=_([{'kind': 'en', 'text': 'Attribute dictionary (keys are attribute names, values are attribute values or None).'}, {'kind': 'zh_cn', 'text': '属性字典（键为属性名，值为属性值或 None）。'}]),
    returns_type='dict',
    raises=_([{'kind': 'en', 'text': 'IdeError is raised when the node is not an element node.'}, {'kind': 'zh_cn', 'text': 'node 不是元素节点时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<a href="ch1.xhtml" class="link">Chapter One</a>")\na = doc.find("a")\nprint(html.attrs(a))\nhtml.attrs(a)["class"] = "new"  # Direct modification will also take effect'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<a href="ch1.xhtml" class="link">第一章</a>")\na = doc.find("a")\nprint(html.attrs(a))\nhtml.attrs(a)["class"] = "new"  # 直接修改也会生效'}])),
    keywords=('属性', '全部', 'attrs', '字典'),
)

def html_attrs(node):
    return _require_element(node, 'html.attrs').attrs


@function(
    'html.classes', _([{'kind': 'en', 'text': 'Read class list'}, {'kind': 'zh_cn', 'text': '读取 class 列表'}]),
    _([{'kind': 'en', 'text': "Split an element's class attribute by whitespace and return it as a list."}, {'kind': 'zh_cn', 'text': '把元素的 class 属性按空白拆分为列表返回。'}]),
    details=_([{'kind': 'en', 'text': 'Returns an empty list if the element has no class attribute.'}, {'kind': 'zh_cn', 'text': '元素没有 class 属性时返回空列表。'}]),
    signature='html.classes(node: Element) -> list[str]',
    params=[Param('node', 'Element', _([{'kind': 'en', 'text': 'Element node.'}, {'kind': 'zh_cn', 'text': '元素节点。'}]))],
    returns=_([{'kind': 'en', 'text': 'class NameList.'}, {'kind': 'zh_cn', 'text': 'class 名称列表。'}]),
    returns_type='list[str]',
    raises=_([{'kind': 'en', 'text': 'IdeError is raised when the node is not an element node.'}, {'kind': 'zh_cn', 'text': 'node 不是元素节点时抛出 IdeError。'}]),
    example='doc = html.load("<p class="a b">x</p>")\nprint(html.classes(doc.find("p")))  # [\'a\', \'b\']',
    keywords=('class', '类', 'classes'),
)

def html_classes(node):
    return _require_element(node, 'html.classes').classes


@function(
    'html.add_class', _([{'kind': 'en', 'text': 'Add class'}, {'kind': 'zh_cn', 'text': '添加 class'}]),
    _([{'kind': 'en', 'text': 'Add one or more classes to an element (space-separated), existing ones will not be duplicated, returns the element.'}, {'kind': 'zh_cn', 'text': '给元素添加一个或多个 class（空格分隔），已存在的不会重复添加，返回该元素。'}]),
    details=_([{'kind': 'en', 'text': 'If the element originally does not have a class attribute, it will be created automatically.'}, {'kind': 'zh_cn', 'text': '如果元素原本没有 class 属性会自动创建。'}]),
    signature='html.add_class(node: Element, cls: str) -> Element',
    params=[
        Param('node', 'Element', _([{'kind': 'en', 'text': 'Element node.'}, {'kind': 'zh_cn', 'text': '元素节点。'}])),
        Param('cls', 'str', _([{'kind': 'en', 'text': 'The class names to add (multiple names can be separated by spaces).'}, {'kind': 'zh_cn', 'text': '要添加的 class 名称（可用空格分隔多个）。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'This element node.'}, {'kind': 'zh_cn', 'text': '该元素节点。'}]),
    returns_type='Element',
    raises=_([{'kind': 'en', 'text': 'IdeError is raised when the node is not an element node.'}, {'kind': 'zh_cn', 'text': 'node 不是元素节点时抛出 IdeError。'}]),
    example='doc = html.load("<p class="a">x</p>")\np = doc.find("p")\nhtml.add_class(p, "b c")\nprint(html.save(doc))  # <p class="a b c">x</p>',
    keywords=('class', '添加', 'add_class'),
)

def html_add_class(node, cls):
    return _require_element(node, 'html.add_class').add_class(cls)


@function(
    'html.remove_class', _([{'kind': 'en', 'text': 'Remove class'}, {'kind': 'zh_cn', 'text': '移除 class'}]),
    _([{'kind': 'en', 'text': 'Remove one or more classes from an element (space-separated), returning the element.'}, {'kind': 'zh_cn', 'text': '从元素移除一个或多个 class（空格分隔），返回该元素。'}]),
    details=_([{'kind': 'en', 'text': 'After removal, if the class attribute is empty, the class attribute will also be deleted.'}, {'kind': 'zh_cn', 'text': '移除后如果 class 属性为空，会一并删除 class 属性。'}]),
    signature='html.remove_class(node: Element, cls: str) -> Element',
    params=[
        Param('node', 'Element', _([{'kind': 'en', 'text': 'Element node.'}, {'kind': 'zh_cn', 'text': '元素节点。'}])),
        Param('cls', 'str', _([{'kind': 'en', 'text': 'The class names to remove (multiple names can be separated by spaces).'}, {'kind': 'zh_cn', 'text': '要移除的 class 名称（可用空格分隔多个）。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'This element node.'}, {'kind': 'zh_cn', 'text': '该元素节点。'}]),
    returns_type='Element',
    raises=_([{'kind': 'en', 'text': 'IdeError is raised when the node is not an element node.'}, {'kind': 'zh_cn', 'text': 'node 不是元素节点时抛出 IdeError。'}]),
    example='doc = html.load("<p class="a b">x</p>")\nhtml.remove_class(doc.find("p"), "a")\nprint(html.save(doc))  # <p class="b">x</p>',
    keywords=('class', '移除', 'remove_class'),
)

def html_remove_class(node, cls):
    return _require_element(node, 'html.remove_class').remove_class(cls)


# ---------------------------------------------------------------------------
# 注册函数：文本与内容
# ---------------------------------------------------------------------------

@function(
    'html.text', _([{'kind': 'en', 'text': 'Read node text'}, {'kind': 'zh_cn', 'text': '读取节点文本'}]),
    _([{'kind': 'en', 'text': 'Read the string formed by concatenating all text under the node (skipping script/style by default).'}, {'kind': 'zh_cn', 'text': '读取节点下所有文本拼接后的字符串（默认跳过 script/style）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Recursively collect the content of all Text child nodes under a node and concatenate them. The separator is the connector between multiple text fragments (default is an empty string); when strip=True, leading and trailing whitespace is removed; skip_scripts=True (default) skips script/style elements and their text.'}, {'kind': 'zh_cn', 'text': '递归收集节点下所有 Text 子节点的内容并拼接。\nseparator 是多个文本片段之间的连接符（默认空字符串）；strip=True 时去掉首尾空白；skip_scripts=True（默认）时跳过 script/style 元素及其中的文本。'}])),
    signature='html.text(node: Node, separator: str = "", strip: bool = False, skip_scripts: bool = True) -> str',
    params=[
        Param('node', 'Node', _([{'kind': 'en', 'text': 'Node object (Document / Element / Text, etc.).'}, {'kind': 'zh_cn', 'text': '节点对象（Document / Element / Text 等）。'}])),
        Param('separator', 'str', _([{'kind': 'en', 'text': 'Separator between text fragments, default is empty string.'}, {'kind': 'zh_cn', 'text': '文本片段之间的连接符，默认空字符串。'}]), default='', required=False),
        Param('strip', 'bool', _([{'kind': 'en', 'text': 'Whether to trim leading and trailing whitespace, default False.'}, {'kind': 'zh_cn', 'text': '是否去掉首尾空白，默认 False。'}]), default=False, required=False),
        Param('skip_scripts', 'bool', _([{'kind': 'en', 'text': 'Whether to skip script/style elements and their text, default True.'}, {'kind': 'zh_cn', 'text': '是否跳过 script/style 元素及其文本，默认 True。'}]), default=True, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Concatenated text.'}, {'kind': 'zh_cn', 'text': '拼接后的文本。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when node is not a node object.'}, {'kind': 'zh_cn', 'text': 'node 不是节点对象时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<div><p>Hello</p><p><b>World</b></p></div>")\nprint(html.text(doc.body))            # HelloWorld\nprint(html.text(doc.body, " | "))     # Hello | World\nprint(html.text(doc.body, strip=True))'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<div><p>你好</p><p><b>世界</b></p></div>")\nprint(html.text(doc.body))            # 你好世界\nprint(html.text(doc.body, " | "))     # 你好 | 世界\nprint(html.text(doc.body, strip=True))'}])),
    keywords=('文本', '读取', 'text', '纯文本'),
)

def html_text(node, separator='', strip=False, skip_scripts=True):
    _require_node(node, 'html.text')
    return node.get_text(separator=separator, strip=bool(strip),
                         skip_scripts=bool(skip_scripts))


@function(
    'html.set_text', _([{'kind': 'en', 'text': 'Set node text'}, {'kind': 'zh_cn', 'text': '设置节点文本'}]),
    _([{'kind': 'en', 'text': 'Replace all child nodes of a node with plain text (the text will be escaped), and return that node.'}, {'kind': 'zh_cn', 'text': '用纯文本替换节点的全部子节点（文本会被转义），返回该节点。'}]),
    details=(
        _([{'kind': 'en', 'text': 'It will clear all existing child nodes of the node, and then add a text child node; if text is an empty string or None, it only clears the child nodes. When you need to write HTML tags (such as <b>), please use html.set_html.'}, {'kind': 'zh_cn', 'text': '会清空节点原有的所有子节点，然后添加一个文本子节点；text 为空字符串或 None 时只是清空子节点。\n需要写入 HTML 标记（如 <b>）时请用 html.set_html。'}])),
    signature='html.set_text(node: Node, text: str) -> Node',
    params=[
        Param('node', 'Node', _([{'kind': 'en', 'text': 'Node object (Document or Element).'}, {'kind': 'zh_cn', 'text': '节点对象（Document 或 Element）。'}])),
        Param('text', 'str', _([{'kind': 'en', 'text': 'Plain text content to set.'}, {'kind': 'zh_cn', 'text': '要设置的纯文本内容。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'The node itself.'}, {'kind': 'zh_cn', 'text': '该节点本身。'}]),
    returns_type='Node',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when a node does not accept child nodes or the arguments are invalid.'}, {'kind': 'zh_cn', 'text': '节点不接受子节点或参数无效时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<p><em>old</em></p>")\nhtml.set_text(doc.find("p"), "new text & symbols")\nprint(html.save(doc))  # <p>new text & symbols</p>'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<p><em>旧</em></p>")\nhtml.set_text(doc.find("p"), "新文本 & 符号")\nprint(html.save(doc))  # <p>新文本 &amp; 符号</p>'}])),
    keywords=('文本', '设置', 'set_text', '替换'),
)

def html_set_text(node, text):
    _require_node(node, 'html.set_text')
    return node.set_text(text)


@function(
    'html.set_html', _([{'kind': 'en', 'text': "Set node's inner HTML"}, {'kind': 'zh_cn', 'text': '设置节点内部 HTML'}]),
    _([{'kind': 'en', 'text': 'Parse HTML fragment and replace all children of the node with its result, returning the node.'}, {'kind': 'zh_cn', 'text': '解析 HTML 片段并用其结果替换节点的全部子节点，返回该节点。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Similar to html.set_text, but the parameter is HTML markup text (parsed into nodes): for example, "<b>bold </b> normal". Passing an empty string will clear the child nodes.'}, {'kind': 'zh_cn', 'text': '与 html.set_text 类似，但参数是 HTML 标记文本（会被解析成节点）：例如 "<b>粗体</b> 普通"。传入空字符串会清空子节点。'}])),
    signature='html.set_html(node: Node, html_text: str) -> Node',
    params=[
        Param('node', 'Node', _([{'kind': 'en', 'text': 'Node object (Document or Element).'}, {'kind': 'zh_cn', 'text': '节点对象（Document 或 Element）。'}])),
        Param('html_text', 'str', _([{'kind': 'en', 'text': 'New HTML fragment to write internally.'}, {'kind': 'zh_cn', 'text': '要写入内部的新 HTML 片段。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'The node itself.'}, {'kind': 'zh_cn', 'text': '该节点本身。'}]),
    returns_type='Node',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when a node does not accept child nodes or parsing fails.'}, {'kind': 'zh_cn', 'text': '节点不接受子节点或解析失败时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<p>old content</p>")\nhtml.set_html(doc.find("p"), "<b>bold</b> normal")\nprint(html.save(doc))  # <p><b>bold</b> normal</p>'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<p>旧内容</p>")\nhtml.set_html(doc.find("p"), "<b>粗体</b> 普通")\nprint(html.save(doc))  # <p><b>粗体</b> 普通</p>'}])),
    keywords=('html', '设置', 'set_html', '内部', '替换'),
)

def html_set_html(node, html_text):
    _require_node(node, 'html.set_html')
    return node.set_html(html_text)


@function(
    'html.append_html', _([{'kind': 'en', 'text': 'Append HTML fragment'}, {'kind': 'zh_cn', 'text': '追加 HTML 片段'}]),
    _([{'kind': 'en', 'text': "Parse HTML fragment and append to the end of the node's children, returning the list of appended nodes."}, {'kind': 'zh_cn', 'text': '解析 HTML 片段并追加到节点的子节点末尾，返回追加的节点列表。'}]),
    details=_([{'kind': 'en', 'text': 'Unlike html.set_html, it does not clear the original child nodes; only the resolved nodes are appended at the end.'}, {'kind': 'zh_cn', 'text': '与 html.set_html 不同，不会清空原有子节点，只在末尾追加解析出来的节点。'}]),
    signature='html.append_html(node: Node, html_text: str) -> list[Node]',
    params=[
        Param('node', 'Node', _([{'kind': 'en', 'text': 'Node object (Document or Element).'}, {'kind': 'zh_cn', 'text': '节点对象（Document 或 Element）。'}])),
        Param('html_text', 'str', _([{'kind': 'en', 'text': 'HTML fragment to append.'}, {'kind': 'zh_cn', 'text': '要追加的 HTML 片段。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'Appended node list.'}, {'kind': 'zh_cn', 'text': '追加的节点列表。'}]),
    returns_type='list[Node]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when a node does not accept child nodes or parsing fails.'}, {'kind': 'zh_cn', 'text': '节点不接受子节点或解析失败时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<ul><li>First</li></ul>")\nhtml.append_html(doc.find("ul"), "<li>Second</li><li>Third</li>")\nprint(html.save(doc))'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<ul><li>第一</li></ul>")\nhtml.append_html(doc.find("ul"), "<li>第二</li><li>第三</li>")\nprint(html.save(doc))'}])),
    keywords=('追加', 'html', 'append_html', '片段'),
)

def html_append_html(node, html_text):
    _require_node(node, 'html.append_html')
    return node.append_html(html_text)


@function(
    'html.prepend_html', _([{'kind': 'en', 'text': 'Preceding HTML snippet'}, {'kind': 'zh_cn', 'text': '前置 HTML 片段'}]),
    _([{'kind': 'en', 'text': "Parse HTML fragment and insert at the beginning of the node's children, returning the list of inserted nodes."}, {'kind': 'zh_cn', 'text': '解析 HTML 片段并插入到节点的子节点开头，返回插入的节点列表。'}]),
    details=_([{'kind': 'en', 'text': 'Same as html.append_html, but inserted at the very front of the child node, while the original child node remains behind.'}, {'kind': 'zh_cn', 'text': '与 html.append_html 相同，但插入到子节点最前面，原有子节点保持在后。'}]),
    signature='html.prepend_html(node: Node, html_text: str) -> list[Node]',
    params=[
        Param('node', 'Node', _([{'kind': 'en', 'text': 'Node object (Document or Element).'}, {'kind': 'zh_cn', 'text': '节点对象（Document 或 Element）。'}])),
        Param('html_text', 'str', _([{'kind': 'en', 'text': 'The HTML fragment to be inserted.'}, {'kind': 'zh_cn', 'text': '要插入的 HTML 片段。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'List of inserted nodes.'}, {'kind': 'zh_cn', 'text': '插入的节点列表。'}]),
    returns_type='list[Node]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when a node does not accept child nodes or parsing fails.'}, {'kind': 'zh_cn', 'text': '节点不接受子节点或解析失败时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<ul><li> Second </li></ul>")\nhtml.prepend_html(doc.find("ul"), "<li> First </li>")\nprint(html.save(doc))'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<ul><li>第二</li></ul>")\nhtml.prepend_html(doc.find("ul"), "<li>第一</li>")\nprint(html.save(doc))'}])),
    keywords=('前置', 'html', 'prepend_html', '片段'),
)

def html_prepend_html(node, html_text):
    _require_node(node, 'html.prepend_html')
    return node.prepend_html(html_text)


@function(
    'html.inner_html', _([{'kind': 'en', 'text': 'Read inner HTML'}, {'kind': 'zh_cn', 'text': '读取内部 HTML'}]),
    _([{'kind': 'en', 'text': 'Returns the serialized HTML string inside the node (child nodes).'}, {'kind': 'zh_cn', 'text': '返回节点内部（子节点）序列化后的 HTML 字符串。'}]),
    details=_([{'kind': 'en', 'text': "Does not include the node's own start/end tags; to include itself, use html.save(node)."}, {'kind': 'zh_cn', 'text': '不包含节点自身的开始/结束标签；要包含自身请用 html.save(node)。'}]),
    signature='html.inner_html(node: Node) -> str',
    params=[Param('node', 'Node', _([{'kind': 'en', 'text': 'Node object.'}, {'kind': 'zh_cn', 'text': '节点对象。'}]))],
    returns=_([{'kind': 'en', 'text': 'Internal HTML string.'}, {'kind': 'zh_cn', 'text': '内部 HTML 字符串。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when node is not a node object.'}, {'kind': 'zh_cn', 'text': 'node 不是节点对象时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<p>Hello <b>World</b></p>")\nprint(html.inner_html(doc.find("p")))  # Hello <b>World</b>'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<p>你好 <b>世界</b></p>")\nprint(html.inner_html(doc.find("p")))  # 你好 <b>世界</b>'}])),
    keywords=('html', '内部', 'inner_html', '读取'),
)

def html_inner_html(node):
    _require_node(node, 'html.inner_html')
    return node.inner_html


# ---------------------------------------------------------------------------
# 注册函数：增删改
# ---------------------------------------------------------------------------

@function(
    'html.append', _([{'kind': 'en', 'text': 'Append child nodes'}, {'kind': 'zh_cn', 'text': '追加子节点'}]),
    _([{'kind': 'en', 'text': 'Append a node or HTML string to the end of the child nodes of the specified node, and return the appended node.'}, {'kind': 'zh_cn', 'text': '把一个节点或 HTML 字符串追加到指定节点的子节点末尾，返回追加的节点。'}]),
    details=(
        _([{'kind': 'en', 'text': 'child can be a node object (Element / Text / Comment, etc.), an HTML fragment string (which will be parsed into nodes), or a list of nodes; existing child nodes remain unchanged. \nWhen passing a node, if it originally belongs to another parent node, it will be removed from the original parent node before being appended. \nIf you only pass regular text and do not want it to be parsed as HTML, please use html.append_text.'}, {'kind': 'zh_cn', 'text': 'child 可以是节点对象（Element / Text / Comment 等）、HTML 片段字符串（会被解析成节点）或节点列表；原有子节点保持不变。\n传入节点时如果它原本属于其他父节点，会先从原父节点移除再追加。\n只传普通文本而不希望被解析为 HTML 时，请用 html.append_text。'}])),
    signature='html.append(node: Node, child: Node | str | list) -> Node | list[Node]',
    params=[
        Param('node', 'Node', _([{'kind': 'en', 'text': 'Parent node (Document or Element).'}, {'kind': 'zh_cn', 'text': '父节点（Document 或 Element）。'}])),
        Param('child', 'Node | str | list', _([{'kind': 'en', 'text': 'Child nodes, HTML fragment string, or node list to append.'}, {'kind': 'zh_cn', 'text': '要追加的子节点、HTML 片段字符串或节点列表。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'Appended nodes (returns a node list when a list or multiple top-level nodes are passed in).'}, {'kind': 'zh_cn', 'text': '追加后的节点（传入列表或含多个顶层节点时返回节点列表）。'}]),
    returns_type='Node | list[Node]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when a node does not accept child nodes, an unsupported type is passed in, or a circular reference is formed.'}, {'kind': 'zh_cn', 'text': '节点不接受子节点、传入不支持的类型或形成循环引用时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<div><p>First paragraph</p></div>")\ndiv = doc.find("div")\nhtml.append(div, html.create("p", text="Second paragraph"))\nhtml.append(div, "<p>Third paragraph</p>")\nprint(html.save(doc))'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<div><p>第一段</p></div>")\ndiv = doc.find("div")\nhtml.append(div, html.create("p", text="第二段"))\nhtml.append(div, "<p>第三段</p>")\nprint(html.save(doc))'}])),
    keywords=('追加', '添加', 'append', '子节点', '插入'),
)

def html_append(node, child):
    _require_node(node, 'html.append')
    if isinstance(child, (list, tuple)):
        ans = []
        for c in child:
            ans.extend(_append_one(node, c))
        return ans
    ans = _append_one(node, child)
    return ans[0] if len(ans) == 1 else ans


def _append_one(node, child):
    """把单个 child（字符串按 HTML 片段解析）追加到 node，返回追加的节点列表。"""
    if isinstance(child, str):
        nodes = _parse_fragment(child)
        for n in nodes:
            node.append(n)
        return nodes
    return [node.append(child)]


@function(
    'html.append_text', _([{'kind': 'en', 'text': 'Append plain text'}, {'kind': 'zh_cn', 'text': '追加纯文本'}]),
    _([{'kind': 'en', 'text': 'Append a plain text string as a text node to the end of the specified node, and return the newly added text node.'}, {'kind': 'zh_cn', 'text': '把一个纯文本字符串追加为文本节点到指定节点末尾，返回新增的文本节点。'}]),
    details=_([{'kind': 'en', 'text': 'Unlike html.append, strings are not parsed as HTML; special characters are escaped.'}, {'kind': 'zh_cn', 'text': '与 html.append 不同，字符串不会被当作 HTML 解析，特殊字符会被转义。'}]),
    signature='html.append_text(node: Node, text: str) -> Text',
    params=[
        Param('node', 'Node', _([{'kind': 'en', 'text': 'Parent node (Document or Element).'}, {'kind': 'zh_cn', 'text': '父节点（Document 或 Element）。'}])),
        Param('text', 'str', _([{'kind': 'en', 'text': 'Plain text to append.'}, {'kind': 'zh_cn', 'text': '要追加的纯文本。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'Added Text node.'}, {'kind': 'zh_cn', 'text': '新增的 Text 节点。'}]),
    returns_type='Text',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when a node does not accept child nodes.'}, {'kind': 'zh_cn', 'text': '节点不接受子节点时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<p>Hello</p>")\nhtml.append_text(doc.find("p"), " & <World>")\nprint(html.save(doc))  # <p>Hello & <World></p>'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<p>你好</p>")\nhtml.append_text(doc.find("p"), " & <世界>")\nprint(html.save(doc))  # <p>你好 &amp; &lt;世界&gt;</p>'}])),
    keywords=('追加', '文本', 'append_text', '纯文本'),
)

def html_append_text(node, text):
    _require_node(node, 'html.append_text')
    return node.append(Text('' if text is None else str(text)))


@function(
    'html.prepend', _([{'kind': 'en', 'text': 'Preceding child node'}, {'kind': 'zh_cn', 'text': '前置子节点'}]),
    _([{'kind': 'en', 'text': 'Insert a node or HTML string at the beginning of the child nodes of a specified node, and return the inserted node.'}, {'kind': 'zh_cn', 'text': '把一个节点或 HTML 字符串插入到指定节点的子节点开头，返回插入的节点。'}]),
    details=_([{'kind': 'en', 'text': 'Same as html.append, but inserted at the very front; The original child node remains at the back.'}, {'kind': 'zh_cn', 'text': '与 html.append 相同，但插入到最前面；原有子节点保持在后。'}]),
    signature='html.prepend(node: Node, child: Node | str | list) -> Node | list[Node]',
    params=[
        Param('node', 'Node', _([{'kind': 'en', 'text': 'Parent node (Document or Element).'}, {'kind': 'zh_cn', 'text': '父节点（Document 或 Element）。'}])),
        Param('child', 'Node | str | list', _([{'kind': 'en', 'text': 'The child nodes, HTML fragment string, or node list to be inserted.'}, {'kind': 'zh_cn', 'text': '要插入的子节点、HTML 片段字符串或节点列表。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'Inserted Node (returns a list of nodes when passing a list or multiple top-level nodes).'}, {'kind': 'zh_cn', 'text': '插入后的节点（传入列表或含多个顶层节点时返回节点列表）。'}]),
    returns_type='Node | list[Node]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when a node does not accept child nodes, an unsupported type is passed in, or a circular reference is formed.'}, {'kind': 'zh_cn', 'text': '节点不接受子节点、传入不支持的类型或形成循环引用时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<ul><li>Second item</li></ul>")\nhtml.prepend(doc.find("ul"), "<li>First item</li>")\nprint(html.save(doc))'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<ul><li>第二项</li></ul>")\nhtml.prepend(doc.find("ul"), "<li>第一项</li>")\nprint(html.save(doc))'}])),
    keywords=('前置', '插入', 'prepend', '子节点'),
)

def html_prepend(node, child):
    _require_node(node, 'html.prepend')
    if isinstance(child, (list, tuple)):
        ans = []
        for c in reversed(list(child)):
            ans.insert(0, html_prepend(node, c))
        return ans
    if isinstance(child, str):
        nodes = _parse_fragment(child)
        for n in reversed(nodes):
            node.prepend(n)
        return nodes
    return node.prepend(child)


@function(
    'html.insert', _([{'kind': 'en', 'text': 'Insert child node by position'}, {'kind': 'zh_cn', 'text': '按位置插入子节点'}]),
    _([{'kind': 'en', 'text': 'Insert a node or HTML string at a specified child index of a node, and return the inserted node.'}, {'kind': 'zh_cn', 'text': '在指定节点的子节点索引位置插入一个节点或 HTML 字符串，返回插入的节点。'}]),
    details=(
        _([{'kind': 'en', 'text': 'The index rules are consistent with Python lists (starting from 0, negative indices count from the end, and if out of range, insert at the end). \nNote: index refers to the position among all child nodes (including text nodes and blank text); if you only want to locate between elements, you can first use html.children(node, tag) to get the element child nodes and then calculate.'}, {'kind': 'zh_cn', 'text': 'index 规则与 Python 列表一致（0 开始，负索引从末尾数，超出范围时插到末尾）。\n注意：index 指的是所有子节点（包括文本节点和空白文本）中的位置；如果只想在元素之间定位，可先用 html.children(node, tag) 取得元素子节点再计算。'}])),
    signature='html.insert(node: Node, index: int, child: Node | str) -> Node | list[Node]',
    params=[
        Param('node', 'Node', _([{'kind': 'en', 'text': 'Parent node (Document or Element).'}, {'kind': 'zh_cn', 'text': '父节点（Document 或 Element）。'}])),
        Param('index', 'int', _([{'kind': 'en', 'text': 'Insert Position Index (starting from 0, negative index counts from the end).'}, {'kind': 'zh_cn', 'text': '插入位置索引（0 开始，负索引从末尾数）。'}])),
        Param('child', 'Node | str', _([{'kind': 'en', 'text': 'The child nodes or HTML fragment string to be inserted.'}, {'kind': 'zh_cn', 'text': '要插入的子节点或 HTML 片段字符串。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'Inserted Node (returns a list of nodes if the HTML fragment contains multiple top-level nodes).'}, {'kind': 'zh_cn', 'text': '插入后的节点（HTML 片段含多个顶层节点时返回节点列表）。'}]),
    returns_type='Node | list[Node]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when a node does not accept child nodes, the index is invalid, or a circular reference is formed.'}, {'kind': 'zh_cn', 'text': '节点不接受子节点、index 无效或形成循环引用时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<ul><li>-</li><li>3</li></ul>")\nul = doc.find("ul")\nhtml.insert(ul, 1, "<li>2</li>")\nprint(html.save(doc))'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<ul><li>一</li><li>三</li></ul>")\nul = doc.find("ul")\nhtml.insert(ul, 1, "<li>二</li>")\nprint(html.save(doc))'}])),
    keywords=('插入', 'insert', '子节点', '位置'),
)

def html_insert(node, index, child):
    _require_node(node, 'html.insert')
    try:
        idx = int(index)
    except Exception:
        raise IdeError(_([{'kind': 'en', 'text': 'html.insert The index must be an integer'}, {'kind': 'zh_cn', 'text': 'html.insert 的 index 必须是整数'}]))
    if isinstance(child, str):
        nodes = _parse_fragment(child)
        if not nodes:
            return []
        for offset, n in enumerate(nodes):
            node.insert(idx + offset, n)
        return nodes
    return node.insert(idx, child)


@function(
    'html.remove', _([{'kind': 'en', 'text': 'Delete node'}, {'kind': 'zh_cn', 'text': '删除节点'}]),
    _([{'kind': 'en', 'text': 'Delete a node: if child is not passed, remove the node itself from the tree; if child is passed, remove that child node from the node.'}, {'kind': 'zh_cn', 'text': '删除一个节点：不传 child 时把 node 自身从树中移除；传入 child 时从 node 中移除该子节点。'}]),
    details=(
        _([{'kind': 'en', 'text': "Two usages:\n  html.remove(node)         Remove the node itself from its parent (the node's descendants are also removed)\n  html.remove(parent, child) Remove only the child from the parent's list of children\nThe removed node will be returned and can be inserted elsewhere."}, {'kind': 'zh_cn', 'text': '两种用法：\n  html.remove(node)         把 node 自身从它的父节点中删除（node 的子孙也一起被删除）\n  html.remove(parent, child) 只从 parent 的子节点列表里移除 child\n被移除的节点会被返回，可再插入到其他地方。'}])),
    signature='html.remove(node: Node, child: Node = None) -> Node',
    params=[
        Param('node', 'Node', _([{'kind': 'en', 'text': 'Node object (or parent node).'}, {'kind': 'zh_cn', 'text': '节点对象（或父节点）。'}])),
        Param('child', 'Node', _([{'kind': 'en', 'text': 'The child nodes to remove (optional); if omitted, removes the node itself.'}, {'kind': 'zh_cn', 'text': '要移除的子节点（可选）；省略时移除 node 自身。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'Removed nodes.'}, {'kind': 'zh_cn', 'text': '被移除的节点。'}]),
    returns_type='Node',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if child is not a child node of node.'}, {'kind': 'zh_cn', 'text': 'child 不是 node 的子节点时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<div><p>-</p><p>2</p></div>")\nps = doc.find_all("p")\nhtml.remove(ps[1])              # Delete the second paragraph itself\nhtml.remove(doc.find("div"), ps[0])  # Or delete the first paragraph from the parent node\nprint(html.save(doc))           # <div></div>'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<div><p>一</p><p>二</p></div>")\nps = doc.find_all("p")\nhtml.remove(ps[1])              # 删除第二段自身\nhtml.remove(doc.find("div"), ps[0])  # 或从父节点中删除第一段\nprint(html.save(doc))           # <div></div>'}])),
    keywords=('删除', '移除', 'remove', '节点'),
)

def html_remove(node, child=None):
    _require_node(node, 'html.remove')
    return node.remove(child)


@function(
    'html.replace', _([{'kind': 'en', 'text': 'Replace nodes.'}, {'kind': 'zh_cn', 'text': '替换节点'}]),
    _([{'kind': 'en', 'text': 'Replace the specified node with a new node or HTML fragment, and return the new node (or list of nodes).'}, {'kind': 'zh_cn', 'text': '用新节点或 HTML 片段替换掉指定节点，返回新节点（或节点列表）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'new can be a node object, an HTML fragment string, or a list containing multiple nodes. The original node will be removed from the tree, and the new node will take its place.'}, {'kind': 'zh_cn', 'text': 'new 可以是节点对象、HTML 片段字符串，或包含多个节点的列表。\n原节点会被从树中移除，新节点占据它原来的位置。'}])),
    signature='html.replace(node: Node, new: Node | str | list) -> Node | list[Node]',
    params=[
        Param('node', 'Node', _([{'kind': 'en', 'text': 'Node to be replaced.'}, {'kind': 'zh_cn', 'text': '要被替换的节点。'}])),
        Param('new', 'Node | str | list', _([{'kind': 'en', 'text': 'New node, HTML fragment string, or node list.'}, {'kind': 'zh_cn', 'text': '新的节点、HTML 片段字符串或节点列表。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'Replaced nodes (returns a list of nodes if the new content contains multiple nodes).'}, {'kind': 'zh_cn', 'text': '替换后的节点（新内容为多个节点时返回节点列表）。'}]),
    returns_type='Node | list[Node]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the node has no parent or forms a circular reference.'}, {'kind': 'zh_cn', 'text': '节点没有父节点或形成循环引用时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<div><p>Old paragraph</p></div>")\np = doc.find("p")\nhtml.replace(p, html.create("p", text="New paragraph"))\nhtml.replace(doc.find("p"), "<div>Whole block replacement</div>")\nprint(html.save(doc))'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<div><p>旧段落</p></div>")\np = doc.find("p")\nhtml.replace(p, html.create("p", text="新段落"))\nhtml.replace(doc.find("p"), "<div>整块替换</div>")\nprint(html.save(doc))'}])),
    keywords=('替换', 'replace', '节点'),
)

def html_replace(node, new):
    _require_node(node, 'html.replace')
    if not isinstance(new, (list, tuple)) and not isinstance(new, str):
        return node.replace_with(new)
    # 字符串按 HTML 片段解析，列表逐项转换，再统一展开为节点列表
    items = list(new) if isinstance(new, (list, tuple)) else [new]
    nodes = []
    for item in items:
        if isinstance(item, str):
            nodes.extend(_parse_fragment(item))
        else:
            nodes.append(_coerce_node(item))
    if not nodes:
        return []
    if len(nodes) == 1:
        return node.replace_with(nodes[0])
    parent = node.parent
    if parent is None:
        raise IdeError(_([{'kind': 'en', 'text': 'Node has no parent and cannot be replaced (the document root node cannot be replaced).'}, {'kind': 'zh_cn', 'text': '节点没有父节点，无法替换（文档根节点不能替换）'}]))
    idx = parent.children.index(node)
    for n in nodes:
        if n is node or n is parent:
            raise IdeError(_([{'kind': 'en', 'text': 'It cannot be replaced by the node itself or its parent node'}, {'kind': 'zh_cn', 'text': '不能用节点自身或它的父节点来替换它'}]))
        node._check_cycle(n)
        n._detach(n)
    # 重新定位（_detach 可能修改了父节点的 children）
    idx = parent.children.index(node)
    parent.children[idx:idx + 1] = nodes
    for n in nodes:
        n.parent = parent
    node.parent = None
    return nodes

@function(
    'html.wrap', _([{'kind': 'en', 'text': 'Wrapper element'}, {'kind': 'zh_cn', 'text': '包裹元素'}]),
    _([{'kind': 'en', 'text': 'Wrap the specified node with a newly created element (the node becomes a child of the new element), returning the newly created wrapper element.'}, {'kind': 'zh_cn', 'text': '用一个新建的元素包裹指定节点（节点成为新元素的子节点），返回新建的包裹元素。'}]),
    details=(
        _([{'kind': 'en', 'text': 'For example, wrap <p> into <div class="box">, or wrap several sibling nodes into the same container. \nTag is the tag name of the new element, and attrs is the dictionary of attributes for the new element (optional).'}, {'kind': 'zh_cn', 'text': '例如把 <p> 包进 <div class="box">，或者把若干兄弟节点包进同一个容器。\ntag 为新元素的标签名，attrs 为新元素的属性字典（可选）。'}])),
    signature='html.wrap(node: Node, tag: str, attrs: dict = None) -> Element',
    params=[
        Param('node', 'Node', _([{'kind': 'en', 'text': 'The node to be wrapped.'}, {'kind': 'zh_cn', 'text': '要被包裹的节点。'}])),
        Param('tag', 'str', _([{'kind': 'en', 'text': 'Tag name of the wrapper element.'}, {'kind': 'zh_cn', 'text': '包裹元素的标签名。'}])),
        Param('attrs', 'dict', _([{'kind': 'en', 'text': 'Attribute dictionary of the wrapper element (optional).'}, {'kind': 'zh_cn', 'text': '包裹元素的属性字典（可选）。'}]), default=None, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'New wrapper element.'}, {'kind': 'zh_cn', 'text': '新建的包裹元素。'}]),
    returns_type='Element',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the node has no parent or the tag is empty.'}, {'kind': 'zh_cn', 'text': '节点没有父节点或标签为空时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<p>Hello</p>")\np = doc.find("p")\nhtml.wrap(p, "div", {"class": "box"})\nprint(html.save(doc))  # <div class="box"><p>Hello</p></div>'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<p>你好</p>")\np = doc.find("p")\nhtml.wrap(p, "div", {"class": "box"})\nprint(html.save(doc))  # <div class="box"><p>你好</p></div>'}])),
    keywords=('包裹', 'wrap', '容器', '外层'),
)

def html_wrap(node, tag, attrs=None):
    _require_node(node, 'html.wrap')
    if tag is None or not str(tag).strip():
        raise IdeError(_([{'kind': 'en', 'text': 'html.wrap A non-empty tag name is required'}, {'kind': 'zh_cn', 'text': 'html.wrap 需要非空的标签名'}]))
    return node.wrap(str(tag).strip(), attrs)


@function(
    'html.unwrap', _([{'kind': 'en', 'text': 'Expand element'}, {'kind': 'zh_cn', 'text': '展开元素'}]),
    _([{'kind': 'en', 'text': 'Remove the specified element itself and lift its child nodes to its former position, returning that element.'}, {'kind': 'zh_cn', 'text': '移除指定元素自身，把它的子节点提升到它原来的位置，返回该元素。'}]),
    details=_([{'kind': 'en', 'text': 'Opposite to html.wrap: remove the excess wrap layer but keep its contents.'}, {'kind': 'zh_cn', 'text': '与 html.wrap 相反：去掉多余的包裹层，但保留其中的内容。'}]),
    signature='html.unwrap(node: Node) -> Node',
    params=[Param('node', 'Node', _([{'kind': 'en', 'text': 'Nodes to expand.'}, {'kind': 'zh_cn', 'text': '要展开的节点。'}]))],
    returns=_([{'kind': 'en', 'text': 'Expanded (detached from the tree) nodes.'}, {'kind': 'zh_cn', 'text': '被展开后的（已脱离树的）节点。'}]),
    returns_type='Node',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the node has no parent.'}, {'kind': 'zh_cn', 'text': '节点没有父节点时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<div><span><b>Bold</b>Normal</span></div>")\nhtml.unwrap(doc.find("span"))\nprint(html.save(doc))  # <div><b>Bold</b>Normal</div>'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<div><span><b>粗体</b>普通</span></div>")\nhtml.unwrap(doc.find("span"))\nprint(html.save(doc))  # <div><b>粗体</b>普通</div>'}])),
    keywords=('展开', 'unwrap', '去除包裹'),
)

def html_unwrap(node):
    _require_node(node, 'html.unwrap')
    return node.unwrap()


@function(
    'html.clear', _([{'kind': 'en', 'text': 'Clear child nodes'}, {'kind': 'zh_cn', 'text': '清空子节点'}]),
    _([{'kind': 'en', 'text': 'Remove all child nodes of a node and return that node.'}, {'kind': 'zh_cn', 'text': '移除节点的全部子节点并返回该节点。'}]),
    details=_([{'kind': 'en', 'text': 'Only clear child nodes, do not delete the node itself, and do not delete attributes.'}, {'kind': 'zh_cn', 'text': '只清空子节点，不删除节点自身，也不删除属性。'}]),
    signature='html.clear(node: Node) -> Node',
    params=[Param('node', 'Node', _([{'kind': 'en', 'text': 'The node to be emptied.'}, {'kind': 'zh_cn', 'text': '要清空的节点。'}]))],
    returns=_([{'kind': 'en', 'text': 'The node itself.'}, {'kind': 'zh_cn', 'text': '该节点本身。'}]),
    returns_type='Node',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when node is not a node object.'}, {'kind': 'zh_cn', 'text': 'node 不是节点对象时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<div><p>-</p><p>-</p></div>")\nhtml.clear(doc.find("div"))\nprint(html.save(doc))  # <div></div>'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<div><p>一</p><p>二</p></div>")\nhtml.clear(doc.find("div"))\nprint(html.save(doc))  # <div></div>'}])),
    keywords=('清空', 'clear', '子节点'),
)

def html_clear(node):
    _require_node(node, 'html.clear')
    return node.clear()


@function(
    'html.clone', _([{'kind': 'en', 'text': 'Deep copy node'}, {'kind': 'zh_cn', 'text': '深拷贝节点'}]),
    _([{'kind': 'en', 'text': 'Deep copy a node and all its child nodes, returning a new independent node tree (parent is None).'}, {'kind': 'zh_cn', 'text': '深拷贝一个节点及其全部子节点，返回一个新的独立节点树（parent 为 None）。'}]),
    details=_([{'kind': 'en', 'text': 'The copied new node is independent of the original node and can be modified before inserting elsewhere.'}, {'kind': 'zh_cn', 'text': '拷贝后的新节点与原节点互不影响，可修改后插入到别的位置。'}]),
    signature='html.clone(node: Node) -> Node',
    params=[Param('node', 'Node', _([{'kind': 'en', 'text': 'The node to be copied.'}, {'kind': 'zh_cn', 'text': '要拷贝的节点。'}]))],
    returns=_([{'kind': 'en', 'text': 'New node copy.'}, {'kind': 'zh_cn', 'text': '新的节点副本。'}]),
    returns_type='Node',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when node is not a node object.'}, {'kind': 'zh_cn', 'text': 'node 不是节点对象时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<div><p class="a">original text</p></div>")\np = doc.find("p")\ncopy = html.clone(p)\nhtml.set_text(copy, "copy")\ndoc.find("div").append(copy)\nprint(html.save(doc))'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<div><p class="a">原文</p></div>")\np = doc.find("p")\ncopy = html.clone(p)\nhtml.set_text(copy, "副本")\ndoc.find("div").append(copy)\nprint(html.save(doc))'}])),
    keywords=('拷贝', '复制', 'clone', '深拷贝'),
)

def html_clone(node):
    _require_node(node, 'html.clone')
    return node.clone()


@function(
    'html.to_dict', _([{'kind': 'en', 'text': 'Convert tree to dictionary'}, {'kind': 'zh_cn', 'text': '树转字典'}]),
    _([{'kind': 'en', 'text': 'Convert the node tree into a nested plain dictionary (for viewing, debugging, or storing in variables).'}, {'kind': 'zh_cn', 'text': '把节点树转换成嵌套的普通字典（便于查看、调试或存入变量）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Each node is a dictionary: {"kind": type, "tag": tag (element), "attrs": attribute dictionary (element), "data": content (text/comment, etc.), "children": [child node dictionaries...]}. This result is an ordinary dictionary, and modifying it will not affect the original tree.'}, {'kind': 'zh_cn', 'text': '每个节点是一个字典：{"kind": 类型, "tag": 标签（元素）, "attrs": 属性字典（元素）, "data": 内容（文本/注释等）, "children": [子节点字典...]}。\n这个结果是普通字典，修改它不会反过来影响原来的树。'}])),
    signature='html.to_dict(node: Node) -> dict',
    params=[Param('node', 'Node', _([{'kind': 'en', 'text': 'Node object.'}, {'kind': 'zh_cn', 'text': '节点对象。'}]))],
    returns=_([{'kind': 'en', 'text': 'Nested dictionary.'}, {'kind': 'zh_cn', 'text': '嵌套字典。'}]),
    returns_type='dict',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when node is not a node object.'}, {'kind': 'zh_cn', 'text': 'node 不是节点对象时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<div class="a"><p>Hello</p></div>")\nd = html.to_dict(doc)\nprint(d["children"][0]["tag"])  # div'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<div class="a"><p>你好</p></div>")\nd = html.to_dict(doc)\nprint(d["children"][0]["tag"])  # div'}])),
    keywords=('字典', 'to_dict', '调试', '查看'),
)

def html_to_dict(node):
    _require_node(node, 'html.to_dict')
    return node.to_dict()


@function(
    'html.descendants', _([{'kind': 'en', 'text': 'Read all descendant nodes'}, {'kind': 'zh_cn', 'text': '读取所有后代节点'}]),
    _([{'kind': 'en', 'text': 'Returns the list of all descendant nodes of the node (in document order, excluding the node itself).'}, {'kind': 'zh_cn', 'text': '返回节点的全部后代节点列表（按文档顺序，不包含节点自身）。'}]),
    details=_([{'kind': 'en', 'text': 'Includes all types of descendant nodes such as elements, text, and comments. If you only want elements, use html.elements.'}, {'kind': 'zh_cn', 'text': '包含元素、文本、注释等所有类型的后代节点。只想要元素请用 html.elements。'}]),
    signature='html.descendants(node: Node) -> list[Node]',
    params=[Param('node', 'Node', _([{'kind': 'en', 'text': 'Starting node.'}, {'kind': 'zh_cn', 'text': '起始节点。'}]))],
    returns=_([{'kind': 'en', 'text': 'List of descendant nodes.'}, {'kind': 'zh_cn', 'text': '后代节点列表。'}]),
    returns_type='list[Node]',
    raises=_([{'kind': 'en', 'text': 'Throw IdeError when node is not a node object.'}, {'kind': 'zh_cn', 'text': 'node 不是节点对象时抛出 IdeError。'}]),
    example=(
        _([{'kind': 'en', 'text': 'doc = html.load("<div><p>-</p><span>2</span></div>")\nprint([n.kind for n in html.descendants(doc.root)])'}, {'kind': 'zh_cn', 'text': 'doc = html.load("<div><p>一</p><span>二</span></div>")\nprint([n.kind for n in html.descendants(doc.root)])'}])),
    keywords=('后代', 'descendants', '遍历'),
)

def html_descendants(node):
    _require_node(node, 'html.descendants')
    return node.descendants()
