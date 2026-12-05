# -*- coding: utf-8 -*-
"""案例可视化：所有图均从实际计算生成，不硬编码任何指标值。

- fig1_waveform.png  原始 / 水印 / 恢复 / 差异 波形
- fig2_histogram.png 低频直方图嵌入前后
- fig3_attack.png    攻击前后波形
- fig4_ber.png       各类攻击下的实际 BER（由下方 run_attacks 现场计算）
"""
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)
FIGDIR = os.path.join(BASE, "experiments", "figures")
os.makedirs(FIGDIR, exist_ok=True)

from alrw.audio_io import load_audio, snr
from alrw.haar import haar2_forward_signal
from alrw.chaos import encrypt_bits
from alrw.robust_embed import (
    embed_robust_watermark, extract_robust_watermark,
    recover_cover_from_D, _floor_divide,
)
from alrw.compensate import compute_distortion_bitmap
from alrw import attack

BLUE, ORANGE, GREEN, RED = "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"


def fig_waveform(F, Fw1, Fr, path):
    """原始 / 水印 / 恢复 波形对比 + 逐样本差异。"""
    seg = slice(0, 4000)
    t = np.arange(seg.stop)
    fig, axes = plt.subplots(4, 1, figsize=(9, 6.5), sharex=True)
    series = [
        (F, BLUE, "original"),
        (Fw1, ORANGE, "watermarked"),
        (Fr, GREEN, "recovered"),
        (F - Fr, RED, "difference (orig - recovered)"),
    ]
    for ax, (data, c, name) in zip(axes, series):
        ax.plot(t, data[seg], color=c, linewidth=0.8)
        ax.set_ylabel(name, fontsize=8)
        ax.tick_params(labelsize=7)
    axes[-1].set_xlabel("sample index", fontsize=8)
    fig.suptitle("Waveform comparison (first 4000 samples)", fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(path, "fig1_waveform.png"), dpi=150)
    plt.close(fig)


def fig_histogram(lows_before, lows_after, bin_w, bin_start, path):
    """低频直方图嵌入前后对比（取嵌入区间前 20 个 bin）。"""
    bins = np.arange(bin_start, bin_start + 20)
    before = [int(np.count_nonzero(_floor_divide(lows_before, bin_w) == b)) for b in bins]
    after = [int(np.count_nonzero(_floor_divide(lows_after, bin_w) == b)) for b in bins]
    x = np.arange(len(bins))
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(x - 0.2, before, width=0.4, color=BLUE, label="before embedding")
    ax.bar(x + 0.2, after, width=0.4, color=ORANGE, label="after embedding")
    ax.set_xticks(x)
    ax.set_xticklabels([str(b) for b in bins], fontsize=6, rotation=45)
    ax.set_xlabel("low-frequency bin index", fontsize=8)
    ax.set_ylabel("count", fontsize=8)
    ax.legend(fontsize=8)
    ax.set_title("Low-frequency histogram shape (two bins per bit)", fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(path, "fig2_histogram.png"), dpi=150)
    plt.close(fig)


def fig_attack(Fw1, path):
    """攻击前后波形对比（裁剪 15%）。"""
    rng = np.random.default_rng(7)
    Fa = attack.crop(Fw1, 0.15, rng)
    fig, axes = plt.subplots(2, 1, figsize=(9, 4))
    axes[0].plot(Fw1[:60000], color=BLUE, linewidth=0.5)
    axes[0].set_ylabel("watermarked", fontsize=8)
    axes[0].set_title("Before attack", fontsize=9)
    axes[1].plot(Fa[:60000], color=ORANGE, linewidth=0.5)
    axes[1].set_ylabel("after crop 15%", fontsize=8)
    axes[1].set_title("After attack (crop 15%)", fontsize=9)
    for ax in axes:
        ax.tick_params(labelsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(path, "fig3_attack.png"), dpi=150)
    plt.close(fig)


def run_attacks(Fw1, info, w_hat, sr):
    """实际运行各类攻击并计算 BER，返回 (labels, ber_values)。"""
    rng = np.random.default_rng(7)

    def ber(x):
        return float(np.mean(w_hat != extract_robust_watermark(x, info)))

    labels, values = [], []
    for db in [45, 40, 35]:
        labels.append(f"Gau\n{db}dB"); values.append(ber(attack.add_gaussian_noise(Fw1, db, rng)))
    for khz in [8, 7, 6]:
        labels.append(f"LP\n{khz}k"); values.append(ber(attack.lowpass_filter(Fw1, khz * 1000, sr)))
    for kbps in [128, 96, 64, 48]:
        labels.append(f"MP3\n{kbps}k"); values.append(ber(attack.mp3_compress(Fw1, kbps, sr)))
    for p in [10, 100, 500]:
        labels.append(f"Jit\n1/{p}"); values.append(ber(attack.jitter(Fw1, p, rng)))
    for r in [0.05, 0.15]:
        labels.append(f"Crop\n{int(r*100)}%"); values.append(ber(attack.crop(Fw1, r, rng)))
    return labels, values


def fig_ber(labels, values, path):
    """各类攻击下的实际 BER 柱状图。"""
    fig, ax = plt.subplots(figsize=(9, 4))
    colors = [BLUE] * 3 + [ORANGE] * 3 + [GREEN] * 4 + ["#9467bd"] * 3 + ["#8c564b"] * 2
    ax.bar(range(len(labels)), values, color=colors, width=0.65)
    ax.axhline(0.2, color=RED, linestyle="--", linewidth=1, label="BER < 20% threshold")
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, fontsize=7)
    ax.set_ylabel("BER", fontsize=9)
    ax.set_ylim(0, 0.25)
    ax.legend(fontsize=8)
    ax.set_title("Robustness: BER under attacks (track1, measured)", fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(path, "fig4_ber.png"), dpi=150)
    plt.close(fig)


def parse_results_md(path):
    """解析 results.md 的 markdown 表，返回 (headers, rows)。"""
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    table = [l for l in lines if l.strip().startswith("|")]
    headers = [c.strip().replace(".mp3", "") for c in table[0].strip("|").split("|")]
    rows = []
    for l in table[2:]:
        rows.append([c.strip() for c in l.strip("|").split("|")])
    return headers, rows


def fig_summary(results_md, path):
    """6 段音频 SNR 与各类攻击 BER 汇总图（从 results.md 读取）。"""
    headers, rows = parse_results_md(results_md)
    tracks = headers[1:]  # track1..track6
    snr_vals = [float(v) for v in rows[0][1:]]  # 第一行 SNR
    attack_names = [r[0] for r in rows[1:]]
    ber_matrix = np.array([[float(v) for v in r[1:]] for r in rows[1:]])

    fig, axes = plt.subplots(2, 1, figsize=(10, 9), gridspec_kw={"height_ratios": [1, 2.2]})

    # 上：SNR 柱状图
    ax0 = axes[0]
    ax0.bar(tracks, snr_vals, color=[BLUE] * 6, width=0.55)
    ax0.axhline(20, color=RED, linestyle="--", linewidth=1, label="SNR > 20 dB threshold")
    for i, v in enumerate(snr_vals):
        ax0.text(i, v + 0.5, f"{v:.1f}", ha="center", fontsize=8)
    ax0.set_ylabel("SNR (dB)", fontsize=9)
    ax0.set_ylim(0, 45)
    ax0.legend(fontsize=8)
    ax0.set_title("Watermark imperceptibility (SNR) and robustness (BER) across 6 tracks", fontsize=11)

    # 下：BER 热力图
    ax1 = axes[1]
    im = ax1.imshow(ber_matrix, aspect="auto", cmap="YlOrRd", vmin=0, vmax=0.25)
    ax1.set_xticks(range(len(tracks)))
    ax1.set_xticklabels(tracks, fontsize=8)
    ax1.set_yticks(range(len(attack_names)))
    ax1.set_yticklabels(attack_names, fontsize=7)
    for i in range(ber_matrix.shape[0]):
        for j in range(ber_matrix.shape[1]):
            v = ber_matrix[i, j]
            ax1.text(j, i, f"{v:.2f}" if v > 0 else "0",
                     ha="center", va="center", fontsize=6,
                     color="white" if v > 0.15 else "black")
    ax1.set_xlabel("track", fontsize=9)
    ax1.set_title("BER under attacks (red = higher error)", fontsize=10)
    fig.colorbar(im, ax=ax1, fraction=0.02, pad=0.01, label="BER")
    fig.tight_layout()
    fig.savefig(os.path.join(path, "fig5_summary.png"), dpi=150)
    plt.close(fig)


def main():
    track = os.path.join(BASE, "datasets", "mit", "track1.mp3")
    F, sr = load_audio(track, mono=True, duration=40.0)
    rng = np.random.default_rng(7)
    w = rng.integers(0, 2, size=50).astype(np.uint8)
    w_hat, _ = encrypt_bits(w)

    lows0, _ = haar2_forward_signal(F[:F.size - F.size % 4])
    lo, hi = np.percentile(lows0, [0.5, 99.5])
    A = float(np.mean(np.abs(F)))
    m = (hi - lo) / (2.5 * 2 * 50 * 2 * A)
    Fw1, info = embed_robust_watermark(F, w_hat, m=m, T=6, lam=3.6)

    # 实际恢复音频
    D = compute_distortion_bitmap(F, Fw1)
    Fr = recover_cover_from_D(Fw1, D, info["bin_w"], info["bin_start"], 50)
    print("track1 SNR=%.2f dB 恢复误差=%d" % (snr(F, Fw1), np.count_nonzero(Fr != F)))

    labels, values = run_attacks(Fw1, info, w_hat, sr)
    for l, v in zip(labels, values):
        print("  %-8s BER=%.4f" % (l.replace("\n", ""), v))

    fig_waveform(F, Fw1, Fr, FIGDIR)
    fig_histogram(lows0, info["lows"], info["bin_w"], info["bin_start"], FIGDIR)
    fig_attack(Fw1, FIGDIR)
    fig_ber(labels, values, FIGDIR)
    fig_summary(os.path.join(BASE, "experiments", "results.md"), FIGDIR)
    print("图表已保存到", FIGDIR)


if __name__ == "__main__":
    main()
