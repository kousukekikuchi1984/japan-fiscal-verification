"""Read model evaluations, retain the exact one-yen witnesses and recovery."""
import csv
import hashlib
import json
from sources import ROOT, verify

def main():
    verify()
    target = ROOT / 'findings'
    with (target / 'curve.csv').open() as stream:
        rows = [{k: int(v) for k, v in r.items()} for r in csv.DictReader(stream)]
    model_input = ['Fiscal.lean','Fiscal/Rate.lean','ir/tax-rate.json','lean-toolchain']
    model = hashlib.sha256(b'\0'.join((ROOT / name).read_bytes() for name in model_input)).hexdigest()
    findings = []
    for key, prop, center, theorem in [
        ('individual_partial', 'P001', 2069836, 'individualStep'),
        ('household_partial', 'P003', 1690000, 'spouseStep')]:
        values = {r['partner_gross']: r[key] for r in rows}
        before, after = values[center], values[center+1]
        assert after < before
        recovery = next((g for g in range(center+1, center+2101) if values[g] >= before), None)
        findings.append(dict(property_id=prop, status='REFUTED', classification='policy_property_violation',
            finding_id='JP-2026-'+prop+'-01',
            cause=('課税標準の千円未満切捨て' if prop == 'P001' else '配偶者特別控除が38万円から36万円へ減少'),
            model_files=model_input, quantity=key, legal_snapshot='2026-12-09', income_year=2026, jurisdiction='JP',
            model_sha256=model, artifact='Fiscal.'+theorem, engine='Lean', review_status='pending',
            source_references=['ir/articles.json','sources/catalog.json','sources/1410.html',
                               'sources/1199.html','sources/2260.html','sources/tokyo.pdf',
                               'sources/tokyo-r7.pdf'] + (['sources/1191.html','sources/1195.html'] if prop == 'P003' else []),
            assumptions=['給与所得のみ、夫婦35歳、本人給与600万円、他の税額控除なし',
                         '協会けんぽ東京、翌月給与控除。本人標準報酬50万円、配偶者は探索区間ごとに14.2万円または17万円。雇用保険等の控除は対象外',
                         '算出所得税段階。復興特別所得税、住民税、給付、最終納付額の丸めを除く'],
            before={'gross':center,'partial':before}, after={'gross':center+1,'partial':after},
            delta_gross=1, drop=before-after, marginal_burden={'numerator':1+before-after,'denominator':1},
            recovery_gross=recovery, additional_from_after=recovery-center-1 if recovery else None))
    proof = dict(property_id='TAX-ROUNDING',status='PROVEN',engine='Lean',
                 artifact='Fiscal.withinThousand', legal_snapshot='2026-12-09',
                 assumptions=['非負整数の二つの課税標準の千円未満切捨て結果が等しい'],
                 statement='算出所得税額が等しい', source_references=['ir/tax-rate.json'],
                 model_sha256=model, axioms=[], review_status='pending')
    (target/'proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
    (target/'static.json').write_text(json.dumps(findings,ensure_ascii=False,indent=2)+'\n')
    (target/'report.md').write_text('# 令和8年分・算出所得税段階の検査\n\n'
        '|命題|配偶者給与の変化（円）|部分手取り減少額|回復する給与|\n|---|---:|---:|---:|\n'
        + ''.join(f"|{f['property_id']}|{f['before']['gross']} → {f['after']['gross']}|{f['drop']}|{f['recovery_gross']}|\n" for f in findings)
        +'\n前年12月から標準報酬等級を固定。完全な手取りに対する結論は未検証。P005・P006・P007は未検証。\n')
if __name__ == '__main__':
    main()
