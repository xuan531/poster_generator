# -*- coding: utf-8 -*-
"""排版逻辑离线测试：不用模型，用程序生成的占位图验证 compose_poster。
确保模型下载完成后一次跑通。输出到 outputs/_layout_test/，不入库。
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_poster import compose_poster, ROOT

OUT = os.path.join(ROOT, 'outputs', '_layout_test')
os.makedirs(OUT, exist_ok=True)

# 生成一张带渐变与圆形的占位"照片"
bg = Image.new('RGB', (512, 512))
px = bg.load()
for y in range(512):
    for x in range(512):
        px[x, y] = (int(40 + x * 0.25), int(80 + y * 0.2), 160)
d = ImageDraw.Draw(bg)
d.ellipse((120, 100, 400, 380), fill=(250, 200, 80))

poster = compose_poster(
    bg,
    title='排版离线测试标题很长很长需要自动缩放字号来适配宽度限制',
    subtitle='副标题测试：五月二十日至二十二日',
    body_lines=['第一条要点：验证中文折行与圆点符号是否正常显示',
                '第二条要点：验证正文颜色与间距'],
    footer='主办方：离线测试  ·  版式 v1',
    tag='TEST',
    template='warm')
p1 = os.path.join(OUT, 'warm.png')
poster.save(p1)
print('warm 模板 OK:', os.path.basename(p1), poster.size)

poster2 = compose_poster(bg, title='深蓝模板测试', subtitle='副标题',
                         body_lines=['要点一', '要点二'], footer='页脚',
                         tag='DEMO', template='deep')
p2 = os.path.join(OUT, 'deep.png')
poster2.save(p2)
print('deep 模板 OK:', os.path.basename(p2), poster2.size)

poster3 = compose_poster(bg, title='黑白极简', template='mono')
p3 = os.path.join(OUT, 'mono.png')
poster3.save(p3)
print('mono 模板 OK:', os.path.basename(p3), poster3.size)
print('全部排版测试通过')
