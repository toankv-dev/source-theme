"""Any other page: schema.org Product JSON-LD, else Open Graph. Always matches (tried last).

It cannot read options or a variant table: one variant, every field it is not sure of listed in `guessed`, and
fetch_product.py says to ask the user before creating the product.
"""

from __future__ import annotations

import html as htmllib
import json
import re
from typing import Any

from normalize import abs_url, media_type, money, new_product

LD = re.compile(r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>', re.S | re.I)


def detect(html: str) -> bool:
    return True


def _nodes(data: Any) -> list[dict[str, Any]]:
    if isinstance(data, list):
        return [n for item in data for n in _nodes(item)]
    if isinstance(data, dict):
        return [data] + _nodes(data.get("@graph", []))
    return []


def ld_product(html: str) -> dict[str, Any] | None:
    for raw in LD.findall(html):
        try:
            data = json.loads(raw.strip())
        except json.JSONDecodeError:
            continue
        for node in _nodes(data):
            kind = node.get("@type")
            kinds = kind if isinstance(kind, list) else [kind]
            if "Product" in kinds or "ProductGroup" in kinds:
                return node
    return None


def meta(html: str, prop: str) -> str | None:
    m = re.search(rf'<meta[^>]+(?:property|name)="{re.escape(prop)}"[^>]+content="([^"]*)"', html, re.I)
    return htmllib.unescape(m.group(1)) if m else None


def _images(value: Any) -> list[str]:
    items = value if isinstance(value, list) else [value]
    out = []
    for item in items:
        url = item.get("url") or item.get("contentUrl") if isinstance(item, dict) else item
        if isinstance(url, str) and url:
            out.append(url)
    return out


def _offer(offers: Any) -> dict[str, Any]:
    if isinstance(offers, list):
        offers = offers[0] if offers else {}
    if not isinstance(offers, dict):
        return {}
    if offers.get("@type") == "AggregateOffer":
        return {"price": offers.get("lowPrice") or offers.get("price"), "availability": offers.get("availability")}
    return offers


def parse(html: str, url: str, extra: dict[str, str] | None = None) -> dict[str, Any]:
    product = new_product(url, "generic")
    node = ld_product(html) or {}
    product["title"] = (node.get("name") or meta(html, "og:title") or "").strip()
    text = node.get("description") or meta(html, "og:description") or ""
    product["descriptionHtml"] = "".join(f"<p>{htmllib.escape(p.strip())}</p>" for p in text.split("\n") if p.strip())
    images = _images(node.get("image")) or _images(meta(html, "og:image"))
    product["media"] = [{"url": abs_url(u, url), "type": media_type(u)} for u in dict.fromkeys(images)]
    offer = _offer(node.get("offers"))
    price = money(offer.get("price") or meta(html, "product:price:amount") or meta(html, "og:price:amount"))
    product["variants"] = [{
        "options": [],
        "price": price,
        "compareAt": None,
        "image": product["media"][0]["url"] if product["media"] else None,
        "available": "OutOfStock" not in str(offer.get("availability", "")),
    }]
    product["guessed"] = ["options", "variants", "compareAt", "description"] + ([] if price else ["price"])
    if not node:
        product["guessed"].append("title (Open Graph)")
    return product
