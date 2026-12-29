#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
界面国际化（i18n）。

所有面向用户的文本不再直接写死，而是通过 :func:`_`（全局翻译函数）按当前界面
语言选择对应文本。``_`` 接收一个字典列表，每项包含 ``kind``（语言代码，目前支持
``zh_cn`` 与 ``en``）和 ``text``（该语言的文本）::

    _([
        {'kind': 'en', 'text': 'Run script'},
        {'kind': 'zh_cn', 'text': '运行脚本'},
    ])

返回当前语言对应的 ``str``；找不到对应语言时回退到列表第一项的文本。
当前语言保存在 calibre 配置目录下的 ``plugins/bookedit_ide/settings.json`` 中。

对于在模块导入阶段就求值、但需要在切换语言后更新的文本（例如 ``@function``
装饰器里的函数标题与文档），``_`` 返回 :class:`LocalizedText`（``str`` 的子类，
记录原始字典列表）；读取时用 :func:`retranslate` 按当前语言重新解析。
"""

from __future__ import absolute_import, division, print_function, unicode_literals

import io
import json
import os

DEFAULT_LANGUAGE = 'zh_cn'

#: 支持的语言代码（顺序即语言列表中的显示顺序）
LANGUAGES = ('zh_cn', 'en')

#: 语言在界面上的显示名称
LANGUAGE_NAMES = {
    'zh_cn': '简体中文',
    'en': 'English',
}

_current = DEFAULT_LANGUAGE
_loaded = False


class LocalizedText(str):
    """带原始语言字典列表的字符串（``str`` 子类）。"""

    def __new__(cls, items):
        entries = _normalize_items(items)
        obj = str.__new__(cls, _pick(entries, current_language()))
        obj._i18n_items = entries
        return obj

    def __str__(self):
        """总是返回当前界面语言对应的文本。"""
        entries = getattr(self, '_i18n_items', None)
        if entries:
            return _pick(entries, current_language())
        return str.__str__(self)

    def __mod__(self, other):
        """格式化：按每种语言分别格式化后保留可重译能力。"""
        entries = getattr(self, '_i18n_items', None)
        if not entries:
            return str.__mod__(self, other)
        items = []
        for kind, text in entries:
            try:
                items.append({'kind': kind, 'text': text % _localize_arg(other, kind)})
            except Exception:
                items.append({'kind': kind, 'text': text})
        return LocalizedText(items)

    def __format__(self, spec):
        return format(self.__str__(), spec)

    def strip(self, *args):
        """去掉首尾空白，并保留各语言的翻译原文以便切换语言后重译。"""
        entries = getattr(self, '_i18n_items', None)
        if not entries:
            return str(self).strip(*args)
        items = [{'kind': k, 'text': t.strip(*args)} for k, t in entries]
        return LocalizedText(items)

    def __add__(self, other):
        """拼接另一个被翻译的文本：按语言分别拼接，保留可重译能力。"""
        entries = getattr(self, '_i18n_items', None)
        other_entries = getattr(other, '_i18n_items', None)
        if entries and other_entries:
            d1 = dict(entries)
            d2 = dict(other_entries)
            kinds = []
            for k, _t in list(entries) + list(other_entries):
                if k not in kinds:
                    kinds.append(k)
            items = [{'kind': k, 'text': d1.get(k, '') + d2.get(k, '')}
                     for k in kinds]
            return LocalizedText(items)
        if entries and isinstance(other, str):
            items = [{'kind': k, 'text': t + other} for k, t in entries]
            return LocalizedText(items)
        return str.__add__(self, other)

    def __radd__(self, other):
        entries = getattr(self, '_i18n_items', None)
        if entries and isinstance(other, str):
            items = [{'kind': k, 'text': other + t} for k, t in entries]
            return LocalizedText(items)
        return str.__radd__(self, other)


def _localize_arg(value, kind):
    """把格式化参数里的 LocalizedText 换成指定语言的文本（递归处理元组/字典）。"""
    if isinstance(value, LocalizedText):
        entries = getattr(value, '_i18n_items', None)
        return _pick(entries, kind) if entries else str(value)
    if isinstance(value, tuple):
        return tuple(_localize_arg(v, kind) for v in value)
    if isinstance(value, dict):
        return {k: _localize_arg(v, kind) for k, v in value.items()}
    return value


def _normalize_items(items):
    """把输入整理为 ``[(kind, text), ...]`` 元组列表。"""
    entries = []
    if not items:
        return entries
    try:
        for item in items:
            if not isinstance(item, dict):
                continue
            text = item.get('text')
            if not isinstance(text, str):
                continue
            kind = normalize_language(item.get('kind'))
            entries.append((kind, text))
    except Exception:
        pass
    return entries


def normalize_language(lang):
    """把语言代码规范化为受支持的代码；无法识别时返回空字符串。"""
    if not lang:
        return ''
    key = str(lang).strip().lower().replace('-', '_')
    if key.startswith('zh'):
        return 'zh_cn'
    if key.startswith('en'):
        return 'en'
    return ''


def _settings_path():
    from calibre.utils.config import config_dir
    d = os.path.join(config_dir, 'plugins', 'bookedit_ide')
    if not os.path.isdir(d):
        try:
            os.makedirs(d)
        except Exception:
            pass
    return os.path.join(d, 'settings.json')


def _read_settings():
    try:
        with io.open(_settings_path(), 'r', encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return {}


def _write_settings(data):
    try:
        path = _settings_path()
        tmp = path + '.tmp'
        with io.open(tmp, 'w', encoding='utf-8') as f:
            f.write(json.dumps(data, ensure_ascii=False, indent=2))
        os.replace(tmp, path)
        return True
    except Exception:
        return False


def load_language():
    """从配置文件读取上次选择的界面语言（无法读取时返回默认语言）。"""
    try:
        data = _read_settings()
        lang = normalize_language(data.get('language'))
        return lang or DEFAULT_LANGUAGE
    except Exception:
        return DEFAULT_LANGUAGE


def save_language(lang):
    """把界面语言写入配置文件。"""
    try:
        data = _read_settings()
        data['language'] = normalize_language(lang) or DEFAULT_LANGUAGE
        return _write_settings(data)
    except Exception:
        return False


def current_language():
    """返回当前界面语言（首次调用时从配置文件加载）。"""
    global _loaded, _current
    if not _loaded:
        _loaded = True
        _current = load_language()
    return _current


def set_language(lang, persist=True):
    """切换当前界面语言并持久化（persist=False 时只改内存，不写配置），
    返回规范化后的语言代码。"""
    global _current, _loaded
    code = normalize_language(lang)
    if not code:
        code = DEFAULT_LANGUAGE
    _current = code
    _loaded = True
    if persist:
        save_language(code)
    return code


def _pick(entries, lang):
    """从 ``[(kind, text), ...]`` 中挑出指定语言的文本。"""
    fallback = ''
    has_fallback = False
    for kind, text in entries:
        if not has_fallback:
            fallback = text
            has_fallback = True
        if kind == lang:
            return text
    return fallback


def _(items):
    """
    按当前界面语言从字典列表中选择并返回文本（``str``）。

    ``items`` 形如::

        [
            {'kind': 'en', 'text': 'Run script'},
            {'kind': 'zh_cn', 'text': '运行脚本'},
        ]

    找不到当前语言时回退到第一项的有效文本；列表为空或格式不合法时返回空字符串。
    返回的是 :class:`LocalizedText`（``str`` 的子类），可用 :func:`retranslate`
    在切换语言后重新解析。
    """
    try:
        return LocalizedText(items)
    except Exception:
        return ''


def retranslate(value):
    """
    若 ``value`` 是 :class:`LocalizedText`，按当前语言重新解析并返回普通 ``str``；
    否则原样返回。
    """
    entries = getattr(value, '_i18n_items', None)
    if entries:
        try:
            return _pick(entries, current_language())
        except Exception:
            return value
    return value
