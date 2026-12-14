"""Tkinter interface for the Huffman and LZ77 course project."""

from concurrent.futures import ThreadPoolExecutor
from math import log2
from pathlib import Path
import sys
from time import perf_counter
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import combined
import huffman
import lz77
from frequency import count_bytes


CODECS = {
    "哈夫曼": (huffman, ".huf"),
    "LZ77": (lz77, ".lz"),
    "LZ77 + 哈夫曼": (combined, ".lzh"),
}

BG = "#f6f6f6"
PAPER = "#ffffff"
INK = "#252729"
MUTED = "#62666b"
BORDER = "#dcdfe2"
ACCENT = "#315c87"
ACCENT_DARK = "#264a70"
NEUTRAL_HOVER = "#eceef0"
RED = "#a3293a"
FONT = "Microsoft YaHei"


def format_size(size):
    if size >= 1024**2:
        return f"{size / 1024**2:,.2f} MiB"
    if size >= 1024:
        return f"{size / 1024:,.2f} KiB"
    return f"{size:,} B"


def run_operation(operation, source, target):
    source_size = source.stat().st_size
    start = perf_counter()
    operation(source, target)
    elapsed = perf_counter() - start
    return source_size, target.stat().st_size, elapsed


def enable_windows_dpi_awareness():
    if sys.platform == "win32":
        from ctypes import windll

        windll.user32.SetProcessDPIAware()


def configure_style(root):
    root.option_add("*Font", (FONT, 11))
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("Primary.TButton", background=ACCENT, foreground=PAPER,
                    bordercolor=ACCENT, lightcolor=ACCENT, darkcolor=ACCENT,
                    padding=(15, 8), font=(FONT, 11, "bold"))
    style.map("Primary.TButton",
              background=[("disabled", "#e8e8e8"), ("active", ACCENT_DARK)],
              foreground=[("disabled", MUTED), ("active", PAPER)])
    style.configure("Secondary.TButton", background=PAPER, foreground=INK,
                    bordercolor=BORDER, lightcolor=PAPER, darkcolor=PAPER,
                    padding=(13, 8), font=(FONT, 11))
    style.map("Secondary.TButton",
              background=[("disabled", "#f0f0f0"), ("active", NEUTRAL_HOVER)],
              foreground=[("disabled", MUTED)])
    style.configure("File.TEntry", fieldbackground="#fafafa", foreground=INK,
                    bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
                    padding=(9, 8))
    style.map("File.TEntry",
              fieldbackground=[("readonly", "#fafafa")],
              foreground=[("readonly", INK)])
    style.configure("Algorithm.TCombobox", fieldbackground=PAPER, background=PAPER,
                    foreground=INK, bordercolor=BORDER, arrowcolor=MUTED,
                    padding=(8, 7))
    style.map("Algorithm.TCombobox", fieldbackground=[("readonly", PAPER)],
              foreground=[("readonly", INK)],
              selectbackground=[("readonly", PAPER)],
              selectforeground=[("readonly", INK)])
    style.configure("Work.Horizontal.TProgressbar", background=ACCENT,
                    troughcolor=NEUTRAL_HOVER, bordercolor=NEUTRAL_HOVER,
                    lightcolor=ACCENT, darkcolor=ACCENT, thickness=4)


def label(parent, text="", *, bg=PAPER, fg=INK, size=11, bold=False,
          textvariable=None):
    return tk.Label(parent, text=text, textvariable=textvariable,
                    bg=bg, fg=fg, font=(FONT, size, "bold" if bold else "normal"),
                    anchor="w")


def analyze_file(source):
    counts = count_bytes(source)
    root = huffman.build_huffman_tree(counts)
    total = sum(counts)
    entropy = 0.0
    if total:
        for count in counts:
            if count:
                probability = count / total
                entropy -= probability * log2(probability)
    return counts, root, entropy


def byte_label(value):
    if 32 <= value <= 126:
        return f"0x{value:02X}  {chr(value)!r}"
    return f"0x{value:02X}"


def frequency_tab(parent, counts):
    label(parent, "横轴为字节值，纵轴为出现次数。点击柱形可查看该字节的频次。",
          size=10, fg=MUTED).pack(anchor="w", padx=12, pady=(11, 3))
    selected = tk.StringVar(value="点击柱形查看字节值。")
    canvas = tk.Canvas(parent, bg=PAPER, highlightthickness=0, width=620, height=280)
    canvas.pack(fill="both", expand=True, padx=10)
    label(parent, textvariable=selected, size=10).pack(anchor="w", padx=12, pady=(4, 10))

    maximum = max(counts)

    def render(event):
        canvas.delete("all")
        if maximum == 0:
            canvas.create_text(event.width / 2, event.height / 2, text="空文件没有频次数据",
                               font=(FONT, 11), fill=MUTED)
            return

        left = 84
        top = 20
        right = max(left + 1, event.width - 22)
        bottom = max(top + 1, event.height - 34)
        step = (right - left) / 256
        for fraction in (0, 0.5, 1):
            y = bottom - fraction * (bottom - top)
            canvas.create_line(left, y, right, y, fill=BORDER)
            canvas.create_text(left - 8, y, text=f"{round(maximum * fraction):,}",
                               anchor="e", fill=MUTED, font=(FONT, 9))

        for value, count in enumerate(counts):
            if count:
                x = left + value * step
                y = max(top, min(bottom - 1, bottom - count / maximum * (bottom - top)))
                canvas.create_rectangle(x, y, x + max(1, step - 0.6), bottom,
                                        fill=ACCENT, outline="")
        for value in (0, 64, 128, 192, 255):
            x = left + (value + 0.5) * step
            canvas.create_text(x, bottom + 14, text=f"{value:02X}",
                               fill=MUTED, font=(FONT, 9))

        def select(event):
            value = int((event.x - left) // step)
            if left <= event.x < right and top <= event.y <= bottom:
                selected.set(f"{byte_label(value)}    出现 {counts[value]:,} 次")

        canvas.bind("<Button-1>", select)

    canvas.bind("<Configure>", render)


def tree_layout(root, x_step, y_step):
    nodes = []
    next_leaf = 0

    def visit(node, depth):
        nonlocal next_leaf
        y = 36 + depth * y_step
        if node.byte_value is not None:
            x = 54 + next_leaf * x_step
            next_leaf += 1
            left = right = None
        else:
            left = visit(node.left, depth + 1)
            right = visit(node.right, depth + 1)
            x = (nodes[left][1] + nodes[right][1]) / 2

        nodes.append((node, x, y, left, right))
        return len(nodes) - 1

    if root is not None:
        visit(root, 0)
    return nodes


def tree_tab(parent, root):
    label(parent, "圆形为内部节点，矩形为字节节点。左边标 0，右边标 1。",
          size=10, fg=MUTED).pack(anchor="w", padx=12, pady=(11, 6))
    tree_panel = tk.Frame(parent, bg=PAPER)
    tree_panel.pack(fill="both", expand=True, padx=10, pady=(0, 10))
    tree_panel.columnconfigure(0, weight=1)
    tree_panel.rowconfigure(0, weight=1)

    canvas = tk.Canvas(tree_panel, bg=PAPER, highlightthickness=0, width=620, height=290)
    canvas.grid(row=0, column=0, sticky="nsew")
    vertical = ttk.Scrollbar(tree_panel, orient="vertical", command=canvas.yview)
    horizontal = ttk.Scrollbar(tree_panel, orient="horizontal", command=canvas.xview)
    canvas.configure(xscrollcommand=horizontal.set, yscrollcommand=vertical.set)
    vertical.grid(row=0, column=1, sticky="ns")
    horizontal.grid(row=1, column=0, sticky="ew")

    scale = canvas.winfo_fpixels("1i") / 96
    nodes = tree_layout(root, 96 * scale, 88 * scale)
    if not nodes:
        label(parent, "空文件没有哈夫曼树。", fg=MUTED).pack(anchor="w", padx=12, pady=(0, 10))
        return
    offset = 50 * (scale - 1)
    nodes = [(node, x + offset, y + offset, left, right) for node, x, y, left, right in nodes]
    width = max(x for _, x, _, _, _ in nodes) + 55 * scale
    height = max(y for _, _, y, _, _ in nodes) + 44 * scale
    canvas.configure(scrollregion=(0, 0, width, height))

    for _, x, y, left, right in nodes:
        if left is not None:
            for child, bit in ((left, "0"), (right, "1")):
                _, child_x, child_y, _, _ = nodes[child]
                canvas.create_line(x, y, child_x, child_y, fill=MUTED)
                canvas.create_text((x + child_x) / 2, (y + child_y) / 2 - 8,
                                   text=bit, fill=ACCENT, font=(FONT, 10, "bold"))

    for node, x, y, left, _ in nodes:
        if left is None:
            canvas.create_rectangle(x - 44 * scale, y - 23 * scale,
                                    x + 44 * scale, y + 23 * scale,
                                    fill=NEUTRAL_HOVER, outline=BORDER)
            text = f"{byte_label(node.byte_value)}\n{node.frequency:,}"
            size = 9
        else:
            # The width grows modestly for counts with more digits.
            radius = max(21, len(f"{node.frequency:,}") * 4.7) * scale
            canvas.create_oval(x - radius, y - 22 * scale, x + radius,
                               y + 22 * scale, fill=PAPER, outline=ACCENT)
            text = f"{node.frequency:,}"
            size = 10
        canvas.create_text(x, y, text=text, fill=INK, font=(FONT, size))

    def center_root():
        visible = canvas.winfo_width()
        root_x = nodes[-1][1]
        canvas.xview_moveto(max(0, (root_x - visible / 2) / max(width, 1)))

    canvas.after_idle(center_root)


def show_analysis(parent, source, counts, root_node, entropy):
    window = tk.Toplevel(parent)
    window.title("文件分析")
    window.configure(bg=BG)
    scale = window.winfo_fpixels("1i") / 96 if sys.platform == "win32" else 1
    width = min(round(820 * scale), window.winfo_screenwidth() - 42)
    height = min(round(520 * scale), window.winfo_screenheight() - 96)
    window.geometry(f"{width}x{height}")
    window.minsize(min(round(600 * scale), width), min(round(370 * scale), height))

    contents = tk.Frame(window, bg=BG)
    contents.pack(fill="both", expand=True, padx=18, pady=15)
    label(contents, source.name, bg=BG, size=14, bold=True).pack(anchor="w")
    distinct = sum(1 for count in counts if count)
    summary = f"文件大小 {format_size(sum(counts))}    字节种类 {distinct}    信息熵 {entropy:.4f} bit/字节"
    label(contents, summary, bg=BG, fg=MUTED, size=10).pack(anchor="w", pady=(4, 12))

    notebook = ttk.Notebook(contents)
    notebook.pack(fill="both", expand=True)
    frequency = tk.Frame(notebook, bg=PAPER)
    tree = tk.Frame(notebook, bg=PAPER)
    notebook.add(frequency, text="字节频次")
    notebook.add(tree, text="哈夫曼树")
    frequency_tab(frequency, counts)
    tree_tab(tree, root_node)


def main():
    enable_windows_dpi_awareness()
    root = tk.Tk()
    root.title("文件无损压缩工具")
    scale = root.winfo_fpixels("1i") / 96 if sys.platform == "win32" else 1
    width = min(round(790 * scale), root.winfo_screenwidth() - 40)
    height = min(round(385 * scale), root.winfo_screenheight() - 90)
    root.geometry(f"{width}x{height}")
    root.minsize(min(round(690 * scale), width), min(round(338 * scale), height))
    root.configure(bg=BG)
    configure_style(root)

    source_var = tk.StringVar()
    algorithm_var = tk.StringVar(value="哈夫曼")
    status_var = tk.StringVar(value="请选择要处理的文件。")
    stats = [tk.StringVar(value="—") for _ in range(4)]
    executor = ThreadPoolExecutor(max_workers=1)
    busy = False

    contents = tk.Frame(root, bg=BG)
    contents.pack(fill="both", expand=True, padx=24, pady=(18, 14))
    label(contents, "文件无损压缩工具", bg=BG, size=18, bold=True).pack(
        anchor="w", pady=(0, 15))

    form = tk.Frame(contents, bg=PAPER, padx=16, pady=14,
                    highlightbackground=BORDER, highlightthickness=1)
    form.pack(fill="x")
    form.columnconfigure(0, weight=1)

    label(form, "输入文件", bold=True).grid(row=0, column=0, sticky="w", pady=(0, 7))
    entry = ttk.Entry(form, textvariable=source_var, state="readonly", style="File.TEntry", font=(FONT, 11))
    entry.grid(row=1, column=0, sticky="ew")

    action_row = tk.Frame(form, bg=PAPER)
    action_row.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(16, 0))
    label(action_row, "算法", bold=True).pack(side="left", padx=(0, 9))
    selector = ttk.Combobox(action_row, textvariable=algorithm_var, values=list(CODECS),
                            state="readonly", style="Algorithm.TCombobox", width=20,
                            font=(FONT, 11))
    selector.pack(side="left")
    progress = ttk.Progressbar(form, mode="indeterminate",
                               style="Work.Horizontal.TProgressbar")

    result_heading = tk.Frame(contents, bg=BG)
    result_heading.pack(fill="x", pady=(12, 6))
    label(result_heading, "处理结果", bg=BG, size=12, bold=True).pack(side="left")
    tk.Frame(contents, bg=BORDER, height=1).pack(fill="x")
    stat_row = tk.Frame(contents, bg=BG)
    stat_row.pack(fill="x", pady=(9, 0))
    for index, name in enumerate(("输入大小", "输出大小", "压缩率", "处理耗时")):
        stat_row.columnconfigure(index, weight=1, uniform="stat")
        cell = tk.Frame(stat_row, bg=BG)
        cell.grid(row=0, column=index, sticky="ew")
        label(cell, name, bg=BG, fg=MUTED, size=10).pack(anchor="w")
        label(cell, textvariable=stats[index], bg=BG, size=14, bold=True).pack(
            anchor="w", pady=(4, 0))

    status = label(contents, bg=BG, fg=MUTED, size=10, textvariable=status_var)
    status.pack(fill="x", pady=(13, 0))

    def choose_source():
        selected = filedialog.askopenfilename(parent=root, title="选择输入文件")
        if selected:
            source_var.set(selected)
            entry.xview_moveto(1)
            status_var.set(f"已选择：{Path(selected).name}")
            status.configure(fg=MUTED)

    def start_operation(compress):
        nonlocal busy
        if busy:
            return
        source = Path(source_var.get())
        if not source_var.get() or not source.is_file():
            messagebox.showwarning("请选择输入文件", "请先选择一个可读取的文件。", parent=root)
            return

        codec, extension = CODECS[algorithm_var.get()]
        suggested_name = source.name + extension if compress else source.stem
        selected = filedialog.asksaveasfilename(
            parent=root, title="保存压缩文件" if compress else "保存还原文件",
            initialfile=suggested_name, defaultextension=extension if compress else "",
        )
        if not selected:
            return
        target = Path(selected)
        if source.resolve() == target.resolve() or (target.exists() and source.samefile(target)):
            messagebox.showwarning("输出路径重复", "请选择不同的输出文件。", parent=root)
            return

        for value in stats:
            value.set("—")

        def show_result(result):
            source_size, target_size, elapsed = result
            stats[0].set(format_size(source_size))
            stats[1].set(format_size(target_size))
            if compress and source_size:
                stats[2].set(f"{target_size / source_size:.2%}")
            stats[3].set(f"{elapsed:.2f} s" if elapsed >= 1 else f"{elapsed * 1000:.1f} ms")
            status.configure(fg=INK)
            status_var.set(f"已保存：{target.name}")

        operation = codec.compress_file if compress else codec.decompress_file
        message = "正在压缩…" if compress else "正在解压…"
        run_in_background(message, show_result, run_operation, operation, source, target)

    def start_analysis():
        source = Path(source_var.get())
        if not source_var.get() or not source.is_file():
            messagebox.showwarning("请选择输入文件", "请先选择一个可读取的文件。", parent=root)
            return

        def show_result(result):
            status_var.set(f"已分析：{source.name}")
            show_analysis(root, source, *result)

        run_in_background("正在统计字节频次…", show_result, analyze_file, source)

    def run_in_background(message, on_success, action, *args):
        nonlocal busy
        busy = True
        controls = (browse, compress_button, decompress_button, selector, analyze_button)
        for widget in controls:
            widget.state(["disabled"])
        status.configure(fg=MUTED)
        status_var.set(message)
        progress.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        progress.start(12)
        job = executor.submit(action, *args)

        def check_result():
            nonlocal busy
            if not job.done():
                root.after(80, check_result)
                return

            busy = False
            progress.stop()
            progress.grid_remove()
            for widget in controls:
                widget.state(["!disabled"])

            try:
                result = job.result()
            except Exception as error:
                status.configure(fg=RED)
                status_var.set("处理失败。")
                messagebox.showerror("处理失败", str(error), parent=root)
                return

            on_success(result)

        root.after(80, check_result)

    browse = ttk.Button(form, text="浏览文件…", style="Secondary.TButton",
                        command=choose_source)
    browse.grid(row=1, column=1, padx=(10, 0), sticky="e")

    compress_button = ttk.Button(action_row, text="压缩文件", style="Primary.TButton",
                                 command=lambda: start_operation(True))
    decompress_button = ttk.Button(action_row, text="解压文件", style="Secondary.TButton",
                                   command=lambda: start_operation(False))
    decompress_button.pack(side="right")
    compress_button.pack(side="right", padx=(0, 9))

    analyze_button = ttk.Button(result_heading, text="分析文件…", style="Secondary.TButton",
                                command=start_analysis)
    analyze_button.pack(side="right")

    def close_window():
        if busy:
            messagebox.showinfo("正在处理文件", "请等当前操作结束后再关闭窗口。", parent=root)
            return
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close_window)
    try:
        root.mainloop()
    finally:
        executor.shutdown()


if __name__ == "__main__":
    main()
