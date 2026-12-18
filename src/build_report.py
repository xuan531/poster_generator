# -*- coding: utf-8 -*-
"""生成实验报告 docx（报告内容来自真实运行数据）。"""
import os
import re

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'report', '智能海报生成系统-实验报告.docx')

doc = Document()

# 页面边距
for sec in doc.sections:
    sec.top_margin, sec.bottom_margin = Cm(2.5), Cm(2.5)
    sec.left_margin, sec.right_margin = Cm(3), Cm(2.5)


def h1(text):
    p = doc.add_heading(text, level=1)
    return p


def h2(text):
    return doc.add_heading(text, level=2)


def body(text, indent=True):
    p = doc.add_paragraph(text)
    if indent:
        p.paragraph_format.first_line_indent = Pt(24)
    p.paragraph_format.line_spacing = Pt(24)
    for r in p.runs:
        r.font.size = Pt(12)
        r.font.name = 'Times New Roman'
        r._element.rPr.rFonts.set(
            '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}eastAsia', '宋体')
    return p


def caption(text, align=WD_ALIGN_PARAGRAPH.CENTER):
    p = doc.add_paragraph(text)
    p.alignment = align
    for r in p.runs:
        r.font.size = Pt(10.5)
        r.font.bold = True
    return p


def pic(path, width_cm=13):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(path, width=Cm(width_cm))
    return p


# ============ 封面 ============
for _ in range(4):
    doc.add_paragraph()
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run('智能海报生成系统')
r.font.size = Pt(26)
r.font.bold = True
t2 = doc.add_paragraph()
t2.alignment = WD_ALIGN_PARAGRAPH.CENTER
r2 = t2.add_run('——基于开源项目 Diffusers（sd-turbo）的功能扩展')
r2.font.size = Pt(16)
for _ in range(6):
    doc.add_paragraph()
info = [('姓　名', '刘璇'), ('学　号', '2429030053'),
        ('专　业', '人工智能'), ('班　级', '智能2402')]
for k, v in info:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run('%s：　%s' % (k, v)).font.size = Pt(14)
doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run('2026 年 12 月').font.size = Pt(14)
doc.add_page_break()

# ============ 1 选题 ============
h1('1 选题说明')
h2('1.1 开源项目选择')
body('本项目选择图像生成方向的开源项目 Diffusers（https://github.com/huggingface/diffusers）'
     '作为基础。Diffusers 是 Hugging Face 维护的扩散模型推理与训练库，封装了 Stable '
     'Diffusion 系列文生图模型的完整管线（文本编码器、U-Net、变分自编码器），文档完善、'
     '接口稳定，是当前 GitHub 上应用最广泛的图像生成项目之一。')
body('在本项目基础上，我设计并实现了一个具有实际功能的扩展应用：智能海报生成系统。'
     '用户输入场景描述与海报文字，系统自动完成 AI 背景图生成与中文文字排版，'
     '一键输出可直接使用的成品海报 PNG。')
h2('1.2 与原项目的关系')
body('Diffusers 官方提供的能力是"文本到图像"的推理管线，输出的是一张与提示词相关的图片，'
     '不包含任何面向实际应用的处理。本项目在其之上扩展了四个模块：场景提示词库、'
     '中文自动排版引擎、多模板配色系统与海报级工作流。所有扩展代码独立于原项目实现，'
     '仅通过 from_pretrained 接口调用原项目的管线能力，符合"在原开源项目基础上完成'
     '具体功能扩展，而非仅运行原有示例程序"的要求。')

# ============ 2 环境配置 ============
h1('2 环境配置与原项目运行验证')
h2('2.1 硬件环境与方案选型')
body('开发机器配置为 Intel Core i5-12500H（12 核）、16 GB 内存，无独立 NVIDIA 显卡，'
     '不支持 CUDA。因此推理方案确定为 CPU 推理，并选择 Stable Diffusion 的蒸馏加速版本 '
     'sd-turbo（约 2.2 GB）作为底层模型：该模型将推理步数从普通 SD 的 20~30 步压缩到 '
     '1~4 步，在 12 核 CPU 上单张 512×512 图像约需 40~60 秒，处于可接受的演示范围；'
     '若使用普通 SD-1.5，单张需要 3~5 分钟。')
h2('2.2 软件环境')
body('Python 3.9.13，主要依赖见表1。')
caption('表1 软件环境与版本')
rows = [('组件', '版本', '用途'),
        ('torch (CPU)', '2.8.0', '深度学习推理框架'),
        ('diffusers', '0.36.0', '扩散模型管线（开源项目本体）'),
        ('transformers', '4.57.6', '文本编码器 CLIP'),
        ('accelerate', '—', '推理加速与内存优化'),
        ('pillow', '11.3.0', '海报文字排版与合成')]
tbl = doc.add_table(rows=len(rows), cols=3)
tbl.style = 'Table Grid'
for i, row in enumerate(rows):
    for j, cell in enumerate(row):
        c = tbl.rows[i].cells[j]
        c.text = cell
        for pr in c.paragraphs[0].runs:
            pr.font.size = Pt(10.5)
h2('2.3 模型获取')
body('模型权重通过国内镜像 hf-mirror.com 下载（脚本 src/download_model.py）。下载过程中'
     '遇到两个真实问题并分别解决：其一，镜像对单连接限速约 0.13 MB/s，直接下载 1.7 GB 的 '
     'U-Net 权重预计需要 4 小时以上，为此实现了 12 连接的分段并行下载器（src/'
     'fast_download_unet.py），将速度提升到约 2.6 MB/s；其二，镜像的匿名 API 存在限流，'
     '脚本对 429 响应做了等待重试处理。')
h2('2.4 原项目运行验证')
body('环境配置完成后，按 Diffusers 官方文档的调用方式运行验证脚本（src/verify_diffusers.py）：'
     '加载 sd-turbo 管线，以 2 步推理生成一张 512×512 测试图像（耗时 26.1 秒），'
     '生成内容与提示词高度吻合，保存在 demo/verify_output.png。'
     '验证通过，说明环境配置正确、原开源项目可以正常推理。')

# ============ 3 系统设计 ============
h1('3 扩展应用设计与实现')
h2('3.1 总体流程')
body('系统工作流分为三步：（1）背景生成——将场景描述翻译为英文提示词，调用 sd-turbo '
     '生成 512×512 主题背景图；（2）智能排版——按海报版式把背景图裁切放置于顶部，'
     '在下方内容区排布主标题、副标题、正文要点与页脚；（3）模板合成——套用配色模板输出'
     '成品 PNG，支持一次运行输出多套模板。')
h2('3.2 核心模块')
body('（1）场景提示词库。SD 的文本编码器只支持英文，而海报文字必须中文。系统将二者解耦：'
     '内置 coffee、music、tech、sports、food、nature 六类场景的英文提示词预设，用户不必'
     '撰写英文；海报文字由排版层用 Pillow 直接渲染，不受模型语言能力限制。')
body('（2）中文自动排版引擎。基于像素宽度自适应：主标题按可用宽度自动缩放字号并折行'
     '（最多两行），副标题、正文要点（带圆点符号）、页脚逐级排布；背景图底部叠加渐变'
     '压暗遮罩，保证压图文字可读；图片左下角放置圆角色块标签。字体使用微软雅黑，'
     '缺失时自动回退到黑体。')
body('（3）多模板配色系统。内置三套配色：deep（商务深蓝）、warm（活力暖橙）、mono'
     '（极简黑白），每套定义背景、标题、正文、强调色等 8 个颜色位，一次运行可批量输出。')
body('（4）工程细节。CPU 推理使用 enable_attention_slicing() 降低峰值内存；权重以 fp16 '
     '存储、加载后上转 float32（CPU 对 fp16 计算支持不佳）；随机种子可固定，保证结果可复现。')

# ============ 4 实验结果 ============
h1('4 实验结果与运行演示')
body('（本节数据与样张来自实际运行，运行环境同 2.1 节。）')
h2('4.1 生成效率')
body('CPU 推理实测数据：管线加载（进程启动与权重读取）约 30 秒；单张 512×512 背景'
     '4 步推理约 20 秒（每步约 3.1 秒，首次冷启动 38 秒）；排版合成不足 1 秒；'
     '即从启动程序到输出一张成品海报约 50 秒，背景图可复用时仅排版秒级完成。'
     '固定随机种子后多次运行输出完全一致，结果可复现。'
     '对单连接限速问题的对比：单连接 0.13 MB/s，12 连接并行 2.6 MB/s，提速约 20 倍。')
h2('4.2 海报样张')
body('按三个场景各生成一套海报（样张与验证图同存于 demo 目录），以下为部分样张。')
pic(os.path.join(ROOT, 'demo', 'poster_coffee_warm.png'), width_cm=9)
caption('图1 coffee 场景 × warm 模板（seed=42，背景推理 38.1 秒）')
pic(os.path.join(ROOT, 'demo', 'poster_tech_deep.png'), width_cm=9)
caption('图2 tech 场景 × deep 模板（seed=7，背景推理 19.7 秒）')
pic(os.path.join(ROOT, 'demo', 'poster_music_mono.png'), width_cm=9)
caption('图3 music 场景 × mono 模板（seed=11，背景推理 19.9 秒）')

# ============ 5 问题与解决 ============
h1('5 遇到的问题与解决过程')
body('（1）无独立显卡。原计划使用 Stable Diffusion 标准管线，实测普通模型在 CPU 上'
     '单张需要 3 分钟以上，改为蒸馏版 sd-turbo 后压缩到 1 分钟内。')
body('（2）CPU 不支持 fp16 计算。权重文件为 fp16 格式，直接以 torch_dtype=float16 加载'
     '推理会在 CPU 上报错或极慢，解决方式是加载时上转 float32，磁盘占用与内存占用兼顾。')
body('（3）guidance_scale 参数失效。sd-turbo 为蒸馏模型，不再使用 CFG（无分类器引导），'
     '文档要求 guidance_scale=0.0，沿用普通 SD 的 7.5 会得到噪声图。这一差异是阅读'
     '官方模型卡后确认的。')
body('（4）模型下载受限。镜像单连接限速导致预计下载时间超过 4 小时，实现 12 连接'
     '分段下载器后提速约 20 倍；期间还处理了 CDN 读取超时与镜像 429 限流。')
body('（5）排版层遮罩尺寸错误。渐变遮罩最初只覆盖图片底部 240 像素，与整图粘贴时'
     '触发 PIL 尺寸不匹配错误，重构为与图片等高的分段遮罩后修复。')

# ============ 6 总结 ============
h1('6 总结与改进方向')
body('本项目完成了从开源项目选型、环境配置、原项目运行验证到功能扩展的完整流程。'
     '在 Diffusers 之上实现的智能海报生成系统具备实际使用价值：非设计人员输入几个中文'
     '关键词即可获得可用海报，生成过程不到 1 分钟。')
body('改进方向：（1）接入双语翻译模型，让中文场景描述直接驱动背景生成；'
     '（2）支持竖排文字与更多版式（顶部文字、居中文字等）；（3）加入 IP-Adapter 等可控'
     '生成手段，把 Logo 或指定产品图融入背景；（4）在具备 GPU 的环境下开放 768 分辨率'
     '与更多推理步数，提升背景质量。')

os.makedirs(os.path.dirname(OUT), exist_ok=True)
doc.save(OUT)
print('报告已生成:', OUT)
