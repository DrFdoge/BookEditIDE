# BookEdit IDE

English version [README-en.md](./README-en.md)

**Script execution** plugin for calibre's built-in book editor: runs in the built-in QtWebEngine browser of bookedit, directly calling bookedit's main body functions and interface controls via QWebChannel.

![user’s windows](./docs/images/main-en.png "user’s windows")

## Overview of features

*   **Code editing**:P ython syntax highlighting, line numbers, bracket matching, auto-indent, Ctrl+/ comments, Ctrl+F lookup
*   **Indent Guide**: Dashed lines are displayed by indentation level (similar to IntelliJ / VS Code). The toolbar "≣ Indent" button can be toggled on or off at any time, and the toggle state is saved with the session
*   **Code completion**: Enter `.` to automatically list namespace members (e.g., `book.` → 17 book functions), input letters to automatically complete the full function name, user function, and Python keyword; **After importing the module, you can also complete** it: `import OS` and then input `os.` List the functions/classes/submodules/constants within the module, `import pathlib as pl` and pl`.` / `path.` members after `import path from pathlib` can also be completed; The right side of the completion item displays the Chinese title, signature, or docstring summary
*   **Chinese Documentation**: Click the function library on the left to view the full documentation on the right (signature, parameter table, return value, example, exception); When the cursor hovers over the function name or selects with completion, a Chinese document card pops up next to the cursor
*   **Run script**: Ctrl+Enter to run; The bottom console is divided into three tabs: "Output / Results / Errors"; The last expression automatically evaluates and displays the result; Exceptions are prompted in Chinese + traceback
*   **Element reviewer** (similar to DevTools): After entering pickup mode, the IDE window automatically minimizes, hovering over bookedit's button/input box/menu action highlights it. Click to select it (if you skip this time, the original action will not be triggered; Esc or right-click cancel). After picking, you can execute click `/ trigger / set_text / type_text / send_key / set_checked / focus` on the control, and insert the corresponding code into the editor with one click
*   **Function Library**: 13 namespaces with a total of 160 built-in functions, grouped for display, searchability, and double-click insertion
*   **My Functions (User Private Libraries):** Save the script as a private function (`~/.config/calibre/plugins/ bookedit_ide/user_functions/name.py` + `.json`), which can then be called directly in any script; Supports creating, editing, and deleting

## Compatibility

Testing the older versions of Calibre 4.9.1 and the latest Calibre 9.5 works

## AI Adaptation
Function documentation for AI reading [docs/FUNCTIONS_QUICK-en.md](docs/FUNCTIONS_QUICK-en.md)

## Installation

```bash
# Method 1: Directly package and install the development directory (recommended for development)
calibre-customize -b BookEditIDE

# Method 2: Type zip first before installing
cd BookEditIDE && zip -r .. /BookEditIDE.zip . -x "__pycache__/*" "*.pyc"
calibre-customize -a .. /BookEditIDE.zip

#方法三：Download the latest compressed file from the Release page and install it using Calibre's graphical interface.
```

![install](./docs/images/install_1.png "install")

![install](./docs/images/install_2.png "install")

After installation, in the "Edit Book" window, the `BookEdit IDE` button appears in the plugin toolbar/plugin menu, with the shortcut `Ctrl+Alt+I`.

> Environment requirements: calibre ≥ 4.0, QtWebEngine available (standard calibre installation pre-installed). If the plugin toolbar does not show buttons, go to the "Preferences → Toolbar" and add the BookEdit IDE.

## Get started quickly

1.  Open a book and click the `BookEdit IDE` toolbar (or Ctrl+Alt+I).
2.  Write a script in the editor and press `Ctrl+Enter` to run:

```python
info = book.info()
print("《%s》" % info["title"], "Number of chapters:", info["chapter_count"])

for ch in book.chapters():
    html = files.read(ch["name"])
    print(ch["name"], text.count_cjk(text.strip_tags(html)), "word")
```

3.  Click "Review Elements" in the top right corner→ then click a button in the bookedit window → IDE to automatically recover and display The control's information, selector, and action execution area. For example, after picking up the "Save" button on the toolbar, select it `Click` "Execute," or click "Insert Code into Editor" to get `inspect.click('text:Save(S)').`

## Function library

| Namespace | Chinese grouping | Content |
| --- | --- | --- |
| book | Books and containers | Book information, metadata modifications, chapter lists, file lists, save, undo, and archive points |
| files | File read/write | Read/write/add/delete/rename individual in-book files |
| editor | Editor operations | Open files, read and write editor text, cursor/selection, insert/wrap, find, format, undo, submit |
| ui | Interface controls | Use the selector to find controls, click, set text, simulate typing, send keys, check, list buttons/input boxes/actions |
| inspect | Element review | Pick Up Control pick()、Execute on the picked-up control click/trigger/set\_text/type\_text/send\_key/set\_checked/focus |
| preview | Preview panel | Refresh preview, display specified files, jump anchors, find, auto-refresh switch, split screen |
| toc | Table of Contents | Reading and editing table of contents: read/search directory entries, add, delete, move up or down, adjust levels, modify titles and pointers, batch load/save, insert embedded table of contents pages |
| check | Book inspection | Run check run(), auto-fix fix(), open the inspection panel |
| polish | Book optimization | Clean up unused CSS, smart punctuation, font embedding/subsetization, soft hyphenation, upgrade EPUB3, compressed images, and profile pages |
| text | Text and HTML tools | Word count (Chinese characters), HTML escape/reverse escape, tag removal, replacement, search, and filtering by line |
| app | Global support | Environmental information, delayed waiting (handling interface events), logs, sample scripts, function quick lookups |
| native | calibre 原生 API | Directly take Boss / Main Window / Container / Editor / QAction, dynamically import the calibre module, and call native functions |
| dialog | Interactive dialog | Text/multiline text/number input, list selection, checklist, drag-and-drop sorted list, file/directory selector, form, confirmation, and message prompts |

For a complete list of functions and Chinese documentation, see [docs/FUNCTIONS-en.md](docs/FUNCTIONS-en.md), or view it in the function library on the left side of the IDE. This document is automatically generated by the registry and includes a full subgroup index, detailed descriptions of each function/parameter table/return values/exceptions/keywords/examples, alphabetical total indexes, keyword indexes, and selector syntax explanations. Regenerate after modifying `@function(...)` metadata:

```bash
calibre-debug -e scripts/gen_functions_md.py            # remake docs/FUNCTIONS.md
calibre-debug -e scripts/gen_functions_md.py -- --check # 检查文档是否最新
```

### Selector syntax (common for ui.\* and inspect.\*)

```
action: save-book Presses the sid of QAction (menu/toolbar action)
action: Save Display text by action
#objectName Exact match by objectName
. QPushButton by class name (including subclasses)
QLineEdit[placeholder=search] by class name + property (text/title/tooltip/objectName/placeholder)
text: Save matches by displaying text
kind: button by category (button/input/check/list/menu/action/other)
```

## My Functions (User Private Function Library)

*   At the bottom of the IDE, click "+ Save current script as My Functions," or on the left side, click the "My Functions" group `icon +` Create New Template.
*   Functions are stored in `~/.config/calibre/plugins/bookedit_ide/user_functions/`, plain `text .py`, and can be modified directly with external editors.
*   Perform grammar checks when saving; If the script does not contain a top-level `def` with the same name, a warning will be issued.
*   User functions can directly call built-in namespaces (`Book`, `Files`, `UI` ... ）。

Example: Save common batch replacements as `replace_in_all`:

```python
def replace_in_all(old, new):
    """Replace text for all chapters in the entire book, return the number of chapters modified"""
    n = 0
    for ch in book.chapters():
        html = files.read(ch["name"])
        if old in html:
            files.write(ch["name"], html.replace(old, new))
            n += 1
    return n
```

Afterwards, print `directly (replace_in_all("Old Word", "New Word"))` in any script.

## Project structure

```
BookEditIDE/
├── __init__.py Plugin Entry BookEditIDEPlugin (EditBookToolPlugin)
├── main.py BookEdit Tool Entry BookEditIDETool (Toolbar Button)
├── plugin-import-name-bookedit_ide.txt Introduction name bookedit_ide
├── ide/
│ ├── registry.py Function registry (@function decorator, Chinese document metadata)
│ ├── runtime.py Access bookedit internal objects (Boss / gui / container / editors)
│ ├── selector.py Control selector parsing and control action execution
│ ├── inspector.py Element Reviewer (Event Filtering + Polling Highlighting + Click to Pick)
│ ├── runner.py Script execution engine (injecting namespaces, capturing output/results/exceptions)
│ ├── catalog.py Library directory / Document export / Module member query (for completion)
│ ├── userscripts.py User private function inventory retrieval
│ ├── samples.py Built-in sample scripts
│ ├── bridge.py QWebChannel Bridging (JS ↔ Python slot/signal)
│ ├── window.py IDE Window (QWebEngineView + front-end resource extraction)
│ └── functions/ Implementation of functions in 13 namespaces (each function with full Chinese documentation, including native / dialog)
├── ui/
│ ├── index.html style.css ide.js Web IDE frontend
│ ├── qwebchannel.js Qt WebChannel JS library
│   └── codemirror/                 CodeMirror 5.65.16（MIT）
├── scripts/
│ ├── install.py Package/install plugins
│ └── gen_functions_md.py Generate docs/FUNCTIONS.md from the function registry
└── tests/
    ├── e2e_bookedit.py End-to-end testing of Library + Bridge (49 items)
    ├── e2e_ide_ui.py IDE Window Front-End and Backend Joint Debugging Test (43 items)
    ├── unit_dialog.py dialog function automation testing (no need for bookedit window)
    └── unit_toc.py TOC directory editing function unit test (no need for bookedit window)
```

## Technical Description

*   **桥接**：`QWebChannel` registered `bridge` object；JS Call slot function（`get_catalog`、`get_doc`、 `get_module_members`、`run_code`、`start_pick`、`do_action`、`save_user_function` … ）， Python Through signal（ `run_finished`、`pick_hover`、`pick_finished`、`state_changed`）to Push result.
*   **Import module completion**: `import /` from in the frontend continuous scan script `... The import` statement gets the "BindingName → Module Path" map, enter `Alias.` Or `Alias. Prefix` is used by `bridge.get_module_members (path).` `ide.catalog.get_module_members()` uses `inspect` to list and cache the public members of modules/classes/objects; Built-in namespace (`book`/`files` ... ) also runs through the same interface. At the same time, it will also apply to the current script's top-level `def`/`class` and members `from xxx import *` provide top-level completion.
*   **Frontend resource loading**: QWebEngine's custom URL scheme must be registered before QApplication is created. The plugin can no longer register during runtime, so extract the `ui/` from the plugin zip `~/.config/calibre/plugins/bookedit_ide/ui/< content hash >/` and load with `file://`; The page blocks all non-local network requests.
*   **Main thread execution**: bookedit operations involve Qt controls, and scripts run on the Qt main thread; `app.sleep()` handles the event loop while waiting.
*   **Script error isolation**: exceptions are caught and translated into Chinese prompts (e.g., "Name error:... Please check if the function name is spelled correctly), while keeping the full traceback; `sys.exit()` does not exit the editor.

## Testing

```bash
# Virtual display required (when no desktop environment is available)
Xvfb:99 -screen 0 1280x800x24 &
export DISPLAY=:99
export QTWEBENGINE_CHROMIUM_FLAGS="--no-sandbox --disable-gpu"

calibre-debug -e tests/e2e_bookedit.py -- /tmp/testbook.epub   # 49 项
calibre-debug -e tests/e2e_ide_ui.py  -- /tmp/testbook.epub   # 43 项

# dialog function (QT_QPA_PLATFORM=offscreen is sufficient, no monitor needed)
QT_QPA_PLATFORM=offscreen calibre-debug -e tests/unit_dialog.py

# toc directory editing function (using a temporary EPUB container, no need for display/main window)
calibre-debug -e tests/unit_toc.py
```

The test will actually open EPUB in bookedit, call various namespace functions, and drive the IDE window to complete: library rendering, document panel, `book.` member completion, prefix completion, running scripts, error scripts, element picking (simulating clicking the bookedit toolbar button), review panel actions, and user functions to save/call/delete.

## Known limitations

*   Element pickup depends on Qt event filters: controls that do not go through Qt mouse events (such as preview page content rendered by QWebEngine) cannot be picked up; only controls from the Qt control tree can be picked up.
*   Scripts are executed synchronously on the main GUI thread, and the interface will not respond during long computations; Use it when waiting for interface changes `app.sleep()`。
*   Time-consuming operations such as subset of `polish.*` fonts may last several seconds.
*   The frontend completion list can display up to 90 items at a time (sorted by prefix match).
