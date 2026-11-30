"""The one product shape every adapter returns (source/product.json), and its checks.

{
  "source":   {"url", "platform": "selless" | "shopify" | "generic"},
  "title":    str,
  "descriptionHtml": str,                      # raw competitor HTML; describe.py cleans it
  "options":  [{"name": str, "values": [str]}],          # ≤ 3, values in the competitor's order
  "variants": [{"options": [str], "price": "16.99", "compareAt": "89.99" | None,
                "image": url | None, "available": bool}],  # one per visible combination
  "media":    [{"url": url, "type": "image" | "video"}],   # the gallery, in order
  "offers":   [{"text": str, ...}],             # what the competitor promises (info only)
  "colors":   {name: "#hex"},
  "guessed":  [field names an adapter could not read for sure]
}
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any
from urllib.parse import urljoin

VIDEO_EXT = (".mp4", ".webm", ".mov", ".m4v")


def money(value: Any) -> str | None:
    """16.99 / "16.99" / "$1,016.99" → "16.99" / "1016.99" (amounts, not cents). None, empty or junk → None."""
    if value is None or value == "":
        return None
    text = str(value).replace("$", "").replace(",", "").strip()
    try:
        return str(Decimal(text).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    except InvalidOperation:
        return None


def abs_url(url: str, base: str) -> str:
    if url.startswith("//"):
        return "https:" + url
    return urljoin(base, url)


def media_type(url: str) -> str:
    return "video" if url.lower().split("?")[0].endswith(VIDEO_EXT) else "image"


def new_product(url: str, platform: str) -> dict[str, Any]:
    return {
        "source": {"url": url, "platform": platform},
        "title": "",
        "descriptionHtml": "",
        "options": [],
        "variants": [],
        "media": [],
        "offers": [],
        "colors": {},
        "guessed": [],
    }


def check(product: dict[str, Any]) -> list[str]:
    """Problems that would make the shopdy product wrong; empty list = fine."""
    problems: list[str] = []
    if not product.get("title"):
        problems.append("no title")
    options = product.get("options", [])
    if len(options) > 3:
        problems.append(f"{len(options)} options (shopdy allows 3)")
    variants = product.get("variants", [])
    if not variants:
        problems.append("no variants")
    seen: set[tuple[str, ...]] = set()
    for i, v in enumerate(variants):
        combo = tuple(v.get("options", []))
        if len(combo) != len(options):
            problems.append(f"variant {i}: {len(combo)} values for {len(options)} options")
            continue
        for value, opt in zip(combo, options):
            if value not in opt["values"]:
                problems.append(f"variant {i}: '{value}' is not a value of {opt['name']}")
        if combo in seen:
            problems.append(f"variant {i}: duplicate {' / '.join(combo)}")
        seen.add(combo)
        if money(v.get("price")) is None:
            problems.append(f"variant {i}: no price")
    for m in product.get("media", []):
        if not str(m.get("url", "")).startswith(("http://", "https://")):
            problems.append(f"media url not absolute: {m.get('url')}")
    return problems[:20]


def summary(product: dict[str, Any]) -> dict[str, Any]:
    """What a command prints: counts, not data."""
    variants = product.get("variants", [])
    prices = sorted({(v.get("price"), v.get("compareAt")) for v in variants}, key=str)
    return {
        "platform": product["source"]["platform"],
        "title": product.get("title"),
        "options": {o["name"]: len(o["values"]) for o in product.get("options", [])},
        "variants": len(variants),
        "soldOutAtCompetitor": sum(1 for v in variants if not v.get("available", True)),
        "prices": [f"{p} / {c}" for p, c in prices[:5]],
        "variantImages": len({v["image"] for v in variants if v.get("image")}),
        "gallery": len(product.get("media", [])),
        "descriptionChars": len(product.get("descriptionHtml", "")),
        "offers": [o.get("text") for o in product.get("offers", [])][:5],
        "guessed": product.get("guessed", []),
    }
