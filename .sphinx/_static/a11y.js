window.addEventListener("load", () => {
  const article = document.querySelector("article");
  if (article) {
    article.id = "content";
    article.tabIndex = -1;
  }

  const status = document.createElement("div");
  status.className = "copy-status";
  status.setAttribute("role", "status");
  document.body.append(status);

  document.querySelectorAll("button.copybtn").forEach((button) => {
    button.setAttribute("aria-label", "Copy code");
    button.addEventListener("click", () => {
      status.textContent = "";
      setTimeout(() => {
        status.textContent = "Copied";
        button.focus();
      }, 50);
    });
  });

  document.querySelectorAll(".js-copy").forEach((button) => {
    const label = button.querySelector("span:last-child");
    const text = label.textContent;
    new MutationObserver(([change]) => {
      if (change.target.dataset.icon !== "check") return;
      status.textContent = "Copied";
      label.textContent = "Copied";
      setTimeout(() => {
        status.textContent = "";
        label.textContent = text;
      }, 2000);
    }).observe(button, { subtree: true, attributeFilter: ["data-icon"] });
  });

  document.querySelector("button[aria-controls=lside]")?.setAttribute("aria-label", "Show all pages");

  document.querySelectorAll("button.js-menu:not(.rside-close)").forEach((opener) => {
    const panel = document.getElementById(opener.getAttribute("aria-controls"));
    if (!panel) return;
    const isOpen = () => panel.getAttribute("aria-hidden") === "false";
    const close = () => {
      document.body.click();
      opener.focus();
    };

    opener.addEventListener("click", () => {
      if (isOpen()) (panel.querySelector("a.current") || panel.querySelector("a, button"))?.focus();
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && isOpen()) close();
    });
    [panel, opener].forEach((element) => {
      element.addEventListener("focusout", ({ relatedTarget }) => {
        if (relatedTarget && isOpen() && !panel.contains(relatedTarget) && relatedTarget !== opener) document.body.click();
      });
    });

    if (panel.getAttribute("role") !== "menu") return;
    const items = [...panel.querySelectorAll("[role=menuitem]")];
    panel.addEventListener("keydown", (event) => {
      const current = items.indexOf(document.activeElement);
      const next = { ArrowDown: current + 1, ArrowUp: current - 1, Home: 0, End: -1 }[event.key];
      if (next === undefined) return;
      event.preventDefault();
      items.at(next % items.length).focus();
    });
  });

  document.querySelector(".rside-close")?.addEventListener("click", () => {
    document.querySelector("button[aria-controls=rside]:not(.rside-close)").focus();
  });
});
