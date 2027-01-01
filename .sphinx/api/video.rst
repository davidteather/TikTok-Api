.. meta::
   :description: Read a TikTok video, its comments and related videos, or download it.

.. _tiktokapi-api-video-module:

Video
=====

Create one with ``api.video(url="...")``, ``await api.video.from_url("...")`` or ``api.video(id="...")``. :meth:`~TikTokApi.api.video.Video.info` needs the URL. :meth:`~TikTokApi.api.video.Video.bytes` needs a video that already has data, so call ``info()`` first or use a video you got from another method. Version 7.6.0 and earlier do not have ``from_url`` or ``image_urls``.

.. automodule:: TikTokApi.api.video
   :members:
   :undoc-members:
   :show-inheritance:

Details
-------

:attr:`Video.details <TikTokApi.api.video.Video.details>` gives you these. Version 7.6.0 and earlier do not have it. :ref:`typed-fields` shows how to use them.

.. autoclass:: TikTokApi.models.VideoDetails()
   :members:
   :undoc-members:
   :exclude-members: model_config

.. autoclass:: TikTokApi.models.VideoStats()
   :members:
   :undoc-members:
   :exclude-members: model_config
