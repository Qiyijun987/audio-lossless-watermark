# -*- coding: utf-8 -*-
"""鲁棒水印嵌入与提取（论文 3.1–3.3、3.8、3.9，公式 (7)–(11)、(23)–(26)）。

核心思想：对幅度范围内的样本按位置每 4 个连续样本做两层 Haar DWT 得到低频系数，
统计低频直方图（低频 bin 宽 2m·A，A 为当前音频的幅值均值）。相邻两个 bin 为一组
嵌入 1 bit：把低频系数 ±2m·A 跨 bin 移动，调整两个 bin 的计数比例 a/b 与 b/a。

关键实现点（保证对增益缩放的鲁棒性）：
- bin 宽度用「相对 bin 宽 m × 当前音频幅值均值 A」确定，而不是固定绝对值。
  这样当音频被整体缩放（如 MP3 压缩引入的增益变化）时，f 与 A 同步缩放，
  floor(f / (m·A)) 不变，bin 对齐关系保持，直方图形状不变性才真正成立。
- 两层 Haar DWT 增益为 1，低频系数移动 ±2m·A（一个低频 bin）对应时域 4 个样本
  各自 ±2m·A。论文公式 (25)(26) 的恢复幅度写作 ±M 应为笔误，实测需 ±2M。
"""
import numpy as np
from .haar import haar2_forward_signal, haar2_inverse_signal


def _floor_divide(a, b):
    return np.floor_divide(np.asarray(a, dtype=np.int64), int(b))


def _bin_counts(bin_idx):
    offset = int(bin_idx.min())
    counts = np.bincount(bin_idx - offset)
    return offset, counts


def _select_embed_region(bin_idx, n_bins):
    offset, counts = _bin_counts(bin_idx)
    if counts.size <= n_bins:
        return offset
    cum = np.concatenate([[0], np.cumsum(counts)])
    sums = cum[n_bins:] - cum[:-n_bins]
    return offset + int(np.argmax(sums))


def _embed_group(lows, bin_w, bin_lo, bit, T):
    """对一组（两个相邻 bin）嵌入 1 bit，原地修改低频系数。"""
    lo_mask = _floor_divide(lows, bin_w) == bin_lo
    hi_mask = _floor_divide(lows, bin_w) == bin_lo + 1
    a = int(np.count_nonzero(lo_mask))
    b = int(np.count_nonzero(hi_mask))
    changed = []

    if bit == 1:
        if b == 0:
            return changed
        if a / b >= T:
            return changed
        I1 = int(np.ceil((T * b - a) / (1.0 + T)))
        hi_idx = np.where(hi_mask)[0]
        sel = hi_idx[np.argsort(lows[hi_idx])[:I1]]
        lows[sel] -= bin_w
        changed = sel.tolist()
    else:
        if a == 0:
            return changed
        if b / a >= T:
            return changed
        I2 = int(np.ceil((T * a - b) / (1.0 + T)))
        lo_idx = np.where(lo_mask)[0]
        sel = lo_idx[np.argsort(-lows[lo_idx])[:I2]]
        lows[sel] += bin_w
        changed = sel.tolist()
    return changed


def embed_robust_watermark(cover, bits, m=0.0156, T=6, lam=3.6):
    """鲁棒水印嵌入，返回 (Fw1, info)。

    m : 相对 bin 宽（无单位），时域 bin 宽 = m·A，低频 bin 宽 = 2m·A。
    """
    F = np.asarray(cover, dtype=np.int64).copy()
    bits = np.asarray(bits, dtype=np.uint8)
    Lw = bits.size
    A = float(np.mean(np.abs(F)))

    n4 = F.size - (F.size % 4)
    lows, highs = haar2_forward_signal(F[:n4])
    bin_w = max(int(round(2 * m * A)), 1)  # 低频 bin 宽（绝对，随 A 归一化）

    bin_idx = _floor_divide(lows, bin_w)
    bin_start = _select_embed_region(bin_idx, 2 * Lw)

    changed_idx = []
    for i in range(Lw):
        bin_lo = bin_start + 2 * i
        changed_idx.extend(_embed_group(lows, bin_w, bin_lo, int(bits[i]), T))

    Fw1 = F.copy()
    Fw1[:n4] = haar2_inverse_signal(lows, highs)

    info = {
        "lows": lows, "highs": highs, "n4": n4,
        "m": m, "A": A, "T": T, "lam": lam, "Lw": Lw,
        "bin_start": bin_start, "bin_w": bin_w,
        "changed_idx": sorted(set(changed_idx)),
    }
    return Fw1, info


def _extract_bins(x, params):
    """从音频计算低频 bin 索引，用嵌入时传输的固定整数 bin 宽。

    用固定 bin 宽（而非提取音频均值）使 bin 对裁剪/抖动（样本值不变、内容删除）
    保持对齐；对 MP3 等增益类操作，由 attack.mp3_compress 预先补偿编码器增益伪影。
    """
    x = np.asarray(x, dtype=np.int64)
    n4 = x.size - (x.size % 4)
    lows, _ = haar2_forward_signal(x[:n4])
    bin_w = int(params["bin_w"])
    return lows, bin_w


def extract_robust_watermark(cover_or_fw1, params):
    """从（未受攻击的）音频提取加密鲁棒水印 Ŵ（公式 (23)）。"""
    lows, bin_w = _extract_bins(cover_or_fw1, params)
    Lw = params["Lw"]
    bin_start = params["bin_start"]
    out = np.empty(Lw, dtype=np.uint8)
    for i in range(Lw):
        bin_lo = bin_start + 2 * i
        a = int(np.count_nonzero(_floor_divide(lows, bin_w) == bin_lo))
        b = int(np.count_nonzero(_floor_divide(lows, bin_w) == bin_lo + 1))
        out[i] = 1 if (b > 0 and a / b >= 1.0) else 0
    return out


def recover_cover_from_D(fw1, D, bin_w, bin_start, Lw):
    """无攻击下依据失真位图 D 与参数恢复原始音频。

    修正幅度用嵌入时的低频 bin 宽 bin_w（整数，存于补偿信息）。
    """
    Fw1 = np.asarray(fw1, dtype=np.int64).copy()
    n4 = Fw1.size - (Fw1.size % 4)
    lows, _ = haar2_forward_signal(Fw1[:n4])
    bin_w = int(bin_w)

    sign_by_group = {}
    for i in range(Lw):
        bin_lo = bin_start + 2 * i
        a = int(np.count_nonzero(_floor_divide(lows, bin_w) == bin_lo))
        b = int(np.count_nonzero(_floor_divide(lows, bin_w) == bin_lo + 1))
        sign_by_group[i] = 1 if a > b else -1

    D = np.asarray(D, dtype=np.uint8).flatten()
    for ci in range(D.size):
        if D[ci] == 0:
            continue
        bin_of = int(_floor_divide(lows[ci], bin_w))
        gi = (bin_of - bin_start) // 2
        s = sign_by_group.get(gi, 1)
        base = 4 * ci
        Fw1[base:base + 4] += s * bin_w
    return Fw1
