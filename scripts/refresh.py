"""Fetch approved primary series. Fail closed on incomplete or inconsistent input."""
import csv
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import io
import json
import math
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CUTOFF = '2021-01-01'
TREAS = 'https://home.treasury.gov'
BASE = '/resource-center/data-chart-center/interest-rates'
FED = 'https://www.federalreserve.gov/releases/h10/hist/dat00_ch.htm'
RATES = {'ust-10y': ('par-yield-curve', 'daily_treasury_yield_curve'), 'ust-10y-real': ('par-real-yield-curve', 'daily_treasury_real_yield_curve')}
ALLOWED_SERIES = {'fx-usd-cny', *RATES}
TODAY = date.today().isoformat()
DEST = ROOT / 'docs/catalog.json'


def get(url):
    req = Request(url, headers={'User-Agent': 'Public Macro Dashboard (scheduled primary data refresh)', 'Accept': '*/*'})
    with urlopen(req, timeout=35) as page:
        final = page.geturl()
        if not final.startswith((TREAS + '/', 'https://www.federalreserve.gov/')):
            raise ValueError('Unexpected source redirect')
        raw = page.read(4_000_001)
    if len(raw) > 4_000_000:
        raise ValueError('Data response exceeds limit')
    return raw


def check(d, v, lower, upper):
    return date.fromisoformat(d).isoformat() == d and CUTOFF <= d <= TODAY and math.isfinite(v) and lower <= v <= upper


def treasury_csv(raw):
    rd = csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    headers = {k.strip().casefold(): k for k in (rd.fieldnames or [])}
    if not {'date', '10 yr'} <= headers.keys():
        raise ValueError('Missing Treasury Date / 10 Yr headers')
    points = {}
    for row in rd:
        vals = row[headers['10 yr']]
        if not vals or vals.strip().upper() in {'N/A', 'ND', 'NA', '.'}:
            continue
        raw_date = row[headers['date']].strip()
        d = (date.fromisoformat(raw_date) if '-' in raw_date else datetime.strptime(raw_date, '%m/%d/%Y').date()).isoformat()
        if d < CUTOFF:
            continue
        v = float(vals)
        if not check(d, v, -10, 35) or (d in points and points[d] != v):
            raise ValueError('Invalid Treasury date / rate')
        points[d] = v
    return points


def validate_artifact(raw, entry):
    if len(raw) != entry['bytes'] or sha256(raw).hexdigest() != entry['sha256']:
        raise ValueError(f"Treasury artifact changed during request: {entry['path']}")
    return raw


def get_treasury(kind, manifest):
    slug, legacy = RATES[kind]
    records = {a['path']: a for a in manifest['artifacts']}
    prefix = f'{BASE}/daily-treasury-rate-archives/{slug}-rates-'
    current = f'{BASE}/current-month/{slug}/csv/current-month.csv'
    required = [prefix+'2020-2023.csv', current]
    year = int(manifest['effective_date'][:4])
    required += [prefix+str(y)+'.csv' for y in range(2024, year+1) if prefix+str(y)+'.csv' in records]
    for y in range(2024, year):
        if prefix+str(y)+'.csv' not in required:
            raise ValueError(f'Missing Treasury archive year {y}')
    with ThreadPoolExecutor(max_workers=5) as pool:
        batches = list(pool.map(lambda p: treasury_csv(validate_artifact(get(TREAS+p), records[p])), required))
    merged = {}
    for batch in batches:
        for d,v in batch.items():
            if d in merged and merged[d] != v:
                raise ValueError(f'Conflicting Treasury date: {d}')
            merged[d] = v
    if max(merged, default='') != manifest['effective_date']:
        raise ValueError(f'{legacy}: incomplete most recent period')
    return merged


class FedTable(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.active = False
        self.in_cell = False
        self.current = []
        self.rows = []
    def handle_starttag(self, tag, attrs):
        if tag == 'table':
            self.active = 'Historical Rates for the Chinese Renminbi' in dict(attrs).get('title','')
        if self.active and tag == 'tr':
            self.current = []
        if self.active and tag in ('th', 'td'):
            self.in_cell = True
            self.current.append('')
    def handle_data(self, data):
        if self.active and self.in_cell:
            self.current[-1] += data
    def handle_endtag(self, tag):
        if tag in ('th', 'td'):
            self.in_cell = False
        if self.active and tag == 'tr':
            self.rows.append([c.strip() for c in self.current])
        if tag == 'table':
            self.active = False


def fx_points(raw):
    parser = FedTable()
    parser.feed(raw.decode('utf-8'))
    fx = {}
    for row in parser.rows:
        if len(row) != 2:
            continue
        dt, val = row
        if dt.lower() == 'date' or val == 'ND':
            continue
        d = datetime.strptime(dt, '%d-%b-%y').date().isoformat()
        if d < CUTOFF:
            continue
        v = float(val)
        if not check(d, v, 2, 15) or (d in fx and fx[d] != v):
            raise ValueError('Invalid FX rate / date')
        fx[d] = v
    return fx


def main():
    topics = json.loads((ROOT/'scripts/public-topics.json').read_text())
    assert {m[0] for t in topics for m in t['metrics'] if m[4] == 'series'} == ALLOWED_SERIES
    manifest = json.loads(get(TREAS+'/api/rates/manifest.json'))
    if manifest['schema_version'] != 1 or manifest['complete'] is not True:
        raise ValueError('Incomplete Treasury manifest')
    with ThreadPoolExecutor(max_workers=3) as pool:
        yields = {k: pool.submit(get_treasury, k, manifest) for k in RATES}
        fx = pool.submit(lambda: fx_points(get(FED)))
        checked = {k: f.result() for k,f in yields.items()}
        checked['fx-usd-cny'] = fx.result()
    previous = json.loads(DEST.read_text()) if DEST.exists() else {}
    series = {k: sorted(v.items()) for k,v in sorted(checked.items())}
    for k,v in series.items():
        if len(v) < 1000 or v[0][0] > '2021-01-06':
            raise ValueError(f'{k}: expected continuous archive from January 2021')
        prev = {d for d,_ in previous.get('series',{}).get(k,[])}
        if prev - {d for d,_ in v}:
            raise ValueError(f'{k}: source would unexpectedly remove earlier dates')
    revised = previous.get('revised') if previous.get('series') == json.loads(json.dumps(series)) else datetime.now(timezone.utc).date().isoformat()
    doc = {'revised':revised,'topics':topics,'series':series}
    tmp = DEST.with_suffix('.tmp')
    tmp.write_text(json.dumps(doc, ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    tmp.replace(DEST)
    print({k:(len(v),v[0],v[-1]) for k,v in series.items()})


if __name__ == '__main__':
    main()
