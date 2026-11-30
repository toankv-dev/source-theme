import json

import pytest

import describe
import sections
from conftest import FIXTURES

LOCAL = ("features", "image-with-text", "rich-text", "custom-html", "money-back", "image-ticker", "faq", "reviews", "product")


@pytest.fixture(scope="module")
def schemas():
    return json.loads((FIXTURES / "theme-schemas.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def local(schemas):
    return {k: v for k, v in schemas.items() if k in LOCAL}  # the local test theme: no sc-* sections


@pytest.fixture(scope="module")
def doc():
    return json.loads((FIXTURES / "lunara-story-doc.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def blocks():
    data = json.loads((FIXTURES / "daisybras-next.json").read_text(encoding="utf-8"))
    html = data["props"]["pageProps"]["store"]["pages"]["setting"]["parts"]["content"]["middle"]
    out = describe.blocks(html, "https://daisybras.com/")
    for b in out:
        for m in b["media"]:
            m["url"] = "https://cdn.mystore.test/uploads/media/" + m["url"].rsplit("/", 1)[-1]
    return out


def test_roles_read_the_theme(schemas):
    r = sections.roles(schemas)
    assert r["features"]["role"] == "cards" and r["features"]["image"] == "image"
    assert r["sc-features"]["role"] == "cards" and r["sc-features"]["title"] == "heading"
    assert r["sc-reels"]["role"] == "videos" and r["sc-reels"]["video"] == "video"
    assert r["rich-text"]["role"] == "text" and r["image-with-text"]["role"] == "media-text"
    assert "faq" not in r and "money-back" not in r


def test_draft_on_the_local_theme(local, doc, blocks):
    spec = sections.draft(blocks, local, doc)
    types = [s["type"] for s in spec["sections"]]
    assert types == ["features", "rich-text", "rich-text", "rich-text"]   # no video section in this theme
    cards = spec["sections"][0]["blocks"]
    assert [c["title"] for c in cards] == ["b1.heading", "b2.heading"]       # the blocks with a picture
    texts = [s["settings"]["heading"] for s in spec["sections"][1:]]
    assert texts == ["b0.heading", "b3.heading", "b4.heading"]               # b3 has only a clip, b4 no media
    assert spec["disable"] == ["logo_strip", "iwt_slimmer", "iwt_digging", "photo_strip"]  # another product's words


def test_draft_on_chirpmall_puts_videos_in_reels(schemas, doc, blocks):
    spec = sections.draft(blocks, schemas, doc)
    reels = next(s for s in spec["sections"] if s["type"] == "sc-reels")
    assert [b["video"] for b in reels["blocks"]] == ["b0.m0", "b0.m1", "b3.m0"]
    assert next(s for s in spec["sections"] if s["blocks"] if s["type"] != "sc-reels")["type"] == "sc-features"


def test_apply_fills_and_switches_off(local, doc, blocks):
    spec = sections.draft(blocks, local, doc)
    spec["sections"][0]["settings"] = {"heading": "Why women love it"}  # Claude's shorter heading
    new, report = sections.apply(doc, spec, local, blocks, {"selless.us", "daisybras.com"})
    order = new["order"]
    assert order[0] == "product" and order[1].startswith("pc_features")
    feat = new["sections"][order[1]]
    assert feat["settings"]["heading"] == "Why women love it"
    first = feat["blocks"][feat["blockOrder"][0]]["settings"]
    assert first["title"] == "Full Coverage Support"
    assert first["image"].startswith("https://cdn.mystore.test/")
    assert "<p>" not in first["body"] and first["body"]                     # textarea: plain text
    text = new["sections"][order[2]]["settings"]["body"]
    assert text.startswith("<p>")                                            # richtext: paragraphs
    assert all(new["sections"][k].get("disabled") for k in spec["disable"])
    assert not new["sections"]["money_back"].get("disabled") and not new["sections"]["faq"].get("disabled")
    assert doc["sections"]["logo_strip"].get("disabled") is None            # the input is not modified
    assert {f["type"] for f in report["filled"]} == {"features", "rich-text"}


def test_apply_reuses_a_template_section(local, doc, blocks):
    spec = {"sections": [{"type": "image-with-text", "settings": {"heading": "b2.heading", "body": "b2.text",
                                                                   "image": "b2.m0"}}], "disable": []}
    new, _ = sections.apply(doc, spec, local, blocks)
    assert new["order"] == doc["order"]                                      # filled in place
    assert new["sections"]["iwt_slimmer"]["settings"]["heading"] == "Free from Discomfort"


@pytest.mark.parametrize("spec, message", [
    ({"sections": [{"type": "sc-reels", "blocks": []}]}, "no content section 'sc-reels'"),
    ({"sections": [{"type": "features", "settings": {"colour": "red"}}]}, "no setting 'colour'"),
    ({"sections": [{"type": "features", "blocks": [{"title": "b9.heading"}]}]}, "has 5 blocks"),
    ({"sections": [{"type": "features", "blocks": [{"image": "b4.m0"}]}]}, "block 4 has 0"),
    ({"sections": [{"type": "features", "blocks": [{"title": "x"}] * 13}]}, "at most 12"),
    ({"sections": [], "disable": ["nope"]}, "no section 'nope'"),
    ({"sections": [], "disable": ["product"]}, "product section"),
])
def test_apply_rejects_bad_specs(local, doc, blocks, spec, message):
    with pytest.raises(sections.SpecError, match=message):
        sections.apply(doc, spec, local, blocks)


def test_apply_refuses_competitor_files(local, doc, blocks):
    spec = {"sections": [{"type": "rich-text", "settings": {"body": '<img src="https://cdn.selless.us/a.webp">'}}]}
    with pytest.raises(sections.SpecError, match="competitor"):
        sections.apply(doc, spec, local, blocks, {"selless.us"})


def test_copy_pack_from_the_sample():
    def page(settings):
        return {"sections": {"product": {"type": "product", "blocks": {
            "k": {"type": "kaching", "settings": settings}, "t": {"type": "title", "settings": {}}},
            "blockOrder": ["t", "k"]}}, "order": ["product"]}
    new = page({"pack1_title": "Buy 1"})
    sample = page({"pack1_title": "Single", "pack2_title": "BUY 2 GET 1", "selected": "2"})
    assert sections.copy_pack(new, sample) == "kaching"
    assert new["sections"]["product"]["blocks"]["k"]["settings"]["pack2_title"] == "BUY 2 GET 1"
    assert sections.copy_pack(new, None) is None


def test_product_text_blocks_listed(doc):
    listed = {b["key"]: b for b in sections.product_text_blocks(doc)}
    assert "tank" in listed["founder_quote"]["text"] and "tank top" in listed["row_details"]["text"]
    assert listed["row_details"]["setting"] == "content"
    assert "variant_picker" not in listed and "buy_buttons" not in listed


def test_product_blocks_switched_off_or_refilled(local, doc, blocks):
    spec = {"sections": [], "productBlocks": {
        "founder_quote": {"disabled": True},
        "row_size_chart": {"settings": {"content": "b4.text"}}}}
    new, report = sections.apply(doc, spec, local, blocks)
    pb = new["sections"]["product"]["blocks"]
    assert pb["founder_quote"]["disabled"] is True
    assert pb["row_size_chart"]["settings"]["content"].startswith("<p>From Cup A to G!")  # HTML field: paragraphs
    assert report["productBlocks"] == ["founder_quote", "row_size_chart"]


@pytest.mark.parametrize("change, message", [
    ({"nope": {"disabled": True}}, "no block 'nope'"),
    ({"row_details": {"settings": {"colour": "x"}}}, "no setting 'colour'"),
    ({"buy_buttons": {"disabled": True}}, "sells the product"),
])
def test_product_blocks_errors(local, doc, blocks, change, message):
    with pytest.raises(sections.SpecError, match=message):
        sections.apply(doc, {"sections": [], "productBlocks": change}, local, blocks)
