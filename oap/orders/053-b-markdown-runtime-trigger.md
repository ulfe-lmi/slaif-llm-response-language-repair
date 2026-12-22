# Work order 053-b Runtime trigger for Markdown marking

Status: FINAL

## Identity

053-b AMEND_EXISTING_PR on PR 59, same branch oap/053-markdown-marking. Accepted main 25bab1fec935d8f87f2860add8fe356606135f53. Prior report head 828986741009da17c22b2c2e396fbc66dc075328.

## Provenance

Owner approved the runtime trigger after 053-a began. Preserve the issued order, implementation and verified report.

## Current verified state

PR 59 is open at 828986741009da17c22b2c2e396fbc66dc075328. Report 053-a is present at the verified publication root. Main is unchanged.

## Governance

- ARCHITECTURE.md
- ARCHITECTURE-for-agents.md
- oap/governance/DISTILLATION-MAP.md
- oap/governance/MANIFEST.json

Synchronize only affected current clauses, exact file identities and inventory. Keep compact limits, source history, existing CI behavior and accepted base.

## Goal and dependencies

Toggle Markdown display independently for a single request, reusing 053-a.

## Scope

Runnable repair proxy on supported inbound Responses and Chat Completions. A standalone token in the latest user text message activates display.

## Files and boundaries

Existing request parsing and relay, display config, request-local formatting, targeted tests and operator docs. The gateway is outside scope.

## Requirements

1. Add exact boolean [display].allow_markdown_runtime default false and [display].markdown_runtime_token as a configurable nonempty single-line token when enabled. Omitted values remain compatible. Document MA77RK66DO55WN as an example.
2. On eligible plain user text requests only, match the exact token on an unquoted line of the latest user message, remove only that line before upstream forwarding, and activate display on that request even with mark_spans false. Preserve the rest of the text, message fields, and order. Use the existing request reserialization and forwarding seam, update byte framing for changed bodies, and send the original bytes for unmatched input. Ignore older messages, developer/system/tool content, quoted and fenced literals, and token substrings. Handle supported Responses string/message/text parts and Chat Completions text parts without changing unsupported requests.
3. Build the runtime decision into request-lifetime owned data, for both buffered and streamed responses. Verify it cannot persist across requests, concurrency, retries or cancellation. When disabled or unmatched, request bytes remain unchanged. Preserve protected content and 053-a metadata proof.
4. Use focused real-listener ingress tests that record the upstream payload and verify marked delivery, plus negative cases for disabled token, older messages, quoted text and next request. Verify the runtime switch can be used after the main display switch is false, and that display works with the permanent switch alone. Use pinned Pandoc and report tested SHA. Provide a copyable stock Codex prompt for local trial.

## Acceptance criteria

Exact token is absent upstream for a valid trigger. The target response alone receives proven display formatting. Default-off and unrelated inputs preserve wire behavior.

## Non-goals

No gateway or Codex patches, model prompting changes beyond stripping the directive, deployment, added CI gates or new PR.

## Verification

Run the focused existing listener and configuration tests and the prior 053-a marking checks. Final existing CI is required for development merge.

## Local setup and constraints

Existing foreground coding pane, same branch and PR, synthetic loopback test fixtures and pinned Pandoc. Preserve untracked work.

## Documentation

Document sample TOML, latest-message directive line and precedence, and scope of supported inputs.

## Git and report publication

Same PR. Append final report-only SELF commit with literal parent and verified remote evidence. Send one exact FIFO OK. Development merge by strategy after review.

## Decision classification

D0 reversible request-local option, shipped disabled.

## Deferred human adjudication

- Decision: NONE

## Metadata

```oap-metadata
{
  "id": "053-b",
  "title": "Request-scoped runtime trigger for Markdown marking",
  "objective": "053",
  "status": "FINAL",
  "phase": "MARKDOWN_MARKING",
  "repository": "ulfe-lmi/slaif-llm-response-language-repair",
  "default_branch": "main",
  "base_sha": "25bab1fec935d8f87f2860add8fe356606135f53",
  "branch": "oap/053-markdown-marking",
  "pr_mode": "AMEND_EXISTING_PR",
  "pr": 59,
  "dependencies": [
    "052"
  ],
  "local_work": "Preserve all private data, untracked work and previous orders and reports.",
  "prior_review": "Verified published 053-a at 828986741009da17c22b2c2e396fbc66dc075328 on open PR 59; owner requires runtime trigger before merge.",
  "provenance": [
    {
      "kind": "H",
      "reference": "Owner approved the configurable standalone runtime token and stripping it before upstream forwarding."
    },
    {
      "kind": "A",
      "reference": "The proxy owns inbound prompts, request-local state and final Markdown formatting."
    },
    {
      "kind": "E",
      "reference": "Published 053-a implementation on the same PR at 828986741009da17c22b2c2e396fbc66dc075328."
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
  "governance_ref": "828986741009da17c22b2c2e396fbc66dc075328",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "8ead7bfdb23823208eda1d806c2b1856e908c54e7c0d32a5e0a8915d8f62e1d6",
    "ARCHITECTURE.md": "fa37861783a49d64b4c83b9c3a91a1b1f200cc690c782c0efef64de76acf69d2",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "acc3ecdb1cd63a275e8c7599d1ae5b64ba3d63c5a55c981ffa7ea4559772a6ed",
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
    "source": "Owner directed request-local opt-in as a supplement to permanent Markdown marking.",
    "accepted_ref": "828986741009da17c22b2c2e396fbc66dc075328",
    "old_sha256": "fa37861783a49d64b4c83b9c3a91a1b1f200cc690c782c0efef64de76acf69d2",
    "scope": "Add runtime trigger to the existing Markdown marking PR and update only affected current contracts and projections."
  }
}
```
