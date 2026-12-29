#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
全局辅助函数库（命名空间 ``app``）。

提供与具体业务无关的辅助功能：环境信息、控制台输出、等待/延时、
打开 IDE 窗口、示例脚本等。
"""

from __future__ import absolute_import, division, print_function, unicode_literals

import os
import time as _time

from ..registry import Param, function, register_group
from ..i18n import _

register_group(
    'app', _([{'kind': 'en', 'text': 'Global helper'}, {'kind': 'zh_cn', 'text': '全局辅助'}]),
    _([{'kind': 'en', 'text': 'Auxiliary functions unrelated to specific operations, such as environment information, delayed waiting, and example scripts.'}, {'kind': 'zh_cn', 'text': '环境信息、延时等待、示例脚本等与具体操作无关的辅助函数。'}]))


@function(
    'app.info', _([{'kind': 'en', 'text': 'Environment information'}, {'kind': 'zh_cn', 'text': '环境信息'}]),
    _([{'kind': 'en', 'text': 'Returns the current runtime environment information: calibre version, configuration directory, whether any book is open, current file, etc.'}, {'kind': 'zh_cn', 'text': '返回当前运行环境信息：calibre 版本、配置目录、是否有书籍打开、当前文件等。'}]),
    details=(
        _([{'kind': 'en', 'text': 'Printing app.info() once at the beginning of the script helps to confirm the environment. Returns a dictionary containing:\n  calibre_version  calibre version number\n  config_dir       configuration file directory\n  book_open        whether a book is currently open\n  book_title       current book title\n  current_file     file currently being edited\n  python_version   Python version'}, {'kind': 'zh_cn', 'text': '脚本开头打印一次 app.info() 有助于确认环境。返回字典包含：\n  calibre_version  calibre 版本号\n  config_dir       配置文件目录\n  book_open        当前是否打开了书籍\n  book_title       当前书籍标题\n  current_file     当前正在编辑的文件\n  python_version   Python 版本'}])),
    signature='app.info() -> dict',
    returns=_([{'kind': 'en', 'text': 'Environment information dictionary.'}, {'kind': 'zh_cn', 'text': '环境信息字典。'}]),
    returns_type='dict',
    example=_([{'kind': 'en', 'text': 'info = app.info()\nprint("calibre", info["calibre_version"], "Open book:", info["book_open"])'}, {'kind': 'zh_cn', 'text': 'info = app.info()\nprint("calibre", info["calibre_version"], "打开书籍:", info["book_open"])'}]),
    keywords=('环境', '版本', '信息', 'info'),
)

def app_info():
    from calibre.constants import __version__
    from calibre.utils.config import config_dir
    from .. import runtime
    c = runtime.get_container(required=False)
    title = ''
    if c is not None:
        try:
            title = str(c.mi.title or '')
        except Exception:
            title = ''
    import sys
    return {
        'calibre_version': __version__,
        'config_dir': config_dir,
        'book_open': c is not None,
        'book_title': title,
        'current_file': runtime.current_file_name() or '',
        'python_version': '%d.%d.%d' % sys.version_info[:3],
    }


@function(
    'app.sleep', _([{'kind': 'en', 'text': 'Delay wait'}, {'kind': 'zh_cn', 'text': '延时等待'}]),
    _([{'kind': 'en', 'text': 'Pause the script execution for the specified number of seconds (during this time, interface events will continue to be processed to prevent the interface from freezing).'}, {'kind': 'zh_cn', 'text': '暂停脚本执行指定的秒数（期间会继续处理界面事件，避免界面卡死）。'}]),
    details=(
        _([{'kind': 'en', 'text': "Unlike Python's time.sleep, this function calls QApplication.processEvents() while waiting, so the interface doesn't freeze, and delayed dialog/preview refresh is also handled. This is useful when waiting for dialogs to pop up or interface refreshes."}, {'kind': 'zh_cn', 'text': '与 Python 的 time.sleep 不同，本函数在等待期间会调用 QApplication.processEvents()，因此界面不会卡住，延迟触发的对话框/预览刷新也能得到处理。在等待对话框弹出或界面刷新时很有用。'}])),
    signature='app.sleep(seconds: float) -> None',
    returns=_([{'kind': 'en', 'text': 'No return value (None).'}, {'kind': 'zh_cn', 'text': '无返回值（None）。'}]),
    returns_type='None',
    params=[Param('seconds', 'float', _([{'kind': 'en', 'text': 'Number of seconds to wait.'}, {'kind': 'zh_cn', 'text': '等待的秒数。'}]))],
    example=_([{'kind': 'en', 'text': 'ui.click("action:check-book")\napp.sleep(0.5)\nprint("The check should have started")'}, {'kind': 'zh_cn', 'text': 'ui.click("action:check-book")\napp.sleep(0.5)\nprint("检查应该开始了")'}]),
    keywords=('等待', '延时', 'sleep'),
)

def app_sleep(seconds):
    seconds = max(0.0, float(seconds))
    end = _time.time() + seconds
    try:
        from ..qt_compat import QApplication
        app = QApplication.instance()
    except Exception:
        app = None
    while True:
        remaining = end - _time.time()
        if remaining <= 0:
            break
        if app is not None:
            app.processEvents()
        _time.sleep(min(0.02, remaining))


@function(
    'app.log', _([{'kind': 'en', 'text': 'Output log'}, {'kind': 'zh_cn', 'text': '输出日志'}]),
    _([{'kind': 'en', 'text': 'Output a log to the console (similar to print, but you can specify a level prefix).'}, {'kind': 'zh_cn', 'text': '向控制台输出一条日志（与 print 类似，但可以指定级别前缀）。'}]),
    details=_([{'kind': 'en', 'text': "Output to the 'Output' area at the bottom console of the IDE. Levels can be info/warn/error."}, {'kind': 'zh_cn', 'text': '输出到 IDE 底部控制台的「输出」区域。级别可选 info/warn/error。'}]),
    signature='app.log(message: str, level: str = "info") -> None',
    returns=_([{'kind': 'en', 'text': 'No return value (None).'}, {'kind': 'zh_cn', 'text': '无返回值（None）。'}]),
    returns_type='None',
    params=[
        Param('message', 'str', _([{'kind': 'en', 'text': 'Log content.'}, {'kind': 'zh_cn', 'text': '日志内容。'}])),
        Param('level', 'str', _([{'kind': 'en', 'text': 'Level: "info" (default), "warn", "error".'}, {'kind': 'zh_cn', 'text': '级别："info"（默认）、"warn"、"error"。'}]), default='info', required=False),
    ],
    example=_([{'kind': 'en', 'text': 'app.log("Start processing chapter", "info")'}, {'kind': 'zh_cn', 'text': 'app.log("开始处理章节", "info")'}]),
    keywords=('日志', 'log', '输出', '打印'),
)

def app_log(message, level='info'):
    prefix = {'info': _([{'kind': 'en', 'text': '[Information]'}, {'kind': 'zh_cn', 'text': '[信息]'}]), 'warn': _([{'kind': 'en', 'text': '[Warning]'}, {'kind': 'zh_cn', 'text': '[警告]'}]), 'warning': _([{'kind': 'en', 'text': '[Warning]'}, {'kind': 'zh_cn', 'text': '[警告]'}]),
              'error': _([{'kind': 'en', 'text': '[Error]'}, {'kind': 'zh_cn', 'text': '[错误]'}]), 'debug': _([{'kind': 'en', 'text': '[Debug]'}, {'kind': 'zh_cn', 'text': '[调试]'}])}.get(str(level).lower(), _([{'kind': 'en', 'text': '[Information]'}, {'kind': 'zh_cn', 'text': '[信息]'}]))
    print('%s %s' % (prefix, message))


@function(
    'app.version', _([{'kind': 'en', 'text': 'Plugin Version'}, {'kind': 'zh_cn', 'text': '插件版本'}]),
    _([{'kind': 'en', 'text': 'Return the version number of plugin BookEdit IDE.'}, {'kind': 'zh_cn', 'text': '返回 BookEdit IDE 插件的版本号。'}]),
    details=_([{'kind': 'en', 'text': 'Directly return the current version string from the plugin code; corresponds to plugin entry BookEditIDEPlugin.version, which is convenient for scripts to judge compatibility.'}, {'kind': 'zh_cn', 'text': '直接从插件代码返回当前版本字符串；与插件入口 BookEditIDEPlugin.version 对应，便于脚本判断兼容性。'}]),
    signature='app.version() -> str',
    returns=_([{'kind': 'en', 'text': 'Version string, such as "1.0.0".'}, {'kind': 'zh_cn', 'text': '版本号字符串，如 "1.0.0"。'}]),
    returns_type='str',
    example='print(app.version())',
    keywords=('版本', 'version'),
)

def app_version():
    return '1.0.0'


@function(
    'app.open_ide', _([{'kind': 'en', 'text': 'Open IDE window'}, {'kind': 'zh_cn', 'text': '打开 IDE 窗口'}]),
    _([{'kind': 'en', 'text': 'Open (or activate) BookEdit IDE window.'}, {'kind': 'zh_cn', 'text': '打开（或激活）BookEdit IDE 窗口。'}]),
    details=(
        _([{'kind': 'en', 'text': 'In bookedit, the IDE is usually opened by the toolbar button. This function allows the script to activate it again, for example, reopen it after closing the window.'}, {'kind': 'zh_cn', 'text': '在 bookedit 中，IDE 通常已由工具栏按钮打开。本函数可以让脚本再次激活它，例如在关闭窗口后重新打开。'}])),
    signature='app.open_ide() -> str',
    returns=_([{'kind': 'en', 'text': 'Prompt information.'}, {'kind': 'zh_cn', 'text': '提示信息。'}]),
    returns_type='str',
    example='app.open_ide()',
    keywords=('打开', '窗口', 'ide'),
)

def app_open_ide():
    from .. import window
    window.show_ide()
    return _([{'kind': 'en', 'text': 'Opened BookEdit IDE window'}, {'kind': 'zh_cn', 'text': '已打开 BookEdit IDE 窗口'}])


@function(
    'app.samples', _([{'kind': 'en', 'text': 'Get sample script list'}, {'kind': 'zh_cn', 'text': '获取示例脚本列表'}]),
    _([{'kind': 'en', 'text': 'Returns a list of built-in sample scripts (each example includes a title, description, and source code).'}, {'kind': 'zh_cn', 'text': '返回内置示例脚本的列表（每个示例包含标题、说明与源码）。'}]),
    details=_([{'kind': 'en', 'text': 'Returns a shallow copy list of sample scripts built into ide.samples, each containing id, title, description, and code fields.'}, {'kind': 'zh_cn', 'text': '返回 ide.samples 中内置示例脚本的浅拷贝列表，每项含 id、title、description、code 字段。'}]),
    signature='app.samples() -> list[dict]',
    returns=_([{'kind': 'en', 'text': 'List, each item as {"id": identifier, "title": title, "description": description, "code": source code}.'}, {'kind': 'zh_cn', 'text': '列表，每项为 {"id": 标识, "title": 标题, "description": 说明, "code": 源码}。'}]),
    returns_type='list[dict]',
    example='for s in app.samples():\n    print(s["title"])',
    keywords=('示例', 'samples', '教程'),
)

def app_samples():
    from .. import samples
    return samples.get_samples()


@function(
    'app.help', _([{'kind': 'en', 'text': 'Function Library Quick Lookup'}, {'kind': 'zh_cn', 'text': '函数库速查'}]),
    _([{'kind': 'en', 'text': 'Returns a list of all built-in functions with groupings (name and brief description), suitable for quick reference in the console.'}, {'kind': 'zh_cn', 'text': '返回所有内置函数的分组清单（名称 + 一句话说明），适合在控制台打印速查。'}]),
    details=_([{'kind': 'en', 'text': 'Traverse all groups and functions through catalog.get_catalog(), filter by name/title/summary case-insensitively for containment, and return a streamlined list of {name, title, summary}.'}, {'kind': 'zh_cn', 'text': '通过 catalog.get_catalog() 遍历所有分组与函数，按名称/标题/摘要做不区分大小写的包含过滤，返回精简的 {name, title, summary} 列表。'}]),
    signature='app.help(keyword: str = None) -> list[dict]',
    params=[Param('keyword', 'str', _([{'kind': 'en', 'text': 'Optional keywords, only return functions whose name/description contains the word.'}, {'kind': 'zh_cn', 'text': '可选的关键词，只返回名称/说明包含该词的函数。'}]), default=None, required=False)],
    returns=_([{'kind': 'en', 'text': 'List, each item as {"name": full name, "title": title, "summary": summary}.'}, {'kind': 'zh_cn', 'text': '列表，每项为 {"name": 全名, "title": 标题, "summary": 摘要}。'}]),
    returns_type='list[dict]',
    example='for f in app.help("css"):\n    print(f["name"], "-", f["summary"])',
    keywords=('帮助', '速查', 'help', '函数库'),
)

def app_help(keyword=None):
    from .. import catalog
    cat = catalog.get_catalog()
    ans = []
    kw = keyword.lower() if keyword else None
    for g in cat['groups']:
        for f in g['functions']:
            if kw and kw not in (f['name'] + ' ' + f['title'] + ' ' + f['summary']).lower():
                continue
            ans.append({'name': f['name'], 'title': f['title'], 'summary': f['summary']})
    return ans
