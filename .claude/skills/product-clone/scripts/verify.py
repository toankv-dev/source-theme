"""Step 9: the live product page on the store, at 360 and 1440 px → a short JSON report + 2 screenshots.

  python -I verify.py --job J [--wait 60]

Checks: HTTP 200 · the title · a price · the selling style (bundle = a pack picker, badge = option pills) ·
every description heading and picture · each filled section shown, each switched-off one gone · 0 links to the
competitor's hosts · no console error · no sideways scroll at 360 px. Retries up to --wait seconds right after a
publish (cold start). Exit 0 = all good, 1 = problems (listed).
"""

from __future__ import annotations

import argparse
import html as htmllib
import re
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))

import payload  # noqa: E402
from _common import die, emit, job_dir, load_state, read_json, save_state  # noqa: E402
from _env import target  # noqa: E402

MARKERS = {  # rendered elements, never bare strings (Lunara pages carry "kaching-bundles" in CSS everywhere)
    "bundle": [".kaching-bundles .kaching-bundles__bar", "[data-cards-block]"],
    "badge": [".product-form__input--pills", ".b-options .b-pill"],
}
NOISE = re.compile(r"favicon|/uploads/.*404|reviews.*400|sentry|facebook|analytics|pixel", re.I)


def storefront_url(state: dict[str, Any], t_url: str) -> str:
    handle = state["handle"]
    if state["env"] == "local":
        api = re.sub(r":\d+$", ":4000", t_url.rstrip("/"))
        return f"{api}/{handle}?domain={state['store']}"
    return f"https://{state['store']}/{handle}"


def _strings(node: Any) -> list[str]:
    if isinstance(node, dict):
        return [s for v in node.values() for s in _strings(v)]
    if isinstance(node, list):
        return [s for v in node for s in _strings(v)]
    return [node] if isinstance(node, str) else []


def html_checks(html: str, product: dict[str, Any], survey: dict[str, Any], state: dict[str, Any],
                hosts: set[str], page_doc: dict[str, Any]) -> dict[str, Any]:
    """Everything that can be read from the page HTML (pure: tested without a browser).
    Media are compared by path: the storefront prints /uploads/… without the admin's host."""
    text = htmllib.unescape(html)
    filled = [f["key"] for f in (state.get("sections") or {}).get("filled", [])]
    off = (state.get("sections") or {}).get("disabled", [])
    prices = {v["price"] for v in product["variants"] if v.get("price")}
    section_media = sorted({urlparse(s).path for k in filled for s in _strings(page_doc.get("sections", {}).get(k, {}))
                            if "/uploads/" in s})
    checks: dict[str, Any] = {"title": product["title"] in text, "price": any(p in text for p in prices)}
    if survey.get("descriptionShown", True):
        blocks = survey.get("blocks", [])
        headings = [b["heading"] for b in blocks if b.get("heading")]
        pics = [urlparse(m["url"]).path for b in blocks for m in b["media"]]
        checks["descriptionHeadings"] = f"{sum(1 for h in headings if h.strip() in text)}/{len(headings)}"
        checks["descriptionMedia"] = f"{sum(1 for p in pics if p in html)}/{len(pics)}"
    else:
        checks["description"] = "not shown by this template (the sections carry the content)"
    checks.update({
        "sectionMedia": f"{sum(1 for p in section_media if p in html)}/{len(section_media)}",
        "sectionsShown": f"{sum(1 for k in filled if f'adlux-section-{k}' in html)}/{len(filled)}",
        "sectionsOff": f"{sum(1 for k in off if f'adlux-section-{k}' not in html)}/{len(off)}",
        "competitorLinks": payload.leaks(html, hosts),
    })
    return checks


def problems_of(checks: dict[str, Any]) -> list[str]:
    out = [f"{k}: missing" for k in ("title", "price") if checks.get(k) is False]
    if checks.get("competitorLinks"):
        out.append(f"competitorLinks: {checks['competitorLinks']}")
    for key, value in checks.items():
        if isinstance(value, str) and re.fullmatch(r"\d+/\d+", value):
            got, want = value.split("/")
            if got != want:
                out.append(f"{key}: {value}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--job", required=True)
    ap.add_argument("--wait", type=int, default=60)
    args = ap.parse_args()
    job = job_dir(args.job)
    state = load_state(job)
    if state.get("step") != "page-published":
        die("Publish the page first (admin.py publish-page).")
    product = read_json(job / "source" / "product.json")
    survey = read_json(job / "survey.json")
    page_doc = read_json(job / "page-document.json") if (job / "page-document.json").is_file() else {}
    hosts = payload.foreign_hosts(product, read_json(job / "media.json"))
    url = storefront_url(state, target(state["env"], need_login=False).url)
    shots = job / "shots"
    shots.mkdir(exist_ok=True)

    from playwright.sync_api import sync_playwright

    report: dict[str, Any] = {"url": url}
    problems: list[str] = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width in (360, 1440):
            page = browser.new_page(viewport={"width": width, "height": 800 if width == 360 else 900},
                                    is_mobile=width == 360)
            errors: list[str] = []
            page.on("console", lambda m: errors.append(m.text[:160]) if m.type == "error" else None)
            deadline, status = time.time() + args.wait, 0
            while True:
                res = page.goto(url, wait_until="domcontentloaded", timeout=60_000)
                status = res.status if res else 0
                if status == 200 or time.time() > deadline:
                    break
                time.sleep(5)
            page.wait_for_timeout(2500)
            html = page.content()
            checks: dict[str, Any] = {"status": status}
            if width == 360:
                checks.update(html_checks(html, product, survey, state, hosts, page_doc))
                found = {style: any(page.locator(sel).count() for sel in sels) for style, sels in MARKERS.items()}
                checks["style"] = state["style"] if found.get(state["style"]) else f"not seen ({state['style']})"
                if state["style"] == "badge" and found["bundle"]:
                    checks["style"] = "packs shown on a badge page"
                checks["sidewaysScroll"] = page.evaluate(
                    "document.documentElement.scrollWidth > window.innerWidth + 1")
            checks["consoleErrors"] = [e for e in errors if not NOISE.search(e)][:5]
            page.screenshot(path=str(shots / f"{width}.png"), full_page=True,
                            clip={"x": 0, "y": 0, "width": width, "height": 1800})
            report[str(width)] = checks
            problems += [f"{width}px {p}" for p in problems_of(checks)]
            if status != 200:
                problems.append(f"{width}px HTTP {status}")
            if width == 360 and checks["style"] != state["style"]:
                problems.append(f"style: {checks['style']}")
            if width == 360 and checks["sidewaysScroll"]:
                problems.append("360px: the page scrolls sideways")
            if checks["consoleErrors"]:
                problems.append(f"{width}px console: {checks['consoleErrors'][0]}")
            page.close()
        browser.close()
    state.update({"verified": not problems, "step": "page-published"})
    save_state(job, state)
    emit({"step": "verify", **report, "problems": problems, "shots": [str(shots / "360.png"), str(shots / "1440.png")]})
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
