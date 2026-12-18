#!/usr/bin/env python3
"""
Deliveroo geohash sweep.

The BS5 home feed returns 50 main results + carousel cards (83 unique venues)
while Deliveroo itself reports ~1,517 for the geohash. The feed is served per
location cell, so sweep several BS5 geohash cells, union the restaurant ids and
record which cell found each venue.

Usage:
    python3 scripts/deliveroo_geohash.py --cells 3      # probe a few cells
    python3 scripts/deliveroo_geohash.py                # full sweep
"""
import json, os, sys, time, urllib.request, urllib.error, uuid
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'raw', 'deliveroo_geohash')
DATA = os.path.join(ROOT, 'data')
os.makedirs(RAW, exist_ok=True)
os.makedirs(DATA, exist_ok=True)

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
ENDPOINT = 'https://api.uk.deliveroo.com/consumer/graphql/'
PAYLOAD = os.path.join(ROOT, 'probe2', 'deliveroo_payload.json')
NOW = datetime.now(timezone.utc).isoformat(timespec='seconds')

# Valid neighbourhood URL (bs5 is not a Deliveroo neighbourhood); the ?geohash=
# parameter is what actually resolves the delivery location.
NEIGHBOURHOOD_URL = 'https://deliveroo.co.uk/restaurants/bristol/clifton?geohash={gh}'

# Bristol BS5 area, roughly 1 km cells. label -> (lat, lng)
CELLS = [
    ('bs5-centre',      51.4596, -2.5666),
    ('easton',          51.4625, -2.5530),
    ('redfield',        51.4530, -2.5540),
    ('lawrence-hill',   51.4560, -2.5640),
    ('barton-hill',     51.4520, -2.5700),
    ('st-george',       51.4590, -2.5280),
    ('whitehall',       51.4590, -2.5440),
    ('speedwell',       51.4650, -2.5350),
    ('st-annes',        51.4680, -2.5200),
    ('old-market',      51.4570, -2.5760),
    ('crew-s-hole',     51.4620, -2.5480),
    ('brislington',     51.4380, -2.5460),
    ('knowle',          51.4340, -2.5650),
    ('bedminster',      51.4430, -2.5980),
    ('fishponds',       51.4780, -2.5250),
    ('kingswood',       51.4620, -2.5080),
    ('hanham',          51.4470, -2.5170),
    ('st-pauls',        51.4620, -2.5800),
]


def geohash(lat, lng, precision=7):
    """Standard geohash encoder (no dependencies)."""
    base32 = '0123456789bcdefghjkmnpqrstuvwxyz'
    lat_range, lng_range = [-90.0, 90.0], [-180.0, 180.0]
    bits, bit, ch, out = 0, 0, 0, []
    even = True
    while len(out) < precision:
        if even:
            mid = (lng_range[0] + lng_range[1]) / 2
            if lng > mid:
                ch |= 1 << (4 - bit)
                lng_range[0] = mid
            else:
                lng_range[1] = mid
        else:
            mid = (lat_range[0] + lat_range[1]) / 2
            if lat > mid:
                ch |= 1 << (4 - bit)
                lat_range[0] = mid
            else:
                lat_range[1] = mid
        even = not even
        if bit < 4:
            bit += 1
        else:
            out.append(base32[ch])
            bit, ch = 0, 0
    return ''.join(out)


def post(payload, timeout=90, retries=3):
    body = json.dumps(payload).encode()
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(ENDPOINT, data=body, headers={
                'User-Agent': UA,
                'Accept': 'application/json',
                'Accept-Language': 'en-GB,en;q=0.9',
                'Content-Type': 'application/json',
                'Origin': 'https://deliveroo.co.uk',
                'Referer': 'https://deliveroo.co.uk/',
                'x-roo-client': 'consumer-web-app',
                'x-roo-country': 'uk',
                'x-roo-guid': str(uuid.uuid4()),
                'x-roo-session-guid': str(uuid.uuid4()),
                'x-roo-sticky-guid': str(uuid.uuid4()),
            }, method='POST')
            with urllib.request.urlopen(req, timeout=timeout) as r:
                if r.status != 200:
                    raise RuntimeError(f'HTTP {r.status}')
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (403, 429):
                time.sleep(5 * (attempt + 1))
            else:
                time.sleep(2 * (attempt + 1))
        except Exception as e:
            last = e
            time.sleep(2 * (attempt + 1))
    raise last


def feed_for_cell(label, lat, lng):
    gh = geohash(lat, lng)
    cache = os.path.join(RAW, f'{label}-{gh}.json')
    if os.path.exists(cache) and os.path.getsize(cache) > 1000:
        with open(cache, encoding='utf-8') as f:
            return gh, json.load(f)
    tmpl = json.load(open(PAYLOAD, encoding='utf-8'))
    v = tmpl['variables']
    v['location'] = {'geohash': gh, 'city_uname': 'bristol',
                     'neighborhood_uname': 'clifton', 'postcode': 'BS5'}
    v['url'] = NEIGHBOURHOOD_URL.format(gh=gh)
    v['uuid'] = str(uuid.uuid4())
    d = post({'query': tmpl['query'], 'variables': v})
    with open(cache, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False)
    return gh, d


def cards_of(d):
    out = {}

    def walk(x):
        if isinstance(x, dict):
            if x.get('typeName') == 'UITargetRestaurant':
                r = x.get('restaurant') or {}
                rid = r.get('id')
                if rid:
                    out.setdefault(str(rid), {
                        'id': str(rid), 'name': r.get('name', ''),
                        'href': ((r.get('links') or {}).get('self') or {}).get('href', '')})
            if x.get('typeName') == 'UICard':
                tgt = x.get('target') or {}
                if tgt.get('typeName') == 'UITargetRestaurant':
                    r = tgt.get('restaurant') or {}
                    rid = r.get('id')
                    if rid:
                        e = out.setdefault(str(rid), {
                            'id': str(rid), 'name': r.get('name', ''),
                            'href': ((r.get('links') or {}).get('self') or {}).get('href', '')})
                        e.setdefault('contentDescription', x.get('contentDescription', ''))
            for val in x.values():
                walk(val)
        elif isinstance(x, list):
            for val in x:
                walk(val)
    walk(d)
    return out


def main():
    limit = None
    if '--cells' in sys.argv:
        limit = int(sys.argv[sys.argv.index('--cells') + 1])
    cells = CELLS[:limit] if limit else CELLS
    union = {}
    per_cell = {}
    for label, lat, lng in cells:
        try:
            gh, d = feed_for_cell(label, lat, lng)
        except Exception as e:
            print(f'{label:16s} ERROR {e!r}', flush=True)
            per_cell[label] = {'geohash': '', 'found': 0, 'new': 0, 'error': repr(e)}
            continue
        meta = (((d.get('data') or {}).get('results') or {}).get('meta') or {})
        rc = meta.get('restaurantCount') or {}
        cards = cards_of(d.get('data') or {})
        new = 0
        for rid, c in cards.items():
            if rid not in union:
                union[rid] = dict(c, geohashes=[gh], found_labels=[label])
                new += 1
            else:
                union[rid]['geohashes'].append(gh)
                union[rid]['found_labels'].append(label)
        per_cell[label] = {'geohash': gh, 'found': len(cards), 'new': new,
                           'restaurantCount': rc}
        print(f'{label:16s} gh={gh} cards={len(cards):3d} new={new:3d} '
              f'union={len(union):4d} reported={rc.get("location")}', flush=True)
        time.sleep(1.5)

    venues = sorted(union.values(), key=lambda x: x.get('name', ''))
    with open(os.path.join(DATA, 'deliveroo_geohash_venues.json'), 'w', encoding='utf-8') as f:
        json.dump({'generated_at': NOW, 'cells': per_cell, 'venues': venues}, f,
                  ensure_ascii=False, indent=1)
    print(json.dumps({'cells': len(cells), 'unique_venues': len(venues)}))


if __name__ == '__main__':
    main()
