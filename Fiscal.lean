import Std
import Fiscal.Rate

namespace Fiscal

/-- NTA 1410, salary only, tax year 2026. -/
def salaryIncome (gross : Nat) : Nat :=
  if gross ≤ 740999 then 0
  else if gross < 2191000 then gross - 740000
  else if gross < 2193000 then 1451000
  else if gross < 2196000 then 1453000
  else if gross < 2200000 then 1456000
  else if gross < 3600000 then gross / 4000 * 2800 - 80000
  else if gross < 6600000 then gross / 4000 * 3200 - 440000
  else if gross < 8500000 then gross * 9 / 10 - 1100000
  else gross - 1950000

/-- NTA 1199. -/
def basic (income : Nat) : Nat :=
  if income ≤ 4890000 then 1040000 else if income ≤ 6550000 then 670000
  else if income ≤ 23500000 then 620000 else if income ≤ 24000000 then 480000
  else if income ≤ 24500000 then 320000 else if income ≤ 25000000 then 160000 else 0

/-- NTA 1191/1195, tax year 2026. Resident non-elderly spouse, other
eligibility requirements assumed satisfied and no reciprocal claim. -/
def spouseAllowanceFor (claimantIncome spouseIncome : Nat) : Nat :=
  if claimantIncome > 10000000 then 0 else
    let (low, middle, high) :=
      if spouseIncome ≤ 950000 then (380000, 260000, 130000)
      else if spouseIncome ≤ 1000000 then (360000, 240000, 120000)
      else if spouseIncome ≤ 1050000 then (310000, 210000, 110000)
      else if spouseIncome ≤ 1100000 then (260000, 180000, 90000)
      else if spouseIncome ≤ 1150000 then (210000, 140000, 70000)
      else if spouseIncome ≤ 1200000 then (160000, 110000, 60000)
      else if spouseIncome ≤ 1250000 then (110000, 80000, 40000)
      else if spouseIncome ≤ 1300000 then (60000, 40000, 20000)
      else if spouseIncome ≤ 1330000 then (30000, 20000, 10000)
      else (0, 0, 0)
    if claimantIncome ≤ 9000000 then low
    else if claimantIncome ≤ 9500000 then middle
    else high

/-- The original benchmark uses the first taxpayer-income column. -/
def spouseAllowance (income : Nat) : Nat := spouseAllowanceFor 0 income

theorem officialExample : tax 7000000 = 974000 := by decide
theorem withinThousand (a b : Nat) (h : a / 1000 = b / 1000) : tax a = tax b := by
  unfold tax
  rw [h]

def premiumAt (standard health support : Nat) : Nat :=
  let halfShare := fun rate => (standard * rate + 9999) / 20000
  halfShare health + halfShare support + halfShare 1830

/-- Tokyo payroll deductions in 2026. A shared health/pension grade and
Category II long-term-care status are each assumed constant for all covered
months. Use the combined health/care rate before rounding the half-share. -/
def annualPaidFor (standard : Nat) (careCovered : Bool) : Nat :=
  let previousHealth := if careCovered then 1150 else 991
  let currentHealth := if careCovered then 1147 else 985
  3 * premiumAt standard previousHealth 0 + premiumAt standard currentHealth 0 +
  8 * premiumAt standard currentHealth 23

def annualPaid (standard : Nat) : Nat := annualPaidFor standard false

/-- Tokyo, December 2026: both spouses already insured. Selected common grades
only. Payroll withholding, no special rounding agreement, half yen down. -/
def employeePremium (standard : Nat) : Option Nat :=
  if [134000, 142000, 150000, 170000, 500000].contains standard then
    some (premiumAt standard 985 23)
  else none

private def partialAfter (gross paid spouseDeduction : Nat) : Int :=
  let income := salaryIncome gross
  (gross : Int) - paid - tax (income - basic income - paid - spouseDeduction)

def individualPartial (gross paid : Nat) : Int := partialAfter gross paid 0

/-- One resident child with no income, considered for the claimant's income tax
at year end. Other conditions of a dependent relative are assumed to hold. -/
inductive ChildCase where
  | none
  | under16
  | age16to18
  | age19to22
  deriving DecidableEq

/-- Income Tax Act Articles 2(1)(34-2, 34-3), 84 and 85. -/
def childAllowance : ChildCase → Nat
  | .none | .under16 => 0
  | .age16to18 => 380000
  | .age19to22 => 630000

def claimantPartial (gross paid spouseDeduction : Nat) (child : ChildCase) : Int :=
  partialAfter gross paid (spouseDeduction + childAllowance child)

/-- Claimant's salary and both paid deductible premiums are explicit inputs.
Only the designated claimant can apply the spouse allowance in this scenario. -/
def householdPartialWithChild (claimantGross partnerGross claimantPremium partnerPremium : Nat)
    (claimAllowance : Bool) (child : ChildCase) : Int :=
  let allowance := if claimAllowance then
    spouseAllowanceFor (salaryIncome claimantGross) (salaryIncome partnerGross) else 0
  claimantPartial claimantGross claimantPremium allowance child + individualPartial partnerGross partnerPremium

def householdPartialAt (claimantGross partnerGross claimantPremium partnerPremium : Nat)
    (claimAllowance : Bool) : Int :=
  householdPartialWithChild claimantGross partnerGross claimantPremium partnerPremium claimAllowance .none

def householdPartial (partnerGross claimantPremium partnerPremium : Nat) : Int :=
  householdPartialAt 6000000 partnerGross claimantPremium partnerPremium true

theorem spouseStep : householdPartial 1690001 (annualPaid 500000) (annualPaid 142000) <
    householdPartial 1690000 (annualPaid 500000) (annualPaid 142000) := by decide

#print axioms officialExample
#print axioms withinThousand
#print axioms spouseStep
end Fiscal

namespace Fiscal
/-- December 2026, fixed designated workplace, ordinary nonstudent aged 35,
indefinite contract, below three-quarter test, no minimum wage exemption. -/
def shortTimeCovered (weeklyMinutes : Nat) : Bool := weeklyMinutes ≥ 1200

example : employeePremium 142000 = some (6993 + 163 + 12993) := by decide
example : [1199,1200,1201].map shortTimeCovered = [false,true,true] := by decide

theorem individualStep : individualPartial 2069837 (annualPaid 170000) <
    individualPartial 2069836 (annualPaid 170000) := by decide
#print axioms individualStep
end Fiscal
