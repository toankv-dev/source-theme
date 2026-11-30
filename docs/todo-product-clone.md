# Todo: skill `product-clone`

Spec: [SPEC-product-clone.md](SPEC-product-clone.md) · Plan: [plan-product-clone.md](plan-product-clone.md).
`SK` = `.claude/skills/product-clone`. Test: `cd SK && python -m pytest -q`. Mọi lệnh Python chạy với `python -I`.

## Giai đoạn 0: Spike

- [x] **T1: Spike API admin trên local stack**
  - Mô tả: một script tạm (trong `downloads/product-clone/_spike/`, không commit) đăng nhập `localhost:5173` bằng
    tài khoản local trong `.env`, rồi gọi lần lượt: upload 1 ảnh (`/api/media/upload`) + 1 video (upload-sessions);
    `POST /api/products` (3 option, 1050 variant, `imageUrl`, media, description HTML); `PATCH` status `active`;
    `POST /api/products/bulk-add-to-store` vào `story-test.local`; tìm bản của store + `listingId`; đọc
    `/api/theme-editor/listings/<id>/template` của sản phẩm mới và của `story-comfort-tank`; thử apply theo handle;
    lưu draft; publish; mở storefront. Cuối cùng gỡ sản phẩm thử khỏi local (chỉ sản phẩm do spike tạo).
  - Tiêu chí:
    - `SK/references/admin-api.md`: mỗi endpoint có method, path, body tối thiểu, response rút gọn, lỗi hay gặp.
    - Ghi rõ: 1050 variant qua được trong một request hay giới hạn bao nhiêu; thời gian; đường upload video; document
      listing có ghi template gốc không; cách áp template được chọn (quyết định 6 của plan).
  - Kiểm: đọc admin-api.md; storefront local của sản phẩm thử trả 200 trước khi gỡ.
  - Phụ thuộc: không. File: `SK/references/admin-api.md`. Cỡ: M.

### Checkpoint 0
- [x] Spike xong, mọi điểm "chưa rõ" của plan có câu trả lời; gì khác spec → báo người dùng trước khi làm tiếp.

## Giai đoạn 1: Lấy dữ liệu đối thủ

- [x] **T2: Khung skill + `.env` + chọn môi trường**
  - Mô tả: tạo `SK/` (SKILL.md tạm), `.env.example` ở gốc repo, thêm `.env` vào `.gitignore`, `scripts/_env.py` (đọc
    `.env` gốc repo + biến môi trường, chọn `local | staging | production`, mặc định staging, che secret khi in),
    `scripts/_common.py` (`die`, `emit`, thư mục job `downloads/product-clone/<job>/`, `state.json`), `tests/conftest.py`.
  - Tiêu chí:
    - Không có `--env` ⇒ staging; thiếu biến ⇒ báo đúng tên biến, exit 1.
    - Không output nào chứa mật khẩu (test quét stdout / stderr / state.json).
    - `git check-ignore .env` trả về `.env`.
  - Kiểm: `pytest tests/test_env.py`; `git check-ignore -v .env`.
  - Phụ thuộc: không. File: `.env.example`, `.gitignore`, `SK/scripts/_env.py`, `SK/scripts/_common.py`,
    `SK/tests/test_env.py`. Cỡ: M.

- [x] **T3: Adapter Selless + chuẩn hoá**
  - Mô tả: `adapters/selless.py` đọc `__NEXT_DATA__` → dạng chung (`normalize.py`): title, description HTML (top /
    short / middle / bottom), options (bỏ giá trị không có trong `properties`), variants (giá, compare-at, ảnh của giá
    trị màu, mọi tổ hợp hiển thị), gallery, màu của trang, ưu đãi (chỉ để ghi lại). Fixture: `__NEXT_DATA__` daisybras
    rút gọn (giữ đủ variants + properties, bỏ phần thanh toán / review).
  - Tiêu chí:
    - Fixture → Color 10 / Band Size 15 / Cup Size 7, 1050 variant, không có "(wrong printing)", mọi giá 16.99 / 89.99.
    - Mỗi variant có đúng ảnh của màu nó (10 ảnh khác nhau); gallery 22 mục đúng thứ tự.
    - Description có 5 `h3`, 3 video, 4 ảnh.
  - Kiểm: `pytest tests/test_selless.py`.
  - Phụ thuộc: T2. File: `SK/scripts/adapters/selless.py`, `SK/scripts/normalize.py`, `SK/tests/test_selless.py`,
    `SK/tests/fixtures/daisybras-next.json`. Cỡ: M.

- [x] **T4: `fetch_product.py`**
  - Mô tả: tải đúng trang của link (Playwright, một trang), nhận diện nguồn (Selless / Shopify / generic), chạy adapter,
    tải mọi media (gallery, ảnh variant, ảnh + video trong description) vào `media/NNN-<nhóm>.<ext>`, bỏ trùng, ghi
    `source/product.json` + `media.json` (URL gốc → file), in tóm tắt ≤ 20 dòng. Bot check ⇒ exit 2 (`--headed` để
    người dùng tự qua).
  - Tiêu chí:
    - daisybras.com → tóm tắt đúng số option / variant / media; `media/` có 22 + 4 ảnh và 3 video, không file 0 byte.
    - Chạy lại khi job đã có ⇒ không tải lại (trừ `--refresh`).
  - Kiểm: chạy thật trên daisybras.com; `pytest tests/test_fetch.py` (dispatch + đặt tên file, không mạng).
  - Phụ thuộc: T3. File: `SK/scripts/fetch_product.py`, `SK/tests/test_fetch.py`. Cỡ: M.

- [x] **T5: Adapter Shopify + generic**
  - Mô tả: Shopify qua `/products/<handle>.js`; generic qua JSON-LD Product + DOM, trường đoán được đánh dấu `guessed`.
  - Tiêu chí:
    - Fixture Shopify (một sản phẩm thật, 2 option) → đúng option, variant, giá, compare-at, ảnh variant, media.
    - Fixture generic → title, giá, ảnh; trường đoán nằm trong `guessed`; `fetch_product.py` in cảnh báo "hỏi người
      dùng trước khi tạo".
  - Kiểm: `pytest tests/test_shopify.py tests/test_generic.py`.
  - Phụ thuộc: T4. File: `SK/scripts/adapters/shopify.py`, `SK/scripts/adapters/generic.py`, 2 test, 2 fixture. Cỡ: M.

### Checkpoint A
- [x] `pytest` xanh; `fetch_product.py https://daisybras.com/` đạt tiêu chí T4.

## Giai đoạn 2: Tạo sản phẩm trên admin

- [x] **T6: Session + đăng nhập + guard**
  - Mô tả: `_session.py` (Playwright persistent context theo môi trường, `api()`, `upload()`), `guard.py` (danh sách cho
    phép theo job như quyết định 2 của plan), `admin.py login` (điền email / mật khẩu từ `.env`; không được thì mở cửa
    sổ cho người dùng, exit 4) và `admin.py stores` (danh sách domain của môi trường).
  - Tiêu chí:
    - Guard: cho phép đúng các endpoint của luồng với id của job; chặn `DELETE`, discount, Publish to system, id lạ,
      host khác môi trường (unit test với request giả).
    - `admin.py login --env local` vào được admin local; `stores` in ra `story-test.local`.
  - Kiểm: `pytest tests/test_guard.py`; chạy thật với local.
  - Phụ thuộc: T1, T2. File: `SK/scripts/_session.py`, `SK/scripts/guard.py`, `SK/scripts/admin.py`,
    `SK/tests/test_guard.py`. Cỡ: M.

- [x] **T7: `describe.py`**
  - Mô tả: làm sạch description (bỏ `script`, `iframe`, `on*`, `style` toàn cục; giữ heading, đoạn, `strong`, `span`
    với `color` / `text-align`, `img`, `video`), thay mọi `src` / `poster` bằng URL shopdy theo `media.json`, và cắt
    thành khối (heading + đoạn + media) cho bước section.
  - Tiêu chí:
    - Description daisybras → 5 heading, 15 đoạn, 3 video, 4 ảnh, đúng thứ tự, style inline còn nguyên.
    - Sau khi thay: 0 URL của host đối thủ; URL nào chưa có bản shopdy ⇒ lỗi rõ ràng (không lọt ra ngoài).
    - Cắt ra 5 khối, mỗi khối một heading.
  - Kiểm: `pytest tests/test_describe.py`.
  - Phụ thuộc: T3. File: `SK/scripts/describe.py`, `SK/tests/test_describe.py`. Cỡ: S.

- [x] **T8: `admin.py create`**
  - Mô tả: kiểm trùng (handle / title đã có ⇒ exit 3), upload mọi media của job (ảnh, video) và lưu URL shopdy vào
    `media.json`, dựng payload (`variant_rows`: giá y đối thủ, `isActive: true`, `imageUrl` = ảnh màu), description đã
    thay link, `POST /api/products` draft (hoặc theo lô nếu T1 thấy giới hạn), đọc lại và so.
  - Tiêu chí:
    - Unit: payload từ fixture daisybras = 3 option, 1050 hàng, mọi hàng có `imageUrl` shopdy, 0 URL đối thủ.
    - Local: sản phẩm draft có 1050 variant, 22 ảnh, description đủ; chạy lại ⇒ "already done", không tạo thêm.
  - Kiểm: `pytest tests/test_payload.py`; chạy thật trên local.
  - Phụ thuộc: T4, T6, T7. File: `SK/scripts/admin.py`, `SK/scripts/payload.py`, `SK/tests/test_payload.py`. Cỡ: M.

- [x] **T9: `admin.py publish | add-to-store`**
  - Mô tả: `publish` = status `active`; `add-to-store --store <domain>` = `bulk-add-to-store`, tìm bản của store +
    `listingId`, lưu vào `state.json`, mở trang sản phẩm đó trong trình duyệt.
  - Tiêu chí:
    - Local: sản phẩm active; bản của `story-test.local` có `parentId` = master; `state.json` có `listingId`.
    - Domain không có trong môi trường ⇒ exit 1 kèm danh sách store; chạy lại ⇒ không thêm lần hai.
  - Kiểm: chạy thật trên local; `GET /api/products/<copyId>` khớp.
  - Phụ thuộc: T8. File: `SK/scripts/admin.py`. Cỡ: S.

### Checkpoint B
- [x] `pytest` xanh; trên local đạt tiêu chí T8 + T9; quét dữ liệu sản phẩm: 0 URL đối thủ.

## Giai đoạn 3: Trang sản phẩm

- [x] **T10: `styles.py`: xếp loại + chọn kiểu theo store**
  - Mô tả: bảng block gói theo họ theme (`kaching`, `variant_cards`, …) trong `references/selling-styles.md` + bản máy
    đọc; hàm xếp loại một template / document (bundle | badge | unknown); hàm chọn kiểu cho store (toàn một kiểu ⇒ kiểu
    đó; lẫn ⇒ số đông; hoà ⇒ cập nhật gần nhất; trống ⇒ bundle) trả về kiểu + sản phẩm mẫu + template.
  - Tiêu chí:
    - Mọi `themes/*/templates/product*.json` của Lunara + peakflex xếp đúng (bảng kỳ vọng trong test); maggies-tanks,
      resilia, tredvik, club-ritual ⇒ unknown (không đoán bừa).
    - Đủ 5 trường hợp chọn kiểu có test.
  - Kiểm: `pytest tests/test_styles.py`.
  - Phụ thuộc: T2. File: `SK/scripts/styles.py`, `SK/references/selling-styles.md`, `SK/tests/test_styles.py`. Cỡ: S.

- [x] **T11: `survey.py`**
  - Mô tả: đọc theme đang chạy của store, các template sản phẩm của nó, document listing của các sản phẩm đang có trên
    store → `styles.py` chọn kiểu; gộp với dữ liệu đối thủ (ưu đãi, màu, font, khối description) → `survey.md` ≤ 60
    dòng + `survey.json` (kiểu, sản phẩm mẫu, template, section nội dung có trong template, khối description).
  - Tiêu chí:
    - Local `story-test.local` → đúng kiểu và sản phẩm mẫu; store trống (store e2e không có sản phẩm) ⇒ bundle.
    - Theme unknown ⇒ `survey.md` ghi câu hỏi cho người dùng, exit 0.
    - `survey.md` ≤ 60 dòng.
  - Kiểm: chạy thật trên local; `pytest tests/test_survey.py` (dựng `survey.md` từ dữ liệu giả).
  - Phụ thuộc: T9, T10, T7. File: `SK/scripts/survey.py`, `SK/tests/test_survey.py`. Cỡ: M.

- [x] **T12: `sections.py`: `sections.json` → document**
  - Mô tả: schema `sections.json` (section nào bật, heading, khối nào vào đâu, media nào); điền document Lunara:
    `sc-features` (thẻ: ảnh, heading, body), `sc-details` (heading, ảnh lớn, item: ảnh, title, text), `sc-reels`
    (heading, clip: video, poster, caption); block gói copy setting từ document sản phẩm mẫu; section không dùng thì tắt
    (`disabled`), không xoá; chữ của section lấy nguyên văn từ khối (heading thì theo file).
  - Tiêu chí:
    - Fixture document Lunara + `sections.json` mẫu cho daisybras → section bật có đủ heading / chữ / media, 3 video ở
      `sc-reels`, block gói giống mẫu, section thừa bị tắt.
    - `sections.json` sai schema (khối không tồn tại, media không có bản shopdy) ⇒ lỗi rõ ràng.
  - Kiểm: `pytest tests/test_sections.py`.
  - Phụ thuộc: T7, T10. File: `SK/scripts/sections.py`, `SK/tests/test_sections.py`,
    `SK/tests/fixtures/lunara-listing-doc.json`. Cỡ: M.

- [x] **T13: `admin.py page | publish-page`**
  - Mô tả: áp template của kiểu đã chọn cho listing (theo cách T1 chốt), lưu draft document đã điền (T12), publish.
  - Tiêu chí:
    - Local: document listing đã publish có template đúng kiểu, section theo `sections.json`; 0 URL đối thủ trong
      document.
    - Chạy lại `page` ghi đè draft của chính listing đó, không đụng listing khác (guard).
  - Kiểm: chạy thật trên local; đọc lại document qua API.
  - Phụ thuộc: T11, T12. File: `SK/scripts/admin.py`. Cỡ: S.

- [x] **T14: `verify.py`**
  - Mô tả: mở `https://<store>/<handle>` (local: `?domain=`) ở 360 và 1440 px: mã 200, title, giá, có bảng gói hoặc
    option pill, description đủ heading + media, section bật có chữ + media, quét HTML tìm host đối thủ, lỗi console,
    cuộn ngang; thử lại tới 60 s; 2 ảnh chụp; in tóm tắt.
  - Tiêu chí:
    - Local sau T13: mọi kiểm tra đạt; trang có một link `selless.us` chèn thử ⇒ báo lỗi đúng chỗ.
  - Kiểm: chạy thật trên local; `pytest tests/test_verify.py` (phần quét HTML, không mạng).
  - Phụ thuộc: T13. File: `SK/scripts/verify.py`, `SK/tests/test_verify.py`. Cỡ: M.

### Checkpoint C
- [ ] Luồng đủ trên local rồi staging với daisybras: tiêu chí 2–9 của spec đạt. Báo kết quả, người dùng xem trang.

## Giai đoạn 4: Đóng gói skill

- [x] **T15: `SKILL.md` + tài liệu**
  - Mô tả: `SKILL.md` ≤ 150 dòng (frontmatter `name` / `description` tiếng Việt + Anh để tự kích hoạt khi người dùng đưa
    link sản phẩm đối thủ, đầu vào, luồng 10 bước, lệnh, luật, khi nào hỏi); cập nhật `CLAUDE.md` (mục Layout:
    `.claude/` có thêm `product-clone`; mục Rules: "link sản phẩm đối thủ + store → `product-clone`").
  - Tiêu chí:
    - SKILL.md dẫn đúng lệnh có thật (`--help` của mỗi script khớp); không bảo Claude đọc script hay file lớn.
    - CLAUDE.md có cả 2 dòng.
  - Kiểm: đọc lại; chạy `--help` của mỗi lệnh.
  - Phụ thuộc: T14. File: `SK/SKILL.md`, `CLAUDE.md`. Cỡ: S.

- [ ] **T16: Nghiệm thu trên staging**
  - Mô tả: một phiên mới chạy `/product-clone https://daisybras.com/ <store test staging>` từ đầu đến cuối; đo bằng
    `node tools/transcript-cost.js --by-request --fresh`; sửa những gì lệch; cập nhật trạng thái spec.
  - Tiêu chí:
    - Tiêu chí 1–10 của spec đạt (≤ 25 lượt gọi tool, ≤ 3 ảnh).
    - Không request ghi nào tới production (log guard).
  - Kiểm: `report.md` của job + log guard + số liệu transcript-cost.
  - Phụ thuộc: T15. File: `docs/SPEC-product-clone.md` (trạng thái), sửa nhỏ ở file liên quan. Cỡ: S.

### Checkpoint cuối
- [ ] Mọi tiêu chí của spec đạt; `pytest` xanh; người dùng duyệt.

## Ghi chú khi làm (2026-11-28)

- T1 xong (spike trên local, sản phẩm và media thử đã xoá, store test về nguyên trạng): 1050 variant / 2,4 s; ảnh +
  mp4 qua `/products/media/upload`; template = `pageTemplateHandle` của master mẫu, áp bằng `apply {handle}` lên
  listing → draft → publish. Không có gì trái spec. Kết quả: `SK/references/admin-api.md`. Đăng nhập local làm bằng tay
  (`.env` chưa có tài khoản local), profile đã lưu.
- T2: `SKILL.md` để tới T15 (một skill viết dở sẽ tự kích hoạt trong phiên khác). `.env` đã tạo từ `.env.example`,
  các giá trị để trống cho người dùng tự điền; `.gitignore` có `.env`, `__pycache__/`, `.pytest_cache/`.
- T4: trang Selless đôi khi trả trang trung gian ở lần đầu: `fetch_product.py` thử tải lại 1 lần, lưu
  `source/page.html` và báo tiêu đề trang nếu vẫn không đọc được. daisybras: 29 file, 7,3 MB (10 ảnh variant nằm sẵn
  trong 22 ảnh gallery).
- T5: Shopify đọc cả `/products/<handle>.js` (giá theo cent, có video) lẫn `.json`; fixture `.json` là sản phẩm thật
  của lunara-comfort.com, fixture `.js` dựng theo cấu trúc của Shopify (store bị 429 khi lấy bản thật).
- T7: ảnh trong description của Selless dùng lazyload (`src` = bản 96 px `/c/96x96/`, ảnh thật ở `data-src`):
  `describe.py` lấy `data-src` / `srcset` lớn nhất. `poster` của video trỏ vào chính file mp4 → bỏ; video loop + muted
  không có controls → thêm `autoplay` (giống trang gốc).
- T10: họ base-theme dùng `variant_cards` với `source: "quantity"` = gói; nhờ đó maggies-tanks, resilia, tredvik,
  club-ritual xếp loại được (plan ghi "unknown"). Section product đổi tên (`tv-product`) được nhận; trang không có
  option (chỉ nút mua) = badge; block tên giống gói mà chưa có trong bảng = unknown (hỏi người dùng).
- T6: đăng nhập local làm bằng tay (`.env` chưa có tài khoản local); `admin.py login` điền form khi `.env` có tài
  khoản. Lỗi của Playwright in cả token + cookie ra output (đã lộ 1 lần token local trong phiên 2026-11-28):
  `_session.scrub` cắt "Call log" và che token ở mọi lỗi; `admin.py` không còn in traceback. Tự thử lại (≈ 35 s) khi API
  tạm mất (API local khởi động lại mỗi khi có người sửa shopdy-promax); `POST /products` không bao giờ tự thử lại.
- T8: daisybras trên local: 29 file upload, 1050/1050 variant có ảnh, 22/22 media, 0 URL đối thủ; handle
  `daisy-bra-comfortable-convenient-front-button-bra`. Kiểm trùng = cùng title (`?q=`) hoặc handle đã có → exit 3.
- T9: thay cho "mở trang trong trình duyệt" (các lệnh chạy ẩn), lệnh in link admin của bản trên store.
  Storefront local `/daisy-bra-…?domain=story-test.local` = 200, 0 link selless / daisybras.
- T11/T12: theme local (`Lunara Black Story`) không có `sc-*`: bộ điền section đọc `sectionSchemas` của theme thật
  (`GET /theme-editor/themes/<id>`) và xếp vai trò: cards / videos / text / media-text; chạy được với `features`,
  `rich-text`, `image-with-text` (local) và `sc-features` / `sc-details` / `sc-reels` (chirpmall). Thêm `productBlocks`:
  template `story` có chữ của sản phẩm khác ngay trong section product (founder quote "tank", Details "tank top fabric",
  bảng size áo tank) → survey.md liệt kê, sections.json tắt hoặc thay bằng `bN.text`. Template không có block
  description → survey.md cảnh báo media không nằm trong section nào sẽ không lên trang.
- T13/T14: local `story-test.local` (kiểu badge, template `story` theo Story Comfort Tank): 4 section điền, 4 section
  chữ mẫu tắt, 3 block của template xử lý; verify 360 / 1440 = 0 vấn đề. Storefront in ảnh dạng `/uploads/…` (không
  host): verify so theo path. Dấu hiệu kiểu bán = phần tử thật (`.kaching-bundles__bar`, `[data-cards-block]`,
  `.product-form__input--pills`, `.b-options .b-pill`).
- Checkpoint C: phần local đạt; phần staging chờ `SHOPDY_STAGING_URL` + tài khoản trong `.env` (cùng T16).
- Sản phẩm thử "Daisy Bra…" vẫn ở local (`story-test.local`) để người dùng xem; xoá khi được bảo.
