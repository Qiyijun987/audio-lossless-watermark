# -*- coding: utf-8 -*-
"""可逆嵌入/提取单元测试。"""
import numpy as np
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from alrw.reversible import embed_additional_bits, extract_additional_bits


def test_reversible_roundtrip():
    rng = np.random.default_rng(9)
    n = 20000
    # 用低频缓变信号（预测误差小、可扩展位置多），避免容量不足
    t = np.arange(n)
    base = (3000 * np.sin(2 * np.pi * 200 * t / 44100)).astype(np.int64)
    x = base + rng.integers(-10, 10, size=n).astype(np.int64)

    for nbits in [100, 500, 2000, 5000]:
        bits = rng.integers(0, 2, size=nbits).astype(np.uint8)
        marked = embed_additional_bits(x, bits, Tp=3, Tn=-3)
        got, recovered = extract_additional_bits(marked, Tp=3, Tn=-3)
        ok_bits = np.array_equal(got[:nbits], bits)
        ok_recover = np.array_equal(recovered, x)
        print(f"nbits={nbits:5d} 提取一致={ok_bits} 无损恢复={ok_recover}")
        assert ok_bits and ok_recover, (nbits, ok_bits, ok_recover)


if __name__ == "__main__":
    test_reversible_roundtrip()
    print("All reversible tests passed.")
