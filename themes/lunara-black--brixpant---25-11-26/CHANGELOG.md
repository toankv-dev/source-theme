# Lunara Black (brixpant.com) — changelog

## 2026.11.20.9 — the top bar's height goes down as well as up (SHOPDY-144)
Script: `apply_topbar_height.py` (handed over with this theme; not in `_build` / `_work` yet). Run on
2026.11.20.8. Showing the current sizes needs the Shopdy build of SHOPDY-144; an older build ignores
`measure` and works as before.
### Fixed
- Top bar → Height on computer / phone: the bar is that tall, below its own height too. 2026.11.20.5
  printed the value as a min-height and before the bar's own `.lt-in{height:30px}`, which won: a smaller
  value changed nothing and a bigger one left the text in the bar's top 30px. The rules now come after
  the bar's CSS, set its height (Countdown timer: its top and bottom padding go to 0) and keep the text
  centred; text taller than the bar is cut. Minimum 10 px (was 20). A store with no height looks the same.
### Added
- `"measure"` on the four Top bar size settings (height and text size, computer and phone): Shopdy's
  template editor reads the bar's height or text size off the page and shows it, greyed, while the
  setting is empty, so a size is changed from where it is. Nothing is saved until it changes.

## 2026.11.20.8 — header and top bar per page, the Buy now % worked out, settings on every block (SHOPDY-140)
Script: `apply_page_frame_blocks.py` (handed over with this theme; not in `_build` / `_work` yet: the Tredvik
files it edits — `sections/tv-product.*`, the Tredvik template — need the same change in `_work/build-tvb.js`
before that build runs again). Run on 2026.11.20.7. Per-page values and hidden blocks need the Shopdy build of
SHOPDY-140; an older build ignores the new keys and renders as before.
### Added
- Header: **Logo position** (Center = as before, Left: logo left, menu beside it, search and cart right; phones
  keep the logo on the left after the menu button) and **Show menu** (off: no menu bar on computers, no menu
  button on phones).
- `"per_page": true` on every Top bar and Header setting and on the three sticky Buy now settings: one product
  page can set its own (theme < store < page, the platform lays them over `settings`).
- Sticky Buy now: `{{%}}` in the label = the discount in %, whole number — of the chosen Kaching pack against its
  crossed-out price (as `{save_compare_pct}`; `theme.js` writes it on each pack as `data-lu-compare-pct`), else of
  the chosen variant against its compare-at price, else `product.off_pct`. New **Sticky Buy now label when there
  is no discount** (default BUY NOW). Default label `BUY NOW - SAVE {{%}}%` (was a typed 70%); a store's own
  label stays as it is, and a label without the token shows as typed. Template editor: the bar is on screen from
  the start (computers: when "on computer too" is on) and a click opens Cart & checkout.
  Shopdy's Update theme keeps the theme's saved settings over `settings_data.json`: a theme saved with the old
  `BUY NOW  SAVE 70%` keeps that text until Themes → Customize → Cart & checkout sets `BUY NOW - SAVE {{%}}%`.
- Settings on every block. Product: Star rating (label), Title (alignment, colour, size on computer / phone),
  Variant picker (style), Size finder (all its settings), Buy buttons (label), Trust line (3 items, up to 3
  blocks), Payment icons (alignment, up to 2 blocks), Description (line above). Tredvik – Product: Title (as
  above), Price (crossed-out price, Save badge), Variant picker (chosen value), Featured review (photo, Verified
  buyer), Product description (heading), Divider (colour, thickness), and a new **Size finder** block.
  A block reads its own value first and the Product section's after it: saved pages look the same.
- Tredvik template: Size finder just before the pack cards; "Select this size" fills the Size picker and every
  item of the chosen pack (each keeps its other picks).
### Fixed
- Template editor only: a size finder that hides itself (no size it can read, type Off, no options, off in the
  section) shows a faded "Find my size" box with the reason, so its block can be picked. Shoppers' pages do not
  change.

## 2026.11.20.7 — banner notes match the banner
Script: `apply_banner_notes.py` (handed over with this theme; not in `_build` / `_work` yet). Run on 2026.11.20.6.
### Fixed
- Notes only, nothing the page prints changes. Since 2026.11.18.5 the home banner fills the first screen and its
  picture covers that box, but Home page → Banner image still said "Recommended 2000 x 750 px. The banner is as
  tall as the picture, so no part of it is cut." It now says the picture is cropped to the screen's shape (a
  2000 x 750 picture loses about 1/8 of its width on each side of a 1440 x 900 screen) and to keep faces and text
  in the middle. The Home hero section's Image / Image on phones say the same; README follows.

## 2026.11.20.6 — notes point at the store's Customize theme; live footer as before
Script: `apply_store_theme_texts.py` (handed over with this theme; not in `_build` / `_work` yet). Run on 2026.11.20.5.
### Changed
- Every note that sent a store to Store settings → Store colors or Store settings → Home → Edit home now names
  the store's Customize theme (Store settings → Theme → Customize theme), where Shopdy edits both (SHOPDY-136).
### Fixed
- Footer: the Email / Phone / Address labels and the copyright text sit in their own `<span>` only inside the
  template editor, where they are typed in place. The live footer prints them as 2026.11.20.4 did: 2026.11.20.5
  moved the Email line by a fraction of a pixel.

## 2026.11.20.5 — the frame is editable per store (top bar size, header, footer)
Script: `apply_store_frame_settings.py` (handed over with this theme; not in `_build` / `_work` yet). Run on 2026.11.20.4.
Needs the Shopdy build with the store theme editor (SHOPDY-136 §7) to set them per store; Themes → Customize sets them for every store as usual.
### Added
- Top bar: height on computer / phone, text size on computer / phone (px, empty = as before), width (full screen / page width). The countdown title and subtitle are typed in place.
- Group **Header**: the menu's fixed labels (Home, Collections, Contact, About us, Track Your Order) and the phone menu title.
- Group **Footer**: help heading / button / labels, the Info heading, policy and care link labels, the newsletter heading / text / placeholder / button, the copyright text.
- In the template editor only, the top bar, header, footer and cart drawer name their settings group (`data-adlux-settings-group`): a click on them opens it.
Every new setting defaults to what the theme printed before: nothing changes for a store that sets none.

## 2026.11.20.4 — the home page as sections (each store edits its own home)
Script: `apply_home_sections.py` (handed over with this theme; not in `_build` / `_work` yet). Run on 2026.11.20.3.
Needs the Shopdy build with Store settings → Home (SHOPDY-136); older builds keep rendering `templates/index.hbs`, which stays.
### Added
- `templates/index.json` + `layout/home.hbs` (`theme.json` → `"layouts": { "index": "layout/home.hbs" }`): the home page is four sections — **Home hero**, **Wave strip**, **Product grid**, **Home reviews** (`enabled_on: index`, one each). In Shopdy a store edits its own copy (Store settings → Home → Edit home): swap the banner images, change the texts, reorder, hide, add any section offered on a home page.
- Every blank section setting falls back to Themes → Customize → Home page, and **Show: As in Customize** keeps that group's switches; the default `index.json` sets nothing, so a store that never edits its home looks as before. Wave strip items are blocks; without blocks the strip shows the Customize texts.
- Home reviews: a subheading of its own (`sections/reviews.hbs` home mode reads the section first).
### Changed
- Product-only sections are fenced to product pages (`enabled_on: product`): Product, Tredvik – Product, You may also like, Reviews.
- `theme.js`: when the template editor swaps a section in, the home product grid fills again.

## 2026.11.20.3 — SAVE badge follows the store colour, no dark shading on a coloured footer
Script: `apply_store_colors_badge_footer.py` (handed over with this theme; not in `_build` / `_work` yet). Run on 2026.11.20.2.
### Fixed
- Kaching bundle packs: the "SAVE x%" badge fell back to a hard-coded `#124F9F` whenever the block sets no Accent of
  its own, so it stayed blue whatever colour the store picked. New setting Discounts → "SAVE badge on bundle packs"
  (`lu_save_badge_bg`, `#124F9F` as before) with `"store_color": "primary"`; the badge text takes the text-on-primary
  colour. A block Accent still wins over both.
- Footer: "Premium black finish" laid `rgba(0,0,0,.42)` over any footer colour, so a coloured footer (a store's own
  colour) went muddy towards the bottom. It now applies only to a black or near-black footer: `snippets/lu-colors.hbs`
  puts `lu-no-finish` on `<html>` otherwise. A black footer looks as before.
- 2026.11.20.2 labelled the theme `accent` "Accent: bundle offer" in Colors, but the Kaching block reads only its own
  block Accent; the theme `accent` is read only by `templates/checkout.hbs`, which the platform never renders. It moves
  to "Checkout template (legacy)" as "Success colour", so Store colors stops offering a colour that changes nothing.

## 2026.11.20.2 — store colours (Store settings → Store colors)
Scripts, in this order: `apply_store_colors.py`, `apply_store_colors_chrome.py`, `apply_store_colors_tredvik.py`,
`apply_store_colors_tvb_overrides.py` (handed over with this theme; not in `_build` / `_work` yet). Run on 2026.11.20.1.
Needs the Shopdy build that has Store colors: older builds ignore the `store_color` keys and render as before.
### Added
- Each store can now give the **Colors** group its own values in Store settings → Store colors; the store's pages
  then use them instead of Themes → Customize. Stores that set nothing keep the theme's colours (only the two
  controls under "Changed" move from a hard-coded black to the theme's Primary colour, #1f1f1f here).
- `"store_color"` on the settings that must follow a store's colour although the theme saved a value of its own:
  top bar (`topbar_bg`, `topbar_color`), home page strip and wave (`hf_*`), cart drawer buttons, switch and badge
  (`cart_checkout_*`, `cart_body_upsell_btn_*`, `cart_body_upsell_badge_color`, `cart_upsell_accent`) and the
  Tredvik template (`tv_primary`, `tv_primary_text`, `tv_accent`, `tv_badge`). Customize says "Follows the store"
  under each. The Tredvik template still ignores Lunara's own Customize colours; only a store's colours reach it.
- `--lu-primary-text`: the text-on-primary colour as a hex variable.
### Fixed
- The platform's own pages (contact, order list, tracking result, order support…) render only the theme's header and
  footer, never `<head>`, so the colour script in `snippets/gs-head.hbs` never ran there: their footer and buttons were
  always the CSS default black, whatever Primary said. The script is now `snippets/lu-colors.hbs`, printed by
  `gs-head` as before and also by `sections/header.hbs` (on a full page it sets the same values twice).
- "Tredvik – Brixpant bundle" template: the pack block's "Chosen card, radio and badge colour" (`pack_color`) was
  `#000000`, which pinned the chosen card, the radio dot and the BEST SELLER badge black on every store. It is now
  empty, i.e. the button colour, which follows the store (black stays black on a store without its own colour).
  A page that already has its own published copy of this template keeps `#000000` until that field is cleared in
  the template editor.
- `assets/css/tv-bundle.css`: the two badge texts (`.b-badge`, the radio pack badge) use the text-on-primary colour
  instead of a hard-coded white, so they stay readable on a light store colour.
- `assets/css/tv-bundle.css`, the brixpant.com overrides at its end (from `_work/tvb-overrides.css`): the chosen pack
  card's border, its radio dot and badge, the reviews "load more" button and the contact button hover were a
  hard-coded `#000`; they now read the pack / button colour (still `#000000` on a store without its own colour).
### Changed
- Colors group: `sale` and `page_bg` moved to a new group "Checkout template (legacy)". Only
  `templates/checkout.hbs` reads them and the platform checkout never renders it, so in the store palette they
  would change nothing. `accent` is relabelled "Accent: bundle offer (selected pack, savings badge)", what it
  actually colours (`snippets/lu-kaching.hbs`).
- `assets/css/custom.css`: controls drawn in the primary colour with hard-coded black/white now read the variables,
  so a store colour reaches them: Buy now bar button (`#000` → `--lu-primary`), selected size/colour pill on the
  Lunara product page (`#292929` → `--lu-primary`), and the white text of `.ct-btn`, the quick-add button and those
  two (→ `--lu-primary-text`).
### To port to the builds
- `_work/build-tvb.js` writes the `tv_*` block, the Tredvik template JSON and `tv-bundle.css`: it must emit the four
  `store_color` keys above, an empty `pack_color`, the two badge colours and the `_work/tvb-overrides.css` edits, or
  the next Tredvik build undoes them and the Tredvik template stops following the store's colour.
- `_build` (Lunara): `snippets/lu-colors.hbs`, its two includes, the `store_color` keys of the Lunara settings and
  the `custom.css` edits.

## 2026.11.20.1 — starter product page "brixpant", blocks Benefits list and Callout box
Script: `apply_brixpant_starter.py` (handed over with this theme; not in `_build` yet). Run on the theme downloaded from production, 2026.11.19.1.
### Added
- `templates/product.brixpant.json` ("Brixpant starter (compression tank)"): the page of brixpant.com/compression-tank as a template. Shopdy starts every new product on a store that runs this theme from the template with the handle `brixpant`, so this is now the default page of a new product. The product's and the store's names are written `{product.title}` / `{store-name}` and filled in per page.
- Product section block **Benefits list** (`benefits`, `snippets/lu-benefits.hbs`): up to 6 lines of icon + text in 1 or 2 columns, icon size and text colour. Replaces the custom HTML "Crushes Dad Bod / Accelerates Weight Loss / Flattens Man Boobs / Erases Love Handles" (same sizes: icon 30 px, text 16 px; phones 25 px / 13 px).
- Product section block **Callout box** (`callout`, `snippets/lu-callout.hbs`): round picture + heading + text in a tinted box, four colours. Replaces the custom HTML "Medical-Grade Ionic Compression®" (same sizes and colours).
### Changed
- `sections/product.hbs` prints the two blocks, `sections/product.schema.json` declares them.
### Not changed
- Pages that exist keep the page they have: `templates/product.json` and the other templates are as they were, and the custom HTML on the live compression-tank page stays until that page is edited. In the starter, the two divider lines, the guarantee box, the wide picture and the feature grid are still custom HTML.

## 2026.11.19.1 — banner picture reaches the wave, one star style everywhere
Script: step 9 of `_build/brixpant-ui/patch_brixpant_ui.mjs`.
### Fixed
- Home banner: the old Ritual rule `#ms-home .slideshow__media>picture>img{height:auto;object-fit:contain}` kept the picture at its own ratio, so it ended above the fitted banner box (1920×940: 44 px short) and a white band showed above the wave. `templates/index.hbs` now makes it cover the whole box (`/* lu-hb-cover */`); picture bottom = wave strip top at every width.
### Changed
- Rating under the product title: the reviews-card star (same mask, #FFB400, empty #E6E6E6, 2 px gap, 18 px; 16 px on phones), partial fill by rating kept.
- Product card stars (same star already): 13 → 16 px, phones 11.5 → 14 px.

## 2026.11.18.5 — home banner fills the first screen on every computer
Script: `_build/brixpant-ui/patch_hero_fit.mjs` (also applied to Lunara HushFlex).
### Changed
- `templates/index.hbs`: ≥ 990 px the banner is screen − header − wave strip (min 360 px), no more 750 px / 56vw caps that left a gap on tall screens (1920×1080: 154 px, 1280×1024: 132 px, 2560×1300: 374 px → 0). The script re-measures after fonts, logo and top bar settle (ResizeObserver) and counts 0 px when the strip is off (was 38 px gap). Tablets 750–989 px unchanged.
- Setting `home_banner_height` (750) replaced by `lu_hb_max_h` (empty = fill the screen).

## 2026.11.18.4 — lower desktop footer
Script: step 8 of `_build/brixpant-ui/patch_brixpant_ui.mjs`.
### Changed
- `sections/footer.hbs`: footer main area ≥ 1200 px min-height 600 → 450 px, padding 80 → 70 px (whole footer 792 → 642 px); 990–1199 px 520 → 420 px, padding 60 → 56 px. Phones unchanged.

## 2026.11.18.3 — yellow stars under the product title
Script: step 7 of `_build/brixpant-ui/patch_brixpant_ui.mjs`.
### Changed
- `sections/product.hbs` (rating block, Lunara templates): the Trustpilot-style green boxes are now plain yellow stars (#FFB400, empty part grey), same partial-fill rule. Product cards and the reviews block were already #FFB400; Tredvik's stars were already yellow (`tv_star` #f3cc4b, reviews #ffcc00). Verified tick stays green.

## 2026.11.18.2 — reviews block as Lunara Black (owear) 2026.11.16.4
Script: step 6 of `_build/brixpant-ui/patch_brixpant_ui.mjs`.
### Changed
- `sections/reviews.hbs` / `reviews.schema.json`: owear's files (title "What Our Customers Say", stars + "N Reviews" summary, Star size setting 18 px). Home and product page: screenshots match owear (0–0.26 % pixels).
- Star colour: default yellow #FFB400 (was green #03AA6D); setting id `star_color` → `lu_rv_star_color` so an old saved green value cannot win. The Verified tick stays green.
- `custom.css`: owear's `.lu-reviews-section{padding-top:1.2rem}`.

## 2026.11.18.1 — home wave strip, compact bundle selects, red cart bubble, no sticky Buy now
Script: `_build/brixpant-ui/patch_brixpant_ui.mjs` (backup of 2026.11.16.5 next to it).
### Added
- `snippets/hf-wave-marquee.hbs` (from Lunara HushFlex): wave over the banner bottom + scrolling text strip. Theme settings → Home page → "Wave strip" (`hf_*`, empty colours = Primary).
- Home banner fills the first screen down to the strip (max `home_banner_height` 750 px, phone `home_banner_height_mobile` 340 px).
- Theme settings → Colors: `lu_cart_bubble_bg` (#E02424) / `lu_cart_bubble_text` for the header cart count.
- Theme settings → Cart & checkout: `lu_sticky_buy_desktop` (off) — the sticky Buy now bar is hidden on computers (≥ 750 px); phones keep it as before (product + Tredvik templates).
### Changed
- Banner text box: setting `show_home_banner_text` replaced by `lu_hb_show_text` (default off).
- `custom.css`: Kaching variant selects use HushFlex's compact rules (auto width) instead of the 44 px full-width ones.
- `snippets/lu-backend-forms.hbs` (printed by `sections/header.hbs`): the platform /pages/contact and OTP verification forms use the theme font, 6 px dark-border fields, 8 px Primary button and a 7 px light card on white, like Track Your Order. Scoped to `.ct-card` / `.vf-card`.

## 2026.11.16.5 — new section "Before / after slider"
### Added
- `sections/before-after.hbs` + `.schema.json` (Add section → Content → "Before / after slider"), as the "Your body
  changes instantly" block of tryeverheld.com: the after picture underneath, the before picture on top cut at the
  line, a 2 px line with a 40 px round handle (44 px wide to touch). Mouse: drag or click; touch: swipe sideways or tap,
  an up / down swipe still scrolls the page; keyboard: arrow keys / Home / End on the handle (`role="slider"`).
  Settings: before / after pictures (image_picker + `default_*` theme file), optional BEFORE / AFTER labels, start
  position 5–95 %, frame square / 4:5 / 4:3 / the after picture's own shape, line colour, pictures left / right
  (phones: above the text), heading + rich text (default = the brixpant "Reclaim Your Confidence And Power" text),
  space above / below. No heading and no text → the pictures alone, 600 px, centred. An empty picture keeps its frame
  (hint in the editor only). Own `<style>` and `<script>` in the section; the script wires every box once
  (`data-ok`), so two sliders on a page and the editor's section swap (it re-runs section scripts) both work.
  Replaces the merchant's Custom HTML video + code on /compression-tank.
### Checked
- Preview, 3 instances (theme files + labels / picked files, right side, own shape, start 30 %, yellow line / empty):
  1440 / 1024 / 390 / 360 — layout, drag (stops at 0 / 100 %), click, keys, swipe, tap, vertical swipe scrolls 235 px
  with the line untouched, the editor's swap re-wires the new section, no sideways scroll, no script errors.
  `mobile-audit.js`: same 3 errors / 19 warnings with and without the section (menu drawer, top bar — older), none on it.
- Live brixpant.com/compression-tank with the rendered section in place of the Custom HTML (test browser only):
  1440 = 539 px square + text right, 390 = 348 px + text below; drag and swipe move the line; Poppins; no errors.

## 2026.11.16.4 — banner Shop Now: hover widens the button again
### Fixed
- `assets/css/custom.css`: the banner box's button no longer sets its own padding (2026.11.16.3 did, at id level),
  so base.css's arrow hover works again — the button grows 30 px on the right (padding-right 3rem → 6rem) and the
  arrow slides into that room. Was: the button kept its width and the arrow covered "Shop Now".
### Checked
- Live brixpant.com, new custom.css swapped in the test browser only, hover at 1920 / 1440 / 1200 / 1100: button
  +30 px, arrow inside the button, 14–17 px clear of the label.

## 2026.11.16.3 — banner heading box: placed on the picture, scales with it
### Changed
- `templates/index.hbs` + `assets/css/custom.css`: from 1200 px wide the heading box is centred at "Heading box: from
  the left" / "from the top" % of the picture (new range settings `home_banner_box_x` / `home_banner_box_y`, default
  45 / 65 = right under the banner's "ENGINEERED FOR PERFORMANCE", between the man and the shirts) instead of the
  bottom centre, and is sized in vw so it keeps that place at every width (1920 px = 533 x 177 as before; heading /
  button text never under 20 / 13 px; base.css's 45rem minimum width dropped for it). Under 1200 px / "Under the
  picture": unchanged.
### Checked
- Live brixpant.com (new 2000x750 banner), new custom.css swapped in the test browser only, 1920 / 1600 / 1440 /
  1366 / 1280 / 1200: box 31–59 % across and 52–78 % down the picture at every width — below the headline (ends at
  48.6 %), clear of the man (28.8 %) and the shirts (63.5 %), heading on one line, no sideways scroll; 1100 / 390:
  under the picture as before.

## 2026.11.16.2 — Poppins, owearfit.com bar + cards, hushflex.com banner heading
### Changed
- **One font = Poppins** (was Archivo), the 400 / 700 faces (normal + italic) `base.css` already declares, headings
  700 — as owearfit.com. `assets/css/custom.css` (variables + the pin-everything rule), `templates/checkout.hbs` (same
  rule; it links base.css for the faces, preload = Poppins 400), "Tredvik – Brixpant bundle" (`snippets/tv-vars.hbs`,
  `.tvb` line of `assets/css/tv-bundle.css`; `_work/build-tvb.js` is not on this machine, so `ONE_FONT` there still
  says Archivo). The 4 `assets/fonts/archivo_*` files and their `@font-face` rules are gone (zip 2521 → 2382 KB).
- **Top bar** (`sections/header.hbs`, countdown style), owearfit.com's rules: Title and Subtitle on one line split by a
  thin "|", 24 px on desktop, clamp(12px, 3.6vw, 16px) on phones, 11 px / 10 px padding. Set Title = `BLACK FRIDAY 70%`,
  Subtitle = `ENDS IN` (the "|" is drawn by the theme).
- **Product cards** (`assets/css/custom.css`): Lunara Black's flat, left-aligned card rules are gone, so the cards are
  base.css's again, as owearfit.com: white, 12 px corners (6 px on phones), shadow, centred text, yellow stars
  (`#ffb400`, was green), 2-line title box, full-width Add to cart. Also the related products and the cart upsell
  cards.
- **Card Add to cart** (`assets/js/theme.js`, quick add): fills the fetched product page's `<template data-lu-json>`
  holders before reading them (inline scripts never run in DOMParser), as owearfit.com's build. Was: every product
  read as "no variants" and went into the cart with no colour / size (checked live: the compression tank, 24 variants,
  went in with `variant ""`). Now the quick add opens with the product's pack / Color / Size picker.
- **Banner heading box** (`templates/index.hbs`), Lunara's box as hushflex.com: heading + button (link empty = the
  first product). New settings under Home page → Banner: "Show the heading box", "Heading" (`home_banner_title`, a new
  id so a stored "Fall Sale…" of the old `home_banner_heading` cannot win; default `Black Friday - Up To 70% Off`),
  "Button label", "Button link", "Heading box position" (on the picture at the bottom centre from 1200 px wide / under
  the picture). Under 1200 px and on phones it is under the picture; the picture never shrinks for it.
- `config/settings_data.json` (new installs): the values brixpant.com now uses.
### Checked
- Preview (`tools/preview-server.js`), 1440 / 360: home, product (3 templates), catalog, checkout — only Poppins
  computed, only Poppins (+ the icon font) downloaded, no script errors, no sideways scroll; heading box text / button
  / first-product link right. `tools/smoke.js`: every step passes up to `[data-cart-drawer]`, which this theme never
  had (also fails on the committed version).
- Live brixpant.com with the new custom.css / theme.js / bar CSS swapped in the test browser only (box markup added
  by the test): bar on one line at 1920–360; banner = picture size at every width; box at the bottom centre on
  1920 / 1440, under the picture at 1024 / 768 / 390 / 360; card Add to cart opens the quick add with Color / Size for
  each item and the cart line carries `Black / S` + its options; no script errors.

## 2026.11.16.1 — home banner never cropped, heavier "BEST SELLER"
### Changed
- `assets/css/custom.css`, home banner (`#ms-home` only): as tall as its picture on every screen, so nothing of it is
  cut (was a 560 px box on desktop / 340 px on phones with the picture cropped to fill it: on a 1920 px screen the
  2000×750 banner lost 80 px top and bottom, on a 360 px phone the 1374×1145 one lost 24 px each side). Until the
  picture loads, an 8:3 box (6:5 on phones), the shape of the banners in use, keeps the page from jumping.
- `assets/css/custom.css`: the home product list heading is weight 800 and upper case (was Lunara's 600, as typed).
### Checked
- Live brixpant.com with the new custom.css swapped in the test browser only, at 1920 / 1440 / 1280 / 1024 / 768 /
  390 / 360: banner box = picture size at every width (no crop), no sideways scroll, heading 800 + upper case;
  with the banner pictures blocked the box is already the loaded size (1440×540, 360×300); the product page has no
  `#ms-home` / `.lu-home-products`, so it is untouched.

## 2026.11.10.1 — one font (Archivo) on every page
### Changed
- `assets/css/custom.css`: last rule pins Archivo on every element, form control and ::before / ::after of every page
  that links it, merchant HTML included (was: Arial on buttons / inputs, sans-serif in Kaching badges). Only the FAQ
  check box icons keep their icon font.
- `templates/checkout.hbs`: Archivo (its own @font-face + the same rule, since the checkout does not link custom.css)
  instead of the "Checkout font" setting (Poppins on the store); no Poppins preloads, no Google Fonts stylesheet. The
  three unused Poppins files `assets/fonts/pxi*.woff2` are gone.
- "Tredvik – Brixpant bundle": Archivo instead of Montserrat / DM Serif Display, every heading at Lunara's weight
  (600); "More" under a review keeps a 44 px tap target. `_work/build-tvb.js` no longer ships Tredvik's fonts
  (`snippets/tv-fonts.hbs`, 4 font files) nor its Google Fonts link; `_work/tvb-overrides.css` pins the variables.
- `sections/product.hbs`: the size chart's system font stack → inherit.
- Settings removed (they would do nothing now): Typography → "Checkout font", and the 4 font settings of the "Tredvik
  template" group. Stored values stay in the store's data and are ignored; the editor drops unknown keys on save.
### Checked
- `_work/one-font-e2e.js`: preview 170/170 (11 pages + cart drawer + checkout with an item, 1440 / 390), live 170/170
  (home, catalog, the 3 products, contact, 4 policies, about, tracking; CSS swapped in the test browser only).
- `_work/tvb-e2e.js` 70/70, `_work/sticky-buy-e2e.js` 299/299, `_work/bundle-select-e2e.js` 510/510 (live 555/555),
  `_work/scope-css.test.js` 11/11; `tools/smoke.js` same as before. `tools/mobile-audit.js`: same errors as 2026.11.09.4;
  Tredvik page 2351 KB / 32 requests (was 2399 KB / 35). Checkout with an item: no sideways scroll, same font sizes.

## 2026.11.09.4 — bigger selects in the bundle packs
### Changed
- The Color / Size / … selects of each item of a pack are as big as vesnacharm.com's bundle: 44 px tall, 16 px text,
  light #ddd border, sharing the row (equal widths when the texts fit, never narrower than their text). A select that
  does not fit wraps under the other selects; the picture stays at the start of the first line.
  - Lunara templates (Kaching block): `assets/css/custom.css` (was content-wide, 29 px, 14 px text).
  - "Tredvik – Brixpant bundle": `_work/tvb-overrides.css` → `assets/css/tv-bundle.css` (was a grid of content-wide
    selects, 33 px / 14 px on desktop).
### Checked
- `_work/bundle-select-e2e.js`: preview 510/510 (every pack, 1440 / 390 / 360); live 558/558 (compression tank and knee
  sleeve with the new CSS swapped in the test browser only; the knee sleeve has 3 options and wraps on phones).
- `_work/tvb-e2e.js` 70/70, `_work/sticky-buy-e2e.js` 299/299, `_work/scope-css.test.js` 11/11. `tools/mobile-audit.js`:
  24 errors / 152 warnings (was 28 / 156: the Kaching selects were 14 px and 29 px tall); `tools/smoke.js`: same as before.

## 2026.11.09.3 — Buy now bar: small card on desktop
### Changed
- `snippets/lu-sticky-buy.hbs`, `assets/css/custom.css`: on desktop the bar is a small card at the bottom right (picture,
  title, price, button) instead of a full-width strip, with no empty strip under the footer any more. The picture is the
  first gallery item's thumbnail / poster, so a video first in the gallery does not play in the card. The price is the
  chosen pack's total on both templates (Lunara: copied from the selected Kaching pack; Tredvik: tv-ui.js). The
  scroll-to-top button moves above the card. Phone: unchanged, a full-width button.
### Checked
- Local preview: `_work/sticky-buy-e2e.js` 299/299, `_work/tvb-e2e.js` 70/70, `_work/scope-css.test.js` 11/11;
  `tools/mobile-audit.js` and `tools/smoke.js`: same result as 2026.11.09.2.
- The 3 real brixpant.com products at 1440 and 390, with the new CSS and markup swapped in the test browser only: card
  in place, price = chosen pack, footer not covered, click lands on the picker, cart empty, no page errors.

## 2026.11.09.2 — "Buy now" bar on every product page, Best Seller heading
### Changed
- New `snippets/lu-sticky-buy.hbs`, printed by `sections/product.hbs` (was the inline "CLAIM OFFER" bar) and
  `sections/tv-product.hbs` (replaces Tredvik's sticky card and its Add to cart button; `_work/build-tvb.js`). A click
  scrolls to the pack / option picker and never touches the cart; the main Add to cart button stays in the buy box.
  Desktop: shows once the main button is above the screen (it used to be hidden on Lunara templates). Phone: pinned
  from the start, stepping aside only while the main button is on screen.
- Theme settings → Cart & checkout: `sticky_buy_label` ("BUY NOW - SAVE 70%"). `tv-product`: "Sticky Add to cart bar"
  is now "Sticky Buy now bar", "Sticky bar style" is gone.
- `assets/css/custom.css`: room under the footer and above the scroll-to-top button for the bar; the home page heading
  has the same space above and below it (20 px each, was 40 / 0), the products stay where they were.
### Checked (local preview)
- `_work/sticky-buy-e2e.js` 243/243 (5 product templates and the home page at 1440, 390, 360), `_work/tvb-e2e.js` 70/70,
  `_work/scope-css.test.js` 11/11. `tools/mobile-audit.js` and `tools/smoke.js`: same result as 2026.11.09.1.

## 2026.11.09.1 — product template "Tredvik – Brixpant bundle" (docs/SPEC-lunara-brixpant-tredvik-template.md)
Starting point: the downloaded Lunara Black 2026.11.06.3. Its own files are unchanged except the ones listed under
"Changed".
### Added
- `templates/product.tredvik-brixpant-bundle.json`: the Tredvik product page (themes/tredvik 2026.11.09.2,
  `templates/product.json`) inside Lunara's header, top bar, footer and cart drawer. Texts and pictures are Tredvik's
  defaults.
- `sections/tv-product`, `tv-image-with-text`, `tv-steps`, `tv-comparison`, `tv-quotes`, `tv-faq`, `tv-reviews`
  (+ schemas) and `snippets/tv-*`, generated from Tredvik by `_work/build-tvb.js`.
- `assets/css/tv-bundle.css` (Tredvik base + sections + skin, scoped under `.tvb`), `assets/js/tv-core.js` /
  `tv-ui.js` (byte copies of Tredvik's), `assets/js/tv-bridge.js` (joins the buy box to Lunara's cart drawer).
- Montserrat / DM Serif Display fonts, `assets/images/tv-sections/` (slot defaults), `assets/images/tv-pay/`
  (Tredvik's payment icons; Lunara's `images/pay/` are untouched).
- Theme settings → "Tredvik template": 26 `tv_*` settings with Tredvik's values.
### Changed
- `sections/product-scripts.hbs`: Lunara's ViewContent script skips the Tredvik template (its own script fires it
  there). Every other page: same HTML, same events.
- `config/settings_schema.json` / `settings_data.json`: the "Tredvik template" group and its values appended; no
  existing value changed.
- `theme.json`: version, description. `README.md`: the template section.
### Checked (local preview)
- Cart, pixels, gifts, popups: `_work/tvb-e2e.js` 70/70 (template as shipped, 1440 + 390) and 112/112 (copy with packs
  1–4, tiered discount on, size chart block).
- Body vs the Tredvik original (same sample product): 1.46 % (1440), 0.55 % (390), 1.05 % (360) pixels differ.
- Lunara pages (home, 4 product templates, collection, about, checkout, tracking): HTML identical (product templates:
  plus the ViewContent guard line), screenshots 0.000 % different; Lunara's header / footer / drawer have the same
  computed styles on the new template (291 elements, 0 differences).
- Mobile audit 360 / 390: nothing new inside the template; JS 232 KB, CSS 701 KB on this page (Lunara alone: 113 KB /
  583 KB) — accepted.
