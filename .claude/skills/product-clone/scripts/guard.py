"""What the admin commands may change: only this job's product, its store copy's page, and media uploads.

make_guard(state) -> guard(method, path) -> None (allowed) | reason (blocked). GETs never reach it (_session.py).
The allow-list grows with the job: creating is allowed until the job has a product; after that only that product's
id and that listing's page. Deletes, discounts and "Publish to system" are always blocked.
"""

from __future__ import annotations

import re
from typing import Any, Callable

UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
NEVER = re.compile(r"/discounts|publish-request|/product-publish", re.I)


def make_guard(state: dict[str, Any]) -> Callable[[str, str], str | None]:
    master, listing = state.get("productId"), state.get("listingId")
    rules: list[tuple[str, str]] = [
        ("POST", r"/products/media/upload"),
        ("POST", r"/media/upload"),
        ("POST", r"/products/media/upload-sessions"),
        ("POST", rf"/media/upload-sessions/{UUID}/complete"),
        ("POST", r"/products/bulk-add-to-store"),
    ]
    if master:
        rules.append(("PATCH", rf"/products/{re.escape(master)}"))
    else:
        rules.append(("POST", r"/products"))
    if listing:
        base = rf"/theme-editor/listings/{re.escape(listing)}/template"
        rules += [("POST", base + r"/apply"), ("PUT", base + r"/draft"), ("POST", base + r"/publish")]

    def guard(method: str, path: str) -> str | None:
        method, path = method.upper(), path.split("?", 1)[0].rstrip("/") or "/"
        if method == "DELETE":
            return "product-clone never deletes"
        if NEVER.search(path):
            return "discounts and Publish to system are out of scope"
        if any(method == m and re.fullmatch(rx, path) for m, rx in rules):
            return None
        return "not a step of this job"

    return guard
