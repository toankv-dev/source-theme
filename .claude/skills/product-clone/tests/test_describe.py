import json

import pytest

import describe
from conftest import FIXTURES

DAISY_HOST = "selless.us"


@pytest.fixture(scope="module")
def raw():
    data = json.loads((FIXTURES / "daisybras-next.json").read_text(encoding="utf-8"))
    return data["props"]["pageProps"]["store"]["pages"]["setting"]["parts"]["content"]["middle"]


def shopdy_copies(urls):
    return {u: f"https://cdn.chirpmall.com/uploads/media/test/{i}.{u.rsplit('.', 1)[-1]}" for i, u in enumerate(urls)}


def test_media_in_page_order(raw):
    urls = describe.media_urls(raw)
    assert len(urls) == 7
    assert sum(u.endswith(".mp4") for u in urls) == 3
    assert all(DAISY_HOST in u for u in urls)


def test_clean_keeps_structure_and_inline_style(raw):
    out = describe.clean(raw)
    assert out.count("<h3") == 5 and out.count("<p") == 15
    assert out.count("<video") == 3 and out.count("<img") == 4
    assert "color: #e67e23" in out and "text-align: center" in out
    assert "font-family" not in out and "box-sizing" not in out  # not on the safe list


def test_swap_leaves_no_competitor_url(raw):
    urls = describe.media_urls(raw)
    out = describe.clean(raw, shopdy_copies(urls))
    assert DAISY_HOST not in out
    assert out.count("cdn.chirpmall.com/uploads/media/test/") == 7


def test_lazy_pictures_use_the_full_file(raw):
    urls = describe.media_urls(raw)
    assert not any("/c/96x96/" in u for u in urls)
    assert "https://cdn.selless.us/p/5ss56ghte5jvyf0kd5udfqers/i/7590zsryf2eauum7dlezniqk5.jpeg" in urls


def test_videos_play_like_the_original(raw):
    out = describe.clean(raw)
    assert out.count("<source") == 3          # only inside <video>
    assert "poster=" not in out               # posters pointed at the .mp4 itself
    assert out.count("autoplay") == 3         # loop + muted clips: the original's script started them


def test_missing_copy_is_an_error(raw):
    urls = describe.media_urls(raw)
    with pytest.raises(describe.MissingMedia) as exc:
        describe.clean(raw, shopdy_copies(urls[1:]))
    assert exc.value.urls == [urls[0]]


def test_dangerous_markup_removed():
    html = ('<p onclick="x()" class="a" id="b">Hi <a href="https://rival.test/buy">buy</a></p>'
            '<script>alert(1)</script><iframe src="https://rival.test"></iframe>'
            '<img src="/i/a.webp" onerror="x()"><p style="color:red;background:url(x)">t</p>')
    out = describe.clean(html, base="https://rival.test/")
    assert out == ('<p>Hi buy</p><img src="https://rival.test/i/a.webp"><p style="color: red;">t</p>')


def test_entities_survive(raw):
    out = describe.clean("<p>Bras &amp; more &lt;3</p>")
    assert out == "<p>Bras &amp; more &lt;3</p>"


def test_blocks_cut_at_headings(raw):
    parts = describe.blocks(raw)
    assert [b["heading"] for b in parts] == [
        "Comfortable bra with front button in a second! Elders' Favorite Bra ❤",
        "Full Coverage Support",
        "Free from Discomfort",
        "Breathable All-Day",
        "Easy Sizing - We've Got Your Size Covered!",
    ]
    assert [len(b["media"]) for b in parts] == [2, 3, 1, 1, 0]
    assert [m["type"] for m in parts[0]["media"]] == ["video", "video"]
    assert sum(len(b["paragraphs"]) for b in parts) == 8  # the other 7 <p> hold only a picture or a clip
    text = " ".join(" ".join([b["heading"]] + b["paragraphs"]) for b in parts)
    import re
    assert text == " ".join(re.sub(r"<[^>]+>", " ", describe.clean(raw)).split())  # no word lost
