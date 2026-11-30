"""Step 6: how the store sells and what its product page can show → survey.md, survey.json, sections.draft.json.

  python -I survey.py --job J [--max-pages 60] [--no-shot]

Reads (no writes): the store's theme, its product templates and section schemas, the page of every other product
on the store (bundle / badge, spec decision 9: the store's way wins, an empty store = bundle), the sample product's
template, and the competitor's description cut into blocks (with the shopdy copies of their media). Writes
survey.md (≤ 60 lines, READ THIS), survey.json (for admin.py page), sections.draft.json (a first sections.json:
copy it, write shorter headings, keep the paragraphs), source/competitor-360.png (the competitor's first screens).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import describe  # noqa: E402
import payload  # noqa: E402
import sections  # noqa: E402
import styles  # noqa: E402
from _common import die, emit, job_dir, load_state, now_iso, read_json, save_state, write_json  # noqa: E402
from _env import target  # noqa: E402
from _session import ApiError, NetworkError, Session, scrub  # noqa: E402
from guard import make_guard  # noqa: E402


def listing_rows(data: Any) -> list[dict[str, Any]]:
    return data if isinstance(data, list) else data.get("products") or data.get("items") or []


def store_pages(s: Session, state: dict[str, Any], limit: int) -> list[dict[str, Any]]:
    """Every other product page of the store, classified."""
    rows = listing_rows(s.api("GET", f"/products/online-listings/{state['storeId']}/products?pageSize=200"))
    pages = []
    for row in [r for r in rows if r.get("parentProductId") != state["productId"]][:limit]:
        try:
            tpl = s.api("GET", f"/theme-editor/listings/{row['listingId']}/template")
            copy = s.api("GET", f"/products/{row['productId']}")
        except ApiError:
            continue
        pages.append({"productId": row.get("parentProductId") or row["productId"], "listingId": row["listingId"],
                      "title": row.get("productTitle"), "updatedAt": copy.get("updatedAt") or "",
                      "status": tpl.get("status"), "style": styles.classify(tpl.get("document") or {})})
    return pages


def theme_template(s: Session, theme_id: str, handle: str) -> dict[str, Any]:
    data = s.api("GET", f"/theme-editor/themes/{theme_id}/templates/{handle}")
    return data.get("document", data)


def first_bundle_template(s: Session, theme_id: str, templates: list[dict[str, Any]]) -> str | None:
    for t in templates:
        if t.get("kind") == "product" and styles.classify(theme_template(s, theme_id, t["handle"])) == "bundle":
            return t["handle"]
    return None


def shopdy_blocks(product: dict[str, Any], media: list[dict[str, Any]]) -> list[dict[str, Any]]:
    urls = payload.url_map(media)
    blocks = describe.blocks(product["descriptionHtml"], product["source"]["url"])
    for b in blocks:
        for m in b["media"]:
            m["url"] = urls.get(m["url"], m["url"])  # no copy = still foreign: sections.apply refuses it
    return blocks


def competitor_shot(url: str, out: Path) -> bool:
    """The competitor's first two phone screens (the one picture Claude looks at to confirm the survey)."""
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 360, "height": 800}, is_mobile=True, device_scale_factor=1)
            page.goto(url, wait_until="domcontentloaded", timeout=45_000)
            page.wait_for_timeout(2500)
            out.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(out), full_page=True, clip={"x": 0, "y": 0, "width": 360, "height": 1600})
            browser.close()
        return True
    except Exception:  # noqa: BLE001 - the survey stands without the picture
        return False


def shows_description(doc: dict[str, Any]) -> bool:
    """Does the template's product section print the product's description?"""
    section = styles.product_section(doc)
    return bool(section) and any(b.get("type") == "description" for b in styles.live_blocks(section))


def describe_spec(spec: dict[str, Any], blocks: list[dict[str, Any]], r: dict[str, Any],
                  desc_shown: bool = True) -> list[str]:
    lines = []
    for sec in spec["sections"]:
        used = sorted({v.split(".")[0] for item in [sec.get("settings", {})] + sec.get("blocks", [])
                       for v in item.values() if isinstance(v, str) and sections.REF.fullmatch(v)})
        role = r.get(sec["type"], {}).get("role", "?")
        count = f" · {len(sec['blocks'])} blocks" if sec.get("blocks") else ""
        lines.append(f"- {sec['type']} ({role}) ← {', '.join(used) or '—'}{count}")
    placed = {v for sec in spec["sections"] for item in [sec.get("settings", {})] + sec.get("blocks", [])
              for v in item.values() if isinstance(v, str)}
    lost = [f"b{i}.m{j} ({m['type']})" for i, b in enumerate(blocks) for j, m in enumerate(b["media"])
            if f"b{i}.m{j}" not in placed]
    if lost:
        where = ("they stay in the description" if desc_shown
                 else "NOT on the page: this template shows no description; add them to a section if they matter")
        lines.append(f"- not in a section ({where}): {', '.join(lost)}")
    lines.append(f"- switched off: {', '.join(spec['disable']) or '—'}")
    return lines


def write_md(job: Path, data: dict[str, Any], spec: dict[str, Any], blocks: list[dict[str, Any]]) -> list[str]:
    c = data["choice"]
    r = data["roles"]
    lines = [
        f"# Survey: {job.name}",
        f"Store: {data['store']} · theme {data['theme']['name']}",
        f"Selling: **{c['style']}** ({c['reason']}; bundle {c['counts']['bundle']} · badge {c['counts']['badge']} · "
        f"unknown {c['counts']['unknown']})",
    ]
    if c["style"] == "unknown":
        lines.append("QUESTION for the user: which template of this theme sells as bundle, which as badge? "
                     f"Templates: {', '.join(t['handle'] for t in data['templates'])}")
    else:
        sample = c.get("sample")
        lines.append(f"Template: `{data['templateHandle']}` "
                     + (f"(as {sample['title']})" if sample else "(empty store: the theme's first bundle template)"))
    comp = data["competitor"]
    lines += ["", "## Competitor", f"Offers: {'; '.join(comp['offers'][:4]) or '—'}",
              f"Colours: {', '.join(f'{k} {v}' for k, v in list(comp['colors'].items())[:6]) or '—'}"]
    lines += ["", f"## Template `{data['templateHandle']}`",
              " · ".join(f"{s['key']} ({s['type']}{', off' if s['disabled'] else ''})" for s in data["template"]),
              "Description on the page: " + ("yes (a description block in the product section)" if data["descriptionShown"]
                                             else "**no** (no description block: the sections carry the content)")]
    if data["productTextBlocks"]:
        lines += ["", "## Words of the template in the product section (about another product? → \"productBlocks\")"]
        lines += [f"- {b['key']} ({b['type']}.{b['setting']}): {b['text'][:120]}" for b in data["productTextBlocks"][:8]]
    lines += ["", "## Content sections the theme can take"]
    for t, v in list(r.items())[:10]:
        keys = ", ".join(f"{k}={v[k]}" for k in ("heading", "block", "image", "video", "title", "body", "caption")
                         if v.get(k))
        lines.append(f"- {t}: {v['role']} ({keys}{', max ' + str(v['max']) if v.get('max') else ''})")
    lines += ["", "## Description blocks (verbatim paragraphs go into the sections)"]
    for i, b in enumerate(blocks[:15]):
        media = ", ".join(f"m{j} {m['type']}" for j, m in enumerate(b["media"])) or "no media"
        lines.append(f"- b{i} \"{(b['heading'] or '')[:70]}\" · {len(b['paragraphs'])} paragraphs · {media}")
    lines += ["", "## Draft: sections.draft.json"] + describe_spec(spec, blocks, r, data["descriptionShown"])
    lines += ["", "Next: copy sections.draft.json to sections.json, replace each `bN.heading` used as a section or card "
              "heading by a short heading (decision 10), keep `bN.text`; switch off or refill (\"productBlocks\") the "
              "product-section words above that describe another product; then "
              f"`admin.py page --job {job.name} --sections <job>/sections.json`."]
    (job / "survey.md").write_text("\n".join(lines[:60]) + "\n", encoding="utf-8")
    return lines


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--job", required=True)
    ap.add_argument("--max-pages", type=int, default=60)
    ap.add_argument("--no-shot", action="store_true")
    args = ap.parse_args()
    job = job_dir(args.job)
    state = load_state(job)
    if not state.get("listingId"):
        die("The product is not on a store yet: run admin.py add-to-store first.")
    product = read_json(job / "source" / "product.json")
    media = read_json(job / "media.json")
    t = target(state["env"], need_login=False)
    try:
        with Session(t, make_guard(state), headless=True) as s:
            s.ensure_logged_in()
            own = s.api("GET", f"/theme-editor/listings/{state['listingId']}/template")
            theme_id = own["theme"]["id"]
            editor = s.api("GET", f"/theme-editor/themes/{theme_id}")
            schemas = editor["theme"].get("sectionSchemas") or {}
            templates = [x for x in editor.get("templates", []) if x.get("kind") == "product"]
            pages = store_pages(s, state, args.max_pages)
            choice = styles.choose(pages)
            handle = None
            if choice["sample"]:
                master = s.api("GET", f"/products/{choice['sample']['productId']}")
                handle = master.get("pageTemplateHandle") or "default"
            elif choice["style"] == "bundle":
                handle = first_bundle_template(s, theme_id, templates)
                if handle is None:
                    choice.update({"style": "unknown", "reason": "empty store and no bundle template in the theme"})
            doc = theme_template(s, theme_id, handle) if handle else own.get("document") or {}
    except (ApiError, NetworkError) as exc:
        die(scrub(exc), 5)

    blocks = shopdy_blocks(product, media)
    spec = sections.draft(blocks, schemas, doc) if handle else {"sections": [], "disable": []}
    data = {
        "store": state["store"], "theme": {"id": theme_id, "name": own["theme"].get("name")},
        "choice": choice, "pages": pages[:20], "templateHandle": handle,
        "templates": [{"handle": x["handle"], "name": x.get("name")} for x in templates],
        "template": [{"key": k, "type": doc["sections"][k].get("type"), "disabled": bool(doc["sections"][k].get("disabled"))}
                     for k in doc.get("order", [])],
        "roles": sections.roles(schemas),
        "descriptionShown": shows_description(doc),
        "productTextBlocks": sections.product_text_blocks(doc),
        "competitor": {"offers": [o["text"] for o in product.get("offers", [])], "colors": product.get("colors", {})},
        "blocks": blocks,
        "surveyedAt": now_iso(),
    }
    write_json(job / "survey.json", data)
    write_json(job / "sections.draft.json", spec)
    write_md(job, data, spec, blocks)
    shot = False if args.no_shot else competitor_shot(product["source"]["url"], job / "source" / "competitor-360.png")
    state.update({"style": choice["style"], "templateHandle": handle, "themeId": theme_id,
                  "sampleListingId": (choice.get("sample") or {}).get("listingId"), "step": "surveyed"})
    save_state(job, state)
    emit({"step": "survey", "style": choice["style"], "reason": choice["reason"], "template": handle,
          "sample": (choice.get("sample") or {}).get("title"), "draftSections": [s["type"] for s in spec["sections"]],
          "switchedOff": spec["disable"], "read": f"{job / 'survey.md'}",
          "picture": str(job / "source" / "competitor-360.png") if shot else None,
          "next": "ask the user (style unknown)" if choice["style"] == "unknown" else "write sections.json, admin.py page"})


if __name__ == "__main__":
    main()
