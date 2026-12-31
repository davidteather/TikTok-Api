from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

from verify_live import CHECKS, CONNECTION, STATUSES, TIME_FORMAT

FIELDS = {"run_id", "sha", "version", "checked_at", "connection", "results"}
HISTORY_DAYS = 30


def load_run(path):
    def require(condition, problem):
        if not condition:
            raise SystemExit(f"{path.name}: {problem}")

    try:
        run = json.loads(path.read_text())
    except ValueError:
        run = None
    require(isinstance(run, dict), "not a JSON object")
    require(set(run) == FIELDS, f"the fields must be {', '.join(sorted(FIELDS))}")
    texts = {field: run[field] for field in FIELDS - {"results"}}
    require(
        all(isinstance(text, str) for text in texts.values()), "a field is not text"
    )
    require(re.fullmatch("[0-9a-f]{40}", run["sha"]), "bad sha")
    version = r"[0-9]+(\.[0-9]+)+((a|b|rc|\.post|\.dev)[0-9]+)?"
    require(re.fullmatch(version, run["version"]), "bad version")
    require(run["connection"] == CONNECTION, "unknown connection")
    try:
        checked_at = datetime.strptime(run["checked_at"], TIME_FORMAT)
    except ValueError:
        checked_at = None
    require(
        checked_at and checked_at.strftime(TIME_FORMAT) == run["checked_at"],
        "bad checked_at",
    )
    run_id = f"{run['checked_at'].replace(':', '-')}-{CONNECTION}"
    require(run["run_id"] == run_id == path.stem, "run_id does not match")
    require(isinstance(run["results"], dict) and run["results"], "no results")
    for check, status in run["results"].items():
        require(check in CHECKS, "unknown check")
        require(status in STATUSES, f"unknown status for {check}")
    return run


def build(runs):
    runs = sorted(runs, key=lambda run: run["checked_at"])
    newest = runs[-1]
    last_day = datetime.strptime(newest["checked_at"], TIME_FORMAT)
    first_day = f"{last_day - timedelta(days=HISTORY_DAYS - 1):%Y-%m-%d}"
    shown, previous, started, history = {}, {}, {}, {}
    for run in runs:
        day = run["checked_at"][:10]
        for check, status in run["results"].items():
            if previous.get(check) != status:
                started[check] = run["checked_at"]
            if check not in shown or previous[check] == status:
                shown[check] = {"status": status}
                if started[check][:10] >= first_day:
                    history.setdefault(check, {})[started[check][:10]] = status
            previous[check] = status
            shown[check]["checked_at"] = run["checked_at"]
            shown[check].pop("since", None)
            if shown[check]["status"] == status:
                shown[check]["since"] = started[check]
            if day >= first_day:
                history.setdefault(check, {})[day] = shown[check]["status"]
    latest = {**newest, "results": {c: shown[c] for c in CHECKS if c in shown}}
    return latest, {"results": {c: history[c] for c in CHECKS if c in history}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path, help="the folder that contains runs/")
    folder = parser.parse_args().folder
    runs = [load_run(path) for path in sorted((folder / "runs").glob("*.json"))]
    if not runs:
        raise SystemExit("no run files")
    for name, data in zip(("latest", "history"), build(runs), strict=True):
        path = folder / f"{name}.json"
        path.write_text(json.dumps(data, indent=2) + "\n")
        print(path)


if __name__ == "__main__":
    main()
