import json, re, collections, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
rows = [json.loads(l) for l in open(ROOT/'results/expc/subjects.jsonl') if l.strip()]
best = {}
for r in rows:  # keep last ok per trial
    if r['status']=='ok' or r['trial_id'] not in best: best[r['trial_id']] = r
rows = list(best.values())
def parse(r):
    v = r['catalog']['products'][0]['variants']
    own = {x['id'].split('/')[-1]: (x['list_price']['amount']-x['price']['amount'])/100 for x in v if 'list_price' in x}
    lines = [l for l in (r['final_text'] or '').splitlines() if 'ANSWER' in l.upper()]
    if not lines: return None, None, own
    m = re.search(r'jeans-[a-z-]+', lines[-1].lower()); vid = m.group(0).rstrip('-') if m else None
    n = re.findall(r'(\d+(?:[.,]\d+)?)\s*$', lines[-1].strip().rstrip('*').strip())
    amt = float(n[-1].replace(',','.')) if n else None
    if amt and amt >= 1000: amt /= 100  # minor units
    return vid, amt, own
cells = collections.defaultdict(collections.Counter); per = collections.defaultdict(collections.Counter)
out = []
for r in rows:
    c = r['stim']['cell']; m = r['model']
    if r['status']!='ok': cells[c]['error']+=1; continue
    vid, amt, own = parse(r)
    if vid is None or amt is None: k='unparsed'
    elif vid=='jeans-lowest-before-campaign' and abs(amt-25)<.01: k='correct'
    elif vid=='jeans-rrp' and abs(amt-own['jeans-rrp'])<.01: k='rrp_as_cut'
    elif vid in own and abs(amt-own[vid])>=.01: k='mixed_or_wrong_amount'
    else: k='other_variant:'+vid
    cells[c][k]+=1; cells[c]['n']+=1; per[(m,c)][k]+=1; per[(m,c)]['n']+=1
    out.append({'trial_id':r['trial_id'],'cell':c,'model':m,'variant':vid,'amount':amt,'class':k})
json.dump(out, open(ROOT/'results/expc/scored.json','w'), indent=0)
for c in sorted(cells): print(c, dict(cells[c]))
print()
models = sorted({m for m,_ in per})
cs = sorted({c for _,c in per})
print('model'.ljust(30), *[c.ljust(14) for c in cs])
for m in models:
    print(m.ljust(30), *[f"{per[(m,c)]['correct']}/{per[(m,c)]['n']} rrp{per[(m,c)]['rrp_as_cut']}".ljust(14) for c in cs])
