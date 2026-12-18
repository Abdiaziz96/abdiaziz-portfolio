#!/usr/bin/env python3
"""
Dataset gate. Run after every build; exits non-zero on the first real problem.

    python3 scripts/verify_dataset.py

Checks (each one is a failure this project has actually had):
  * both CSVs parse and have the expected columns;
  * summary.json totals match the CSVs;
  * per-platform venue counts match data/*_venues.json;
  * no duplicate (platform, platform_id);
  * every menu row refers to a venue that exists;
  * delivery-fee / minimum-order columns are populated where the source data has
    them  (the key-mismatch bug silently emptied every fee column once);
  * zero/invalid prices are flagged by price_note;
  * Deliveroo fee coverage matches data/deliveroo/fees.json.
"""
import csv, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from build_csv import MENU_COLS, VENUE_COLS  # noqa: E402

DATA = os.path.join(ROOT, 'data')
OUT = os.path.join(ROOT, 'output')
PLATFORM_FILES = {
    'Just Eat': 'justeat_venues.json',
    'Uber Eats': 'ubereats_venues.json',
    'Deliveroo': 'deliveroo_venues.json',
}

failures, checks = [], 0


def check(ok, label, detail=''):
    global checks
    checks += 1
    if not ok:
        failures.append(f'{label}{": " + detail if detail else ""}')
    print(('PASS  ' if ok else 'FAIL  ') + label + (f'  ({detail})' if detail and not ok else ''))


def money_positive(x):
    try:
        return float(x) > 0
    except (TypeError, ValueError):
        return False


def load(fn, default=None):
    p = os.path.join(DATA, fn)
    if not os.path.exists(p):
        return default
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def main():
    # --- files and headers ---------------------------------------------------
    venues_path = os.path.join(OUT, 'restaurants.csv')
    menu_path = os.path.join(OUT, 'menu_items.csv')
    check(os.path.exists(venues_path), 'restaurants.csv exists')
    check(os.path.exists(menu_path), 'menu_items.csv exists')
    if failures:
        return report()

    with open(venues_path, encoding='utf-8-sig', newline='') as f:
        rd = csv.DictReader(f)
        venue_cols = rd.fieldnames or []
        venues = list(rd)
    check(venue_cols == VENUE_COLS, 'restaurants.csv columns match VENUE_COLS',
          f'{len(venue_cols)} vs {len(VENUE_COLS)}')

    with open(menu_path, encoding='utf-8-sig', newline='') as f:
        rd = csv.DictReader(f)
        menu_cols = rd.fieldnames or []
        rows = list(rd)
    check(menu_cols == MENU_COLS, 'menu_items.csv columns match MENU_COLS',
          f'{len(menu_cols)} vs {len(MENU_COLS)}')

    # --- summary consistency ------------------------------------------------
    with open(os.path.join(OUT, 'summary.json'), encoding='utf-8') as f:
        summary = json.load(f)
    check(summary.get('venues_total') == len(venues), 'summary venues_total matches CSV',
          f"{summary.get('venues_total')} vs {len(venues)}")
    check(summary.get('menu_rows_total') == len(rows), 'summary menu_rows_total matches CSV',
          f"{summary.get('menu_rows_total')} vs {len(rows)}")

    # --- per-platform venue counts -----------------------------------------
    by_platform = {}
    for v in venues:
        by_platform[v['platform']] = by_platform.get(v['platform'], 0) + 1
    for plat, fn in PLATFORM_FILES.items():
        src = load(fn) or []
        check(by_platform.get(plat, 0) == len(src),
              f'{plat} venue count matches {fn}',
              f"{by_platform.get(plat, 0)} vs {len(src)}")

    # --- duplicate venue rows ----------------------------------------------
    seen = set()
    dupes = []
    for v in venues:
        k = (v['platform'], v['platform_id'])
        if k in seen:
            dupes.append(k)
        seen.add(k)
    check(not dupes, 'no duplicate (platform, platform_id)', str(dupes[:3]))

    # --- menu rows point at real venues ------------------------------------
    orphan = 0
    for r in rows:
        if (r['platform'], r['platform_id']) not in seen:
            orphan += 1
    check(orphan == 0, 'every menu row refers to an existing venue', f'{orphan} orphan rows')

    # --- fees / minimum orders populated where the source has them ----------
    expected = {}
    for plat, fn in PLATFORM_FILES.items():
        src = load(fn) or []
        expected[plat] = sum(1 for v in src if money_positive(v.get('delivery_fee')))
    # Uber fees recovered by fetch_uber_fees.py overlay onto empty rows
    uber_fees = (load(os.path.join('uber', 'fees.json')) or {})
    if isinstance(uber_fees, dict) and uber_fees.get('fees'):
        overlay = {str(r['platform_id']) for r in uber_fees['fees']
                   if money_positive(r.get('delivery_fee_gbp'))}
        uber_src = {str(v['platform_id']): v for v in (load('ubereats_venues.json') or [])}
        extra = sum(1 for pid in overlay
                    if pid in uber_src and not money_positive(uber_src[pid].get('delivery_fee')))
        expected['Uber Eats'] = expected.get('Uber Eats', 0) + extra

    csv_fees = {}
    csv_mins = {}
    for v in venues:
        p = v['platform']
        if money_positive(v.get('delivery_fee_gbp')):
            csv_fees[p] = csv_fees.get(p, 0) + 1
        if money_positive(v.get('min_order_gbp')):
            csv_mins[p] = csv_mins.get(p, 0) + 1

    for plat, exp in expected.items():
        got = csv_fees.get(plat, 0)
        check(got == exp, f'{plat} delivery fees survive into the CSV', f'{got} vs {exp}')

    # Just Eat and Deliveroo must never regress to zero fees
    check(csv_fees.get('Just Eat', 0) > 100, 'Just Eat fees present',
          f"{csv_fees.get('Just Eat', 0)}")
    check(csv_fees.get('Deliveroo', 0) > 100, 'Deliveroo fees present',
          f"{csv_fees.get('Deliveroo', 0)}")
    check(csv_mins.get('Deliveroo', 0) > 100, 'Deliveroo minimum orders present',
          f"{csv_mins.get('Deliveroo', 0)}")

    # --- price notes -------------------------------------------------------
    bad_zero = 0
    for r in rows:
        price = (r['price_gbp'] or '').strip()
        note = r['price_note']
        if price == '':
            # only the blanked placeholder gets an empty price
            if note != 'invalid source price (placeholder)':
                bad_zero += 1
            continue
        try:
            value = float(price)
        except ValueError:
            bad_zero += 1
            continue
        if value == 0 and note != 'zero or missing price in source':
            bad_zero += 1
        elif value != 0 and note:
            bad_zero += 1
    check(bad_zero == 0, 'price_note consistent with price_gbp', f'{bad_zero} rows')

    # --- Deliveroo fee file agreement --------------------------------------
    dr = load(os.path.join('deliveroo', 'fees.json')) or {}
    if dr.get('venues'):
        n = sum(1 for v in dr['venues'] if money_positive(v.get('delivery_fee_gbp')))
        check(n == dr.get('summary', {}).get('venues_with_fee'),
              'deliveroo/fees.json summary matches its rows',
              f"{n} vs {dr.get('summary', {}).get('venues_with_fee')}")

    return report()


def report():
    print()
    if failures:
        print(f'FAILED {len(failures)} of {checks} checks:')
        for f in failures:
            print('  -', f)
        return 1
    print(f'All {checks} checks passed.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
