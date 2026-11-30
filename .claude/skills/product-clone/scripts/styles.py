"""Bundle or badge: how a product page sells, and which way the store sells (spec decision 9).

bundle = a pack picker in the product section (Single / Buy 2 Get 1 / Buy 3 Get 2, each item with its own selects).
badge  = option pills + one Add to cart, no packs.
A page (theme template JSON or a product's page document: {"sections": {...}, "order": [...]}) is classified by its
product section's blocks. PACK_BLOCKS is the table per theme family (references/selling-styles.md says the same):
add a family's block here when a store's theme comes back "unknown".
"""

from __future__ import annotations

import re
from typing import Any, Callable

PACK_BLOCKS: dict[str, Callable[[dict[str, Any]], bool]] = {
    "kaching": lambda s: True,                              # Lunara family: Kaching bundle
    "variant_cards": lambda s: s.get("source") == "quantity",  # base-theme family: quantity packs only
}
# No pack + one of these = badge (a product without options has only the buy button).
SELL_BLOCKS = {"variant_picker", "options", "buy_buttons"}
# A block named like a pack picker that the table does not know: never guess "badge".
PACK_LIKE = re.compile(r"pack|bundle|tier|volume|quantity|kaching|upsell", re.I)


def product_section(doc: dict[str, Any]) -> dict[str, Any] | None:
    """The page's main product section: type "product", or a theme's renamed one ("tv-product")."""
    sections = doc.get("sections") or {}
    order = doc.get("order") or list(sections)
    for key in order:
        section = sections.get(key) or {}
        kind = section.get("type", "")
        if (kind == "product" or kind.endswith("-product")) and not section.get("disabled"):
            return section
    return None


def live_blocks(section: dict[str, Any]) -> list[dict[str, Any]]:
    blocks = section.get("blocks") or {}
    order = section.get("blockOrder") or section.get("block_order") or list(blocks)  # page docs: blockOrder
    return [blocks[k] for k in order if k in blocks and not blocks[k].get("disabled")]


def classify(doc: dict[str, Any]) -> str:
    """'bundle' | 'badge' | 'unknown' (no product section, or blocks this table does not know)."""
    section = product_section(doc)
    if section is None:
        return "unknown"
    blocks = live_blocks(section)
    types = [b.get("type", "") for b in blocks]
    for block in blocks:
        is_pack = PACK_BLOCKS.get(block.get("type", ""))
        if is_pack and is_pack(block.get("settings") or {}):
            return "bundle"
    if any(PACK_LIKE.search(t) and t not in PACK_BLOCKS for t in types):
        return "unknown"
    if any(t in SELL_BLOCKS or t in PACK_BLOCKS for t in types):
        return "badge"
    return "unknown"


def choose(pages: list[dict[str, Any]]) -> dict[str, Any]:
    """The store's way of selling, from its products' pages.

    pages: [{"productId", "title", "updatedAt" (ISO), "style", "template"?}]
    All one style -> that style; mixed -> the majority; a tie -> the most recently updated page's style;
    no product -> bundle; products but none classified -> unknown (ask the user).
    Returns {"style", "sample" (the newest page of that style or None), "reason", "counts"}.
    """
    counts = {"bundle": 0, "badge": 0, "unknown": 0}
    for p in pages:
        counts[p.get("style", "unknown") if p.get("style") in counts else "unknown"] += 1
    known = [p for p in pages if p.get("style") in ("bundle", "badge")]
    newest_first = sorted(known, key=lambda p: p.get("updatedAt") or "", reverse=True)
    if not pages:
        return {"style": "bundle", "sample": None, "reason": "the store has no product yet", "counts": counts}
    if not known:
        return {"style": "unknown", "sample": None, "counts": counts,
                "reason": "no product page of this store could be classified: ask which template is bundle / badge"}
    if counts["bundle"] != counts["badge"]:
        style = "bundle" if counts["bundle"] > counts["badge"] else "badge"
        reason = (f"every classified page sells as {style}" if not counts["badge" if style == "bundle" else "bundle"]
                  else f"{style} on {counts[style]} of {len(known)} pages (majority)")
    else:
        style = newest_first[0]["style"]
        reason = f"tie {counts['bundle']}-{counts['badge']}: the most recently updated page sells as {style}"
    sample = next(p for p in newest_first if p["style"] == style)
    return {"style": style, "sample": sample, "reason": reason, "counts": counts}
