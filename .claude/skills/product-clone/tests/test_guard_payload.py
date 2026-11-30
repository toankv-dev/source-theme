import json

import pytest

import describe
import payload
from adapters import selless
from conftest import FIXTURES
from guard import make_guard

M = "11111111-2222-3333-4444-555555555555"
L = "66666666-7777-8888-9999-000000000000"
OTHER = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"


def test_guard_before_create():
    g = make_guard({})
    assert g("POST", "/products") is None
    assert g("POST", "/products/media/upload") is None
    assert g("PATCH", f"/products/{OTHER}") == "not a step of this job"
    assert g("DELETE", f"/products/{OTHER}") == "product-clone never deletes"


def test_guard_after_create_only_own_ids():
    g = make_guard({"productId": M, "listingId": L})
    assert g("POST", "/products") == "not a step of this job"          # no second product
    assert g("PATCH", f"/products/{M}") is None
    assert g("PATCH", f"/products/{OTHER}") is not None
    assert g("POST", f"/theme-editor/listings/{L}/template/apply") is None
    assert g("PUT", f"/theme-editor/listings/{L}/template/draft?x=1") is None
    assert g("POST", f"/theme-editor/listings/{L}/template/publish") is None
    assert g("POST", f"/theme-editor/listings/{OTHER}/template/publish") is not None
    assert g("PUT", "/theme-editor/themes/x/draft") is not None        # never the theme itself
    assert g("DELETE", f"/products/{M}") is not None


def test_guard_never_discounts_or_publish_to_system():
    g = make_guard({})
    assert "out of scope" in g("POST", "/discounts")
    assert "out of scope" in g("POST", "/product-publish-requests")


@pytest.fixture(scope="module")
def product():
    data = (FIXTURES / "daisybras-next.json").read_text(encoding="utf-8")
    return selless.parse(f'<script id="__NEXT_DATA__">{data}</script>', "https://daisybras.com/")


def copies(product):
    urls = [m["url"] for m in product["media"]] + [v["image"] for v in product["variants"] if v["image"]]
    urls += describe.media_urls(product["descriptionHtml"], product["source"]["url"])
    return {u: f"https://cdn.mystore.test/uploads/media/w/{i}{u[-5:]}" for i, u in enumerate(dict.fromkeys(urls))}


def test_create_body(product):
    urls = copies(product)
    body = payload.create_body(product, urls)
    assert body["status"] == "draft" and body["title"] == product["title"]
    assert [(o["name"], o["position"], len(o["values"])) for o in body["options"]] == [
        ("Color", 1, 10), ("Band Size", 2, 15), ("Cup Size", 3, 7)]
    assert len(body["variants"]) == 1050
    assert all(r["isActive"] and r["price"] == "16.99" and r["compareAtPrice"] == "89.99" for r in body["variants"])
    assert all(r["imageUrl"].startswith("https://cdn.mystore.test/") for r in body["variants"])
    assert len({r["imageUrl"] for r in body["variants"]}) == 10
    assert [m["position"] for m in body["media"]] == list(range(22))
    text = json.dumps(body)
    assert payload.leaks(text, {"selless.us", "daisybras.com"}) == []


def test_missing_copy_stops_the_body(product):
    urls = copies(product)
    urls.pop(product["variants"][0]["image"])
    with pytest.raises(describe.MissingMedia):
        payload.create_body(product, urls)


def test_foreign_hosts():
    p = {"source": {"url": "https://www.daisybras.com/"}}
    media = [{"url": "https://cdn.selless.us/p/a.webp"}, {"url": "https://cdn2.selless.us/t/v.mp4"}]
    assert payload.foreign_hosts(p, media) == {"daisybras.com", "cdn.selless.us", "cdn2.selless.us"}
