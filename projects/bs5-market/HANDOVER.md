# HANDOVER — BS5 takeaway market dataset

Last updated: **2026-12-10 17:26 Europe/London**
Working directory: `/data/data/com.termux/files/home/Restaurant scrapper`
Device: Android / Termux, Python **3.14.10**, no root, no paid APIs.

---

## 1. TL;DR

The project builds a venue + menu-price dataset for takeaways delivering to **postcode BS5 (Bristol)** from **Just Eat**, **Uber Eats** and **Deliveroo**, plus a normalised CSV export.

**Current v1 is usable but not finished.**

| Metric | Value |
|---|---:|
| Venues | **1,031** |
| Menu rows (item/variation/price) | **421,433** |
| Venues with a BS5 postcode | **145** |
| Café/dessert venues | **196** |
| Venues with a deal | **642** |
| Venues with a website | **154** |
| Platforms | Just Eat 552 · Uber Eats 396 · Deliveroo 83 |

**Biggest known gap:** Deliveroo reports about **1,517 venues** for the BS5 geohash, but the public feed only exposes **50 main results + carousel cards**. Only **83 unique Deliveroo venues** have been captured. “All other UK platforms” have not been started.

> **Update 2026-12-10 22:30:** read `PLAYBOOK.md` — verified recipes, disproved
> paths and the self-heal loop; `scripts/verify_dataset.py` is the post-build
> gate (19 checks). Dataset now 1,206 venues / 494,906 menu rows.
>
> **Update 2026-12-10 22:25:** see `MOBILE_HANDOVER.md` (phone side) and
> `LAPTOP_HANDOVER.md` (laptop side). Current dataset: **1,206 venues /
> 494,906 menu rows** (Just Eat 552 · Uber 396 · Deliveroo 258). Deliveroo grew
> via an 18-cell geohash sweep (`scripts/deliveroo_geohash.py`), its new menus
> (`scripts/deliveroo_menus_new.py`), and per-venue fees recovered from a patched
> GraphQL feed query (`probe2/deliveroo_store_query.json`,
> `scripts/deliveroo_store_fees.py`). Fees: Just Eat 504, Uber 17 (anonymous cap
> 19/396), Deliveroo 190. `build_csv.py` now maps `delivery_fee`/`min_order` onto
> the `*_gbp` columns and writes `coverage.csv` + `menu_items_sample.csv`.

**Deliverables**

- `output/restaurants.csv` — 1,031 venue rows, 32 columns.
- `output/menu_items.csv` — 421,433 menu rows, 20 columns, ~203 MB.
- `output/menu_items_sample.csv` — first 500 menu rows for quick inspection.
- `output/coverage.csv` — per-platform counts.
- `output/summary.json` — machine-readable totals.
- `output/README.md` — user-facing data dictionary and caveats.

---

## 2. Environment and operating constraints

- Workspace is the Termux home directory above. All paths in the scripts are derived from the script location.
- **Python stdlib only.** `requests`, `httpx`, `bs4`, `lxml`, `pandas`, `playwright` and `selenium` are **not installed**. The collectors use `urllib.request`, `json`, `gzip`, `csv`, `re`, `ThreadPoolExecutor`.
- **No root.** Do not expect `su` or `/data/data/*` access.
- **`/tmp` is not reliably writable.** Writing `curl -o /tmp/...` produces `curl: (23) client returned ERROR on write`. Always write inside the workspace.
- The phone is on a UK residential/mobile IP. That helps with some platforms, but it is not a guarantee.
- Some HTML pages are bot-protected:
  - Uber Eats store HTML redirected to a challenge page.
  - Just Eat’s `cw-api.takeaway.com` menu BFF returned Cloudflare **403**.
  - Deliveroo has PerimeterX (`client.px-cloud.net`) on pages.
- **Do not solve CAPTCHAs, rotate proxies, steal cookies, or try to defeat a challenge.** The working strategy is to use the public JSON/GraphQL endpoints the sites themselves call. If an endpoint blocks, back off or skip.
- Respect rate limits. Current scripts use modest concurrency: Just Eat 8, Uber 6, Deliveroo 2. Do not simply raise these.

---

## 3. Files and cache layout

```text
.
├── scripts/
│   ├── justeat_collect.py     # 552 venues + 357,143 menu rows
│   ├── uber_collect.py        # 396 venues + 27,967 menu rows
│   ├── deliveroo_collect.py   # 83 venues + 36,323 menu rows
│   └── build_csv.py           # merge, classify, normalise, export
├── raw/
│   ├── justeat/               # ~515 MB: 3 JSON files per venue + feed
│   ├── uber/                  # ~164 MB: feed pages + one store JSON per venue
│   └── deliveroo/             # empty: menu pages were parsed then discarded
├── data/
│   ├── justeat_venues.json
│   ├── justeat_menu_items.json
│   ├── ubereats_venues.json
│   ├── ubereats_menu_items.json
│   ├── deliveroo_venues.json
│   ├── deliveroo_menu_items.json
│   └── *_errors.json
├── output/
│   ├── restaurants.csv
│   ├── menu_items.csv
│   ├── menu_items_sample.csv
│   ├── coverage.csv
│   ├── summary.json
│   └── README.md
├── probe/                     # early HTML probes, not part of the pipeline
├── probe2/                    # endpoint research, sample payloads, JS chunks
└── HANDOVER.md                # this file
```

`raw/` is a cache. Deleting it forces a fresh pull but costs bandwidth/time. `data/` is the parsed intermediate layer; safe to regenerate from `raw/` except Deliveroo, which is not cached.

---

## 4. Source-by-source notes

### 4.1 Just Eat

**Discovery**

- URL: `https://www.just-eat.co.uk/area/bs5`
- Returns ~5.2 MB HTML.
- Data is in `<script id="__NEXT_DATA__" type="application/json">`.
- Path:
  ```python
  d["props"]["appProps"]["preloadedState"]["discovery"]["restaurantList"]["restaurantData"]
  ```
- 552 venue objects.
- Useful listing fields: `id`, `name`, `uniqueName`, `brandName`, `address` (firstLine, postalCode, coordinates), `rating.count/starRating`, `driveDistanceMeters`, `deliveryEtaMinutes`, `isOpenNowForDelivery`, `deliveryFees.byMinFee.fee/minimumAmount`, `deals`, `cuisines`, `isPremier`.

**Menu data (the important shortcut)**

Base:

```text
https://menu-globalmenucdn.je-apis.com
```

For slug = `uniqueName` (e.g. `pizzagogo-bs2`), fetch:

```text
https://menu-globalmenucdn.je-apis.com/{slug}_uk_manifest.json
https://menu-globalmenucdn.je-apis.com/{slug}_uk_items.json
https://menu-globalmenucdn.je-apis.com/{slug}_uk_itemDetails.json
```

Do **not** put `/uk/` in the path. That was the mistake that produced 404s.

- `_manifest.json` (~12 KB): restaurant info, address, opening hours, categories, `Menus[0].Categories[].ItemIds`.
- `_items.json` (~100 KB): `Items[].Variations[]`, `BasePrice` in **pounds** (not cents), `DealOnly`, calorie labels, `ModifierGroupsIds`.
- `_itemDetails.json` (~50 KB): `ModifierGroups`, `ModifierSets` (option names + `AdditionPrice`), `DealGroups`.

**Why not the BFF?**

The site’s JS calls:

```text
https://cw-api.takeaway.com/api/34/restaurant/uk/{id}/menu/dynamic
```

That path returned **Cloudflare 403** from this IP. `api/v33` variants returned 404. Do not waste time retrying it aggressively. The static CDN JSON is the reliable route.

**Full menu page fallback**

`https://www.just-eat.co.uk/restaurants-{slug}/menu` works sometimes (~2.1 MB HTML) and contains the same data in `preloadedState.menu.restaurant.cdn`. It is much heavier than the three CDN files; use only if the CDN fails.

**Website extraction**

Just Eat does not have a clean `website` field. `RestaurantInfo.Description` and `AllergenUrl` often contain a restaurant domain. `pick_website()` takes the first non-platform URL and reduces it to its origin. This gives **154** websites; many are allergen-document domains, not necessarily the main site.

**Known quirks**

- `AllergenPhoneNumber` is often the literal string `"null"`.
- Some `BasePrice` values are `0.0` (free options / priced through modifiers). 29,385 of the final menu rows are zero.
- One source price was `21,474,835` (a placeholder/max-int). `build_csv.py` blanks anything > £1,000 and flags it.
- Category mapping is item ID -> first category; duplicates across categories are collapsed.
- `DealOnly` marks variations that only exist inside a deal.

**Result:** 552 venues, 357,143 menu rows, 0 errors.

---

### 4.2 Uber Eats

**Discovery feed**

```http
POST https://www.ubereats.com/_p/api/getFeedV1?localeCode=en-GB
Content-Type: application/json
x-csrf-token: x
Cookie: uev2.loc=<URL-encoded JSON>
```

Cookie value **must be URL-encoded JSON**, for BS5 centre:

```python
import json, urllib.parse
loc = urllib.parse.quote(json.dumps({"latitude": 51.4596, "longitude": -2.5666}), safe="")
# Cookie: uev2.loc=%7B%22latitude%22%3A51.4596%2C%22longitude%22%3A-2.5666%7D
```

If you send raw JSON or base64, the response is USD/empty or “no shops available”. This was a key debugging point.

- First request body: `{}`.
- Pagination body:
  ```json
  {"pageInfo": {"offset": 129, "pageSize": 80}}
  ```
  Use `data.meta.offset` from the previous response, not the number of items.
- Our run: first page 155 feed items, `meta.offset=129`; then 209, 288, 368; final `hasMore=false`. Four pages.
- Unique store cards: **396**.
- Feed `storesMap` is empty; stores live in `data.feedItems` as `REGULAR_STORE`, plus `REGULAR_CAROUSEL.carousel.stores`. Recursively collect dicts with `storeUuid` + `title`.

**Store detail / menu**

```http
POST https://www.ubereats.com/_p/api/getStoreV1?localeCode=en-GB
Content-Type: application/json
x-csrf-token: x
Cookie: uev2.loc=<same>
```

Body:

```json
{
  "storeUuid": "9453e86c-6fd7-551d-8606-90620917619b",
  "diningMode": "DELIVERY",
  "time": {"asap": true},
  "cbType": "EATER_ENDORSED"
}
```

Returns ~500 KB of JSON. Important fields:

- `title`, `slug`, `uuid`, `location` (streetAddress, city, postalCode, latitude, longitude), `phoneNumber`, `hours`, `isOpen`.
- `rating.ratingValue`, `reviewCount`; `cuisineList`, `priceBucket`, `fareBadge`, `fareInfo`, `etaRange`.
- `parentChain.name` -> brand/chain.
- `catalogSectionsMap` -> menu.
- `metaJson` -> schema.org Restaurant/Menu, but **no website**.
- `storeMerchantTypeInfo` -> restaurant/grocery.

**Menu extraction**

`catalogSectionsMap` is a dict: section UUID -> list of payloads. Walk each payload:

```python
payload["payload"]["standardItemsPayload"]["title"]["text"]
payload["payload"]["standardItemsPayload"]["catalogItems"]
```

Each catalog item has `uuid`, `title`, `itemDescription`, `price` (cents), `priceTagline.text` (e.g. `£14.99 • 1062 kcal`), `isSoldOut`, `hasCustomizations`, `itemPromotion`, `imageUrl`.

- Deduplicate by item UUID.
- Prefer a real category over `"Featured items"` when an item appears in both.
- Store-level deals are in feed `signposts` and store `promotion` / `suggestedPromotion`.
- `catalogSectionsMap` often has an empty root key plus a populated menu key.

**Address quirks**

- `location.streetAddress` can be just `"Unit 96-100"`.
- `location.address` is the full string, e.g. `"Unit 96-100, St Nicholas Market, ..., Bristol, Bs1 1la, "`.
- `postalCode` and `city` are sometimes empty. `build_csv.py` falls back to the raw store JSON and regex-extracts the UK postcode. Result: **0 missing postcodes**.
- `region` is often `"EMEA"`, not a city.

**Why not scrape store HTML?**

`https://www.ubereats.com/gb/store/...` returned a Defender/Cloudflare challenge (HTTP 404 + challenge redirect). The API is the only practical path. Do not try to solve the challenge.

**Known quirks**

- Uber exposes **no restaurant website**. `website` is blank for all 396 Uber rows.
- The feed is wider than BS5: a few Bath/Yate stores appeared. They are retained and marked by `distance_from_bs5_km`; filter if you need strict BS5.
- Some stores have `NOT_ACCEPTING_ORDERS` in `badges` even when `isOpen=true`.
- Prices are item base prices in pence; no modifier/option prices are captured.

**Result:** 396 venues, 27,967 menu rows, 0 errors.

---

### 4.3 Deliveroo

**The blocker**

`https://deliveroo.co.uk/restaurants/bristol/bs5` returns a 404 shell saying there is no delivery. `bs5` is **not a recognised Deliveroo neighbourhood**. Only some Bristol neighbourhood URLs return 200 (e.g. `clifton`, `kingswood`).

**The workaround**

Use a valid neighbourhood URL but override the location with a **BS5 geohash**:

```text
https://deliveroo.co.uk/restaurants/bristol/clifton?geohash=gcnhtxgjcusq
```

Geohash for `51.4596, -2.5666`:

```text
gcnhtxgjcusq
```

The GraphQL response then resolves to:

```json
"location": {
  "cityName": "Bristol",
  "cityUname": "bristol",
  "neighborhoodUname": "st-judes-and-easton",
  "neighborhoodName": "St Jude's & Easton",
  "geohash": "gcnhtxgjcusq",
  "lat": 51.4596,
  "lon": -2.5666
}
```

**GraphQL discovery**

```http
POST https://api.uk.deliveroo.com/consumer/graphql/
Content-Type: application/json
x-roo-client: consumer-web-app
x-roo-country: uk
x-roo-guid: <uuid>
x-roo-session-guid: <uuid>
x-roo-sticky-guid: <uuid>
```

Query: `getHomeFeed`. The full query is in `probe2/deliveroo_payload.json` (extracted from a StackOverflow answer) and `probe2/deliveroo_menu_query.txt` (menu query, contains unresolved fragment placeholders; not directly usable).

Variables shape:

```json
{
  "location": {
    "geohash": "gcnhtxgjcusq",
    "city_uname": "bristol",
    "neighborhood_uname": "clifton",
    "postcode": "BS5"
  },
  "url": "https://deliveroo.co.uk/restaurants/bristol/clifton?geohash=gcnhtxgjcusq",
  "uuid": "<new uuid>",
  "options": {"query": "", "web_column_count": 4},
  "ui_*": ["..."],
  "fulfillment_methods": ["DELIVERY", "COLLECTION"]
}
```

- `url` is what the API actually uses to resolve location. If you use the Bristol BS5 URL, you get `LOCATION_NO_DELIVERY`. If you use a valid neighbourhood + `?geohash=`, you get BS5.
- `url: null` + BS5 location also worked, but the explicit URL is safer.
- `meta.restaurantCount` returned `{"results": 50, "location": 1517}` — 1,517 is the reported total, 50 is the page cap.
- Unique cards in one feed: **83** (50 main + carousels). This is the current coverage.

**Menu page**

For each restaurant card, follow the `links.self.href`:

```text
https://deliveroo.co.uk/menu/Bristol/st-judes-and-easton/pepes-piri-piri-stapleton-road?day=today&geohash=gcnhtxgjcusq&time=ASAP
```

- ~13.5 MB uncompressed; **~740 KB with gzip**. Always send `Accept-Encoding: gzip` and decompress.
- Data is in `<script id="__NEXT_DATA__">` at:
  ```python
  props.initialState.menuPage.menu.metas.root
  ```
- `root.restaurant` -> id, name, address, menuId, drnId.
- `root.categories` -> `[{id, name}]`, direct category map.
- `root.items` -> **all menu items** (3,877 for one Pepe's branch). This is the correct source.
- Item price: `item["price"]["fractional"] / 100` (pence -> pounds).
- `nutritionalInfo.energyFormatted`, `offerText`, `available`, `modifierGroupIds`.

**Important trap**

Do **not** try to extract names/prices from `UIMenuItemCard` or `UITallMenuItemCard` nodes in `layoutGroups`. They contain only IDs, images and descriptions; the name/price live in `metas.root.items`. The same item appears multiple times across “Featured”, “Popular” and category lists; dedupe by item ID.

**Why only 83?**

The feed is capped. To expand, you need multiple BS5 geohash cells / neighbourhood feeds (Easton, Redfield, St George, Whitehall, Lawrence Hill, Barton Hill, etc.) and union the restaurant IDs. Each feed is ~640 KB; each menu page is ~740 KB compressed. 83 menus took roughly 2 minutes with 2 workers.

**Result:** 83 venues, 36,323 menu rows, 0 errors. This is **partial**, not complete.

---

## 5. CSV build logic (`scripts/build_csv.py`)

1. Load `data/*_venues.json` and `data/*_menu_items.json`.
2. Fix Uber addresses/postcodes from `raw/uber/store-*.json` if the compact fields are empty.
3. Classify `venue_type`:
   - `grocery/shop` if name/cuisines contain groceries, convenience, supermarket, alcohol, pharmacy, tobacco, vape, newsagent, pet, florist.
   - `cafe/dessert` if name/cuisines contain cafe, coffee, bakery, patisserie, brunch, tea room, breakfast, dessert, waffle, crepe, gelato, ice cream.
   - else `restaurant`.
4. Compute `distance_from_bs5_km` from `51.4596, -2.5666` (haversine).
5. `flagship_status`:
   - `chain` if `is_chain == yes`;
   - `featured independent` if `is_featured == yes`;
   - else `independent`.
   This is a heuristic. “Flagship” was never defined precisely by the requester.
6. Format Deliveroo deal dicts into readable text (`Buy one get one free (min £0.00)`, `20% off menu (min £20.00)`, etc.).
7. Deduplicate venues by `(platform, platform_id)`.
8. Deduplicate menu rows by `(platform, platform_id, item_id, variation_id, variation_name, price_gbp, menu_category)`.
9. Price cleanup:
   - `price_gbp > 1000` -> blank + `price_note = invalid source price (placeholder)`.
   - `price_gbp == 0` -> keep + `price_note = zero or missing price in source`.
10. Write UTF-8 with BOM (`utf-8-sig`) so Excel opens it correctly.

Run:

```bash
cd "/data/data/com.termux/files/home/Restaurant scrapper"
python3 scripts/build_csv.py
```

Outputs are overwritten in `output/`.

---

## 6. Schema

### `restaurants.csv` (32 columns)

`platform, platform_id, name, brand, venue_type, address, city, postcode, latitude, longitude, distance_from_bs5_km, country, phone, website, platform_url, rating, rating_count, cuisines, price_band, delivery_fee_gbp, min_order_gbp, eta_min, eta_max, is_open, opening_hours, deals, badges, is_chain, is_featured, flagship_status, source_collected_at, coverage_notes`

### `menu_items.csv` (20 columns)

`platform, platform_id, restaurant_name, postcode, venue_type, menu_category, item_id, item_name, description, variation_id, variation_name, price_gbp, price_note, currency, is_deal_only, deal_label, calories, options_json, item_url, source_collected_at`

Notes:

- Just Eat has real variation rows (`10" Deep Pan`, `12" Thin Crust`, etc.).
- Uber/Deliveroo currently have `variation_id`/`variation_name` blank; their item price is the base item price.
- `options_json` for Just Eat contains modifier-group IDs; for Deliveroo it contains `modifier_group_count`; for Uber it is blank.
- `calories` is normalized to a string like `231 kcal` where available.

---

## 7. Data quality and known issues

1. **Not complete.** 1,031 venues is not “every restaurant in BS5”. It is every venue the three feeds returned on this pass, minus Deliveroo’s cap.
2. **Deliveroo is 83 / ~1,517.** This is the main gap.
3. **Other platforms are absent.** No Foodhub, ChefOnline, OrderYOYO, Bigfoodie, etc.
4. **Websites are sparse (154).** Only Just Eat exposes a usable domain, usually via the description/allergen URL. Uber and Deliveroo do not expose websites. Do not invent them.
5. **29,385 zero-price rows.** Mostly free options, deposits, or items priced through modifiers. They are flagged; do not average them as £0.
6. **One invalid £21m price** was blanked (Just Eat, Dr Pepper Cream Soda).
7. **4 BA postcodes / 43 venues > 6 km** from BS5 centre. The Uber feed returned Bath/Yate venues. They are marked by distance; filter if strict.
8. **Duplicate restaurants across platforms.** The same physical shop can appear on Just Eat and Uber Eats with different IDs. There is no cross-platform dedupe yet.
9. **`is_chain` is a heuristic.** It compares brand to name; it is not a verified corporate parent.
10. **`flagship_status` is a heuristic**, not a platform field.
11. **`delivery_fee_gbp` is often blank**, especially Uber/Deliveroo; min order is often blank for Uber.
12. **`opening_hours`** is sparse for Deliveroo and inconsistent between platforms.
13. **Phone numbers** are business numbers where exposed. Just Eat’s `AllergenPhoneNumber` is sometimes `"null"`; it is cleaned but may be missing.
14. **Menu data changes.** Prices/deals are a snapshot at `source_collected_at`.
15. **Categories** are platform-specific and not normalized into a common taxonomy.

---

## 8. What to do next

### Priority 1 — expand Deliveroo

- Generate a grid of BS5 geohashes (Easton, Redfield, St George, Whitehall, Lawrence Hill, Barton Hill, etc.).
- For each, call the `getHomeFeed` GraphQL query with a valid neighbourhood URL + `?geohash=`.
- Union restaurant IDs; track which geohash found each venue.
- Fetch only new menu pages. 740 KB compressed each, 2 workers.
- Target: several hundred unique Deliveroo venues, not 83.
- Watch for `LOCATION_NO_DELIVERY`; that means the URL/geohash combination failed.
- If the feed cap remains, investigate the `getSearchResults` / `getMenuPage` GraphQL operations, or use the `paginationNextCursor` / `paginationHasMore` fields in `metas.root` (currently present but unused).

### Priority 2 — add other platforms

Likely candidates:

- Foodhub (`foodhub.co.uk`)
- ChefOnline (`chefonline.co.uk`)
- OrderYOYO (`orderyoyo.com`)
- Bigfoodie (`bigfoodie.co.uk`)
- Local directory/ordering sites used by independent BS5 takeaways.

Approach: find the public postcode search, then the JSON/GraphQL behind it. Do not render pages if a JSON endpoint exists.

### Priority 3 — website enrichment

- Google Places / Bing / OSM Nominatim / Yell, matched by name + postcode + phone.
- Store `website_source` and `website_confidence` if you add it.
- Do not guess domains.

### Priority 4 — cross-platform dedupe / chain grouping

- Normalize name, address, postcode, phone.
- Group by brand/parent chain.
- Add `physical_venue_id` shared across platforms.
- This is necessary before any “number of unique restaurants in BS5” claim.

### Priority 5 — strict BS5 filter

Create a view/CSV with:

```python
distance_from_bs5_km <= 5   # or postcode startswith BS5
```

Keep the full file as the delivery-area dataset; do not silently drop far venues.

---

## 9. Operational gotchas / lessons

- **`/tmp` is not writable.** Use workspace paths. `curl: (23)` was caused by this, not by the remote server.
- **No `requests`.** Use `urllib.request`; remember gzip decompression.
- **Send a real browser UA and `Accept-Language: en-GB`.**
- **Just Eat CDN path has no `/uk/` segment.**
- **Just Eat BFF is Cloudflare-blocked.** Don’t retry it in a loop.
- **Uber `uev2.loc` must be URL-encoded JSON.** Raw JSON gives USD/empty.
- **Uber pagination uses `meta.offset`, not item count.**
- **Uber store HTML is challenged.** Use `getStoreV1`.
- **Deliveroo `bs5` is not a neighbourhood.** Use `?geohash=`.
- **Deliveroo menu name/price is in `metas.root.items`, not `UIMenuItemCard`.**
- **Deliveroo menu pages are 13.5 MB raw / 740 KB gzip.** Use gzip.
- **Don’t parse a 5 MB Next.js page for one field if a 12 KB manifest exists.**
- **Background jobs:** the long collectors were run with `run_in_background=true`. Check with `job_output`, not by sleeping in a loop.
- **CSV is UTF-8 BOM.** Excel-friendly; Python `csv.DictReader` needs `encoding='utf-8-sig'`.
- **File sizes:** `output/menu_items.csv` is ~203 MB. Do not open it in a phone text editor. Use `menu_items_sample.csv` or SQLite/DuckDB for analysis.

---

## 10. Rebuild commands

From the workspace:

```bash
cd "/data/data/com.termux/files/home/Restaurant scrapper"

# 1. Just Eat (uses probe/2.out as the cached listing; delete raw/justeat to refetch)
python3 scripts/justeat_collect.py

# 2. Uber Eats (uses raw/uber cache; delete raw/uber to refetch feeds/stores)
python3 scripts/uber_collect.py

# 3. Deliveroo (requires probe2/dr-clifton+gh.json for the current feed cards)
python3 scripts/deliveroo_collect.py

# 4. Merge/normalise
python3 scripts/build_csv.py

# 5. Check
cat output/summary.json
cat output/coverage.csv
```

To start completely fresh:

```bash
rm -rf raw data output
mkdir -p raw data output
# then re-run the collectors; Just Eat also needs a fresh probe/2.out or a modified parse_listing()
```

**Caveat:** `justeat_collect.py` currently reads the listing from `probe/2.out`, not from the network. If that file is deleted, update `parse_listing()` to fetch `https://www.just-eat.co.uk/area/bs5` and extract `__NEXT_DATA__`.

---

## 11. Legal / ethical notes

- The endpoints used are the platforms’ **internal public web endpoints**, not licensed APIs. They are free to call but not authorised for bulk scraping or redistribution.
- Platform terms generally prohibit scraping. This dataset was assembled for local market research.
- Restaurant names, menus, prices and logos belong to the restaurants/platforms.
- Before commercial use, redistribution, or publishing, review each platform’s terms and consider an official partner/data agreement.
- Do not include personal data. The dataset contains business phone numbers and business addresses only.
- Do not attempt to bypass CAPTCHAs, bot challenges, authentication, or paywalls. If a public endpoint blocks, record the gap and move on.

---

## 12. Handover checklist

- [x] Just Eat discovery + menus collected (552 / 357,143).
- [x] Uber Eats discovery + menus collected (396 / 27,967).
- [x] Deliveroo discovery + menus partially collected (83 / 36,323).
- [x] Normalised `restaurants.csv`, `menu_items.csv`, `coverage.csv`, `summary.json`.
- [x] Data dictionary and caveats in `output/README.md`.
- [ ] Deliveroo full sweep (~1,517 reported).
- [ ] Other UK platforms.
- [ ] Website enrichment.
- [ ] Cross-platform dedupe.
- [ ] Strict BS5 view.
