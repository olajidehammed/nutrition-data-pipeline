"""Validated nutrition ETL for fictional mass-based food records; standard library."""
import argparse
import csv
import hashlib
import html
import json
import logging
import math
import sqlite3
from collections import Counter
from datetime import date
from pathlib import Path
ROOT=Path(__file__).resolve().parent
NUTRIENTS=('energy_kcal','protein_g','fiber_g','iron_mg','calcium_mg')
MEALS={'Breakfast','Lunch','Dinner','Snack'}
FACTORS={'g':1,'kg':1000,'mg':.001}
FOOD_FIELDS=('food_id','food_name','food_group')+NUTRIENTS
INTAKE_FIELDS=('record_id','person_id','date','meal','food_id','amount','unit')
def read_csv(path, required):
    with Path(path).open(newline='',encoding='utf-8-sig') as f:
        r=csv.DictReader(f); headers=r.fieldnames or []
        if len(headers)!=len(set(headers)) or not set(required)<=set(headers):
            raise ValueError(f'Invalid headers in {Path(path).name}')
        yield from r

def numeric(value):
    x=float(value)
    if not math.isfinite(x):raise ValueError('nonfinite number')
    return x

def load_foods(path):
    foods={}
    for i,r in enumerate(read_csv(path,FOOD_FIELDS),1):
        if None in r or any(r.get(k) is None for k in FOOD_FIELDS):raise ValueError(f'Malformed food row {i}')
        f={k:r[k].strip() for k in FOOD_FIELDS[:3]}
        if not all(f.values()) or f['food_id'] in foods:raise ValueError(f'Blank or duplicate food field at row {i}')
        for k in NUTRIENTS:
            f[k]=numeric(r[k]);
            if f[k]<0:raise ValueError(f'Negative nutrient at food row {i}')
        foods[f['food_id']]=f
    if not foods:raise ValueError('Empty food composition table')
    return foods

def transform(path,foods):
    valid=[]; rejects=[]; seen=set()
    for i,r in enumerate(read_csv(path,INTAKE_FIELDS),1):
        def reject(code):rejects.append({'row':i,'reason':code})
        if None in r or any(r.get(k) is None for k in INTAKE_FIELDS):reject('malformed_row');continue
        r={k:r[k].strip() for k in INTAKE_FIELDS}
        if not all(r.values()):reject('blank_field');continue
        if r['record_id'] in seen:reject('duplicate_record');continue
        # Reserve only accepted IDs, allowing a corrected record after a rejected row.
        if r['food_id'] not in foods:reject('unknown_food');continue
        try:
            day=date.fromisoformat(r['date'])
            if day.isoformat()!=r['date']:raise ValueError()
        except ValueError:reject('invalid_date');continue
        if r['meal'] not in MEALS:reject('invalid_meal');continue
        unit=r['unit'].lower()
        if unit not in FACTORS:reject('unsupported_unit');continue
        try:
            grams=numeric(r['amount'])*FACTORS[unit]
            if not math.isfinite(grams) or not 0<grams<=10000:raise ValueError()
            amounts={k:foods[r['food_id']][k]*grams/100 for k in NUTRIENTS}
            if not all(math.isfinite(v) for v in amounts.values()):raise ValueError()
        except (ValueError,OverflowError):reject('invalid_amount');continue
        valid.append({k:r[k] for k in INTAKE_FIELDS[:5]}|{'grams':grams}|amounts)
        seen.add(r['record_id'])
    return valid,rejects

def load_db(conn,foods,rows):
    conn.execute('PRAGMA foreign_keys=ON')
    conn.executescript((ROOT/'schema.sql').read_text())
    fcols=FOOD_FIELDS; icols=INTAKE_FIELDS[:5]+('grams',)+NUTRIENTS
    with conn:
        conn.executemany(f"INSERT INTO food ({','.join(fcols)}) VALUES ({','.join('?' for _ in fcols)})",[tuple(f[k] for k in fcols) for f in foods.values()])
        conn.executemany(f"INSERT INTO intake ({','.join(icols)}) VALUES ({','.join('?' for _ in icols)})",[tuple(r[k] for k in icols) for r in rows])

def query(conn,sql):
    cur=conn.execute(sql);fields=[c[0] for c in cur.description]
    return [dict(zip(fields,r)) for r in cur.fetchall()],fields

def export_csv(path,rows,fields):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def report(summary,groups):
    esc=lambda v:html.escape(str(v))
    cards=''.join(f'<div class="metric"><small>{esc(k)}</small><strong>{esc(v)}</strong></div>' for k,v in [('Input rows',summary['input_rows']),('Accepted rows',summary['accepted_rows']),('Rejected rows',summary['rejected_rows']),('Observed person-days',summary['person_days'])])
    body=''.join(f'<tr><th>{esc(r["food_group"])}</th><td>{r["records"]}</td><td>{r["energy_kcal"]:,.1f}</td><td>{r["protein_g"]:,.1f}</td></tr>' for r in groups)
    issues=''.join(f'<li>{esc(k)}: {v}</li>' for k,v in summary['reject_reasons'].items()) or '<li>No rejected rows</li>'
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Nutrition ETL | Project 05</title><style>body{{font:16px system-ui;background:#f4f7f8;color:#183447;margin:0}}main{{max-width:1000px;margin:auto;padding:30px 20px}}h1{{font-size:clamp(25px,4vw,40px)}}section,.metric{{background:white;border:1px solid #dce4e8;border-radius:10px;padding:18px;margin-bottom:16px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}}strong{{display:block;font-size:28px;color:#17685f}}table{{border-collapse:collapse;width:100%}}td,th{{padding:10px;text-align:left;border-bottom:1px solid #dce4e8}}.scroll{{overflow:auto}}small{{color:#456}}a{{color:#17685f}}</style></head><body><main><small>DATA ENGINEERING · PROJECT 05</small><h1>Nutrition data pipeline</h1><p>Reproducible extraction, validation, mass conversion, nutrient calculations and SQLite reporting.</p><p><b>Synthetic demonstration only.</b> Food values are fictional; not suitable for dietary assessment or treatment.</p><div class="grid">{cards}</div><section><h2>Data quality</h2><ul>{issues}</ul><p>One primary reason per rejected row. Rejected rows are excluded from all nutrient totals.</p></section><section><h2>Food group totals</h2><div class="scroll"><table><thead><tr><th>Food group</th><th>Records</th><th>Energy (kcal)</th><th>Protein (g)</th></tr></thead><tbody>{body}</tbody></table></div><p>Totals across accepted records, not population estimates or adequacy assessments.</p></section><section><h2>Output files</h2><p><a href="summary.json">Quality summary</a> · <a href="food_groups.csv">Food group report</a> · <a href="daily_totals.csv">Synthetic daily totals</a> · <a href="rejects.csv">Rejection log</a></p><p>Observed person-days may be incomplete. No recipe yield, retention, portion density, usual intake or clinical interpretation is implemented.</p></section></main></body></html>'''

def run(food_path,intake_path,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    db=out/'nutrition.sqlite'
    if db.exists():raise FileExistsError('Output database exists; choose a new directory')
    foods=load_foods(food_path);rows,rejects=transform(intake_path,foods)
    with sqlite3.connect(':memory:') as conn:
        load_db(conn,foods,rows)
        daily,df=query(conn,'SELECT * FROM daily_totals ORDER BY person_id,date')
        groups,gf=query(conn,'SELECT * FROM food_group_totals ORDER BY food_group')
        if conn.execute('PRAGMA foreign_key_check').fetchall():raise ValueError('Foreign key check failed')
        with sqlite3.connect(db) as disk:conn.backup(disk)
    summary={'input_rows':len(rows)+len(rejects),'accepted_rows':len(rows),'rejected_rows':len(rejects),'food_count':len(foods),'person_days':len(daily),'reject_reasons':dict(sorted(Counter(r['reason'] for r in rejects).items())),'input_sha256':{k:hashlib.sha256(Path(p).read_bytes()).hexdigest() for k,p in [('foods',food_path),('intakes',intake_path)]}}
    export_csv(out/'daily_totals.csv',daily,df);export_csv(out/'food_groups.csv',groups,gf);export_csv(out/'rejects.csv',rejects,['row','reason'])
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');(out/'index.html').write_text(report(summary,groups),encoding='utf-8')
    logging.info('Accepted %s; rejected %s; observed person-days %s',len(rows),len(rejects),len(daily))
    return summary
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--foods',default='data/foods.csv');p.add_argument('--intakes',default='data/intakes.csv');p.add_argument('--out',default='reports');a=p.parse_args();logging.basicConfig(level=logging.INFO,format='%(levelname)s %(message)s');run(a.foods,a.intakes,a.out)
