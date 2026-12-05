# -*- coding: utf-8 -*-
"""完整 ALRW 流程在真实音频上的端到端验证。"""
import numpy as np
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from alrw.audio_io import load_audio, snr
from alrw.haar import haar2_forward_signal
from alrw.chaos import encrypt_bits, decrypt_bits
from alrw.reversible import embed_additional_bits, extract_additional_bits
from alrw.pipeline import embed_full, extract_full


def auto_m(lows, F, Lw, factor=2.5):
    A = float(np.mean(np.abs(F)))
    lo, hi = np.percentile(lows, [0.5, 99.5])
    return (hi - lo) / (factor * 2 * Lw * 2 * A)


def main():
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "datasets", "mit", "track1.mp3")
    F, sr = load_audio(path, mono=True, duration=40.0)

    rng = np.random.default_rng(7)
    w = rng.integers(0, 2, size=50).astype(np.uint8)
    w_hat, EN = encrypt_bits(w)

    n4 = F.size - (F.size % 4)
    lows0, _ = haar2_forward_signal(F[:n4])
    m = auto_m(lows0, F, 50)

    # 探测可逆容量（预测误差 |e| <= Tp 的位置数）
    for Tp in [3, 5, 10, 20]:
        x = F.copy()
        from alrw.reversible import _set_indexes
        dot, cross = _set_indexes(F.size)
        cnt = 0
        for idxs in (dot, cross):
            for idx in idxs:
                pred = (x[idx - 1] + x[idx + 1]) // 2
                e = x[idx] - pred
                if -Tp <= e <= Tp:
                    cnt += 1
        print(f"Tp={Tp:2d} 可扩展位置数={cnt}")

    # 完整嵌入（先用 Tp=10 保证容量）
    Tp, Tn = 10, -10
    Fw, params = embed_full(F, w_hat, m=m, T=6, lam=3.6, Tp=Tp, Tn=Tn)
    print("补偿信息 bit 数:", params["comp_len"])
    print("最终水印音频 SNR = %.2f dB" % snr(F, Fw))

    # 完整提取（无攻击）
    Fr, w_hat2, attacked = extract_full(Fw, params)
    w2 = decrypt_bits(w_hat2, EN)
    print("attacked =", attacked)
    print("恢复误差样本数:", np.count_nonzero(Fr != F))
    print("水印提取 BER =", float(np.mean(w != w2)))


if __name__ == "__main__":
    main()
