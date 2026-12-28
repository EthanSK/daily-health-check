#!/usr/bin/env python3
"""Read only the local evidence named in a private checklist. Python 3.10+."""
import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import shutil
import stat
import sys

GIB = 1024 ** 3
LIMIT = 256 * 1024
FIELDS = {"disk": "min_gib", "file": "max_hours", "job": "max_hours"}


def distinct(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def read_json(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError
    return json.loads(raw.decode("utf-8"), object_pairs_hook=distinct)


def validate(checks):
    if not isinstance(checks, list) or not checks:
        raise ValueError
    names = set()
    for item in checks:
        if not isinstance(item, dict):
            raise ValueError
        threshold = FIELDS.get(item.get("type"))
        if not threshold or set(item) != {"type", "name", "path", threshold}:
            raise ValueError
        name = item["name"]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._-]{0,63}", name) or name.strip() != name:
            raise ValueError
        if name.casefold() in names or not isinstance(item["path"], str) or not item["path"].strip():
            raise ValueError
        names.add(name.casefold())
        limit = item[threshold]
        if type(limit) not in (int, float) or not math.isfinite(limit) or limit <= 0:
            raise ValueError


def observe(item, base):
    """Return only a measurement or a matching completion. Never inspect backup contents."""
    path = base / item["path"]
    kind = item["type"]
    if kind == "disk":
        if path.is_symlink() or not path.is_dir() or not path.is_mount():
            raise ValueError
        return shutil.disk_usage(path).free / GIB
    if kind == "file":
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size == 0:
            raise ValueError
        return datetime.fromtimestamp(info.st_mtime, timezone.utc), "modified"
    receipt = read_json(path)
    if not isinstance(receipt, dict) or set(receipt) != {"job", "result", "finished_at"} or receipt["job"] != item["name"]:
        raise ValueError
    if receipt["result"] not in ("ok", "failed"):
        raise ValueError
    stamp = receipt["finished_at"]
    pattern = r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)"
    if not isinstance(stamp, str) or not re.fullmatch(pattern, stamp):
        raise ValueError
    # Convert while reading so an out-of-range offset affects only this job.
    finished = datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(timezone.utc)
    return finished, receipt["result"]


def assess(item, value, now):
    if value is None:
        return "unknown", "no usable evidence for this check"
    if item["type"] == "disk":
        minimum = item["min_gib"]
        state = "low" if value < minimum else "ok"
        return state, f"{value:.1f} GiB available, minimum {minimum:g} GiB"
    stamp, outcome = value
    age = (now - stamp).total_seconds() / 3600
    if age < 0:
        return "unknown", "timestamp is in the future"
    detail = f"{outcome} at {stamp.astimezone(timezone.utc):%Y-%m-%d %H:%M:%S} UTC"
    maximum = item["max_hours"]
    if age > maximum:
        return "stale", f"last record {detail}, over {maximum:g} hours old"
    return ("failed" if outcome == "failed" else "ok"), detail


def review(checks, now, read):
    validate(checks)
    rows = []
    for item in checks:
        try:
            value = read(item)
        except (OSError, ValueError, OverflowError, RecursionError):
            value = None
        status, detail = assess(item, value, now)
        rows.append({"name": item["name"], "status": status, "detail": detail})
    return {"checked_at": now.isoformat(), "checks": rows}


def demo():
    # These are observations, not paths to probe. Use the same assessment rules as a real run.
    now = datetime(2026, 1, 9, 8, tzinfo=timezone.utc)
    checks = [
        dict(type="job", name="Nightly export", path="example", max_hours=26),
        dict(type="file", name="Backup file", path="example", max_hours=30),
        dict(type="disk", name="Working disk", path="example", min_gib=20),
        dict(type="job", name="Calendar sync", path="example", max_hours=24),
    ]
    evidence = {
        "Nightly export": (now.replace(hour=2, minute=10), "failed"),
        "Backup file": (now.replace(day=7), "modified"),
        "Working disk": 42.0,
        "Calendar sync": None,
    }
    return review(checks, now, lambda item: evidence[item["name"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true", help="Use synthetic observations only")
    mode.add_argument("--config", type=Path, help="Private JSON checklist")
    parser.add_argument("--json", action="store_true", help="Print a JSON report")
    args = parser.parse_args()
    if args.demo:
        report = demo()
    else:
        try:
            config = args.config.absolute()
            report = review(read_json(config), datetime.now(timezone.utc),
                            lambda item: observe(item, config.parent))
        except (OSError, ValueError, TypeError, OverflowError, RecursionError):
            parser.error("Cannot read a valid checklist. See references/local-checks.md.")
    report["demo"] = args.demo
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("DEMO (invented data)" if args.demo else "Daily Health Check", report["checked_at"])
        for row in report["checks"]:
            print(f"{row['status'].upper():7} {row['name']} — {row['detail']}")
    return 0 if args.demo or all(r["status"] == "ok" for r in report["checks"]) else 1


if __name__ == "__main__":
    sys.exit(main())
