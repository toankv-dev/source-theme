import glob
import json

import pytest

import styles
from _common import REPO

THEMES = REPO / "themes"


def load(rel):
    return json.loads((THEMES / rel).read_text(encoding="utf-8"))


@pytest.mark.parametrize("rel, style", [
    ("lunara---chirpmall/templates/product.bundle.json", "bundle"),               # kaching
    ("lunara---chirpmall/templates/product.triple-zone-bodysuit.json", "bundle"),
    ("lunara---chirpmall/templates/product.json", "badge"),                       # pills + Add to cart
    ("lunara---chirpmall/templates/product.sizes.json", "badge"),
    ("lunara---chirpmall/templates/product.tiles.json", "badge"),
    ("peakflex/templates/product.bundle.json", "bundle"),                         # variant_cards quantity
    ("wayfare-test/templates/product.json", "badge"),                             # variant_cards auto = option cards
    ("lunara-black-brixpant/templates/product.tredvik-brixpant-bundle.json", "bundle"),  # section "tv-product"
    ("twinklingtree/templates/product.json", "badge"),                            # no options: buy button only
])
def test_repo_templates(rel, style):
    assert styles.classify(load(rel)) == style


def test_every_repo_template_is_classified():
    files = glob.glob(str(THEMES / "*" / "templates" / "product*.json"))
    assert files
    unknown = [f for f in files if styles.classify(json.loads(open(f, encoding="utf-8").read())) == "unknown"]
    assert unknown == []


def doc(*blocks, section_type="product", disabled=False):
    return {"sections": {"main": {"type": section_type, "disabled": disabled,
                                  "blocks": {f"b{i}": b for i, b in enumerate(blocks)}}}, "order": ["main"]}


def test_disabled_pack_block_is_not_a_bundle():
    assert styles.classify(doc({"type": "kaching", "disabled": True}, {"type": "variant_picker"})) == "badge"


def test_unknown_pack_like_block_is_never_guessed():
    assert styles.classify(doc({"type": "bundle_offer"}, {"type": "buy_buttons"})) == "unknown"


def test_no_product_section_is_unknown():
    assert styles.classify(doc({"type": "kaching"}, section_type="rich-text")) == "unknown"
    assert styles.classify(doc({"type": "kaching"}, disabled=True)) == "unknown"


def page(pid, style, updated):
    return {"productId": pid, "title": pid, "style": style, "updatedAt": updated, "template": f"t-{style}"}


def test_choose_empty_store_is_bundle():
    r = styles.choose([])
    assert r["style"] == "bundle" and r["sample"] is None


def test_choose_all_one_style():
    r = styles.choose([page("a", "badge", "2026-11-01"), page("b", "badge", "2026-11-20")])
    assert r["style"] == "badge" and r["sample"]["productId"] == "b"


def test_choose_majority():
    r = styles.choose([page("a", "bundle", "2026-11-01"), page("b", "bundle", "2026-11-02"),
                       page("c", "badge", "2026-11-25")])
    assert r["style"] == "bundle" and r["sample"]["productId"] == "b" and "majority" in r["reason"]


def test_choose_tie_follows_newest():
    r = styles.choose([page("a", "bundle", "2026-11-01"), page("c", "badge", "2026-11-25")])
    assert r["style"] == "badge" and r["sample"]["productId"] == "c" and "tie" in r["reason"]


def test_choose_nothing_classified_asks():
    r = styles.choose([page("a", "unknown", "2026-11-01")])
    assert r["style"] == "unknown" and r["sample"] is None
