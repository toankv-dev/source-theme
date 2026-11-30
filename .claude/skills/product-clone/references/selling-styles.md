# Bundle or badge

Two ways a product page sells (decision 1 of `docs/SPEC-product-clone.md`):

- **bundle**: a pack picker: Single / Buy 2 Get 1 / Buy 3 Get 2, a SAVE badge per pack, every item of the chosen pack
  with its own Color / Size selects. Pack prices come from the store's live discounts (the skill never touches them).
- **badge**: option pills (Size, Color…) + one Add to cart, no packs. A product without options: the buy button only.

**Which one a new product gets** (decision 9): the way the store's own products already sell, read from their page
documents. All one way → that way; mixed → the majority; a tie → the most recently updated page; no product yet →
bundle. The new product takes the same template as that sample product, and (bundle) its pack settings.

## How a page is classified (`scripts/styles.py`)

The product section (`type` "product" or a renamed "<x>-product") and its blocks that are not switched off:

| Theme family | Pack block = bundle | Not a bundle |
|---|---|---|
| Lunara (lunara---*, lunara-black-*) | `kaching` | — |
| base-theme children (peakflex, maggies-tanks, resilia, tredvik, club-ritual, tammycharm…) | `variant_cards` with `source: "quantity"` | `variant_cards` with `source` `auto` / `option` (cards per option value) |

No pack block + `variant_picker` / `options` / `buy_buttons` = badge. A block named like a pack (`pack`, `bundle`,
`tier`, `volume`, `quantity`, `upsell`) that this table does not know = **unknown**: ask the user which template is
bundle and which is badge, then add the block to `PACK_BLOCKS` in `styles.py` and a row here (and a test).
