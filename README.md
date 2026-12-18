# 智能海报生成系统（基于 Diffusers sd-turbo）

计算机视觉课程设计：在开源项目 [Diffusers](https://github.com/huggingface/diffusers)
的基础上，实现一个具有实际功能的**智能海报生成系统**。

输入一段场景描述与海报文字，系统自动完成：AI 背景图生成 → 中文标题排版 →
配色模板合成，一键输出成品海报 PNG。

## 项目结构

```
poster_generator/
├── src/
│   ├── download_model.py    # 模型下载脚本（sd-turbo fp16，约 2.2 GB）
│   ├── verify_diffusers.py  # Diffusers 环境验证（运行原项目能力）
│   ├── sd_loader.py         # 模型加载公共模块
│   └── generate_poster.py   # 海报生成主程序（本项目的功能扩展）
├── demo/                    # 演示样张（提交用）
├── outputs/                 # 运行输出（不入库）
├── report/                  # 实验报告
├── requirements.txt
└── .gitignore
```

## 环境配置

Python 3.9+，无 GPU 要求（CPU 即可推理，已在 i5-12500H / 16 GB 内存机器上验证）。

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt

# 下载 sd-turbo 模型权重（国内镜像，约 2.2 GB，只需执行一次）
python src/download_model.py
```

## 运行验证（原项目能力）

```bash
python src/verify_diffusers.py
```

生成一张 512×512 测试图到 `demo/verify_output.png`，并打印推理耗时。

## 海报生成（功能扩展）

```bash
# 用内置咖啡场景生成暖橙模板海报
python src/generate_poster.py --scene coffee --title 城市咖啡文化节 \
    --subtitle "五一假期 · 中央公园广场" --template warm

# 自定义英文背景提示词 + 一次输出多套模板
python src/generate_poster.py --prompt "futuristic tech conference stage" \
    --title 人工智能开发者大会 --template deep mono --seed 7
```

输出保存在 `outputs/`，包含背景原图与成品海报。

### 参数说明

| 参数 | 说明 |
|---|---|
| `--scene` | 内置场景：coffee / music / tech / sports / food / nature |
| `--prompt` | 自定义英文背景提示词（SD 文本编码器只支持英文） |
| `--title / --subtitle` | 海报中文主/副标题，由排版层渲染 |
| `--body` | 正文要点，竖线 `\|` 分隔 |
| `--template` | 配色模板：deep（商务深蓝）/ warm（活力橙）/ mono（极简黑白） |
| `--steps` | sd-turbo 推理步数，默认 4（蒸馏模型 1~4 步即可） |
| `--seed` | 随机种子，固定后结果可复现 |

## 相对原开源项目的功能扩展

Diffusers 官方提供的是"文本 → 图像"的推理管线；本项目在其上扩展了：

1. **场景提示词库**：6 类常见海报场景的中文化封装，降低使用门槛；
2. **自动排版引擎**：中文标题自动缩放/折行、副标题、圆点要点、页脚、
   图片压暗遮罩与圆角标签，全部基于像素宽度自适应；
3. **多模板合成系统**：3 套配色模板一次运行批量输出；
4. **海报级工作流**：背景图与文字层分离，背景可复用，成品直接可用于打印/社交发布。

## 技术要点

- 模型：stabilityai/sd-turbo（SD 2.1 蒸馏版），CPU 推理，单张 512×512
  背景 4 步约 40~60 s（i5-12500H）
- `guidance_scale=0.0`：蒸馏模型不使用 CFG，这是与普通 SD 用法的核心差异
- 内存优化：`enable_attention_slicing()`，fp16 权重加载后上转 fp32
- 中文渲染：Pillow + 微软雅黑，与生成模型解耦，文字不受模型能力限制
