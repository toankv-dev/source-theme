from pathlib import Path

import fetch_product as fp


def product():
    return {
        "media": [{"url": "https://cdn.test/a.webp", "type": "image"}, {"url": "https://cdn.test/b.jpg", "type": "image"}],
        "variants": [{"image": "https://cdn.test/a.webp"}, {"image": "https://cdn.test/c.webp"}, {"image": None}],
        "descriptionHtml": '<p><img data-src="https://cdn.test/d.jpeg" src="https://cdn.test/c/96x96/d.jpeg"></p>'
                           '<video loop muted><source src="https://cdn.test/v.mp4"></video>',
    }


def test_media_list_once_with_groups_in_order():
    items = fp.media_list(product(), "https://rival.test/")
    assert [(i["url"].rsplit("/", 1)[-1], i["groups"], i["type"]) for i in items] == [
        ("a.webp", ["gallery", "variant"], "image"),
        ("b.jpg", ["gallery"], "image"),
        ("c.webp", ["variant"], "image"),
        ("d.jpeg", ["description"], "image"),   # the full file, not the 96 px placeholder
        ("v.mp4", ["description"], "video"),
    ]


def test_extension_from_url_then_content_type():
    assert fp.extension("https://x.test/p/a.JPEG", None) == ".jpg"
    assert fp.extension("https://x.test/file?id=1", "video/mp4; charset=binary") == ".mp4"
    assert fp.extension("https://x.test/file", "application/x-unknown") == ".bin"


def test_bot_check_only_from_title():
    assert fp.is_bot_check("<html><title>Just a moment...</title></html>")
    assert not fp.is_bot_check('<title>Daisy Bra</title><script src="https://www.google.com/recaptcha/api.js">')


def test_download_names_file_and_keeps_existing(tmp_path):
    src = tmp_path / "src.webp"
    src.write_bytes(b"RIFF....WEBP")
    folder = tmp_path / "media"
    folder.mkdir()
    entry = {"url": src.as_uri(), "groups": ["gallery"], "type": "image"}
    first = fp.download(entry, 7, folder, "https://rival.test/", 1 << 20)
    assert first["file"] == "007-gallery.webp" and first["bytes"] == 12
    src.unlink()  # a second run must not need the source again
    again = fp.download(entry, 7, folder, "https://rival.test/", 1 << 20)
    assert again["file"] == "007-gallery.webp" and "error" not in again


def test_download_too_large_is_an_error(tmp_path):
    src = tmp_path / "big.mp4"
    src.write_bytes(b"x" * 2048)
    folder = tmp_path / "media"
    folder.mkdir()
    res = fp.download({"url": src.as_uri(), "groups": ["description"], "type": "video"}, 1, folder, "", 1024)
    assert "error" in res and not list(folder.iterdir())
