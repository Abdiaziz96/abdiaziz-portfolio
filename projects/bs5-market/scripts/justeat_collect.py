#!/usr/bin/env python3
"""
Collect Just Eat venues delivering to postcode BS5 (Bristol) and their menus.
Public, unauthenticated endpoints only. Cached raw responses under raw/justeat/.
"""
import csv, gzip, io, json, os, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'raw', 'justeat')
DATA = os.path.join(ROOT, 'data')
os.makedirs(RAW, exist_ok=True)
os.makedirs(DATA, exist_ok=True)

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
CDN = 'https://menu-globalmenucdn.je-apis.com'
NOW = datetime.now(timezone.utc).isoformat(timespec='seconds')


def http_get(url, timeout=45, retries=3, accept='application/json'):
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={
                'User-Agent': UA,
                'Accept': accept,
                'Accept-Language': 'en-GB,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate',
                'Referer': 'https://www.just-eat.co.uk/',
            })
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
                if r.headers.get('Content-Encoding', '').lower() == 'gzip':
                    body = gzip.decompress(body)
                if r.status != 200:
                    raise RuntimeError(f'HTTP {r.status}')
                return body
        except Exception as e:
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise last


def fetch_json(url, cache_path):
    if os.path.exists(cache_path) and os.path.getsize(cache_path) > 100:
        try:
            with open(cache_path, encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    body = http_get(url)
    d = json.loads(body)
    tmp = cache_path + '.tmp'
    with open(tmp, 'wb') as f:
        f.write(body)
    os.replace(tmp, cache_path)
    return d


def parse_listing():
    path = os.path.join(ROOT, 'probe', '2.out')
    with open(path, encoding='utf-8', errors='replace') as f:
        s = f.read()
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', s, re.S)
    if not m:
        raise SystemExit('No __NEXT_DATA__ in listing')
    d = json.loads(m.group(1))
    state = d['props']['appProps']['preloadedState']
    return state['discovery']['restaurantList']['restaurantData']


def pick_website(info):
    text = ' '.join(str(info.get(k) or '') for k in ('Description', 'Email', 'AllergenUrl'))
    urls = re.findall(r'https?://[^\s<>"\']+', text)
    bad = ('just-eat', 'justeattakeaway', 'cloudinary', 'facebook', 'instagram',
           'twitter.com', 'x.com', 'tiktok', 'google.', 'apple.com', 'youtube')
    for u in urls:
        u = u.rstrip(').,;')
        host = urllib.parse.urlsplit(u).netloc.lower()
        if host and not any(b in host for b in bad):
            return urllib.parse.urlsplit(u).scheme + '://' + host
    return ''


def opening_hours(info):
    out = []
    for service in info.get('RestaurantOpeningTimes') or []:
        st = service.get('ServiceType', '')
        for day in service.get('TimesPerDay') or []:
            times = ', '.join(f"{x.get('FromLocalTime')}-{x.get('ToLocalTime')}" for x in day.get('Times') or [])
            out.append(f"{st}:{day.get('DayOfWeek')}={times}")
    return ' | '.join(out)


def build_menu_index(manifest):
    cat_for_item = {}
    cat_order = {}
    menus = manifest.get('Menus') or []
    for mi, menu in enumerate(menus):
        for ci, cat in enumerate(menu.get('Categories') or []):
            name = (cat.get('Name') or '').strip()
            for iid in cat.get('ItemIds') or []:
                cat_for_item.setdefault(iid, name)
                cat_order.setdefault(iid, (mi, ci))
    return cat_for_item, cat_order


def option_index(item_details):
    groups = {}
    for g in item_details.get('ModifierGroups') or []:
        groups[g.get('Id')] = {
            'name': g.get('Name', ''),
            'min': g.get('MinChoices'),
            'max': g.get('MaxChoices'),
            'options': [],
        }
    for ms in item_details.get('ModifierSets') or []:
        mod = ms.get('Modifier') or {}
        # ModifierSets entries are not linked to group directly except via ids in ModifierGroups;
        # Just Eat's set id is the modifier id, while group lists ids; we resolve by matching
        # the modifier id to each group's Modifiers list when available.
        pass
    # Build id -> modifier
    mods = {}
    for ms in item_details.get('ModifierSets') or []:
        mod = ms.get('Modifier') or {}
        if mod.get('Id'):
            mods[mod['Id']] = {
                'id': mod.get('Id'),
                'name': mod.get('Name', ''),
                'price': mod.get('AdditionPrice', 0),
                'remove_price': mod.get('RemovePrice', 0),
                'default': mod.get('DefaultChoices', 0),
            }
    return groups, mods


def parse_venue(rid, base):
    slug = base.get('uniqueName')
    manifest_path = os.path.join(RAW, f'{slug}_manifest.json')
    items_path = os.path.join(RAW, f'{slug}_items.json')
    details_path = os.path.join(RAW, f'{slug}_itemDetails.json')
    manifest = fetch_json(f'{CDN}/{slug}_uk_manifest.json', manifest_path)
    items = fetch_json(f'{CDN}/{slug}_uk_items.json', items_path)
    try:
        details = fetch_json(f'{CDN}/{slug}_uk_itemDetails.json', details_path)
    except Exception:
        details = {'ModifierGroups': [], 'ModifierSets': [], 'DealGroups': []}

    info = manifest.get('RestaurantInfo') or {}
    loc = info.get('Location') or {}
    cat_for_item, cat_order = build_menu_index(manifest)
    groups, mods = option_index(details)
    # Map each modifier id to its group by checking the ModifierSets sequence is unreliable;
    # expose all option groups with their raw option ids and resolved option records.
    group_options = {}
    for gid, g in groups.items():
        g2 = dict(g)
        g2['options'] = []
        group_options[gid] = g2
    # Just Eat's itemDetails does not include group->option ids in ModifierSets, but
    # ModifierGroups only has ids; include the full option catalogue per venue instead.
    all_options = list(mods.values())

    rows = []
    for item in items.get('Items') or []:
        iid = item.get('Id')
        name = (item.get('Name') or '').strip()
        desc = (item.get('Description') or '').strip()
        cat = cat_for_item.get(iid, '')
        energy = ((item.get('EnergyContent') or {}).get('EnergyDisplay') or '')
        variations = item.get('Variations') or []
        if not variations:
            rows.append(dict(item_id=iid, category=cat, item_name=name, description=desc,
                             variation_id='', variation_name='', price='', currency='GBP',
                             is_deal_only='', calories=energy, options_json=''))
        for v in variations:
            rows.append(dict(
                item_id=iid,
                category=cat,
                item_name=name,
                description=desc,
                variation_id=v.get('Id', ''),
                variation_name=(v.get('Name') or '').strip(),
                price=v.get('BasePrice', ''),
                currency='GBP',
                is_deal_only='yes' if v.get('DealOnly') else 'no',
                calories=((v.get('NutritionalInfo') or {}).get('EnergyDisplay') or energy),
                options_json=json.dumps({
                    'modifier_group_ids': v.get('ModifierGroupsIds') or [],
                    'deal_group_ids': v.get('DealGroupsIds') or [],
                }, ensure_ascii=False) if (v.get('ModifierGroupsIds') or v.get('DealGroupsIds')) else '',
            ))
    return rows, info, manifest


def main():
    listing = parse_listing()
    venues = []
    all_rows = []
    errors = []
    tasks = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        for rid, base in listing.items():
            tasks.append(ex.submit(parse_venue, rid, base))
        for i, fut in enumerate(as_completed(tasks), 1):
            try:
                rows, info, manifest = fut.result()
                # find base by slug; use manifest info as authoritative
                slug = (info.get('SeoName') or '').lower()
                base = next((b for b in listing.values() if (b.get('uniqueName') or '').lower() == slug), {})
                loc = info.get('Location') or {}
                addr = base.get('address') or {}
                cuisines = [c.get('name') for c in (base.get('cuisines') or []) if c.get('name')]
                fee = base.get('deliveryFees') or {}
                by_min = fee.get('byMinFee') or {}
                deals = '; '.join(d.get('description', '') for d in (base.get('deals') or []) if d.get('description'))
                hours = opening_hours(info)
                venues.append({
                    'platform': 'Just Eat',
                    'platform_id': str(base.get('id') or info.get('RestaurantId') or ''),
                    'name': info.get('Name') or base.get('name') or '',
                    'brand': base.get('brandName') or '',
                    'address': loc.get('Address') or addr.get('firstLine') or '',
                    'city': loc.get('City') or addr.get('city') or '',
                    'postcode': loc.get('PostCode') or addr.get('postalCode') or '',
                    'latitude': loc.get('Latitude', ''),
                    'longitude': loc.get('Longitude', ''),
                    'country': 'GB',
                    'phone': info.get('AllergenPhoneNumber') or '',
                    'website': pick_website(info),
                    'platform_url': f"https://www.just-eat.co.uk/restaurants-{slug}/menu",
                    'rating': (base.get('rating') or {}).get('starRating', ''),
                    'rating_count': (base.get('rating') or {}).get('count', ''),
                    'cuisines': ', '.join(cuisines),
                    'price_band': '',
                    'delivery_fee': (by_min.get('fee', 0) or 0) / 100 if by_min else '',
                    'min_order': (by_min.get('minimumAmount', 0) or 0) / 100 if by_min else '',
                    'eta_min': (base.get('deliveryEtaMinutes') or {}).get('rangeLower', ''),
                    'eta_max': (base.get('deliveryEtaMinutes') or {}).get('rangeUpper', ''),
                    'is_open': 'yes' if (base.get('isOpenNowForDelivery') or base.get('isOpenNowForCollection')) else 'no',
                    'opening_hours': hours,
                    'deals': deals,
                    'badges': ', '.join(t for t in (base.get('tags') or []) if isinstance(t, str)),
                    'is_chain': 'yes' if base.get('brandName') and base.get('brandName') != base.get('name') else 'no',
                    'is_featured': 'yes' if base.get('isPremier') else 'no',
                    'source_collected_at': NOW,
                    'coverage_notes': 'menu from public CDN manifest/items',
                })
                for r in rows:
                    r.update({
                        'platform': 'Just Eat',
                        'platform_id': str(base.get('id') or info.get('RestaurantId') or ''),
                        'restaurant_name': info.get('Name') or base.get('name') or '',
                        'postcode': loc.get('PostCode') or addr.get('postalCode') or '',
                        'item_url': f"https://www.just-eat.co.uk/restaurants-{slug}/menu",
                        'source_collected_at': NOW,
                    })
                all_rows.extend(rows)
            except Exception as e:
                errors.append({'error': repr(e), 'done': i})
            if i % 25 == 0:
                print(f'[{i}/{len(tasks)}] venues={len(venues)} rows={len(all_rows)} errors={len(errors)}', flush=True)

    # de-dupe venues by platform_id
    seen = set(); uniq = []
    for v in venues:
        k = v['platform_id']
        if k and k not in seen:
            seen.add(k); uniq.append(v)
    uniq.sort(key=lambda x: (x.get('postcode') or '', x.get('name') or ''))
    with open(os.path.join(DATA, 'justeat_venues.json'), 'w', encoding='utf-8') as f:
        json.dump(uniq, f, ensure_ascii=False, indent=1)
    with open(os.path.join(DATA, 'justeat_menu_items.json'), 'w', encoding='utf-8') as f:
        json.dump(all_rows, f, ensure_ascii=False)
    with open(os.path.join(DATA, 'justeat_errors.json'), 'w', encoding='utf-8') as f:
        json.dump(errors, f, ensure_ascii=False, indent=1)
    print(json.dumps({'venues': len(uniq), 'menu_rows': len(all_rows), 'errors': len(errors)}))
    if errors:
        print('first errors', errors[:3])


if __name__ == '__main__':
    main()
