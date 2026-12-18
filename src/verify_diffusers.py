# -*- coding: utf-8 -*-
"""Diffusers 环境验证脚本：加载 sd-turbo 并生成一张图，证明原项目可运行。
对应课程要求的第一步：完成环境配置并成功运行开源项目。
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sd_loader import load_pipeline

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   'demo', 'verify_output.png')


def main():
    pipe = load_pipeline()

    print('开始生成验证图片（2 步推理）...')
    t0 = time.time()
    image = pipe(
        prompt='a golden retriever catching a frisbee in a sunny park, '
               'photorealistic, highly detailed',
        num_inference_steps=2,
        guidance_scale=0.0,
        height=512,
        width=512,
    ).images[0]
    dt = time.time() - t0

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    image.save(OUT)
    print('生成完成，耗时 %.1f 秒' % dt)
    print('已保存到 %s' % OUT)


if __name__ == '__main__':
    main()
