# -*- coding: utf-8 -*-
"""混沌加密单元测试：加解密往返应一致，密钥应确定。"""
import numpy as np
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from alrw.chaos import logistic_sequence, key_sequence, encrypt_bits, decrypt_bits


def test_logistic_deterministic():
    a = logistic_sequence(100)
    b = logistic_sequence(100)
    assert np.array_equal(a, b)


def test_key_in_range():
    EN = key_sequence(500)
    assert set(np.unique(EN)) <= {0, 1}


def test_encrypt_decrypt_roundtrip():
    rng = np.random.default_rng(3)
    w = rng.integers(0, 2, size=128).astype(np.uint8)
    w_hat, EN = encrypt_bits(w)
    w2 = decrypt_bits(w_hat, EN)
    assert np.array_equal(w, w2)


if __name__ == "__main__":
    test_logistic_deterministic()
    test_key_in_range()
    test_encrypt_decrypt_roundtrip()
    print("All chaos tests passed.")
