# -*- coding: utf-8 -*-
"""下载实验音频数据（MIT sound.media.mit.edu 的 track1–track7）。

论文 4.1 节使用的 6 段音频来自 https://sound.media.mit.edu/media.php。
运行本脚本将数据下载到 datasets/mit/，供实验脚本与测试使用。

用法：python download_data.py
"""
import os
import urllib.request

BASE_URL = "https://sound.media.mit.edu/music/"
FILES = [f"track{i}.mp3" for i in range(1, 8)]  # track1–track7


def main():
    outdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datasets", "mit")
    os.makedirs(outdir, exist_ok=True)
    for f in FILES:
        dest = os.path.join(outdir, f)
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            print(f"已存在，跳过：{f}")
            continue
        url = BASE_URL + f
        print(f"下载 {url} ...")
        urllib.request.urlretrieve(url, dest)
        print(f"完成：{f}")
    print(f"数据已就绪：{outdir}")


if __name__ == "__main__":
    main()
