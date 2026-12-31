class TikTokException(Exception):
    """Generic exception that all other TikTok errors are children of."""

    def __init__(self, raw_response, message, error_code=None):
        self.error_code = error_code
        self.raw_response = raw_response
        self.message = message
        super().__init__(self.message)

    def __str__(self):
        return f"{self.error_code} -> {self.message}"


class CaptchaException(TikTokException):
    """TikTok is showing captcha. The library does not raise this today."""


class NotFoundException(TikTokException):
    """TikTok indicated that this object does not exist. The library does not raise this today. It raises InvalidResponseException instead."""


class EmptyResponseException(TikTokException):
    """TikTok sent back an empty response, which means it refused the request, or sent 5 empty pages in a row partway through a list. The Troubleshooting page lists what to try."""


class SoundRemovedException(TikTokException):
    """This TikTok sound has no id from being removed by TikTok. The library does not raise this today."""


class InvalidJSONException(TikTokException):
    """TikTok returned invalid JSON."""


class InvalidResponseException(TikTokException):
    """The response from TikTok was invalid, or the user, video, hashtag, sound or playlist does not exist."""
