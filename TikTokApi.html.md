<a id="tiktok-api-main"></a>

<a id="tiktokapi-package"></a>

<a id="tiktokapi-main-class"></a>

# TikTokApi

The main class. It opens the browser, manages sessions and sends requests. See [Sessions](sessions.html.md) for how to set it up.

<a id="module-TikTokApi.tiktok"></a>

<a id="TikTokApi.tiktok.TikTokApi"></a>

### *class* TikTokApi(logging_level: int = 30, logger_name: str | None = None)

The main TikTokApi class that contains all the endpoints.

### Example

```python
from TikTokApi import TikTokApi
api = TikTokApi()
```

<a id="TikTokApi.tiktok.TikTokApi.user"></a>

#### user

alias of [`User`](api/user.html.md#TikTokApi.api.user.User)

<a id="TikTokApi.tiktok.TikTokApi.video"></a>

#### video

alias of [`Video`](api/video.html.md#TikTokApi.api.video.Video)

<a id="TikTokApi.tiktok.TikTokApi.sound"></a>

#### sound

alias of [`Sound`](api/sound.html.md#TikTokApi.api.sound.Sound)

<a id="TikTokApi.tiktok.TikTokApi.hashtag"></a>

#### hashtag

alias of [`Hashtag`](api/hashtag.html.md#TikTokApi.api.hashtag.Hashtag)

<a id="TikTokApi.tiktok.TikTokApi.comment"></a>

#### comment

alias of [`Comment`](api/comment.html.md#TikTokApi.api.comment.Comment)

<a id="TikTokApi.tiktok.TikTokApi.trending"></a>

#### trending

alias of [`Trending`](api/trending.html.md#TikTokApi.api.trending.Trending)

<a id="TikTokApi.tiktok.TikTokApi.search"></a>

#### search

alias of [`Search`](api/search.html.md#TikTokApi.api.search.Search)

<a id="TikTokApi.tiktok.TikTokApi.playlist"></a>

#### playlist

alias of [`Playlist`](api/playlist.html.md#TikTokApi.api.playlist.Playlist)

<a id="TikTokApi.tiktok.TikTokApi.create_sessions"></a>

#### *async* create_sessions(num_sessions: int = 5, headless: bool = True, ms_tokens: str | list[str] | None = None, proxies: list[dict[str, Any] | ProxySettings] | None = None, proxy_provider: ProxyProvider | None = None, proxy_algorithm: Algorithm | None = None, sleep_after: int = 1, starting_url: str = 'https://www.tiktok.com', context_options: dict[str, Any] | None = None, override_browser_args: list[str] | None = None, cookies: list[dict[str, Any]] | None = None, suppress_resource_load_types: list[str] | None = None, browser: str = 'chromium', executable_path: str | None = None, page_factory: Callable[[BrowserContext], Awaitable[Page]] | None = None, browser_context_factory: Callable[[Playwright], Awaitable[BrowserContext]] | None = None, timeout: int = 30000, enable_session_recovery: bool = True, allow_partial_sessions: bool = False, min_sessions: int | None = None)

Create sessions for use within the TikTokApi class.

These sessions are what will carry out requesting your data from TikTok.

* **Parameters:**
  * **num_sessions** (*int*) -- The amount of sessions you want to create.
  * **headless** (*bool*) -- Whether or not you want the browser to be headless.
  * **ms_tokens** (*str* *|* *list* *[**str* *]*) -- One msToken or a list of msTokens to use for the sessions, you can get these from your cookies after visiting TikTok.
    If you don't provide any, the sessions will try to get them themselves, but this is not guaranteed to work.
  * **proxies** (*list*) -- **DEPRECATED - Use proxy_provider instead.** A list of proxies to use for the sessions.
    This parameter is maintained for backwards compatibility but will be removed in a future version.
  * **proxy_provider** (*ProxyProvider* *|* *None*) -- A ProxyProvider instance for smart proxy rotation.
    See examples/proxy_provider_example.py for usage examples. Full documentation: [https://go.dteather.com/proxyproviders-docs?src=tiktokapi&placement=proxy-docs](https://go.dteather.com/proxyproviders-docs?src=tiktokapi&placement=proxy-docs)
  * **proxy_algorithm** (*Algorithm* *|* *None*) -- Algorithm for proxy selection (RoundRobin, Random, First, or custom) per session.
    Only used with proxy_provider. Defaults to RoundRobin if not specified.
  * **sleep_after** (*int*) -- The amount of time to sleep after creating a session, this is to allow the msToken to be generated.
  * **starting_url** (*str*) -- The url to start the sessions on, this is usually [https://www.tiktok.com](https://www.tiktok.com).
  * **context_options** (*dict*) -- Options to pass to the playwright context.
  * **override_browser_args** (*list* *[**str* *]*) -- Command line arguments to pass to the browser.
  * **cookies** (*list* *[**dict* *]*) -- Sets of cookies such as {'name': 'value'}. Each session picks one set at random.
  * **suppress_resource_load_types** (*list* *[**str* *]*) -- Types of resources to suppress playwright from loading, excluding more types will make playwright faster.. Types: document, stylesheet, image, media, font, script, textrack, xhr, fetch, eventsource, websocket, manifest, other.
  * **browser** (*str*) -- firefox, chromium, or webkit; default is chromium
  * **executable_path** (*str*) -- Path to the browser executable
  * **page_factory** (*Callable* *[* *[**BrowserContext* *]* *,* *Awaitable* *[**Page* *]* *]*) -- Optional async function for instantiating pages.
  * **browser_context_factory** (*Callable* *[* *[**Playwright* *]* *,* *Awaitable* *[**BrowserContext* *]* *]*) -- Optional async function for creating browser contexts. When provided, you can choose any browser (chromium/firefox/webkit) inside the factory, and the 'browser' parameter is ignored.
  * **timeout** (*int*) -- The timeout in milliseconds for page navigation
  * **enable_session_recovery** (*bool*) -- Replace a session whose page, context or browser died, reusing these settings (default: True). A session that TikTok blocks is never replaced. False turns this off.
  * **allow_partial_sessions** (*bool*) -- If True, succeed even if some sessions fail to create. If False (default), fail if any session fails
  * **min_sessions** (*int* *|* *None*) -- Minimum number of sessions required. Only used if allow_partial_sessions=True. If None, defaults to 1.

### Example

```python
from TikTokApi import TikTokApi

async with TikTokApi() as api:
    await api.create_sessions(num_sessions=5, ms_tokens=['msToken1', 'msToken2'])
```

Proxy Provider Usage:
: For proxy provider examples with different algorithms and configurations,
  see examples/proxy_provider_example.py

Custom Launchers:
: To set up the browser or page yourself when the session is being created,
  you may use the keyword arguments browser_context_factory and page_factory.
  These arguments are callable functions that TikTok-Api will use to launch your browser and pages,
  and allow you to perform custom actions on the page before the session is created.
  You can find examples in the test file: tests/test_custom_launchers.py

<a id="TikTokApi.tiktok.TikTokApi.close_sessions"></a>

#### *async* close_sessions()

Close all the sessions. Should be called when you're done with the TikTokApi object

This is called automatically when using the TikTokApi with "with"

<a id="TikTokApi.tiktok.TikTokApi.generate_js_fetch"></a>

#### generate_js_fetch(method: str, url: str, headers: dict) → str

Generate a javascript fetch function for use in playwright

<a id="TikTokApi.tiktok.TikTokApi.set_session_cookies"></a>

#### *async* set_session_cookies(session, cookies)

Set the cookies for a session

* **Parameters:**
  * **session** ([*TikTokPlaywrightSession*](#TikTokApi.tiktok.TikTokPlaywrightSession)) -- The session to set the cookies for.
  * **cookies** (*list* *[**dict* *]*) -- The cookies to set for the session, in Playwright's format.

<a id="TikTokApi.tiktok.TikTokApi.get_session_cookies"></a>

#### *async* get_session_cookies(session)

Get the cookies for a session

* **Parameters:**
  **session** ([*TikTokPlaywrightSession*](#TikTokApi.tiktok.TikTokPlaywrightSession)) -- The session to get the cookies for.
* **Returns:**
  The cookies for the session.
* **Return type:**
  dict

<a id="TikTokApi.tiktok.TikTokApi.run_fetch_script"></a>

#### *async* run_fetch_script(url: str, headers: dict, \*\*kwargs)

Execute a javascript fetch function in a session

* **Parameters:**
  * **url** (*str*) -- The url to fetch.
  * **headers** (*dict*) -- The headers to use for the fetch.
* **Returns:**
  The result of the fetch. Seems to be a string or dict
* **Return type:**
  any

<a id="TikTokApi.tiktok.TikTokApi.generate_x_bogus"></a>

#### *async* generate_x_bogus(url: str, \*\*kwargs)

Generate the X-Bogus header for a url

<a id="TikTokApi.tiktok.TikTokApi.sign_url"></a>

#### *async* sign_url(url: str, \*\*kwargs)

Sign a url

<a id="TikTokApi.tiktok.TikTokApi.make_request"></a>

#### *async* make_request(url: str, headers: dict | None = None, params: dict | None = None, retries: int = 3, exponential_backoff: bool = True, \*\*kwargs)

Makes a request to TikTok through a session.

* **Parameters:**
  * **url** (*str*) -- The url to make the request to. End it with a slash, or TikTok's page won't sign the request.
  * **headers** (*dict*) -- The headers to use for the request.
  * **params** (*dict*) -- The params to use for the request. Pass an empty dict if you have none.
  * **retries** (*int*) -- The total attempts for invalid JSON, or for a session that breaks during the request. Empty responses are not retried.
  * **exponential_backoff** (*bool*) -- Whether or not to use exponential backoff when retrying the request.
  * **session_index** (*int*) -- The index of the session you want to use, if not provided a random session will be used.
* **Returns:**
  The json response from TikTok. It can be an error from TikTok, so check status_code.
* **Return type:**
  dict
* **Raises:**
  * [**EmptyResponseException**](#TikTokApi.exceptions.EmptyResponseException) -- If TikTok refuses the request.
  * **Exception** -- If the request fails.

<a id="TikTokApi.tiktok.TikTokApi.stop_playwright"></a>

#### *async* stop_playwright()

Stop the playwright browser.

Note: It's better to use close_sessions() which calls this automatically.

<a id="TikTokApi.tiktok.TikTokApi.get_session_content"></a>

#### *async* get_session_content(url: str, \*\*kwargs)

Get the HTML of the page the session has open. The url is not used.

<a id="TikTokApi.tiktok.TikTokApi.get_resource_stats"></a>

#### get_resource_stats() → dict

Get statistics about current resource usage.

Useful for monitoring and detecting potential memory leaks.

* **Returns:**
  Statistics including session count, browser status, etc.
* **Return type:**
  dict

<a id="TikTokApi.tiktok.TikTokApi.health_check"></a>

#### *async* health_check() → dict

Perform a health check on all resources.

This actively validates all sessions and returns detailed health info.
Useful for monitoring and debugging.

* **Returns:**
  Health check results
* **Return type:**
  dict

<a id="TikTokApi.tiktok.TikTokPlaywrightSession"></a>

### *class* TikTokPlaywrightSession(context: Any, page: Any, proxy: ProxySettings | dict[str, Any] | None = None, params: dict | None = None, headers: dict | None = None, ms_token: str | None = None, base_url: str = 'https://www.tiktok.com', is_valid: bool = True)

A TikTok session using Playwright

<a id="TikTokApi.tiktok.TikTokPlaywrightSession.context"></a>

#### context *: Any*

<a id="TikTokApi.tiktok.TikTokPlaywrightSession.page"></a>

#### page *: Any*

<a id="TikTokApi.tiktok.TikTokPlaywrightSession.proxy"></a>

#### proxy *: ProxySettings | dict[str, Any] | None* *= None*

<a id="TikTokApi.tiktok.TikTokPlaywrightSession.params"></a>

#### params *: dict | None* *= None*

<a id="TikTokApi.tiktok.TikTokPlaywrightSession.headers"></a>

#### headers *: dict | None* *= None*

<a id="TikTokApi.tiktok.TikTokPlaywrightSession.ms_token"></a>

#### ms_token *: str | None* *= None*

<a id="TikTokApi.tiktok.TikTokPlaywrightSession.base_url"></a>

#### base_url *: str* *= 'https://www.tiktok.com'*

<a id="TikTokApi.tiktok.TikTokPlaywrightSession.is_valid"></a>

#### is_valid *: bool* *= True*

<a id="tiktokapi-exceptions-module"></a>

## Exceptions

Import these from `TikTokApi.exceptions`. [Troubleshooting](troubleshooting.html.md) covers `EmptyResponseException`, the one you are most likely to see.

<a id="module-TikTokApi.exceptions"></a>

<a id="TikTokApi.exceptions.TikTokException"></a>

### *exception* TikTokException(raw_response, message, error_code=None)

Bases: `Exception`

Generic exception that all other TikTok errors are children of.

<a id="TikTokApi.exceptions.CaptchaException"></a>

### *exception* CaptchaException(raw_response, message, error_code=None)

Bases: [`TikTokException`](#TikTokApi.exceptions.TikTokException)

TikTok is showing captcha. The library does not raise this today.

<a id="TikTokApi.exceptions.NotFoundException"></a>

### *exception* NotFoundException(raw_response, message, error_code=None)

Bases: [`TikTokException`](#TikTokApi.exceptions.TikTokException)

TikTok indicated that this object does not exist. The library does not raise this today. It raises InvalidResponseException instead.

<a id="TikTokApi.exceptions.EmptyResponseException"></a>

### *exception* EmptyResponseException(raw_response, message, error_code=None)

Bases: [`TikTokException`](#TikTokApi.exceptions.TikTokException)

TikTok sent back an empty response, which means it refused the request, or sent 5 empty pages in a row partway through a list. The Troubleshooting page lists what to try.

<a id="TikTokApi.exceptions.SoundRemovedException"></a>

### *exception* SoundRemovedException(raw_response, message, error_code=None)

Bases: [`TikTokException`](#TikTokApi.exceptions.TikTokException)

This TikTok sound has no id from being removed by TikTok. The library does not raise this today.

<a id="TikTokApi.exceptions.InvalidJSONException"></a>

### *exception* InvalidJSONException(raw_response, message, error_code=None)

Bases: [`TikTokException`](#TikTokApi.exceptions.TikTokException)

TikTok returned invalid JSON.

<a id="TikTokApi.exceptions.InvalidResponseException"></a>

### *exception* InvalidResponseException(raw_response, message, error_code=None)

Bases: [`TikTokException`](#TikTokApi.exceptions.TikTokException)

The response from TikTok was invalid, or the user, video, hashtag, sound or playlist does not exist.

<a id="tiktokapi-helpers-module"></a>

## Helpers

<a id="TikTokApi.helpers.extract_video_id_from_url"></a>

### extract_video_id_from_url(url, headers=None, proxy=None)

<a id="TikTokApi.helpers.random_choice"></a>

### random_choice(choices: list | None)

Return a random choice from a list, or None if the list is empty

<a id="TikTokApi.helpers.requests_cookie_to_playwright_cookie"></a>

### requests_cookie_to_playwright_cookie(req_c)
