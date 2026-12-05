# -*- coding: utf-8 -*-
"""补偿信息（附加信息）的计算、打包与解析（论文 3.4，公式 (12)(13)）。

补偿信息包含：bin 宽 M、鲁棒水印长度 Lw、嵌入起始 bin、幅度常数 λ、鲁棒失真
位图 D（二值化后 4 合 1）、鲁棒水印音频哈希 H。整体打包为 bit 流供可逆嵌入。

头部用大端定长格式：
    M(uint16) | Lw(uint16) | bin_start(int32) | lam*10(uint16) | D_len(uint32)
    后接 H(32B) 与 D(packbits)。
"""
import hashlib
import struct
import numpy as np


def compute_distortion_bitmap(F, Fw1):
    """鲁棒失真位图 D（长度 floor(N/4)）：非零失真 4 合 1（公式 (12)(13)）。"""
    F = np.asarray(F, dtype=np.int64)
    Fw1 = np.asarray(Fw1, dtype=np.int64)
    D2 = (F != Fw1)
    n4 = D2.size - (D2.size % 4)
    D = D2[:n4].reshape(-1, 4).any(axis=1).astype(np.uint8)
    return D


def sha256_of_audio(x):
    """整型音频序列的 SHA-256 哈希（32 字节）。"""
    return hashlib.sha256(np.asarray(x, dtype=np.int64).tobytes()).digest()


def pack_compensation(bin_w, Lw, bin_start, lam, D, H_bytes):
    """打包补偿信息为 bit 流（np.uint8 数组，0/1）。

    头部：bin_w(int32) | Lw(uint16) | bin_start(int32) | lam*10(uint16) | D_len(uint32)
    """
    D = np.asarray(D, dtype=np.uint8).flatten()
    D_len = int(D.size)
    D_bytes = np.packbits(D, bitorder="big").tobytes()
    header = struct.pack(">iHiiI", int(bin_w), int(Lw), int(bin_start),
                         int(round(lam * 10)), D_len)
    payload = header + bytes(H_bytes) + D_bytes
    return np.unpackbits(np.frombuffer(payload, dtype=np.uint8), bitorder="big").astype(np.uint8)


def unpack_compensation(bitstream):
    """解析补偿信息 bit 流，返回 (bin_w, Lw, bin_start, lam, D, H_bytes)。"""
    bits = np.asarray(bitstream, dtype=np.uint8).flatten()
    # 头部长：4+2+4+4+4 = 18 字节 = 144 bit
    header_len = 18 * 8
    header = np.packbits(bits[:header_len], bitorder="big").tobytes()
    bin_w, Lw, bin_start, lam_int, D_len = struct.unpack(">iHiiI", header)
    lam = lam_int / 10.0
    H_bytes = np.packbits(bits[header_len:header_len + 256], bitorder="big").tobytes()
    D_bits = bits[header_len + 256: header_len + 256 + D_len]
    D = D_bits.astype(np.uint8)
    return bin_w, Lw, bin_start, lam, D, H_bytes
