# Work order 052-a — Support inbound Chat Completions repair

Status: FINAL

## Identity

052-a CREATE_NEW_PR on main 110e4fb4bc695919b0afa1af15ee617709049d0e, branch oap/052-chat-completions. PR57 merged.

## Provenance

H: owner requests a separate PR for inbound POST /v1/chat/completions, JSON and SSE, after grammar and reviewer concurrency. A: current exact-span repair engine, protection and completion boundary. E: current runtime dispatch, native Chat Completions wire and proven local gateway test harness. The inert deployment rehearsal seeded for this numeric slot is deferred and must be rebound before any dependent claim. Preserve the seed.

## Current verified state

PR57 merged on the reviewed main. The existing gateway Chat Completions test passed against a private Postgres and controlled upstream. Candidate gateway integration remains a required check.

## Governance

Authorize these exact paths against the reviewed merged main base:

- ARCHITECTURE.md
- ARCHITECTURE-for-agents.md
- oap/governance/DISTILLATION-MAP.md
- oap/governance/MANIFEST.json

Limit changes to the inbound route and affected current contracts. Use the actual accepted previous revision and hash, append its revision record, keep the compact byte limit and stable clause IDs. Refresh affected byte/hash bindings in oap/GENERATED-FILES.json without altering file classes. Preserve PLAN, previous records, bootstrap lock and other source contracts. Rebind the existing CI candidate pins to this order without changing behavior or adding checks.

## Goal and dependencies

Finish the separate inbound Chat Completions objective after 051. Reuse its shared external reviewer limit.

## Scope

Inbound Chat Completions on the documented runnable proxy entry point. JSON and SSE share the existing repair engine, reviewer slots, pinned Pandoc protection and original-span patch integrity. Keep the Responses API behavior.

## Files and boundaries

Runnable proxy and dedicated Chat adapters, focused listener tests, relevant operator docs, exact governance projections and generated inventory. Gateway checkout is a read-only test dependency.

## Requirements

1. Route POST /v1/chat/completions to a dedicated adapter before generic passthrough. For successful buffered JSON, repair exactly one completed assistant string choice if eligible. Preserve unrelated metadata, usage, IDs and finish reason. Apply the existing llm_language_repair contract for eligible original content and resulting spans, including zero edits. Respect structured output, tool calls and multiple choices.
2. Stream upstream reasoning as it arrives, including events carrying both reasoning and content. Hold assistant answer text until completion and optional repair. Establish one choice identity, stable text order, supported stop and [DONE]. Preserve usage-only chunks, unrelated deltas, finish reason and terminal framing. Ineligible multiple-choice and tool calls pass through with zero review. Preserve applicable incomplete, malformed, capture and cancellation behavior.
3. Strip only choice-level token logprobs in supported JSON and SSE, including zero-review, tool and multiple-choice paths. Preserve unrelated same-named fields. Do not weaken structural/Unicode checks or review limits.
4. Primary owns HTTP routing, buffered adapter, docs, gateway test and publication. Secondary owns SSE lifecycle and tests in separate files. Coordinate wiring interface before edits. Both existing foreground panes only. Primary publishes one PR and the sole final SELF report.
5. Tests must exercise actual listener for JSON and SSE. Include live reasoning flush before upstream completion, exact Unicode reconstruction and metadata, finish/usage/[DONE], zero-edit, tool/multichoice, malformed/incomplete, capture and cancellation. Check terminal behavior and no extra reviewer request. Run one real HTTP request through the local SLAIF API Gateway and candidate proxy to a controlled upstream. Record revisions and client-visible metadata, with no deployment.

## Acceptance criteria

All numbered requirements exercised at their named entry points, focused negative-path checks green, existing required CI green. Any live model coverage remains separately identified. Development merge only after strategic review.

## Non-goals

No production route/config changes, expanded review scope, research benchmarks, live deployment, CI behavior changes, or extra milestone gates.

## Verification

Use qualified Pandoc, scoped JSON/SSE and existing Responses transport regressions. Use the actual local gateway HTTP listener for one candidate request and record first reasoning timing, terminal framing and client-visible repair metadata. Check existing required CI at the final report head.

## Local setup and constraints

Existing foreground panes only. Private synthetic requests, owned loopback ports and throwaway isolated test database. Preserve credentials and neighboring repository edits.

## Documentation

Document route behavior, unchanged answer guarantees, no token probabilities and supported SSE metadata placement.

## Git and report publication

One new PR. Final report-only commit with literal parent and SELF reference, remote verification and one exact FIFO response. Development merge by strategy after independent review.

## Decision classification

D0 owner-directed wire adapter with scoped existing behavior and reversible development merge.

## Deferred human adjudication

- Decision: NONE

## Metadata

```oap-metadata
{
  "id": "052-a",
  "title": "Support inbound Chat Completions repair",
  "objective": "052",
  "status": "FINAL",
  "phase": "CHAT_COMPLETIONS",
  "repository": "ulfe-lmi/slaif-llm-response-language-repair",
  "default_branch": "main",
  "base_sha": "110e4fb4bc695919b0afa1af15ee617709049d0e",
  "branch": "oap/052-chat-completions",
  "pr_mode": "CREATE_NEW_PR",
  "pr": null,
  "dependencies": [
    "051"
  ],
  "local_work": "Preserve all private data, untracked work and previous orders and reports.",
  "prior_review": "PR57 verified merged on current main 110e4fb4bc695919b0afa1af15ee617709049d0e.",
  "provenance": [
    {
      "kind": "H",
      "reference": "Owner requires a separate inbound Chat Completions PR after grammar/concurrency work, with JSON/SSE and gateway test."
    },
    {
      "kind": "A",
      "reference": "Current architecture exact-span repair, protected content, response metadata, cancellation and scoped reviewer slots."
    },
    {
      "kind": "E",
      "reference": "Verified current listener dispatch and actual local gateway HTTP test setup with isolated PostgreSQL."
    }
  ],
  "decision_class": "D0",
  "lr": [
    "LR-001",
    "LR-002",
    "LR-003",
    "LR-004",
    "LR-005",
    "LR-006",
    "LR-007",
    "LR-008",
    "LR-009",
    "LR-010",
    "LR-011",
    "LR-012",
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
  "governance_ref": "110e4fb4bc695919b0afa1af15ee617709049d0e",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "36f4d23462c89267bf594a7cf61a593ae53fb69d7fd079de8cd7347ea790a27a",
    "ARCHITECTURE.md": "b318e3f54b66470ba43c13162e1f6fb9b59eb395aed9787b0d7cf9b7d5186122",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "02ce9af4352c9af4637e6ccc5e29fc53f6ff02965b906785bbd95343ad0bf670",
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
    "source": "Owner requires inbound Chat Completions JSON/SSE in a separate PR.",
    "accepted_ref": "110e4fb4bc695919b0afa1af15ee617709049d0e",
    "old_sha256": "b318e3f54b66470ba43c13162e1f6fb9b59eb395aed9787b0d7cf9b7d5186122",
    "scope": "Only the inbound route, wire invariants, verification and affected compact/manifest projections."
  }
}
```
