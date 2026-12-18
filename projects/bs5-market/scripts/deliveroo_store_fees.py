#!/usr/bin/env python3
"""
Deliveroo delivery fee / minimum order / ETA per venue.

The plain getHomeFeed response carries no fee. This script sends the same feed
query with four extra fields on the `UITargetRestaurant.restaurant` selection
(`delivery_fee`, `minimum_order_value`, `delivery_time`, `distance_meters`) —
that is the "store detail" data the laptop asked for, recovered without a
browser session. The recovered body is parked at
`probe2/deliveroo_store_query.json`.

It runs the query once per BS5 geohash cell, keeps the fee quoted for the BS5
centre cell when available, and writes:

    data/deliveroo/fees.json            per-venue fee / min order / eta / distance
    data/deliveroo_venues.json          updated in place (delivery_fee, min_order)

    python3 scripts/deliveroo_store_fees.py --cells 2   # probe
    python3 scripts/deliveroo_store_fees.py             # all 18 cells
"""
import json, os, sys, time, urllib.error, urllib.request, uuid
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from deliveroo_geohash import CELLS, geohash  # noqa: E402

RAW = os.path.join(ROOT, 'raw', 'deliveroo_fees')
DATA = os.path.join(ROOT, 'data')
os.makedirs(RAW, exist_ok=True)
os.makedirs(os.path.join(DATA, 'deliveroo'), exist_ok=True)

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
ENDPOINT = 'https://api.uk.deliveroo.com/consumer/graphql/'
QUERY_FILE = os.path.join(ROOT, 'probe2', 'deliveroo_store_query.json')
NEIGHBOURHOOD_URL = 'https://deliveroo.co.uk/restaurants/bristol/clifton?geohash={gh}'
NOW = datetime.now(timezone.utc).isoformat(timespec='seconds')


def post(payload, timeout=90, retries=3):
    body = json.dumps(payload).encode()
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(ENDPOINT, data=body, method='POST', headers={
                'User-Agent': UA, 'Accept': 'application/json',
                'Accept-Language': 'en-GB,en;q=0.9', 'Content-Type': 'application/json',
                'Origin': 'https://deliveroo.co.uk', 'Referer': 'https://deliveroo.co.uk/',
                'x-roo-client': 'consumer-web-app', 'x-roo-country': 'uk',
                'x-roo-guid': str(uuid.uuid4()),
                'x-roo-session-guid': str(uuid.uuid4()),
                'x-roo-sticky-guid': str(uuid.uuid4()),
            })
            with urllib.request.urlopen(req, timeout=timeout) as r:
                if r.status != 200:
                    raise RuntimeError(f'HTTP {r.status}')
                return json.loads(r.read())
        except Exception as e:
            last = e
            time.sleep(3 * (attempt + 1))
    raise last


def money(cur):
    if not isinstance(cur, dict):
        return ''
    frac = cur.get('fractional')
    if isinstance(frac, int):
        return round(frac / 100.0, 2)
    return ''


def cards(d):
    out = {}

    def walk(o):
        if isinstance(o, dict):
            r = o.get('restaurant')
            if isinstance(r, dict) and r.get('id') and r.get('delivery_fee') is not None:
                out[str(r['id'])] = r
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(d.get('data') or {})
    return out


def main():
    limit = None
    if '--cells' in sys.argv:
        limit = int(sys.argv[sys.argv.index('--cells') + 1])
    cells = CELLS[:limit] if limit else CELLS
    tmpl = json.load(open(QUERY_FILE, encoding='utf-8'))

    per_cell, found = {}, {}
    for label, lat, lng in cells:
        gh = geohash(lat, lng)
        cache = os.path.join(RAW, f'{label}-{gh}.json')
        if os.path.exists(cache) and os.path.getsize(cache) > 1000:
            d = json.load(open(cache, encoding='utf-8'))
        else:
            v = dict(tmpl['variables'])
            v['location'] = {'geohash': gh, 'city_uname': 'bristol',
                             'neighborhood_uname': 'clifton', 'postcode': 'BS5'}
            v['url'] = NEIGHBOURHOOD_URL.format(gh=gh)
            v['uuid'] = str(uuid.uuid4())
            try:
                d = post({'query': tmpl['query'], 'variables': v})
            except Exception as e:
                print(f'{label:16s} ERROR {e!r}', flush=True)
                per_cell[label] = {'geohash': gh, 'cards': 0, 'error': repr(e)}
                continue
            with open(cache, 'w', encoding='utf-8') as f:
                json.dump(d, f, ensure_ascii=False)
        cs = cards(d)
        per_cell[label] = {'geohash': gh, 'cards': len(cs)}
        for rid, r in cs.items():
            entry = found.setdefault(rid, {'name': r.get('name', ''), 'cells': []})
            entry['cells'].append(label)
            entry.setdefault('samples', {}).setdefault(label, {
                'delivery_fee_gbp': money(r.get('delivery_fee')),
                'min_order_gbp': money(r.get('minimum_order_value')),
                'eta_min': (r.get('delivery_time') or {}).get('text') or '',
                'distance_m': r.get('distance_meters'),
            })
        print(f'{label:16s} gh={gh} cards={len(cs):3d} total={len(found):4d}', flush=True)
        time.sleep(1.5)

    rows = []
    for rid, e in found.items():
        s = e['samples'].get('bs5-centre') or next(iter(e['samples'].values()))
        rows.append({
            'platform': 'Deliveroo',
            'platform_id': rid,
            'name': e['name'],
            'delivery_fee_gbp': s['delivery_fee_gbp'],
            'min_order_gbp': s['min_order_gbp'],
            'eta_min': s['eta_min'],
            'distance_m': s['distance_m'],
            'fee_cell': 'bs5-centre' if 'bs5-centre' in e['samples'] else next(iter(e['samples'])),
            'seen_in_cells': e['cells'],
        })
    rows.sort(key=lambda x: x['name'])
    summary = {
        'generated_at': NOW,
        'cells': len(per_cell),
        'venues_with_fee': sum(1 for r in rows if r['delivery_fee_gbp'] != ''),
        'venues_with_min_order': sum(1 for r in rows if r['min_order_gbp'] != ''),
        'venues': len(rows),
    }
    with open(os.path.join(DATA, 'deliveroo', 'fees.json'), 'w', encoding='utf-8') as f:
        json.dump({'summary': summary, 'cells': per_cell, 'venues': rows}, f,
                  ensure_ascii=False, indent=1)

    # Merge into the collected venue rows (fill only; never overwrite a value).
    venues = json.load(open(os.path.join(DATA, 'deliveroo_venues.json'), encoding='utf-8'))
    by_id = {str(r['platform_id']): r for r in rows}
    filled = 0
    for v in venues:
        r = by_id.get(str(v.get('platform_id')))
        if not r:
            continue
        if r['delivery_fee_gbp'] != '' and v.get('delivery_fee') in ('', None):
            v['delivery_fee'] = r['delivery_fee_gbp']
            filled += 1
        if r['min_order_gbp'] != '' and v.get('min_order') in ('', None):
            v['min_order'] = r['min_order_gbp']
        if r['eta_min'] != '' and v.get('eta_min') in ('', None):
            v['eta_min'] = r['eta_min']
            v['eta_max'] = r['eta_min']
    json.dump(venues, open(os.path.join(DATA, 'deliveroo_venues.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    summary['venues_updated'] = filled
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
