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

private def householdGrades : List Nat := [142000, 134000, 150000]
private def individualGrades : List Nat := [170000, 160000, 180000]
private def childCases : List (String × ChildCase) :=
  [("none", .none), ("under16", .under16), ("age16to18", .age16to18), ("age19to22", .age19to22)]

/-- Evaluate every yen, storing the new value only when it changes. -/
private def stepChanges (start stop : Nat) (valueAt : Nat → Int) : Array (Nat × Int) := Id.run do
  let mut previous := valueAt start
  let mut points := #[(start, previous)]
  for gross in [start + 1 : stop + 1] do
    let value := valueAt gross
    if value != previous then
      points := points.push (gross, value)
      previous := value
  return points

private def salaryLookup : Json := Id.run do
  let minimum := 1300000
  let maximum := 2300000
  let endpoint := maximum + 1 + recoveryLimit
  -- The explorer only accepts claimant profiles with income below 9M.
  let spouseSteps := stepChanges minimum endpoint (fun gross => spouseAllowance (salaryIncome gross))
  let spouseAmounts := spouseSteps.toList.map (fun (_, value) => value.toNat)
  let mut partner := #[]
  let mut claimant := #[]
  for standard in householdGrades ++ individualGrades do
    for care in [false, true] do
      let paid := annualPaidFor standard care
      let burden := stepChanges minimum endpoint (fun gross => (gross : Int) - individualPartial gross paid)
      partner := partner.push (Json.mkObj
        [("standard", toJson standard), ("care", toJson care), ("premium", toJson paid),
         ("burden_steps", toJson burden)])
  for (gross, standard) in claimantProfiles do
    for care in [false, true] do
      let paid := annualPaidFor standard care
      let children := childCases.map fun (code, child) =>
        let amounts := spouseAmounts.map fun deduction =>
          (toString deduction, toJson (claimantPartial gross paid deduction child))
        (code, Json.mkObj [("deduction", toJson (childAllowance child)), ("partial", Json.mkObj amounts)])
      claimant := claimant.push (Json.mkObj
        [("gross", toJson gross), ("care", toJson care), ("premium", toJson paid),
         ("children", Json.mkObj children)])
  return Json.mkObj [("minimum", toJson minimum), ("maximum", toJson maximum),
    ("partner", Json.arr partner), ("claimant", Json.arr claimant), ("spouse_steps", toJson spouseSteps)]

private def fixedScenarios : IO Unit := do
  let mut household := #[]
  let mut individual := #[]
  for (gross, standard) in claimantProfiles do
    for partnerStandard in householdGrades do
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
  for standard in individualGrades do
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

def main (args : List String) : IO UInt32 := do
  match args with
  | [] => fixedScenarios
  | ["--salary-lookup"] => IO.println (Json.compress salaryLookup)
  | _ =>
    IO.eprintln "Usage: Scenarios [--salary-lookup]"
    return 2
  return 0
