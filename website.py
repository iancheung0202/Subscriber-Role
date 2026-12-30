import datetime
import html
import json
import os
import pathlib
import re
import string
import urllib.parse

import markdown

ROOT = pathlib.Path(__file__).parent
PAGES = ROOT / "pages"
URL = "https://subscriber.gg"
INVITE = f"https://discord.com/oauth2/authorize?client_id=1490081882140840016&scope=bot+applications.commands&permissions=268435456&response_type=code&redirect_uri={URL}/docs/setup"
GITHUB = "https://github.com/iancheung0202/Subscriber-Role"
LAYOUT = string.Template((PAGES / "layout.html").read_text())
RESULTS = {"Verification Successful": "good", "Not Subscribed": "bad"}
counts = {"servers": 0, "accounts": 0}


def render(path: pathlib.Path):
    """Turns a Markdown page into its settings, HTML and headings. {{name}} is a value or a file in pages/parts."""
    values = {
        "date": datetime.datetime.now().strftime("%B %d, %Y"),
        "retention_days": os.environ["TOKEN_RETENTION_DAYS"],
        **{name: f"{count:,}" for name, count in counts.items()},
    }

    def fill(match):
        name = match[1]
        return values.get(name) or (PAGES / "parts" / f"{name}.html").read_text()

    converter = markdown.Markdown(
        extensions=["meta", "tables", "toc", "admonition", "attr_list", "md_in_html"]
    )
    body = converter.convert(re.sub(r"{{(\w+)}}", fill, path.read_text()))
    meta = {key: value[0] for key, value in converter.Meta.items()}
    return meta, body, converter.toc_tokens


def layout(
    title: str, description: str, main: str, path: str = None, kind: str = "", data=None
) -> str:
    notice = os.environ.get("SITE_NOTICE")
    address = (
        f'<link rel="canonical" href="{URL}{path}">\n<meta property="og:url" content="{URL}{path}">'
        if path is not None
        else '<meta name="robots" content="noindex">'
    )
    return LAYOUT.substitute(
        title=html.escape(title),
        description=html.escape(description),
        address=address,
        kind=kind,
        data=(
            f'<script type="application/ld+json">{json.dumps(data)}</script>'
            if data
            else ""
        ),
        notice=f"<aside>{markdown.markdown(notice)}</aside>" if notice else "",
        main=main,
    )


def page(name: str) -> str:
    meta, body, _ = render(PAGES / f"{name}.md")
    path = "/" if name == "home" else f"/{name}"
    data = name == "home" and {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": f"{URL}/#website",
                "name": "Subscriber Role",
                "alternateName": "subscriber.gg",
                "url": f"{URL}/",
                "description": meta["description"],
            },
            {
                "@type": "SoftwareApplication",
                "name": "Subscriber Role",
                "url": f"{URL}/",
                "description": meta["description"],
                "applicationCategory": "CommunicationApplication",
                "operatingSystem": "Discord",
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                "author": {"@type": "Person", "name": "Ian Cheung"},
                "sameAs": GITHUB,
            },
        ],
    }
    kind = "home" if name == "home" else "text"
    return layout(meta["title"], meta["description"], body, path, kind, data)


def result(title: str, content: str, state: str = None) -> str:
    kind = RESULTS.get(title, "warn")
    link = (
        f'<a href="/verify?state={urllib.parse.quote(state)}">Try again</a>'
        if state
        else '<a href="/">Return to Home</a>'
    )
    main = f'<div class="card {kind}"><img src="/static/art/{kind}.svg" alt="" width="92" height="92"><h1>{title}</h1><p>{content}</p><p>{link}</p></div>'
    description = re.sub("<[^>]+>", "", content)[:160]
    return layout(f"{title} - Subscriber Role", description, main, kind="result")


def docs() -> list:
    """Every page of the documentation, in the order of the sidebar."""
    pages = []
    for path in (PAGES / "docs").glob("*.md"):
        meta, body, headings = render(path)
        name = path.stem
        address = "/docs" if name == "index" else f"/docs/{name}"
        pages.append({**meta, "name": name, "path": address, "body": body})
        pages[-1]["headings"] = headings[0]["children"]
    return sorted(pages, key=lambda page: int(page["order"]))


def sidebar(pages: list, current: dict) -> str:
    links, group = [], None
    for page in pages:
        if page["group"] != group:
            group = page["group"]
            links.append(f"<h2>{group}</h2>")
        here = ' aria-current="page"' if page is current else ""
        links.append(
            f'<a href="{page["path"]}"{here}>{page.get("nav", page["title"])}</a>'
        )
    return "\n".join(links)


def doc(name: str, added: bool = False):
    pages = docs()
    current = next((page for page in pages if page["name"] == name), None)
    if not current:
        return None
    index = pages.index(current)
    menu = sidebar(pages, current)
    banner = (
        '<div class="card good"><img src="/static/art/good.svg" alt="" width="92" height="92">'
        "<h2>Subscriber Role is now in your server</h2>"
        "<p>One step left: choose your YouTube channel and the role subscribers get.</p>"
        "<p>Run <code>/setup</code> in your server. The guide below walks you through it.</p></div>"
        if added
        else ""
    )
    contents = "".join(
        f'<a href="#{heading["id"]}">{heading["name"]}</a>'
        for heading in current["headings"]
    )
    pager = "".join(
        f'<a href="{page["path"]}" rel="{rel}"><small>{label}</small>{page["title"]}</a>'
        for rel, label, page in (
            ("prev", "Previous", pages[index - 1] if index else None),
            ("next", "Next", pages[index + 1] if index + 1 < len(pages) else None),
        )
        if page
    )
    main = f"""<nav class="pages">{menu}</nav>
<article>
<details class="pages"><summary>All pages</summary>{menu}</details>
{banner}
<p class="trail"><a href="/docs">Documentation</a> / {current["group"]}</p>
{current["body"]}
<nav class="pager">{pager}</nav>
<p class="edit"><a href="{GITHUB}/blob/main/pages/docs/{name}.md">Edit this page on GitHub</a></p>
</article>
<nav class="contents"><h2>On this page</h2>{contents}</nav>"""
    data = {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": current["title"],
        "description": current["description"],
        "url": URL + current["path"],
        "isPartOf": {"@id": f"{URL}/#website"},
    }
    title = f'{current["title"]} - Subscriber Role Docs'
    return layout(title, current["description"], main, current["path"], "docs", data)


def search() -> list:
    return [
        {
            "title": page["title"],
            "path": page["path"],
            "text": re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", page["body"])),
        }
        for page in docs()
    ]


def addresses() -> list:
    return ["/", *(page["path"] for page in docs()), "/privacy", "/terms"]


def sitemap() -> str:
    urls = "".join(f"<url><loc>{URL}{path}</loc></url>" for path in addresses())
    return f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>'


def llms() -> str:
    home, _, _ = render(PAGES / "home.md")
    lines = [
        "# Subscriber Role",
        "",
        f"> {home['description']}",
        "",
        "Server admins add the bot and run `/setup`. Members run `/verify` and sign in with Google. The bot is free for one YouTube channel per server and open source.",
        "",
        "## Documentation",
        "",
        *(
            f"- [{page['title']}]({URL}{page['path']}): {page['description']}"
            for page in docs()
        ),
        "",
        "## Other pages",
        "",
        f"- [Home]({URL}/)",
        f"- [Add the bot to a server]({URL}/invite)",
        f"- [Privacy Policy]({URL}/privacy)",
        f"- [Terms of Service]({URL}/terms)",
        f"- [Source code]({GITHUB})",
    ]
    return "\n".join(lines) + "\n"
