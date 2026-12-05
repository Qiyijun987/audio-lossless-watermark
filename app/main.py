# -*- coding: utf-8 -*-
"""ALRW 复现系统后端（FastAPI）。

接口：
    POST /api/embed   上传音频 + 水印文本 -> 嵌入 -> 水印音频 + 指标
    POST /api/extract 上传水印音频 + session_id -> 提取/认证/恢复
    POST /api/attack  上传音频 + 攻击类型 -> 攻击音频
    GET  /            前端页面
"""
import io
import os
import sys
import uuid
import numpy as np
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

from alrw.audio_io import load_audio, save_audio, snr
from alrw.pipeline import embed_full, extract_full
from alrw.chaos import encrypt_bits, decrypt_bits
from alrw import attack

app = FastAPI(title="ALRW Audio Watermarking")

# 内存 session（演示用途）
SESSIONS = {}
LW_DEFAULT = 50


def text_to_bits(text, Lw=LW_DEFAULT):
    """文本 -> 固定长度 bit 序列（UTF-8 字节展开，截断或补零）。"""
    data = text.encode("utf-8")
    bits = np.unpackbits(np.frombuffer(data, dtype=np.uint8)).astype(np.uint8)
    if bits.size < Lw:
        bits = np.concatenate([bits, np.zeros(Lw - bits.size, dtype=np.uint8)])
    return bits[:Lw]


def bits_to_text(bits):
    """bit 序列 -> 文本（按字节分组）。"""
    bits = np.asarray(bits, dtype=np.uint8)
    pad = (8 - bits.size % 8) % 8
    bits = np.concatenate([bits, np.zeros(pad, dtype=np.uint8)])
    data = np.packbits(bits).tobytes()
    return data.decode("utf-8", errors="replace")


def read_upload(file: UploadFile):
    """读取上传文件为 int16 PCM。"""
    tmp = os.path.join(BASE, "app", "_upload.tmp")
    with open(tmp, "wb") as f:
        f.write(file.file.read())
    pcm, sr = load_audio(tmp, mono=True, duration=None)
    return pcm, sr


@app.get("/")
def index():
    return FileResponse(os.path.join(BASE, "app", "static", "index.html"))


@app.post("/api/embed")
def api_embed(file: UploadFile = File(...), text: str = Form("ALRW-2022")):
    pcm, sr = read_upload(file)
    # 长度对齐到 4 的倍数
    pcm = pcm[: pcm.size - (pcm.size % 4)]

    w = text_to_bits(text, LW_DEFAULT)
    rng = np.random.default_rng(7)
    w_hat, EN = encrypt_bits(w)

    # 自适应相对 bin 宽 m
    from alrw.haar import haar2_forward_signal
    lows0, _ = haar2_forward_signal(pcm)
    A = float(np.mean(np.abs(pcm)))
    lo, hi = np.percentile(lows0, [0.5, 99.5])
    m = (hi - lo) / (2.5 * 2 * LW_DEFAULT * 2 * A)

    Fw, params = embed_full(pcm, w_hat, m=m, T=6, lam=3.6, Tp=10, Tn=-10)

    sid = uuid.uuid4().hex
    SESSIONS[sid] = {**params, "EN": EN, "w": w, "sr": sr,
                     "orig_len": pcm.size, "orig_cover": pcm}

    out_path = os.path.join(BASE, "app", "static", f"{sid}_wm.wav")
    save_audio(out_path, Fw, sr)

    return {
        "session_id": sid,
        "watermark_audio": f"/static/{sid}_wm.wav",
        "watermark_text": text,
        "snr_db": round(snr(pcm, Fw), 2),
        "m": round(m, 5), "Lw": LW_DEFAULT,
        "sample_rate": sr, "duration_s": round(pcm.size / sr, 2),
    }


@app.post("/api/extract")
def api_extract(file: UploadFile = File(...), session_id: str = Form(...)):
    if session_id not in SESSIONS:
        return JSONResponse({"error": "session 不存在"}, status_code=404)
    s = SESSIONS[session_id]
    pcm, sr = read_upload(file)
    pcm = pcm[: pcm.size - (pcm.size % 4)]

    cover, w_hat, attacked = extract_full(pcm, s)
    w_out = decrypt_bits(w_hat, s["EN"])

    result = {
        "attacked": bool(attacked),
        "watermark_text": bits_to_text(w_out),
        "ber": float(np.mean(w_out != s["w"])),
    }
    if not attacked and cover is not None:
        # 截断到原始长度比较
        n = min(s["orig_len"], cover.size)
        err = int(np.count_nonzero(cover[:n] != s["orig_cover"][:n])) if "orig_cover" in s else -1
        out_path = os.path.join(BASE, "app", "static", f"{session_id}_rec.wav")
        save_audio(out_path, cover, s["sr"])
        result["recovered_audio"] = f"/static/{session_id}_rec.wav"
        result["recover_error_samples"] = err
    return result


@app.post("/api/attack")
def api_attack(file: UploadFile = File(...), atk_type: str = Form("gauss"),
               param: float = Form(40.0)):
    pcm, sr = read_upload(file)
    rng = np.random.default_rng(7)

    name = atk_type
    if atk_type == "gauss":
        out = attack.add_gaussian_noise(pcm, param, rng); label = f"Gauss({param:g}dB)"
    elif atk_type == "lowpass":
        out = attack.lowpass_filter(pcm, param, sr); label = f"LP({param/1000:g}kHz)"
    elif atk_type == "tsm_resample":
        out = attack.tsm_resample(pcm, param); label = f"TSM-resample({param*100:g}%)"
    elif atk_type == "tsm_pitch":
        out = attack.tsm_pitch_invariant(pcm, param); label = f"TSM-pitch({param*100:g}%)"
    elif atk_type == "tips":
        out = attack.tips(pcm, param, sr); label = f"TIPS({param*100:g}%)"
    elif atk_type == "jitter":
        out = attack.jitter(pcm, int(param), rng); label = f"Jitter(1/{int(param)})"
    elif atk_type == "crop":
        out = attack.crop(pcm, param, rng); label = f"Crop({param*100:g}%)"
    else:
        return JSONResponse({"error": "未知攻击类型"}, status_code=400)

    sid = uuid.uuid4().hex
    out_path = os.path.join(BASE, "app", "static", f"{sid}_atk.wav")
    save_audio(out_path, out, sr)
    return {"attack_audio": f"/static/{sid}_atk.wav", "attack": label, "sample_rate": sr}


app.mount("/static", StaticFiles(directory=os.path.join(BASE, "app", "static")), name="static")
