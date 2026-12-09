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

/-- NTA 1191/1195. Resident non-elderly spouse, claimant income ≤ 9M. -/
def spouseAllowance (income : Nat) : Nat :=
  if income ≤ 950000 then 380000 else if income ≤ 1000000 then 360000
  else if income ≤ 1050000 then 310000 else if income ≤ 1100000 then 260000
  else if income ≤ 1150000 then 210000 else if income ≤ 1200000 then 160000
  else if income ≤ 1250000 then 110000 else if income ≤ 1300000 then 60000
  else if income ≤ 1330000 then 30000 else 0

theorem officialExample : tax 7000000 = 974000 := by decide
theorem withinThousand (a b : Nat) (h : a / 1000 = b / 1000) : tax a = tax b := by
  unfold tax
  rw [h]

def premiumAt (standard health support : Nat) : Nat :=
  let halfShare := fun rate => (standard * rate + 9999) / 20000
  halfShare health + halfShare support + halfShare 1830

/-- January-December payroll, preceding-month deduction. R7 until February
coverage, new health rate in March, support starts April. Held grade. -/
def annualPaid (standard : Nat) : Nat :=
  3 * premiumAt standard 991 0 + premiumAt standard 985 0 +
  8 * premiumAt standard 985 23

/-- Tokyo, December 2026: both spouses already insured. Selected common grades
only. Payroll withholding, no special rounding agreement, half yen down. -/
def employeePremium (standard : Nat) : Option Nat :=
  if [134000, 142000, 150000, 170000, 500000].contains standard then
    some (premiumAt standard 985 23)
  else none

/-- Claimant earns 6M. Paid deductible premiums are explicit scenario inputs. -/
def householdPartial (partnerGross claimantPremium partnerPremium : Nat) : Int :=
  let main := salaryIncome 6000000
  let partner := salaryIncome partnerGross
  (6000000 + partnerGross : Nat) - (claimantPremium : Int) - partnerPremium
    - tax (main - basic main - spouseAllowance partner - claimantPremium)
    - tax (partner - basic partner - partnerPremium)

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

def individualPartial (gross paid : Nat) : Int :=
  let income := salaryIncome gross
  (gross : Int) - paid - tax (income - basic income - paid)

theorem individualStep : individualPartial 2069837 (annualPaid 170000) <
    individualPartial 2069836 (annualPaid 170000) := by decide
#print axioms individualStep
end Fiscal
