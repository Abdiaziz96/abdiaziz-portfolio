# PLAYBOOK — what works, what fails, and how to self-heal

Read this before touching the BS5 project. Append to it before ending a session.
The rule is simple: **a fact learned twice belongs here, and a failure is worth as
much as a success** — a recorded dead end is one call not repeated next time.

Statuses used below: **verified** (reproduced on the handset), **disproved**
(tried, failed, reason known), **open** (unresolved, next probe named).

---

## 1. The self-heal loop

1. **Write the success condition as a value, not a status code.**
   "fee fields in the printed sample", not "HTTP 200". Half the failures in this
   project were 200s carrying nulls.
2. **Probe small first.** 1–5 items. The Uber 5-store gate from the laptop was
   correct and saved a 396-request run from producing garbage.
3. **Classify the failure before trying again** (§2). The right next move depends
   entirely on the class; retrying inside the wrong class wastes calls.
4. **One alternative per failure class, then record.** If the alternative also
   fails, write it down as disproved and stop.
5. **Never repeat a failing call in a loop.** Endpoints that say no keep saying no
   (Cloudflare, 403, 422).
6. **Record in the same turn**, including the path that failed and why.

---

## 2. Symptom → meaning → next move

| Symptom | What it actually means | Next move |
|---|---|---|
| `HTTP 200` but the fields you wanted are `null` | endpoint omitted them for this context (anonymous, wrong address, wrong dining mode) | look for another surface that carries them; do **not** retry the same call |
| `422 {"errors":[{"message":"Try again in a moment"}]}` | Deliveroo resolver rejected the **shape** of the query — not a rate limit, not a temporary outage | take a known-good operation body and extend it (§3.2) |
| `HTTP 403` | session/cookie combination rejected | abandon the cookie route, stay anonymous |
| `TRANSPORT` in a DSH session log | provider network layer failed (socket/DNS/reset) | check `~/dsh-web.log`; real timeouts are `TIMEOUT`, not `TRANSPORT` (§4) |
| `curl: (23)` / `Permission denied` writing `/tmp` | `/tmp` is not writable on this phone | write inside the workspace |
| a CSV column is empty for every row | collector dict key ≠ CSV column name | check both sides (§5.1) |
| HTML probe file ~478 KB from Deliveroo | it is a "no delivery here" shell, not data | only neighbourhoods that return ~2.4 MB are real |
| `probe2/deliveroo_menu_query.txt` | query with unresolved fragment placeholders | unusable as-is; don't try to run it |

---

## 3. Verified techniques (exact recipes)

### 3.1 Deliveroo GraphQL is introspectable
**verified 2026-12-10.** The consumer endpoint accepts ad-hoc queries and
introspection:

```
POST https://api.uk.deliveroo.com/consumer/graphql/
headers: x-roo-client: consumer-web-app, x-roo-country: uk,
         x-roo-guid / x-roo-session-guid / x-roo-sticky-guid (fresh uuid4 each)
```

```graphql
{ __typename }                                   # -> {"data":{"__typename":"Query"}}
{ __type(name:"Restaurant") { fields { name } } } # lists delivery_fee, minimum_order_value…
```

`Query` root fields: `search`, `text_search`, `home_map_view`, `favourites`,
`fulfillment_times`, `similar_partners_carousel`, `get_order_rating_view`.
**There is no `restaurant(id:)` root** — that is why a hand-written one-off query
is wasted effort.

### 3.2 The fragment-extension trick (how the fee was actually recovered)
**verified.** Build the request from the known-good `getHomeFeed` body and inject
extra fields into the existing selection — do not write a fresh query:

```python
q = json.load(open('probe2/deliveroo_payload.json'))['query']
needle = 'fragment uiTargetRestaurant on UITargetRestaurant {\n    restaurant {\n      id\n      name\n'
add = ('      delivery_fee { formatted fractional }\n'
       '      minimum_order_value { formatted fractional }\n'
       '      delivery_time { text }\n'
       '      distance_meters\n')
q2 = q.replace(needle, needle + add, 1)
```

Result: `200`, and cards carry `£1.29 / £10.00 / 20 min / 1435.5 m`.
Saved at `probe2/deliveroo_store_query.json`; runner is
`scripts/deliveroo_store_fees.py`.

**Why not a custom query:** a minimal `search(...)` selection returns **422**
(§2). The resolver validates the operation shape against what the web app sends.

### 3.3 Geohash sweep — discovery past the per-cell cap
**verified.** The BS5 home feed caps at ~80 cards per location cell. Each cell is
a different restaurant set, so union them:

- one valid neighbourhood URL (e.g. `clifton`) + `?geohash=<cell>` is enough —
  `bs5` is not a Deliveroo neighbourhood;
- 18 cells → **212 unique venues**, 83 → 212;
- cells saturate: new venues per cell fell from 71 to 1. More cells is a weak
  lever from here; `text_search` paging is the next one.

`scripts/deliveroo_geohash.py` (includes a dependency-free geohash encoder, and
caches every response under `raw/deliveroo_geohash/`).

### 3.4 Deliveroo menus
**verified.** The menu page is 13.5 MB raw / ~740 KB gzip. `__NEXT_DATA__` →
`props.initialState.menuPage.menu.metas.root`; items live in `root.items`
(`price.fractional` is pence). **Fees are not in the menu page** — only offer
thresholds like "£0.00 delivery fee over £10.00" (`offer.progressBar…`), which are
not the fee and not the shop minimum. 175 new menus → 73,038 rows, 0 errors,
~145 items/venue.

### 3.5 Uber Eats — what the public API will and will not give
**verified.**
- `getFeedV1` / `getStoreV1` work anonymously with `uev2.loc` (URL-encoded JSON)
  and `x-csrf-token: x`. The site's own `fetch-meta` block ships that same `x`,
  so the placeholder is correct, not a bug.
- Delivery fee appears in **FARE badges only**: `meta[].badgeData.fare.deliveryFee`.
  It is **not** in `meta[].text` (the old collector read the wrong field).
- Only **19 of 396** stores expose a fee. Everything else is `null`.
- Adding the real browser cookie jar (`jwt-session`, `__cf_bm`) → **403**.
- The store HTML page loads from the phone (200, 849 KB, no challenge) but has
  no numeric fee either.
- **Conclusion: Uber fees need an authenticated app session. Permanent gap for
  this project.** Do not spend another session on it unless credentials appear.

### 3.6 DSH failure forensics
**verified.** Session logs are
`~/.dsh/sessions/<workspace-slug>/session-<uuid>/session.v4.jsonl.zstd`.
Decompress with `zstdcat` (no `zstandard` module installed):

```bash
zstdcat ~/.dsh/sessions/*/session-*/session.v4.jsonl.zstd > ws.jsonl
```

Read events `turn/end`, `llm/retry`, `assistant/attempt`. `TRANSPORT` = network
to the provider failed; `TIMEOUT` would be "stream idle timeout". Correlate with
`~/dsh-web.log`: repeated `model listing … timed out after 5000 ms` against
`api.deepseek.com` means the phone's link is flaky, not that DSH is broken. The
`dsh web` process uptime (`ps -o etime= -p <pid>`) rules out a restart.

---

## 4. Claims from the laptop — verdicts

| Claim | Verdict |
|---|---|
| "The handset has the app session, so `getStoreV1` returns fees there" | **Disproved.** Handset calls return `fareBadge: null` for real stores; browser-session route 403. |
| "Delivery fees: 515, all Just Eat" | **Disproved.** `build_csv.py` was dropping every fee (§5.1). Real Just Eat count: 504. |
| "Deliveroo publishes the fee on the store page" | **Disproved for the public page** — only offer thresholds. The fee exists in the GraphQL feed once the fragment is extended (§3.2). |
| "`tools/fetch_uber_fees.py` exists, push and run it" | **Disproved.** Not present on the handset; wrote `scripts/fetch_uber_fees.py`. |
| "A store-detail GraphQL operation must be captured in DevTools" | **Disproved.** Introspection + fragment extension made it unnecessary. |
| "Uber pagination uses `meta.offset`, not item count" | **Verified** (earlier session; matches the code). |
| "Deliveroo menu name/price is in `metas.root.items`, not `UIMenuItemCard`" | **Verified** (109,796 rows parsed that way). |
| "adbd `>` on the phone runs as shell user → Permission denied on Termux data" | **Verified**; the working write path is `adb shell 'run-as com.termux sh'` fed a script, base64 for bytes. |

---

## 5. Invariants after every build (`scripts/verify_dataset.py`)

### 5.1 The bug class that keeps biting: key names
Collectors write `delivery_fee` / `min_order`; the CSV columns are
`delivery_fee_gbp` / `min_order_gbp`. Any new field must be checked on both sides,
and the verifier must assert the CSV is non-empty where the data is non-empty.
This exact mismatch silently emptied every fee column once.

### 5.2 Checks the verifier enforces
- both CSVs parse; `restaurants.csv` has the 32 expected columns, `menu_items.csv` 20;
- `summary.json` totals equal the actual CSV row counts;
- per-platform venue counts equal the counts in `data/*_venues.json`;
- no duplicate `(platform, platform_id)`;
- every menu row's `platform_id` exists in `restaurants.csv`;
- fee/min-order columns non-empty for the platforms known to have them
  (Just Eat fees, Deliveroo fees) — hard failure, because this is the regression
  that already happened once;
- zero-price rows only where `price_note` says so.

Run: `python3 scripts/verify_dataset.py` → exits non-zero on any failure.

---

## 6. Baseline (2026-12-10 22:30) — use to detect drift

| Metric | Value |
|---|---|
| Venues | 1,206 — Just Eat 552 · Uber Eats 396 · Deliveroo 258 |
| Menu rows | 494,906 — 357,143 · 27,967 · 109,796 |
| Delivery fees | 711 — 504 · 17 · 190 |
| Minimum orders | 309 — 119 · 0 · 190 |
| BS5-located | 168 · cafés 200 · deals 736 · websites 154 · phones 1,097 |
| Zero-price rows | 58,906 · invalid placeholder 1 |

Deliveroo fee union: 206 venues (£0.29–£4.48); 68 collected venues never appeared
as fee-bearing cards.

---

## 7. Open probes (each one line, with the reason it is next)

1. `text_search` cursor paging on Deliveroo — the only lever likely to beat ~206/1,500.
2. 68 Deliveroo venues without a fee: try `home_map_view` (root exists, return type
   not introspectable) before adding more geohash cells.
3. Cross-platform dedupe (same shop on Just Eat + Uber with different ids) — the
   precondition for any "unique restaurants in BS5" claim.
4. Other UK platforms: Foodhub, ChefOnline, OrderYOYO — no work started.
5. Uber fees: closed unless an authenticated session becomes available.

---

## 8. Phone ↔ laptop transfer (what actually works)

```powershell
$adb = '.\tools\platform-tools\adb.exe'
$base = '/data/data/com.termux/files/home'
# stage on the phone first; the folder name has a space, so let the remote glob expand
& $adb shell "run-as com.termux sh -c 'cp $base/Restaurant*scrapper/DATA/FILE $base/phoneout/'"
# pull raw bytes: PowerShell string piping corrupts them
& cmd /c "`"$adb`" exec-out run-as com.termux cat $base/phoneout/FILE > local.json"
```

- Write into the project by piping a script into `run-as com.termux sh`; base64
  the payload so quoting/encoding never bites.
- Give every staged file a **distinct** name: `data/uber/fees.json` and
  `data/deliveroo/fees.json` both basename to `fees.json` and one silently
  overwrote the other in `phoneout/`. Stage as `uber-fees.json` /
  `deliveroo-fees.json`.
- Verify with `sha256sum` on the phone and compare after the pull.
