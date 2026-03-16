# TCC数据处理器 - 带GUI界面版本 (增强版：自定义曲线样式)
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import re
import json
from datetime import datetime
import math
import threading
import traceback
import sys


# 判断是否打包运行
def is_frozen():
    return getattr(sys, 'frozen', False)


# pyecharts相关导入
try:
    from pyecharts.charts import Line
    from pyecharts import options as opts

    PYECHARTS_AVAILABLE = True
    # 检查版本兼容性
    try:
        # 测试AxisTickOpts是否有position参数
        test_opts = opts.AxisTickOpts(is_show=True)
        # 如果上面没有报错，继续测试
        if hasattr(test_opts, 'position'):
            PYECHARTS_NEW_VERSION = True
        else:
            PYECHARTS_NEW_VERSION = False
    except:
        PYECHARTS_NEW_VERSION = False

except ImportError:
    PYECHARTS_AVAILABLE = False
    if not is_frozen():
        messagebox.showwarning("警告", "pyecharts库未安装，图表功能将不可用")


class TCCProcessorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("TCC数据处理")
        self.root.geometry("1100x800")  # 增加高度以容纳新功能

        # 文件列表
        self.file_list = []

        # 存储每个文件的样式设置
        self.file_styles = {}  # key: file_path, value: {'symbol': 'circle', 'color': '#5470c6'}

        # 默认样式选项
        self.symbol_options = ['circle', 'rect', 'triangle', 'diamond', 'pin', 'arrow',
                               'roundRect', 'star', 'emptyCircle', 'emptyRect']

        self.color_options = ["#5470c6", "#91cc75", "#fac858", "#ee6666",
                              "#73c0de", "#3ba272", "#fc8452", "#9a60b4",
                              "#ea7ccc", "#60acfc", "#FF4500", "#32CD32",
                              "#FF1493", "#0000FF", "#FFD700", "#8B4513",
                              "#2E8B57", "#8A2BE2", "#DC143C", "#00CED1"]

        # 根据是否打包设置不同的配置路径
        if is_frozen():
            # 打包运行时，使用用户目录保存配置
            import appdirs
            app_name = "TCCProcessor"
            app_author = "清元"
            config_dir = appdirs.user_data_dir(app_name, app_author)
            os.makedirs(config_dir, exist_ok=True)
            self.config_file = os.path.join(config_dir, "tcc_config.json")
        else:
            # 开发运行时，使用当前目录
            self.config_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tcc_config.json")

        # 加载配置
        self.load_config()

        # 确保输出目录存在
        if not os.path.exists(self.output_dir):
            try:
                os.makedirs(self.output_dir, exist_ok=True)
            except Exception as e:
                print(f"创建输出目录失败: {e}")
                # 如果创建失败，使用备用目录
                self.output_dir = os.path.expanduser("~/Desktop/TCC_Results")
                os.makedirs(self.output_dir, exist_ok=True)

        # 创建界面
        self.create_widgets()

        # 状态变量
        self.processing = False
        self.log_file = os.path.join(self.output_dir, f"TCC_log_{datetime.now().strftime('%Y%m%d')}.txt")

        # 初始化日志
        self.log(f"TCC数据处理器 v2.1 启动")
        self.log(f"输出目录: {self.output_dir}")
        if is_frozen():
            self.log("运行模式: 打包版本")
        else:
            self.log("运行模式: 开发版本")

    def load_config(self):
        """加载配置文件"""
        # 默认输出目录
        default_output_dir = r"E:\坚果云\清元\TCC"

        # 如果默认目录不存在，尝试创建
        if not os.path.exists(default_output_dir):
            try:
                os.makedirs(default_output_dir, exist_ok=True)
            except Exception as e:
                print(f"创建默认目录失败: {e}")
                # 使用桌面目录作为备选
                default_output_dir = os.path.expanduser("~/Desktop/TCC_Results")

        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    loaded_dir = config.get('output_dir', default_output_dir)

                    # 检查配置中的目录是否存在
                    if os.path.exists(loaded_dir):
                        self.output_dir = loaded_dir
                    else:
                        # 如果配置中的目录不存在，尝试创建
                        try:
                            os.makedirs(loaded_dir, exist_ok=True)
                            self.output_dir = loaded_dir
                        except:
                            # 如果创建失败，使用默认目录
                            self.output_dir = default_output_dir
            else:
                # 如果配置文件不存在，使用默认目录
                self.output_dir = default_output_dir

                # 立即保存配置
                self.save_config()

        except Exception as e:
            print(f"加载配置文件失败: {e}")
            self.output_dir = default_output_dir

        # 确保输出目录存在
        if not os.path.exists(self.output_dir):
            try:
                os.makedirs(self.output_dir, exist_ok=True)
            except Exception as e:
                print(f"创建输出目录失败: {e}")

    def save_config(self):
        """保存配置到文件"""
        try:
            config = {
                'output_dir': self.output_dir,
                'last_modified': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }

            # 确保配置目录存在
            os.makedirs(os.path.dirname(self.config_file), exist_ok=True)

            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存配置文件失败: {e}")

    def create_widgets(self):
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 标题
        title_label = ttk.Label(main_frame, text="TCC数据处理", font=("微软雅黑", 18, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 15))

        # 文件操作区域
        file_frame = ttk.LabelFrame(main_frame, text="文件选择", padding="10")
        file_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))

        # 按钮
        ttk.Button(file_frame, text="添加文件", command=self.add_files, width=12).pack(side=tk.LEFT, padx=5)
        ttk.Button(file_frame, text="添加文件夹", command=self.add_folder, width=12).pack(side=tk.LEFT, padx=5)
        ttk.Button(file_frame, text="清空列表", command=self.clear_files, width=12).pack(side=tk.LEFT, padx=5)
        ttk.Button(file_frame, text="设置曲线样式", command=self.open_style_editor, width=15).pack(side=tk.LEFT, padx=5)

        # 文件列表显示
        list_frame = ttk.Frame(main_frame)
        list_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))

        # 滚动条
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.listbox = tk.Listbox(list_frame, height=8, yscrollcommand=scrollbar.set,
                                  selectmode=tk.EXTENDED, font=("Consolas", 10))
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.listbox.yview)

        # 输出设置区域
        output_frame = ttk.LabelFrame(main_frame, text="输出设置", padding="10")
        output_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))

        ttk.Label(output_frame, text="输出目录:").pack(side=tk.LEFT, padx=(0, 5))

        self.output_var = tk.StringVar(value=self.output_dir)
        output_entry = ttk.Entry(output_frame, textvariable=self.output_var, width=50)
        output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        ttk.Button(output_frame, text="浏览", command=self.browse_output_dir, width=8).pack(side=tk.LEFT)
        ttk.Button(output_frame, text="设为默认", command=self.set_as_default, width=8).pack(side=tk.LEFT, padx=(5, 0))

        # 处理按钮区域
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=4, column=0, columnspan=3, pady=(10, 10))

        self.process_btn = ttk.Button(button_frame, text="开始处理", command=self.start_processing,
                                      width=20, style="Accent.TButton")
        self.process_btn.pack(side=tk.LEFT, padx=5)

        ttk.Button(button_frame, text="打开输出目录", command=self.open_output_dir, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="退出程序", command=self.root.quit, width=15).pack(side=tk.LEFT, padx=5)

        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, maximum=100, length=500)
        self.progress_bar.grid(row=5, column=0, columnspan=3, pady=(0, 10))

        # 状态标签
        self.status_var = tk.StringVar(value="就绪")
        status_label = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_label.grid(row=6, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))

        # 日志区域
        log_frame = ttk.LabelFrame(main_frame, text="处理日志", padding="10")
        log_frame.grid(row=7, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 配置grid权重
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(2, weight=1)
        main_frame.rowconfigure(7, weight=1)

        # 日志文本框
        self.log_text = scrolledtext.ScrolledText(log_frame, height=12, wrap=tk.WORD, font=("Consolas", 9))
        self.log_text.pack(fill=tk.BOTH, expand=True)

        # 初始化日志
        self.log(f"TCC数据处理器 v2.1 启动")
        self.log(f"输出目录: {self.output_dir}")

        # 显示配置状态
        config_status = "已保存到配置文件" if os.path.exists(self.config_file) else "使用默认目录"
        self.log(f"配置状态: {config_status}")

        # 创建样式
        self.create_styles()

    def create_styles(self):
        style = ttk.Style()
        style.configure("Accent.TButton", font=("微软雅黑", 10, "bold"))

    def open_style_editor(self):
        """打开曲线样式编辑器"""
        if not self.file_list:
            messagebox.showwarning("警告", "请先添加文件！")
            return

        # 创建样式编辑窗口
        style_window = tk.Toplevel(self.root)
        style_window.title("曲线样式设置")
        style_window.geometry("800x600")

        # 设置居中
        style_window.transient(self.root)
        style_window.grab_set()

        # 主框架
        main_frame = ttk.Frame(style_window, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 标题
        title_label = ttk.Label(main_frame, text="曲线样式设置", font=("微软雅黑", 14, "bold"))
        title_label.pack(pady=(0, 15))

        # 说明标签
        info_label = ttk.Label(main_frame,
                               text="为每条曲线设置图标样式和颜色。双击表格中的样式单元格进行编辑。",
                               font=("微软雅黑", 9))
        info_label.pack(pady=(0, 10))

        # 创建表格框架
        table_frame = ttk.Frame(main_frame)
        table_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 15))

        # 创建画布和滚动条
        canvas = tk.Canvas(table_frame)
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # 列标题
        header_frame = ttk.Frame(scrollable_frame)
        header_frame.pack(fill=tk.X, pady=(0, 5))

        ttk.Label(header_frame, text="序号", width=5, anchor=tk.W).pack(side=tk.LEFT, padx=2)
        ttk.Label(header_frame, text="文件名", width=40, anchor=tk.W).pack(side=tk.LEFT, padx=2)
        ttk.Label(header_frame, text="图标样式", width=15, anchor=tk.W).pack(side=tk.LEFT, padx=2)
        ttk.Label(header_frame, text="颜色", width=10, anchor=tk.W).pack(side=tk.LEFT, padx=2)
        ttk.Label(header_frame, text="预览", width=20, anchor=tk.W).pack(side=tk.LEFT, padx=2)

        # 分隔线
        ttk.Separator(scrollable_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=(0, 5))

        # 为每个文件创建样式设置行
        self.style_widgets = []

        for i, file_path in enumerate(self.file_list):
            file_name = os.path.basename(file_path)
            display_name = file_name.replace("Data_", "").replace(".txt", "")

            # 初始化样式设置
            if file_path not in self.file_styles:
                symbol_idx = i % len(self.symbol_options)
                color_idx = i % len(self.color_options)
                self.file_styles[file_path] = {
                    'symbol': self.symbol_options[symbol_idx],
                    'color': self.color_options[color_idx]
                }

            # 创建行框架
            row_frame = ttk.Frame(scrollable_frame)
            row_frame.pack(fill=tk.X, pady=2)

            # 序号
            ttk.Label(row_frame, text=str(i + 1), width=5).pack(side=tk.LEFT, padx=2)

            # 文件名
            ttk.Label(row_frame, text=display_name[:30], width=40).pack(side=tk.LEFT, padx=2)

            # 图标样式选择
            symbol_var = tk.StringVar(value=self.file_styles[file_path]['symbol'])
            symbol_combo = ttk.Combobox(row_frame, textvariable=symbol_var,
                                        values=self.symbol_options, width=13)
            symbol_combo.pack(side=tk.LEFT, padx=2)

            # 颜色选择
            color_var = tk.StringVar(value=self.file_styles[file_path]['color'])
            color_combo = ttk.Combobox(row_frame, textvariable=color_var,
                                       values=self.color_options, width=8)
            color_combo.pack(side=tk.LEFT, padx=2)

            # 预览标签
            preview_label = tk.Label(row_frame, text="●", font=("Arial", 16),
                                     fg=color_var.get())
            preview_label.pack(side=tk.LEFT, padx=2)

            # 存储引用
            self.style_widgets.append({
                'file_path': file_path,
                'symbol_var': symbol_var,
                'color_var': color_var,
                'preview_label': preview_label
            })

            # 绑定事件
            symbol_combo.bind('<<ComboboxSelected>>',
                              lambda e, idx=i: self.update_style_preview(idx))
            color_combo.bind('<<ComboboxSelected>>',
                             lambda e, idx=i: self.update_style_preview(idx))

        # 打包画布和滚动条
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=(10, 0))

        ttk.Button(button_frame, text="应用设置", command=lambda: self.apply_styles(style_window),
                   width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="恢复默认", command=self.reset_styles,
                   width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="取消", command=style_window.destroy,
                   width=15).pack(side=tk.LEFT, padx=5)

    def update_style_preview(self, index):
        """更新样式预览"""
        if index < len(self.style_widgets):
            widget = self.style_widgets[index]
            color = widget['color_var'].get()
            widget['preview_label'].config(fg=color)

    def apply_styles(self, window):
        """应用样式设置"""
        for widget in self.style_widgets:
            file_path = widget['file_path']
            symbol = widget['symbol_var'].get()
            color = widget['color_var'].get()

            self.file_styles[file_path] = {
                'symbol': symbol,
                'color': color
            }

        self.log("曲线样式设置已应用")
        window.destroy()

    def reset_styles(self):
        """重置样式为默认"""
        for i, file_path in enumerate(self.file_list):
            symbol_idx = i % len(self.symbol_options)
            color_idx = i % len(self.color_options)
            self.file_styles[file_path] = {
                'symbol': self.symbol_options[symbol_idx],
                'color': self.color_options[color_idx]
            }

        # 更新样式编辑器中的值
        for i, widget in enumerate(self.style_widgets):
            if i < len(self.file_list):
                file_path = self.file_list[i]
                widget['symbol_var'].set(self.file_styles[file_path]['symbol'])
                widget['color_var'].set(self.file_styles[file_path]['color'])
                self.update_style_preview(i)

        self.log("曲线样式已重置为默认")

    def set_as_default(self):
        """将当前目录设置为默认输出目录"""
        current_dir = self.output_var.get().strip()

        if not current_dir:
            messagebox.showwarning("警告", "输出目录不能为空！")
            return

        if not os.path.exists(current_dir):
            try:
                os.makedirs(current_dir, exist_ok=True)
                self.log(f"已创建目录: {current_dir}")
            except Exception as e:
                messagebox.showerror("错误", f"无法创建目录:\n{e}")
                return

        # 更新输出目录
        old_dir = self.output_dir
        self.output_dir = current_dir

        # 保存到配置
        self.save_config()

        # 更新界面
        self.output_var.set(current_dir)

        # 记录日志
        self.log(f"已将目录设置为默认: {current_dir}")
        self.log(f"配置已保存到: {self.config_file}")

        messagebox.showinfo("成功", f"已设置为默认输出目录！\n\n{current_dir}")

    def log(self, message):
        """添加日志"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_line = f"[{timestamp}] {message}\n"

        # 添加到界面
        self.log_text.insert(tk.END, log_line)
        self.log_text.see(tk.END)

        # 更新状态
        self.status_var.set(message[:50] + "..." if len(message) > 50 else message)

        # 写入日志文件
        try:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(log_line)
        except:
            pass

        # 更新界面
        self.root.update_idletasks()

    def add_files(self):
        """添加文件"""
        files = filedialog.askopenfilenames(
            title="选择TCC数据文件",
            filetypes=[("Text files", "*.txt"), ("所有文件", "*.*")]
        )

        for file in files:
            if file not in self.file_list:
                self.file_list.append(file)
                self.listbox.insert(tk.END, os.path.basename(file))

                # 为新文件初始化样式
                if file not in self.file_styles:
                    symbol_idx = len(self.file_list) % len(self.symbol_options)
                    color_idx = len(self.file_list) % len(self.color_options)
                    self.file_styles[file] = {
                        'symbol': self.symbol_options[symbol_idx],
                        'color': self.color_options[color_idx]
                    }

        self.log(f"添加了 {len(files)} 个文件")

    def add_folder(self):
        """添加文件夹中的所有txt文件"""
        folder = filedialog.askdirectory(title="选择包含TCC文件的文件夹")
        if folder:
            import glob
            txt_files = glob.glob(os.path.join(folder, "*.txt"))

            for file in txt_files:
                if file not in self.file_list:
                    self.file_list.append(file)
                    self.listbox.insert(tk.END, os.path.basename(file))

                    # 为新文件初始化样式
                    if file not in self.file_styles:
                        symbol_idx = len(self.file_list) % len(self.symbol_options)
                        color_idx = len(self.file_list) % len(self.color_options)
                        self.file_styles[file] = {
                            'symbol': self.symbol_options[symbol_idx],
                            'color': self.color_options[color_idx]
                        }

            self.log(f"从文件夹添加了 {len(txt_files)} 个文件")

    def clear_files(self):
        """清空文件列表"""
        self.file_list.clear()
        self.listbox.delete(0, tk.END)
        self.file_styles.clear()
        self.log("已清空文件列表")

    def browse_output_dir(self):
        """选择输出目录"""
        directory = filedialog.askdirectory(initialdir=self.output_dir)
        if directory:
            self.output_dir = directory
            self.output_var.set(directory)
            self.log(f"输出目录更改为: {directory}")

    def start_processing(self):
        """开始处理"""
        if self.processing:
            return

        if not self.file_list:
            messagebox.showwarning("警告", "请先添加要处理的文件！")
            return

        if not PYECHARTS_AVAILABLE:
            messagebox.showerror("错误", "pyecharts库未安装，无法生成图表！")
            return

        # 在新线程中运行处理程序
        self.processing = True
        self.process_btn.config(state="disabled", text="处理中...")

        thread = threading.Thread(target=self.process_files, daemon=True)
        thread.start()

    def process_files(self):
        """处理文件的核心逻辑"""
        try:
            # 获取输出目录
            output_dir = self.output_var.get().strip()
            if not output_dir:
                output_dir = self.output_dir

            if not os.path.exists(output_dir):
                try:
                    os.makedirs(output_dir)
                    self.log(f"已创建输出目录: {output_dir}")
                except Exception as e:
                    self.log(f"创建输出目录失败: {e}")
                    messagebox.showerror("错误", f"无法创建输出目录:\n{e}")
                    return

            # 重置进度
            self.progress_var.set(0)
            self.log(f"开始处理 {len(self.file_list)} 个文件...")

            # 创建统一的输出文件
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_data_file = os.path.join(output_dir, f"TCC_combined_data_{timestamp}.txt")
            output_html = os.path.join(output_dir, f"TCC_comparison_{timestamp}.html")

            all_data = []

            # 处理每个文件
            for i, file_path in enumerate(self.file_list):
                try:
                    # 更新进度
                    progress = (i + 1) / len(self.file_list) * 100
                    self.progress_var.set(progress)

                    # 处理单个文件
                    x_axis, y_axis, file_name = self.process_tcc_file(file_path)

                    if x_axis and y_axis:
                        # 获取该文件的样式设置
                        style = self.file_styles.get(file_path, {})
                        symbol = style.get('symbol', self.symbol_options[i % len(self.symbol_options)])
                        color = style.get('color', self.color_options[i % len(self.color_options)])

                        all_data.append((file_name, x_axis, y_axis, symbol, color))
                        self.log(f"✓ 已处理: {os.path.basename(file_path)}")
                    else:
                        self.log(f"✗ 处理失败: {os.path.basename(file_path)}")

                except Exception as e:
                    self.log(f"✗ 处理文件出错 {os.path.basename(file_path)}: {str(e)}")

            if not all_data:
                self.log("没有成功处理任何文件")
                messagebox.showwarning("警告", "没有成功处理任何文件！")
                return

            # 生成数据文件
            self.log("生成数据文件...")
            with open(output_data_file, "w", encoding='utf-8') as data_file:
                data_file.write("=== TCC数据处理结果 ===\n")
                data_file.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                data_file.write(f"处理文件数: {len(self.file_list)}\n")
                data_file.write(f"输出目录: {output_dir}\n\n")

                for i, (file_name, x_axis, y_axis, symbol, color) in enumerate(all_data):
                    data_file.write(f"【文件{i + 1}】{file_name}\n")
                    data_file.write(f"图标样式: {symbol}, 颜色: {color}\n")
                    data_file.write(f"温度(℃)\tTCC变化率(%)\n")
                    data_file.write("-" * 40 + "\n")

                    for temp, change in zip(x_axis, y_axis):
                        data_file.write(f"{temp}\t{change}\n")

                    data_file.write("\n")

            # 生成图表
            self.log("生成图表...")
            self.generate_chart(all_data, output_html)

            # 完成处理
            self.progress_var.set(100)
            self.log("处理完成！")
            self.log(f"数据文件: {os.path.basename(output_data_file)}")
            self.log(f"图表文件: {os.path.basename(output_html)}")

            # 显示完成对话框
            self.root.after(0, lambda: messagebox.showinfo(
                "完成",
                f"成功处理 {len(all_data)}/{len(self.file_list)} 个文件！\n\n"
                f"数据文件: {os.path.basename(output_data_file)}\n"
                f"图表文件: {os.path.basename(output_html)}\n\n"
                f"文件保存在: {output_dir}"
            ))

        except Exception as e:
            self.log(f"处理过程中发生错误: {str(e)}")
            self.root.after(0, lambda: messagebox.showerror(
                "错误",
                f"处理过程中发生错误:\n{str(e)}\n\n"
                f"详细错误信息已保存到日志文件"
            ))
        finally:
            self.processing = False
            self.root.after(0, lambda: self.process_btn.config(state="normal", text="开始处理"))

    def process_tcc_file(self, file_path):
        """处理单个TCC文件"""
        x_axis = []
        y_axis = []
        cp25 = 0.0

        try:
            with open(file_path, "r", encoding='utf-8') as f:
                lines = f.readlines()

            # 获取Cp25值
            for line in lines[1:]:
                list1 = line.split("\t")
                if len(list1) >= 3 and abs(float(list1[1]) - 25) <= 1:
                    cp25 = float(list1[2])
                    break

            # 计算TCC变化率
            for line in lines[1:]:
                list2 = line.split("\t")
                if len(list2) >= 3:
                    temp = float(list2[1])
                    cp_val = float(list2[2])
                    cp_percent_change = (cp_val - cp25) / cp25 * 100
                    change_rounded = round(cp_percent_change, 2)

                    x_axis.append(temp)
                    y_axis.append(change_rounded)

            return x_axis, y_axis, os.path.basename(file_path).split('.')[0]

        except Exception as e:
            raise Exception(f"处理文件时出错: {str(e)}")

    def generate_chart(self, all_data, output_html):
        """生成图表"""
        if not PYECHARTS_AVAILABLE:
            self.log("pyecharts不可用，跳过图表生成")
            return

        try:
            # 设置图表
            file_count = len(all_data)
            base_height = 600
            extra_height_per_legend_line = 30
            legend_lines = (file_count + 2) // 3
            chart_height = base_height + (legend_lines - 1) * extra_height_per_legend_line

            line = Line(init_opts=opts.InitOpts(width="1200px", height=f"{chart_height}px"))

            # 添加数据，使用自定义的图标样式
            for i, (file_name, x_axis, y_axis, symbol, color) in enumerate(all_data):
                display_name = file_name.replace("Data_", "").replace("_20251226_133235_", "")

                line.add_xaxis(x_axis)
                line.add_yaxis(
                    series_name=f"{display_name}",
                    y_axis=y_axis,
                    is_smooth=True,
                    symbol=symbol,
                    symbol_size=10,
                    color=color,
                    label_opts=opts.LabelOpts(is_show=False),
                    markline_opts=opts.MarkLineOpts(
                        symbol=["none", "none"],  # 不显示箭头
                        data=[
                            opts.MarkLineItem(
                                x=-55,
                                linestyle_opts=opts.LineStyleOpts(
                                    width=1.2,
                                    type_="dashed",
                                    color="#666666"
                                )
                            ),
                            opts.MarkLineItem(
                                x=125,
                                linestyle_opts=opts.LineStyleOpts(
                                    width=1.2,
                                    type_="dashed",
                                    color="#666666"
                                )
                            )
                        ],
                        label_opts=opts.LabelOpts(is_show=False)
                    )
                )

            # 计算坐标轴范围
            all_x = [x for _, x_axis, _, _, _ in all_data for x in x_axis]
            all_y = [y for _, _, y_axis, _, _ in all_data for y in y_axis]

            x_min, x_max = min(all_x), max(all_x)
            y_min, y_max = min(all_y), max(all_y)

            x_min_adj = min(math.floor(x_min / 5) * 5, -80)
            x_max_adj = max(math.ceil(x_max / 5) * 5, 150)

            y_min_adj = math.floor(y_min / 5) * 5
            y_max_adj = math.ceil(y_max / 5) * 5

            # 根据pyecharts版本选择不同的配置方式
            if PYECHARTS_NEW_VERSION:
                # 新版本支持position参数
                line.set_global_opts(
                    grid_opts=opts.GridOpts(
                        top=f"{25 + legend_lines * 3}%",
                        left="8%",
                        right="8%",
                        bottom="10%",
                        contain_label=True
                    ),
                # title_opts=opts.TitleOpts(
                #         title="",
                #         pos_left="center",
                #         title_textstyle_opts=opts.TextStyleOpts(font_size=16)
                #     ),
                    tooltip_opts=opts.TooltipOpts(
                        trigger="axis",
                        axis_pointer_type="cross",
                        formatter="{a}<br/>{b}℃: {c}%"
                    ),
                    xaxis_opts=opts.AxisOpts(
                        name="T(℃)",
                        name_location="middle",
                        name_gap=20,
                        type_="value",
                        min_=x_min_adj,
                        max_=x_max_adj,
                        interval=5,
                        axislabel_opts=opts.LabelOpts(formatter="{value}"),
                        splitline_opts=opts.SplitLineOpts(is_show=True),
                        axistick_opts=opts.AxisTickOpts(is_show=True)
                    ),
                    yaxis_opts=opts.AxisOpts(
                        name="TCC(%)",
                        name_location="middle",
                        name_gap=30,
                        type_="value",
                        min_=y_min_adj,
                        max_=y_max_adj,
                        interval=5,
                        axislabel_opts=opts.LabelOpts(formatter="{value}"),
                        splitline_opts=opts.SplitLineOpts(is_show=True),
                        axistick_opts=opts.AxisTickOpts(is_show=True)
                    ),
                    # 添加右侧Y轴配置
                    yaxis_index=1,
                    yaxis_opts_right=opts.AxisOpts(
                        name="",  # 右侧Y轴不显示名称，只显示刻度
                        name_location="end",
                        name_gap=30,
                        type_="value",
                        min_=y_min_adj,
                        max_=y_max_adj,
                        interval=5,
                        axislabel_opts=opts.LabelOpts(formatter="{value}", position="right"),
                        splitline_opts=opts.SplitLineOpts(is_show=False),  # 右侧不显示网格线
                        axistick_opts=opts.AxisTickOpts(is_show=True, position="right"),
                        position="right"  # 设置在右侧
                    ),
                    legend_opts=opts.LegendOpts(
                        orient="horizontal",
                        pos_top="2%",
                        pos_left="center",
                        item_width=25,
                        item_height=14,
                        textstyle_opts=opts.TextStyleOpts(font_size=11),
                    ),
                    toolbox_opts=opts.ToolboxOpts(
                        is_show=True,
                        pos_top="5%",
                        pos_right="5%",
                        feature={
                            "saveAsImage": {},
                            "dataZoom": {},
                            "restore": {},
                            "dataView": {}
                        }
                    )
                )
            else:
                # 旧版本，使用扩展轴的方法添加右侧Y轴
                # 首先设置左侧Y轴
                line.set_global_opts(
                    # title_opts=opts.TitleOpts(
                    #     title="",
                    #     pos_left="center",
                    #     title_textstyle_opts=opts.TextStyleOpts(font_size=16)
                    # ),
                    tooltip_opts=opts.TooltipOpts(
                        trigger="axis",
                        axis_pointer_type="cross",
                        formatter="{a}<br/>{b}℃: {c}%"
                    ),
                    xaxis_opts=opts.AxisOpts(
                        name="T(℃)",
                        name_location="middle",
                        name_gap=20,
                        type_="value",
                        min_=x_min_adj,
                        max_=x_max_adj,
                        interval=5,
                        axislabel_opts=opts.LabelOpts(formatter="{value}"),
                        splitline_opts=opts.SplitLineOpts(is_show=True),
                        axistick_opts=opts.AxisTickOpts(is_show=True)
                    ),
                    yaxis_opts=opts.AxisOpts(
                        name="TCC(%)",
                        name_location="middle",
                        name_gap=30,
                        type_="value",
                        min_=y_min_adj,
                        max_=y_max_adj,
                        interval=5,
                        axislabel_opts=opts.LabelOpts(formatter="{value}"),
                        splitline_opts=opts.SplitLineOpts(is_show=True),
                        axistick_opts=opts.AxisTickOpts(is_show=True)
                    ),
                    legend_opts=opts.LegendOpts(
                        orient="horizontal",
                        pos_top="2%",
                        pos_left="center",
                        item_width=25,
                        item_height=14,
                        textstyle_opts=opts.TextStyleOpts(font_size=11),
                    ),
                    toolbox_opts=opts.ToolboxOpts(
                        is_show=True,
                        pos_top="5%",
                        pos_right="5%",
                        feature={
                            "saveAsImage": {},
                            "dataZoom": {},
                            "restore": {},
                            "dataView": {}
                        }
                    )
                )

                # 然后使用extend_axis添加右侧Y轴
                line.extend_axis(
                    yaxis=opts.AxisOpts(
                        name="",  # 右侧Y轴不显示名称
                        type_="value",
                        min_=y_min_adj,
                        max_=y_max_adj,
                        interval=5,
                        axislabel_opts=opts.LabelOpts(formatter="{value}", position="right"),
                        splitline_opts=opts.SplitLineOpts(is_show=False),
                        axistick_opts=opts.AxisTickOpts(is_show=True),
                        position="right"
                    )
                )

            # 渲染图表
            line.render(output_html)
            self.log(f"图表已生成: {os.path.basename(output_html)}")

        except Exception as e:
            self.log(f"生成图表时出错: {str(e)}")
            traceback.print_exc()
            # 创建一个简单的错误信息文件
            try:
                with open(output_html, "w", encoding='utf-8') as f:
                    f.write(f"<html><body><h1>图表生成失败</h1><p>{str(e)}</p></body></html>")
                self.log("已创建错误报告文件")
            except:
                pass

    def open_output_dir(self):
        """打开输出目录"""
        if os.path.exists(self.output_dir):
            os.startfile(self.output_dir)
        else:
            messagebox.showwarning("警告", "输出目录不存在！")

    def on_closing(self):
        """关闭窗口时的处理"""
        if self.processing:
            if not messagebox.askyesno("确认", "处理正在进行中，确定要退出吗？"):
                return

        # 退出前保存配置
        current_dir = self.output_var.get().strip()
        if current_dir and current_dir != self.output_dir:
            self.output_dir = current_dir
            self.save_config()

        self.root.destroy()


def main():
    # 创建主窗口
    root = tk.Tk()

    # 设置窗口居中
    window_width = 1100
    window_height = 800
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    x = (screen_width - window_width) // 2
    y = (screen_height - window_height) // 2
    root.geometry(f"{window_width}x{window_height}+{x}+{y}")

    # 创建应用
    app = TCCProcessorApp(root)

    # 设置关闭事件
    root.protocol("WM_DELETE_WINDOW", app.on_closing)

    # 运行主循环
    root.mainloop()


if __name__ == "__main__":
    main()
