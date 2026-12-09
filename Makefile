.PHONY: verify model-check report dashboard
verify:
	python3 tools/sources.py
	python3 tools/rules.py | cmp - ir/articles.json
	python3 tools/compile_rate.py | cmp - Fiscal/Rate.lean
	lake build Fiscal
	python3 tools/audit.py
	lake env lean tests/reference_cases/Tax.lean
	lake env lean --run Observe.lean > findings/curve.tmp
	mv findings/curve.tmp findings/curve.csv
	python3 tools/report.py
	python3 tools/observatory.py
	lake env lean --run Scenarios.lean > findings/scenarios.tmp
	mv findings/scenarios.tmp findings/scenarios.json
	lake env lean --run Scenarios.lean --salary-lookup > findings/salary-lookup.tmp
	mv findings/salary-lookup.tmp findings/salary-lookup.json
model-check:
	lake build Veil
	python3 tools/temporal.py
report: verify
	cat findings/report.md

dashboard:
	python3 tools/dashboard.py
