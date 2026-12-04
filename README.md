# 文渡 DocFerry

[简体中文](#文渡-docferry) · [English](#english)

把 PDF、Office 文档、网页等文件批量转换为 Markdown 的 Windows 桌面工具。转换内核基于 Microsoft 开源的 [markitdown](https://github.com/microsoft/markitdown)，在其之上提供图形界面、拖拽、批量转换、进度反馈、结果路径展示和内置排版预览。

| 项目 | 说明 |
|---|---|
| 当前版本 | 1.2.0 |
| 运行环境 | Windows 10/11 x64，Python 3.12 |
| 界面 | tkinter / ttk，支持文件拖拽（tkinterdnd2） |
| 转换内核 | markitdown 0.1.7 |
| 预览 | Python-Markdown + tkinterweb（内嵌 HTML 渲染，不打开浏览器） |
| 安装包 | Inno Setup 6，按当前用户安装，无需管理员权限 |

---

## 功能

| 功能 | 说明 |
|---|---|
| 文件选择 | 拖拽到窗口，或点击选择文件，支持多文件批量 |
| 输出位置 | 默认与源文件同目录；也可统一输出到指定目录 |
| 同名保护 | 指定目录时自动生成 `文件名 (2).md`，避免互相覆盖 |
| 转换进度 | 逐文件状态（待转换 / 转换中 / 成功 / 失败）、整体进度条、成功失败统计与耗时 |
| 结果路径 | 列表直接显示生成的 Markdown 完整路径 |
| 内置预览 | 双击文件行或点「预览所选」，按文档样式预览（标题、表格、图片、代码块等） |
| 结果操作 | 用默认程序打开、打开所在文件夹、复制路径 |
| 日志 | 每个文件的成功/失败原因逐条记录 |
| 稳定性 | 转换在后台线程执行，界面不冻结；单文件失败不影响整批 |

---

## 目录结构

```
Convert_MarkItDown_Tool/
├── md_tool_gui.py          # 图形界面主程序（含预览窗口）
├── convert_doc.py          # 转换逻辑，命令行与 GUI 共用
├── 文渡.bat                 # 免安装启动 GUI（使用本目录 .venv）
├── md_tool.bat             # 命令行/拖拽用法入口
├── requirements.txt        # 锁定版本的依赖清单
├── 使用指南.txt             # 简要使用说明
├── packaging/
│   ├── DocFerry.spec       # PyInstaller 打包配置
│   ├── installer.iss       # Inno Setup 安装包脚本
│   ├── build.ps1           # 一键打包（exe + 安装包）
│   ├── version_info.txt    # exe 文件属性
│   ├── app.ico             # 应用图标
│   └── ChineseSimplified.isl
├── dist/                   # 打包产物（不入库）
└── installer_output/       # 安装包产物（不入库）
```

---

## 快速开始（源码运行）

1. 安装 Python 3.12（`winget install -e --id Python.Python.3.12`），确认 `python --version` 正常。
2. 进入项目目录并安装依赖：

```powershell
cd C:\CRMTools\Convert_MarkItDown_Tool
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

目录中已带 `.venv` 时可直接使用；没有则先创建：

```powershell
python -m venv .venv
```

3. 启动方式任选：

| 方式 | 命令 |
|---|---|
| 图形界面 | 双击 `文渡.bat`，或 `.venv\Scripts\pythonw.exe md_tool_gui.py` |
| 命令行 | `md_tool.bat "文件名.pdf"` |
| Python 直接调用 | `.venv\Scripts\python.exe convert_doc.py "文件名.pdf"` |

命令行模式下默认在源文件同目录生成同名 `.md`。

---

## 使用说明

1. **添加文件**：把文件拖进窗口，或点「添加文件」；支持一次添加多个。
2. **选择输出位置**：默认「源文件目录」；也可选「指定目录」并浏览。
3. **开始转换**：点「开始转换」，列表逐行显示状态，底部显示整体进度与耗时。
4. **查看结果**：成功行会显示完整 Markdown 路径；双击该行在工具内预览。
5. **后续操作**：右键可「用默认程序打开」「打开所在文件夹」「复制路径」；工具内预览窗口同样支持打开原文与复制原文。

---

## 支持的格式

GUI 的文件选择器覆盖以下扩展名，实际能力取决于 markitdown 0.1.7：

| 类别 | 扩展名 |
|---|---|
| 文档 | `.pdf` `.docx` `.doc` `.pptx` `.ppt` `.epub` |
| 表格 | `.xlsx` `.xls` `.csv` |
| 网页/文本 | `.html` `.htm` `.json` `.xml` `.txt` `.md` `.ipynb` |
| 邮件/压缩 | `.msg` `.zip` |
| 图片 | `.jpg` `.jpeg` `.png` |
| 其他 | 「所有文件」可选任意文件，无法识别的格式会按纯文本尝试提取 |

说明：

- 仅支持本地文件，不处理网址链接。
- 音频/视频转换依赖 ffmpeg 与语音识别能力，当前环境未内置 ffmpeg，音频文件通常只能得到元数据或空内容。
- 扫描版 PDF 若没有文字层，转换结果会很少或为空，不含 OCR。

---

## 输出规则

- 默认输出：与源文件同目录、同名的 `.md`，UTF-8 编码，已存在则覆盖。
- 指定目录：同名文件自动追加 ` (2)`、` (3)` 等序号，不覆盖同批次其他文件。
- 转换失败不会生成文件，失败原因写入界面日志。

---

## 预览说明

- 预览内容为**已生成的 Markdown**，不是源文件。
- 使用 Python-Markdown 转为 HTML 后由 tkinterweb 渲染，显示效果接近普通文档网页：标题、段落、列表、引用、代码块、表格、图片。
- 单个文件最多预览前 20 万字符，超出部分会提示。
- 渲染组件不可用时自动降级为 Markdown 原文显示，不会白屏。
- 复杂语法（mermaid、内嵌 HTML/JS、脚注等）按原文或有限样式显示；链接仅高亮，不在预览内跳转。

---

## 打包与安装

云端打包：仓库已配置 GitHub Actions（`.github/workflows/build.yml`）。

- 手动触发 `Build Windows Package`：在 Actions 页运行，产物为 `DocFerry-Setup-*` 与 `DocFerry-Portable-*` 两个 artifact
- 推送 `v*` 标签（如 `v1.2.1`）：自动构建并创建 Release，上传 ASCII 命名的安装包与 `SHA256SUMS.txt`
- 标签版本必须与 `packaging/installer.iss` 中的 `MyAppVersion` 一致，否则构建会失败并提示

打包脚本：`packaging\build.ps1`，执行后会生成：

| 产物 | 路径 |
|---|---|
| 绿色版程序 | `dist\DocFerry\DocFerry.exe`（需连同 `_internal` 目录一起拷贝） |
| 安装包 | `installer_output\文渡DocFerry_安装包_v1.2.0.exe` |

打包环境要求：

- PyInstaller 已包含在 requirements 中
- Inno Setup 6（`winget install --id JRSoftware.InnoSetup`）

安装包行为：

- 按当前用户安装到 `%LOCALAPPDATA%\Programs\DocFerry`，无需管理员权限
- 创建开始菜单项与桌面快捷方式
- 从「设置 → 应用」或开始菜单卸载，卸载后不留程序文件与快捷方式

---

## 技术栈

| 组件 | 用途 |
|---|---|
| Python 3.12 | 运行时 |
| tkinter / ttk | 主界面与预览窗口外壳 |
| tkinterdnd2 | 文件拖拽 |
| markitdown 0.1.7 | 文档转 Markdown 内核 |
| Python-Markdown | 预览时 Markdown 转 HTML |
| tkinterweb | 内嵌 HTML 渲染 |
| PyInstaller | 打包 exe（onedir） |
| Inno Setup 6 | 制作安装包 |

---

## 已知限制

- markitdown 对无法识别的文件会按纯文本「成功」输出，结果可能是乱码或空内容。
- 扫描版 PDF 无文字层时无法提取正文，当前不提供 OCR。
- 预览是轻量渲染，不等同于浏览器；复杂排版可能与编辑器显示有差异。
- 大文件转换耗时较长，预览只渲染前 20 万字符。
- 安装包未做代码签名，部分杀毒软件可能对 PyInstaller 生成的 exe 报警，需要手动放行或后续补充签名。

---

## 版本记录

| 版本 | 变更 |
|---|---|
| 1.2.0 | 预览改为 HTML 文档渲染（表格、图片、代码块排版），新增 markdown / tkinterweb 依赖 |
| 1.1.0 | 新增工具内 Markdown 预览、预览按钮与右键入口 |
| 1.0.0 | 图形界面、批量转换、拖拽、安装包与卸载流程 |

---

## 二次开发

- 转换核心：`convert_doc.convert_file(input_file, output_file=None) -> str`，命令行与 GUI 共用。
- 界面逻辑：`md_tool_gui.App`；预览窗口：`md_tool_gui.PreviewWindow`。
- 新增 Python 依赖时：安装后更新 `requirements.txt`；若依赖带数据/二进制文件，需要在 `packaging\DocFerry.spec` 中补充 `collect_data_files` / `collect_submodules`。
- 发版时同步修改：`packaging\installer.iss` 的 `MyAppVersion`、`VersionInfoVersion`，以及 `packaging\version_info.txt`。
- 重新打包：运行 `packaging\build.ps1`。

---

## English

**DocFerry** is a Windows desktop tool that batch-converts PDF, Office documents, web pages, and other files into Markdown. It is built on Microsoft's open-source [markitdown](https://github.com/microsoft/markitdown) and adds a GUI with drag-and-drop, batch conversion, progress feedback, output paths, and an in-app rendered preview.

### Features

- Add files by drag-and-drop or file picker; convert multiple files in one run
- Output next to each source file (default) or into a chosen folder, with automatic ` (2)`, ` (3)` suffixes to avoid overwriting
- Per-file status (pending / converting / done / failed), overall progress, success/failure counts and elapsed time
- Full path of every generated Markdown file shown in the list
- Built-in preview rendered like a document (headings, paragraphs, lists, tables, images, code blocks) without opening a browser
- Open with the default app, open the containing folder, copy the path
- Per-file log with failure reasons; conversion runs on a worker thread so the UI stays responsive

### Quick start

```powershell
cd C:\CRMTools\Convert_MarkItDown_Tool
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Launch the GUI by double-clicking `文渡.bat`, or run `.venv\Scripts\pythonw.exe md_tool_gui.py`.

Command line: `md_tool.bat "file.pdf"` or `.venv\Scripts\python.exe convert_doc.py "file.pdf"`.

### Supported formats

PDF, DOC/DOCX, XLS/XLSX, PPT/PPTX, HTML, CSV, JSON, XML, TXT, MD, EPUB, ZIP, MSG, IPYNB and images. Unrecognized files fall back to plain-text extraction. Local files only; no OCR for scanned PDFs; audio/video conversion needs ffmpeg.

### Build

Run `packaging\build.ps1` to produce:

- `dist\DocFerry\DocFerry.exe` (portable, keep the `_internal` folder together)
- `installer_output\文渡DocFerry_安装包_v1.2.0.exe`

Requirements: PyInstaller (already in `requirements.txt`) and Inno Setup 6 (`winget install --id JRSoftware.InnoSetup`). The installer is per-user, requires no administrator rights, and creates Start Menu and desktop shortcuts plus an uninstall entry.

### Notes and limitations

- The preview is limited to the first 200,000 characters and uses a lightweight HTML renderer; complex Markdown (mermaid, embedded HTML/JS) may appear as raw text.
- markitdown may report "success" for unrecognized files while producing empty or garbled output.
- The executable and installer are not code-signed; some antivirus tools may warn about PyInstaller binaries.
