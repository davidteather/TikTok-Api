.. meta::
   :description: Read a TikTok sound and the videos that use it.

.. _tiktokapi-api-sound-module:

Sound
=====

Create one with ``api.sound(id="7016547803243022337")``. The ID is the number at the end of a sound's URL.

.. automodule:: TikTokApi.api.sound
   :members:
   :undoc-members:
   :show-inheritance:

Details
-------

:attr:`Sound.details <TikTokApi.api.sound.Sound.details>` gives you these. Version 7.6.0 and earlier do not have it. :ref:`typed-fields` shows how to use them.

.. autoclass:: TikTokApi.models.SoundDetails()
   :members:
   :undoc-members:
   :exclude-members: model_config

.. autoclass:: TikTokApi.models.SoundStats()
   :members:
   :undoc-members:
   :exclude-members: model_config
