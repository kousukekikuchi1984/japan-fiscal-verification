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
