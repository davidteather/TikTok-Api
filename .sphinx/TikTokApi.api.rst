.. meta::
   :description: Every TikTokApi class, how to create it and what it can read.

.. _tiktok-api-docs:

API reference
=============

Start with :class:`~TikTokApi.tiktok.TikTokApi`, which opens the browser and makes requests. It gives you one class for each kind of TikTok object.

.. list-table::
   :header-rows: 1
   :widths: 18 42 40

   * - Class
     - Create it with
     - Methods
   * - :doc:`User <api/user>`
     - ``api.user(username="therock")``
     - ``info()``, ``videos()``, ``liked()``, ``playlists()``
   * - :doc:`Video <api/video>`
     - ``api.video(url="...")``
     - ``info()``, ``comments()``, ``related_videos()``, ``bytes()``
   * - :doc:`Comment <api/comment>`
     - ``video.comments()``
     - ``replies()``
   * - :doc:`Hashtag <api/hashtag>`
     - ``api.hashtag(name="cooking")``
     - ``info()``, ``videos()``
   * - :doc:`Sound <api/sound>`
     - ``api.sound(id="...")``
     - ``info()``, ``videos()``
   * - :doc:`Playlist <api/playlist>`
     - ``api.playlist(id="...")``
     - ``info()``, ``videos()``
   * - :doc:`Search <api/search>`
     - ``api.search``
     - ``users()``
   * - :doc:`Trending <api/trending>`
     - ``api.trending``
     - ``videos()``

``info()`` and ``bytes()`` need ``await``. Every other method in the table is an async generator, so loop over it with ``async for``.

.. only:: human

   You can also browse the :ref:`full index <genindex>` or the :ref:`module index <modindex>`.
