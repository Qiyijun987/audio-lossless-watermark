# -*- coding: utf-8 -*-
"""生成《音频无损鲁棒水印》复现实验规划 Word 文档。"""
import os
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

DOC_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "复现实验规划.docx")

# 颜色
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
    set_run_font(p.add_run(text), size=20, bold=True, color=ACCENT, east="微软雅黑", west="Arial")
    p.paragraph_format.space_after = Pt(6)


def add_subtitle(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(p.add_run(text), size=11, bold=False, color=GRAY, east="微软雅黑", west="Arial")
    p.paragraph_format.space_after = Pt(14)


def add_h1(doc, text):
    p = doc.add_paragraph()
    set_run_font(p.add_run(text), size=15, bold=True, color=ACCENT, east="微软雅黑", west="Arial")
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)


def add_h2(doc, text):
    p = doc.add_paragraph()
    set_run_font(p.add_run(text), size=12.5, bold=True, color=DARK, east="微软雅黑", west="Arial")
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)


def add_h3(doc, text):
    p = doc.add_paragraph()
    set_run_font(p.add_run(text), size=11, bold=True, color=DARK, east="微软雅黑", west="Arial")
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)


def add_para(doc, text, size=10.5, bold=False, color=DARK, indent=True):
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.first_line_indent = Pt(size * 2)
    set_run_font(p.add_run(text), size=size, bold=bold, color=color)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.3
    return p


def add_bullet(doc, text, size=10.5):
    p = doc.add_paragraph(style="List Bullet")
    set_run_font(p.add_run(text), size=size, color=DARK)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.25
    return p


def add_code(doc, text, size=9.5):
    p = doc.add_paragraph()
    set_run_font(p.add_run(text), size=size, color=DARK, east="Consolas", west="Consolas")
    p.paragraph_format.left_indent = Cm(0.8)
    p.paragraph_format.space_after = Pt(2)
    return p


def set_cell(cell, text, size=9.5, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER, color=DARK):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    set_run_font(p.add_run(text), size=size, bold=bold, color=color)


def style_header_row(row):
    for cell in row.cells:
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:fill"), "DEEAF7")
        tcPr.append(shd)
        set_cell(cell, cell.text, size=9.5, bold=True, color=DARK)


def add_table(doc, headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0]
    for i, h in enumerate(headers):
        set_cell(hdr.cells[i], h, size=9.5, bold=True)
    style_header_row(t.rows[0])
    for r in rows:
        cells = t.add_row().cells
        for i, v in enumerate(r):
            align = WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.CENTER
            set_cell(cells[i], str(v), size=9.5, align=align)
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


doc = Document()

# 页边距
for sec in doc.sections:
    sec.top_margin = Cm(2.2)
    sec.bottom_margin = Cm(2.2)
    sec.left_margin = Cm(2.4)
    sec.right_margin = Cm(2.4)

# ============ 封面标题 ============
add_title(doc, "音频无损鲁棒水印复现实验规划")
add_subtitle(doc, "Audio-lossless Robust Watermarking against Desynchronization Attacks\n"
                  "Li & Xiang, Signal Processing, Vol. 198, 2022, 108561")

# ============ 文档说明 ============
add_para(doc, "本规划依据论文《Audio-lossless robust watermarking against desynchronization attacks》"
              "（暨南大学 李敬轩、项世军，Signal Processing 198 (2022) 108561，DOI: 10.1016/j.sigpro.2022.108561）制定，"
              "覆盖课程要求的两个部分：项目报告（30 分）与可运行项目（70 分）。"
              "规划给出论文背景与核心问题、方法理解与关键模块、复现实验设计、结果分析思路、局限与思考，"
              "以及可运行系统的技术选型、前端、核心功能、华为云部署与 README 方案。", size=10.5)

# ============ 一、项目概述与评分要求 ============
add_h1(doc, "一、项目概述与评分要求对照")

add_h2(doc, "1.1 复现目标")
add_para(doc, "完整复现论文提出的两阶段音频无损鲁棒水印（ALRW）算法：第一阶段将鲁棒水印嵌入离散小波变换（DWT）"
              "低频分量直方图的形状特征，以抵抗去同步攻击；第二阶段将鲁棒水印嵌入造成的失真表示为补偿信息，"
              "通过可逆方式嵌入，实现无攻击时原始音频的无损恢复。在此基础上，完成鲁棒性验证实验、"
              "封装为可交互系统、部署到华为云并开源到 GitHub。")

add_h2(doc, "1.2 评分要求对照")
add_table(doc,
    ["评分项", "分值", "规划对应章节"],
    [
        ["论文背景与核心问题", "报告内", "第二章"],
        ["方法理解与关键模块说明", "报告内", "第三章"],
        ["复现实验设计与结果分析、局限与思考", "报告内", "第四、七章"],
        ["接入系统前端", "10", "第五章 5.1"],
        ["实现核心保护功能并完成输入输出流程", "45", "第五章 5.2"],
        ["   论文核心方法正确复现", "25", "第五章 5.2.1"],
        ["   实验结果验证", "10", "第五章 5.2.2"],
        ["   案例可视化与结果分析", "10", "第五章 5.2.3"],
        ["部署到华为云平台并实现功能", "10", "第五章 5.3"],
        ["撰写 README 文档", "5", "第五章 5.4"],
    ],
    widths=[6.0, 2.0, 4.0])

# ============ 二、论文背景与核心问题 ============
add_h1(doc, "二、论文背景与核心问题")

add_h2(doc, "2.1 研究背景")
add_para(doc, "数字水印技术用于保护数字多媒体文件的版权与完整性，分为脆弱水印与鲁棒水印两大类。"
              "脆弱水印用于完整性认证；鲁棒水印用于版权保护，要求水印在经历各种攻击后仍能被提取。"
              "可逆水印（ReW）进一步要求接收方在提取水印后能无损恢复原始载体。"
              "在此基础上发展出的鲁棒可逆水印（论文称为载体无损鲁棒水印，cover-lossless robust watermarking），"
              "兼具鲁棒性与可逆性：无攻击时可无损恢复载体，有攻击时仍能提取鲁棒水印。")
add_para(doc, "现有音频无损鲁棒水印（ALRW）大多只能抵抗加性噪声类操作（如 MP3 压缩、低通滤波、高斯噪声），"
              "对去同步攻击（desynchronization attacks，如随机裁剪 random cropping、时域缩放 TSM、抖动 jitter）几乎无能为力。"
              "其根本原因在于：现有方法所用的鲁棒特征与样本位置绑定，而去同步攻击会改变样本位置、破坏同步结构，"
              "导致水印无法被正确提取。")

add_h2(doc, "2.2 核心问题")
add_bullet(doc, "如何设计一种与样本位置无关、对去同步攻击数学上不变（invariant）的鲁棒特征，用于嵌入水印。")
add_bullet(doc, "如何在保证鲁棒性的同时，把鲁棒水印造成的失真压缩为尽可能小的补偿信息，"
                "并以可逆方式嵌入，从而在无攻击时无损恢复原始音频。")
add_bullet(doc, "如何利用附加信息（含哈希值）实现传输过程中的完整性认证（判断音频是否被篡改）。")

add_h2(doc, "2.3 论文核心思想与贡献")
add_para(doc, "论文的关键洞察是：DWT 低频分量直方图的形状（histogram shape）具有三方面不变性——"
              "一是对 TSM 数学上不变，二是随机裁剪前后音频片段的分布相似，三是对时域缩放插值误差及常见处理操作稳健。"
              "因此把水印嵌入直方图形状，即可获得对去同步攻击的鲁棒性。")
add_bullet(doc, "提出首个抗去同步攻击的音频无损鲁棒水印算法，同时抵抗加性噪声类操作与去同步攻击。")
add_bullet(doc, "在无攻击时可无损恢复原始音频（传统鲁棒水印无法做到）。")
add_bullet(doc, "兼具版权保护（鲁棒性）与完整性认证（可逆性 + 哈希）两类安全应用能力。")

# ============ 三、方法理解与关键模块 ============
add_h1(doc, "三、方法理解与关键模块说明")

add_h2(doc, "3.1 整体框架（两阶段）")
add_para(doc, "算法在发送端分两步：先做鲁棒水印嵌入得到鲁棒水印音频 Fw1，再计算补偿信息与哈希值并做可逆嵌入，"
              "得到最终水印音频 Fw。接收端先提取附加信息恢复 Fw1 与哈希 H1，再计算 Fw1 的哈希 H2；"
              "若 H1 = H2 则判定未被攻击，可无损提取水印并恢复原始音频；否则直接提取鲁棒水印用于版权认证。", indent=True)

add_h3(doc, "模块一：预处理与混沌加密")
add_para(doc, "对二值鲁棒水印 W（如序列号、编号）用 logistic 混沌序列加密，增强安全性。"
              "logistic 映射 R(i) = p·R(i−1)·(1−R(i−1))，论文参数 R(1)=0.78、p=3.5869352；"
              "再由 R(i) 与阈值 k=0.76 比较得到密钥序列 EN，密文 Ŵ(i) = W(i) ⊕ EN(i)。"
              "随后计算原音频幅值均值 A = (1/N)Σ|f(i)|，选定幅度范围 B = [−λA, λA]（λ=3.6），"
              "仅对落在 B 内的样本统计时域直方图 HS（分箱数 L ≥ 2·Lw）。")

add_h3(doc, "模块二：Haar 整数小波变换（两层 DWT）")
add_para(doc, "为满足可逆性，采用整数 Haar DWT 避免浮点误差。对相邻样本 (s1, s2)：")
add_code(doc, "sl = floor((s1 + s2) / 2)，sh = s1 − s2     （正变换）")
add_code(doc, "s1 = sl + floor((sh + 1) / 2)，s2 = sl − floor(sh / 2)   （逆变换）")
add_para(doc, "每 4 个连续样本做两层 Haar DWT，得到低频分量；对低频分量统计直方图 HS1。"
              "由于直方图形状对去同步攻击不变，水印嵌入在低频直方图上进行。")

add_h3(doc, "模块三：鲁棒水印嵌入（直方图形状）")
add_para(doc, "将 HS1 中相邻两个非重叠 bin 分为一组（bin1 计数 a、bin2 计数 b），"
              "在保持 a+b 不变的前提下通过移动样本修改 a、b 的比例关系来嵌入 1 bit。嵌入规则为：")
add_code(doc, "若 Ŵ(i)=1：使 a/b ≥ T；否则使 b/a ≥ T   （T 为鲁棒阈值，论文取 T=6）")
add_para(doc, "当比例不满足时，从其中一个 bin 选取 I1 = (T·b − a)/(1+T)（或 I2 = (T·a − b)/(1+T)）个样本，"
              "将其值 ±2M（低频域 bin 宽，时域为 M）使其落入另一 bin，从而调整计数比例。"
              "重复直至所有鲁棒水印位嵌入完成，再做逆 DWT 得到鲁棒水印音频 Fw1。")

add_h3(doc, "模块四：补偿信息计算与压缩")
add_para(doc, "补偿信息（附加信息）包括：bin 宽度 M、鲁棒水印长度 Lw、幅度范围 B、常数 λ、鲁棒失真 D，以及 Fw1 的哈希值 H。")
add_para(doc, "鲁棒失真 D1(i) = F(i) − Fw1(i)；二值化为 D2（非零记为 1）；"
              "由于采用两层 DWT，每 4 个连续样本的失真可用 1 个 1 表示，将连续 4 个 1 压缩为 1 个 1 得到更小的 D。"
              "整体附加信息经算术编码压缩后，用另一条混沌序列 EN1 置乱加密。")

add_h3(doc, "模块五：可逆嵌入（预测误差扩展 ReW）")
add_para(doc, "基于 Sachnev 等的排序与预测可逆水印算法，将加密附加信息可逆嵌入 Fw1："
              "把音频序列划分为点集（dot set）与交叉集（cross set）；用交叉集邻居 (v_{i−1}, v_i) 的均值作为预测值 x_i；"
              "计算预测误差 e_i = u_i − x_i；按阈值 [T_n, T_p] 区间内做误差扩展 E_i = 2e_i + m 嵌入 1 bit，"
              "区间外整体平移；再由 u'_i = E_i + x_i 得到含水印样本。先嵌入点集、再以已标记点集为上下文嵌入交叉集。")

add_h3(doc, "模块六：附加信息提取与完整性认证")
add_para(doc, "接收端按同一 ReW 规则先提取交叉集、再提取点集，恢复出加密附加信息，解密解压得到 H1 与补偿信息，"
              "并恢复鲁棒水印音频 Fw1；计算 Fw1 的哈希 H2。H1 = H2 表示未被攻击，进入无损恢复流程；否则判定被攻击，直接提取鲁棒水印。")

add_h3(doc, "模块七：无攻击下的水印提取与音频无损恢复")
add_para(doc, "由补偿信息得到 M、Lw、B、λ、D，对 Fw1 重建时域直方图与低频直方图 HS1'，"
              "按提取规则 Ŵ(i)=1（若 a'/b' ≥ 1）否则为 0 提取密文，再用 EN 解密得到 W。"
              "恢复时根据每组两个 bin 的计数大小与鲁棒失真 D 的标记，对样本做 ±M 修正（公式(25)(26)），即可无损恢复原始音频 F。")

add_h3(doc, "模块八：有攻击下的鲁棒水印提取")
add_para(doc, "受攻击后原始音频无法无损恢复，但对受攻击音频 F̂w 计算直方图、按两 bin 一组的提取规则（公式(23)(24)）"
              "仍可提取并解密鲁棒水印，用于版权认证。这是算法鲁棒性的直接体现。")

# ============ 四、复现实验设计 ============
add_h1(doc, "四、复现实验设计")

add_h2(doc, "4.1 技术选型")
add_table(doc,
    ["模块", "选型", "说明"],
    [
        ["核心算法", "Python 3.10+", "numpy 数组与直方图、scipy 信号处理、soundfile/librosa 读写"],
        ["后端", "FastAPI + Uvicorn", "REST 接口、自动 API 文档、便于云部署"],
        ["前端", "原生 HTML/CSS/JS", "轻量、无构建、易部署，fetch 调用后端接口"],
        ["波形/直方图可视化", "matplotlib + 前端 canvas", "服务端生成图、前端展示波形与直方图"],
        ["MP3 编解码", "ffmpeg / lame", "构造 MP3 压缩攻击与读取"],
        ["TSM / 重采样", "librosa / scipy", "相位声码器、重采样实现两类 TSM 与 TIPS"],
        ["容器化", "Docker", "统一环境，便于华为云部署"],
        ["云平台", "华为云 ECS + Docker（已确定）", "2 核 4G 规格，公网 IP + 安全组开放端口"],
        ["版本管理", "Git + GitHub", "源码开源与交付"],
    ],
    widths=[3.2, 3.6, 5.2])

add_h2(doc, "4.2 系统总体架构")
add_para(doc, "采用前后端分离架构：浏览器前端提交音频与参数，后端执行嵌入、攻击模拟、提取与恢复，"
              "返回处理结果与可视化图像。整体流程为：", indent=True)
add_bullet(doc, "输入：上传原始音频（WAV，44.1kHz 单声道），输入水印文本与参数（λ、T、M、密钥）。")
add_bullet(doc, "嵌入：鲁棒水印嵌入 → 补偿信息可逆嵌入 → 输出含水印音频 Fw。")
add_bullet(doc, "攻击：可选施加高斯噪声、低通滤波、MP3 压缩、TSM、TIPS、抖动、裁剪。")
add_bullet(doc, "提取：附加信息提取 → 完整性认证 → 无损恢复（无攻击）或鲁棒水印提取（有攻击）。")
add_bullet(doc, "输出：水印提取结果、BER、SNR、恢复误差、波形与直方图对比图。")

add_h2(doc, "4.3 数据集（沿用原论文数据集）")
add_para(doc, "按论文原文沿用以下公开数据集，并裁剪为约 40 秒、44.1kHz、单声道片段：")
add_table(doc,
    ["数据源", "用途（论文）", "获取方式"],
    [
        ["MIT sound.media.mit.edu", "不可感知性实验 track1–track6（6 段）", "网页直接下载（若失效则用等价公开音频替代）"],
        ["FreeMusicArchive (freemusicarchive.org)", "120 段音频的 SNR 均值实验", "网站/API 下载，覆盖古典、民谣、爵士、流行、摇滚、语音"],
        ["EBU SQAM (tech.ebu.ch/sqamcd)", "ALRW 对比实验 track65/66/69", "EBU 标准测试音频下载（可能需注册）"],
    ],
    widths=[4.6, 5.0, 3.6])
add_para(doc, "关键实验参数（与论文一致）：鲁棒水印 50 bit（1.25 bps），对比实验 40 bit（1 bps）；"
              "λ = 3.6；T = 6；混沌参数 R(1)=0.78、p=3.5869352、k=0.76。")

add_h2(doc, "4.4 评价指标")
add_table(doc,
    ["指标", "含义", "判定标准（论文）"],
    [
        ["SNR", "水印音频相对原音频的信噪比，衡量不可感知性", "> 20 dB 可接受，论文实测约 35–43 dB"],
        ["PEAQ / ODG", "感知质量客观评价，ODG 越接近 0 越好", "ODG 在 −0.95 至 −3.89 区间"],
        ["BER", "提取水印的误比特率，衡量鲁棒性", "< 20% 认为可有效保护版权"],
        ["恢复误差", "无攻击下恢复音频与原音频的逐样本差值", "应严格为 0（无损恢复）"],
        ["哈希一致性", "H1 与 H2 是否相等", "相等判定未受攻击"],
    ],
    widths=[2.6, 6.0, 4.0])

add_h2(doc, "4.5 复现验证实验矩阵")
add_para(doc, "对照论文 Table 1–18 设计以下实验，作为实验结果验证与分析的依据：")
add_table(doc,
    ["实验组", "内容", "对应论文"],
    [
        ["不可感知性", "6 段音频嵌入 50 bit，记录 SNR 与无攻击 BER（应全为 0）", "Table 1"],
        ["PEAQ 客观评价", "用 EAQUAL（或等价工具）测 ODG", "Table 2–3"],
        ["加性噪声鲁棒性", "高斯噪声 45/40/35 dB、低通滤波 8/7/6 kHz", "Table 5"],
        ["StirMark 攻击", "addbrumm、amplify、addnoise、compressor 等", "Table 6"],
        ["MP3 压缩", "128 至 48 kbps 逐步降低码率", "Table 7、Table 15"],
        ["TSM 攻击", "pitch-invariant 与 resample，缩放 −20% 至 +20%", "Table 8–9、13–14"],
        ["TIPS 攻击", "缩放因子 80% 至 120%", "Table 10"],
        ["抖动与裁剪", "jitter 1/10–1/500、crop 5%/10%/15%", "Table 11、16"],
        ["对比实验", "与 Xiang[21][22] 等直方图方法对比 BER", "Table 12–17"],
        ["ALRW 对比", "与 Xiang[41]、Liang[43]、Nishimura[55] 对比", "Table 18"],
    ],
    widths=[3.4, 6.4, 2.8])

add_h2(doc, "4.6 结果分析、局限与思考")
add_bullet(doc, "结果分析：SNR 随附加信息嵌入下降约 0.43 dB；TSM/TIPS 类攻击 BER 期望为 0；"
                "MP3 低码率下 BER 上升；裁剪/抖动因直方图形状不变而保持低 BER。")
add_bullet(doc, "局限：鲁棒水印容量仅约 50 bit（受 bin 数量与鲁棒性约束）；补偿信息可逆嵌入会额外降低 SNR 约 0.4 dB；"
                "对 MP3 等强压缩的鲁棒性弱于部分专用方法。")
add_bullet(doc, "思考：如何在鲁棒性与容量之间权衡、如何进一步降低补偿信息量、是否可将直方图形状不变性扩展到多通道与更高容量。")

# ============ 五、可运行系统实现规划 ============
add_h1(doc, "五、可运行系统实现规划（70 分）")

add_h2(doc, "5.1 接入系统前端（10 分）")
add_para(doc, "提供单页 Web 界面，包含：音频上传与参数设置区、处理进度区、结果展示区（波形、直方图、SNR/BER/恢复误差指标）、"
              "下载区（水印音频、恢复音频、结果图）。前端通过 fetch 调用后端 REST 接口，支持上传、嵌入、攻击、提取、下载的完整交互闭环。")

add_h2(doc, "5.2 核心功能与输入输出流程（45 分）")
add_h3(doc, "5.2.1 论文核心方法正确复现（25 分）")
add_para(doc, "按论文公式逐一实现以下核心模块，并以单元测试验证正确性：")
add_table(doc,
    ["模块", "复现要点", "验证方式"],
    [
        ["混沌加密", "logistic 映射 + 阈值 + XOR（公式(1)–(3)）", "加解密往返一致"],
        ["Haar 整数 DWT", "正/逆变换（公式(5)(6)），两层", "逆变换后逐样本恢复原值"],
        ["鲁棒嵌入", "两 bin 一组比例调整（公式(7)–(11)），a+b 不变", "直方图计数关系满足阈值"],
        ["补偿信息", "失真计算、二值化、4 合 1 压缩（公式(12)(13)）", "D 可还原为 D1 非零位置"],
        ["可逆嵌入/提取", "点集/交叉集预测误差扩展（公式(14)–(22)）", "嵌入后无损提取还原"],
        ["认证与恢复", "哈希比对、±M 修正（公式(23)–(26)）", "无攻击时恢复误差为 0"],
    ],
    widths=[3.0, 6.0, 3.6])

add_h3(doc, "5.2.2 实验结果验证（10 分）")
add_para(doc, "自动运行 4.5 节的实验矩阵，输出与论文可对比的指标表（SNR、BER、ODG），"
              "重点复现 Table 1（SNR 与无攻击 BER）、Table 7（MP3）、Table 8–11（TSM/TIPS/抖动/裁剪）。"
              "验证无攻击时 BER = 0 且恢复误差 = 0，攻击时 BER 低于 20%。")

add_h3(doc, "5.2.3 案例可视化与结果分析（10 分）")
add_para(doc, "对典型案例输出：原始/水印/恢复波形对比、低频直方图形状对比、攻击前后波形对比、"
              "各类攻击下的 BER 柱状图与曲线图，并配文字分析（与论文结论一致处说明、偏差处解释原因）。")

add_h2(doc, "5.3 部署到华为云（10 分）")
add_para(doc, "使用华为云 ECS（预算 500 元，建议 2 核 4G 按需或包月小规格），流程：")
add_bullet(doc, "安全组开放 80/8000 等端口，绑定公网 IP。")
add_bullet(doc, "Docker 构建镜像（后端 + 静态前端），云主机拉取并运行容器。")
add_bullet(doc, "配置 Nginx 反代与静态资源，通过公网访问完成上传、嵌入、攻击、提取全流程。")
add_bullet(doc, "给出可访问的公网地址与部署截图作为验收材料。")

add_h2(doc, "5.4 README 文档（5 分）")
add_para(doc, "GitHub 仓库根目录提供 README：项目简介、算法原理图、环境依赖、安装与运行步骤、"
              "API 说明、实验复现命令、华为云部署说明、结果示例图、目录结构与许可。")

# ============ 六、里程碑 ============
add_h1(doc, "六、项目里程碑与进度计划")
add_table(doc,
    ["阶段", "内容", "产出"],
    [
        ["M1 算法原型", "实现 DWT、鲁棒嵌入、可逆嵌入、提取恢复", "核心算法代码 + 单元测试"],
        ["M2 实验验证", "攻击模拟 + 指标计算，复现论文表格", "实验脚本 + 指标表"],
        ["M3 系统集成", "FastAPI 后端 + Web 前端闭环", "可运行系统"],
        ["M4 可视化与报告", "案例图 + 结果分析 + 项目报告", "图表 + Word 报告"],
        ["M5 部署与交付", "华为云部署 + GitHub + README", "公网地址 + 仓库"],
    ],
    widths=[2.6, 6.0, 4.0])

# ============ 七、风险 ============
add_h1(doc, "七、风险分析与备选方案")
add_table(doc,
    ["风险", "影响", "备选/缓解"],
    [
        ["PEAQ 工具（EAQUAL）为 Windows 老软件，难自动化", "ODG 指标难复现", "用 SNR 为主指标，ODG 可选测或引用说明"],
        ["StirMark for Audio 工具链老旧", "部分攻击难复现", "重点复现 TSM/裁剪/抖动/MP3/噪声，StirMark 选做"],
        ["TSM 插值算法与论文工具（CoolEditPro）不一致", "BER 与论文有偏差", "统一用 librosa 相位声码器并记录参数，保证可复现"],
        ["华为云 500 元预算与网络备案", "部署成本/合规", "选小规格按需，无备案需求使用 IP:端口访问"],
    ],
    widths=[5.2, 3.4, 4.0])

# ============ 八、交付物 ============
add_h1(doc, "八、交付物清单")
add_bullet(doc, "项目报告（Word/PDF）：背景与核心问题、方法理解与关键模块、实验设计与结果分析、局限与思考。")
add_bullet(doc, "可运行系统源码（GitHub 仓库）：核心算法、后端、前端、实验脚本、测试。")
add_bullet(doc, "华为云部署地址与截图。")
add_bullet(doc, "README 文档。")

doc.save(DOC_PATH)
print("已生成:", DOC_PATH)
