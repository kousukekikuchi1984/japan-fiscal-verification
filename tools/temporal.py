"""Record a completed exploration; diagnostics alone cannot establish success."""
import json
import re
import subprocess
from sources import ROOT, verify

verify()
run = subprocess.run(['lake','env','lean','models/veil/Revision.lean'], cwd=ROOT,
                     text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
print(run.stdout, end='')
counts = re.findall(r'No violation\s*\(explored\s+(\d+)\s+states?\)',run.stdout)
if run.returncode or len(counts) != 2 or 'Violation:' in run.stdout:
    raise SystemExit('Veil exploration did not report success')
row = dict(property_id='T001', status='BOUNDED_PASS', engine='Veil',
           artifact='models/veil/Revision.lean', legal_snapshot='2026-12-09',
           assumptions=['4月に固定給変動、随時改定の全要件成立、期間中は在職継続'],
           search_bounds='April through July, one transition per month, no depth cutoff',
           states=int(counts[0]), source_references=['sources/pay.html','ir/articles.json'])
employment = dict(row, property_id='T002', states=int(counts[1]),
                  search_bounds='Event steps, two Boolean flags, no depth cutoff',
                  assumptions=['適用雇用への就職時に扶養離脱。扶養認定は外部審査済みのイベント'],
                  source_references=['sources/short.html','ir/articles.json'])
(ROOT/'findings/temporal.json').write_text(json.dumps([row, employment],ensure_ascii=False,indent=2)+'\n')
