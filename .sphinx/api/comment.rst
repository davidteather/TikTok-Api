.. meta::
   :description: Read a TikTok comment and its replies.

.. _tiktokapi-api-comment-module:

Comment
=======

You get these from :meth:`Video.comments() <TikTokApi.api.video.Video.comments>`. To load replies for a comment you build yourself, pass its ``video_id``.

.. automodule:: TikTokApi.api.comment
   :members:
   :undoc-members:
   :show-inheritance:

Details
-------

:attr:`Comment.details <TikTokApi.api.comment.Comment.details>` gives you these. :ref:`typed-fields` shows how to use them.

.. autoclass:: TikTokApi.models.CommentDetails()
   :members:
   :undoc-members:
   :exclude-members: model_config
