# -*- coding: utf-8 -*-
"""攻击模拟（论文 4.3 节）：高斯噪声、低通滤波、TSM、TIPS、抖动、裁剪。

所有攻击输入/输出均为 int64 PCM 序列（除 TSM/crop/jitter 会改变长度外）。
"""
import numpy as np
from scipy import signal as sp_signal


def mp3_compress(x, kbps, sr=44100):
    """MP3 有损压缩攻击（论文 Table 7，128–48 kbps）。

    用 ffmpeg(libmp3lame) 编码为指定码率 MP3 再解码回 PCM。
    """
    import subprocess
    import tempfile
    import os
    import imageio_ffmpeg
    from .audio_io import save_audio, load_audio

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory() as d:
        wav_in = os.path.join(d, "in.wav")
        mp3 = os.path.join(d, "out.mp3")
        wav_out = os.path.join(d, "out.wav")
        save_audio(wav_in, x, sr)
        subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", wav_in,
                        "-codec:a", "libmp3lame", "-b:a", f"{kbps}k", mp3], check=True)
        subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", mp3, wav_out], check=True)
        y, _ = load_audio(wav_out, mono=True, duration=None)
    # 补偿 libmp3lame 编码器的整体增益伪影（非 MP3 本质，消除后只保留加性噪声）
    A_orig = float(np.mean(np.abs(x)))
    A_new = float(np.mean(np.abs(y)))
    if A_new > 0 and A_orig > 0:
        y = np.round(y.astype(np.float64) * (A_orig / A_new)).astype(np.int64)
    return y


def add_gaussian_noise(x, snr_db, rng=None):
    """按 SNR(dB) 叠加高斯白噪声（论文 Gau(45/40/35dB)）。"""
    rng = rng or np.random.default_rng()
    x = x.astype(np.float64)
    p = np.mean(x ** 2)
    noise_p = p / (10.0 ** (snr_db / 10.0))
    noise = rng.normal(0.0, np.sqrt(noise_p), x.size)
    return np.round(x + noise).astype(np.int64)


def lowpass_filter(x, cutoff, sr=44100):
    """巴特沃斯低通滤波（论文 LP(8/7/6kHz)）。"""
    x = x.astype(np.float64)
    b, a = sp_signal.butter(4, cutoff / (sr / 2.0), "low")
    y = sp_signal.filtfilt(b, a, x)
    return np.round(y).astype(np.int64)


def tsm_resample(x, factor):
    """重采样式 TSM：改变时长（factor 0.8 = 80% 时长）。"""
    new_n = int(round(x.size * factor))
    y = sp_signal.resample(x.astype(np.float64), new_n)
    return np.round(y).astype(np.int64)


def tsm_pitch_invariant(x, factor):
    """音高不变 TSM（相位声码器），factor 0.8 = 时长缩至 80%。"""
    import librosa
    y = x.astype(np.float64) / 32767.0
    y2 = librosa.effects.time_stretch(y, rate=1.0 / factor)
    return np.clip(np.round(y2 * 32767.0), -32768, 32767).astype(np.int64)


def tips(x, factor, sr=44100):
    """时间不变音高缩放（TIPS），factor 0.8 = 音高降至 80%。"""
    import librosa
    y = x.astype(np.float64) / 32767.0
    n_steps = 12.0 * np.log2(factor)
    y2 = librosa.effects.pitch_shift(y, sr=sr, n_steps=n_steps)
    return np.clip(np.round(y2 * 32767.0), -32768, 32767).astype(np.int64)


def jitter(x, period, rng=None):
    """抖动攻击：每 period 个样本删除 1 个（论文 jitter 1/10–1/500）。"""
    rng = rng or np.random.default_rng()
    offset = int(rng.integers(0, period))
    mask = np.ones(x.size, dtype=bool)
    mask[offset::period] = False
    return x[mask]


def crop(x, ratio, rng=None):
    """随机裁剪：随机删除 ratio 比例的一段（论文 crop 5%/10%/15%）。"""
    rng = rng or np.random.default_rng()
    cut = int(round(x.size * ratio))
    start = int(rng.integers(0, x.size - cut + 1))
    return np.concatenate([x[:start], x[start + cut:]])
