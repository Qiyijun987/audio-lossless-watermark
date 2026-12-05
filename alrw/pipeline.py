# -*- coding: utf-8 -*-
"""完整两阶段 ALRW 流程（论文图 1）。

发送端：鲁棒水印嵌入 -> 计算补偿信息与哈希 -> 可逆嵌入附加信息 -> 最终水印音频。
接收端：可逆提取附加信息 -> 恢复鲁棒水印音频 -> 哈希比对认证
        -> 未攻击：无损恢复原始音频并提取水印；攻击：直接提取鲁棒水印。
"""
import struct
import numpy as np
from .robust_embed import (
    embed_robust_watermark, extract_robust_watermark, recover_cover_from_D,
)
from .reversible import embed_additional_bits, extract_additional_bits
from .compensate import (
    compute_distortion_bitmap, sha256_of_audio, pack_compensation, unpack_compensation,
)
from .chaos import encrypt_bits, decrypt_bits


def embed_full(cover, bits, m, T=6, lam=3.6, Tp=3, Tn=-3,
               r0=0.5, p=3.7, k=0.5):
    """完整嵌入，返回 (Fw, params)。"""
    # 1. 鲁棒水印嵌入
    Fw1, info = embed_robust_watermark(cover, bits, m, T, lam)
    # 2. 补偿信息与哈希
    D = compute_distortion_bitmap(cover, Fw1)
    H = sha256_of_audio(Fw1)
    comp_bits = pack_compensation(info["bin_w"], len(bits), info["bin_start"], lam, D, H)
    # 3. 混沌加密附加信息（另一密钥 EN1）
    comp_enc, EN1 = encrypt_bits(comp_bits, r0, p, k)
    # 4. 可逆嵌入
    Fw = embed_additional_bits(Fw1, comp_enc, Tp, Tn)
    params = {
        "info": info, "comp_len": int(len(comp_bits)), "EN1": EN1,
        "Tp": Tp, "Tn": Tn, "m": m, "Lw": int(len(bits)), "lam": lam,
    }
    return Fw, params


def extract_full(Fw, params):
    """完整提取，返回 (cover_or_None, w_hat, attacked)。"""
    info = params["info"]
    # 1. 可逆提取附加信息，恢复 Fw1
    comp_enc_ext, Fw1 = extract_additional_bits(Fw, params["Tp"], params["Tn"])

    # 若附加信息不足（被攻击破坏），直接判定受攻击并提取鲁棒水印
    if comp_enc_ext.size < params["comp_len"]:
        w_hat = extract_robust_watermark(Fw, info)
        return None, w_hat, True

    comp_enc_ext = comp_enc_ext[:params["comp_len"]]
    # 2. 解密并解析补偿信息
    try:
        comp_bits = decrypt_bits(comp_enc_ext, params["EN1"])
        bin_w, Lw, bin_start, lam, D, H1 = unpack_compensation(comp_bits)
    except (ValueError, struct.error):
        w_hat = extract_robust_watermark(Fw, info)
        return None, w_hat, True
    # 3. 完整性认证
    H2 = sha256_of_audio(Fw1)
    attacked = (H1 != H2)

    if not attacked:
        cover = recover_cover_from_D(Fw1, D, bin_w, bin_start, Lw)
        w_hat = extract_robust_watermark(Fw1, info)
        return cover, w_hat, False
    else:
        w_hat = extract_robust_watermark(Fw, info)
        return None, w_hat, True
