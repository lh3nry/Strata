import Tribrach.Cards
import Lean.Data.Json
open Tribrach Cards
namespace Strata
structure Trace where
  name : String
  rt : String
  argv : List String
  deriving Lean.FromJson

abbrev vocab : Model where
  State := Trace
  Op := String
  Inv := fun _ => True
  step := fun _ t => t

def vals (a : List String) (flag : String) : List String :=
  (a.zip (a.drop 1 ++ ["<missing>"])).filterMap fun (k,v) =>
    if k == flag then some v else none

def active (t : Trace) : Bool :=
  vals t.argv "--mtp" == [t.rt] && vals t.argv "--spec" == ["4"] &&
  !(t.argv.contains "--draft")

def plain (t : Trace) : Bool :=
  !(t.argv.contains "--mtp") && !(t.argv.contains "--draft") &&
  vals t.argv "--spec" == ["2"]

theorem exclusive (t : Trace) (h : active t = true) : plain t = false := by
  simp [active] at h
  simp [plain, h.1.2]

-- #10362 permits recovery when the runtime path is missing. An explicit Off takes precedence.
def rules : List (Rule vocab) := [
  { name := "hip.off"
    plain := "Either explicit Off switch suppresses MTP and keeps plain depth 2."
    applies := fun _ op => ["draftingOff", "mtpOff"].contains op
    holds := fun _ _ t => plain t },
  { name := "hip.recover"
    plain := "Recover the sibling runtime at depth 4, including after explicit re-enablement."
    applies := fun _ op => ["recover", "resume"].contains op
    holds := fun _ _ t => active t } ]

def check (file : String) : IO UInt32 := do
  let data ← IO.ofExcept (Lean.Json.parse (← IO.FS.readFile file))
  let rows ← IO.ofExcept (Lean.fromJson? (α := List Trace) data)
  unless rows.map Trace.name == ["recover", "draftingOff", "mtpOff", "resume"] do
    throw (IO.userError "Unexpected scenario set")
  let mut failed := false
  for t in rows do
    let [r] := rules.filter (fun r => r.applies t t.name)
      | throw (IO.userError "Expected one applicable rule")
    let ok := r.holds t t.name t
    IO.println s!"{if ok then "PASS" else "FAIL"} {r.name} {t.name}"
    failed := failed || !ok
  return if failed then 2 else 0
end Strata

def main (args : List String) : IO UInt32 := do
  let [file] := args | throw (IO.userError "Expected a trace file")
  Strata.check file
