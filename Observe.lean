import Fiscal
open Fiscal

def main : IO Unit := do
  IO.println "partner_gross,individual_partial,household_partial"
  for center in [1690000, 2069837] do
    for i in [0:2103] do
      let g := center - 2 + i
      IO.println s!"{g},{individualPartial g (annualPaid (if center = 1690000 then 142000 else 170000))},{householdPartial g (annualPaid 500000) (annualPaid (if center = 1690000 then 142000 else 170000))}"
