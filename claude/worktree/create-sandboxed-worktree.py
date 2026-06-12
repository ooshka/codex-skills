#!/usr/bin/env python3
"""Create a sandboxed git worktree for a Claude Code agent (and optionally launch one).

Worktrees are created in a central tree (~/projects/worktrees/<repo>/<name>, never
under a repo's .claude/) and seeded with a .claude/settings.local.json that turns on
the OS sandbox, so a Claude Code session started inside can run bash + git commit
hands-off, confined to the worktree.

What the sandboxed agent may reach (network) and write (paths) is defined in
allowlist.json next to this script — edit that file, not this one.

Usage:
  create-sandboxed-worktree.py create <name> [--base <ref>] [--launch "<task>"]
  create-sandboxed-worktree.py launch <worktree-path> "<task>"
  create-sandboxed-worktree.py render <worktree-path>

  create   make the worktree, write its sandbox settings, and optionally launch a
           detached headless agent on <task>, printing how to tail / stop it.
  launch   spawn ANOTHER detached agent in an EXISTING worktree (the supported way to
           run a second/third agent there). Each launch gets its own session id and
           its own per-run log under .claude/agents/, so runs never clobber.
  render   (re)write .claude/settings.local.json for an EXISTING worktree from the
           current allowlist.json — use after editing the allowlist.

  --base   <ref>     branch the worktree from <ref> (default: origin's default branch).
  --launch "<task>"  spawn a detached, sandboxed, no-prompt agent on <task>.

Env overrides: WORKTREE_BASE (where worktrees live), WORKTREE_ALLOWLIST (allowlist path).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

SCRIPT = Path(__file__).resolve()
SCRIPT_DIR = SCRIPT.parent


def die(msg: str, code: int = 1):
    print(f"error: {msg}", file=sys.stderr)
    raise SystemExit(code)


# --------------------------------------------------------------------------- #
# git helpers
# --------------------------------------------------------------------------- #

def git_out(args, cwd=None) -> str:
    """Run a git command, return stripped stdout (raises CalledProcessError on failure)."""
    r = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return r.stdout.strip()


def git_run(args, cwd=None):
    """Run a git command, letting it write to the terminal (raises on failure)."""
    subprocess.run(["git", *args], cwd=cwd, check=True)


def git_try(args, cwd=None):
    """Run a git command; return stripped stdout, or None if it failed."""
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def shared_git_dir(cwd: Path) -> Path:
    """Absolute path to the repo's shared .git dir (works from any linked worktree)."""
    p = Path(git_out(["rev-parse", "--git-common-dir"], cwd=cwd))
    if not p.is_absolute():
        p = cwd / p
    return p.resolve()


# --------------------------------------------------------------------------- #
# sandbox settings 
# --------------------------------------------------------------------------- #

def load_allowlist() -> dict:
    p = Path(os.environ.get("WORKTREE_ALLOWLIST", SCRIPT_DIR / "allowlist.json"))
    if not p.is_file():
        die(f"allowlist not found: {p}")
    with open(p) as f:
        return json.load(f)


def build_settings(git_dir: str, allow: dict) -> dict:
    """Combine the allowlist + shared .git path into the sandbox settings dict."""
    network = {"allowedDomains": allow.get("network", [])}
    denied = allow.get("deny", [])
    if denied:
        # Explicit denials (e.g. an MKS host) win over any allow match.
        network["deniedDomains"] = denied
    settings = {
        "sandbox": {
            "enabled": True,
            "autoAllowBashIfSandboxed": True,
            "allowUnsandboxedCommands": False,
            "filesystem": {
                # "." = the worktree (project root); the shared .git so commits work.
                "allowWrite": [".", git_dir] + allow.get("write", []),
                "denyWrite": [git_dir + "/hooks", git_dir + "/config"],
            },
            "network": network,
        }
    }
    # Environment exported into the session. Unlike allowWrite paths (which the
    # sandbox expands), env values are literal, so expand a leading ~ to an
    # absolute path here (e.g. GRADLE_USER_HOME -> a creds-free Gradle home).
    env = allow.get("env")
    if env:
        settings["env"] = {k: os.path.expanduser(v) for k, v in env.items()}
    return settings


def write_settings(wt_path: Path, git_dir: Path, allow: dict) -> Path:
    out = wt_path / ".claude" / "settings.local.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as f:
        json.dump(build_settings(str(git_dir), allow), f, indent=2)
        f.write("\n")
    return out


# --------------------------------------------------------------------------- #
# agent launch
# --------------------------------------------------------------------------- #

def new_session_id() -> str:
    """A fresh, unique session id for one launch.

    Earlier versions derived a UUIDv5 from the worktree *path* so the id was
    reconstructable. But that made it single-use: `claude --session-id` rejects an id
    that already exists, so a *second* agent in the same worktree was forced onto a
    different id while the breadcrumb kept pointing at the first (now-dead) run — the
    monitor then showed a stale pid and the wrong log. The breadcrumb is the source of
    truth for stop/tail anyway (we write the id there), so a fresh id per run is both
    simpler and correct.
    """
    return str(uuid.uuid4())


def run_log_path(wt_path: Path, sid: str) -> Path:
    """Per-run stream-json log under .claude/agents/, named <UTC-timestamp>-<shortid>.

    One file per launch (never a shared, appended-to agent.log), so concurrent or
    sequential runs never clobber/interleave and each run is analysable on its own.
    The timestamp prefix makes the dir sort chronologically.
    """
    logdir = wt_path / ".claude" / "agents"
    logdir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return logdir / f"{ts}-{sid[:8]}.log"


def start_agent(wt_path: Path, task: str) -> tuple[str, Path, int]:
    """Mint a fresh session id + per-run log, refresh the breadcrumb, spawn the agent.

    Rewriting the breadcrumb on every launch is what keeps the monitor (hive) tracking
    the *current* agent instead of a stale one. Returns (session_id, log, pid).
    """
    sid = new_session_id()
    log = run_log_path(wt_path, sid)
    pid = launch_agent(wt_path, task, sid, log)
    write_breadcrumb(wt_path, sid, log, pid)
    return sid, log, pid


def launch_agent(wt_path: Path, task: str, sid: str, log: Path) -> int:
    """Spawn a detached, sandboxed, no-prompt headless agent; return its pid.

    The bwrap sandbox (from the worktree's settings) is the containment boundary;
    --dangerously-skip-permissions only removes prompts so an unattended run never
    blocks on one. stream-json (requires --verbose in -p mode) writes one JSON event
    per line as the run progresses, so the log can be consumed live instead of
    buffering until completion; rendering the stream is left to the consumer.

    start_new_session=True puts the child in its own session (like nohup), so it
    survives this launcher exiting.
    """
    log_fh = open(log, "ab")
    try:
        proc = subprocess.Popen(
            ["claude", "-p", task,
             "--session-id", sid,
             "--output-format", "stream-json", "--verbose",
             "--dangerously-skip-permissions"],
            cwd=str(wt_path),
            stdin=subprocess.DEVNULL,
            stdout=log_fh,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    finally:
        log_fh.close()
    return proc.pid


def write_breadcrumb(wt_path: Path, sid: str, log: Path, pid: int):
    (wt_path / ".claude" / "agent-session").write_text(
        f"session_id={sid}\n"
        f"log={log}\n"
        f"pid={pid}\n"
        "# pid is the launched agent's process id; a monitor checks liveness by\n"
        "# reading /proc/<pid>/cmdline for the session id (exact, no pgrep scan).\n"
        "# log is newline-delimited stream-json (claude -p --output-format stream-json)\n"
        f'# tail:  tail -f "{log}"\n'
        f"# stop:  pkill -f {sid}\n"
        "# Do NOT attach to the running agent (claude --resume): two clients on one\n"
        "# session corrupts the interactive session. Stop it first, then start fresh.\n"
    )


# --------------------------------------------------------------------------- #
# commands
# --------------------------------------------------------------------------- #

def cmd_create(args):
    allow = load_allowlist()
    git_dir = shared_git_dir(Path.cwd())
    repo_name = git_dir.parent.name

    # Base ref: explicit --base, else origin's default branch (fresh), else HEAD.
    base_ref = args.base or git_try(["symbolic-ref", "--short", "refs/remotes/origin/HEAD"]) or "HEAD"

    wt_base = Path(os.environ.get("WORKTREE_BASE", Path.home() / "projects" / "worktrees"))
    wt_path = wt_base / repo_name / args.name
    branch = f"wt/{args.name}"

    if wt_path.exists():
        die(f"{wt_path} already exists")

    wt_path.parent.mkdir(parents=True, exist_ok=True)
    git_run(["worktree", "add", "-b", branch, str(wt_path), base_ref])

    write_settings(wt_path, git_dir, allow)
    net_summary = ", ".join(allow.get("network", []))

    if args.launch:
        sid, log, pid = start_agent(wt_path, args.launch)
        print(launch_banner(wt_path, branch, base_ref, sid, log, pid, net_summary))
    else:
        print(f"""
OK  Sandboxed worktree created.
    path:    {wt_path}
    branch:  {branch}  (base: {base_ref})
    network: {net_summary}

Start interactively:   cd "{wt_path}" && claude
Launch an agent here:  python3 "{SCRIPT}" launch "{wt_path}" "<task>"
  (run it again for a second/third agent — each gets its own session id and its own
   per-run log under .claude/agents/, so runs never clobber.)""")


def launch_banner(wt_path: Path, branch: str, base_ref: str | None,
                  sid: str, log: Path, pid: int, net_summary: str) -> str:
    base = f"  (base: {base_ref})" if base_ref else ""
    return f"""
OK  Detached agent launched in the worktree.
    path:    {wt_path}
    branch:  {branch}{base}
    session: {sid}
    log:     {log}  (newline-delimited stream-json; pid {pid})
    network: {net_summary}

Tail:  tail -f "{log}"
Stop:  pkill -f "{sid}"   # SIGTERM the headless agent (and its sandbox helpers)

Run another agent here:  python3 "{SCRIPT}" launch "{wt_path}" "<task>"
Do NOT attach to a running agent (claude --resume on its session id): that puts two
clients on one conversation and corrupts the interactive session. Stop it first."""


def cmd_launch(args):
    wt_path = Path(args.worktree).resolve()
    if not wt_path.is_dir():
        die(f"not a worktree: {wt_path}")
    if not (wt_path / ".claude").is_dir():
        die(f"{wt_path} has no .claude (not a sandboxed worktree?) — run `create` first.")
    # Confirm it's a git worktree (so the agent's git commits land somewhere sane).
    if git_try(["rev-parse", "--is-inside-work-tree"], cwd=wt_path) != "true":
        die(f"{wt_path} is not a git worktree — run `create` first.")
    branch = git_try(["symbolic-ref", "--short", "HEAD"], cwd=wt_path) or "?"
    # Informational only; the worktree's settings are already rendered, so don't
    # hard-fail a relaunch just because the allowlist isn't where we expect.
    try:
        net_summary = ", ".join(load_allowlist().get("network", []))
    except SystemExit:
        net_summary = "(see .claude/settings.local.json)"
    sid, log, pid = start_agent(wt_path, args.task)
    print(launch_banner(wt_path, branch, None, sid, log, pid, net_summary))


def cmd_render(args):
    wt_path = Path(args.worktree).resolve()
    if not wt_path.is_dir():
        die(f"not a directory: {wt_path}")
    allow = load_allowlist()
    out = write_settings(wt_path, shared_git_dir(wt_path), allow)
    print(f"wrote {out}")


def main():
    parser = argparse.ArgumentParser(
        description="Create a sandboxed git worktree for a Claude Code agent.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_create = sub.add_parser("create", help="create a worktree (optionally launch an agent)")
    p_create.add_argument("name", help="worktree name (-> branch wt/<name>)")
    p_create.add_argument("--base", help="branch from <ref> (default: origin's default branch)")
    p_create.add_argument("--launch", metavar="TASK", help="spawn a detached headless agent on TASK")
    p_create.set_defaults(func=cmd_create)

    p_launch = sub.add_parser("launch", help="spawn another agent in an existing worktree")
    p_launch.add_argument("worktree", help="path to the existing worktree")
    p_launch.add_argument("task", help="the task for the detached headless agent")
    p_launch.set_defaults(func=cmd_launch)

    p_render = sub.add_parser("render", help="rewrite settings.local.json for an existing worktree")
    p_render.add_argument("worktree", help="path to the existing worktree")
    p_render.set_defaults(func=cmd_render)

    args = parser.parse_args()
    try:
        args.func(args)
    except subprocess.CalledProcessError as e:
        if e.stderr:
            sys.stderr.write(e.stderr)
        die(f"command failed: {' '.join(e.cmd)}", e.returncode or 1)


if __name__ == "__main__":
    main()
