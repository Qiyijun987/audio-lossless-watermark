# -*- coding: utf-8 -*-
"""音频读写与预处理：mp3/wav -> 16bit PCM 整数（单声道、指定时长）。"""
import numpy as np
import soundfile as sf


def load_audio(path, mono=True, duration=40.0):
    """加载音频并转为 int16 PCM 整数序列。

    返回 (pcm: int64 数组, sr: 采样率)。
    """
    data, sr = sf.read(path)
    if data.ndim == 2:
        data = data.mean(axis=1) if mono else data[:, 0]
    if duration is not None:
        n = int(duration * sr)
        data = data[:n]
    pcm = np.clip(np.round(data * 32768.0), -32768, 32767).astype(np.int64)
    return pcm, sr


def save_audio(path, pcm, sr=44100):
    """将 int 序列写为 16bit PCM WAV（用 32768 缩放保证往返无损）。"""
    pcm = np.asarray(pcm, dtype=np.int64)
    data = np.clip(pcm, -32768, 32767).astype(np.float64) / 32768.0
    sf.write(path, data, sr, subtype="PCM_16")


def snr(original, marked):
    """计算信噪比（dB）。"""
    original = np.asarray(original, dtype=np.float64)
    marked = np.asarray(marked, dtype=np.float64)
    noise = original - marked
    p_signal = np.mean(original ** 2)
    p_noise = np.mean(noise ** 2)
    if p_noise == 0:
        return float("inf")
    return 10.0 * np.log10(p_signal / p_noise)
