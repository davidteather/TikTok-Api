.. meta::
   :description: Read a TikTok profile, its videos, liked videos and playlists.

.. _tiktokapi-api-user-module:

User
====

Create one with ``api.user(username="therock")``. :meth:`~TikTokApi.api.user.User.info` needs a username. The other methods need ``sec_uid``, another ID TikTok gives each user. They make an extra request to find it.

.. automodule:: TikTokApi.api.user
   :members:
   :undoc-members:
   :show-inheritance:

Details
-------

:attr:`User.details <TikTokApi.api.user.User.details>` gives you these. Version 7.6.0 and earlier do not have it. :ref:`typed-fields` shows how to use them.

.. autoclass:: TikTokApi.models.UserDetails()
   :members:
   :undoc-members:
   :exclude-members: model_config

.. autoclass:: TikTokApi.models.UserStats()
   :members:
   :undoc-members:
   :exclude-members: model_config
