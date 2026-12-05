# -*- coding: utf-8 -*-
"""鲁棒性验证实验：对水印音频施加各类攻击，计算提取水印的 BER（论文 Table 5–11）。"""
import numpy as np
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from alrw.audio_io import load_audio
from alrw.haar import haar2_forward_signal
from alrw.robust_embed import embed_robust_watermark, extract_robust_watermark
from alrw.chaos import encrypt_bits
from alrw import attack


def auto_m(lows, F, Lw, factor=2.5):
    A = float(np.mean(np.abs(F)))
    lo, hi = np.percentile(lows, [0.5, 99.5])
    return (hi - lo) / (factor * 2 * Lw * 2 * A)


def run_track(path, rng=None):
    rng = rng or np.random.default_rng(7)
    F, sr = load_audio(path, mono=True, duration=40.0)
    w = rng.integers(0, 2, size=50).astype(np.uint8)
    w_hat, EN = encrypt_bits(w)

    n4 = F.size - (F.size % 4)
    lows0, _ = haar2_forward_signal(F[:n4])
    m = auto_m(lows0, F, 50)
    Fw1, info = embed_robust_watermark(F, w_hat, m=m, T=6, lam=3.6)

    def ber_of(attacked):
        w_hat2 = extract_robust_watermark(attacked, info)
        return float(np.mean(w_hat != w_hat2))

    results = []
    # 加性噪声
    for db in [45, 40, 35]:
        results.append((f"Gau({db}dB)", ber_of(attack.add_gaussian_noise(Fw1, db, rng))))
    # 低通滤波
    for khz in [8, 7, 6]:
        results.append((f"LP({khz}kHz)", ber_of(attack.lowpass_filter(Fw1, khz * 1000, sr))))
    # TSM
    for f in [0.8, 0.85, 0.9, 0.95, 1.05, 1.1, 1.15, 1.2]:
        results.append((f"TSM-resample({int(f*100)}%)", ber_of(attack.tsm_resample(Fw1, f))))
    # jitter
    for p in [10, 50, 100, 300, 500]:
        results.append((f"Jitter(1/{p})", ber_of(attack.jitter(Fw1, p, rng))))
    # crop
    for r in [0.05, 0.10, 0.15]:
        results.append((f"Crop({int(r*100)}%)", ber_of(attack.crop(Fw1, r, rng))))
    return results, m, Fw1, F, info


if __name__ == "__main__":
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(base, "datasets", "mit", "track1.mp3")
    results, m, Fw1, F, info = run_track(path)
    print(f"m={m}")
    print(f"{'Attack':<22} {'BER':>8}")
    print("-" * 32)
    for name, ber in results:
        flag = "ok" if ber < 0.20 else "FAIL"
        print(f"{name:<22} {ber:>8.4f}  {flag}")
