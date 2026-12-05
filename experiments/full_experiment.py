# -*- coding: utf-8 -*-
"""完整实验：对 MIT track1–track6 做嵌入，统计 SNR 与各类攻击下的 BER。

结果对照论文 Table 1、5、7、8–11。输出 markdown 表格与 CSV。
"""
import os
import sys
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

from alrw.audio_io import load_audio, snr
from alrw.haar import haar2_forward_signal
from alrw.chaos import encrypt_bits
from alrw.robust_embed import embed_robust_watermark, extract_robust_watermark
from alrw import attack


def auto_m(lows, F, Lw, factor=2.5):
    """自适应相对 bin 宽 m：使样本密集区覆盖 factor*2*Lw 个低频 bin。"""
    A = float(np.mean(np.abs(F)))
    lo, hi = np.percentile(lows, [0.5, 99.5])
    return (hi - lo) / (factor * 2 * Lw * 2 * A)


def run_one(path, Lw=50, rng=None):
    rng = rng or np.random.default_rng(7)
    F, sr = load_audio(path, mono=True, duration=40.0)
    w = rng.integers(0, 2, size=Lw).astype(np.uint8)
    w_hat, _ = encrypt_bits(w)

    lows0, _ = haar2_forward_signal(F[:F.size - F.size % 4])
    m = auto_m(lows0, F, Lw)
    Fw1, info = embed_robust_watermark(F, w_hat, m=m, T=6, lam=3.6)

    def ber(attacked):
        return float(np.mean(w_hat != extract_robust_watermark(attacked, info)))

    row = {"snr": round(snr(F, Fw1), 2), "m": round(m, 5)}
    for db in [45, 40, 35]:
        row[f"gau{db}"] = ber(attack.add_gaussian_noise(Fw1, db, rng))
    for khz in [8, 7, 6]:
        row[f"lp{khz}"] = ber(attack.lowpass_filter(Fw1, khz * 1000, sr))
    for kbps in [128, 96, 64, 48]:
        row[f"mp3{kbps}"] = ber(attack.mp3_compress(Fw1, kbps, sr))
    for f in [0.8, 0.9, 1.1, 1.2]:
        row[f"tsm{int(f*100)}"] = ber(attack.tsm_resample(Fw1, f))
    for p in [10, 50, 100, 300, 500]:
        row[f"jit{p}"] = ber(attack.jitter(Fw1, p, rng))
    for r in [0.05, 0.10, 0.15]:
        row[f"crop{int(r*100)}"] = ber(attack.crop(Fw1, r, rng))
    return row


def main():
    data_dir = os.path.join(BASE, "datasets", "mit")
    tracks = [f"track{i}.mp3" for i in range(1, 7)]
    rows = {}
    for t in tracks:
        rows[t] = run_one(os.path.join(data_dir, t))
        print(f"{t}: SNR={rows[t]['snr']}dB m={rows[t]['m']}")

    cols = ["snr", "gau45", "gau40", "gau35", "lp8", "lp7", "lp6",
            "mp3128", "mp396", "mp364", "mp348",
            "tsm80", "tsm90", "tsm110", "tsm120",
            "jit10", "jit50", "jit100", "jit300", "jit500",
            "crop5", "crop10", "crop15"]

    label = {
        "snr": "SNR(dB)", "gau45": "Gau(45dB)", "gau40": "Gau(40dB)",
        "gau35": "Gau(35dB)", "lp8": "LP(8kHz)", "lp7": "LP(7kHz)",
        "lp6": "LP(6kHz)", "mp3128": "MP3(128k)", "mp396": "MP3(96k)",
        "mp364": "MP3(64k)", "mp348": "MP3(48k)", "tsm80": "TSM(80%)",
        "tsm90": "TSM(90%)", "tsm110": "TSM(110%)", "tsm120": "TSM(120%)",
        "jit10": "Jit(1/10)", "jit50": "Jit(1/50)", "jit100": "Jit(1/100)",
        "jit300": "Jit(1/300)", "jit500": "Jit(1/500)", "crop5": "Crop(5%)",
        "crop10": "Crop(10%)", "crop15": "Crop(15%)",
    }
    lines = ["| Attack | " + " | ".join(tracks) + " |",
             "|" + "---|" * (len(tracks) + 1)]
    for c in cols:
        vals = [f"{rows[t][c]:.4f}" if c != "snr" else f"{rows[t][c]:.2f}" for t in tracks]
        lines.append(f"| {label[c]} | " + " | ".join(vals) + " |")

    out_md = os.path.join(BASE, "experiments", "results.md")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("# 复现实验结果（track1–track6）\n\n")
        f.write("BER < 20% 视为可有效保护版权；无攻击时 BER 应为 0。\n\n")
        f.write("\n".join(lines) + "\n")
    print("已写入", out_md)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
