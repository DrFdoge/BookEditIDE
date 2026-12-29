#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
机器翻译工具（供 i18n 转换程序使用）。

调用微软 Bing 网页翻译接口把中文（zh-Hans）翻译为英文（en），带本地缓存与批量
请求，避免重复翻译。仅依赖 Python 标准库（urllib）。

用法::

    from i18n_translate import Translator
    tr = Translator(cache_path='/tmp/bookedit_i18n_cache.json')
    result = tr.translate_many(['运行脚本', '新建一个空白脚本'])
"""
from __future__ import absolute_import, division, print_function, unicode_literals

import html as _html
import json
import os
import re
import time
import urllib.parse
import urllib.request

UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/120.0 Safari/537.36')

PAGE_URL = 'https://cn.bing.com/translator'

# 占位保护：格式化占位符、HTML 标签、快捷键、代码标识符与路径（不含中文时才保护）
_PLACEHOLDER_RE = re.compile(
    r'%\([A-Za-z_][A-Za-z0-9_]*\)[sdrif]'
    r'|%[sdrif]'
    r'|\{[A-Za-z_0-9]*\}'
    r'|<[^<>\u4e00-\u9fff]*>'
    r'|\b(?:Ctrl|Alt|Shift|Cmd|Meta)\+[A-Za-z0-9+]+'
    r'|\b(?:Esc|Escape|Enter|Return|Tab|Space|Backspace|Delete|Up|Down|Left|Right|Home|End|F[0-9]{1,2})\b'
    r'|(?:[A-Za-z_][A-Za-z0-9_]*\.)+[A-Za-z_][A-Za-z0-9_]*(?:\(\))?'
    r'|[A-Za-z_][A-Za-z0-9_]*\.(?:py|json|epub|xhtml|css|html|js|txt)\b'
    r'|BookEdit(?:\s+IDE)?'
    r'|\b(?:None|True|False|bookedit)\b'
)

_CJK_RE = re.compile(r'[\u4e00-\u9fff]')

BATCH_SEP = '\n@@@\n'


class TranslationError(Exception):
    pass


class Translator(object):
    """带缓存的 Bing 翻译客户端。"""

    def __init__(self, cache_path=None, from_lang='zh-Hans', to_lang='en',
                 min_interval=0.15):
        self.cache_path = cache_path
        self.from_lang = from_lang
        self.to_lang = to_lang
        self.min_interval = min_interval
        self._ig = None
        self._iid = None
        self._key = None
        self._token = None
        self._last_request = 0.0
        self.cache = {}
        self.calls = 0
        self.cache_hits = 0
        if cache_path and os.path.exists(cache_path):
            try:
                with open(cache_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    self.cache = data
            except Exception:
                self.cache = {}

    # ---- 缓存 -----------------------------------------------------------
    def save_cache(self):
        if not self.cache_path:
            return
        try:
            tmp = self.cache_path + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.cache_path)
        except Exception:
            pass

    # ---- 会话（IG/IID/token） ------------------------------------------
    def _refresh_session(self):
        req = urllib.request.Request(PAGE_URL, headers={'User-Agent': UA})
        with urllib.request.urlopen(req, timeout=25) as resp:
            page = resp.read().decode('utf-8', 'ignore')
        m = re.search(r'IG:"([^"]+)"', page)
        if not m:
            raise TranslationError('无法从 Bing 页面提取 IG')
        self._ig = m.group(1)
        m2 = re.search(r'data-iid="(translator\.\d+)"', page)
        self._iid = m2.group(1) if m2 else 'translator.5023'
        m3 = re.search(r'params_AbusePreventionHelper\s*=\s*\[(\d+),"([^"]+)"',
                       page)
        if not m3:
            raise TranslationError('无法从 Bing 页面提取 token')
        self._key, self._token = m3.group(1), m3.group(2)

    def _request(self, text):
        """向 Bing 发送一次翻译请求，返回翻译后的字符串。"""
        if not self._token or not self._ig:
            self._refresh_session()
        if self.min_interval:
            delta = time.time() - self._last_request
            if delta < self.min_interval:
                time.sleep(self.min_interval - delta)
        url = ('https://cn.bing.com/ttranslatev3?isVertical=1&&IG=%s&IID=%s'
               % (self._ig, self._iid))
        data = urllib.parse.urlencode([
            ('fromLang', self.from_lang),
            ('to', self.to_lang),
            ('text', text),
            ('token', self._token),
            ('key', self._key),
            ('tryFetchingGenderDebiasedTranslations', 'true'),
        ]).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers={
            'User-Agent': UA,
            'Content-Type': 'application/x-www-form-urlencoded',
            'Referer': 'https://cn.bing.com/translator',
        })
        self._last_request = time.time()
        self.calls += 1
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                raw = resp.read().decode('utf-8', 'ignore')
        except Exception as e:
            raise TranslationError('请求失败: %s' % e)
        try:
            payload = json.loads(raw)
            return _html.unescape(payload[0]['translations'][0]['text'])
        except Exception:
            raise TranslationError('响应解析失败: %s' % raw[:300])

    # ---- 占位符保护 ----------------------------------------------------
    @staticmethod
    def _protect(text):
        holders = []

        def repl(m):
            holders.append(m.group(0))
            return '\u27e6%d\u27e7' % (len(holders) - 1)

        protected = _PLACEHOLDER_RE.sub(repl, text)
        return protected, holders

    @staticmethod
    def _restore(text, holders):
        out = text
        for i, value in enumerate(holders):
            token = '\u27e6%d\u27e7' % i
            # 容错：翻译服务可能在占位符两侧插入空格
            out = out.replace(token, value)
            out = re.sub(r'\u27e6\s*%d\s*\u27e7' % i, lambda _m, v=value: v, out)
        return out

    # ---- 单条翻译 ------------------------------------------------------
    def translate_one(self, text, use_cache=True):
        if not text or not _CJK_RE.search(text):
            return text
        if use_cache and text in self.cache:
            self.cache_hits += 1
            return self.cache[text]

        # 保留首尾空白
        stripped = text.strip()
        left = text[:len(text) - len(text.lstrip())]
        right = text[len(text.rstrip()):]
        protected, holders = self._protect(stripped)

        last_err = None
        for attempt in range(4):
            try:
                translated = self._request(protected)
                restored = self._restore(translated, holders)
                result = left + restored.strip() + right
                if not result.strip():
                    raise TranslationError('空翻译结果')
                if use_cache:
                    self.cache[text] = result
                    self.save_cache()
                return result
            except TranslationError as e:
                last_err = e
                # token 可能过期：刷新会话后重试
                try:
                    self._refresh_session()
                except Exception:
                    pass
                time.sleep(1.0 + attempt * 1.5)
        raise TranslationError('翻译失败（%r）: %s' % (text[:60], last_err))

    # ---- 批量翻译 ------------------------------------------------------
    def translate_many(self, texts, progress=None):
        """
        批量翻译：把多条文本合并成一次请求（用 ``\\n@@@\\n`` 分隔），
        结果数量不匹配或含未翻译中文时自动回退为逐条翻译。
        返回 ``{原文: 译文}``（按输入顺序）。
        """
        result = {}
        pending = []
        for t in texts:
            if not t or not _CJK_RE.search(t):
                result[t] = t
                continue
            if t in self.cache:
                self.cache_hits += 1
                result[t] = self.cache[t]
                continue
            if t not in pending:
                pending.append(t)

        # 代码类/多行/超长文本单独翻译
        single = [t for t in pending if '\n' in t or len(t) > 400]
        for i, t in enumerate(single):
            try:
                result[t] = self.translate_one(t, use_cache=True)
            except TranslationError as e:
                result[t] = t
                print('  [WARN] %s' % e)
            if progress and i % 5 == 0:
                progress('single %d/%d' % (i + 1, len(single)))
            time.sleep(self.min_interval)

        batchable = [t for t in pending if '\n' not in t and len(t) <= 400]
        # 按字符 / 条数分批
        batches = []
        cur = []
        cur_len = 0
        for t in batchable:
            if not _CJK_RE.search(t):
                result[t] = t
                continue
            sep_len = len(BATCH_SEP)
            if cur and (cur_len + len(t) + sep_len > 2500 or len(cur) >= 18):
                batches.append(cur)
                cur = []
                cur_len = 0
            cur.append(t)
            cur_len += len(t) + sep_len
        if cur:
            batches.append(cur)

        done = 0
        for bi, batch in enumerate(batches):
            try:
                ok = self._translate_batch(batch)
            except Exception as e:
                print('  [WARN] batch %d failed: %s' % (bi, e))
                ok = False
            if ok:
                for t in batch:
                    result[t] = self.cache[t]
            else:
                for t in batch:
                    try:
                        result[t] = self.translate_one(t, use_cache=True)
                    except Exception as e2:
                        print('  [WARN] %s' % e2)
                        result[t] = t
                    time.sleep(self.min_interval)
            done += len(batch)
            if progress:
                progress('batch %d/%d, %d/%d strings' % (bi + 1, len(batches), done, len(batchable)))
        self.save_cache()
        return result

    def _translate_batch(self, batch):
        packed = BATCH_SEP.join(batch)
        protected, holders = self._protect(packed)
        # 批量时每条分别保护：这里用整体保护即可，分隔符不属于占位符
        translated = self._request(protected)
        restored = self._restore(translated, holders)
        parts = restored.split(BATCH_SEP)
        if len(parts) != len(batch):
            # 尝试按行拆分 @@@
            parts2 = re.split(r'\n\s*@@@\s*\n', restored)
            if len(parts2) != len(batch):
                return False
            parts = parts2
        for orig, en in zip(batch, parts):
            en = en.strip()
            if not en:
                return False
            if _CJK_RE.search(en):
                return False
            left = orig[:len(orig) - len(orig.lstrip())]
            right = orig[len(orig.rstrip()):]
            self.cache[orig] = left + en + right
        self.save_cache()
        return True
