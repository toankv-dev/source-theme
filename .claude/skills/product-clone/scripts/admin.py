"""Steps 2-5 and 7-8 on the shopdy admin, one command per step (each prints a short JSON summary).

  python -I admin.py login        [--env staging|production|local]   sign in (saved profile per environment)
  python -I admin.py stores       [--env …]                          the stores of that admin: domain, id
  python -I admin.py create       --job J [--env …] [--allow-duplicate] [--accept-guesses]
                                  upload the job's media, create the product (draft), read it back
  python -I admin.py publish      --job J                            product status -> active
  python -I admin.py add-to-store --job J --store <domain>           Product Catalog -> that store; finds its listing
  python -I admin.py page         --job J --sections <file>          the store's template + sections -> page DRAFT
  python -I admin.py publish-page --job J                            the draft goes live on that store

The job remembers its environment (set by `create`; staging unless --env says otherwise; production only when the
user asked for it in this run). Every step can run again: done steps print "already done".
Exit: 0 done · 1 usage / error · 3 conflict · 4 not signed in · 5 server refused · 6 guard blocked.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import describe  # noqa: E402
import payload  # noqa: E402
from _common import (CONFLICT, SERVER_REFUSED, USAGE, die, emit, job_dir, load_state, now_iso,  # noqa: E402
                     read_json, save_state, slugify, write_json)
from _env import ENVS, Target, target  # noqa: E402
from _session import ApiError, NetworkError, Session, scrub  # noqa: E402
from guard import make_guard  # noqa: E402


# ── helpers ─────────────────────────────────────────────────────────────────

def job_target(env_arg: str | None, state: dict[str, Any]) -> Target:
    """The job's environment. A job created on one admin never writes to another."""
    name = env_arg or state.get("env") or "staging"
    if state.get("env") and name != state["env"]:
        die(f"This job was created on {state['env']}; it cannot write to {name}. Start a new job for {name}.")
    return target(name, need_login=False)


def store_rows(data: Any) -> list[dict[str, Any]]:
    """GET /api/stores -> [{domain, name, id}] whatever the list is wrapped in."""
    items = (data.get("items") or data.get("stores") or data.get("data") or []) if isinstance(data, dict) else data
    rows = []
    for s in items or []:
        hosts = s.get("hostnames") or []
        primary = next((h.get("hostname") for h in hosts if h.get("isPrimary")), None)
        rows.append({"domain": primary or s.get("domain") or s.get("hostname") or s.get("name"),
                     "name": s.get("name"), "id": s.get("id")})
    return rows


def listing_rows(data: Any) -> list[dict[str, Any]]:
    """GET /api/products/online-listings/<store>/products -> {products: [...]}."""
    if isinstance(data, list):
        return data
    return data.get("products") or data.get("items") or []


def admin_link(t: Target, product_id: str) -> str:
    return f"{t.url}/products/{product_id}"


def refused(exc: ApiError, step: str) -> None:
    die(f"{step}: {exc}", SERVER_REFUSED)


# ── commands ────────────────────────────────────────────────────────────────

def cmd_login(args: argparse.Namespace) -> None:
    t = target(args.env, need_login=False)  # no email / password in .env: the user signs in in the window
    with Session(t, headless=False if not (t.email and t.password) else None) as s:
        note = s.login()
        emit({"env": t.name, "admin": t.url, "loggedIn": True, "note": note})


def cmd_stores(args: argparse.Namespace) -> None:
    t = target(args.env, need_login=False)
    with Session(t, headless=True) as s:
        s.ensure_logged_in()
        rows = store_rows(s.api("GET", "/stores?pageSize=200"))
    emit({"env": t.name, "count": len(rows), "stores": rows[:60]})


def find_duplicates(s: Session, title: str) -> list[dict[str, Any]]:
    """Products of the workspace with the same title (any case), and whether the title's handle is taken."""
    found = s.api("GET", f"/products?q={re.sub(r'[^A-Za-z0-9 ]+', ' ', title).strip()[:80]}&isRoot=true&pageSize=50")
    items = found if isinstance(found, list) else found.get("items") or found.get("products") or found.get("data") or []
    same = [{"id": p["id"], "title": p.get("title"), "handle": p.get("handle"), "status": p.get("status")}
            for p in items if (p.get("title") or "").strip().lower() == title.strip().lower()]
    handle = s.api("GET", f"/products/handle-availability?handle={slugify(title, 200)}")
    if isinstance(handle, dict) and handle.get("available") is False and not same:
        same.append({"handle": slugify(title, 200), "note": "this handle is taken by another product"})
    return same


def upload_media(s: Session, job: Path, media: list[dict[str, Any]]) -> list[str]:
    """Upload every downloaded file without a shopdy copy yet; media.json is saved after each one."""
    failed = []
    for entry in media:
        if entry.get("shopdyUrl") or not entry.get("file"):
            continue
        try:
            res = s.upload(job / "media" / entry["file"], "/products/media/upload")
            entry["shopdyUrl"] = res["url"]
        except (ApiError, NetworkError) as exc:
            failed.append(f"{entry['file']}: {exc}")
        write_json(job / "media.json", media)
    return failed


def cmd_create(args: argparse.Namespace) -> None:
    job = job_dir(args.job)
    state = load_state(job)
    if state.get("productId"):
        emit({"step": "create", "status": "already done", "productId": state["productId"], "env": state["env"]})
        return
    t = job_target(args.env, state)
    product = read_json(job / "source" / "product.json")
    media = read_json(job / "media.json")
    if product.get("guessed") and not args.accept_guesses:
        die(f"These fields were guessed: {', '.join(product['guessed'])}. Ask the user, then run with --accept-guesses.")
    missing = [m["url"] for m in media if not m.get("file")]
    if missing:
        die(f"{len(missing)} media were not downloaded (e.g. {missing[0]}). Run fetch_product.py again first.")

    with Session(t, make_guard(state), headless=True) as s:
        s.ensure_logged_in()
        if not args.allow_duplicate:
            dupes = find_duplicates(s, product["title"])
            if dupes:
                emit({"step": "create", "status": "conflict", "sameTitle": dupes[:5],
                      "next": "ask the user; run again with --allow-duplicate to create a second one"})
                sys.exit(CONFLICT)
        state["env"] = t.name
        save_state(job, state)
        failed = upload_media(s, job, media)
        if failed:
            die(f"{len(failed)} uploads failed (run again to retry them): {failed[:2]}", SERVER_REFUSED)
        try:
            body = payload.create_body(product, payload.url_map(media))
        except describe.MissingMedia as exc:
            die(f"no shopdy copy for {exc.urls[:2]}: run create again", USAGE)
        hosts = payload.foreign_hosts(product, media)
        if payload.leaks(str(body), hosts):
            die(f"the body still names {payload.leaks(str(body), hosts)}: stopped before sending it")
        try:
            created = s.api("POST", "/products", body, retry=False)  # a 500 may come after the product exists
        except (ApiError, NetworkError) as exc:
            die(f"create: {exc}. Before running again, check the admin: the product may exist already "
                "(create stops on a same-title product).", SERVER_REFUSED)
        state.update({"productId": created["id"], "code": created.get("code"), "handle": created.get("handle"),
                      "createdAt": now_iso(), "step": "created"})
        save_state(job, state)
        back = s.api("GET", f"/products/{created['id']}")

    variants = back.get("variants", [])
    checks = {
        "variants": f"{len(variants)}/{len(body['variants'])}",
        "variantsWithImage": f"{sum(1 for v in variants if v.get('imageId'))}/{sum(1 for v in body['variants'] if v.get('imageUrl'))}",
        "media": f"{len(back.get('media', []))}/{len(body['media'])}",
        "competitorUrls": payload.leaks(str(back), hosts),
    }
    ok = (len(variants) == len(body["variants"]) and len(back.get("media", [])) == len(body["media"])
          and not checks["competitorUrls"])
    emit({"step": "create", "status": "done" if ok else "check", "env": t.name, "productId": created["id"],
          "handle": back.get("handle"), "productStatus": back.get("status"), **checks,
          "uploaded": sum(1 for m in media if m.get("shopdyUrl")), "admin": admin_link(t, created["id"]),
          "next": "admin.py publish"})


def cmd_publish(args: argparse.Namespace) -> None:
    job = job_dir(args.job)
    state = load_state(job)
    if not state.get("productId"):
        die("No product yet: run admin.py create first.")
    t = job_target(None, state)
    with Session(t, make_guard(state), headless=True) as s:
        s.ensure_logged_in()
        current = s.api("GET", f"/products/{state['productId']}")
        if current.get("status") != "active":
            try:
                current = s.api("PATCH", f"/products/{state['productId']}", {"status": "active"})
            except ApiError as exc:
                refused(exc, "publish")
    state.update({"publishedAt": state.get("publishedAt") or now_iso(), "step": "published"})
    save_state(job, state)
    emit({"step": "publish", "productStatus": current.get("status"), "next": "admin.py add-to-store --store <domain>"})


def cmd_add_to_store(args: argparse.Namespace) -> None:
    job = job_dir(args.job)
    state = load_state(job)
    if not state.get("productId"):
        die("No product yet: run admin.py create first.")
    if state.get("listingId"):
        emit({"step": "add-to-store", "status": "already done", "store": state["store"], "listingId": state["listingId"]})
        return
    t = job_target(None, state)
    domain = args.store.strip().lower().removeprefix("https://").removeprefix("http://").strip("/")
    with Session(t, make_guard(state), headless=True) as s:
        s.ensure_logged_in()
        stores = store_rows(s.api("GET", "/stores?pageSize=200"))
        store = next((r for r in stores if (r["domain"] or "").lower() == domain or (r["name"] or "").lower() == domain), None)
        if store is None:
            die(f"No store '{domain}' on {t.name}. Stores: {', '.join(str(r['domain']) for r in stores[:30])}")
        listing = lambda: next((x for x in listing_rows(s.api(  # noqa: E731
            "GET", f"/products/online-listings/{store['id']}/products?pageSize=200"))
            if x.get("parentProductId") == state["productId"]), None)
        found = listing()
        if found is None:
            try:
                res = s.api("POST", "/products/bulk-add-to-store",
                            {"storeId": store["id"], "productIds": [state["productId"]]})
            except ApiError as exc:
                refused(exc, "add-to-store")
            if res.get("failed"):
                die(f"add-to-store failed: {res['failed']}", SERVER_REFUSED)
            found = listing()
        if found is None:
            die("The product was added but its listing was not found on the store.", SERVER_REFUSED)
    state.update({"store": domain, "storeId": store["id"], "listingId": found["listingId"],
                  "storeProductId": found["productId"], "handle": found.get("productHandle") or state.get("handle"),
                  "step": "on-store"})
    save_state(job, state)
    emit({"step": "add-to-store", "store": domain, "listingId": found["listingId"], "pageStatus": found.get("pageStatus"),
          "storeProduct": admin_link(t, found["productId"]), "next": "survey.py"})


def cmd_page(args: argparse.Namespace) -> None:
    """Apply the store's template to this listing, copy the store's pack settings (bundle), fill the content
    sections from sections.json, save it as the page's DRAFT (publish-page puts it live)."""
    import sections
    import styles

    job = job_dir(args.job)
    state = load_state(job)
    if state.get("step") not in ("surveyed", "page-draft", "page-published") or not state.get("templateHandle"):
        die("Run survey.py first (and answer its question if the style is unknown).")
    survey = read_json(job / "survey.json")
    spec = read_json(Path(args.sections))
    media = read_json(job / "media.json")
    product = read_json(job / "source" / "product.json")
    t = job_target(None, state)
    lid = state["listingId"]
    with Session(t, make_guard(state), headless=True) as s:
        s.ensure_logged_in()
        schemas = s.api("GET", f"/theme-editor/themes/{state['themeId']}")["theme"].get("sectionSchemas") or {}
        applied = s.api("POST", f"/theme-editor/listings/{lid}/template/apply", {"handle": state["templateHandle"]})
        doc = applied.get("document") or {}
        pack = None
        if state["style"] == "bundle" and state.get("sampleListingId"):
            sample = s.api("GET", f"/theme-editor/listings/{state['sampleListingId']}/template")
            pack = sections.copy_pack(doc, sample.get("document"))
        try:
            doc, report = sections.apply(doc, spec, schemas, survey["blocks"], payload.foreign_hosts(product, media))
        except sections.SpecError as exc:
            die(f"sections.json: {exc}")
        style = styles.classify(doc)
        if style != state["style"]:
            die(f"The page would sell as {style}, the store sells as {state['style']}: check the template.")
        s.api("PUT", f"/theme-editor/listings/{lid}/template/draft", {"document": doc})
    state.update({"step": "page-draft", "pageDraftAt": now_iso(), "sections": report})
    save_state(job, state)
    write_json(job / "page-document.json", doc)
    emit({"step": "page", "template": state["templateHandle"], "style": style, "packCopiedFrom": pack and "sample",
          **report, "next": "admin.py publish-page"})


def cmd_publish_page(args: argparse.Namespace) -> None:
    job = job_dir(args.job)
    state = load_state(job)
    if state.get("step") not in ("page-draft", "page-published"):
        die("No page draft yet: run admin.py page first.")
    t = job_target(None, state)
    with Session(t, make_guard(state), headless=True) as s:
        s.ensure_logged_in()
        res = s.api("POST", f"/theme-editor/listings/{state['listingId']}/template/publish", {})
    state.update({"step": "page-published", "pagePublishedAt": now_iso()})
    save_state(job, state)
    emit({"step": "publish-page", "pageStatus": res.get("status"), "published": res.get("published"),
          "next": "verify.py"})


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("login", cmd_login), ("stores", cmd_stores)):
        p = sub.add_parser(name)
        p.add_argument("--env", choices=ENVS, default=None)
        p.set_defaults(fn=fn)
    p = sub.add_parser("create")
    p.add_argument("--job", required=True)
    p.add_argument("--env", choices=ENVS, default=None)
    p.add_argument("--allow-duplicate", action="store_true", help="the user said: create it even if one exists")
    p.add_argument("--accept-guesses", action="store_true", help="the user checked the guessed fields")
    p.set_defaults(fn=cmd_create)
    p = sub.add_parser("publish")
    p.add_argument("--job", required=True)
    p.set_defaults(fn=cmd_publish)
    p = sub.add_parser("add-to-store")
    p.add_argument("--job", required=True)
    p.add_argument("--store", required=True)
    p.set_defaults(fn=cmd_add_to_store)
    p = sub.add_parser("page")
    p.add_argument("--job", required=True)
    p.add_argument("--sections", required=True, help="sections.json (from survey's sections.draft.json)")
    p.set_defaults(fn=cmd_page)
    p = sub.add_parser("publish-page")
    p.add_argument("--job", required=True)
    p.set_defaults(fn=cmd_publish_page)
    args = ap.parse_args()
    try:
        args.fn(args)
    except (ApiError, NetworkError) as exc:
        die(scrub(exc), SERVER_REFUSED)
    except Exception as exc:  # noqa: BLE001 - never print a traceback that may carry a token
        die(f"{type(exc).__name__}: {scrub(exc)}")


if __name__ == "__main__":
    main()
