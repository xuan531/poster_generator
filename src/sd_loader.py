# -*- coding: utf-8 -*-
"""加载本地 sd-turbo 模型的公共模块。"""
import os

import torch

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         'models', 'sd-turbo')

_PIPE = None


def load_pipeline(model_dir=None, verbose=True):
    """加载文生图管线（进程内单例，避免重复占用内存）。

    sd-turbo 使用说明：
      - 推理步数 1~4 即可出图（普通 SD 需要 20~30 步）
      - guidance_scale 必须设为 0.0（蒸馏模型不再使用 CFG）
    """
    global _PIPE
    if _PIPE is not None:
        return _PIPE

    from diffusers import AutoPipelineForText2Image

    model_dir = model_dir or MODEL_DIR
    if not os.path.isdir(model_dir):
        raise FileNotFoundError(
            '未找到模型目录 %s，请先运行 python src/download_model.py' % model_dir)

    if verbose:
        print('正在加载模型（首次约需 30~60 秒）...')
    pipe = AutoPipelineForText2Image.from_pretrained(
        model_dir, dtype=torch.float32, variant='fp16')
    pipe.enable_attention_slicing()  # 降低 CPU 峰值内存
    _PIPE = pipe
    if verbose:
        print('模型加载完成')
    return pipe
