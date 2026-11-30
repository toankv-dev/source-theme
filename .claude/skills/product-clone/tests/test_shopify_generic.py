import json

import pytest

from adapters import generic, shopify
from conftest import FIXTURES
from normalize import check

URL = "https://lunara-comfort.com/products/front-support-built-in-bra-tank"
SHOP_HTML = '<script src="https://cdn.shopify.com/s/x.js"></script><a href="/products/front-support-built-in-bra-tank">'


@pytest.fixture(scope="module")
def json_shape():
    text = (FIXTURES / "shopify-product.json").read_text(encoding="utf-8")
    return shopify.parse(SHOP_HTML, URL, {URL + ".json": text})


def test_detect_and_extra_urls():
    assert shopify.detect(SHOP_HTML)
    assert not shopify.detect("<html>/products/x</html>")
    assert shopify.extra_urls(URL + "?variant=1") == [URL + ".js", URL + ".json"]
    assert shopify.extra_urls("https://shop.test/collections/all") == []


def test_real_product_json(json_shape):
    p = json_shape
    assert p["title"] and p["descriptionHtml"]
    assert [(o["name"], len(o["values"])) for o in p["options"]] == [("Color", 10), ("Size", 7)]
    assert len(p["variants"]) == 70
    assert all(v["price"] for v in p["variants"])
    assert all(v["image"] and v["image"].startswith("https://cdn.shopify.com/") for v in p["variants"])
    assert len(p["media"]) == 20
    assert check(p) == []


JS_SHAPE = {
    "title": "Knee Sleeve",
    "description": "<p>Support</p>",
    "options": ["Size", "Side"],
    "variants": [
        {"option1": "S", "option2": "Left", "price": 3146, "compare_at_price": 9997, "available": True,
         "featured_image": {"src": "//cdn.shopify.com/a.jpg"}},
        {"option1": "S", "option2": "Right", "price": 3146, "compare_at_price": None, "available": False,
         "featured_image": None},
        {"option1": "M", "option2": "Left", "price": 3146, "compare_at_price": 9997, "available": True},
    ],
    "media": [
        {"media_type": "image", "src": "//cdn.shopify.com/a.jpg"},
        {"media_type": "video", "sources": [
            {"format": "mp4", "mime_type": "video/mp4", "height": 480, "url": "https://cdn.shopify.com/v480.mp4"},
            {"format": "mp4", "mime_type": "video/mp4", "height": 1080, "url": "https://cdn.shopify.com/v1080.mp4"},
            {"format": "m3u8", "mime_type": "application/x-mpegURL", "height": 1080, "url": "https://x/v.m3u8"}]},
        {"media_type": "external_video", "host": "youtube"},
    ],
}


def test_js_shape_cents_names_and_videos():
    p = shopify.parse(SHOP_HTML, URL, {URL + ".js": json.dumps(JS_SHAPE), URL + ".json": "not json"})
    assert p["options"] == [{"name": "Size", "values": ["S", "M"]}, {"name": "Side", "values": ["Left", "Right"]}]
    assert [(v["price"], v["compareAt"]) for v in p["variants"]] == [("31.46", "99.97"), ("31.46", None),
                                                                     ("31.46", "99.97")]
    assert p["variants"][0]["image"] == "https://cdn.shopify.com/a.jpg"
    assert p["media"] == [{"url": "https://cdn.shopify.com/a.jpg", "type": "image"},
                          {"url": "https://cdn.shopify.com/v1080.mp4", "type": "video"}]


def test_default_title_option_dropped():
    data = {"title": "Bag", "options": [{"name": "Title", "values": ["Default Title"]}],
            "variants": [{"option1": "Default Title", "price": "9.99"}]}
    p = shopify.parse(SHOP_HTML, URL, {URL + ".json": json.dumps({"product": data})})
    assert p["options"] == [] and p["variants"][0]["options"] == [] and check(p) == []


def test_generic_json_ld_marks_guesses():
    html = ('<script type="application/ld+json">{"@context":"https://schema.org","@graph":[{"@type":"WebPage"},'
            '{"@type":"Product","name":"Cozy Socks","description":"Warm.\\nSoft.",'
            '"image":["/i/a.webp",{"url":"https://cdn.test/b.jpg"}],'
            '"offers":{"@type":"Offer","price":"12.5","availability":"https://schema.org/InStock"}}]}</script>')
    p = generic.parse(html, "https://socks.test/p/cozy")
    assert p["title"] == "Cozy Socks"
    assert p["descriptionHtml"] == "<p>Warm.</p><p>Soft.</p>"
    assert [m["url"] for m in p["media"]] == ["https://socks.test/i/a.webp", "https://cdn.test/b.jpg"]
    assert p["variants"][0]["price"] == "12.50" and p["variants"][0]["available"]
    assert {"options", "variants"} <= set(p["guessed"]) and "price" not in p["guessed"]
    assert check(p) == []


def test_generic_open_graph_fallback():
    html = '<meta property="og:title" content="Mug &amp; Co"><meta property="og:image" content="https://c.test/m.png">'
    p = generic.parse(html, "https://c.test/mug")
    assert p["title"] == "Mug & Co" and p["media"][0]["url"] == "https://c.test/m.png"
    assert "price" in p["guessed"] and "title (Open Graph)" in p["guessed"]
