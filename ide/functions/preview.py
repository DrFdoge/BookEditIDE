#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
预览面板函数库（命名空间 ``preview``）。

封装 bookedit 右侧的「文件预览」面板（基于 QtWebEngine）：刷新预览、跳到锚点、
在预览中查找文本、切换自动刷新等。
"""

from __future__ import absolute_import, division, print_function, unicode_literals

from .. import runtime, selector
from ..registry import Param, function, register_group
from ..runtime import IdeError, require_boss, require_container, require_gui

register_group(
    'preview', '预览面板',
    '控制右侧的实时预览面板：刷新、跳转锚点、在预览中查找、开关自动刷新与同步。')


def _preview():
    gui = require_gui()
    p = getattr(gui, 'preview', None)
    if p is None:
        raise IdeError('未找到预览面板')
    return p


@function(
    'preview.refresh', '刷新预览',
    '立即刷新右侧的文件预览面板。',
    details='调用预览面板控件的 refresh() 方法，让预览内容立即重新加载当前编辑的文件。',
    signature='preview.refresh() -> str',
    returns='提示信息。',
    returns_type='str',
    raises='预览面板不可用时抛出 IdeError。',
    example='preview.refresh()',
    keywords=('刷新', '预览', 'refresh'),
)

def preview_refresh():
    _preview().refresh()
    return '已刷新预览'


@function(
    'preview.show', '在预览中显示指定文件',
    '让预览面板显示指定的书内文件（不传则显示当前正在编辑的文件）。',
    details='若省略 name，则取当前正在编辑的文件并使用 runtime.resolve_name 规范化；找不到预览面板或文件不存在时抛出 IdeError。',
    signature='preview.show(name: str = None) -> str',
    params=[Param('name', 'str', '要预览的书内文件名；省略则显示当前编辑文件。', default=None, required=False)],
    returns='实际预览的文件名。',
    returns_type='str',
    raises='未打开书籍时抛出 IdeError。预览面板不可用时抛出 IdeError。',
    example='preview.show("OEBPS/chapter1.xhtml")',
    keywords=('显示', '预览', 'show'),
)

def preview_show(name=None):
    p = _preview()
    if name is None:
        name = runtime.current_file_name()
        if name is None:
            raise IdeError('当前没有正在编辑的文件，无法确定要预览哪个文件')
    name = runtime.resolve_name(require_container(), name)
    p.show(name)
    return name


@function(
    'preview.anchor', '跳转到锚点',
    '让预览面板滚动到指定锚点（元素 id）。',
    details='调用预览控件的 go_to_anchor(anchor)，锚点即 HTML 元素的 id；会滚动预览面板到对应位置。',
    signature='preview.anchor(anchor: str) -> None',
    returns='无返回值（None）。',
    returns_type='None',
    raises='预览面板不可用时抛出 IdeError。',
    params=[Param('anchor', 'str', '锚点名，即 HTML 元素的 id。')],
    example='preview.anchor("chapter2")',
    keywords=('锚点', '跳转', 'anchor'),
)

def preview_anchor(anchor):
    _preview().go_to_anchor(str(anchor))


@function(
    'preview.find', '在预览中查找文本',
    '在预览面板中查找指定文本并高亮第一个匹配。',
    details='设置预览面板搜索框的文本并调用 find_next()，高亮第一个匹配；需要预览面板已打开，否则 _preview() 会抛出 IdeError。',
    signature='preview.find(text: str) -> None',
    returns='无返回值（None）。',
    returns_type='None',
    raises='预览面板不可用时抛出 IdeError。',
    params=[Param('text', 'str', '要查找的文本。')],
    example='preview.find("第一章")',
    keywords=('查找', '预览', 'find'),
)

def preview_find(text):
    p = _preview()
    p.search.setText(str(text))
    p.find_next()


@function(
    'preview.auto_reload', '开关自动刷新预览',
    '设置「自动刷新预览」选项的开关状态。',
    details='通过 bookedit 动作 auto-reload-preview 的 setChecked 切换自动刷新预览开关；找不到该动作时抛出 IdeError。',
    signature='preview.auto_reload(enabled: bool = True) -> str',
    params=[Param('enabled', 'bool', 'True 开启自动刷新，False 关闭。', default=True, required=False)],
    returns='当前的开关状态说明。',
    returns_type='str',
    raises='条件不满足时抛出 IdeError（详见详细说明）。',
    example='preview.auto_reload()',
    keywords=('自动刷新', 'preview', 'auto'),
)

def preview_auto_reload(enabled=True):
    from calibre.gui2.tweak_book import actions
    ac = actions.get('auto-reload-preview')
    if ac is None:
        raise IdeError('未找到「自动刷新预览」动作')
    ac.setChecked(bool(enabled))
    return '自动刷新预览：%s' % ('开启' if ac.isChecked() else '关闭')


@function(
    'preview.split_mode', '开关预览分屏',
    '切换预览面板的「分屏」模式（把当前 HTML 文件在预览中分成两部分显示）。',
    details='通过 bookedit 动作 split-in-preview 的 setChecked 切换预览分屏；找不到该动作时抛出 IdeError。',
    signature='preview.split_mode(enabled: bool = True) -> str',
    params=[Param('enabled', 'bool', 'True 开启分屏，False 关闭。', default=True, required=False)],
    returns='当前状态说明。',
    returns_type='str',
    raises='条件不满足时抛出 IdeError（详见详细说明）。',
    example='preview.split_mode(True)',
    keywords=('分屏', 'split', '预览'),
)

def preview_split_mode(enabled=True):
    from calibre.gui2.tweak_book import actions
    ac = actions.get('split-in-preview')
    if ac is None:
        raise IdeError('未找到「预览分屏」动作')
    ac.setChecked(bool(enabled))
    return '预览分屏：%s' % ('开启' if ac.isChecked() else '关闭')
