#!/usr/bin/env python3
"""60秒样片音效重混 v2：抬高音效、人声 sidechain 闪避、限幅到 -1 dBFS。"""
import csv
import math
import os
import subprocess

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.signal import butter, sosfiltfilt

BASE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
DUR = 60.0
PRE = 2.5 / 30

# 原版事件有效峰值（计入原脚本 gain 与 stereo 0.85 系数后，实测约值）
OLD_PEAK_DB = {
    'whoosh': -24.42,
    'pop': -23.35,     # wav -21.41 + gain 0.8(-1.94)
    'pencil': -28.41,
    'ding': -28.91,    # wav -26.41 + gain 0.75(-2.50)
    'thump': -20.41,
    'click': -25.33,   # wav -24.42 + gain 0.9(-0.92)
}
# v2 目标峰值：人声峰值约 -1.0 dBFS，主音效低约 10.5~12.5 dB；
# pencil 为宽带噪声、ding 高频且每句出现，峰值再低一档防刺耳/防密。
TARGET_PEAK_DB = {
    'thump': -11.5,
    'pop': -12.5,
    'whoosh': -13.5,
    'click': -13.5,
    'pencil': -15.5,
    'ding': -16.5,
}
PAN = {'whoosh': -0.1, 'pop': 0.1, 'pencil': 0.0, 'ding': 0.15, 'thump': 0.0, 'click': 0.2}


def db(x):
    return 20 * np.log10(max(float(x), 1e-12))


def load_mono(name):
    sr, x = wavfile.read(os.path.join(BASE, 'sfx', f'{name}.wav'))
    assert sr == SR
    x = x.astype(np.float64) / 32768.0
    # 原 wav 为 stereo(mono) 两声道各乘 0.85，取左声道还原单声道
    return x[:, 0] / 0.85


def stereo(x, pan):
    left = math.sqrt((1 - pan) / 2 * 2) * 0.85
    right = math.sqrt((1 + pan) / 2 * 2) * 0.85
    return np.column_stack([x * left, x * right])


def build_events():
    sub_starts = [0.0, 1.42, 4.04, 5.48, 7.40, 9.88, 12.16, 12.92, 16.0, 18.28,
                  20.44, 23.04, 25.56, 28.88, 29.68, 31.84, 34.28, 37.20, 39.56,
                  40.48, 43.76, 47.04, 48.84, 50.92, 52.40, 54.32, 56.12, 57.0, 58.56]
    events = []
    for s in sub_starts:
        events.append((max(0, s + 4 / 30 - PRE), 'ding', f'字幕高亮@{s:.2f}'))
    for s, name in [(5.48, '素材吸附UI'), (9.88, '章节卡'), (22.0, '照片+声音卡'),
                    (37.20, '画质对比卡'), (43.76, '自动剪辑UI'), (52.40, '开头测试卡')]:
        events.append((s - PRE, 'whoosh', name + '滑入'))
    pops = [(6.31, '素材吸附缩略图1'), (6.51, '素材吸附缩略图2'), (6.71, '素材吸附缩略图3'),
            (10.30, '章节卡01落位'), (10.53, '章节卡02落位'), (10.77, '章节卡03落位'),
            (22.42, '原始照片卡落位'), (22.65, '数字人卡落位'),
            (37.62, '干巴巴卡落位'), (37.85, '网感卡落位'),
            (44.56, '字幕行落位'), (44.81, '花字行落位'), (45.06, '音效行落位'),
            (49.37, '价格黑牌落位'), (51.42, '十分钟黑牌落位'),
            (52.82, '开头A落位'), (53.05, '开头B落位'), (53.28, '开头C落位')]
    for s, name in pops:
        events.append((s - PRE, 'pop', name))
    for s in [21.10, 47.50, 51.30]:
        events.append((s - PRE, 'pencil', f'圈注画出@{s:.2f}'))
    for s, name in [(12.16, '01第一条'), (28.88, '02第二条'), (56.12, '03第三条')]:
        events.append((s - PRE, 'thump', '章节切换 ' + name))
    for s, name in [(6.95, '素材吸附选中'), (11.98, '章节卡光标点击'),
                    (43.90, '剪辑完成确认'), (55.10, '开头测试光标点击')]:
        events.append((s - PRE, 'click', name))
    return sorted(events)


def smooth_envelope(x, attack_s=0.005, release_s=0.12):
    """逐样本 attack/release 平滑（分块近似足够且快）。"""
    y = np.empty_like(x)
    a_att = math.exp(-1.0 / (attack_s * SR))
    a_rel = math.exp(-1.0 / (release_s * SR))
    cur = 0.0
    # 降采样到 1kHz 做包络再插值，避免逐样本 Python 循环
    hop = 48
    blocks = x[:len(x) // hop * hop].reshape(-1, hop).max(axis=1)
    env = np.empty_like(blocks)
    for i, v in enumerate(blocks):
        coef = a_att ** hop if v > cur else a_rel ** hop
        cur = coef * cur + (1 - coef) * v
        env[i] = cur
    return np.interp(np.arange(len(x)), np.arange(len(env)) * hop + hop / 2, env)


def main():
    events = build_events()
    samples = {k: load_mono(k) for k in TARGET_PEAK_DB}

    # 抽原样片音轨（纯人声）
    voice_wav = os.path.join(BASE, 'sfx', '_voice_v2.wav')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', os.path.join(BASE, 'sample-60s.mp4'),
                    '-map', '0:a', '-ar', str(SR), '-ac', '2', voice_wav], check=True)
    _, voice = wavfile.read(voice_wav)
    voice = voice.astype(np.float64) / 32768.0
    n = int(DUR * SR)
    voice = np.pad(voice, ((0, max(0, n - len(voice))), (0, 0)))[:n]

    # 音效总线：按目标峰值逐类定增益（相对原版有效峰值抬升）
    bus = np.zeros((n, 2))
    for t, kind, _note in events:
        mono = samples[kind]
        # 当前 mono 峰值对应 wav 峰值+1.41dB（除以0.85），stereo 后再乘0.85回到 wav 峰值
        cur_peak_db = db(np.max(np.abs(mono))) + db(0.85)
        gain = 10 ** ((TARGET_PEAK_DB[kind] - cur_peak_db) / 20)
        x = stereo(mono * gain, PAN[kind])
        a = int(t * SR)
        b = min(n, a + len(x))
        if a < n:
            bus[a:b] += x[:b - a]

    # Sidechain：人声包络控制音效总线，最多闪避 3 dB
    # 人声 RMS 包络 -24 dBFS 起压，-12 dBFS 及以上压满 3 dB
    voice_mono = voice.mean(axis=1)
    # 20ms RMS 包络
    win = int(0.020 * SR)
    power = np.convolve(voice_mono ** 2, np.ones(win) / win, mode='same')
    env_db = 10 * np.log10(np.maximum(power, 1e-12))
    # 平滑增益曲线（attack 快、release 慢的近似：低通后取与原曲线较大压制量）
    reduction_db = np.clip((env_db + 24.0) / 12.0, 0.0, 1.0) * 3.0
    sos = butter(2, 12, btype='lowpass', fs=SR, output='sos')
    reduction_smooth = sosfiltfilt(sos, reduction_db)
    # 保证压制不迟于人声：取两者较大值并封顶 3 dB
    reduction_db = np.clip(np.maximum(reduction_db * 0.85, reduction_smooth), 0.0, 3.0)
    duck_gain = 10 ** (-reduction_db / 20)
    bus_ducked = bus * duck_gain[:, None]

    mix = voice + bus_ducked

    # 限幅：峰值天花板 -1.0 dBFS，前瞻增益包络防削波
    ceiling = 10 ** (-1.1 / 20)  # 预留 AAC 编码过冲，解码峰值仍 ≤ -1.0
    # 前瞻峰值包络：20ms 窗口最大值，保证瞬态峰不漏
    peak_env = maximum_filter1d(np.max(np.abs(mix), axis=1), size=int(0.020 * SR), mode='nearest')
    lim_raw = np.minimum(1.0, ceiling / np.maximum(peak_env, 1e-12))
    # 平滑增益曲线防失真，同时取 min 保证任一样本都不超天花板
    lim_smooth = gaussian_filter1d(lim_raw, sigma=0.002 * SR, mode='nearest')
    lim_gain = np.clip(np.minimum(lim_raw, lim_smooth), 0.0, 1.0)
    mix_limited = mix * lim_gain[:, None]
    # 硬封顶兜底（理论上极少触发）
    mix_limited = np.clip(mix_limited, -ceiling, ceiling)

    mixed_wav = os.path.join(BASE, 'sfx', '_mixed_v2.wav')
    wavfile.write(mixed_wav, SR, (mix_limited * 32767).astype(np.int16))
    out = os.path.join(BASE, 'sample-60s-sfx-v2.mp4')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', os.path.join(BASE, 'sample-60s.mp4'),
                    '-i', mixed_wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '160k', '-ar', str(SR),
                    '-movflags', '+faststart', '-shortest', out], check=True)
    os.remove(voice_wav)
    os.remove(mixed_wav)

    # 测量报告
    def stats(x):
        return db(np.max(np.abs(x))), db(np.sqrt(np.mean(x ** 2)))

    print(f'events={len(events)}')
    print('voice peak/RMS dBFS: %.2f / %.2f' % stats(voice))
    print('sfx bus pre-duck peak/RMS: %.2f / %.2f' % stats(bus))
    print('sfx bus post-duck peak/RMS: %.2f / %.2f' % stats(bus_ducked))
    print('duck reduction max/mean(active>0.1dB): %.2f / %.2f dB' % (
        reduction_db.max(), reduction_db[reduction_db > 0.1].mean()))
    print('limiter max GR: %.2f dB, samples>0.1dB GR: %.2f%%' % (
        -db(lim_gain.min()), 100 * np.mean(lim_gain < 10 ** (-0.1 / 20))))
    print('mix pre-limit peak: %.2f, post-limit peak/RMS: %.2f / %.2f' % (
        db(np.max(np.abs(mix))), *stats(mix_limited)))
    for kind in ['thump', 'pop', 'whoosh', 'click', 'pencil', 'ding']:
        print(f'{kind}: old peak {OLD_PEAK_DB[kind]:.2f} -> target {TARGET_PEAK_DB[kind]:.2f} '
              f'(+{TARGET_PEAK_DB[kind] - OLD_PEAK_DB[kind]:.1f} dB pre-duck)')


if __name__ == '__main__':
    main()
