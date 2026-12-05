# -*- coding: utf-8 -*-
"""可逆嵌入/提取（论文 3.5、3.6，公式 (14)–(22)）。

基于 Sachnev 等的排序与预测可逆水印：把音频划分为点集（偶数位置）与交叉集
（奇数位置），用相邻两个交叉集样本的均值预测点集样本，对预测误差做扩展嵌入 1 bit；
点集完成后，再用标记后的点集为上下文嵌入交叉集。提取时逆序进行（先交叉集后点集），
并把两段 bit 重排回嵌入顺序，实现无损恢复。

嵌入 bit 顺序：点集（前 P 个） + 交叉集（后 Q 个）。
提取 bit 顺序：先交叉集（Q 个）再点集（P 个），因此需重排为 点集 + 交叉集。
"""
import numpy as np


def _set_indexes(n):
    """返回 (dot_idxs, cross_idxs)。点集=偶数位置(跳过首)、交叉集=奇数位置(跳过末)。"""
    m = n // 2
    dot_idxs = [2 * i for i in range(1, m)]         # 2,4,...,2m-2
    cross_idxs = [2 * i + 1 for i in range(0, m - 1)]  # 1,3,...,2m-3
    return dot_idxs, cross_idxs


def _embed_error(e, m, Tp, Tn):
    if Tn <= e <= Tp:
        return 2 * e + m
    elif e > Tp:
        return e + Tp + 1
    else:
        return e + Tn


def _extract_error(E, Tp, Tn):
    if 2 * Tn <= E <= 2 * Tp + 1:
        return E % 2, E // 2
    elif E > 2 * Tp + 1:
        return None, E - Tp - 1
    else:
        return None, E - Tn


def embed_additional_bits(audio, bits, Tp=3, Tn=-3, overflow=32767):
    """把 bits 可逆嵌入音频，返回标记音频。

    每个可扩展位置嵌入 1 bit（bits 不足则补 0），不可扩展位置平移。
    返回的标记音频可直接用于提取；提取时返回的 bit 总数为可扩展位置总数，
    调用者应截取前 len(bits) 个。
    """
    x = np.asarray(audio, dtype=np.int64).copy()
    dot_idxs, cross_idxs = _set_indexes(x.size)
    bit_pos = 0

    for idxs in (dot_idxs, cross_idxs):
        for idx in idxs:
            pred = (x[idx - 1] + x[idx + 1]) // 2
            e = x[idx] - pred
            if Tn <= e <= Tp:
                m = int(bits[bit_pos]) if bit_pos < len(bits) else 0
                E = _embed_error(e, m, Tp, Tn)
                bit_pos += 1
            else:
                E = _embed_error(e, 0, Tp, Tn)
            new_val = E + pred
            if abs(new_val) > overflow:
                continue  # 溢出位置跳过（不处理，此处不嵌入 bit）
            x[idx] = new_val
    return x


def extract_additional_bits(marked_audio, Tp=3, Tn=-3):
    """提取全部嵌入 bit 并无损恢复音频，返回 (bits, recovered_audio)。

    返回的 bits 顺序为：点集 bit（前） + 交叉集 bit（后），与嵌入顺序一致。
    """
    x = np.asarray(marked_audio, dtype=np.int64).copy()
    dot_idxs, cross_idxs = _set_indexes(x.size)

    cross_bits = []
    for idx in cross_idxs:  # 先提取交叉集（用标记点集为上下文）
        pred = (x[idx - 1] + x[idx + 1]) // 2
        E = x[idx] - pred
        m, e = _extract_error(E, Tp, Tn)
        x[idx] = e + pred
        if m is not None:
            cross_bits.append(int(m))

    dot_bits = []
    for idx in dot_idxs:  # 再提取点集（用已恢复交叉集为上下文）
        pred = (x[idx - 1] + x[idx + 1]) // 2
        E = x[idx] - pred
        m, e = _extract_error(E, Tp, Tn)
        x[idx] = e + pred
        if m is not None:
            dot_bits.append(int(m))

    bits = np.array(dot_bits + cross_bits, dtype=np.uint8)  # 重排回嵌入顺序
    return bits, x
