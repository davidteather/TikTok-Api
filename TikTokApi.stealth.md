# TikTokApi.stealth package

This package is a modified version of [playwright_stealth](https://github.com/AtuboDad/playwright_stealth), used to mask the browser as a real browser.

This package is used to prevent TikTok from detecting that you are using a bot.

You probably shouldn't be interacting with this package directly, but rather through the `TikTokApi` class.

Here's some stealth resources that I always keep forgetting, so I'm putting them here:

* [SannySoft Bot Detector](https://bot.sannysoft.com/)
* [Are you headless?](https://arh.antoinevastel.com/bots/areyouheadless)
  : * [DataDome Detector](https://antoinevastel.com/bots/datadome)
* [Am I Unique?](https://amiunique.org/) (cool because they split up the distribution of each field, I don't really use much)

Bot Detection Resources:

* [FingerprintJS on GitHub](https://github.com/fingerprintjs/fingerprintjs)

# TikTokApi.stealth.stealth

<a id="TikTokApi.stealth.stealth.StealthConfig"></a>

### *class* StealthConfig(webdriver: bool = True, webgl_vendor: bool = True, chrome_app: bool = True, chrome_csi: bool = True, chrome_load_times: bool = True, chrome_runtime: bool = True, iframe_content_window: bool = True, media_codecs: bool = True, navigator_hardware_concurrency: int = 4, navigator_languages: bool = False, navigator_permissions: bool = True, navigator_platform: bool = True, navigator_plugins: bool = True, navigator_user_agent: bool = False, navigator_vendor: bool = False, outerdimensions: bool = True, hairline: bool = True, vendor: str = 'Intel Inc.', renderer: str = 'Intel Iris OpenGL Engine', nav_vendor: str = 'Google Inc.', nav_user_agent: str | None = None, nav_platform: str | None = None, languages: Tuple[str, ...] = ('en-US', 'en'), runOnInsecureOrigins: bool | None = None)

Bases: `object`

Playwright stealth configuration that applies stealth strategies to playwright page objects.
The stealth strategies are contained in ./js package and are basic javascript scripts that are executed
on every page.goto() called.
.. note:

```default
All init scripts are combined by playwright into one script and then executed this means
the scripts should not have conflicting constants/variables etc. !
This also means scripts can be extended by overriding enabled_scripts generator:
```
@property
def enabled_scripts():
    yield 'console.log("first script")'
    yield from super().enabled_scripts()
    yield 'console.log("last script")'
```
```

<a id="TikTokApi.stealth.stealth.StealthConfig.webdriver"></a>

#### webdriver *: bool* *= True*

<a id="TikTokApi.stealth.stealth.StealthConfig.webgl_vendor"></a>

#### webgl_vendor *: bool* *= True*

<a id="TikTokApi.stealth.stealth.StealthConfig.chrome_app"></a>

#### chrome_app *: bool* *= True*

<a id="TikTokApi.stealth.stealth.StealthConfig.chrome_csi"></a>

#### chrome_csi *: bool* *= True*

<a id="TikTokApi.stealth.stealth.StealthConfig.chrome_load_times"></a>

#### chrome_load_times *: bool* *= True*

<a id="TikTokApi.stealth.stealth.StealthConfig.chrome_runtime"></a>

#### chrome_runtime *: bool* *= True*

<a id="TikTokApi.stealth.stealth.StealthConfig.iframe_content_window"></a>

#### iframe_content_window *: bool* *= True*

<a id="TikTokApi.stealth.stealth.StealthConfig.media_codecs"></a>

#### media_codecs *: bool* *= True*

<a id="TikTokApi.stealth.stealth.StealthConfig.navigator_hardware_concurrency"></a>

#### navigator_hardware_concurrency *: int* *= 4*

<a id="TikTokApi.stealth.stealth.StealthConfig.navigator_languages"></a>

#### navigator_languages *: bool* *= False*

<a id="TikTokApi.stealth.stealth.StealthConfig.navigator_permissions"></a>

#### navigator_permissions *: bool* *= True*

<a id="TikTokApi.stealth.stealth.StealthConfig.navigator_platform"></a>

#### navigator_platform *: bool* *= True*

<a id="TikTokApi.stealth.stealth.StealthConfig.navigator_plugins"></a>

#### navigator_plugins *: bool* *= True*

<a id="TikTokApi.stealth.stealth.StealthConfig.navigator_user_agent"></a>

#### navigator_user_agent *: bool* *= False*

<a id="TikTokApi.stealth.stealth.StealthConfig.navigator_vendor"></a>

#### navigator_vendor *: bool* *= False*

<a id="TikTokApi.stealth.stealth.StealthConfig.outerdimensions"></a>

#### outerdimensions *: bool* *= True*

<a id="TikTokApi.stealth.stealth.StealthConfig.hairline"></a>

#### hairline *: bool* *= True*

<a id="TikTokApi.stealth.stealth.StealthConfig.vendor"></a>

#### vendor *: str* *= 'Intel Inc.'*

<a id="TikTokApi.stealth.stealth.StealthConfig.renderer"></a>

#### renderer *: str* *= 'Intel Iris OpenGL Engine'*

<a id="TikTokApi.stealth.stealth.StealthConfig.nav_vendor"></a>

#### nav_vendor *: str* *= 'Google Inc.'*

<a id="TikTokApi.stealth.stealth.StealthConfig.nav_user_agent"></a>

#### nav_user_agent *: str | None* *= None*

<a id="TikTokApi.stealth.stealth.StealthConfig.nav_platform"></a>

#### nav_platform *: str | None* *= None*

<a id="TikTokApi.stealth.stealth.StealthConfig.languages"></a>

#### languages *: Tuple[str, ...]* *= ('en-US', 'en')*

<a id="TikTokApi.stealth.stealth.StealthConfig.runOnInsecureOrigins"></a>

#### runOnInsecureOrigins *: bool | None* *= None*

<a id="TikTokApi.stealth.stealth.StealthConfig.enabled_scripts"></a>

#### *property* enabled_scripts

<a id="TikTokApi.stealth.stealth.stealth_async"></a>

### *async* stealth_async(page: Page, config: [StealthConfig](#TikTokApi.stealth.stealth.StealthConfig) | None = None)

stealth the page
