#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
bookedit 工具入口。

calibre 的 ``load_plugin_tools`` 会导入本模块，并把其中所有 :class:`Tool`
子类实例化为工具栏按钮 / 菜单项。本插件提供一个工具「BookEdit IDE」，
点击后打开 IDE 窗口。
"""

from __future__ import absolute_import, division, print_function, unicode_literals

from functools import partial

from calibre.gui2.tweak_book.plugin import Tool
from .ide.qt_compat import QAction, QIcon


def _open_ide(tool):
    """打开 IDE 窗口（延迟导入 ide 包，避免插件加载阶段拖慢启动）。"""
    from .ide import window
    return window.show_ide(plugin=tool.plugin)


class BookEditIDETool(Tool):
    """工具栏 / 菜单工具：打开 BookEdit IDE 窗口。"""

    name = 'bookedit-ide'

    def create_action(self, for_toolbar=True):
        # I() 是 calibre 注入到 builtins 的图标路径函数
        ac = QAction(QIcon(I('tweak.png')), 'BookEdit IDE', self.gui)
        ac.setToolTip('打开 BookEdit IDE：脚本运行、函数库与元素审查器')
        if for_toolbar:
            self.register_shortcut(ac, 'open-ide', default_keys=('Ctrl+Alt+I',),
                                   description='打开 BookEdit IDE 脚本工作台')
        ac.triggered.connect(partial(_open_ide, self))
        return ac
