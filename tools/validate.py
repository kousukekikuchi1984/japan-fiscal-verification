import json
from jsonschema import Draft202012Validator
from sources import ROOT

for schema, documents in [
    ('finding', ['findings/static.json','findings/temporal.json','findings/proof.json']),
    ('legal-rule', ['ir/articles.json'])]:
    validator = Draft202012Validator(json.loads((ROOT/'schemas'/f'{schema}.schema.json').read_text()))
    for name in documents:
        values = json.loads((ROOT/name).read_text())
        for value in values if isinstance(values,list) else [values]:
            validator.validate(value)
