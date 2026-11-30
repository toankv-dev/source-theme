import verify

PRODUCT = {"title": "Daisy Bra - COMFORTABLE & CONVENIENT FRONT BUTTON BRA", "variants": [{"price": "16.99"}]}
STATE = {"sections": {"filled": [{"key": "pc_features_1"}], "disabled": ["logo_strip"]}}
DOC = {"sections": {"pc_features_1": {"blocks": {"b1": {"settings": {
    "image": "http://localhost:5173/uploads/media/w/u/a.webp", "title": "Full Coverage"}}}}}}
SURVEY = {"descriptionShown": True, "blocks": [
    {"heading": "Full Coverage Support", "media": [{"url": "http://localhost:5173/uploads/media/w/u/b.webp"}]}]}
GOOD = ('<h1>Daisy Bra - COMFORTABLE &amp; CONVENIENT FRONT BUTTON BRA</h1><span>$16.99</span>'
        '<div id="adlux-section-pc_features_1"><img src="/uploads/media/w/u/a.webp"></div>'
        '<h3>Full Coverage Support</h3><img src="/uploads/media/w/u/b.webp">')


def test_good_page_has_no_problem():
    checks = verify.html_checks(GOOD, PRODUCT, SURVEY, STATE, {"selless.us"}, DOC)
    assert checks["sectionMedia"] == "1/1" and checks["descriptionMedia"] == "1/1"  # matched by path
    assert checks["sectionsShown"] == "1/1" and checks["sectionsOff"] == "1/1"
    assert verify.problems_of(checks) == []


def test_template_without_description_is_not_a_problem():
    checks = verify.html_checks(GOOD, PRODUCT, {**SURVEY, "descriptionShown": False}, STATE, set(), DOC)
    assert "descriptionHeadings" not in checks and "not shown" in checks["description"]
    assert verify.problems_of(checks) == []


def test_problems_are_named():
    bad = GOOD.replace("$16.99", "").replace('<div id="adlux-section-pc_features_1">', "<div>") + \
        '<div id="adlux-section-logo_strip"></div><img src="https://cdn.selless.us/x.webp">'
    problems = verify.problems_of(verify.html_checks(bad, PRODUCT, SURVEY, STATE, {"selless.us"}, DOC))
    assert problems == ["price: missing", "competitorLinks: ['selless.us']", "sectionsShown: 0/1", "sectionsOff: 0/1"]


def test_storefront_url():
    st = {"handle": "daisy-bra", "store": "story-test.local", "env": "local"}
    assert verify.storefront_url(st, "http://localhost:5173") == "http://localhost:4000/daisy-bra?domain=story-test.local"
    assert verify.storefront_url({**st, "env": "staging", "store": "shop.test"}, "https://x") == "https://shop.test/daisy-bra"
