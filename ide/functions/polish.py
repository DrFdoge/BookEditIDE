#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
书籍优化（Polish）函数库（命名空间 ``polish``）。

封装 bookedit「优化书籍」中的各项操作：清理未使用的 CSS、智能标点、
嵌入与子集化字体、移除软连字符、升级 EPUB3、压缩图片等。
这些操作不弹出对话框，直接在脚本中完成；执行完毕后自动刷新界面。
"""

from __future__ import absolute_import, division, print_function, unicode_literals

from .. import runtime
from ..registry import Param, function, register_group
from ..runtime import IdeError, require_boss, require_container

register_group(
    'polish', '书籍优化',
    '对书籍执行自动优化：清理未使用的 CSS、智能标点、字体嵌入/子集化、升级 EPUB3、压缩图片等。')


def _run_polish(actions, title, customization=None):
    """
    执行 polish_one 并把结果反映到 bookedit 界面，返回 (report, changed)。
    """
    boss = require_boss()
    require_container()
    from calibre.ebooks.oeb.polish.main import tweak_polish
    try:
        from calibre.ebooks.oeb.polish.main import CUSTOMIZATION as _DEFAULT_CUSTOMIZATION
    except Exception:
        _DEFAULT_CUSTOMIZATION = {}
    # calibre 8+ 的 polish_one 会直接按固定键名索引 customization（缺少键会 KeyError），
    # 因此这里以 calibre 自身的 CUSTOMIZATION 为底，再合并调用方传入的覆盖项。
    merged = dict(_DEFAULT_CUSTOMIZATION or {})
    if customization:
        merged.update(customization)
    customization = merged
    # calibre 9 把 BusyCursor 从 tweak_book.widgets 移到了 gui2.widgets
    try:
        from calibre.gui2.tweak_book.widgets import BusyCursor
    except ImportError:
        from calibre.gui2.widgets import BusyCursor

    boss.commit_all_editors_to_container()
    # 注意：add_savepoint 会克隆并替换当前容器，必须在它之后再取容器
    boss.add_savepoint('优化前存档：%s' % title)
    c = require_container()
    try:
        with BusyCursor():
            report, changed = tweak_polish(c, actions, customization=customization)
    except Exception:
        try:
            boss.rewind_savepoint()
        except Exception:
            pass
        raise
    if changed:
        runtime.sync_gui(boss)
    else:
        try:
            boss.rewind_savepoint()
        except Exception:
            pass
    return report, changed


def _result(title, report, changed):
    return {
        'changed': bool(changed),
        'title': title,
        'report': [str(line) for line in report],
    }


@function(
    'polish.remove_unused_css', '清理未使用的 CSS',
    '删除没有任何元素匹配到的 CSS 规则（可选同时清理未使用的 class）。',
    details=(
        '与「优化书籍 → 清理未使用的 CSS」相同的逻辑：分析全书 HTML 实际使用的'
        '选择器，删除样式表中从未被用到的规则。\n'
        '可选参数：\n'
        '  remove_unused_classes=True  同时删除 HTML 中不再匹配任何 CSS 的 class 属性\n'
        '  merge_identical_selectors=True  合并同一份样式表中重复的选择器规则\n'
        '返回报告字典 {"changed": 是否修改, "title": 标题, "report": [报告行...]}。'),
    signature='polish.remove_unused_css(remove_unused_classes: bool = False, merge_identical_selectors: bool = False) -> dict',
    params=[
        Param('remove_unused_classes', 'bool', '是否同时删除未使用的 class 属性。', default=False, required=False),
        Param('merge_identical_selectors', 'bool', '是否合并相同选择器的规则。', default=False, required=False),
    ],
    returns='报告字典，含 changed（是否修改）、report（中文报告行列表）。',
    returns_type='dict',
    raises='未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。',
    example='result = polish.remove_unused_css()\nprint("\\n".join(result["report"]))',
    modifies=True,
    keywords=('css', '清理', '未使用', 'remove_unused_css'),
)

def polish_remove_unused_css(remove_unused_classes=False, merge_identical_selectors=False):
    customization = {
        'remove_unused_classes': bool(remove_unused_classes),
        'merge_identical_selectors': bool(merge_identical_selectors),
    }
    report, changed = _run_polish({'remove_unused_css': True}, '清理未使用的 CSS', customization)
    return _result('清理未使用的 CSS', report, changed)


@function(
    'polish.smarten_punctuation', '智能标点',
    '把正文中的直引号、连字符等替换为排版用的弯引号和破折号。',
    details='通过 tweak_polish 的 smarten_punctuation 动作把正文中的直引号、直撇号和连字符替换为排版用的弯引号、破折号等；执行前自动创建存档点，执行后自动刷新界面。',
    signature='polish.smarten_punctuation() -> dict',
    returns='报告字典（changed / report）。',
    returns_type='dict',
    raises='未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。',
    example='print(polish.smarten_punctuation()["report"])',
    modifies=True,
    keywords=('标点', '中文引号', 'smarten', '排版'),
)

def polish_smarten_punctuation():
    report, changed = _run_polish({'smarten_punctuation': True}, '智能标点')
    return _result('智能标点', report, changed)


@function(
    'polish.embed_fonts', '嵌入书籍引用的字体',
    '把书籍引用的（但未嵌入的）字体文件嵌入到书籍中。',
    details='通过 tweak_polish 的 embed 动作把书籍 CSS 中引用但尚未打包的字体嵌入书籍；执行前自动创建存档点，无修改时会自动回退该存档点。',
    signature='polish.embed_fonts() -> dict',
    returns='报告字典（changed / report）。',
    returns_type='dict',
    raises='未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。',
    example='print(polish.embed_fonts()["report"])',
    modifies=True,
    keywords=('字体', '嵌入', 'font', 'embed'),
)

def polish_embed_fonts():
    report, changed = _run_polish({'embed': True}, '嵌入字体')
    return _result('嵌入字体', report, changed)


@function(
    'polish.subset_fonts', '字体子集化',
    '对已嵌入的字体进行子集化（只保留正文实际用到的字形），以减小书籍体积。',
    details='子集化可能需要几秒钟；结果中的 changed 表示是否修改了书籍。',
    signature='polish.subset_fonts() -> dict',
    returns='报告字典（changed / report）。',
    returns_type='dict',
    raises='未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。',
    example='print(polish.subset_fonts()["report"])',
    modifies=True,
    keywords=('字体', '子集', 'subset', 'font'),
)

def polish_subset_fonts():
    report, changed = _run_polish({'subset': True}, '字体子集化')
    return _result('字体子集化', report, changed)


@function(
    'polish.remove_soft_hyphens', '移除软连字符',
    '删除正文中的所有软连字符（U+00AD）。',
    details='通过 tweak_polish 的 remove_soft_hyphens 动作删除全书正文中的软连字符（U+00AD）；会先提交编辑器修改并创建存档点，返回报告字典。',
    signature='polish.remove_soft_hyphens() -> dict',
    returns='报告字典（changed / report）。',
    returns_type='dict',
    raises='未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。',
    example='polish.remove_soft_hyphens()',
    modifies=True,
    keywords=('软连字符', 'hyphen', 'remove'),
)

def polish_remove_soft_hyphens():
    report, changed = _run_polish({'remove_soft_hyphens': True}, '移除软连字符')
    return _result('移除软连字符', report, changed)


@function(
    'polish.add_soft_hyphens', '添加软连字符',
    '为正文中的长单词自动添加软连字符（U+00AD），便于阅读器断词。',
    details='通过 tweak_polish 的 add_soft_hyphens 动作为长单词插入软连字符（U+00AD），便于阅读器自动断词；执行前自动创建存档点。',
    signature='polish.add_soft_hyphens() -> dict',
    returns='报告字典（changed / report）。',
    returns_type='dict',
    raises='未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。',
    example='polish.add_soft_hyphens()',
    modifies=True,
    keywords=('软连字符', 'hyphen', 'add'),
)

def polish_add_soft_hyphens():
    report, changed = _run_polish({'add_soft_hyphens': True}, '添加软连字符')
    return _result('添加软连字符', report, changed)


@function(
    'polish.upgrade_book', '升级书籍内部结构',
    '把 EPUB2 的书籍升级为 EPUB3 结构（生成导航文档等）。',
    details='通过 tweak_polish 的 upgrade_book 动作把 EPUB2 结构升级为 EPUB3（生成 NAV 导航文档、更新 OPF 等）；执行前自动创建存档点，返回报告字典。',
    signature='polish.upgrade_book() -> dict',
    returns='报告字典（changed / report）。',
    returns_type='dict',
    raises='未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。',
    example='print(polish.upgrade_book()["report"])',
    modifies=True,
    keywords=('升级', 'epub3', 'upgrade'),
)

def polish_upgrade_book():
    report, changed = _run_polish({'upgrade_book': True}, '升级书籍内部结构')
    return _result('升级书籍内部结构', report, changed)


@function(
    'polish.compress_images', '无损压缩图片',
    '对书籍中的所有图片做无损压缩，减小体积。',
    details='通过 tweak_polish 的 compress_images 动作对书内图片做无损压缩以减小体积；执行前自动创建存档点，无修改时会回退存档点。',
    signature='polish.compress_images() -> dict',
    returns='报告字典（changed / report）。',
    returns_type='dict',
    raises='未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。',
    example='print(polish.compress_images()["report"])',
    modifies=True,
    keywords=('图片', '压缩', 'compress', 'image'),
)

def polish_compress_images():
    report, changed = _run_polish({'compress_images': True}, '无损压缩图片')
    return _result('无损压缩图片', report, changed)


@function(
    'polish.add_jacket', '插入书籍简介页',
    '在书首插入/替换一个「书籍简介（metadata jacket）」页面。',
    details='通过 tweak_polish 的 jacket 动作在书首生成/替换基于元数据的「书籍简介」页面；执行前自动创建存档点。',
    signature='polish.add_jacket() -> dict',
    returns='报告字典（changed / report）。',
    returns_type='dict',
    raises='未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。',
    example='polish.add_jacket()',
    modifies=True,
    keywords=('简介', 'jacket', '说明页'),
)

def polish_add_jacket():
    report, changed = _run_polish({'jacket': True}, '插入书籍简介页')
    return _result('插入书籍简介页', report, changed)


@function(
    'polish.remove_jacket', '移除书籍简介页',
    '删除书籍中的「书籍简介（metadata jacket）」页面（如果存在）。',
    details='通过 tweak_polish 的 remove_jacket 动作删除已有的元数据简介页；执行前自动创建存档点，没有简介页时不会修改书籍。',
    signature='polish.remove_jacket() -> dict',
    returns='报告字典（changed / report）。',
    returns_type='dict',
    raises='未找到 bookedit 主窗口、未打开书籍或优化过程出错时抛出异常（IdeError 或 calibre 抛出的错误）。',
    example='polish.remove_jacket()',
    modifies=True,
    keywords=('简介', 'jacket', '删除'),
)

def polish_remove_jacket():
    report, changed = _run_polish({'remove_jacket': True}, '移除书籍简介页')
    return _result('移除书籍简介页', report, changed)


@function(
    'polish.help', '查看 polish 各动作说明',
    '返回 polish 命名空间下各优化动作的一句话说明（便于在脚本中查阅）。',
    details='直接读取函数注册表里 polish 分组，返回该分组各函数的 name/title/summary 列表（不依赖书籍状态，不需要打开书籍）。',
    signature='polish.help() -> list[dict]',
    returns='列表，每项为 {"name": 函数名, "title": 标题, "summary": 摘要}。',
    returns_type='list[dict]',
    example='for h in polish.help():\n    print(h["name"], "-", h["summary"])',
    keywords=('帮助', '说明', 'help'),
)

def polish_help():
    from .. import registry
    g = registry.GROUPS.get('polish')
    ans = []
    if g:
        for spec in g['functions']:
            ans.append({'name': spec.name, 'title': spec.title, 'summary': spec.summary})
    return ans
