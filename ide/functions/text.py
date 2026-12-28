#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
纯文本与 HTML 处理工具（命名空间 ``text``）。

这些函数不依赖书籍状态（不需要打开书籍），纯粹对字符串做文本处理：
统计中文字数、HTML 转义/反转义、去除 HTML 标签、提取纯文本、按行过滤等。
"""

from __future__ import absolute_import, division, print_function, unicode_literals

import html as _html
import re as _re

from ..registry import Param, function, register_group

register_group(
    'text', '文本与 HTML 工具',
    '与书籍无关的文本处理工具：统计字数、HTML 转义/反转义、去除标签、提取正文、查找与替换。')

_TAG_RE = _re.compile(r'<[^>]+>', _re.S)
_SCRIPT_STYLE_RE = _re.compile(r'<(script|style)\b[^>]*>.*?</\1\s*>', _re.S | _re.I)
_WS_RE = _re.compile(r'\s+')
_CJK_RE = _re.compile(r'[\u4e00-\u9fff\u3400-\u4dbf]')


@function(
    'text.count', '统计文本长度与字数',
    '统计一段文本的总字符数、中文字符数、非空白字符数与行数。',
    details=(
        '返回字典：\n'
        '  chars      总字符数（含换行与空格）\n'
        '  non_space  非空白字符数\n'
        '  cjk        中文字符（汉字）个数\n'
        '  lines      行数\n'
        '  chinese_chars  与 cjk 相同（兼容别名）'),
    signature='text.count(s: str) -> dict',
    params=[Param('s', 'str', '要统计的文本。')],
    returns='统计结果字典。',
    returns_type='dict',
    example='print(text.count("你好，世界！"))',
    keywords=('统计', '字数', 'count', '长度'),
)

def text_count(s):
    s = str(s)
    cjk = len(_CJK_RE.findall(s))
    return {
        'chars': len(s),
        'non_space': len(_WS_RE.sub('', s)),
        'cjk': cjk,
        'chinese_chars': cjk,
        'lines': len(s.splitlines()) if s else 0,
    }


@function(
    'text.count_cjk', '统计中文字数',
    '统计一段文本中中文字符（汉字）的个数。',
    details='使用正则匹配常用汉字（\\u4e00-\\u9fff）与扩展 A 区汉字（\\u3400-\\u4dbf）并计数；统计前会把参数转成 str。',
    signature='text.count_cjk(s: str) -> int',
    params=[Param('s', 'str', '要统计的文本。')],
    returns='汉字个数。',
    returns_type='int',
    example='print(text.count_cjk("你好，世界！"), "个汉字")',
    keywords=('中文', '字数', 'cjk'),
)

def text_count_cjk(s):
    return len(_CJK_RE.findall(str(s)))


@function(
    'text.escape', 'HTML 转义',
    '把文本中的 & < > " 等字符转义为 HTML 实体。',
    details='调用 html.escape 进行转义；quote=True（默认）同时把双引号和单引号转义为 &quot; / &#x27;。',
    signature='text.escape(s: str, quote: bool = True) -> str',
    params=[
        Param('s', 'str', '要转义的文本。'),
        Param('quote', 'bool', '是否同时转义引号，默认 True。', default=True, required=False),
    ],
    returns='转义后的文本。',
    returns_type='str',
    example='print(text.escape("a < b & c"))',
    keywords=('转义', 'escape', 'html'),
)

def text_escape(s, quote=True):
    return _html.escape(str(s), quote=bool(quote))


@function(
    'text.unescape', 'HTML 反转义',
    '把 HTML 实体（如 &amp; &lt; &#20013;）还原为普通字符。',
    details='调用 html.unescape，支持命名实体、十进制和十六进制数字实体。',
    signature='text.unescape(s: str) -> str',
    params=[Param('s', 'str', '包含 HTML 实体的文本。')],
    returns='反转义后的文本。',
    returns_type='str',
    example='print(text.unescape("&lt;p&gt;你好&lt;/p&gt;"))',
    keywords=('反转义', 'unescape', 'html'),
)

def text_unescape(s):
    return _html.unescape(str(s))


@function(
    'text.strip_tags', '去除 HTML 标签',
    '删除文本中的所有 HTML 标签，只保留文本内容。',
    details=(
        '先移除 <script> 与 <style> 块（连同其内容），再删除所有标签，'
        '最后把多余空白压缩为单个空格。适合从 HTML 片段中提取纯文本。'),
    signature='text.strip_tags(s: str, keep_whitespace: bool = False) -> str',
    params=[
        Param('s', 'str', '包含 HTML 的文本。'),
        Param('keep_whitespace', 'bool', '为 True 时保留原有空白，默认压缩空白。', default=False, required=False),
    ],
    returns='纯文本。',
    returns_type='str',
    example='print(text.strip_tags("<p>你好 <b>世界</b></p>"))',
    keywords=('去标签', 'strip', '纯文本', 'html'),
)

def text_strip_tags(s, keep_whitespace=False):
    s = str(s)
    s = _SCRIPT_STYLE_RE.sub('', s)
    s = _TAG_RE.sub('', s)
    s = _html.unescape(s)
    if not keep_whitespace:
        s = _WS_RE.sub(' ', s).strip()
    return s


@function(
    'text.strip_scripts', '去除 script/style 块',
    '删除 HTML 中的 <script> 和 <style> 块（连同其内容）。',
    details='使用不区分大小写的正则移除 <script> 与 <style> 标签及其内部内容，其他 HTML 文本保持原样。',
    signature='text.strip_scripts(s: str) -> str',
    params=[Param('s', 'str', 'HTML 文本。')],
    returns='删除后的文本。',
    returns_type='str',
    example='print(text.strip_scripts("<style>p{}</style><p>你好</p>"))',
    keywords=('script', 'style', '去除'),
)

def text_strip_scripts(s):
    return _SCRIPT_STYLE_RE.sub('', str(s))


@function(
    'text.replace', '替换文本',
    '在文本中把 old 全部替换为 new（可选是否区分大小写、是否支持正则）。',
    details='regex=False 时使用 str.replace（不支持正则）；regex=True 时使用 re.sub 并把 old 当作正则。count=0 表示替换全部。',
    signature='text.replace(s: str, old: str, new: str, regex: bool = False, count: int = 0) -> str',
    params=[
        Param('s', 'str', '原始文本。'),
        Param('old', 'str', '要查找的内容（或正则表达式）。'),
        Param('new', 'str', '替换为的内容。'),
        Param('regex', 'bool', '是否把 old 当作正则表达式，默认 False。', default=False, required=False),
        Param('count', 'int', '最多替换次数，0 表示全部替换。', default=0, required=False),
    ],
    returns='替换后的文本。',
    returns_type='str',
    example='print(text.replace("a b a", "a", "A"))',
    keywords=('替换', 'replace'),
)

def text_replace(s, old, new, regex=False, count=0):
    s = str(s)
    if regex:
        return _re.sub(str(old), str(new), s, count=int(count))
    return s.replace(str(old), str(new), int(count) if count else -1)


@function(
    'text.find_all', '查找所有匹配',
    '返回文本中某个模式的所有匹配（支持正则），并可选择是否区分大小写。',
    details='使用 re.finditer 逐个返回匹配位置；regex=True 时 pattern 按正则解析，否则按普通文本转义；ignore_case 控制是否忽略大小写。',
    signature='text.find_all(s: str, pattern: str, regex: bool = False, ignore_case: bool = True) -> list[dict]',
    params=[
        Param('s', 'str', '原始文本。'),
        Param('pattern', 'str', '要查找的内容（或正则表达式）。'),
        Param('regex', 'bool', '是否把 pattern 当作正则表达式，默认 False。', default=False, required=False),
        Param('ignore_case', 'bool', '是否忽略大小写，默认 True。', default=True, required=False),
    ],
    returns='列表，每项为 {"text": 匹配文本, "start": 起始偏移, "end": 结束偏移}。',
    returns_type='list[dict]',
    example='for m in text.find_all("abc ABC", "abc"):\n    print(m["start"], m["text"])',
    keywords=('查找', '匹配', 'find_all', '搜索'),
)

def text_find_all(s, pattern, regex=False, ignore_case=True):
    flags = _re.I if ignore_case else 0
    pat = str(pattern) if regex else _re.escape(str(pattern))
    return [{'text': m.group(0), 'start': m.start(), 'end': m.end()}
            for m in _re.finditer(pat, str(s), flags)]


@function(
    'text.lines', '按行过滤',
    '按行筛选文本：可以按关键词过滤，也可以按行号范围截取。',
    details=(
        '返回列表或字符串（视 as_string 而定）。'
        'keyword 为关键词（包含匹配，不区分大小写）；start/end 为行号范围（从 1 开始，'
        'end 为 None 表示到文件末尾）。两者可以同时使用。'),
    signature='text.lines(s: str, keyword: str = None, start: int = None, end: int = None, as_string: bool = True) -> list[str] | str',
    params=[
        Param('s', 'str', '原始文本。'),
        Param('keyword', 'str', '可选的关键词过滤（包含匹配）。', default=None, required=False),
        Param('start', 'int', '起始行号（从 1 开始）。', default=None, required=False),
        Param('end', 'int', '结束行号（含）。', default=None, required=False),
        Param('as_string', 'bool', 'True 返回拼接后的字符串，False 返回列表。', default=True, required=False),
    ],
    returns='过滤后的文本（或行列表）。',
    returns_type='list[str] | str',
    example='print(text.lines("a\\nb\\nc", keyword="b"))',
    keywords=('行', '过滤', 'lines', '筛选'),
)

def text_lines(s, keyword=None, start=None, end=None, as_string=True):
    lines = str(s).splitlines()
    if start is not None:
        lines = lines[int(start) - 1:]
    if end is not None:
        lines = lines[:int(end) - (int(start) if start is not None else 1) + 1]
    if keyword:
        kw = str(keyword).lower()
        lines = [ln for ln in lines if kw in ln.lower()]
    return '\n'.join(lines) if as_string else lines


@function(
    'text.normalize_space', '压缩空白',
    '把文本中连续的空白（空格、制表符、换行）压缩为单个空格，并去掉首尾空白。',
    details='使用正则 \\s+ 把连续的空白字符替换为一个空格，并去除首尾空白。',
    signature='text.normalize_space(s: str) -> str',
    params=[Param('s', 'str', '原始文本。')],
    returns='压缩后的文本。',
    returns_type='str',
    example='print(repr(text.normalize_space("  a   b\\nc ")))',
    keywords=('空白', '压缩', 'normalize'),
)

def text_normalize_space(s):
    return _WS_RE.sub(' ', str(s)).strip()


@function(
    'text.extract_cjk', '提取中文字符',
    '提取文本中所有的汉字（去除标点、数字、英文等）。',
    details='用与 text.count_cjk 相同的汉字正则提取所有汉字并拼接成字符串，去掉标点、数字、英文与空白。',
    signature='text.extract_cjk(s: str) -> str',
    params=[Param('s', 'str', '原始文本。')],
    returns='只包含汉字的字符串。',
    returns_type='str',
    example='print(text.extract_cjk("你好，World！"))',
    keywords=('中文', '提取', 'cjk'),
)

def text_extract_cjk(s):
    return ''.join(_CJK_RE.findall(str(s)))
