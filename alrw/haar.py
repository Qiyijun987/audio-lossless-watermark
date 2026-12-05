# -*- coding: utf-8 -*-
"""整数 Haar 小波变换（论文公式 (5)(6)，两层）。

正变换（单层，公式 5）：
    sl = floor((s1 + s2) / 2)
    sh = s1 - s2
逆变换（单层，公式 6）：
    s1 = sl + floor((sh + 1) / 2)
    s2 = sl - floor(sh / 2)

Python 的 ``//`` 即向下取整（floor），与论文语义一致（对负数同样成立）。
"""
import numpy as np


def haar1_forward(s1, s2):
    """单层 Haar 正变换，返回 (低频 sl, 高频 sh)。"""
    sl = (s1 + s2) // 2
    sh = s1 - s2
    return sl, sh


def haar1_inverse(sl, sh):
    """单层 Haar 逆变换，返回 (s1, s2)。"""
    s1 = sl + (sh + 1) // 2
    s2 = sl - sh // 2
    return s1, s2


def haar2_forward(x4):
    """两层 Haar 正变换：4 个样本 -> (sl, sh, sh1, sh2)。

    sl 为低频系数（用于直方图嵌入），其余为高频系数。
    """
    s1, s2, s3, s4 = x4
    sl1, sh1 = haar1_forward(s1, s2)
    sl2, sh2 = haar1_forward(s3, s4)
    sl, sh = haar1_forward(sl1, sl2)
    return sl, sh, sh1, sh2


def haar2_inverse(sl, sh, sh1, sh2):
    """两层 Haar 逆变换：返回 4 个样本。"""
    sl1, sl2 = haar1_inverse(sl, sh)
    s1, s2 = haar1_inverse(sl1, sh1)
    s3, s4 = haar1_inverse(sl2, sh2)
    return s1, s2, s3, s4


def haar2_forward_signal(x):
    """对整段音频做两层 Haar 正变换。

    参数
    ----
    x : 1-D 整型数组，长度须为 4 的倍数。

    返回
    ----
    lows : 长度 N/4 的低频系数数组（int64）
    highs : 形状 (N/4, 3) 的高频系数数组（int64），列依次为 (sh, sh1, sh2)
    """
    x = np.asarray(x, dtype=np.int64)
    n = x.size
    assert n % 4 == 0, "音频长度须为 4 的倍数"
    x4 = x.reshape(-1, 4)
    m = x4.shape[0]
    lows = np.empty(m, dtype=np.int64)
    highs = np.empty((m, 3), dtype=np.int64)
    for i in range(m):
        sl, sh, sh1, sh2 = haar2_forward(x4[i])
        lows[i] = sl
        highs[i, 0] = sh
        highs[i, 1] = sh1
        highs[i, 2] = sh2
    return lows, highs


def haar2_inverse_signal(lows, highs):
    """两层 Haar 逆变换，恢复整段音频。"""
    lows = np.asarray(lows, dtype=np.int64)
    highs = np.asarray(highs, dtype=np.int64)
    m = lows.size
    out = np.empty(m * 4, dtype=np.int64)
    for i in range(m):
        sl = lows[i]
        sh, sh1, sh2 = highs[i, 0], highs[i, 1], highs[i, 2]
        s1, s2, s3, s4 = haar2_inverse(sl, sh, sh1, sh2)
        out[4 * i: 4 * i + 4] = (s1, s2, s3, s4)
    return out
