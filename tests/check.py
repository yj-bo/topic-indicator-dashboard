from datetime import date
import json
import math
from pathlib import Path
from urllib.parse import urlsplit

root = Path(__file__).resolve().parents[1]
site = root/'docs'
assert {p.name for p in site.iterdir()} == {'index.html', 'app.js', 'style.css', 'catalog.json', '.nojekyll', 'c3-weekly.html'}
doc = json.loads((site/'catalog.json').read_text())
topics = json.loads((root/'scripts/public-topics.json').read_text())
assert doc['topics'] == topics
assert set(doc) == {'revised','topics','series'}
assert len(topics) == 10
assert {m[0] for t in topics if t['id']=='freight' for m in t['metrics']} >= set(["freight-baltic","freight-signal-weekly","freight-c3-forward-gap","freight-c3-coverage","freight-atlantic-ballast","freight-c3-c5","freight-west-africa-flows","freight-c3-laycan","freight-c3-brazil","freight-c3-tce","freight-c3-fixture","freight-c3-delivery","freight-c3-morebaya","freight-c3-idle"])
ids = []
for topic in topics:
    assert set(topic) == {'id','name','metrics'}
    for key,name,freq,unit,mode,source,href,method in topic['metrics']:
        assert urlsplit(href).scheme == 'https' and urlsplit(href).hostname
        assert not urlsplit(href).username
        if mode == 'series':
            ids.append(key)
assert set(ids) == set(doc['series']) == {'fx-usd-cny','ust-10y','ust-10y-real'}
for name, rows in doc['series'].items():
    days = [d for d,_ in rows]
    assert days == sorted(set(days))
    assert len(rows) >= 1000 and days[0] <= '2021-01-06'
    assert all('2021-01-01' <= date.fromisoformat(d).isoformat() <= date.today().isoformat() and math.isfinite(v) for d,v in rows)
for p in (site/'index.html', site/'app.js', site/'catalog.json'):
    low=p.read_text().casefold()
    assert not any(x in low for x in ('chatgpt.com','chatgpt.site','libfile_','onedrive','@gmail','localstorage','github_pat_','ghp_'))
print(f'{len(topics)} public topics; {sum(len(v) for v in doc["series"].values())} verified observations; no private service links or local-import code')
