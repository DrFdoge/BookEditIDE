#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
BookEdit IDE —— calibre「编辑书籍」(bookedit) 的脚本运行插件。

插件主界面是一个类 IDE 的网页编辑器（CodeMirror），运行在 bookedit 自带的
QtWebEngine 浏览器里，支持代码高亮、代码补全、中文函数文档弹窗，以及像
DevTools 一样「审查元素」式的控件拾取器 —— 可以定位 bookedit 的按钮、输入框、
菜单动作，然后对其执行点击、输入文本、发送按键等操作。

安装与使用::

    calibre-customize -b BookEditIDE        # 打包并安装（开发目录）
    calibre-customize -a BookEditIDE.zip    # 安装打包好的 zip

安装后在「编辑书籍」窗口的插件工具栏/插件菜单中会出现「BookEdit IDE」按钮。
"""

from __future__ import absolute_import, division, print_function, unicode_literals
try:
    from .ide.i18n import _
except Exception:
    try:
        from calibre_plugins.bookedit_ide.ide.i18n import _
    except Exception:
        def _(items):
            for _item in items or ():
                if isinstance(_item, dict) and _item.get('kind') == 'zh_cn':
                    return _item.get('text', '')
            for _item in items or ():
                if isinstance(_item, dict) and isinstance(_item.get('text'), str):
                    return _item['text']
            return ''


from calibre.customize import EditBookToolPlugin


class BookEditIDEPlugin(EditBookToolPlugin):
    """calibre 插件入口类。"""

    name = 'BookEdit IDE'
    version = (1, 0, 0)
    author = 'BookEdit IDE'
    description = (
        _([{'kind': 'en', 'text': 'Calibre script running plugin: Provides code highlighting, autocomplete, Chinese function documentation, a packaged function library, and an element inspector in the Book editor built-in browser, and can also directly call native functions.'}, {'kind': 'zh_cn', 'text': 'Calibre脚本运行插件：在Book editor自带的浏览器中提供代码高亮、补全、中文函数文档、封装函数库与元素审查器，也可直接调用原生函数。'}]))
    supported_platforms = ['windows', 'osx', 'linux']
    minimum_calibre_version = (4, 0, 0)
