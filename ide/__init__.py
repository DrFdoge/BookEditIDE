#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
BookEdit IDE —— calibre「编辑书籍」(bookedit) 的脚本 IDE 插件。

模块结构::

    ide.registry     函数库注册表（装饰器、分组、元数据）
    ide.runtime      访问 bookedit 内部对象的辅助函数
    ide.userscripts  用户私有函数库的存取
    ide.runner       脚本执行引擎（捕获 stdout / 结果 / 异常）
    ide.catalog      向外（Web 前端）输出函数库目录与文档
    ide.inspector    元素审查器（拾取控件、执行点击/输入/按键）
    ide.bridge       QWebChannel 桥接对象（JS <-> Python）
    ide.window       IDE 主窗口（QWebEngineView 承载 Web IDE）
    ide.functions/*  各个命名空间下的具体函数实现
"""
