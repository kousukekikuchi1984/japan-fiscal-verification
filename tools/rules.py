"""Extract only main-text articles; supplementary provisions reuse numbers."""
import json
from sources import ROOT, contents, verify

LINKS = {
    'tax': [('income-tax', '89'), ('337AC0000000066', '118')],
    'salaryIncome': [('income-tax', '28'), ('332AC0000000026', '29_4')],
    'basic': [('income-tax', '86'), ('332AC0000000026', '41_16_2')],
    'spouseAllowance': [('income-tax', '83'), ('income-tax', '83_2')],
    'childAllowance': [('income-tax', '2'), ('income-tax', '84'), ('income-tax', '85')],
    'employeePremium': [('211AC0000000070', '160'), ('329AC0000000115', '81')],
    'shortTimeCovered': [('211AC0000000070', '3'), ('329AC0000000115', '12')],
    'Revision': [('211AC0000000070', '43'), ('329AC0000000115', '23')],
}

def articles(node):
    if isinstance(node, str) or node['tag'] == 'SupplProvision':
        return
    if node['tag'] == 'Article':
        yield node
        return
    for child in node['children']:
        yield from articles(child)

def main():
    verify()
    out = []
    for file in sorted({file for refs in LINKS.values() for file, _ in refs}):
        data = json.loads(contents(ROOT / 'sources' / (file + '.json.gz')))
        indexed = {a['attr']['Num']: a for a in articles(data['law_full_text'])}
        for model, refs in LINKS.items():
            for source, number in refs:
                if source == file:
                    out.append(dict(model=model, snapshot=file+'.json.gz', law=data['law_info'],
                                    revision=data['revision_info'], article=indexed[number]))
    return out

if __name__ == '__main__':
    print(json.dumps(main(), ensure_ascii=False, indent=2))
