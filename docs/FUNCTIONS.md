# 函数库清单（BookEdit IDE）

> 本文件由函数注册表自动生成，包含全部内置函数的签名、参数、返回值与示例。
> 在 IDE 左侧函数库中单击任意函数可查看同样的中文文档。

## 书籍与容器（`book`）

读取和修改当前正在编辑的电子书：元数据、章节、文件清单、保存、撤销与存档点。

### `book.info` — 书籍基本信息

返回当前书籍的标题、作者、语言、类型等基本信息。

```python
book.info() -> dict
```

返回当前在 bookedit 中打开的电子书的基本信息，包括：标题、作者、语言、出版商、所属系列、标签、以及书籍文件路径和格式（EPUB/AZW3）。如果当前没有打开书籍，会抛出错误。

- **返回值**：`dict` 字典，包含 title（标题）、authors（作者列表）、language（语言代码）、book_type（格式，如 epub）、path（书籍文件路径）、file_count（文件数）、chapter_count（正文章节数）等键。
- **异常**：当前没有打开书籍时抛出 IdeError。

```python
info = book.info()
print("《%s》 by %s" % (info["title"], ", ".join(info["authors"])))
print("章节数:", info["chapter_count"])
```

### `book.metadata` — 读取元数据

读取书籍的完整元数据（标题、作者、出版商、标签、标识符等）。

```python
book.metadata() -> dict
```

返回书籍 OPF 中记录的元数据。与 book.info() 类似，但更专注于元数据字段本身，并额外包含 comments（简介）与 identifiers（ISBN 等标识符）。

- **返回值**：`dict` 字典，键包括 title、authors、publisher、language、series、tags、identifiers、comments 等。

```python
meta = book.metadata()
print(meta["title"], meta["authors"], meta["identifiers"])
```

### `book.set_title` — 修改书名

修改当前书籍的书名，并标记书籍为已修改。

```python
book.set_title(title: str) -> str
```

直接修改 OPF 中的 dc:title，即书籍书名。修改完成后 IDE 会自动刷新界面并把书籍标记为「未保存」，请记得调用 book.save() 保存。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `title` | `str` | 是 | — | 新的书名。 |

- **返回值**：`str` 修改前的旧书名。
- **注意**：此函数会修改书籍内容。

```python
old = book.set_title("新的书名")
print("旧书名:", old)
```

### `book.set_authors` — 修改作者

修改当前书籍的作者列表。

```python
book.set_authors(authors: str | list[str]) -> list[str]
```

替换 OPF 中的所有 dc:creator 元素为给定作者列表。可以是单个字符串，也可以是字符串列表。修改后会自动刷新界面并标记为未保存。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `authors` | `str | list[str]` | 是 | — | 作者名或作者列表。 |

- **返回值**：`list[str]` 修改前的作者列表。
- **注意**：此函数会修改书籍内容。

```python
old = book.set_authors(["张三", "李四"])
print("旧作者:", old)
```

### `book.chapters` — 章节列表

按阅读顺序列出书籍的章节（spine 中的 HTML 文档）。

```python
book.chapters() -> list[dict]
```

返回书籍 spine（阅读顺序）中每个文档的信息：索引、书内文件名、是否线性阅读、在列表中的排序位置。这是脚本批量处理章节（如逐章替换文本）最常用的入口。

- **返回值**：`list[dict]` 列表，每项为 {"index": 序号(从0开始), "name": 书内文件名, "linear": 是否属于线性阅读顺序}。

```python
for ch in book.chapters():
    print(ch["index"], ch["name"])
```

### `book.spine` — 阅读顺序列表

返回 spine 中所有文档的书内文件名（按阅读顺序）。

```python
book.spine() -> list[str]
```

等同于 [ch["name"] for ch in book.chapters()]，适合直接用于 for 循环。

- **返回值**：`list[str]` 书内文件名列表。

```python
for name in book.spine():
    print(name)
```

### `book.files` — 列出书内所有文件

列出书籍容器中的全部文件及其媒体类型。

```python
book.files() -> list[dict]
```

返回书籍容器内所有文件的清单，包括正文、样式表、图片、字体、OPF 等。每个条目包含 name（书内规范名）、media_type（MIME 类型）与 kind（分类：text/style/image/font/other）。

- **返回值**：`list[dict]` 列表，每项为 {"name": 文件名, "media_type": MIME 类型, "kind": 分类}。

```python
for f in book.files():
    print(f["kind"], f["name"])
```

### `book.exists` — 判断文件是否存在

检查某个书内文件是否存在。

```python
book.exists(name: str) -> bool
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 书内文件名，例如 "OEBPS/text/chapter1.xhtml"。 |

- **返回值**：`bool` 存在返回 True，否则返回 False。

```python
print(book.exists("OEBPS/chapter1.xhtml"))
```

### `book.opf_name` — OPF 文件名称

返回当前书籍内容包（OPF）文件的书内名称。

```python
book.opf_name() -> str
```

- **返回值**：`str` OPF 文件的书内规范名，例如 "OEBPS/content.opf"。

```python
print("OPF:", book.opf_name())
```

### `book.save` — 保存书籍

把当前书籍保存到磁盘（保存操作在后台异步进行）。

```python
book.save() -> str
```

与点击「保存」按钮相同：先把所有编辑器中的修改提交进容器，然后由 calibre 的保存管理器在后台线程写出文件。保存是异步的，可以用 book.wait_saved() 等待保存完成。

- **返回值**：`str` 提示信息。
- **注意**：此函数会修改书籍内容。

```python
book.save()
```

### `book.wait_saved` — 等待保存完成

等待后台保存任务全部完成。

```python
book.wait_saved(timeout: float = 30) -> bool
```

book.save() 是异步的；如果你在脚本中紧接着要读取磁盘上的书籍文件，请先调用本函数。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `timeout` | `float` | 否 | `30` | 最长等待秒数，默认 30。 |

- **返回值**：`bool` 保存完成返回 True，超时返回 False。

```python
book.save()
book.wait_saved()
print("保存完成")
```

### `book.is_modified` — 书籍是否已修改

判断当前书籍是否有尚未保存的修改。

```python
book.is_modified() -> bool
```

- **返回值**：`bool` 有未保存修改返回 True。

```python
print("有未保存的修改" if book.is_modified() else "已保存")
```

### `book.undo` — 撤销上一步操作

撤销最近一次书籍级操作（相当于工具栏的「撤销到之前」）。

```python
book.undo() -> None
```

- **注意**：此函数会修改书籍内容。

```python
book.undo()
```

### `book.redo` — 重做操作

重做最近一次被撤销的书籍级操作（「撤销到之后」）。

```python
book.redo() -> None
```

- **注意**：此函数会修改书籍内容。

```python
book.redo()
```

### `book.checkpoint` — 创建存档点

为当前书籍状态创建一个存档点，之后可以通过 book.rewind() 回退到该状态。

```python
book.checkpoint(msg: str = "脚本存档点") -> str
```

相当于「检查点」功能：把当前书籍容器克隆一份保存进全局撤销历史。适合在脚本进行大规模修改之前先创建存档点。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `msg` | `str` | 否 | `脚本存档点` | 存档点的说明文字。 |

- **返回值**：`str` 存档点说明。
- **注意**：此函数会修改书籍内容。

```python
book.checkpoint("批量替换前的存档点")
```

### `book.rewind` — 回退到存档点

丢弃当前存档点之后的所有修改，回退到上一个存档点。

```python
book.rewind() -> None
```

- **注意**：此函数会修改书籍内容。

```python
book.rewind()
```

### `book.path` — 书籍文件路径

返回当前书籍在磁盘上的文件路径（或解包文件夹路径）。

```python
book.path() -> str
```

- **返回值**：`str` 绝对路径。

```python
print(book.path())
```

## 文件读写（`files`）

读取和写入书籍内部的文本文件（HTML/CSS/OPF…）、添加/删除/重命名书内文件。

### `files.read` — 读取书内文件文本

读取书内某个文本文件（HTML、CSS、OPF 等）的全部内容。

```python
files.read(name: str) -> str
```

从书籍容器中读取指定文件并返回文本（UTF-8 解码）。支持传入书内规范名（如 "OEBPS/text/ch1.xhtml"），也支持大小写不敏感的模糊匹配。如果该文件正在编辑器中被修改但尚未保存，读取的是容器中已提交的内容；如需读取编辑器里的最新文本请使用 editor.text()。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 书内文件名，例如 "OEBPS/chapter1.xhtml"。 |

- **返回值**：`str` 文件的文本内容。
- **异常**：文件不存在时抛出 IdeError。

```python
html = files.read("OEBPS/chapter1.xhtml")
print(len(html), "个字符")
```

### `files.read_bytes` — 读取书内文件字节

以字节形式读取书内文件（适用于图片、字体等二进制文件）。

```python
files.read_bytes(name: str) -> bytes
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 书内文件名。 |

- **返回值**：`bytes` 文件的原始字节。

```python
raw = files.read_bytes("OEBPS/images/cover.jpg")
print(len(raw), "字节")
```

### `files.write` — 写入书内文件

用给定文本覆盖书内某个已存在的文本文件。

```python
files.write(name: str, text: str) -> str
```

把文本内容写入书内指定文件（覆盖原内容），然后自动刷新 bookedit 的文件列表、已打开的编辑器和预览。写入前会自动把编辑器中未提交的修改提交进容器，避免互相覆盖。常用于批量修改 HTML/CSS 后写回。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 书内文件名。 |
| `text` | `str` | 是 | — | 新的文件内容（文本）。 |

- **返回值**：`str` 写入成功的提示信息。
- **异常**：写入空内容或文件不是文本类型时可能抛出 IdeError。
- **注意**：此函数会修改书籍内容。

```python
html = files.read("OEBPS/ch1.xhtml")
html = html.replace("旧词", "新词")
files.write("OEBPS/ch1.xhtml", html)
```

### `files.add` — 添加新文件

在书籍中添加一个新文件（HTML/CSS/图片等）。

```python
files.add(name: str, content: str | bytes = "", media_type: str = None, overwrite: bool = False) -> str
```

调用 bookedit 的容器添加文件接口：自动写入文件内容并在 OPF manifest 中登记；如果新文件是 HTML 文档，还会自动加入 spine（阅读顺序）末尾。文件已存在时会抛出错误，可传入 overwrite=True 覆盖已有文件。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 新文件的书内名称，例如 "OEBPS/new_chapter.xhtml"。 |
| `content` | `str | bytes` | 否 | `` | 文件内容，默认空字符串。 |
| `media_type` | `str` | 否 | — | MIME 类型，默认根据扩展名推断（.xhtml -> application/xhtml+xml）。 |
| `overwrite` | `bool` | 否 | `False` | 文件已存在时是否覆盖。 |

- **返回值**：`str` 实际添加（或覆盖）后的书内文件名。
- **注意**：此函数会修改书籍内容。

```python
files.add("OEBPS/chapter_new.xhtml", "<html><body><p>新章节</p></body></html>")
```

### `files.delete` — 删除书内文件

从书籍中删除一个或多个文件（同时更新 OPF manifest/spine 和目录）。

```python
files.delete(*names: str) -> list[str]
```

删除会自动移除 OPF manifest/spine 中的引用、更新目录引用、关闭已打开的编辑器，并刷新文件列表。注意：无法删除 OPF、NCX 等必须保留的文件。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `names` | `str` | 是 | — | 要删除的一个或多个书内文件名。 |

- **返回值**：`list[str]` 实际删除的文件名列表。
- **注意**：此函数会修改书籍内容。

```python
files.delete("OEBPS/old.xhtml")
```

### `files.rename` — 重命名书内文件

重命名书内文件，并自动更新所有指向它的链接。

```python
files.rename(old_name: str, new_name: str) -> str
```

调用 calibre 的 rename_files，会更新书籍内所有引用该文件的链接（href/src 等），同时同步更新已打开的编辑器名称。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `old_name` | `str` | 是 | — | 原书内文件名。 |
| `new_name` | `str` | 是 | — | 新的书内文件名。 |

- **返回值**：`str` 新的书内文件名。
- **注意**：此函数会修改书籍内容。

```python
files.rename("OEBPS/ch1.xhtml", "OEBPS/chapter_01.xhtml")
```

### `files.mime_type` — 文件媒体类型

返回书内文件的 MIME 类型。

```python
files.mime_type(name: str) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 书内文件名。 |

- **返回值**：`str` MIME 类型字符串，如 "application/xhtml+xml"。

```python
print(files.mime_type("OEBPS/ch1.xhtml"))
```

### `files.size` — 文件大小

返回书内文件的字节大小。

```python
files.size(name: str) -> int
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 书内文件名。 |

- **返回值**：`int` 文件字节数。

```python
print(files.size("OEBPS/ch1.xhtml"), "字节")
```

### `files.abspath` — 文件磁盘路径

返回书内文件在临时解包目录中的磁盘绝对路径。

```python
files.abspath(name: str) -> str
```

bookedit 在编辑书籍时会把书籍解包到临时目录，本函数返回指定书内文件对应的磁盘路径。这个路径通常只用于调试或与外部工具交互，请勿直接修改文件，应使用 files.write() 或 editor 相关函数。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 书内文件名。 |

- **返回值**：`str` 磁盘路径字符串。

```python
print(files.abspath("OEBPS/ch1.xhtml"))
```

### `files.exists` — 判断文件是否存在

判断书内文件是否存在（book.exists 的别名）。

```python
files.exists(name: str) -> bool
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 书内文件名。 |

- **返回值**：`bool` 存在返回 True。

```python
if files.exists("OEBPS/ch1.xhtml"):
    print("存在")
```

## 编辑器操作（`editor`）

操作 bookedit 自带的代码编辑器：打开文件、读取/替换文本、光标与选区、插入、格式化、撤销。

### `editor.open` — 在编辑器中打开文件

在 bookedit 的编辑器标签页中打开指定书内文件并切换过去。

```python
editor.open(name: str) -> str
```

如果该文件已经在编辑器中打开，则只是切换到它的标签页；否则读取文件内容并新建一个标签页。文本类文件（HTML/CSS/OPF 等）才能用编辑器打开。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 书内文件名。 |

- **返回值**：`str` 实际打开的文件名。

```python
editor.open("OEBPS/chapter1.xhtml")
```

### `editor.close` — 关闭编辑器标签页

关闭指定文件的编辑器标签页（不传文件名则关闭当前标签页）。

```python
editor.close(name: str = None) -> None
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 要关闭的文件名；省略则关闭当前文件。 |


```python
editor.close("OEBPS/ch1.xhtml")
```

### `editor.current` — 当前编辑的文件名

返回当前标签页正在编辑的书内文件名；没有打开文件时返回 None。

```python
editor.current() -> str | None
```

- **返回值**：`str | None` 书内文件名或 None。

```python
print("正在编辑:", editor.current())
```

### `editor.list` — 已打开的编辑器列表

列出当前在编辑器标签页中打开的所有文件名。

```python
editor.list() -> list[str]
```

- **返回值**：`list[str]` 文件名列表。

```python
print(editor.list())
```

### `editor.text` — 读取编辑器中的文本

读取编辑器中正在编辑的文本（包含尚未保存的修改）。

```python
editor.text(name: str = None) -> str
```

不传文件名时读取当前标签页；传入文件名时读取对应编辑器。若指定的文件未在编辑器中打开，会自动打开它。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 可选的文件名，省略则取当前编辑器。 |

- **返回值**：`str` 编辑器中的完整文本。

```python
text = editor.text()
print("当前文档共", len(text), "个字符")
```

### `editor.set_text` — 替换编辑器中的全部文本

用给定文本整体替换编辑器中的内容（可撤销）。

```python
editor.set_text(text: str, name: str = None) -> str
```

替换后的内容只在编辑器中生效，尚未写入容器；调用 editor.commit() 或 book.save() 才会写回书籍。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `text` | `str` | 是 | — | 新的文本内容。 |
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

- **返回值**：`int` 实际修改后的字符数。
- **注意**：此函数会修改书籍内容。

```python
editor.set_text("<html><body><p>Hello</p></body></html>")
```

### `editor.insert` — 在光标处插入文本

在编辑器当前光标位置插入一段文本（会替换掉当前选中的内容）。

```python
editor.insert(text: str, name: str = None) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `text` | `str` | 是 | — | 要插入的文本。 |
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

- **返回值**：`str` 插入的字符数说明。
- **注意**：此函数会修改书籍内容。

```python
editor.insert("<p>新段落</p>")
```

### `editor.goto` — 跳转到指定行

把光标移动到指定行（可指定列），并滚动到可见位置。

```python
editor.goto(line: int, col: int = None, name: str = None) -> str
```

行号从 1 开始。传入 ``col`` 时列号从 0 开始。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `line` | `int` | 是 | — | 目标行号（从 1 开始）。 |
| `col` | `int` | 否 | — | 可选的目标列号（从 0 开始）。 |
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

- **返回值**：`str` 提示信息。

```python
editor.goto(10)
editor.goto(10, 4)
```

### `editor.cursor` — 获取光标位置

返回当前光标所在的行号与列号。

```python
editor.cursor(name: str = None) -> dict
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

- **返回值**：`dict` 字典 {"line": 行号(从1开始), "col": 列号(从0开始)}。

```python
pos = editor.cursor()
print("光标在", pos["line"], "行", pos["col"], "列")
```

### `editor.selection` — 获取选中的文本

返回编辑器当前选中的文本；没有选中时返回空字符串。

```python
editor.selection(name: str = None) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

- **返回值**：`str` 选中的文本。

```python
print("选中了:", repr(editor.selection()))
```

### `editor.select_all` — 全选

选中编辑器中的全部文本。

```python
editor.select_all(name: str = None) -> None
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |


```python
editor.select_all()
```

### `editor.select` — 按字符偏移选中文本

选中从 start 到 end（字符偏移，从 0 开始）之间的文本。

```python
editor.select(start: int, end: int, name: str = None) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `start` | `int` | 是 | — | 选区起点（字符偏移，从 0 开始）。 |
| `end` | `int` | 是 | — | 选区终点（字符偏移，不含）。 |
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

- **返回值**：`str` 选中的文本。

```python
editor.select(0, 50)
```

### `editor.wrap` — 包裹选中的文本

用前缀和后缀包裹当前选中的文本（例如用 <b>…</b> 加粗）。

```python
editor.wrap(prefix: str, suffix: str, name: str = None) -> str
```

若当前没有选中任何文本，会在光标处插入「前缀+后缀」并把光标放到中间，方便继续输入。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `prefix` | `str` | 是 | — | 包裹在选区前面的文本。 |
| `suffix` | `str` | 是 | — | 包裹在选区后面的文本。 |
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

- **返回值**：`str` 处理后的文本说明。
- **注意**：此函数会修改书籍内容。

```python
editor.wrap("<em>", "</em>")
```

### `editor.find` — 在编辑器中查找文本

在编辑器中查找指定文本并把光标定位（选中）到第一个匹配处。

```python
editor.find(text: str, regex: bool = False, name: str = None) -> bool
```

使用编辑器自带的查找实现，从当前光标位置向后查找；找完会自动回绕。找到返回 True 并选中匹配文本，找不到返回 False。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `text` | `str` | 是 | — | 要查找的文本或正则表达式。 |
| `regex` | `bool` | 否 | `False` | 为 True 时把 text 视为正则表达式。 |
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

- **返回值**：`bool` 找到返回 True，否则返回 False。

```python
if editor.find("chapter"):
    print("找到了")
```

### `editor.undo` — 编辑器撤销

撤销编辑器中最近一次输入。

```python
editor.undo() -> None
```


```python
editor.undo()
```

### `editor.redo` — 编辑器重做

重做编辑器中最近一次被撤销的输入。

```python
editor.redo() -> None
```


```python
editor.redo()
```

### `editor.cut` — 剪切

剪切编辑器中当前选中的文本到剪贴板。

```python
editor.cut() -> None
```


```python
editor.cut()
```

### `editor.copy` — 复制

复制编辑器中当前选中的文本到剪贴板。

```python
editor.copy() -> None
```


```python
editor.copy()
```

### `editor.paste` — 粘贴

把剪贴板内容粘贴到编辑器光标处。

```python
editor.paste() -> None
```


```python
editor.paste()
```

### `editor.format` — 格式化选中文本

对 HTML 编辑器中选中的文本应用富文本格式（加粗、斜体、下划线等）。

```python
editor.format(kind: str, name: str = None) -> str
```

仅在 HTML 编辑器中有效。支持的格式：bold、italic、underline、strikethrough、superscript、subscript、justify-left、justify-center、justify-right、justify-fill。color 与 background-color 会弹出取色对话框，不建议在脚本中使用。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `kind` | `str` | 是 | — | 格式名称，如 "bold"、"italic"、"underline"。 |
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

- **返回值**：`str` 提示信息。
- **注意**：此函数会修改书籍内容。

```python
editor.format("bold")
```

### `editor.insert_tag` — 插入 HTML 标签

在光标处插入指定名称的 HTML 标签（如 p、div、h2）。

```python
editor.insert_tag(tag: str, name: str = None) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `tag` | `str` | 是 | — | 标签名，例如 "p"。 |
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

- **返回值**：`str` 提示信息。
- **注意**：此函数会修改书籍内容。

```python
editor.insert_tag("blockquote")
```

### `editor.smart_comment` — 切换注释

对选中内容或当前行切换注释状态（HTML/CSS 为 <!-- … -->，其它按语言语法）。

```python
editor.smart_comment(name: str = None) -> None
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |


```python
editor.smart_comment()
```

### `editor.sort_css` — 排序 CSS 规则

对 CSS 编辑器中选中的规则（或整个样式表）按选择器排序。

```python
editor.sort_css(name: str = None) -> None
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |


```python
editor.sort_css()
```

### `editor.change_case` — 转换选中文本大小写

把选中的文本转换为小写、大写、首字母大写等。

```python
editor.change_case(action: str, name: str = None) -> str
```

action 可取：lower（小写）、upper（大写）、capitalize（句首大写）、title（每词首字母大写）、swap（反转大小写）。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `action` | `str` | 是 | — | "lower"、"upper"、"capitalize"、"title" 或 "swap"。 |
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

- **返回值**：`str` 提示信息。
- **注意**：此函数会修改书籍内容。

```python
editor.change_case("upper")
```

### `editor.modified` — 编辑器是否有未提交修改

判断编辑器中的文本是否被修改过（与容器中的内容不一致）。

```python
editor.modified(name: str = None) -> bool
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 可选的文件名，省略则取当前编辑器。 |

- **返回值**：`bool` 已修改返回 True。

```python
print("有修改" if editor.modified() else "未修改")
```

### `editor.commit` — 把编辑器内容提交到容器

把编辑器里尚未提交的修改写回书籍容器（不保存到磁盘）。

```python
editor.commit(name: str = None) -> str
```

提交后，files.read() 就能读到最新内容；它会把修改计入书籍的「未保存」状态。若想同时保存到磁盘，请再调用 book.save()。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 可选的文件名，省略则提交当前编辑器。 |

- **返回值**：`str` 提示信息。
- **注意**：此函数会修改书籍内容。

```python
editor.commit()
book.save()
```

### `editor.focus` — 聚焦编辑器

把键盘焦点交给当前（或指定）编辑器。

```python
editor.focus(name: str = None) -> None
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 可选的文件名，省略则聚焦当前编辑器。 |


```python
editor.focus()
```

## 界面控件（`ui`）

用选择器定位 bookedit 的按钮、输入框、菜单动作等控件，并执行点击、输入、按键等操作。

### `ui.find` — 查找控件

按选择器查找控件，返回第一个匹配控件的详细信息（字典）。

```python
ui.find(selector: str) -> dict | None
```

选择器语法：
  action:save-book          按 QAction 的 sid 查找（菜单/工具栏动作）
  action:保存               按动作显示文本查找
  #objectName               按 objectName 精确查找
  .QPushButton              按控件类名查找（含子类）
  QLineEdit[placeholder=搜索]  按类名 + 属性查找
  text:保存                 按按钮/标签的显示文本查找
  kind:button               按类别查找（button/input/check/list/menu/action/other）
找不到时返回 None。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 选择器字符串。 |

- **返回值**：`dict | None` 控件信息字典（class、objectName、text、tooltip、selector、geometry 等），找不到返回 None。

```python
info = ui.find("action:save-book")
print(info["text"], info["selector"])
```

### `ui.find_all` — 查找所有匹配控件

按选择器返回所有匹配控件的详细信息列表。

```python
ui.find_all(selector: str) -> list[dict]
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 选择器字符串。 |

- **返回值**：`list[dict]` 控件信息字典列表（可能为空）。

```python
for w in ui.find_all(".QLineEdit"):
    print(w["objectName"], w["placeholder"])
```

### `ui.click` — 点击按钮（或触发动作）

用选择器定位按钮并点击它；若匹配到的是 QAction 则触发该动作。

```python
ui.click(selector: str) -> str
```

这是最常用的界面操作函数。例如：
  ui.click("action:save-book")   # 触发「保存」动作
  ui.click("text:确定")           # 点击文本为「确定」的按钮
  ui.click("#open-button")       # 按 objectName 点击
如果控件被禁用，会抛出错误并提示当前状态。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 目标控件或动作的选择器。 |

- **返回值**：`str` 操作结果说明。
- **异常**：找不到控件、控件被禁用、或控件不可点击时抛出 IdeError。

```python
ui.click("action:save-book")
```

### `ui.set_text` — 设置输入框文本

把文本写入输入控件（QLineEdit / QTextEdit / QPlainTextEdit / QComboBox 等）。

```python
ui.set_text(selector: str, text: str) -> str
```

与模拟键盘输入不同，本函数直接调用控件的 setText/setPlainText，速度快且不受焦点影响；适合填写搜索框、重命名对话框等。对于 QComboBox，会优先按文本选择已有条目。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 输入控件的选择器。 |
| `text` | `str` | 是 | — | 要写入的文本。 |

- **返回值**：`str` 操作结果说明。
- **异常**：找不到控件、控件被禁用、或控件不是文本输入控件时抛出 IdeError。

```python
ui.set_text("#search-input", "章节标题")
```

### `ui.type_text` — 模拟键盘输入文本

像用户打字一样向输入控件逐字键入文本（会先让控件获得焦点）。

```python
ui.type_text(selector: str, text: str) -> str
```

使用 Qt 的 QTest.keyClicks 模拟真实键盘事件，适合需要触发输入框信号（如实时搜索、自动补全）的场景。若只需赋值，请用 ui.set_text。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 输入控件的选择器。 |
| `text` | `str` | 是 | — | 要键入的文本。 |

- **返回值**：`str` 操作结果说明。

```python
ui.type_text("#search-input", "abc")
```

### `ui.send_key` — 发送按键

向指定控件（或当前窗口）发送一次按键/快捷键。

```python
ui.send_key(selector: str | None, keys: str) -> str
```

先让目标控件获得焦点，然后发送按键事件。selector 传 None 时向bookedit 主窗口发送（适合触发全局快捷键）。
按键序列写法与 Qt 一致，例如 "Ctrl+S"、"F5"、"Return"、"Tab"、"Escape"、"Up"、"Down"、"Ctrl+Shift+F7"。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 否 | — | 目标控件的选择器；传 None 表示主窗口。 |
| `keys` | `str` | 是 | — | 按键序列，如 "Ctrl+S"、"F5"、"Return"。 |

- **返回值**：`str` 操作结果说明。
- **异常**：按键序列无法识别时抛出 IdeError。

```python
ui.send_key(None, "Ctrl+S")      # 触发保存快捷键
ui.send_key("#search-input", "Return")  # 在搜索框里按回车
```

### `ui.set_checked` — 设置勾选状态

设置复选框 / 单选按钮 / 可勾选按钮的勾选状态。

```python
ui.set_checked(selector: str, checked: bool) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 可勾选控件的选择器。 |
| `checked` | `bool` | 是 | — | True 勾选，False 取消勾选。 |

- **返回值**：`str` 操作结果说明。

```python
ui.set_checked("#auto-reload-preview", True)
```

### `ui.focus` — 让控件获得焦点

把键盘焦点交给指定控件。

```python
ui.focus(selector: str) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 目标控件的选择器。 |

- **返回值**：`str` 操作结果说明。

```python
ui.focus("#search-input")
```

### `ui.trigger` — 触发动作

触发一个 QAction（菜单项/工具栏动作），相当于点击它。

```python
ui.trigger(sid: str) -> str
```

与 ui.click 的区别：ui.trigger 只接受 QAction（按 sid 或文本匹配），不匹配普通控件。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `sid` | `str` | 是 | — | 动作的 sid（如 "save-book"）或显示文本（如 "保存"）。 |

- **返回值**：`str` 操作结果说明。
- **异常**：动作不存在或被禁用时抛出 IdeError。

```python
ui.trigger("save-book")
```

### `ui.buttons` — 列出按钮

列出当前界面中所有按钮（QPushButton / QToolButton 等）及其文本与选择器。

```python
ui.buttons(visible_only: bool = True) -> list[dict]
```

适合在不知道选择器时先「探路」：打印出所有按钮的 selector 与文本，再决定点击哪个。返回值可直接传给 ui.click。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `visible_only` | `bool` | 否 | `True` | 是否只列出当前可见的按钮，默认 True。 |

- **返回值**：`list[dict]` 列表，每项含 selector、text、objectName、class、enabled、tooltip。

```python
for w in ui.buttons():
    print(w["selector"], "=>", w["text"])
```

### `ui.inputs` — 列出输入控件

列出当前界面中所有文本输入控件及其选择器。

```python
ui.inputs(visible_only: bool = True) -> list[dict]
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `visible_only` | `bool` | 否 | `True` | 是否只列出当前可见的输入控件，默认 True。 |

- **返回值**：`list[dict]` 列表，每项含 selector、class、objectName、value、placeholder、enabled。

```python
for w in ui.inputs():
    print(w["selector"], "=>", w["placeholder"])
```

### `ui.actions` — 列出动作（菜单/工具栏命令）

列出 bookedit 中所有 QAction 动作及其 sid 与文本。

```python
ui.actions(keyword: str = None) -> list[dict]
```

bookedit 的每个菜单项、工具栏按钮背后都是一个 QAction，并有一个唯一的 sid（如 save-book、check-book、edit-toc）。用本函数可以查看全部 sid，然后用 ui.trigger("save-book") 或 ui.click("action:save-book") 触发。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `keyword` | `str` | 否 | — | 可选的关键词过滤（匹配 sid 或文本）。 |

- **返回值**：`list[dict]` 列表，每项含 sid、text、enabled、selector。

```python
for a in ui.actions("toc"):
    print(a["sid"], a["text"])
```

### `ui.status` — 在状态栏显示消息

在 bookedit 底部状态栏显示一条提示消息。

```python
ui.status(message: str, timeout: float = 5) -> None
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `message` | `str` | 是 | — | 要显示的消息文本。 |
| `timeout` | `float` | 否 | `5` | 显示秒数，默认 5 秒。 |


```python
ui.status("脚本执行完毕")
```

### `ui.dialogs` — 列出当前对话框

列出当前界面中所有可见的顶层窗口（包括消息框、设置对话框等）。

```python
ui.dialogs() -> list[dict]
```

用于确认某个对话框是否已经弹出，或获取它的标题。如果某个操作弹出了阻塞式对话框，脚本会停在对话框处等待用户操作；若要让脚本自动处理它，可以先通过定时/线程方式调用本函数——但更推荐用 ui.send_key / ui.click 在对话框弹出前就安排好。

- **返回值**：`list[dict]` 列表，每项含 class、title、selector、enabled、geometry。

```python
for w in ui.dialogs():
    print(w["title"], w["class"])
```

### `ui.process_events` — 处理待处理的界面事件

立即处理 Qt 事件队列，让刚触发的界面操作（如点击）生效。

```python
ui.process_events() -> None
```

某些界面操作是异步的（例如点击后才会弹出对话框）。在脚本里可以调用 ui.process_events() 或 app.sleep(0.2) 让界面事件得到处理。


```python
ui.click("action:check-book")
ui.process_events()
```

## 元素审查（`inspect`）

像浏览器开发者工具那样拾取 bookedit 的按钮/输入框/菜单动作，并执行点击、输入文本、发送按键等动作。

### `inspect.pick` — 拾取控件（元素审查）

进入元素审查模式：鼠标在 bookedit 界面上的控件悬停时高亮，单击即选中该控件。

```python
inspect.pick() -> dict | None
```

调用后光标工具会进入拾取状态：
  - 鼠标移动到某个按钮/输入框/菜单动作上时，该控件会被高亮框标出；
  - 单击左键选中它（不会触发它原本的点击动作）；
  - 按 Esc 或单击右键取消。
返回该控件的描述字典（包含推荐选择器 selector、候选选择器列表、类名、文本等），取消时返回 None。这个选择器可以直接传给 ui.click / inspect.click 等函数。
注意：本函数会阻塞脚本直到你选中控件或取消。

- **返回值**：`dict | None` 控件描述字典；用户取消时返回 None。字典中的 "selector" 键即推荐选择器。

```python
el = inspect.pick()
if el:
    print("选中的控件:", el["class"], el["text"])
    inspect.click(el["selector"])
```

### `inspect.click` — 点击控件

点击选择器定位到的按钮；若匹配到 QAction 则触发该动作。

```python
inspect.click(selector: str) -> str
```

与 ui.click 相同，但归类在「元素审查」分组下，便于审查后紧跟着执行动作。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 控件的选择器（可由 inspect.pick 的返回值获得）。 |

- **返回值**：`str` 操作结果说明。

```python
inspect.click("action:save-book")
```

### `inspect.trigger` — 触发动作

触发选择器定位到的 QAction（菜单项/工具栏命令）。

```python
inspect.trigger(selector: str) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 指向 QAction 的选择器（如 "action:save-book"）。 |

- **返回值**：`str` 操作结果说明。

```python
inspect.trigger("action:save-book")
```

### `inspect.set_text` — 设置输入框文本

把文本直接写入输入控件（QLineEdit/QTextEdit/QPlainTextEdit/QComboBox 等）。

```python
inspect.set_text(selector: str, text: str) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 输入控件的选择器。 |
| `text` | `str` | 是 | — | 要写入的文本。 |

- **返回值**：`str` 操作结果说明。

```python
inspect.set_text("#search-input", "章节")
```

### `inspect.type_text` — 模拟键入文本

向输入控件逐字模拟键盘输入文本（会触发实时搜索等信号）。

```python
inspect.type_text(selector: str, text: str) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 输入控件的选择器。 |
| `text` | `str` | 是 | — | 要键入的文本。 |

- **返回值**：`str` 操作结果说明。

```python
inspect.type_text("#search-input", "abc")
```

### `inspect.send_key` — 发送按键

向指定控件（或主窗口）发送一次按键/快捷键。

```python
inspect.send_key(selector: str | None, keys: str) -> str
```

按键序列写法与 Qt 一致，如 "Ctrl+S"、"F5"、"Return"、"Tab"、"Escape"、"Up"、"Down"。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 否 | — | 目标控件选择器；传 None 表示向主窗口发送。 |
| `keys` | `str` | 是 | — | 按键序列，如 "Ctrl+S"。 |

- **返回值**：`str` 操作结果说明。

```python
inspect.send_key(None, "Ctrl+S")
```

### `inspect.set_checked` — 设置勾选状态

设置复选框 / 单选按钮 / 可勾选按钮的勾选状态。

```python
inspect.set_checked(selector: str, checked: bool) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 可勾选控件的选择器。 |
| `checked` | `bool` | 是 | — | True 勾选，False 取消勾选。 |

- **返回值**：`str` 操作结果说明。

```python
inspect.set_checked("#auto-reload-preview", True)
```

### `inspect.focus` — 让控件获得焦点

把键盘焦点交给选择器定位到的控件。

```python
inspect.focus(selector: str) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 目标控件的选择器。 |

- **返回值**：`str` 操作结果说明。

```python
inspect.focus("#search-input")
```

### `inspect.describe` — 查看控件详情

返回选择器定位到的控件的完整信息（不做任何操作）。

```python
inspect.describe(selector: str) -> dict | None
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 控件选择器。 |

- **返回值**：`dict | None` 控件描述字典；找不到返回 None。

```python
print(inspect.describe("action:save-book"))
```

## 预览面板（`preview`）

控制右侧的实时预览面板：刷新、跳转锚点、在预览中查找、开关自动刷新与同步。

### `preview.refresh` — 刷新预览

立即刷新右侧的文件预览面板。

```python
preview.refresh() -> str
```

- **返回值**：`str` 提示信息。

```python
preview.refresh()
```

### `preview.show` — 在预览中显示指定文件

让预览面板显示指定的书内文件（不传则显示当前正在编辑的文件）。

```python
preview.show(name: str = None) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 要预览的书内文件名；省略则显示当前编辑文件。 |

- **返回值**：`str` 实际预览的文件名。

```python
preview.show("OEBPS/chapter1.xhtml")
```

### `preview.anchor` — 跳转到锚点

让预览面板滚动到指定锚点（元素 id）。

```python
preview.anchor(anchor: str) -> None
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `anchor` | `str` | 是 | — | 锚点名，即 HTML 元素的 id。 |


```python
preview.anchor("chapter2")
```

### `preview.find` — 在预览中查找文本

在预览面板中查找指定文本并高亮第一个匹配。

```python
preview.find(text: str) -> None
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `text` | `str` | 是 | — | 要查找的文本。 |


```python
preview.find("第一章")
```

### `preview.auto_reload` — 开关自动刷新预览

设置「自动刷新预览」选项的开关状态。

```python
preview.auto_reload(enabled: bool = True) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `enabled` | `bool` | 否 | `True` | True 开启自动刷新，False 关闭。 |

- **返回值**：`str` 当前的开关状态说明。

```python
preview.auto_reload()
```

### `preview.split_mode` — 开关预览分屏

切换预览面板的「分屏」模式（把当前 HTML 文件在预览中分成两部分显示）。

```python
preview.split_mode(enabled: bool = True) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `enabled` | `bool` | 否 | `True` | True 开启分屏，False 关闭。 |

- **返回值**：`str` 当前状态说明。

```python
preview.split_mode(True)
```

## 目录（`toc`）

读取书籍的目录（NCX/NAV）结构、生成内嵌目录页。

### `toc.read` — 读取目录

读取当前书籍的目录（NCX 或 NAV）并返回树状结构。

```python
toc.read() -> list[dict]
```

返回一个列表，每个元素是一级目录项：{"title": 标题, "dest": 目标文件, "frag": 锚点, "children": [子目录项...]}。如果没有目录，返回空列表。

- **返回值**：`list[dict]` 目录树列表。

```python
for item in toc.read():
    print(item["title"], "->", item["dest"])
```

### `toc.flat` — 读取扁平化目录

把目录树展开为按阅读顺序排列的扁平列表。

```python
toc.flat() -> list[dict]
```

- **返回值**：`list[dict]` 列表，每项为 {"level": 层级(从0开始), "title": 标题, "dest": 目标文件, "frag": 锚点}。

```python
for item in toc.flat():
    print("  " * item["level"] + item["title"])
```

### `toc.text` — 目录文本

把当前目录转换为带缩进的文本（每行一项）。

```python
toc.text() -> str
```

- **返回值**：`str` 多行文本，每行形如 "\tTOC: 标题 --> 目标文件"。

```python
print(toc.text())
```

### `toc.insert_inline` — 插入内嵌目录页

在书籍中生成并插入一个内嵌目录（Inline Table of Contents）页面。

```python
toc.insert_inline() -> str
```

相当于 bookedit 的「工具 → 插入内嵌目录」：根据当前目录生成一个 HTML 目录页并加入书籍。

- **返回值**：`str` 提示信息。
- **注意**：此函数会修改书籍内容。

```python
toc.insert_inline()
```

## 书籍检查（`check`）

运行 bookedit 的「检查书籍」功能：找出 HTML/CSS/OPF 错误、失效链接等问题，并自动修复可修复的项。

### `check.run` — 运行书籍检查

运行 bookedit 的全部检查项，返回问题列表（不弹出检查面板）。

```python
check.run() -> list[dict]
```

在后台线程池中执行与「检查书籍」按钮相同的检查：HTML/CSS 语法、XML 格式、图片尺寸、文件名、OPF 结构、链接有效性等。返回的每个问题都带有级别（error/warning/info）、消息、所在文件与行列号。本函数不会自动修复任何问题；如需修复请用 check.fix()。

- **返回值**：`list[dict]` 问题列表，按严重程度排序。每项为 {"type", "level", "message", "file", "line", "col", "fixable"}。

```python
problems = check.run()
for p in problems:
    print(p["level"], p["file"], p["line"], p["message"])
```

### `check.fix` — 自动修复检查发现的问题

自动修复检查结果中可自动修复的问题（需先传入 check.run() 的结果）。

```python
check.fix(problems: list[dict] = None) -> dict
```

调用 calibre 的 fix_errors：修复解析错误、CSS 错误、无效的空元素、未闭合的标签等可以自动处理的问题。修复后会自动刷新 bookedit 界面并把书籍标记为未保存。返回是否发生了修改。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `problems` | `list[dict]` | 否 | — | check.run() 返回的问题列表；省略则自动重新运行检查。 |

- **返回值**：`dict` 字典 {"changed": 是否修改, "remaining": 修复后仍存在的问题数}。
- **注意**：此函数会修改书籍内容。

```python
problems = check.run()
result = check.fix(problems)
print("修复了:", result["changed"])
```

### `check.show` — 打开检查面板并运行检查

在 bookedit 中打开「检查书籍」面板并运行检查（与点击按钮效果相同）。

```python
check.show() -> str
```

- **返回值**：`str` 提示信息。

```python
check.show()
```

## 书籍优化（`polish`）

对书籍执行自动优化：清理未使用的 CSS、智能标点、字体嵌入/子集化、升级 EPUB3、压缩图片等。

### `polish.remove_unused_css` — 清理未使用的 CSS

删除没有任何元素匹配到的 CSS 规则（可选同时清理未使用的 class）。

```python
polish.remove_unused_css(remove_unused_classes: bool = False, merge_identical_selectors: bool = False) -> dict
```

与「优化书籍 → 清理未使用的 CSS」相同的逻辑：分析全书 HTML 实际使用的选择器，删除样式表中从未被用到的规则。
可选参数：
  remove_unused_classes=True  同时删除 HTML 中不再匹配任何 CSS 的 class 属性
  merge_identical_selectors=True  合并同一份样式表中重复的选择器规则
返回报告字典 {"changed": 是否修改, "title": 标题, "report": [报告行...]}。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `remove_unused_classes` | `bool` | 否 | `False` | 是否同时删除未使用的 class 属性。 |
| `merge_identical_selectors` | `bool` | 否 | `False` | 是否合并相同选择器的规则。 |

- **返回值**：`dict` 报告字典，含 changed（是否修改）、report（中文报告行列表）。
- **注意**：此函数会修改书籍内容。

```python
result = polish.remove_unused_css()
print("\n".join(result["report"]))
```

### `polish.smarten_punctuation` — 智能标点

把正文中的直引号、连字符等替换为排版用的弯引号和破折号。

```python
polish.smarten_punctuation() -> dict
```

- **返回值**：`dict` 报告字典（changed / report）。
- **注意**：此函数会修改书籍内容。

```python
print(polish.smarten_punctuation()["report"])
```

### `polish.embed_fonts` — 嵌入书籍引用的字体

把书籍引用的（但未嵌入的）字体文件嵌入到书籍中。

```python
polish.embed_fonts() -> dict
```

- **返回值**：`dict` 报告字典（changed / report）。
- **注意**：此函数会修改书籍内容。

```python
print(polish.embed_fonts()["report"])
```

### `polish.subset_fonts` — 字体子集化

对已嵌入的字体进行子集化（只保留正文实际用到的字形），以减小书籍体积。

```python
polish.subset_fonts() -> dict
```

子集化可能需要几秒钟；结果中的 changed 表示是否修改了书籍。

- **返回值**：`dict` 报告字典（changed / report）。
- **注意**：此函数会修改书籍内容。

```python
print(polish.subset_fonts()["report"])
```

### `polish.remove_soft_hyphens` — 移除软连字符

删除正文中的所有软连字符（U+00AD）。

```python
polish.remove_soft_hyphens() -> dict
```

- **返回值**：`dict` 报告字典（changed / report）。
- **注意**：此函数会修改书籍内容。

```python
polish.remove_soft_hyphens()
```

### `polish.add_soft_hyphens` — 添加软连字符

为正文中的长单词自动添加软连字符（U+00AD），便于阅读器断词。

```python
polish.add_soft_hyphens() -> dict
```

- **返回值**：`dict` 报告字典（changed / report）。
- **注意**：此函数会修改书籍内容。

```python
polish.add_soft_hyphens()
```

### `polish.upgrade_book` — 升级书籍内部结构

把 EPUB2 的书籍升级为 EPUB3 结构（生成导航文档等）。

```python
polish.upgrade_book() -> dict
```

- **返回值**：`dict` 报告字典（changed / report）。
- **注意**：此函数会修改书籍内容。

```python
print(polish.upgrade_book()["report"])
```

### `polish.compress_images` — 无损压缩图片

对书籍中的所有图片做无损压缩，减小体积。

```python
polish.compress_images() -> dict
```

- **返回值**：`dict` 报告字典（changed / report）。
- **注意**：此函数会修改书籍内容。

```python
print(polish.compress_images()["report"])
```

### `polish.add_jacket` — 插入书籍简介页

在书首插入/替换一个「书籍简介（metadata jacket）」页面。

```python
polish.add_jacket() -> dict
```

- **返回值**：`dict` 报告字典（changed / report）。
- **注意**：此函数会修改书籍内容。

```python
polish.add_jacket()
```

### `polish.remove_jacket` — 移除书籍简介页

删除书籍中的「书籍简介（metadata jacket）」页面（如果存在）。

```python
polish.remove_jacket() -> dict
```

- **返回值**：`dict` 报告字典（changed / report）。
- **注意**：此函数会修改书籍内容。

```python
polish.remove_jacket()
```

### `polish.help` — 查看 polish 各动作说明

返回 polish 命名空间下各优化动作的一句话说明（便于在脚本中查阅）。

```python
polish.help() -> list[dict]
```

- **返回值**：`list[dict]` 列表，每项为 {"name": 函数名, "title": 标题, "summary": 摘要}。

```python
for h in polish.help():
    print(h["name"], "-", h["summary"])
```

## 文本与 HTML 工具（`text`）

与书籍无关的文本处理工具：统计字数、HTML 转义/反转义、去除标签、提取正文、查找与替换。

### `text.count` — 统计文本长度与字数

统计一段文本的总字符数、中文字符数、非空白字符数与行数。

```python
text.count(s: str) -> dict
```

返回字典：
  chars      总字符数（含换行与空格）
  non_space  非空白字符数
  cjk        中文字符（汉字）个数
  lines      行数
  chinese_chars  与 cjk 相同（兼容别名）

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 要统计的文本。 |

- **返回值**：`dict` 统计结果字典。

```python
print(text.count("你好，世界！"))
```

### `text.count_cjk` — 统计中文字数

统计一段文本中中文字符（汉字）的个数。

```python
text.count_cjk(s: str) -> int
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 要统计的文本。 |

- **返回值**：`int` 汉字个数。

```python
print(text.count_cjk("你好，世界！"), "个汉字")
```

### `text.escape` — HTML 转义

把文本中的 & < > " 等字符转义为 HTML 实体。

```python
text.escape(s: str, quote: bool = True) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 要转义的文本。 |
| `quote` | `bool` | 否 | `True` | 是否同时转义引号，默认 True。 |

- **返回值**：`str` 转义后的文本。

```python
print(text.escape("a < b & c"))
```

### `text.unescape` — HTML 反转义

把 HTML 实体（如 &amp; &lt; &#20013;）还原为普通字符。

```python
text.unescape(s: str) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 包含 HTML 实体的文本。 |

- **返回值**：`str` 反转义后的文本。

```python
print(text.unescape("&lt;p&gt;你好&lt;/p&gt;"))
```

### `text.strip_tags` — 去除 HTML 标签

删除文本中的所有 HTML 标签，只保留文本内容。

```python
text.strip_tags(s: str, keep_whitespace: bool = False) -> str
```

先移除 <script> 与 <style> 块（连同其内容），再删除所有标签，最后把多余空白压缩为单个空格。适合从 HTML 片段中提取纯文本。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 包含 HTML 的文本。 |
| `keep_whitespace` | `bool` | 否 | `False` | 为 True 时保留原有空白，默认压缩空白。 |

- **返回值**：`str` 纯文本。

```python
print(text.strip_tags("<p>你好 <b>世界</b></p>"))
```

### `text.strip_scripts` — 去除 script/style 块

删除 HTML 中的 <script> 和 <style> 块（连同其内容）。

```python
text.strip_scripts(s: str) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | HTML 文本。 |

- **返回值**：`str` 删除后的文本。

```python
print(text.strip_scripts("<style>p{}</style><p>你好</p>"))
```

### `text.replace` — 替换文本

在文本中把 old 全部替换为 new（可选是否区分大小写、是否支持正则）。

```python
text.replace(s: str, old: str, new: str, regex: bool = False, count: int = 0) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 原始文本。 |
| `old` | `str` | 是 | — | 要查找的内容（或正则表达式）。 |
| `new` | `str` | 是 | — | 替换为的内容。 |
| `regex` | `bool` | 否 | `False` | 是否把 old 当作正则表达式，默认 False。 |
| `count` | `int` | 否 | `0` | 最多替换次数，0 表示全部替换。 |

- **返回值**：`str` 替换后的文本。

```python
print(text.replace("a b a", "a", "A"))
```

### `text.find_all` — 查找所有匹配

返回文本中某个模式的所有匹配（支持正则），并可选择是否区分大小写。

```python
text.find_all(s: str, pattern: str, regex: bool = False, ignore_case: bool = True) -> list[dict]
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 原始文本。 |
| `pattern` | `str` | 是 | — | 要查找的内容（或正则表达式）。 |
| `regex` | `bool` | 否 | `False` | 是否把 pattern 当作正则表达式，默认 False。 |
| `ignore_case` | `bool` | 否 | `True` | 是否忽略大小写，默认 True。 |

- **返回值**：`list[dict]` 列表，每项为 {"text": 匹配文本, "start": 起始偏移, "end": 结束偏移}。

```python
for m in text.find_all("abc ABC", "abc"):
    print(m["start"], m["text"])
```

### `text.lines` — 按行过滤

按行筛选文本：可以按关键词过滤，也可以按行号范围截取。

```python
text.lines(s: str, keyword: str = None, start: int = None, end: int = None, as_string: bool = True) -> list[str] | str
```

返回列表或字符串（视 as_string 而定）。keyword 为关键词（包含匹配，不区分大小写）；start/end 为行号范围（从 1 开始，end 为 None 表示到文件末尾）。两者可以同时使用。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 原始文本。 |
| `keyword` | `str` | 否 | — | 可选的关键词过滤（包含匹配）。 |
| `start` | `int` | 否 | — | 起始行号（从 1 开始）。 |
| `end` | `int` | 否 | — | 结束行号（含）。 |
| `as_string` | `bool` | 否 | `True` | True 返回拼接后的字符串，False 返回列表。 |

- **返回值**：`list[str] | str` 过滤后的文本（或行列表）。

```python
print(text.lines("a\nb\nc", keyword="b"))
```

### `text.normalize_space` — 压缩空白

把文本中连续的空白（空格、制表符、换行）压缩为单个空格，并去掉首尾空白。

```python
text.normalize_space(s: str) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 原始文本。 |

- **返回值**：`str` 压缩后的文本。

```python
print(repr(text.normalize_space("  a   b\nc ")))
```

### `text.extract_cjk` — 提取中文字符

提取文本中所有的汉字（去除标点、数字、英文等）。

```python
text.extract_cjk(s: str) -> str
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 原始文本。 |

- **返回值**：`str` 只包含汉字的字符串。

```python
print(text.extract_cjk("你好，World！"))
```

## 全局辅助（`app`）

环境信息、延时等待、示例脚本等与具体操作无关的辅助函数。

### `app.info` — 环境信息

返回当前运行环境信息：calibre 版本、配置目录、是否有书籍打开、当前文件等。

```python
app.info() -> dict
```

脚本开头打印一次 app.info() 有助于确认环境。返回字典包含：
  calibre_version  calibre 版本号
  config_dir       配置文件目录
  book_open        当前是否打开了书籍
  book_title       当前书籍标题
  current_file     当前正在编辑的文件
  python_version   Python 版本

- **返回值**：`dict` 环境信息字典。

```python
info = app.info()
print("calibre", info["calibre_version"], "打开书籍:", info["book_open"])
```

### `app.sleep` — 延时等待

暂停脚本执行指定的秒数（期间会继续处理界面事件，避免界面卡死）。

```python
app.sleep(seconds: float) -> None
```

与 Python 的 time.sleep 不同，本函数在等待期间会调用 QApplication.processEvents()，因此界面不会卡住，延迟触发的对话框/预览刷新也能得到处理。在等待对话框弹出或界面刷新时很有用。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `seconds` | `float` | 是 | — | 等待的秒数。 |


```python
ui.click("action:check-book")
app.sleep(0.5)
print("检查应该开始了")
```

### `app.log` — 输出日志

向控制台输出一条日志（与 print 类似，但可以指定级别前缀）。

```python
app.log(message: str, level: str = "info") -> None
```

输出到 IDE 底部控制台的「输出」区域。级别可选 info/warn/error。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `message` | `str` | 是 | — | 日志内容。 |
| `level` | `str` | 否 | `info` | 级别："info"（默认）、"warn"、"error"。 |


```python
app.log("开始处理章节", "info")
```

### `app.version` — 插件版本

返回 BookEdit IDE 插件的版本号。

```python
app.version() -> str
```

- **返回值**：`str` 版本号字符串，如 "1.0.0"。

```python
print(app.version())
```

### `app.open_ide` — 打开 IDE 窗口

打开（或激活）BookEdit IDE 窗口。

```python
app.open_ide() -> str
```

在 bookedit 中，IDE 通常已由工具栏按钮打开。本函数可以让脚本再次激活它，例如在关闭窗口后重新打开。

- **返回值**：`str` 提示信息。

```python
app.open_ide()
```

### `app.samples` — 获取示例脚本列表

返回内置示例脚本的列表（每个示例包含标题、说明与源码）。

```python
app.samples() -> list[dict]
```

- **返回值**：`list[dict]` 列表，每项为 {"id": 标识, "title": 标题, "description": 说明, "code": 源码}。

```python
for s in app.samples():
    print(s["title"])
```

### `app.help` — 函数库速查

返回所有内置函数的分组清单（名称 + 一句话说明），适合在控制台打印速查。

```python
app.help(keyword: str = None) -> list[dict]
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `keyword` | `str` | 否 | — | 可选的关键词，只返回名称/说明包含该词的函数。 |

- **返回值**：`list[dict]` 列表，每项为 {"name": 全名, "title": 标题, "summary": 摘要}。

```python
for f in app.help("css"):
    print(f["name"], "-", f["summary"])
```


---

共 120 个内置函数。
