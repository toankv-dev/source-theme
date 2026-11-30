# Lunara (Adlux theme, schema v2)

Clone of lunara-comfort.com (Shopify Shrine PRO 1.2.3), built by `lunnara-theme/_build/build_lu_pdp.py`
(do not edit this folder by hand - edit the build and run it again).

brixpant.com copy (this folder, `themes/lunara-black-brixpant/`): the Lunara files are the downloaded theme as is,
plus the **"Tredvik – Brixpant bundle"** product template below. That build script is not in this repo; the
Tredvik part has its own build (`_work/build-tvb.js`). Spec: `docs/SPEC-lunara-brixpant-tredvik-template.md`.

## Template "Tredvik – Brixpant bundle" (`templates/product.tredvik-brixpant-bundle.json`)
The product page of `themes/tredvik` inside Lunara's header, top bar, footer and cart drawer: gallery + buy box
(1–4 packs, Color / Size per item: Tredvik ships 1 and 2, packs 3 / 4 are the "quantity 0" cards of the block),
2 picture + text blocks, numbered steps, comparison, customer quotes, FAQ, reviews. Texts and pictures are Tredvik's
(knee sleeve) as defaults: replace them in Customize.
- **Sections** `tv-product`, `tv-image-with-text`, `tv-steps`, `tv-comparison`, `tv-quotes`, `tv-faq`, `tv-reviews`
  (+ `snippets/tv-*`): only for this template. `tv-product` loads what they all need (CSS, scripts), so keep it in the
  template.
- **Look**: Theme settings → "Tredvik template" (`tv_*`: colours, corners, buttons, payment icons, Add to cart label).
  Lunara's own settings do not change it, and it does not change the rest of the store. Font: the store's one font
  (below); the build ships no Tredvik font and offers no font setting. Exception: a store's own colours (Store
  colours, below) reach `tv_primary`, `tv_primary_text`, `tv_accent` and `tv_badge`.
- **Prices**: no price in the theme. Pack cards use the same live discounts and the same switches as Lunara's cart
  drawer (Theme settings → Discounts: tiered and Buy X Get Y only when ticked, amount off unless unticked), so a pack
  card always shows the total the drawer shows next.
- **Cart**: one cart for the whole store (`sf-cart:<domain>`). The buy box writes it with `assets/js/tv-core.js` and
  `assets/js/tv-bridge.js` makes Lunara's drawer re-read it and open. Free gifts: one line per gift.
- **Pixels**: on this template `tv-core.js` fires ViewContent and AddToCart (Lunara's ViewContent script skips the
  page), Lunara's drawer fires InitiateCheckout — one event each.
- **CSS**: `assets/css/tv-bundle.css` = Tredvik's CSS scoped under `.tvb` (with `:not(#tvb-x)` so Lunara's
  element rules such as `div:empty` cannot reach inside). Also linked on the platform's own pages (every file in
  assets/css is): it styles nothing there.
- **Do not edit** `sections/tv-*`, `snippets/tv-*`, `assets/css/tv-bundle.css`, `assets/js/tv-core.js` /
  `tv-ui.js`, the template JSON, or the `tv_*` settings block by hand: change `_work/build-tvb.js` (or
  `_work/tvb-overrides.css`) and run `node themes/lunara-black-brixpant/_work/build-tvb.js`. Hand-written:
  `assets/js/tv-bridge.js`, the ViewContent guard line in `sections/product-scripts.hbs`.
- **Sticky bar**: the store's Buy now bar (below), not Tredvik's card: the build drops the card and its style setting.
- Checks: `node --test themes/lunara-black-brixpant/_work/scope-css.test.js`, `_work/tvb-e2e.js` (cart, events,
  gifts, popups), `_work/sticky-buy-e2e.js` (Buy now bar, home heading), `_work/bundle-select-e2e.js` (pack selects),
  `_work/one-font-e2e.js` (one font, every page), `_work/cmp-main.js` (body vs the Tredvik original), `_work/snap.js` +
  `_work/regress.js` (Lunara pages unchanged). The e2e scripts take `--live` (where they say so) to check brixpant.com
  with this folder's CSS swapped in the test browser only.

## Starter page of a new product (`templates/product.brixpant.json`)
The page of brixpant.com/compression-tank as a template: rating, title, Benefits list, Callout box, size finder, Kaching
packs, guarantee box, video slider, product details, then the sections before / after, feature grid, reviews, FAQ.
Shopdy copies it to every new product of a store that runs this theme (the handle must stay `brixpant`); from then on the
page is edited in the product's own Template tab. `{product.title}` and `{store-name}` in any text are filled in per page.
- **Benefits list** block (`benefits`, `snippets/lu-benefits.hbs`): up to 6 lines of icon + text, 1 or 2 columns. No text
  = the line is hidden; no icon = a check mark.
- **Callout box** block (`callout`, `snippets/lu-callout.hbs`): round picture, heading, text, colours of the box.
- Both are blocks of the Product section, so every Lunara product template can use them (Add block). They replace two
  custom-HTML blocks of the live page; its two divider lines, guarantee box, wide picture and feature grid are still
  custom HTML in the starter.

## Store colours (Shopdy: Store settings → Theme → Customize theme → Colors)
Two stores on this theme can look apart. The colour settings of the **Colors** group are the store palette: a
store's own value for any of them wins over Themes → Customize on that store's pages (the platform lays it over the
settings before the theme renders; the theme reads `settings.primary` etc. as always).
- Settings outside the group that are drawn in the primary colour carry `"store_color": "primary"` (or
  `"primary_text"`) in `config/settings_schema.json`: they take the store's colour even though the theme saved one of
  its own (top bar, home strip, cart drawer buttons, the bundle SAVE badge, the Tredvik `tv_*` primaries). Customize
  marks them "Follows the store". A new primary-coloured setting needs the key too, or a store's colour will not
  reach it.
- CSS: draw primary controls with `var(--lu-primary)` / `var(--lu-primary-text)` (set in `snippets/lu-colors.hbs`,
  printed by `gs-head` and the header), never a hard-coded black.
- Keep only colours a store should change in the Colors group: every colour there shows in the store's Customize theme. Block
  settings (a Kaching block's Accent…) are not theme settings: a store's colour never reaches them, so a colour that
  should follow the store must fall back to a theme setting, not to a literal.
- "Premium black finish" darkens only a black / near-black footer (`lu-no-finish` from `lu-colors.hbs` otherwise).

## One font (Poppins) on every page
Every text of every template is Poppins: the 400 / 700 faces (normal + italic) that `base.css` declares
(`assets/fonts/poppins_*`), headings 700 — the same as owearfit.com. A 500 / 600 weight shows the nearest face. The
last rule of `custom.css` pins it on every element, form control and ::before / ::after (merchant HTML included); the
checkout does not link custom.css, so `templates/checkout.hbs` carries the same rule (it links base.css for the faces).
Only the FAQ check box icons keep their icon font (Material Symbols). There is no font setting: a new font = change that
rule, the checkout's copy, `snippets/tv-vars.hbs`, the `.tvb` line of `assets/css/tv-bundle.css` and `ONE_FONT` in
`_work/build-tvb.js`.

## Buy now bar (`snippets/lu-sticky-buy.hbs`, every product template)
A click scrolls to the pack / option picker; it never adds to cart. Desktop: small card at the bottom right (picture,
title, price of the chosen pack, button), shown once the main Add to cart button is above the screen. Phone: only the
button, full width, pinned from the start, stepping aside only while the main button is on screen. Label: Theme settings
→ Cart & checkout (a product page may set its own): `{{%}}` is filled in on the page with the discount in % (whole
number) of the chosen Kaching pack against its crossed-out price (`data-lu-compare-pct` from theme.js, as Kaching's
`{save_compare_pct}`), else of the chosen variant against its compare-at price, else `product.off_pct`. No discount:
the "no discount" label. In the template editor the bar is always on screen and names its settings group.

## Editor (Themes > Customize)
- **Product page** = `templates/product.json`: section `product` = gallery + blocks you can drag in the outline (Star rating, Title, Variant picker, Size finder, **Kaching bundle**, Custom HTML, Image / video slider (snippets/lu-media-slider.hbs, 10 image_picker slots, a video URL becomes a <video> server side), FAQ (snippets/lu-pi-faq.hbs: 8 own Q/A, else listing FAQ, else Theme settings FAQ), Buy buttons, Trust line, Payment icons, Description; a product section with only Kaching / Custom HTML blocks keeps the old fixed order) (gallery, star rating, block **Kaching bundle**,
  block Custom HTML, Add to cart, description), `reviews`, `faq` ("Questions? We've Got Answers"). Template
  `product.simple.json` = no bundle (variant pills + one Add to cart).
- **Before / after slider** section (`sections/before-after.hbs`, Add section → Content): two pictures of the same
  pose and framing, shoppers drag the line between them (mouse, swipe, tap, arrow keys; an up / down swipe still
  scrolls), heading + text beside it (under it on phones). Pictures left / right, frame square / 4:5 / 4:3 / own
  shape, start position, optional BEFORE / AFTER labels, line colour. Self-contained style + script (re-run by the
  editor's section swap).
- **Kaching bundle** block: heading, up to 4 packs (quantity 0 hides one), title / subtitle / badge / gift line,
  colours. Every item of the selected pack gets its own Color / Size pickers (one cart line per variant).
  Prices = what the Adlux checkout charges: the best of the live automatic discounts the backend sends
  (*Tiered next item* as `nextItemTiers`, *Buy X Get Y* as `bxgyOffers`), same formula and per-item rounding as
  `discount-engine.ts` (snippets/gs-head.hbs `LuDisc`, also used by the cart drawer). No discount = price x quantity.
  The theme sets no prices.
- **Theme settings**: Colors (primary `#000000` drives buttons, menu, top bar, footer, badges, checkout button),
  Top bar (sale text + countdown: Title and Subtitle on one line split by a thin "|", as owearfit.com), Home page
  (banner that fills the first screen, its picture cropped to fit + a heading box with button as hushflex.com, product list, real reviews of random
  products), Product cards (white rounded cards as owearfit.com; "Show Add to cart button" opens the quick add with
  the product's own pack / Color / Size picker), Cart drawer, Brand contact, FAQ (default questions for every product
  page without its own FAQ).

## Home page as sections (`templates/index.json`, 2026.11.20.4)
`layout/home.hbs` is `templates/index.hbs` around `{{{content_for_layout}}}`; the sections are Home hero (`snippets/lu-home-hero*.hbs`), Wave strip (`lu-home-strip.hbs`, `lu-home-waves.hbs`), Product grid (`lu-home-products.hbs`, filled by theme.js) and Home reviews (`lu-home-reviews.hbs`). A blank setting reads Themes > Customize > Home page; keep it that way for any new home setting, or a store that never edits its home changes look. `templates/index.hbs` stays for Shopdy builds without editable homes.

## The frame, per store (2026.11.20.5)
Top bar size / width, the header's menu labels and the footer's texts are settings (groups Top bar, Header, Footer) with today's text as default, typed in place through `editableSetting`. The top bar, header, footer and cart drawer print `data-adlux-settings-group` in design mode only, so the editor opens their group on a click. A new text in the frame needs a setting too, or no store can change it.

## Per product page and per block (2026.11.20.8, SHOPDY-140)
Settings marked `"per_page": true` in `config/settings_schema.json` (Top bar, Header incl. Logo position / Show menu,
the sticky Buy now label, its no-discount label and "on computer too") can be set for one product page; the theme
reads `settings.<id>` as always. Every block of `product` and `tv-product` has settings: a block reads
`block.settings` first and the Product section's setting after it (blocks get `block=this` from `lu_p_blocks`),
and a block's own look is printed after the product markup, only when set. A new block setting must print nothing
when empty, or pages that set none change. Size finder: same snippet in both sections (`tredvik=true` adds its CSS
under `.tvb`); in the template editor a finder that hides itself shows faded with the reason.

## Sizes the editor measures (2026.11.20.9, SHOPDY-144)
A number setting may carry `"measure": {"property": "height" | "width" | "font-size", "device":
"desktop" | "mobile", "selector": "…"}`: Shopdy's template editor reads that size off the element carrying
the group's `data-adlux-settings-group` (or `selector` inside it) on that device and shows it while the
setting is empty. The Top bar's height and text size have it. Its CSS must make the value the element's
real size, printed after the element's own rules, or the number shown and the number typed disagree.

## Pages
Home (`templates/index.json` on Shopdy builds with editable homes, else `templates/index.hbs`; Shop All catalog on `#collection/<handle>`), policies / About us (`page.hbs`, About
layout), Order tracking (ParcelPanel form -> `/pages/tracking/result`), Contact = the platform contact page.

## Hooks kept for pixels
`#addToCart` + `data-testid="add-to-cart"`, `#CartDrawer-Checkout`, checkout `#co-checkout-form` / `#co-pay-btn`,
`#sf-variants-data`, ViewContent script (sections/product-scripts.hbs).
