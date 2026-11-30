import json
from collections import Counter

import pytest

from adapters import selless
from conftest import FIXTURES
from normalize import check, money, summary

URL = "https://daisybras.com/"


@pytest.fixture(scope="module")
def html():
    data = (FIXTURES / "daisybras-next.json").read_text(encoding="utf-8")
    return f'<html><head></head><body><script id="__NEXT_DATA__" type="application/json">{data}</script></body></html>'


@pytest.fixture(scope="module")
def product(html):
    return selless.parse(html, URL)


def test_detects_selless(html):
    assert selless.detect(html)
    assert not selless.detect("<html><script id='x'>{}</script></html>")


def test_title_verbatim(product):
    assert product["title"] == "Daisy Bra - COMFORTABLE & CONVENIENT FRONT BUTTON BRA"


def test_options_without_hidden_values(product):
    opts = {o["name"]: o["values"] for o in product["options"]}
    assert list(opts) == ["Color", "Band Size", "Cup Size"]
    assert [len(v) for v in opts.values()] == [10, 15, 7]
    assert not any("wrong printing" in v for v in opts["Color"])
    assert opts["Cup Size"] == ["A", "B", "C", "D", "DD (E)", "DDD (F)", "G"]


def test_every_visible_combination_once(product):
    variants = product["variants"]
    assert len(variants) == 1050
    assert len({tuple(v["options"]) for v in variants}) == 1050
    assert sum(not v["available"] for v in variants) == 220  # sold out there, still sold here


def test_prices_copied(product):
    assert {(v["price"], v["compareAt"]) for v in product["variants"]} == {("16.99", "89.99")}


def test_variant_image_is_its_colour(product):
    by_colour = {}
    for v in product["variants"]:
        by_colour.setdefault(v["options"][0], set()).add(v["image"])
    assert all(len(images) == 1 for images in by_colour.values())
    images = {next(iter(s)) for s in by_colour.values()}
    assert len(images) == 10
    assert all(u.startswith("https://cdn.selless.us/p/") for u in images)


def test_gallery_in_order(product):
    media = product["media"]
    assert len(media) == 22
    assert Counter(m["type"] for m in media) == {"image": 22}
    assert media[0]["url"] == "https://cdn.selless.us/p/5ss56ghte5jvyf0kd5udfqers/i/3hd0mbg1yhc0ypyy6w3y2jh7g.webp"


def test_description_and_colours(product):
    html = product["descriptionHtml"]
    assert html.count("<h3") == 5 and html.count("<video") == 3 and html.count("<img") == 4
    assert product["colors"]["primary"] == "#1b1b1b"


def test_offers_are_recorded(product):
    assert any("80% off" in o["text"] for o in product["offers"])


def test_product_passes_checks(product):
    assert check(product) == []
    s = summary(product)
    assert s["variants"] == 1050 and s["variantImages"] == 10 and s["gallery"] == 22


def test_money():
    assert money(16.99) == "16.99" and money("$1,234.5") == "1234.50" and money("") is None
    assert money(0.005) == "0.01"
