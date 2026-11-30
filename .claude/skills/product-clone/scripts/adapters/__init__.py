"""One module per competitor platform.

detect(html) -> bool
parse(html, url, extra=None) -> product (the shape in normalize.py)
extra_urls(url) -> [url]   optional: more URLs of the same site fetch_product.py GETs first; their bodies come back
                           in `extra` ({url: text}), e.g. Shopify's /products/<handle>.js
"""
