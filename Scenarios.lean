import Fiscal
import Lean.Data.Json

open Fiscal Lean

/-- Maximum additional salary after the boundary considered for recovery. -/
private def recoveryLimit : Nat := 4100

private def comparePair (gross : Nat) (netAt : Nat → Int) : List (String × Json) :=
  let before := netAt gross
  let after := netAt (gross + 1)
  let recovery := if after < before then
    (List.range' (gross + 2) recoveryLimit).find? (fun salary => netAt salary ≥ before)
    else none
  [("gross_before", toJson gross), ("gross_after", toJson (gross + 1)),
   ("before", toJson before), ("after", toJson after), ("change", toJson (after - before)),
   ("recovery_gross", toJson recovery)]

/-- Three salary/grade pairs from the common health/pension Tokyo table. -/
private def claimantProfiles : List (Nat × Nat) :=
  [(6000000, 500000), (3600000, 300000), (2400000, 200000)]

def main : IO Unit := do
  let mut household := #[]
  let mut individual := #[]
  for (gross, standard) in claimantProfiles do
    for partnerStandard in [142000, 134000, 150000] do
      for claimantCare in [false, true] do
        for partnerCare in [false, true] do
          for claim in [true, false] do
            let claimantPaid := annualPaidFor standard claimantCare
            let partnerPaid := annualPaidFor partnerStandard partnerCare
            let netAt := fun salary => householdPartialAt gross salary claimantPaid partnerPaid claim
            household := household.push (Json.mkObj <|
              [("claimant_gross", toJson gross), ("claimant_standard", toJson standard),
               ("claimant_care", toJson claimantCare), ("spouse_claim", toJson claim),
               ("partner_standard", toJson partnerStandard), ("partner_care", toJson partnerCare),
               ("allowance_before", toJson (if claim then
                 spouseAllowanceFor (salaryIncome gross) (salaryIncome 1690000) else 0)),
               ("allowance_after", toJson (if claim then
                 spouseAllowanceFor (salaryIncome gross) (salaryIncome 1690001) else 0)),
               ("claimant_premium", toJson claimantPaid), ("partner_premium", toJson partnerPaid)]
              ++ comparePair 1690000 netAt)
  for standard in [170000, 160000, 180000] do
    for care in [false, true] do
      let paid := annualPaidFor standard care
      let netAt := fun salary => individualPartial salary paid
      -- Search up to 1,000 yen after the original before point for a moved tax step.
      let nearby := (List.range' 2069837 1000).find? (fun gross => netAt gross < netAt (gross - 1))
      individual := individual.push (Json.mkObj <|
        [("partner_standard", toJson standard), ("partner_care", toJson care),
         ("partner_premium", toJson paid), ("nearby_drop_gross", toJson nearby)]
        ++ comparePair 2069836 netAt)
  IO.println <| Json.pretty <| Json.mkObj
    [("income_year", toJson (2026 : Nat)), ("legal_snapshot", toJson "2026-12-09"),
     ("recovery_limit", toJson recoveryLimit), ("P003", Json.arr household), ("P001", Json.arr individual)]
