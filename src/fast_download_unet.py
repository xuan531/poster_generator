# -*- coding: utf-8 -*-
"""多线程分段下载器：对付单连接限速。
从 hf-mirror 直链取重定向后的 CDN 地址，12 个连接按 Range 并行拉取，
支持断点续传（.partN 文件保留，重跑自动续），最后合并为目标文件。
"""
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import requests

URL = 'https://hf-mirror.com/stabilityai/sd-turbo/resolve/main/unet/diffusion_pytorch_model.fp16.safetensors'
DEST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    'models', 'sd-turbo', 'unet', 'diffusion_pytorch_model.fp16.safetensors')
PART_DIR = DEST + '.parts'
N_THREADS = 12

HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}


def resolve_final_url():
    r = requests.head(URL, allow_redirects=True, timeout=30, headers=HEADERS)
    r.raise_for_status()
    size = int(r.headers.get('Content-Length', 0))
    print('CDN 最终地址: %s' % r.url[:90])
    print('文件总大小: %.2f GB' % (size / 1024**3))
    return r.url, size


def download_range(final_url, idx, start, end):
    """下载 [start, end] 闭区间到 part 文件，支持从已有长度续传。"""
    part = os.path.join(PART_DIR, 'part%02d' % idx)
    span = end - start + 1
    while True:
        done = os.path.getsize(part) if os.path.exists(part) else 0
        if done >= span:
            return idx, done, span
        headers = dict(HEADERS)
        headers['Range'] = 'bytes=%d-%d' % (start + done, end)
        try:
            with requests.get(final_url, headers=headers, stream=True,
                              timeout=(20, 60)) as r:
                if r.status_code == 429:
                    time.sleep(30)
                    continue
                r.raise_for_status()
                with open(part, 'ab') as f:
                    for chunk in r.iter_content(1024 * 256):
                        f.write(chunk)
        except Exception as e:
            print('  part%02d 异常: %s，5 秒后续传' % (idx, e))
            time.sleep(5)


def main():
    os.makedirs(PART_DIR, exist_ok=True)
    final_url, size = resolve_final_url()

    # 测试 CDN 是否支持 Range
    h = dict(HEADERS)
    h['Range'] = 'bytes=0-1023'
    r = requests.get(final_url, headers=h, timeout=30)
    if r.status_code != 206:
        raise SystemExit('CDN 不支持 Range 请求（HTTP %d），改用整文件下载' % r.status_code)
    print('Range 支持确认: HTTP 206')

    # 分 12 段
    bounds = []
    step = size // N_THREADS
    for i in range(N_THREADS):
        s = i * step
        e = size - 1 if i == N_THREADS - 1 else (i + 1) * step - 1
        bounds.append((i, s, e))

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=N_THREADS) as ex:
        futs = [ex.submit(download_range, final_url, i, s, e) for i, s, e in bounds]
        done_flag = False
        while not done_flag:
            time.sleep(10)
            done_flag = all(f.done() for f in futs)
            got = sum(os.path.getsize(os.path.join(PART_DIR, 'part%02d' % i))
                      for i in range(N_THREADS) if os.path.exists(os.path.join(PART_DIR, 'part%02d' % i)))
            speed = got / max(1, time.time() - t0) / 1024 / 1024
            print('进度 %6.1f%%  (%7.1f MB/s)' % (got / size * 100, speed), flush=True)

    # 合并
    print('合并分段文件...')
    with open(DEST, 'wb') as out:
        for i, _, _ in bounds:
            part = os.path.join(PART_DIR, 'part%02d' % i)
            with open(part, 'rb') as f:
                while True:
                    buf = f.read(1024 * 1024 * 8)
                    if not buf:
                        break
                    out.write(buf)
    final_size = os.path.getsize(DEST)
    if final_size != size:
        raise SystemExit('合并后大小不符: %d != %d' % (final_size, size))
    for i, _, _ in bounds:
        os.remove(os.path.join(PART_DIR, 'part%02d' % i))
    os.rmdir(PART_DIR)
    print('下载完成: %s (%.2f GB，总用时 %.1f 分钟)' % (DEST, final_size / 1024**3,
                                                      (time.time() - t0) / 60))


if __name__ == '__main__':
    main()
