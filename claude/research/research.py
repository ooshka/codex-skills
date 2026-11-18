#!/usr/bin/env python3
"""Bookkeeping for the `research` skill: report lifecycle, main-branch checkouts,
and completion notifications.

Usage:
  research.py start <slug> --question "<text>"
  research.py checkout <repo-path> <dest-root>
  research.py finish <report-dir> --status done|failed [--summary "<one line>"]
  research.py cleanup <dest-root>
  research.py notify            # Stop hook; reads hook JSON on stdin
  research.py list

  start     create <reports>/<YYYY-MM-DD>-<slug>/REPORT.md with status: running and
            print the report dir.
  checkout  fetch <repo-path> and add a detached worktree of origin's default branch
            under <dest-root>/<repo-name>; print the path and commit. The user's
            checkout and branches are never touched.
  finish    set status, finished time, and summary in REPORT.md frontmatter.
  cleanup   remove every worktree created under <dest-root> by `checkout`.
  notify    toast every finished report not yet notified, then mark it notified.
  list      show every report with its status.

Env: RESEARCH_REPORTS (default ~/projects/reports).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPORTS = Path(
    __import__("os").environ.get("RESEARCH_REPORTS", "~/projects/reports")
).expanduser()
TOAST_PS1 = Path(__file__).resolve().parent / "toast.ps1"
CHECKOUTS_FILE = ".research-checkouts.json"
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.S)


def now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def git(*args: str, cwd: Path | None = None) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


def read_meta(report: Path) -> tuple[dict[str, str], str]:
    text = report.read_text()
    m = FRONTMATTER.match(text)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip()
    return meta, text[m.end():]


def write_meta(report: Path, meta: dict[str, str], body: str) -> None:
    lines = "\n".join(f"{k}: {v}" for k, v in meta.items())
    report.write_text(f"---\n{lines}\n---\n{body}")


def cmd_start(a: argparse.Namespace) -> None:
    slug = re.sub(r"[^a-z0-9]+", "-", a.slug.lower()).strip("-")
    d = REPORTS / f"{datetime.now():%Y-%m-%d}-{slug}"
    if d.exists():
        sys.exit(f"report dir already exists: {d}")
    (d / "evidence").mkdir(parents=True)
    meta = {
        "status": "running",
        "question": json.dumps(a.question),
        "started": now(),
        "finished": "",
        "notified": "false",
        "summary": "",
    }
    write_meta(d / "REPORT.md", meta, f"\n# {a.slug}\n\n_In progress._\n")
    if not (REPORTS / ".git").exists():
        subprocess.run(["git", "init", "-q", str(REPORTS)], check=True)
    print(d)


def cmd_checkout(a: argparse.Namespace) -> None:
    repo = Path(a.repo).expanduser().resolve()
    dest_root = Path(a.dest_root).expanduser().resolve()
    git("fetch", "--quiet", "origin", cwd=repo)
    head = git("symbolic-ref", "--short", "refs/remotes/origin/HEAD", cwd=repo)
    dest = dest_root / repo.name
    if not dest.exists():
        dest_root.mkdir(parents=True, exist_ok=True)
        git("worktree", "add", "--detach", "--quiet", str(dest), head, cwd=repo)
        record = dest_root / CHECKOUTS_FILE
        entries = json.loads(record.read_text()) if record.exists() else []
        entries.append({"repo": str(repo), "path": str(dest)})
        record.write_text(json.dumps(entries, indent=2))
    sha = git("rev-parse", "--short", "HEAD", cwd=dest)
    print(f"{dest}\t{head}\t{sha}")


def cmd_cleanup(a: argparse.Namespace) -> None:
    dest_root = Path(a.dest_root).expanduser().resolve()
    record = dest_root / CHECKOUTS_FILE
    if not record.exists():
        return
    for e in json.loads(record.read_text()):
        subprocess.run(
            ["git", "worktree", "remove", "--force", e["path"]],
            cwd=e["repo"], capture_output=True,
        )
        print(f"removed {e['path']}")
    record.unlink()


def cmd_finish(a: argparse.Namespace) -> None:
    report = Path(a.report_dir).expanduser() / "REPORT.md"
    meta, body = read_meta(report)
    meta["status"] = a.status
    meta["finished"] = now()
    if a.summary:
        meta["summary"] = json.dumps(a.summary)
    write_meta(report, meta, body)
    print(f"{report}: {a.status}")


def toast(title: str, body: str) -> None:
    ps = shutil.which("powershell.exe")
    if not ps:
        print("\a", end="", file=sys.stderr)
        return
    script = subprocess.run(
        ["wslpath", "-w", str(TOAST_PS1)], capture_output=True, text=True
    ).stdout.strip()
    subprocess.run(
        [ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script,
         "-Title", title, "-Body", body],
        capture_output=True, timeout=30,
    )


def cmd_notify(_: argparse.Namespace) -> None:
    try:
        json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        pass
    for report in sorted(REPORTS.glob("*/REPORT.md")):
        meta, body = read_meta(report)
        if meta.get("status") not in ("done", "failed") or meta.get("notified") == "true":
            continue
        summary = json.loads(meta["summary"]) if meta.get("summary") else str(report.parent)
        toast(f"Research {meta['status']}: {report.parent.name}", summary)
        meta["notified"] = "true"
        write_meta(report, meta, body)


def cmd_list(_: argparse.Namespace) -> None:
    for report in sorted(REPORTS.glob("*/REPORT.md")):
        meta, _ = read_meta(report)
        print(f"{meta.get('status', '?'):8} {report.parent}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start"); s.add_argument("slug"); s.add_argument("--question", required=True)
    s = sub.add_parser("checkout"); s.add_argument("repo"); s.add_argument("dest_root")
    s = sub.add_parser("finish"); s.add_argument("report_dir")
    s.add_argument("--status", choices=["done", "failed"], required=True); s.add_argument("--summary")
    s = sub.add_parser("cleanup"); s.add_argument("dest_root")
    sub.add_parser("notify"); sub.add_parser("list")
    a = p.parse_args()
    {"start": cmd_start, "checkout": cmd_checkout, "finish": cmd_finish,
     "cleanup": cmd_cleanup, "notify": cmd_notify, "list": cmd_list}[a.cmd](a)


if __name__ == "__main__":
    main()
