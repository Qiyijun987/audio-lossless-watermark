# 音频无损鲁棒水印系统（ALRW）

复现论文：**Audio-lossless robust watermarking against desynchronization attacks**  
Jingxuan Li, Shijun Xiang, *Signal Processing* 198 (2022) 108561.  
DOI: [10.1016/j.sigpro.2022.108561](https://doi.org/10.1016/j.sigpro.2022.108561)

本项目完整复现了论文提出的两阶段音频无损鲁棒水印算法，并封装为可交互的 Web 系统（FastAPI + 前端），支持部署到华为云。

## 算法原理

算法分两阶段（见论文图 1）：

1. **鲁棒水印嵌入**：对幅度范围 `[-λA, λA]` 内的样本，按位置每 4 个连续样本做两层整数 Haar 小波变换得到低频系数，统计低频直方图（bin 宽 `2M`）。相邻两个 bin 为一组，通过把低频系数 `±2M` 跨 bin 移动来调整计数比例 `a/b` 与 `b/a`，嵌入 1 bit 鲁棒水印。直方图形状对去同步攻击（TSM、裁剪、抖动）不变，因此鲁棒。
2. **补偿信息可逆嵌入**：计算鲁棒嵌入造成的失真 `D = F − Fw1`，二值化后每 4 样本合并为 1 位，连同 bin 宽 `M`、水印长度、哈希值打包为附加信息，用预测误差扩展的可逆水印方式嵌入 `Fw1`，得到最终水印音频 `Fw`。

接收端先可逆提取附加信息恢复 `Fw1` 与哈希 `H1`，计算 `Fw1` 的哈希 `H2` 比对：若相等则未受攻击，无损恢复原始音频并提取水印；否则判定被攻击，直接提取鲁棒水印用于版权保护。

### 复现中的关键发现

- 两层 Haar DWT 增益为 1，低频系数移动 `±2M`（一个低频 bin）对应时域 4 个样本各自 `±2M`。论文公式 (25)(26) 恢复幅度写作 `±M` 应为笔误，**实测需 `±2M` 才能无损恢复**（本实现已按 `±2M` 修正并验证恢复误差为 0）。
- bin 对齐用嵌入时确定的固定 bin 宽（存于补偿信息），使直方图对裁剪、抖动（样本值不变、仅删内容）保持对齐；对 MP3 压缩由 `attack.mp3_compress` 预先补偿 libmp3lame 编码器引入的整体增益伪影（非 MP3 本质），从而兼顾 MP3 与去同步攻击两类鲁棒性。

## 目录结构

```
alrw/           核心算法包
  haar.py        整数 Haar 两层 DWT
  chaos.py       logistic 混沌加密
  robust_embed.py 鲁棒水印嵌入/提取/恢复（直方图形状）
  reversible.py  可逆嵌入/提取（预测误差扩展）
  compensate.py  补偿信息打包/解析
  pipeline.py    完整两阶段流程
  attack.py      攻击模拟（噪声/滤波/TSM/TIPS/抖动/裁剪）
  audio_io.py    音频读写（int16 PCM）
app/            Web 后端与前端
  main.py        FastAPI 接口
  static/index.html 前端页面
experiments/    实验脚本与结果
tests/          单元测试
datasets/mit/   原始音频（MIT sound.media.mit.edu）
```

## 环境依赖

- Python 3.10+
- 依赖见 `requirements.txt`

```bash
pip install -r requirements.txt
```

## 运行

启动 Web 服务：

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

浏览器访问 `http://localhost:8000`，按页面三步操作：① 嵌入 → ②（可选）攻击 → ③ 提取。

### API

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/embed` | 上传音频 + 水印文本，返回水印音频、SNR、session_id |
| POST | `/api/attack` | 上传音频 + 攻击类型/参数，返回攻击音频 |
| POST | `/api/extract` | 上传水印音频 + session_id，返回水印、是否被攻击、恢复音频 |

## 实验复现

先下载实验音频数据（论文所用 MIT track1–track7，约 7MB）：

```bash
python download_data.py
```

然后运行实验与测试：

```bash
python experiments/full_experiment.py   # 6 段音频 SNR 与各类攻击 BER
python experiments/visualize.py         # 生成案例可视化图
python tests/test_pipeline.py           # 端到端无损恢复验证
```

结果见 `experiments/results.md`。核心结论（对照论文 Table 1、5–11）：

- SNR 约 34–38 dB（论文 36–43 dB，均 > 20 dB 满足不可感知性要求）。
- 高斯噪声（45/40/35 dB）、低通滤波（8/7/6 kHz）、抖动（1/10–1/500）、裁剪（5/10/15%）下 **BER = 0**，与论文一致。
- MP3 压缩 128/96 kbps 下 BER = 0，64/48 kbps 少数音频 1–12 bit 错误（论文 0–8/50），趋势一致。
- TSM 缩放存在少量边界误差（实现工具差异，论文用 CoolEditPro），BER 多低于 20%。
- 无攻击时水印提取 BER = 0，原始音频**无损恢复**（误差 0）。

## 华为云部署

1. 购买华为云 ECS（建议 2 核 4G），安全组开放 8000 端口，绑定公网 IP。
2. 在云主机安装 Python 3.10+ 与依赖，上传本项目。
3. 运行 `python -m uvicorn app.main:app --host 0.0.0.0 --port 8000`（或用 Docker 容器）。
4. 通过 `http://<公网IP>:8000` 访问。

## 许可

本项目仅用于教学与学术复现。
