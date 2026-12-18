#!/usr/bin/env python3
"""
Fetch Deliveroo menus for the venues discovered by the geohash sweep but not yet
in data/deliveroo_venues.json.

Reuses parse_menu_page() from deliveroo_collect.py (same __NEXT_DATA__ parsing,
same price/category rules) and appends to the existing Deliveroo data files, so
the 83 already-collected venues are left untouched.

    python3 scripts/deliveroo_menus_new.py            # all missing venues
    python3 scripts/deliveroo_menus_new.py --limit 5  # probe

Outputs:
    data/deliveroo_venues.json       (83 -> 83 + new)
    data/deliveroo_menu_items.json   (existing rows + new rows)
    data/deliveroo_new_menus.json    (checkpoint of this run only)
    data/deliveroo_new_errors.json   (failures, if any)
"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from deliveroo_collect import parse_menu_page  # noqa: E402

DATA = os.path.join(ROOT, 'data')
SWEEP = os.path.join(DATA, 'deliveroo_geohash_venues.json')
VENUES = os.path.join(DATA, 'deliveroo_venues.json')
ITEMS = os.path.join(DATA, 'deliveroo_menu_items.json')
CHECK = os.path.join(DATA, 'deliveroo_new_menus.json')
ERRS = os.path.join(DATA, 'deliveroo_new_errors.json')


def main():
    limit = None
    if '--limit' in sys.argv:
        limit = int(sys.argv[sys.argv.index('--limit') + 1])

    sweep = json.load(open(SWEEP, encoding='utf-8'))
    cards = [v for v in sweep['venues'] if v.get('href')]
    existing = json.load(open(VENUES, encoding='utf-8'))
    have = {str(v['platform_id']) for v in existing}
    todo = [c for c in cards if str(c['id']) not in have]
    todo.sort(key=lambda c: c.get('name') or '')
    if limit:
        todo = todo[:limit]
    print(f'sweep={len(cards)} existing={len(have)} todo={len(todo)}', flush=True)

    new_venues, new_rows, errors = [], [], []

    def save_checkpoint():
        json.dump({'venues': new_venues, 'rows': new_rows, 'errors': errors,
                   'done': len(new_venues) + len(errors)},
                  open(CHECK, 'w', encoding='utf-8'), ensure_ascii=False)

    with ThreadPoolExecutor(max_workers=2) as ex:
        futs = {ex.submit(parse_menu_page, c): c for c in todo}
        for i, fut in enumerate(as_completed(futs), 1):
            c = futs[fut]
            try:
                venue, rows = fut.result()
                # Prefer the feed card's ETA/distance: it is per-delivery-area
                # and already parsed from contentDescription in the sweep.
                if c.get('eta_min') not in (None, ''):
                    venue['eta_min'] = c['eta_min']
                    venue['eta_max'] = c['eta_min']
                if c.get('distance_mi') not in (None, ''):
                    venue['badges'] = f"distance_mi={c['distance_mi']}"
                if c.get('rating') not in (None, ''):
                    venue['rating'] = c['rating']
                venue['coverage_notes'] = (
                    f"deliveroo geohash sweep; cells={','.join(c.get('found_labels') or [])}; "
                    f"items={len(rows)}")
                new_venues.append(venue)
                new_rows.extend(rows)
            except Exception as e:
                errors.append({'id': c.get('id'), 'name': c.get('name'),
                               'href': c.get('href'), 'error': repr(e)[:300]})
            if i % 10 == 0:
                print(f'[{i}/{len(todo)}] venues={len(new_venues)} rows={len(new_rows)} '
                      f'errors={len(errors)}', flush=True)
                save_checkpoint()
            time.sleep(0.2)

    save_checkpoint()

    # Merge into the dataset, deduplicating by platform_id and (venue,item).
    merged_venues = {str(v['platform_id']): v for v in existing}
    for v in new_venues:
        merged_venues.setdefault(str(v['platform_id']), v)
    merged_items = json.load(open(ITEMS, encoding='utf-8'))
    seen = {(str(r.get('platform_id')), str(r.get('item_id'))) for r in merged_items}
    added = 0
    for r in new_rows:
        key = (str(r.get('platform_id')), str(r.get('item_id')))
        if key in seen:
            continue
        seen.add(key)
        merged_items.append(r)
        added += 1

    out_venues = sorted(merged_venues.values(), key=lambda x: (x.get('postcode') or 'ZZ', x.get('name') or ''))
    json.dump(out_venues, open(VENUES, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(merged_items, open(ITEMS, 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump(errors, open(ERRS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({'new_venues': len(new_venues), 'new_rows': added,
                      'total_venues': len(out_venues), 'total_rows': len(merged_items),
                      'errors': len(errors)}))


if __name__ == '__main__':
    main()
