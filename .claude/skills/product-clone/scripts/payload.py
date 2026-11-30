"""source/product.json + the shopdy copies of its media -> the body of POST /api/products (pure: no network).

urls = {competitor url: shopdy url} (media.json after upload). Every picture the product uses must have a copy:
a missing one raises describe.MissingMedia instead of sending the competitor's URL to shopdy.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

import describe
from normalize import money


def url_map(media: list[dict[str, Any]]) -> dict[str, str]:
    return {m["url"]: m["shopdyUrl"] for m in media if m.get("shopdyUrl")}


def _copy(url: str | None, urls: dict[str, str]) -> str | None:
    if not url:
        return None
    if url not in urls:
        raise describe.MissingMedia([url])
    return urls[url]


def variant_rows(product: dict[str, Any], urls: dict[str, str]) -> list[dict[str, Any]]:
    """One row per visible combination; sold out at the competitor = still on sale here (decision 3)."""
    rows = []
    for v in product["variants"]:
        row: dict[str, Any] = {f"option{i}": value for i, value in enumerate(v["options"], 1)}
        row["price"] = money(v["price"])
        if v.get("compareAt"):
            row["compareAtPrice"] = money(v["compareAt"])
        image = _copy(v.get("image"), urls)
        if image:
            row["imageUrl"] = image
        row["isActive"] = True
        rows.append(row)
    return rows


def media_rows(product: dict[str, Any], urls: dict[str, str]) -> list[dict[str, Any]]:
    return [{"mediaType": m["type"], "url": _copy(m["url"], urls), "position": i}
            for i, m in enumerate(product["media"])]


def create_body(product: dict[str, Any], urls: dict[str, str]) -> dict[str, Any]:
    body = {
        "title": product["title"],
        "status": "draft",
        "description": describe.clean(product["descriptionHtml"], urls, base=product["source"]["url"]),
        "options": [{"name": o["name"], "position": i, "values": o["values"]}
                    for i, o in enumerate(product["options"], 1)],
        "variants": variant_rows(product, urls),
        "media": media_rows(product, urls),
    }
    if not body["options"]:
        body.pop("options")
    return body


def foreign_hosts(product: dict[str, Any], media: list[dict[str, Any]]) -> set[str]:
    """The competitor's hosts: its page and every host its media came from."""
    hosts = {urlparse(product["source"]["url"]).hostname or ""}
    hosts |= {urlparse(m["url"]).hostname or "" for m in media}
    return {h.removeprefix("www.") for h in hosts if h}


def leaks(text: str, hosts: set[str]) -> list[str]:
    return sorted(h for h in hosts if h in text)
