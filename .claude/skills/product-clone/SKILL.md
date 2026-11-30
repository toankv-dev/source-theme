---
name: product-clone
description: Clone one competitor product into a shopdy store — download every picture and video of that product page, create the product in the shopdy admin (title, media, description, every variant with its price and picture) from a Playwright (Python) browser, publish it, add it to the store from Product Catalog, survey how the store sells (bundle or badge) and build the product's page with the store's template and the competitor's description cut into sections, publish the page. Use when the user gives a competitor product link and a store ("clone sản phẩm", "copy sản phẩm đối thủ sang store", "thêm sản phẩm này vào store …", "tạo sản phẩm giống link này"). A whole store page → store-page-from-link (shopdy-promax); a theme → theme-from-link.
argument-hint: "<competitor product url> <store domain> [production]"
---

# Product clone

Spec: `docs/SPEC-product-clone.md` (decisions table = the user's answers). Talk to the user in Vietnamese.
Scripts: `.claude/skills/product-clone/scripts` (below `$S`), run with `python -I` from the repo root, one at a time
(a browser profile cannot be opened twice). Job folder: `downloads/product-clone/<job>/` (git-ignored).

## Work cheaply (every call re-reads the whole conversation)

- **Never read the scripts** (`--help` says how to use one) and never read shopdy-promax: the API is in
  [references/admin-api.md](references/admin-api.md), bundle / badge in [references/selling-styles.md](references/selling-styles.md).
- Each command prints a short JSON: read that, not the job's big files (`product.json`, `media.json`, `survey.json`,
  `page-document.json`). Read `survey.md` (≤ 60 lines) once, look at `source/competitor-360.png` once, and at
  `shots/360.png` only if `verify.py` reports a problem.
- One command per step, in the foreground.

## Input — ask once if something is missing

1. Competitor product link. 2. Store domain (missing → `python -I $S/admin.py stores` and offer the list).
3. Environment: **staging** unless the user said "production" in this request. Never production on your own.
The `.env` at the repo root holds the accounts (`.env.example`); the user fills it in, never through chat.

## Flow

| # | Step | Command | Then |
|---|---|---|---|
| 1 | Download | `python -I $S/fetch_product.py "<url>"` (job name printed; `--job` to choose) | exit 2 = bot check → run again with `--headed`, the user passes it. `guessed` not empty → ask the user about those fields |
| 2 | Sign in | `python -I $S/admin.py login --env <env>` | once per environment (saved profile); no account in `.env` → the user signs in in the window |
| 3 | Create | `python -I $S/admin.py create --job J --env <env>` | exit 3 = a product with that title / handle exists → ask; `--allow-duplicate` only if the user says so |
| 4 | Publish | `python -I $S/admin.py publish --job J` | status active |
| 5 | Add to store | `python -I $S/admin.py add-to-store --job J --store <domain>` | the store's own copy + its listing |
| 6 | Survey | `python -I $S/survey.py --job J` | read `survey.md`; style `unknown` → ask which template is bundle / badge (add the pack block to `styles.py` + selling-styles.md) |
| 6b | Sections | write `<job>/sections.json` | copy `sections.draft.json`; replace headings `bN.heading` used as section / card headings by short ones (decision 10); keep `bN.text` (verbatim); `productBlocks`: switch off or refill the template's words about another product (listed in survey.md) |
| 7 | Page | `python -I $S/admin.py page --job J --sections <job>/sections.json` | the store's template + its pack settings + the sections, saved as the page's draft |
| 8 | Publish page | `python -I $S/admin.py publish-page --job J` | live on that store |
| 9 | Verify | `python -I $S/verify.py --job J` | fix and redo 6b–9 until `problems` is empty (or explain each) |

Every step can run again: a done step prints "already done". Running `survey.py` again means `page` +
`publish-page` again. Exit codes: 0 done · 1 usage / error · 2 bot check · 3 conflict · 4 not signed in (run
`login`) · 5 server refused (the message says why; a local API restarting answers 5xx for a few seconds: run again) ·
6 the guard blocked a request.

## Rules

1. **Copy what the competitor shows**: title verbatim, every visible option value and variant, price and compare-at
   as they are, each variant's picture; sold out there = on sale here (decision 3). Hidden values are skipped.
2. **No competitor file on our store**: every picture / video is uploaded to shopdy first; the scripts stop if a
   competitor host is left anywhere (product, page, storefront).
3. **The store decides bundle or badge** (decision 9): its products' pages; empty store = bundle. Never from the
   competitor's look. The new page takes the sample product's template and pack settings.
4. **Only this job's things**: the guard allows the job's product, its store copy's page and media uploads. Never
   delete, never touch discounts (decision 7), never "Publish to system", never another product, store, theme or
   Theme settings. A look the theme cannot make → say so; it is a `theme-edit` job.
5. **No shopdy-promax code changes** (Jira key + approved spec first). No orders, no checkout.
6. **Secrets**: never print, log, commit or paste `.env` values, tokens or the browser profile.
7. **Never claim done without `verify.py`**: done = its `problems` empty, or each one explained in the report.

## Report (Vietnamese)

- Sản phẩm: title · môi trường · link admin (bản master + bản trên store) · link storefront `https://<domain>/<handle>`.
- Đã copy: số option / variant / ảnh / video, giá; description (đã chuyển media lên shopdy).
- Kiểu bán: bundle / badge, vì sao (store), template + sản phẩm mẫu; các section đã điền / đã tắt; block của
  template đã tắt / thay chữ.
- Cần người dùng xem: media không nằm trong section nào khi template không hiện description, chữ và ảnh của đối thủ
  (thay trước khi chạy quảng cáo), giá gói lấy theo discount của store (skill không đụng discount).
