# 057-a Collect production-shaped GaMS training data

Status: FINAL

## Identity

New branch oap/057-gams-dataset-collection, one PR against verified main e170c4dc7e5e701d6773a2bc69a470b4378c738e.

## Provenance

Owner start signal and agreed documentation at fabb150, with prior pilot export and exact runtime reviewer contract.

## Current verified state

PR 62 is merged. PR 63 is docs-only, open and checking independently. Use the pinned plan from its branch as reference without importing its commits.

## Governance

Keep all governed documents, historical research and CI behavior unchanged.

## Goal and dependencies

Deliver the offline collector and trainer-ready export for the first 5,000 accepted training rows, private validation and sealed comparison. Start collection from the working path as soon as possible. Full collection may continue independently of this implementation PR.

## Scope

New offline tool under scripts/gams_dataset/ with focused tests and a usage README there. Use both existing foreground panes. Strategy coordinates the run and existing training operator.

## Non-goals

No runtime proxy changes, deployment, full suite duplication, training launch, automatic promotion, new gates or CI behavior changes.

## Files and boundaries

Primary owns shared ledger/schema, runner, generator and detector. Secondary owns teacher labeling/verification and trainer export. Coordinate interfaces directly through strategy and the shared private task notes. No live calls before approved private capture path is working.

## Requirements

One bounded development PR for offline collection through an export accepted by the existing trainer. No proxy behavior changes. Freeze this shared boundary before splitting work. UTF-8 JSONL, schema version 1. Stable IDs are SHA-256 of canonical UTF-8 JSON arrays, compact separators, sorted object keys. Group split uses integer SHA-256 of [120037,group_id] modulo 100, train 0–79, validation 80–89, sealed 90–99. Never reassign existing excluded groups. Parent task includes group_id, task_id, split, domain, authorized provenance, prompt. Answer includes task_id, answer_id, backend revision, decoding profile, original text and digest. Target includes item_id, answer_id, start, end, exact slice, payload string, route, selection reason, group dependency and view revision. Join by IDs, never by substring. Decisions include item_id, verdict, replacement, verifier verdict, instruction revision and attempt count. Exports contain messages only with a separate private lineage map.

Primary bottom right owns shared schema, intake, opt-in runner, Qwen queue, real detector and serializer reuse, recording all eligible vs actually selected targets, private resumable state and PR/report. No concurrent requests to a single Qwen backend, no automatic switch to repaired models. Confirm FP8 with operator at run time.

Secondary bottom left owns Mistral queue, blind verification and trainer export. Two shared teacher slots including retries. Reject malformed, wider, ambiguous and unverifiable examples from positive training. Handle identical as KEEP. Do not copy prompts or credentials to operational logs. Confirm trainer reader format before freezing.

Use a single short integration path from paired answer to trainer loader, including a keep, valid correction, malformed response retry, split isolation and resume. Begin usable collection as soon as the path works within the authorization. No standalone test campaign. Record missing permissions or resources without changing production. Strategy independently reviews final PR and checks.

Archive every model attempt privately under the full-exchange contract in docs/GAMS-TRAINING.md. Include original request and raw or partial response, all API-returned reasoning and usage, retries and failures, linked by split and stable IDs. Keep sealed evaluation exchanges with the sealed split. Omit credentials.

Read the agreed plan via git show fabb150:docs/GAMS-TRAINING.md. Do not copy plan into implementation PR. Adopt executable three-part boundary for parallel work. Primary owns entry point, store and actual engine capture including supplemental eligible targets and exact dependency views. Secondary owns annotation, split/exclusion and messages-only export, working from shared stable records. Persist complete exchanges on every request attempt. Offline model traffic uses the explicit approved routes, one outstanding per Qwen backend, two total Mistral slots including retries. Keep keys out of outputs. Report exact commands and content-free counts. Coordinate private handoff release-0001. First use original tasks and rights-cleared source groups. Start with short bounded examples and ramp without waiting on doc CI.

## Acceptance criteria

Working generation-to-export integration, deterministic grouping and resume, two teacher slots, production serializer and protections, exact request and raw or partial response archive with retries, distinct sealed split and export with checksums. No public raw text.

## Verification

One focused integration and necessary negative existing checks. Use synthetic fixtures for CI, then live controlled short tasks and continue useful collection. Distinguish tool completion from dataset completion.

## Local setup and constraints

Use the supplied profile credentials through approved clients without printing or persisting authorization. Keep owner-only data in strategic private storage. Do not touch shared GPU or service configuration.

## Documentation

New usage README beside the tool, consistent with pinned plan and operator handoff.

## Git and report publication

Primary alone publishes implementation and exact final SELF report and sends response OK. Keep prior history. If existing CI needs updated activation identity, only update the exact order identity under existing behavior. Strategy reviews before merge.

## Decision classification

D0 bounded offline tooling and authorized research collection.

## Deferred human adjudication

- Decision: NONE

```oap-metadata
{
  "id": "057-a",
  "title": "Collect production-shaped GaMS training data",
  "objective": "057",
  "status": "FINAL",
  "phase": "GAMS_DATASET",
  "repository": "ulfe-lmi/slaif-llm-response-language-repair",
  "default_branch": "main",
  "base_sha": "e170c4dc7e5e701d6773a2bc69a470b4378c738e",
  "branch": "oap/057-gams-dataset-collection",
  "pr_mode": "CREATE_NEW_PR",
  "pr": null,
  "dependencies": [
    "056"
  ],
  "local_work": "Preserve all local, untracked, private and historical work.",
  "prior_review": "PR 62 merged and prior round 056-a verified. Planning PR 63 is independent and pending checks.",
  "provenance": [
    {
      "kind": "H",
      "reference": "Owner authorized dataset creation and both existing foreground coding agents."
    },
    {
      "kind": "A",
      "reference": "Architecture sections 9\u201312 define real detector, GaMS wire and exact-span safeguards."
    },
    {
      "kind": "E",
      "reference": "Prior matched pilot and agreed training operator handoff. Plan fixed at PR 63 commit fabb150."
    }
  ],
  "decision_class": "D0",
  "lr": [
    "LR-003",
    "LR-004",
    "LR-006",
    "LR-008",
    "LR-009"
  ],
  "relevant_gates": [],
  "required_checks": [
    "Application baseline",
    "Research reproducibility",
    "OAP bootstrap acceptance",
    "OAP report history"
  ],
  "governance_ref": "e170c4dc7e5e701d6773a2bc69a470b4378c738e",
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
