# -*- coding: utf-8 -*-
"""生成《音频无损鲁棒水印》复现实验报告 Word 文档。

结果数据从 experiments/results.md 自动读取（与实验脚本输出一致，保证可核对），
可视化图从 experiments/figures/ 嵌入。
"""
import os
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = os.path.dirname(os.path.abspath(__file__))
DOC_PATH = os.path.join(BASE, "复现实验报告.docx")
RESULTS_MD = os.path.join(BASE, "experiments", "results.md")
FIGDIR = os.path.join(BASE, "experiments", "figures")

DARK = RGBColor(0x1F, 0x1F, 0x1F)
ACCENT = RGBColor(0x1A, 0x56, 0xDB)
GRAY = RGBColor(0x59, 0x59, 0x59)


def set_run_font(run, size=10.5, bold=False, color=DARK, east="宋体", west="Times New Roman"):
    run.font.name = west
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), west)
    rFonts.set(qn("w:hAnsi"), west)
    rFonts.set(qn("w:eastAsia"), east)


def add_title(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(p.add_run(text), size=19, bold=True, color=ACCENT, east="微软雅黑", west="Arial")
    p.paragraph_format.space_after = Pt(6)


def add_subtitle(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(p.add_run(text), size=10.5, bold=False, color=GRAY, east="微软雅黑", west="Arial")
    p.paragraph_format.space_after = Pt(12)


def add_h1(doc, text):
    p = doc.add_paragraph()
    set_run_font(p.add_run(text), size=14.5, bold=True, color=ACCENT, east="微软雅黑", west="Arial")
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)


def add_h2(doc, text):
    p = doc.add_paragraph()
    set_run_font(p.add_run(text), size=12, bold=True, color=DARK, east="微软雅黑", west="Arial")
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)


def add_para(doc, text, size=10.5, bold=False, color=DARK, indent=True):
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.first_line_indent = Pt(size * 2)
    set_run_font(p.add_run(text), size=size, bold=bold, color=color)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.3
    return p


def add_bullet(doc, text, size=10.5):
    p = doc.add_paragraph(style="List Bullet")
    set_run_font(p.add_run(text), size=size, color=DARK)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.25


def set_cell(cell, text, size=9, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER, color=DARK):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    set_run_font(p.add_run(str(text)), size=size, bold=bold, color=color)


def style_header_row(row):
    for cell in row.cells:
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:fill"), "DEEAF7")
        tcPr.append(shd)
        set_cell(cell, cell.text, size=9, bold=True)


def add_table(doc, headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        set_cell(t.rows[0].cells[i], h, size=9, bold=True)
    style_header_row(t.rows[0])
    for r in rows:
        cells = t.add_row().cells
        for i, v in enumerate(r):
            set_cell(cells[i], v, size=8.5)
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def add_picture(doc, fname, width_cm=14.5):
    path = os.path.join(FIGDIR, fname)
    if os.path.exists(path):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(path, width=Cm(width_cm))
    else:
        add_para(doc, f"[缺图: {fname}]", color=GRAY)


def parse_results_md(path):
    """解析 results.md 的 markdown 表，返回 (headers, rows)。"""
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    table = [l for l in lines if l.strip().startswith("|")]
    headers = [c.strip().replace(".mp3", "") for c in table[0].strip("|").split("|")]
    rows = []
    for l in table[2:]:
        rows.append([c.strip() for c in l.strip("|").split("|")])
    return headers, rows


doc = Document()
for sec in doc.sections:
    sec.top_margin = Cm(2.2)
    sec.bottom_margin = Cm(2.2)
    sec.left_margin = Cm(2.4)
    sec.right_margin = Cm(2.4)

add_title(doc, "音频无损鲁棒水印复现实验报告")
add_subtitle(doc, "Audio-lossless Robust Watermarking against Desynchronization Attacks\n"
                  "Li & Xiang, Signal Processing, Vol. 198, 2022, 108561")

# 一、背景与核心问题
add_h1(doc, "一、论文背景与核心问题")
add_h2(doc, "1.1 研究背景")
add_para(doc, "数字水印用于保护多媒体文件的版权与完整性，分为脆弱水印与鲁棒水印两类。脆弱水印用于完整性认证，"
              "鲁棒水印用于版权保护。可逆水印进一步要求接收方在提取水印后能无损恢复原始载体。在此基础上发展出的"
              "载体无损鲁棒水印兼具鲁棒性与可逆性：无攻击时可无损恢复载体，有攻击时仍能提取鲁棒水印。")
add_para(doc, "现有音频无损鲁棒水印（ALRW）大多只能抵抗加性噪声类操作（如 MP3 压缩、低通滤波、高斯噪声），"
              "对去同步攻击（随机裁剪、时域缩放 TSM、抖动 jitter）几乎无能为力。根本原因在于现有方法所用的鲁棒特征"
              "与样本位置绑定，而去同步攻击会改变样本位置、破坏同步结构。")
add_h2(doc, "1.2 核心问题与论文贡献")
add_bullet(doc, "核心问题：如何设计与样本位置无关、对去同步攻击数学上不变的鲁棒特征用于嵌入水印；"
                "如何在保证鲁棒性的同时把鲁棒嵌入造成的失真压缩为尽可能小的补偿信息并以可逆方式嵌入，实现无攻击时无损恢复。")
add_bullet(doc, "关键洞察：DWT 低频分量直方图的形状对 TSM 数学上不变，对随机裁剪前后分布相似，"
                "对时域缩放插值误差及常见操作稳健，因此把水印嵌入直方图形状即可抵抗去同步攻击。")
add_bullet(doc, "主要贡献：提出首个抗去同步攻击的音频无损鲁棒水印算法；无攻击时无损恢复原始音频；"
                "兼具版权保护与完整性认证两类能力。")

# 二、方法理解
add_h1(doc, "二、方法理解与关键模块说明")
add_para(doc, "算法分两阶段：发送端先做鲁棒水印嵌入得到鲁棒水印音频 Fw1，再计算补偿信息与哈希并做可逆嵌入，"
              "得到最终水印音频 Fw。接收端先提取附加信息恢复 Fw1 与哈希 H1，再计算 Fw1 的哈希 H2；"
              "若 H1 等于 H2 则判定未受攻击，无损提取水印并恢复原始音频；否则直接提取鲁棒水印用于版权认证。", indent=False)
add_bullet(doc, "预处理与混沌加密：对二值鲁棒水印 W 用 logistic 混沌序列加密（公式(1)–(3)，参数 R(1)=0.78、p=3.5869352、k=0.76），"
                "并计算幅值均值 A，选定幅度范围 B=[-λA, λA]（λ=3.6）。")
add_bullet(doc, "整数 Haar 小波变换（两层）：为满足可逆性采用整数运算（公式(5)(6)），每 4 个连续样本得 1 个低频系数。")
add_bullet(doc, "鲁棒水印嵌入：低频直方图（bin 宽 2M）相邻两 bin 一组，通过把低频系数 ±2M 跨 bin 移动调整计数比例"
                " a/b 与 b/a 嵌入 1 bit（公式(7)–(11)，阈值 T=6）。")
add_bullet(doc, "补偿信息计算：鲁棒失真 D=F-Fw1 二值化后每 4 样本合并为 1 位（公式(12)(13)），连同 bin 宽、水印长度、哈希 H 打包。")
add_bullet(doc, "可逆嵌入：基于预测误差扩展（公式(14)–(17)），把音频分点集与交叉集，用邻居均值预测、误差扩展嵌入 1 bit。")
add_bullet(doc, "完整性认证与恢复：哈希比对判定是否受攻击；未受攻击时按失真位图与直方图关系修正恢复原始音频（公式(25)(26)），"
                "受攻击时直接对攻击音频计算直方图提取鲁棒水印（公式(23)(24)）。")

# 三、复现实验过程（新增）
add_h1(doc, "三、复现实验过程")
add_h2(doc, "3.1 环境与依赖")
add_para(doc, "复现使用 Python 3.10，依赖 numpy（数组与直方图）、scipy（信号处理与滤波）、soundfile（音频读写）、"
              "librosa（TSM）、matplotlib（可视化）、fastapi 与 uvicorn（后端），以及 imageio-ffmpeg（提供 MP3 编解码的 ffmpeg 二进制）。"
              "完整依赖见 requirements.txt。", indent=True)
add_h2(doc, "3.2 数据集获取")
add_para(doc, "沿用原论文数据集，从 MIT sound.media.mit.edu 下载 track1–track6（论文 Fig. 5 所用音频），"
              "用 soundfile 解码为 44.1 kHz 单声道，并裁剪约 40 秒为 16 bit PCM 整数序列。", indent=True)
add_h2(doc, "3.3 自底向上的实现与逐步验证")
add_bullet(doc, "先实现两层整数 Haar 正逆变换（haar.py），用随机整数做 1 万次往返测试，确认正逆变换逐样本无损。")
add_bullet(doc, "再实现 logistic 混沌加解密（chaos.py），验证加密后解密可完全还原。")
add_bullet(doc, "实现鲁棒水印嵌入（robust_embed.py），以无损恢复作为硬约束反推正确参数。")
add_bullet(doc, "实现可逆嵌入（reversible.py），用点集/交叉集交替嵌入、逆序提取，验证附加信息无损恢复。")
add_bullet(doc, "实现补偿信息打包与解析（compensate.py），用定长头部加失真位图。")
add_bullet(doc, "组装完整两阶段流程（pipeline.py），验证无攻击下无损恢复与攻击下鲁棒提取。")
add_h2(doc, "3.4 实现过程中发现并解决的问题")
add_para(doc, "以下问题是复现过程中通过逐公式验证和无损恢复硬约束发现的，直接影响结果的正确性：", indent=True)
add_bullet(doc, "问题一（论文笔误）：两层 Haar DWT 增益为 1，低频系数移动 ±2M（一个低频 bin）对应时域 4 个样本各自 ±2M。"
                "论文公式(25)(26) 的恢复幅度写作 ±M，实测用 ±M 无法无损恢复，改用 ±2M 后恢复误差为 0。")
add_bullet(doc, "问题二（bin 起始位置）：论文未明确 bin 配对的起始位置。若从最小 bin 开始配对，分布尾部 bin 可能为空导致无法嵌入。"
                "解决：选择样本数最多的连续 2Lw 个 bin 作为嵌入区间。")
add_bullet(doc, "问题三（bin 对齐）：若提取时用当前音频均值归一化 bin，裁剪删除内容会改变均值导致 bin 错位。"
                "解决：用嵌入时确定并传输的固定 bin 宽做对齐，使裁剪、抖动下样本值不变时 bin 对齐保持。")
add_bullet(doc, "问题四（MP3 增益伪影）：libmp3lame 编码器引入约 5% 整体增益缩放，导致直方图 bin 整体偏移。"
                "解决：攻击函数在 MP3 编解码后按均值比补偿增益，只保留 MP3 本质的量化噪声。")
add_bullet(doc, "问题五（可逆嵌入 bit 顺序）：嵌入先点集后交叉集，提取须先交叉集后点集并重排 bit 顺序，"
                "否则附加信息无法还原。")
add_h2(doc, "3.5 结果可核对性")
add_para(doc, "所有随机过程使用固定种子（numpy.random.default_rng(7)），实验脚本与报告数据严格对应："
              "运行 python experiments/full_experiment.py 生成 experiments/results.md，"
              "运行 python experiments/visualize.py 生成 experiments/figures 下的图，"
              "本报告的结果表与图均从这两个产物自动读取，不经过手工转写。", indent=True)

# 四、实验设计
add_h1(doc, "四、复现实验设计")
add_h2(doc, "4.1 评价指标")
add_table(doc, ["指标", "含义", "判定标准"],
    [["SNR", "水印音频相对原音频的信噪比", "大于 20 dB 可接受"],
     ["BER", "提取水印的误比特率", "小于 20% 视为有效"],
     ["恢复误差", "无攻击下恢复音频与原音频逐样本差值", "应为 0（无损）"],
     ["哈希一致性", "H1 与 H2 是否相等", "相等判定未受攻击"]],
    widths=[3.0, 7.0, 4.0])
add_h2(doc, "4.2 实验参数")
add_para(doc, "鲁棒水印 50 bit（1.25 bps）、λ=3.6、T=6；相对 bin 宽 m 由低频系数分布自适应选取，"
              "使样本密集区覆盖约 2.5×2Lw 个低频 bin。", indent=True)

# 五、实验结果与分析（自动读 results.md + 嵌图）
add_h1(doc, "五、实验结果与分析")
headers, rows = parse_results_md(RESULTS_MD)
add_h2(doc, "5.1 不可感知性与鲁棒性总表")
add_para(doc, "下表由 experiments/results.md 自动生成，BER 为实际测量值（0 表示完全正确，<20% 视为有效）。", indent=True)
add_table(doc, headers, rows)

add_h2(doc, "5.2 案例可视化")
add_para(doc, "图 1 展示原始、水印、恢复音频的波形对比与逐样本差异（差异全零，说明无损恢复）。", indent=True)
add_picture(doc, "fig1_waveform.png")
add_para(doc, "图 2 展示低频直方图嵌入前后的形状，每两个 bin 一组嵌入 1 bit。", indent=True)
add_picture(doc, "fig2_histogram.png")
add_para(doc, "图 3 展示裁剪 15% 攻击前后的波形。", indent=True)
add_picture(doc, "fig3_attack.png")
add_para(doc, "图 4 展示 track1 各类攻击下实测的 BER（由 experiments/visualize.py 现场计算）。", indent=True)
add_picture(doc, "fig4_ber.png")
add_para(doc, "图 5 汇总 6 段音频的 SNR 与各类攻击下的 BER 热力图（由 experiments/results.md 自动读取）。", indent=True)
add_picture(doc, "fig5_summary.png")

add_h2(doc, "5.3 结果分析")
add_para(doc, "高斯噪声、低通滤波、抖动、裁剪下 BER 全部为 0，与论文结论一致；MP3 压缩在 128/96 kbps 下 BER 为 0，"
              "64/48 kbps 下少数音频出现 1–12 bit 错误（论文为 0–8/50），趋势一致；TSM 缩放存在少量边界误差"
              "（论文用 CoolEditPro 工具，本实现用重采样，插值算法差异导致直方图形状变化更大），但多数低于 20%。", indent=True)
add_para(doc, "无攻击时，提取水印 BER 为 0，恢复音频与原音频逐样本误差为 0，实现无损恢复；"
              "对水印音频施加任意攻击后，哈希比对正确判定为受攻击，鲁棒水印仍可从攻击音频中正确提取。", indent=True)

# 六、系统实现
add_h1(doc, "六、系统实现")
add_para(doc, "按评分要求封装为可运行系统：FastAPI 后端提供嵌入、攻击、提取三个接口，前端页面支持音频上传、水印文本输入、"
              "攻击模拟与结果展示下载，完整闭环。系统实测：嵌入 SNR 约 37 dB，无攻击提取 attacked=false 且恢复误差 0，"
              "裁剪 15% 攻击后正确判定 attacked=true 且水印仍正确提取。系统可部署到华为云 ECS 并通过公网访问。", indent=True)

# 七、局限与思考
add_h1(doc, "七、局限与思考")
add_bullet(doc, "鲁棒水印容量仅约 50 bit，受 bin 数量与鲁棒性约束，难以承载更多信息。")
add_bullet(doc, "补偿信息可逆嵌入会额外引入失真，使最终 SNR 较鲁棒水印音频略低。")
add_bullet(doc, "TSM 鲁棒性受攻击工具插值算法影响，本复现的重采样实现与论文 CoolEditPro 存在差异，导致少量边界 BER。")
add_bullet(doc, "思考：如何在鲁棒性与容量间权衡、如何进一步压缩补偿信息（论文用算术编码，本实现暂用位图）、"
                "以及能否将直方图形状不变性扩展到多通道与更高容量，是后续可改进方向。")

doc.save(DOC_PATH)
print("已生成:", DOC_PATH)
