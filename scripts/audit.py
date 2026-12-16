from pathlib import Path
import csv, numpy as np


def audit(x, y, sr, rows, T, a):
    def features(z):
        hist = []
        env = []
        for k in range(0, len(z), sr // 10):
            w = z[max(0, k - sr // 20) : k + sr * 3 // 20]
            env.append(round(float(np.sqrt(np.mean(w * w))), 5))
            fft = abs(np.fft.rfft(w * np.hanning(len(w)), 8192))
            hist.append([max(fft[j - 1 : j + 2]) for j in centers])
        return np.array(hist), np.array(env)

    centers = np.rint(440 * 2 ** ((np.arange(30, 94) - 69) / 12) * 8192 / sr).astype(
        int
    )
    originals, wa = features(x)
    renders, wb = features(y)

    def scaled(w):
        return np.clip(w / (np.percentile(w, 98) + 1e-8), 0, 1).round(3).tolist()

    def fit(u, v):
        return float(u @ v / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-10))

    bars = []
    for i in range(0, len(wa), 10):
        U, V = [z[i : i + 10].mean(0) for z in [originals, renders]]
        bars.append(
            [round(fit(U, V) * 100), int(U.argmax() + 30), int(V.argmax() + 30)]
        )
    fingers = []
    if a.fingers:
        for row in csv.DictReader(a.fingers.open()):
            if row["finger"] in ("1", "2", "3", "4") and float(row["inliers"]) >= 8:
                fingers.append(
                    [
                        float(row["time"]) - a.start,
                        int(row["finger"]),
                        float(row["fret_float"]),
                        float(row["string_float"]),
                    ]
                )
    fingers = np.array(fingers).reshape(-1, 4)
    names = "C Db D Eb E F Gb G Ab A Bb B".split()
    types = {
        "": (0, 4, 7),
        "m": (0, 3, 7),
        "sus2": (0, 2, 7),
        "sus4": (0, 5, 7),
        "7": (0, 4, 7, 10),
        "m7": (0, 3, 7, 10),
        "maj7": (0, 4, 7, 11),
    }
    shapes = [
        (r, typ, {(r + i) % 12 for i in intervals})
        for r in range(12)
        for typ, intervals in types.items()
    ]
    info = []
    for ix, (t, u, s, f, p, l, v, h) in enumerate(rows):
        j = min(len(wa) - 1, round(t * 10))
        U = originals[j : j + 2].max(0)
        q = p - 30
        support = (
            round(100 * min(1, U[q] / (0.6 * U.max() + 1e-8))) if 0 <= q < len(U) else 0
        )
        nearby = [
            n
            for n in rows[max(0, ix - 24) : ix + 25]
            if t - 1.1 <= n[0] <= t + 1.1 and n[0] != t or (n[0] == t and n[2] != s)
        ]
        chroma = np.zeros(12)
        for n in nearby:
            chroma[n[4] % 12] += (2 if n[5] == 2 else 1) * max(
                0.1, 1 - abs(n[0] - t) / 1.25
            )
        bass = [n for n in nearby if n[5] == 2]
        root = min(bass, key=lambda n: abs(n[0] - t))[4] % 12 if bass else -1
        r, typ, pcs = max(
            shapes,
            key=lambda z: (
                sum(chroma[k] for k in z[2])
                + 0.3 * chroma[z[0]]
                + 0.6 * (z[0] == root)
                - 0.4 * len(z[2])
            ),
        )
        chord = names[r] + typ if sum(chroma > 0) >= 3 else "?"
        marked = chord != "?" and p % 12 not in pcs
        win = fingers[abs(fingers[:, 0] - t) < 0.125]
        options = []
        for i, m in enumerate(T, 1):
            g = p - m - a.capo
            if h and i == s:
                g = f
            if not 0 <= g <= 22 - a.capo:
                continue
            vi = 0
            finger = 0
            if len(win) and g:
                d = ((win[:, 2] - (g - 0.4)) / 1.05) ** 2 + (
                    (win[:, 3] - i) / 0.95
                ) ** 2
                vote = np.exp(-d / 2) * np.exp(-abs(win[:, 0] - t) * 4)
                votes = [
                    sum(vote[win[:, 1] == z]) / max(1, (win[:, 1] == z).sum())
                    for z in range(1, 5)
                ]
                vi = max(votes)
                finger = int(np.argmax(votes) + 1) if vi > 0.25 else 0
            other = [n for n in nearby if abs(t - n[0]) < 0.075]
            collision = any(
                n[2] == i or (g and n[3] and abs(g - n[3]) > 4) for n in other
            )
            context = [n[3] for n in nearby if n[3]]
            cost = abs(g - np.median(context)) if context and g else 0
            value = round(
                100
                * (0.42 * np.exp(-cost / 5) + 0.52 * vi + 0.06 * (g == 0))
                * (0.12 if collision else 1)
            )
            options.append([int(value), i, g, finger, round(vi * 100)])
        options.sort(reverse=True)
        info.append([support, chord, bool(marked), options[:3], bool(len(win))])
    with (a.out / "audit.csv").open("w", newline="", encoding="utf-8-sig") as file:
        w = csv.writer(file)
        w.writerow(
            [
                "秒",
                "音高频峰支持分",
                "和弦假设",
                "和弦外待查",
                "候选 [排序分,弦,品,指号或0未知,视觉分]",
                "有手部数据",
            ]
        )
        for n, z in zip(rows, info):
            w.writerow([n[0], *z])
    return dict(wa=scaled(wa), wb=scaled(wb), bars=bars, info=info)
