#!/usr/bin/env python3
"""
Collect Uber Eats stores delivering to BS5 (Bristol) and their menus.
Uses the public web JSON endpoints with a BS5 lat/lng cookie.
Cached raw responses under raw/uber/.
"""
import csv, gzip, json, os, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'raw', 'uber')
DATA = os.path.join(ROOT, 'data')
os.makedirs(RAW, exist_ok=True)
os.makedirs(DATA, exist_ok=True)

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
LAT, LNG = 51.4596, -2.5666  # BS5 centre (Easton/Redfield)
LOC_COOKIE = urllib.parse.quote(json.dumps({'latitude': LAT, 'longitude': LNG}), safe='')
NOW = datetime.now(timezone.utc).isoformat(timespec='seconds')
BASE = 'https://www.ubereats.com'


def http_json(url, payload, timeout=60, retries=4, cache_path=None):
    if cache_path and os.path.exists(cache_path) and os.path.getsize(cache_path) > 100:
        try:
            with open(cache_path, encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    last = None
    body = json.dumps(payload).encode()
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, data=body, headers={
                'User-Agent': UA,
                'Accept': 'application/json',
                'Accept-Language': 'en-GB,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate',
                'Content-Type': 'application/json',
                'Origin': BASE,
                'Referer': BASE + '/gb/feed',
                'x-csrf-token': 'x',
                'x-uber-client-gitref': '760f5d6e',
                'Cookie': f'uev2.loc={LOC_COOKIE}',
            }, method='POST')
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                if r.headers.get('Content-Encoding', '').lower() == 'gzip':
                    raw = gzip.decompress(raw)
                if r.status != 200:
                    raise RuntimeError(f'HTTP {r.status}')
                d = json.loads(raw)
                if cache_path:
                    tmp = cache_path + '.tmp'
                    with open(tmp, 'wb') as f:
                        f.write(raw)
                    os.replace(tmp, cache_path)
                return d
        except Exception as e:
            last = e
            time.sleep(2.0 * (attempt + 1))
    raise last


def collect_feed():
    all_items = []
    offset = 0
    page = 0
    while True:
        payload = {} if offset == 0 else {'pageInfo': {'offset': offset, 'pageSize': 80}}
        cache = os.path.join(RAW, f'feed-{offset:04d}.json')
        d = http_json(f'{BASE}/_p/api/getFeedV1?localeCode=en-GB', payload, cache_path=cache)
        data = d.get('data') or {}
        items = data.get('feedItems') or []
        all_items.extend(items)
        meta = data.get('meta') or {}
        page += 1
        print(f'feed page={page} offset={offset} items={len(items)} next={meta.get("offset")} hasMore={meta.get("hasMore")}', flush=True)
        if not meta.get('hasMore'):
            break
        new_offset = meta.get('offset')
        if not new_offset or new_offset <= offset:
            break
        offset = new_offset
        if page >= 20:
            break
    with open(os.path.join(RAW, 'feed-all.json'), 'w', encoding='utf-8') as f:
        json.dump(all_items, f, ensure_ascii=False)
    return all_items


def walk_stores(obj, out, feed_meta):
    if isinstance(obj, dict):
        # A store card has storeUuid + a title object
        if isinstance(obj.get('storeUuid'), str) and isinstance(obj.get('title'), dict):
            uuid = obj['storeUuid']
            title = (obj.get('title') or {}).get('text', '')
            if uuid not in out:
                out[uuid] = obj
                feed_meta[uuid] = {
                    'actionUrl': obj.get('actionUrl', ''),
                    'signposts': obj.get('signposts') or [],
                    'meta': obj.get('meta') or [],
                    'rating': obj.get('rating') or {},
                    'mapMarker': obj.get('mapMarker') or {},
                    'tracking': obj.get('tracking') or {},
                }
        for v in obj.values():
            walk_stores(v, out, feed_meta)
    elif isinstance(obj, list):
        for v in obj:
            walk_stores(v, out, feed_meta)


def collect_stores(feed_items):
    out, feed_meta = {}, {}
    walk_stores(feed_items, out, feed_meta)
    print(f'unique feed store cards: {len(out)}', flush=True)
    return out, feed_meta


def store_api(uuid):
    payload = {'storeUuid': uuid, 'diningMode': 'DELIVERY', 'time': {'asap': True}, 'cbType': 'EATER_ENDORSED'}
    cache = os.path.join(RAW, f'store-{uuid}.json')
    return http_json(f'{BASE}/_p/api/getStoreV1?localeCode=en-GB', payload,
                     cache_path=cache, retries=3)


def price_gbp(tagline, cents):
    if isinstance(cents, (int, float)):
        return round(cents / 100.0, 2)
    m = re.search(r'£\s*([0-9]+(?:\.[0-9]{1,2})?)', str(tagline or ''))
    return float(m.group(1)) if m else ''


def text_of(x):
    if isinstance(x, str):
        return x
    if isinstance(x, dict):
        return x.get('text', '') or ''
    return ''


def item_badges(it):
    out = []
    for e in it.get('imageOverlayElements') or []:
        try:
            tags = e['element']['payload']['tagsPayload']['tags']
            for t in tags:
                if t.get('text'):
                    out.append(t['text'])
        except Exception:
            pass
    return ', '.join(dict.fromkeys(out))


def extract_menu(store):
    sections = store.get('catalogSectionsMap') or {}
    rows = {}
    cat_seen = set()
    for key, payloads in sections.items():
        if not isinstance(payloads, list):
            continue
        for p in payloads:
            pl = p.get('payload') or {}
            sp = pl.get('standardItemsPayload') or {}
            title = text_of(sp.get('title') or pl.get('title') or {})
            items = sp.get('catalogItems') or []
            for it in items:
                uid = it.get('uuid') or it.get('id')
                if not uid:
                    continue
                cat = title or 'Menu'
                price = price_gbp(it.get('priceTagline'), it.get('price'))
                if uid in rows:
                    # Prefer a real menu category over the generic featured section
                    if rows[uid]['menu_category'] in ('Featured items', 'Featured', '') and cat not in ('Featured items', 'Featured'):
                        rows[uid]['menu_category'] = cat
                    continue
                promo = it.get('itemPromotion') or {}
                deal = ''
                if promo:
                    deal = json.dumps(promo, ensure_ascii=False)
                elif it.get('promoInfo'):
                    deal = json.dumps(it.get('promoInfo'), ensure_ascii=False)
                rows[uid] = {
                    'menu_category': cat,
                    'item_id': uid,
                    'item_name': (it.get('title') or '').strip(),
                    'description': (it.get('itemDescription') or '').strip(),
                    'price': price,
                    'currency': 'GBP',
                    'calories': (it.get('priceTagline') or {}).get('text', ''),
                    'is_deal_only': 'yes' if promo else 'no',
                    'deal_label': deal,
                    'badges': item_badges(it),
                    'is_sold_out': 'yes' if it.get('isSoldOut') else 'no',
                    'has_customizations': 'yes' if it.get('hasCustomizations') else 'no',
                    'image_url': it.get('imageUrl', ''),
                }
                cat_seen.add(cat)
    return list(rows.values()), sorted(cat_seen)


def hours_text(store):
    out = []
    for h in store.get('hours') or []:
        days = h.get('dayRange', '')
        segs = []
        for s in h.get('sectionHours') or []:
            a, b = s.get('startTime'), s.get('endTime')
            if isinstance(a, int) and isinstance(b, int):
                segs.append(f'{a//60:02d}:{a%60:02d}-{b//60:02d}:{b%60:02d}')
        if segs:
            out.append(f'{days}: ' + ', '.join(segs))
    return ' | '.join(out)


def parse_store(uuid, feed, feed_meta):
    d = store_api(uuid).get('data') or {}
    loc = d.get('location') or {}
    slug = d.get('slug') or ''
    url = f'{BASE}/gb/store/{slug}/{uuid}?diningMode=DELIVERY' if slug else ''
    fm = feed_meta.get(uuid) or {}
    fm_meta = fm.get('meta') or []
    # Feed FARE badge carries the fee in badgeData.fare.deliveryFee ("£0.99
    # Delivery Fee"), not in a plain "text" field. Store payloads repeat it in
    # fareBadge.text; both are empty for stores whose fee is only quoted after
    # an address/authenticated session.
    fee_text = ''
    for m in fm_meta:
        if m.get('badgeType') == 'FARE':
            fare = (m.get('badgeData') or {}).get('fare') or {}
            fee_text = fare.get('deliveryFee') or m.get('text', '') or ''
    if not fee_text:
        fee_text = (d.get('fareBadge') or {}).get('text', '') or ''
    fee = ''
    m = re.search(r'£\s*([0-9]+(?:\.[0-9]{1,2})?)', fee_text)
    if m:
        fee = float(m.group(1))
    eta_min = eta_max = ''
    et = ((fm.get('tracking') or {}).get('storePayload') or {}).get('etdInfo') or {}
    rng = et.get('dropoffETARange') or {}
    if rng:
        eta_min, eta_max = rng.get('min', ''), rng.get('max', '')
    else:
        m2 = re.search(r'(\d+)\s*(?:–|-|to)\s*(\d+)', (d.get('etaRange') or {}).get('text', ''))
        if m2:
            eta_min, eta_max = m2.group(1), m2.group(2)
    signposts = '; '.join((s.get('text') or '').strip() for s in (fm.get('signposts') or []) if s.get('text'))
    promo = d.get('promotion') or d.get('suggestedPromotion') or {}
    if isinstance(promo, dict):
        promo_text = promo.get('text', '') or ''
    else:
        promo_text = str(promo)
    deals = '; '.join(x for x in [signposts, promo_text] if x)
    cuisines = d.get('cuisineList') or [c for c in (d.get('categories') or []) if c not in ('£', '££', '£££')]
    rating = d.get('rating') or {}
    rating_val = rating.get('ratingValue', (fm.get('rating') or {}).get('text', ''))
    rating_count = rating.get('reviewCount', '')
    if not rating_count:
        m3 = re.search(r'\(([^)]+)\)', (fm.get('rating') or {}).get('accessibilityText', ''))
        rating_count = m3.group(1) if m3 else ''
    lat = loc.get('latitude')
    lng = loc.get('longitude')
    if lat is None:
        mm = fm.get('mapMarker') or {}
        lat, lng = mm.get('latitude'), mm.get('longitude')
    parent = d.get('parentChain') or {}
    brand = parent.get('name') or ''
    menu_rows, cats = extract_menu(d)
    venue = {
        'platform': 'Uber Eats',
        'platform_id': uuid,
        'name': d.get('title') or text_of((feed or {}).get('title')) or '',
        'brand': brand,
        'address': loc.get('streetAddress') or loc.get('address') or '',
        'city': loc.get('city') or '',
        'postcode': loc.get('postalCode') or '',
        'latitude': lat if lat is not None else '',
        'longitude': lng if lng is not None else '',
        'country': loc.get('country') or 'GB',
        'phone': d.get('phoneNumber') or '',
        'website': '',
        'platform_url': url,
        'rating': rating_val,
        'rating_count': rating_count,
        'cuisines': ', '.join(cuisines),
        'price_band': d.get('priceBucket') or '',
        'delivery_fee': fee,
        'min_order': '',
        'eta_min': eta_min,
        'eta_max': eta_max,
        'is_open': 'yes' if d.get('isOpen') else 'no',
        'opening_hours': hours_text(d),
        'deals': deals,
        'badges': ', '.join(dict.fromkeys([b for b in [
            ((fm.get('tracking') or {}).get('storePayload') or {}).get('storeAvailablityState', ''),
        ] if b])),
        'is_chain': 'yes' if brand else 'no',
        'is_featured': 'yes' if (deals or d.get('featuredItemsSections')) else 'no',
        'source_collected_at': NOW,
        'coverage_notes': f'menu sections: {len(cats)}',
    }
    out = []
    for r in menu_rows:
        r.update({
            'platform': 'Uber Eats',
            'platform_id': uuid,
            'restaurant_name': venue['name'],
            'postcode': venue['postcode'],
            'item_url': url,
            'source_collected_at': NOW,
        })
        out.append(r)
    return venue, out


def main():
    limit = None
    if '--limit' in sys.argv:
        limit = int(sys.argv[sys.argv.index('--limit') + 1])
    feed_items = collect_feed()
    cards, feed_meta = collect_stores(feed_items)
    uuids = list(cards.keys())
    if limit:
        uuids = uuids[:limit]
    print(f'fetching store detail/menu for {len(uuids)} stores', flush=True)
    venues, rows, errors = [], [], []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(parse_store, u, cards.get(u), feed_meta): u for u in uuids}
        for i, fut in enumerate(as_completed(futs), 1):
            u = futs[fut]
            try:
                v, rs = fut.result()
                venues.append(v)
                rows.extend(rs)
            except Exception as e:
                errors.append({'uuid': u, 'error': repr(e)})
            if i % 10 == 0:
                print(f'[{i}/{len(uuids)}] venues={len(venues)} rows={len(rows)} errors={len(errors)}', flush=True)
    venues.sort(key=lambda x: (x.get('postcode') or '', x.get('name') or ''))
    with open(os.path.join(DATA, 'ubereats_venues.json'), 'w', encoding='utf-8') as f:
        json.dump(venues, f, ensure_ascii=False, indent=1)
    with open(os.path.join(DATA, 'ubereats_menu_items.json'), 'w', encoding='utf-8') as f:
        json.dump(rows, f, ensure_ascii=False)
    with open(os.path.join(DATA, 'ubereats_errors.json'), 'w', encoding='utf-8') as f:
        json.dump(errors, f, ensure_ascii=False, indent=1)
    print(json.dumps({'venues': len(venues), 'menu_rows': len(rows), 'errors': len(errors)}))
    if errors:
        print('first errors', errors[:3])


if __name__ == '__main__':
    main()
