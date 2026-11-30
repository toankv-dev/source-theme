"""Selless sell pages (Next.js): everything is in <script id="__NEXT_DATA__">.

props.pageProps.store.pages.setting:
  settings.general.title · settings.colors · parts.content.{top,short,middle,bottom} (description HTML) ·
  gallery ["p/<page>/i/<id>.webp", …] · variants.properties {option: {values: {value: {image}}}} ·
  variants.items {id: {properties {option: value}, default_price, compare_price, sellable, logo, quantity_variant}}
A value missing from `properties` is hidden on the page (e.g. "Beige (wrong printing)"): skipped.
Items with quantity_variant > 1 are quantity deals, not variants: kept as offers.
"""

from __future__ import annotations

import json
import re
from typing import Any

from normalize import abs_url, media_type, money, new_product

CDN = "https://cdn.selless.us/"
NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)


def next_data(html: str) -> dict[str, Any] | None:
    m = NEXT_DATA.search(html)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return None


def setting_of(data: dict[str, Any] | None) -> dict[str, Any] | None:
    try:
        setting = data["props"]["pageProps"]["store"]["pages"]["setting"]
    except (KeyError, TypeError):
        return None
    return setting if isinstance(setting, dict) and "variants" in setting else None


def detect(html: str) -> bool:
    return setting_of(next_data(html)) is not None


def cdn_url(path: str) -> str:
    """Gallery / logo paths are relative to the Selless CDN; some already carry the host."""
    if path.startswith(("http://", "https://", "//")):
        return abs_url(path, CDN)
    if path.startswith("cdn.") or path.startswith("cdn2."):
        return "https://" + path
    return CDN + path.lstrip("/")


def parse(html: str, url: str, extra: dict[str, str] | None = None) -> dict[str, Any]:
    data = next_data(html)
    setting = setting_of(data)
    if setting is None:
        raise ValueError("not a Selless page: no __NEXT_DATA__ store.pages.setting")
    product = new_product(url, "selless")
    settings = setting.get("settings", {})
    product["title"] = (settings.get("general", {}).get("title") or "").strip()
    product["colors"] = dict(settings.get("colors") or {})

    content = setting.get("parts", {}).get("content", {})
    product["descriptionHtml"] = "\n".join(
        content[k] for k in ("top", "short", "middle", "bottom") if content.get(k)
    )

    properties = setting["variants"].get("properties", {})
    names = list(properties)
    product["options"] = [{"name": n, "values": list(properties[n].get("values", {}))} for n in names]
    allowed = [set(o["values"]) for o in product["options"]]

    seen: set[tuple[str, ...]] = set()
    for item in setting["variants"].get("items", {}).values():
        props = item.get("properties") or {}
        combo = tuple(str(props.get(n, "")) for n in names)
        if any(value not in ok for value, ok in zip(combo, allowed)):
            continue  # hidden value or incomplete row
        qty = item.get("quantity_variant") or 1
        if qty != 1:
            product["offers"].append({
                "text": f"{qty} x {' / '.join(combo)} for {money(item.get('default_price'))}",
                "quantity": qty, "price": money(item.get("default_price")),
            })
            continue
        if combo in seen:
            continue
        seen.add(combo)
        logo = item.get("logo")
        product["variants"].append({
            "options": list(combo),
            "price": money(item.get("default_price")),
            "compareAt": money(item.get("compare_price")),
            "image": cdn_url(logo) if logo else None,
            "available": bool(item.get("sellable", True)),
        })

    for entry in setting.get("gallery", []):
        path = entry if isinstance(entry, str) else (entry or {}).get("url") or (entry or {}).get("src")
        if path:
            full = cdn_url(path)
            product["media"].append({"url": full, "type": media_type(full)})

    promotions = (data.get("props", {}).get("pageProps", {}).get("promotions") or {}).get("default") or {}
    for promo in promotions.values():
        if isinstance(promo, dict) and promo.get("value"):
            product["offers"].append({"text": f"code {promo.get('code')}: {promo['value']}"
                                      f"{'%' if promo.get('type') == 'PERCENT' else ''} off"})
    return product
