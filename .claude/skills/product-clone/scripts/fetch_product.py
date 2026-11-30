"""Step 1: one competitor product link → source/product.json + every picture and video of it in media/.

  python -I fetch_product.py "<url>" [--job <job>] [--refresh] [--headed] [--max-mb 300]

Opens only that page (Playwright, one tab), reads it with the adapter of its platform (Selless, Shopify, else
generic), downloads the gallery, each variant's picture and the pictures / videos inside the description into
media/NNN-<group>.<ext>, and writes media.json ({url, file, groups, type, bytes}). Prints a short JSON summary.
Downloads are untrusted data: saved, never run. Exit: 0 done · 1 error / some files failed (run again: files
already there are kept) · 2 bot check (try --headed and pass it yourself).
"""

from __future__ import annotations

import argparse
import mimetypes
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))

import describe  # noqa: E402
import normalize  # noqa: E402
from _common import BOT_CHECK, emit, job_dir, job_name, load_state, now_iso, read_json, save_state, write_json, die  # noqa: E402
from adapters import selless  # noqa: E402

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/130.0.0.0 Safari/537.36")
BOT_MARKERS = re.compile(r"just a moment|attention required|cf-challenge|verify you are human|captcha", re.I)
EXT_BY_TYPE = {"image/webp": ".webp", "image/jpeg": ".jpg", "image/png": ".png", "image/gif": ".gif",
               "video/mp4": ".mp4", "video/webm": ".webm", "video/quicktime": ".mov", "image/avif": ".avif"}


def adapters() -> list[Any]:
    """Platform adapters in the order they are tried; generic last (always matches)."""
    found = [selless]
    for name in ("shopify", "generic"):
        try:
            found.append(__import__(f"adapters.{name}", fromlist=[name]))
        except ImportError:
            pass
    return found


def load_page(url: str, headed: bool) -> tuple[str, Any]:
    """The page's HTML after scripts ran, plus a function to GET more URLs of the same site (Shopify .js)."""
    from playwright.sync_api import sync_playwright

    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=not headed)
    ctx = browser.new_context(user_agent=UA, viewport={"width": 1440, "height": 900})
    ctx.route("**/*", lambda r: r.abort() if r.request.resource_type in ("image", "media", "font") else r.continue_())
    page = ctx.new_page()
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=45_000)
        try:
            page.wait_for_load_state("networkidle", timeout=8_000)
        except Exception:  # noqa: BLE001 - pages with open sockets never go idle
            pass
        if headed and BOT_MARKERS.search(page.title()):
            page.wait_for_function("!/just a moment|attention required/i.test(document.title)", timeout=120_000)
        html = page.content()
        fetched: dict[str, str] = {}
        adapter = None if is_bot_check(html) else pick_adapter(html)
        for extra in getattr(adapter, "extra_urls", lambda u: [])(url):
            res = ctx.request.get(extra, timeout=20_000)
            if res.ok:
                fetched[extra] = res.text()
        return html, fetched
    finally:
        browser.close()
        pw.stop()


def pick_adapter(html: str) -> Any | None:
    for adapter in adapters():
        if adapter.detect(html):
            return adapter
    return None


def page_title(html: str) -> str:
    title = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    return " ".join(title.group(1).split())[:80] if title else "(no title)"


def media_list(product: dict[str, Any], base: str) -> list[dict[str, Any]]:
    """Every file to download, once, with the groups that use it (gallery / variant / description)."""
    items: dict[str, dict[str, Any]] = {}

    def add(url: str | None, group: str) -> None:
        if not url:
            return
        entry = items.setdefault(url, {"url": url, "groups": [], "type": normalize.media_type(url)})
        if group not in entry["groups"]:
            entry["groups"].append(group)

    for m in product["media"]:
        add(m["url"], "gallery")
    for v in product["variants"]:
        add(v.get("image"), "variant")
    for u in describe.media_urls(product["descriptionHtml"], base):
        add(u, "description")
    return list(items.values())


def extension(url: str, content_type: str | None) -> str:
    ext = Path(urlparse(url).path).suffix.lower()
    if ext in (".webp", ".jpg", ".jpeg", ".png", ".gif", ".avif", ".mp4", ".webm", ".mov", ".m4v"):
        return ".jpg" if ext == ".jpeg" else ext
    ctype = (content_type or "").split(";")[0].strip()
    return EXT_BY_TYPE.get(ctype) or mimetypes.guess_extension(ctype) or ".bin"


def download(entry: dict[str, Any], index: int, folder: Path, referer: str, max_bytes: int) -> dict[str, Any]:
    existing = list(folder.glob(f"{index:03d}-*"))
    if existing and existing[0].stat().st_size > 0:
        return {**entry, "file": existing[0].name, "bytes": existing[0].stat().st_size}
    req = urllib.request.Request(entry["url"], headers={"User-Agent": UA, "Referer": referer})
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            name = f"{index:03d}-{entry['groups'][0]}{extension(entry['url'], res.headers.get('Content-Type'))}"
            path, size = folder / name, 0
            with open(path, "wb") as out:
                while chunk := res.read(1 << 16):
                    size += len(chunk)
                    if size > max_bytes:
                        out.close()
                        path.unlink(missing_ok=True)
                        return {**entry, "error": f"larger than {max_bytes >> 20} MB"}
                    out.write(chunk)
        if size == 0:
            path.unlink(missing_ok=True)
            return {**entry, "error": "empty file"}
        return {**entry, "file": name, "bytes": size}
    except Exception as exc:  # noqa: BLE001 - one failed file must not stop the others
        return {**entry, "error": str(exc)[:120]}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("--job")
    ap.add_argument("--refresh", action="store_true", help="read the page and download again")
    ap.add_argument("--headed", action="store_true", help="visible window: pass a bot check yourself")
    ap.add_argument("--max-mb", type=int, default=300)
    args = ap.parse_args()

    job = job_dir(args.job or job_name(args.url), create=True)
    state = load_state(job)
    product_file = job / "source" / "product.json"
    if product_file.is_file() and not args.refresh:
        product = read_json(product_file)
    else:
        (job / "source").mkdir(parents=True, exist_ok=True)
        for attempt in (1, 2):  # a sell page sometimes answers with an interstitial first
            html, extra = load_page(args.url, args.headed)
            (job / "source" / "page.html").write_text(html, encoding="utf-8")
            if is_bot_check(html):
                die("The page shows a bot check. Run again with --headed and pass it in the window.", BOT_CHECK)
            adapter = pick_adapter(html)
            if adapter:
                break
        else:
            die(f"No adapter can read this page (title: {page_title(html)}); saved as source/page.html.")
        try:
            product = adapter.parse(html, args.url, extra)
        except ValueError as exc:  # e.g. the shop rate-limited its product JSON (HTTP 429)
            die(f"{adapter.__name__.split('.')[-1]}: {exc}. Wait a few minutes and run again.")
        write_json(product_file, product)

    folder = job / "media"
    folder.mkdir(exist_ok=True)
    entries = media_list(product, args.url)
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda ie: download(ie[1], ie[0], folder, args.url, args.max_mb << 20),
                                enumerate(entries, 1)))
    write_json(job / "media.json", results)
    failed = [r for r in results if r.get("error")]

    state.update({"job": job.name, "url": args.url, "platform": product["source"]["platform"],
                  "fetchedAt": state.get("fetchedAt") or now_iso(), "step": "fetched"})
    save_state(job, state)
    groups: dict[str, int] = {}
    for r in results:
        if not r.get("error"):
            for g in r["groups"]:
                groups[g] = groups.get(g, 0) + 1
    emit({
        "job": job.name,
        **normalize.summary(product),
        "media": {"files": len(results) - len(failed), "byGroup": groups,
                  "videos": sum(1 for r in results if r["type"] == "video" and not r.get("error")),
                  "mb": round(sum(r.get("bytes", 0) for r in results) / 1e6, 1)},
        "failed": [f"{r['url']}: {r['error']}" for r in failed][:5],
        "problems": normalize.check(product),
        "next": "ask the user before creating: guessed fields" if product.get("guessed") else "admin.py create",
    })
    if failed:
        sys.exit(1)


def is_bot_check(html: str) -> bool:
    """Challenge pages say so in their title ("Just a moment...", "Attention Required!")."""
    title = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    return bool(title and BOT_MARKERS.search(title.group(1)))


if __name__ == "__main__":
    main()
