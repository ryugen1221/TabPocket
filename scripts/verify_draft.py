"""Independent, read-only review of GP5 plus performance data. No network."""

import os, argparse, csv, json, hashlib, subprocess, sys, html, collections, math
from pathlib import Path
import numpy as np
import guitarpro as gp
from scipy.io.wavfile import read
from scipy.signal import find_peaks


def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def run():
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("media", type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--start", type=float, default=0)
    p.add_argument(
        "--review", action="append", default=[], help="label=local-json-path"
    )
    p.add_argument("--fingers", type=Path)
    p.add_argument("--strict", action="store_true")
    a = p.parse_args()
    root = a.folder
    out = a.out
    if out.exists() and any(out.iterdir()):
        p.error("Choose a new review folder")
    out.mkdir(exist_ok=True, parents=True)
    files = [root / n for n in ["notes.csv", "draft.gp5", "draft.wav"]]
    rows = list(csv.DictReader(files[0].open(encoding="utf-8-sig")))
    song = gp.parse(str(files[1]))
    tr = song.tracks[0]
    tuning = [n.value + tr.offset for n in tr.strings]
    sr, y = read(files[2])
    y = y.astype(float) / 32768
    x = (
        np.frombuffer(
            subprocess.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-nostdin",
                    "-ss",
                    str(a.start),
                    "-i",
                    str(a.media.resolve()),
                    "-t",
                    str(len(y) / sr),
                    "-ac",
                    "1",
                    "-ar",
                    str(sr),
                    "-f",
                    "s16le",
                    "-",
                ]
            ),
            dtype="<i2",
        )
        / 32768
    )
    issues = []
    visual = []
    stats = []
    source = []

    def flag(kind, t, why, block=False):
        issues.append(
            dict(
                level="阻断" if block else "复听", kind=kind, time=round(t, 3), note=why
            )
        )

    if abs(len(x) - len(y)) > 0.03 * sr:
        flag("长度", 0, "回放与源片段长度不同", True)
    actual = collections.Counter()
    for m in tr.measures:
        seen = set()
        for l, v in enumerate(m.voices, 1):
            if sum(b.duration.time for b in v.beats) != m.header.length:
                flag(
                    "节拍",
                    (m.start - 960) / 960 * 60 / song.tempo,
                    "声部时值错误",
                    True,
                )
            for b in v.beats:
                for n in b.notes:
                    if n.type != gp.models.NoteType.normal:
                        continue
                    tick = b.start - 960
                    t = tick / 960 * 60 / song.tempo
                    if (tick, n.string) in seen:
                        flag("同弦", t, "两个声部在同一弦同时起音", True)
                    seen.add((tick, n.string))
                    tech = {
                        None: "",
                        gp.models.NaturalHarmonic: "NH",
                        gp.models.ArtificialHarmonic: "AH",
                    }.get(
                        type(n.effect.harmonic) if n.effect.harmonic else None, "other"
                    )
                    actual[tick, l, n.string, n.value, tech] += 1
    resolution = (
        int((root / "grid.txt").read_text()) if (root / "grid.txt").exists() else 16
    )
    if resolution not in [16, 32, 64]:
        raise ValueError("Invalid grid")
    expected = collections.Counter()
    ends = {}
    pool = []
    pairs = []

    def tone(z, t, pitch):
        i = round(t * sr)
        w = z[i : i + round(0.17 * sr)]
        if len(w) < sr * 0.045:
            return 0.0
        spec = abs(np.fft.rfft(w * np.hanning(len(w)), 16384))
        hz = 440 * 2 ** ((pitch - 69) / 12)
        peaks = find_peaks(spec)[0]
        freq = peaks * sr / 16384
        selected = peaks[(freq >= hz * 0.975) & (freq <= hz * 1.025)]
        return float(max(spec[selected], default=0) / (max(spec[48:1200]) + 1e-8))

    for n in rows:
        t = float(n["start"])
        u = float(n["end"])
        s, f, pitch, l = [int(n[k]) for k in ["string", "fret", "midi", "voice"]]
        tech = n["tech"]
        expected[
            round(t * song.tempo * resolution / 240) * (3840 // resolution),
            l,
            s,
            f,
            tech,
        ] += 1
        if not 0 <= t < u <= len(y) / sr + 0.001 or ends.get(s, 0) > t + 0.001:
            flag("时值", t, "音符越界或与同弦前音重叠", True)
        ends[s] = u
        if not tech and tuning[s - 1] + f != pitch:
            flag("弦品", t, "弦品无法产生记录音高", True)
        if tech:
            flag("泛音", t, f"{s}弦{f}品 {tech}，需核对轻触与实按")
        pool = [(tt, ff) for tt, ff in pool if t - tt < 0.06]
        if f and any(abs(ff - f) > 4 for tt, ff in pool):
            flag("跨度", t, "60 ms 内起音跨度超过 4 品，核查快速换把或误音")
        if f:
            pool.append((t, f))
        src = tone(x, t, pitch)
        syn = tone(y, t, pitch)
        if src < 0.085 and syn >= 0.18:
            flag("音高", t, f"{s}弦{f}品，回放频峰明显但原音证据弱")
        pairs.append((t, s, f, pitch, l, round(src, 3), round(syn, 3)))
    for delta, reason in [
        (expected - actual, "漏写或位置改变"),
        (actual - expected, "多写或位置改变"),
    ]:
        for (tick, l, s, f, h), cnt in delta.items():
            flag(
                "工程回读",
                tick / 960 * 60 / song.tempo,
                f"{reason}：声部{l}，{s}弦{f}品 {h} ×{cnt}",
                True,
            )
    finger = set()
    if a.fingers:
        for r in csv.DictReader(a.fingers.open()):
            if r["finger"] in ["1", "2", "3", "4"]:
                finger.add(round((float(r["time"]) - a.start) * 30))
    covered = sum(
        any(
            abs(round(t * 30) - k) <= 2
            for k in range(round(t * 30) - 2, round(t * 30) + 3)
            if k in finger
        )
        for t, *_ in pairs
    )
    for spec in a.review:
        label, path = spec.split("=", 1)
        path = Path(path)
        entries = json.loads(path.read_text(encoding="utf-8-sig"))
        source.append([label, digest(path)])
        for v in entries:
            t = float(v["time"]) - a.start
            low, hi, conf = [float(v[k]) for k in ["low", "high", "confidence"]]
            if not (0 <= low <= hi <= 30 and 0 <= conf <= 1 and math.isfinite(t)):
                raise ValueError("Invalid reviewer evidence")
            cand = [r for r in pairs if abs(r[0] - t) < 0.08 and r[2] > 0]
            status = (
                "无可比实按音"
                if not cand
                else "区间冲突"
                if any(not low <= r[2] <= hi for r in cand)
                else "区间相容"
            )
            if conf == 0:
                status = "不可见"
            if status == "区间冲突":
                flag("盲审", t, f"{label} 观察 {low:g}–{hi:g} 品，谱面含区间外实按音")
            visual.append(
                [
                    label,
                    round(t, 3),
                    status,
                    low,
                    hi,
                    conf,
                    str(v["note"]),
                    [(r[1], r[2]) for r in cand],
                ]
            )
    issues.sort(key=lambda q: (q["level"] != "阻断", q["time"]))
    blocks = sum(i["level"] == "阻断" for i in issues)
    verdict = "阻断，修订后重跑" if blocks else "结构回读通过，待音乐复核"
    result = dict(
        status=verdict,
        source_sha256=digest(a.media),
        files={f.name: digest(f) for f in files},
        events=len(rows),
        gp_attacks=sum(actual.values()),
        hand_window_events=covered,
        blind_sources=source,
        blind=visual,
        blockers=blocks,
        counts=dict(collections.Counter(q["kind"] for q in issues)),
        issues=issues,
    )
    (out / "report.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
    )
    with (out / "peaks.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow("time string fret pitch voice source_peak rendered_peak".split())
        w.writerows(pairs)
    esc = lambda z: html.escape(str(z))

    def table(headers, records):
        return (
            "<table><tr>"
            + "".join("<th>" + esc(j) + "</th>" for j in headers)
            + "</tr>"
            + "".join(
                "<tr>" + "".join("<td>" + esc(j) + "</td>" for j in r) + "</tr>"
                for r in records
            )
            + "</table>"
        )

    content = "<meta charset=utf-8><title>扒谱审核</title><style>body{background:#f7f6f0;color:#193f45;font:16px/1.7 system-ui;margin:4% auto;padding:0 4%;max-width:1100px}table{border-collapse:collapse;width:100%}th,td{padding:8px;border-bottom:1px solid #bdd0ca;text-align:left}th{background:#20484b;color:white}a{color:#087969}b{color:#ac5327}</style>"
    content += f"<h1>扒谱审核 · {verdict}</h1><p>事件 {len(rows)}　GP5 起音 {sum(actual.values())}　手部数据邻近 {covered}　结构阻断 {blocks}</p>"
    if (root / "review.html").exists():
        content += (
            '<a href="'
            + esc(Path(os.path.relpath(root / "review.html", out)).as_posix())
            + '">打开试听工作台</a>'
        )
    content += "<h2>独立盲审</h2>观察区间相容只能支持把位。无法据此确认按弦、指号、泛音或力度。自评分由审阅者提供。"
    content += (
        table(
            ["来源", "秒", "结果", "最低品", "最高品", "自评", "观察", "谱面弦品"],
            visual,
        )
        if visual
        else "<p>尚未导入。</p>"
    )
    content += (
        "<h2>待办</h2>频峰较弱可能来自遮蔽或起音错位，先听后改。按空弦及泛音规则之外的跨度只作提示。"
        + table(["级别", "类别", "秒", "复核原因"], [list(i.values()) for i in issues])
    )
    (out / "report.html").write_text(content, encoding="utf8")
    print(len(rows), sum(actual.values()), blocks, covered, result["counts"])
    if blocks or (a.strict and issues):
        sys.exit(2)


if __name__ == "__main__":
    run()
