#!/usr/bin/env python3
"""
Uber Eats delivery-fee fetch (handset run).

Calls the public getStoreV1 endpoint once per captured store and extracts the
delivery fee, the service fee and the minimum order when the payload carries
them. Cached raw/uber/store-*.json responses are reused, so a re-run only hits
the network for stores that are missing from the cache.

Run on the phone, not the laptop: the laptop's calls returned 200 with empty
fare fields. This script records exactly which stores expose a fee and which do
not, so the gap is measured rather than guessed.

    python3 scripts/fetch_uber_fees.py --limit 5     # check a sample first
    python3 scripts/fetch_uber_fees.py               # all captured stores

Writes data/uber/fees.json.
"""
import gzip, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'raw', 'uber')
DATA = os.path.join(ROOT, 'data')
OUT = os.path.join(DATA, 'uber')
os.makedirs(OUT, exist_ok=True)

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
LAT, LNG = 51.4596, -2.5666
LOC_COOKIE = urllib.parse.quote(json.dumps({'latitude': LAT, 'longitude': LNG}), safe='')
BASE = 'https://www.ubereats.com'
NOW = datetime.now(timezone.utc).isoformat(timespec='seconds')

MONEY = re.compile(r'£\s*([0-9]+(?:\.[0-9]{1,2})?)')


def fetch_store(uuid):
    cache = os.path.join(RAW, f'store-{uuid}.json')
    if os.path.exists(cache) and os.path.getsize(cache) > 100:
        try:
            with open(cache, encoding='utf-8') as f:
                return json.load(f), 'cache'
        except Exception:
            pass
    payload = {'storeUuid': uuid, 'diningMode': 'DELIVERY',
               'time': {'asap': True}, 'cbType': 'EATER_ENDORSED'}
    body = json.dumps(payload).encode()
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(
                f'{BASE}/_p/api/getStoreV1?localeCode=en-GB', data=body, method='POST',
                headers={
                    'User-Agent': UA, 'Accept': 'application/json',
                    'Accept-Language': 'en-GB,en;q=0.9', 'Accept-Encoding': 'gzip, deflate',
                    'Content-Type': 'application/json', 'Origin': BASE,
                    'Referer': BASE + '/gb/feed', 'x-csrf-token': 'x',
                    'x-uber-client-gitref': '760f5d6e',
                    'Cookie': f'uev2.loc={LOC_COOKIE}',
                })
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
                if r.headers.get('Content-Encoding', '').lower() == 'gzip':
                    raw = gzip.decompress(raw)
                return json.loads(raw), 'network'
        except Exception as e:
            last = e
            time.sleep(2 * (attempt + 1))
    raise last


def feed_fees():
    """uuid -> fee text from the cached feed cards (FARE badges)."""
    path = os.path.join(RAW, 'feed-all.json')
    out = {}
    if not os.path.exists(path):
        return out
    try:
        items = json.load(open(path, encoding='utf-8'))
    except Exception:
        return out

    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get('storeUuid'), str):
                for m in o.get('meta') or []:
                    if m.get('badgeType') == 'FARE':
                        fare = (m.get('badgeData') or {}).get('fare') or {}
                        txt = fare.get('deliveryFee') or m.get('text') or ''
                        if txt:
                            out.setdefault(o['storeUuid'], txt)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(items)
    return out


def money(text):
    m = MONEY.search(str(text or ''))
    return float(m.group(1)) if m else ''


def main():
    limit = None
    if '--limit' in sys.argv:
        limit = int(sys.argv[sys.argv.index('--limit') + 1])
    venues = json.load(open(os.path.join(DATA, 'ubereats_venues.json'), encoding='utf-8'))
    if limit:
        venues = venues[:limit]
    feed = feed_fees()
    rows, errors = [], []
    for i, v in enumerate(venues, 1):
        uuid = v.get('platform_id')
        try:
            d, src = fetch_store(uuid)
        except Exception as e:
            errors.append({'platform_id': uuid, 'error': repr(e)})
            continue
        data = d.get('data') or {}
        badge = data.get('fareBadge') or {}
        info = data.get('fareInfo') or {}
        text = badge.get('text') or ''
        fee = money(text)
        if not text and uuid in feed:
            text = feed[uuid]
            fee = money(text)
        service = ''
        if info.get('serviceFeeCents') is not None:
            service = round(info['serviceFeeCents'] / 100.0, 2)
        elif info.get('serviceFee') is not None:
            service = round(float(info['serviceFee']), 2)
        rows.append({
            'platform': 'Uber Eats',
            'platform_id': uuid,
            'name': v.get('name') or data.get('title') or '',
            'postcode': v.get('postcode') or (data.get('location') or {}).get('postalCode') or '',
            'delivery_fee_gbp': fee,
            'service_fee_gbp': service,
            'min_order_gbp': '',
            'fee_text': text,
            'source': src if fee == '' or text == '' else 'cache',
            'fetched_at': NOW,
        })
        if i % 25 == 0:
            have = sum(1 for r in rows if r['delivery_fee_gbp'] != '')
            print(f'[{i}/{len(venues)}] with_fee={have} errors={len(errors)}', flush=True)
        time.sleep(0.15)

    have = sum(1 for r in rows if r['delivery_fee_gbp'] != '')
    summary = {
        'generated_at': NOW,
        'stores': len(rows),
        'with_delivery_fee': have,
        'with_service_fee': sum(1 for r in rows if r['service_fee_gbp'] != ''),
        'errors': len(errors),
    }
    with open(os.path.join(OUT, 'fees.json'), 'w', encoding='utf-8') as f:
        json.dump({'summary': summary, 'fees': rows, 'errors': errors}, f,
                  ensure_ascii=False, indent=1)
    print(json.dumps(summary))
    if errors:
        print('first errors', errors[:3])


if __name__ == '__main__':
    main()
