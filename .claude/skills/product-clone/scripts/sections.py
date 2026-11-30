"""The product page's content sections from the competitor's description (spec decision 4: description AND sections).

sections.json (survey.py writes a draft, Claude shortens the headings, admin.py page applies it):
{
  "sections": [
    {"type": "<a section type of the store's theme>",
     "settings": {"<setting id>": value, …},
     "blocks": [{"type": "<block type, optional when the section has one>", "<setting id>": value, …}]}
  ],
  "disable": ["<section key of the template>", …],      # switched off (eye icon), never deleted
  "productBlocks": {"<block key>": {"disabled": true}    # the template's words in the product section that are
                    | {"settings": {"<id>": value}}}     #   about another product (survey.md lists them)
}
Values may point at the description blocks survey.md lists:
  "b2.heading"   block 2's heading          "b2.text"   its paragraphs, verbatim (<p>…</p> in richtext fields)
  "b2.m0"        its first picture / video  (the shopdy copy, never the competitor's file)
A section type the template already has is filled in place; another one is added right after the product section.
Field ids, block types and max_blocks are checked against the theme's own section schemas.
"""

from __future__ import annotations

import copy
import html as htmllib
import json
import re
from typing import Any

import styles

REF = re.compile(r"b(\d+)\.(heading|text|m(\d+))")
TITLE_IDS = ("heading", "title", "name")
BODY_IDS = ("body", "text", "caption", "description")
KEEP_TYPES = {"product", "reviews", "sc-reviews", "faq", "related", "money-back", "guarantee", "marquee", "sc-trust",
              "trust"}
CARD_PREFERENCE = ("sc-features", "features", "sc-details")


class SpecError(ValueError):
    pass


def fields(settings: list[dict[str, Any]]) -> dict[str, str]:
    return {s["id"]: s.get("type", "text") for s in settings or [] if s.get("id")}


def _pick(fs: dict[str, str], ids: tuple[str, ...]) -> str | None:
    return next((i for i in ids if i in fs), None)


def _image_field(fs: dict[str, str]) -> str | None:
    return next((i for i, t in fs.items() if t == "image_picker" and not re.search(r"video|poster|logo", i)), None)


def _video_field(fs: dict[str, str]) -> str | None:
    return next((i for i in fs if "video" in i and not i.startswith("default")), None)


def roles(schemas: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """What each section type of the theme can take: cards (picture + title + text), videos, or text."""
    out: dict[str, dict[str, Any]] = {}
    for stype, schema in schemas.items():
        if stype in KEEP_TYPES or not isinstance(schema, dict):
            continue
        sfs = fields(schema.get("settings", []))
        for block in schema.get("blocks", []):
            bfs = fields(block.get("settings", []))
            if _video_field(bfs):
                out.setdefault(stype, {"role": "videos", "block": block["type"], "video": _video_field(bfs),
                                       "caption": _pick(bfs, ("caption", "name", "title")),
                                       "heading": _pick(sfs, TITLE_IDS), "max": schema.get("max_blocks")})
            elif _image_field(bfs) and _pick(bfs, TITLE_IDS) and _pick(bfs, BODY_IDS):
                out.setdefault(stype, {"role": "cards", "block": block["type"], "image": _image_field(bfs),
                                       "title": _pick(bfs, TITLE_IDS), "body": _pick(bfs, BODY_IDS),
                                       "heading": _pick(sfs, TITLE_IDS), "max": schema.get("max_blocks")})
        if stype not in out and not schema.get("blocks") and _pick(sfs, TITLE_IDS) and _pick(sfs, BODY_IDS):
            out[stype] = {"role": "media-text" if _image_field(sfs) else "text", "heading": _pick(sfs, TITLE_IDS),
                          "body": _pick(sfs, BODY_IDS), "image": _image_field(sfs)}
    return out


def draft(blocks: list[dict[str, Any]], schemas: dict[str, Any], doc: dict[str, Any]) -> dict[str, Any]:
    """A first sections.json: videos → a video section, blocks with a picture → cards, text-only blocks → text
    sections; the template's other content sections are switched off (they hold another product's words)."""
    r = roles(schemas)
    in_doc = [doc["sections"][k].get("type") for k in doc.get("order", [])]
    spec: dict[str, Any] = {"sections": [], "disable": []}

    def best(role: str, prefer: tuple[str, ...] = ()) -> str | None:
        cands = [t for t, v in r.items() if v["role"] == role]
        cands.sort(key=lambda t: (t not in in_doc, prefer.index(t) if t in prefer else len(prefer), t))
        return cands[0] if cands else None

    videos = [(i, j) for i, b in enumerate(blocks) for j, m in enumerate(b["media"]) if m["type"] == "video"]
    vtype = best("videos")
    if videos and vtype:
        v = r[vtype]
        items = [{v["video"]: f"b{i}.m{j}", **({v["caption"]: f"b{i}.heading"} if v["caption"] else {})}
                 for i, j in videos][: v["max"] or None]
        spec["sections"].append({"type": vtype, "settings": {v["heading"]: "b0.heading"} if v["heading"] else {},
                                 "blocks": items})
    with_image = [i for i, b in enumerate(blocks) if any(m["type"] == "image" for m in b["media"])]
    ctype = best("cards", CARD_PREFERENCE)
    if with_image and ctype:
        c = r[ctype]
        items = []
        for i in with_image[: c["max"] or None]:
            j = next(j for j, m in enumerate(blocks[i]["media"]) if m["type"] == "image")
            items.append({c["image"]: f"b{i}.m{j}", c["title"]: f"b{i}.heading", c["body"]: f"b{i}.text"})
        spec["sections"].append({"type": ctype, "settings": {}, "blocks": items})
    ttype = best("text") or best("media-text")
    if ttype:
        t = r[ttype]
        for i in [i for i in range(len(blocks)) if i not in with_image and blocks[i]["paragraphs"]][:3]:
            spec["sections"].append({"type": ttype, "settings": {t["heading"]: f"b{i}.heading", t["body"]: f"b{i}.text"}})
    filled = {s["type"] for s in spec["sections"]}
    reused: set[str] = set()
    for key in doc.get("order", []):
        stype = doc["sections"][key].get("type")
        if stype in filled and stype not in reused:
            reused.add(stype)  # the first section of a filled type is reused in place
            continue
        if stype not in KEEP_TYPES and not doc["sections"][key].get("disabled"):
            spec["disable"].append(key)
    return spec


def resolve(value: Any, ftype: str, blocks: list[dict[str, Any]]) -> Any:
    if not isinstance(value, str) or not REF.fullmatch(value.strip()):
        return value
    m = REF.fullmatch(value.strip())
    i = int(m.group(1))
    if i >= len(blocks):
        raise SpecError(f"{value}: the description has {len(blocks)} blocks")
    block = blocks[i]
    if m.group(2) == "heading":
        return block["heading"] or ""
    if m.group(2) == "text":
        paras = block["paragraphs"]
        return "".join(f"<p>{htmllib.escape(p)}</p>" for p in paras) if ftype == "richtext" else " ".join(paras)
    j = int(m.group(3))
    if j >= len(block["media"]):
        raise SpecError(f"{value}: block {i} has {len(block['media'])} pictures / videos")
    return block["media"][j]["url"]


def _settings(given: dict[str, Any], fs: dict[str, str], where: str, blocks: list[dict[str, Any]]) -> dict[str, Any]:
    out = {}
    for key, value in (given or {}).items():
        if key not in fs:
            raise SpecError(f"{where}: no setting '{key}' (has: {', '.join(list(fs)[:12])})")
        out[key] = resolve(value, fs[key], blocks)
    return out


def apply(doc: dict[str, Any], spec: dict[str, Any], schemas: dict[str, Any], blocks: list[dict[str, Any]],
          foreign_hosts: set[str] | frozenset[str] = frozenset()) -> tuple[dict[str, Any], dict[str, Any]]:
    doc = copy.deepcopy(doc)
    order: list[str] = doc.setdefault("order", list(doc.get("sections", {})))
    used: set[str] = set()
    insert_at = order.index("product") + 1 if "product" in order else 1
    report: dict[str, Any] = {"filled": [], "disabled": []}
    for n, sec in enumerate(spec.get("sections", []), 1):
        stype = sec.get("type", "")
        schema = schemas.get(stype)
        if not schema or stype == "product":
            raise SpecError(f"section {n}: the theme has no content section '{stype}'")
        settings = _settings(sec.get("settings"), fields(schema.get("settings", [])), stype, blocks)
        new_blocks = None
        if "blocks" in sec:
            kinds = {b["type"]: b for b in schema.get("blocks", [])}
            if not kinds:
                raise SpecError(f"{stype} takes no blocks")
            if schema.get("max_blocks") and len(sec["blocks"]) > schema["max_blocks"]:
                raise SpecError(f"{stype}: {len(sec['blocks'])} blocks, at most {schema['max_blocks']}")
            new_blocks = []
            for item in sec["blocks"]:
                item = dict(item)
                kind = item.pop("type", None) or (next(iter(kinds)) if len(kinds) == 1 else None)
                if kind not in kinds:
                    raise SpecError(f"{stype}: say the block type ({', '.join(kinds)})")
                new_blocks.append({"type": kind, "settings": _settings(
                    item, fields(kinds[kind].get("settings", [])), f"{stype} block {kind}", blocks)})
        key = next((k for k in order if doc["sections"][k].get("type") == stype and k not in used), None)
        if key is None:
            key = f"pc_{re.sub(r'[^a-z0-9]+', '_', stype)}_{n}"
            doc["sections"][key] = {"type": stype, "settings": {}}
            order.insert(insert_at, key)
            insert_at += 1
        section = doc["sections"][key]
        section["settings"] = {**(section.get("settings") or {}), **settings}
        if new_blocks is not None:
            section["blocks"] = {f"b{i}": b for i, b in enumerate(new_blocks, 1)}
            section["blockOrder"] = list(section["blocks"])
        section.pop("disabled", None)
        used.add(key)
        report["filled"].append({"key": key, "type": stype, "blocks": len(new_blocks or [])})
    report["productBlocks"] = _product_blocks(doc, spec.get("productBlocks") or {}, blocks)
    for key in spec.get("disable", []):
        if key not in doc["sections"]:
            raise SpecError(f"disable: the template has no section '{key}'")
        if key in used or doc["sections"][key].get("type") == "product":
            raise SpecError(f"disable: '{key}' is filled or is the product section")
        doc["sections"][key]["disabled"] = True
        report["disabled"].append(key)
    text = json.dumps(doc, ensure_ascii=False)
    leaked = sorted(h for h in foreign_hosts if h in text)
    if leaked:
        raise SpecError(f"the page would still use the competitor's files: {leaked}")
    return doc, report


def _product_blocks(doc: dict[str, Any], changes: dict[str, Any], blocks: list[dict[str, Any]]) -> list[str]:
    """"productBlocks": {"<block key>": {"disabled": true} | {"settings": {"<id>": value}}} — the template's own
    words inside the product section (a founder quote, a Details row…) that describe another product. Only settings
    the block already has can be changed; HTML ones take <p> paragraphs from "bN.text"."""
    if not changes:
        return []
    section = styles.product_section(doc)
    if section is None:
        raise SpecError("productBlocks: the page has no product section")
    done = []
    for key, change in changes.items():
        block = (section.get("blocks") or {}).get(key)
        if block is None:
            raise SpecError(f"productBlocks: no block '{key}' in the product section")
        if block.get("type") in styles.PACK_BLOCKS or block.get("type") in styles.SELL_BLOCKS:
            raise SpecError(f"productBlocks: '{key}' sells the product: leave it to the template")
        settings = block.setdefault("settings", {})
        for sk, value in (change.get("settings") or {}).items():
            if sk not in settings:
                raise SpecError(f"productBlocks {key}: no setting '{sk}' (has: {', '.join(settings)})")
            current = settings[sk]
            ftype = "richtext" if isinstance(current, str) and current.lstrip().startswith("<") else "text"
            settings[sk] = resolve(value, ftype, blocks)
        if change.get("disabled"):
            block["disabled"] = True
        done.append(key)
    return done


def product_text_blocks(doc: dict[str, Any]) -> list[dict[str, str]]:
    """The product section's blocks that carry the template's words (for survey.md: is it about this product?)."""
    section = styles.product_section(doc) or {}
    out = []
    order = section.get("blockOrder") or list(section.get("blocks") or {})
    for key in order:
        block = (section.get("blocks") or {}).get(key) or {}
        if block.get("disabled") or block.get("type") in styles.SELL_BLOCKS:
            continue
        for sk, value in (block.get("settings") or {}).items():
            if isinstance(value, str) and len(value) > 25 and not value.startswith(("http", "/", "#")):
                text = " ".join(re.sub(r"<[^>]+>", " ", htmllib.unescape(value)).split())
                out.append({"key": key, "type": block.get("type", ""), "setting": sk, "text": text[:140]})
                break
    return out


def copy_pack(doc: dict[str, Any], sample_doc: dict[str, Any] | None) -> str | None:
    """Give the new page the store's pack settings (titles, badges, selected pack): the sample's pack block
    settings go into the new page's block of the same type. Returns that block type, or None."""
    if not sample_doc:
        return None
    src_section, dst_section = styles.product_section(sample_doc), styles.product_section(doc)
    if not src_section or not dst_section:
        return None
    src = next((b for b in styles.live_blocks(src_section) if b.get("type") in styles.PACK_BLOCKS), None)
    if not src:
        return None
    for block in (dst_section.get("blocks") or {}).values():
        if block.get("type") == src["type"]:
            block["settings"] = copy.deepcopy(src.get("settings") or {})
            block.pop("disabled", None)
            return src["type"]
    return None
