module
public import Veil

-- April pay change. Payroll days and the three-month average satisfy every
-- revision requirement. Old and new monthly grades differ by three steps.
veil module Revision
individual month : Nat
individual oldGrade : Nat
individual payGrade : Nat
individual assessed : Nat
#gen_state
after_init {
  let old ← pick { n // n ∈ [142000, 170000] }
  oldGrade := old.val
  assessed := old.val
  payGrade := if old.val = 142000 then 170000 else 142000
  month := 4
}
action advance {
  if month = 6 then
    assessed := payGrade
  if month < 7 then
    month := month + 1
}
invariant [timing] (month < 7 → assessed = oldGrade) ∧ (month = 7 → assessed = payGrade)
#gen_spec
#gen_executable
#model_check interpreted {} {} (sequential := true)
end Revision

-- Event-time abstraction: qualifying full-time employment and effective status
-- decisions. Leaving a job alone cannot decide dependent eligibility.
veil module Employment
individual working : Bool
individual dependent : Bool
#gen_state
after_init {
  working := false
  dependent := false
}
action hire {
  require working = false
  working := true
  dependent := false
}
action leaveJob {
  require working = true
  working := false
}
action recognizeDependent {
  require working = false
  dependent := true
}
action endRecognition {
  require dependent = true
  dependent := false
}
invariant [exclusive] ¬ (working = true ∧ dependent = true)
#gen_spec
#gen_executable
#model_check interpreted {} {} (sequential := true)
end Employment
