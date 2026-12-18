# -*- coding: utf-8 -*-
"""智能海报生成系统 - GUI 启动界面
Python 自带 tkinter，不需要额外安装。
"""
import os
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TEMPLATES = [('warm', '活力暖橙'), ('deep', '商务深蓝'), ('mono', '极简黑白')]
SCENES = [
    ('coffee', '咖啡文化'),
    ('music', '音乐节'),
    ('tech', '科技大会'),
    ('sports', '体育运动'),
    ('food', '美食节'),
    ('nature', '自然风光'),
]


class PosterApp:
    def __init__(self, root):
        self.root = root
        root.title('智能海报生成系统')
        root.geometry('560x640')
        root.configure(bg='#f4f4f6')

        self._build_ui()
        self._load_pipeline()

    def _build_ui(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('Title.TLabel', font=('微软雅黑', 18, 'bold'),
                        background='#f4f4f6', foreground='#1a1a2e')
        style.configure('Sub.TLabel', font=('微软雅黑', 11),
                        background='#f4f4f6', foreground='#555')
        style.configure('Field.TLabel', font=('微软雅黑', 10),
                        background='#f4f4f6', foreground='#333')
        style.configure('Big.TButton', font=('微软雅黑', 12, 'bold'),
                        padding=12, background='#4f8ef7', foreground='white',
                        borderwidth=0)
        style.map('Big.TButton', background=[('active', '#3a7be6'),
                                              ('disabled', '#a0b8e0')])

        ttk.Label(self.root, text='智能海报生成系统', style='Title.TLabel')\
            .pack(pady=(24, 2))
        ttk.Label(self.root, text='基于 Hugging Face Diffusers（sd-turbo）',
                  style='Sub.TLabel').pack(pady=(0, 16))

        form = tk.Frame(self.root, bg='#f4f4f6')
        form.pack(fill='x', padx=36)

        # 场景
        ttk.Label(form, text='背景场景（英文提示词预设）', style='Field.TLabel')\
            .grid(row=0, column=0, sticky='w', pady=(6, 2))
        self.scene_var = tk.StringVar(value='coffee')
        scene_frame = tk.Frame(form, bg='#f4f4f6')
        scene_frame.grid(row=1, column=0, sticky='w', pady=(0, 8))
        for i, (val, label) in enumerate(SCENES):
            tk.Radiobutton(scene_frame, text=label, variable=self.scene_var,
                           value=val, bg='#f4f4f6', font=('微软雅黑', 10))\
                .grid(row=0, column=i, padx=(0, 10))

        # 自定义提示词
        ttk.Label(form, text='或自定义英文背景提示词（优先于场景）',
                  style='Field.TLabel').grid(row=2, column=0, sticky='w', pady=(6, 2))
        self.prompt_var = tk.StringVar(value='')
        tk.Entry(form, textvariable=self.prompt_var, width=62,
                 font=('Consolas', 10)).grid(row=3, column=0, sticky='we', pady=(0, 8))

        # 主标题
        ttk.Label(form, text='主标题（中文）', style='Field.TLabel')\
            .grid(row=4, column=0, sticky='w', pady=(6, 2))
        self.title_var = tk.StringVar(value='城市咖啡文化节')
        tk.Entry(form, textvariable=self.title_var, width=62,
                 font=('微软雅黑', 11)).grid(row=5, column=0, sticky='we', pady=(0, 8))

        # 副标题
        ttk.Label(form, text='副标题', style='Field.TLabel')\
            .grid(row=6, column=0, sticky='w', pady=(6, 2))
        self.subtitle_var = tk.StringVar(value='五一假期 · 中央公园广场')
        tk.Entry(form, textvariable=self.subtitle_var, width=62,
                 font=('微软雅黑', 10)).grid(row=7, column=0, sticky='we', pady=(0, 8))

        # 正文
        ttk.Label(form, text='正文要点（竖线 | 分隔多条）', style='Field.TLabel')\
            .grid(row=8, column=0, sticky='w', pady=(6, 2))
        self.body_var = tk.StringVar(value='30+ 精品咖啡品牌 | 手冲体验工坊 | 现场音乐演出')
        tk.Entry(form, textvariable=self.body_var, width=62,
                 font=('微软雅黑', 10)).grid(row=9, column=0, sticky='we', pady=(0, 8))

        # 页脚
        ttk.Label(form, text='页脚信息', style='Field.TLabel')\
            .grid(row=10, column=0, sticky='w', pady=(6, 2))
        self.footer_var = tk.StringVar(value='主办方：城市咖啡联盟  ·  详情关注官方公众号')
        tk.Entry(form, textvariable=self.footer_var, width=62,
                 font=('微软雅黑', 10)).grid(row=11, column=0, sticky='we', pady=(0, 8))

        # 模板
        ttk.Label(form, text='配色模板', style='Field.TLabel')\
            .grid(row=12, column=0, sticky='w', pady=(6, 2))
        tpl_frame = tk.Frame(form, bg='#f4f4f6')
        tpl_frame.grid(row=13, column=0, sticky='w', pady=(0, 12))
        self.template_var = tk.StringVar(value='warm')
        for i, (val, label) in enumerate(TEMPLATES):
            tk.Radiobutton(tpl_frame, text=label, variable=self.template_var,
                           value=val, bg='#f4f4f6', font=('微软雅黑', 10))\
                .grid(row=0, column=i, padx=(0, 14))

        # 生成按钮
        form.columnconfigure(0, weight=1)
        self.gen_btn = ttk.Button(self.root, text='生成海报', style='Big.TButton',
                                  command=self._on_generate)
        self.gen_btn.pack(pady=(8, 10), ipadx=40)

        # 状态/日志区
        self.status_var = tk.StringVar(value='正在加载模型，请稍候...')
        ttk.Label(self.root, textvariable=self.status_var, style='Sub.TLabel')\
            .pack(pady=(4, 2))

        self.log = tk.Text(self.root, height=5, font=('Consolas', 9),
                           bg='#222', fg='#ddd', relief='flat',
                           state='disabled')
        self.log.pack(fill='x', padx=36, pady=(4, 16))

    def _log(self, text):
        self.log.configure(state='normal')
        self.log.insert('end', text + '\n')
        self.log.see('end')
        self.log.configure(state='disabled')

    def _load_pipeline(self):
        def _worker():
            try:
                from sd_loader import load_pipeline
                self.pipe = load_pipeline(verbose=False)
                self.root.after(0, lambda: self.status_var.set(
                    '模型加载完成，填写信息后点击「生成海报」'))
                self.root.after(0, lambda: self.gen_btn.configure(state='normal'))
                self._log('模型加载就绪（sd-turbo，CPU 推理）')
            except Exception as e:
                self.root.after(0, lambda: self.status_var.set('模型加载失败：' + str(e)))
                self._log('加载失败: ' + str(e))
        self.gen_btn.configure(state='disabled')
        threading.Thread(target=_worker, daemon=True).start()

    def _on_generate(self):
        self.gen_btn.configure(state='disabled')
        self.status_var.set('正在生成，请稍候...')
        threading.Thread(target=self._generate_worker, daemon=True).start()

    def _generate_worker(self):
        try:
            from generate_poster import (generate_background, compose_poster,
                                         TEMPLATES, SCENE_PROMPTS, ROOT as GR)
            prompt = self.prompt_var.get().strip() or \
                SCENE_PROMPTS.get(self.scene_var.get(), SCENE_PROMPTS['coffee'])
            title = self.title_var.get().strip() or '智能海报'
            subtitle = self.subtitle_var.get().strip()
            body = [s.strip() for s in self.body_var.get().split('|') if s.strip()]
            footer = self.footer_var.get().strip()
            tpl = self.template_var.get()

            self._log('背景提示词: %s' % prompt[:60])
            t0 = time.time()
            bg, seed = generate_background(self.pipe, prompt, steps=4, seed=None)
            bg_dt = time.time() - t0
            self._log('背景生成完成 (%.1f 秒, seed=%d)' % (bg_dt, seed))

            poster = compose_poster(bg, title=title, subtitle=subtitle,
                                    body_lines=body, footer=footer,
                                    tag='POSTER', template=tpl)

            out_dir = os.path.join(GR, 'outputs')
            os.makedirs(out_dir, exist_ok=True)
            stamp = time.strftime('%Y%m%d_%H%M%S')
            out_path = os.path.join(out_dir, 'gui_%s_%s.png' % (tpl, stamp))
            poster.save(out_path)
            self._log('海报已保存: %s' % os.path.relpath(out_path, GR))
            self._log('总耗时 %.1f 秒' % (time.time() - t0))

            self.root.after(0, lambda: self.status_var.set(
                '完成！海报已保存到 outputs 目录'))
            os.startfile(out_path)   # 打开图片
        except Exception as e:
            self._log('生成失败: ' + str(e))
            self.root.after(0, lambda: self.status_var.set('生成失败：' + str(e)))
        finally:
            self.root.after(0, lambda: self.gen_btn.configure(state='normal'))


def main():
    root = tk.Tk()
    PosterApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()
