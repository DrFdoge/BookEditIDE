# BookEdit IDE

English version [README-en.md](README-en.md)

calibre 自带图书编辑器 的**脚本运行插件**：运行在 bookedit 自带的 QtWebEngine 浏览器里，通过 QWebChannel 直接调用
bookedit 本体的函数与界面控件。

![用户界面](./docs/images/main.png "用户界面")

## 功能一览

- **代码编辑**：Python 语法高亮、行号、括号匹配、自动缩进、Ctrl+/ 注释、Ctrl+F 查找
- **缩进参考线**：按缩进层级显示虚线（类似 IntelliJ / VS Code），工具栏「≣ 缩进线」按钮可
  随时开启或关闭，开关状态随会话保存
- **代码补全**：输入 `.` 自动列出命名空间成员（如 `book.` → 17 个书籍函数），输入字母自动
  补全完整函数名、用户函数和 Python 关键字；**导入模块后同样可补全**：`import os` 后输入
  `os.` 列出模块内的函数/类/子模块/常量，`import pathlib as pl` 与
  `from pathlib import Path` 后的 `pl.` / `Path.` 成员也可补全；补全项右侧显示中文标题、
  签名或 docstring 摘要
- **中文文档**：左侧函数库单击即看右侧完整文档（签名、参数表、返回值、示例、异常）；
  光标在函数名上停留或用补全选择时，光标旁弹出中文文档卡片
- **运行脚本**：Ctrl+Enter 运行；底部控制台分「输出 / 结果 / 错误」三个标签；
  最后一个表达式自动求值显示结果；异常给中文提示 + traceback
- **元素审查器**（类似 DevTools）：进入拾取模式后，IDE 窗口自动最小化，鼠标悬停
  bookedit 的按钮/输入框/菜单动作会高亮显示，单击选中（吞掉这次点击不触发原动作，
  Esc 或右键取消）。拾取后可对控件执行 `click / trigger / set_text / type_text /
  send_key / set_checked / focus`，并可一键把对应代码插入编辑器
- **函数库**：13 个命名空间共 160 个内置函数，按分组展示、可搜索、双击插入
- **我的函数（用户私有函数库）**：把脚本保存为私有函数（`~/.config/calibre/plugins/
  bookedit_ide/user_functions/名称.py` + `.json`），之后在任何脚本里可直接调用；
  支持新建、编辑、删除

## 界面语言

界面支持 **简体中文**（默认）与 **English** 两种语言，可在工具栏右侧的 🌐 语言按钮中切换，
选择后立即生效并写入 `~/.config/calibre/plugins/bookedit_ide/settings.json`，下次打开保持。

- **原理**：界面文本不再写死，而是通过全局翻译函数 `_()` 选取：

  ```python
  _([
      {'kind': 'en', 'text': 'Run script'},
      {'kind': 'zh_cn', 'text': '运行脚本'},
  ])
  ```

  返回当前界面语言对应的 `str`（`LocalizedText`，`str` 的子类，切换语言后重新读取时
  自动按新语言解析）。函数库、文档、示例、对话框等都会跟随语言切换。
  前端页面同样提供全局 `_()`（`ui/i18n.js`），静态文本通过 `data-i18n*` 属性刷新。
- **重新生成译文**：`scripts/i18n_convert.py` 扫描源码中残留的中文字符串并调用
  微软 Bing 翻译接口（译文缓存在 `scripts/.i18n_cache.json`，重复运行幂等）：

  ```bash
  python3 scripts/i18n_convert.py --dry-run   # 只统计，不写文件
  python3 scripts/i18n_convert.py             # 转换并写入
  ```
## AI适配
用于ai阅读的函数文档[docs/FUNCTIONS_QUICK.md](docs/FUNCTIONS_QUICK.md)


## 兼容性
测试中旧版Calibre 4.9.1与最新Calibre 9.5可运行

## 安装

```bash
# 方式一：开发目录直接打包安装（推荐开发时使用）
calibre-customize -b BookEditIDE

# 方式二：先打 zip 再安装
cd BookEditIDE && zip -r ../BookEditIDE.zip . -x "__pycache__/*" "*.pyc"
calibre-customize -a ../BookEditIDE.zip

#方法三：Release界面下载最新的压缩包，用calibre图形化界面安装
```
![安装](./docs/images/install_1.png "安装")

![安装](./docs/images/install_2.png "安装")



安装后在「编辑书籍」窗口的**插件工具栏/插件菜单**中出现 `BookEdit IDE` 按钮，
快捷键 `Ctrl+Alt+I`。

> 环境要求：calibre ≥ 4.0，QtWebEngine 可用（标准 calibre 安装自带）。
> 若插件工具栏没有显示按钮，到「首选项 → 工具栏」把 BookEdit IDE 加入即可。

## 快速上手

1. 打开一本书，点击工具栏 `BookEdit IDE`（或 Ctrl+Alt+I）。
2. 在编辑器里写脚本，按 `Ctrl+Enter` 运行：

```python
info = book.info()
print("《%s》" % info["title"], "章节数:", info["chapter_count"])

for ch in book.chapters():
    html = files.read(ch["name"])
    print(ch["name"], text.count_cjk(text.strip_tags(html)), "字")
```

3. 点击右上角「审查元素」→ 在 bookedit 窗口上单击一个按钮 → IDE 自动恢复并显示
   该控件的信息、选择器和动作执行区。例如拾取到工具栏的「保存」按钮后，选择
   `click` 点「执行」，或点「插入代码到编辑器」得到 `inspect.click('text:保存(S)')`。

## 函数库

| 命名空间 | 中文分组 | 内容 |
|---|---|---|
| `book` | 书籍与容器 | 书籍信息、元数据修改、章节列表、文件清单、保存、撤销、存档点 |
| `files` | 文件读写 | 读取/写入/添加/删除/重命名单个书内文件 |
| `editor` | 编辑器操作 | 打开文件、读写编辑器文本、光标/选区、插入/包裹、查找、格式化、撤销、提交 |
| `ui` | 界面控件 | 按选择器查找控件、点击、设置文本、模拟键入、发送按键、勾选、列出按钮/输入框/动作 |
| `inspect` | 元素审查 | 拾取控件 `pick()`、对拾取到的控件执行 click/trigger/set_text/type_text/send_key/set_checked/focus |
| `preview` | 预览面板 | 刷新预览、显示指定文件、跳转锚点、查找、自动刷新开关、分屏 |
| `toc` | 目录 | 读取与编辑目录：读取/搜索目录项、添加、删除、上下移动、调整层级、修改标题与指向、批量 load/save、插入内嵌目录页 |
| `check` | 书籍检查 | 运行检查 `run()`、自动修复 `fix()`、打开检查面板 |
| `polish` | 书籍优化 | 清理未使用 CSS、智能标点、字体嵌入/子集化、软连字符、升级 EPUB3、压缩图片、简介页 |
| `text` | 文本与 HTML 工具 | 字数统计（中文字符）、HTML 转义/反转义、去标签、替换、查找、按行过滤 |
| `app` | 全局辅助 | 环境信息、延时等待（处理界面事件）、日志、示例脚本、函数速查 |
| `native` | calibre 原生 API | 直接取 Boss / 主窗口 / Container / 编辑器 / QAction，动态导入 calibre 模块并调用原生函数 |
| `dialog` | 交互对话框 | 文本/多行文本/数字输入、列表选择、勾选列表、拖拽排序列表、文件/目录选择器、表单、确认与消息提示 |

完整函数清单与中文文档见 [docs/FUNCTIONS.md](docs/FUNCTIONS.md)，或在 IDE 左侧函数库中查看。
该文档由注册表自动生成，包含全部分组索引、每个函数的详细说明/参数表/返回值/异常/关键词/示例、
按字母排序的总索引、关键词索引以及选择器语法说明。修改 `@function(...)` 元数据后重新生成：

```bash
calibre-debug -e scripts/gen_functions_md.py            # 重新生成 docs/FUNCTIONS.md
calibre-debug -e scripts/gen_functions_md.py -- --check # 检查文档是否最新
```

### 选择器语法（ui.* 与 inspect.* 通用）

```
action:save-book              按 QAction 的 sid（菜单/工具栏动作）
action:保存                    按动作显示文本
#objectName                   按 objectName 精确匹配
.QPushButton                  按类名（含子类）
QLineEdit[placeholder=搜索]    按类名 + 属性（text/title/tooltip/objectName/placeholder）
text:保存                      按显示文本包含匹配
kind:button                   按类别（button/input/check/list/menu/action/other）
```

## 我的函数（用户私有函数库）

- 在 IDE 底部点击「＋ 把当前脚本存为我的函数」，或在左侧「我的函数」分组点 `＋` 新建模板。
- 函数保存在 `~/.config/calibre/plugins/bookedit_ide/user_functions/`，纯文本 `.py`，
  可直接用外部编辑器修改。
- 保存时做语法检查；若脚本中没有同名顶层 `def` 会给出警告。
- 用户函数内部可以直接调用内置命名空间（`book`、`files`、`ui` …）。

示例：把常用批量替换保存为 `replace_in_all`：

```python
def replace_in_all(old, new):
    """全书所有章节替换文本，返回修改的章节数"""
    n = 0
    for ch in book.chapters():
        html = files.read(ch["name"])
        if old in html:
            files.write(ch["name"], html.replace(old, new))
            n += 1
    return n
```

之后任何脚本里直接 `print(replace_in_all("旧词", "新词"))`。

## 项目结构

```
BookEditIDE/
├── __init__.py                     插件入口 BookEditIDEPlugin（EditBookToolPlugin）
├── main.py                         bookedit 工具入口 BookEditIDETool（工具栏按钮）
├── plugin-import-name-bookedit_ide.txt  导入名 bookedit_ide
├── ide/
│   ├── registry.py                 函数注册表（@function 装饰器、中文文档元数据）
│   ├── runtime.py                  访问 bookedit 内部对象（Boss / gui / container / editors）
│   ├── selector.py                 控件选择器解析与控件动作执行
│   ├── inspector.py                元素审查器（事件过滤 + 轮询高亮 + 点击拾取）
│   ├── runner.py                   脚本执行引擎（注入命名空间、捕获输出/结果/异常）
│   ├── catalog.py                  函数库目录 / 文档导出 / 模块成员查询（补全用）
│   ├── userscripts.py              用户私有函数库存取
│   ├── samples.py                  内置示例脚本
│   ├── bridge.py                   QWebChannel 桥接（JS ↔ Python 槽/信号）
│   ├── window.py                   IDE 窗口（QWebEngineView + 前端资源解压）
│   └── functions/                  13 个命名空间的函数实现（每个函数带完整中文文档，含 native / dialog）
├── ui/
│   ├── index.html  style.css  ide.js    Web IDE 前端
│   ├── qwebchannel.js              Qt WebChannel JS 库
│   └── codemirror/                 CodeMirror 5.65.16（MIT）
├── scripts/
│   ├── install.py                  打包/安装插件
│   └── gen_functions_md.py         由函数注册表生成 docs/FUNCTIONS.md
└── tests/
    ├── e2e_bookedit.py             函数库 + Bridge 端到端测试（49 项）
    ├── e2e_ide_ui.py               IDE 窗口前后端联调测试（43 项）
    ├── unit_dialog.py              dialog 对话框函数自动化测试（不需要 bookedit 窗口）
    └── unit_toc.py                 toc 目录编辑函数单元测试（不需要 bookedit 窗口）
```

## 技术说明

- **桥接**：`QWebChannel` 注册 `bridge` 对象；JS 调用槽函数（`get_catalog`、`get_doc`、
  `get_module_members`、`run_code`、`start_pick`、`do_action`、`save_user_function` …），
  Python 通过信号（`run_finished`、`pick_hover`、`pick_finished`、`state_changed`）推送结果。
- **导入模块补全**：前端持续扫描脚本里的 `import` / `from … import` 语句得到「绑定名 →
  模块路径」映射，输入 `别名.` 或 `别名.前缀` 时通过 `bridge.get_module_members(路径)`
  由 `ide.catalog.get_module_members()` 用 `inspect` 列出模块/类/对象的公开成员并缓存；
  内置命名空间（`book` / `files` …）也走同一接口。同时会对当前脚本顶层 `def` / `class`
  以及 `from xxx import *` 的成员给出顶层补全。
- **前端资源加载**：QWebEngine 的自定义 URL scheme 必须在 QApplication 创建前注册，
  插件运行时已无法注册，因此把插件 zip 里的 `ui/` 解压到
  `~/.config/calibre/plugins/bookedit_ide/ui/<内容哈希>/` 后用 `file://` 加载；
  页面拦截一切非本地网络请求。
- **主线程执行**：bookedit 的操作涉及 Qt 控件，脚本在 Qt 主线程执行；
  `app.sleep()` 在等待期间会处理事件循环。
- **脚本错误隔离**：异常被捕获并翻译为中文提示（如「名称错误：… 请检查函数名是否拼写正确」），
  同时保留完整 traceback；`sys.exit()` 不会退出编辑器。

## 测试

```bash
# 需要虚拟显示（无桌面环境时）
Xvfb :99 -screen 0 1280x800x24 &
export DISPLAY=:99
export QTWEBENGINE_CHROMIUM_FLAGS="--no-sandbox --disable-gpu"

calibre-debug -e tests/e2e_bookedit.py -- /tmp/testbook.epub   # 49 项
calibre-debug -e tests/e2e_ide_ui.py  -- /tmp/testbook.epub   # 43 项

# dialog 对话框函数（QT_QPA_PLATFORM=offscreen 即可，无需显示器）
QT_QPA_PLATFORM=offscreen calibre-debug -e tests/unit_dialog.py

# toc 目录编辑函数（用临时 EPUB 容器，无需显示器/主窗口）
calibre-debug -e tests/unit_toc.py
```

测试会在 bookedit 中真实打开 EPUB，调用各命名空间函数，并驱动 IDE 窗口完成：
函数库渲染、文档面板、`book.` 成员补全、前缀补全、运行脚本、出错脚本、
元素拾取（模拟点击 bookedit 工具栏按钮）、审查面板动作执行、用户函数保存/调用/删除。

## 已知限制

- 元素拾取依赖 Qt 事件过滤器：对不经过 Qt 鼠标事件的控件（如由 QWebEngine 渲染的
  预览页面内容）无法拾取，只能拾取 Qt 控件树中的控件。
- 脚本在 GUI 主线程同步执行，长时间运算期间界面不会响应；需要等待界面变化时用
  `app.sleep()`。
- `polish.*` 的字体子集化等耗时操作可能持续数秒。
- 前端补全列表一次最多展示 90 项（按前缀匹配度排序）。
