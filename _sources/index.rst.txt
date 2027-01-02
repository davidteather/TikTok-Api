.. meta::
   :description: TikTokApi is an unofficial Python library for reading public TikTok data. Install it and run your first script.

TikTokApi
=========

An unofficial Python library for reading public data from TikTok: users, videos, comments, hashtags, sounds, playlists and trending.

.. container:: badges

   .. include:: ../README.md
      :parser: myst_parser.sphinx_
      :start-after: as well as much more.
      :end-before: This api is designed

It is **read-only**. It can't post, log in, or read anything you couldn't see on TikTok.com while logged out. It is free and `MIT licensed <https://github.com/davidteather/TikTok-Api/blob/main/LICENSE>`_.

Sponsors
--------

These sponsors have paid to be placed here or are my own affiliate links which I may earn a commission from, and beyond that I do not have any affiliation with them. The TikTokAPI package will always be free and open-source. If you wish to be a sponsor of this project check out my `GitHub sponsors page <https://github.com/sponsors/davidteather>`_. The `sponsor guide <https://github.com/davidteather/TikTok-Api/blob/main/.agents/skills/add-sponsor/SKILL.md>`_ explains the price and process.

.. container:: sponsors

   .. include:: ../README.md
      :parser: myst_parser.sphinx_
      :start-after: explains the price and process.
      :end-before: ## Table of Contents

Get started
-----------

.. code-block:: sh

   pip install TikTokApi
   python -m playwright install chromium

.. code-block:: python

   import asyncio

   from TikTokApi import TikTokApi


   async def main():
       async with TikTokApi() as api:
           await api.create_sessions(num_sessions=1, sleep_after=3)
           async for video in api.trending.videos(count=5):
               print(video.id, video.author.username)


   asyncio.run(main())

:doc:`quickstart` explains each line.

.. warning::

   TikTok still refuses some requests, and results vary between runs. You will see an ``EmptyResponseException`` or a loop that returns nothing. It is a known problem, tracked in `#1324 <https://github.com/davidteather/TikTok-Api/issues/1324>`_. :doc:`troubleshooting` covers what you can try.

Where to go next
----------------

* **New here?** :doc:`install`, then :doc:`quickstart`.
* **Know what you want to read?** Copy a script from :doc:`examples`, or look up the class in the :doc:`API reference <TikTokApi.api>`.
* **Something broke?** Check the :doc:`status page <status>`, then :doc:`troubleshooting`.
* **Wondering if it can do something?** The :doc:`FAQ <faq>` has short answers.
* **New to web scraping?** I made a `free course <https://go.dteather.com/everything-web-scraping?src=tiktokapi&placement=docs>`_.
* **Want TikTok Live events?** This library doesn't read them, but `this video <https://www.youtube.com/watch?v=307ijmA3_lc>`_ shows how.
* **Using a coding agent?** Give it `llms.txt <llms.txt>`_. Every page also has a Markdown version, from the **Copy page** button or by changing ``.html`` to ``.md`` in its URL.

.. _how-to-support-the-project:

Support the project
-------------------

* Star the `GitHub repository <https://github.com/davidteather/TikTok-Api>`_ or `sponsor it <https://github.com/sponsors/davidteather>`_.
* Ask questions on `Discord <https://discord.gg/yyPhbfma6f>`_ and report bugs on `GitHub <https://github.com/davidteather/TikTok-Api/issues>`_. Pull requests are welcome.
* Tell me what you're building on `LinkedIn <https://www.linkedin.com/in/davidteather/>`_. I like hearing what people use it for.

Cite it
-------

Report the version you used and the date you collected the data. ``pip show TikTokApi`` prints the version. The DOI is `10.5281/zenodo.6842316 <https://doi.org/10.5281/zenodo.6842316>`_.

.. code-block:: bibtex

   @software{teather_tiktokapi,
     author  = {Teather, David},
     title   = {TikTokAPI},
     year    = {YEAR OF THAT VERSION},
     url     = {https://github.com/davidteather/tiktok-api},
     doi     = {10.5281/zenodo.6842316},
     version = {VERSION YOU USED}
   }

.. toctree::
   :hidden:

   Status <status>

.. toctree::
   :caption: Get started
   :hidden:

   install
   quickstart
   ms-token

.. toctree::
   :caption: Guides
   :hidden:

   reading-data
   sessions
   proxies
   examples
   troubleshooting
   FAQ <faq>

.. toctree::
   :caption: API reference
   :hidden:

   Overview <TikTokApi.api>
   TikTokApi class <TikTokApi>
   api/user
   api/video
   api/comment
   api/hashtag
   api/sound
   api/playlist
   api/search
   api/trending
