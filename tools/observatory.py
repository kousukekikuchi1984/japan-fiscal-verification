"""Enumerate adjacent points within each measured window without bridging gaps."""
import csv
import json
from sources import ROOT

target = ROOT / 'findings'
with (target/'curve.csv').open() as source:
    curve = [{k:int(v) for k,v in row.items()} for row in csv.DictReader(source)]
events = []
maximum = None
for left, right in zip(curve, curve[1:]):
    if right['partner_gross'] - left['partner_gross'] != 1:
        continue
    for metric in ['individual_partial','household_partial']:
        burden = 1 - (right[metric] - left[metric])
        maximum = burden if maximum is None else max(maximum,burden)
        if burden > 1:
            events.append(dict(quantity=metric,gross=right['partner_gross'],drop=burden-1,
                               marginal_burden_numerator=burden,delta_gross=1))
static = json.loads((target/'static.json').read_text())
traceable = sum(all((ROOT / ref).is_file() for ref in f['source_references']) for f in static)
report = dict(source_traceability={'population':'published static witnesses with linked snapshots',
                                   'numerator':traceable,'denominator':len(static)},
              properties={
    'P001':'REFUTED','P002':'measured','P003':'REFUTED','P004':'measured',
    'P005':'UNKNOWN','P006':'UNKNOWN','P007':'UNKNOWN'},
    coverage={'denominator':None,'reason':'全対象条項の棚卸し未了'},
    verified_model_theorems=['withinThousand','officialExample','individualStep','spouseStep'],
    observed_maximum_burden={'numerator':maximum,'denominator':1},
    measured_points=len(curve),drops=events,
    unresolved=['被扶養者認定の収入見込みと加入日の個別判断','経過措置と自治体差'],
    regression_comparison=None)
(target/'observatory.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
