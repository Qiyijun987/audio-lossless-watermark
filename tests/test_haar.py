# -*- coding: utf-8 -*-
"""Haar 变换单元测试：正逆变换应无损还原任意整数。"""
import numpy as np
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from alrw.haar import (
    haar1_forward, haar1_inverse,
    haar2_forward, haar2_inverse,
    haar2_forward_signal, haar2_inverse_signal,
)


def test_haar1_roundtrip():
    rng = np.random.default_rng(0)
    for _ in range(10000):
        s1 = int(rng.integers(-30000, 30000))
        s2 = int(rng.integers(-30000, 30000))
        sl, sh = haar1_forward(s1, s2)
        a1, a2 = haar1_inverse(sl, sh)
        assert a1 == s1 and a2 == s2, (s1, s2, a1, a2)


def test_haar2_roundtrip():
    rng = np.random.default_rng(1)
    for _ in range(10000):
        x = rng.integers(-30000, 30000, size=4)
        sl, sh, sh1, sh2 = haar2_forward(x)
        y = haar2_inverse(sl, sh, sh1, sh2)
        assert list(y) == list(x), (x, y)


def test_haar2_signal_roundtrip():
    rng = np.random.default_rng(2)
    n = 400
    x = rng.integers(-30000, 30000, size=n)
    lows, highs = haar2_forward_signal(x)
    y = haar2_inverse_signal(lows, highs)
    assert np.array_equal(x, y)


if __name__ == "__main__":
    test_haar1_roundtrip()
    test_haar2_roundtrip()
    test_haar2_signal_roundtrip()
    print("All haar tests passed.")
