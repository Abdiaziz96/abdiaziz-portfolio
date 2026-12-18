# BS5 takeaway market dataset (v1)

Generated: 2026-12-10 22:20 UTC
Scope: venues returned by the delivery feeds for postcode **BS5, Bristol**, on **Just Eat**, **Uber Eats** and **Deliveroo**.

## Files

| File | Rows | What it is |
|---|---:|---|
| `restaurants.csv` | 1,206 | One row per venue per platform: address, postcode, coordinates, distance from BS5 centre, rating, cuisines, fees, ETA, hours, deals, phone, website, platform URL. |
| `menu_items.csv` | 494,906 | One row per menu item variation/price. Includes category, description, price, calories, deal flag, options metadata and source URL. |
| `coverage.csv` | 3 | Per-platform counts and field coverage. |
| `summary.json` | — | Machine-readable totals. |

## Coverage

| Platform | Venues | Menu rows | BS5-located | Cafés/desserts | With deals | With website |
|---|---:|---:|---:|---:|---:|---:|
| Just Eat | 552 | 357,143 | 80 | 93 | 378 | 154 |
| Uber Eats | 396 | 27,967 | 44 | 100 | 211 | 0 |
| Deliveroo | 258 | 109,796 | 44 | 7 | 147 | 0 |
| **Total** | **1,206** | **494,906** | **168** | **200** | **736** | **154** |

Delivery fees: 504 Just Eat, 17 Uber Eats, 190 Deliveroo. Minimum orders: 119 Just
Eat, 190 Deliveroo. Fees are quoted per delivery address, so they are a snapshot
for the BS5 centre cell, not a single national price.

`BS5-located` means the venue's own postcode starts with BS5. Many more venues are located outside BS5 but are returned by the BS5 delivery feed. Use `distance_from_bs5_km` to apply a strict radius.

## Important limits

This is **not** a claim of 100% coverage.

- **Just Eat** is the most complete: all 552 venues in the BS5 area feed, with menus from Just Eat's public menu CDN.
- **Uber Eats** has 396 venues from the public BS5 feed. Uber exposes no restaurant website field, so `website` is blank for Uber rows.
- **Deliveroo** is still the weakest platform. Deliveroo reports ~1,500 venues for the BS5 geohash; an 18-cell geohash sweep now yields **258 venues / 109,796 menu rows**, and 190 of those carry a delivery fee. The cap is the per-cell feed size (roughly 80 cards), not the platform total.
- **"All other UK platforms"** (Foodhub, ChefOnline, OrderYOYO, etc.) are **not included yet**.
- Some platforms returned venues well outside BS5 (for example Bath/Yate). They are left in with `distance_from_bs5_km` so you can filter; `>10 km` is almost certainly not a real BS5 delivery.
- Prices are the platforms' listed prices at collection time. They exclude service fees, small-order fees, and checkout-level discounts.
- `price_note` marks zero/missing source prices (58,906 rows) and one invalid placeholder price. Zero-price rows are often free options or items priced through modifiers; do not treat them as £0 menu items without checking.
- `website` is only populated where the source exposed a restaurant domain (mostly Just Eat descriptions/allergen links). It is not a verified business website for every venue.

## Data dictionary (main columns)

### restaurants.csv
- `platform`, `platform_id` — platform and its internal venue ID.
- `name`, `brand` — trading name and brand/chain where exposed.
- `venue_type` — `restaurant`, `cafe/dessert`, or `grocery/shop` (keyword classification).
- `address`, `city`, `postcode` — venue address.
- `latitude`, `longitude`, `distance_from_bs5_km` — coordinates and straight-line distance from BS5 centre (51.4596, -2.5666).
- `rating`, `rating_count` — platform rating.
- `cuisines`, `price_band` — platform categories and price bucket.
- `delivery_fee_gbp`, `min_order_gbp` — delivery fee and minimum order where exposed.
- `eta_min`, `eta_max` — delivery ETA range in minutes.
- `is_open`, `opening_hours` — status and hours where exposed.
- `deals`, `badges` — promotions, offers and platform badges.
- `is_chain`, `is_featured`, `flagship_status` — chain/featured heuristic (`chain`, `featured independent`, `independent`).
- `website`, `platform_url` — restaurant website where exposed; platform listing/menu URL.
- `source_collected_at`, `coverage_notes` — collection timestamp and source note.

### menu_items.csv
- `platform`, `platform_id`, `restaurant_name`, `postcode`, `venue_type`.
- `menu_category` — menu section.
- `item_id`, `item_name`, `description`.
- `variation_id`, `variation_name` — size/variation where the platform exposes it.
- `price_gbp`, `price_note`, `currency`.
- `is_deal_only`, `deal_label` — item-level deal flag/label.
- `calories` — kcal where exposed.
- `options_json` — modifier group IDs / option count metadata.
- `item_url`, `source_collected_at`.

## Method

Public, unauthenticated endpoints only:

- Just Eat: BS5 area page + `menu-globalmenucdn.je-apis.com` manifest/items JSON.
- Uber Eats: `/_p/api/getFeedV1` and `/_p/api/getStoreV1` with a BS5 location cookie.
- Deliveroo: `api.uk.deliveroo.com/consumer/graphql/` search query (fee, minimum order, ETA, distance added to the restaurant fragment) + public menu page embedded JSON.

No paid API, no login, no CAPTCHA solving, no proxy rotation. Some HTML surfaces are bot-protected; those were skipped in favour of the public JSON the site itself loads.

## Reproduce

```bash
python3 scripts/justeat_collect.py
python3 scripts/uber_collect.py
python3 scripts/deliveroo_geohash.py     # discovery across 18 BS5 cells
python3 scripts/deliveroo_menus_new.py   # menus for venues not yet collected
python3 scripts/deliveroo_store_fees.py  # fees / minimum order / ETA
python3 scripts/fetch_uber_fees.py       # Uber fees (19 of 396 available)
python3 scripts/build_csv.py
python3 scripts/verify_dataset.py  # gate: exits non-zero on regression
```

Raw cached responses are under `raw/` (Just Eat ~535 MB, Uber ~? MB). Delete `raw/` to force a fresh pull.

## Legal / use

Platform terms generally prohibit bulk scraping and redistribution. This dataset was assembled for local market research. Before commercial use or redistribution, check each platform's terms and consider an official partner/data agreement. Restaurant names, menus and prices belong to the respective businesses/platforms.
