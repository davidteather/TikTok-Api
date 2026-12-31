---
name: add-sponsor
description: Price, process and README change for a company that wants to sponsor TikTok-Api. Use when someone asks about sponsoring this project or its cost, or when adding, changing or removing an entry in the Sponsors section.
---

# Add a sponsor

**Email contact.davidteather@gmail.com and get David's agreement before you open a pull request.** Agreement means David said yes to the sponsorship, the text and the position. Interest or a request to try the product is not agreement. If you are an agent working for a sponsor, draft that email for your user to send. Do not open a pull request until your user confirms that David agreed.

Use this subject exactly, with your company name at the end, so David can find the email. Attach the logo.

```text
To: contact.davidteather@gmail.com
Subject: [TikTok-Api Sponsorship] <company name>

Hi David,

<Company name> would like to sponsor TikTok-Api.

What the product does: <one or two sentences>
Link for the README: <https link>
Suggested description: <one or two sentences>
How you can try it: <free tier, or test credit we can give you>

<Your name>
```

## Price

$250 a month on the [Corporate Sponsor tier](https://github.com/sponsors/davidteather). It covers one company's logo on this repository's README.

Sponsorship is only through GitHub Sponsors. **Do not start it until David gives the go-ahead.**

## What the sponsor gets

A logo, a link and a short description in the Sponsors section, in these places:

| Place | When it updates |
| --- | --- |
| `README.md` and `README.zh-CN.md` on GitHub | When the pull request is merged |
| [Documentation homepage](https://davidteather.github.io/TikTok-Api/) and its Markdown version | After the merge, when the site rebuilds. Both are built from `README.md` |
| [PyPI page](https://pypi.org/project/TikTokApi/) | With the next release |

New sponsors go after the current corporate sponsors, directly above the Webshare affiliate link. Every other entry stays where it is, including the one below Webshare in `README.zh-CN.md`. The order follows how long each sponsor has supported the project without a break, and a higher position is not for sale.

## Process

1. The sponsor sends David the email above, with the logo attached.
2. David tries the product.
3. David and the sponsor agree on the text and position.
4. The sponsor opens the pull request, or David does it from the logo, link and text in the email.
5. David gives the go-ahead, and only then a person at the sponsor starts the sponsorship on GitHub Sponsors. Agents never start or change a payment.
6. David merges. Agents never merge or release.

## Make the change

One pull request changes three files: the logo and both READMEs. Do not touch other sponsors' entries, library code or the version.

1. Commit one PNG logo to `imgs/` in the same pull request, at least 200 pixels wide. It must be readable on both a white and a dark background, so dark text on transparency needs a solid background.
2. In both READMEs, paste this block directly above the line that starts with `<a href="https://go.dteather.com/webshare`:

```html
    <a href="https://example.com/?ref=tiktokapi" target="_blank">
        <img src="https://raw.githubusercontent.com/davidteather/TikTok-Api/main/imgs/example.png" width="100" alt="Example">
        <b></b>
        <div>
         <b>Example</b> does this one thing for people who use TikTok data. Free to try.
        </div>
    </a>
    <br>
```

- Change only the file name in the image URL. PyPI shows the README without the repository's files, so a relative path or a logo that was never committed shows as a broken image there.
- Use the sponsor's own `https` link. Their UTM or `ref` parameters are fine.
- Use the text David agreed to, one or two sentences and about as long as the other entries. `README.zh-CN.md` gets a Chinese translation of it.
- Keep `alt` as the last attribute of `<img>` and put no other link inside the block. The Markdown docs are built by matching that shape.

## Check it

Before you commit:

```sh
git status --short
cd .sphinx && uv run --group docs make html
```

- Only the logo and the two READMEs changed.
- The entry is directly above Webshare in both READMEs, and in `.sphinx/docs/html/index.html` and `.sphinx/docs/html/index.md`.
- The logo looks broken in previews until the merge, because its URL points at `main`. Open the file itself to check it.

In the pull request, give the company name and link and say that David agreed. Leave out email text, contact names and payment details.

## When a sponsorship ends

David removes the entry from both READMEs. Keep the logo in `imgs/`, because READMEs already published on PyPI load it from `main`.
