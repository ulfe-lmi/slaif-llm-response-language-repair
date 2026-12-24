# 054-a Repair grammar rechecks and bound batch dictionary scans

Status: FINAL

## Identity

New PR oap/054-grammar-recheck-hunspell from verified main 39688b5a86e28fbe42d7d2877e0b760ef78bb2a3 after accepted 053-b. Preserve existing workspace data and issued records. D0 reversible corrections within opt-in routes. Use the existing primary foreground coding pane through exact FIFO handoff.

## Provenance

H: owner authorized all five proposed improvements. A: exact-span patching and bounded optional grammar/foreign routes. E: Neumann rollout and isolated reproduction of the crash and timeout.

## Current verified state

COLESLAW v2 is installed and active on Neumann. Grammar and foreign routes were disabled during rollout after independent failures. The old code looks up an original record using a composed-view coordinate. Foreign detection spawns Hunspell per word and exceeded its 10-second budget on the controlled paragraph. The real local prototype processed 179 unique eligible words in two list-mode calls plus Apertium, completing in 1.08 seconds versus 20.27 seconds when the original scan timeout was extended locally. Both emitted the same 16 ordered candidates and 250 equal dictionary verdicts. Treat this as a diagnostic only, never a production performance guarantee. Private deployment record workorders/deploy-39688b5-coleslaw/deployment-receipt.md under strategy home.

## Governance

- ARCHITECTURE.md
- ARCHITECTURE-for-agents.md
- oap/governance/DISTILLATION-MAP.md
- oap/governance/MANIFEST.json

Synchronize the directly affected clauses and byte identities with a narrow revision and inventoried changes. Retain the compact budget and existing CI behavior. Use existing candidate-review pin mechanism with this order and accepted base if governed files change.

## Goal and dependencies

Remove the two proven runtime blockers before further repair policy improvements. Keep this PR limited to the two already implemented COLESLAW-dependent routes.

## Scope

Runnable concept proxy, composed-validation domain hook and foreign-word dictionary scan, focused regressions and affected operator/architecture descriptions.

## Files and boundaries

concept-verification/proxy.py and composed_validation.py; concept-verification/foreign_detection.py; existing grammar, composed and foreign tests; INSTALL and authorized governance projections only where needed. Preserve Pandoc, route eligibility, exact original edits and cancellation/operational error semantics.

## Requirements

1. Preserve the actual immutable ComposedRecord identity through the domain hook. Pass that identity as distinct from the rebased start/end of its exact slice. Do not recover it by original coordinates, text, or positional coincidence. Keep route dispatch and membership veto on the proved composed view for grammar AND foreign, with exact-span and failure behavior preserved. Reproduce StopIteration before fixing it with two accepted edits including an earlier length change and a later domain candidate in the actual RepairEngine; afterwards prove intended exact applied edits and no exception. Also cover rejection when the rebased route refuses support. Do not catch StopIteration to mask it.
2. Batch pure dictionary-known checks in foreign_candidates using the real Hunspell list-only interface or an equivalently validated bulk verdict protocol. Build the unique eligible input in source order using existing rules, preserve the per-scan cache/order/spelling/translation behavior, avoid accidental token splitting or no-verdict success, and keep the shared 10-second deadline and per-child bound. Use finite input/output bounds and bounded chunks if needed. If a legal legacy token is unsafe for the bulk protocol, retain its existing single-token check with the same shared deadline. Validate subprocess status and parse only exact deduplicated input units, handle unexpected or malformed output as the existing content-free tool failure, and do not accept truncated output. Preserve Apertium and single-word composed rechecks. Preserve per-occurrence case adaptation. Do not change runtime defaults.
3. Prove real tool transport and a short Croatian conversion, real bulk-versus-legacy verdict/candidate parity over representative mixed/case/joiner input, fewer subprocess calls, and an isolated medium-length benchmark with the existing deadline. Use qualified local tools and existing extracted packages if available, no remote requests. Add focused regression cases for shared timeout and corrupt/partial tool output. Explicitly label the benchmark scope and any unavailable real tools. The secondary agent may review or run independent focused checks from the shared checkout without writing tracked files.
4. Keep every untrusted or private deployed-text payload out of commits, public artifacts and logs. Synthetic fixtures may express the failure patterns. Do not change selector defaults, post_llm_verification, GaMS protocol/limits, model weights, candidate policy, corpora or application CI behavior.

## Acceptance criteria

Composed grammar/foreign proofs retain original record identity under both expanding and shrinking preceding edits. Existing structurally valid answers and fail-closed outcomes remain correct. Real Hunspell batching is deterministic and demonstrably avoids the per-word process cost. Existing local and CI checks cover the actual route boundaries.

## Non-goals

No sequential group correction, vocabulary importer or linguistic-policy changes in this round. No inference requests, deployment, runtime setting changes, new CI gates or background coding sessions.

## Verification

Focused tests in the existing grammar integration, composed validation, foreign detection and relevant integration modules. Report executed tests, exact implementation SHA, actual real-tool evidence and bounds, plus honest pending final CI. No duplicate local full suite. Check tracked/untracked preservation and whitespace before publication.

## Local setup and constraints

Use the existing pinned Pandoc and synthetic fixtures. Install or use already qualified local Hunspell and Apertium from operator-approved sources in isolated paths. Never write into deployment or corpus directories.

## Documentation

Update only affected exact-coordinate and subprocess behavior. The optional switches retain existing defaults.

## Git and report publication

New separate PR, existing checks. Publish sole final SELF report-only commit with literal parent, verify remote publication, send exact response OK, remain at foreground prompt. Strategy owns review and development merge.

## Decision classification

D0 reversible repair of existing opt-in routes within exact-span and resource-budget invariants.

## Deferred human adjudication

- Decision: NONE

## Metadata

```oap-metadata
{
  "id": "054-a",
  "title": "Repair grammar rechecks and bound batch dictionary scans",
  "objective": "054",
  "status": "FINAL",
  "phase": "TRUBAR_RUNTIME_CORRECTIONS",
  "repository": "ulfe-lmi/slaif-llm-response-language-repair",
  "default_branch": "main",
  "base_sha": "39688b5a86e28fbe42d7d2877e0b760ef78bb2a3",
  "branch": "oap/054-grammar-recheck-hunspell",
  "pr_mode": "CREATE_NEW_PR",
  "pr": null,
  "dependencies": [
    "051",
    "053"
  ],
  "local_work": "Retain all private and untracked files, prior orders, reports and governance history.",
  "prior_review": "PR 59 is merged at 39688b5 and remote main is at that revision. No open PRs.",
  "provenance": [
    {
      "kind": "H",
      "reference": "Owner directed implementation of the five Trubar improvements, including grammar recheck correctness and batched Hunspell."
    },
    {
      "kind": "A",
      "reference": "Architecture sections 9, 12 and 14 require exact rebased protected spans and bounded fail-closed local tool execution."
    },
    {
      "kind": "E",
      "reference": "On Neumann grammar failed with StopIteration in composed validation after a preceding length change; strategy reproduced in the actual engine. Real foreign scans timed out at 10 seconds on Neumann. Strategy measured equal candidate lists with batched Hunspell list mode in the same paragraph."
    }
  ],
  "decision_class": "D0",
  "lr": [
    "LR-003",
    "LR-004",
    "LR-006",
    "LR-008",
    "LR-009",
    "LR-010",
    "LR-013",
    "LR-014"
  ],
  "relevant_gates": [],
  "required_checks": [
    "Application baseline",
    "Research reproducibility",
    "OAP bootstrap acceptance",
    "OAP report history"
  ],
  "governance_ref": "39688b5a86e28fbe42d7d2877e0b760ef78bb2a3",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "f4a8708b369d353da36bff2d678f5645c6986a2aa1b149740d08067c86da6f52",
    "ARCHITECTURE.md": "c3b093b1affd64399fdc7343b8cff631f79cd0b512523c2f8043f84a49d2ac95",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "e74d31e1ee934a94a30d1e20eb339836735eb8b280a6792498d7aca99ef694bf",
    "oap/governance/WORKSPACE-LAYOUT.json": "90f8b69f4054dffb4d93313da54841ccfddafdca511b86604765d51b63631d16",
    "oap/prompts/coding-round.md": "c682b1bbe016429bf4712a4174ae5ca4ec8b78ab36ebbc2c9b3ce625d83d3ffd",
    "oap/prompts/ica-start.md": "2311778a8c2f8cbfa24bbc9be1eed30d14289f3d82c2b5e8da70d806b12d70f4",
    "oap/prompts/strategic-start.md": "ba91f90ef1a8692472661900f1f91faacafa1a47954222c0e75e2f9d9752f6ae",
    "oap/strategic-instructions/AGENTS.md": "c08be7ea6f50ff218948e06ca942d40ce370b041f3580035a4f8ae8ef37c8221",
    "oap/strategic-instructions/OAP-COMMUNICATION-strategic.md": "83c87a5277ca798609422927e47caa2babab2cf555824813cbbe7f4ac2531ea5",
    "oap/strategic-instructions/strategic_model_init_material.md": "ac972d8e5fcd58b263df11d044aafed9fb1017d2173157d829fbc2953a1ba3b6"
  },
  "architecture_revision": {
    "authorized": true,
    "source": "Owner approved corrected grammar recheck and batched dictionary processing.",
    "accepted_ref": "39688b5a86e28fbe42d7d2877e0b760ef78bb2a3",
    "old_sha256": "c3b093b1affd64399fdc7343b8cff631f79cd0b512523c2f8043f84a49d2ac95",
    "scope": "Correct domain rechecks and use bounded batching for foreign-route Hunspell decisions. Update only affected source clauses and their projections."
  }
}
```
