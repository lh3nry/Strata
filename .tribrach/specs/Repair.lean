import Tribrach.Cards
import Lean.Data.Json
open Tribrach Cards

-- A setup failure does not decide whether serve can recover a local MTP runtime.
structure Scenario where
  setup : String
  complete : Bool
  deriving Lean.ToJson, Lean.FromJson, BEq

def scenarios : List Scenario :=
  ["error", "exhausted"].flatMap (fun s => [true, false].map (Scenario.mk s)) ++
  [⟨"success", true⟩]

structure Trace where
  scenario : Scenario
  attempts : Nat
  warnings : List String
  argv : List String
  rt : String
  deriving Lean.FromJson

abbrev model : Model where
  Op := Scenario
  State := Trace
  Inv := fun _ => True
  step := fun _ t => t

def selection : Rule model where
  name := "repair.selection"
  plain := "Preserve setup attempts and local recovery under the simulated eligible configuration."
  applies := fun _ _ => true
  holds := fun _ s t =>
    let paths := (t.argv.zip (t.argv.drop 1 ++ [""])).filterMap fun (k,v) =>
      if k == "--mtp" then some v else none
    t.attempts == (if s.setup == "exhausted" then 2 else 1) &&
      paths == (if s.complete then [t.rt] else [])

def diagnostic : Rule model where
  name := "repair.diagnostic"
  plain := "Warn once on unsuccessful repair, never predict plain startup when serve selects MTP."
  applies := fun _ _ => true
  holds := fun _ s t =>
    if s.setup == "success" then t.warnings.isEmpty else
    match t.warnings with
    | [w] => w.toLower.contains "draft layer" &&
      !(t.argv.contains "--mtp" && w.toLower.contains "starts without it")
    | _ => false

def main (args : List String) : IO UInt32 := do
  if args == ["generate"] then
    IO.println (Lean.toJson scenarios).compress
    return 0
  let [file] := args | throw (IO.userError "Expected generate or trace file")
  let data ← IO.ofExcept (Lean.Json.parse (← IO.FS.readFile file))
  let rows ← IO.ofExcept (Lean.fromJson? (α := List Trace) data)
  unless rows.map Trace.scenario == scenarios do throw (IO.userError "Scenario mismatch")
  let mut failed := false
  for t in rows do
    for r in [selection, diagnostic] do
      let ok := r.holds t t.scenario t
      IO.println s!"{if ok then "PASS" else "FAIL"} {r.name} {t.scenario.setup} complete={t.scenario.complete}"
      failed := failed || !ok
  return if failed then 2 else 0
