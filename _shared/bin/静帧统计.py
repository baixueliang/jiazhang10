#!/usr/bin/env python3
"""静帧统计：从 stdin 读 raw gray 帧（帧序 160×284），按第七节口径出三个数。
用法：ffmpeg -v error -i 成片.mp4 -vf "fps=4,scale=160:284:flags=area,format=gray" \
        -f rawvideo -pix_fmt gray - | python3 _shared/bin/静帧统计.py
帧差 = 相邻两帧 160×284 灰度均值绝对差（0–255）；<STATIC_TH 记静。
"""
import sys

W, H, FPS = 160, 284, 4
STATIC_TH = 3.0          # 帧差 <3 记静
MAX_STATIC_SEC = 1.5     # 任意连续静止上限
MAX_STATIC_RATIO = 0.25  # 静帧占比上限
MIN_MEDIAN = 3.0         # 帧差中位下限

def main():
    buf = sys.stdin.buffer.read()
    n = W * H
    total = len(buf) // n
    if total < 2:
        print("帧数不足，检查 ffmpeg 管道")
        return 2
    frames = [buf[i*n:(i+1)*n] for i in range(total)]
    try:
        import numpy as np
        arr = np.frombuffer(b''.join(frames), dtype=np.uint8).reshape(total, n).astype(np.int16)
        diffs = np.abs(arr[1:] - arr[:-1]).mean(axis=1)
        med = float(np.median(diffs))
    except ImportError:
        diffs = []
        for a, b in zip(frames, frames[1:]):
            s = 0
            for x, y in zip(a, b):
                s += x - y if x > y else y - x
            diffs.append(s / n)
        srt = sorted(diffs)
        med = srt[len(srt)//2]
    diffs = [float(d) for d in diffs]

    static = [d < STATIC_TH for d in diffs]
    ratio = sum(static) / len(static)
    longest = run = 0
    for s in static:
        run = run + 1 if s else 0
        longest = max(longest, run)
    longest_sec = longest / FPS
    dur = total / FPS

    print(f"帧数 {total}（{dur:.2f}s @ {FPS}fps）")
    print(f"帧差中位 {med:.2f}   门槛 ≥{MIN_MEDIAN}   {'PASS' if med >= MIN_MEDIAN else 'FAIL'}")
    print(f"静帧占比 {ratio*100:.1f}%（{sum(static)} 帧）   门槛 ≤{MAX_STATIC_RATIO*100:.0f}%   {'PASS' if ratio <= MAX_STATIC_RATIO else 'FAIL'}")
    print(f"最长连续静止 {longest_sec:.2f}s   门槛 ≤{MAX_STATIC_SEC}s   {'PASS' if longest_sec <= MAX_STATIC_SEC else 'FAIL'}")

    # 静帧区间，便于回查是哪个镜头
    runs, start = [], None
    for i, s in enumerate(static):
        if s and start is None:
            start = i
        if not s and start is not None:
            runs.append((start, i)); start = None
    if start is not None:
        runs.append((start, len(static)))
    worst = sorted(runs, key=lambda r: r[1]-r[0], reverse=True)[:6]
    if worst:
        print("最长静止段：" + "  ".join(f"{a/FPS:.2f}–{b/FPS:.2f}s" for a, b in worst))

    ok = med >= MIN_MEDIAN and ratio <= MAX_STATIC_RATIO and longest_sec <= MAX_STATIC_SEC
    print("结论：" + ("三条全过" if ok else "不过，重做镜头"))
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
