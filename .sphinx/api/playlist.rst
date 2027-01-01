.. meta::
   :description: Read a TikTok playlist and its videos.

.. _tiktokapi-api-playlist-module:

Playlist
========

Create one with ``api.playlist(id="7426714779919797038")``, or get them from :meth:`User.playlists() <TikTokApi.api.user.User.playlists>`.

.. automodule:: TikTokApi.api.playlist
   :members:
   :undoc-members:
   :show-inheritance:

Details
-------

:attr:`Playlist.details <TikTokApi.api.playlist.Playlist.details>` gives you these. Version 7.6.0 and earlier do not have it. :ref:`typed-fields` shows how to use them.

.. autoclass:: TikTokApi.models.PlaylistDetails()
   :members:
   :undoc-members:
   :exclude-members: model_config
