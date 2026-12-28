# BookEdit IDE 函数库参考

> 本文件由 `scripts/gen_functions_md.py` 根据函数注册表自动生成，请勿手工修改。
> 要补充或修正文档，请编辑 `ide/functions/*.py` 中对应 `@function(...)` 的元数据后重新生成：
>
> ```bash
> calibre-debug -e scripts/gen_functions_md.py
> ```

在 IDE 左侧函数库中单击任意函数可查看同样的中文文档；输入函数前缀、输入 `book.`、`files.` 等命名空间前缀，或导入 Python 模块后输入 `模块.`，补全列表都会给出对应成员。

共 **145** 个内置函数，分为 **13** 个命名空间。

## 目录

- [书籍与容器（`book`）](#group-book) — 18 个函数：读取和修改当前正在编辑的电子书：元数据、章节、文件清单、保存、撤销与存档点。
- [文件读写（`files`）](#group-files) — 11 个函数：读取和写入书籍内部的文本文件（HTML/CSS/OPF…）、添加/删除/重命名书内文件。
- [编辑器操作（`editor`）](#group-editor) — 27 个函数：操作 bookedit 自带的代码编辑器：打开文件、读取/替换文本、光标与选区、插入、格式化、撤销。
- [界面控件（`ui`）](#group-ui) — 15 个函数：用选择器定位 bookedit 的按钮、输入框、菜单动作等控件，并执行点击、输入、按键等操作。
- [元素审查（`inspect`）](#group-inspect) — 9 个函数：像浏览器开发者工具那样拾取 bookedit 的按钮/输入框/菜单动作，并执行点击、输入文本、发送按键等动作。
- [预览面板（`preview`）](#group-preview) — 6 个函数：控制右侧的实时预览面板：刷新、跳转锚点、在预览中查找、开关自动刷新与同步。
- [目录（`toc`）](#group-toc) — 4 个函数：读取书籍的目录（NCX/NAV）结构、生成内嵌目录页。
- [书籍检查（`check`）](#group-check) — 3 个函数：运行 bookedit 的「检查书籍」功能：找出 HTML/CSS/OPF 错误、失效链接等问题，并自动修复可修复的项。
- [书籍优化（`polish`）](#group-polish) — 11 个函数：对书籍执行自动优化：清理未使用的 CSS、智能标点、字体嵌入/子集化、升级 EPUB3、压缩图片等。
- [文本与 HTML 工具（`text`）](#group-text) — 11 个函数：与书籍无关的文本处理工具：统计字数、HTML 转义/反转义、去除标签、提取正文、查找与替换。
- [全局辅助（`app`）](#group-app) — 7 个函数：环境信息、延时等待、示例脚本等与具体操作无关的辅助函数。
- [calibre 原生 API（`native`）](#group-native) — 10 个函数：直接访问 calibre / bookedit 的原生对象与模块（Boss、主窗口、Container、QAction 等），文档中给出对应的 import 包与用法示例。
- [交互对话框（`dialog`）](#group-dialog) — 13 个函数：弹出 Qt 对话框与选择窗口：文本/数字输入、单选/多选列表、勾选列表、拖拽排序列表、文件/目录选择、表单、确认与消息提示。取消时返回 None。
- [全部函数索引（按字母排序）](#alphabetical-index)
- [关键词索引](#keyword-index)
- [选择器语法（`ui.*` / `inspect.*` 通用）](#selectors)
- [通用约定与错误提示](#conventions)

<a id="group-book"></a>

## 书籍与容器（`book`）

读取和修改当前正在编辑的电子书：元数据、章节、文件清单、保存、撤销与存档点。

**本组函数索引**：

| 函数 | 说明 | 修改书籍 |
|---|---|---|
| [`book.info`](#fn-book-info) | 书籍基本信息 | — |
| [`book.metadata`](#fn-book-metadata) | 读取元数据 | — |
| [`book.set_title`](#fn-book-set_title) | 修改书名 | 是 |
| [`book.set_authors`](#fn-book-set_authors) | 修改作者 | 是 |
| [`book.chapters`](#fn-book-chapters) | 章节列表 | — |
| [`book.spine`](#fn-book-spine) | 阅读顺序列表 | — |
| [`book.files`](#fn-book-files) | 列出书内所有文件 | — |
| [`book.exists`](#fn-book-exists) | 判断文件是否存在 | — |
| [`book.opf_name`](#fn-book-opf_name) | OPF 文件名称 | — |
| [`book.save`](#fn-book-save) | 保存书籍 | 是 |
| [`book.wait_saved`](#fn-book-wait_saved) | 等待保存完成 | — |
| [`book.is_modified`](#fn-book-is_modified) | 书籍是否已修改 | — |
| [`book.undo`](#fn-book-undo) | 撤销上一步操作 | 是 |
| [`book.redo`](#fn-book-redo) | 重做操作 | 是 |
| [`book.checkpoint`](#fn-book-checkpoint) | 创建存档点 | 是 |
| [`book.rewind`](#fn-book-rewind) | 回退到存档点 | 是 |
| [`book.path`](#fn-book-path) | 书籍文件路径 | — |
| [`book.reorder_spine`](#fn-book-reorder_spine) | 调整阅读顺序（重排 spine） | 是 |

<a id="fn-book-info"></a>

### `book.info` — 书籍基本信息

**摘要**：返回当前书籍的标题、作者、语言、类型等基本信息。

**签名**：

```python
book.info() -> dict
```

**详细说明**：返回当前在 bookedit 中打开的电子书的基本信息，包括：标题、作者、语言、出版商、所属系列、标签、以及书籍文件路径和格式（EPUB/AZW3）。如果当前没有打开书籍，会抛出错误。

**参数**：

（无参数）

**返回值**：`dict` 字典，包含 title（标题）、authors（作者列表）、language（语言代码）、book_type（格式，如 epub）、path（书籍文件路径）、file_count（文件数）、chapter_count（正文章节数）等键。

**异常**：当前没有打开书籍时抛出 IdeError。

**关键词**：`信息`、`元数据`、`标题`、`作者`、`info`、`metadata`

**示例**：

```python
info = book.info()
print("《%s》 by %s" % (info["title"], ", ".join(info["authors"])))
print("章节数:", info["chapter_count"])
```

---

<a id="fn-book-metadata"></a>

### `book.metadata` — 读取元数据

**摘要**：读取书籍的完整元数据（标题、作者、出版商、标签、标识符等）。

**签名**：

```python
book.metadata() -> dict
```

**详细说明**：返回书籍 OPF 中记录的元数据。与 book.info() 类似，但更专注于元数据字段本身，并额外包含 comments（简介）与 identifiers（ISBN 等标识符）。

**参数**：

（无参数）

**返回值**：`dict` 字典，键包括 title、authors、publisher、language、series、tags、identifiers、comments 等。

**异常**：未打开书籍时抛出 IdeError。

**关键词**：`元数据`、`meta`、`作者`、`标签`

**示例**：

```python
meta = book.metadata()
print(meta["title"], meta["authors"], meta["identifiers"])
```

---

<a id="fn-book-set_title"></a>

### `book.set_title` — 修改书名

**摘要**：修改当前书籍的书名，并标记书籍为已修改。

**签名**：

```python
book.set_title(title: str) -> str
```

**详细说明**：直接修改 OPF 中的 dc:title，即书籍书名。修改完成后 IDE 会自动刷新界面并把书籍标记为「未保存」，请记得调用 book.save() 保存。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `title` | `str` | 是 | — | 新的书名。 |

**返回值**：`str` 修改前的旧书名。

**异常**：未打开书籍时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`书名`、`标题`、`title`

**示例**：

```python
old = book.set_title("新的书名")
print("旧书名:", old)
```

---

<a id="fn-book-set_authors"></a>

### `book.set_authors` — 修改作者

**摘要**：修改当前书籍的作者列表。

**签名**：

```python
book.set_authors(authors: str | list[str]) -> list[str]
```

**详细说明**：替换 OPF 中的所有 dc:creator 元素为给定作者列表。可以是单个字符串，也可以是字符串列表。修改后会自动刷新界面并标记为未保存。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `authors` | `str \| list[str]` | 是 | — | 作者名或作者列表。 |

**返回值**：`list[str]` 修改前的作者列表。

**异常**：未打开书籍时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`作者`、`author`

**示例**：

```python
old = book.set_authors(["张三", "李四"])
print("旧作者:", old)
```

---

<a id="fn-book-chapters"></a>

### `book.chapters` — 章节列表

**摘要**：按阅读顺序列出书籍的章节（spine 中的 HTML 文档）。

**签名**：

```python
book.chapters() -> list[dict]
```

**详细说明**：返回书籍 spine（阅读顺序）中每个文档的信息：索引、书内文件名、是否线性阅读、在列表中的排序位置。这是脚本批量处理章节（如逐章替换文本）最常用的入口。

**参数**：

（无参数）

**返回值**：`list[dict]` 列表，每项为 {"index": 序号(从0开始), "name": 书内文件名, "linear": 是否属于线性阅读顺序}。

**异常**：未打开书籍时抛出 IdeError。

**关键词**：`章节`、`spine`、`目录`、`chapters`

**示例**：

```python
for ch in book.chapters():
    print(ch["index"], ch["name"])
```

---

<a id="fn-book-spine"></a>

### `book.spine` — 阅读顺序列表

**摘要**：返回 spine 中所有文档的书内文件名（按阅读顺序）。

**签名**：

```python
book.spine() -> list[str]
```

**详细说明**：等同于 [ch["name"] for ch in book.chapters()]，适合直接用于 for 循环。

**参数**：

（无参数）

**返回值**：`list[str]` 书内文件名列表。

**异常**：未打开书籍时抛出 IdeError。

**关键词**：`spine`、`阅读顺序`

**示例**：

```python
for name in book.spine():
    print(name)
```

---

<a id="fn-book-files"></a>

### `book.files` — 列出书内所有文件

**摘要**：列出书籍容器中的全部文件及其媒体类型。

**签名**：

```python
book.files() -> list[dict]
```

**详细说明**：返回书籍容器内所有文件的清单，包括正文、样式表、图片、字体、OPF 等。每个条目包含 name（书内规范名）、media_type（MIME 类型）与 kind（分类：text/style/image/font/other）。

**参数**：

（无参数）

**返回值**：`list[dict]` 列表，每项为 {"name": 文件名, "media_type": MIME 类型, "kind": 分类}。

**关键词**：`文件`、`清单`、`manifest`、`files`

**示例**：

```python
for f in book.files():
    print(f["kind"], f["name"])
```

---

<a id="fn-book-exists"></a>

### `book.exists` — 判断文件是否存在

**摘要**：检查某个书内文件是否存在。

**签名**：

```python
book.exists(name: str) -> bool
```

**详细说明**：在书籍容器中按书内文件名查找文件；支持前导斜杠、大小写不敏感与 href 形式，与 files.exists 等价。不会因文件不存在而抛异常。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 书内文件名，例如 "OEBPS/text/chapter1.xhtml"。 |

**返回值**：`bool` 存在返回 True，否则返回 False。

**异常**：未打开书籍时抛出 IdeError。

**关键词**：`存在`、`exists`

**示例**：

```python
print(book.exists("OEBPS/chapter1.xhtml"))
```

---

<a id="fn-book-opf_name"></a>

### `book.opf_name` — OPF 文件名称

**摘要**：返回当前书籍内容包（OPF）文件的书内名称。

**签名**：

```python
book.opf_name() -> str
```

**详细说明**：返回 OPF（内容包）在书籍容器中的规范文件名，可直接传给 files.read() 读取 XML。

**参数**：

（无参数）

**返回值**：`str` OPF 文件的书内规范名，例如 "OEBPS/content.opf"。

**异常**：未打开书籍时抛出 IdeError。

**关键词**：`opf`、`package`

**示例**：

```python
print("OPF:", book.opf_name())
```

---

<a id="fn-book-save"></a>

### `book.save` — 保存书籍

**摘要**：把当前书籍保存到磁盘（保存操作在后台异步进行）。

**签名**：

```python
book.save() -> str
```

**详细说明**：与点击「保存」按钮相同：先把所有编辑器中的修改提交进容器，然后由 calibre 的保存管理器在后台线程写出文件。保存是异步的，可以用 book.wait_saved() 等待保存完成。

**参数**：

（无参数）

**返回值**：`str` 提示信息。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`保存`、`save`、`写入`

**示例**：

```python
book.save()
```

---

<a id="fn-book-wait_saved"></a>

### `book.wait_saved` — 等待保存完成

**摘要**：等待后台保存任务全部完成。

**签名**：

```python
book.wait_saved(timeout: float = 30) -> bool
```

**详细说明**：book.save() 是异步的；如果你在脚本中紧接着要读取磁盘上的书籍文件，请先调用本函数。等待期间会持续处理界面事件（与 app.sleep 类似），不会让界面完全卡死。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `timeout` | `float` | 否 | `30` | 最长等待秒数，默认 30。 |

**返回值**：`bool` 保存完成返回 True，超时返回 False。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。

**关键词**：`等待`、`保存`、`wait`

**示例**：

```python
book.save()
book.wait_saved()
print("保存完成")
```

---

<a id="fn-book-is_modified"></a>

### `book.is_modified` — 书籍是否已修改

**摘要**：判断当前书籍是否有尚未保存的修改。

**签名**：

```python
book.is_modified() -> bool
```

**详细说明**：检查 bookedit 是否有尚未保存到磁盘的修改（等价于主窗口的「已修改」标记）。bookedit 本身通过工具栏「保存」动作是否可用（action_save.isEnabled()）来追踪书籍是否有未保存修改；本函数优先读取该状态，再检查编辑器是否有未提交内容、容器是否有 dirty 的已解析对象作为补充。保存书籍后返回 False。

**参数**：

（无参数）

**返回值**：`bool` 有未保存修改返回 True。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。

**关键词**：`修改`、`保存状态`

**示例**：

```python
print("有未保存的修改" if book.is_modified() else "已保存")
```

---

<a id="fn-book-undo"></a>

### `book.undo` — 撤销上一步操作

**摘要**：撤销最近一次书籍级操作（相当于工具栏的「撤销到之前」）。

**签名**：

```python
book.undo() -> None
```

**详细说明**：调用 bookedit 的全局撤销（「撤销到之前」），回退最近一次书籍级修改；与编辑器内的 editor.undo() 不同，它影响的是整个书籍容器。

**参数**：

（无参数）

**返回值**：`None` 无返回值（None）。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`撤销`、`undo`

**示例**：

```python
book.undo()
```

---

<a id="fn-book-redo"></a>

### `book.redo` — 重做操作

**摘要**：重做最近一次被撤销的书籍级操作（「撤销到之后」）。

**签名**：

```python
book.redo() -> None
```

**详细说明**：调用 bookedit 的全局重做（「撤销到之后」），恢复最近一次被全局撤销的修改。

**参数**：

（无参数）

**返回值**：`None` 无返回值（None）。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`重做`、`redo`

**示例**：

```python
book.redo()
```

---

<a id="fn-book-checkpoint"></a>

### `book.checkpoint` — 创建存档点

**摘要**：为当前书籍状态创建一个存档点，之后可以通过 book.rewind() 回退到该状态。

**签名**：

```python
book.checkpoint(msg: str = "脚本存档点") -> str
```

**详细说明**：相当于「检查点」功能：把当前书籍容器克隆一份保存进全局撤销历史。适合在脚本进行大规模修改之前先创建存档点。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `msg` | `str` | 否 | `脚本存档点` | 存档点的说明文字。 |

**返回值**：`str` 存档点说明。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`存档`、`检查点`、`checkpoint`、`回退`

**示例**：

```python
book.checkpoint("批量替换前的存档点")
```

---

<a id="fn-book-rewind"></a>

### `book.rewind` — 回退到存档点

**摘要**：丢弃当前存档点之后的所有修改，回退到上一个存档点。

**签名**：

```python
book.rewind() -> None
```

**详细说明**：调用 bookedit 的「回退到存档点」，丢弃上一个存档点之后的所有修改；可先用 book.checkpoint() 创建存档点。

**参数**：

（无参数）

**返回值**：`None` 无返回值（None）。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`回退`、`rewind`

**示例**：

```python
book.rewind()
```

---

<a id="fn-book-path"></a>

### `book.path` — 书籍文件路径

**摘要**：返回当前书籍在磁盘上的文件路径（或解包文件夹路径）。

**签名**：

```python
book.path() -> str
```

**详细说明**：直接读取当前书籍容器的 path_to_ebook；解包文件夹打开时返回文件夹路径。没有打开书籍时抛出 IdeError。

**参数**：

（无参数）

**返回值**：`str` 绝对路径。

**异常**：未打开书籍时抛出 IdeError。

**关键词**：`路径`、`path`

**示例**：

```python
print(book.path())
```

---

<a id="fn-book-reorder_spine"></a>

### `book.reorder_spine` — 调整阅读顺序（重排 spine）

**摘要**：把指定的书内文件按给定顺序移到 spine 前面，其余文件保持原有相对顺序。

**签名**：

```python
book.reorder_spine(names: list[str]) -> list[str]
```

**详细说明**：传入一个文件名列表（可只列部分文件），按列表顺序重排 spine；未列出的文件按原顺序排在其后，linear（线性阅读）标记保持不变。相当于「调整书籍阅读顺序」功能，会先提交所有编辑器修改并创建存档点。
如果传入的列表已经与当前 spine 顺序一致，则不做任何修改。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `names` | `list[str]` | 是 | — | 希望排在前面（或按此顺序排列）的书内文件名列表。 |

**返回值**：`list[str]` 重排后的 spine 文件名列表（阅读顺序）。

**异常**：未打开书籍、文件名不在 spine 中或文件不存在时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`spine`、`顺序`、`阅读顺序`、`reorder`、`重排`、`章节`

**示例**：

```python
# 把封面页和版权页排到最前面
order = book.reorder_spine(["OEBPS/text/cover.xhtml", "OEBPS/text/copyright.xhtml"])
print(order[:3])
```

---

<a id="group-files"></a>

## 文件读写（`files`）

读取和写入书籍内部的文本文件（HTML/CSS/OPF…）、添加/删除/重命名书内文件。

**本组函数索引**：

| 函数 | 说明 | 修改书籍 |
|---|---|---|
| [`files.read`](#fn-files-read) | 读取书内文件文本 | — |
| [`files.read_bytes`](#fn-files-read_bytes) | 读取书内文件字节 | — |
| [`files.write`](#fn-files-write) | 写入书内文件 | 是 |
| [`files.add`](#fn-files-add) | 添加新文件 | 是 |
| [`files.delete`](#fn-files-delete) | 删除书内文件 | 是 |
| [`files.rename`](#fn-files-rename) | 重命名书内文件 | 是 |
| [`files.mime_type`](#fn-files-mime_type) | 文件媒体类型 | — |
| [`files.size`](#fn-files-size) | 文件大小 | — |
| [`files.abspath`](#fn-files-abspath) | 文件磁盘路径 | — |
| [`files.exists`](#fn-files-exists) | 判断文件是否存在 | — |
| [`files.copy`](#fn-files-copy) | 复制书内文件 | 是 |

<a id="fn-files-read"></a>

### `files.read` — 读取书内文件文本

**摘要**：读取书内某个文本文件（HTML、CSS、OPF 等）的全部内容。

**签名**：

```python
files.read(name: str) -> str
```

**详细说明**：从书籍容器中读取指定文件并返回文本（UTF-8 解码）。支持传入书内规范名（如 "OEBPS/text/ch1.xhtml"），也支持大小写不敏感的模糊匹配。如果该文件正在编辑器中被修改但尚未保存，读取的是容器中已提交的内容；如需读取编辑器里的最新文本请使用 editor.text()。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 书内文件名，例如 "OEBPS/chapter1.xhtml"。 |

**返回值**：`str` 文件的文本内容。

**异常**：文件不存在时抛出 IdeError。

**关键词**：`读取`、`read`、`内容`、`HTML`

**示例**：

```python
html = files.read("OEBPS/chapter1.xhtml")
print(len(html), "个字符")
```

---

<a id="fn-files-read_bytes"></a>

### `files.read_bytes` — 读取书内文件字节

**摘要**：以字节形式读取书内文件（适用于图片、字体等二进制文件）。

**签名**：

```python
files.read_bytes(name: str) -> bytes
```

**详细说明**：按二进制读取，不做文本解码，适合图片、字体等非文本文件；文件不存在时抛出 IdeError。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 书内文件名。 |

**返回值**：`bytes` 文件的原始字节。

**异常**：未打开书籍或书内文件不存在时抛出 IdeError。

**关键词**：`读取`、`bytes`、`二进制`、`图片`

**示例**：

```python
raw = files.read_bytes("OEBPS/images/cover.jpg")
print(len(raw), "字节")
```

---

<a id="fn-files-write"></a>

### `files.write` — 写入书内文件

**摘要**：用给定文本覆盖书内某个已存在的文本文件。

**签名**：

```python
files.write(name: str, text: str) -> str
```

**详细说明**：把文本内容写入书内指定文件（覆盖原内容），然后自动刷新 bookedit 的文件列表、已打开的编辑器和预览。写入前会自动把编辑器中未提交的修改提交进容器，避免互相覆盖。常用于批量修改 HTML/CSS 后写回。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 书内文件名。 |
| `text` | `str` | 是 | — | 新的文件内容（文本）。 |

**返回值**：`str` 写入成功的提示信息。

**异常**：写入空内容或文件不是文本类型时可能抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`写入`、`write`、`修改`、`保存`

**示例**：

```python
html = files.read("OEBPS/ch1.xhtml")
html = html.replace("旧词", "新词")
files.write("OEBPS/ch1.xhtml", html)
```

---

<a id="fn-files-add"></a>

### `files.add` — 添加新文件

**摘要**：在书籍中添加一个新文件（HTML/CSS/图片等）。

**签名**：

```python
files.add(name: str, content: str | bytes = "", media_type: str = None, overwrite: bool = False) -> str
```

**详细说明**：调用 bookedit 的容器添加文件接口：自动写入文件内容并在 OPF manifest 中登记；如果新文件是 HTML 文档，还会自动加入 spine（阅读顺序）末尾。文件已存在时会抛出错误，可传入 overwrite=True 覆盖已有文件。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 新文件的书内名称，例如 "OEBPS/new_chapter.xhtml"。 |
| `content` | `str \| bytes` | 否 | `` | 文件内容，默认空字符串。 |
| `media_type` | `str` | 否 | — | MIME 类型，默认根据扩展名推断（.xhtml -> application/xhtml+xml）。 |
| `overwrite` | `bool` | 否 | `False` | 文件已存在时是否覆盖。 |

**返回值**：`str` 实际添加（或覆盖）后的书内文件名。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。未打开书籍或目标文件已存在（未指定 overwrite）时也抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`添加`、`新建`、`add`、`文件`、`media_type`

**示例**：

```python
files.add("OEBPS/chapter_new.xhtml", "<html><body><p>新章节</p></body></html>")
# 指定自定义 MIME 类型（例如给图片）
files.add("OEBPS/images/notes.bin", b"\x00\x01", media_type="application/octet-stream")
```

---

<a id="fn-files-delete"></a>

### `files.delete` — 删除书内文件

**摘要**：从书籍中删除一个或多个文件（同时更新 OPF manifest/spine 和目录）。

**签名**：

```python
files.delete(*names: str) -> list[str]
```

**详细说明**：删除会自动移除 OPF manifest/spine 中的引用、更新目录引用、关闭已打开的编辑器，并刷新文件列表。注意：无法删除 OPF、NCX 等必须保留的文件。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `names` | `str` | 是 | — | 要删除的一个或多个书内文件名。 |

**返回值**：`list[str]` 实际删除的文件名列表。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`删除`、`delete`、`移除`

**示例**：

```python
files.delete("OEBPS/old.xhtml")
```

---

<a id="fn-files-rename"></a>

### `files.rename` — 重命名书内文件

**摘要**：重命名书内文件，并自动更新所有指向它的链接。

**签名**：

```python
files.rename(old_name: str, new_name: str) -> str
```

**详细说明**：调用 calibre 的 rename_files，会更新书籍内所有引用该文件的链接（href/src 等），同时同步更新已打开的编辑器名称。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `old_name` | `str` | 是 | — | 原书内文件名。 |
| `new_name` | `str` | 是 | — | 新的书内文件名。 |

**返回值**：`str` 新的书内文件名。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`重命名`、`rename`、`改名`

**示例**：

```python
files.rename("OEBPS/ch1.xhtml", "OEBPS/chapter_01.xhtml")
```

---

<a id="fn-files-mime_type"></a>

### `files.mime_type` — 文件媒体类型

**摘要**：返回书内文件的 MIME 类型。

**签名**：

```python
files.mime_type(name: str) -> str
```

**详细说明**：读取容器 mime_map 中该文件的 MIME 类型；文件不存在时抛出 IdeError。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 书内文件名。 |

**返回值**：`str` MIME 类型字符串，如 "application/xhtml+xml"。

**异常**：未打开书籍或书内文件不存在时抛出 IdeError。

**关键词**：`mime`、`类型`

**示例**：

```python
print(files.mime_type("OEBPS/ch1.xhtml"))
```

---

<a id="fn-files-size"></a>

### `files.size` — 文件大小

**摘要**：返回书内文件的字节大小。

**签名**：

```python
files.size(name: str) -> int
```

**详细说明**：通过容器的 filesize 统计原始字节数（未解码），文件不存在时抛出 IdeError。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 书内文件名。 |

**返回值**：`int` 文件字节数。

**异常**：未打开书籍或书内文件不存在时抛出 IdeError。

**关键词**：`大小`、`size`

**示例**：

```python
print(files.size("OEBPS/ch1.xhtml"), "字节")
```

---

<a id="fn-files-abspath"></a>

### `files.abspath` — 文件磁盘路径

**摘要**：返回书内文件在临时解包目录中的磁盘绝对路径。

**签名**：

```python
files.abspath(name: str) -> str
```

**详细说明**：bookedit 在编辑书籍时会把书籍解包到临时目录，本函数返回指定书内文件对应的磁盘路径。这个路径通常只用于调试或与外部工具交互，请勿直接修改文件，应使用 files.write() 或 editor 相关函数。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 书内文件名。 |

**返回值**：`str` 磁盘路径字符串。

**异常**：未打开书籍或书内文件不存在时抛出 IdeError。

**关键词**：`路径`、`abspath`

**示例**：

```python
print(files.abspath("OEBPS/ch1.xhtml"))
```

---

<a id="fn-files-exists"></a>

### `files.exists` — 判断文件是否存在

**摘要**：判断书内文件是否存在（book.exists 的别名）。

**签名**：

```python
files.exists(name: str) -> bool
```

**详细说明**：与 book.exists 等价，支持大小写不敏感的模糊匹配；不会因文件不存在而抛异常。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 书内文件名。 |

**返回值**：`bool` 存在返回 True。

**异常**：未打开书籍时抛出 IdeError。

**关键词**：`存在`、`exists`

**示例**：

```python
if files.exists("OEBPS/ch1.xhtml"):
    print("存在")
```

---

<a id="fn-files-copy"></a>

### `files.copy` — 复制书内文件

**摘要**：把书内某个文件复制为一个新文件（保留原 MIME 类型）。

**签名**：

```python
files.copy(name: str, new_name: str, overwrite: bool = False) -> str
```

**详细说明**：读取源文件的原始字节并调用添加文件逻辑写入新文件，新文件的 MIME 类型与源文件一致（不会按扩展名重新猜测）。如果新文件名已存在，需要传入 overwrite=True。
复制只复制内容本身，不会自动复制 OPF 中对该文件的引用关系（链接需自行用 editor 工具修改）。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 源文件的​书内文件名。 |
| `new_name` | `str` | 是 | — | 新文件的书内文件名。 |
| `overwrite` | `bool` | 否 | `False` | 新文件已存在时是否覆盖。 |

**返回值**：`str` 新文件的书内文件名。

**异常**：源文件不存在、未打开书籍或新文件已存在（未指定 overwrite）时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`复制`、`copy`、`副本`、`文件`

**示例**：

```python
files.copy("OEBPS/text/ch1.xhtml", "OEBPS/text/ch1_copy.xhtml")
print(files.exists("OEBPS/text/ch1_copy.xhtml"))
```

---

<a id="group-editor"></a>

## 编辑器操作（`editor`）

操作 bookedit 自带的代码编辑器：打开文件、读取/替换文本、光标与选区、插入、格式化、撤销。

**本组函数索引**：

| 函数 | 说明 | 修改书籍 |
|---|---|---|
| [`editor.open`](#fn-editor-open) | 在编辑器中打开文件 | — |
| [`editor.close`](#fn-editor-close) | 关闭编辑器标签页 | — |
| [`editor.current`](#fn-editor-current) | 当前编辑的文件名 | — |
| [`editor.list`](#fn-editor-list) | 已打开的编辑器列表 | — |
| [`editor.text`](#fn-editor-text) | 读取编辑器中的文本 | — |
| [`editor.set_text`](#fn-editor-set_text) | 替换编辑器中的全部文本 | 是 |
| [`editor.insert`](#fn-editor-insert) | 在光标处插入文本 | 是 |
| [`editor.goto`](#fn-editor-goto) | 跳转到指定行 | — |
| [`editor.cursor`](#fn-editor-cursor) | 获取光标位置 | — |
| [`editor.selection`](#fn-editor-selection) | 获取选中的文本 | — |
| [`editor.select_all`](#fn-editor-select_all) | 全选 | — |
| [`editor.select`](#fn-editor-select) | 按字符偏移选中文本 | — |
| [`editor.wrap`](#fn-editor-wrap) | 包裹选中的文本 | 是 |
| [`editor.find`](#fn-editor-find) | 在编辑器中查找文本 | — |
| [`editor.undo`](#fn-editor-undo) | 编辑器撤销 | — |
| [`editor.redo`](#fn-editor-redo) | 编辑器重做 | — |
| [`editor.cut`](#fn-editor-cut) | 剪切 | — |
| [`editor.copy`](#fn-editor-copy) | 复制 | — |
| [`editor.paste`](#fn-editor-paste) | 粘贴 | — |
| [`editor.format`](#fn-editor-format) | 格式化选中文本 | 是 |
| [`editor.insert_tag`](#fn-editor-insert_tag) | 插入 HTML 标签 | 是 |
| [`editor.smart_comment`](#fn-editor-smart_comment) | 切换注释 | — |
| [`editor.sort_css`](#fn-editor-sort_css) | 排序 CSS 规则 | — |
| [`editor.change_case`](#fn-editor-change_case) | 转换选中文本大小写 | 是 |
| [`editor.modified`](#fn-editor-modified) | 编辑器是否有未提交修改 | — |
| [`editor.commit`](#fn-editor-commit) | 把编辑器内容提交到容器 | 是 |
| [`editor.focus`](#fn-editor-focus) | 聚焦编辑器 | — |

<a id="fn-editor-open"></a>

### `editor.open` — 在编辑器中打开文件

**摘要**：在 bookedit 的编辑器标签页中打开指定书内文件并切换过去。

**签名**：

```python
editor.open(name: str) -> str
```

**详细说明**：如果该文件已经在编辑器中打开，则只是切换到它的标签页；否则读取文件内容并新建一个标签页。文本类文件（HTML/CSS/OPF 等）才能用编辑器打开。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 书内文件名。 |

**返回值**：`str` 实际打开的文件名。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。

**关键词**：`打开`、`open`、`标签页`

**示例**：

```python
editor.open("OEBPS/chapter1.xhtml")
```

---

<a id="fn-editor-close"></a>

### `editor.close` — 关闭编辑器标签页

**摘要**：关闭指定文件的编辑器标签页（不传文件名则关闭当前标签页）。

**签名**：

```python
editor.close(name: str = None) -> None
```

**详细说明**：调用 bookedit 关闭指定文件对应的编辑器标签页；省略 name 时关闭当前标签页。文件当前没有在编辑器中打开时什么也不做。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 要关闭的文件名；省略则关闭当前文件。 |

**返回值**：`None` 无返回值（None）。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。

**关键词**：`关闭`、`close`

**示例**：

```python
editor.close("OEBPS/ch1.xhtml")
```

---

<a id="fn-editor-current"></a>

### `editor.current` — 当前编辑的文件名

**摘要**：返回当前标签页正在编辑的书内文件名；没有打开文件时返回 None。

**签名**：

```python
editor.current() -> str | None
```

**详细说明**：读取 bookedit 当前正在编辑的文件（boss.currently_editing）；没有打开任何编辑器时返回 None。

**参数**：

（无参数）

**返回值**：`str | None` 书内文件名或 None。

**关键词**：`当前`、`current`、`文件名`

**示例**：

```python
print("正在编辑:", editor.current())
```

---

<a id="fn-editor-list"></a>

### `editor.list` — 已打开的编辑器列表

**摘要**：列出当前在编辑器标签页中打开的所有文件名。

**签名**：

```python
editor.list() -> list[str]
```

**详细说明**：返回当前已打开编辑器标签页对应的书内文件名，按字母排序。

**参数**：

（无参数）

**返回值**：`list[str]` 文件名列表。

**关键词**：`列表`、`打开`、`tabs`

**示例**：

```python
print(editor.list())
```

---

<a id="fn-editor-text"></a>

### `editor.text` — 读取编辑器中的文本

**摘要**：读取编辑器中正在编辑的文本（包含尚未保存的修改）。

**签名**：

```python
editor.text(name: str = None) -> str
```

**详细说明**：不传文件名时读取当前标签页；传入文件名时读取对应编辑器。若指定的文件未在编辑器中打开，会自动打开它。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 可选的文件名，省略则取当前编辑器。 |

**返回值**：`str` 编辑器中的完整文本。

**异常**：指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。

**关键词**：`文本`、`text`、`内容`、`读取`

**示例**：

```python
text = editor.text()
print("当前文档共", len(text), "个字符")
```

---

<a id="fn-editor-set_text"></a>

### `editor.set_text` — 替换编辑器中的全部文本

**摘要**：用给定文本整体替换编辑器中的内容（可撤销）。

**签名**：

```python
editor.set_text(text: str, name: str = None) -> str
```

**详细说明**：替换后的内容只在编辑器中生效，尚未写入容器；调用 editor.commit() 或 book.save() 才会写回书籍。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `text` | `str` | 是 | — | 新的文本内容。 |
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

**返回值**：`int` 实际修改后的字符数。

**异常**：指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`替换`、`设置`、`set`、`文本`

**示例**：

```python
editor.set_text("<html><body><p>Hello</p></body></html>")
```

---

<a id="fn-editor-insert"></a>

### `editor.insert` — 在光标处插入文本

**摘要**：在编辑器当前光标位置插入一段文本（会替换掉当前选中的内容）。

**签名**：

```python
editor.insert(text: str, name: str = None) -> str
```

**详细说明**：通过 QTextCursor.insertText 在光标处插入文本，当前有选区时会替换选区；与 editor.set_text 不同，只改动光标位置附近的内容。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `text` | `str` | 是 | — | 要插入的文本。 |
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

**返回值**：`str` 插入的字符数说明。

**异常**：指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`插入`、`insert`、`光标`

**示例**：

```python
editor.insert("<p>新段落</p>")
```

---

<a id="fn-editor-goto"></a>

### `editor.goto` — 跳转到指定行

**摘要**：把光标移动到指定行（可指定列），并滚动到可见位置。

**签名**：

```python
editor.goto(line: int, col: int = None, name: str = None) -> str
```

**详细说明**：行号从 1 开始。传入 ``col`` 时列号从 0 开始。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `line` | `int` | 是 | — | 目标行号（从 1 开始）。 |
| `col` | `int` | 否 | — | 可选的目标列号（从 0 开始）。 |
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

**返回值**：`str` 提示信息。

**异常**：指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。

**关键词**：`跳转`、`行号`、`goto`、`定位`

**示例**：

```python
editor.goto(10)
editor.goto(10, 4)
```

---

<a id="fn-editor-cursor"></a>

### `editor.cursor` — 获取光标位置

**摘要**：返回当前光标所在的行号与列号。

**签名**：

```python
editor.cursor(name: str = None) -> dict
```

**详细说明**：读取编辑器 QTextCursor 的 blockNumber（转为从 1 开始的行号）与 positionInBlock（从 0 开始的列号）。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

**返回值**：`dict` 字典 {"line": 行号(从1开始), "col": 列号(从0开始)}。

**异常**：指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。

**关键词**：`光标`、`cursor`、`位置`

**示例**：

```python
pos = editor.cursor()
print("光标在", pos["line"], "行", pos["col"], "列")
```

---

<a id="fn-editor-selection"></a>

### `editor.selection` — 获取选中的文本

**摘要**：返回编辑器当前选中的文本；没有选中时返回空字符串。

**签名**：

```python
editor.selection(name: str = None) -> str
```

**详细说明**：读取当前编辑器中选中的文本；兼容 bookedit 不同版本中 selected_text 属性/方法的差异，没有选区时返回空字符串。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

**返回值**：`str` 选中的文本。

**异常**：指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。

**关键词**：`选区`、`selection`、`选中`

**示例**：

```python
print("选中了:", repr(editor.selection()))
```

---

<a id="fn-editor-select_all"></a>

### `editor.select_all` — 全选

**摘要**：选中编辑器中的全部文本。

**签名**：

```python
editor.select_all(name: str = None) -> None
```

**详细说明**：调用编辑器控件的 select_all()，选中整个文档。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

**返回值**：`None` 无返回值（None）。

**异常**：指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。

**关键词**：`全选`、`select_all`

**示例**：

```python
editor.select_all()
```

---

<a id="fn-editor-select"></a>

### `editor.select` — 按字符偏移选中文本

**摘要**：选中从 start 到 end（字符偏移，从 0 开始）之间的文本。

**签名**：

```python
editor.select(start: int, end: int, name: str = None) -> str
```

**详细说明**：通过 QTextCursor 设置选区：先定位到 start，再用 KeepAnchor 移动到 end；返回实际选中的文本。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `start` | `int` | 是 | — | 选区起点（字符偏移，从 0 开始）。 |
| `end` | `int` | 是 | — | 选区终点（字符偏移，不含）。 |
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

**返回值**：`str` 选中的文本。

**异常**：指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。

**关键词**：`选区`、`select`、`范围`

**示例**：

```python
editor.select(0, 50)
```

---

<a id="fn-editor-wrap"></a>

### `editor.wrap` — 包裹选中的文本

**摘要**：用前缀和后缀包裹当前选中的文本（例如用 <b>…</b> 加粗）。

**签名**：

```python
editor.wrap(prefix: str, suffix: str, name: str = None) -> str
```

**详细说明**：若当前没有选中任何文本，会在光标处插入「前缀+后缀」并把光标放到中间，方便继续输入。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `prefix` | `str` | 是 | — | 包裹在选区前面的文本。 |
| `suffix` | `str` | 是 | — | 包裹在选区后面的文本。 |
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

**返回值**：`str` 处理后的文本说明。

**异常**：指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`包裹`、`wrap`、`标签`

**示例**：

```python
editor.wrap("<em>", "</em>")
```

---

<a id="fn-editor-find"></a>

### `editor.find` — 在编辑器中查找文本

**摘要**：在编辑器中查找指定文本并把光标定位（选中）到第一个匹配处。

**签名**：

```python
editor.find(text: str, regex: bool = False, name: str = None) -> bool
```

**详细说明**：使用编辑器自带的查找实现，从当前光标位置向后查找；找完会自动回绕。找到返回 True 并选中匹配文本，找不到返回 False。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `text` | `str` | 是 | — | 要查找的文本或正则表达式。 |
| `regex` | `bool` | 否 | `False` | 为 True 时把 text 视为正则表达式。 |
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

**返回值**：`bool` 找到返回 True，否则返回 False。

**异常**：指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。

**关键词**：`查找`、`find`、`搜索`

**示例**：

```python
if editor.find("chapter"):
    print("找到了")
```

---

<a id="fn-editor-undo"></a>

### `editor.undo` — 编辑器撤销

**摘要**：撤销编辑器中最近一次输入。

**签名**：

```python
editor.undo() -> None
```

**详细说明**：调用 bookedit 的 do_editor_undo，撤销当前活动编辑器最近一次输入（不是书籍级撤销）。

**参数**：

（无参数）

**返回值**：`None` 无返回值（None）。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。

**关键词**：`撤销`、`undo`

**示例**：

```python
editor.undo()
```

---

<a id="fn-editor-redo"></a>

### `editor.redo` — 编辑器重做

**摘要**：重做编辑器中最近一次被撤销的输入。

**签名**：

```python
editor.redo() -> None
```

**详细说明**：调用 bookedit 的 do_editor_redo，重做当前活动编辑器最近一次被撤销的输入。

**参数**：

（无参数）

**返回值**：`None` 无返回值（None）。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。

**关键词**：`重做`、`redo`

**示例**：

```python
editor.redo()
```

---

<a id="fn-editor-cut"></a>

### `editor.cut` — 剪切

**摘要**：剪切编辑器中当前选中的文本到剪贴板。

**签名**：

```python
editor.cut() -> None
```

**详细说明**：调用 bookedit 的剪切动作，把当前编辑器选中的文本放入系统剪贴板。

**参数**：

（无参数）

**返回值**：`None` 无返回值（None）。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。

**关键词**：`剪切`、`cut`

**示例**：

```python
editor.cut()
```

---

<a id="fn-editor-copy"></a>

### `editor.copy` — 复制

**摘要**：复制编辑器中当前选中的文本到剪贴板。

**签名**：

```python
editor.copy() -> None
```

**详细说明**：调用 bookedit 的复制动作，把当前编辑器选中的文本放入系统剪贴板。

**参数**：

（无参数）

**返回值**：`None` 无返回值（None）。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。

**关键词**：`复制`、`copy`

**示例**：

```python
editor.copy()
```

---

<a id="fn-editor-paste"></a>

### `editor.paste` — 粘贴

**摘要**：把剪贴板内容粘贴到编辑器光标处。

**签名**：

```python
editor.paste() -> None
```

**详细说明**：调用 bookedit 的粘贴动作，把剪贴板内容插入编辑器当前光标位置。

**参数**：

（无参数）

**返回值**：`None` 无返回值（None）。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。

**关键词**：`粘贴`、`paste`

**示例**：

```python
editor.paste()
```

---

<a id="fn-editor-format"></a>

### `editor.format` — 格式化选中文本

**摘要**：对 HTML 编辑器中选中的文本应用富文本格式（加粗、斜体、下划线等）。

**签名**：

```python
editor.format(kind: str, name: str = None) -> str
```

**详细说明**：仅在 HTML 编辑器中有效。支持的格式：bold、italic、underline、strikethrough、superscript、subscript、justify-left、justify-center、justify-right、justify-fill。color 与 background-color 会弹出取色对话框，不建议在脚本中使用。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `kind` | `str` | 是 | — | 格式名称，如 "bold"、"italic"、"underline"。 |
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

**返回值**：`str` 提示信息。

**异常**：指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`格式`、`加粗`、`斜体`、`format`、`bold`

**示例**：

```python
editor.format("bold")
```

---

<a id="fn-editor-insert_tag"></a>

### `editor.insert_tag` — 插入 HTML 标签

**摘要**：在光标处插入指定名称的 HTML 标签（如 p、div、h2）。

**签名**：

```python
editor.insert_tag(tag: str, name: str = None) -> str
```

**详细说明**：调用编辑器的 insert_tag()，根据当前语法插入对应标签（HTML 编辑器中插入如 <p></p>），并把光标放到标签中间。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `tag` | `str` | 是 | — | 标签名，例如 "p"。 |
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

**返回值**：`str` 提示信息。

**异常**：指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`标签`、`tag`、`插入`

**示例**：

```python
editor.insert_tag("blockquote")
```

---

<a id="fn-editor-smart_comment"></a>

### `editor.smart_comment` — 切换注释

**摘要**：对选中内容或当前行切换注释状态（HTML/CSS 为 <!-- … -->，其它按语言语法）。

**签名**：

```python
editor.smart_comment(name: str = None) -> None
```

**详细说明**：调用编辑器自带的 smart_comment()，对选中文本或当前行切换块注释/行注释（HTML/CSS 使用对应注释语法）。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

**返回值**：`None` 无返回值（None）。

**异常**：指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。

**关键词**：`注释`、`comment`

**示例**：

```python
editor.smart_comment()
```

---

<a id="fn-editor-sort_css"></a>

### `editor.sort_css` — 排序 CSS 规则

**摘要**：对 CSS 编辑器中选中的规则（或整个样式表）按选择器排序。

**签名**：

```python
editor.sort_css(name: str = None) -> None
```

**详细说明**：仅在 CSS 编辑器中有效：调用编辑器 sort_css() 按选择器顺序重排样式规则；当前编辑器不是 CSS 语法时会抛出 IdeError。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

**返回值**：`None` 无返回值（None）。

**异常**：指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。

**关键词**：`css`、`排序`、`sort`

**示例**：

```python
editor.sort_css()
```

---

<a id="fn-editor-change_case"></a>

### `editor.change_case` — 转换选中文本大小写

**摘要**：把选中的文本转换为小写、大写、首字母大写等。

**签名**：

```python
editor.change_case(action: str, name: str = None) -> str
```

**详细说明**：action 可取：lower（小写）、upper（大写）、capitalize（句首大写）、title（每词首字母大写）、swap（反转大小写）。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `action` | `str` | 是 | — | "lower"、"upper"、"capitalize"、"title" 或 "swap"。 |
| `name` | `str` | 否 | — | 可选的文件名，省略则操作当前编辑器。 |

**返回值**：`str` 提示信息。

**异常**：指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`大小写`、`case`、`转换`

**示例**：

```python
editor.change_case("upper")
```

---

<a id="fn-editor-modified"></a>

### `editor.modified` — 编辑器是否有未提交修改

**摘要**：判断编辑器中的文本是否被修改过（与容器中的内容不一致）。

**签名**：

```python
editor.modified(name: str = None) -> bool
```

**详细说明**：检查编辑器的 is_synced_to_container / is_modified 状态；内容与容器不一致或有未提交修改时返回 True。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 可选的文件名，省略则取当前编辑器。 |

**返回值**：`bool` 已修改返回 True。

**异常**：指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。

**关键词**：`修改`、`同步`、`modified`

**示例**：

```python
print("有修改" if editor.modified() else "未修改")
```

---

<a id="fn-editor-commit"></a>

### `editor.commit` — 把编辑器内容提交到容器

**摘要**：把编辑器里尚未提交的修改写回书籍容器（不保存到磁盘）。

**签名**：

```python
editor.commit(name: str = None) -> str
```

**详细说明**：提交后，files.read() 就能读到最新内容；它会把修改计入书籍的「未保存」状态。若想同时保存到磁盘，请再调用 book.save()。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 可选的文件名，省略则提交当前编辑器。 |

**返回值**：`str` 提示信息。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`提交`、`commit`、`同步`

**示例**：

```python
editor.commit()
book.save()
```

---

<a id="fn-editor-focus"></a>

### `editor.focus` — 聚焦编辑器

**摘要**：把键盘焦点交给当前（或指定）编辑器。

**签名**：

```python
editor.focus(name: str = None) -> None
```

**详细说明**：调用编辑器控件的 set_focus()，把键盘焦点切到编辑器（省略 name 时作用于当前编辑器）。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 可选的文件名，省略则聚焦当前编辑器。 |

**返回值**：`None` 无返回值（None）。

**异常**：指定文件不存在、未打开书籍或无法打开编辑器时抛出 IdeError。

**关键词**：`聚焦`、`焦点`、`focus`

**示例**：

```python
editor.focus()
```

---

<a id="group-ui"></a>

## 界面控件（`ui`）

用选择器定位 bookedit 的按钮、输入框、菜单动作等控件，并执行点击、输入、按键等操作。

**本组函数索引**：

| 函数 | 说明 | 修改书籍 |
|---|---|---|
| [`ui.find`](#fn-ui-find) | 查找控件 | — |
| [`ui.find_all`](#fn-ui-find_all) | 查找所有匹配控件 | — |
| [`ui.click`](#fn-ui-click) | 点击按钮（或触发动作） | — |
| [`ui.set_text`](#fn-ui-set_text) | 设置输入框文本 | — |
| [`ui.type_text`](#fn-ui-type_text) | 模拟键盘输入文本 | — |
| [`ui.send_key`](#fn-ui-send_key) | 发送按键 | — |
| [`ui.set_checked`](#fn-ui-set_checked) | 设置勾选状态 | — |
| [`ui.focus`](#fn-ui-focus) | 让控件获得焦点 | — |
| [`ui.trigger`](#fn-ui-trigger) | 触发动作 | — |
| [`ui.buttons`](#fn-ui-buttons) | 列出按钮 | — |
| [`ui.inputs`](#fn-ui-inputs) | 列出输入控件 | — |
| [`ui.actions`](#fn-ui-actions) | 列出动作（菜单/工具栏命令） | — |
| [`ui.status`](#fn-ui-status) | 在状态栏显示消息 | — |
| [`ui.dialogs`](#fn-ui-dialogs) | 列出当前对话框 | — |
| [`ui.process_events`](#fn-ui-process_events) | 处理待处理的界面事件 | — |

<a id="fn-ui-find"></a>

### `ui.find` — 查找控件

**摘要**：按选择器查找控件，返回第一个匹配控件的详细信息（字典）。

**签名**：

```python
ui.find(selector: str) -> dict | None
```

**详细说明**：选择器语法：
  action:save-book          按 QAction 的 sid 查找（菜单/工具栏动作）
  action:保存               按动作显示文本查找
  #objectName               按 objectName 精确查找
  .QPushButton              按控件类名查找（含子类）
  QLineEdit[placeholder=搜索]  按类名 + 属性查找
  text:保存                 按按钮/标签的显示文本查找
  kind:button               按类别查找（button/input/check/list/menu/action/other）
找不到时返回 None。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 选择器字符串。 |

**返回值**：`dict | None` 控件信息字典（class、objectName、text、tooltip、selector、geometry 等），找不到返回 None。

**关键词**：`查找`、`控件`、`find`、`选择器`、`selector`

**示例**：

```python
info = ui.find("action:save-book")
print(info["text"], info["selector"])
```

---

<a id="fn-ui-find_all"></a>

### `ui.find_all` — 查找所有匹配控件

**摘要**：按选择器返回所有匹配控件的详细信息列表。

**签名**：

```python
ui.find_all(selector: str) -> list[dict]
```

**详细说明**：与 ui.find 使用相同的选择器语法，但返回所有匹配控件；适合批量检查按钮/输入框等同类控件。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 选择器字符串。 |

**返回值**：`list[dict]` 控件信息字典列表（可能为空）。

**关键词**：`查找`、`全部`、`find_all`

**示例**：

```python
for w in ui.find_all(".QLineEdit"):
    print(w["objectName"], w["placeholder"])
```

---

<a id="fn-ui-click"></a>

### `ui.click` — 点击按钮（或触发动作）

**摘要**：用选择器定位按钮并点击它；若匹配到的是 QAction 则触发该动作。

**签名**：

```python
ui.click(selector: str) -> str
```

**详细说明**：这是最常用的界面操作函数。例如：
  ui.click("action:save-book")   # 触发「保存」动作
  ui.click("text:确定")           # 点击文本为「确定」的按钮
  ui.click("#open-button")       # 按 objectName 点击
如果控件被禁用，会抛出错误并提示当前状态。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 目标控件或动作的选择器。 |

**返回值**：`str` 操作结果说明。

**异常**：找不到控件、控件被禁用、或控件不可点击时抛出 IdeError。

**关键词**：`点击`、`按钮`、`click`、`触发`、`动作`

**示例**：

```python
ui.click("action:save-book")
```

---

<a id="fn-ui-set_text"></a>

### `ui.set_text` — 设置输入框文本

**摘要**：把文本写入输入控件（QLineEdit / QTextEdit / QPlainTextEdit / QComboBox 等）。

**签名**：

```python
ui.set_text(selector: str, text: str) -> str
```

**详细说明**：与模拟键盘输入不同，本函数直接调用控件的 setText/setPlainText，速度快且不受焦点影响；适合填写搜索框、重命名对话框等。对于 QComboBox，会优先按文本选择已有条目。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 输入控件的选择器。 |
| `text` | `str` | 是 | — | 要写入的文本。 |

**返回值**：`str` 操作结果说明。

**异常**：找不到控件、控件被禁用、或控件不是文本输入控件时抛出 IdeError。

**关键词**：`输入`、`文本框`、`set_text`、`lineedit`

**示例**：

```python
ui.set_text("#search-input", "章节标题")
```

---

<a id="fn-ui-type_text"></a>

### `ui.type_text` — 模拟键盘输入文本

**摘要**：像用户打字一样向输入控件逐字键入文本（会先让控件获得焦点）。

**签名**：

```python
ui.type_text(selector: str, text: str) -> str
```

**详细说明**：使用 Qt 的 QTest.keyClicks 模拟真实键盘事件，适合需要触发输入框信号（如实时搜索、自动补全）的场景。若只需赋值，请用 ui.set_text。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 输入控件的选择器。 |
| `text` | `str` | 是 | — | 要键入的文本。 |

**返回值**：`str` 操作结果说明。

**异常**：找不到匹配的控件（或控件不可用时）抛出 IdeError。

**关键词**：`键入`、`模拟输入`、`type_text`、`键盘`

**示例**：

```python
ui.type_text("#search-input", "abc")
```

---

<a id="fn-ui-send_key"></a>

### `ui.send_key` — 发送按键

**摘要**：向指定控件（或当前窗口）发送一次按键/快捷键。

**签名**：

```python
ui.send_key(selector: str | None, keys: str) -> str
```

**详细说明**：先让目标控件获得焦点，然后发送按键事件。selector 传 None 时向bookedit 主窗口发送（适合触发全局快捷键）。
按键序列写法与 Qt 一致，例如 "Ctrl+S"、"F5"、"Return"、"Tab"、"Escape"、"Up"、"Down"、"Ctrl+Shift+F7"。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 否 | — | 目标控件的选择器；传 None 表示主窗口。 |
| `keys` | `str` | 是 | — | 按键序列，如 "Ctrl+S"、"F5"、"Return"。 |

**返回值**：`str` 操作结果说明。

**异常**：按键序列无法识别时抛出 IdeError。

**关键词**：`按键`、`快捷键`、`send_key`、`key`、`键盘`

**示例**：

```python
ui.send_key(None, "Ctrl+S")      # 触发保存快捷键
ui.send_key("#search-input", "Return")  # 在搜索框里按回车
```

---

<a id="fn-ui-set_checked"></a>

### `ui.set_checked` — 设置勾选状态

**摘要**：设置复选框 / 单选按钮 / 可勾选按钮的勾选状态。

**签名**：

```python
ui.set_checked(selector: str, checked: bool) -> str
```

**详细说明**：调用 selector.perform 的 set_checked 动作，适用于 QCheckBox、QRadioButton 与可勾选按钮；控件不存在或不可勾选时抛出 IdeError。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 可勾选控件的选择器。 |
| `checked` | `bool` | 是 | — | True 勾选，False 取消勾选。 |

**返回值**：`str` 操作结果说明。

**异常**：找不到匹配的控件（或控件不可用时）抛出 IdeError。

**关键词**：`勾选`、`复选框`、`checkbox`、`set_checked`

**示例**：

```python
ui.set_checked("#auto-reload-preview", True)
```

---

<a id="fn-ui-focus"></a>

### `ui.focus` — 让控件获得焦点

**摘要**：把键盘焦点交给指定控件。

**签名**：

```python
ui.focus(selector: str) -> str
```

**详细说明**：通过选择器定位控件并调用 focus 动作，使其获得键盘输入焦点。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 目标控件的选择器。 |

**返回值**：`str` 操作结果说明。

**异常**：找不到匹配的控件（或控件不可用时）抛出 IdeError。

**关键词**：`焦点`、`focus`

**示例**：

```python
ui.focus("#search-input")
```

---

<a id="fn-ui-trigger"></a>

### `ui.trigger` — 触发动作

**摘要**：触发一个 QAction（菜单项/工具栏动作），相当于点击它。

**签名**：

```python
ui.trigger(sid: str) -> str
```

**详细说明**：与 ui.click 的区别：ui.trigger 只接受 QAction（按 sid 或文本匹配），不匹配普通控件。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `sid` | `str` | 是 | — | 动作的 sid（如 "save-book"）或显示文本（如 "保存"）。 |

**返回值**：`str` 操作结果说明。

**异常**：动作不存在或被禁用时抛出 IdeError。

**关键词**：`动作`、`trigger`、`菜单`

**示例**：

```python
ui.trigger("save-book")
```

---

<a id="fn-ui-buttons"></a>

### `ui.buttons` — 列出按钮

**摘要**：列出当前界面中所有按钮（QPushButton / QToolButton 等）及其文本与选择器。

**签名**：

```python
ui.buttons(visible_only: bool = True) -> list[dict]
```

**详细说明**：适合在不知道选择器时先「探路」：打印出所有按钮的 selector 与文本，再决定点击哪个。返回值可直接传给 ui.click。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `visible_only` | `bool` | 否 | `True` | 是否只列出当前可见的按钮，默认 True。 |

**返回值**：`list[dict]` 列表，每项含 selector、text、objectName、class、enabled、tooltip。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。

**关键词**：`按钮`、`buttons`、`列表`、`列举`

**示例**：

```python
for w in ui.buttons():
    print(w["selector"], "=>", w["text"])
```

---

<a id="fn-ui-inputs"></a>

### `ui.inputs` — 列出输入控件

**摘要**：列出当前界面中所有文本输入控件及其选择器。

**签名**：

```python
ui.inputs(visible_only: bool = True) -> list[dict]
```

**详细说明**：遍历界面控件树，筛选 QLineEdit / QTextEdit / QPlainTextEdit / QComboBox 等可编辑输入控件并返回描述列表，默认只列可见控件。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `visible_only` | `bool` | 否 | `True` | 是否只列出当前可见的输入控件，默认 True。 |

**返回值**：`list[dict]` 列表，每项含 selector、class、objectName、value、placeholder、enabled。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。

**关键词**：`输入框`、`inputs`、`列表`、`列举`

**示例**：

```python
for w in ui.inputs():
    print(w["selector"], "=>", w["placeholder"])
```

---

<a id="fn-ui-actions"></a>

### `ui.actions` — 列出动作（菜单/工具栏命令）

**摘要**：列出 bookedit 中所有 QAction 动作及其 sid 与文本。

**签名**：

```python
ui.actions(keyword: str = None) -> list[dict]
```

**详细说明**：bookedit 的每个菜单项、工具栏按钮背后都是一个 QAction，并有一个唯一的 sid（如 save-book、check-book、edit-toc）。用本函数可以查看全部 sid，然后用 ui.trigger("save-book") 或 ui.click("action:save-book") 触发。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `keyword` | `str` | 否 | — | 可选的关键词过滤（匹配 sid 或文本）。 |

**返回值**：`list[dict]` 列表，每项含 sid、text、enabled、selector。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。

**关键词**：`动作`、`actions`、`菜单`、`sid`、`列表`

**示例**：

```python
for a in ui.actions("toc"):
    print(a["sid"], a["text"])
```

---

<a id="fn-ui-status"></a>

### `ui.status` — 在状态栏显示消息

**摘要**：在 bookedit 底部状态栏显示一条提示消息。

**签名**：

```python
ui.status(message: str, timeout: float = 5) -> None
```

**详细说明**：调用主窗口的 show_status_message() 在底部状态栏显示消息，timeout 为显示秒数（默认 5）。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `message` | `str` | 是 | — | 要显示的消息文本。 |
| `timeout` | `float` | 否 | `5` | 显示秒数，默认 5 秒。 |

**返回值**：`None` 无返回值（None）。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。

**关键词**：`状态栏`、`消息`、`status`

**示例**：

```python
ui.status("脚本执行完毕")
```

---

<a id="fn-ui-dialogs"></a>

### `ui.dialogs` — 列出当前对话框

**摘要**：列出当前界面中所有可见的顶层窗口（包括消息框、设置对话框等）。

**签名**：

```python
ui.dialogs() -> list[dict]
```

**详细说明**：用于确认某个对话框是否已经弹出，或获取它的标题。如果某个操作弹出了阻塞式对话框，脚本会停在对话框处等待用户操作；若要让脚本自动处理它，可以先通过定时/线程方式调用本函数——但更推荐用 ui.send_key / ui.click 在对话框弹出前就安排好。

**参数**：

（无参数）

**返回值**：`list[dict]` 列表，每项含 class、title、selector、enabled、geometry。

**关键词**：`对话框`、`窗口`、`dialogs`

**示例**：

```python
for w in ui.dialogs():
    print(w["title"], w["class"])
```

---

<a id="fn-ui-process_events"></a>

### `ui.process_events` — 处理待处理的界面事件

**摘要**：立即处理 Qt 事件队列，让刚触发的界面操作（如点击）生效。

**签名**：

```python
ui.process_events() -> None
```

**详细说明**：某些界面操作是异步的（例如点击后才会弹出对话框）。在脚本里可以调用 ui.process_events() 或 app.sleep(0.2) 让界面事件得到处理。

**参数**：

（无参数）

**返回值**：`None` 无返回值（None）。

**关键词**：`事件`、`刷新`、`process_events`

**示例**：

```python
ui.click("action:check-book")
ui.process_events()
```

---

<a id="group-inspect"></a>

## 元素审查（`inspect`）

像浏览器开发者工具那样拾取 bookedit 的按钮/输入框/菜单动作，并执行点击、输入文本、发送按键等动作。

**本组函数索引**：

| 函数 | 说明 | 修改书籍 |
|---|---|---|
| [`inspect.pick`](#fn-inspect-pick) | 拾取控件（元素审查） | — |
| [`inspect.click`](#fn-inspect-click) | 点击控件 | — |
| [`inspect.trigger`](#fn-inspect-trigger) | 触发动作 | — |
| [`inspect.set_text`](#fn-inspect-set_text) | 设置输入框文本 | — |
| [`inspect.type_text`](#fn-inspect-type_text) | 模拟键入文本 | — |
| [`inspect.send_key`](#fn-inspect-send_key) | 发送按键 | — |
| [`inspect.set_checked`](#fn-inspect-set_checked) | 设置勾选状态 | — |
| [`inspect.focus`](#fn-inspect-focus) | 让控件获得焦点 | — |
| [`inspect.describe`](#fn-inspect-describe) | 查看控件详情 | — |

<a id="fn-inspect-pick"></a>

### `inspect.pick` — 拾取控件（元素审查）

**摘要**：进入元素审查模式：鼠标在 bookedit 界面上的控件悬停时高亮，单击即选中该控件。

**签名**：

```python
inspect.pick() -> dict | None
```

**详细说明**：调用后光标工具会进入拾取状态：
  - 鼠标移动到某个按钮/输入框/菜单动作上时，该控件会被高亮框标出；
  - 单击左键选中它（不会触发它原本的点击动作）；
  - 按 Esc 或单击右键取消。
返回该控件的描述字典（包含推荐选择器 selector、候选选择器列表、类名、文本等），取消时返回 None。这个选择器可以直接传给 ui.click / inspect.click 等函数。
注意：本函数会阻塞脚本直到你选中控件或取消。

**参数**：

（无参数）

**返回值**：`dict | None` 控件描述字典；用户取消时返回 None。字典中的 "selector" 键即推荐选择器。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。

**关键词**：`审查`、`拾取`、`元素`、`pick`、`inspect`、`选择器`

**示例**：

```python
el = inspect.pick()
if el:
    print("选中的控件:", el["class"], el["text"])
    inspect.click(el["selector"])
```

---

<a id="fn-inspect-click"></a>

### `inspect.click` — 点击控件

**摘要**：点击选择器定位到的按钮；若匹配到 QAction 则触发该动作。

**签名**：

```python
inspect.click(selector: str) -> str
```

**详细说明**：与 ui.click 相同，但归类在「元素审查」分组下，便于审查后紧跟着执行动作。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 控件的选择器（可由 inspect.pick 的返回值获得）。 |

**返回值**：`str` 操作结果说明。

**异常**：找不到匹配的控件（或控件不可用时）抛出 IdeError。

**关键词**：`点击`、`click`、`审查`

**示例**：

```python
inspect.click("action:save-book")
```

---

<a id="fn-inspect-trigger"></a>

### `inspect.trigger` — 触发动作

**摘要**：触发选择器定位到的 QAction（菜单项/工具栏命令）。

**签名**：

```python
inspect.trigger(selector: str) -> str
```

**详细说明**：只接受能解析为 QAction 的选择器（如 action:save-book 或 action:保存），调用其 trigger；如果匹配到普通控件会抛出 IdeError，需改用 inspect.click。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 指向 QAction 的选择器（如 "action:save-book"）。 |

**返回值**：`str` 操作结果说明。

**异常**：条件不满足时抛出 IdeError（详见详细说明）。

**关键词**：`触发`、`动作`、`trigger`

**示例**：

```python
inspect.trigger("action:save-book")
```

---

<a id="fn-inspect-set_text"></a>

### `inspect.set_text` — 设置输入框文本

**摘要**：把文本直接写入输入控件（QLineEdit/QTextEdit/QPlainTextEdit/QComboBox 等）。

**签名**：

```python
inspect.set_text(selector: str, text: str) -> str
```

**详细说明**：直接调用控件 setText/setPlainText（QComboBox 按条目选择），不依赖焦点，速度比 type_text 快；适用于 QLineEdit / QTextEdit / QPlainTextEdit / QComboBox 等。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 输入控件的选择器。 |
| `text` | `str` | 是 | — | 要写入的文本。 |

**返回值**：`str` 操作结果说明。

**异常**：找不到匹配的控件（或控件不可用时）抛出 IdeError。

**关键词**：`输入`、`设置文本`、`set_text`

**示例**：

```python
inspect.set_text("#search-input", "章节")
```

---

<a id="fn-inspect-type_text"></a>

### `inspect.type_text` — 模拟键入文本

**摘要**：向输入控件逐字模拟键盘输入文本（会触发实时搜索等信号）。

**签名**：

```python
inspect.type_text(selector: str, text: str) -> str
```

**详细说明**：使用 simulate_key_clicks 逐字合成键盘事件，会触发输入框的 textChanged 等信号，适合需要模拟真实输入的实时搜索场景。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 输入控件的选择器。 |
| `text` | `str` | 是 | — | 要键入的文本。 |

**返回值**：`str` 操作结果说明。

**异常**：找不到匹配的控件（或控件不可用时）抛出 IdeError。

**关键词**：`键入`、`模拟输入`、`type_text`

**示例**：

```python
inspect.type_text("#search-input", "abc")
```

---

<a id="fn-inspect-send_key"></a>

### `inspect.send_key` — 发送按键

**摘要**：向指定控件（或主窗口）发送一次按键/快捷键。

**签名**：

```python
inspect.send_key(selector: str | None, keys: str) -> str
```

**详细说明**：按键序列写法与 Qt 一致，如 "Ctrl+S"、"F5"、"Return"、"Tab"、"Escape"、"Up"、"Down"。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 否 | — | 目标控件选择器；传 None 表示向主窗口发送。 |
| `keys` | `str` | 是 | — | 按键序列，如 "Ctrl+S"。 |

**返回值**：`str` 操作结果说明。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。

**关键词**：`按键`、`快捷键`、`send_key`

**示例**：

```python
inspect.send_key(None, "Ctrl+S")
```

---

<a id="fn-inspect-set_checked"></a>

### `inspect.set_checked` — 设置勾选状态

**摘要**：设置复选框 / 单选按钮 / 可勾选按钮的勾选状态。

**签名**：

```python
inspect.set_checked(selector: str, checked: bool) -> str
```

**详细说明**：调用 selector.perform 的 set_checked 动作，设置 QCheckBox、QRadioButton 或可勾选按钮的勾选状态；选择器没有匹配到控件时抛出 IdeError。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 可勾选控件的选择器。 |
| `checked` | `bool` | 是 | — | True 勾选，False 取消勾选。 |

**返回值**：`str` 操作结果说明。

**异常**：找不到匹配的控件（或控件不可用时）抛出 IdeError。

**关键词**：`勾选`、`复选框`、`set_checked`

**示例**：

```python
inspect.set_checked("#auto-reload-preview", True)
```

---

<a id="fn-inspect-focus"></a>

### `inspect.focus` — 让控件获得焦点

**摘要**：把键盘焦点交给选择器定位到的控件。

**签名**：

```python
inspect.focus(selector: str) -> str
```

**详细说明**：通过选择器定位控件并让它获得键盘焦点（等价于 ui.focus）。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 目标控件的选择器。 |

**返回值**：`str` 操作结果说明。

**异常**：找不到匹配的控件（或控件不可用时）抛出 IdeError。

**关键词**：`焦点`、`focus`

**示例**：

```python
inspect.focus("#search-input")
```

---

<a id="fn-inspect-describe"></a>

### `inspect.describe` — 查看控件详情

**摘要**：返回选择器定位到的控件的完整信息（不做任何操作）。

**签名**：

```python
inspect.describe(selector: str) -> dict | None
```

**详细说明**：与 ui.find 类似，但返回完整的控件描述字典（class、objectName、text、value、geometry、path、selectors 等）；找不到时返回 None。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `selector` | `str` | 是 | — | 控件选择器。 |

**返回值**：`dict | None` 控件描述字典；找不到返回 None。

**关键词**：`描述`、`详情`、`describe`、`查看`

**示例**：

```python
print(inspect.describe("action:save-book"))
```

---

<a id="group-preview"></a>

## 预览面板（`preview`）

控制右侧的实时预览面板：刷新、跳转锚点、在预览中查找、开关自动刷新与同步。

**本组函数索引**：

| 函数 | 说明 | 修改书籍 |
|---|---|---|
| [`preview.refresh`](#fn-preview-refresh) | 刷新预览 | — |
| [`preview.show`](#fn-preview-show) | 在预览中显示指定文件 | — |
| [`preview.anchor`](#fn-preview-anchor) | 跳转到锚点 | — |
| [`preview.find`](#fn-preview-find) | 在预览中查找文本 | — |
| [`preview.auto_reload`](#fn-preview-auto_reload) | 开关自动刷新预览 | — |
| [`preview.split_mode`](#fn-preview-split_mode) | 开关预览分屏 | — |

<a id="fn-preview-refresh"></a>

### `preview.refresh` — 刷新预览

**摘要**：立即刷新右侧的文件预览面板。

**签名**：

```python
preview.refresh() -> str
```

**详细说明**：调用预览面板控件的 refresh() 方法，让预览内容立即重新加载当前编辑的文件。

**参数**：

（无参数）

**返回值**：`str` 提示信息。

**异常**：预览面板不可用时抛出 IdeError。

**关键词**：`刷新`、`预览`、`refresh`

**示例**：

```python
preview.refresh()
```

---

<a id="fn-preview-show"></a>

### `preview.show` — 在预览中显示指定文件

**摘要**：让预览面板显示指定的书内文件（不传则显示当前正在编辑的文件）。

**签名**：

```python
preview.show(name: str = None) -> str
```

**详细说明**：若省略 name，则取当前正在编辑的文件并使用 runtime.resolve_name 规范化；找不到预览面板或文件不存在时抛出 IdeError。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 否 | — | 要预览的书内文件名；省略则显示当前编辑文件。 |

**返回值**：`str` 实际预览的文件名。

**异常**：未打开书籍时抛出 IdeError。预览面板不可用时抛出 IdeError。

**关键词**：`显示`、`预览`、`show`

**示例**：

```python
preview.show("OEBPS/chapter1.xhtml")
```

---

<a id="fn-preview-anchor"></a>

### `preview.anchor` — 跳转到锚点

**摘要**：让预览面板滚动到指定锚点（元素 id）。

**签名**：

```python
preview.anchor(anchor: str) -> None
```

**详细说明**：调用预览控件的 go_to_anchor(anchor)，锚点即 HTML 元素的 id；会滚动预览面板到对应位置。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `anchor` | `str` | 是 | — | 锚点名，即 HTML 元素的 id。 |

**返回值**：`None` 无返回值（None）。

**异常**：预览面板不可用时抛出 IdeError。

**关键词**：`锚点`、`跳转`、`anchor`

**示例**：

```python
preview.anchor("chapter2")
```

---

<a id="fn-preview-find"></a>

### `preview.find` — 在预览中查找文本

**摘要**：在预览面板中查找指定文本并高亮第一个匹配。

**签名**：

```python
preview.find(text: str) -> None
```

**详细说明**：设置预览面板搜索框的文本并调用 find_next()，高亮第一个匹配；需要预览面板已打开，否则 _preview() 会抛出 IdeError。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `text` | `str` | 是 | — | 要查找的文本。 |

**返回值**：`None` 无返回值（None）。

**异常**：预览面板不可用时抛出 IdeError。

**关键词**：`查找`、`预览`、`find`

**示例**：

```python
preview.find("第一章")
```

---

<a id="fn-preview-auto_reload"></a>

### `preview.auto_reload` — 开关自动刷新预览

**摘要**：设置「自动刷新预览」选项的开关状态。

**签名**：

```python
preview.auto_reload(enabled: bool = True) -> str
```

**详细说明**：通过 bookedit 动作 auto-reload-preview 的 setChecked 切换自动刷新预览开关；找不到该动作时抛出 IdeError。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `enabled` | `bool` | 否 | `True` | True 开启自动刷新，False 关闭。 |

**返回值**：`str` 当前的开关状态说明。

**异常**：条件不满足时抛出 IdeError（详见详细说明）。

**关键词**：`自动刷新`、`preview`、`auto`

**示例**：

```python
preview.auto_reload()
```

---

<a id="fn-preview-split_mode"></a>

### `preview.split_mode` — 开关预览分屏

**摘要**：切换预览面板的「分屏」模式（把当前 HTML 文件在预览中分成两部分显示）。

**签名**：

```python
preview.split_mode(enabled: bool = True) -> str
```

**详细说明**：通过 bookedit 动作 split-in-preview 的 setChecked 切换预览分屏；找不到该动作时抛出 IdeError。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `enabled` | `bool` | 否 | `True` | True 开启分屏，False 关闭。 |

**返回值**：`str` 当前状态说明。

**异常**：条件不满足时抛出 IdeError（详见详细说明）。

**关键词**：`分屏`、`split`、`预览`

**示例**：

```python
preview.split_mode(True)
```

---

<a id="group-toc"></a>

## 目录（`toc`）

读取书籍的目录（NCX/NAV）结构、生成内嵌目录页。

**本组函数索引**：

| 函数 | 说明 | 修改书籍 |
|---|---|---|
| [`toc.read`](#fn-toc-read) | 读取目录 | — |
| [`toc.flat`](#fn-toc-flat) | 读取扁平化目录 | — |
| [`toc.text`](#fn-toc-text) | 目录文本 | — |
| [`toc.insert_inline`](#fn-toc-insert_inline) | 插入内嵌目录页 | 是 |

<a id="fn-toc-read"></a>

### `toc.read` — 读取目录

**摘要**：读取当前书籍的目录（NCX 或 NAV）并返回树状结构。

**签名**：

```python
toc.read() -> list[dict]
```

**详细说明**：返回一个列表，每个元素是一级目录项：{"title": 标题, "dest": 目标文件, "frag": 锚点, "children": [子目录项...]}。如果没有目录，返回空列表。

**参数**：

（无参数）

**返回值**：`list[dict]` 目录树列表。

**异常**：未打开书籍时抛出 IdeError。

**关键词**：`目录`、`toc`、`NCX`、`NAV`

**示例**：

```python
for item in toc.read():
    print(item["title"], "->", item["dest"])
```

---

<a id="fn-toc-flat"></a>

### `toc.flat` — 读取扁平化目录

**摘要**：把目录树展开为按阅读顺序排列的扁平列表。

**签名**：

```python
toc.flat() -> list[dict]
```

**详细说明**：内部用 get_toc() 读取目录后递归遍历，每项只保留 level/title/dest/frag 四个键，适合按阅读顺序循环处理目录项。

**参数**：

（无参数）

**返回值**：`list[dict]` 列表，每项为 {"level": 层级(从0开始), "title": 标题, "dest": 目标文件, "frag": 锚点}。

**异常**：未打开书籍时抛出 IdeError。

**关键词**：`目录`、`扁平`、`flat`

**示例**：

```python
for item in toc.flat():
    print("  " * item["level"] + item["title"])
```

---

<a id="fn-toc-text"></a>

### `toc.text` — 目录文本

**摘要**：把当前目录转换为带缩进的文本（每行一项）。

**签名**：

```python
toc.text() -> str
```

**详细说明**：调用 get_toc() 的 iterdescendants() 遍历目录，返回按层级带制表符缩进的文本，每行形如 "\tTOC: 标题 --> 目标文件"；无目录时返回空字符串。

**参数**：

（无参数）

**返回值**：`str` 多行文本，每行形如 "\tTOC: 标题 --> 目标文件"。

**异常**：未打开书籍时抛出 IdeError。

**关键词**：`目录`、`文本`、`text`

**示例**：

```python
print(toc.text())
```

---

<a id="fn-toc-insert_inline"></a>

### `toc.insert_inline` — 插入内嵌目录页

**摘要**：在书籍中生成并插入一个内嵌目录（Inline Table of Contents）页面。

**签名**：

```python
toc.insert_inline() -> str
```

**详细说明**：相当于 bookedit 的「工具 → 插入内嵌目录」：根据当前目录生成一个 HTML 目录页并加入书籍。

**参数**：

（无参数）

**返回值**：`str` 提示信息。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`目录`、`内嵌`、`inline`、`生成`

**示例**：

```python
toc.insert_inline()
```

---

<a id="group-check"></a>

## 书籍检查（`check`）

运行 bookedit 的「检查书籍」功能：找出 HTML/CSS/OPF 错误、失效链接等问题，并自动修复可修复的项。

**本组函数索引**：

| 函数 | 说明 | 修改书籍 |
|---|---|---|
| [`check.run`](#fn-check-run) | 运行书籍检查 | — |
| [`check.fix`](#fn-check-fix) | 自动修复检查发现的问题 | 是 |
| [`check.show`](#fn-check-show) | 打开检查面板并运行检查 | — |

<a id="fn-check-run"></a>

### `check.run` — 运行书籍检查

**摘要**：运行 bookedit 的全部检查项，返回问题列表（不弹出检查面板）。

**签名**：

```python
check.run() -> list[dict]
```

**详细说明**：在后台线程池中执行与「检查书籍」按钮相同的检查：HTML/CSS 语法、XML 格式、图片尺寸、文件名、OPF 结构、链接有效性等。返回的每个问题都带有级别（error/warning/info）、消息、所在文件与行列号。本函数不会自动修复任何问题；如需修复请用 check.fix()。

**参数**：

（无参数）

**返回值**：`list[dict]` 问题列表，按严重程度排序。每项为 {"type", "level", "message", "file", "line", "col", "fixable"}。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。

**关键词**：`检查`、`错误`、`check`、`验证`、`lint`

**示例**：

```python
problems = check.run()
for p in problems:
    print(p["level"], p["file"], p["line"], p["message"])
```

---

<a id="fn-check-fix"></a>

### `check.fix` — 自动修复检查发现的问题

**摘要**：自动修复检查结果中可自动修复的问题（需先传入 check.run() 的结果）。

**签名**：

```python
check.fix(problems: list[dict] = None) -> dict
```

**详细说明**：调用 calibre 的 fix_errors：修复解析错误、CSS 错误、无效的空元素、未闭合的标签等可以自动处理的问题。修复后会自动刷新 bookedit 界面并把书籍标记为未保存。返回是否发生了修改。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `problems` | `list[dict]` | 否 | — | check.run() 返回的问题列表；省略则自动重新运行检查。 |

**返回值**：`dict` 字典 {"changed": 是否修改, "remaining": 修复后仍存在的问题数}。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`修复`、`fix`、`自动`、`修正`

**示例**：

```python
problems = check.run()
result = check.fix(problems)
print("修复了:", result["changed"])
```

---

<a id="fn-check-show"></a>

### `check.show` — 打开检查面板并运行检查

**摘要**：在 bookedit 中打开「检查书籍」面板并运行检查（与点击按钮效果相同）。

**签名**：

```python
check.show() -> str
```

**详细说明**：调用 boss.check_requested()，等同点击「检查书籍」按钮，会打开检查面板并开始后台检查；本函数不返回检查结果，需要结果请用 check.run()。

**参数**：

（无参数）

**返回值**：`str` 提示信息。

**异常**：未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。

**关键词**：`检查`、`面板`、`显示`、`show`

**示例**：

```python
check.show()
```

---

<a id="group-polish"></a>

## 书籍优化（`polish`）

对书籍执行自动优化：清理未使用的 CSS、智能标点、字体嵌入/子集化、升级 EPUB3、压缩图片等。

**本组函数索引**：

| 函数 | 说明 | 修改书籍 |
|---|---|---|
| [`polish.remove_unused_css`](#fn-polish-remove_unused_css) | 清理未使用的 CSS | 是 |
| [`polish.smarten_punctuation`](#fn-polish-smarten_punctuation) | 智能标点 | 是 |
| [`polish.embed_fonts`](#fn-polish-embed_fonts) | 嵌入书籍引用的字体 | 是 |
| [`polish.subset_fonts`](#fn-polish-subset_fonts) | 字体子集化 | 是 |
| [`polish.remove_soft_hyphens`](#fn-polish-remove_soft_hyphens) | 移除软连字符 | 是 |
| [`polish.add_soft_hyphens`](#fn-polish-add_soft_hyphens) | 添加软连字符 | 是 |
| [`polish.upgrade_book`](#fn-polish-upgrade_book) | 升级书籍内部结构 | 是 |
| [`polish.compress_images`](#fn-polish-compress_images) | 无损压缩图片 | 是 |
| [`polish.add_jacket`](#fn-polish-add_jacket) | 插入书籍简介页 | 是 |
| [`polish.remove_jacket`](#fn-polish-remove_jacket) | 移除书籍简介页 | 是 |
| [`polish.help`](#fn-polish-help) | 查看 polish 各动作说明 | — |

<a id="fn-polish-remove_unused_css"></a>

### `polish.remove_unused_css` — 清理未使用的 CSS

**摘要**：删除没有任何元素匹配到的 CSS 规则（可选同时清理未使用的 class）。

**签名**：

```python
polish.remove_unused_css(remove_unused_classes: bool = False, merge_identical_selectors: bool = False) -> dict
```

**详细说明**：与「优化书籍 → 清理未使用的 CSS」相同的逻辑：分析全书 HTML 实际使用的选择器，删除样式表中从未被用到的规则。
可选参数：
  remove_unused_classes=True  同时删除 HTML 中不再匹配任何 CSS 的 class 属性
  merge_identical_selectors=True  合并同一份样式表中重复的选择器规则
返回报告字典 {"changed": 是否修改, "title": 标题, "report": [报告行...]}。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `remove_unused_classes` | `bool` | 否 | `False` | 是否同时删除未使用的 class 属性。 |
| `merge_identical_selectors` | `bool` | 否 | `False` | 是否合并相同选择器的规则。 |

**返回值**：`dict` 报告字典，含 changed（是否修改）、report（中文报告行列表）。

**异常**：未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`css`、`清理`、`未使用`、`remove_unused_css`

**示例**：

```python
result = polish.remove_unused_css()
print("\n".join(result["report"]))
```

---

<a id="fn-polish-smarten_punctuation"></a>

### `polish.smarten_punctuation` — 智能标点

**摘要**：把正文中的直引号、连字符等替换为排版用的弯引号和破折号。

**签名**：

```python
polish.smarten_punctuation() -> dict
```

**详细说明**：通过 tweak_polish 的 smarten_punctuation 动作把正文中的直引号、直撇号和连字符替换为排版用的弯引号、破折号等；执行前自动创建存档点，执行后自动刷新界面。

**参数**：

（无参数）

**返回值**：`dict` 报告字典（changed / report）。

**异常**：未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`标点`、`中文引号`、`smarten`、`排版`

**示例**：

```python
print(polish.smarten_punctuation()["report"])
```

---

<a id="fn-polish-embed_fonts"></a>

### `polish.embed_fonts` — 嵌入书籍引用的字体

**摘要**：把书籍引用的（但未嵌入的）字体文件嵌入到书籍中。

**签名**：

```python
polish.embed_fonts() -> dict
```

**详细说明**：通过 tweak_polish 的 embed 动作把书籍 CSS 中引用但尚未打包的字体嵌入书籍；执行前自动创建存档点，无修改时会自动回退该存档点。

**参数**：

（无参数）

**返回值**：`dict` 报告字典（changed / report）。

**异常**：未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`字体`、`嵌入`、`font`、`embed`

**示例**：

```python
print(polish.embed_fonts()["report"])
```

---

<a id="fn-polish-subset_fonts"></a>

### `polish.subset_fonts` — 字体子集化

**摘要**：对已嵌入的字体进行子集化（只保留正文实际用到的字形），以减小书籍体积。

**签名**：

```python
polish.subset_fonts() -> dict
```

**详细说明**：子集化可能需要几秒钟；结果中的 changed 表示是否修改了书籍。

**参数**：

（无参数）

**返回值**：`dict` 报告字典（changed / report）。

**异常**：未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`字体`、`子集`、`subset`、`font`

**示例**：

```python
print(polish.subset_fonts()["report"])
```

---

<a id="fn-polish-remove_soft_hyphens"></a>

### `polish.remove_soft_hyphens` — 移除软连字符

**摘要**：删除正文中的所有软连字符（U+00AD）。

**签名**：

```python
polish.remove_soft_hyphens() -> dict
```

**详细说明**：通过 tweak_polish 的 remove_soft_hyphens 动作删除全书正文中的软连字符（U+00AD）；会先提交编辑器修改并创建存档点，返回报告字典。

**参数**：

（无参数）

**返回值**：`dict` 报告字典（changed / report）。

**异常**：未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`软连字符`、`hyphen`、`remove`

**示例**：

```python
polish.remove_soft_hyphens()
```

---

<a id="fn-polish-add_soft_hyphens"></a>

### `polish.add_soft_hyphens` — 添加软连字符

**摘要**：为正文中的长单词自动添加软连字符（U+00AD），便于阅读器断词。

**签名**：

```python
polish.add_soft_hyphens() -> dict
```

**详细说明**：通过 tweak_polish 的 add_soft_hyphens 动作为长单词插入软连字符（U+00AD），便于阅读器自动断词；执行前自动创建存档点。

**参数**：

（无参数）

**返回值**：`dict` 报告字典（changed / report）。

**异常**：未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`软连字符`、`hyphen`、`add`

**示例**：

```python
polish.add_soft_hyphens()
```

---

<a id="fn-polish-upgrade_book"></a>

### `polish.upgrade_book` — 升级书籍内部结构

**摘要**：把 EPUB2 的书籍升级为 EPUB3 结构（生成导航文档等）。

**签名**：

```python
polish.upgrade_book() -> dict
```

**详细说明**：通过 tweak_polish 的 upgrade_book 动作把 EPUB2 结构升级为 EPUB3（生成 NAV 导航文档、更新 OPF 等）；执行前自动创建存档点，返回报告字典。

**参数**：

（无参数）

**返回值**：`dict` 报告字典（changed / report）。

**异常**：未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`升级`、`epub3`、`upgrade`

**示例**：

```python
print(polish.upgrade_book()["report"])
```

---

<a id="fn-polish-compress_images"></a>

### `polish.compress_images` — 无损压缩图片

**摘要**：对书籍中的所有图片做无损压缩，减小体积。

**签名**：

```python
polish.compress_images() -> dict
```

**详细说明**：通过 tweak_polish 的 compress_images 动作对书内图片做无损压缩以减小体积；执行前自动创建存档点，无修改时会回退存档点。

**参数**：

（无参数）

**返回值**：`dict` 报告字典（changed / report）。

**异常**：未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`图片`、`压缩`、`compress`、`image`

**示例**：

```python
print(polish.compress_images()["report"])
```

---

<a id="fn-polish-add_jacket"></a>

### `polish.add_jacket` — 插入书籍简介页

**摘要**：在书首插入/替换一个「书籍简介（metadata jacket）」页面。

**签名**：

```python
polish.add_jacket() -> dict
```

**详细说明**：通过 tweak_polish 的 jacket 动作在书首生成/替换基于元数据的「书籍简介」页面；执行前自动创建存档点。

**参数**：

（无参数）

**返回值**：`dict` 报告字典（changed / report）。

**异常**：未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`简介`、`jacket`、`说明页`

**示例**：

```python
polish.add_jacket()
```

---

<a id="fn-polish-remove_jacket"></a>

### `polish.remove_jacket` — 移除书籍简介页

**摘要**：删除书籍中的「书籍简介（metadata jacket）」页面（如果存在）。

**签名**：

```python
polish.remove_jacket() -> dict
```

**详细说明**：通过 tweak_polish 的 remove_jacket 动作删除已有的元数据简介页；执行前自动创建存档点，没有简介页时不会修改书籍。

**参数**：

（无参数）

**返回值**：`dict` 报告字典（changed / report）。

**异常**：未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。

**⚠ 修改书籍**：此函数会修改书籍内容。修改后请记得调用 `book.save()` 保存（或在 bookedit 界面中确认保存）。

**关键词**：`简介`、`jacket`、`删除`

**示例**：

```python
polish.remove_jacket()
```

---

<a id="fn-polish-help"></a>

### `polish.help` — 查看 polish 各动作说明

**摘要**：返回 polish 命名空间下各优化动作的一句话说明（便于在脚本中查阅）。

**签名**：

```python
polish.help() -> list[dict]
```

**详细说明**：直接读取函数注册表里 polish 分组，返回该分组各函数的 name/title/summary 列表（不依赖书籍状态，不需要打开书籍）。

**参数**：

（无参数）

**返回值**：`list[dict]` 列表，每项为 {"name": 函数名, "title": 标题, "summary": 摘要}。

**关键词**：`帮助`、`说明`、`help`

**示例**：

```python
for h in polish.help():
    print(h["name"], "-", h["summary"])
```

---

<a id="group-text"></a>

## 文本与 HTML 工具（`text`）

与书籍无关的文本处理工具：统计字数、HTML 转义/反转义、去除标签、提取正文、查找与替换。

**本组函数索引**：

| 函数 | 说明 | 修改书籍 |
|---|---|---|
| [`text.count`](#fn-text-count) | 统计文本长度与字数 | — |
| [`text.count_cjk`](#fn-text-count_cjk) | 统计中文字数 | — |
| [`text.escape`](#fn-text-escape) | HTML 转义 | — |
| [`text.unescape`](#fn-text-unescape) | HTML 反转义 | — |
| [`text.strip_tags`](#fn-text-strip_tags) | 去除 HTML 标签 | — |
| [`text.strip_scripts`](#fn-text-strip_scripts) | 去除 script/style 块 | — |
| [`text.replace`](#fn-text-replace) | 替换文本 | — |
| [`text.find_all`](#fn-text-find_all) | 查找所有匹配 | — |
| [`text.lines`](#fn-text-lines) | 按行过滤 | — |
| [`text.normalize_space`](#fn-text-normalize_space) | 压缩空白 | — |
| [`text.extract_cjk`](#fn-text-extract_cjk) | 提取中文字符 | — |

<a id="fn-text-count"></a>

### `text.count` — 统计文本长度与字数

**摘要**：统计一段文本的总字符数、中文字符数、非空白字符数与行数。

**签名**：

```python
text.count(s: str) -> dict
```

**详细说明**：返回字典：
  chars      总字符数（含换行与空格）
  non_space  非空白字符数
  cjk        中文字符（汉字）个数
  lines      行数
  chinese_chars  与 cjk 相同（兼容别名）

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 要统计的文本。 |

**返回值**：`dict` 统计结果字典。

**关键词**：`统计`、`字数`、`count`、`长度`

**示例**：

```python
print(text.count("你好，世界！"))
```

---

<a id="fn-text-count_cjk"></a>

### `text.count_cjk` — 统计中文字数

**摘要**：统计一段文本中中文字符（汉字）的个数。

**签名**：

```python
text.count_cjk(s: str) -> int
```

**详细说明**：使用正则匹配常用汉字（\u4e00-\u9fff）与扩展 A 区汉字（\u3400-\u4dbf）并计数；统计前会把参数转成 str。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 要统计的文本。 |

**返回值**：`int` 汉字个数。

**关键词**：`中文`、`字数`、`cjk`

**示例**：

```python
print(text.count_cjk("你好，世界！"), "个汉字")
```

---

<a id="fn-text-escape"></a>

### `text.escape` — HTML 转义

**摘要**：把文本中的 & < > " 等字符转义为 HTML 实体。

**签名**：

```python
text.escape(s: str, quote: bool = True) -> str
```

**详细说明**：调用 html.escape 进行转义；quote=True（默认）同时把双引号和单引号转义为 &quot; / &#x27;。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 要转义的文本。 |
| `quote` | `bool` | 否 | `True` | 是否同时转义引号，默认 True。 |

**返回值**：`str` 转义后的文本。

**关键词**：`转义`、`escape`、`html`

**示例**：

```python
print(text.escape("a < b & c"))
```

---

<a id="fn-text-unescape"></a>

### `text.unescape` — HTML 反转义

**摘要**：把 HTML 实体（如 &amp; &lt; &#20013;）还原为普通字符。

**签名**：

```python
text.unescape(s: str) -> str
```

**详细说明**：调用 html.unescape，支持命名实体、十进制和十六进制数字实体。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 包含 HTML 实体的文本。 |

**返回值**：`str` 反转义后的文本。

**关键词**：`反转义`、`unescape`、`html`

**示例**：

```python
print(text.unescape("&lt;p&gt;你好&lt;/p&gt;"))
```

---

<a id="fn-text-strip_tags"></a>

### `text.strip_tags` — 去除 HTML 标签

**摘要**：删除文本中的所有 HTML 标签，只保留文本内容。

**签名**：

```python
text.strip_tags(s: str, keep_whitespace: bool = False) -> str
```

**详细说明**：先移除 <script> 与 <style> 块（连同其内容），再删除所有标签，最后把多余空白压缩为单个空格。适合从 HTML 片段中提取纯文本。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 包含 HTML 的文本。 |
| `keep_whitespace` | `bool` | 否 | `False` | 为 True 时保留原有空白，默认压缩空白。 |

**返回值**：`str` 纯文本。

**关键词**：`去标签`、`strip`、`纯文本`、`html`

**示例**：

```python
print(text.strip_tags("<p>你好 <b>世界</b></p>"))
```

---

<a id="fn-text-strip_scripts"></a>

### `text.strip_scripts` — 去除 script/style 块

**摘要**：删除 HTML 中的 <script> 和 <style> 块（连同其内容）。

**签名**：

```python
text.strip_scripts(s: str) -> str
```

**详细说明**：使用不区分大小写的正则移除 <script> 与 <style> 标签及其内部内容，其他 HTML 文本保持原样。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | HTML 文本。 |

**返回值**：`str` 删除后的文本。

**关键词**：`script`、`style`、`去除`

**示例**：

```python
print(text.strip_scripts("<style>p{}</style><p>你好</p>"))
```

---

<a id="fn-text-replace"></a>

### `text.replace` — 替换文本

**摘要**：在文本中把 old 全部替换为 new（可选是否区分大小写、是否支持正则）。

**签名**：

```python
text.replace(s: str, old: str, new: str, regex: bool = False, count: int = 0) -> str
```

**详细说明**：regex=False 时使用 str.replace（不支持正则）；regex=True 时使用 re.sub 并把 old 当作正则。count=0 表示替换全部。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 原始文本。 |
| `old` | `str` | 是 | — | 要查找的内容（或正则表达式）。 |
| `new` | `str` | 是 | — | 替换为的内容。 |
| `regex` | `bool` | 否 | `False` | 是否把 old 当作正则表达式，默认 False。 |
| `count` | `int` | 否 | `0` | 最多替换次数，0 表示全部替换。 |

**返回值**：`str` 替换后的文本。

**关键词**：`替换`、`replace`

**示例**：

```python
print(text.replace("a b a", "a", "A"))
```

---

<a id="fn-text-find_all"></a>

### `text.find_all` — 查找所有匹配

**摘要**：返回文本中某个模式的所有匹配（支持正则），并可选择是否区分大小写。

**签名**：

```python
text.find_all(s: str, pattern: str, regex: bool = False, ignore_case: bool = True) -> list[dict]
```

**详细说明**：使用 re.finditer 逐个返回匹配位置；regex=True 时 pattern 按正则解析，否则按普通文本转义；ignore_case 控制是否忽略大小写。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 原始文本。 |
| `pattern` | `str` | 是 | — | 要查找的内容（或正则表达式）。 |
| `regex` | `bool` | 否 | `False` | 是否把 pattern 当作正则表达式，默认 False。 |
| `ignore_case` | `bool` | 否 | `True` | 是否忽略大小写，默认 True。 |

**返回值**：`list[dict]` 列表，每项为 {"text": 匹配文本, "start": 起始偏移, "end": 结束偏移}。

**关键词**：`查找`、`匹配`、`find_all`、`搜索`

**示例**：

```python
for m in text.find_all("abc ABC", "abc"):
    print(m["start"], m["text"])
```

---

<a id="fn-text-lines"></a>

### `text.lines` — 按行过滤

**摘要**：按行筛选文本：可以按关键词过滤，也可以按行号范围截取。

**签名**：

```python
text.lines(s: str, keyword: str = None, start: int = None, end: int = None, as_string: bool = True) -> list[str] | str
```

**详细说明**：返回列表或字符串（视 as_string 而定）。keyword 为关键词（包含匹配，不区分大小写）；start/end 为行号范围（从 1 开始，end 为 None 表示到文件末尾）。两者可以同时使用。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 原始文本。 |
| `keyword` | `str` | 否 | — | 可选的关键词过滤（包含匹配）。 |
| `start` | `int` | 否 | — | 起始行号（从 1 开始）。 |
| `end` | `int` | 否 | — | 结束行号（含）。 |
| `as_string` | `bool` | 否 | `True` | True 返回拼接后的字符串，False 返回列表。 |

**返回值**：`list[str] | str` 过滤后的文本（或行列表）。

**关键词**：`行`、`过滤`、`lines`、`筛选`

**示例**：

```python
print(text.lines("a\nb\nc", keyword="b"))
```

---

<a id="fn-text-normalize_space"></a>

### `text.normalize_space` — 压缩空白

**摘要**：把文本中连续的空白（空格、制表符、换行）压缩为单个空格，并去掉首尾空白。

**签名**：

```python
text.normalize_space(s: str) -> str
```

**详细说明**：使用正则 \s+ 把连续的空白字符替换为一个空格，并去除首尾空白。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 原始文本。 |

**返回值**：`str` 压缩后的文本。

**关键词**：`空白`、`压缩`、`normalize`

**示例**：

```python
print(repr(text.normalize_space("  a   b\nc ")))
```

---

<a id="fn-text-extract_cjk"></a>

### `text.extract_cjk` — 提取中文字符

**摘要**：提取文本中所有的汉字（去除标点、数字、英文等）。

**签名**：

```python
text.extract_cjk(s: str) -> str
```

**详细说明**：用与 text.count_cjk 相同的汉字正则提取所有汉字并拼接成字符串，去掉标点、数字、英文与空白。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `s` | `str` | 是 | — | 原始文本。 |

**返回值**：`str` 只包含汉字的字符串。

**关键词**：`中文`、`提取`、`cjk`

**示例**：

```python
print(text.extract_cjk("你好，World！"))
```

---

<a id="group-app"></a>

## 全局辅助（`app`）

环境信息、延时等待、示例脚本等与具体操作无关的辅助函数。

**本组函数索引**：

| 函数 | 说明 | 修改书籍 |
|---|---|---|
| [`app.info`](#fn-app-info) | 环境信息 | — |
| [`app.sleep`](#fn-app-sleep) | 延时等待 | — |
| [`app.log`](#fn-app-log) | 输出日志 | — |
| [`app.version`](#fn-app-version) | 插件版本 | — |
| [`app.open_ide`](#fn-app-open_ide) | 打开 IDE 窗口 | — |
| [`app.samples`](#fn-app-samples) | 获取示例脚本列表 | — |
| [`app.help`](#fn-app-help) | 函数库速查 | — |

<a id="fn-app-info"></a>

### `app.info` — 环境信息

**摘要**：返回当前运行环境信息：calibre 版本、配置目录、是否有书籍打开、当前文件等。

**签名**：

```python
app.info() -> dict
```

**详细说明**：脚本开头打印一次 app.info() 有助于确认环境。返回字典包含：
  calibre_version  calibre 版本号
  config_dir       配置文件目录
  book_open        当前是否打开了书籍
  book_title       当前书籍标题
  current_file     当前正在编辑的文件
  python_version   Python 版本

**参数**：

（无参数）

**返回值**：`dict` 环境信息字典。

**关键词**：`环境`、`版本`、`信息`、`info`

**示例**：

```python
info = app.info()
print("calibre", info["calibre_version"], "打开书籍:", info["book_open"])
```

---

<a id="fn-app-sleep"></a>

### `app.sleep` — 延时等待

**摘要**：暂停脚本执行指定的秒数（期间会继续处理界面事件，避免界面卡死）。

**签名**：

```python
app.sleep(seconds: float) -> None
```

**详细说明**：与 Python 的 time.sleep 不同，本函数在等待期间会调用 QApplication.processEvents()，因此界面不会卡住，延迟触发的对话框/预览刷新也能得到处理。在等待对话框弹出或界面刷新时很有用。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `seconds` | `float` | 是 | — | 等待的秒数。 |

**返回值**：`None` 无返回值（None）。

**关键词**：`等待`、`延时`、`sleep`

**示例**：

```python
ui.click("action:check-book")
app.sleep(0.5)
print("检查应该开始了")
```

---

<a id="fn-app-log"></a>

### `app.log` — 输出日志

**摘要**：向控制台输出一条日志（与 print 类似，但可以指定级别前缀）。

**签名**：

```python
app.log(message: str, level: str = "info") -> None
```

**详细说明**：输出到 IDE 底部控制台的「输出」区域。级别可选 info/warn/error。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `message` | `str` | 是 | — | 日志内容。 |
| `level` | `str` | 否 | `info` | 级别："info"（默认）、"warn"、"error"。 |

**返回值**：`None` 无返回值（None）。

**关键词**：`日志`、`log`、`输出`、`打印`

**示例**：

```python
app.log("开始处理章节", "info")
```

---

<a id="fn-app-version"></a>

### `app.version` — 插件版本

**摘要**：返回 BookEdit IDE 插件的版本号。

**签名**：

```python
app.version() -> str
```

**详细说明**：直接从插件代码返回当前版本字符串；与插件入口 BookEditIDEPlugin.version 对应，便于脚本判断兼容性。

**参数**：

（无参数）

**返回值**：`str` 版本号字符串，如 "1.0.0"。

**关键词**：`版本`、`version`

**示例**：

```python
print(app.version())
```

---

<a id="fn-app-open_ide"></a>

### `app.open_ide` — 打开 IDE 窗口

**摘要**：打开（或激活）BookEdit IDE 窗口。

**签名**：

```python
app.open_ide() -> str
```

**详细说明**：在 bookedit 中，IDE 通常已由工具栏按钮打开。本函数可以让脚本再次激活它，例如在关闭窗口后重新打开。

**参数**：

（无参数）

**返回值**：`str` 提示信息。

**关键词**：`打开`、`窗口`、`ide`

**示例**：

```python
app.open_ide()
```

---

<a id="fn-app-samples"></a>

### `app.samples` — 获取示例脚本列表

**摘要**：返回内置示例脚本的列表（每个示例包含标题、说明与源码）。

**签名**：

```python
app.samples() -> list[dict]
```

**详细说明**：返回 ide.samples 中内置示例脚本的浅拷贝列表，每项含 id、title、description、code 字段。

**参数**：

（无参数）

**返回值**：`list[dict]` 列表，每项为 {"id": 标识, "title": 标题, "description": 说明, "code": 源码}。

**关键词**：`示例`、`samples`、`教程`

**示例**：

```python
for s in app.samples():
    print(s["title"])
```

---

<a id="fn-app-help"></a>

### `app.help` — 函数库速查

**摘要**：返回所有内置函数的分组清单（名称 + 一句话说明），适合在控制台打印速查。

**签名**：

```python
app.help(keyword: str = None) -> list[dict]
```

**详细说明**：通过 catalog.get_catalog() 遍历所有分组与函数，按名称/标题/摘要做不区分大小写的包含过滤，返回精简的 {name, title, summary} 列表。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `keyword` | `str` | 否 | — | 可选的关键词，只返回名称/说明包含该词的函数。 |

**返回值**：`list[dict]` 列表，每项为 {"name": 全名, "title": 标题, "summary": 摘要}。

**关键词**：`帮助`、`速查`、`help`、`函数库`

**示例**：

```python
for f in app.help("css"):
    print(f["name"], "-", f["summary"])
```

---

<a id="group-native"></a>

## calibre 原生 API（`native`）

直接访问 calibre / bookedit 的原生对象与模块（Boss、主窗口、Container、QAction 等），文档中给出对应的 import 包与用法示例。

**本组函数索引**：

| 函数 | 说明 | 修改书籍 |
|---|---|---|
| [`native.version`](#fn-native-version) | calibre 与 Qt 环境版本 | — |
| [`native.boss`](#fn-native-boss) | 获取 bookedit 的 Boss 单例 | — |
| [`native.gui`](#fn-native-gui) | 获取 bookedit 主窗口 | — |
| [`native.container`](#fn-native-container) | 获取当前书籍容器 Container | — |
| [`native.editors`](#fn-native-editors) | 获取已打开编辑器的映射 | — |
| [`native.action`](#fn-native-action) | 获取 bookedit 的 QAction 动作 | — |
| [`native.import_module`](#fn-native-import_module) | 导入任意 calibre / Python 模块 | — |
| [`native.call`](#fn-native-call) | 按路径调用 calibre 原生函数/方法 | — |
| [`native.describe`](#fn-native-describe) | 查看 calibre 模块/对象的成员与签名 | — |
| [`native.metadata`](#fn-native-metadata) | 获取 calibre 原生 Metadata 对象 | — |

<a id="fn-native-version"></a>

### `native.version` — calibre 与 Qt 环境版本

**摘要**：返回 calibre、Python、Qt 绑定（PyQt5/PyQt6）的版本信息。

**签名**：

```python
native.version() -> dict
```

**详细说明**：不依赖任何 calibre 内部对象，可用于判断当前运行环境，便于在脚本中做版本分支。
需要的包（在函数内部已导入，脚本中若想直接用可照抄）：
  from calibre.constants import __version__
  import sys
  from PyQt6.QtCore import QT_VERSION_STR  # calibre 5+；calibre 4.x 用 PyQt5

**参数**：

（无参数）

**返回值**：`dict` 字典，包含 calibre（calibre 版本号）、python（Python 版本）、qt（Qt 版本字符串，可能为空）、qt_binding（"PyQt6" / "PyQt5" / 未知）。

**异常**：不会抛出异常：无法获取的字段返回空字符串或“未知”。

**关键词**：`版本`、`环境`、`calibre`、`qt`、`PyQt`、`version`

**示例**：

```python
info = native.version()
print(info["calibre"], info["qt_binding"], info["qt"])
# 原生写法（同样效果）：
# from calibre.constants import __version__
# print(__version__)
```

---

<a id="fn-native-boss"></a>

### `native.boss` — 获取 bookedit 的 Boss 单例

**摘要**：返回 bookedit 的核心控制器 Boss 对象（拥有 save_book、edit_file_requested 等方法）。

**签名**：

```python
native.boss() -> Boss
```

**详细说明**：Boss 是 bookedit 的主控制器，几乎所有书籍操作都经由它完成。
需要的包 / 原生写法：
  from calibre.gui2.tweak_book.boss import get_boss
  boss = get_boss()   # calibre 4.x ~ 9.5 也可用 get_boss.boss（本插件已做兼容）
常用方法（不同版本可能略有增减）：
  boss.save_book() / boss.is_modified() / boss.gui
  boss.edit_file_requested(name) / boss.close_editor(name)
  boss.add_savepoint(msg) / boss.rewind_savepoint()
  boss.commit_all_editors_to_container() / boss.apply_container_update_to_gui()
  boss.do_global_undo() / boss.do_global_redo() / boss.check_requested()
  boss.reorder_spine(items) / boss.delete_requested(spine_items, other_items)
注意：直接调用原生方法后，若修改了书籍内容，请自行刷新界面（见示例中的
boss.apply_container_update_to_gui()）。

**参数**：

（无参数）

**返回值**：`Boss` bookedit 的 Boss 单例对象。

**异常**：不在 bookedit 窗口中运行时抛出 IdeError。

**关键词**：`boss`、`原生`、`原生API`、`控制器`、`bookedit`

**示例**：

```python
boss = native.boss()
# 原生写法（等价）：
# from calibre.gui2.tweak_book.boss import get_boss
# boss = get_boss()
print(type(boss).__name__, boss.currently_editing)
boss.add_savepoint("脚本存档点")
print("当前是否有未保存修改:", book.is_modified())
```

---

<a id="fn-native-gui"></a>

### `native.gui` — 获取 bookedit 主窗口

**摘要**：返回 bookedit 主窗口（calibre.gui2.tweak_book.ui.Main）对象。

**签名**：

```python
native.gui() -> Main
```

**详细说明**：主窗口对象包含预览面板（gui.preview）、文件列表（gui.file_list）、
中心编辑区（gui.central）、主工具栏动作（gui.action_save 等）。
需要的包 / 原生写法：
  from calibre.gui2.tweak_book.ui import Main
  gui = get_boss().gui
常用属性：
  gui.preview           预览面板（Preview）
  gui.file_list         左侧文件列表
  gui.central           中间编辑器容器（current_editor 为当前编辑器）
  gui.action_save       保存动作（isEnabled() 表示是否有未保存修改）
  gui.actions           全部动作对象（dict：sid -> QAction）

**参数**：

（无参数）

**返回值**：`Main` bookedit 主窗口对象。

**异常**：不在 bookedit 窗口中运行时抛出 IdeError。

**关键词**：`gui`、`主窗口`、`Main`、`原生`、`窗口`

**示例**：

```python
gui = native.gui()
# 原生写法（等价）：
# from calibre.gui2.tweak_book.boss import get_boss
# gui = get_boss().gui
print(gui.windowTitle())
print("保存按钮可用:", gui.action_save.isEnabled())
preview = gui.preview
print("预览面板:", type(preview).__name__)
```

---

<a id="fn-native-container"></a>

### `native.container` — 获取当前书籍容器 Container

**摘要**：返回当前正在编辑的书籍容器 Container（直接访问文件、OPF、spine 的原生对象）。

**签名**：

```python
native.container() -> Container
```

**详细说明**：Container 是 calibre 对 EPUB/AZW3 的内部表示，提供大量原生方法：
  c.opfs / c.opf_name / c.opf_version / c.opf_version_parsed
  c.mime_map / c.spine_names / c.name_path_map
  c.has_name(name) / c.has_name_case_insensitive(name)
  c.raw_data(name, decode=False) / c.open(name) / c.parsed(name)
  c.add_file(name, data) / c.dirty(name) / c.commit(name)
  c.remove_from_xml(elem)
需要的包 / 原生写法：
  from calibre.gui2.tweak_book import current_container
  c = current_container()
  from calibre.ebooks.oeb.polish.container import Container
修改容器内容后请调用 c.dirty(name) 并刷新界面（boss.apply_container_update_to_gui()）。

**参数**：

（无参数）

**返回值**：`Container` 当前书籍的 Container 对象。

**异常**：未打开书籍时抛出 IdeError。

**关键词**：`container`、`容器`、`原生`、`当前书籍`

**示例**：

```python
c = native.container()
# 原生写法（等价）：
# from calibre.gui2.tweak_book import current_container
# c = current_container()
print("OPF:", c.opf_name, "版本:", c.opf_version)
print("文件数:", len(c.mime_map), "spine:", len(list(c.spine_names)))
raw = c.raw_data(c.opf_name, decode=False)
print("OPF 字节数:", len(raw))
```

---

<a id="fn-native-editors"></a>

### `native.editors` — 获取已打开编辑器的映射

**摘要**：返回 bookedit 的 editors 字典：{书内文件名: 编辑器控件}。

**签名**：

```python
native.editors() -> dict[str, Editor]
```

**详细说明**：editors 是 bookedit 的模块级字典，保存当前所有已打开的编辑器标签页。
每个编辑器控件的常用属性/方法：
  ed.editor            底层 TextEdit（QPlainTextEdit 子类）
  ed.syntax            语法（"html" / "css" / "xml" / ...）或 None
  ed.selected_text     当前选中的文本（属性，不同版本可能是方法）
  ed.is_modified / ed.is_synced_to_container
  ed.replace_data(text) / ed.get_raw_data()
需要的包 / 原生写法：
  from calibre.gui2.tweak_book import editors
  eds = editors

**参数**：

（无参数）

**返回值**：`dict` 字典：键为书内文件名，值为编辑器控件。

**异常**：不在 bookedit 中运行时返回空字典。

**关键词**：`editors`、`编辑器`、`映射`、`原生`

**示例**：

```python
eds = native.editors()
# 原生写法（等价）：
# from calibre.gui2.tweak_book import editors as eds
for name, ed in sorted(eds.items()):
    print(name, getattr(ed, "syntax", None))
```

---

<a id="fn-native-action"></a>

### `native.action` — 获取 bookedit 的 QAction 动作

**摘要**：按动作 sid（如 "save-book"、"check-book"）返回 QAction 对象。

**签名**：

```python
native.action(sid: str) -> QAction
```

**详细说明**：bookedit 的所有菜单/工具栏动作都注册在 calibre.gui2.tweak_book.actions 中，
每个动作有一个唯一的 sid。可用 ui.actions() 查看全部 sid。
QAction 常用方法：trigger()、isEnabled()、isChecked()、setChecked(bool)、
setEnabled(bool)、setText(str)、isVisible()、setVisible(bool)。
需要的包 / 原生写法：
  from calibre.gui2.tweak_book import actions
  ac = actions.get("save-book")
  ac = actions["check-book"]
注意：calibre 4.x 中 actions 也是模块级字典/注册表，接口基本一致。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `sid` | `str` | 是 | — | 动作的 sid，例如 "save-book"、"check-book"、"edit-toc"。 |

**返回值**：`QAction` 对应的 QAction 对象。

**异常**：找不到该 sid 对应的动作时抛出 IdeError。

**关键词**：`action`、`动作`、`QAction`、`原生`、`sid`

**示例**：

```python
ac = native.action("save-book")
# 原生写法（等价）：
# from calibre.gui2.tweak_book import actions
# ac = actions.get("save-book")
print("保存按钮是否可用:", ac.isEnabled())
# 触发动作（等同点击按钮）：
# ac.trigger()
```

---

<a id="fn-native-import_module"></a>

### `native.import_module` — 导入任意 calibre / Python 模块

**摘要**：按完整模块路径导入模块并返回模块对象（可导入 calibre 内部模块）。

**签名**：

```python
native.import_module(name: str) -> module | object
```

**详细说明**：用于在脚本中动态访问 calibre 的内部实现，例如 calibre.ebooks.oeb.polish.pretty、
calibre.ebooks.oeb.polish.toc、calibre.gui2.tweak_book.boss 等。
也可以传入以点分隔的对象路径（如 "calibre.ebooks.oeb.polish.container.Container"）
返回模块中的类/函数。
支持的包：任何已安装的 calibre 内部模块与 Python 标准库/第三方库；
常用写法：
  import calibre.ebooks.oeb.polish.pretty as pretty
  from calibre.ebooks.oeb.polish.toc import get_toc
  from calibre.ebooks.oeb.polish.check.main import run_checks, fix_errors

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 模块路径、模块内对象路径，或预置别名（见详细说明）。 |

**返回值**：`module | object` 导入得到的模块或对象。

**异常**：导入失败时抛出 IdeError，附带失败原因。

**关键词**：`import`、`模块`、`原生`、`calibre`、`导入`、`pretty`、`toc`

**示例**：

```python
pretty = native.import_module("calibre.ebooks.oeb.polish.pretty")
c = native.container()
pretty.pretty_all(c)   # 美化全书 HTML/CSS/OPF
native.boss().apply_container_update_to_gui()

# 原生写法（等价）：
# from calibre.ebooks.oeb.polish import pretty
# pretty.pretty_all(current_container())

get_toc = native.import_module("calibre.ebooks.oeb.polish.toc.get_toc")
```

---

<a id="fn-native-call"></a>

### `native.call` — 按路径调用 calibre 原生函数/方法

**摘要**：用“模块路径.函数名”或“对象路径.方法名”的形式调用 calibre 原生 API。

**签名**：

```python
native.call(path: str, *args, params: dict = None) -> Any
```

**详细说明**：可调用任意模块函数，例如：
  native.call("calibre.ebooks.oeb.polish.pretty.pretty_all", c)
  native.call("calibre.ebooks.oeb.polish.images.remove_unused_images", c)
  native.call("calibre.ebooks.oeb.polish.toc.get_toc", c, verify_destinations=False)
也可以调用对象方法，例如传入对象实例：
  native.call("boss.save_book")  # 自动以 native.boss() 为对象
特殊前缀：boss.<方法> / gui.<方法> / container.<方法> 会自动绑定对应对象。
参数依次作为位置参数传入，keyword 参数用 params 字典传入。
需要的包：按被调用函数所在模块自动导入（内部使用 importlib）。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `path` | `str` | 是 | — | 点分路径，如 "calibre.ebooks.oeb.polish.pretty.pretty_all" 或 "container.add_file"。 |
| `args` | `Any` | 否 | — | 按顺序传给目标函数的位置参数。 |
| `params` | `dict` | 否 | — | 关键字参数字典，默认 None。 |

**返回值**：`Any` 目标函数的返回值。

**异常**：路径无法解析、目标不可调用或调用出错时抛出异常（包装为 IdeError 或原异常）。

**关键词**：`call`、`调用`、`原生`、`calibre`、`函数`、`方法`

**示例**：

```python
# 调用 calibre 原生美化函数
native.call("calibre.ebooks.oeb.polish.pretty.pretty_all", native.container())
native.boss().apply_container_update_to_gui()

# 删除未使用图片
report = []
native.call("calibre.ebooks.oeb.polish.images.remove_unused_images", native.container(), report)
print(report)

# 等价的 import 写法：
# from calibre.ebooks.oeb.polish.images import remove_unused_images
# from calibre.gui2.tweak_book import current_container
# remove_unused_images(current_container(), report)
```

---

<a id="fn-native-describe"></a>

### `native.describe` — 查看 calibre 模块/对象的成员与签名

**摘要**：列出某个 calibre 模块或对象的公开成员（函数、类、常量），用于发现可用原生 API。

**签名**：

```python
native.describe(name: str) -> list[dict]
```

**详细说明**：当你不确定 calibre 内部模块有哪些函数时，可用本函数查看（类似 IDE 补全）：
  native.describe("calibre.ebooks.oeb.polish.pretty")
返回列表，每项为 {"name": 成员名, "signature": 调用签名, "summary": 首行说明}。
可传入模块路径或对象路径（如 "calibre.ebooks.oeb.polish.container.Container"）。
需要的包：由函数内部用 importlib + inspect 导入并解析。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `name` | `str` | 是 | — | 模块或对象路径。 |

**返回值**：`list[dict]` 成员列表，每项含 name / signature / summary。

**异常**：路径无法导入时抛出 IdeError。

**关键词**：`describe`、`成员`、`帮助`、`API`、`原生`

**示例**：

```python
for m in native.describe("calibre.ebooks.oeb.polish.pretty"):
    print(m["signature"] or m["name"], "-", m["summary"])

# 等价的原生写法：
# import inspect, calibre.ebooks.oeb.polish.pretty as pretty
# print([n for n in dir(pretty) if not n.startswith("_")])
```

---

<a id="fn-native-metadata"></a>

### `native.metadata` — 获取 calibre 原生 Metadata 对象

**摘要**：返回当前书籍的 calibre Metadata 对象（mi），可直接读写其属性。

**签名**：

```python
native.metadata() -> Metadata
```

**详细说明**：当前书籍容器 c.mi 是一个 calibre.ebooks.metadata.book.base.Metadata 对象，
包含 title、authors、publisher、tags、languages、series、identifiers、comments 等字段。
本函数返回该对象本身（不是字典），修改其属性后需写回 OPF 并保存才会生效；
通常更推荐使用 book.metadata()/book.set_title() 等封装函数。
需要的包（原生写法）：
  from calibre.gui2.tweak_book import current_container
  mi = current_container().mi

**参数**：

（无参数）

**返回值**：`Metadata` calibre 的 Metadata 对象。

**异常**：未打开书籍时抛出 IdeError。

**关键词**：`metadata`、`元数据`、`Metadata`、`mi`、`原生`

**示例**：

```python
mi = native.metadata()
# 原生写法（等价）：
# from calibre.gui2.tweak_book import current_container
# mi = current_container().mi
print(mi.title, list(mi.authors), mi.publisher)
print("语言:", mi.languages, "标签:", mi.tags)
```

---

<a id="group-dialog"></a>

## 交互对话框（`dialog`）

弹出 Qt 对话框与选择窗口：文本/数字输入、单选/多选列表、勾选列表、拖拽排序列表、文件/目录选择、表单、确认与消息提示。取消时返回 None。

**本组函数索引**：

| 函数 | 说明 | 修改书籍 |
|---|---|---|
| [`dialog.text_input`](#fn-dialog-text_input) | 文本输入框 | — |
| [`dialog.text_area`](#fn-dialog-text_area) | 多行文本输入框 | — |
| [`dialog.number_input`](#fn-dialog-number_input) | 数字输入框 | — |
| [`dialog.choose`](#fn-dialog-choose) | 列表选择 | — |
| [`dialog.checklist`](#fn-dialog-checklist) | 勾选列表 | — |
| [`dialog.reorder`](#fn-dialog-reorder) | 元素排序列表 | — |
| [`dialog.pick_files`](#fn-dialog-pick_files) | 多文件选择器 | — |
| [`dialog.pick_file`](#fn-dialog-pick_file) | 单文件选择器 | — |
| [`dialog.save_file`](#fn-dialog-save_file) | 保存文件选择器 | — |
| [`dialog.pick_dir`](#fn-dialog-pick_dir) | 文件夹选择器 | — |
| [`dialog.confirm`](#fn-dialog-confirm) | 确认对话框 | — |
| [`dialog.message`](#fn-dialog-message) | 消息提示框 | — |
| [`dialog.form`](#fn-dialog-form) | 表单对话框 | — |

<a id="fn-dialog-text_input"></a>

### `dialog.text_input` — 文本输入框

**摘要**：弹出单行文本输入框，让用户输入一段文本并返回；取消返回 None。

**签名**：

```python
dialog.text_input(title: str, prompt: str = None, default: str = "", placeholder: str = "", password: bool = False) -> str | None
```

**详细说明**：使用 QLineEdit 加「确定 / 取消」按钮的标准对话框：
  title       对话框标题
  prompt      标题下方的提示文字（可选）
  default     输入框里的初始文本
  placeholder 输入框为空时显示的灰色占位提示
  password=True 时输入内容以圆点隐藏（密码框）
需要的包（函数内部已导入，脚本中也可直接用 Qt 自己写）：
  from PyQt5.QtWidgets import QDialog, QLineEdit,
      QDialogButtonBox, QVBoxLayout, QLabel          # calibre 4.x
  from qt.core import QDialog, QLineEdit,
      QDialogButtonBox, QVBoxLayout, QLabel          # calibre 5+ / 9.x
说明：用户点「确定」时即使内容为空也会返回 ""（空字符串）；只有点「取消」或关闭窗口才返回 None，脚本里请用 `if name is not None:` 判断。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `title` | `str` | 是 | — | 对话框标题。 |
| `prompt` | `str` | 否 | — | 标题下方的提示文字，默认无。 |
| `default` | `str` | 否 | `` | 初始文本，默认空字符串。 |
| `placeholder` | `str` | 否 | `` | 空输入框中的占位提示文字，默认无。 |
| `password` | `bool` | 否 | `False` | 是否以密码方式隐藏输入内容，默认 False。 |

**返回值**：`str | None` 用户输入的文本（str）；点击取消或关闭窗口时返回 None。

**异常**：没有运行中的 Qt 应用时抛出 IdeError。

**关键词**：`输入框`、`文本框`、`输入`、`text_input`、`lineedit`、`对话框`、`dialog`

**示例**：

```python
name = dialog.text_input("重命名章节", "请输入新的章节标题：",
                         default="第一章", placeholder="例如：序章")
if name is not None:
    print("新标题:", name)
else:
    print("已取消")
```

---

<a id="fn-dialog-text_area"></a>

### `dialog.text_area` — 多行文本输入框

**摘要**：弹出多行文本输入框（QPlainTextEdit），让用户输入或编辑大段文本；取消返回 None。

**签名**：

```python
dialog.text_area(title: str, prompt: str = None, default: str = "", rows: int = 8) -> str | None
```

**详细说明**：与 dialog.text_input 类似，但使用多行文本框，适合让用户输入一段说明、一段 HTML 片段或编辑多行文本。
  title    对话框标题
  prompt   标题下方的提示文字（可选）
  default  文本框初始内容
  rows     文本框显示的约略行数（决定高度），默认 8
需要的包：
  from PyQt5.QtWidgets import QPlainTextEdit      # calibre 4.x
  from qt.core import QPlainTextEdit              # calibre 5+ / 9.x
说明：用户点「确定」返回文本框中的全部文本（可能为空字符串）；点「取消」或关闭窗口返回 None。

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `title` | `str` | 是 | — | 对话框标题。 |
| `prompt` | `str` | 否 | — | 标题下方的提示文字，默认无。 |
| `default` | `str` | 否 | `` | 初始文本，默认空字符串。 |
| `rows` | `int` | 否 | `8` | 文本框约略显示的行数，默认 8。 |

**返回值**：`str | None` 用户输入的文本（str）；点击取消或关闭窗口时返回 None。

**异常**：没有运行中的 Qt 应用时抛出 IdeError。

**关键词**：`多行`、`文本域`、`文本区`、`textarea`、`text_area`、`对话框`

**示例**：

```python
html = dialog.text_area("编辑 HTML 片段", "可以直接修改下面的内容：",
                        default=files.read("OEBPS/text/ch1.xhtml"), rows=12)
if html is not None:
    files.write("OEBPS/text/ch1.xhtml", html)
```

---

<a id="fn-dialog-number_input"></a>

### `dialog.number_input` — 数字输入框

**摘要**：弹出数字输入框（整数或小数），返回用户输入的数字；取消返回 None。

**签名**：

```python
dialog.number_input(title: str, prompt: str = None, default: float = 0, minimum: float = None, maximum: float = None, decimals: int = 0) -> int | float | None
```

**详细说明**：使用 QSpinBox（decimals=0，整数）或 QDoubleSpinBox（decimals>0，小数）。
  title    对话框标题
  prompt   标题下方的提示文字（可选）
  default  初始数值
  minimum / maximum  允许的最小 / 最大值（不传则使用 Qt 默认范围）
  decimals 小数位数；0 表示整数输入框，>0 表示小数输入框（默认 0）
需要的包：
  from PyQt5.QtWidgets import QSpinBox, QDoubleSpinBox   # calibre 4.x
  from qt.core import QSpinBox, QDoubleSpinBox           # calibre 5+ / 9.x

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `title` | `str` | 是 | — | 对话框标题。 |
| `prompt` | `str` | 否 | — | 标题下方的提示文字，默认无。 |
| `default` | `float` | 否 | `0` | 初始数值，默认 0。 |
| `minimum` | `float` | 否 | — | 允许的最小值，默认不限制（使用 Qt 默认范围）。 |
| `maximum` | `float` | 否 | — | 允许的最大值，默认不限制（使用 Qt 默认范围）。 |
| `decimals` | `int` | 否 | `0` | 小数位数；0 为整数输入框，>0 为小数输入框，默认 0。 |

**返回值**：`int | float | None` 用户输入的 int（decimals=0）或 float（decimals>0）；取消时返回 None。

**异常**：没有运行中的 Qt 应用时抛出 IdeError。

**关键词**：`数字`、`数值`、`整数`、`小数`、`number_input`、`spinbox`、`对话框`

**示例**：

```python
count = dialog.number_input("请输入要拆分的章节数", "范围 2~20：",
                            default=2, minimum=2, maximum=20)
if count is not None:
    print("每章拆成", count, "份")
ratio = dialog.number_input("缩放比例", default=1.0, minimum=0.1, maximum=2.0, decimals=2)
```

---

<a id="fn-dialog-choose"></a>

### `dialog.choose` — 列表选择

**摘要**：弹出一个列表窗口，让用户从列表中选择一项或多项，返回选择的项；取消返回 None。

**签名**：

```python
dialog.choose(title: str, items: list | tuple, prompt: str = None, multi: bool = False, default=None, allow_empty: bool = False) -> str | list | None
```

**详细说明**：使用 QListWidget 展示候选项：
  title   窗口标题
  items   候选项列表（可以是字符串，也可以是数字等任意值，返回时保留原值）
  prompt  标题下方的提示文字（可选）
  multi   False 单选（返回一个值）；True 多选（按住 Ctrl/Shift 选择，返回列表）
  default 默认选中的项（单选时按值匹配；不传则默认选中第一项）
  allow_empty  multi=True 时是否允许不选任何项就确定，默认 False
单选时双击条目等同于点击「确定」。
需要的包：
  from PyQt5.QtWidgets import QListWidget, QAbstractItemView   # calibre 4.x
  from qt.core import QListWidget, QAbstractItemView           # calibre 5+ / 9.x

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `title` | `str` | 是 | — | 窗口标题。 |
| `items` | `list \| tuple` | 是 | — | 候选项列表。 |
| `prompt` | `str` | 否 | — | 标题下方的提示文字，默认无。 |
| `multi` | `bool` | 否 | `False` | 是否允许多选，默认 False（单选）。 |
| `default` | `任意` | 否 | — | 默认选中的项（单选时有效），默认不指定。 |
| `allow_empty` | `bool` | 否 | `False` | 多选时是否允许不选任何项，默认 False。 |

**返回值**：`str | list | None` 单选时返回选中项（保留 items 中的原值）；多选时返回选中项列表（按列表顺序）；点击取消或关闭窗口返回 None。

**异常**：items 为空或传了字符串而非列表时抛出 IdeError。没有运行中的 Qt 应用时抛出 IdeError。

**关键词**：`列表`、`选择`、`单选`、`多选`、`choose`、`list`、`对话框`

**示例**：

```python
chapter = dialog.choose("选择要跳转的章节",
                        [c["title"] for c in book.chapters()])
if chapter:
    print("选择了:", chapter)
# 多选示例
chosen = dialog.choose("选择要处理的章节", book.files(), multi=True)
```

---

<a id="fn-dialog-checklist"></a>

### `dialog.checklist` — 勾选列表

**摘要**：弹出带复选框的列表，让用户勾选需要的项，返回被勾选的项列表；取消返回 None。

**签名**：

```python
dialog.checklist(title: str, items: list | tuple, prompt: str = None, checked: list = None) -> list | None
```

**详细说明**：每个列表项前有复选框，可逐项勾选；窗口上方提供「全选」「取消全选」按钮。
  title    窗口标题
  items    候选项列表（字符串或任意值，返回时保留原值）
  prompt   标题下方的提示文字（可选）
  checked  初始已勾选的项（值或字符串形式的列表，可选）
需要的包：
  from PyQt5.QtWidgets import QListWidget, QListWidgetItem   # calibre 4.x
  from qt.core import QListWidget, QListWidgetItem           # calibre 5+ / 9.x
  from PyQt5.QtCore import Qt                                # calibre 4.x
  from qt.core import Qt                                     # calibre 5+ / 9.x
  item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
  item.setCheckState(Qt.CheckState.Checked)

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `title` | `str` | 是 | — | 窗口标题。 |
| `items` | `list \| tuple` | 是 | — | 候选项列表。 |
| `prompt` | `str` | 否 | — | 标题下方的提示文字，默认无。 |
| `checked` | `list` | 否 | — | 初始已勾选的项（值或字符串形式），默认没有勾选。 |

**返回值**：`list | None` 被勾选的项列表（按列表原顺序，保留 items 中的原值；可以为空列表）；取消时返回 None。

**异常**：items 为空或传了字符串而非列表时抛出 IdeError。没有运行中的 Qt 应用时抛出 IdeError。

**关键词**：`勾选`、`复选框`、`多选`、`checklist`、`checkbox`、`对话框`

**示例**：

```python
chapters = [c["name"] for c in book.chapters()]
picked = dialog.checklist("选择要清理的章节", chapters, checked=chapters[:1])
if picked is not None:
    for name in picked:
        print("将清理:", name)
```

---

<a id="fn-dialog-reorder"></a>

### `dialog.reorder` — 元素排序列表

**摘要**：弹出可排序的列表窗口，让用户拖拽或用按钮调整元素顺序，返回调整后的列表；取消返回 None。

**签名**：

```python
dialog.reorder(title: str, items: list | tuple, prompt: str = None) -> list | None
```

**详细说明**：使用可拖拽排序的 QListWidget：
  title   窗口标题
  items   要排序的元素列表（字符串或任意值，返回时保留原值）
  prompt  标题下方的操作提示文字（可选）
操作方式：
  1. 直接用鼠标拖拽列表项到新的位置；
  2. 选中一项后点击「上移」「下移」「置顶」「置底」按钮；
  3. 点「确定」返回调整后的顺序，点「取消」返回 None。
items 少于 2 个时不会弹出窗口，直接返回原列表的副本。
需要的包：
  from PyQt5.QtWidgets import QListWidget, QAbstractItemView   # calibre 4.x
  from qt.core import QListWidget, QAbstractItemView           # calibre 5+ / 9.x
  lw.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)  # PyQt6 写法
  lw.setDragDropMode(QAbstractItemView.InternalMove)               # PyQt5 旧版写法

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `title` | `str` | 是 | — | 窗口标题。 |
| `items` | `list \| tuple` | 是 | — | 要排序的元素列表（按初始顺序显示）。 |
| `prompt` | `str` | 否 | — | 标题下方的操作提示文字，默认显示拖拽/按钮操作提示。 |

**返回值**：`list | None` 按新顺序排列的元素列表（保留 items 中的原值）；点击取消或关闭窗口返回 None。

**异常**：items 为字符串而非列表时抛出 IdeError。没有运行中的 Qt 应用时抛出 IdeError。

**关键词**：`排序`、`调整顺序`、`拖拽`、`reorder`、`order`、`dialog`

**示例**：

```python
import os
paths = dialog.pick_files("选择图片", "图片 (*.png *.jpg *.jpeg *.gif *.webp);;所有文件 (*)")
if paths:
    paths = dialog.reorder("调整图片顺序（可拖拽）", paths)
    if paths is not None:
        for i, p in enumerate(paths):
            print(i + 1, os.path.basename(p))
            # 按新顺序添加进书籍：
            # files.add("OEBPS/images/img_%02d%s" % (i, os.path.splitext(p)[1]),
            #           open(p, "rb").read())
```

---

<a id="fn-dialog-pick_files"></a>

### `dialog.pick_files` — 多文件选择器

**摘要**：弹出文件选择器（可多选），返回用户选择的文件路径列表；取消返回 None。

**签名**：

```python
dialog.pick_files(title: str = "选择文件", filters: str = "所有文件 (*)", start_dir: str = None, multiple: bool = True, native: bool = False) -> list[str] | str | None
```

**详细说明**：使用 QFileDialog 打开文件选择窗口，默认允许按住 Ctrl/Shift 多选。
  title     窗口标题
  filters   文件类型过滤器，Qt 语法，用 ";;" 分隔多组，例如
            "图片 (*.png *.jpg *.jpeg);;所有文件 (*)"
  start_dir 打开时的初始目录（可选）
  multiple  是否允许多选，默认 True；False 时返回单个路径字符串
  native    True 时使用系统原生文件对话框，默认 False（使用 Qt 自绘对话框，
            在 bookedit/IDE 的 Web 界面里更稳定）
需要的包：
  from PyQt5.QtWidgets import QFileDialog              # calibre 4.x
  from qt.core import QFileDialog                      # calibre 5+ / 9.x
原生接口写法：
  paths, _ = QFileDialog.getOpenFileNames(self, "选择文件", "/home", "图片 (*.png)")

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `title` | `str` | 否 | `选择文件` | 窗口标题，默认 "选择文件"。 |
| `filters` | `str` | 否 | `所有文件 (*)` | 文件类型过滤器，Qt 语法（如 "图片 (*.png *.jpg);;所有文件 (*)"），默认 "所有文件 (*)"。 |
| `start_dir` | `str` | 否 | — | 初始目录，默认 None（由系统决定）。 |
| `multiple` | `bool` | 否 | `True` | 是否允许多选，默认 True。 |
| `native` | `bool` | 否 | `False` | 是否使用系统原生对话框，默认 False（Qt 自绘，更稳定）。 |

**返回值**：`list[str] | str | None` 多个路径的列表（multiple=True）；multiple=False 时返回单个路径字符串；取消时返回 None。

**异常**：没有运行中的 Qt 应用时抛出 IdeError。

**关键词**：`文件`、`文件选择`、`多选`、`pick_files`、`filedialog`、`对话框`

**示例**：

```python
import os
paths = dialog.pick_files("选择要添加的图片",
                          "图片 (*.png *.jpg *.jpeg *.gif);;所有文件 (*)",
                          start_dir=os.path.expanduser("~"))
if paths:
    for p in paths:
        print(p)
```

---

<a id="fn-dialog-pick_file"></a>

### `dialog.pick_file` — 单文件选择器

**摘要**：弹出文件选择器（只能选一个文件），返回选中的文件路径；取消返回 None。

**签名**：

```python
dialog.pick_file(title: str = "选择文件", filters: str = "所有文件 (*)", start_dir: str = None, native: bool = False) -> str | None
```

**详细说明**：与 dialog.pick_files 相同，但只允许选择一个文件，返回单个路径字符串。
  title     窗口标题
  filters   文件类型过滤器，Qt 语法，例如 "EPUB 电子书 (*.epub);;所有文件 (*)"
  start_dir 初始目录（可选）
  native    True 时使用系统原生文件对话框，默认 False
需要的包：
  from PyQt5.QtWidgets import QFileDialog              # calibre 4.x
  from qt.core import QFileDialog                      # calibre 5+ / 9.x
原生接口写法：
  path, _ = QFileDialog.getOpenFileName(self, "选择文件", "/home", "EPUB (*.epub)")

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `title` | `str` | 否 | `选择文件` | 窗口标题，默认 "选择文件"。 |
| `filters` | `str` | 否 | `所有文件 (*)` | 文件类型过滤器，默认 "所有文件 (*)"。 |
| `start_dir` | `str` | 否 | — | 初始目录，默认 None。 |
| `native` | `bool` | 否 | `False` | 是否使用系统原生对话框，默认 False。 |

**返回值**：`str | None` 选中的文件路径字符串；取消时返回 None。

**异常**：没有运行中的 Qt 应用时抛出 IdeError。

**关键词**：`文件`、`文件选择`、`单选`、`pick_file`、`filedialog`、`对话框`

**示例**：

```python
path = dialog.pick_file("选择封面图片", "图片 (*.png *.jpg *.jpeg)")
if path:
    print("已选择封面:", path)
```

---

<a id="fn-dialog-save_file"></a>

### `dialog.save_file` — 保存文件选择器

**摘要**：弹出「另存为」文件选择器，返回用户指定的保存路径；取消返回 None。

**签名**：

```python
dialog.save_file(title: str = "保存文件", filename: str = "", filters: str = "所有文件 (*)", start_dir: str = None, native: bool = False) -> str | None
```

**详细说明**：使用 QFileDialog 的保存模式，允许输入或选择保存位置。
  title     窗口标题
  filename  默认文件名（可只写文件名，也可带目录或完整路径）
  filters   文件类型过滤器，Qt 语法，例如 "Python 脚本 (*.py);;所有文件 (*)"
  start_dir 初始目录（可选；filename 带目录时以 filename 为准）
  native    True 时使用系统原生文件对话框，默认 False
注意：函数不会自动写文件，只返回路径；写文件请用 Python 的 open() 或 files.write()。
需要的包：
  from PyQt5.QtWidgets import QFileDialog              # calibre 4.x
  from qt.core import QFileDialog                      # calibre 5+ / 9.x
原生接口写法：
  path, _ = QFileDialog.getSaveFileName(self, "保存", "out.txt", "文本 (*.txt)")

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `title` | `str` | 否 | `保存文件` | 窗口标题，默认 "保存文件"。 |
| `filename` | `str` | 否 | `` | 默认文件名（可带目录），默认空。 |
| `filters` | `str` | 否 | `所有文件 (*)` | 文件类型过滤器，默认 "所有文件 (*)"。 |
| `start_dir` | `str` | 否 | — | 初始目录，默认 None。 |
| `native` | `bool` | 否 | `False` | 是否使用系统原生对话框，默认 False。 |

**返回值**：`str | None` 用户指定的保存路径字符串；取消时返回 None。

**异常**：没有运行中的 Qt 应用时抛出 IdeError。

**关键词**：`保存`、`另存为`、`save_file`、`filedialog`、`导出`、`对话框`

**示例**：

```python
path = dialog.save_file("导出章节文本", "chapter.txt", "文本文件 (*.txt);;所有文件 (*)")
if path:
    with open(path, "w", encoding="utf-8") as f:
        f.write(text.strip_tags(files.read("OEBPS/text/ch1.xhtml")))
```

---

<a id="fn-dialog-pick_dir"></a>

### `dialog.pick_dir` — 文件夹选择器

**摘要**：弹出目录选择窗口，返回用户选择的文件夹路径；取消返回 None。

**签名**：

```python
dialog.pick_dir(title: str = "选择文件夹", start_dir: str = None, native: bool = False) -> str | None
```

**详细说明**：使用 QFileDialog 的目录模式（只显示目录），只能选择一个文件夹。
  title     窗口标题
  start_dir 初始目录（可选）
  native    True 时使用系统原生目录对话框，默认 False
需要的包：
  from PyQt5.QtWidgets import QFileDialog              # calibre 4.x
  from qt.core import QFileDialog                      # calibre 5+ / 9.x
原生接口写法：
  QFileDialog.getExistingDirectory(self, "选择文件夹", "/home")

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `title` | `str` | 否 | `选择文件夹` | 窗口标题，默认 "选择文件夹"。 |
| `start_dir` | `str` | 否 | — | 初始目录，默认 None。 |
| `native` | `bool` | 否 | `False` | 是否使用系统原生对话框，默认 False。 |

**返回值**：`str | None` 选中的文件夹路径字符串；取消时返回 None。

**异常**：没有运行中的 Qt 应用时抛出 IdeError。

**关键词**：`文件夹`、`目录`、`选择目录`、`pick_dir`、`filedialog`、`对话框`

**示例**：

```python
folder = dialog.pick_dir("选择图片所在文件夹", start_dir="/home")
if folder:
    print("文件夹:", folder)
```

---

<a id="fn-dialog-confirm"></a>

### `dialog.confirm` — 确认对话框

**摘要**：弹出「确定 / 取消」确认框，用户点确定返回 True，点取消或关闭返回 False。

**签名**：

```python
dialog.confirm(title: str, message: str, ok_text: str = "确定", cancel_text: str = "取消") -> bool
```

**详细说明**：使用 QMessageBox 显示确认问题。
  title        窗口标题
  message      确认内容
  ok_text      确定按钮文字，默认「确定」
  cancel_text  取消按钮文字，默认「取消」
需要的包：
  from PyQt5.QtWidgets import QMessageBox               # calibre 4.x
  from qt.core import QMessageBox                       # calibre 5+ / 9.x
原生接口写法：
  box = QMessageBox(self); box.setWindowTitle("确认")
  box.setText("确定要删除吗？")
  box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
  if box.exec_() == QMessageBox.Yes: ...

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `title` | `str` | 是 | — | 窗口标题。 |
| `message` | `str` | 是 | — | 确认内容。 |
| `ok_text` | `str` | 否 | `确定` | 确定按钮文字，默认 "确定"。 |
| `cancel_text` | `str` | 否 | `取消` | 取消按钮文字，默认 "取消"。 |

**返回值**：`bool` 用户点击「确定」返回 True；点击「取消」或关闭窗口返回 False。

**异常**：没有运行中的 Qt 应用时抛出 IdeError。

**关键词**：`确认`、`确认框`、`提问`、`confirm`、`messagebox`、`对话框`

**示例**：

```python
if dialog.confirm("确认删除", "确定要删除所有未使用的 CSS 吗？", ok_text="删除"):
    polish.remove_unused_css()
```

---

<a id="fn-dialog-message"></a>

### `dialog.message` — 消息提示框

**摘要**：弹出消息提示框（信息 / 警告 / 错误），等待用户点击确定后返回。

**签名**：

```python
dialog.message(title: str, message: str, level: str = "info") -> None
```

**详细说明**：使用 QMessageBox 显示一条提示消息。
  title    窗口标题
  message  消息内容
  level    图标级别："info"（默认）、"warning"、"error"、"question"
需要的包：
  from PyQt5.QtWidgets import QMessageBox               # calibre 4.x
  from qt.core import QMessageBox                       # calibre 5+ / 9.x
原生接口写法：
  QMessageBox.information(self, "提示", "处理完成")

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `title` | `str` | 是 | — | 窗口标题。 |
| `message` | `str` | 是 | — | 消息内容。 |
| `level` | `str` | 否 | `info` | 图标级别："info"、"warning"、"error"、"question"，默认 "info"。 |

**返回值**：`None` 无返回值（None）。

**异常**：没有运行中的 Qt 应用时抛出 IdeError。

**关键词**：`消息`、`提示`、`警告`、`错误`、`message`、`messagebox`、`对话框`

**示例**：

```python
dialog.message("处理完成", "共修改了 3 个章节。", "info")
dialog.message("注意", "有 2 个文件无法读取。", "warning")
```

---

<a id="fn-dialog-form"></a>

### `dialog.form` — 表单对话框

**摘要**：弹出由多个字段组成的表单窗口（文本、多行文本、数字、勾选、下拉选择、密码），返回填写的字典；取消返回 None。

**签名**：

```python
dialog.form(title: str, fields: list[dict], prompt: str = None, ok_text: str = "确定") -> dict | None
```

**详细说明**：fields 是一个列表，每个元素是一个字段描述字典：
  name      字段键名（返回字典中的键，必填）
  label     显示在左侧的标签（默认用 name）
  type      字段类型（默认 "text"）：
              "text"       单行文本（QLineEdit）
              "password"   密码输入框（QLineEdit，内容隐藏）
              "multiline"  多行文本（QPlainTextEdit）
              "int"        整数（QSpinBox）
              "float"      小数（QDoubleSpinBox）
              "bool"       复选框（QCheckBox）
              "choice"     下拉选择（QComboBox）
  default   默认值（可选）
  choices   type="choice" 时的选项列表：["A", "B"] 或 [("值", "显示文本"), ...]
  min / max type="int"/"float" 时的取值范围（可选）
  decimals  type="float" 时的小数位数（默认 2）
  rows      type="multiline" 时文本框约略行数（默认 4）
  required  True 时该项必须填写/非空，否则「确定」按钮不可点
  help      字段提示（显示为控件的鼠标悬停提示）
需要引入的包（脚本中若想自己写类似表单时需要）：
  from PyQt5.QtWidgets import (QDialog, QFormLayout, QLineEdit, QPlainTextEdit,
      QCheckBox, QComboBox, QSpinBox, QDoubleSpinBox, QDialogButtonBox)  # calibre 4.x
  from qt.core import (QDialog, QFormLayout, QLineEdit, QPlainTextEdit,
      QCheckBox, QComboBox, QSpinBox, QDoubleSpinBox, QDialogButtonBox)  # calibre 5+ / 9.x

**参数**：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `title` | `str` | 是 | — | 窗口标题。 |
| `fields` | `list[dict]` | 是 | — | 字段描述列表，每个字段含 name、label、type、default、choices 等键。 |
| `prompt` | `str` | 否 | — | 标题下方的提示文字，默认无。 |
| `ok_text` | `str` | 否 | `确定` | 确定按钮文字，默认 "确定"。 |

**返回值**：`dict | None` 字典，键为各字段的 name，值为用户填写/选择的内容；取消时返回 None。

**异常**：fields 为空或缺少 name、type 不支持时抛出 IdeError。没有运行中的 Qt 应用时抛出 IdeError。

**关键词**：`表单`、`多字段`、`输入`、`form`、`dialog`、`对话框`

**示例**：

```python
res = dialog.form("插入新章节", [
    {"name": "title", "label": "章节标题", "default": "新章节", "required": True},
    {"name": "author", "label": "作者", "default": ""},
    {"name": "content", "label": "正文内容", "type": "multiline", "rows": 6},
    {"name": "level", "label": "标题级别", "type": "choice",
     "choices": [("h1", "一级标题"), ("h2", "二级标题")], "default": "h1"},
    {"name": "append", "label": "追加到书末", "type": "bool", "default": True},
    {"name": "count", "label": "重复次数", "type": "int", "default": 1, "min": 1, "max": 10},
])
if res is not None:
    print(res["title"], res["append"], res["count"])
```

---

<a id="alphabetical-index"></a>

## 全部函数索引（按字母排序）

| 函数 | 中文名 | 分组 | 一句说明 | 修改书籍 |
|---|---|---|---|---|
| [`app.help`](#fn-app-help) | 函数库速查 | 全局辅助 | 返回所有内置函数的分组清单（名称 + 一句话说明），适合在控制台打印速查。 | — |
| [`app.info`](#fn-app-info) | 环境信息 | 全局辅助 | 返回当前运行环境信息：calibre 版本、配置目录、是否有书籍打开、当前文件等。 | — |
| [`app.log`](#fn-app-log) | 输出日志 | 全局辅助 | 向控制台输出一条日志（与 print 类似，但可以指定级别前缀）。 | — |
| [`app.open_ide`](#fn-app-open_ide) | 打开 IDE 窗口 | 全局辅助 | 打开（或激活）BookEdit IDE 窗口。 | — |
| [`app.samples`](#fn-app-samples) | 获取示例脚本列表 | 全局辅助 | 返回内置示例脚本的列表（每个示例包含标题、说明与源码）。 | — |
| [`app.sleep`](#fn-app-sleep) | 延时等待 | 全局辅助 | 暂停脚本执行指定的秒数（期间会继续处理界面事件，避免界面卡死）。 | — |
| [`app.version`](#fn-app-version) | 插件版本 | 全局辅助 | 返回 BookEdit IDE 插件的版本号。 | — |
| [`book.chapters`](#fn-book-chapters) | 章节列表 | 书籍与容器 | 按阅读顺序列出书籍的章节（spine 中的 HTML 文档）。 | — |
| [`book.checkpoint`](#fn-book-checkpoint) | 创建存档点 | 书籍与容器 | 为当前书籍状态创建一个存档点，之后可以通过 book.rewind() 回退到该状态。 | 是 |
| [`book.exists`](#fn-book-exists) | 判断文件是否存在 | 书籍与容器 | 检查某个书内文件是否存在。 | — |
| [`book.files`](#fn-book-files) | 列出书内所有文件 | 书籍与容器 | 列出书籍容器中的全部文件及其媒体类型。 | — |
| [`book.info`](#fn-book-info) | 书籍基本信息 | 书籍与容器 | 返回当前书籍的标题、作者、语言、类型等基本信息。 | — |
| [`book.is_modified`](#fn-book-is_modified) | 书籍是否已修改 | 书籍与容器 | 判断当前书籍是否有尚未保存的修改。 | — |
| [`book.metadata`](#fn-book-metadata) | 读取元数据 | 书籍与容器 | 读取书籍的完整元数据（标题、作者、出版商、标签、标识符等）。 | — |
| [`book.opf_name`](#fn-book-opf_name) | OPF 文件名称 | 书籍与容器 | 返回当前书籍内容包（OPF）文件的书内名称。 | — |
| [`book.path`](#fn-book-path) | 书籍文件路径 | 书籍与容器 | 返回当前书籍在磁盘上的文件路径（或解包文件夹路径）。 | — |
| [`book.redo`](#fn-book-redo) | 重做操作 | 书籍与容器 | 重做最近一次被撤销的书籍级操作（「撤销到之后」）。 | 是 |
| [`book.reorder_spine`](#fn-book-reorder_spine) | 调整阅读顺序（重排 spine） | 书籍与容器 | 把指定的书内文件按给定顺序移到 spine 前面，其余文件保持原有相对顺序。 | 是 |
| [`book.rewind`](#fn-book-rewind) | 回退到存档点 | 书籍与容器 | 丢弃当前存档点之后的所有修改，回退到上一个存档点。 | 是 |
| [`book.save`](#fn-book-save) | 保存书籍 | 书籍与容器 | 把当前书籍保存到磁盘（保存操作在后台异步进行）。 | 是 |
| [`book.set_authors`](#fn-book-set_authors) | 修改作者 | 书籍与容器 | 修改当前书籍的作者列表。 | 是 |
| [`book.set_title`](#fn-book-set_title) | 修改书名 | 书籍与容器 | 修改当前书籍的书名，并标记书籍为已修改。 | 是 |
| [`book.spine`](#fn-book-spine) | 阅读顺序列表 | 书籍与容器 | 返回 spine 中所有文档的书内文件名（按阅读顺序）。 | — |
| [`book.undo`](#fn-book-undo) | 撤销上一步操作 | 书籍与容器 | 撤销最近一次书籍级操作（相当于工具栏的「撤销到之前」）。 | 是 |
| [`book.wait_saved`](#fn-book-wait_saved) | 等待保存完成 | 书籍与容器 | 等待后台保存任务全部完成。 | — |
| [`check.fix`](#fn-check-fix) | 自动修复检查发现的问题 | 书籍检查 | 自动修复检查结果中可自动修复的问题（需先传入 check.run() 的结果）。 | 是 |
| [`check.run`](#fn-check-run) | 运行书籍检查 | 书籍检查 | 运行 bookedit 的全部检查项，返回问题列表（不弹出检查面板）。 | — |
| [`check.show`](#fn-check-show) | 打开检查面板并运行检查 | 书籍检查 | 在 bookedit 中打开「检查书籍」面板并运行检查（与点击按钮效果相同）。 | — |
| [`dialog.checklist`](#fn-dialog-checklist) | 勾选列表 | 交互对话框 | 弹出带复选框的列表，让用户勾选需要的项，返回被勾选的项列表；取消返回 None。 | — |
| [`dialog.choose`](#fn-dialog-choose) | 列表选择 | 交互对话框 | 弹出一个列表窗口，让用户从列表中选择一项或多项，返回选择的项；取消返回 None。 | — |
| [`dialog.confirm`](#fn-dialog-confirm) | 确认对话框 | 交互对话框 | 弹出「确定 / 取消」确认框，用户点确定返回 True，点取消或关闭返回 False。 | — |
| [`dialog.form`](#fn-dialog-form) | 表单对话框 | 交互对话框 | 弹出由多个字段组成的表单窗口（文本、多行文本、数字、勾选、下拉选择、密码），返回填写的字典；取消返回 None。 | — |
| [`dialog.message`](#fn-dialog-message) | 消息提示框 | 交互对话框 | 弹出消息提示框（信息 / 警告 / 错误），等待用户点击确定后返回。 | — |
| [`dialog.number_input`](#fn-dialog-number_input) | 数字输入框 | 交互对话框 | 弹出数字输入框（整数或小数），返回用户输入的数字；取消返回 None。 | — |
| [`dialog.pick_dir`](#fn-dialog-pick_dir) | 文件夹选择器 | 交互对话框 | 弹出目录选择窗口，返回用户选择的文件夹路径；取消返回 None。 | — |
| [`dialog.pick_file`](#fn-dialog-pick_file) | 单文件选择器 | 交互对话框 | 弹出文件选择器（只能选一个文件），返回选中的文件路径；取消返回 None。 | — |
| [`dialog.pick_files`](#fn-dialog-pick_files) | 多文件选择器 | 交互对话框 | 弹出文件选择器（可多选），返回用户选择的文件路径列表；取消返回 None。 | — |
| [`dialog.reorder`](#fn-dialog-reorder) | 元素排序列表 | 交互对话框 | 弹出可排序的列表窗口，让用户拖拽或用按钮调整元素顺序，返回调整后的列表；取消返回 None。 | — |
| [`dialog.save_file`](#fn-dialog-save_file) | 保存文件选择器 | 交互对话框 | 弹出「另存为」文件选择器，返回用户指定的保存路径；取消返回 None。 | — |
| [`dialog.text_area`](#fn-dialog-text_area) | 多行文本输入框 | 交互对话框 | 弹出多行文本输入框（QPlainTextEdit），让用户输入或编辑大段文本；取消返回 None。 | — |
| [`dialog.text_input`](#fn-dialog-text_input) | 文本输入框 | 交互对话框 | 弹出单行文本输入框，让用户输入一段文本并返回；取消返回 None。 | — |
| [`editor.change_case`](#fn-editor-change_case) | 转换选中文本大小写 | 编辑器操作 | 把选中的文本转换为小写、大写、首字母大写等。 | 是 |
| [`editor.close`](#fn-editor-close) | 关闭编辑器标签页 | 编辑器操作 | 关闭指定文件的编辑器标签页（不传文件名则关闭当前标签页）。 | — |
| [`editor.commit`](#fn-editor-commit) | 把编辑器内容提交到容器 | 编辑器操作 | 把编辑器里尚未提交的修改写回书籍容器（不保存到磁盘）。 | 是 |
| [`editor.copy`](#fn-editor-copy) | 复制 | 编辑器操作 | 复制编辑器中当前选中的文本到剪贴板。 | — |
| [`editor.current`](#fn-editor-current) | 当前编辑的文件名 | 编辑器操作 | 返回当前标签页正在编辑的书内文件名；没有打开文件时返回 None。 | — |
| [`editor.cursor`](#fn-editor-cursor) | 获取光标位置 | 编辑器操作 | 返回当前光标所在的行号与列号。 | — |
| [`editor.cut`](#fn-editor-cut) | 剪切 | 编辑器操作 | 剪切编辑器中当前选中的文本到剪贴板。 | — |
| [`editor.find`](#fn-editor-find) | 在编辑器中查找文本 | 编辑器操作 | 在编辑器中查找指定文本并把光标定位（选中）到第一个匹配处。 | — |
| [`editor.focus`](#fn-editor-focus) | 聚焦编辑器 | 编辑器操作 | 把键盘焦点交给当前（或指定）编辑器。 | — |
| [`editor.format`](#fn-editor-format) | 格式化选中文本 | 编辑器操作 | 对 HTML 编辑器中选中的文本应用富文本格式（加粗、斜体、下划线等）。 | 是 |
| [`editor.goto`](#fn-editor-goto) | 跳转到指定行 | 编辑器操作 | 把光标移动到指定行（可指定列），并滚动到可见位置。 | — |
| [`editor.insert`](#fn-editor-insert) | 在光标处插入文本 | 编辑器操作 | 在编辑器当前光标位置插入一段文本（会替换掉当前选中的内容）。 | 是 |
| [`editor.insert_tag`](#fn-editor-insert_tag) | 插入 HTML 标签 | 编辑器操作 | 在光标处插入指定名称的 HTML 标签（如 p、div、h2）。 | 是 |
| [`editor.list`](#fn-editor-list) | 已打开的编辑器列表 | 编辑器操作 | 列出当前在编辑器标签页中打开的所有文件名。 | — |
| [`editor.modified`](#fn-editor-modified) | 编辑器是否有未提交修改 | 编辑器操作 | 判断编辑器中的文本是否被修改过（与容器中的内容不一致）。 | — |
| [`editor.open`](#fn-editor-open) | 在编辑器中打开文件 | 编辑器操作 | 在 bookedit 的编辑器标签页中打开指定书内文件并切换过去。 | — |
| [`editor.paste`](#fn-editor-paste) | 粘贴 | 编辑器操作 | 把剪贴板内容粘贴到编辑器光标处。 | — |
| [`editor.redo`](#fn-editor-redo) | 编辑器重做 | 编辑器操作 | 重做编辑器中最近一次被撤销的输入。 | — |
| [`editor.select`](#fn-editor-select) | 按字符偏移选中文本 | 编辑器操作 | 选中从 start 到 end（字符偏移，从 0 开始）之间的文本。 | — |
| [`editor.select_all`](#fn-editor-select_all) | 全选 | 编辑器操作 | 选中编辑器中的全部文本。 | — |
| [`editor.selection`](#fn-editor-selection) | 获取选中的文本 | 编辑器操作 | 返回编辑器当前选中的文本；没有选中时返回空字符串。 | — |
| [`editor.set_text`](#fn-editor-set_text) | 替换编辑器中的全部文本 | 编辑器操作 | 用给定文本整体替换编辑器中的内容（可撤销）。 | 是 |
| [`editor.smart_comment`](#fn-editor-smart_comment) | 切换注释 | 编辑器操作 | 对选中内容或当前行切换注释状态（HTML/CSS 为 <!-- … -->，其它按语言语法）。 | — |
| [`editor.sort_css`](#fn-editor-sort_css) | 排序 CSS 规则 | 编辑器操作 | 对 CSS 编辑器中选中的规则（或整个样式表）按选择器排序。 | — |
| [`editor.text`](#fn-editor-text) | 读取编辑器中的文本 | 编辑器操作 | 读取编辑器中正在编辑的文本（包含尚未保存的修改）。 | — |
| [`editor.undo`](#fn-editor-undo) | 编辑器撤销 | 编辑器操作 | 撤销编辑器中最近一次输入。 | — |
| [`editor.wrap`](#fn-editor-wrap) | 包裹选中的文本 | 编辑器操作 | 用前缀和后缀包裹当前选中的文本（例如用 <b>…</b> 加粗）。 | 是 |
| [`files.abspath`](#fn-files-abspath) | 文件磁盘路径 | 文件读写 | 返回书内文件在临时解包目录中的磁盘绝对路径。 | — |
| [`files.add`](#fn-files-add) | 添加新文件 | 文件读写 | 在书籍中添加一个新文件（HTML/CSS/图片等）。 | 是 |
| [`files.copy`](#fn-files-copy) | 复制书内文件 | 文件读写 | 把书内某个文件复制为一个新文件（保留原 MIME 类型）。 | 是 |
| [`files.delete`](#fn-files-delete) | 删除书内文件 | 文件读写 | 从书籍中删除一个或多个文件（同时更新 OPF manifest/spine 和目录）。 | 是 |
| [`files.exists`](#fn-files-exists) | 判断文件是否存在 | 文件读写 | 判断书内文件是否存在（book.exists 的别名）。 | — |
| [`files.mime_type`](#fn-files-mime_type) | 文件媒体类型 | 文件读写 | 返回书内文件的 MIME 类型。 | — |
| [`files.read`](#fn-files-read) | 读取书内文件文本 | 文件读写 | 读取书内某个文本文件（HTML、CSS、OPF 等）的全部内容。 | — |
| [`files.read_bytes`](#fn-files-read_bytes) | 读取书内文件字节 | 文件读写 | 以字节形式读取书内文件（适用于图片、字体等二进制文件）。 | — |
| [`files.rename`](#fn-files-rename) | 重命名书内文件 | 文件读写 | 重命名书内文件，并自动更新所有指向它的链接。 | 是 |
| [`files.size`](#fn-files-size) | 文件大小 | 文件读写 | 返回书内文件的字节大小。 | — |
| [`files.write`](#fn-files-write) | 写入书内文件 | 文件读写 | 用给定文本覆盖书内某个已存在的文本文件。 | 是 |
| [`inspect.click`](#fn-inspect-click) | 点击控件 | 元素审查 | 点击选择器定位到的按钮；若匹配到 QAction 则触发该动作。 | — |
| [`inspect.describe`](#fn-inspect-describe) | 查看控件详情 | 元素审查 | 返回选择器定位到的控件的完整信息（不做任何操作）。 | — |
| [`inspect.focus`](#fn-inspect-focus) | 让控件获得焦点 | 元素审查 | 把键盘焦点交给选择器定位到的控件。 | — |
| [`inspect.pick`](#fn-inspect-pick) | 拾取控件（元素审查） | 元素审查 | 进入元素审查模式：鼠标在 bookedit 界面上的控件悬停时高亮，单击即选中该控件。 | — |
| [`inspect.send_key`](#fn-inspect-send_key) | 发送按键 | 元素审查 | 向指定控件（或主窗口）发送一次按键/快捷键。 | — |
| [`inspect.set_checked`](#fn-inspect-set_checked) | 设置勾选状态 | 元素审查 | 设置复选框 / 单选按钮 / 可勾选按钮的勾选状态。 | — |
| [`inspect.set_text`](#fn-inspect-set_text) | 设置输入框文本 | 元素审查 | 把文本直接写入输入控件（QLineEdit/QTextEdit/QPlainTextEdit/QComboBox 等）。 | — |
| [`inspect.trigger`](#fn-inspect-trigger) | 触发动作 | 元素审查 | 触发选择器定位到的 QAction（菜单项/工具栏命令）。 | — |
| [`inspect.type_text`](#fn-inspect-type_text) | 模拟键入文本 | 元素审查 | 向输入控件逐字模拟键盘输入文本（会触发实时搜索等信号）。 | — |
| [`native.action`](#fn-native-action) | 获取 bookedit 的 QAction 动作 | calibre 原生 API | 按动作 sid（如 "save-book"、"check-book"）返回 QAction 对象。 | — |
| [`native.boss`](#fn-native-boss) | 获取 bookedit 的 Boss 单例 | calibre 原生 API | 返回 bookedit 的核心控制器 Boss 对象（拥有 save_book、edit_file_requested 等方法）。 | — |
| [`native.call`](#fn-native-call) | 按路径调用 calibre 原生函数/方法 | calibre 原生 API | 用“模块路径.函数名”或“对象路径.方法名”的形式调用 calibre 原生 API。 | — |
| [`native.container`](#fn-native-container) | 获取当前书籍容器 Container | calibre 原生 API | 返回当前正在编辑的书籍容器 Container（直接访问文件、OPF、spine 的原生对象）。 | — |
| [`native.describe`](#fn-native-describe) | 查看 calibre 模块/对象的成员与签名 | calibre 原生 API | 列出某个 calibre 模块或对象的公开成员（函数、类、常量），用于发现可用原生 API。 | — |
| [`native.editors`](#fn-native-editors) | 获取已打开编辑器的映射 | calibre 原生 API | 返回 bookedit 的 editors 字典：{书内文件名: 编辑器控件}。 | — |
| [`native.gui`](#fn-native-gui) | 获取 bookedit 主窗口 | calibre 原生 API | 返回 bookedit 主窗口（calibre.gui2.tweak_book.ui.Main）对象。 | — |
| [`native.import_module`](#fn-native-import_module) | 导入任意 calibre / Python 模块 | calibre 原生 API | 按完整模块路径导入模块并返回模块对象（可导入 calibre 内部模块）。 | — |
| [`native.metadata`](#fn-native-metadata) | 获取 calibre 原生 Metadata 对象 | calibre 原生 API | 返回当前书籍的 calibre Metadata 对象（mi），可直接读写其属性。 | — |
| [`native.version`](#fn-native-version) | calibre 与 Qt 环境版本 | calibre 原生 API | 返回 calibre、Python、Qt 绑定（PyQt5/PyQt6）的版本信息。 | — |
| [`polish.add_jacket`](#fn-polish-add_jacket) | 插入书籍简介页 | 书籍优化 | 在书首插入/替换一个「书籍简介（metadata jacket）」页面。 | 是 |
| [`polish.add_soft_hyphens`](#fn-polish-add_soft_hyphens) | 添加软连字符 | 书籍优化 | 为正文中的长单词自动添加软连字符（U+00AD），便于阅读器断词。 | 是 |
| [`polish.compress_images`](#fn-polish-compress_images) | 无损压缩图片 | 书籍优化 | 对书籍中的所有图片做无损压缩，减小体积。 | 是 |
| [`polish.embed_fonts`](#fn-polish-embed_fonts) | 嵌入书籍引用的字体 | 书籍优化 | 把书籍引用的（但未嵌入的）字体文件嵌入到书籍中。 | 是 |
| [`polish.help`](#fn-polish-help) | 查看 polish 各动作说明 | 书籍优化 | 返回 polish 命名空间下各优化动作的一句话说明（便于在脚本中查阅）。 | — |
| [`polish.remove_jacket`](#fn-polish-remove_jacket) | 移除书籍简介页 | 书籍优化 | 删除书籍中的「书籍简介（metadata jacket）」页面（如果存在）。 | 是 |
| [`polish.remove_soft_hyphens`](#fn-polish-remove_soft_hyphens) | 移除软连字符 | 书籍优化 | 删除正文中的所有软连字符（U+00AD）。 | 是 |
| [`polish.remove_unused_css`](#fn-polish-remove_unused_css) | 清理未使用的 CSS | 书籍优化 | 删除没有任何元素匹配到的 CSS 规则（可选同时清理未使用的 class）。 | 是 |
| [`polish.smarten_punctuation`](#fn-polish-smarten_punctuation) | 智能标点 | 书籍优化 | 把正文中的直引号、连字符等替换为排版用的弯引号和破折号。 | 是 |
| [`polish.subset_fonts`](#fn-polish-subset_fonts) | 字体子集化 | 书籍优化 | 对已嵌入的字体进行子集化（只保留正文实际用到的字形），以减小书籍体积。 | 是 |
| [`polish.upgrade_book`](#fn-polish-upgrade_book) | 升级书籍内部结构 | 书籍优化 | 把 EPUB2 的书籍升级为 EPUB3 结构（生成导航文档等）。 | 是 |
| [`preview.anchor`](#fn-preview-anchor) | 跳转到锚点 | 预览面板 | 让预览面板滚动到指定锚点（元素 id）。 | — |
| [`preview.auto_reload`](#fn-preview-auto_reload) | 开关自动刷新预览 | 预览面板 | 设置「自动刷新预览」选项的开关状态。 | — |
| [`preview.find`](#fn-preview-find) | 在预览中查找文本 | 预览面板 | 在预览面板中查找指定文本并高亮第一个匹配。 | — |
| [`preview.refresh`](#fn-preview-refresh) | 刷新预览 | 预览面板 | 立即刷新右侧的文件预览面板。 | — |
| [`preview.show`](#fn-preview-show) | 在预览中显示指定文件 | 预览面板 | 让预览面板显示指定的书内文件（不传则显示当前正在编辑的文件）。 | — |
| [`preview.split_mode`](#fn-preview-split_mode) | 开关预览分屏 | 预览面板 | 切换预览面板的「分屏」模式（把当前 HTML 文件在预览中分成两部分显示）。 | — |
| [`text.count`](#fn-text-count) | 统计文本长度与字数 | 文本与 HTML 工具 | 统计一段文本的总字符数、中文字符数、非空白字符数与行数。 | — |
| [`text.count_cjk`](#fn-text-count_cjk) | 统计中文字数 | 文本与 HTML 工具 | 统计一段文本中中文字符（汉字）的个数。 | — |
| [`text.escape`](#fn-text-escape) | HTML 转义 | 文本与 HTML 工具 | 把文本中的 & < > " 等字符转义为 HTML 实体。 | — |
| [`text.extract_cjk`](#fn-text-extract_cjk) | 提取中文字符 | 文本与 HTML 工具 | 提取文本中所有的汉字（去除标点、数字、英文等）。 | — |
| [`text.find_all`](#fn-text-find_all) | 查找所有匹配 | 文本与 HTML 工具 | 返回文本中某个模式的所有匹配（支持正则），并可选择是否区分大小写。 | — |
| [`text.lines`](#fn-text-lines) | 按行过滤 | 文本与 HTML 工具 | 按行筛选文本：可以按关键词过滤，也可以按行号范围截取。 | — |
| [`text.normalize_space`](#fn-text-normalize_space) | 压缩空白 | 文本与 HTML 工具 | 把文本中连续的空白（空格、制表符、换行）压缩为单个空格，并去掉首尾空白。 | — |
| [`text.replace`](#fn-text-replace) | 替换文本 | 文本与 HTML 工具 | 在文本中把 old 全部替换为 new（可选是否区分大小写、是否支持正则）。 | — |
| [`text.strip_scripts`](#fn-text-strip_scripts) | 去除 script/style 块 | 文本与 HTML 工具 | 删除 HTML 中的 <script> 和 <style> 块（连同其内容）。 | — |
| [`text.strip_tags`](#fn-text-strip_tags) | 去除 HTML 标签 | 文本与 HTML 工具 | 删除文本中的所有 HTML 标签，只保留文本内容。 | — |
| [`text.unescape`](#fn-text-unescape) | HTML 反转义 | 文本与 HTML 工具 | 把 HTML 实体（如 &amp; &lt; &#20013;）还原为普通字符。 | — |
| [`toc.flat`](#fn-toc-flat) | 读取扁平化目录 | 目录 | 把目录树展开为按阅读顺序排列的扁平列表。 | — |
| [`toc.insert_inline`](#fn-toc-insert_inline) | 插入内嵌目录页 | 目录 | 在书籍中生成并插入一个内嵌目录（Inline Table of Contents）页面。 | 是 |
| [`toc.read`](#fn-toc-read) | 读取目录 | 目录 | 读取当前书籍的目录（NCX 或 NAV）并返回树状结构。 | — |
| [`toc.text`](#fn-toc-text) | 目录文本 | 目录 | 把当前目录转换为带缩进的文本（每行一项）。 | — |
| [`ui.actions`](#fn-ui-actions) | 列出动作（菜单/工具栏命令） | 界面控件 | 列出 bookedit 中所有 QAction 动作及其 sid 与文本。 | — |
| [`ui.buttons`](#fn-ui-buttons) | 列出按钮 | 界面控件 | 列出当前界面中所有按钮（QPushButton / QToolButton 等）及其文本与选择器。 | — |
| [`ui.click`](#fn-ui-click) | 点击按钮（或触发动作） | 界面控件 | 用选择器定位按钮并点击它；若匹配到的是 QAction 则触发该动作。 | — |
| [`ui.dialogs`](#fn-ui-dialogs) | 列出当前对话框 | 界面控件 | 列出当前界面中所有可见的顶层窗口（包括消息框、设置对话框等）。 | — |
| [`ui.find`](#fn-ui-find) | 查找控件 | 界面控件 | 按选择器查找控件，返回第一个匹配控件的详细信息（字典）。 | — |
| [`ui.find_all`](#fn-ui-find_all) | 查找所有匹配控件 | 界面控件 | 按选择器返回所有匹配控件的详细信息列表。 | — |
| [`ui.focus`](#fn-ui-focus) | 让控件获得焦点 | 界面控件 | 把键盘焦点交给指定控件。 | — |
| [`ui.inputs`](#fn-ui-inputs) | 列出输入控件 | 界面控件 | 列出当前界面中所有文本输入控件及其选择器。 | — |
| [`ui.process_events`](#fn-ui-process_events) | 处理待处理的界面事件 | 界面控件 | 立即处理 Qt 事件队列，让刚触发的界面操作（如点击）生效。 | — |
| [`ui.send_key`](#fn-ui-send_key) | 发送按键 | 界面控件 | 向指定控件（或当前窗口）发送一次按键/快捷键。 | — |
| [`ui.set_checked`](#fn-ui-set_checked) | 设置勾选状态 | 界面控件 | 设置复选框 / 单选按钮 / 可勾选按钮的勾选状态。 | — |
| [`ui.set_text`](#fn-ui-set_text) | 设置输入框文本 | 界面控件 | 把文本写入输入控件（QLineEdit / QTextEdit / QPlainTextEdit / QComboBox 等）。 | — |
| [`ui.status`](#fn-ui-status) | 在状态栏显示消息 | 界面控件 | 在 bookedit 底部状态栏显示一条提示消息。 | — |
| [`ui.trigger`](#fn-ui-trigger) | 触发动作 | 界面控件 | 触发一个 QAction（菜单项/工具栏动作），相当于点击它。 | — |
| [`ui.type_text`](#fn-ui-type_text) | 模拟键盘输入文本 | 界面控件 | 像用户打字一样向输入控件逐字键入文本（会先让控件获得焦点）。 | — |

<a id="keyword-index"></a>

## 关键词索引

按中文/英文关键词查找函数，便于在脚本里快速定位 API：

| 关键词 | 相关函数 |
|---|---|
| abspath | [`files.abspath`](#fn-files-abspath) |
| action | [`native.action`](#fn-native-action) |
| actions | [`ui.actions`](#fn-ui-actions) |
| add | [`files.add`](#fn-files-add), [`polish.add_soft_hyphens`](#fn-polish-add_soft_hyphens) |
| anchor | [`preview.anchor`](#fn-preview-anchor) |
| API | [`native.describe`](#fn-native-describe) |
| author | [`book.set_authors`](#fn-book-set_authors) |
| auto | [`preview.auto_reload`](#fn-preview-auto_reload) |
| bold | [`editor.format`](#fn-editor-format) |
| bookedit | [`native.boss`](#fn-native-boss) |
| boss | [`native.boss`](#fn-native-boss) |
| buttons | [`ui.buttons`](#fn-ui-buttons) |
| bytes | [`files.read_bytes`](#fn-files-read_bytes) |
| calibre | [`native.call`](#fn-native-call), [`native.import_module`](#fn-native-import_module), [`native.version`](#fn-native-version) |
| call | [`native.call`](#fn-native-call) |
| case | [`editor.change_case`](#fn-editor-change_case) |
| chapters | [`book.chapters`](#fn-book-chapters) |
| check | [`check.run`](#fn-check-run) |
| checkbox | [`dialog.checklist`](#fn-dialog-checklist), [`ui.set_checked`](#fn-ui-set_checked) |
| checklist | [`dialog.checklist`](#fn-dialog-checklist) |
| checkpoint | [`book.checkpoint`](#fn-book-checkpoint) |
| choose | [`dialog.choose`](#fn-dialog-choose) |
| cjk | [`text.count_cjk`](#fn-text-count_cjk), [`text.extract_cjk`](#fn-text-extract_cjk) |
| click | [`inspect.click`](#fn-inspect-click), [`ui.click`](#fn-ui-click) |
| close | [`editor.close`](#fn-editor-close) |
| comment | [`editor.smart_comment`](#fn-editor-smart_comment) |
| commit | [`editor.commit`](#fn-editor-commit) |
| compress | [`polish.compress_images`](#fn-polish-compress_images) |
| confirm | [`dialog.confirm`](#fn-dialog-confirm) |
| container | [`native.container`](#fn-native-container) |
| copy | [`editor.copy`](#fn-editor-copy), [`files.copy`](#fn-files-copy) |
| count | [`text.count`](#fn-text-count) |
| css | [`editor.sort_css`](#fn-editor-sort_css), [`polish.remove_unused_css`](#fn-polish-remove_unused_css) |
| current | [`editor.current`](#fn-editor-current) |
| cursor | [`editor.cursor`](#fn-editor-cursor) |
| cut | [`editor.cut`](#fn-editor-cut) |
| delete | [`files.delete`](#fn-files-delete) |
| describe | [`inspect.describe`](#fn-inspect-describe), [`native.describe`](#fn-native-describe) |
| dialog | [`dialog.form`](#fn-dialog-form), [`dialog.reorder`](#fn-dialog-reorder), [`dialog.text_input`](#fn-dialog-text_input) |
| dialogs | [`ui.dialogs`](#fn-ui-dialogs) |
| editors | [`native.editors`](#fn-native-editors) |
| embed | [`polish.embed_fonts`](#fn-polish-embed_fonts) |
| epub3 | [`polish.upgrade_book`](#fn-polish-upgrade_book) |
| escape | [`text.escape`](#fn-text-escape) |
| exists | [`book.exists`](#fn-book-exists), [`files.exists`](#fn-files-exists) |
| filedialog | [`dialog.pick_dir`](#fn-dialog-pick_dir), [`dialog.pick_file`](#fn-dialog-pick_file), [`dialog.pick_files`](#fn-dialog-pick_files), [`dialog.save_file`](#fn-dialog-save_file) |
| files | [`book.files`](#fn-book-files) |
| find | [`editor.find`](#fn-editor-find), [`preview.find`](#fn-preview-find), [`ui.find`](#fn-ui-find) |
| find_all | [`text.find_all`](#fn-text-find_all), [`ui.find_all`](#fn-ui-find_all) |
| fix | [`check.fix`](#fn-check-fix) |
| flat | [`toc.flat`](#fn-toc-flat) |
| focus | [`editor.focus`](#fn-editor-focus), [`inspect.focus`](#fn-inspect-focus), [`ui.focus`](#fn-ui-focus) |
| font | [`polish.embed_fonts`](#fn-polish-embed_fonts), [`polish.subset_fonts`](#fn-polish-subset_fonts) |
| form | [`dialog.form`](#fn-dialog-form) |
| format | [`editor.format`](#fn-editor-format) |
| goto | [`editor.goto`](#fn-editor-goto) |
| gui | [`native.gui`](#fn-native-gui) |
| help | [`app.help`](#fn-app-help), [`polish.help`](#fn-polish-help) |
| HTML | [`files.read`](#fn-files-read) |
| html | [`text.escape`](#fn-text-escape), [`text.strip_tags`](#fn-text-strip_tags), [`text.unescape`](#fn-text-unescape) |
| hyphen | [`polish.add_soft_hyphens`](#fn-polish-add_soft_hyphens), [`polish.remove_soft_hyphens`](#fn-polish-remove_soft_hyphens) |
| ide | [`app.open_ide`](#fn-app-open_ide) |
| image | [`polish.compress_images`](#fn-polish-compress_images) |
| import | [`native.import_module`](#fn-native-import_module) |
| info | [`app.info`](#fn-app-info), [`book.info`](#fn-book-info) |
| inline | [`toc.insert_inline`](#fn-toc-insert_inline) |
| inputs | [`ui.inputs`](#fn-ui-inputs) |
| insert | [`editor.insert`](#fn-editor-insert) |
| inspect | [`inspect.pick`](#fn-inspect-pick) |
| jacket | [`polish.add_jacket`](#fn-polish-add_jacket), [`polish.remove_jacket`](#fn-polish-remove_jacket) |
| key | [`ui.send_key`](#fn-ui-send_key) |
| lineedit | [`dialog.text_input`](#fn-dialog-text_input), [`ui.set_text`](#fn-ui-set_text) |
| lines | [`text.lines`](#fn-text-lines) |
| lint | [`check.run`](#fn-check-run) |
| list | [`dialog.choose`](#fn-dialog-choose) |
| log | [`app.log`](#fn-app-log) |
| Main | [`native.gui`](#fn-native-gui) |
| manifest | [`book.files`](#fn-book-files) |
| media_type | [`files.add`](#fn-files-add) |
| message | [`dialog.message`](#fn-dialog-message) |
| messagebox | [`dialog.confirm`](#fn-dialog-confirm), [`dialog.message`](#fn-dialog-message) |
| meta | [`book.metadata`](#fn-book-metadata) |
| metadata | [`book.info`](#fn-book-info), [`native.metadata`](#fn-native-metadata) |
| Metadata | [`native.metadata`](#fn-native-metadata) |
| mi | [`native.metadata`](#fn-native-metadata) |
| mime | [`files.mime_type`](#fn-files-mime_type) |
| modified | [`editor.modified`](#fn-editor-modified) |
| NAV | [`toc.read`](#fn-toc-read) |
| NCX | [`toc.read`](#fn-toc-read) |
| normalize | [`text.normalize_space`](#fn-text-normalize_space) |
| number_input | [`dialog.number_input`](#fn-dialog-number_input) |
| open | [`editor.open`](#fn-editor-open) |
| opf | [`book.opf_name`](#fn-book-opf_name) |
| order | [`dialog.reorder`](#fn-dialog-reorder) |
| package | [`book.opf_name`](#fn-book-opf_name) |
| paste | [`editor.paste`](#fn-editor-paste) |
| path | [`book.path`](#fn-book-path) |
| pick | [`inspect.pick`](#fn-inspect-pick) |
| pick_dir | [`dialog.pick_dir`](#fn-dialog-pick_dir) |
| pick_file | [`dialog.pick_file`](#fn-dialog-pick_file) |
| pick_files | [`dialog.pick_files`](#fn-dialog-pick_files) |
| pretty | [`native.import_module`](#fn-native-import_module) |
| preview | [`preview.auto_reload`](#fn-preview-auto_reload) |
| process_events | [`ui.process_events`](#fn-ui-process_events) |
| PyQt | [`native.version`](#fn-native-version) |
| QAction | [`native.action`](#fn-native-action) |
| qt | [`native.version`](#fn-native-version) |
| read | [`files.read`](#fn-files-read) |
| redo | [`book.redo`](#fn-book-redo), [`editor.redo`](#fn-editor-redo) |
| refresh | [`preview.refresh`](#fn-preview-refresh) |
| remove | [`polish.remove_soft_hyphens`](#fn-polish-remove_soft_hyphens) |
| remove_unused_css | [`polish.remove_unused_css`](#fn-polish-remove_unused_css) |
| rename | [`files.rename`](#fn-files-rename) |
| reorder | [`book.reorder_spine`](#fn-book-reorder_spine), [`dialog.reorder`](#fn-dialog-reorder) |
| replace | [`text.replace`](#fn-text-replace) |
| rewind | [`book.rewind`](#fn-book-rewind) |
| samples | [`app.samples`](#fn-app-samples) |
| save | [`book.save`](#fn-book-save) |
| save_file | [`dialog.save_file`](#fn-dialog-save_file) |
| script | [`text.strip_scripts`](#fn-text-strip_scripts) |
| select | [`editor.select`](#fn-editor-select) |
| select_all | [`editor.select_all`](#fn-editor-select_all) |
| selection | [`editor.selection`](#fn-editor-selection) |
| selector | [`ui.find`](#fn-ui-find) |
| send_key | [`inspect.send_key`](#fn-inspect-send_key), [`ui.send_key`](#fn-ui-send_key) |
| set | [`editor.set_text`](#fn-editor-set_text) |
| set_checked | [`inspect.set_checked`](#fn-inspect-set_checked), [`ui.set_checked`](#fn-ui-set_checked) |
| set_text | [`inspect.set_text`](#fn-inspect-set_text), [`ui.set_text`](#fn-ui-set_text) |
| show | [`check.show`](#fn-check-show), [`preview.show`](#fn-preview-show) |
| sid | [`native.action`](#fn-native-action), [`ui.actions`](#fn-ui-actions) |
| size | [`files.size`](#fn-files-size) |
| sleep | [`app.sleep`](#fn-app-sleep) |
| smarten | [`polish.smarten_punctuation`](#fn-polish-smarten_punctuation) |
| sort | [`editor.sort_css`](#fn-editor-sort_css) |
| spinbox | [`dialog.number_input`](#fn-dialog-number_input) |
| spine | [`book.chapters`](#fn-book-chapters), [`book.reorder_spine`](#fn-book-reorder_spine), [`book.spine`](#fn-book-spine) |
| split | [`preview.split_mode`](#fn-preview-split_mode) |
| status | [`ui.status`](#fn-ui-status) |
| strip | [`text.strip_tags`](#fn-text-strip_tags) |
| style | [`text.strip_scripts`](#fn-text-strip_scripts) |
| subset | [`polish.subset_fonts`](#fn-polish-subset_fonts) |
| tabs | [`editor.list`](#fn-editor-list) |
| tag | [`editor.insert_tag`](#fn-editor-insert_tag) |
| text | [`editor.text`](#fn-editor-text), [`toc.text`](#fn-toc-text) |
| text_area | [`dialog.text_area`](#fn-dialog-text_area) |
| text_input | [`dialog.text_input`](#fn-dialog-text_input) |
| textarea | [`dialog.text_area`](#fn-dialog-text_area) |
| title | [`book.set_title`](#fn-book-set_title) |
| toc | [`native.import_module`](#fn-native-import_module), [`toc.read`](#fn-toc-read) |
| trigger | [`inspect.trigger`](#fn-inspect-trigger), [`ui.trigger`](#fn-ui-trigger) |
| type_text | [`inspect.type_text`](#fn-inspect-type_text), [`ui.type_text`](#fn-ui-type_text) |
| undo | [`book.undo`](#fn-book-undo), [`editor.undo`](#fn-editor-undo) |
| unescape | [`text.unescape`](#fn-text-unescape) |
| upgrade | [`polish.upgrade_book`](#fn-polish-upgrade_book) |
| version | [`app.version`](#fn-app-version), [`native.version`](#fn-native-version) |
| wait | [`book.wait_saved`](#fn-book-wait_saved) |
| wrap | [`editor.wrap`](#fn-editor-wrap) |
| write | [`files.write`](#fn-files-write) |
| 中文 | [`text.count_cjk`](#fn-text-count_cjk), [`text.extract_cjk`](#fn-text-extract_cjk) |
| 中文引号 | [`polish.smarten_punctuation`](#fn-polish-smarten_punctuation) |
| 主窗口 | [`native.gui`](#fn-native-gui) |
| 书名 | [`book.set_title`](#fn-book-set_title) |
| 事件 | [`ui.process_events`](#fn-ui-process_events) |
| 二进制 | [`files.read_bytes`](#fn-files-read_bytes) |
| 位置 | [`editor.cursor`](#fn-editor-cursor) |
| 作者 | [`book.info`](#fn-book-info), [`book.metadata`](#fn-book-metadata), [`book.set_authors`](#fn-book-set_authors) |
| 保存 | [`book.save`](#fn-book-save), [`book.wait_saved`](#fn-book-wait_saved), [`dialog.save_file`](#fn-dialog-save_file), [`files.write`](#fn-files-write) |
| 保存状态 | [`book.is_modified`](#fn-book-is_modified) |
| 信息 | [`app.info`](#fn-app-info), [`book.info`](#fn-book-info) |
| 修复 | [`check.fix`](#fn-check-fix) |
| 修改 | [`book.is_modified`](#fn-book-is_modified), [`editor.modified`](#fn-editor-modified), [`files.write`](#fn-files-write) |
| 修正 | [`check.fix`](#fn-check-fix) |
| 元数据 | [`book.info`](#fn-book-info), [`book.metadata`](#fn-book-metadata), [`native.metadata`](#fn-native-metadata) |
| 元素 | [`inspect.pick`](#fn-inspect-pick) |
| 光标 | [`editor.cursor`](#fn-editor-cursor), [`editor.insert`](#fn-editor-insert) |
| 全选 | [`editor.select_all`](#fn-editor-select_all) |
| 全部 | [`ui.find_all`](#fn-ui-find_all) |
| 关闭 | [`editor.close`](#fn-editor-close) |
| 内容 | [`editor.text`](#fn-editor-text), [`files.read`](#fn-files-read) |
| 内嵌 | [`toc.insert_inline`](#fn-toc-insert_inline) |
| 写入 | [`book.save`](#fn-book-save), [`files.write`](#fn-files-write) |
| 函数 | [`native.call`](#fn-native-call) |
| 函数库 | [`app.help`](#fn-app-help) |
| 分屏 | [`preview.split_mode`](#fn-preview-split_mode) |
| 列举 | [`ui.buttons`](#fn-ui-buttons), [`ui.inputs`](#fn-ui-inputs) |
| 列表 | [`dialog.choose`](#fn-dialog-choose), [`editor.list`](#fn-editor-list), [`ui.actions`](#fn-ui-actions), [`ui.buttons`](#fn-ui-buttons), [`ui.inputs`](#fn-ui-inputs) |
| 删除 | [`files.delete`](#fn-files-delete), [`polish.remove_jacket`](#fn-polish-remove_jacket) |
| 刷新 | [`preview.refresh`](#fn-preview-refresh), [`ui.process_events`](#fn-ui-process_events) |
| 剪切 | [`editor.cut`](#fn-editor-cut) |
| 副本 | [`files.copy`](#fn-files-copy) |
| 加粗 | [`editor.format`](#fn-editor-format) |
| 动作 | [`inspect.trigger`](#fn-inspect-trigger), [`native.action`](#fn-native-action), [`ui.actions`](#fn-ui-actions), [`ui.click`](#fn-ui-click), [`ui.trigger`](#fn-ui-trigger) |
| 勾选 | [`dialog.checklist`](#fn-dialog-checklist), [`inspect.set_checked`](#fn-inspect-set_checked), [`ui.set_checked`](#fn-ui-set_checked) |
| 包裹 | [`editor.wrap`](#fn-editor-wrap) |
| 匹配 | [`text.find_all`](#fn-text-find_all) |
| 升级 | [`polish.upgrade_book`](#fn-polish-upgrade_book) |
| 单选 | [`dialog.choose`](#fn-dialog-choose), [`dialog.pick_file`](#fn-dialog-pick_file) |
| 压缩 | [`polish.compress_images`](#fn-polish-compress_images), [`text.normalize_space`](#fn-text-normalize_space) |
| 原生 | [`native.action`](#fn-native-action), [`native.boss`](#fn-native-boss), [`native.call`](#fn-native-call), [`native.container`](#fn-native-container), [`native.describe`](#fn-native-describe), [`native.editors`](#fn-native-editors), [`native.gui`](#fn-native-gui), [`native.import_module`](#fn-native-import_module), [`native.metadata`](#fn-native-metadata) |
| 原生API | [`native.boss`](#fn-native-boss) |
| 去标签 | [`text.strip_tags`](#fn-text-strip_tags) |
| 去除 | [`text.strip_scripts`](#fn-text-strip_scripts) |
| 反转义 | [`text.unescape`](#fn-text-unescape) |
| 另存为 | [`dialog.save_file`](#fn-dialog-save_file) |
| 同步 | [`editor.commit`](#fn-editor-commit), [`editor.modified`](#fn-editor-modified) |
| 回退 | [`book.checkpoint`](#fn-book-checkpoint), [`book.rewind`](#fn-book-rewind) |
| 图片 | [`files.read_bytes`](#fn-files-read_bytes), [`polish.compress_images`](#fn-polish-compress_images) |
| 复制 | [`editor.copy`](#fn-editor-copy), [`files.copy`](#fn-files-copy) |
| 复选框 | [`dialog.checklist`](#fn-dialog-checklist), [`inspect.set_checked`](#fn-inspect-set_checked), [`ui.set_checked`](#fn-ui-set_checked) |
| 多字段 | [`dialog.form`](#fn-dialog-form) |
| 多行 | [`dialog.text_area`](#fn-dialog-text_area) |
| 多选 | [`dialog.checklist`](#fn-dialog-checklist), [`dialog.choose`](#fn-dialog-choose), [`dialog.pick_files`](#fn-dialog-pick_files) |
| 大小 | [`files.size`](#fn-files-size) |
| 大小写 | [`editor.change_case`](#fn-editor-change_case) |
| 子集 | [`polish.subset_fonts`](#fn-polish-subset_fonts) |
| 字体 | [`polish.embed_fonts`](#fn-polish-embed_fonts), [`polish.subset_fonts`](#fn-polish-subset_fonts) |
| 字数 | [`text.count`](#fn-text-count), [`text.count_cjk`](#fn-text-count_cjk) |
| 存在 | [`book.exists`](#fn-book-exists), [`files.exists`](#fn-files-exists) |
| 存档 | [`book.checkpoint`](#fn-book-checkpoint) |
| 定位 | [`editor.goto`](#fn-editor-goto) |
| 审查 | [`inspect.click`](#fn-inspect-click), [`inspect.pick`](#fn-inspect-pick) |
| 容器 | [`native.container`](#fn-native-container) |
| 对话框 | [`dialog.checklist`](#fn-dialog-checklist), [`dialog.choose`](#fn-dialog-choose), [`dialog.confirm`](#fn-dialog-confirm), [`dialog.form`](#fn-dialog-form), [`dialog.message`](#fn-dialog-message), [`dialog.number_input`](#fn-dialog-number_input), [`dialog.pick_dir`](#fn-dialog-pick_dir), [`dialog.pick_file`](#fn-dialog-pick_file), [`dialog.pick_files`](#fn-dialog-pick_files), [`dialog.save_file`](#fn-dialog-save_file), [`dialog.text_area`](#fn-dialog-text_area), [`dialog.text_input`](#fn-dialog-text_input), [`ui.dialogs`](#fn-ui-dialogs) |
| 导入 | [`native.import_module`](#fn-native-import_module) |
| 导出 | [`dialog.save_file`](#fn-dialog-save_file) |
| 小数 | [`dialog.number_input`](#fn-dialog-number_input) |
| 嵌入 | [`polish.embed_fonts`](#fn-polish-embed_fonts) |
| 帮助 | [`app.help`](#fn-app-help), [`native.describe`](#fn-native-describe), [`polish.help`](#fn-polish-help) |
| 延时 | [`app.sleep`](#fn-app-sleep) |
| 当前 | [`editor.current`](#fn-editor-current) |
| 当前书籍 | [`native.container`](#fn-native-container) |
| 快捷键 | [`inspect.send_key`](#fn-inspect-send_key), [`ui.send_key`](#fn-ui-send_key) |
| 成员 | [`native.describe`](#fn-native-describe) |
| 扁平 | [`toc.flat`](#fn-toc-flat) |
| 打印 | [`app.log`](#fn-app-log) |
| 打开 | [`app.open_ide`](#fn-app-open_ide), [`editor.list`](#fn-editor-list), [`editor.open`](#fn-editor-open) |
| 拖拽 | [`dialog.reorder`](#fn-dialog-reorder) |
| 拾取 | [`inspect.pick`](#fn-inspect-pick) |
| 按钮 | [`ui.buttons`](#fn-ui-buttons), [`ui.click`](#fn-ui-click) |
| 按键 | [`inspect.send_key`](#fn-inspect-send_key), [`ui.send_key`](#fn-ui-send_key) |
| 排序 | [`dialog.reorder`](#fn-dialog-reorder), [`editor.sort_css`](#fn-editor-sort_css) |
| 排版 | [`polish.smarten_punctuation`](#fn-polish-smarten_punctuation) |
| 控件 | [`ui.find`](#fn-ui-find) |
| 控制器 | [`native.boss`](#fn-native-boss) |
| 描述 | [`inspect.describe`](#fn-inspect-describe) |
| 提交 | [`editor.commit`](#fn-editor-commit) |
| 提取 | [`text.extract_cjk`](#fn-text-extract_cjk) |
| 提示 | [`dialog.message`](#fn-dialog-message) |
| 提问 | [`dialog.confirm`](#fn-dialog-confirm) |
| 插入 | [`editor.insert`](#fn-editor-insert), [`editor.insert_tag`](#fn-editor-insert_tag) |
| 搜索 | [`editor.find`](#fn-editor-find), [`text.find_all`](#fn-text-find_all) |
| 撤销 | [`book.undo`](#fn-book-undo), [`editor.undo`](#fn-editor-undo) |
| 改名 | [`files.rename`](#fn-files-rename) |
| 教程 | [`app.samples`](#fn-app-samples) |
| 数值 | [`dialog.number_input`](#fn-dialog-number_input) |
| 数字 | [`dialog.number_input`](#fn-dialog-number_input) |
| 整数 | [`dialog.number_input`](#fn-dialog-number_input) |
| 文件 | [`book.files`](#fn-book-files), [`dialog.pick_file`](#fn-dialog-pick_file), [`dialog.pick_files`](#fn-dialog-pick_files), [`files.add`](#fn-files-add), [`files.copy`](#fn-files-copy) |
| 文件名 | [`editor.current`](#fn-editor-current) |
| 文件夹 | [`dialog.pick_dir`](#fn-dialog-pick_dir) |
| 文件选择 | [`dialog.pick_file`](#fn-dialog-pick_file), [`dialog.pick_files`](#fn-dialog-pick_files) |
| 文本 | [`editor.set_text`](#fn-editor-set_text), [`editor.text`](#fn-editor-text), [`toc.text`](#fn-toc-text) |
| 文本区 | [`dialog.text_area`](#fn-dialog-text_area) |
| 文本域 | [`dialog.text_area`](#fn-dialog-text_area) |
| 文本框 | [`dialog.text_input`](#fn-dialog-text_input), [`ui.set_text`](#fn-ui-set_text) |
| 斜体 | [`editor.format`](#fn-editor-format) |
| 新建 | [`files.add`](#fn-files-add) |
| 方法 | [`native.call`](#fn-native-call) |
| 日志 | [`app.log`](#fn-app-log) |
| 映射 | [`native.editors`](#fn-native-editors) |
| 显示 | [`check.show`](#fn-check-show), [`preview.show`](#fn-preview-show) |
| 替换 | [`editor.set_text`](#fn-editor-set_text), [`text.replace`](#fn-text-replace) |
| 未使用 | [`polish.remove_unused_css`](#fn-polish-remove_unused_css) |
| 查找 | [`editor.find`](#fn-editor-find), [`preview.find`](#fn-preview-find), [`text.find_all`](#fn-text-find_all), [`ui.find`](#fn-ui-find), [`ui.find_all`](#fn-ui-find_all) |
| 查看 | [`inspect.describe`](#fn-inspect-describe) |
| 标点 | [`polish.smarten_punctuation`](#fn-polish-smarten_punctuation) |
| 标签 | [`book.metadata`](#fn-book-metadata), [`editor.insert_tag`](#fn-editor-insert_tag), [`editor.wrap`](#fn-editor-wrap) |
| 标签页 | [`editor.open`](#fn-editor-open) |
| 标题 | [`book.info`](#fn-book-info), [`book.set_title`](#fn-book-set_title) |
| 格式 | [`editor.format`](#fn-editor-format) |
| 检查 | [`check.run`](#fn-check-run), [`check.show`](#fn-check-show) |
| 检查点 | [`book.checkpoint`](#fn-book-checkpoint) |
| 模块 | [`native.import_module`](#fn-native-import_module) |
| 模拟输入 | [`inspect.type_text`](#fn-inspect-type_text), [`ui.type_text`](#fn-ui-type_text) |
| 注释 | [`editor.smart_comment`](#fn-editor-smart_comment) |
| 消息 | [`dialog.message`](#fn-dialog-message), [`ui.status`](#fn-ui-status) |
| 添加 | [`files.add`](#fn-files-add) |
| 清单 | [`book.files`](#fn-book-files) |
| 清理 | [`polish.remove_unused_css`](#fn-polish-remove_unused_css) |
| 点击 | [`inspect.click`](#fn-inspect-click), [`ui.click`](#fn-ui-click) |
| 焦点 | [`editor.focus`](#fn-editor-focus), [`inspect.focus`](#fn-inspect-focus), [`ui.focus`](#fn-ui-focus) |
| 版本 | [`app.info`](#fn-app-info), [`app.version`](#fn-app-version), [`native.version`](#fn-native-version) |
| 状态栏 | [`ui.status`](#fn-ui-status) |
| 环境 | [`app.info`](#fn-app-info), [`native.version`](#fn-native-version) |
| 生成 | [`toc.insert_inline`](#fn-toc-insert_inline) |
| 目录 | [`book.chapters`](#fn-book-chapters), [`dialog.pick_dir`](#fn-dialog-pick_dir), [`toc.flat`](#fn-toc-flat), [`toc.insert_inline`](#fn-toc-insert_inline), [`toc.read`](#fn-toc-read), [`toc.text`](#fn-toc-text) |
| 确认 | [`dialog.confirm`](#fn-dialog-confirm) |
| 确认框 | [`dialog.confirm`](#fn-dialog-confirm) |
| 示例 | [`app.samples`](#fn-app-samples) |
| 移除 | [`files.delete`](#fn-files-delete) |
| 空白 | [`text.normalize_space`](#fn-text-normalize_space) |
| 窗口 | [`app.open_ide`](#fn-app-open_ide), [`native.gui`](#fn-native-gui), [`ui.dialogs`](#fn-ui-dialogs) |
| 章节 | [`book.chapters`](#fn-book-chapters), [`book.reorder_spine`](#fn-book-reorder_spine) |
| 等待 | [`app.sleep`](#fn-app-sleep), [`book.wait_saved`](#fn-book-wait_saved) |
| 筛选 | [`text.lines`](#fn-text-lines) |
| 简介 | [`polish.add_jacket`](#fn-polish-add_jacket), [`polish.remove_jacket`](#fn-polish-remove_jacket) |
| 类型 | [`files.mime_type`](#fn-files-mime_type) |
| 粘贴 | [`editor.paste`](#fn-editor-paste) |
| 纯文本 | [`text.strip_tags`](#fn-text-strip_tags) |
| 统计 | [`text.count`](#fn-text-count) |
| 编辑器 | [`native.editors`](#fn-native-editors) |
| 聚焦 | [`editor.focus`](#fn-editor-focus) |
| 自动 | [`check.fix`](#fn-check-fix) |
| 自动刷新 | [`preview.auto_reload`](#fn-preview-auto_reload) |
| 范围 | [`editor.select`](#fn-editor-select) |
| 菜单 | [`ui.actions`](#fn-ui-actions), [`ui.trigger`](#fn-ui-trigger) |
| 行 | [`text.lines`](#fn-text-lines) |
| 行号 | [`editor.goto`](#fn-editor-goto) |
| 表单 | [`dialog.form`](#fn-dialog-form) |
| 触发 | [`inspect.trigger`](#fn-inspect-trigger), [`ui.click`](#fn-ui-click) |
| 警告 | [`dialog.message`](#fn-dialog-message) |
| 设置 | [`editor.set_text`](#fn-editor-set_text) |
| 设置文本 | [`inspect.set_text`](#fn-inspect-set_text) |
| 详情 | [`inspect.describe`](#fn-inspect-describe) |
| 说明 | [`polish.help`](#fn-polish-help) |
| 说明页 | [`polish.add_jacket`](#fn-polish-add_jacket) |
| 读取 | [`editor.text`](#fn-editor-text), [`files.read`](#fn-files-read), [`files.read_bytes`](#fn-files-read_bytes) |
| 调整顺序 | [`dialog.reorder`](#fn-dialog-reorder) |
| 调用 | [`native.call`](#fn-native-call) |
| 路径 | [`book.path`](#fn-book-path), [`files.abspath`](#fn-files-abspath) |
| 跳转 | [`editor.goto`](#fn-editor-goto), [`preview.anchor`](#fn-preview-anchor) |
| 转义 | [`text.escape`](#fn-text-escape) |
| 转换 | [`editor.change_case`](#fn-editor-change_case) |
| 软连字符 | [`polish.add_soft_hyphens`](#fn-polish-add_soft_hyphens), [`polish.remove_soft_hyphens`](#fn-polish-remove_soft_hyphens) |
| 输入 | [`dialog.form`](#fn-dialog-form), [`dialog.text_input`](#fn-dialog-text_input), [`inspect.set_text`](#fn-inspect-set_text), [`ui.set_text`](#fn-ui-set_text) |
| 输入框 | [`dialog.text_input`](#fn-dialog-text_input), [`ui.inputs`](#fn-ui-inputs) |
| 输出 | [`app.log`](#fn-app-log) |
| 过滤 | [`text.lines`](#fn-text-lines) |
| 选中 | [`editor.selection`](#fn-editor-selection) |
| 选区 | [`editor.select`](#fn-editor-select), [`editor.selection`](#fn-editor-selection) |
| 选择 | [`dialog.choose`](#fn-dialog-choose) |
| 选择器 | [`inspect.pick`](#fn-inspect-pick), [`ui.find`](#fn-ui-find) |
| 选择目录 | [`dialog.pick_dir`](#fn-dialog-pick_dir) |
| 速查 | [`app.help`](#fn-app-help) |
| 重做 | [`book.redo`](#fn-book-redo), [`editor.redo`](#fn-editor-redo) |
| 重命名 | [`files.rename`](#fn-files-rename) |
| 重排 | [`book.reorder_spine`](#fn-book-reorder_spine) |
| 错误 | [`check.run`](#fn-check-run), [`dialog.message`](#fn-dialog-message) |
| 锚点 | [`preview.anchor`](#fn-preview-anchor) |
| 键入 | [`inspect.type_text`](#fn-inspect-type_text), [`ui.type_text`](#fn-ui-type_text) |
| 键盘 | [`ui.send_key`](#fn-ui-send_key), [`ui.type_text`](#fn-ui-type_text) |
| 长度 | [`text.count`](#fn-text-count) |
| 阅读顺序 | [`book.reorder_spine`](#fn-book-reorder_spine), [`book.spine`](#fn-book-spine) |
| 面板 | [`check.show`](#fn-check-show) |
| 顺序 | [`book.reorder_spine`](#fn-book-reorder_spine) |
| 预览 | [`preview.find`](#fn-preview-find), [`preview.refresh`](#fn-preview-refresh), [`preview.show`](#fn-preview-show), [`preview.split_mode`](#fn-preview-split_mode) |
| 验证 | [`check.run`](#fn-check-run) |

<a id="selectors"></a>

## 选择器语法（`ui.*` 与 `inspect.*` 通用）

```text
action:save-book              按 QAction 的 sid（菜单/工具栏动作）
action:保存                    按动作显示文本
#objectName                   按 objectName 精确匹配
.QPushButton                  按类名（含子类）
QLineEdit[placeholder=搜索]    按类名 + 属性（text/title/tooltip/objectName/placeholder）
text:保存                      按显示文本包含匹配
kind:button                   按类别（button/input/check/list/menu/action/other）
```

多个选择器条件之间可以用空格组合；匹配不到控件时相关函数会抛出 `IdeError`。

<a id="conventions"></a>

## 通用约定与错误提示

- **命名空间注入**：脚本运行时自动注入 `book`、`files`、`editor`、`ui`、`inspect`、`preview`、`toc`、`check`、`polish`、`text`、`app` 以及「我的函数」，无需手动导入。
- **导入模块的补全**：在脚本中执行 `import os`、`from pathlib import Path`、`import calibre.ebooks as eb` 等导入后，输入 `os.`、`Path.`、`eb.` 时补全列表会通过 `catalog.get_module_members()` 列出模块内的函数、类、子模块与常量，并显示签名或 docstring 摘要。
- **错误提示**：在 bookedit 之外调用、未打开书籍、找不到控件、文件不存在等情况会抛出 `IdeError`（中文说明）；脚本异常会显示在 IDE 底部控制台的「错误」标签页中，并附带 traceback。
- **标记为修改书籍**：标注「⚠ 修改书籍」的函数会改动当前书籍的内容（内存中的容器），记得用 `book.save()` 保存。
- **最后一个表达式**：脚本最后一个顶层表达式会被求值并显示在「结果」标签页中。

---

共 145 个内置函数。
