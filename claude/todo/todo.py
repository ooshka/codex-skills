#!/usr/bin/env python3
"""Global todo list store.

Items are grouped into p1/p2/p3 priority buckets (p1 highest); within a bucket the
order is set by hand. Dates (snooze, archive queries) are ISO YYYY-MM-DD; the
skill resolves natural-language dates before calling this script.

Data lives in $TODO_FILE (default ~/.todo/todo.json) and is shared by every
session regardless of working directory.
"""
import argparse
import json
import os
import re
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path

TODO_FILE = Path(os.environ.get("TODO_FILE", Path.home() / ".todo" / "todo.json"))
ORG_AREAS = Path(os.environ.get("ORG_AREAS", Path.home() / "projects" / "org" / "graph" / "areas"))
PRIORITIES = ["p1", "p2", "p3"]


def load():
    if not TODO_FILE.exists():
        return {"next_id": 1, "items": [], "archive": []}
    return json.loads(TODO_FILE.read_text())


def save(db):
    TODO_FILE.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=TODO_FILE.parent, suffix=".tmp")
    with os.fdopen(fd, "w") as f:
        json.dump(db, f, indent=2)
    os.replace(tmp, TODO_FILE)


def today():
    return date.today().isoformat()


def iso_date(s):
    if s in ("", "none"):
        return None
    try:
        return date.fromisoformat(s).isoformat()
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected YYYY-MM-DD or 'none', got {s!r}")


def areas():
    """Area slugs and titles from the org knowledge graph."""
    out = {}
    if ORG_AREAS.is_dir():
        for p in sorted(ORG_AREAS.glob("*.md")):
            m = re.search(r"^title:\s*(.+)$", p.read_text(), re.M)
            out[p.stem] = m.group(1).strip() if m else p.stem
    return out


def check_area(a):
    if a is None or a == "none":
        return None
    known = areas()
    if known and a not in known:
        sys.exit(f"unknown area {a!r}; known areas: {', '.join(known)}")
    return a


def find(db, item_id):
    for it in db["items"]:
        if it["id"] == item_id:
            return it
    sys.exit(f"no active item with id {item_id}")


def bucket(db, prio):
    """Active items of one priority in their manual order. The order of
    db["items"] is the order within each bucket."""
    return [i for i in db["items"] if i["priority"] == prio]


def snoozed(it):
    return bool(it.get("snooze_until")) and it["snooze_until"] > today()


def place(db, it, index=None):
    """Put `it` at `index` (0-based, clamped) within its priority bucket; None means last."""
    if it in db["items"]:
        db["items"].remove(it)
    peers = bucket(db, it["priority"])
    if index is None or index >= len(peers):
        anchor = peers[-1] if peers else None
        pos = db["items"].index(anchor) + 1 if anchor else len(db["items"])
    else:
        pos = db["items"].index(peers[max(index, 0)])
    db["items"].insert(pos, it)


RULE_WIDTH = 60


def fmt(it):
    """One item: a headline row, then detail rows indented under the title."""
    prefix = "  "
    ident = f"{it['id']:>3}"
    area = f"  [{it['area']}]" if it.get("area") else ""
    lines = [f"{prefix}{ident}  {it['title']}{area}"]
    pad = " " * (len(prefix) + len(ident) + 2)
    if snoozed(it):
        lines.append(f"{pad}\u23f8 snoozed until {it['snooze_until']}")
    for link in it.get("links", []):
        lines.append(f"{pad}\u2197 {link}")
    for n in it.get("notes", []):
        lines.append(f"{pad}\u2022 {n['text']}  ({n['date']})")
    if it.get("status"):
        mark = "\u2713" if it["status"] == "done" else "\u2717"
        reason = f": {it['reason']}" if it.get("reason") else ""
        lines.append(f"{pad}{mark} {it['status']} {it['closed']}{reason}")
    return "\n".join(lines)


def heading(label, count):
    text = f"\u2500\u2500 {label} ({count}) "
    return text + "\u2500" * max(RULE_WIDTH - len(text), 0)


def cmd_list(db, a):
    shown = 0
    hidden = 0
    blocks = []
    for prio in PRIORITIES:
        items = [i for i in bucket(db, prio) if a.all or not snoozed(i)]
        if a.area:
            items = [i for i in items if i.get("area") == a.area]
        room = len(items) if a.all else max(a.limit - shown, 0)
        hidden += max(len(items) - room, 0)
        visible = items[:room]
        if not visible:
            continue
        rows = [heading(prio.upper(), len(items))]
        for it in visible:
            rows.append(fmt(it))
        blocks.append("\n".join(rows))
        shown += len(visible)
    print("\n\n".join(blocks) if blocks else "No active items.")
    n_snoozed = sum(1 for i in db["items"] if snoozed(i))
    extra = []
    if hidden:
        extra.append(f"{hidden} more not shown")
    if n_snoozed and not a.all:
        extra.append(f"{n_snoozed} snoozed")
    if extra:
        print(f"\n({'; '.join(extra)}; use list --all)")


def cmd_add(db, a):
    it = {
        "id": db["next_id"],
        "title": a.title,
        "priority": a.priority,
        "area": check_area(a.area),
        "links": a.link or [],
        "notes": [],
        "created": datetime.now().isoformat(timespec="seconds"),
    }
    db["next_id"] += 1
    place(db, it, 0 if a.top else None)
    save(db)
    print("Added:\n" + fmt(it))


def cmd_edit(db, a):
    it = find(db, a.id)
    if a.title:
        it["title"] = a.title
    if a.priority and a.priority != it["priority"]:
        it["priority"] = a.priority
        place(db, it)
    if a.area is not None:
        it["area"] = check_area(a.area)
    if a.add_link:
        it.setdefault("links", []).extend(a.add_link)
    save(db)
    print("Updated:\n" + fmt(it))


def cmd_move(db, a):
    it = find(db, a.id)
    if a.priority:
        it["priority"] = a.priority
    if a.top:
        index = 0
    elif a.bottom:
        index = None
    elif a.to is not None:
        index = a.to - 1
    else:
        other = find(db, a.before or a.after)
        if other is it:
            sys.exit("cannot move an item relative to itself")
        it["priority"] = other["priority"]
        db["items"].remove(it)
        index = bucket(db, it["priority"]).index(other) + (1 if a.after else 0)
    place(db, it, index)
    save(db)
    peers = bucket(db, it["priority"])
    print(f"{it['priority'].upper()} order now:")
    for n, p in enumerate(peers, 1):
        print(f"{n}. #{p['id']} {p['title']}" + ("   <- moved" if p is it else ""))


def cmd_note(db, a):
    it = find(db, a.id)
    it.setdefault("notes", []).append({"date": today(), "text": a.text})
    save(db)
    print("Noted:\n" + fmt(it))


def cmd_snooze(db, a):
    it = find(db, a.id)
    it["snooze_until"] = a.until
    save(db)
    print("Snoozed:\n" + fmt(it))


def close(db, a, status):
    it = find(db, a.id)
    db["items"].remove(it)
    it["status"] = status
    it["closed"] = today()
    if getattr(a, "reason", None):
        it["reason"] = a.reason
    db["archive"].append(it)
    save(db)
    print(f"Archived as {status}:\n" + fmt(it))


def cmd_reopen(db, a):
    for it in db["archive"]:
        if it["id"] == a.id:
            db["archive"].remove(it)
            for k in ("status", "closed", "reason"):
                it.pop(k, None)
            place(db, it)
            save(db)
            print("Reopened:\n" + fmt(it))
            return
    sys.exit(f"no archived item with id {a.id}")


def cmd_archive(db, a):
    items = [i for i in db["archive"] if (not a.since or i["closed"] >= a.since)]
    if a.status:
        items = [i for i in items if i["status"] == a.status]
    if a.area:
        items = [i for i in items if i.get("area") == a.area]
    items.sort(key=lambda i: i["closed"], reverse=True)
    if not items:
        print("No archived items match.")
    for it in items:
        print(fmt(it))


def cmd_show(db, a):
    for it in db["items"] + db["archive"]:
        if it["id"] == a.id:
            print(f"{it['priority']} | " + fmt(it))
            return
    sys.exit(f"no item with id {a.id}")


def cmd_areas(db, a):
    known = areas()
    if not known:
        print(f"No org areas found at {ORG_AREAS}")
    for slug, title in known.items():
        print(f"{slug}: {title}")


def main():
    p = argparse.ArgumentParser(prog="todo.py")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("list")
    s.add_argument("--limit", type=int, default=10)
    s.add_argument("--all", action="store_true", help="every item, including snoozed")
    s.add_argument("--area")
    s.set_defaults(fn=cmd_list)

    s = sub.add_parser("add")
    s.add_argument("title")
    s.add_argument("--priority", choices=PRIORITIES, default="p2")
    s.add_argument("--top", action="store_true", help="first in its bucket instead of last")
    s.add_argument("--area")
    s.add_argument("--link", action="append")
    s.set_defaults(fn=cmd_add)

    s = sub.add_parser("edit")
    s.add_argument("id", type=int)
    s.add_argument("--title")
    s.add_argument("--priority", choices=PRIORITIES, help="moves the item to the bottom of the new bucket")
    s.add_argument("--area", help="area slug, or 'none' to clear")
    s.add_argument("--add-link", action="append")
    s.set_defaults(fn=cmd_edit)

    s = sub.add_parser("move")
    s.add_argument("id", type=int)
    s.add_argument("--priority", choices=PRIORITIES, help="target bucket for --top/--bottom/--to")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--top", action="store_true")
    g.add_argument("--bottom", action="store_true")
    g.add_argument("--to", type=int, help="1-based position within the bucket")
    g.add_argument("--before", type=int, metavar="ID")
    g.add_argument("--after", type=int, metavar="ID")
    s.set_defaults(fn=cmd_move)

    s = sub.add_parser("note")
    s.add_argument("id", type=int)
    s.add_argument("text")
    s.set_defaults(fn=cmd_note)

    s = sub.add_parser("snooze")
    s.add_argument("id", type=int)
    s.add_argument("until", type=iso_date, help="YYYY-MM-DD, or 'none' to unsnooze")
    s.set_defaults(fn=cmd_snooze)

    s = sub.add_parser("done")
    s.add_argument("id", type=int)
    s.set_defaults(fn=lambda db, a: close(db, a, "done"))

    s = sub.add_parser("drop")
    s.add_argument("id", type=int)
    s.add_argument("--reason")
    s.set_defaults(fn=lambda db, a: close(db, a, "dropped"))

    s = sub.add_parser("reopen")
    s.add_argument("id", type=int)
    s.set_defaults(fn=cmd_reopen)

    s = sub.add_parser("archive")
    s.add_argument("--since", type=iso_date)
    s.add_argument("--status", choices=["done", "dropped"])
    s.add_argument("--area")
    s.set_defaults(fn=cmd_archive)

    s = sub.add_parser("show")
    s.add_argument("id", type=int)
    s.set_defaults(fn=cmd_show)

    s = sub.add_parser("areas")
    s.set_defaults(fn=cmd_areas)

    a = p.parse_args()
    a.fn(load(), a)


if __name__ == "__main__":
    main()
