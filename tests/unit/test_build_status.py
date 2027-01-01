import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).parents[2] / ".agents/skills/verify-live/scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location(
    "build_status", SCRIPTS / "build_status.py"
)
build_status = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_status)
sys.path.remove(str(SCRIPTS))


def make_run(day, hour=14, **results):
    checked_at = f"{day}T{hour:02}:00:00Z"
    return {
        "run_id": f"{checked_at.replace(':', '-')}-home",
        "sha": "a" * 40,
        "version": "7.3.8",
        "checked_at": checked_at,
        "connection": "home",
        "results": results or {"user_info": "working"},
    }


def save(folder, run, name=None):
    path = folder / "runs" / f"{name or run['run_id']}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(run))
    return path


@pytest.mark.parametrize(
    "statuses, shown",
    [
        ("broken", "broken"),
        ("working broken", "working"),
        ("working broken broken", "broken"),
        ("working broken working broken", "working"),
        ("working broken blocked", "working"),
        ("working broken broken working", "broken"),
        ("working broken broken working working", "working"),
    ],
)
def test_status_changes_only_after_two_runs_agree(statuses, shown):
    runs = [
        make_run(f"2026-12-{day:02}", user_info=status)
        for day, status in enumerate(statuses.split(), 1)
    ]
    latest, history = build_status.build(runs[::-1])
    entry = latest["results"]["user_info"]
    assert entry["status"] == shown
    assert entry["checked_at"] == runs[-1]["checked_at"]
    days = history["results"]["user_info"]
    assert len(days) == len(runs)
    assert days[runs[-1]["checked_at"][:10]] == shown


def test_check_missing_from_the_newest_run_keeps_its_own_time():
    old = make_run("2026-12-01", user_info="working", video_info="flaky")
    new = make_run("2026-12-02", user_info="working")
    latest, _ = build_status.build([old, new])
    assert latest["checked_at"] == new["checked_at"]
    assert latest["results"]["video_info"] == {
        "status": "flaky",
        "checked_at": old["checked_at"],
        "since": old["checked_at"],
    }


def test_a_new_check_appears_with_the_first_run_that_has_it():
    old = make_run("2026-12-01", user_info="working")
    new = make_run("2026-12-04", user_info="working", video_image_urls="working")
    time = new["checked_at"]

    before, _ = build_status.build([old])
    latest, history = build_status.build([old, new])

    assert list(before["results"]) == ["user_info"]
    assert latest["results"]["video_image_urls"] == {
        "status": "working",
        "checked_at": time,
        "since": time,
    }
    assert history["results"]["video_image_urls"] == {"2026-12-04": "working"}


@pytest.mark.parametrize(
    "statuses, shown, since",
    [
        (["broken"], "broken", 1),
        (["working", "broken", "broken"], "broken", 2),
        (["working", "broken", "broken", "broken"], "broken", 2),
        (["working", "broken"], "working", None),
        (["broken", "broken", "working"], "broken", None),
        (["broken", "broken", "working", "broken"], "broken", 4),
        (["broken", "flaky", "blocked"], "broken", None),
    ],
)
def test_since_is_the_first_check_of_an_unbroken_run(statuses, shown, since):
    runs = [
        make_run(f"2026-12-{day:02}", user_info=status)
        for day, status in enumerate(statuses, 1)
    ]
    entry = build_status.build(runs)[0]["results"]["user_info"]
    assert entry["status"] == shown
    assert entry.get("since") == (since and runs[since - 1]["checked_at"])


def test_history_agrees_with_since_once_a_change_is_confirmed():
    statuses = ["working", "broken", "working", "blocked", "blocked"]
    runs = [
        make_run(f"2026-12-{day:02}", user_info=status)
        for day, status in enumerate(statuses, 1)
    ]
    latest, history = build_status.build(runs)
    assert latest["results"]["user_info"]["since"] == runs[3]["checked_at"]
    assert list(history["results"]["user_info"].values()) == [
        "working",
        "working",
        "working",
        "blocked",
        "blocked",
    ]


def test_since_reaches_past_the_history():
    runs = [make_run(f"2026-11-{day:02}", user_info="broken") for day in range(1, 31)]
    runs.append(make_run("2026-12-15", user_info="broken"))
    latest, _ = build_status.build(runs)
    assert latest["results"]["user_info"]["since"] == runs[0]["checked_at"]


def test_history_covers_thirty_days():
    runs = [make_run(f"2026-11-{day:02}") for day in range(1, 31)]
    runs.append(make_run("2026-12-01"))
    _, history = build_status.build(runs)
    days = history["results"]["user_info"]
    assert (len(days), min(days), max(days)) == (30, "2026-11-02", "2026-12-01")


def test_main_writes_both_files(tmp_path, monkeypatch):
    run = make_run("2026-12-29")
    save(tmp_path, run)
    monkeypatch.setattr(sys, "argv", ["build_status.py", str(tmp_path)])
    build_status.main()
    latest = json.loads((tmp_path / "latest.json").read_text())
    history = json.loads((tmp_path / "history.json").read_text())
    time = run["checked_at"]
    entry = {"status": "working", "checked_at": time, "since": time}
    assert latest == {**run, "results": {"user_info": entry}}
    assert history == {"results": {"user_info": {"2026-12-29": "working"}}}


@pytest.mark.parametrize(
    "change, problem",
    [
        ({"error": "ms_token=secret"}, "the fields must be"),
        ({"results": {"user_secret": "working"}}, "unknown check"),
        ({"results": {"user_info": "ms_token=secret"}}, "unknown status for user_info"),
        ({"results": {"user_info": {"status": "working"}}}, "unknown status"),
        ({"results": {}}, "no results"),
        ({"sha": "secret"}, "bad sha"),
        ({"sha": 5}, "a field is not text"),
        ({"version": "7.3.8 secret"}, "bad version"),
        ({"connection": "secret"}, "unknown connection"),
        ({"checked_at": "secret"}, "bad checked_at"),
        ({"checked_at": "2026-12-29T4:00:00Z"}, "bad checked_at"),
        ({"run_id": "secret"}, "run_id does not match"),
    ],
)
def test_unexpected_values_are_refused(tmp_path, monkeypatch, change, problem):
    good = make_run("2026-12-28")
    save(tmp_path, good)
    bad = make_run("2026-12-29")
    save(tmp_path, {**bad, **change}, bad["run_id"])
    monkeypatch.setattr(sys, "argv", ["build_status.py", str(tmp_path)])
    with pytest.raises(SystemExit, match=problem) as refused:
        build_status.main()
    assert "secret" not in str(refused.value)
    assert not (tmp_path / "latest.json").exists()


def test_missing_field_and_broken_json_are_refused(tmp_path):
    run = make_run("2026-12-29")
    path = save(tmp_path, {k: v for k, v in run.items() if k != "sha"}, run["run_id"])
    with pytest.raises(SystemExit, match="the fields must be"):
        build_status.load_run(path)
    path.write_text("{")
    with pytest.raises(SystemExit, match="not a JSON object"):
        build_status.load_run(path)
