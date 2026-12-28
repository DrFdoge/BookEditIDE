#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
dialog 对话框函数单元测试（不需要 bookedit 主窗口）。

在离屏平台下真实弹出每一个对话框，用 QTimer 自动操作模态窗口并校验返回值。

用法::

    QT_QPA_PLATFORM=offscreen calibre-debug -e tests/unit_dialog.py
"""

from __future__ import absolute_import, division, print_function, unicode_literals

import os
import sys
import tempfile
import traceback

PLUGIN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PLUGIN_DIR not in sys.path:
    sys.path.insert(0, PLUGIN_DIR)

from calibre.gui2 import Application  # noqa: E402

app = Application([])

from PyQt5.Qt import (  # noqa: E402
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialogButtonBox,
    QDoubleSpinBox, QFileDialog, QLineEdit, QListWidget, QMessageBox,
    QPlainTextEdit, QPushButton, QSpinBox, QTimer,
)

from ide.functions import dialog as D  # noqa: E402

RESULTS = []
FAIL = []


def check(name, cond, detail=''):
    RESULTS.append((name, bool(cond)))
    print('[%s] %s%s' % ('PASS' if cond else 'FAIL', name,
                         (' :: ' + str(detail)[:300]) if detail and not cond else ''),
          flush=True)
    if not cond:
        FAIL.append(name)


def schedule(fn, delay=120):
    """在下一个模态对话框出现时自动操作它。"""
    def run():
        w = QApplication.activeModalWidget()
        if w is None:
            print('NO MODAL WIDGET!', flush=True)
            os._exit(2)
        try:
            fn(w)
        except Exception:
            traceback.print_exc()
            try:
                w.reject()
            except Exception:
                pass
            check('自动操作对话框未抛异常', False, traceback.format_exc()[-400:])
            os._exit(3)
    QTimer.singleShot(delay, run)


def file_name_edit(dlg):
    """取 QFileDialog 的文件名输入框。"""
    for e in dlg.findChildren(QLineEdit):
        if e.objectName() == 'fileNameEdit':
            return e
    return None


def main():
    tmpdir = tempfile.mkdtemp(prefix='bide_dialog_')
    fa = os.path.join(tmpdir, 'a.txt')
    fb = os.path.join(tmpdir, 'b.txt')
    for p, content in ((fa, 'a'), (fb, 'b')):
        with open(p, 'w') as f:
            f.write(content)

    # ---- 文本 / 多行文本 / 数字输入 ----
    schedule(lambda w: (w.findChild(QLineEdit).setText('新标题'), w.accept()))
    check('text_input 确定返回文本',
          D.dialog_text_input('标题', '提示', default='旧', placeholder='占位') == '新标题')

    schedule(lambda w: (w.findChild(QLineEdit).setText(''), w.accept()))
    check('text_input 空内容返回空字符串',
          D.dialog_text_input('标题', default='旧') == '')

    schedule(lambda w: w.reject())
    check('text_input 取消返回 None', D.dialog_text_input('标题') is None)

    schedule(lambda w: (w.findChild(QPlainTextEdit).setPlainText('多行\n内容'), w.accept()))
    check('text_area 返回多行文本',
          D.dialog_text_area('多行', '提示', default='默认', rows=4) == '多行\n内容')

    schedule(lambda w: w.reject())
    check('text_area 取消返回 None', D.dialog_text_area('多行') is None)

    schedule(lambda w: (w.findChild(QSpinBox).setValue(7), w.accept()))
    r = D.dialog_number_input('数字', default=2, minimum=1, maximum=10)
    check('number_input 整数', r == 7 and isinstance(r, int), repr(r))

    schedule(lambda w: (w.findChild(QDoubleSpinBox).setValue(1.25), w.accept()))
    r = D.dialog_number_input('小数', default=1.0, minimum=0, maximum=2, decimals=2)
    check('number_input 小数', isinstance(r, float) and abs(r - 1.25) < 1e-9, repr(r))

    schedule(lambda w: w.reject())
    check('number_input 取消返回 None', D.dialog_number_input('数字') is None)

    # ---- 列表选择 ----
    schedule(lambda w: (w.findChild(QListWidget).setCurrentRow(1), w.accept()))
    check('choose 单选', D.dialog_choose('选择', ['A', 'B', 'C']) == 'B')

    schedule(lambda w: (w.findChild(QListWidget).setCurrentRow(2), w.accept()))
    check('choose 默认选中项', D.dialog_choose('选择', ['A', 'B', 'C'], default='C') == 'C')

    def multi_two(w):
        lw = w.findChild(QListWidget)
        lw.item(0).setSelected(True)
        lw.item(2).setSelected(True)
        w.accept()
    schedule(multi_two)
    check('choose 多选', D.dialog_choose('多选', ['A', 'B', 'C'], multi=True) == ['A', 'C'])

    def multi_empty(w):
        lw = w.findChild(QListWidget)
        ok_btn = w.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok)
        before = ok_btn.isEnabled()
        lw.item(1).setSelected(True)
        after = ok_btn.isEnabled()
        print('  多选空选时确定按钮: 前=%s 后=%s' % (before, after), flush=True)
        check('choose 多选未选时确定按钮禁用', before is False and after is True)
        w.accept()
    schedule(multi_empty)
    check('choose 多选选一项', D.dialog_choose('多选', ['A', 'B', 'C'], multi=True) == ['B'])

    schedule(lambda w: w.reject())
    check('choose 取消返回 None', D.dialog_choose('选择', ['A', 'B']) is None)

    try:
        D.dialog_choose('空', [])
        check('choose 空列表抛错', False)
    except Exception as e:
        check('choose 空列表抛错', True, str(e))

    # ---- 勾选列表 ----
    def auto_check(w):
        from PyQt5.Qt import Qt
        lw = w.findChild(QListWidget)
        states = [lw.item(i).checkState() == Qt.Checked for i in range(lw.count())]
        print('  初始勾选状态:', states, flush=True)
        lw.item(1).setCheckState(Qt.Checked)
        w.accept()
    schedule(auto_check)
    check('checklist 返回勾选项',
          D.dialog_checklist('勾选', ['A', 'B', 'C'], checked=['A']) == ['A', 'B'])

    def auto_check_buttons(w):
        btns = {b.text(): b for b in w.findChildren(QPushButton)}
        btns['全选'].click()
        btns['取消全选'].click()
        btns['全选'].click()
        w.accept()
    schedule(auto_check_buttons)
    check('checklist 全选按钮',
          D.dialog_checklist('勾选', ['A', 'B']) == ['A', 'B'])

    schedule(lambda w: w.reject())
    check('checklist 取消返回 None', D.dialog_checklist('勾选', ['A']) is None)

    # ---- 排序列表 ----
    def auto_reorder(w):
        lw = w.findChild(QListWidget)
        btns = {b.text(): b for b in w.findChildren(QPushButton)}
        lw.setCurrentRow(2)      # 选中 C
        btns['上移'].click()     # A C B
        btns['置顶'].click()     # C A B
        btns['下移'].click()     # A C B
        btns['置底'].click()     # A B C
        w.accept()
    schedule(auto_reorder)
    check('reorder 按钮调整顺序',
          D.dialog_reorder('排序', ['A', 'B', 'C']) == ['A', 'B', 'C'])

    def auto_reorder_drag(w):
        lw = w.findChild(QListWidget)
        mode = lw.dragDropMode()
        check('reorder 支持内部拖拽',
              mode == QAbstractItemView.DragDropMode.InternalMove, mode)
        w.accept()
    schedule(auto_reorder_drag)
    D.dialog_reorder('排序', ['A', 'B', 'C'])

    schedule(lambda w: w.reject())
    check('reorder 取消返回 None', D.dialog_reorder('排序', ['A', 'B']) is None)

    check('reorder 少于两项直接返回', D.dialog_reorder('排序', ['A']) == ['A'])

    # ---- 文件 / 目录选择器 ----
    def select_path(path):
        def fn(w):
            w.setDirectory(tmpdir)
            e = file_name_edit(w)
            if e is not None:
                e.setText(path)
            else:
                w.selectFile(path)
            w.accept()
        return fn

    schedule(select_path(fa), 250)
    r = D.dialog_pick_files('选文件', '文本 (*.txt);;所有文件 (*)', start_dir=tmpdir)
    check('pick_files 返回列表', isinstance(r, list) and r and r[0].endswith('a.txt'), repr(r))

    schedule(select_path(fa), 250)
    r = D.dialog_pick_file('选单个', '文本 (*.txt)', start_dir=tmpdir)
    check('pick_file 返回字符串', isinstance(r, str) and r.endswith('a.txt'), repr(r))

    schedule(select_path(fb), 250)
    r = D.dialog_pick_file('选单个', '文本 (*.txt)', start_dir=tmpdir)
    check('pick_file 选择另一个文件', isinstance(r, str) and r.endswith('b.txt'), repr(r))

    def pick_dir_auto(w):
        w.setDirectory(tmpdir)
        e = file_name_edit(w)
        if e is not None:
            e.setText(tmpdir)
        w.accept()
    schedule(pick_dir_auto, 250)
    r = D.dialog_pick_dir('选目录', start_dir=tmpdir)
    check('pick_dir 返回目录', isinstance(r, str) and os.path.isdir(r), repr(r))

    out_path = os.path.join(tmpdir, 'out.txt')
    schedule(select_path(out_path), 250)
    r = D.dialog_save_file('保存', 'out.txt', '文本 (*.txt)', start_dir=tmpdir)
    check('save_file 返回路径', isinstance(r, str) and r.endswith('out.txt'), repr(r))

    schedule(lambda w: w.reject(), 250)
    check('pick_files 取消返回 None', D.dialog_pick_files('取消', start_dir=tmpdir) is None)

    # ---- 确认 / 消息 ----
    schedule(lambda w: w.accept())
    check('confirm 确定返回 True', D.dialog_confirm('确认', '确定吗？') is True)

    schedule(lambda w: w.reject())
    check('confirm 取消返回 False', D.dialog_confirm('确认', '确定吗？') is False)

    def click_ok(w):
        """模拟用户真正点击「确定」按钮。"""
        for b in w.buttons():
            if not isinstance(b, QPushButton):
                continue
            role_fn = getattr(w, 'buttonRole', None)
            if callable(role_fn):
                accept = QMessageBox.ButtonRole.AcceptRole
            else:
                accept = getattr(QMessageBox, 'AcceptRole', None)
            if role_fn is not None and accept is not None and role_fn(b) == accept:
                b.click()
                return
            if b.text().replace('&', '') == '确定':
                b.click()
                return
        w.accept()
    schedule(click_ok)
    check('confirm 点击确定按钮返回 True', D.dialog_confirm('确认', '确定吗？') is True)

    schedule(lambda w: w.accept())
    check('message 返回 None', D.dialog_message('提示', '完成', 'info') is None)
    schedule(lambda w: w.accept())
    D.dialog_message('警告', '注意', 'warning')
    schedule(lambda w: w.accept())
    D.dialog_message('错误', '失败', 'error')

    # ---- 表单 ----
    def auto_form(w):
        for e in w.findChildren(QLineEdit):
            if e.objectName() == 'qt_spinbox_lineedit':
                continue
            if e.echoMode() == 2:
                e.setText('secret')
            else:
                e.setText('第一章新')
        w.findChild(QComboBox).setCurrentIndex(1)
        w.findChild(QSpinBox).setValue(3)
        w.findChild(QDoubleSpinBox).setValue(1.5)
        w.accept()
    schedule(auto_form)
    r = D.dialog_form('表单', [
        {'name': 'title', 'label': '标题', 'required': True, 'default': '旧'},
        {'name': 'pwd', 'label': '密码', 'type': 'password'},
        {'name': 'body', 'label': '正文', 'type': 'multiline', 'default': '内容'},
        {'name': 'level', 'label': '级别', 'type': 'choice',
         'choices': [('h1', '一级'), ('h2', '二级')]},
        {'name': 'append', 'label': '追加', 'type': 'bool', 'default': True},
        {'name': 'count', 'label': '次数', 'type': 'int', 'default': 1, 'min': 1, 'max': 10},
        {'name': 'scale', 'label': '比例', 'type': 'float', 'default': 1.0, 'min': 0.1, 'max': 5.0},
    ])
    check('form 返回完整字典', isinstance(r, dict) and r.get('title') == '第一章新'
          and r.get('pwd') == 'secret' and r.get('body') == '内容'
          and r.get('level') == 'h2' and r.get('append') is True
          and r.get('count') == 3 and abs(r.get('scale', 0) - 1.5) < 1e-9, repr(r))

    def check_required(w):
        ok_btn = w.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok)
        before = ok_btn.isEnabled()
        [e for e in w.findChildren(QLineEdit) if e.objectName() != 'qt_spinbox_lineedit'][0].setText('x')
        after = ok_btn.isEnabled()
        print('  必填项为空时确定按钮: 前=%s 后=%s' % (before, after), flush=True)
        check('form 必填为空时确定按钮禁用', before is False and after is True)
        w.accept()
    schedule(check_required)
    r = D.dialog_form('必填', [{'name': 'a', 'label': 'A', 'required': True}])
    check('form 必填项填写后返回', r == {'a': 'x'}, repr(r))

    schedule(lambda w: w.reject())
    check('form 取消返回 None', D.dialog_form('取消', [{'name': 'a', 'label': 'A'}]) is None)

    try:
        D.dialog_form('空', [])
        check('form 空字段抛错', False)
    except Exception as e:
        check('form 空字段抛错', True, str(e))

    try:
        D.dialog_form('坏类型', [{'name': 'a', 'type': 'nope'}])
        check('form 未知类型抛错', False)
    except Exception as e:
        check('form 未知类型抛错', True, str(e))

    passed = sum(1 for _n, ok in RESULTS if ok)
    print('\n==== 汇总：%d 项，通过 %d，失败 %d ====' % (
        len(RESULTS), passed, len(FAIL)), flush=True)
    if FAIL:
        print('未通过项：%s' % ', '.join(FAIL), flush=True)
    os._exit(0 if not FAIL else 1)


if __name__ == '__main__':
    main()
