import Fiscal
open Fiscal

-- NTA 1410, 2026 transition to the constant salary-income rows.
example : [2190999,2191000,2191001,2192999,2193000,2195999,2196000,2199999,2200000].map
    salaryIncome = [1450999,1451000,1451000,1451000,1453000,1453000,1456000,1456000,1460000] := by decide

example : [740999,741000,741001].map salaryIncome = [0,1000,1001] := by decide
example : [4890000,4890001,6550000,6550001].map basic = [1040000,670000,670000,620000] := by decide
example : [619999,620000,620001,949999,950000,950001].map spouseAllowance =
    [380000,380000,380000,380000,380000,360000] := by decide
-- Tokyo table, grade 11(8). Payroll deduction, not cash payment.
example : premiumAt 142000 991 0 = 7036 + 12993 := by decide
example : premiumAt 142000 985 0 = 6993 + 12993 := by decide
example : premiumAt 142000 985 23 = 6993 + 163 + 12993 := by decide
example : employeePremium 0 = none := by decide

-- NTA 1191/1195 taxpayer-income boundaries and special allowance rows.
example : [9000000,9000001,9500000,9500001,10000000,10000001].map
    (fun income => spouseAllowanceFor income 950001) =
    [360000,240000,240000,120000,120000,0] := by decide
example : spouseAllowanceFor 9500001 620000 = 130000 := by decide
example : spouseAllowanceFor 9000000 1330001 = 0 := by decide

-- Tokyo table grade 11(8), with Category II long-term-care contributions.
example : premiumAt 142000 1150 0 = 8165 + 12993 := by decide
example : premiumAt 142000 1147 23 = 8144 + 163 + 12993 := by decide
example : annualPaidFor 142000 true > annualPaid 142000 := by decide

-- Compare the same P003 pair under two taxpayer salaries and a waived claim.
example : householdPartialAt 3600000 1690001 (annualPaid 300000) (annualPaid 142000) true -
    householdPartialAt 3600000 1690000 (annualPaid 300000) (annualPaid 142000) true = -999 := by decide
example : householdPartialAt 2400000 1690001 (annualPaid 200000) (annualPaid 142000) true -
    householdPartialAt 2400000 1690000 (annualPaid 200000) (annualPaid 142000) true = 1 := by decide
example : householdPartialAt 6000000 1690001 (annualPaid 500000) (annualPaid 142000) false -
    householdPartialAt 6000000 1690000 (annualPaid 500000) (annualPaid 142000) false = 1 := by decide

-- Income Tax Act Art. 2, 84, 85, one resident dependent child without income.
example : [ChildCase.none, .under16, .age16to18, .age19to22].map childAllowance =
    [0, 0, 380000, 630000] := by decide

example : householdPartialWithChild 6000000 1690001 (annualPaid 500000) (annualPaid 142000) true
    .age16to18 -
    householdPartialWithChild 6000000 1690000 (annualPaid 500000) (annualPaid 142000) true
    .age16to18 = -999 := by decide

example : householdPartialWithChild 6000000 1690000 (annualPaid 500000) (annualPaid 142000) true
    .under16 = householdPartial 1690000 (annualPaid 500000) (annualPaid 142000) := by decide
