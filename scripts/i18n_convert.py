#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
国际化转换程序：把源文件中所有含中文（面向用户）的字符串字面量替换为
``_([{'kind': 'en', 'text': '...'}, {'kind': 'zh_cn', 'text': '...'}])``。

- Python 源文件：基于 AST 精确定位字符串常量，倒序替换；跳过 docstring 与
  ``samples.py`` 中示例脚本代码。自动在文件顶部插入 ``from .i18n import _``
  （或按层级 ``..i18n`` / ``.ide.i18n``）。
- 前端 JS（ui/ide.js）：用状态机扫描字符串字面量，替换为 JS 的 ``_(...)`` 调用。
- 前端 HTML（ui/index.html）：提取静态文本与 title/placeholder 属性，注入
  ``data-i18n*`` 属性，并生成 ``ui/i18n.js`` 中的文本表。

文本的英文译文来自微软 Bing 翻译接口（见 i18n_translate.py），带本地缓存，
不手工翻译。

用法::

    python3 scripts/i18n_convert.py           # 执行转换（需要网络）
    python3 scripts/i18n_convert.py --dry-run # 只统计不写文件
"""
from __future__ import absolute_import, division, print_function, unicode_literals

import ast
import bisect
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN_DIR = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from i18n_translate import Translator, _CJK_RE  # noqa: E402

CACHE_PATH = os.path.join(HERE, '.i18n_cache.json')

# 需要处理的 Python 源文件（相对插件根）
PY_FILES = [
    '__init__.py', 'main.py',
    'ide/bridge.py', 'ide/catalog.py', 'ide/inspector.py', 'ide/qt_compat.py',
    'ide/registry.py', 'ide/runner.py', 'ide/runtime.py', 'ide/samples.py',
    'ide/scripts.py', 'ide/selector.py', 'ide/userscripts.py', 'ide/window.py',
    'ide/functions/app.py', 'ide/functions/book.py', 'ide/functions/check.py',
    'ide/functions/dialog.py', 'ide/functions/editor.py', 'ide/functions/files.py',
    'ide/functions/html.py', 'ide/functions/inspect.py', 'ide/functions/native.py',
    'ide/functions/polish.py', 'ide/functions/preview.py', 'ide/functions/text.py',
    'ide/functions/toc.py', 'ide/functions/ui.py',
]

# 明确不翻译的逻辑字符串（用户输入解析等）
SKIP_VALUES = {'是', '真', '简体中文'}

# HTML 中不需要翻译（注释等）不用管：只处理文本节点与属性


def _import_line_for(rel_path):
    if rel_path in ('__init__.py', 'main.py'):
        return 'from .ide.i18n import _'
    if rel_path.startswith('ide/functions/'):
        return 'from ..i18n import _'
    return 'from .i18n import _'


def _byte_lines(src_bytes):
    lines = src_bytes.splitlines(keepends=True)
    starts = [0]
    for l in lines:
        starts.append(starts[-1] + len(l))
    return starts


def _span_for(node, starts):
    s = starts[node.lineno - 1] + node.col_offset
    e = starts[node.end_lineno - 1] + node.end_col_offset
    return s, e


def collect_python_targets(rel_path, src):
    """返回待替换的 [(start_byte, end_byte, text), ...]（字节偏移）。"""
    src_bytes = src.encode('utf-8')
    starts = _byte_lines(src_bytes)
    tree = ast.parse(src)
    skip_ids = set()

    # 1) docstring
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef,
                          ast.AsyncFunctionDef)):
            body = getattr(n, 'body', None)
            if body and isinstance(body[0], ast.Expr) and \
                    isinstance(body[0].value, ast.Constant) and \
                    isinstance(body[0].value.value, str):
                skip_ids.add(id(body[0].value))

    # 2) @function / register_group / Param 的 keywords 参数不翻译
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            for kw in n.keywords or ():
                if kw.arg == 'keywords':
                    for sub in ast.walk(kw.value):
                        if isinstance(sub, ast.Constant):
                            skip_ids.add(id(sub))

    # 3) samples.py 中的示例代码（字典值 code）不翻译
    if rel_path.endswith('samples.py'):
        for n in ast.walk(tree):
            if isinstance(n, ast.Dict):
                for k, v in zip(n.keys, n.values):
                    if isinstance(k, ast.Constant) and k.value == 'code':
                        for sub in ast.walk(v):
                            if isinstance(sub, ast.Constant):
                                skip_ids.add(id(sub))

    # 4) 已在 _(...) 调用中的字符串（已国际化）不再重复包装（幂等）
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) \
                and n.func.id == '_':
            for sub in ast.walk(n):
                if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                    skip_ids.add(id(sub))

    targets = []
    for n in ast.walk(tree):
        if not (isinstance(n, ast.Constant) and isinstance(n.value, str)):
            continue
        if id(n) in skip_ids:
            continue
        val = n.value
        if not _CJK_RE.search(val):
            continue
        if val in SKIP_VALUES:
            continue
        # 排除仅作为 re.compile 正则的字符串（不含中文的正则不会有，保险）
        s, e = _span_for(n, starts)
        targets.append((s, e, val))
    # 去重排序（同一个字符常量不会重叠）
    targets.sort()
    return targets


def build_py_replacement(text, en, indent=''):
    zh_repr = repr(text)
    en_repr = repr(en)
    return ("_([{'kind': 'en', 'text': %s}, {'kind': 'zh_cn', 'text': %s}])"
            % (en_repr, zh_repr))


def apply_python(rel_path, src, translations, dry_run=False):
    targets = collect_python_targets(rel_path, src)
    if not targets:
        return src, 0
    src_bytes = src.encode('utf-8')
    # 倒序替换
    out = src_bytes
    for s, e, text in reversed(targets):
        en = translations.get(text, text)
        repl = build_py_replacement(text, en).encode('utf-8')
        out = out[:s] + repl + out[e:]
    result = out.decode('utf-8')
    # 插入 import（若使用了 _() 且尚未导入）
    if 'import _' not in result and 'from .i18n import' not in result \
            and 'from ..i18n import' not in result \
            and 'from .ide.i18n import' not in result:
        line = _import_line_for(rel_path)
        lines = result.splitlines(keepends=True)
        insert_at = 0
        for idx, l in enumerate(lines):
            if l.startswith('from __future__'):
                insert_at = idx + 1
            elif l.startswith('import ') or l.startswith('from '):
                break
        lines.insert(insert_at, line + '\n')
        result = ''.join(lines)
    return result, len(targets)


# ---------------------------------------------------------------------------
# JS 字符串扫描（状态机）
# ---------------------------------------------------------------------------

_REGEX_PREV = set('=(,:[!&|?{};+-*%<>~^')


def iter_js_strings(src):
    """产出 (start, end, value, quote) 表示 JS 字符串字面量的位置与值。"""
    i = 0
    n = len(src)
    prev_significant = ''
    while i < n:
        ch = src[i]
        # 注释
        if ch == '/' and i + 1 < n and src[i + 1] == '/':
            j = src.find('\n', i)
            i = n if j < 0 else j + 1
            continue
        if ch == '/' and i + 1 < n and src[i + 1] == '*':
            j = src.find('*/', i + 2)
            i = n if j < 0 else j + 2
            continue
        # 字符串
        if ch in ('"', "'"):
            quote = ch
            j = i + 1
            buf = []
            while j < n:
                c = src[j]
                if c == '\\' and j + 1 < n:
                    buf.append(src[j:j + 2])
                    j += 2
                    continue
                if c == quote:
                    break
                if c == '\n':
                    break
                buf.append(c)
                j += 1
            raw = ''.join(buf)
            # 解码为 Python 字符串
            try:
                value = ast.literal_eval(quote + raw + quote)
            except Exception:
                value = raw
            yield (i, j + 1, value, quote)
            i = j + 1
            prev_significant = quote
            continue
        # 正则字面量（粗略判断）
        if ch == '/' and (prev_significant == '' or prev_significant in _REGEX_PREV):
            j = i + 1
            in_class = False
            ok = False
            while j < n:
                c = src[j]
                if c == '\\':
                    j += 2
                    continue
                if c == '[':
                    in_class = True
                elif c == ']':
                    in_class = False
                elif c == '/' and not in_class:
                    ok = True
                    break
                elif c == '\n':
                    break
                j += 1
            if ok:
                j += 1
                while j < n and src[j].isalpha():
                    j += 1
                i = j
                prev_significant = '/'
                continue
        if not ch.isspace():
            prev_significant = ch
        i += 1


def build_js_replacement(text, en):
    en_js = json.dumps(en, ensure_ascii=False)
    zh_js = json.dumps(text, ensure_ascii=False)
    return ("_([{kind: 'en', text: %s}, {kind: 'zh_cn', text: %s}])"
            % (en_js, zh_js))


def _js_comment_mask(src):
    """返回与 src 等长的字符串，注释字符替换为空格（保持索引不变）。"""
    out = list(src)
    i = 0
    n = len(src)
    while i < n:
        ch = src[i]
        if ch == '/' and i + 1 < n and src[i + 1] == '/':
            j = src.find('\n', i)
            j = n if j < 0 else j
            for k in range(i, j):
                out[k] = ' '
            i = j
            continue
        if ch == '/' and i + 1 < n and src[i + 1] == '*':
            j = src.find('*/', i + 2)
            j = n if j < 0 else j + 2
            for k in range(i, j):
                out[k] = ' '
            i = j
            continue
        if ch in ('"', "'"):
            quote = ch
            j = i + 1
            while j < n:
                if src[j] == '\\':
                    j += 2
                    continue
                if src[j] == quote:
                    j += 1
                    break
                if src[j] == '\n':
                    break
                j += 1
            i = j
            continue
        i += 1
    return ''.join(out)


def _js_i18n_ranges(src):
    """返回所有 _(...) 调用覆盖的字符区间 [(start, end), ...]。"""
    mask = _js_comment_mask(src)
    str_ranges = [(s, e) for (s, e, _v, _q) in iter_js_strings(src)]
    starts = [r[0] for r in str_ranges]

    def str_end(pos):
        k = bisect.bisect_right(starts, pos) - 1
        if k >= 0 and str_ranges[k][0] <= pos < str_ranges[k][1]:
            return str_ranges[k][1]
        return None

    ranges = []
    for m in re.finditer(r'(?<![\w$])_\(', mask):
        start = m.start()
        j = m.end() - 1
        depth = 0
        while j < len(mask):
            se = str_end(j)
            if se is not None:
                j = se
                continue
            c = mask[j]
            if c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0:
                    ranges.append((start, j + 1))
                    break
            j += 1
    return ranges


def collect_js_targets(src):
    ranges = _js_i18n_ranges(src)
    targets = []
    for (s, e, value, quote) in iter_js_strings(src):
        if not isinstance(value, str) or not _CJK_RE.search(value):
            continue
        if value in SKIP_VALUES:
            continue   # 语言显示名等逻辑常量不翻译
        if any(rs <= s < re_ for rs, re_ in ranges):
            continue   # 已在 _() 中的字符串，跳过（幂等）
        targets.append((s, e, value))
    return targets


def apply_js(src, translations):
    targets = collect_js_targets(src)
    if not targets:
        return src, 0
    out = src
    for s, e, value in reversed(targets):
        en = translations.get(value, value)
        out = out[:s] + build_js_replacement(value, en) + out[e:]
    return out, len(targets)


# ---------------------------------------------------------------------------
# HTML 静态文本
# ---------------------------------------------------------------------------

_ATTR_RE = re.compile(r'([A-Za-z_:][-A-Za-z0-9_:.]*)\s*=\s*"([^"]*)"')

HTML_ATTRS = ('title', 'placeholder')

# 这些元素的文本由 JS 在运行时动态设置，不能加 data-i18n（否则切换语言会被覆盖）
HTML_SKIP_IDS = set(['script-name', 'st-conn', 'st-book', 'ip-sub', 'btn-lang'])
HTML_SKIP_CLASSES = set(['pick-text'])


def _html_tag_skipped(tag):
    if not tag:
        return False
    m = re.search(r'\bid="([^"]+)"', tag)
    if m and m.group(1) in HTML_SKIP_IDS:
        return True
    m = re.search(r'\bclass="([^"]+)"', tag)
    if m and any(c in HTML_SKIP_CLASSES for c in m.group(1).split()):
        return True
    return False


def collect_html_targets(html):
    """收集 HTML 中需要国际化的文本：[(kind, key, original)]。
    kind: 'text'（元素文本）或 'attr'（属性）。
    已带 data-i18n* 的节点复用原有 key（重复运行幂等）。"""
    entries = []
    existing = set(re.findall(r'data-i18n(?:-[a-zA-Z]+)?="([^"]+)"', html))
    used = set(existing)

    def next_key(prefix):
        i = 0
        while True:
            k = '%s%d' % (prefix, i)
            if k not in used:
                used.add(k)
                return k
            i += 1

    # 文本节点：简单按标签切分（index.html 结构简单，无嵌套脚本内中文）
    parts = re.split(r'(<[^>]+>)', html)
    at_i = 0
    for idx, part in enumerate(parts):
        if part.startswith('<'):
            continue
        if not _CJK_RE.search(part):
            continue
        text = part.strip()
        if not text:
            continue
        # 找前方最近的开标签
        j = idx - 1
        while j >= 0 and parts[j].startswith('</'):
            j -= 2
        tag = parts[j] if j >= 0 and parts[j].startswith('<') else ''
        if _html_tag_skipped(tag):
            continue
        m = re.search(r'\bdata-i18n="([^"]+)"', tag)
        key = m.group(1) if m else next_key('tx')
        entries.append(('text', key, text, idx, part))

    # 属性：给含中文的 title/placeholder 标签加 data-i18n-attr
    attr_entries = []
    at_i = 0
    for m in re.finditer(r'<([a-zA-Z0-9]+)([^>]*)>', html):
        tag_attrs = m.group(2)
        if _html_tag_skipped(m.group(0)):
            continue
        for am in _ATTR_RE.finditer(tag_attrs):
            name, value = am.group(1), am.group(2)
            if name in HTML_ATTRS and _CJK_RE.search(value):
                km = re.search(r'data-i18n-%s="([^"]+)"' % name, tag_attrs)
                key = km.group(1) if km else next_key('at')
                attr_entries.append((name, key, value, m.start(), m.end()))
    return entries, attr_entries


def apply_html(html, text_targets, attr_targets):
    """在 HTML 中注入 data-i18n / data-i18n-title / data-i18n-placeholder。"""
    out = html
    # 先处理属性元素：在标签字符串内加入 data-i18n-<attr>="key"
    # 按位置倒序替换
    for (name, key, value, start, end) in reversed(attr_targets):
        tag = out[start:end]
        if ('data-i18n-%s=' % name) in tag:
            continue
        insert = ' data-i18n-%s="%s"' % (name, key)
        # 在标签末尾（> 前）插入
        if tag.endswith('/>'):
            new_tag = tag[:-2] + insert + '/>'
        else:
            new_tag = tag[:-1] + insert + '>'
        out = out[:start] + new_tag + out[end:]

    # 文本节点：需要给包含该文本的父元素加 data-i18n="key"
    # 做法：对每个 target 文本，找到其在 out 中的位置；用占位包裹不行（会破坏文本）。
    # 改为：把文本替换为 <span data-i18n="key">原文</span> 以满足大部分情况？
    # 某些父元素是 <option> / <button> 内直接文本，直接添加属性更好。
    # 采用「给父标签添加属性」：
    # 重新按 tag 切分，记录每个文本 block 前一个开标签的位置
    parts = re.split(r'(<[^>]+>)', out)
    # 收集每个文本块对应的开标签索引
    inserts = []  # (pos_in_tag, key) 在开标签的 '>' 前加 data-i18n
    for idx, part in enumerate(parts):
        if idx % 2 == 0 and part.strip():
            if _CJK_RE.search(part):
                # 找到前方最近的开标签
                j = idx - 1
                while j >= 0 and parts[j].startswith('</'):
                    j -= 2
                if j >= 0 and parts[j].startswith('<'):
                    tag = parts[j]
                    pos = sum(len(parts[k]) for k in range(j))
                    # 计算该文本对应的 key：通过值匹配 text_targets
                    text = part.strip()
                    key = None
                    for (kind, k, orig, _i, _raw) in text_targets:
                        if orig == text:
                            key = k
                            break
                    if key and 'data-i18n=' not in tag and tag.endswith('>'):
                        inserts.append((pos, tag, key))
    # 倒序修改
    for pos, tag, key in sorted(inserts, key=lambda x: -x[0]):
        new_tag = tag[:-1] + ' data-i18n="%s">' % key
        out = out[:pos] + new_tag + out[pos + len(tag):]
    return out


def build_i18n_js(text_table, attr_table):
    """生成 ui/i18n.js：全局 _() 函数、静态文本表与 applyStaticI18n()。"""
    lines = []
    lines.append('/* BookEdit IDE 前端国际化：全局 _() 与静态文本表（由 scripts/i18n_convert.py 生成） */')
    lines.append('(function (global) {')
    lines.append("  'use strict';")
    lines.append("  var DEFAULT_LANG = 'zh_cn';")
    lines.append("  var lang = DEFAULT_LANG;")
    lines.append('')
    lines.append('  /* _()：输入 [{kind, text}, ...]，返回当前语言对应的文本 */')
    lines.append('  function _(items) {')
    lines.append('    var fallback = \'\';')
    lines.append('    var hasFallback = false;')
    lines.append('    if (!items) return \'\';')
    lines.append('    for (var i = 0; i < items.length; i++) {')
    lines.append('      var item = items[i];')
    lines.append('      if (!item || typeof item.text !== \'string\') continue;')
    lines.append('      var kind = item.kind;')
    lines.append('      if (typeof kind === \'string\') {')
    lines.append('        kind = kind.replace(\'-\', \'_\').toLowerCase();')
    lines.append('        if (kind.indexOf(\'zh\') === 0) kind = \'zh_cn\';')
    lines.append('        else if (kind.indexOf(\'en\') === 0) kind = \'en\';')
    lines.append('      }')
    lines.append('      if (!hasFallback) { fallback = item.text; hasFallback = true; }')
    lines.append('      if (kind === lang) return item.text;')
    lines.append('    }')
    lines.append('    return fallback;')
    lines.append('  }')
    lines.append('')
    lines.append('  function currentLanguage() { return lang; }')
    lines.append('  function setUiLanguage(next) {')
    lines.append('    var v = String(next || \'\').toLowerCase();')
    lines.append('    if (v.indexOf(\'zh\') === 0) lang = \'zh_cn\';')
    lines.append('    else if (v.indexOf(\'en\') === 0) lang = \'en\';')
    lines.append('    else lang = DEFAULT_LANG;')
    lines.append('    return lang;')
    lines.append('  }')
    lines.append('')
    lines.append('  /* 静态文本表：key -> [{kind, text}, ...] */')
    lines.append('  var HTML_TEXTS = {')
    table = dict(text_table)
    table.update(attr_table)
    keys = sorted(table.keys())
    for k in keys:
        items = table[k]
        parts = []
        for lang_code, text in items:
            parts.append('{kind: %s, text: %s}' % (json.dumps(lang_code), json.dumps(text, ensure_ascii=False)))
        lines.append('    %s: [%s],' % (json.dumps(k), ', '.join(parts)))
    lines.append('  };')
    lines.append('')
    lines.append('  /* 应用静态文本到 DOM：data-i18n（textContent）、data-i18n-title、data-i18n-placeholder */')
    lines.append('  function applyStaticI18n(root) {')
    lines.append('    var scope = root || document;')
    lines.append('    var nodes = scope.querySelectorAll(\'[data-i18n]\');')
    lines.append('    for (var i = 0; i < nodes.length; i++) {')
    lines.append('      var key = nodes[i].getAttribute(\'data-i18n\');')
    lines.append('      if (HTML_TEXTS[key]) nodes[i].textContent = _(HTML_TEXTS[key]);')
    lines.append('    }')
    lines.append('    for (var a = 0; a < 2; a++) {')
    lines.append('      var attr = a === 0 ? \'title\' : \'placeholder\';')
    lines.append('      var sel = \'[data-i18n-\' + attr + \']\';')
    lines.append('      var list = scope.querySelectorAll(sel);')
    lines.append('      for (var j = 0; j < list.length; j++) {')
    lines.append('        var k2 = list[j].getAttribute(\'data-i18n-\' + attr);')
    lines.append('        if (HTML_TEXTS[k2]) list[j].setAttribute(attr, _(HTML_TEXTS[k2]));')
    lines.append('      }')
    lines.append('    }')
    lines.append('  }')
    lines.append('')
    lines.append('  global._ = _;')
    lines.append('  global.__ideI18n = {')
    lines.append('    currentLanguage: currentLanguage,')
    lines.append('    setUiLanguage: setUiLanguage,')
    lines.append('    applyStaticI18n: applyStaticI18n,')
    lines.append('    texts: HTML_TEXTS')
    lines.append('  };')
    lines.append('})(window);')
    lines.append('')
    return '\n'.join(lines)


def main():
    dry_run = '--dry-run' in sys.argv
    tr = Translator(cache_path=CACHE_PATH)
    lang_order = ('zh_cn', 'en')

    # ---- 1. 收集所有 Python 目标 ----
    py_sources = {}
    all_texts = set()
    for rel in PY_FILES:
        p = os.path.join(PLUGIN_DIR, rel)
        if not os.path.exists(p):
            continue
        src = io.open(p, encoding='utf-8').read()
        py_sources[rel] = src
        for (_s, _e, text) in collect_python_targets(rel, src):
            all_texts.add(text)

    # ---- 2. JS / HTML 目标 ----
    js_path = os.path.join(PLUGIN_DIR, 'ui', 'ide.js')
    js_src = io.open(js_path, encoding='utf-8').read()
    js_targets = collect_js_targets(js_src)
    for (_s, _e, value) in js_targets:
        all_texts.add(value)

    html_path = os.path.join(PLUGIN_DIR, 'ui', 'index.html')
    html_src = io.open(html_path, encoding='utf-8').read()
    text_targets, attr_targets = collect_html_targets(html_src)
    for (_kind, _key, orig, _i, _raw) in text_targets:
        all_texts.add(orig)
    for (_name, _key, value, _s, _e) in attr_targets:
        all_texts.add(value)

    print('unique source strings: %d' % len(all_texts))
    if dry_run:
        print('dry-run: no files written')
        return

    # ---- 3. 机器翻译 ----
    print('translating via (cached) Bing API ...')
    translations = tr.translate_many(sorted(all_texts),
                                     progress=lambda m: print(' ', m, flush=True))
    tr.save_cache()
    missing = [t for t in all_texts if not translations.get(t) or translations.get(t) == t]
    if missing:
        print('WARNING: %d strings untranslated (kept original)' % len(missing))
    print('translated: %d unique (calls=%d, cache_hits=%d)' % (len(all_texts), tr.calls, tr.cache_hits))

    # ---- 4. 写回 Python ----
    total_py = 0
    for rel, src in py_sources.items():
        out, count = apply_python(rel, src, translations)
        if count:
            total_py += count
            p = os.path.join(PLUGIN_DIR, rel)
            with io.open(p, 'w', encoding='utf-8') as f:
                f.write(out)
            print('  py %2d  %s' % (count, rel))
    print('python replacements:', total_py)

    # ---- 5. 写回 JS(ide.js) ----
    # JS 的 _() 由 i18n.js 提供（全局），需在 index.html 中先于 ide.js 加载
    new_js, n_js = apply_js(js_src, translations)
    with io.open(js_path, 'w', encoding='utf-8') as f:
        f.write(new_js)
    print('js replacements:', n_js)

    # ---- 6. 生成 i18n.js 并更新 index.html ----
    html_text_table = {}
    for (_kind, key, orig, _idx, _raw) in text_targets:
        en = translations.get(orig, orig)
        html_text_table[key] = [('en', en), ('zh_cn', orig)]
    for (_name, key, value, _s, _e) in attr_targets:
        en = translations.get(value, value)
        html_text_table[key] = [('en', en), ('zh_cn', value)]

    i18n_js_path = os.path.join(PLUGIN_DIR, 'ui', 'i18n.js')
    with io.open(i18n_js_path, 'w', encoding='utf-8') as f:
        f.write(build_i18n_js(html_text_table, {}))
    print('wrote ui/i18n.js entries: %d' % len(html_text_table))

    new_html = apply_html(html_src, text_targets, attr_targets)
    if '<script src="i18n.js"></script>' not in new_html:
        new_html = new_html.replace('<script src="qwebchannel.js"></script>',
                                    '<script src="i18n.js"></script>\n<script src="qwebchannel.js"></script>')
    with io.open(html_path, 'w', encoding='utf-8') as f:
        f.write(new_html)
    print('html updated')


if __name__ == '__main__':
    main()
