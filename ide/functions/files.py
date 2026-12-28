#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
书内文件函数库（命名空间 ``files``）。

对书籍容器内的文件进行读写：读取源码、写入内容、添加新文件、删除文件、
重命名文件。所有会修改书籍的函数都会自动刷新 bookedit 界面并标记为未保存。
"""

from __future__ import absolute_import, division, print_function, unicode_literals

from .. import runtime
from ..registry import Param, function, register_group
from ..runtime import IdeError, require_boss, require_container

register_group(
    'files', '文件读写',
    '读取和写入书籍内部的文本文件（HTML/CSS/OPF…）、添加/删除/重命名书内文件。')


def _resolve(name):
    c = require_container()
    name = runtime.resolve_name(c, name)
    if not c.has_name(name):
        raise IdeError('书内文件不存在：%s（可用 book.files() 查看全部文件）' % name)
    return c, name


@function(
    'files.read', '读取书内文件文本',
    '读取书内某个文本文件（HTML、CSS、OPF 等）的全部内容。',
    details=(
        '从书籍容器中读取指定文件并返回文本（UTF-8 解码）。'
        '支持传入书内规范名（如 "OEBPS/text/ch1.xhtml"），也支持大小写不敏感的模糊匹配。'
        '如果该文件正在编辑器中被修改但尚未保存，读取的是容器中已提交的内容；'
        '如需读取编辑器里的最新文本请使用 editor.text()。'),
    signature='files.read(name: str) -> str',
    params=[Param('name', 'str', '书内文件名，例如 "OEBPS/chapter1.xhtml"。')],
    returns='文件的文本内容。',
    returns_type='str',
    example='html = files.read("OEBPS/chapter1.xhtml")\nprint(len(html), "个字符")',
    raises='文件不存在时抛出 IdeError。',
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
        raise IdeError('书内文件 %s 不是可解码的文本文件，请改用 files.read_bytes() 读取二进制内容' % name)


@function(
    'files.read_bytes', '读取书内文件字节',
    '以字节形式读取书内文件（适用于图片、字体等二进制文件）。',
    details='按二进制读取，不做文本解码，适合图片、字体等非文本文件；文件不存在时抛出 IdeError。',
    signature='files.read_bytes(name: str) -> bytes',
    params=[Param('name', 'str', '书内文件名。')],
    returns='文件的原始字节。',
    returns_type='bytes',
    raises='未打开书籍或书内文件不存在时抛出 IdeError。',
    example='raw = files.read_bytes("OEBPS/images/cover.jpg")\nprint(len(raw), "字节")',
    keywords=('读取', 'bytes', '二进制', '图片'),
)

def files_read_bytes(name):
    c, name = _resolve(name)
    return c.raw_data(name, decode=False)


@function(
    'files.write', '写入书内文件',
    '用给定文本覆盖书内某个已存在的文本文件。',
    details=(
        '把文本内容写入书内指定文件（覆盖原内容），然后自动刷新 bookedit 的文件列表、'
        '已打开的编辑器和预览。写入前会自动把编辑器中未提交的修改提交进容器，'
        '避免互相覆盖。常用于批量修改 HTML/CSS 后写回。'),
    signature='files.write(name: str, text: str) -> str',
    params=[
        Param('name', 'str', '书内文件名。'),
        Param('text', 'str', '新的文件内容（文本）。'),
    ],
    returns='写入成功的提示信息。',
    returns_type='str',
    example='html = files.read("OEBPS/ch1.xhtml")\nhtml = html.replace("旧词", "新词")\nfiles.write("OEBPS/ch1.xhtml", html)',
    raises='写入空内容或文件不是文本类型时可能抛出 IdeError。',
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
    return '已写入 %s（%d 字节）' % (name, len(data))


@function(
    'files.add', '添加新文件',
    '在书籍中添加一个新文件（HTML/CSS/图片等）。',
    details=(
        '调用 bookedit 的容器添加文件接口：自动写入文件内容并在 OPF manifest 中登记；'
        '如果新文件是 HTML 文档，还会自动加入 spine（阅读顺序）末尾。'
        '文件已存在时会抛出错误，可传入 overwrite=True 覆盖已有文件。'),
    signature='files.add(name: str, content: str | bytes = "", media_type: str = None, overwrite: bool = False) -> str',
    params=[
        Param('name', 'str', '新文件的书内名称，例如 "OEBPS/new_chapter.xhtml"。'),
        Param('content', 'str | bytes', '文件内容，默认空字符串。', default='', required=False),
        Param('media_type', 'str', 'MIME 类型，默认根据扩展名推断（.xhtml -> application/xhtml+xml）。', default=None, required=False),
        Param('overwrite', 'bool', '文件已存在时是否覆盖。', default=False, required=False),
    ],
    returns='实际添加（或覆盖）后的书内文件名。',
    returns_type='str',
    raises='未找到 bookedit 主窗口时抛出 IdeError。未打开书籍或目标文件已存在（未指定 overwrite）时也抛出 IdeError。',
    example='files.add("OEBPS/chapter_new.xhtml", "<html><body><p>新章节</p></body></html>")\n# 指定自定义 MIME 类型（例如给图片）\nfiles.add("OEBPS/images/notes.bin", b"\\x00\\x01", media_type="application/octet-stream")',
    modifies=True,
    keywords=('添加', '新建', 'add', '文件', 'media_type'),
)

def files_add(name, content='', media_type=None, overwrite=False):
    boss = require_boss()
    c = require_container()
    name = runtime.normalize_name(name)
    if not name:
        raise IdeError('files.add 需要书内文件名')
    boss.commit_all_editors_to_container()
    if isinstance(content, bytes):
        data = content
    else:
        data = str(content).encode('utf-8')
    if c.has_name(name):
        if not overwrite:
            raise IdeError('书内已存在同名文件：%s（可传 overwrite=True 覆盖，或使用 files.write）' % name)
        with c.open(name, 'wb') as f:
            f.write(data)
        runtime.invalidate_cache(c, name)
        _update_manifest_media_type(c, name, media_type)
        runtime.sync_gui(boss)
        return name
    if c.has_name_case_insensitive(name):
        if not overwrite:
            raise IdeError('书内已存在大小写不同的同名文件：%s' % name)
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
    return added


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
    'files.delete', '删除书内文件',
    '从书籍中删除一个或多个文件（同时更新 OPF manifest/spine 和目录）。',
    details=(
        '删除会自动移除 OPF manifest/spine 中的引用、更新目录引用、关闭已打开的编辑器，'
        '并刷新文件列表。注意：无法删除 OPF、NCX 等必须保留的文件。'),
    signature='files.delete(*names: str) -> list[str]',
    params=[Param('names', 'str', '要删除的一个或多个书内文件名。')],
    returns='实际删除的文件名列表。',
    returns_type='list[str]',
    raises='未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。',
    example='files.delete("OEBPS/old.xhtml")',
    modifies=True,
    keywords=('删除', 'delete', '移除'),
)

def files_delete(*names):
    boss = require_boss()
    c = require_container()
    if not names:
        raise IdeError('files.delete 需要至少一个文件名')
    boss.commit_all_editors_to_container()
    c = require_container()
    targets = []
    for raw in names:
        n = runtime.resolve_name(c, raw)
        if not c.has_name(n):
            raise IdeError('书内文件不存在：%s' % raw)
        if n in getattr(c, 'names_that_must_not_be_removed', ()):
            raise IdeError('文件 %s 是书籍必需文件，不能删除' % n)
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
    'files.rename', '重命名书内文件',
    '重命名书内文件，并自动更新所有指向它的链接。',
    details=(
        '调用 calibre 的 rename_files，会更新书籍内所有引用该文件的链接（href/src 等），'
        '同时同步更新已打开的编辑器名称。'),
    signature='files.rename(old_name: str, new_name: str) -> str',
    params=[
        Param('old_name', 'str', '原书内文件名。'),
        Param('new_name', 'str', '新的书内文件名。'),
    ],
    returns='新的书内文件名。',
    returns_type='str',
    raises='未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。',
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
        raise IdeError('书内文件不存在：%s' % old_name)
    if not new_name:
        raise IdeError('新文件名不能为空')
    if old_name == new_name:
        return new_name
    if new_name in getattr(c, 'names_that_must_not_be_changed', ()):
        raise IdeError('文件 %s 是书籍必需文件，不能重命名' % new_name)
    if c.has_name(new_name) and new_name.lower() != old_name.lower():
        raise IdeError('书内已存在目标文件：%s' % new_name)
    if c.has_name_case_insensitive(new_name) and new_name.lower() != old_name.lower():
        raise IdeError('书内已存在大小写不同的目标文件：%s' % new_name)
    from calibre.ebooks.oeb.polish.replace import rename_files
    # 注意：add_savepoint 会克隆并替换当前容器，必须在它之后再取容器
    boss.add_savepoint('重命名文件 %s -> %s' % (old_name, new_name))
    c = require_container()
    try:
        rename_files(c, {old_name: new_name})
    except Exception as e:
        try:
            boss.rewind_savepoint()
        except Exception:
            pass
        raise IdeError('重命名失败：%s' % e)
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
    'files.mime_type', '文件媒体类型',
    '返回书内文件的 MIME 类型。',
    details='读取容器 mime_map 中该文件的 MIME 类型；文件不存在时抛出 IdeError。',
    signature='files.mime_type(name: str) -> str',
    params=[Param('name', 'str', '书内文件名。')],
    returns='MIME 类型字符串，如 "application/xhtml+xml"。',
    returns_type='str',
    raises='未打开书籍或书内文件不存在时抛出 IdeError。',
    example='print(files.mime_type("OEBPS/ch1.xhtml"))',
    keywords=('mime', '类型'),
)

def files_mime_type(name):
    c, name = _resolve(name)
    return c.mime_map.get(name, '')


@function(
    'files.size', '文件大小',
    '返回书内文件的字节大小。',
    details='通过容器的 filesize 统计原始字节数（未解码），文件不存在时抛出 IdeError。',
    signature='files.size(name: str) -> int',
    params=[Param('name', 'str', '书内文件名。')],
    returns='文件字节数。',
    returns_type='int',
    raises='未打开书籍或书内文件不存在时抛出 IdeError。',
    example='print(files.size("OEBPS/ch1.xhtml"), "字节")',
    keywords=('大小', 'size'),
)

def files_size(name):
    c, name = _resolve(name)
    return int(c.filesize(name))


@function(
    'files.abspath', '文件磁盘路径',
    '返回书内文件在临时解包目录中的磁盘绝对路径。',
    details=(
        'bookedit 在编辑书籍时会把书籍解包到临时目录，本函数返回指定书内文件'
        '对应的磁盘路径。这个路径通常只用于调试或与外部工具交互，请勿直接修改文件，'
        '应使用 files.write() 或 editor 相关函数。'),
    signature='files.abspath(name: str) -> str',
    params=[Param('name', 'str', '书内文件名。')],
    returns='磁盘路径字符串。',
    returns_type='str',
    raises='未打开书籍或书内文件不存在时抛出 IdeError。',
    example='print(files.abspath("OEBPS/ch1.xhtml"))',
    keywords=('路径', 'abspath'),
)

def files_abspath(name):
    c, name = _resolve(name)
    return c.name_to_abspath(name)


@function(
    'files.exists', '判断文件是否存在',
    '判断书内文件是否存在（book.exists 的别名）。',
    details='与 book.exists 等价，支持大小写不敏感的模糊匹配；不会因文件不存在而抛异常。',
    signature='files.exists(name: str) -> bool',
    params=[Param('name', 'str', '书内文件名。')],
    returns='存在返回 True。',
    returns_type='bool',
    raises='未打开书籍时抛出 IdeError。',
    example='if files.exists("OEBPS/ch1.xhtml"):\n    print("存在")',
    keywords=('存在', 'exists'),
)

def files_exists(name):
    c = require_container()
    return bool(c.has_name(runtime.resolve_name(c, name)))


@function(
    'files.copy', '复制书内文件',
    '把书内某个文件复制为一个新文件（保留原 MIME 类型）。',
    details=(
        '读取源文件的原始字节并调用添加文件逻辑写入新文件，新文件的 MIME 类型与源文件一致'
        '（不会按扩展名重新猜测）。如果新文件名已存在，需要传入 overwrite=True。\n'
        '复制只复制内容本身，不会自动复制 OPF 中对该文件的引用关系（链接需自行用 editor 工具修改）。'),
    signature='files.copy(name: str, new_name: str, overwrite: bool = False) -> str',
    params=[
        Param('name', 'str', '源文件的​书内文件名。'),
        Param('new_name', 'str', '新文件的书内文件名。'),
        Param('overwrite', 'bool', '新文件已存在时是否覆盖。', default=False, required=False),
    ],
    returns='新文件的书内文件名。',
    returns_type='str',
    raises='源文件不存在、未打开书籍或新文件已存在（未指定 overwrite）时抛出 IdeError。',
    example='files.copy("OEBPS/text/ch1.xhtml", "OEBPS/text/ch1_copy.xhtml")\nprint(files.exists("OEBPS/text/ch1_copy.xhtml"))',
    modifies=True,
    keywords=('复制', 'copy', '副本', '文件'),
)

def files_copy(name, new_name, overwrite=False):
    c, name = _resolve(name)
    new_name = runtime.normalize_name(new_name)
    if not new_name:
        raise IdeError('files.copy 需要新的文件名')
    if c.has_name(new_name) and not overwrite:
        raise IdeError('书内已存在同名文件：%s（可传 overwrite=True 覆盖）' % new_name)
    data = c.raw_data(name, decode=False)
    mt = c.mime_map.get(name, '')
    return files_add(new_name, data, media_type=mt or None, overwrite=overwrite)
