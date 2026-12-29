#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
书籍与容器函数库（命名空间 ``book``）。

封装 bookedit 的 ``Container`` / ``Boss`` 上的书籍级操作：元数据、章节列表、
文件清单、保存、全局撤销/重做、存档点等。
"""

from __future__ import absolute_import, division, print_function, unicode_literals
from ..i18n import _

import os

import time as _time

from .. import runtime
from ..registry import Param, function, register_group
from ..runtime import IdeError, require_boss, require_container

register_group(
    'book', _([{'kind': 'en', 'text': 'Books and containers'}, {'kind': 'zh_cn', 'text': '书籍与容器'}]),
    _([{'kind': 'en', 'text': 'Read and modify the currently edited e-book: metadata, chapters, file list, save, undo, and archive points.'}, {'kind': 'zh_cn', 'text': '读取和修改当前正在编辑的电子书：元数据、章节、文件清单、保存、撤销与存档点。'}]))


def _mi_dict(mi):
    """把 calibre 的 Metadata 对象转换为基础字典。"""
    ans = {}
    for key in ('title', 'title_sort', 'authors', 'author_sort', 'publisher',
                'language', 'series', 'series_index', 'tags', 'identifiers',
                'pubdate', 'timestamp', 'comments'):
        try:
            val = getattr(mi, key, None)
        except Exception:
            val = None
        if isinstance(val, (list, tuple, set)):
            val = list(val)
        elif hasattr(val, 'isoformat'):
            val = val.isoformat()
        ans[key] = val
    return ans


@function(
    'book.info', _([{'kind': 'en', 'text': 'Basic book information'}, {'kind': 'zh_cn', 'text': '书籍基本信息'}]),
    _([{'kind': 'en', 'text': "Returns basic information such as the current book's title, author, language, and genre."}, {'kind': 'zh_cn', 'text': '返回当前书籍的标题、作者、语言、类型等基本信息。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Returns the basic information of the e-book currently opened in bookedit, including: title, author, language, publisher, series, tags, and the book file path and format (EPUB/AZW3). If no book is currently opened, an error will be thrown.'}, {'kind': 'zh_cn', 'text': '返回当前在 bookedit 中打开的电子书的基本信息，包括：标题、作者、语言、出版商、所属系列、标签、以及书籍文件路径和格式（EPUB/AZW3）。如果当前没有打开书籍，会抛出错误。'}])),
    signature='book.info() -> dict',
    returns=_([{'kind': 'en', 'text': 'Dictionary containing title (title), authors (list of authors), language (language code), book_type (format, e.g., epub), path (book file path), file_count (number of files), chapter_count (number of main chapters), etc.'}, {'kind': 'zh_cn', 'text': '字典，包含 title（标题）、authors（作者列表）、language（语言代码）、book_type（格式，如 epub）、path（书籍文件路径）、file_count（文件数）、chapter_count（正文章节数）等键。'}]),
    returns_type='dict',
    example=_([{'kind': 'en', 'text': 'info = book.info()\nprint("\\"%s\\" by %s" % (info["title"], ", ".join(info["authors"])))\nprint("Number of chapters:", info["chapter_count"])'}, {'kind': 'zh_cn', 'text': 'info = book.info()\nprint("《%s》 by %s" % (info["title"], ", ".join(info["authors"])))\nprint("章节数:", info["chapter_count"])'}]),
    raises=_([{'kind': 'en', 'text': 'An IdeError is thrown when no book is currently open.'}, {'kind': 'zh_cn', 'text': '当前没有打开书籍时抛出 IdeError。'}]),
    keywords=('信息', '元数据', '标题', '作者', 'info', 'metadata'),
)

def book_info():
    c = require_container()
    mi = c.mi
    d = _mi_dict(mi)
    d['book_type'] = getattr(c, 'book_type', '') or ''
    d['path'] = getattr(c, 'path_to_ebook', '') or ''
    d['opf_name'] = c.opf_name
    d['file_count'] = len(c.mime_map)
    d['chapter_count'] = sum(1 for _item in c.spine_names)
    d['is_dir'] = runtime.is_book_dir(c)
    return d


@function(
    'book.metadata', _([{'kind': 'en', 'text': 'Read metadata'}, {'kind': 'zh_cn', 'text': '读取元数据'}]),
    _([{'kind': 'en', 'text': 'Read complete metadata of the book (title, author, publisher, tags, identifiers, etc.).'}, {'kind': 'zh_cn', 'text': '读取书籍的完整元数据（标题、作者、出版商、标签、标识符等）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Returns metadata recorded in the book OPF. Similar to book.info() but more focused on the metadata field itself, with additional comments and identifiers (such as ISBNs).'}, {'kind': 'zh_cn', 'text': '返回书籍 OPF 中记录的元数据。与 book.info() 类似，但更专注于元数据字段本身，并额外包含 comments（简介）与 identifiers（ISBN 等标识符）。'}])),
    signature='book.metadata() -> dict',
    returns=_([{'kind': 'en', 'text': 'Dictionary, keys include title, authors, publisher, language, series, tags, identifiers, comments, etc.'}, {'kind': 'zh_cn', 'text': '字典，键包括 title、authors、publisher、language、series、tags、identifiers、comments 等。'}]),
    returns_type='dict',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open.'}, {'kind': 'zh_cn', 'text': '未打开书籍时抛出 IdeError。'}]),
    example='meta = book.metadata()\nprint(meta["title"], meta["authors"], meta["identifiers"])',
    keywords=('元数据', 'meta', '作者', '标签'),
)

def book_metadata():
    c = require_container()
    return _mi_dict(c.mi)


@function(
    'book.set_title', _([{'kind': 'en', 'text': 'Modify Book Title'}, {'kind': 'zh_cn', 'text': '修改书名'}]),
    _([{'kind': 'en', 'text': "Modify the current book's title and mark the book as modified."}, {'kind': 'zh_cn', 'text': '修改当前书籍的书名，并标记书籍为已修改。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Directly modify dc:title in OPF, which is the book title. After modification, the IDE will automatically refresh the interface and mark the book as "unsaved"; please remember to call book.save() to save.'}, {'kind': 'zh_cn', 'text': '直接修改 OPF 中的 dc:title，即书籍书名。修改完成后 IDE 会自动刷新界面并把书籍标记为「未保存」，请记得调用 book.save() 保存。'}])),
    signature='book.set_title(title: str) -> str',
    params=[Param('title', 'str', _([{'kind': 'en', 'text': 'New book name.'}, {'kind': 'zh_cn', 'text': '新的书名。'}]))],
    returns=_([{'kind': 'en', 'text': 'Old book title before modification.'}, {'kind': 'zh_cn', 'text': '修改前的旧书名。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open.'}, {'kind': 'zh_cn', 'text': '未打开书籍时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'old = book.set_title("New Book Title")\nprint("Old Book Title:", old)'}, {'kind': 'zh_cn', 'text': 'old = book.set_title("新的书名")\nprint("旧书名:", old)'}]),
    modifies=True,
    keywords=('书名', '标题', 'title'),
)

def book_set_title(title):
    c = require_container()
    title = str(title)
    titles = c.opf_xpath('//dc:title')
    if not titles:
        raise IdeError(_([{'kind': 'en', 'text': 'No dc:title element was found in the OPF of the current book.'}, {'kind': 'zh_cn', 'text': '当前书籍的 OPF 中没有找到 dc:title 元素'}]))
    old = titles[0].text or ''
    titles[0].text = title
    c.dirty(c.opf_name)
    runtime.sync_gui()
    return old


@function(
    'book.set_authors', _([{'kind': 'en', 'text': 'Modify Author'}, {'kind': 'zh_cn', 'text': '修改作者'}]),
    _([{'kind': 'en', 'text': "Modify the current book's author list."}, {'kind': 'zh_cn', 'text': '修改当前书籍的作者列表。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Replace all dc:creator elements in the OPF with the given author list. It can be a single string or a list of strings. After modification, the interface will automatically refresh and be marked as unsaved.'}, {'kind': 'zh_cn', 'text': '替换 OPF 中的所有 dc:creator 元素为给定作者列表。可以是单个字符串，也可以是字符串列表。修改后会自动刷新界面并标记为未保存。'}])),
    signature='book.set_authors(authors: str | list[str]) -> list[str]',
    params=[Param('authors', 'str | list[str]', _([{'kind': 'en', 'text': 'Author name or list of authors.'}, {'kind': 'zh_cn', 'text': '作者名或作者列表。'}]))],
    returns=_([{'kind': 'en', 'text': 'Author list before modification.'}, {'kind': 'zh_cn', 'text': '修改前的作者列表。'}]),
    returns_type='list[str]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open.'}, {'kind': 'zh_cn', 'text': '未打开书籍时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'old = book.set_authors(["Zhang San", "Li Si"])\nprint("Old author:", old)'}, {'kind': 'zh_cn', 'text': 'old = book.set_authors(["张三", "李四"])\nprint("旧作者:", old)'}]),
    modifies=True,
    keywords=('作者', 'author'),
)

def book_set_authors(authors):
    c = require_container()
    if isinstance(authors, str):
        authors = [authors]
    authors = [str(a) for a in authors if str(a).strip()]
    if not authors:
        raise IdeError(_([{'kind': 'en', 'text': 'Author list cannot be empty'}, {'kind': 'zh_cn', 'text': '作者列表不能为空'}]))
    old = [e.text or '' for e in c.opf_xpath('//dc:creator')]
    dc_ns = 'http://purl.org/dc/elements/1.1/'
    metadata = c.opf_xpath('//opf:metadata')
    if not metadata:
        raise IdeError(_([{'kind': 'en', 'text': 'No metadata element was found in the OPF of the current book.'}, {'kind': 'zh_cn', 'text': '当前书籍的 OPF 中没有找到 metadata 元素'}]))
    metadata = metadata[0]
    for e in c.opf_xpath('//dc:creator'):
        c.remove_from_xml(e)
    for author in authors:
        e = metadata.makeelement('{%s}creator' % dc_ns, nsmap={'dc': dc_ns})
        e.text = author
        e.tail = '\n    '
        metadata.append(e)
    c.dirty(c.opf_name)
    runtime.sync_gui()
    return old


@function(
    'book.chapters', _([{'kind': 'en', 'text': 'Chapter list'}, {'kind': 'zh_cn', 'text': '章节列表'}]),
    _([{'kind': 'en', 'text': "List the book's chapters in reading order (HTML documents in the spine)."}, {'kind': 'zh_cn', 'text': '按阅读顺序列出书籍的章节（spine 中的 HTML 文档）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Returns information about each document in the book spine (reading order): index, file name within the book, whether reading is linear, and sort position in the list. This is the most commonly used entry point for batch processing chapters (such as replacing text chapter by chapter).'}, {'kind': 'zh_cn', 'text': '返回书籍 spine（阅读顺序）中每个文档的信息：索引、书内文件名、是否线性阅读、在列表中的排序位置。这是脚本批量处理章节（如逐章替换文本）最常用的入口。'}])),
    signature='book.chapters() -> list[dict]',
    returns=_([{'kind': 'en', 'text': 'List, each item as {"index": sequence number (starting from 0), "name": file name in book, "linear": whether it is part of linear reading order}.'}, {'kind': 'zh_cn', 'text': '列表，每项为 {"index": 序号(从0开始), "name": 书内文件名, "linear": 是否属于线性阅读顺序}。'}]),
    returns_type='list[dict]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open.'}, {'kind': 'zh_cn', 'text': '未打开书籍时抛出 IdeError。'}]),
    example='for ch in book.chapters():\n    print(ch["index"], ch["name"])',
    keywords=('章节', 'spine', '目录', 'chapters'),
)

def book_chapters():
    c = require_container()
    ans = []
    for i, (name, linear) in enumerate(c.spine_names):
        ans.append({'index': i, 'name': name, 'linear': bool(linear)})
    return ans


@function(
    'book.spine', _([{'kind': 'en', 'text': 'Reading order list'}, {'kind': 'zh_cn', 'text': '阅读顺序列表'}]),
    _([{'kind': 'en', 'text': 'Returns the in-book file names of all documents in the spine (in reading order).'}, {'kind': 'zh_cn', 'text': '返回 spine 中所有文档的书内文件名（按阅读顺序）。'}]),
    details=_([{'kind': 'en', 'text': 'Equivalent to [ch["name"] for ch in book.chapters()], suitable for direct use in a for loop.'}, {'kind': 'zh_cn', 'text': '等同于 [ch["name"] for ch in book.chapters()]，适合直接用于 for 循环。'}]),
    signature='book.spine() -> list[str]',
    returns=_([{'kind': 'en', 'text': 'List of file names in the book.'}, {'kind': 'zh_cn', 'text': '书内文件名列表。'}]),
    returns_type='list[str]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open.'}, {'kind': 'zh_cn', 'text': '未打开书籍时抛出 IdeError。'}]),
    example='for name in book.spine():\n    print(name)',
    keywords=('spine', '阅读顺序'),
)

def book_spine():
    c = require_container()
    return [name for name, _linear in c.spine_names]


@function(
    'book.files', _([{'kind': 'en', 'text': 'List all files in the book'}, {'kind': 'zh_cn', 'text': '列出书内所有文件'}]),
    _([{'kind': 'en', 'text': 'List all files in the book container and their media types.'}, {'kind': 'zh_cn', 'text': '列出书籍容器中的全部文件及其媒体类型。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Returns a list of all files within the book container, including body, stylesheets, images, fonts, OPF, etc. Each entry contains name (in-book specification name), media_type (MIME type), and kind (category: text/style/image/font/other).'}, {'kind': 'zh_cn', 'text': '返回书籍容器内所有文件的清单，包括正文、样式表、图片、字体、OPF 等。每个条目包含 name（书内规范名）、media_type（MIME 类型）与 kind（分类：text/style/image/font/other）。'}])),
    signature='book.files() -> list[dict]',
    returns=_([{'kind': 'en', 'text': 'List, each item as {"name": file name, "media_type": MIME type, "kind": category}.'}, {'kind': 'zh_cn', 'text': '列表，每项为 {"name": 文件名, "media_type": MIME 类型, "kind": 分类}。'}]),
    returns_type='list[dict]',
    example='for f in book.files():\n    print(f["kind"], f["name"])',
    keywords=('文件', '清单', 'manifest', 'files'),
)

def book_files():
    c = require_container()
    ans = []
    for name, mt in sorted(c.mime_map.items()):
        ans.append({'name': name, 'media_type': mt, 'kind': _file_kind(mt, name)})
    return ans


def _file_kind(mt, name):
    mt = (mt or '').lower()
    if mt in ('application/xhtml+xml', 'text/html', 'application/x-dtbook+xml'):
        return 'text'
    if mt == 'text/css':
        return 'style'
    if mt.startswith('image/'):
        return 'image'
    if mt.startswith('font/') or 'font' in mt or name.lower().endswith(
            ('.ttf', '.otf', '.woff', '.woff2')):
        return 'font'
    if mt in ('application/oebps-package+xml',) or name.endswith('.opf'):
        return 'opf'
    return 'other'





@function(
    'book.exists', _([{'kind': 'en', 'text': 'Check if file exists'}, {'kind': 'zh_cn', 'text': '判断文件是否存在'}]),
    _([{'kind': 'en', 'text': 'Check whether a file in the book exists.'}, {'kind': 'zh_cn', 'text': '检查某个书内文件是否存在。'}]),
    details=_([{'kind': 'en', 'text': 'Find a file in the book container by its internal filename; supports leading slashes, case-insensitive, and href format, equivalent to files.exists. Will not throw an exception if the file does not exist.'}, {'kind': 'zh_cn', 'text': '在书籍容器中按书内文件名查找文件；支持前导斜杠、大小写不敏感与 href 形式，与 files.exists 等价。不会因文件不存在而抛异常。'}]),
    signature='book.exists(name: str) -> bool',
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'File name inside the book, for example "OEBPS/text/chapter1.xhtml".'}, {'kind': 'zh_cn', 'text': '书内文件名，例如 "OEBPS/text/chapter1.xhtml"。'}]))],
    returns=_([{'kind': 'en', 'text': 'Returns True if exists, otherwise returns False.'}, {'kind': 'zh_cn', 'text': '存在返回 True，否则返回 False。'}]),
    returns_type='bool',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open.'}, {'kind': 'zh_cn', 'text': '未打开书籍时抛出 IdeError。'}]),
    example='print(book.exists("OEBPS/chapter1.xhtml"))',
    keywords=('存在', 'exists'),
)

def book_exists(name):
    c = require_container()
    return bool(c.has_name(runtime.resolve_name(c, name)))


@function(
    'book.opf_name', _([{'kind': 'en', 'text': 'OPF File Name'}, {'kind': 'zh_cn', 'text': 'OPF 文件名称'}]),
    _([{'kind': 'en', 'text': 'Returns the book name of the current Book Content Pack (OPF) file.'}, {'kind': 'zh_cn', 'text': '返回当前书籍内容包（OPF）文件的书内名称。'}]),
    details=_([{'kind': 'en', 'text': 'Return the standard OPF (content package) file name in the book container, can be directly passed to files.read() to read XML.'}, {'kind': 'zh_cn', 'text': '返回 OPF（内容包）在书籍容器中的规范文件名，可直接传给 files.read() 读取 XML。'}]),
    signature='book.opf_name() -> str',
    returns=_([{'kind': 'en', 'text': 'The standardized name of the OPF file within the book, for example "OEBPS/content.opf".'}, {'kind': 'zh_cn', 'text': 'OPF 文件的书内规范名，例如 "OEBPS/content.opf"。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open.'}, {'kind': 'zh_cn', 'text': '未打开书籍时抛出 IdeError。'}]),
    example='print("OPF:", book.opf_name())',
    keywords=('opf', 'package'),
)

def book_opf_name():
    return require_container().opf_name


@function(
    'book.save', _([{'kind': 'en', 'text': 'Save book'}, {'kind': 'zh_cn', 'text': '保存书籍'}]),
    _([{'kind': 'en', 'text': 'Save the current book to disk (the save operation is performed asynchronously in the background).'}, {'kind': 'zh_cn', 'text': '把当前书籍保存到磁盘（保存操作在后台异步进行）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Similar to clicking the "Save" button: first commit all changes in the editor to the container, then Calibre\'s save manager writes the file in the background thread. Saving is asynchronous; you can use book.wait_saved() to wait for the save to finish.'}, {'kind': 'zh_cn', 'text': '与点击「保存」按钮相同：先把所有编辑器中的修改提交进容器，然后由 calibre 的保存管理器在后台线程写出文件。保存是异步的，可以用 book.wait_saved() 等待保存完成。'}])),
    signature='book.save() -> str',
    returns=_([{'kind': 'en', 'text': 'Prompt information.'}, {'kind': 'zh_cn', 'text': '提示信息。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found. Throws IdeError if the book is not open.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。'}]),
    example='book.save()',
    modifies=True,
    keywords=('保存', 'save', '写入'),
)

def book_save():
    boss = require_boss()
    require_container()
    boss.save_book()
    return _([{'kind': 'en', 'text': 'Book save requested (processing in the background)'}, {'kind': 'zh_cn', 'text': '已请求保存书籍（后台进行中）'}])


@function(
    'book.wait_saved', _([{'kind': 'en', 'text': 'Wait for save to complete'}, {'kind': 'zh_cn', 'text': '等待保存完成'}]),
    _([{'kind': 'en', 'text': 'Wait for all background save tasks to complete.'}, {'kind': 'zh_cn', 'text': '等待后台保存任务全部完成。'}]),
    details=(
        _([{'kind': 'en', 'text': 'book.save() Is asynchronous; if you want to read a book file from disk immediately after in the script, please call this function first. During the wait, UI events will continue to be processed (similar to app.sleep) and the interface will not freeze completely.'}, {'kind': 'zh_cn', 'text': 'book.save() 是异步的；如果你在脚本中紧接着要读取磁盘上的书籍文件，请先调用本函数。等待期间会持续处理界面事件（与 app.sleep 类似），不会让界面完全卡死。'}])),
    signature='book.wait_saved(timeout: float = 30) -> bool',
    params=[Param('timeout', 'float', _([{'kind': 'en', 'text': 'Maximum wait time in seconds, default is 30.'}, {'kind': 'zh_cn', 'text': '最长等待秒数，默认 30。'}]), default=30, required=False)],
    returns=_([{'kind': 'en', 'text': 'Return True when save is complete, return False on timeout.'}, {'kind': 'zh_cn', 'text': '保存完成返回 True，超时返回 False。'}]),
    returns_type='bool',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'book.save()\nbook.wait_saved()\nprint("Save completed")'}, {'kind': 'zh_cn', 'text': 'book.save()\nbook.wait_saved()\nprint("保存完成")'}]),
    keywords=('等待', '保存', 'wait'),
)

def book_wait_saved(timeout=30):
    boss = require_boss()
    sm = getattr(boss, 'save_manager', None)
    if sm is None:
        return False
    try:
        timeout = max(0.0, float(timeout))
    except Exception:
        timeout = 30.0
    try:
        from ..qt_compat import QApplication
        app = QApplication.instance()
    except Exception:
        app = None
    deadline = _time.time() + timeout
    while True:
        try:
            has_tasks = sm.has_tasks
            if callable(has_tasks):
                has_tasks = has_tasks()
        except Exception:
            return False
        if not has_tasks:
            return True
        if _time.time() >= deadline:
            return False
        if app is not None:
            try:
                app.processEvents()
            except Exception:
                pass
        _time.sleep(0.02)


@function(
    'book.is_modified', _([{'kind': 'en', 'text': 'Whether the book has been modified'}, {'kind': 'zh_cn', 'text': '书籍是否已修改'}]),
    _([{'kind': 'en', 'text': 'Check if the current book has unsaved modifications.'}, {'kind': 'zh_cn', 'text': '判断当前书籍是否有尚未保存的修改。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Check whether bookedit has unsaved changes on disk (equivalent to the main window\'s "modified" mark). bookedit Whether it is available via the toolbar "save" action (action_save.isEnabled()) to track if the book has unsaved changes; this function first reads this status, then additionally checks if the editor has unsubmitted content or if the container has dirty parsed objects. Returns False after saving the book.'}, {'kind': 'zh_cn', 'text': '检查 bookedit 是否有尚未保存到磁盘的修改（等价于主窗口的「已修改」标记）。bookedit 本身通过工具栏「保存」动作是否可用（action_save.isEnabled()）来追踪书籍是否有未保存修改；本函数优先读取该状态，再检查编辑器是否有未提交内容、容器是否有 dirty 的已解析对象作为补充。保存书籍后返回 False。'}])),
    signature='book.is_modified() -> bool',
    returns=_([{'kind': 'en', 'text': 'Returns True if there are unsaved changes.'}, {'kind': 'zh_cn', 'text': '有未保存修改返回 True。'}]),
    returns_type='bool',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'print("Unsaved Changes" if book.is_modified() else "Saved")'}, {'kind': 'zh_cn', 'text': 'print("有未保存的修改" if book.is_modified() else "已保存")'}]),
    keywords=('修改', '保存状态'),
)

def book_is_modified():
    boss = require_boss()
    gui = getattr(boss, 'gui', None)
    try:
        ac = getattr(gui, 'action_save', None)
        if ac is not None and hasattr(ac, 'isEnabled'):
            return bool(ac.isEnabled())
    except Exception:
        pass
    try:
        for ed in runtime.get_editors().values():
            if getattr(ed, 'is_modified', False):
                return True
            if not bool(getattr(ed, 'is_synced_to_container', True)):
                return True
    except Exception:
        pass
    try:
        c = runtime.get_container(required=False)
        dirtied = getattr(c, 'dirtied', None) if c is not None else None
        if callable(dirtied):
            dirtied = dirtied()
        if isinstance(dirtied, (set, list, tuple, dict)) and dirtied:
            return True
    except Exception:
        pass
    try:
        sm = boss.save_manager
        return bool(getattr(sm, 'count', 0) > max(0, getattr(sm, 'last_saved', -1)))
    except Exception:
        return False


@function(
    'book.undo', _([{'kind': 'en', 'text': 'Undo Last Action'}, {'kind': 'zh_cn', 'text': '撤销上一步操作'}]),
    _([{'kind': 'en', 'text': "Undo the Most Recent Book-Level Operation (equivalent to the toolbar's 'Undo to Previous')."}, {'kind': 'zh_cn', 'text': '撤销最近一次书籍级操作（相当于工具栏的「撤销到之前」）。'}]),
    details=_([{'kind': 'en', 'text': 'Call bookedit\'s global undo ("undo to previous") to revert the most recent book-level change; unlike editor.undo() in the editor, it affects the entire book container.'}, {'kind': 'zh_cn', 'text': '调用 bookedit 的全局撤销（「撤销到之前」），回退最近一次书籍级修改；与编辑器内的 editor.undo() 不同，它影响的是整个书籍容器。'}]),
    signature='book.undo() -> None',
    returns=_([{'kind': 'en', 'text': 'No return value (None).'}, {'kind': 'zh_cn', 'text': '无返回值（None）。'}]),
    returns_type='None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found. Throws IdeError if the book is not open.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。'}]),
    example='book.undo()',
    keywords=('撤销', 'undo'),
    modifies=True,
)

def book_undo():
    require_container()
    require_boss().do_global_undo()


@function(
    'book.redo', _([{'kind': 'en', 'text': 'Redo action'}, {'kind': 'zh_cn', 'text': '重做操作'}]),
    _([{'kind': 'en', 'text': "Redo the most recently undone book-level action ('Redo After')."}, {'kind': 'zh_cn', 'text': '重做最近一次被撤销的书籍级操作（「撤销到之后」）。'}]),
    details=_([{'kind': 'en', 'text': 'Call bookedit\'s global redo ("undo to later") to restore the most recent globally undone change.'}, {'kind': 'zh_cn', 'text': '调用 bookedit 的全局重做（「撤销到之后」），恢复最近一次被全局撤销的修改。'}]),
    signature='book.redo() -> None',
    returns=_([{'kind': 'en', 'text': 'No return value (None).'}, {'kind': 'zh_cn', 'text': '无返回值（None）。'}]),
    returns_type='None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found. Throws IdeError if the book is not open.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。'}]),
    example='book.redo()',
    keywords=('重做', 'redo'),
    modifies=True,
)

def book_redo():
    require_container()
    require_boss().do_global_redo()


@function(
    'book.checkpoint', _([{'kind': 'en', 'text': 'Create checkpoint'}, {'kind': 'zh_cn', 'text': '创建存档点'}]),
    _([{'kind': 'en', 'text': 'Create a save point for the current book state, which can later be reverted to using book.rewind().'}, {'kind': 'zh_cn', 'text': '为当前书籍状态创建一个存档点，之后可以通过 book.rewind() 回退到该状态。'}]),
    details=(
        _([{'kind': 'en', 'text': "Equivalent to the 'Checkpoint' function: clone the current book container and save it into the global undo history. Suitable for creating a save point before making large-scale changes in a script."}, {'kind': 'zh_cn', 'text': '相当于「检查点」功能：把当前书籍容器克隆一份保存进全局撤销历史。适合在脚本进行大规模修改之前先创建存档点。'}])),
    signature=_([{'kind': 'en', 'text': 'book.checkpoint(msg: str = "Script backup point") -> str'}, {'kind': 'zh_cn', 'text': 'book.checkpoint(msg: str = "脚本存档点") -> str'}]),
    params=[Param('msg', 'str', _([{'kind': 'en', 'text': 'Description text of a checkpoint.'}, {'kind': 'zh_cn', 'text': '存档点的说明文字。'}]), default=_([{'kind': 'en', 'text': 'Script Checkpoints'}, {'kind': 'zh_cn', 'text': '脚本存档点'}]), required=False)],
    returns=_([{'kind': 'en', 'text': 'Checkpoint description.'}, {'kind': 'zh_cn', 'text': '存档点说明。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found. Throws IdeError if the book is not open.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'book.checkpoint("Backup point before batch replacement")'}, {'kind': 'zh_cn', 'text': 'book.checkpoint("批量替换前的存档点")'}]),
    keywords=('存档', '检查点', 'checkpoint', '回退'),
    modifies=True,
)

def book_checkpoint(msg=_([{'kind': 'en', 'text': 'Script Checkpoints'}, {'kind': 'zh_cn', 'text': '脚本存档点'}])):
    require_container()
    require_boss().add_savepoint(str(msg))
    return str(msg)


@function(
    'book.rewind', _([{'kind': 'en', 'text': 'Revert to a checkpoint'}, {'kind': 'zh_cn', 'text': '回退到存档点'}]),
    _([{'kind': 'en', 'text': 'Discard all changes made after the current save point and revert to the previous save point.'}, {'kind': 'zh_cn', 'text': '丢弃当前存档点之后的所有修改，回退到上一个存档点。'}]),
    details=_([{'kind': 'en', 'text': 'Call bookedit\'s "rollback to checkpoint" to discard all changes after the last checkpoint; a checkpoint can first be created using book.checkpoint().'}, {'kind': 'zh_cn', 'text': '调用 bookedit 的「回退到存档点」，丢弃上一个存档点之后的所有修改；可先用 book.checkpoint() 创建存档点。'}]),
    signature='book.rewind() -> None',
    returns=_([{'kind': 'en', 'text': 'No return value (None).'}, {'kind': 'zh_cn', 'text': '无返回值（None）。'}]),
    returns_type='None',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found. Throws IdeError if the book is not open.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。'}]),
    example='book.rewind()',
    keywords=('回退', 'rewind'),
    modifies=True,
)

def book_rewind():
    require_container()
    boss = require_boss()
    boss.rewind_savepoint()
    # rewind_savepoint 只切换内部容器，不会刷新编辑器/文件列表；这里补一次界面同步
    try:
        runtime.sync_gui(boss, mark_modified=False)
    except Exception:
        pass


@function(
    'book.path', _([{'kind': 'en', 'text': 'Book file path'}, {'kind': 'zh_cn', 'text': '书籍文件路径'}]),
    _([{'kind': 'en', 'text': 'Returns the file path (or unpacking folder path) of the current book on disk.'}, {'kind': 'zh_cn', 'text': '返回当前书籍在磁盘上的文件路径（或解包文件夹路径）。'}]),
    details=_([{'kind': 'en', 'text': 'Directly read the path_to_ebook of the current book container; when opening a folder from an unpacked folder, return the folder path. Throw IdeError if no book is open.'}, {'kind': 'zh_cn', 'text': '直接读取当前书籍容器的 path_to_ebook；解包文件夹打开时返回文件夹路径。没有打开书籍时抛出 IdeError。'}]),
    signature='book.path() -> str',
    returns=_([{'kind': 'en', 'text': 'Absolute path.'}, {'kind': 'zh_cn', 'text': '绝对路径。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open.'}, {'kind': 'zh_cn', 'text': '未打开书籍时抛出 IdeError。'}]),
    example='print(book.path())',
    keywords=('路径', 'path'),
)

def book_path():
    c = require_container()
    return os.path.abspath(c.path_to_ebook) if c.path_to_ebook else ''


@function(
    'book.reorder_spine', _([{'kind': 'en', 'text': 'Adjust reading order (rearrange spine)'}, {'kind': 'zh_cn', 'text': '调整阅读顺序（重排 spine）'}]),
    _([{'kind': 'en', 'text': 'Move specified files in the book to the front of the spine in the given order, keeping the relative order of the remaining files unchanged.'}, {'kind': 'zh_cn', 'text': '把指定的书内文件按给定顺序移到 spine 前面，其余文件保持原有相对顺序。'}]),
    details=(
        _([{'kind': 'en', 'text': "Pass in a list of file names (it can list only some files) to reorder the spine according to the list; files not listed will follow in their original order, and the linear reading (linear) markers remain unchanged. This is equivalent to the 'Adjust Book Reading Order' function, which will first submit all editor changes and create a checkpoint. If the passed-in list is already consistent with the current spine order, no modifications will be made."}, {'kind': 'zh_cn', 'text': '传入一个文件名列表（可只列部分文件），按列表顺序重排 spine；未列出的文件按原顺序排在其后，linear（线性阅读）标记保持不变。相当于「调整书籍阅读顺序」功能，会先提交所有编辑器修改并创建存档点。\n如果传入的列表已经与当前 spine 顺序一致，则不做任何修改。'}])),
    signature='book.reorder_spine(names: list[str]) -> list[str]',
    params=[Param('names', 'list[str]', _([{'kind': 'en', 'text': 'List of in-book filenames that you want to appear first (or arranged in this order).'}, {'kind': 'zh_cn', 'text': '希望排在前面（或按此顺序排列）的书内文件名列表。'}]))],
    returns=_([{'kind': 'en', 'text': 'Reordered spine file name list (reading order).'}, {'kind': 'zh_cn', 'text': '重排后的 spine 文件名列表（阅读顺序）。'}]),
    returns_type='list[str]',
    raises=_([{'kind': 'en', 'text': 'Raises IdeError if no book is open, the filename is not in the spine, or the file does not exist.'}, {'kind': 'zh_cn', 'text': '未打开书籍、文件名不在 spine 中或文件不存在时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': '# Put the cover page and copyright page at the very front\norder = book.reorder_spine(["OEBPS/text/cover.xhtml", "OEBPS/text/copyright.xhtml"])\nprint(order[:3])'}, {'kind': 'zh_cn', 'text': '# 把封面页和版权页排到最前面\norder = book.reorder_spine(["OEBPS/text/cover.xhtml", "OEBPS/text/copyright.xhtml"])\nprint(order[:3])'}]),
    modifies=True,
    keywords=('spine', '顺序', '阅读顺序', 'reorder', '重排', '章节'),
)

def book_reorder_spine(names):
    boss = require_boss()
    c = require_container()
    if names is None:
        raise IdeError(_([{'kind': 'en', 'text': 'book.reorder_spine A list of filenames must be provided'}, {'kind': 'zh_cn', 'text': 'book.reorder_spine 需要传入文件名列表'}]))
    if isinstance(names, str):
        names = [names]
    current = list(c.spine_names)
    current_names = [n for n, _linear in current]
    linear_map = {n: linear for n, linear in current}
    if not current_names:
        raise IdeError(_([{'kind': 'en', 'text': 'The spine of the current book is empty and cannot be rearranged.'}, {'kind': 'zh_cn', 'text': '当前书籍的 spine 为空，无法重排'}]))
    wanted = []
    seen = set()
    for raw in names:
        n = runtime.resolve_name(c, raw)
        if n not in linear_map:
            raise IdeError(_([{'kind': 'en', 'text': 'File is not in the reading order (spine): %s'}, {'kind': 'zh_cn', 'text': '文件不在阅读顺序（spine）中：%s'}]) % raw)
        if n in seen:
            continue
        wanted.append(n)
        seen.add(n)
    new_order = wanted + [n for n in current_names if n not in seen]
    if new_order == current_names:
        return list(new_order)
    items = [(n, linear_map[n]) for n in new_order]
    boss.commit_all_editors_to_container()
    # reorder_spine 内部会创建存档点、更新 spine、重建文件列表并同步 OPF 编辑器，
    # 不需要再调用 runtime.sync_gui()（那会重复刷新且可能覆盖编辑器内容）。
    boss.reorder_spine(items)
    return list(new_order)
