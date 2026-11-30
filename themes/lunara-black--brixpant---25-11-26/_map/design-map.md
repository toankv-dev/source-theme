# Design map: lunara-black--brixpant---25-11-26
<!-- Written by tools/theme-map.js from the theme's files. Edit only inside the notes blocks at the end; run the tool after every change. -->
Lunara Black 2026.11.20.9 · schema v2 · 14 templates · 26 sections · 32 snippets · 4 CSS · 5 JS
One part in detail: `node tools/theme-map.js themes/lunara-black--brixpant---25-11-26 --part <id>` (a section, snippet, template or asset file name, `design`, `sources`).
README.md: Template "Tredvik – Brixpant bundle" (`templates/product.tredvik-brixpant-bundle.json`) L10 · Starter page of a new product (`templates/product.brixpant.json`) L43 · Store colours (Shopdy: Store settings → Theme → Customize theme → Colors) L55 · One font (Poppins) on every page L71 · Buy now bar (`snippets/lu-sticky-buy.hbs`, every product template) L80 · Editor (Themes > Customize) L89 · Home page as sections (`templates/index.json`, 2026.11.20.4) L111 · The frame, per store (2026.11.20.5) L114 · Per product page and per block (2026.11.20.8, SHOPDY-140) L117 · Sizes the editor measures (2026.11.20.9, SHOPDY-144) L126 · Pages L133 · Hooks kept for pixels L137

## Design
| setting | value | Theme settings | read by |
|---|---|---|---|
| primary | #1f1f1f | Colors › Primary colour (buttons, menu, footer, top bar, badges, checkout button) | checkout.hbs, lu-backend-forms.hbs, lu-colors.hbs +1 |
| primary_text | #FFFFFF | Colors › Text on primary colour | lu-backend-forms.hbs, lu-colors.hbs |
| footer_bg | — | Colors › Footer background | lu-colors.hbs, tv-vars.hbs |
| footer_text | — | Colors › Footer text | lu-colors.hbs, tv-vars.hbs |
| lu_cart_bubble_bg | #E02424 | Colors › Cart count bubble (header) | header.hbs |
| lu_cart_bubble_text | #FFFFFF | Colors › Cart count bubble text | header.hbs |
| sale | #c0392b | Checkout template (legacy) › Sale / error colour | checkout.hbs |
| page_bg | #f7f7f7 | Checkout template (legacy) › Page background | checkout.hbs |
| accent | #1f9d55 | Checkout template (legacy) › Success colour | checkout.hbs, lu-kaching.hbs |
| topbar_bg | #000000 | Top bar › Background | header.hbs, tv-vars.hbs |
| topbar_color | #FFFFFF | Top bar › Text | header.hbs, tv-vars.hbs |
| topbar_font_size | — | Top bar › Text size on computer (px) | header.hbs |
| topbar_font_size_mobile | — | Top bar › Text size on phone (px) | header.hbs |
| hf_wave_color | — | Home page › Wave colour | hf-wave-marquee.hbs, lu-home-strip.hbs |
| hf_strip_bg | — | Home page › Strip background | hf-wave-marquee.hbs, lu-home-strip.hbs |
| hf_strip_text | #FFFFFF | Home page › Strip text colour | hf-wave-marquee.hbs, lu-home-strip.hbs |
| lu_save_badge_bg | #124F9F | Discounts › SAVE badge on bundle packs | lu-kaching.hbs |
| cart_header_bg | #ffffff | Cart drawer › Header background | cart-drawer.hbs |
| cart_header_color | #121212 | Cart drawer › Title colour | cart-drawer.hbs |
| cart_notice_bg | #f3f3f3 | Cart drawer › Notice bar background | cart-drawer.hbs |
| cart_notice_color | #121212 | Cart drawer › Notice bar text | cart-drawer.hbs |
| cart_body_bg | #ffffff | Cart drawer › Background | cart-drawer.hbs |
| cart_footer_bg | #ffffff | Cart drawer › Background | cart-drawer.hbs |
| cart_upsell_bg | #F4F4F4 | Cart drawer › Background | cart-drawer.hbs |
| cart_upsell_color | #121212 | Cart drawer › Text | cart-drawer.hbs |
| cart_upsell_accent | — | Cart drawer › Switch colour | cart-drawer.hbs |
| cart_body_upsell_btn_bg | — | Cart drawer › Button colour | cart-drawer.hbs |
| cart_body_upsell_btn_color | #ffffff | Cart drawer › Button text colour | cart-drawer.hbs |
| cart_body_upsell_badge_color | #121212 | Cart drawer › Badge colour | cart-drawer.hbs |
| cart_body_upsell_card_bg | #ffffff | Cart drawer › Card background | cart-drawer.hbs |
| cart_checkout_bg | — | Cart drawer › Checkout button colour | cart-drawer.hbs |
| cart_checkout_color | #ffffff | Cart drawer › Checkout button text | cart-drawer.hbs |
| tv_primary | #000000 | Tredvik template › Primary (buttons, accents) | tv-vars.hbs |
| tv_primary_text | #ffffff | Tredvik template › Text on primary | tv-vars.hbs |
| tv_accent | #000000 | Tredvik template › Accent | tv-vars.hbs |
| tv_text_color | #121212 | Tredvik template › Body text | tv-vars.hbs |
| tv_page_bg | #f7f7f7 | Tredvik template › Page background | tv-vars.hbs |
| tv_check | #53af01 | Tredvik template › Check marks / success | tv-vars.hbs |
| tv_badge | #000000 | Tredvik template › Badges | tv-vars.hbs |
| tv_sale | #921a19 | Tredvik template › Sale price / discount | tv-vars.hbs |
| tv_alert | #921a19 | Tredvik template › Alerts | tv-vars.hbs |
| tv_star | #f3cc4b | Tredvik template › Stars | tv-vars.hbs |
| tv_radius | 12 | Tredvik template › Corner radius (cards, images) | tv-vars.hbs |
| tv_btn_radius | 8 | Tredvik template › Button corner radius | tv-vars.hbs |
CSS variables: --font-body-family: Poppins, sans-serif · --font-body-style: normal · --font-body-weight: 400 · --font-body-weight-bold: 700 · --font-heading-family: Poppins, sans-serif · --font-heading-style: normal · --font-heading-weight: 700 · --font-body-scale: 1 · --font-heading-scale: 1.3 · --font-heading-line-height: .3 · --font-heading-letter-spacing: .06rem · --color-base-text: 18, 18, 18
Fonts: Poppins 400 700 · Material Symbols Outlined 300
Breakpoints: 750px ×144 · 749px ×112 · 990px ×34 · 900px ×21 · 989px ×20 · 768px ×17 · 600px ×9 · 810px ×9
Every page (theme.json): theme.css, theme.js

## Templates
| template | sections in order |
|---|---|
| checkout.hbs | lu-black-finish |
| home.hbs (layout) | gs-head · header · cart-drawer · footer |
| index.hbs | gs-head · header · cart-drawer · hf-wave-marquee · reviews · footer |
| index.json "Home" | hero:home-hero · strip:home-wave-strip · products:home-products · reviews:home-reviews |
| page.hbs | gs-head · header · cart-drawer · footer |
| product.brixpant.json "Brixpant starter (compression tank)" | product (14 blocks) · before-after-yxfq:before-after · custom-html-f77b:custom-html · reviews · faq |
| product.bundle.json "Bundle (Kaching)" | product (9 blocks) · reviews · faq |
| product.hbs | gs-head · header · cart-drawer · product · reviews · faq · footer · product-scripts |
| product.json "Default" | product (8 blocks) · reviews · faq |
| product.sizes.json "Size buttons (Shapermint)" | product (8 blocks) · reviews · faq |
| product.tiles.json "Variant tiles (Walmart)" | product (8 blocks) · reviews · faq |
| product.tredvik-brixpant-bundle.json "Tredvik – Brixpant bundle" | main:tv-product (14 blocks) · iwt_1:tv-image-with-text · iwt_2:tv-image-with-text · steps:tv-steps (3 blocks) · compare:tv-comparison (6 blocks) · quotes:tv-quotes (3 blocks) · faq:tv-faq (7 blocks) · reviews:tv-reviews · 9 default media |
| theme.hbs (layout) | gs-head · header · cart-drawer · footer · product-scripts |
| tracking-result.hbs | gs-head · header · cart-drawer · footer |

## Sections
| section | lines | blocks | uses | styled in | edited by |
|---|---|---|---|---|---|
| before-after | 116 | — | — | <style> 3.2 KB | — |
| cart-drawer | 11 (minified) | — | — | custom.css, base.css, <style> 2.2 KB | — |
| custom-html | 15 | — | — | <style> 0.2 KB | — |
| faq | 3 (minified) | qa | — | base.css, custom.css, <style> 0.6 KB | — |
| features | 48 | feature | — | <style> 1.0 KB | — |
| footer | 96 | — | — | base.css, custom.css, <style> 7.9 KB | — |
| guarantee | 21 | item | — | <style> 0.6 KB | — |
| header | 132 | — | lu-colors, lu-backend-forms | base.css, custom.css, <style> 7.7 KB | — |
| home-hero | 3 | — | lu-home-hero, lu-home-hidden | — | — |
| home-products | 3 | — | lu-home-products, lu-home-hidden | — | — |
| home-reviews | 3 | — | lu-home-reviews, lu-home-hidden | — | — |
| home-wave-strip | 3 | item | lu-home-strip, lu-home-hidden | — | — |
| image-banner | 23 | — | — | <style> 0.8 KB | — |
| marquee | 17 | item | — | <style> 0.6 KB | — |
| product-scripts | 121 | — | — | — | — |
| product | 3 (minified) | rating, title, variant_picker, size_finder, buy_buttons, trust +8 | lu-size-finder, lu-kaching, custom-html-block, lu-media-slider, lu-pi-faq +3 | base.css, custom.css, <style> 6.2 KB | — |
| related | 114 | — | — | custom.css, <style> 1.8 KB | — |
| reviews | 207 | — | — | <style> 42 KB | — |
| rich-text | 13 | — | — | <style> 0.4 KB | — |
| tv-comparison | 23 | row | — | tv-bundle.css | — |
| tv-faq | 22 | qa | tv-faq-list | tv-bundle.css | — |
| tv-image-with-text | 15 | — | — | tv-bundle.css | — |
| tv-product | 218 | award, rating, title, subtitle, benefit, stock +18 | tv-vars, tv-price, tv-options, tv-pack-cards, tv-buy-row +9 | tv-bundle.css, <style> 1.1 KB | — |
| tv-quotes | 26 | quote | — | tv-bundle.css | — |
| tv-reviews | 78 | — | tv-icon-caret | tv-bundle.css | — |
| tv-steps | 23 | step | — | tv-bundle.css | — |

## Snippets
- custom-html-block · 11 lines · used by product
- gs-head · 63 lines · used by home.hbs, index.hbs, page.hbs, product.hbs, theme.hbs +1
- hf-wave-marquee · 35 lines · used by index.hbs
- lu-backend-forms · 24 lines · used by header
- lu-benefits · 5 lines · used by product
- lu-black-finish · 6 lines · used by checkout.hbs, gs-head
- lu-callout · 5 lines · used by product
- lu-colors · 18 lines · used by gs-head, header
- lu-home-hero-button · 3 lines · used by lu-home-hero-text
- lu-home-hero-text · 3 lines · used by lu-home-hero
- lu-home-hero · 4 lines · used by home-hero
- lu-home-hidden · 3 lines · used by home-hero, home-products, home-reviews, home-wave-strip
- lu-home-products · 4 lines · used by home-products
- lu-home-reviews · 4 lines · used by home-reviews
- lu-home-strip · 30 lines · used by home-wave-strip
- lu-home-waves · 3 lines · used by lu-home-strip
- lu-kaching-bar · 12 lines · used by lu-kaching
- lu-kaching · 44 lines · used by product
- lu-media-slider · 3 lines · used by product
- lu-pi-faq · 3 lines · used by product
- lu-size-finder · 364 lines · used by product, tv-product
- lu-sticky-buy · 146 lines · used by product, tv-product
- tv-buy-row · 15 lines · used by tv-product
- tv-faq-list · 43 lines · used by tv-faq, tv-product
- tv-faq-qa · 7 lines · used by tv-product
- tv-icon-caret · 3 lines · used by tv-reviews
- tv-options · 29 lines · used by tv-product
- tv-pack-cards · 47 lines · used by tv-product
- tv-pack-qcard · 22 lines · used by tv-pack-cards
- tv-pay-icons · 15 lines · used by tv-product
- tv-price · 8 lines · used by tv-product
- tv-vars · 30 lines · used by tv-product

## Assets
- base.css 524 KB minified · linked by checkout.hbs, gs-head
- custom.css 60 KB minified · linked by gs-head
- theme.css 0.1 KB · linked by theme.json
- tv-bundle.css 126 KB minified · linked by tv-product
- lu-gallery.js 3.3 KB minified · linked by home.hbs, index.hbs, product.hbs, theme.hbs
- theme.js 109 KB minified · linked by home.hbs, index.hbs, page.hbs, product.hbs +3
- tv-bridge.js 1.0 KB minified · linked by tv-product
- tv-core.js 13 KB minified · linked by tv-product
- tv-ui.js 52 KB minified · linked by tv-product

## Sources
No build or patch scripts: the theme files are the source.

## Platform hooks
{{{trackingHead}}} home.hbs:12 · {{{trackingBody}}} home.hbs:16 · #sf-config with configJson home.hbs:11 · #sf-variants-data product-scripts.hbs:7 · #addToCart product.hbs:2 · data-testid="add-to-cart" product.hbs:2 · #CartDrawer-Checkout cart-drawer.hbs:9 · data-testid="checkout-button" cart-drawer.hbs:9

## Notes
<!-- Write what the code does not say (intent, traps, recipes) under "### <part id>", between notes:<id> markers. -->
### theme
<!-- notes:theme -->
<!-- /notes -->
