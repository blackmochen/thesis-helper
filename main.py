"""
主程序 - Tkinter图形界面
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import json
import os
import threading
from docx_processor import DocxProcessor
from text_rewriter import TextRewriter
from claude_rewriter import ClaudeRewriter


class ThesisHelperApp:
    def __init__(self, root):
        self.root = root
        self.root.title("毕设论文修改助手")
        self.root.geometry("800x600")

        # 加载配置
        self.config = self.load_config()
        self.current_file = None

        # 创建界面
        self.create_widgets()

    def load_config(self):
        """加载配置文件"""
        try:
            with open('config.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {
                "api_key": "",
                "model": "claude-sonnet-4-6",
                "rewrite_strength": "medium"
            }

    def save_config(self):
        """保存配置文件"""
        with open('config.json', 'w', encoding='utf-8') as f:
            json.dump(self.config, f, indent=2, ensure_ascii=False)

    def create_widgets(self):
        """创建界面组件"""
        # 顶部工具栏
        toolbar = ttk.Frame(self.root, padding="10")
        toolbar.pack(fill=tk.X)

        ttk.Button(toolbar, text="打开文档", command=self.open_file).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="设置", command=self.open_settings).pack(side=tk.LEFT, padx=5)

        # 文件信息
        self.file_label = ttk.Label(toolbar, text="未选择文件")
        self.file_label.pack(side=tk.LEFT, padx=20)

        # 主内容区
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 左侧功能选择
        left_frame = ttk.LabelFrame(main_frame, text="功能选择", padding="10")
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        self.mode_var = tk.StringVar(value="originality")
        ttk.Radiobutton(left_frame, text="降重模式", variable=self.mode_var,
                       value="originality").pack(anchor=tk.W, pady=5)
        ttk.Radiobutton(left_frame, text="降AI率模式", variable=self.mode_var,
                       value="human_like").pack(anchor=tk.W, pady=5)
        ttk.Radiobutton(left_frame, text="格式修改", variable=self.mode_var,
                       value="format").pack(anchor=tk.W, pady=5)

        ttk.Separator(left_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)

        # 改写强度
        ttk.Label(left_frame, text="改写强度:").pack(anchor=tk.W, pady=5)
        self.strength_var = tk.StringVar(value=self.config.get("rewrite_strength", "medium"))
        ttk.Radiobutton(left_frame, text="轻度", variable=self.strength_var,
                       value="low").pack(anchor=tk.W)
        ttk.Radiobutton(left_frame, text="中度", variable=self.strength_var,
                       value="medium").pack(anchor=tk.W)
        ttk.Radiobutton(left_frame, text="重度", variable=self.strength_var,
                       value="high").pack(anchor=tk.W)

        ttk.Separator(left_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)

        # 处理按钮
        self.process_btn = ttk.Button(left_frame, text="开始处理",
                                      command=self.process_document, state=tk.DISABLED)
        self.process_btn.pack(fill=tk.X, pady=10)

        # 右侧日志区
        right_frame = ttk.LabelFrame(main_frame, text="处理日志", padding="10")
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.log_text = scrolledtext.ScrolledText(right_frame, wrap=tk.WORD, height=20)
        self.log_text.pack(fill=tk.BOTH, expand=True)

        # 底部进度条
        bottom_frame = ttk.Frame(self.root, padding="10")
        bottom_frame.pack(fill=tk.X)

        self.progress = ttk.Progressbar(bottom_frame, mode='determinate')
        self.progress.pack(fill=tk.X, pady=5)

        self.status_label = ttk.Label(bottom_frame, text="就绪")
        self.status_label.pack()

    def log(self, message):
        """添加日志"""
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.root.update()

    def open_file(self):
        """打开Word文档"""
        file_path = filedialog.askopenfilename(
            title="选择Word文档",
            filetypes=[("Word文档", "*.docx"), ("所有文件", "*.*")]
        )

        if file_path:
            self.current_file = file_path
            self.file_label.config(text=os.path.basename(file_path))
            self.process_btn.config(state=tk.NORMAL)
            self.log(f"已加载文档: {os.path.basename(file_path)}")

    def open_settings(self):
        """打开设置窗口"""
        settings_window = tk.Toplevel(self.root)
        settings_window.title("设置")
        settings_window.geometry("400x200")

        frame = ttk.Frame(settings_window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)

        # API Key设置
        ttk.Label(frame, text="Claude API Key:").grid(row=0, column=0, sticky=tk.W, pady=5)
        api_key_entry = ttk.Entry(frame, width=40, show="*")
        api_key_entry.grid(row=0, column=1, pady=5)
        api_key_entry.insert(0, self.config.get("api_key", ""))

        # 模型选择
        ttk.Label(frame, text="模型:").grid(row=1, column=0, sticky=tk.W, pady=5)
        model_var = tk.StringVar(value=self.config.get("model", "claude-sonnet-4-6"))
        model_combo = ttk.Combobox(frame, textvariable=model_var, width=37)
        model_combo['values'] = ("claude-sonnet-4-6", "claude-opus-4-7", "claude-haiku-4-5")
        model_combo.grid(row=1, column=1, pady=5)

        def save_settings():
            self.config["api_key"] = api_key_entry.get()
            self.config["model"] = model_var.get()
            self.save_config()
            messagebox.showinfo("成功", "设置已保存")
            settings_window.destroy()

        ttk.Button(frame, text="保存", command=save_settings).grid(row=2, column=1, pady=20)

    def process_document(self):
        """处理文档"""
        if not self.current_file:
            messagebox.showwarning("警告", "请先选择文档")
            return

        if not self.config.get("api_key") and self.mode_var.get() != "format":
            messagebox.showwarning("警告", "请先在设置中配置Claude API Key")
            return

        # 在新线程中处理，避免界面卡顿
        thread = threading.Thread(target=self._process_document_thread)
        thread.start()

    def _process_document_thread(self):
        """文档处理线程"""
        try:
            self.process_btn.config(state=tk.DISABLED)
            self.log("=" * 50)
            self.log("开始处理文档...")

            # 加载文档
            processor = DocxProcessor(self.current_file)
            self.log(f"已加载文档，共 {len(processor.doc.paragraphs)} 个段落")

            mode = self.mode_var.get()

            if mode == "format":
                # 格式修改模式
                self.log("正在应用标准格式...")
                processor.apply_standard_format()
                self.log("格式修改完成")

            else:
                # 改写模式
                paragraphs = processor.extract_text_by_paragraphs()
                self.log(f"提取文本段落: {len(paragraphs)} 个")

                # 初始化改写器
                if self.config.get("api_key"):
                    base_url = self.config.get("api_base_url")
                    rewriter = ClaudeRewriter(
                        self.config["api_key"],
                        self.config["model"],
                        base_url=base_url
                    )
                    self.log("使用Claude API进行智能改写")
                else:
                    rewriter = TextRewriter()
                    self.log("使用本地算法进行改写")

                # 处理每个段落
                total = len(paragraphs)
                for i, para_info in enumerate(paragraphs):
                    text = para_info['text']
                    if len(text.strip()) < 10:
                        continue

                    self.log(f"处理段落 {i+1}/{total}...")
                    self.progress['value'] = (i + 1) / total * 100

                    # 改写
                    if isinstance(rewriter, ClaudeRewriter):
                        new_text = rewriter.rewrite_paragraph(text, mode)
                    else:
                        if mode == "originality":
                            new_text = rewriter.reduce_duplication(text, self.strength_var.get())
                        else:
                            new_text = rewriter.reduce_ai_detection(text)

                    # 替换段落
                    processor.replace_paragraph_text(para_info['index'], new_text)

            # 保存文档
            output_path = self.current_file.replace('.docx', '_modified.docx')
            processor.save(output_path)
            self.log(f"处理完成！文件已保存: {output_path}")
            self.status_label.config(text="处理完成")

            messagebox.showinfo("成功", f"文档处理完成！\n保存位置: {output_path}")

        except Exception as e:
            self.log(f"错误: {str(e)}")
            messagebox.showerror("错误", f"处理失败: {str(e)}")

        finally:
            self.process_btn.config(state=tk.NORMAL)
            self.progress['value'] = 0


def main():
    root = tk.Tk()
    app = ThesisHelperApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
