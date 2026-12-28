#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
书籍检查函数库（命名空间 ``check``）。

封装 bookedit 的「检查书籍」（Check book）功能：运行错误检查、自动修复
可修复的问题、列出检查结果。检查覆盖 HTML/CSS/OPF 语法、链接有效性、
图片尺寸、文件名规范等。
"""

from __future__ import absolute_import, division, print_function, unicode_literals

from .. import runtime
from ..registry import Param, function, register_group
from ..runtime import IdeError, require_boss, require_container

register_group(
    'check', '书籍检查',
    '运行 bookedit 的「检查书籍」功能：找出 HTML/CSS/OPF 错误、失效链接等问题，并自动修复可修复的项。')


def _level_name(level):
    """把 calibre 的检查级别数字转换为英文级别名。"""
    try:
        from calibre.ebooks.oeb.polish.check.base import DEBUG, ERROR, INFO, WARN
    except Exception:
        return str(level)
    if level > WARN:
        return 'error'
    if level == WARN:
        return 'warning'
    if level == INFO:
        return 'info'
    if level == DEBUG:
        return 'debug'
    return 'other'


def _error_to_dict(err):
    return {
        'type': type(err).__name__,
        'level': _level_name(getattr(err, 'level', 0)),
        'message': str(getattr(err, 'msg', '') or ''),
        'file': str(getattr(err, 'name', '') or ''),
        'line': getattr(err, 'line', None),
        'col': getattr(err, 'col', None),
        'fixable': bool(getattr(err, 'INDIVIDUAL_FIX', '')),
    }


@function(
    'check.run', '运行书籍检查',
    '运行 bookedit 的全部检查项，返回问题列表（不弹出检查面板）。',
    details=(
        '在后台线程池中执行与「检查书籍」按钮相同的检查：HTML/CSS 语法、'
        'XML 格式、图片尺寸、文件名、OPF 结构、链接有效性等。'
        '返回的每个问题都带有级别（error/warning/info）、消息、所在文件与行列号。'
        '本函数不会自动修复任何问题；如需修复请用 check.fix()。'),
    signature='check.run() -> list[dict]',
    returns='问题列表，按严重程度排序。每项为 {"type", "level", "message", "file", "line", "col", "fixable"}。',
    returns_type='list[dict]',
    raises='未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。',
    example='problems = check.run()\nfor p in problems:\n    print(p["level"], p["file"], p["line"], p["message"])',
    keywords=('检查', '错误', 'check', '验证', 'lint'),
)

def check_run():
    boss = require_boss()
    c = require_container()
    boss.commit_all_editors_to_container()
    from calibre.ebooks.oeb.polish.check.main import run_checks
    errors = run_checks(c)
    # 级别高的排前面（与 bookedit 面板一致）
    errors = sorted(errors, key=lambda e: (-(getattr(e, 'level', 0)), str(getattr(e, 'name', ''))))
    return [_error_to_dict(e) for e in errors]


@function(
    'check.fix', '自动修复检查发现的问题',
    '自动修复检查结果中可自动修复的问题（需先传入 check.run() 的结果）。',
    details=(
        '调用 calibre 的 fix_errors：修复解析错误、CSS 错误、无效的空元素、'
        '未闭合的标签等可以自动处理的问题。修复后会自动刷新 bookedit 界面并'
        '把书籍标记为未保存。返回是否发生了修改。'),
    signature='check.fix(problems: list[dict] = None) -> dict',
    params=[Param('problems', 'list[dict]', 'check.run() 返回的问题列表；省略则自动重新运行检查。', default=None, required=False)],
    returns='字典 {"changed": 是否修改, "remaining": 修复后仍存在的问题数}。',
    returns_type='dict',
    raises='未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。',
    example='problems = check.run()\nresult = check.fix(problems)\nprint("修复了:", result["changed"])',
    modifies=True,
    keywords=('修复', 'fix', '自动', '修正'),
)

def check_fix(problems=None):
    boss = require_boss()
    c = require_container()
    from calibre.ebooks.oeb.polish.check.main import fix_errors, run_checks
    boss.commit_all_editors_to_container()
    c = require_container()
    errors = run_checks(c)
    if not errors:
        return {'changed': False, 'remaining': 0}
    if problems is not None:
        errors = _problems_to_errors(problems, errors)
        if not errors:
            return {'changed': False, 'remaining': 0}
    boss.add_savepoint('脚本自动修复检查发现的问题')
    # add_savepoint 会克隆并替换当前容器，必须重新取容器
    c = require_container()
    changed = bool(fix_errors(c, errors))
    if changed:
        runtime.sync_gui(boss)
    else:
        # 没有修复任何东西时撤销存档点，避免污染撤销历史
        try:
            boss.rewind_savepoint()
        except Exception:
            pass
    remaining = len(run_checks(require_container())) if changed else len(errors)
    return {'changed': changed, 'remaining': remaining}



def _problems_to_errors(problems, errors):
    """把 check.run() 返回的 dict 列表还原成需要修复的 error 对象。"""
    if not problems:
        return list(errors)
    wanted = set()
    for p in problems:
        if isinstance(p, dict):
            key = (p.get('type', ''), p.get('file', ''), p.get('message', ''),
                   p.get('line'), p.get('col'))
            wanted.add(key)
    if not wanted:
        return list(errors)
    selected = []
    for e in errors:
        key = (type(e).__name__, str(getattr(e, 'name', '') or ''),
               str(getattr(e, 'msg', '') or ''), getattr(e, 'line', None),
               getattr(e, 'col', None))
        if key in wanted:
            selected.append(e)
    # 如果用户传入的是之前 check.run() 的结果但本次检查已找不到对应项，则不清空全部
    return selected if selected else list(errors)





@function(
    'check.show', '打开检查面板并运行检查',
    '在 bookedit 中打开「检查书籍」面板并运行检查（与点击按钮效果相同）。',
    details='调用 boss.check_requested()，等同点击「检查书籍」按钮，会打开检查面板并开始后台检查；本函数不返回检查结果，需要结果请用 check.run()。',
    signature='check.show() -> str',
    returns='提示信息。',
    returns_type='str',
    raises='未找到 bookedit 主窗口时抛出 IdeError。未打开书籍时抛出 IdeError。',
    example='check.show()',
    keywords=('检查', '面板', '显示', 'show'),
)

def check_show():
    boss = require_boss()
    require_container()
    boss.check_requested()
    return '已打开检查面板并开始检查'
