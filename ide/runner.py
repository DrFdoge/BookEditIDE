#!/usr/bin/python3
# vim:fileencoding=utf-8
"""
脚本执行引擎。

负责在一个受控的命名空间中执行用户脚本：

1. 注入内置函数命名空间（book / files / editor / ui / inspect / preview /
   toc / check / polish / text / html / app）以及所有「我的函数」（用户私有函数库）；
2. 捕获 ``print`` 的输出（stdout / stderr）；
3. 如果脚本最后一个语句是表达式，单独求值并把结果作为「结果」返回
   （类似交互式 Python 提示符的行为）；
4. 捕获异常，返回中文提示 + 完整 traceback。

注意：bookedit 的多数操作涉及 Qt 控件，必须在主线程执行。IDE 会直接在主
线程调用 :func:`execute`。
"""

from __future__ import absolute_import, division, print_function, unicode_literals
from .i18n import _

import ast
import io
import sys
import time
import traceback

from . import runtime, userscripts


class _Warnings(object):
    """脚本运行期间的轻量提示收集器（供函数库内部使用）。"""

    def __init__(self):
        self.items = []

    def add(self, message):
        if message not in self.items:
            self.items.append(message)


def build_namespaces():
    """
    构造脚本可用的顶层命名空间（内置函数 + 用户函数）。

    返回 ``(globals_dict, builtin_namespaces)``。
    """
    # 导入所有函数的注册模块（副作用：通过装饰器把函数登记进注册表）
    from . import catalog as _catalog
    from . import registry

    # 必须显式加载函数库：否则在未经过 catalog.get_catalog() 的场景下
    # （例如直接调用 runner.execute()）注册表为空，脚本里将拿不到任何命名空间。
    _catalog.load_functions()
    ns = registry.build_namespaces()

    # 用户私有函数库里的函数直接暴露为顶层名称
    flat = dict(ns)
    user_ns = userscripts.load_namespace(flat)
    for name, obj in user_ns.items():
        if callable(obj) and name not in flat:
            flat[name] = obj

    return flat, ns


def _compile_parts(source, filename):
    """
    把源码拆成 (前置代码, 最后一个表达式代码或 None)。

    最后一个顶层语句若是表达式，则用 ``eval`` 求值以便展示结果。
    """
    tree = ast.parse(source, filename, 'exec')
    last_expr = None
    if tree.body and isinstance(tree.body[-1], ast.Expr):
        last_expr = ast.Expression(body=tree.body[-1].value)
        ast.fix_missing_locations(last_expr)
        tree.body = tree.body[:-1]
    ast.fix_missing_locations(tree)
    head = compile(tree, filename, 'exec')
    tail = compile(last_expr, filename, 'eval') if last_expr is not None else None
    return head, tail


def _format_exception(exc_info):
    """把异常格式化为面向用户的中文提示 + 完整 traceback。"""
    etype, value, tb = exc_info
    # 去掉执行引擎自身的栈帧，从用户脚本开始展示
    frames = traceback.extract_tb(tb)
    user_frames = []
    for fr in frames:
        if fr.filename == '<bookedit-ide-script>':
            user_frames.append(fr)
    if user_frames:
        tb_text = 'Traceback (most recent call last):\n' + ''.join(
            traceback.format_list(user_frames)) + ''.join(
                traceback.format_exception_only(etype, value))
    else:
        tb_text = ''.join(traceback.format_exception(etype, value, tb))

    if isinstance(value, runtime.IdeError):
        hint = str(value)
    elif isinstance(value, SyntaxError):
        hint = _([{'kind': 'en', 'text': 'Syntax Error: Line %s %s'}, {'kind': 'zh_cn', 'text': '语法错误：第 %s 行 %s'}]) % (value.lineno, value.msg)
    elif isinstance(value, NameError):
        hint = _([{'kind': 'en', 'text': 'Name error: %s (please check if the function name is spelled correctly and if all parameters are provided)'}, {'kind': 'zh_cn', 'text': '名称错误：%s（请检查函数名是否拼写正确、参数是否齐全）'}]) % value
    elif isinstance(value, TypeError):
        hint = _([{'kind': 'en', 'text': 'Type error: %s (please check the number and type of parameters)'}, {'kind': 'zh_cn', 'text': '类型错误：%s（请检查参数个数和类型）'}]) % value
    elif isinstance(value, KeyError):
        hint = _([{'kind': 'en', 'text': 'Key does not exist: %s'}, {'kind': 'zh_cn', 'text': '键不存在：%s'}]) % value
    elif isinstance(value, AttributeError):
        hint = _([{'kind': 'en', 'text': 'Attribute does not exist: %s'}, {'kind': 'zh_cn', 'text': '属性不存在：%s'}]) % value
    elif isinstance(value, FileNotFoundError):
        hint = _([{'kind': 'en', 'text': 'File does not exist: %s'}, {'kind': 'zh_cn', 'text': '文件不存在：%s'}]) % value
    else:
        hint = '%s: %s' % (etype.__name__, value)
    return hint, tb_text


def execute(code, timeout_note=True):
    """
    执行一段用户脚本，返回结果字典::

        {
          'ok': bool,          # 是否成功
          'stdout': str,       # print 的输出
          'stderr': str,       # 写到 stderr 的内容
          'result': str,       # 最后一个表达式的 repr（无则为空串）
          'error': str,        # 中文错误提示（成功时为空串）
          'traceback': str,    # 完整 traceback（成功时为空串）
          'duration': float,   # 耗时（秒）
          'warnings': list,    # 运行期间收集的提示
        }

    **注意**：必须在 Qt 主线程调用。
    """
    out = io.StringIO()
    err = io.StringIO()
    result_repr = ''
    ok = True
    error = ''
    tb_text = ''
    warnings = _Warnings()
    start = time.time()

    old_stdout, old_stderr = sys.stdout, sys.stderr
    old_warn = getattr(runtime, '_active_warnings', None)
    runtime._active_warnings = warnings
    try:
        globals_dict, _ns = build_namespaces()
        globals_dict = dict(globals_dict)
        globals_dict['__name__'] = '__main__'
        globals_dict['__builtins__'] = __builtins__
        globals_dict['warn'] = warnings.add
        globals_dict['_'] = _

        sys.stdout, sys.stderr = out, err
        try:
            head, tail = _compile_parts(code, '<bookedit-ide-script>')
            exec(head, globals_dict)
            if tail is not None:
                val = eval(tail, globals_dict)
                if val is not None:
                    try:
                        result_repr = repr(val)
                    except Exception:
                        result_repr = str(val)
        except SystemExit:
            # 用户脚本里调用 sys.exit 不应该退出整个编辑器
            error = _([{'kind': 'en', 'text': 'Script called sys.exit(), exit request ignored'}, {'kind': 'zh_cn', 'text': '脚本调用了 sys.exit()，已忽略退出请求'}])
            ok = False
        except BaseException:
            ok = False
            error, tb_text = _format_exception(sys.exc_info())
    except BaseException:
        ok = False
        error, tb_text = _format_exception(sys.exc_info())
    finally:
        sys.stdout, sys.stderr = old_stdout, old_stderr
        runtime._active_warnings = old_warn

    duration = time.time() - start
    return {
        'ok': ok,
        'stdout': out.getvalue(),
        'stderr': err.getvalue(),
        'result': result_repr,
        'error': error,
        'traceback': tb_text,
        'duration': round(duration, 4),
        'warnings': list(warnings.items),
    }


def warn(message):
    """在函数库实现里调用：向当前脚本的「提示」列表追加一条消息。"""
    holder = getattr(runtime, '_active_warnings', None)
    if holder is not None:
        holder.add(message)
