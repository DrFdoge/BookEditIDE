#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
内置函数库的实现模块集合。

每个模块对应 IDE 中的一个函数分组（命名空间）：

    book.py     书籍与容器（元数据、章节、文件清单、保存、存档点）
    files.py    书内文件的读写、添加、删除、重命名
    editor.py   编辑器控件操作（打开、光标、选区、插入、撤销）
    ui.py       界面控件操作（点击/输入/按键/查找控件/状态消息）
    inspect.py  元素审查器（拾取控件 + 执行动作）
    preview.py  预览面板（刷新、跳转锚点、搜索）
    toc.py      目录（读取、生成）
    check.py    书籍检查（运行检查、自动修复）
    polish.py   书籍优化（清理 CSS、智能标点、字体、升级 EPUB3 等）
    text.py     纯文本与 HTML 处理工具（不依赖书籍状态）
    html.py     HTML 树操作（解析/序列化、遍历、属性与内容、增删改、CSS/XPath 搜索）
    app.py      全局辅助（信息、日志、等待、脚本环境）
    native.py   calibre 原生 API（Boss / 主窗口 / Container / 动态导入与调用）
    dialog.py   Qt 交互对话框（文本/数字输入、列表、勾选、排序、文件选择、表单）

模块导入时会通过 ``@function`` 装饰器把函数登记到 :mod:`ide.registry`。
"""
