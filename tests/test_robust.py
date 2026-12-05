# -*- coding: utf-8 -*-
"""鲁棒水印嵌入/提取/恢复端到端验证。"""
import numpy as np
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from alrw.robust_embed import embed_robust_watermark, extract_robust_watermark, recover_cover_from_D
from alrw.compensate import compute_distortion_bitmap
from alrw.chaos import encrypt_bits, decrypt_bits


def run():
    rng = np.random.default_rng(42)
    # 模拟 16bit 音频：随机整数
    n = 100000
    F = rng.integers(-30000, 30000, size=n).astype(np.int64)

    # 水印：50 bit 随机
    w = rng.integers(0, 2, size=50).astype(np.uint8)
    w_hat, EN = encrypt_bits(w)

    m = 0.0067  # 相对 bin 宽（随机数据 A≈15000，对应绝对 bin 宽约 100）
    T = 6
    Fw1, info = embed_robust_watermark(F, w_hat, m=m, T=T)

    # 1. 失真分布
    D1 = F - Fw1
    nz = D1[D1 != 0]
    print("被修改样本数:", np.count_nonzero(D1))
    print("失真值唯一值:", np.unique(nz)[:20], "...")
    print("失真绝对值众数:", np.bincount(np.abs(nz)).argmax() if nz.size else None)

    # 2. 提取
    w_hat2 = extract_robust_watermark(Fw1, info)
    w2 = decrypt_bits(w_hat2, EN)
    ber = np.mean(w != w2)
    print("无攻击提取 BER =", ber)

    # 3. 恢复（用失真位图 D，幅度 bin_w）
    D = compute_distortion_bitmap(F, Fw1)
    Fr = recover_cover_from_D(Fw1, D, info["bin_w"], info["bin_start"], 50)
    recover_err = np.count_nonzero(Fr != F)
    print("恢复误差样本数（bin_w）:", recover_err)


if __name__ == "__main__":
    run()
