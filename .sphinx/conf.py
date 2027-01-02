# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/main/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/main/usage/configuration.html#project-information

import json
import os
import re
import sys

from docutils import nodes

sys.path.insert(0, os.path.abspath("."))
sys.path.insert(0, os.path.abspath("../."))
sys.path.insert(0, os.path.abspath(".."))
sys.path.insert(0, os.path.abspath("../.."))

project = "TikTokApi"
copyright = "2025, David Teather"
author = "David Teather"
release = "v7.6.0"

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/main/usage/configuration.html#general-configuration

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.viewcode",
    "sphinx.ext.todo",
    "sphinx.ext.githubpages",
    "sphinx.ext.napoleon",
    "myst_parser",
    "sphinx_copybutton",
    "sphinx_llm.txt",
    "sphinx_sitemap",
    "status_page",
]

templates_path = ["_templates"]
exclude_patterns = ["docs", "README.md", "Thumbs.db", ".DS_Store"]

napoleon_google_docstring = True

add_module_names = False
autodoc_member_order = "bysource"
autodoc_default_options = {"exclude-members": "parent"}

myst_heading_anchors = 3
myst_enable_extensions = ["colon_fence", "deflist"]
smartquotes = False
markdown_anchor_signatures = True

llms_txt_full_build = True
llms_txt_description = (
    "Unofficial Python library that reads public TikTok data: users, videos, "
    "comments, hashtags, sounds, playlists, user search and trending."
)
llms_txt_details = f"""
- These docs describe TikTokApi {release}. In 7.3.8 and earlier, most requests come back empty.
- Install with `pip install TikTokApi`, then `python -m playwright install chromium`. Python 3.10 or later.
- Read-only. It cannot post or upload videos, send messages, like, follow, comment, log in, or read private data, TikTok Live or TikTok Shop. For TikTok Live chat and events, use the TikTokLive library.
- `TikTokApi.get_instance()`, `by_hashtag()`, `get_user()`, `custom_verify_fp` and a plain `with TikTokApi()` are from version 5 and older and fail now. The Troubleshooting page lists what replaced each call.
- Everything is async. Call `await api.create_sessions(...)` inside `async with TikTokApi() as api:` before any request.
- Methods that return many items are async generators. Use `async for`, never `await` or a plain `for`.
- `info()`, `bytes()` and `make_request()` are coroutines. Use `await`.
- A user, video, hashtag, sound or playlist that does not exist raises `InvalidResponseException`.
- Call `await video.info()` before `await video.bytes()`, unless another method returned the video.
- `api.video(url=...)`, `api.video.from_url()`, `video.info()` and `video.bytes()` use the session proxy. In 7.5.0 and earlier they ignored it. `from_url()` is a coroutine and newer than 7.6.0. `video.bytes(proxy={{}})` downloads without it.
- Views are `int(video.stats["playCount"])`. Comments have `text`, `likes_count` and `author.username`. Other fields are in `as_dict`.
- After 7.6.0, `/photo/` links work and `video.image_urls` lists the images of a photo post. `video.bytes()` fails on one.
- After 7.6.0, `pip install "TikTokApi[models]"` adds `details`, the main fields with fixed names and types, such as `video.details.stats.play_count`.
- `user.videos()` lists up to 3 pinned videos first, even old ones, and they count towards `count`. To get the newest 10, ask for 13, sort by `video.create_time` and keep 10.
- There is no `api.search.videos()`. TikTok asks for a login to search for videos, and this library cannot log in. Use a hashtag instead, such as `api.hashtag(name="funnycats").videos()`.
- An `ms_token` is optional. TikTok's page signs requests, so never add `msToken` or `X-Bogus` to `params`.
- `EmptyResponseException`, or a loop with no items, usually means TikTok refused the request, not a mistake in the calling code. Results vary between runs. Keep the default browser. See the Troubleshooting page.
"""
llms_txt_nested_enabled = False
llms_txt_preserve_unknown_nodes = False
llms_txt_suppress_unknown_node_warnings = ["meta"]
llms_txt_exclude = ["TikTokApi.stealth", "modules"]


# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/main/usage/configuration.html#options-for-html-output

html_theme = "shibuya"
html_title = "TikTokApi"
html_favicon = "_static/favicon.png"
html_baseurl = "https://davidteather.github.io/TikTok-Api/"
sitemap_url_scheme = "{link}"
sitemap_excludes = [
    "TikTokApi.stealth.html",
    "_modules/*",
    "genindex.html",
    "modules.html",
    "py-modindex.html",
    "search.html",
]
html_static_path = ["_static"]
html_extra_path = ["_redirects", "googlef7b920879c583b60.html"]
html_css_files = ["custom.css"]
html_js_files = ["legacy-anchors.js", "a11y.js"]
html_context = {
    "copyright": '2025, <a href="https://dteather.com">David Teather</a>',
    "source_type": "github",
    "source_user": "davidteather",
    "source_repo": "TikTok-Api",
    "source_docs_path": "/.sphinx/",
    "homepage_json_ld": {
        "@context": "https://schema.org",
        "@type": "SoftwareSourceCode",
        "name": project,
        "alternateName": "TikTok-Api",
        "description": llms_txt_description,
        "url": html_baseurl,
        "codeRepository": "https://github.com/davidteather/TikTok-Api",
        "programmingLanguage": "Python",
        "license": "https://spdx.org/licenses/MIT.html",
        "version": release.removeprefix("v"),
        "author": {
            "@type": "Person",
            "@id": "https://dteather.com/#person",
            "name": author,
            "url": "https://dteather.com/",
        },
    },
}
html_theme_options = {
    "accent_color": "blue",
    "github_url": "https://github.com/davidteather/TikTok-Api",
    "discord_url": "https://discord.gg/yyPhbfma6f",
    "globaltoc_expand_depth": 1,
    "open_in_perplexity": False,
    "nav_links": [
        {"title": "Quick start", "url": "quickstart"},
        {"title": "Examples", "url": "examples"},
        {"title": "API reference", "url": "TikTokApi.api"},
        {"title": "Troubleshooting", "url": "troubleshooting"},
    ],
}

source_suffix = {".rst": "restructuredtext", ".md": "markdown"}


def sponsors_as_markdown(app, doctree):
    if not app.tags.has("agent"):
        return
    for raw in doctree.findall(nodes.raw):
        links = re.findall(
            r'<a href="([^"]+)".*?alt="([^"]+)">(.*?)</a>', raw.astext(), re.S
        )
        if links:
            raw["format"] = "markdown"
            raw.children = [
                nodes.Text(
                    "\n".join(
                        f"* [{name}]({url}): {' '.join(re.sub('<[^>]+>', ' ', text).split())}"
                        for url, name, text in links
                    )
                )
            ]


def collapse_questions(app, doctree):
    if app.env.docname != "faq" or app.tags.has("agent"):
        return
    for question in list(doctree.findall(nodes.section)):
        if not isinstance(question.parent.parent, nodes.section):
            continue
        title, answer = question.children[:2]
        answer["ids"] = question["ids"]
        title += nodes.reference(
            "",
            "",
            refid=answer["ids"][0],
            internal=True,
            classes=["headerlink"],
            reftitle="Link to this question",
        )
        question.parent.replace(
            question,
            nodes.admonition("", *question, collapsible="closed", classes=["question"]),
        )


def add_link_preview(app, pagename, templatename, context, doctree):
    context["meta"] = {
        **(context.get("meta") or {}),
        "cover": f"{html_baseurl}_static/share.png",
    }
    if pagename == app.config.root_doc:
        context["docstitle"] = "TikTokApi: unofficial TikTok API for Python"


def add_inline_icons(app):
    if app.builder.format != "html":
        return
    with open(os.path.join(app.confdir, "_templates", "icons.json")) as f:
        icons = json.load(f)
    app.builder.templates.environment.filters["inline_icons"] = lambda html: re.sub(
        r'<iconify-icon icon="([^"]+)"></iconify-icon>',
        lambda match: icons.get(match[1], match[0]),
        html,
    )


def setup(app):
    app.connect("doctree-read", sponsors_as_markdown)
    app.connect("doctree-read", collapse_questions)
    app.connect("html-page-context", add_link_preview)
    app.connect("builder-inited", add_inline_icons)
