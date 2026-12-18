# -*- coding: utf-8 -*-
"""智能海报生成系统
基于 Hugging Face Diffusers（sd-turbo）的功能扩展应用：
  1. 根据场景描述用 SD-Turbo 生成海报背景图（AI 生成部分）
  2. 用 PIL 完成中文标题/副标题/正文/页脚的自动排版（本项目的扩展功能）
  3. 内置 3 套配色模板，一次运行可输出多版海报

用法示例：
  python src/generate_poster.py --scene coffee --title 城市咖啡文化节 \
      --subtitle 五一假期 · 中央公园 --template warm
  python src/generate_poster.py --prompt "futuristic tech conference stage" \
      --title 人工智能开发者大会 --seed 7 --template deep mono
"""
import argparse
import os
import sys
import time

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sd_loader import load_pipeline

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------- 版面常量 ----------------
POSTER_W, POSTER_H = 1080, 1528   # 成品海报尺寸
IMG_H = 780                       # 顶部背景图高度
MARGIN = 60                       # 页边距

# ---------------- 配色模板 ----------------
TEMPLATES = {
    'deep': dict(  # 商务深蓝
        bg=(14, 27, 51), title=(255, 255, 255), sub=(184, 198, 226),
        body=(222, 230, 244), accent=(79, 142, 247), chip_bg=(79, 142, 247),
        chip_text=(255, 255, 255), footer=(150, 165, 195),
    ),
    'warm': dict(  # 活力暖橙
        bg=(250, 244, 236), title=(31, 31, 31), sub=(107, 107, 107),
        body=(80, 80, 80), accent=(242, 118, 46), chip_bg=(242, 118, 46),
        chip_text=(255, 255, 255), footer=(150, 140, 128),
    ),
    'mono': dict(  # 极简黑白
        bg=(17, 17, 17), title=(255, 255, 255), sub=(170, 170, 170),
        body=(210, 210, 210), accent=(255, 255, 255), chip_bg=(255, 255, 255),
        chip_text=(17, 17, 17), footer=(140, 140, 140),
    ),
}

# ---------------- 场景提示词预设 ----------------
# SD 的文本编码器只认英文，海报文字由排版层渲染，中文不受影响
SCENE_PROMPTS = {
    'coffee': ('coffee beans and latte art on a wooden table, warm morning '
               'light, cozy cafe atmosphere, photography, shallow depth of field'),
    'music':  ('music festival stage at dusk with colorful stage lights and '
               'crowd silhouettes, energetic atmosphere, photography'),
    'tech':   ('futuristic technology conference stage, blue neon lights, '
               'abstract digital particles, cinematic lighting'),
    'sports': ('runner sprinting on a city track at sunrise, dynamic motion, '
               'golden light, sports photography'),
    'food':   ('gourmet dishes on a long dining table, top view, vibrant '
               'colors, food photography, soft natural light'),
    'nature': ('misty green mountains and a calm lake at dawn, wide landscape, '
               'soft pastel sky, minimalist photography'),
}


def _find_font(candidates, size):
    from PIL import ImageFont
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _font(size, bold=False):
    """按 Windows 常见字体路径取字体，其他系统自动回退。"""
    if bold:
        return _find_font([
            r'C:\Windows\Fonts\msyhbd.ttc',   # 微软雅黑 加粗
            r'C:\Windows\Fonts\simhei.ttf',   # 黑体
            '/System/Library/Fonts/PingFang.ttc',
        ], size)
    return _find_font([
        r'C:\Windows\Fonts\msyh.ttc',         # 微软雅黑
        r'C:\Windows\Fonts\simsun.ttc',       # 宋体
        '/System/Library/Fonts/PingFang.ttc',
    ], size)


def _text_w(draw, text, font):
    box = draw.textbbox((0, 0), text, font=font)
    return box[2] - box[0]


def _wrap(text, font, max_w, draw):
    """按像素宽度做中文折行。"""
    lines, cur = [], ''
    for ch in text:
        if _text_w(draw, cur + ch, font) <= max_w:
            cur += ch
        else:
            if cur:
                lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def cover_crop(img, tw, th):
    """把任意尺寸图片按 cover 方式裁剪到目标比例（不拉伸变形）。"""
    w, h = img.size
    scale = max(tw / w, th / h)
    img = img.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.LANCZOS)
    w, h = img.size
    x = (w - tw) // 2
    y = max(0, (h - th) // 3)   # 偏上裁剪，保留画面主体
    return img.crop((x, y, x + tw, y + th))


def generate_background(pipe, prompt, steps, seed, height=512, width=512):
    """调用 sd-turbo 生成背景图。"""
    if seed is None:
        seed = int(time.time())
    gen = __import__('torch').Generator('cpu').manual_seed(seed)
    image = pipe(prompt=prompt, num_inference_steps=steps, guidance_scale=0.0,
                 height=height, width=width, generator=gen).images[0]
    return image, seed


def _bottom_gradient_mask(w, h, band=240, alpha_max=110):
    """图片底部 band 像素内由透明渐变到 alpha_max 的遮罩，保证压图文字可读。"""
    strip = Image.new('L', (1, h), 0)
    for y in range(band):
        strip.putpixel((0, h - band + y), int(alpha_max * (y / (band - 1))))
    return strip.resize((w, h))


def _rounded(draw, xy, radius, fill):
    draw.rounded_rectangle(xy, radius=radius, fill=fill)


def compose_poster(bg_img, title, subtitle='', body_lines=(), footer='',
                   tag='EVENT', template='deep'):
    """把 AI 背景与文字元素合成成品海报（本项目的核心扩展逻辑）。"""
    tpl = TEMPLATES.get(template, TEMPLATES['deep'])
    canvas = Image.new('RGB', (POSTER_W, POSTER_H), tpl['bg'])
    draw = ImageDraw.Draw(canvas)

    # 1. 背景图 + 底部渐变遮罩
    photo = cover_crop(bg_img.convert('RGB'), POSTER_W, IMG_H)
    canvas.paste(photo, (0, 0))
    dark = Image.new('RGB', (POSTER_W, IMG_H), (0, 0, 0))
    canvas.paste(dark, (0, 0),
                 _bottom_gradient_mask(POSTER_W, IMG_H, band=240, alpha_max=110))
    draw = ImageDraw.Draw(canvas)

    # 2. 图底部的场景标签（小圆角色块）
    if tag:
        f_tag = _font(26, bold=True)
        tw = _text_w(draw, tag, f_tag)
        chip_w, chip_h = tw + 44, 52
        _rounded(draw, (MARGIN, IMG_H - chip_h - 28, MARGIN + chip_w, IMG_H - 28),
                 14, tpl['chip_bg'])
        draw.text((MARGIN + 22, IMG_H - chip_h - 28 + 10), tag, font=f_tag,
                  fill=tpl['chip_text'])

    # 3. 主标题（自动缩字号 + 自动折行，最多两行）
    f_title = _font(84, bold=True)
    max_tw = POSTER_W - 2 * MARGIN
    while f_title.size > 48 and _text_w(draw, title, f_title) > max_tw:
        f_title = _font(f_title.size - 4, bold=True)
    t_lines = _wrap(title, f_title, max_tw, draw)
    if len(t_lines) > 2:                       # 超两行则整体降一号再排
        f_title = _font(max(48, f_title.size - 16), bold=True)
        t_lines = _wrap(title, f_title, max_tw, draw)[:2]

    y = IMG_H + 64
    draw.rectangle((MARGIN, y, MARGIN + 120, y + 6), fill=tpl['accent'])  # 标题上方色条
    y += 40
    for line in t_lines:
        draw.text((MARGIN, y), line, font=f_title, fill=tpl['title'])
        y += int(f_title.size * 1.32)

    # 4. 副标题
    if subtitle:
        y += 26
        f_sub = _font(36)
        for line in _wrap(subtitle, f_sub, max_tw, draw)[:2]:
            draw.text((MARGIN, y), line, font=f_sub, fill=tpl['sub'])
            y += 54

    # 5. 正文要点（逐行圆点）
    if body_lines:
        y += 36
        f_body = _font(30)
        for item in body_lines:
            draw.ellipse((MARGIN + 2, y + 14, MARGIN + 14, y + 26),
                         fill=tpl['accent'])
            for line in _wrap(item, f_body, max_tw - 34, draw)[:2]:
                draw.text((MARGIN + 34, y), line, font=f_body, fill=tpl['body'])
                y += 50
            y += 10

    # 6. 页脚
    if footer:
        f_foot = _font(26)
        draw.rectangle((MARGIN, POSTER_H - 96, POSTER_W - MARGIN, POSTER_H - 93),
                       fill=tpl['accent'])
        draw.text((MARGIN, POSTER_H - 70), footer, font=f_foot,
                  fill=tpl['footer'])

    return canvas


def run(args):
    pipe = load_pipeline()
    prompt = args.prompt or SCENE_PROMPTS.get(args.scene, SCENE_PROMPTS['coffee'])
    print('背景提示词: %s' % prompt)
    print('推理步数: %d  模板: %s' % (args.steps, ' '.join(args.template)))

    t0 = time.time()
    bg, seed = generate_background(pipe, prompt, args.steps, args.seed)
    print('背景图生成完成，耗时 %.1f 秒（seed=%d）' % (time.time() - t0, seed))

    os.makedirs(args.out_dir, exist_ok=True)
    stamp = time.strftime('%Y%m%d_%H%M%S')
    bg_path = os.path.join(args.out_dir, 'bg_%s.png' % stamp)
    bg.save(bg_path)
    print('背景图已保存: %s' % os.path.relpath(bg_path, ROOT))

    body = [s for s in args.body.split('|') if s.strip()] if args.body else []
    results = []
    for tpl_name in args.template:
        poster = compose_poster(
            bg, title=args.title, subtitle=args.subtitle, body_lines=body,
            footer=args.footer, tag=args.tag, template=tpl_name)
        out = os.path.join(args.out_dir, 'poster_%s_%s.png' % (tpl_name, stamp))
        poster.save(out)
        results.append(out)
        print('海报已保存: %s' % os.path.relpath(out, ROOT))
    return results


def build_parser():
    p = argparse.ArgumentParser(description='智能海报生成系统（Diffusers sd-turbo）')
    p.add_argument('--scene', default='coffee', choices=sorted(SCENE_PROMPTS),
                   help='内置场景（背景提示词预设）')
    p.add_argument('--prompt', default=None, help='自定义英文背景提示词，优先于 --scene')
    p.add_argument('--title', default='城市咖啡文化节', help='海报主标题（中文）')
    p.add_argument('--subtitle', default='五一假期 · 中央公园广场', help='副标题')
    p.add_argument('--body', default='30+ 精品咖啡品牌|手冲体验工坊|现场音乐演出',
                   help='正文要点，用竖线 | 分隔多条')
    p.add_argument('--footer', default='主办方：城市咖啡联盟  ·  详情关注官方公众号',
                   help='页脚信息')
    p.add_argument('--tag', default='EVENT', help='图片左下角的小标签')
    p.add_argument('--template', nargs='+', default=['warm'],
                   choices=sorted(TEMPLATES), help='配色模板，可选多个一次输出')
    p.add_argument('--steps', type=int, default=4, help='sd-turbo 推理步数（1~4）')
    p.add_argument('--seed', type=int, default=None, help='随机种子（可复现）')
    p.add_argument('--out-dir', default=os.path.join(ROOT, 'outputs'),
                   help='输出目录')
    return p


if __name__ == '__main__':
    run(build_parser().parse_args())
