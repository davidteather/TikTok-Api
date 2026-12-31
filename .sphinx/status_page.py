import json
import os
from html import escape
from pathlib import Path

from docutils import nodes
from docutils.parsers.rst import Directive
from sphinx.util import logging

RAW_URL = "https://raw.githubusercontent.com/davidteather/TikTok-Api/status/"
LABELS = {
    "working": "Working",
    "flaky": "Flaky",
    "broken": "Broken",
    "blocked": "Blocked",
}

NOTHING_SAVED = "No results are saved in this copy of the docs."

logger = logging.getLogger(__name__)


def readable(time):
    return time[:16].replace("T", " ") + " UTC"


def saved_status(entry):
    label = LABELS.get(entry["status"], "Unknown")
    if entry["status"] == "working" or "since" not in entry:
        return label
    return f"{label} since {entry['since'][:10]}"


def saved_table(latest):
    statuses = [entry["status"] for entry in latest["results"].values()]
    summary = (
        f"Saved results from {readable(latest['checked_at'])}, "
        f"TikTokApi {latest['version']}: "
        f"{statuses.count('working')} of {len(statuses)} features working."
    )
    rows = [
        (
            check.replace("_", ".", 1),
            saved_status(entry),
            readable(entry["checked_at"]),
        )
        for check, entry in latest["results"].items()
    ]
    html_rows = "".join(
        f"<tr><td><code>{escape(check)}</code></td>"
        f"<td>{escape(status)}</td><td>{escape(checked_at)}</td></tr>"
        for check, status, checked_at in rows
    )
    html = (
        f"<p>{escape(summary)}</p>"
        "<table><thead><tr><th>Feature</th><th>Status</th><th>Checked</th></tr></thead>"
        f"<tbody>{html_rows}</tbody></table>"
    )
    markdown = "\n".join(
        [
            f"{summary} Newer results may be at {RAW_URL}latest.json",
            "",
            "| Feature | Status | Checked |",
            "| --- | --- | --- |",
            *(f"| `{check}` | {status} | {time} |" for check, status, time in rows),
        ]
    )
    return html, markdown


def saved_results():
    folder = Path(os.environ.get("STATUS_DIR", ""))
    if not (folder / "latest.json").exists():
        return None, f"<p>{NOTHING_SAVED}</p>", NOTHING_SAVED
    try:
        data = {
            name: json.loads((folder / f"{name}.json").read_text())
            for name in ("latest", "history")
        }
        return data, *saved_table(data["latest"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        logger.warning("could not read the live check results: %r", error)
        return None, f"<p>{NOTHING_SAVED}</p>", NOTHING_SAVED


class StatusPage(Directive):
    def run(self):
        self.state.document.settings.env.note_reread()
        data, table, markdown = saved_results()
        saved = json.dumps(data).replace("<", "\\u003c")
        html = (
            '<link rel="stylesheet" href="_static/status.css">'
            f'<div id="tiktokapi-status" data-source="{RAW_URL}">{table}</div>'
            '<script type="application/json" id="tiktokapi-status-saved">'
            f"{saved}</script>"
            '<script defer src="_static/status.js"></script>'
        )
        return [
            nodes.raw("", html, format="html"),
            nodes.raw("", markdown, format="markdown"),
        ]


def setup(app):
    app.add_directive("status-page", StatusPage)
    return {"parallel_read_safe": True}
