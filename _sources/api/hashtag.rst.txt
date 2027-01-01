.. meta::
   :description: Read a TikTok hashtag and the videos that use it.

.. _tiktokapi-api-hashtag-module:

Hashtag
=======

Create one with ``api.hashtag(name="cooking")``, without the ``#``.

.. automodule:: TikTokApi.api.hashtag
   :members:
   :undoc-members:
   :show-inheritance:

Details
-------

:attr:`Hashtag.details <TikTokApi.api.hashtag.Hashtag.details>` gives you these. Version 7.6.0 and earlier do not have it. :ref:`typed-fields` shows how to use them.

.. autoclass:: TikTokApi.models.HashtagDetails()
   :members:
   :undoc-members:
   :exclude-members: model_config

.. autoclass:: TikTokApi.models.HashtagStats()
   :members:
   :undoc-members:
   :exclude-members: model_config
