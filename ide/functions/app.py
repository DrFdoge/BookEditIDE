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

register_group(
    'app', '全局辅助',
    '环境信息、延时等待、示例脚本等与具体操作无关的辅助函数。')


@function(
    'app.info', '环境信息',
    '返回当前运行环境信息：calibre 版本、配置目录、是否有书籍打开、当前文件等。',
    details=(
        '脚本开头打印一次 app.info() 有助于确认环境。返回字典包含：\n'
        '  calibre_version  calibre 版本号\n'
        '  config_dir       配置文件目录\n'
        '  book_open        当前是否打开了书籍\n'
        '  book_title       当前书籍标题\n'
        '  current_file     当前正在编辑的文件\n'
        '  python_version   Python 版本'),
    signature='app.info() -> dict',
    returns='环境信息字典。',
    returns_type='dict',
    example='info = app.info()\nprint("calibre", info["calibre_version"], "打开书籍:", info["book_open"])',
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
    'app.sleep', '延时等待',
    '暂停脚本执行指定的秒数（期间会继续处理界面事件，避免界面卡死）。',
    details=(
        '与 Python 的 time.sleep 不同，本函数在等待期间会调用 QApplication.processEvents()，'
        '因此界面不会卡住，延迟触发的对话框/预览刷新也能得到处理。'
        '在等待对话框弹出或界面刷新时很有用。'),
    signature='app.sleep(seconds: float) -> None',
    returns='无返回值（None）。',
    returns_type='None',
    params=[Param('seconds', 'float', '等待的秒数。')],
    example='ui.click("action:check-book")\napp.sleep(0.5)\nprint("检查应该开始了")',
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
    'app.log', '输出日志',
    '向控制台输出一条日志（与 print 类似，但可以指定级别前缀）。',
    details='输出到 IDE 底部控制台的「输出」区域。级别可选 info/warn/error。',
    signature='app.log(message: str, level: str = "info") -> None',
    returns='无返回值（None）。',
    returns_type='None',
    params=[
        Param('message', 'str', '日志内容。'),
        Param('level', 'str', '级别："info"（默认）、"warn"、"error"。', default='info', required=False),
    ],
    example='app.log("开始处理章节", "info")',
    keywords=('日志', 'log', '输出', '打印'),
)

def app_log(message, level='info'):
    prefix = {'info': '[信息]', 'warn': '[警告]', 'warning': '[警告]',
              'error': '[错误]', 'debug': '[调试]'}.get(str(level).lower(), '[信息]')
    print('%s %s' % (prefix, message))


@function(
    'app.version', '插件版本',
    '返回 BookEdit IDE 插件的版本号。',
    details='直接从插件代码返回当前版本字符串；与插件入口 BookEditIDEPlugin.version 对应，便于脚本判断兼容性。',
    signature='app.version() -> str',
    returns='版本号字符串，如 "1.0.0"。',
    returns_type='str',
    example='print(app.version())',
    keywords=('版本', 'version'),
)

def app_version():
    return '1.0.0'


@function(
    'app.open_ide', '打开 IDE 窗口',
    '打开（或激活）BookEdit IDE 窗口。',
    details=(
        '在 bookedit 中，IDE 通常已由工具栏按钮打开。本函数可以让脚本再次激活它，'
        '例如在关闭窗口后重新打开。'),
    signature='app.open_ide() -> str',
    returns='提示信息。',
    returns_type='str',
    example='app.open_ide()',
    keywords=('打开', '窗口', 'ide'),
)

def app_open_ide():
    from .. import window
    window.show_ide()
    return '已打开 BookEdit IDE 窗口'


@function(
    'app.samples', '获取示例脚本列表',
    '返回内置示例脚本的列表（每个示例包含标题、说明与源码）。',
    details='返回 ide.samples 中内置示例脚本的浅拷贝列表，每项含 id、title、description、code 字段。',
    signature='app.samples() -> list[dict]',
    returns='列表，每项为 {"id": 标识, "title": 标题, "description": 说明, "code": 源码}。',
    returns_type='list[dict]',
    example='for s in app.samples():\n    print(s["title"])',
    keywords=('示例', 'samples', '教程'),
)

def app_samples():
    from .. import samples
    return samples.get_samples()


@function(
    'app.help', '函数库速查',
    '返回所有内置函数的分组清单（名称 + 一句话说明），适合在控制台打印速查。',
    details='通过 catalog.get_catalog() 遍历所有分组与函数，按名称/标题/摘要做不区分大小写的包含过滤，返回精简的 {name, title, summary} 列表。',
    signature='app.help(keyword: str = None) -> list[dict]',
    params=[Param('keyword', 'str', '可选的关键词，只返回名称/说明包含该词的函数。', default=None, required=False)],
    returns='列表，每项为 {"name": 全名, "title": 标题, "summary": 摘要}。',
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
