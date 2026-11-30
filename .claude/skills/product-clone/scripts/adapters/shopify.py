"""Shopify product pages: the product's own JSON, not the HTML.

extra_urls(url) asks for /products/<handle>.js (prices in cents, `media` with videos) and /products/<handle>.json
({"product": …}, prices as strings, `images` with ids). parse() takes the first that answered; both shapes (and a
products.json entry) are read the same way. Options may be names (.js) or {name, values} (.json).
"""

from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import urlparse

from normalize import abs_url, money, new_product

HANDLE = re.compile(r"/products/([^/?#.]+)")


def detect(html: str) -> bool:
    return bool(re.search(r"cdn\.shopify\.com|Shopify\.(shop|theme)", html)) and bool(HANDLE.search(html))


def extra_urls(url: str) -> list[str]:
    parts = urlparse(url)
    m = HANDLE.search(parts.path)
    if not m:
        return []
    base = f"{parts.scheme}://{parts.netloc}/products/{m.group(1)}"
    return [base + ".js", base + ".json"]


def product_json(extra: dict[str, str] | None) -> dict[str, Any] | None:
    for key in sorted(extra or {}, key=lambda k: not k.endswith(".js")):  # .js first: it has videos
        try:
            data = json.loads(extra[key])
        except (json.JSONDecodeError, TypeError):
            continue
        data = data.get("product", data) if isinstance(data, dict) else None
        if isinstance(data, dict) and data.get("variants"):
            return data
    return None


def price(value: Any) -> str | None:
    """.js gives cents as integers, .json gives "19.99" strings."""
    if isinstance(value, int):
        return money(value / 100)
    return money(value)


def best_video(media: dict[str, Any]) -> str | None:
    sources = [s for s in media.get("sources", []) if "mp4" in (s.get("format", "") + s.get("mime_type", ""))]
    if not sources:
        return None
    return max(sources, key=lambda s: s.get("height") or 0).get("url")


def parse(html: str, url: str, extra: dict[str, str] | None = None) -> dict[str, Any]:
    data = product_json(extra)
    if data is None:
        raise ValueError("Shopify page without its product JSON (/products/<handle>.js did not answer)")
    product = new_product(url, "shopify")
    product["title"] = (data.get("title") or "").strip()
    product["descriptionHtml"] = data.get("description") or data.get("body_html") or ""

    variants = data["variants"]
    names: list[str] = []
    values: list[list[str]] = []
    for i, opt in enumerate(data.get("options") or []):
        name = opt if isinstance(opt, str) else opt.get("name", f"Option {i + 1}")
        vals = [] if isinstance(opt, str) else [str(v) for v in opt.get("values", [])]
        if not vals:  # .js names only: values in variant order
            vals = list(dict.fromkeys(str(v.get(f"option{i + 1}")) for v in variants if v.get(f"option{i + 1}")))
        names.append(name)
        values.append(vals)
    if names == ["Title"] and values == [["Default Title"]]:
        names, values = [], []  # Shopify's placeholder for a product without options
    product["options"] = [{"name": n, "values": v} for n, v in zip(names, values)]

    images_by_id = {img.get("id"): img.get("src") for img in data.get("images", []) if isinstance(img, dict)}
    for v in variants:
        image = (v.get("featured_image") or {}).get("src") or images_by_id.get(v.get("image_id"))
        product["variants"].append({
            "options": [str(v.get(f"option{i + 1}")) for i in range(len(names))],
            "price": price(v.get("price")),
            "compareAt": price(v.get("compare_at_price")),
            "image": abs_url(image, url) if image else None,
            "available": bool(v.get("available", True)),
        })

    if data.get("media"):
        for m in data["media"]:
            if m.get("media_type") == "video" and best_video(m):
                product["media"].append({"url": abs_url(best_video(m), url), "type": "video"})
            elif m.get("media_type") == "image" and m.get("src"):
                product["media"].append({"url": abs_url(m["src"], url), "type": "image"})
    else:
        for img in data.get("images", []):
            src = img if isinstance(img, str) else img.get("src")
            if src:
                product["media"].append({"url": abs_url(src, url), "type": "image"})
    return product
