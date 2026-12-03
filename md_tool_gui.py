"""文渡 DocFerry（图形界面）。

复用 convert_doc.py 的转换逻辑，支持多文件、拖拽、进度与结果展示。
"""

import ctypes
import os
import pathlib
import queue
import sys
import threading
import time
import tkinter as tk
import warnings
from tkinter import filedialog, messagebox, ttk

warnings.filterwarnings("ignore")

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD

    BaseWindow = TkinterDnD.Tk
    HAS_DND = True
except ImportError:  # 拖拽库缺失时退化为点击选择，不影响转换
    BaseWindow = tk.Tk
    DND_FILES = None
    HAS_DND = False

APP_TITLE = "文渡 DocFerry"
BG = "#eef2f7"
CARD = "#ffffff"
BORDER = "#c9d5e4"
INK = "#22303f"
MUTED = "#6b7a8c"
ACCENT = "#2563eb"
SUCCESS = "#16803c"
FAILURE = "#c62828"

FILE_TYPES = [
    (
        "支持的文档",
        "*.pdf *.docx *.doc *.xlsx *.xls *.pptx *.ppt *.html *.htm *.csv "
        "*.json *.xml *.txt *.md *.epub *.zip *.msg *.ipynb *.jpg *.jpeg *.png",
    ),
    ("所有文件", "*.*"),
]

MAX_PREVIEW_CHARS = 200_000

PREVIEW_STYLE = """
body { margin: 24px 36px; background: #ffffff; color: #1f2937;
       font-family: "Microsoft YaHei UI"; font-size: 14px; line-height: 1.6; }
h1 { font-size: 24px; margin: 16px 0 10px 0; padding-bottom: 6px; border-bottom: 1px solid #e5e7eb; }
h2 { font-size: 20px; margin: 16px 0 8px 0; }
h3 { font-size: 16px; margin: 14px 0 6px 0; }
p { margin: 8px 0; }
ul { margin: 8px 0 8px 24px; }
ol { margin: 8px 0 8px 24px; }
li { margin: 3px 0; }
table { border: 1px solid #d1d5db; margin: 10px 0; }
th { background: #f3f4f6; border: 1px solid #d1d5db; padding: 5px 8px; font-weight: bold; }
td { border: 1px solid #d1d5db; padding: 5px 8px; }
blockquote { margin: 10px 0; padding: 6px 12px; border-left: 4px solid #93c5fd; background: #f5f9ff; color: #475569; }
pre { background: #f6f8fa; border: 1px solid #e5e7eb; padding: 10px; margin: 10px 0; font-family: Consolas; font-size: 12px; }
code { font-family: Consolas; background: #f3f4f6; }
a { color: #2563eb; }
hr { border-top: 1px solid #e5e7eb; margin: 16px 0; }
"""

PREVIEW_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<base href="__BASE__">
<style>__STYLE__</style>
</head>
<body>__BODY__</body>
</html>"""


class App:
    def __init__(self, root):
        self.root = root
        self.rows = {}  # treeview iid -> {path, status, output}
        self.path_index = {}  # 小写绝对路径 -> iid，用于去重和更新
        self.queue = queue.Queue()
        self.running = False
        self.drop_labels = []

        self._setup_window()
        self._setup_style()
        self._build_ui()
        self._enable_drop()
        self._poll_queue()

    # ---------- 界面搭建 ----------

    def _setup_window(self):
        self.root.title(APP_TITLE)
        self.root.configure(bg=BG)
        self.root.geometry(self._centered_geometry(920, 700))
        self.root.minsize(780, 580)
        self.root.option_add("*Font", ("Microsoft YaHei UI", 10))

    @staticmethod
    def _centered_geometry(width, height):
        screen_width, screen_height = 1920, 1080
        try:
            user32 = ctypes.windll.user32
            screen_width, screen_height = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
        except Exception:
            pass
        x = max((screen_width - width) // 2, 0)
        y = max((screen_height - height) // 3, 0)
        return f"{width}x{height}+{x}+{y}"

    def _setup_style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".", font=("Microsoft YaHei UI", 10), background=BG, foreground=INK)
        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=CARD)
        style.configure("TLabel", background=BG, foreground=INK)
        style.configure("Muted.TLabel", background=BG, foreground=MUTED, font=("Microsoft YaHei UI", 9))
        style.configure("Title.TLabel", background=BG, foreground=INK, font=("Microsoft YaHei UI", 16, "bold"))
        style.configure("Status.TLabel", background=BG, foreground=MUTED, font=("Microsoft YaHei UI", 9))
        style.configure("TCheckbutton", background=BG, foreground=INK)
        style.configure("TRadiobutton", background=BG, foreground=INK)
        style.configure("TEntry", fieldbackground=CARD, padding=4)
        style.configure("TButton", padding=(14, 6), background="#f7f9fc", bordercolor=BORDER, focusthickness=0)
        style.map("TButton", background=[("active", "#e8eef8")])
        style.configure(
            "Accent.TButton",
            padding=(22, 9),
            background=ACCENT,
            foreground="#ffffff",
            font=("Microsoft YaHei UI", 10, "bold"),
            bordercolor=ACCENT,
        )
        style.map(
            "Accent.TButton",
            background=[("disabled", "#9db8e8"), ("active", "#1d4ed8")],
            foreground=[("disabled", "#f2f5fb")],
        )
        style.configure(
            "Treeview",
            background=CARD,
            fieldbackground=CARD,
            foreground=INK,
            rowheight=28,
            borderwidth=1,
            bordercolor=BORDER,
        )
        style.configure("Treeview.Heading", font=("Microsoft YaHei UI", 9, "bold"), background="#f2f5fa", padding=6)
        style.map("Treeview", background=[("selected", "#dbeafe")], foreground=[("selected", INK)])
        style.configure(
            "Horizontal.TProgressbar",
            troughcolor="#e2e8f0",
            background=ACCENT,
            bordercolor="#e2e8f0",
            lightcolor=ACCENT,
            darkcolor=ACCENT,
            thickness=10,
        )

    def _build_ui(self):
        outer = ttk.Frame(self.root, padding=(18, 14, 18, 12))
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(4, weight=1)

        header = ttk.Frame(outer)
        header.grid(row=0, column=0, sticky="ew")
        ttk.Label(header, text=APP_TITLE, style="Title.TLabel").pack(side="left")
        ttk.Label(
            header,
            text="批量把 PDF / Office / 网页等文件转换为 Markdown",
            style="Muted.TLabel",
        ).pack(side="left", padx=(12, 0), pady=(6, 0))

        self._build_drop_zone(outer)
        self._build_toolbar(outer)
        self._build_output_row(outer)
        self._build_file_list(outer)
        self._build_progress(outer)
        self._build_log(outer)
        self._build_footer(outer)

    def _build_drop_zone(self, parent):
        zone = tk.Frame(parent, bg=CARD, highlightthickness=2, highlightbackground=BORDER, cursor="hand2")
        zone.grid(row=1, column=0, sticky="ew", pady=(14, 10))
        zone.bind("<Button-1>", lambda _event: self._choose_files())

        title = tk.Label(
            zone,
            text="将文件拖到这里" if HAS_DND else "点击选择要转换的文件",
            bg=CARD,
            fg=INK,
            font=("Microsoft YaHei UI", 13, "bold"),
            cursor="hand2",
        )
        title.pack(pady=(14, 2))
        hint = tk.Label(
            zone,
            text="或点击本区域选择文件 · 支持 PDF / Word / Excel / PPT / HTML / CSV / 图片 等"
            if HAS_DND
            else "支持 PDF / Word / Excel / PPT / HTML / CSV / 图片 等",
            bg=CARD,
            fg=MUTED,
            font=("Microsoft YaHei UI", 9),
            cursor="hand2",
        )
        hint.pack(pady=(0, 14))

        for widget in (zone, title, hint):
            widget.bind("<Button-1>", lambda _event: self._choose_files())
            widget.bind("<Enter>", lambda _event: zone.configure(highlightbackground=ACCENT))
            widget.bind("<Leave>", lambda _event: zone.configure(highlightbackground=BORDER))
            self.drop_labels.append(widget)

    def _build_toolbar(self, parent):
        bar = ttk.Frame(parent)
        bar.grid(row=2, column=0, sticky="ew", pady=(0, 6))

        add_button = ttk.Button(bar, text="添加文件", command=self._choose_files)
        remove_button = ttk.Button(bar, text="移除选中", command=self._remove_selected)
        clear_button = ttk.Button(bar, text="清空列表", command=self._clear_files)
        add_button.pack(side="left")
        remove_button.pack(side="left", padx=(8, 0))
        clear_button.pack(side="left", padx=(8, 0))
        self.edit_buttons = [add_button, remove_button, clear_button]

    def _build_output_row(self, parent):
        bar = ttk.Frame(parent)
        bar.grid(row=3, column=0, sticky="ew", pady=(0, 8))

        self.out_mode = tk.StringVar(value="source")
        self.out_dir = tk.StringVar()
        ttk.Label(bar, text="输出位置", style="Muted.TLabel").pack(side="left", padx=(2, 10))
        ttk.Radiobutton(
            bar, text="源文件目录", value="source", variable=self.out_mode, command=self._sync_out_dir_state
        ).pack(side="left")
        ttk.Radiobutton(
            bar, text="指定目录", value="custom", variable=self.out_mode, command=self._sync_out_dir_state
        ).pack(side="left", padx=(10, 0))
        self.out_entry = ttk.Entry(bar, textvariable=self.out_dir, state="disabled")
        self.out_entry.pack(side="left", fill="x", expand=True, padx=(10, 6))
        self.out_browse = ttk.Button(bar, text="浏览…", command=self._choose_output_dir, state="disabled")
        self.out_browse.pack(side="left")

    def _build_file_list(self, parent):
        frame = ttk.Frame(parent)
        frame.grid(row=4, column=0, sticky="nsew")
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

        columns = ("file", "status", "output")
        self.tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="extended")
        self.tree.heading("file", text="文件")
        self.tree.heading("status", text="状态")
        self.tree.heading("output", text="输出 Markdown 路径")
        self.tree.column("file", width=240, anchor="w")
        self.tree.column("status", width=80, anchor="center", stretch=False)
        self.tree.column("output", width=520, anchor="w")
        self.tree.grid(row=0, column=0, sticky="nsew")

        y_scroll = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll = ttk.Scrollbar(frame, orient="horizontal", command=self.tree.xview)
        x_scroll.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        self.tree.tag_configure("ok", foreground=SUCCESS)
        self.tree.tag_configure("bad", foreground=FAILURE)
        self.tree.tag_configure("busy", foreground=ACCENT)

        self.tree.bind("<Double-1>", lambda _event: self._preview_selected())
        self.tree.bind("<Delete>", lambda _event: self._remove_selected())
        self.tree.bind("<Button-3>", self._show_context_menu)

        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_command(label="预览 Markdown", command=self._preview_selected)
        self.menu.add_command(label="用默认程序打开", command=self._open_selected_output)
        self.menu.add_command(label="打开所在文件夹", command=self._open_selected_folder)
        self.menu.add_command(label="复制路径", command=self._copy_selected_path)
        self.menu.add_separator()
        self.menu.add_command(label="从列表移除", command=self._remove_selected)

    def _build_progress(self, parent):
        frame = ttk.Frame(parent)
        frame.grid(row=5, column=0, sticky="ew", pady=(10, 6))
        frame.columnconfigure(0, weight=1)

        self.status_label = ttk.Label(frame, text="就绪：请添加文件", style="Status.TLabel")
        self.status_label.grid(row=0, column=0, sticky="w", pady=(0, 4))

        self.progress = ttk.Progressbar(frame, mode="determinate", maximum=100)
        self.progress.grid(row=1, column=0, sticky="ew")

    def _build_log(self, parent):
        frame = ttk.Frame(parent)
        frame.grid(row=6, column=0, sticky="ew")
        frame.columnconfigure(0, weight=1)

        ttk.Label(frame, text="日志", style="Muted.TLabel").grid(row=0, column=0, sticky="w", pady=(4, 2))
        self.log = tk.Text(
            frame,
            height=6,
            bg="#1e293b",
            fg="#e2e8f0",
            insertbackground="#e2e8f0",
            relief="flat",
            font=("Consolas", 9),
            padx=10,
            pady=8,
            wrap="word",
            state="disabled",
        )
        self.log.grid(row=1, column=0, sticky="ew")
        log_scroll = ttk.Scrollbar(frame, orient="vertical", command=self.log.yview)
        log_scroll.grid(row=1, column=1, sticky="ns")
        self.log.configure(yscrollcommand=log_scroll.set)

    def _build_footer(self, parent):
        footer = ttk.Frame(parent)
        footer.grid(row=7, column=0, sticky="ew", pady=(10, 0))
        ttk.Label(
            footer,
            text="提示：双击文件行可在工具内预览；右键可用默认程序打开、定位文件夹或复制路径。",
            style="Muted.TLabel",
        ).pack(side="left")
        self.start_button = ttk.Button(footer, text="开始转换", style="Accent.TButton", command=self._start)
        self.start_button.pack(side="right")
        self.preview_button = ttk.Button(footer, text="预览所选", command=self._preview_selected)
        self.preview_button.pack(side="right", padx=(0, 8))

    def _enable_drop(self):
        if not HAS_DND:
            return
        for widget in [self.root, *self.drop_labels]:
            try:
                widget.drop_target_register(DND_FILES)
                widget.dnd_bind("<<Drop>>", self._on_drop)
            except Exception:
                pass

    # ---------- 文件选择 ----------

    def _choose_files(self):
        paths = filedialog.askopenfilenames(title="选择要转换的文件", filetypes=FILE_TYPES)
        self._add_paths(paths)

    def _on_drop(self, event):
        try:
            paths = self.root.tk.splitlist(event.data)
        except Exception:
            paths = [event.data]
        self._add_paths(paths)

    def _add_paths(self, paths):
        if self.running:
            return
        added = 0
        skipped = 0
        for raw in paths:
            path = os.path.abspath(str(raw).strip().strip("{}"))
            if not os.path.isfile(path):
                skipped += 1
                continue
            if path.lower() in self.path_index:
                continue
            iid = self.tree.insert("", "end", values=(os.path.basename(path), "待转换", "—"))
            self.rows[iid] = {"path": path, "status": "待转换", "output": None}
            self.path_index[path.lower()] = iid
            added += 1

        if added:
            self._set_status(f"已添加 {added} 个文件，共 {len(self.rows)} 个待转换")
        elif skipped:
            self._set_status("未添加文件：请拖入文件而不是文件夹")

    def _remove_selected(self):
        if self.running:
            return
        for iid in self.tree.selection():
            row = self.rows.pop(iid, None)
            if row:
                self.path_index.pop(row["path"].lower(), None)
            self.tree.delete(iid)
        self._set_status(f"当前共 {len(self.rows)} 个文件")

    def _clear_files(self):
        if self.running:
            return
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        self.rows.clear()
        self.path_index.clear()
        self.progress["value"] = 0
        self._set_status("列表已清空")

    def _choose_output_dir(self):
        directory = filedialog.askdirectory(title="选择 Markdown 输出目录")
        if directory:
            self.out_dir.set(os.path.normpath(directory))

    # ---------- 转换 ----------

    def _start(self):
        if self.running:
            return
        if not self.rows:
            messagebox.showinfo(APP_TITLE, "请先添加要转换的文件。")
            return

        out_dir = None
        if self.out_mode.get() == "custom":
            out_dir = self.out_dir.get().strip()
            if not out_dir:
                messagebox.showwarning(APP_TITLE, "请选择 Markdown 输出目录。")
                return
            try:
                os.makedirs(out_dir, exist_ok=True)
            except Exception as exc:
                messagebox.showerror(APP_TITLE, f"无法创建输出目录：{exc}")
                return

        jobs = [row["path"] for row in self.rows.values()]
        for iid, row in self.rows.items():
            row["status"], row["output"] = "待转换", None
            self.tree.item(iid, values=(os.path.basename(row["path"]), "待转换", "—"), tags=())

        self.running = True
        self.progress["value"] = 0
        self._set_edit_enabled(False)
        self.start_button.state(["disabled"])
        self._set_status(f"正在准备转换引擎，共 {len(jobs)} 个文件…")
        self._append_log(f"===== 开始转换 {len(jobs)} 个文件 =====")

        threading.Thread(target=self._worker, args=(jobs, out_dir), daemon=True).start()

    def _worker(self, jobs, out_dir):
        started = time.time()
        try:
            from convert_doc import convert_file
        except Exception as exc:
            self.queue.put(("fatal", f"无法加载转换引擎（markitdown）：{exc}"))
            return

        success = failed = 0
        reserved = set()
        for index, path in enumerate(jobs, start=1):
            name = os.path.basename(path)
            self.queue.put(("progress", (index - 1) / len(jobs), f"正在转换 {index}/{len(jobs)}：{name}"))
            self.queue.put(("row", path, "转换中", "—"))
            try:
                target = self._unique_output(path, out_dir, reserved)
                output = convert_file(path, target)
                success += 1
                self.queue.put(("row", path, "成功", output))
                self.queue.put(("log", f"成功：{name}  →  {output}"))
            except Exception as exc:
                failed += 1
                self.queue.put(("row", path, "失败", "—"))
                self.queue.put(("log", f"失败：{name}  原因：{exc}"))
            self.queue.put(("progress", index / len(jobs), ""))

        self.queue.put(("done", success, failed, time.time() - started))

    @staticmethod
    def _unique_output(path, out_dir, reserved):
        """指定输出目录时避免同名文件互相覆盖。"""
        if not out_dir:
            return None
        stem = os.path.splitext(os.path.basename(path))[0]
        target = os.path.join(out_dir, stem + ".md")
        counter = 2
        while target.lower() in reserved:
            target = os.path.join(out_dir, f"{stem} ({counter}).md")
            counter += 1
        reserved.add(target.lower())
        return target

    def _poll_queue(self):
        try:
            while True:
                message = self.queue.get_nowait()
                self._handle_message(message)
        except queue.Empty:
            pass
        self.root.after(100, self._poll_queue)

    def _handle_message(self, message):
        kind = message[0]
        if kind == "row":
            _, path, status, output = message
            self._update_row(path, status, output)
        elif kind == "progress":
            _, value, text = message
            self.progress["value"] = value * 100
            if text:
                self._set_status(text)
        elif kind == "log":
            self._append_log(message[1])
        elif kind == "done":
            _, success, failed, elapsed = message
            self.running = False
            self._set_edit_enabled(True)
            self.start_button.state(["!disabled"])
            self.progress["value"] = 100
            self._set_status(f"转换完成：成功 {success} 个，失败 {failed} 个，用时 {elapsed:.1f} 秒")
            self._append_log(f"===== 完成：成功 {success}，失败 {failed}，用时 {elapsed:.1f} 秒 =====")
            if failed:
                messagebox.showwarning(APP_TITLE, f"{failed} 个文件转换失败，详细原因见下方日志。")
        elif kind == "fatal":
            self.running = False
            self._set_edit_enabled(True)
            self.start_button.state(["!disabled"])
            self._set_status("转换引擎加载失败")
            self._append_log(message[1])
            messagebox.showerror(APP_TITLE, message[1])

    def _update_row(self, path, status, output):
        iid = self.path_index.get(path.lower())
        if not iid:
            return
        row = self.rows[iid]
        row["status"] = status
        if output and output != "—":
            row["output"] = output
        tag = {"成功": "ok", "失败": "bad", "转换中": "busy"}.get(status, "")
        shown = row["output"] if row["output"] else "—"
        self.tree.item(iid, values=(os.path.basename(path), status, shown), tags=(tag,))
        self.tree.see(iid)

    # ---------- 结果操作 ----------

    def _selected_row(self):
        selection = self.tree.selection()
        if not selection:
            return None
        return self.rows.get(selection[0])

    def _preview_selected(self):
        row = self._selected_row()
        if not row:
            messagebox.showinfo(APP_TITLE, "请先在列表中选择一个文件。")
            return
        if not row["output"] or not os.path.exists(row["output"]):
            messagebox.showinfo(APP_TITLE, "该文件还没有生成 Markdown，请先转换。")
            return
        PreviewWindow(self.root, row["output"])

    def _open_selected_output(self):
        row = self._selected_row()
        if not row or not row["output"] or not os.path.exists(row["output"]):
            messagebox.showinfo(APP_TITLE, "该文件还没有生成 Markdown。")
            return
        self._startfile(row["output"])

    def _open_selected_folder(self):
        row = self._selected_row()
        if not row or not row["output"] or not os.path.exists(row["output"]):
            messagebox.showinfo(APP_TITLE, "该文件还没有生成 Markdown。")
            return
        self._startfile(os.path.dirname(row["output"]))

    @staticmethod
    def _startfile(path):
        try:
            os.startfile(path)
        except OSError as exc:
            messagebox.showerror(APP_TITLE, f"打开失败：{exc}")

    def _copy_selected_path(self):
        row = self._selected_row()
        if not row or not row["output"]:
            messagebox.showinfo(APP_TITLE, "该文件还没有生成 Markdown。")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(row["output"])
        self._set_status("路径已复制到剪贴板")

    def _show_context_menu(self, event):
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        if iid not in self.tree.selection():
            self.tree.selection_set(iid)
        self.menu.tk_popup(event.x_root, event.y_root)

    def _sync_out_dir_state(self):
        custom = self.out_mode.get() == "custom"
        self.out_entry.configure(state="normal" if custom else "disabled")
        self.out_browse.configure(state="normal" if custom else "disabled")

    def _set_edit_enabled(self, enabled):
        for button in self.edit_buttons:
            button.state(["!disabled"] if enabled else ["disabled"])

    # ---------- 状态与日志 ----------

    def _set_status(self, text):
        self.status_label.configure(text=text)

    def _append_log(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")


class PreviewWindow(tk.Toplevel):
    """工具内的 Markdown 预览窗口：渲染成类似文档的 HTML 页面。"""

    def __init__(self, master, path):
        super().__init__(master)
        self.path = path
        self.viewer = None
        self.raw_content = ""
        self.title(f"预览 - {os.path.basename(path)}")
        self.configure(bg=BG)
        self.minsize(680, 500)
        width, height = 1000, 740
        x = max((self.winfo_screenwidth() - width) // 2, 0)
        y = max((self.winfo_screenheight() - height) // 3, 0)
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.bind("<Escape>", lambda _event: self.destroy())

        head = ttk.Frame(self, padding=(16, 12, 16, 8))
        head.pack(fill="x")
        head.columnconfigure(0, weight=1)
        ttk.Label(head, text=path, style="Muted.TLabel", wraplength=560).grid(row=0, column=0, sticky="w")

        actions = ttk.Frame(head)
        actions.grid(row=0, column=1, sticky="ne")
        ttk.Button(actions, text="用默认程序打开", command=self._open_external).pack(side="left")
        ttk.Button(actions, text="复制原文", command=self._copy_all).pack(side="left", padx=(8, 0))
        ttk.Button(actions, text="关闭", command=self.destroy).pack(side="left", padx=(8, 0))

        self.body = ttk.Frame(self, padding=(16, 0, 16, 14))
        self.body.pack(fill="both", expand=True)
        self._load()

    def _load(self):
        try:
            with open(self.path, "r", encoding="utf-8", errors="replace") as handle:
                content = handle.read(MAX_PREVIEW_CHARS + 1)
        except OSError as exc:
            content = f"无法读取文件：{exc}"
        truncated = len(content) > MAX_PREVIEW_CHARS
        if truncated:
            content = content[:MAX_PREVIEW_CHARS]
        self.raw_content = content
        self._render(content, truncated)

    def _render(self, content, truncated):
        try:
            import markdown as markdown_lib
            from tkinterweb import HtmlFrame

            body_html = markdown_lib.markdown(
                content, extensions=["tables", "fenced_code", "sane_lists"]
            )
            base_url = pathlib.Path(os.path.dirname(self.path)).as_uri() + "/"
        except Exception:
            self._show_plain(content, truncated)
            return

        note = (
            "\n<p style=\"color:#6b7280;font-size:12px;\">（文件较大，仅预览前 20 万字符）</p>"
            if truncated
            else ""
        )
        document = (
            PREVIEW_TEMPLATE.replace("__BASE__", base_url)
            .replace("__STYLE__", PREVIEW_STYLE)
            .replace("__BODY__", body_html + note)
        )
        try:
            viewer = HtmlFrame(
                self.body,
                messages_enabled=False,
                horizontal_scrollbar="auto",
                images_enabled=True,
                ignore_invalid_images=True,
            )
            viewer.pack(fill="both", expand=True)
            viewer.load_html(document, base_url=base_url)
            self.viewer = viewer
        except Exception:
            self._show_plain(content, truncated)

    def _show_plain(self, content, truncated):
        if self.viewer is not None:
            self.viewer.destroy()
            self.viewer = None

        wrapper = ttk.Frame(self.body)
        wrapper.pack(fill="both", expand=True)
        text = tk.Text(
            wrapper,
            wrap="word",
            bg=CARD,
            fg=INK,
            relief="flat",
            padx=16,
            pady=12,
            font=("Microsoft YaHei UI", 10),
        )
        text.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(wrapper, orient="vertical", command=text.yview)
        scroll.pack(side="right", fill="y")
        text.configure(yscrollcommand=scroll.set)
        text.insert("end", "预览组件不可用，以下为 Markdown 原文：\n\n" + content)
        if truncated:
            text.insert("end", "\n\n（文件较大，仅预览前 20 万字符）")
        text.configure(state="disabled")

    def _open_external(self):
        try:
            os.startfile(self.path)
        except OSError as exc:
            messagebox.showerror(APP_TITLE, f"打开失败：{exc}", parent=self)

    def _copy_all(self):
        self.clipboard_clear()
        self.clipboard_append(self.raw_content)


def main():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = BaseWindow()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
