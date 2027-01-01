#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
书内文件函数库（命名空间 ``files``）。

对书籍容器内的文件进行读写：读取源码、写入内容、添加新文件、删除文件、
重命名文件。所有会修改书籍的函数都会自动刷新 bookedit 界面并标记为未保存。
"""

from __future__ import absolute_import, division, print_function, unicode_literals
from ..i18n import _

from .. import runtime
from ..registry import Param, function, register_group
from ..runtime import IdeError, require_boss, require_container

register_group(
    'files', _([{'kind': 'en', 'text': 'File read/write'}, {'kind': 'zh_cn', 'text': '文件读写'}]),
    _([{'kind': 'en', 'text': 'Read and write text files inside the book (HTML/CSS/OPF…), add/delete/rename files inside the book.'}, {'kind': 'zh_cn', 'text': '读取和写入书籍内部的文本文件（HTML/CSS/OPF…）、添加/删除/重命名书内文件。'}]))


def _resolve(name):
    c = require_container()
    name = runtime.resolve_name(c, name)
    if not c.has_name(name):
        raise IdeError(_([{'kind': 'en', 'text': 'The file does not exist in the book: %s (you can use book.files() to view all files)'}, {'kind': 'zh_cn', 'text': '书内文件不存在：%s（可用 book.files() 查看全部文件）'}]) % name)
    return c, name


@function(
    'files.read', _([{'kind': 'en', 'text': 'Read file text inside the book'}, {'kind': 'zh_cn', 'text': '读取书内文件文本'}]),
    _([{'kind': 'en', 'text': 'Read the entire content of a specific text file in the book (HTML, CSS, OPF, etc.).'}, {'kind': 'zh_cn', 'text': '读取书内某个文本文件（HTML、CSS、OPF 等）的全部内容。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Read a specified file from the book container and return text (UTF-8 decoding). Supports passing internal standardized names (e.g., "OEBPS/text/ch1.xhtml") and case-insensitive fuzzy matching. If the file is being edited but not yet saved, the read content will be the committed content from the container; to read the latest text in the editor, use editor.text().'}, {'kind': 'zh_cn', 'text': '从书籍容器中读取指定文件并返回文本（UTF-8 解码）。支持传入书内规范名（如 "OEBPS/text/ch1.xhtml"），也支持大小写不敏感的模糊匹配。如果该文件正在编辑器中被修改但尚未保存，读取的是容器中已提交的内容；如需读取编辑器里的最新文本请使用 editor.text()。'}])),
    signature='files.read(name: str) -> str',
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'File name in the book, for example "OEBPS/chapter1.xhtml".'}, {'kind': 'zh_cn', 'text': '书内文件名，例如 "OEBPS/chapter1.xhtml"。'}]))],
    returns=_([{'kind': 'en', 'text': 'Text content of the file.'}, {'kind': 'zh_cn', 'text': '文件的文本内容。'}]),
    returns_type='str',
    example=_([{'kind': 'en', 'text': 'html = files.read("OEBPS/chapter1.xhtml")\nprint(len(html), "characters")'}, {'kind': 'zh_cn', 'text': 'html = files.read("OEBPS/chapter1.xhtml")\nprint(len(html), "个字符")'}]),
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if the file does not exist.'}, {'kind': 'zh_cn', 'text': '文件不存在时抛出 IdeError。'}]),
    keywords=('读取', 'read', '内容', 'HTML'),
)

def files_read(name):
    c, name = _resolve(name)
    data = c.raw_data(name)
    if isinstance(data, str):
        return data
    # 容器自带编码检测（可识别 UTF-16/GBK/XML 声明等），优先使用它
    try:
        if hasattr(c, 'decode'):
            return c.decode(data)
    except Exception:
        pass
    try:
        return data.decode('utf-8')
    except UnicodeDecodeError:
        raise IdeError(_([{'kind': 'en', 'text': 'The file %s in the book is not a decodable text file; please use files.read_bytes() to read binary content instead.'}, {'kind': 'zh_cn', 'text': '书内文件 %s 不是可解码的文本文件，请改用 files.read_bytes() 读取二进制内容'}]) % name)


@function(
    'files.read_bytes', _([{'kind': 'en', 'text': 'Read file bytes inside the book'}, {'kind': 'zh_cn', 'text': '读取书内文件字节'}]),
    _([{'kind': 'en', 'text': 'Read a book file in byte form (suitable for images, fonts, and other binary files).'}, {'kind': 'zh_cn', 'text': '以字节形式读取书内文件（适用于图片、字体等二进制文件）。'}]),
    details=_([{'kind': 'en', 'text': 'Read in binary, do not perform text decoding, suitable for images, fonts, and other non-text files; throws IdeError if the file does not exist.'}, {'kind': 'zh_cn', 'text': '按二进制读取，不做文本解码，适合图片、字体等非文本文件；文件不存在时抛出 IdeError。'}]),
    signature='files.read_bytes(name: str) -> bytes',
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'File name in the book.'}, {'kind': 'zh_cn', 'text': '书内文件名。'}]))],
    returns=_([{'kind': 'en', 'text': 'Original bytes of the file.'}, {'kind': 'zh_cn', 'text': '文件的原始字节。'}]),
    returns_type='bytes',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open or the file in the book does not exist.'}, {'kind': 'zh_cn', 'text': '未打开书籍或书内文件不存在时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'raw = files.read_bytes("OEBPS/images/cover.jpg")\nprint(len(raw), "bytes")'}, {'kind': 'zh_cn', 'text': 'raw = files.read_bytes("OEBPS/images/cover.jpg")\nprint(len(raw), "字节")'}]),
    keywords=('读取', 'bytes', '二进制', '图片'),
)

def files_read_bytes(name):
    c, name = _resolve(name)
    return c.raw_data(name, decode=False)


@function(
    'files.write', _([{'kind': 'en', 'text': 'Write to book file'}, {'kind': 'zh_cn', 'text': '写入书内文件'}]),
    _([{'kind': 'en', 'text': 'Overwrite an existing text file in the book with the given text.'}, {'kind': 'zh_cn', 'text': '用给定文本覆盖书内某个已存在的文本文件。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Write text content into a specified file within the book (overwriting the original content), then automatically refresh bookedit’s file list, open editors, and preview. Before writing, any uncommitted changes in the editor will be automatically committed into the container to prevent overwriting each other. Commonly used for batch modifications of HTML/CSS before writing back.'}, {'kind': 'zh_cn', 'text': '把文本内容写入书内指定文件（覆盖原内容），然后自动刷新 bookedit 的文件列表、已打开的编辑器和预览。写入前会自动把编辑器中未提交的修改提交进容器，避免互相覆盖。常用于批量修改 HTML/CSS 后写回。'}])),
    signature='files.write(name: str, text: str) -> str',
    params=[
        Param('name', 'str', _([{'kind': 'en', 'text': 'File name in the book.'}, {'kind': 'zh_cn', 'text': '书内文件名。'}])),
        Param('text', 'str', _([{'kind': 'en', 'text': 'New file content (text).'}, {'kind': 'zh_cn', 'text': '新的文件内容（文本）。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'Message indicating successful write.'}, {'kind': 'zh_cn', 'text': '写入成功的提示信息。'}]),
    returns_type='str',
    example=_([{'kind': 'en', 'text': 'html = files.read("OEBPS/ch1.xhtml")\nhtml = html.replace("old word", "new word")\nfiles.write("OEBPS/ch1.xhtml", html)'}, {'kind': 'zh_cn', 'text': 'html = files.read("OEBPS/ch1.xhtml")\nhtml = html.replace("旧词", "新词")\nfiles.write("OEBPS/ch1.xhtml", html)'}]),
    raises=_([{'kind': 'en', 'text': 'Writing empty content or a file that is not a text type may throw IdeError.'}, {'kind': 'zh_cn', 'text': '写入空内容或文件不是文本类型时可能抛出 IdeError。'}]),
    modifies=True,
    keywords=('写入', 'write', '修改', '保存'),
)

def files_write(name, text):
    boss = require_boss()
    c, name = _resolve(name)
    if isinstance(text, bytes):
        data = text
    else:
        data = str(text).encode('utf-8')
    boss.commit_all_editors_to_container()
    # 不直接覆盖编辑器打开的文件：先关闭编辑器再写，避免后续冲突
    if name in runtime.get_editors():
        boss.close_editor(name)
    with c.open(name, 'wb') as f:
        f.write(data)
    runtime.invalidate_cache(c, name)
    runtime.sync_gui(boss)
    return _([{'kind': 'en', 'text': 'Written %s (%d bytes)'}, {'kind': 'zh_cn', 'text': '已写入 %s（%d 字节）'}]) % (name, len(data))


@function(
    'files.add', _([{'kind': 'en', 'text': 'Add new file'}, {'kind': 'zh_cn', 'text': '添加新文件'}]),
    _([{'kind': 'en', 'text': 'Add a new file to the book (HTML/CSS/images, etc.).'}, {'kind': 'zh_cn', 'text': '在书籍中添加一个新文件（HTML/CSS/图片等）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Use the container s file-adding interface in bookedit: it automatically writes the file content and registers it in the OPF manifest. If the new file is an HTML document, it will also automatically set the spine (reading order) so that the new file comes after the page currently being edited. Finally, the new file will be opened automatically (the opennewfile option opens it by default). If the file already exists, an error will be thrown, but you can pass overwrite=True to replace the existing file.'}, {'kind': 'zh_cn', 'text': '调用 bookedit 的容器添加文件接口：自动写入文件内容并在 OPF manifest 中登记；如果新文件是 HTML 文档，还会自动设置 spine（阅读顺序），使新文件放置于上一个正在编辑的页面之后。最后将会自动打开新文件(opennewfile 选项默认打开)。文件已存在时会抛出错误，可传入 overwrite=True 覆盖已有文件。'}])),
    signature='files.add(name: str, content: str | bytes = "", media_type: str = None, overwrite: bool = False, opennewfile: bool = True) -> str',
    params=[
        Param('name', 'str', _([{'kind': 'en', 'text': 'The in-book name of the new file, e.g., "OEBPS/new_chapter.xhtml".'}, {'kind': 'zh_cn', 'text': '新文件的书内名称，例如 "OEBPS/new_chapter.xhtml"。'}])),
        Param('content', 'str | bytes', _([{'kind': 'en', 'text': 'File content, default empty string.'}, {'kind': 'zh_cn', 'text': '文件内容，默认空字符串。'}]), default='', required=False),
        Param('media_type', 'str', _([{'kind': 'en', 'text': 'MIME type, default inferred according to the extension (.xhtml -> application/xhtml xml).'}, {'kind': 'zh_cn', 'text': 'MIME 类型，默认根据扩展名推断（.xhtml -> application/xhtml+xml）。'}]), default=None, required=False),
        Param('overwrite', 'bool', _([{'kind': 'en', 'text': 'Whether to overwrite if file exists.'}, {'kind': 'zh_cn', 'text': '文件已存在时是否覆盖。'}]), default=False, required=False),
        Param('opennewfile', 'bool', _([{'kind': 'en', 'text': 'Whether to Open a new file in the editor.'}, {'kind': 'zh_cn', 'text': '是否在编辑器打开新文件。'}]), default=True, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'The actual file name after adding (or overwriting) in the book.'}, {'kind': 'zh_cn', 'text': '实际添加（或覆盖）后的书内文件名。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found. Throws IdeError if the book is not open or the target file already exists (and overwrite is not specified).'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。未打开书籍或目标文件已存在（未指定 overwrite）时也抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'files.add("OEBPS/chapter_new.xhtml", "<html><body><p>New Chapter</p></body></html>")\n# Specify a custom MIME type (for example, for images)\nfiles.add("OEBPS/images/notes.bin", b"\\x00\\x01", media_type="application/octet-stream")'}, {'kind': 'zh_cn', 'text': 'files.add("OEBPS/chapter_new.xhtml", "<html><body><p>新章节</p></body></html>")\n# 指定自定义 MIME 类型（例如给图片）\nfiles.add("OEBPS/images/notes.bin", b"\\x00\\x01", media_type="application/octet-stream")'}]),
    modifies=True,
    keywords=('添加', '新建', 'add', '文件', 'media_type'),
)

def files_add(name, content='', media_type=None, overwrite=False,opennewfile=True):
    boss = require_boss()
    c = require_container()
    name = runtime.normalize_name(name)
    if not name:
        raise IdeError(_([{'kind': 'en', 'text': 'files.add Requires in-book filename'}, {'kind': 'zh_cn', 'text': 'files.add 需要书内文件名'}]))
    boss.commit_all_editors_to_container()
    if isinstance(content, bytes):
        data = content
    else:
        data = str(content).encode('utf-8')
    if c.has_name(name):
        if not overwrite:
            raise IdeError(_([{'kind': 'en', 'text': 'A file with the same name already exists in the book: %s (can pass overwrite=True to overwrite, or use files.write).'}, {'kind': 'zh_cn', 'text': '书内已存在同名文件：%s（可传 overwrite=True 覆盖，或使用 files.write）'}]) % name)
        with c.open(name, 'wb') as f:
            f.write(data)
        runtime.invalidate_cache(c, name)
        _update_manifest_media_type(c, name, media_type)
        runtime.sync_gui(boss)
        return name
    if c.has_name_case_insensitive(name):
        if not overwrite:
            raise IdeError(_([{'kind': 'en', 'text': 'A file with the same name but different case already exists in the book: %s'}, {'kind': 'zh_cn', 'text': '书内已存在大小写不同的同名文件：%s'}]) % name)
        # 复用已有文件（保持其规范名）
        for existing in c.name_path_map:
            if existing.lower() == name.lower():
                name = existing
                break
        with c.open(name, 'wb') as f:
            f.write(data)
        runtime.invalidate_cache(c, name)
        _update_manifest_media_type(c, name, media_type)
        runtime.sync_gui(boss)
        return name
    added = boss.do_add_file(name, data, edit_file=False)
    c = require_container()
    if media_type and _update_manifest_media_type(c, added, media_type):
        runtime.sync_gui(boss)
    if opennewfile and _is_html_name(added):
        boss.edit_file_requested(added)
    return added

def _is_html_name(name):
    """判断书内文件名是否以 .htm / .html / .xhtml 结尾（不区分大小写）。"""
    if not name:
        return False
    low = str(name).lower()
    return low.endswith(('.htm', '.html', '.xhtml'))

def _update_manifest_media_type(c, name, media_type):
    """更新容器中某个文件在 mime_map 与 OPF manifest 里的 media-type。"""
    if not media_type:
        return False
    changed = False
    if c.mime_map.get(name) != media_type:
        c.mime_map[name] = media_type
        changed = True
    try:
        for item in c.opf_xpath('//opf:manifest/opf:item[@href]'):
            try:
                target = c.href_to_name(item.get('href'), c.opf_name)
            except Exception:
                continue
            if target == name and item.get('media-type') != media_type:
                item.set('media-type', media_type)
                changed = True
    except Exception:
        pass
    if changed:
        try:
            c.dirty(c.opf_name)
        except Exception:
            pass
    return changed




@function(
    'files.delete', _([{'kind': 'en', 'text': 'Delete a file in the book'}, {'kind': 'zh_cn', 'text': '删除书内文件'}]),
    _([{'kind': 'en', 'text': 'Delete one or more files from the book (also updates OPF manifest/spine and table of contents).'}, {'kind': 'zh_cn', 'text': '从书籍中删除一个或多个文件（同时更新 OPF manifest/spine 和目录）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Deletion will automatically remove references in the OPF manifest/spine, update the table of contents references, close any open editors, and refresh the file list. Note: OPF, NCX, and other mandatory files cannot be deleted.'}, {'kind': 'zh_cn', 'text': '删除会自动移除 OPF manifest/spine 中的引用、更新目录引用、关闭已打开的编辑器，并刷新文件列表。注意：无法删除 OPF、NCX 等必须保留的文件。'}])),
    signature='files.delete(*names: str) -> list[str]',
    params=[Param('names', 'str', _([{'kind': 'en', 'text': 'One or more book file names to delete.'}, {'kind': 'zh_cn', 'text': '要删除的一个或多个书内文件名。'}]))],
    returns=_([{'kind': 'en', 'text': 'List of files actually deleted.'}, {'kind': 'zh_cn', 'text': '实际删除的文件名列表。'}]),
    returns_type='list[str]',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found. Throws IdeError if the book is not open.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。'}]),
    example='files.delete("OEBPS/old.xhtml")',
    modifies=True,
    keywords=('删除', 'delete', '移除'),
)

def files_delete(*names):
    boss = require_boss()
    c = require_container()
    if not names:
        raise IdeError(_([{'kind': 'en', 'text': 'files.delete At least one filename is required'}, {'kind': 'zh_cn', 'text': 'files.delete 需要至少一个文件名'}]))
    boss.commit_all_editors_to_container()
    c = require_container()
    targets = []
    for raw in names:
        n = runtime.resolve_name(c, raw)
        if not c.has_name(n):
            raise IdeError(_([{'kind': 'en', 'text': 'The file does not exist in the book: %s'}, {'kind': 'zh_cn', 'text': '书内文件不存在：%s'}]) % raw)
        if n in getattr(c, 'names_that_must_not_be_removed', ()):
            raise IdeError(_([{'kind': 'en', 'text': 'File %s is a required book file and cannot be deleted'}, {'kind': 'zh_cn', 'text': '文件 %s 是书籍必需文件，不能删除'}]) % n)
        if n not in targets:
            targets.append(n)
    target_set = set(targets)
    spine_names = {n for n, _l in c.spine_names}
    spine_removals = [(n, n in target_set) for n, _l in c.spine_names]
    other_removals = {n for n in targets if n not in spine_names}
    # 直接调用 boss.delete_requested（它内部会加存档点并刷新界面）
    boss.delete_requested(spine_removals, other_removals)
    return targets


@function(
    'files.rename', _([{'kind': 'en', 'text': 'Rename a file inside the book'}, {'kind': 'zh_cn', 'text': '重命名书内文件'}]),
    _([{'kind': 'en', 'text': 'Rename a file inside the book and automatically update all links pointing to it.'}, {'kind': 'zh_cn', 'text': '重命名书内文件，并自动更新所有指向它的链接。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Call calibre’s rename_files to update all links (href/src, etc.) referencing the file in the book, and simultaneously update the names of open editors.'}, {'kind': 'zh_cn', 'text': '调用 calibre 的 rename_files，会更新书籍内所有引用该文件的链接（href/src 等），同时同步更新已打开的编辑器名称。'}])),
    signature='files.rename(old_name: str, new_name: str) -> str',
    params=[
        Param('old_name', 'str', _([{'kind': 'en', 'text': 'Original filename in the book.'}, {'kind': 'zh_cn', 'text': '原书内文件名。'}])),
        Param('new_name', 'str', _([{'kind': 'en', 'text': 'New in-book file name.'}, {'kind': 'zh_cn', 'text': '新的书内文件名。'}])),
    ],
    returns=_([{'kind': 'en', 'text': 'New in-book file name.'}, {'kind': 'zh_cn', 'text': '新的书内文件名。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError if bookedit main window is not found. Throws IdeError if the book is not open.'}, {'kind': 'zh_cn', 'text': '未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。'}]),
    example='files.rename("OEBPS/ch1.xhtml", "OEBPS/chapter_01.xhtml")',
    modifies=True,
    keywords=('重命名', 'rename', '改名'),
)

def files_rename(old_name, new_name):
    boss = require_boss()
    c = require_container()
    old_name = runtime.resolve_name(c, old_name)
    new_name = runtime.normalize_name(new_name)
    if not c.has_name(old_name):
        raise IdeError(_([{'kind': 'en', 'text': 'The file does not exist in the book: %s'}, {'kind': 'zh_cn', 'text': '书内文件不存在：%s'}]) % old_name)
    if not new_name:
        raise IdeError(_([{'kind': 'en', 'text': 'The new file name cannot be empty.'}, {'kind': 'zh_cn', 'text': '新文件名不能为空'}]))
    if old_name == new_name:
        return new_name
    if new_name in getattr(c, 'names_that_must_not_be_changed', ()):
        raise IdeError(_([{'kind': 'en', 'text': 'File %s is a required book file and cannot be renamed'}, {'kind': 'zh_cn', 'text': '文件 %s 是书籍必需文件，不能重命名'}]) % new_name)
    if c.has_name(new_name) and new_name.lower() != old_name.lower():
        raise IdeError(_([{'kind': 'en', 'text': 'The target file already exists in the book: %s'}, {'kind': 'zh_cn', 'text': '书内已存在目标文件：%s'}]) % new_name)
    if c.has_name_case_insensitive(new_name) and new_name.lower() != old_name.lower():
        raise IdeError(_([{'kind': 'en', 'text': 'A target file with different case already exists in the book: %s'}, {'kind': 'zh_cn', 'text': '书内已存在大小写不同的目标文件：%s'}]) % new_name)
    from calibre.ebooks.oeb.polish.replace import rename_files
    # 注意：add_savepoint 会克隆并替换当前容器，必须在它之后再取容器
    boss.add_savepoint(_([{'kind': 'en', 'text': 'Rename file %s -> %s'}, {'kind': 'zh_cn', 'text': '重命名文件 %s -> %s'}]) % (old_name, new_name))
    c = require_container()
    try:
        rename_files(c, {old_name: new_name})
    except Exception as e:
        try:
            boss.rewind_savepoint()
        except Exception:
            pass
        raise IdeError(_([{'kind': 'en', 'text': 'Rename failed: %s'}, {'kind': 'zh_cn', 'text': '重命名失败：%s'}]) % e)
    boss.set_modified()
    # 同步编辑器名称与界面
    eds = runtime.get_editors()
    if old_name in eds:
        eds[new_name] = ed = eds.pop(old_name)
        try:
            ed.change_document_name(new_name)
            boss.gui.central.rename_editor(ed, new_name)
        except Exception:
            pass
    runtime.sync_gui(boss)
    return new_name


@function(
    'files.mime_type', _([{'kind': 'en', 'text': 'File media type'}, {'kind': 'zh_cn', 'text': '文件媒体类型'}]),
    _([{'kind': 'en', 'text': 'Returns the MIME type of the file within the book.'}, {'kind': 'zh_cn', 'text': '返回书内文件的 MIME 类型。'}]),
    details=_([{'kind': 'en', 'text': 'Read the MIME type of the file in the container mime_map; throws IdeError if the file does not exist.'}, {'kind': 'zh_cn', 'text': '读取容器 mime_map 中该文件的 MIME 类型；文件不存在时抛出 IdeError。'}]),
    signature='files.mime_type(name: str) -> str',
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'File name in the book.'}, {'kind': 'zh_cn', 'text': '书内文件名。'}]))],
    returns=_([{'kind': 'en', 'text': 'MIME type string, e.g., "application/xhtml xml".'}, {'kind': 'zh_cn', 'text': 'MIME 类型字符串，如 "application/xhtml+xml"。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open or the file in the book does not exist.'}, {'kind': 'zh_cn', 'text': '未打开书籍或书内文件不存在时抛出 IdeError。'}]),
    example='print(files.mime_type("OEBPS/ch1.xhtml"))',
    keywords=('mime', '类型'),
)

def files_mime_type(name):
    c, name = _resolve(name)
    return c.mime_map.get(name, '')


@function(
    'files.size', _([{'kind': 'en', 'text': 'File size'}, {'kind': 'zh_cn', 'text': '文件大小'}]),
    _([{'kind': 'en', 'text': 'Returns the byte size of the file within the book.'}, {'kind': 'zh_cn', 'text': '返回书内文件的字节大小。'}]),
    details=_([{'kind': 'en', 'text': "Count the original byte size through the container's filesize (not decoded), and throw IdeError if the file does not exist."}, {'kind': 'zh_cn', 'text': '通过容器的 filesize 统计原始字节数（未解码），文件不存在时抛出 IdeError。'}]),
    signature='files.size(name: str) -> int',
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'File name in the book.'}, {'kind': 'zh_cn', 'text': '书内文件名。'}]))],
    returns=_([{'kind': 'en', 'text': 'File byte count.'}, {'kind': 'zh_cn', 'text': '文件字节数。'}]),
    returns_type='int',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open or the file in the book does not exist.'}, {'kind': 'zh_cn', 'text': '未打开书籍或书内文件不存在时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'print(files.size("OEBPS/ch1.xhtml"), "bytes")'}, {'kind': 'zh_cn', 'text': 'print(files.size("OEBPS/ch1.xhtml"), "字节")'}]),
    keywords=('大小', 'size'),
)

def files_size(name):
    c, name = _resolve(name)
    return int(c.filesize(name))


@function(
    'files.abspath', _([{'kind': 'en', 'text': 'File disk path'}, {'kind': 'zh_cn', 'text': '文件磁盘路径'}]),
    _([{'kind': 'en', 'text': 'Returns the absolute disk path of the book file in the temporary unpacking directory.'}, {'kind': 'zh_cn', 'text': '返回书内文件在临时解包目录中的磁盘绝对路径。'}]),
    details=(
        _([{'kind': 'en', 'text': 'bookedit When editing a book, it will unpack the book into a temporary directory. This function returns the disk path corresponding to the specified file in the book. This path is usually only used for debugging or interacting with external tools. Do not modify the file directly; use files.write() or editor-related functions.'}, {'kind': 'zh_cn', 'text': 'bookedit 在编辑书籍时会把书籍解包到临时目录，本函数返回指定书内文件对应的磁盘路径。这个路径通常只用于调试或与外部工具交互，请勿直接修改文件，应使用 files.write() 或 editor 相关函数。'}])),
    signature='files.abspath(name: str) -> str',
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'File name in the book.'}, {'kind': 'zh_cn', 'text': '书内文件名。'}]))],
    returns=_([{'kind': 'en', 'text': 'Disk path string.'}, {'kind': 'zh_cn', 'text': '磁盘路径字符串。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open or the file in the book does not exist.'}, {'kind': 'zh_cn', 'text': '未打开书籍或书内文件不存在时抛出 IdeError。'}]),
    example='print(files.abspath("OEBPS/ch1.xhtml"))',
    keywords=('路径', 'abspath'),
)

def files_abspath(name):
    c, name = _resolve(name)
    return c.name_to_abspath(name)


@function(
    'files.exists', _([{'kind': 'en', 'text': 'Check if file exists'}, {'kind': 'zh_cn', 'text': '判断文件是否存在'}]),
    _([{'kind': 'en', 'text': 'Check if a file exists in the book (alias of book.exists).'}, {'kind': 'zh_cn', 'text': '判断书内文件是否存在（book.exists 的别名）。'}]),
    details=_([{'kind': 'en', 'text': 'Equivalent to book.exists, supports case-insensitive fuzzy matches; No exceptions thrown if the file does not exist.'}, {'kind': 'zh_cn', 'text': '与 book.exists 等价，支持大小写不敏感的模糊匹配；不会因文件不存在而抛异常。'}]),
    signature='files.exists(name: str) -> bool',
    params=[Param('name', 'str', _([{'kind': 'en', 'text': 'File name in the book.'}, {'kind': 'zh_cn', 'text': '书内文件名。'}]))],
    returns=_([{'kind': 'en', 'text': 'Returns True if exists.'}, {'kind': 'zh_cn', 'text': '存在返回 True。'}]),
    returns_type='bool',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the book is not open.'}, {'kind': 'zh_cn', 'text': '未打开书籍时抛出 IdeError。'}]),
    example=_([{'kind': 'en', 'text': 'if files.exists("OEBPS/ch1.xhtml"):\n    print("Exists")'}, {'kind': 'zh_cn', 'text': 'if files.exists("OEBPS/ch1.xhtml"):\n    print("存在")'}]),
    keywords=('存在', 'exists'),
)

def files_exists(name):
    c = require_container()
    return bool(c.has_name(runtime.resolve_name(c, name)))


@function(
    'files.copy', _([{'kind': 'en', 'text': 'Copy the file within the book'}, {'kind': 'zh_cn', 'text': '复制书内文件'}]),
    _([{'kind': 'en', 'text': 'Copy a specific file within the book as a new file (retaining the original MIME type).'}, {'kind': 'zh_cn', 'text': '把书内某个文件复制为一个新文件（保留原 MIME 类型）。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Read the raw bytes of the source file and call the logic for adding a file to write the new file. The MIME type of the new file is consistent with the source file (it will not be re-guessed based on the extension). If the new file name already exists, you need to pass in overwrite=True. Copying only duplicates the content itself and does not automatically copy the references to that file in the OPF (links need to be modified manually using the editor tool).'}, {'kind': 'zh_cn', 'text': '读取源文件的原始字节并调用添加文件逻辑写入新文件，新文件的 MIME 类型与源文件一致（不会按扩展名重新猜测）。如果新文件名已存在，需要传入 overwrite=True。\n复制只复制内容本身，不会自动复制 OPF 中对该文件的引用关系（链接需自行用 editor 工具修改）。'}])),
    signature='files.copy(name: str, new_name: str, overwrite: bool = False) -> str',
    params=[
        Param('name', 'str', _([{'kind': 'en', 'text': 'The file name within the book for the source file.'}, {'kind': 'zh_cn', 'text': '源文件的\u200b书内文件名。'}])),
        Param('new_name', 'str', _([{'kind': 'en', 'text': 'The in-book file name of the new file.'}, {'kind': 'zh_cn', 'text': '新文件的书内文件名。'}])),
        Param('overwrite', 'bool', _([{'kind': 'en', 'text': 'Whether to overwrite if the new file already exists.'}, {'kind': 'zh_cn', 'text': '新文件已存在时是否覆盖。'}]), default=False, required=False),
    ],
    returns=_([{'kind': 'en', 'text': 'The in-book file name of the new file.'}, {'kind': 'zh_cn', 'text': '新文件的书内文件名。'}]),
    returns_type='str',
    raises=_([{'kind': 'en', 'text': 'Throws IdeError when the source file does not exist, the book is not open, or the new file already exists (overwrite not specified).'}, {'kind': 'zh_cn', 'text': '源文件不存在、未打开书籍或新文件已存在（未指定 overwrite）时抛出 IdeError。'}]),
    example='files.copy("OEBPS/text/ch1.xhtml", "OEBPS/text/ch1_copy.xhtml")\nprint(files.exists("OEBPS/text/ch1_copy.xhtml"))',
    modifies=True,
    keywords=('复制', 'copy', '副本', '文件'),
)

def files_copy(name, new_name, overwrite=False):
    c, name = _resolve(name)
    new_name = runtime.normalize_name(new_name)
    if not new_name:
        raise IdeError(_([{'kind': 'en', 'text': 'files.copy A new filename is required'}, {'kind': 'zh_cn', 'text': 'files.copy 需要新的文件名'}]))
    if c.has_name(new_name) and not overwrite:
        raise IdeError(_([{'kind': 'en', 'text': 'A file with the same name already exists in the book: %s (can pass overwrite=True to overwrite).'}, {'kind': 'zh_cn', 'text': '书内已存在同名文件：%s（可传 overwrite=True 覆盖）'}]) % new_name)
    data = c.raw_data(name, decode=False)
    mt = c.mime_map.get(name, '')
    return files_add(new_name, data, media_type=mt or None, overwrite=overwrite)
