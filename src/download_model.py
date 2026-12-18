# -*- coding: utf-8 -*-
"""下载 sd-turbo 模型（fp16 权重，约 2.2 GB）到本地 models/ 目录。
使用 hf-mirror.com 镜像加速国内下载。
"""
import os
import sys
import time

os.environ.setdefault('HF_ENDPOINT', 'https://hf-mirror.com')

from huggingface_hub import snapshot_download

DEST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'models', 'sd-turbo')

t0 = time.time()
path = snapshot_download(
    repo_id='stabilityai/sd-turbo',
    local_dir=DEST,
    allow_patterns=[
        '*.json',
        '*.txt',
        '*.fp16.safetensors',
    ],
    max_workers=4,
)
dt = time.time() - t0
total = 0
for root, _, files in os.walk(path):
    for f in files:
        total += os.path.getsize(os.path.join(root, f))
print('下载完成: %s' % path)
print('总大小 %.2f GB，用时 %.1f 分钟' % (total / 1024**3, dt / 60))
