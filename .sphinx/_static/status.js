(() => {
  const DAY = 24 * 60 * 60 * 1000;
  const STALE_AFTER = 4 * DAY;
  const STATUSES = new Map([
    ["working", ["Working", "✓"]],
    ["flaky", ["Flaky", "!"]],
    ["broken", ["Broken", "✕"]],
    ["blocked", ["Blocked", "–"]],
    ["unknown", ["Unknown", "?"]],
  ]);
  const root = document.getElementById("tiktokapi-status");
  const saved = JSON.parse(
    document.getElementById("tiktokapi-status-saved").textContent
  );

  const element = (tag, className, ...children) => {
    const node = document.createElement(tag);
    node.className = className;
    node.append(...children);
    return node;
  };
  const known = (status) => (STATUSES.has(status) ? status : "unknown");
  const isStale = (time) => !(Date.now() - Date.parse(time) <= STALE_AFTER);
  const readable = (time) =>
    `${new Date(time).toISOString().slice(0, 16).replace("T", " ")} UTC`;
  const ago = (time) => {
    const hours = Math.max(0, Math.floor((Date.now() - Date.parse(time)) / 3600000));
    if (hours < 1) return "less than an hour ago";
    if (hours < 48) return `${hours} hour${hours === 1 ? "" : "s"} ago`;
    return `${Math.floor(hours / 24)} days ago`;
  };
  const tally = (values) => {
    const counts = new Map();
    for (const value of values) counts.set(value, (counts.get(value) || 0) + 1);
    return counts;
  };

  const statusCell = (check, entry) => {
    const status = known(entry.status);
    const [label, symbol] = STATUSES.get(status);
    const stale = isStale(entry.checked_at);
    const mark = element("span", `status-mark is-${stale ? "stale" : status}`, symbol);
    mark.setAttribute("aria-hidden", "true");
    let text = label;
    if (status === "broken") {
      const search = `is:issue is:open "${check}"`;
      text = element("a", "", label);
      text.href = `https://github.com/davidteather/TikTok-Api/issues?q=${encodeURIComponent(search)}`;
    }
    const parts = stale ? ["Out of date, was ", text] : [text];
    const since = Date.parse(entry.since);
    if (since && !stale && status !== "working") {
      const options = { month: "short", day: "numeric", timeZone: "UTC" };
      parts.push(` since ${new Date(since).toLocaleDateString("en-US", options)}`);
    }
    return element("td", "", mark, ...parts);
  };

  const historyCell = (days = {}) => {
    const bars = element("div", "status-bars");
    const labels = [];
    for (let age = 29; age >= 0; age--) {
      const day = new Date(Date.now() - age * DAY).toISOString().slice(0, 10);
      const status = day in days ? known(days[day]) : "none";
      const label = status === "none" ? "No check" : STATUSES.get(status)[0];
      const bar = element("span", `status-bar is-${status}`);
      bar.title = `${day}: ${label}`;
      if (status !== "none") labels.push(label);
      bars.append(bar);
    }
    const runs = [];
    for (const label of labels.reverse()) {
      if (runs.length && runs.at(-1)[0] === label) runs.at(-1)[1]++;
      else runs.push([label, 1]);
    }
    const summary = runs.map(([label, days]) => `${label} ${days}`);
    bars.setAttribute("role", "img");
    bars.setAttribute("aria-label", `Checks, newest first: ${summary.join(", ") || "none"}`);
    return element("td", "", bars);
  };

  const historyKey = () => {
    const labels = [...STATUSES].map(([status, [label]]) => [status, label]);
    const items = [...labels, ["none", "No check"]].map(([status, label]) =>
      element("span", "", element("span", `status-bar is-${status}`), label)
    );
    const key = element(
      "div",
      "status-key",
      element("div", "", "Last 30 days, today on the right:"),
      ...items
    );
    key.setAttribute("aria-hidden", "true");
    return key;
  };

  const render = ({ latest, history }) => {
    const entries = Object.entries(latest.results);
    if (!entries.length) throw new Error("no results");
    const counts = tally(
      entries.map(([, entry]) =>
        isStale(entry.checked_at) ? "out of date" : known(entry.status)
      )
    );
    const working = counts.get("working") || 0;
    const others = ["broken", "blocked", "flaky", "unknown", "out of date"]
      .filter((status) => counts.has(status))
      .map((status) => `, ${counts.get(status)} ${status}`);
    const content = [
      element(
        "p",
        "status-summary",
        `${working} of ${entries.length} features working${others.join("")}`
      ),
      element(
        "p",
        "",
        `TikTokApi ${latest.version}, last checked ${readable(latest.checked_at)} (${ago(latest.checked_at)}).`
      ),
    ];
    if (isStale(latest.checked_at)) {
      content.push(
        element(
          "p",
          "status-note",
          "These results are out of date, so none of them count as working today."
        )
      );
    }
    const head = ["Feature", "Status", "Last 30 days"].map((title) =>
      element("th", "", title)
    );
    const rows = entries.map(([name, entry]) => {
      const check = name.replace("_", ".");
      return element(
        "tr",
        "",
        element("td", "", element("code", "", check)),
        statusCell(check, entry),
        historyCell(history.results[name])
      );
    });
    content.push(
      historyKey(),
      element(
        "table",
        "",
        element("thead", "", element("tr", "", ...head)),
        element("tbody", "", ...rows)
      )
    );
    root.replaceChildren(...content);
  };

  const load = async (name) => {
    const response = await fetch(`${root.dataset.source}${name}.json`);
    if (!response.ok) {
      throw new Error(`${name}.json: ${response.status}`, { cause: response.status });
    }
    return response.json();
  };

  const start = async () => {
    let savedAt = null;
    try {
      if (saved) {
        render(saved);
        savedAt = readable(saved.latest.checked_at);
      }
    } catch (error) {
      console.warn("The saved results could not be shown.", error);
    }
    try {
      const [latest, history] = await Promise.all([load("latest"), load("history")]);
      render({ latest, history });
    } catch (error) {
      console.warn("The latest results could not be loaded.", error);
      let note = "The results could not be loaded. Try again later.";
      if (savedAt) {
        note = `Newer results could not be loaded. This copy was saved with the docs and is from ${savedAt}.`;
      } else if (error.cause === 404) {
        note = "No results yet";
      }
      const place = root.querySelector("table");
      const message = element("p", "status-note", note);
      if (place) place.before(message);
      else root.replaceChildren(message);
    }
  };

  start();
})();
