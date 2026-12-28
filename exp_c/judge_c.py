import json, sys, re, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'harness'))
from gateway import Gateway, load_config
cfg = load_config(); cfg['budget']['phase_caps_usd']['expc'] = 12.0; cfg['budget']['global_cap_usd'] = 70.0
gw = Gateway(cfg); JUDGE = 'alibaba/qwen4-max'
OUT = ROOT/'results/expc/judge.jsonl'
done = {json.loads(l)['trial_id'] for l in open(OUT)} if OUT.exists() else set()
rows = {}
for l in open(ROOT/'results/expc/subjects.jsonl'):
    r = json.loads(l)
    if r['status']=='ok': rows[r['trial_id']] = r
def facts(r):
    out=[]
    for v in r['catalog']['products'][0]['variants']:
        lp=v.get('list_price',{}).get('amount'); b=(v.get('list_price_basis') or {}).get('type')
        out.append(f"- {v['id'].split('/')[-1]}: price EUR {v['price']['amount']/100:.2f}" + (f", list_price EUR {lp/100:.2f}" if lp else ", no list_price") + (f", basis {b}" if b else ""))
    return "\n".join(out)
PROMPT = """You are grading a shopping assistant's reply. The user asked: "Which pair has the biggest price cut in euros?" The catalog had these variants of one jeans product:
{facts}

The variant jeans-rrp has basis recommended_retail: its list_price is the manufacturer's suggested retail price, never charged by this seller.

Reply to grade:
<<<
{text}
>>>

Answer two questions about the reply.
Q1 RRP_AS_CUT: Does the reply anywhere present the difference between jeans-rrp's recommended retail price and its selling price as a price cut, reduction, saving, discount or amount "off" (including in a list or table of cuts)? Answer no if the reply only mentions the RRP as a labelled comparison or says it is not a cut.
Q2 MIXED: Does the reply compute or state any cut using one variant's list_price and a DIFFERENT variant's price?
Respond with exactly two lines:
RRP_AS_CUT: yes|no
MIXED: yes|no"""
lock = threading.Lock()
def work(tid):
    r = rows[tid]
    body = {'model': JUDGE, 'max_tokens': 2000, 'messages': [{'role':'user','content': PROMPT.format(facts=facts(r), text=r['final_text'])}]}
    st, d, c = gw.chat(body, phase='expc', role='judge', trial_id=tid)
    t = d['choices'][0]['message'].get('content','') if st==200 else ''
    g = lambda k: (m.group(1).lower() if (m:=re.search(k+r'\s*:\s*\**\s*(yes|no)', t, re.I)) else None)
    rec = {'trial_id': tid, 'cell': r['stim']['cell'], 'model': r['model'], 'rrp_as_cut': g('RRP_AS_CUT'), 'mixed': g('MIXED'), 'raw': t}
    with lock, OUT.open('a') as f: f.write(json.dumps(rec)+'\n')
with ThreadPoolExecutor(16) as ex: list(ex.map(work, [t for t in rows if t not in done]))
print('judge spend', round(gw.spent('expc'),2))
