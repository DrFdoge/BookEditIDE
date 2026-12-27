#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""打包并安装 BookEdit IDE 插件（开发用脚本）。

用法::

    python3 scripts/install.py              # 调用 calibre-customize -b 打包安装
    python3 scripts/install.py --zip out.zip  # 只打 zip，不安装
"""

import argparse
import os
import subprocess
import sys
import zipfile

PLUGIN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN_NAME = 'BookEditIDE.zip'


def build_zip(out_path):
    """把插件目录打成 calibre 可加载的 zip（平铺在 zip 根）。"""
    skip_dirs = {'__pycache__', '.git', '.svn', '.hg', '.idea', '.vscode'}
    skip_ext = {'.pyc', '.pyo'}
    tmp = out_path + '.tmp'
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(PLUGIN_DIR):
            dirs[:] = [d for d in dirs if d not in skip_dirs]
            for fn in files:
                if os.path.splitext(fn)[1] in skip_ext:
                    continue
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, PLUGIN_DIR).replace(os.sep, '/')
                zf.write(full, rel)
    os.replace(tmp, out_path)
    return out_path


def main():
    ap = argparse.ArgumentParser(description='打包 BookEdit IDE 插件')
    ap.add_argument('--zip', default=None, help='只生成 zip 到指定路径，不安装')
    args = ap.parse_args()

    if args.zip:
        print('已生成:', build_zip(os.path.abspath(args.zip)))
        return 0

    # 优先走 calibre-customize -b（会自动安装并刷新 calibre 配置）
    try:
        subprocess.check_call(['calibre-customize', '-b', PLUGIN_DIR])
        print('安装完成：在「编辑书籍」的插件工具栏/插件菜单中点击 BookEdit IDE（Ctrl+Alt+I）')
        return 0
    except (OSError, subprocess.CalledProcessError) as e:
        print('calibre-customize 不可用或执行失败：%s' % e, file=sys.stderr)
        out = os.path.join(os.path.dirname(PLUGIN_DIR), PLUGIN_NAME)
        print('尝试只生成 zip：', build_zip(out))
        print('请手动执行: calibre-customize -a %s' % out)
        return 1


if __name__ == '__main__':
    sys.exit(main())
