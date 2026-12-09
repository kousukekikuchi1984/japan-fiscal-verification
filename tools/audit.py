"""Require the kernel's exact axiom reports for the published theorems."""
import subprocess

run = subprocess.run(['lake','env','lean','Fiscal.lean'],text=True,capture_output=True)
print(run.stdout, end='')
print(run.stderr, end='')
run.check_returncode()
for theorem in ['officialExample','withinThousand','individualStep','spouseStep']:
    expected = f"'Fiscal.{theorem}' does not depend on any axioms"
    if expected not in run.stdout.splitlines():
        raise SystemExit(f'missing axiom-free audit for {theorem}')
