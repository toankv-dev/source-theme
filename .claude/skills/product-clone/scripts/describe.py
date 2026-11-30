"""The competitor's description HTML: clean it, list its media, swap them for shopdy copies, cut it into blocks.

clean(html, urls=None)  safe HTML: headings, paragraphs, lists, bold / colour / alignment, pictures, videos.
                        Scripts, iframes, forms, links' targets, classes, ids, on* handlers are dropped.
                        With `urls` ({competitor url: shopdy url}) every picture / video must have a copy, or
                        MissingMedia is raised: nothing of the competitor's host can slip through.
media_urls(html, base)  every picture / video / poster URL, in page order, once.
blocks(html)            [{heading, paragraphs, media}] cut at each h1-h4 (for the page's content sections).
"""

from __future__ import annotations

import html as htmllib
import re
from html.parser import HTMLParser
from typing import Any

from normalize import abs_url, media_type

KEEP = {"h1", "h2", "h3", "h4", "h5", "h6", "p", "br", "strong", "b", "em", "i", "u", "s", "span", "ul", "ol",
        "li", "img", "video", "source", "div", "figure", "figcaption", "blockquote", "hr", "table", "thead",
        "tbody", "tr", "td", "th"}
DROP_WITH_CONTENT = {"script", "style", "iframe", "noscript", "svg", "template", "object", "embed", "form",
                     "button", "select", "textarea", "head", "title"}
VOID = {"br", "img", "hr", "source"}
ATTRS = {
    "img": {"src", "alt", "width", "height"},
    "video": {"src", "poster", "controls", "autoplay", "muted", "loop", "playsinline", "width", "height"},
    "source": {"src", "type"},
    "td": {"colspan", "rowspan"},
    "th": {"colspan", "rowspan"},
}
MEDIA_ATTRS = {"src", "poster"}
STYLE_PROPS = {"color", "background-color", "text-align", "font-weight", "font-style", "font-size",
               "text-decoration", "line-height"}
HEADING = re.compile(r"h[1-4]")


def best_src(attrs: dict[str, str | None]) -> str | None:
    """Lazy-loaded pictures keep a tiny placeholder in src (Selless: /c/96x96/): the real file is in data-src or
    the largest srcset entry."""
    if attrs.get("data-src"):
        return attrs["data-src"]
    for key in ("data-srcset", "srcset"):
        if attrs.get(key):
            entries = [e.split() for e in attrs[key].split(",") if e.strip()]
            def width(e: list[str]) -> int:
                return int(e[1][:-1]) if len(e) > 1 and e[1].endswith("w") and e[1][:-1].isdigit() else 0
            return max(entries, key=width)[0]
    return attrs.get("src")


def media_attrs(tag: str, attrs: list[tuple[str, str | None]], in_video: bool) -> dict[str, str | None] | None:
    """The attributes of one picture / video / source after the lazy-load and poster fixes; None = drop the tag."""
    a = {k.lower(): v for k, v in attrs}
    if tag == "source" and not in_video:
        return None  # <picture> sources: the <img> inside carries the picture
    if tag == "img":
        a["src"] = best_src(a)
    if tag == "video":
        if a.get("poster") and media_type(a["poster"]) == "video":
            a.pop("poster")  # a poster pointing at the clip itself shows nothing
        if "loop" in a and "muted" in a and "controls" not in a:
            a.setdefault("autoplay", None)  # a GIF-like clip: the competitor's script started it
    return a


class MissingMedia(ValueError):
    def __init__(self, urls: list[str]):
        super().__init__(f"{len(urls)} media without a shopdy copy: {urls[:3]}")
        self.urls = urls


def clean_style(style: str) -> str:
    kept = []
    for decl in style.split(";"):
        if ":" not in decl:
            continue
        prop, value = (x.strip() for x in decl.split(":", 1))
        if prop.lower() in STYLE_PROPS and value and "url(" not in value.lower() and "expression" not in value.lower():
            kept.append(f"{prop.lower()}: {value}")
    return "; ".join(kept) + (";" if kept else "")


class _Cleaner(HTMLParser):
    def __init__(self, base: str, urls: dict[str, str] | None):
        super().__init__(convert_charrefs=True)
        self.base, self.urls = base, urls
        self.out: list[str] = []
        self.skip = 0  # depth inside a dropped-with-content element
        self.in_video = 0
        self.missing: list[str] = []
        self.media: list[str] = []

    def _media(self, value: str) -> str:
        full = abs_url(value.strip(), self.base)
        if full not in self.media:
            self.media.append(full)
        if self.urls is None:
            return full
        if full not in self.urls:
            self.missing.append(full)
            return full
        return self.urls[full]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in DROP_WITH_CONTENT:
            if tag not in VOID:
                self.skip += 1
            return
        if self.skip or tag not in KEEP:
            return
        if tag in ("img", "video", "source"):
            fixed = media_attrs(tag, attrs, bool(self.in_video))
            if fixed is None:
                return
            attrs = list(fixed.items())
            if tag == "video":
                self.in_video += 1
        parts = [tag]
        for name, value in attrs:
            name = name.lower()
            if name == "style" and value:
                style = clean_style(value)
                if style:
                    parts.append(f'style="{htmllib.escape(style)}"')
            elif name in ATTRS.get(tag, ()):
                if name in MEDIA_ATTRS:
                    if not value:
                        continue
                    value = self._media(value)
                parts.append(name if value is None else f'{name}="{htmllib.escape(value)}"')
        self.out.append(f"<{' '.join(parts)}>")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if tag in DROP_WITH_CONTENT:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip or tag not in KEEP or tag in VOID:
            return
        if tag == "video":
            self.in_video = max(0, self.in_video - 1)
        self.out.append(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.out.append(htmllib.escape(data, quote=False))


def clean(html: str, urls: dict[str, str] | None = None, base: str = "https://example.invalid/") -> str:
    parser = _Cleaner(base, urls)
    parser.feed(html)
    parser.close()
    if parser.missing:
        raise MissingMedia(sorted(set(parser.missing)))
    return "".join(parser.out).strip()


def media_urls(html: str, base: str = "https://example.invalid/") -> list[str]:
    parser = _Cleaner(base, None)
    parser.feed(html)
    parser.close()
    return parser.media


class _Blocks(HTMLParser):
    def __init__(self, base: str):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.blocks: list[dict[str, Any]] = []
        self.capture: str | None = None  # "heading" | "p"
        self.buf: list[str] = []
        self.skip = 0
        self.in_video = 0

    def _current(self) -> dict[str, Any]:
        if not self.blocks:
            self.blocks.append({"heading": None, "paragraphs": [], "media": []})
        return self.blocks[-1]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in DROP_WITH_CONTENT:
            self.skip += 1
            return
        if self.skip:
            return
        if HEADING.fullmatch(tag):
            self.blocks.append({"heading": None, "paragraphs": [], "media": []})
            self.capture, self.buf = "heading", []
        elif tag in ("p", "li") and self.capture is None:
            self.capture, self.buf = "p", []
        elif tag in ("img", "video", "source"):
            fixed = media_attrs(tag, attrs, bool(self.in_video))
            if tag == "video":
                self.in_video += 1
            src = (fixed or {}).get("src")
            if src:
                url = abs_url(src.strip(), self.base)
                media = self._current()["media"]
                if url not in [m["url"] for m in media]:
                    media.append({"url": url, "type": "video" if tag != "img" else media_type(url)})

    def handle_endtag(self, tag: str) -> None:
        if tag in DROP_WITH_CONTENT:
            self.skip = max(0, self.skip - 1)
            return
        if tag == "video":
            self.in_video = max(0, self.in_video - 1)
        text = " ".join("".join(self.buf).replace("\xa0", " ").split())
        if self.capture == "heading" and HEADING.fullmatch(tag):
            self._current()["heading"] = text
            self.capture = None
        elif self.capture == "p" and tag in ("p", "li"):
            if text:
                self._current()["paragraphs"].append(text)
            self.capture = None

    def handle_data(self, data: str) -> None:
        if self.capture and not self.skip:
            self.buf.append(data)


def blocks(html: str, base: str = "https://example.invalid/") -> list[dict[str, Any]]:
    parser = _Blocks(base)
    parser.feed(html)
    parser.close()
    return [b for b in parser.blocks if b["heading"] or b["paragraphs"] or b["media"]]
