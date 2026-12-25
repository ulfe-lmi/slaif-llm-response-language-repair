# 058-a Keep teacher decision pointers on the response that determined them

Status: FINAL

## Identity

Create one bounded PR on `oap/058-gams-retry-provenance`, based on verified
default-branch commit `0c14088b48f8d49243ef013aaba076ff47d0c46d`.

## Provenance

- H: Owner authorized the GaMS dataset work, both existing foreground coding
  panes and continued collection.
- A: PLAN and ARCHITECTURE require complete model-exchange provenance, stable
  ID joins, resumable attempts and trainer lineage; preserve every exact raw
  exchange and retry link.
- E: Review of merged 057 code found `TeacherQueue._teacher_stage` returns the
  parsed result from a later successful retry, while `run_target` stores the
  first exchange ID in `Decision.label_exchange_id` and
  `Decision.verify_exchange_id`.
- I: The second existing foreground pane independently checks the changed diff
  and runs only named focused regression checks.
- C: No open CRIT entries apply; this bounded D0 correction does not introduce
  or adjudicate critical debt.

## Current verified state

PR #64 is merged to main at `0c14088b48f8d49243ef013aaba076ff47d0c46d`. Its
report is remotely verified and all four required checks are green. The owner
authorized collection remains active and its private exchange archive must be
preserved. Existing 057 order, report, branch and history are immutable.

## Governance

Preserve all governed source bytes and CI behavior. Use the accepted main
revision above. No new milestone, evaluation gate, runtime proxy change, or
deployment action.

## Goal and dependencies

Make each persisted label/verification exchange pointer identify the attempt
whose parsed response determined that stage result. Under the existing bounded
retry contract, successful parsing returns immediately, so that attempt is the
last exchange ID in the stage; an exhausted stage points to its final attempt.
All attempts remain archived and linked by `retry_of`.

## Scope

One source correction in `scripts/gams_dataset/teacher.py`, focused retry
regressions in `scripts/gams_dataset/test_teacher_export.py`, and a concise
operator note in `scripts/gams_dataset/README.md` if needed to explain pointer
semantics. No raw text, prompts, keys, or response bodies in public files.

## Non-goals

Do not redesign the teacher schema, add exchange fields for other stages,
change retry counts/backoff, alter decisions or labels, add a new reconciliation
framework, change product proxy code, alter CI, run another full local suite,
start training, or deploy. Do not edit historical 057 records or raw exchanges.

## Files and boundaries

Inspect the existing stage retry implementation, all existing decision pointer
assignments, current focused tests and trainer export lineage only. Preserve
unrelated and untracked work. Do not read, emit or copy private row content into
the PR. Keep model usage out of implementation and tests.

## Requirements

1. For label and verification stages, point persisted decision fields at the
   attempt that produced the stage's parsed result. If retries are exhausted,
   point at the final attempt that establishes the failure. Keep null only when
   no exchange was dispatched.
2. Preserve stage outcomes, retries, attempt counts, response handling, archived
   request/response bytes, retry links, decision labels and export format.
3. Add focused regressions proving a successful later parseable retry is the
   stored pointer for both label and verification, and an exhausted retry
   points at the final attempt. Assert the raw archived attempts remain
   unchanged.
4. Update the adjacent operator documentation only to state the pointer rule
   and that the archive retains every attempt.
5. Have the other existing foreground pane independently review the final diff
   and run the focused checks. Report exact commands, outcomes and tested SHA.

## Acceptance criteria

The focused regressions pass against the actual `TeacherQueue` entry point;
successful and exhausted retry lineage is correct; archive immutability and all
pre-existing behaviors in the focused module remain intact; no unrelated paths
change; no secrets or private text enter the PR. Required final-head CI checks
must pass before strategic review and any development merge.

## Verification

Run the named focused retry tests/module only, plus the required existing PR CI.
Do not run a full local suite or create tests/gates outside this scope. Include
one regression for malformed-response retry and one for transport retry if the
existing fixtures support both without new harnesses. Preserve failures and
label each result with the exact source SHA.

## Local setup and constraints

Keep the current Qwen collection controller running. Pause the Mistral teacher
supervisor only while source files are being edited or reconciled, then resume
using its existing owner-controlled procedure; do not discard pending work.
No additional model calls are needed for this correction. Keep credentials and
all private text in their existing owner-only storage. No deployment.

## Documentation

Only the bounded pointer clarification in the adjacent dataset README.

## Git and report publication

Create one PR from the specified branch. Preserve 057 history. The primary
foreground pane publishes the implementation and truthful final report; the
secondary pane reviews and runs focused checks but does not merge. Strategy
independently reviews the final head and may authorize development merge only
after required checks pass. No deployment.

## Decision classification

D0 — deterministic provenance correction within the existing dataset contract.

## Deferred human adjudication

- Decision: NONE

```oap-metadata
{
  "id": "058-a",
  "title": "Keep teacher decision pointers on the determining retry",
  "objective": "058",
  "status": "FINAL",
  "phase": "GAMS_DATASET_PROVENANCE",
  "repository": "ulfe-lmi/slaif-llm-response-language-repair",
  "default_branch": "main",
  "base_sha": "0c14088b48f8d49243ef013aaba076ff47d0c46d",
  "branch": "oap/058-gams-retry-provenance",
  "pr_mode": "CREATE_NEW_PR",
  "pr": null,
  "dependencies": ["057"],
  "local_work": "Preserve all local, untracked, private and historical work.",
  "prior_review": "PR #64 merged at the pinned base; report 057-a remotely verified; all four final checks passed.",
  "provenance": [
    {"kind": "H", "reference": "Owner-authorized 057 dataset work, continued collection, and both existing foreground coding panes."},
    {"kind": "A", "reference": "PLAN/ARCHITECTURE exchange completeness, retry provenance, stable ID joins and trainer lineage."},
    {"kind": "E", "reference": "Merged teacher.py stores exchange_ids[0] although a later attempt can produce the parsed stage result."},
    {"kind": "I", "reference": "Independent focused review by the second existing foreground coding pane."},
    {"kind": "C", "reference": "No applicable open CRIT entries; no critical debt introduced."}
  ],
  "decision_class": "D0",
  "lr": ["LR-003", "LR-004", "LR-006", "LR-008", "LR-009"],
  "relevant_gates": [],
  "required_checks": ["Application baseline", "Research reproducibility", "OAP bootstrap acceptance", "OAP report history"],
  "governance_ref": "0c14088b48f8d49243ef013aaba076ff47d0c46d",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "19841e478c5ea6a9fd711add8a88eacffa5fadb9e21e37a07f21a92df69bfdf4",
    "ARCHITECTURE.md": "503f417d7d54279ce2112927aa65b278cb155794491b1b05c0fee3f4467df124",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "2af82b31613d6e321da0d08e01c4a76e129f4df987dc977fa4787be7e785dc06",
    "oap/governance/WORKSPACE-LAYOUT.json": "90f8b69f4054dffb4d93313da54841ccfddafdca511b86604765d51b63631d16",
    "oap/prompts/coding-round.md": "c682b1bbe016429bf4712a4174ae5ca4ec8b78ab36ebbc2c9b3ce625d83d3ffd",
    "oap/prompts/ica-start.md": "2311778a8c2f8cbfa24bbc9be1eed30d14289f3d82c2b5e8da70d806b12d70f4",
    "oap/prompts/strategic-start.md": "ba91f90ef1a8692472661900f1f91faacafa1a47954222c0e75e2f9d9752f6ae",
    "oap/strategic-instructions/AGENTS.md": "c08be7ea6f50ff218948e06ca942d40ce370b041f3580035a4f8ae8ef37c8221",
    "oap/strategic-instructions/OAP-COMMUNICATION-strategic.md": "83c87a5277ca798609422927e47caa2babab2cf555824813cbbe7f4ac2531ea5",
    "oap/strategic-instructions/strategic_model_init_material.md": "ac972d8e5fcd58b263df11d044aafed9fb1017d2173157d829fbc2953a1ba3b6"
  }
}
```
