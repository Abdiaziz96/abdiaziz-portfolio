#!/usr/bin/env python3
import csv, json, os, re
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
OUT = os.path.join(ROOT, 'output')
os.makedirs(OUT, exist_ok=True)

VENUE_COLS = [
    'platform', 'platform_id', 'name', 'brand', 'venue_type',
    'address', 'city', 'postcode', 'latitude', 'longitude', 'distance_from_bs5_km', 'country',
    'phone', 'website', 'platform_url', 'rating', 'rating_count',
    'cuisines', 'price_band', 'delivery_fee_gbp', 'min_order_gbp',
    'eta_min', 'eta_max', 'is_open', 'opening_hours', 'deals', 'badges',
    'is_chain', 'is_featured', 'flagship_status', 'source_collected_at',
    'coverage_notes',
]
MENU_COLS = [
    'platform', 'platform_id', 'restaurant_name', 'postcode', 'venue_type',
    'menu_category', 'item_id', 'item_name', 'description',
    'variation_id', 'variation_name', 'price_gbp', 'price_note', 'currency',
    'is_deal_only', 'deal_label', 'calories', 'options_json', 'item_url',
    'source_collected_at',
]

PC_RE = re.compile(r'\b([A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2})\b', re.I)


def load(fn, default):
    p = os.path.join(DATA, fn)
    if not os.path.exists(p):
        return default
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def _positive(x):
    """True for a real money value (> 0), not '', '0' or '0.0'."""
    try:
        return float(x) > 0
    except (TypeError, ValueError):
        return False


def clean(s):
    if s is None:
        return ''
    return str(s).replace('\n', ' ').replace('\r', ' ').strip()


def venue_type(name, cuisines):
    t = (name + ' ' + (cuisines or '')).lower()
    if any(w in t for w in ['groceries', 'convenience', 'supermarket', 'alcohol', 'pharmacy',
                            'tobacco', 'vape', 'newsagent', 'pet shop', 'florist']):
        return 'grocery/shop'
    if any(w in t for w in ['cafe', 'coffee', 'bakery', 'patisserie', 'brunch', 'tea room',
                            'breakfast', 'dessert', 'waffle', 'crepe', 'gelato', 'ice cream']):
        return 'cafe/dessert'
    return 'restaurant'


def fix_uber_venue(v):
    addr = v.get('address') or ''
    # The compact API sometimes leaves streetAddress/city/postcode short; the raw
    # store JSON has a single formatted address string. Use it only as a fallback.
    if not v.get('postcode') or not v.get('city'):
        raw = os.path.join(DATA, '..', 'raw', 'uber', f"store-{v.get('platform_id')}.json")
        raw = os.path.normpath(raw)
        if os.path.exists(raw):
            try:
                d = json.load(open(raw, encoding='utf-8')).get('data') or {}
                full = ((d.get('location') or {}).get('address') or '')
                if full:
                    m = PC_RE.search(full)
                    if m and not v.get('postcode'):
                        v['postcode'] = m.group(1).upper()
                    if not v.get('city'):
                        if 'bristol' in full.lower():
                            v['city'] = 'Bristol'
                        else:
                            parts = [x.strip() for x in full.split(',') if x.strip()]
                            if len(parts) >= 2:
                                v['city'] = parts[-3] if len(parts) >= 3 else parts[-2]
                    if full and (not v.get('address') or len(v['address']) < 12 or ',' not in v['address']):
                        v['address'] = full.strip().rstrip(',')
            except Exception:
                pass
    if not v.get('postcode'):
        m = PC_RE.search(addr)
        if m:
            v['postcode'] = m.group(1).upper()
    if not v.get('city') and 'bristol' in addr.lower():
        v['city'] = 'Bristol'
    return v


def pretty_deliveroo_deals(text):
    if not text:
        return ''
    import ast
    out = []
    for part in text.split('; '):
        try:
            d = ast.literal_eval(part)
        except Exception:
            out.append(part)
            continue
        if isinstance(d, list):
            out.extend(str(x) for x in d)
            continue
        if not isinstance(d, dict):
            out.append(str(d)); continue
        typ = d.get('typeName', '')
        minv = ((d.get('minimumOrderValue') or {}).get('formatted') or '')
        if typ == 'BuyOneGetOneFreeOffer':
            out.append('Buy one get one free' + (f' (min {minv})' if minv else ''))
        elif typ == 'FreeDeliveryOffer':
            out.append('Free delivery' + (f' (min {minv})' if minv else ''))
        elif typ == 'FullMenuPercentOffOffer':
            pct = d.get('percentageDiscount')
            out.append((f'{pct}% off menu' if pct else 'Menu discount') + (f' (min {minv})' if minv else ''))
        elif typ:
            out.append(typ + (f' (min {minv})' if minv else ''))
    return '; '.join(x for x in out if x)

def distance_km(lat, lng):
    try:
        lat = float(lat); lng = float(lng)
    except (TypeError, ValueError):
        return ''
    import math
    r = 6371.0
    p1 = math.radians(51.4596); p2 = math.radians(lat)
    dp = p2 - p1; dl = math.radians(lng - (-2.5666))
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return round(2*r*math.asin(math.sqrt(a)), 2)


def main():
    je_v = load('justeat_venues.json', [])
    ub_v = [fix_uber_venue(x) for x in load('ubereats_venues.json', [])]
    dr_v = load('deliveroo_venues.json', [])
    je_m = load('justeat_menu_items.json', [])
    ub_m = load('ubereats_menu_items.json', [])
    dr_m = load('deliveroo_menu_items.json', [])

    venues = []
    uber_fees = {str(r.get('platform_id')): r for r in
                 (load('uber/fees.json', {}) or {}).get('fees', [])}
    for v in je_v + ub_v + dr_v:
        cuisines = clean(v.get('cuisines', ''))
        vt = venue_type(v.get('name', ''), cuisines)
        chain = clean(v.get('is_chain', ''))
        featured = clean(v.get('is_featured', ''))
        if chain == 'yes':
            flagship = 'chain'
        elif featured == 'yes':
            flagship = 'featured independent'
        else:
            flagship = 'independent'
        row = {k: clean(v.get(k, '')) for k in VENUE_COLS}
        # Collectors use delivery_fee / min_order; the CSV columns are *_gbp.
        if not row.get('delivery_fee_gbp'):
            row['delivery_fee_gbp'] = clean(v.get('delivery_fee', ''))
        if not row.get('min_order_gbp'):
            row['min_order_gbp'] = clean(v.get('min_order', ''))
        # Uber fees recovered by scripts/fetch_uber_fees.py (19/396).
        if v.get('platform') == 'Uber Eats' and not row.get('delivery_fee_gbp'):
            f = uber_fees.get(str(v.get('platform_id'))) or {}
            if f.get('delivery_fee_gbp') not in (None, ''):
                row['delivery_fee_gbp'] = f['delivery_fee_gbp']
        row['distance_from_bs5_km'] = distance_km(v.get('latitude'), v.get('longitude'))
        row['venue_type'] = vt
        row['flag2'] = ''  # no-op
        row['flagship_status'] = flagship
        venues.append(row)

    # Deduplicate venue rows by platform + platform_id
    seen = set(); uniq = []
    for v in venues:
        k = (v['platform'], v['platform_id'])
        if k in seen:
            continue
        seen.add(k); uniq.append(v)
    for v in uniq:
        if v['platform'] == 'Deliveroo':
            v['deals'] = pretty_deliveroo_deals(v['deals'])
    uniq.sort(key=lambda x: (float(x['distance_from_bs5_km']) if x['distance_from_bs5_km'] else 999,
                             x['platform'], x['name']))

    with open(os.path.join(OUT, 'restaurants.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=VENUE_COLS)
        w.writeheader()
        for v in uniq:
            w.writerow({k: v.get(k, '') for k in VENUE_COLS})

    menu_rows = []
    for m in je_m:
        menu_rows.append({
            'platform': m.get('platform', 'Just Eat'),
            'platform_id': m.get('platform_id', ''),
            'restaurant_name': m.get('restaurant_name', ''),
            'postcode': m.get('postcode', ''),
            'venue_type': '',
            'menu_category': m.get('category') or 'Uncategorised',
            'item_id': m.get('item_id', ''),
            'item_name': m.get('item_name', ''),
            'description': m.get('description', ''),
            'variation_id': m.get('variation_id', ''),
            'variation_name': m.get('variation_name', ''),
            'price_gbp': m.get('price', ''),
            'price_note': '',
            'currency': m.get('currency', 'GBP'),
            'is_deal_only': m.get('is_deal_only', ''),
            'deal_label': '',
            'calories': m.get('calories', ''),
            'options_json': m.get('options_json', ''),
            'item_url': m.get('item_url', ''),
            'source_collected_at': m.get('source_collected_at', ''),
        })
    for m in dr_m:
        menu_rows.append({
            'platform': m.get('platform', 'Deliveroo'),
            'platform_id': m.get('platform_id', ''),
            'restaurant_name': m.get('restaurant_name', ''),
            'postcode': m.get('postcode', ''),
            'venue_type': '',
            'menu_category': m.get('menu_category') or 'Uncategorised',
            'item_id': m.get('item_id', ''),
            'item_name': m.get('item_name', ''),
            'description': m.get('description', ''),
            'variation_id': '',
            'variation_name': '',
            'price_gbp': m.get('price', ''),
            'price_note': '',
            'currency': m.get('currency', 'GBP'),
            'is_deal_only': m.get('is_deal_only', ''),
            'deal_label': m.get('deal_label', ''),
            'calories': m.get('calories', ''),
            'options_json': json.dumps({'modifier_group_count': m.get('options_count', 0)}, ensure_ascii=False),
            'item_url': m.get('item_url', ''),
            'source_collected_at': m.get('source_collected_at', ''),
        })
    for m in ub_m:
        cal = m.get('calories', '')
        cm = re.search(r'([0-9][0-9,.]*\s*kcal)', cal)
        menu_rows.append({
            'platform': m.get('platform', 'Uber Eats'),
            'platform_id': m.get('platform_id', ''),
            'restaurant_name': m.get('restaurant_name', ''),
            'postcode': m.get('postcode', ''),
            'venue_type': '',
            'menu_category': m.get('menu_category') or 'Uncategorised',
            'item_id': m.get('item_id', ''),
            'item_name': m.get('item_name', ''),
            'description': m.get('description', ''),
            'variation_id': '',
            'variation_name': '',
            'price_gbp': m.get('price', ''),
            'price_note': '',
            'currency': m.get('currency', 'GBP'),
            'is_deal_only': m.get('is_deal_only', ''),
            'deal_label': m.get('deal_label', ''),
            'calories': cm.group(1) if cm else '',
            'options_json': m.get('options_json', ''),
            'item_url': m.get('item_url', ''),
            'source_collected_at': m.get('source_collected_at', ''),
        })

    # attach venue_type via platform+id map
    vtmap = {(v['platform'], v['platform_id']): v['venue_type'] for v in uniq}
    for m in menu_rows:
        m['venue_type'] = vtmap.get((m['platform'], m['platform_id']), '')

    # dedupe exact menu rows
    seen = set(); muniq = []
    for m in menu_rows:
        k = (m['platform'], m['platform_id'], m['item_id'], m['variation_id'],
             m['variation_name'], m['price_gbp'], m['menu_category'])
        if k in seen:
            continue
        seen.add(k); muniq.append(m)

    for m in muniq:
        try:
            p = float(m.get('price_gbp'))
        except (TypeError, ValueError):
            p = None
        if p is None:
            m['price_note'] = 'missing/invalid price'
        elif p > 1000:
            m['price_gbp'] = ''
            m['price_note'] = 'invalid source price (placeholder)'
        elif p == 0:
            m['price_note'] = 'zero or missing price in source'

    with open(os.path.join(OUT, 'menu_items.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=MENU_COLS)
        w.writeheader()
        for m in muniq:
            w.writerow({k: m.get(k, '') for k in MENU_COLS})

    # coverage + quick-inspection sample
    from collections import Counter
    per = {}
    rows_by_platform = Counter(m['platform'] for m in muniq)
    for v in uniq:
        p = v['platform']
        d = per.setdefault(p, {'platform': p, 'venues': 0, 'menu_rows': 0,
                               'bs5_located': 0, 'cafes_desserts': 0,
                               'with_deals': 0, 'with_website': 0, 'with_phone': 0})
        d['venues'] += 1
        if (v['postcode'] or '').upper().startswith('BS5'):
            d['bs5_located'] += 1
        if v['venue_type'] == 'cafe/dessert':
            d['cafes_desserts'] += 1
        if v['deals']:
            d['with_deals'] += 1
        if v['website']:
            d['with_website'] += 1
        if v['phone']:
            d['with_phone'] += 1
    for p, d in per.items():
        d['menu_rows'] = rows_by_platform.get(p, 0)
    cov_cols = ['platform', 'venues', 'menu_rows', 'bs5_located', 'cafes_desserts',
                'with_deals', 'with_website', 'with_phone']
    with open(os.path.join(OUT, 'coverage.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=cov_cols)
        w.writeheader()
        for p in sorted(per):
            w.writerow(per[p])
    with open(os.path.join(OUT, 'menu_items_sample.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=MENU_COLS)
        w.writeheader()
        for m in muniq[:500]:
            w.writerow({k: m.get(k, '') for k in MENU_COLS})

    # summary
    c = Counter((v['platform'], v['venue_type']) for v in uniq)
    summary = {
        'generated_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'venues_total': len(uniq),
        'menu_rows_total': len(muniq),
        'by_platform': dict(Counter(v['platform'] for v in uniq)),
        'by_platform_type': {f'{k[0]} / {k[1]}': n for k, n in sorted(c.items())},
        'postcode_bs5_venues': sum(1 for v in uniq if (v['postcode'] or '').upper().startswith('BS5')),
        'with_website': sum(1 for v in uniq if v['website']),
        'with_delivery_fee': sum(1 for v in uniq if _positive(v['delivery_fee_gbp'])),
        'with_min_order': sum(1 for v in uniq if _positive(v['min_order_gbp'])),
        'with_deals': sum(1 for v in uniq if v['deals']),
        'with_phone': sum(1 for v in uniq if v['phone']),
    }
    with open(os.path.join(OUT, 'summary.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
