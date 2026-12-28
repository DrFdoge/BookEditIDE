#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
内置示例脚本。

在 IDE 的「示例」菜单中展示，也通过 ``app.samples()`` 获取。
每个示例都是一个可以直接运行的完整脚本，演示一类典型用法。
"""

from __future__ import absolute_import, division, print_function, unicode_literals

SAMPLES = [
    {
        'id': 'welcome',
        'title': '快速上手',
        'description': '读取当前书籍信息与章节列表，演示最常用的 book / files 函数。',
        'code': '''# 欢迎使用 BookEdit IDE
# 按 Ctrl+Enter 运行脚本；点击右上角「审查元素」可以拾取 bookedit 的任意按钮/输入框。

info = book.info()
print("《%s》" % info["title"])
print("作者:", ", ".join(info["authors"] or []))
print("格式:", info["book_type"], "  章节数:", info["chapter_count"])

# 列出前三章
for ch in book.chapters()[:3]:
    print("  %d. %s" % (ch["index"] + 1, ch["name"]))
''',
    },
    {
        'id': 'batch_replace',
        'title': '批量替换全书文本',
        'description': '遍历所有章节，把指定的旧词替换为新词并写回，最后统计修改了多少章。',
        'code': '''# 批量替换：把全书正文中的「旧词」替换为「新词」
OLD, NEW = "旧词", "新词"

changed = 0
for ch in book.chapters():
    name = ch["name"]
    html = files.read(name)
    if OLD in html:
        files.write(name, html.replace(OLD, NEW))
        changed += 1
        print("已修改:", name)

print("共修改 %d 个章节" % changed)
''',
    },
    {
        'id': 'count_words',
        'title': '统计全书中文字数',
        'description': '逐章提取纯文本并统计汉字数，输出每章与全书合计。',
        'code': '''# 统计每章中文字数
total = 0
for ch in book.chapters():
    name = ch["name"]
    plain = text.strip_tags(files.read(name))
    n = text.count_cjk(plain)
    total += n
    print("%-40s %6d 字" % (name, n))

print("-" * 50)
print("全书合计: %d 字" % total)
''',
    },
    {
        'id': 'inspect_demo',
        'title': '元素审查：拾取并操作控件',
        'description': '进入元素审查模式拾取 bookedit 的一个控件，然后自动对它执行动作。',
        'code': '''# 元素审查演示：交互式拾取 bookedit 中的控件
el = inspect.pick()
if el is None:
    print("已取消拾取")
else:
    print("选中控件:", el["class"], "文本:", el["text"])
    print("推荐选择器:", el["selector"])
    print("控件路径:", el["path"])

    # 拾取到的选择器可以直接用于各种动作：
    #   inspect.click(el["selector"])
    #   inspect.set_text(el["selector"], "文本")
    #   inspect.send_key(el["selector"], "Return")
    # 也可以把 el["selector"] 复制到其他脚本里用 ui.* 调用。
''',
    },
    {
        'id': 'ui_playbook',
        'title': '界面操作：点击与快捷键',
        'description': '列出界面上的动作按钮，用选择器点击保存，并发送快捷键。',
        'code': '''# 查看 bookedit 中可用的动作（sid 与文本）
for a in ui.actions("save"):
    print(a["sid"], "->", a["text"])

# 触发「保存」动作 / 发送 Ctrl+S 快捷键
ui.click("action:save-book")
app.sleep(0.3)
print("保存状态:", "已保存" if not book.is_modified() else "正在保存…")
''',
    },
    {
        'id': 'dialog_image_order',
        'title': '交互对话框：选择图片 -> 调整顺序 -> 添加进书籍',
        'description': '用 dialog.pick_files 多选图片文件，用 dialog.reorder 拖拽排序，再按新顺序写入书内。',
        'code': '''# 交互示例：多选本地图片 -> 拖拽调整顺序 -> 按顺序添加进书籍
import os

paths = dialog.pick_files(
    "选择要添加的图片",
    "图片 (*.png *.jpg *.jpeg *.gif *.webp);;所有文件 (*)",
    start_dir=os.path.expanduser("~"),
)
if paths:
    paths = dialog.reorder("调整图片顺序（可拖拽）", paths)
    if paths is not None:
        for i, path in enumerate(paths):
            ext = os.path.splitext(path)[1].lower()
            name = "OEBPS/images/img_%02d%s" % (i + 1, ext)
            with open(path, "rb") as f:
                files.add(name, f.read(), overwrite=True)
            print("已添加:", name)
        print("共添加 %d 张图片" % len(paths))
else:
    print("已取消选择")
''',
    },
    {
        'id': 'check_fix',
        'title': '运行检查并自动修复',
        'description': '调用 check.run 找出问题，再用 check.fix 自动修复可修复项。',
        'code': '''# 运行书籍检查
problems = check.run()
print("发现 %d 个问题" % len(problems))
for p in problems[:20]:
    print("  [%s] %s:%s  %s" % (p["level"], p["file"], p["line"], p["message"]))

if problems:
    result = check.fix(problems)
    print("已自动修复:", result["changed"], " 剩余问题:", result["remaining"])
''',
    },
]


def get_samples():
    """返回示例脚本列表的副本。"""
    return [dict(s) for s in SAMPLES]
