# BookEdit IDE 函数速查（AI 版）

> 由 `docs/FUNCTIONS.md`（204 个内置函数、14 个命名空间）压缩而来，供 AI 快速查阅。
> 完整说明与示例代码见 `docs/FUNCTIONS.md`。

**行格式**：``- `签名` [⚠] — 功能 | 入：参数名=说明 | 出：返回值``

- `⚠` = 会修改当前书籍（内存中的容器）；改完需 `book.save()`（异步，落盘用 `book.wait_saved()`）。
- 命名空间已自动注入，无需 import：`book` `files` `editor` `ui` `inspect` `preview` `toc` `check` `polish` `text` `html` `app` `native` `dialog`。
- 常规异常（未打开书籍 / 未找到 bookedit 主窗口 / 找不到控件 / 文件不存在）会抛 `IdeError`，细节见完整版。
- 选择器语法（`ui.*`、`inspect.*` 通用）：`action:sid`、`action:显示文本`、`#objectName`、`.类名`、`类名[属性=值]`、`text:文本`、`kind:button|input|check|list|menu|action|other`，多个条件用空格组合。

**目录**

- `book` 书籍与容器（18）— 读取和修改当前正在编辑的电子书：元数据、章节、文件清单、保存、撤销与存档点。
- `files` 文件读写（11）— 读取和写入书籍内部的文本文件（HTML/CSS/OPF…）、添加/删除/重命名书内文件。
- `editor` 编辑器操作（30）— 操作 bookedit 自带的代码编辑器：打开文件、读取/替换文本、光标与选区、插入、格式化、撤销。
- `ui` 界面控件（15）— 用选择器定位 bookedit 的按钮、输入框、菜单动作等控件，并执行点击、输入、按键等操作。
- `inspect` 元素审查（9）— 像浏览器开发者工具那样拾取 bookedit 的按钮/输入框/菜单动作，并执行点击、输入文本、发送按键等动作。
- `preview` 预览面板（6）— 控制右侧的实时预览面板：刷新、跳转锚点、在预览中查找、开关自动刷新与同步。
- `toc` 目录（16）— 读取与编辑书籍目录（NCX/NAV）：读取/搜索目录项、添加、删除、上下移动、调整层级、修改标题与指向，以及生成内嵌目录页。
- `check` 书籍检查（3）— 运行 bookedit 的「检查书籍」功能：找出 HTML/CSS/OPF 错误、失效链接等问题，并自动修复可修复的项。
- `polish` 书籍优化（11）— 对书籍执行自动优化：清理未使用的 CSS、智能标点、字体嵌入/子集化、升级 EPUB3、压缩图片等。
- `text` 文本与 HTML 工具（11）— 与书籍无关的文本处理工具：统计字数、HTML 转义/反转义、去除标签、提取正文、查找与替换。
- `html` HTML 树操作（44）— 用标准库 html.parser 把 HTML 解析为可编辑的树对象：遍历、读写属性与内容、增添/删除/包裹元素，并用 CSS 选择器 / XPath 子集搜索后再序列化回 HTML。
- `app` 全局辅助（7）— 环境信息、延时等待、示例脚本等与具体操作无关的辅助函数。
- `native` calibre 原生 API（10）— 直接访问 calibre / bookedit 的原生对象与模块（Boss、主窗口、Container、QAction 等），文档中给出对应的 import 包与用法示例。
- `dialog` 交互对话框（13）— 弹出 Qt 对话框与选择窗口：文本/数字输入、单选/多选列表、勾选列表、拖拽排序列表、文件/目录选择、表单、确认与消息提示。取消时返回 None。

---

## 书籍与容器（`book`，18）

- `book.info() -> dict` — 返回当前书籍的基本信息（标题、作者、语言、类型等） | 入：— | 出：dict，含 title、authors、language、book_type、path、file_count、chapter_count 等键
- `book.metadata() -> dict` — 读取书籍 OPF 中记录的完整元数据 | 入：— | 出：dict，含 title、authors、publisher、language、series、tags、identifiers、comments 等键
- `book.set_title(title: str) -> str` ⚠ — 修改书名并标记为未保存 | 入：title=新书名 | 出：修改前的旧书名
- `book.set_authors(authors: str | list[str]) -> list[str]` ⚠ — 替换书籍作者列表并标记为未保存 | 入：authors=作者名或作者列表 | 出：修改前的作者列表
- `book.chapters() -> list[dict]` — 按阅读顺序列出书籍章节（spine 中的 HTML 文档） | 入：— | 出：list[dict]，每项 {"index"（从0开始）, "name", "linear"}
- `book.spine() -> list[str]` — 按阅读顺序返回 spine 中所有文档的书内文件名（等价于 [ch["name"] for ch in book.chapters()]） | 入：— | 出：list[str] 书内文件名列表
- `book.files() -> list[dict]` — 列出书籍容器内全部文件及其媒体类型 | 入：— | 出：list[dict]，每项 {"name", "media_type", "kind"}，kind 为 text/style/image/font/other
- `book.exists(name: str) -> bool` — 检查某个书内文件是否存在（支持前导斜杠、大小写不敏感与 href 形式；文件不存在不抛异常） | 入：name=书内文件名，如 "OEBPS/text/chapter1.xhtml" | 出：存在返回 True，否则 False
- `book.opf_name() -> str` — 返回 OPF（内容包）文件的书内规范名，可直接传给 files.read() | 入：— | 出：str OPF 规范名，如 "OEBPS/content.opf"
- `book.save() -> str` ⚠ — 把当前书籍保存到磁盘（先提交编辑器修改，保存为异步，需用 book.wait_saved() 等待完成） | 入：— | 出：str 提示信息
- `book.wait_saved(timeout: float = 30) -> bool` — 等待后台保存任务全部完成（等待期间持续处理界面事件） | 入：timeout=最长等待秒数，默认 30 | 出：保存完成 True，超时 False
- `book.is_modified() -> bool` — 判断当前书籍是否有尚未保存到磁盘的修改 | 入：— | 出：有未保存修改返回 True
- `book.undo() -> None` ⚠ — 撤销最近一次书籍级操作（全局撤销，影响整个书籍容器） | 入：— | 出：—
- `book.redo() -> None` ⚠ — 重做最近一次被全局撤销的书籍级操作（全局重做） | 入：— | 出：—
- `book.checkpoint(msg: str = "脚本存档点") -> str` ⚠ — 为当前书籍状态创建存档点，之后可用 book.rewind() 回退 | 入：msg=存档点说明文字，默认 "脚本存档点" | 出：str 存档点说明
- `book.rewind() -> None` ⚠ — 丢弃上一个存档点之后的所有修改，回退到该存档点 | 入：— | 出：—
- `book.path() -> str` — 返回当前书籍在磁盘上的文件路径（解包文件夹打开时返回文件夹路径） | 入：— | 出：str 绝对路径
- `book.reorder_spine(names: list[str]) -> list[str]` ⚠ — 按给定顺序把指定书内文件移到 spine 前面，未列出的文件保持原相对顺序（会先提交所有编辑器修改并创建存档点；顺序已一致则不做修改） | 入：names=希望排在前面（或按此顺序排列）的书内文件名列表 | 出：list[str] 重排后的 spine 文件名列表

## 文件读写（`files`，11）

- `files.read(name: str) -> str` — 读取书内文本文件（HTML/CSS/OPF 等）的全部内容 | 入：name=书内文件名（支持规范名与大小写不敏感模糊匹配） | 出：文件文本（UTF-8）；编辑器中有未保存修改时读的是容器已提交的旧内容，最新文本用 editor.text()
- `files.read_bytes(name: str) -> bytes` — 以二进制读取书内文件（图片、字体等，不做文本解码） | 入：name=书内文件名 | 出：文件的原始字节
- `files.write(name: str, text: str) -> str` ⚠ — 用文本覆盖书内已存在的文本文件，并刷新文件列表/已打开编辑器/预览 | 入：name=书内文件名；text=新内容；写入前会自动把编辑器未提交的修改提交进容器；改后需 book.save() | 出：写入成功提示信息
- `files.add(name: str, content: str | bytes = "", media_type: str = None, overwrite: bool = False, opennewfile: bool = True) -> str` ⚠ — 添加新文件并自动写入内容、登记 OPF manifest（HTML 自动设置 spine阅读顺序，使新文件放置于上一个正在编辑的页面之后） | 入：name=新文件书内名；content=文件内容，默认空字符串；media_type=MIME 类型，默认按扩展名推断（.xhtml→application/xhtml+xml）；overwrite=已存在时是否覆盖，默认 False；改后需 book.save();最后将会自动打开新文件(opennewfile 选项默认打开); | 出：实际添加（或覆盖）后的书内文件名
- `files.delete(*names: str) -> list[str]` ⚠ — 删除一个或多个书内文件，同步移除 OPF manifest/spine 与目录引用并关闭已打开编辑器 | 入：names=要删除的书内文件名（可多个）；无法删除 OPF、NCX 等必须保留的文件；改后需 book.save() | 出：实际删除的文件名列表
- `files.rename(old_name: str, new_name: str) -> str` ⚠ — 重命名书内文件并自动更新所有指向它的链接（href/src 等）及已打开编辑器名称 | 入：old_name=原书内文件名；new_name=新的书内文件名；改后需 book.save() | 出：新的书内文件名
- `files.mime_type(name: str) -> str` — 返回书内文件的 MIME 类型 | 入：name=书内文件名 | 出：MIME 类型字符串，如 "application/xhtml+xml"
- `files.size(name: str) -> int` — 返回书内文件的字节大小（原始字节，未解码） | 入：name=书内文件名 | 出：文件字节数
- `files.abspath(name: str) -> str` — 返回书内文件在临时解包目录中的磁盘绝对路径 | 入：name=书内文件名 | 出：磁盘路径字符串；仅用于调试或与外部工具交互，勿直接改该文件，应改用 files.write()/editor 相关函数
- `files.exists(name: str) -> bool` — 判断书内文件是否存在（book.exists 的别名，支持大小写不敏感模糊匹配） | 入：name=书内文件名 | 出：存在返回 True（文件不存在不抛异常）
- `files.copy(name: str, new_name: str, overwrite: bool = False) -> str` ⚠ — 复制书内文件为新文件，新文件沿用源文件 MIME 类型（不按扩展名重新猜测） | 入：name=源文件书内名；new_name=新文件书内名；overwrite=新文件已存在时是否覆盖，默认 False；只复制内容，不复制 OPF 中的引用关系（链接需自行改）；改后需 book.save() | 出：新文件的书内文件名

## 编辑器操作（`editor`，30）

- `editor.open(name: str) -> str` — 在编辑器标签页中打开书内文件并切换过去（已打开则仅切换） | 入：name=书内文件名；仅文本类文件（HTML/CSS/OPF 等）可用编辑器打开 | 出：实际打开的文件名
- `editor.close(name: str = None) -> None` — 关闭指定文件的编辑器标签页（省略则关闭当前标签页；文件未打开时无操作） | 入：name=要关闭的文件名，省略=当前文件 | 出：—
- `editor.current() -> str | None` — 返回当前标签页正在编辑的书内文件名 | 入：— | 出：书内文件名；没有打开文件时返回 None
- `editor.list() -> list[str]` — 列出当前在编辑器标签页中打开的所有文件名（按字母排序） | 入：— | 出：文件名列表
- `editor.text(name: str = None) -> str` — 读取编辑器中的文本（包含尚未保存的修改） | 入：name=可选文件名，省略=当前编辑器；指定文件未打开会自动打开 | 出：编辑器中的完整文本
- `editor.set_text(text: str, name: str = None) -> str` ⚠ — 用给定文本整体替换编辑器内容（可撤销） | 入：text=新文本；name=可选文件名，省略=当前编辑器；内容仅在编辑器中生效、未写入容器，需 editor.commit() 或 book.save() 才写回书籍 | 出：实际修改后的字符数（文档返回值标注 int）
- `editor.insert(text: str, name: str = None) -> str` ⚠ — 在光标处插入文本（有选区时替换选区，只改动光标附近内容） | 入：text=要插入的文本；name=可选文件名，省略=当前编辑器；改后需 book.save() | 出：插入的字符数说明
- `editor.goto_line_col(line: int, col: int = None, name: str = None) -> str` — 把光标移到指定行（可指定列）并滚动到可见位置 | 入：line=目标行号（从 1 开始）；col=可选目标列号（从 0 开始）；name=可选文件名，省略=当前编辑器 | 出：提示信息
- `editor.goto_offset(offset: int, name: str = None) -> str` — 把光标移到指定字符偏移并滚动到可见位置 | 入：offset=字符偏移（从 0 开始）；name=可选文件名，省略=当前编辑器 | 出：提示信息
- `editor.cursor_line_col(name: str = None, use_columnNumber: bool = False) -> dict` — 返回当前光标所在的行号与列号 | 入：name=可选文件名，省略=当前编辑器；use_columnNumber=默认 False 取 positionInBlock（段内偏移），True 取 columnNumber（行内偏移） | 出：dict {"line": 行号(从 1 开始), "col": 列号(从 0 开始)}
- `editor.cursor_position(name: str = None) -> int` — 返回当前光标偏移量（QTextCursor.position()） | 入：name=可选文件名，省略=当前编辑器 | 出：int 数值 offset
- `editor.selection(name: str = None) -> str` — 返回编辑器当前选中的文本 | 入：name=可选文件名，省略=当前编辑器 | 出：选中的文本；没有选中时返回空字符串
- `editor.select_all(name: str = None) -> None` — 选中编辑器中的全部文本 | 入：name=可选文件名，省略=当前编辑器 | 出：—
- `editor.select_area_offset(start: int, end: int, name: str = None) -> str` — 按字符绝对偏移选中从 start 到 end 的文本 | 入：start=选区起点（字符偏移，0 起）；end=选区终点（不含）；name=可选文件名，省略则操作当前编辑器 | 出：实际选中的文本
- `editor.select_cursor_offset(offset: int, name: str = None) -> str` — 按相对指针偏移选中从光标当前位置到 offset 的文本 | 入：offset=选区偏移量（正数向右）；name=可选文件名，省略则操作当前编辑器 | 出：实际选中的文本
- `editor.wrap(prefix: str, suffix: str, name: str = None) -> str` ⚠ — 用前缀和后缀包裹选中文本，无选区则在光标处插入 prefix+suffix 并把光标放中间 | 入：prefix=前缀；suffix=后缀；name=可选文件名，省略则操作当前编辑器；改后需 commit/save | 出：处理后的文本说明
- `editor.find(text: str, regex: bool = False, name: str = None) -> bool` — 从当前光标向后查找并选中第一个匹配（自动回绕） | 入：text=查找文本或正则；regex=True 时按正则解释；name=可选文件名，省略则操作当前编辑器 | 出：找到返回 True，否则 False
- `editor.undo() -> None` — 撤销当前活动编辑器最近一次输入（非书籍级撤销） | 入：— | 出：—
- `editor.redo() -> None` — 重做当前活动编辑器最近一次被撤销的输入 | 入：— | 出：—
- `editor.cut() -> None` — 剪切当前选中文本到系统剪贴板 | 入：— | 出：—
- `editor.copy() -> None` — 复制当前选中文本到系统剪贴板 | 入：— | 出：—
- `editor.paste() -> None` — 把剪贴板内容粘贴到编辑器光标处 | 入：— | 出：—
- `editor.format(kind: str, name: str = None) -> str` ⚠ — 在 HTML 编辑器中给选中文本应用富文本格式（仅 HTML 编辑器有效） | 入：kind=格式名（bold/italic/underline/strikethrough/superscript/subscript/justify-left|center|right|fill，color/background-color 会弹取色框不宜脚本用）；name=可选文件名，省略则操作当前编辑器；改后需 commit/save | 出：提示信息
- `editor.insert_tag(tag: str, name: str = None) -> str` ⚠ — 在光标处按当前语法插入指定 HTML 标签并把光标放到标签中间 | 入：tag=标签名（如 "p"）；name=可选文件名，省略则操作当前编辑器；改后需 commit/save | 出：提示信息
- `editor.smart_comment(name: str = None) -> None` — 对选中内容或当前行切换注释状态（HTML/CSS 用对应注释语法） | 入：name=可选文件名，省略则操作当前编辑器 | 出：—
- `editor.sort_css(name: str = None) -> None` — 在 CSS 编辑器中按选择器重排样式规则（非 CSS 编辑器抛 IdeError） | 入：name=可选文件名，省略则操作当前编辑器 | 出：—
- `editor.change_case(action: str, name: str = None) -> str` ⚠ — 转换选中文本大小写 | 入：action=lower/upper/capitalize/title/swap；name=可选文件名，省略则操作当前编辑器；改后需 commit/save | 出：提示信息
- `editor.modified(name: str = None) -> bool` — 判断编辑器内容是否与容器不一致或有未提交修改 | 入：name=可选文件名，省略则取当前编辑器 | 出：已修改返回 True
- `editor.commit(name: str = None) -> str` ⚠ — 把编辑器未提交的修改写回书籍容器（不落盘，之后 files.read() 可读到） | 入：name=可选文件名，省略则提交当前编辑器；需再 book.save() 才能保存到磁盘 | 出：提示信息
- `editor.focus(name: str = None) -> None` — 把键盘焦点交给当前（或指定）编辑器 | 入：name=可选文件名，省略则聚焦当前编辑器 | 出：—

## 界面控件（`ui`，15）

- `ui.find(selector: str) -> dict | None` — 按选择器查找首个匹配控件并返回其信息；选择器语法：action:<sid>/action:<文本> 动作、#objectName 精确、.QPushButton 类名（含子类）、QLineEdit[placeholder=搜索] 类名+属性、text:<显示文本>、kind:button（button/input/check/list/menu/action/other）；找不到返回 None | 入：selector=选择器字符串 | 出：控件信息 dict（class/objectName/text/tooltip/selector/geometry 等），找不到返回 None
- `ui.find_all(selector: str) -> list[dict]` — 用同 ui.find 的选择器语法返回所有匹配控件，适合批量检查同类控件 | 入：selector=选择器字符串 | 出：控件信息 dict 列表，可能为空
- `ui.click(selector: str) -> str` — 定位按钮并点击，匹配到 QAction 则触发该动作；控件被禁用或不具备点击条件时抛 IdeError 并提示当前状态 | 入：selector=目标控件或动作选择器 | 出：操作结果说明 str
- `ui.set_text(selector: str, text: str) -> str` — 直接调用 setText/setPlainText 写入输入控件，不受焦点影响；QComboBox 优先按文本选择已有条目；找不到控件、被禁用或非文本输入控件时抛 IdeError | 入：selector=输入控件选择器；text=要写入的文本 | 出：操作结果说明 str
- `ui.type_text(selector: str, text: str) -> str` — 先让控件获得焦点，再用 QTest.keyClicks 逐字模拟键盘输入以触发输入框信号（如实时搜索）；找不到控件或控件不可用时抛 IdeError | 入：selector=输入控件选择器；text=要键入的文本 | 出：操作结果说明 str
- `ui.send_key(selector: str | None, keys: str) -> str` — 先聚焦目标再发送一次按键/快捷键；selector 为 None 时发往主窗口（适合全局快捷键）；按键写法同 Qt（"Ctrl+S"、"F5"、"Return"、"Tab"、"Escape"、"Up"、"Down"、"Ctrl+Shift+F7"）；按键序列无法识别时抛 IdeError | 入：selector=目标控件选择器或 None（主窗口）；keys=按键序列 | 出：操作结果说明 str
- `ui.set_checked(selector: str, checked: bool) -> str` — 设置 QCheckBox/QRadioButton/可勾选按钮的勾选状态；控件不存在或不可勾选时抛 IdeError | 入：selector=可勾选控件选择器；checked=True 勾选 / False 取消勾选 | 出：操作结果说明 str
- `ui.focus(selector: str) -> str` — 定位控件并让它获得键盘焦点；找不到控件或控件不可用时抛 IdeError | 入：selector=目标控件选择器 | 出：操作结果说明 str
- `ui.trigger(sid: str) -> str` — 按 sid 或显示文本触发 QAction（等同点击）；与 ui.click 不同，只接受 QAction，不匹配普通控件；动作不存在或被禁用时抛 IdeError | 入：sid=动作 sid（如 "save-book"）或显示文本（如 "保存"） | 出：操作结果说明 str
- `ui.buttons(visible_only: bool = True) -> list[dict]` — 列出界面上所有按钮（QPushButton/QToolButton 等）及其文本与选择器，返回的 selector 可直接传给 ui.click；未找到主窗口时抛 IdeError | 入：visible_only=是否只列可见按钮，默认 True | 出：dict 列表（selector/text/objectName/class/enabled/tooltip）
- `ui.inputs(visible_only: bool = True) -> list[dict]` — 遍历控件树列出所有可编辑输入控件（QLineEdit/QTextEdit/QPlainTextEdit/QComboBox 等）及其选择器；未找到主窗口时抛 IdeError | 入：visible_only=是否只列可见输入控件，默认 True | 出：dict 列表（selector/class/objectName/value/placeholder/enabled）
- `ui.actions(keyword: str = None) -> list[dict]` — 列出所有 QAction 动作及其 sid 与文本，便于用 ui.trigger 或 ui.click("action:<sid>") 触发；未找到主窗口时抛 IdeError | 入：keyword=可选关键词过滤（匹配 sid 或文本） | 出：dict 列表（sid/text/enabled/selector）
- `ui.status(message: str, timeout: float = 5) -> None` — 在主窗口底部状态栏显示一条提示消息；未找到主窗口时抛 IdeError | 入：message=消息文本；timeout=显示秒数，默认 5 | 出：—
- `ui.dialogs() -> list[dict]` — 列出当前所有可见顶层窗口（消息框、设置对话框等）以确认对话框是否弹出或取标题；阻塞式对话框会卡住脚本，需在弹出前用 ui.send_key/ui.click 安排处理 | 入：— | 出：dict 列表（class/title/selector/enabled/geometry）
- `ui.process_events() -> None` — 立即处理 Qt 事件队列，使刚触发的异步界面操作生效 | 入：— | 出：—

## 元素审查（`inspect`，9）

- `inspect.pick() -> dict | None` — 进入元素审查模式：鼠标悬停时高亮控件，左键选中（不触发原动作），Esc 或右键取消；会阻塞脚本直到选中或取消；未找到主窗口时抛 IdeError | 入：— | 出：控件描述 dict（含推荐选择器 "selector"、候选选择器列表、类名、文本等），用户取消返回 None
- `inspect.click(selector: str) -> str` — 点击选择器定位的按钮，匹配到 QAction 则触发该动作（同 ui.click）；找不到控件或控件不可用时抛 IdeError | 入：selector=控件选择器（可由 inspect.pick 返回值获得） | 出：操作结果说明 str
- `inspect.trigger(selector: str) -> str` — 触发选择器定位到的 QAction；只接受能解析为 QAction 的选择器（如 action:save-book 或 action:保存），匹配到普通控件或条件不满足时抛 IdeError，需改用 inspect.click | 入：selector=指向 QAction 的选择器 | 出：操作结果说明 str
- `inspect.set_text(selector: str, text: str) -> str` — 直接调用 setText/setPlainText 写入输入控件（QComboBox 按条目选择），不依赖焦点、比 type_text 快；找不到控件或控件不可用时抛 IdeError | 入：selector=输入控件选择器；text=要写入的文本 | 出：操作结果说明 str
- `inspect.type_text(selector: str, text: str) -> str` — 用 simulate_key_clicks 逐字合成键盘事件，触发 textChanged 等信号，适合实时搜索场景；找不到控件或控件不可用时抛 IdeError | 入：selector=输入控件选择器；text=要键入的文本 | 出：操作结果说明 str
- `inspect.send_key(selector: str | None, keys: str) -> str` — 向指定控件或主窗口发送一次按键/快捷键，按键写法同 Qt（"Ctrl+S"、"F5"、"Return"、"Tab"、"Escape"、"Up"、"Down"）；未找到主窗口时抛 IdeError | 入：selector=目标控件选择器或 None（主窗口）；keys=按键序列 | 出：操作结果说明 str
- `inspect.set_checked(selector: str, checked: bool) -> str` — 设置 QCheckBox/QRadioButton/可勾选按钮的勾选状态；选择器无匹配或控件不可用时抛 IdeError | 入：selector=可勾选控件选择器；checked=True 勾选 / False 取消勾选 | 出：操作结果说明 str
- `inspect.focus(selector: str) -> str` — 让选择器定位到的控件获得键盘焦点（等价于 ui.focus）；找不到控件或控件不可用时抛 IdeError | 入：selector=目标控件选择器 | 出：操作结果说明 str
- `inspect.describe(selector: str) -> dict | None` — 返回选择器定位到的控件完整信息（不做任何操作）；类似 ui.find 但描述更完整 | 入：selector=控件选择器 | 出：控件描述 dict（class/objectName/text/value/geometry/path/selectors 等），找不到返回 None

## 预览面板（`preview`，6）

- `preview.refresh() -> str` — 立即刷新右侧预览面板 | 入：— | 出：提示信息
- `preview.show(name: str = None) -> str` — 让预览面板显示指定书内文件（省略则显示当前编辑文件） | 入：name=要预览的书内文件名，省略取当前编辑文件 | 出：实际预览的文件名
- `preview.anchor(anchor: str) -> None` — 预览面板滚动到指定锚点（HTML 元素 id） | 入：anchor=锚点名（元素 id） | 出：—
- `preview.find(text: str) -> None` — 在预览面板查找文本并高亮第一个匹配 | 入：text=要查找的文本 | 出：—
- `preview.auto_reload(enabled: bool = True) -> str` — 开关自动刷新预览 | 入：enabled=True 开启，False 关闭 | 出：当前开关状态说明
- `preview.split_mode(enabled: bool = True) -> str` — 开关预览分屏模式 | 入：enabled=True 开启，False 关闭 | 出：当前状态说明

## 目录（`toc`，16）

- `toc.read() -> list[dict]` — 读取当前书籍目录（NCX/NAV）并返回树状结构 | 入：— | 出：一级目录项列表，每项含 title/dest/frag/children，无目录返回空列表
- `toc.flat() -> list[dict]` — 把目录树展开为按阅读顺序的扁平列表 | 入：— | 出：列表，每项含 level（从0起）/title/dest/frag
- `toc.text() -> str` — 把当前目录转为带制表符缩进的多行文本 | 入：— | 出：多行文本，每行形如 "\tTOC: 标题 --> 目标文件"，无目录返回空字符串
- `toc.get(path: str | list[int]) -> dict` — 按路径读取单个目录项（含其子项） | 入：path=目录项路径，从0起索引列表如 [0, 1] 表示第1个一级项的第2个子项，也支持 "0.1"，负索引同 Python 语义 | 出：字典，含 path/level(0为一级)/title/dest/frag/children（子项结构相同且带各自 path）
- `toc.find(query: str = None, title: str = None, dest: str = None, frag: str = None, level: int = None, exact: bool = False) -> list[dict]` — 按标题、目标文件或锚点搜索目录项 | 入：query=同时匹配标题与目标文件；title=按标题；dest=按目标文件名；frag=按锚点（可带可不带 "#"）；level=限定层级（0 表示一级）；exact=True 完全相等，默认不区分大小写包含匹配；各条件为"并且"，全部省略返回所有目录项 | 出：匹配项列表（按阅读顺序），每项含 path/level/title/dest/frag，path 可直接传给 toc.get/set/delete/move 等
- `toc.add(title: str, dest: str = "", frag: str = "", parent: str | list[int] = None, index: int = None) -> list[int]` ⚠ — 添加目录项并返回新项路径，修改直接写回书籍（需 book.save() 存盘） | 入：title=标题；dest=目标文件书内规范名或相对 OPF 的 href，可带 "#锚点"（会自动拆分），非空时校验文件存在，留空表示无链接分组标题；frag=锚点（带不带 "#" 均可）；parent=父项路径，None 或空列表表示一级目录；index=同级插入位置（0 起，负索引从末尾数），省略追加到末尾 | 出：新目录项的路径（索引列表）
- `toc.delete(path: str | list[int], keep_children: bool = False) -> dict` ⚠ — 删除目录项，修改直接写回书籍（需 book.save() 存盘） | 入：path=要删除的目录项路径；keep_children=True 保留子项并提升到原位置，默认连同子项一起删除 | 出：被删除目录项的快照字典（含 path/title/dest/frag/children）
- `toc.move_up(path: str | list[int], steps: int = 1) -> list[int]` ⚠ — 在同级中向上移动目录项，修改直接写回书籍（需 book.save() 存盘） | 入：path=要移动的目录项路径；steps=上移步数，默认 1；已到最前则保持不变，不改变层级（跨层级用 toc.move()） | 出：移动后的新路径
- `toc.move_down(path: str | list[int], steps: int = 1) -> list[int]` ⚠ — 在同级中向下移动目录项，修改直接写回书籍（需 book.save() 存盘） | 入：path=要移动的目录项路径；steps=下移步数，默认 1；已到最后则保持不变，不改变层级（跨层级用 toc.move()） | 出：移动后的新路径
- `toc.move(path: str | list[int], parent: str | list[int] = None, index: int = None) -> list[int]` ⚠ — 把目录项移到指定父项下的指定位置（可跨层级、跨分支），修改直接写回书籍（需 book.save() 存盘） | 入：path=要移动的目录项路径；parent=目标父项路径，None 或空列表表示一级目录/根；index=在目标父项 children 中的最终位置（0 起，负索引从末尾数），省略放到最后；不能移到自身或其子项之下 | 出：移动后的新路径
- `toc.indent(path: str | list[int]) -> list[int]` ⚠ — 把目录项降一级，成为前一个同级项的最后一个子项，修改直接写回书籍（需 book.save() 存盘） | 入：path=要降级的目录项路径；已是同级第一项时抛 IdeError | 出：降级后的新路径
- `toc.outdent(path: str | list[int]) -> list[int]` ⚠ — 把目录项提升一级，成为父项的兄弟并紧跟父项之后，修改直接写回书籍（需 book.save() 存盘） | 入：path=要升级的目录项路径；自身子项保持不动；已是一级目录时抛 IdeError | 出：升级后的新路径
- `toc.set(path: str | list[int], title: str = None, dest: str = None, frag: str = None) -> dict` ⚠ — 修改目录项标题、目标文件或锚点，修改直接写回书籍（需 book.save() 存盘） | 入：path=要修改的目录项路径；title=新标题（None 不改，空串清空）；dest=新目标文件（书内规范名或 href，可带 "#锚点"，None 不改，空串清除指向并清除锚点，非空校验文件存在）；frag=新锚点（None 不改，空串清除）；仅修改非 None 参数，dest 带 "#" 且未传 frag 自动取 "#" 后为新锚点，dest 不带 "#" 且未传 frag 保留原锚点 | 出：修改后的目录项字典（结构同 toc.get）
- `toc.load() -> TocEditor` — 把当前目录读入内存编辑对象，便于连续多步修改而不立即写回；修改仅作用于内存目录树，需调用 toc.save(editor) 或 editor.save() 一次性写回（editor 方法与同名顶层函数一致，raw 属性可取 calibre 原生 TOC 对象） | 入：— | 出：TocEditor 目录编辑对象
- `toc.save(editor: TocEditor) -> str` ⚠ — 把 toc.load() 返回的目录编辑对象写回当前书籍并刷新界面，自动创建存档点，书籍标记为未保存（存盘需再调 book.save()） | 入：editor=toc.load() 返回的目录编辑对象（非该对象抛 IdeError） | 出：提示信息
- `toc.insert_inline() -> str` ⚠ — 根据当前目录生成 HTML 内嵌目录页并加入书籍，修改直接写回书籍（需 book.save() 存盘） | 入：— | 出：提示信息

## 书籍检查（`check`，3）

- `check.run() -> list[dict]` — 运行全部检查项并返回问题列表（不弹出检查面板、不自动修复） | 入：— | 出：问题列表，每项含 type/level/message/file/line/col/fixable，按严重程度排序
- `check.fix(problems: list[dict] = None) -> dict` ⚠ — 自动修复检查结果中可自动修复的问题并标记书籍未保存 | 入：problems=check.run() 的问题列表，省略则自动重新检查 | 出：{"changed": 是否修改, "remaining": 修复后仍存在的问题数}
- `check.show() -> str` — 打开「检查书籍」面板并运行检查（等同点击按钮） | 入：— | 出：str 提示信息；不返回检查结果，需结果用 check.run()

## 书籍优化（`polish`，11）

- `polish.remove_unused_css(remove_unused_classes: bool = False, merge_identical_selectors: bool = False) -> dict` ⚠ — 删除全书没有被使用的 CSS 规则 | 入：remove_unused_classes=是否同时删除未使用的 class 属性；merge_identical_selectors=是否合并相同选择器的规则 | 出：报告字典 {"changed", "title", "report"}，report 为中文报告行列表
- `polish.smarten_punctuation() -> dict` ⚠ — 把直引号/直撇号/连字符替换为排版用弯引号与破折号 | 入：— | 出：报告字典（changed / report）
- `polish.embed_fonts() -> dict` ⚠ — 把 CSS 引用的字体嵌入书籍 | 入：— | 出：报告字典（changed / report）
- `polish.subset_fonts() -> dict` ⚠ — 对已嵌入字体做子集化（仅保留实际用到的字形），可能需数秒 | 入：— | 出：报告字典（changed / report）
- `polish.remove_soft_hyphens() -> dict` ⚠ — 删除正文中所有软连字符（U+00AD） | 入：— | 出：报告字典（changed / report）
- `polish.add_soft_hyphens() -> dict` ⚠ — 为长单词添加软连字符（U+00AD）以便阅读器断词 | 入：— | 出：报告字典（changed / report）
- `polish.upgrade_book() -> dict` ⚠ — 把 EPUB2 升级为 EPUB3 结构（生成 NAV、更新 OPF 等） | 入：— | 出：报告字典（changed / report）
- `polish.compress_images() -> dict` ⚠ — 对书内所有图片做无损压缩 | 入：— | 出：报告字典（changed / report）
- `polish.add_jacket() -> dict` ⚠ — 在书首插入/替换基于元数据的「书籍简介」页面 | 入：— | 出：报告字典（changed / report）
- `polish.remove_jacket() -> dict` ⚠ — 删除书籍简介页（若存在，无则不改书籍） | 入：— | 出：报告字典（changed / report）
- `polish.help() -> list[dict]` — 返回 polish 分组各动作的一句话说明（不依赖书籍状态） | 入：— | 出：列表，每项 {"name", "title", "summary"}

## 文本与 HTML 工具（`text`，11）

- `text.count(s: str) -> dict` — 统计文本总字符数、中文字数、非空白字符数与行数（与书籍无关） | 入：s=要统计的文本 | 出：字典 {chars, non_space, cjk, lines, chinese_chars（cjk 别名）}
- `text.count_cjk(s: str) -> int` — 统计文本中汉字个数（\u4e00-\u9fff 与扩展 A 区 \u3400-\u4dbf） | 入：s=要统计的文本 | 出：int 汉字个数
- `text.escape(s: str, quote: bool = True) -> str` — 把 & < > 等字符转义为 HTML 实体（html.escape） | 入：s=要转义的文本；quote=是否同时转义双/单引号 | 出：str 转义后文本
- `text.unescape(s: str) -> str` — 把 HTML 实体（命名、十进制、十六进制）还原为普通字符 | 入：s=含 HTML 实体的文本 | 出：str 反转义后文本
- `text.strip_tags(s: str, keep_whitespace: bool = False) -> str` — 先移除 script/style 块再删除所有 HTML 标签，默认压缩空白 | 入：s=含 HTML 的文本；keep_whitespace=是否保留原有空白 | 出：str 纯文本
- `text.strip_scripts(s: str) -> str` — 不区分大小写地删除 <script>/<style> 块及其内容 | 入：s=HTML 文本 | 出：str 删除后的文本（其余原样）
- `text.replace(s: str, old: str, new: str, regex: bool = False, count: int = 0) -> str` — 在文本中把 old 全部替换为 new | 入：s=原始文本；old=查找内容（regex=True 时按正则）；new=替换内容；regex=是否按正则处理；count=最多替换次数，0 表示全部 | 出：str 替换后文本
- `text.find_all(s: str, pattern: str, regex: bool = False, ignore_case: bool = True) -> list[dict]` — 查找文本中某模式的所有匹配位置 | 入：s=原始文本；pattern=查找内容（regex=True 时按正则）；regex=是否按正则解析；ignore_case=是否忽略大小写 | 出：列表，每项 {"text", "start", "end"}
- `text.lines(s: str, keyword: str = None, start: int = None, end: int = None, as_string: bool = True) -> list[str] | str` — 按关键词（包含匹配、忽略大小写）和/或行号范围筛选文本行，两者可同时使用 | 入：s=原始文本；keyword=关键词过滤；start=起始行号（从 1 起）；end=结束行号（含，None 到末尾）；as_string=True 返回字符串，False 返回列表 | 出：过滤后的字符串或行列表
- `text.normalize_space(s: str) -> str` — 把连续空白压缩为单个空格并去除首尾空白 | 入：s=原始文本 | 出：str 压缩后文本
- `text.extract_cjk(s: str) -> str` — 提取文本中所有汉字，去除标点、数字、英文与空白 | 入：s=原始文本 | 出：str 只含汉字的字符串

## HTML 树操作（`html`，44）

- `html.load(text: str | bytes) -> Document` — 用标准库 html.parser 把 HTML/XHTML 文本（可为片段）解析为可编辑的 Document 树对象；保留 XML 声明/DOCTYPE/注释/CDATA/处理指令及原始大小写，script/style 内部文本原样保存，未闭合标签解析结束时自动闭合；解析失败抛 IdeError | 入：text=HTML/XHTML 文本或片段 | 出：Document 文档根节点树对象（可传给 html.save 等）
- `html.save(tree: Node) -> str` — 把 Document、Element 或其他节点按文档顺序序列化为 HTML 字符串：文本与属性值转义，script/style 原样输出，空元素（br/img 等）输出短标签，自闭合元素输出 `<tag ... />`；传入非节点对象抛 IdeError | 入：tree=要序列化的 Document/Element/Text 等节点对象 | 出：HTML 字符串
- `html.treedata_info() -> str` — 返回 HTML 树对象结构说明文本（节点类型、公共属性、各节点属性与方法、AttrMap、遍历与搜索、增删改与序列化约定及快速示例），不依赖树对象也无需打开书籍 | 入：— | 出：多行中文结构说明纯字符串
- `html.create(tag: str, attrs: dict = None, text: str = None) -> Element` — 创建尚未挂载的新 Element 节点（parent 为 None），可指定标签、属性与纯文本；attrs 中值为 None 表示无值布尔属性，text 会被转义、不传则不加文本；标签为空抛 IdeError | 入：tag=标签名；attrs=属性名->值字典；text=元素纯文本内容 | 出：新建的 Element 节点（需自行 append/prepend/insert 入树）
- `html.text_node(text: str, raw: bool = False) -> Text` — 创建尚未挂载的 Text 文本节点，可 append 到元素中；raw=True 时序列化不转义（用于 script/style 内容） | 入：text=文本内容；raw=是否原样不转义输出（默认 False） | 出：新建的 Text 节点
- `html.comment(text: str) -> Comment` — 创建一个尚未挂载的 HTML 注释节点 | 入：text=注释内容（不含 <!-- --> 分隔符） | 出：新建的 Comment 节点，可用 append 加入树
- `html.fragment(text: str) -> list[Node]` — 将 HTML 片段解析为顶层节点列表（不包裹容器） | 入：text=HTML 片段文本 | 出：顶层节点列表，各节点 parent 为 None，可 extend 或 html.append 加入树
- `html.walk(node: Node, tag: str = None) -> list[Node]` — 深度优先前序遍历树中全部节点（含传入节点自身） | 入：node=起始节点；tag=可选，只返回该标签的元素（等价 html.elements） | 出：文档顺序的节点列表（含 Document/Element/Text/Comment 等全部类型）
- `html.elements(node: Node, tag: str = None) -> list[Element]` — 按文档顺序返回树中所有元素 | 入：node=起始节点；tag=可选，只返回该标签的元素 | 出：元素节点列表（含 node 自身若为 Element）
- `html.children(node: Node, tag: str = None) -> list[Node]` — 返回节点的直接子节点列表（不递归） | 入：node=父节点；tag=可选，只保留该标签的元素节点 | 出：直接子节点列表
- `html.parent(node: Node) -> Node | None` — 返回节点的父节点 | 入：node=节点对象 | 出：父节点；Document 根节点或未挂载节点返回 None
- `html.ancestors(node: Node) -> list[Node]` — 返回节点的所有祖先节点列表 | 入：node=节点对象 | 出：祖先节点列表（第一项为直接父节点，最后一项通常为 Document）
- `html.siblings(node: Node, elements_only: bool = False) -> list[Node]` — 返回同一父节点下的兄弟节点列表（不含自身） | 入：node=节点对象；elements_only=为 True 时只返回元素兄弟（默认 False，返回所有类型） | 出：兄弟节点列表
- `html.find(tree: Node, selector: str = None, tag: str = None, cls: str = None, id: str = None, attrs: dict = None, text: str = None, regex: bool = False) -> Element | None` — 在后代元素中搜索第一个匹配条件的元素 | 入：tree=起始树节点（Document 或 Element，搜索其后代，不含自身）；selector=CSS 选择器子集（可选）；tag=标签名过滤（不区分大小写）；cls=class 过滤（空格分隔表示同时具有多个类）；id=id 精确过滤；attrs=属性字典过滤（值 None 表示该属性存在即可）；text=文本包含匹配；regex=text 是否按正则匹配（默认 False）；各条件之间是「并且」关系，均可省略（此时返回第一个后代元素） | 出：第一个匹配的 Element，找不到返回 None
- `html.find_all(tree: Node, selector: str = None, tag: str = None, cls: str = None, id: str = None, attrs: dict = None, text: str = None, regex: bool = False, limit: int = None) -> list[Element]` — 在后代元素中搜索所有匹配条件的元素，按文档顺序返回列表 | 入：tree=起始树节点（Document 或 Element）；selector=CSS 选择器；tag=按标签名过滤；cls=按 class 过滤；id=按 id 过滤；attrs=按属性过滤；text=按元素文本包含匹配；regex=text 是否按正则匹配（默认 False）；limit=最多返回个数 | 出：匹配的元素列表（按文档顺序）；搜索范围为 tree 的后代，不含 tree 自身
- `html.select(tree: Node, selector: str) -> list[Element]` — 用 CSS 选择器（子集）查询后代元素 | 入：tree=起始树节点（Document 或 Element）；selector=CSS 选择器（支持 tag/*、#id、.class、[attr=v] 及 ~= ^= $= *= |=、空格/>/+ /~、逗号并集、:first-child 等伪类与 :not） | 出：按文档顺序排列的匹配元素列表，不含传入节点自身
- `html.select_one(tree: Node, selector: str) -> Element | None` — 用 CSS 选择器（子集）查询第一个匹配的后代元素 | 入：tree=起始树节点（Document 或 Element）；selector=CSS 选择器（语法同 html.select） | 出：按文档顺序第一个匹配的 Element，找不到返回 None
- `html.xpath(tree: Node, expr: str) -> list[Node] | list[str]` — 用 XPath 子集表达式查询节点，返回节点列表或属性值列表 | 入：tree=起始树节点（Document 或 Element）；expr=XPath 表达式（仅支持子集：/ 绝对路径、// 任意深度、[@attr] 存在/比较、//@href 提属性值、位置谓词 [1]/[last()]/position()、text()/comment()/node()/*、contains()/starts-with()/not()、并集 \|、相对路径 ./p；不带 / 从 tree 开始，带 / 从文档根开始） | 出：按文档顺序的匹配节点列表；属性提取（如 //@href）返回属性值字符串列表
- `html.get(node: Element, name: str, default: str = None) -> str | None` — 读取元素的某个属性值，属性名不区分大小写 | 入：node=元素节点；name=属性名（不区分大小写）；default=属性不存在时返回的默认值（默认 None） | 出：属性值或 default；无值布尔属性（如 disabled）返回 None，判断属性是否存在请用 html.has_attr
- `html.set(node: Element, name: str, value: str = None) -> Element` — 设置元素的属性值（不存在则新建，存在则覆盖）并返回该元素 | 入：node=元素节点；name=属性名（不区分大小写写入，已有同名属性会更新并保留其原大小写）；value=属性值，None 表示无值的布尔属性（序列化为只有属性名，如 disabled） | 出：该元素节点（可链式调用）
- `html.has_attr(node: Element, name: str) -> bool` — 判断元素是否拥有某个属性，属性名不区分大小写 | 入：node=元素节点；name=属性名 | 出：是否存在该属性（布尔属性如 disabled 也返回 True，不同于 html.get(node, name) is not None）
- `html.remove_attr(node: Element, name: str | list[str]) -> str | None | list` — 删除元素的某个属性并返回被删除的旧值，属性名不区分大小写 | 入：node=元素节点；name=要删除的属性名（可传列表一次删多个） | 出：单个属性返回旧值（不存在返回 None）；传列表返回旧值列表
- `html.attrs(node: Element) -> dict` — 以字典形式返回元素全部属性（直接改字典会同步到元素，查询不区分大小写、保留原始大小写；node 非元素抛 IdeError） | 入：node=元素节点 | 出：属性字典（值为 None 表示布尔属性）
- `html.classes(node: Element) -> list[str]` — 把元素 class 属性按空白拆分为列表返回（无 class 属性返回空列表；node 非元素抛 IdeError） | 入：node=元素节点 | 出：class 名称列表
- `html.add_class(node: Element, cls: str) -> Element` — 给元素添加一个或多个 class（空格分隔，已存在不重复，无 class 属性自动创建；node 非元素抛 IdeError） | 入：node=元素节点；cls=要添加的 class 名称（可空格分隔多个） | 出：该元素节点
- `html.remove_class(node: Element, cls: str) -> Element` — 从元素移除一个或多个 class（空格分隔，移空后一并删除 class 属性；node 非元素抛 IdeError） | 入：node=元素节点；cls=要移除的 class 名称（可空格分隔多个） | 出：该元素节点
- `html.text(node: Node, separator: str = "", strip: bool = False, skip_scripts: bool = True) -> str` — 递归读取节点下所有文本拼接成字符串（默认跳过 script/style；node 非节点抛 IdeError） | 入：node=节点对象（Document/Element/Text 等）；separator=文本片段连接符，默认空字符串；strip=是否去首尾空白，默认 False；skip_scripts=是否跳过 script/style 及其文本，默认 True | 出：拼接后的文本
- `html.set_text(node: Node, text: str) -> Node` — 用纯文本替换节点的全部子节点（文本会被转义），返回该节点 | 入：node=节点对象（Document 或 Element）；text=要设置的纯文本内容（空字符串或 None 仅清空子节点；需写入 HTML 标记请用 html.set_html） | 出：该节点本身 Node
- `html.set_html(node: Node, html_text: str) -> Node` — 解析 HTML 片段并用其结果替换节点的全部子节点，返回该节点 | 入：node=节点对象（Document 或 Element）；html_text=要写入内部的新 HTML 片段（空字符串会清空子节点） | 出：该节点本身 Node
- `html.append_html(node: Node, html_text: str) -> list[Node]` — 解析 HTML 片段并追加到节点的子节点末尾（不清空原有子节点），返回追加的节点列表 | 入：node=节点对象（Document 或 Element）；html_text=要追加的 HTML 片段 | 出：追加的节点列表 list[Node]
- `html.prepend_html(node: Node, html_text: str) -> list[Node]` — 解析 HTML 片段并插入到节点的子节点开头（原有子节点保持在后），返回插入的节点列表 | 入：node=节点对象（Document 或 Element）；html_text=要插入的 HTML 片段 | 出：插入的节点列表 list[Node]
- `html.inner_html(node: Node) -> str` — 返回节点内部（子节点）序列化后的 HTML 字符串 | 入：node=节点对象 | 出：内部 HTML 字符串 str（不含节点自身的开始/结束标签；含自身请用 html.save）
- `html.append(node: Node, child: Node | str | list) -> Node | list[Node]` — 把一个节点或 HTML 字符串追加到指定节点的子节点末尾，返回追加的节点 | 入：node=父节点（Document 或 Element）；child=要追加的子节点、HTML 片段字符串（会被解析成节点）或节点列表；节点若属于其他父节点会先被移除；纯文本不希望被解析为 HTML 时用 html.append_text | 出：追加后的节点（传入列表或含多个顶层节点时返回节点列表）
- `html.append_text(node: Node, text: str) -> Text` — 把一个纯文本字符串作为文本节点追加到指定节点末尾（不按 HTML 解析，特殊字符会被转义） | 入：node=父节点（Document 或 Element）；text=要追加的纯文本 | 出：新增的 Text 节点
- `html.prepend(node: Node, child: Node | str | list) -> Node | list[Node]` — 把节点、HTML 片段字符串或节点列表插入到指定节点子节点开头，原有子节点保持在后 | 入：node=父节点（Document 或 Element）；child=要插入的子节点/HTML 片段字符串/节点列表 | 出：插入后的节点（传入列表或含多个顶层节点时返回节点列表）
- `html.insert(node: Node, index: int, child: Node | str) -> Node | list[Node]` — 在指定节点的子节点索引位置插入节点或 HTML 片段字符串；index 规则同 Python 列表（0 开始、负索引从末尾数、超出范围插到末尾），且 index 计数包含文本/空白节点 | 入：node=父节点（Document 或 Element）；index=插入位置索引；child=要插入的子节点或 HTML 片段字符串 | 出：插入后的节点（HTML 片段含多个顶层节点时返回节点列表）
- `html.remove(node: Node, child: Node = None) -> Node` — 删除节点，两种用法：不传 child 时把 node 自身从父节点移除（含子孙），传 child 时只从 node 中移除该子节点 | 入：node=节点对象（或父节点）；child=要移除的子节点（可选，省略时移除 node 自身） | 出：被移除的节点（可再插入到其他地方）
- `html.replace(node: Node, new: Node | str | list) -> Node | list[Node]` — 用新节点、HTML 片段字符串或节点列表替换指定节点，原节点被移除、新节点占据其原位置 | 入：node=要被替换的节点；new=新的节点/HTML 片段字符串/节点列表 | 出：替换后的节点（新内容为多个节点时返回节点列表）
- `html.wrap(node: Node, tag: str, attrs: dict = None) -> Element` — 用新建元素包裹指定节点，使其成为新元素的子节点 | 入：node=要包裹的节点，tag=包裹元素的标签名，attrs=包裹元素的属性字典（可选） | 出：新建的包裹元素 Element；节点无父节点或标签为空时抛 IdeError
- `html.unwrap(node: Node) -> Node` — 移除指定元素自身，把其子节点提升到原位置 | 入：node=要展开的节点 | 出：被展开后的（已脱离树的）节点；节点无父节点时抛 IdeError
- `html.clear(node: Node) -> Node` — 移除节点的全部子节点，不删除节点自身也不删除属性 | 入：node=要清空的节点 | 出：该节点本身；node 不是节点对象时抛 IdeError
- `html.clone(node: Node) -> Node` — 深拷贝节点及其全部子节点，返回独立的新节点树（parent 为 None） | 入：node=要拷贝的节点 | 出：新的节点副本，与原节点互不影响；node 不是节点对象时抛 IdeError
- `html.to_dict(node: Node) -> dict` — 把节点树转换成嵌套的普通字典（便于查看、调试或存入变量） | 入：node=节点对象 | 出：嵌套字典（含 kind/tag/attrs/data/children），修改它不影响原树；node 不是节点对象时抛 IdeError
- `html.descendants(node: Node) -> list[Node]` — 返回节点的全部后代节点（按文档顺序，不含节点自身，包含元素/文本/注释等所有类型） | 入：node=起始节点 | 出：后代节点列表，只想要元素请用 html.elements；node 不是节点对象时抛 IdeError

## 全局辅助（`app`，7）

- `app.info() -> dict` — 返回当前运行环境信息（calibre 版本、配置目录、是否有书籍打开、当前文件等） | 入：— | 出：dict 环境信息字典（含 calibre_version、config_dir、book_open、book_title、current_file、python_version）
- `app.sleep(seconds: float) -> None` — 暂停脚本执行指定秒数，期间继续处理界面事件避免界面卡死 | 入：seconds=等待的秒数 | 出：—
- `app.log(message: str, level: str = "info") -> None` — 向 IDE 底部控制台「输出」区域输出一条日志 | 入：message=日志内容；level=级别（"info" 默认 / "warn" / "error"） | 出：—
- `app.version() -> str` — 返回 BookEdit IDE 插件的版本号 | 入：— | 出：str 版本号字符串（如 "1.0.0"）
- `app.open_ide() -> str` — 打开或激活 BookEdit IDE 窗口（可用于关闭后重新打开） | 入：— | 出：str 提示信息
- `app.samples() -> list[dict]` — 返回内置示例脚本列表的浅拷贝 | 入：— | 出：list[dict] 每项为 {"id": 标识, "title": 标题, "description": 说明, "code": 源码}
- `app.help(keyword: str = None) -> list[dict]` — 返回所有内置函数的分组清单（按名称/标题/摘要不区分大小写包含过滤） | 入：keyword=可选关键词 | 出：list[dict] 每项为 {"name": 全名, "title": 标题, "summary": 摘要}

## calibre 原生 API（`native`，10）

- `native.version() -> dict` — 返回 calibre、Python、Qt 绑定（PyQt5/PyQt6）版本信息；原生写法 `from calibre.constants import __version__`、`import sys`、`from PyQt6.QtCore import QT_VERSION_STR`（calibre 4.x 用 PyQt5） | 入：— | 出：dict 含 calibre、python、qt、qt_binding；不抛异常，取不到的字段返回空串或“未知”
- `native.boss() -> Boss` — 返回 bookedit 核心控制器 Boss 单例（含 save_book、edit_file_requested、add_savepoint、apply_container_update_to_gui 等方法）；原生写法 `from calibre.gui2.tweak_book.boss import get_boss` 后 `get_boss()` | 入：— | 出：Boss 单例对象；不在 bookedit 窗口中运行时抛 IdeError；直接调用原生方法改书后需自行刷新界面
- `native.gui() -> Main` — 返回 bookedit 主窗口 Main 对象（含 preview、file_list、central、action_save、actions 等属性）；原生写法 `from calibre.gui2.tweak_book.ui import Main`、`get_boss().gui` | 入：— | 出：Main 主窗口对象；不在 bookedit 窗口中运行时抛 IdeError
- `native.container() -> Container` — 返回当前书籍容器 Container（可直接访问文件、OPF、spine）；原生写法 `from calibre.gui2.tweak_book import current_container` 后 `current_container()` | 入：— | 出：Container 对象；未打开书籍时抛 IdeError；修改容器内容后需调用 `c.dirty(name)` 并刷新界面（`boss.apply_container_update_to_gui()`）
- `native.editors() -> dict[str, Editor]` — 返回 bookedit 的 editors 字典 {书内文件名: 编辑器控件}；原生写法 `from calibre.gui2.tweak_book import editors` | 入：— | 出：dict 文件名到编辑器控件的映射；不在 bookedit 中运行时返回空字典
- `native.action(sid: str) -> QAction` — 按动作 sid 返回 QAction 对象（可用 ui.actions() 查看全部 sid）；原生写法 `from calibre.gui2.tweak_book import actions` 后 `actions.get(sid)` / `actions[sid]` | 入：sid=动作的 sid（如 "save-book"、"check-book"、"edit-toc"） | 出：QAction 对象；找不到该 sid 时抛 IdeError
- `native.import_module(name: str) -> module | object` — 按完整模块路径或对象路径导入 calibre 内部模块或任意 Python 模块（原生写法如 `import calibre.ebooks.oeb.polish.pretty as pretty`、`from calibre.ebooks.oeb.polish.toc import get_toc`） | 入：name=模块路径、模块内对象路径或预置别名 | 出：module | object 导入得到的模块或对象；导入失败时抛 IdeError
- `native.call(path: str, *args, params: dict = None) -> Any` — 用“模块路径.函数名”或“对象路径.方法名”调用 calibre 原生函数/方法，boss./gui./container. 前缀自动绑定对应对象；按被调用函数所在模块自动导入（importlib） | 入：path=点分路径（如 "calibre.ebooks.oeb.polish.pretty.pretty_all" 或 "container.add_file"）；args=按顺序传入的位置参数；params=关键字参数字典（默认 None） | 出：Any 目标函数返回值；路径无法解析/不可调用/调用出错时抛 IdeError 或原异常；修改书籍后需自行刷新界面
- `native.describe(name: str) -> list[dict]` — 列出 calibre 模块或对象的公开成员（函数、类、常量）及调用签名，用于发现可用原生 API | 入：name=模块或对象路径 | 出：list[dict] 每项含 name / signature / summary；路径无法导入时抛 IdeError
- `native.metadata() -> Metadata` — 返回当前书籍的 calibre Metadata 对象（mi），可直接读写其属性；原生写法 `from calibre.gui2.tweak_book import current_container` 后 `current_container().mi` | 入：— | 出：Metadata 对象；未打开书籍时抛 IdeError；修改属性后需写回 OPF 并保存才生效，通常更推荐用 book.metadata()/book.set_title() 等封装函数

## 交互对话框（`dialog`，13）

- `dialog.text_input(title: str, prompt: str = None, default: str = "", placeholder: str = "", password: bool = False) -> str | None` — 弹出单行文本输入框并返回输入文本 | 入：title=对话框标题；prompt=提示文字（可选）；default=初始文本；placeholder=空输入时的灰色占位提示；password=True 时以圆点隐藏输入 | 出：用户输入的文本；确定时即使为空也返回 ""，取消或关闭窗口返回 None；无 Qt 应用时抛 IdeError
- `dialog.text_area(title: str, prompt: str = None, default: str = "", rows: int = 8) -> str | None` — 弹出多行文本输入框（QPlainTextEdit）并返回全部文本 | 入：title=对话框标题；prompt=提示文字（可选）；default=文本框初始内容；rows=约略显示行数（决定高度） | 出：文本框中的全部文本（可能为空字符串）；取消或关闭窗口返回 None；无 Qt 应用时抛 IdeError
- `dialog.number_input(title: str, prompt: str = None, default: float = 0, minimum: float = None, maximum: float = None, decimals: int = 0) -> int | float | None` — 弹出数字输入框（整数或小数）并返回输入数值 | 入：title=对话框标题；prompt=提示文字（可选）；default=初始数值；minimum/maximum=允许的最小/最大值（不传则用 Qt 默认范围）；decimals=小数位数，0 为整数框、>0 为小数框 | 出：decimals=0 返回 int，decimals>0 返回 float；取消时返回 None；无 Qt 应用时抛 IdeError
- `dialog.choose(title: str, items: list | tuple, prompt: str = None, multi: bool = False, default=None, allow_empty: bool = False) -> str | list | None` — 弹出列表窗口让用户单选或多选一项并返回所选；单选双击条目等同确定 | 入：title=窗口标题；items=候选项列表（可为任意值，返回时保留原值）；prompt=提示文字（可选）；multi=True 多选（Ctrl/Shift），False 单选；default=默认选中项（单选按值匹配，不传则选第一项）；allow_empty=多选时是否允许不选就确定 | 出：单选返回选中项、多选返回选中项列表（按列表顺序），保留原值；取消或关闭窗口返回 None；items 为空或传字符串而非列表、无 Qt 应用时抛 IdeError
- `dialog.checklist(title: str, items: list | tuple, prompt: str = None, checked: list = None) -> list | None` — 弹出带复选框的列表（含全选/取消全选按钮）并返回被勾选项列表 | 入：title=窗口标题；items=候选项列表（任意值，返回保留原值）；prompt=提示文字（可选）；checked=初始已勾选项（值或字符串形式列表） | 出：被勾选项的列表（按原顺序、保留原值，可为空列表）；取消时返回 None；items 为空或传字符串而非列表、无 Qt 应用时抛 IdeError
- `dialog.reorder(title: str, items: list | tuple, prompt: str = None) -> list | None` — 弹出可拖拽/按钮调整顺序的列表窗口并返回调整后的列表；items 少于 2 个时不弹窗直接返回原列表副本 | 入：title=窗口标题；items=要排序的元素列表（任意值，返回保留原值）；prompt=操作提示文字（可选，默认显示拖拽/按钮提示） | 出：按新顺序排列的元素列表；取消或关闭窗口返回 None；items 为字符串而非列表、无 Qt 应用时抛 IdeError
- `dialog.pick_files(title: str = "选择文件", filters: str = "所有文件 (*)", start_dir: str = None, multiple: bool = True, native: bool = False) -> list[str] | str | None` — 弹出文件选择器（可多选）并返回所选文件路径 | 入：title=窗口标题；filters=Qt 语法文件类型过滤器（多组用 ";;" 分隔）；start_dir=初始目录（可选）；multiple=False 时单选并返回单个路径字符串；native=True 用系统原生对话框（默认 Qt 自绘，更稳定） | 出：multiple=True 返回路径列表，multiple=False 返回单个路径字符串；取消时返回 None；无 Qt 应用时抛 IdeError
- `dialog.pick_file(title: str = "选择文件", filters: str = "所有文件 (*)", start_dir: str = None, native: bool = False) -> str | None` — 弹出文件选择器（只能选一个文件）并返回选中的路径 | 入：title=窗口标题；filters=Qt 语法文件类型过滤器；start_dir=初始目录（可选）；native=True 用系统原生对话框 | 出：选中的文件路径字符串；取消时返回 None；无 Qt 应用时抛 IdeError
- `dialog.save_file(title: str = "保存文件", filename: str = "", filters: str = "所有文件 (*)", start_dir: str = None, native: bool = False) -> str | None` — 弹出「另存为」选择器并返回保存路径（不会自动写文件） | 入：title=窗口标题；filename=默认文件名（可带目录或完整路径，带目录时以 filename 为准）；filters=Qt 语法文件类型过滤器；start_dir=初始目录（可选）；native=True 用系统原生对话框 | 出：用户指定的保存路径字符串；取消时返回 None；无 Qt 应用时抛 IdeError
- `dialog.pick_dir(title: str = "选择文件夹", start_dir: str = None, native: bool = False) -> str | None` — 弹出目录选择窗口（只显示目录、只能选一个文件夹）并返回路径 | 入：title=窗口标题；start_dir=初始目录（可选）；native=True 用系统原生目录对话框 | 出：选中的文件夹路径字符串；取消时返回 None；无 Qt 应用时抛 IdeError
- `dialog.confirm(title: str, message: str, ok_text: str = "确定", cancel_text: str = "取消") -> bool` — 弹出「确定/取消」确认框并返回用户是否点确定 | 入：title=窗口标题；message=确认内容；ok_text=确定按钮文字（默认"确定"）；cancel_text=取消按钮文字（默认"取消"） | 出：点确定返回 True，点取消或关闭窗口返回 False；无运行中 Qt 应用时抛 IdeError
- `dialog.message(title: str, message: str, level: str = "info") -> None` — 弹出消息提示框并等待用户点击确定 | 入：title=窗口标题；message=消息内容；level=图标级别（"info"默认/"warning"/"error"/"question"） | 出：—（无返回值；无运行中 Qt 应用时抛 IdeError）
- `dialog.form(title: str, fields: list[dict], prompt: str = None, ok_text: str = "确定") -> dict | None` — 弹出多字段表单窗口并返回填写结果字典 | 入：title=窗口标题；fields=字段描述字典列表，每项键含 name（必填，返回字典的键）、label、type（默认"text"，可选 text/password/multiline/int/float/bool/choice）、default、choices（type="choice" 时 ["A","B"] 或 [("值","显示文本")]）、min/max（int/float 范围）、decimals（float 小数位默认 2）、rows（multiline 行数默认 4）、required（True 时必须非空否则确定按钮不可点）、help（悬停提示）；prompt=标题下提示文字（默认无）；ok_text=确定按钮文字（默认"确定"） | 出：dict | None，键为各字段 name，值为填写/选择内容，取消时返回 None；fields 为空或缺 name、type 不支持或无运行中 Qt 应用时抛 IdeError

