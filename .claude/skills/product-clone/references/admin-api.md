# Shopdy admin API used by product-clone

Measured on the local stack (`localhost:5173` → API `:4000`) on 2026-11-28 with the Daisy Bra job (T1 spike).
Read from shopdy-promax, never changed. Staging / production may differ in uploads (see the end).

## Calling it

- Signed in = `localStorage['adlux:auth'].state.accessToken` (+ `.workspaceId`). Every call: same-origin `fetch('/api…')`
  with `Authorization: Bearer <token>` and `x-workspace-id: <workspaceId>` (`Session.api`). Responses are
  `{success, data}`; `Session.api` returns `data`, raises `ApiError` on ≥ 400, exits 4 on 401.
- Login form: `data-testid` `login-email`, `login-password`, `login-submit`; success = token present and the URL is no
  longer `/login`.
- JSON body limit: 1 MB for most routes (theme-editor 10 MB). 1050 variants ≈ 160 KB: a product above ~6000 variants
  must be created in parts.
- The local API runs under a file watcher: a change in shopdy-promax restarts it and the Vite proxy answers 500 for a
  few seconds. Retry once before treating a 500 as real.

## Steps and endpoints

| Step | Request | Answer (trimmed) / notes |
|---|---|---|
| stores | `GET /api/stores?pageSize=200` | list of `{id, name, …}`; `name` is the domain (e.g. `story-test.local`); no theme / hostnames here |
| upload | `POST /api/products/media/upload` multipart `file` | `{url, filename, contentType}`. Images and mp4 both accepted (image 0.4 s, 7 s clip 1.5 s). Same bytes → same URL (server dedupes). `POST /api/media/upload` is the media-library twin: `{id, url, thumbUrl, …}` |
| upload config | `GET /api/media/upload-sessions/config` | local `{direct: false, partSize: 16 MB}`. `direct: true` = big files go to the bucket via `POST /api/products/media/upload-sessions {filename, size}` + parts + `POST /api/media/upload-sessions/:id/complete` |
| create | `POST /api/products` | body: `title, handle, status: "draft", description (HTML), options [{name, position, values}], variants [{option1..3, price, compareAtPrice, imageUrl, isActive}], media [{mediaType, url, position}]`. **1050 variants in one request: 2.4 s.** `imageUrl` → `imageId` (a media of the product); sku generated (`<CODE>-BEIGE30A`). Answer = the product with `id, code, handle, pageTemplateHandle (null)` |
| read | `GET /api/products/:id` | `variants[] {id, title, option1..3, price, compareAtPrice, imageId, isActive}`, `media[] {id, mediaType, url, position}`, `status`, `pageTemplateHandle`, `parentId` |
| publish | `PATCH /api/products/:id {status: "active"}` | the product, `status: "active"` |
| add to store | `POST /api/products/bulk-add-to-store {storeId, productIds}` (≤ 50 ids) | `{added: [masterId], skipped: [], failed: []}` |
| store listing | `GET /api/products/online-listings/:storeId/products?pageSize=100` | `{products: [{listingId, pageStatus, productId (the store's copy), parentProductId (master), productTitle, productHandle, productStatus, domainName, price, …}]}`. The copy carries the master's description, media and all variants |
| theme templates | `GET /api/theme-editor/page-templates` | `{themes: [{id, name, templates: [{kind: "product", handle, name, description, source, hasDraft}]}]}` (Lunara: `default`, `bundle`, `sizes`, `story`, …) |
| a theme template | `GET /api/theme-editor/themes/:themeId/templates/:handle` | that template's document (to classify it bundle / badge) |
| page of a listing | `GET /api/theme-editor/listings/:listingId/template` | `{theme {id, name, supported}, document {version, kind, sections, order}, hasDraft, published, status: "theme-default" \| "customized", masterProductId, storeId}` — `theme.id` = the store's theme |
| which template | the master product's `pageTemplateHandle` | e.g. `"story"`; `null` = the theme's `default` |
| apply a template | `POST /api/theme-editor/listings/:listingId/template/apply {handle}` | the listing's **draft** = that template's document (`hasDraft: true`, `published: false`); the products' `pageTemplateHandle` is not changed (only this store's page) |
| save draft | `PUT /api/theme-editor/listings/:listingId/template/draft {document}` | section settings and `disabled: true` are kept |
| publish page | `POST /api/theme-editor/listings/:listingId/template/publish {}` | puts the draft live, `status: "customized"`; the storefront shows it on the next request |
| delete (cleanup only) | `DELETE /api/products/:id` (the store copy first, then the master) · `DELETE /api/media/:id` | 404 afterwards; other products of the store untouched |

## Storefront

- Local: `http://localhost:4000/<handle>?domain=<store>`; live: `https://<domain>/<handle>` (no `/products/`).
- Sections render as `id="adlux-section-<key>"`; a section with `disabled: true` is not in the HTML.
- Lunara bundle = an element `class="kaching-bundles"` (with `kaching-bundles__bar` rows). The bare string
  `kaching-bundles` is in every Lunara page (CSS / JS): never test for the string alone. Badge = `product-form__input--pills`.

## Not measured yet (staging, T16)

- Whether staging / production use direct uploads (`direct: true`) and the size limit of `/products/media/upload`
  behind Cloudflare (large videos may need the upload-sessions path).
