(() => {
  const root = document.documentElement.dataset.content_root || "./";
  const page = `${location.pathname.split("/").pop().replace(/\.html$/, "") || "index"}.html`;
  const moved = {
    "index.html": {
      "unofficial-tiktok-api-in-python": "index.html#tiktokapi",
      "tiktokapi-quick-start": "quickstart.html",
      "table-of-contents": "index.html#where-to-go-next",
      "getting-started": "install.html",
      "installing": "install.html",
      "docker-installation": "install.html#docker",
      "common-issues": "troubleshooting.html",
      "quick-start-guide": "quickstart.html",
      "documentation": "TikTokApi.api.html",
      "tiktokapi-full-documentation": "TikTokApi.api.html",
    },
    "TikTokApi.html": {
      "subpackages": "TikTokApi.api.html",
    },
    "TikTokApi.api.html": {
      "tiktokapi-api-package": "TikTokApi.api.html#api-reference",
      "comment": "api/comment.html",
      "user": "api/user.html",
      "trending": "api/trending.html",
      "search": "api/search.html",
      "hashtags": "api/hashtag.html",
      "sound": "api/sound.html",
      "video": "api/video.html",
    },
  };

  const forward = () => {
    const hash = location.hash.slice(1);
    if (!hash || document.getElementById(hash)) return;

    let target = Object.hasOwn(moved[page] || {}, hash) && moved[page][hash];
    if (!target && page === "TikTokApi.api.html") {
      const match = hash.match(/^(?:module-)?TikTokApi\.api\.(\w+)/) || hash.match(/^tiktokapi-api-(\w+)-module$/);
      if (match) target = `api/${match[1]}.html#${hash}`;
    }
    if (target) location.replace(root + target);
    else if (hash.endsWith(".parent")) location.replace(`#${hash.slice(0, -".parent".length)}`);
  };

  forward();
  window.addEventListener("hashchange", forward);
})();
