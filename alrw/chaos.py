# -*- coding: utf-8 -*-
"""logistic 混沌序列加密（论文公式 (1)-(3)）。

    R(i) = p * R(i-1) * (1 - R(i-1))                    (1)
    EN(i) = 0  if R(i) < k,  else 1                     (2)
    w_hat(i) = w(i) XOR EN(i)                           (3)

论文默认参数：R(1)=0.78, p=3.5869352, k=0.76。
"""
import numpy as np


def logistic_sequence(length, r0=0.78, p=3.5869352):
    """生成长度为 length 的 logistic 混沌序列 R（含 R(1)=r0）。"""
    R = np.empty(length, dtype=np.float64)
    R[0] = r0
    for i in range(1, length):
        R[i] = p * R[i - 1] * (1.0 - R[i - 1])
    return R


def key_sequence(length, r0=0.78, p=3.5869352, k=0.76):
    """生成密钥序列 EN（公式 (2)）。"""
    R = logistic_sequence(length, r0, p)
    return (R >= k).astype(np.uint8)


def encrypt_bits(w, r0=0.78, p=3.5869352, k=0.76):
    """对二值序列 w 做混沌加密，返回 (密文 w_hat, 密钥 EN)。"""
    w = np.asarray(w, dtype=np.uint8)
    EN = key_sequence(len(w), r0, p, k)
    return w ^ EN, EN


def decrypt_bits(w_hat, EN):
    """用密钥 EN 解密密文 w_hat（XOR 对称）。"""
    w_hat = np.asarray(w_hat, dtype=np.uint8)
    EN = np.asarray(EN, dtype=np.uint8)
    return w_hat ^ EN
