# -*- coding: utf-8 -*-
"""调试鲁棒水印提取 BER。"""
import numpy as np
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from alrw.robust_embed import embed_robust_watermark, _floor_divide
from alrw.haar import haar2_forward_signal
from alrw.chaos import encrypt_bits

rng = np.random.default_rng(42)
n = 100000
F = rng.integers(-30000, 30000, size=n).astype(np.int64)
w = rng.integers(0, 2, size=50).astype(np.uint8)
w_hat, EN = encrypt_bits(w)

m = 0.0067
T = 6
Fw1, info = embed_robust_watermark(F, w_hat, m=m, T=T)

bin_w = info["bin_w"]
b_min = info["b_min"]
lows_after = info["lows"]

# 重新从 Fw1 计算低频（应与 info['lows'] 一致）
lows2, _ = haar2_forward_signal(Fw1[:info["n4"]])
print("lows 一致:", np.array_equal(lows_after, lows2))

err_bits = []
for i in range(50):
    bin_lo = b_min + 2 * i
    a = int(np.count_nonzero(_floor_divide(lows_after, bin_w) == bin_lo))
    b = int(np.count_nonzero(_floor_divide(lows_after, bin_w) == bin_lo + 1))
    pred = 1 if (b > 0 and a / b >= 1.0) else 0
    if pred != w_hat[i]:
        err_bits.append((i, int(w_hat[i]), pred, a, b))
print("错误 bit 数:", len(err_bits))
for e in err_bits:
    print("  bit idx=%d 期望=%d 提取=%d  a=%d b=%d ratio=%.3f" % (e[0], e[1], e[2], e[3], e[4], e[3]/max(e[4],1)))
