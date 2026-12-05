# -*- coding: utf-8 -*-
"""在真实音频（MIT track1）上验证鲁棒水印嵌入/提取/恢复。"""
import numpy as np
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from alrw.audio_io import load_audio, snr
from alrw.robust_embed import embed_robust_watermark, extract_robust_watermark, recover_cover_from_D
from alrw.compensate import compute_distortion_bitmap
from alrw.haar import haar2_forward_signal
from alrw.chaos import encrypt_bits, decrypt_bits


def auto_m(lows, F, Lw, factor=2.5):
    """按低频系数分布自适应选择相对 bin 宽 m。"""
    A = float(np.mean(np.abs(F)))
    lo, hi = np.percentile(lows, [0.5, 99.5])
    return (hi - lo) / (factor * 2 * Lw * 2 * A)


def main():
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "datasets", "mit", "track1.mp3")
    F, sr = load_audio(path, mono=True, duration=40.0)
    print("音频:", F.shape, "采样率", sr, "均值幅度 A =", round(float(np.mean(np.abs(F))), 1))

    rng = np.random.default_rng(7)
    w = rng.integers(0, 2, size=50).astype(np.uint8)
    w_hat, EN = encrypt_bits(w)

    # 自适应选择 m
    n4 = F.size - (F.size % 4)
    lows0, _ = haar2_forward_signal(F[:n4])
    m = auto_m(lows0, F, 50)
    print("选择 m =", m)

    T = 6
    Fw1, info = embed_robust_watermark(F, w_hat, m=m, T=T)

    # 失真分布
    D1 = F - Fw1
    print("被修改样本数:", np.count_nonzero(D1), "失真唯一值:", np.unique(D1[D1 != 0])[:6])

    # 鲁棒水印音频 SNR
    print("鲁棒水印音频 SNR = %.2f dB" % snr(F, Fw1))

    # 提取
    w_hat2 = extract_robust_watermark(Fw1, info)
    w2 = decrypt_bits(w_hat2, EN)
    print("无攻击提取 BER =", float(np.mean(w != w2)))

    # 恢复
    D = compute_distortion_bitmap(F, Fw1)
    Fr = recover_cover_from_D(Fw1, D, info["bin_w"], info["bin_start"], 50)
    print("恢复误差样本数（bin_w）:", np.count_nonzero(Fr != F))


if __name__ == "__main__":
    main()
