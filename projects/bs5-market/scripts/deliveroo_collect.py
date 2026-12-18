#!/usr/bin/env python3
"""
Collect Deliveroo restaurants delivering to BS5 and their menus.
Uses Deliveroo's public consumer GraphQL feed for discovery and the public
menu page's embedded JSON for menu/prices. No login, no paid API.
"""
import gzip, json, os, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'raw', 'deliveroo')
DATA = os.path.join(ROOT, 'data')
os.makedirs(RAW, exist_ok=True)
os.makedirs(DATA, exist_ok=True)
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
NOW = datetime.now(timezone.utc).isoformat(timespec='seconds')
FEED = os.path.join(ROOT, 'probe2', 'dr-clifton+gh.json')
BASE = 'https://deliveroo.co.uk'


def http_get(url, timeout=90, retries=3):
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={
                'User-Agent': UA,
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-GB,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate',
                'Referer': BASE + '/restaurants/bristol/st-judes-and-easton',
            })
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
                if r.headers.get('Content-Encoding', '').lower() == 'gzip':
                    body = gzip.decompress(body)
                return body
        except Exception as e:
            last = e
            time.sleep(2 * (attempt + 1))
    raise last


def load_feed_cards():
    d = json.load(open(FEED, encoding='utf-8'))
    res = d['data']['results']
    cards = {}
    def walk(x):
        if isinstance(x, dict):
            if x.get('typeName') == 'UITargetRestaurant':
                r = x.get('restaurant') or {}
                rid = r.get('id')
                if rid:
                    cards.setdefault(rid, {'id': rid, 'name': r.get('name', ''),
                                           'href': ((r.get('links') or {}).get('self') or {}).get('href', '')})
            if x.get('typeName') == 'UICard':
                tgt = x.get('target') or {}
                if tgt.get('typeName') == 'UITargetRestaurant':
                    r = tgt.get('restaurant') or {}
                    rid = r.get('id')
                    if rid:
                        cards.setdefault(rid, {'id': rid, 'name': r.get('name', ''),
                                               'href': ((r.get('links') or {}).get('self') or {}).get('href', ''),
                                               'contentDescription': x.get('contentDescription', ''),
                                               'uiContent': x.get('uiContent')})
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    walk(res)
    return list(cards.values())


PC_RE = re.compile(r'\b([A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2})\b', re.I)


def parse_menu_page(card):
    url = BASE + card['href']
    body = http_get(url)
    s = body.decode('utf-8', errors='replace')
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', s, re.S)
    if not m:
        raise RuntimeError('no __NEXT_DATA__')
    d = json.loads(m.group(1))
    menu = d['props']['initialState']['menuPage']['menu']
    root = menu['metas']['root']
    rest = root.get('restaurant') or {}
    addr = ((rest.get('location') or {}).get('address') or {})
    addr1 = addr.get('address1') or ''
    pc = addr.get('postCode') or ''
    if not pc:
        pm = PC_RE.search(addr1)
        if pm: pc = pm.group(1).upper().replace(' ', '')
    cats = {c.get('id'): c.get('name') for c in root.get('categories') or []}
    items = []
    for it in root.get('items') or []:
        price = it.get('price') or {}
        frac = price.get('fractional')
        if frac is None:
            continue
        items.append({
            'item_id': str(it.get('id') or ''),
            'item_name': it.get('name') or '',
            'description': it.get('description') or '',
            'menu_category': cats.get(it.get('categoryId')) or 'Uncategorised',
            'price': round(frac / 100.0, 2),
            'currency': price.get('code') or 'GBP',
            'calories': ((it.get('nutritionalInfo') or {}).get('energyFormatted') or ''),
            'is_deal_only': 'yes' if (it.get('offerText') or it.get('priceDiscounted')) else 'no',
            'deal_label': it.get('offerText') or '',
            'available': 'yes' if it.get('available') else 'no',
            'options_count': len(it.get('modifierGroupIds') or []),
            'image_url': ((it.get('image') or {}).get('url') or ''),
        })
    cd = card.get('contentDescription', '')
    rm = re.search(r'Rated\s+([0-9.]+)\s+from\s+([0-9+]+)', cd)
    em = re.search(r'Delivers at\s+(\d+)', cd)
    dm = re.search(r'\.\s*([0-9.]+)\s*mi\.', cd)
    rating = rm.group(1) if rm else ''
    rating_count = rm.group(2) if rm else ''
    eta = em.group(1) if em else ''
    distance = dm.group(1) if dm else ''
    # phone often appears in menu content cards as "Call ... on +44..."
    phone = ''
    for pm in re.finditer(r'Call .{0,100}? on (\+?[0-9 ]{8,})', s):
        phone = pm.group(1).strip()
        break
    offer = root.get('offer') or {}
    offers = offer.get('offers') or []
    deal_text = '; '.join(str(o) for o in offers)
    venue = {
        'platform': 'Deliveroo',
        'platform_id': str(rest.get('id') or card['id']),
        'name': rest.get('name') or card['name'],
        'brand': '',
        'address': addr1,
        'city': addr.get('city') or '',
        'postcode': pc,
        'latitude': '',
        'longitude': '',
        'country': addr.get('country') or 'GB',
        'phone': phone,
        'website': '',
        'platform_url': url,
        'rating': rating,
        'rating_count': rating_count,
        'cuisines': '',
        'price_band': '',
        'delivery_fee': '',
        'min_order': '',
        'eta_min': eta,
        'eta_max': eta,
        'is_open': 'no' if rest.get('menuDisabled') else 'yes',
        'opening_hours': '',
        'deals': deal_text,
        'badges': f'distance_mi={distance}' if distance else '',
        'is_chain': 'no',
        'is_featured': 'yes' if deal_text else 'no',
        'source_collected_at': NOW,
        'coverage_notes': f'deliveroo menu page; items={len(items)}',
    }
    for it in items:
        it.update({'platform': 'Deliveroo', 'platform_id': venue['platform_id'],
                   'restaurant_name': venue['name'], 'postcode': venue['postcode'],
                   'item_url': url, 'source_collected_at': NOW})
    return venue, items


def main():
    cards = load_feed_cards()
    print('feed cards', len(cards), flush=True)
    venues, rows, errors = [], [], []
    with ThreadPoolExecutor(max_workers=2) as ex:
        futs = {ex.submit(parse_menu_page, c): c for c in cards}
        for i, fut in enumerate(as_completed(futs), 1):
            c = futs[fut]
            try:
                v, rs = fut.result()
                venues.append(v); rows.extend(rs)
            except Exception as e:
                errors.append({'id': c.get('id'), 'name': c.get('name'), 'error': repr(e)})
            if i % 5 == 0:
                print(f'[{i}/{len(cards)}] venues={len(venues)} rows={len(rows)} errors={len(errors)}', flush=True)
    venues.sort(key=lambda x: (x.get('postcode') or 'ZZ', x.get('name') or ''))
    json.dump(venues, open(os.path.join(DATA, 'deliveroo_venues.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(rows, open(os.path.join(DATA, 'deliveroo_menu_items.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump(errors, open(os.path.join(DATA, 'deliveroo_errors.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({'venues': len(venues), 'menu_rows': len(rows), 'errors': len(errors)}))


if __name__ == '__main__':
    main()
