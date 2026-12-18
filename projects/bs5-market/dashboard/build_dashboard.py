#!/usr/bin/env python3
"""Build a dependency-free HTML dashboard for Barwaaqo Coffee & Dessert."""
import csv, json, math, os, statistics, html
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'output')
DASH = os.path.join(ROOT, 'dashboard')

# Barwaaqo Coffee and Dessert, 50 Stapleton Road, BS5 0RA (FSA geocode)
LAT0, LNG0 = 51.460196, -2.575135
RADIUS_KM = 2.5


def dist(lat, lng):
    try:
        lat = float(lat); lng = float(lng)
    except (TypeError, ValueError):
        return None
    r = 6371.0
    p1 = math.radians(LAT0); p2 = math.radians(lat)
    dp = p2 - p1
    dl = math.radians(lng - LNG0)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def clean(s):
    return (s or '').replace('\n', ' ').strip()


def main():
    venues = list(csv.DictReader(open(os.path.join(OUT, 'restaurants.csv'), encoding='utf-8-sig')))
    menu = list(csv.DictReader(open(os.path.join(OUT, 'menu_items.csv'), encoding='utf-8-sig')))

    by_key = {}
    for r in menu:
        k = (r['platform'], r['platform_id'])
        by_key.setdefault(k, []).append(r)

    for v in venues:
        v['_dist'] = dist(v.get('latitude'), v.get('longitude'))
        rows = by_key.get((v['platform'], v['platform_id']), [])
        prices = [num(x['price_gbp']) for x in rows]
        prices = [p for p in prices if p is not None and 0 < p < 50]
        v['_rows'] = len(rows)
        v['_prices'] = prices
        v['_median'] = round(statistics.median(prices), 2) if prices else None
        v['_min'] = round(min(prices), 2) if prices else None
        v['_max'] = round(max(prices), 2) if prices else None

    nearby = [v for v in venues if v['_dist'] is not None and v['_dist'] <= RADIUS_KM]
    cafes = [v for v in nearby if v['venue_type'] == 'cafe/dessert']
    cafes.sort(key=lambda x: (x['_dist'], x['name']))

    # Price histogram across all menu rows at nearby cafes
    cafe_keys = {(v['platform'], v['platform_id']) for v in cafes}
    prices = []
    for v in cafes:
        prices.extend(v['_prices'])
    bins = [(0, 2), (2, 4), (4, 6), (6, 8), (8, 10), (10, 12), (12, 15), (15, 20), (20, 999)]
    labels = ['£0–2', '£2–4', '£4–6', '£6–8', '£8–10', '£10–12', '£12–15', '£15–20', '£20+']
    hist = []
    for a, b in bins:
        hist.append({'label': labels[len(hist)], 'count': sum(1 for p in prices if a <= p < b)})

    # Categories excluding generic uncategorised
    cat_counts = Counter()
    for v in cafes:
        for r in by_key.get((v['platform'], v['platform_id']), []):
            c = clean(r['menu_category'])
            if c and c.lower() not in ('uncategorised', 'uncategorized'):
                cat_counts[c] += 1
    top_cats = [{'name': k, 'count': n} for k, n in cat_counts.most_common(10)]

    # Platform mix
    pm = Counter(v['platform'] for v in cafes)

    # Ratings
    ratings = [num(v['rating']) for v in cafes if num(v['rating']) and num(v['rating']) > 0]

    # Map extent
    lats = [float(v['latitude']) for v in cafes if v.get('latitude')]
    lngs = [float(v['longitude']) for v in cafes if v.get('longitude')]
    bounds = {
        'min_lat': min(lats + [LAT0]) - 0.003,
        'max_lat': max(lats + [LAT0]) + 0.003,
        'min_lng': min(lngs + [LNG0]) - 0.003,
        'max_lng': max(lngs + [LNG0]) + 0.003,
    }

    table = []
    for v in cafes:
        table.append({
            'name': clean(v['name']),
            'platform': v['platform'],
            'postcode': v['postcode'],
            'address': clean(v['address']),
            'distance': round(v['_dist'], 2),
            'rating': v['rating'],
            'menu_rows': v['_rows'],
            'median': v['_median'],
            'minimum': v['_min'],
            'maximum': v['_max'],
            'deals': clean(v['deals']),
            'url': v['platform_url'],
            'lat': float(v['latitude']) if v.get('latitude') else None,
            'lng': float(v['longitude']) if v.get('longitude') else None,
        })

    stats = {
        'nearby_listings': len(cafes),
        'nearby_unique_names': len({clean(v['name']).lower() for v in cafes}),
        'median_price': round(statistics.median(prices), 2) if prices else None,
        'median_rating': round(statistics.median(ratings), 2) if ratings else None,
        'with_deals': sum(1 for v in cafes if v['deals']),
        'menu_rows': sum(v['_rows'] for v in cafes),
        'platforms': dict(pm),
        'radius_km': RADIUS_KM,
    }

    data = {
        'entity': {
            'name': 'Barwaaqo Coffee & Dessert',
            'address': '50 Stapleton Road, Easton, Bristol BS5 0RA',
            'lat': LAT0, 'lng': LNG0,
            'fsa_rating': 1,
            'fsa_date': '2026-03-21',
            'company_number': '14806204',
            'company_name': 'BARWAAQO COFFEE & DESSERTS LTD',
            'incorporated': '2023-04-16',
            'previous_name': 'Barwaqo Sweet Ltd',
            'delivery_listings': 0,
        },
        'stats': stats,
        'hist': hist,
        'scatter': [x for x in table if x['rating'] and num(x['rating']) > 0],
        'map': [x for x in table if x['lat'] and x['lng']],
        'bounds': bounds,
        'categories': top_cats,
        'table': table,
        'entities': [
            {'name': 'Barwaaqo Coffee & Dessert', 'address': '50 Stapleton Road, BS5 0RA',
             'note': 'The coffee/dessert shop. No delivery-platform listing found. FSA rating 1 (21 Mar 2026).',
             'coverage': '0 platform listings'},
            {'name': 'Barwaaqo Cafe', 'address': '7-9 Church Road, BS5 9JJ',
             'note': 'This address appears as the kitchen for BANGTAN, Patty Guy and SoBe Burger. Deliveroo lists “SoBe Burger at Barwaaqo Cafe”. Separate company: BARWAAQO CAFE LTD (12479815).',
             'coverage': '3 virtual brands at the address'},
            {'name': 'Barwaaqo Restaurant', 'address': '85-87 Stapleton Road, BS5 0QF',
             'note': 'A separate East African restaurant. Full menus on Just Eat and Uber Eats; median menu item £8.00.',
             'coverage': '2 listings · 48 menu rows'},
        ],
        'generated': '2026-12-11T15:15:00+00:00',
        'source_note': 'Platform dataset: 1,031 venues / 421,433 menu rows collected 9–11 Dec 2026. FSA and Companies House public records checked 11 Dec 2026.',
    }

    with open(os.path.join(DASH, 'data.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)

    template = open(os.path.join(DASH, 'template.html'), encoding='utf-8').read()
    html_out = template.replace('/*__DATA__*/', json.dumps(data, ensure_ascii=False))
    with open(os.path.join(DASH, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(html_out)
    print(json.dumps({k: stats[k] for k in ('nearby_listings', 'median_price', 'median_rating', 'with_deals', 'menu_rows')}, indent=1))
    print('wrote dashboard/index.html')


if __name__ == '__main__':
    main()
