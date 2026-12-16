"""Single unattended entry point. Pass draft.py arguments, then --audit and optional reviewer settings."""

from pathlib import Path
import sys, subprocess

d = Path(__file__).parent
args = sys.argv[1:]
if len(args) < 2:
    raise SystemExit(
        "pipeline.py MEDIA NEW_FOLDER [draft options] --audit [--strict] [--review label=file.json]"
    )
i = args.index("--audit") if "--audit" in args else len(args)
subprocess.run([sys.executable, str(d / "draft.py"), *args[:i]], check=True)
checks = [
    sys.executable,
    str(d / "verify_draft.py"),
    args[1],
    args[0],
    "--out",
    str(Path(args[1]) / "qa"),
]
for key in ("--start", "--fingers"):
    if key in args[:i]:
        checks.extend([key, args[args.index(key) + 1]])
status = subprocess.call(checks + args[i + 1 :])
page = Path(args[1]) / "review.html"
if (page.parent / "qa/report.html").exists():
    page.write_text(
        page.read_text(encoding="utf8").replace(
            "<h1 id=",
            '<a style="color:#a1edcc;float:right" href="qa/report.html">查看审核报告</a><h1 id=',
            1,
        ),
        encoding="utf8",
    )
sys.exit(status)
