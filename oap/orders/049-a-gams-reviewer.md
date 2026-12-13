# Work order 049-a — Add the optional single-target GaMS Chat Completions reviewer

Status: FINAL

## Identity

049-a CREATE_NEW_PR ulfe-lmi/slaif-llm-response-language-repair main a9ec6fda44ef056f6a49b07e90acea3a1a4042f1, branch oap/049-gams-reviewer. Primary pane83 owns commits, PR, report and response. Secondary pane23 edits disjoint adapter and tests on same checkout. No other agents.

## Provenance

H: Owner 2026-12-13 requests agreed GaMS 12B grammar/legal interface during training with both foreground coding agents via OAP.
A: Accepted architecture 2.9 reviewer, policy, deadline, protection and original-span acceptance contracts, LR-001 through LR-014.
E: Current proxy.main constructs ResponsesReviewer and batch-v1 only. Separate reviewer requires isolated credentials, compact JSON and Chat Completions.

## Current verified state

PR54 merged at accepted main after 048-d. Remote main and private references aligned. No open PR. Preserve all untracked files, keys, research, worktrees, existing branches and immutable records. Tracked clean on main. Both verified codex --yolo --profile early-beta foreground.

## Governance

Authorize these paths only against accepted N=a9ec6fda44ef056f6a49b07e90acea3a1a4042f1:

- ARCHITECTURE.md
- ARCHITECTURE-for-agents.md
- oap/governance/DISTILLATION-MAP.md
- oap/governance/MANIFEST.json

Architecture 2.9 to 2.10 only current reviewer/config/transport/usage/limits and appended 18.12, affected compact clauses, map and manifest hashes/measurements. Preserve historical sections and other contracts. Compact <=20000 bytes, coding <=50000. Keep inventory stable. Preserve PLAN, CRITICAL, protocol, helpers and issued records.

## Goal and dependencies

Build and exercise an opt-in GaMS reviewer during training. Depends on accepted 048. Keep existing batch-v1 default and all ordinary upstream behavior.

## Scope

Pane83 owns concept-verification/review_policy.py, repair-proxy.toml, proxy.py, necessary batch_review.py context slicing only, existing policy/engine integration tests, INSTALL.md, concept README, governance and publication. Pane23 owns concept-verification/gams_reviewer.py, test_gams_reviewer.py and only necessary reviewer transport/client edits. Primary owns any necessary package inclusion, existing test discovery and registration using normal project conventions. No CI behavior changes. Standard workflow candidate-review pins to exact 049-a order/path/hash/N only. research/RESEARCH-STATE.md oap_reports_reviewed 122->123 with report. No other scope.

## Non-goals

No deployment, model calls, data/training, detector changes, dictionary dependency, adapter selection heuristics, other services, new gates or full local suite. Preserve all existing safeguards, flags, acceptance, metadata and streaming behavior.

## Files and boundaries

Read compact router and mandatory sources and scoped files. Primary and secondary work concurrently on disjoint paths. Secondary no git writes or FIFO. Primary checks combined diff, owns selective integration and publication. Use private notes for coordination.

## Requirements

1. Primary adds optional [gams] enabled=false, base_url="", model="" to same strict immutable TOML snapshot (older files default disabled). When enabled require explicit valid HTTP(S) base ending /v1 without userinfo/query/fragment, valid nonblank model alias and targets_per_call=1. Use only optional GAMS_API_KEY environment value. No hardcoded deployment or secrets, no Qwen/profile/client key inheritance, no redirects or fallback. Same grammar/legal contract, operator chooses alias. Disabled keeps existing Qwen flow. GaMS never needs or sends reviewer instruction text. Primary wire at main to secondary's from gams_reviewer import GamsReviewer, constructor GamsReviewer(base_url, model, *, api_key, policy). Validate before bind. Keep existing review budget and post_llm_verification behavior.
2. Secondary implements review_batch(sentence, targets) -> BatchResult for exactly one BatchTarget via existing bounded run_review_exchange, worker/deadline, typed ReviewerError failure labels. POST base_url + /chat/completions. Body exactly model, messages=[one user with content compact UTF8 JSON string], temperature=0, max_tokens=128 (respect any lower configured cap), stream=false. Inner keys in order pred,izraz,za,moznosti. No extra instructions, role, id, history, tools or duplicated text. Empty array when no useful alternatives, support 0-4 distinct local alternatives excluding original via a tested pure builder, no invented alternatives. Current detector has no vetted suggestions, use [] by default.
3. Secondary bound pred and za to current sentence from supplied before_target / after_target, max 240 codepoints each and existing smaller configured cap. Preserve exact Unicode and whitespace adjacent to target, use conservative sentence boundaries with common abbreviations/decimals, never split graphemes (primary can trim at original window edges during preparation for GaMS). No substring location guessing. Target exact 1-128 codepoints per existing preparation. No widening or second pass. Document heuristic. No 480 mode.
4. Secondary strict bounded JSON envelope one completed assistant choice finish_reason stop, reject refusal/tools, invalid encoding/duplicate keys/nonfinite/truncation/fences/trailing prose. Content exactly object with only replacement: null -> keep, valid nonblank different local string -> proposal bound to original id only, no supplied offsets. Reuse normal lexical/integrity validation. Usage from valid chat prompt/completion/total tokens else unknown, independent main usage. Network, deadline, parse or model failure fail safely with completed original per engine. No extra retries. No raw payload/key leakage.
5. Primary preserve exact original patch checks, Pandoc, acceptance, cancellation and details. Demonstrate actual entrypoint selection, no Qwen credentials sent even with GaMS key absent, null and failure preserve text, valid edit only second repeated occurrence near Unicode/protected content, JSON and SSE consistency using local fixtures. Secondary exercise real adapter against local HTTP stub, exact body/path/header, invalid cases, context edges and usage. Report test commands/results privately to primary. No tests that claim model quality.
6. Primary document config, URL/model/secret roles, context limits, fail-safe and operator rollback, no live quality claims. Preserve original default. Do focused checks and existing candidate-review/static/whitespace checks only. Publish one PR, truthful SELF report after implementation parent. No merge by coding.

## Acceptance criteria

A1 strict config and isolated route, default compatibility. A2 exact compact wire and bounded failure. A3 integrated original-span invariants and focused positive/negative tests. A4 accurate docs and governance. A5 all four required checks green before strategic development merge.

## Verification

Python 3.12 and pinned Pandoc. Focused test_gams_reviewer, affected test_review_policy, test_review_batch, test_concept integration cases. Real HTTP fake outside adapter. Existing Ruff/mypy, lock, candidate-review, both whitespace bases as applicable. Existing CI handles full suite.

## Local setup and constraints

OAP_ROLE=coding. Primary only control already consumed externally. No other agents, background agents, resets, stash, clean, amend or force. Preserve private 0700/0600. No user text or credentials in reports. Coordinate via private strategic workorders/gams-049 notes only. Report concrete blockers immediately.

## Documentation

INSTALL/config examples, active contract and architecture updates per scope.

## Git and report publication

One PR. Primary owns implementation parent, push, real PR evidence, sole-path SELF report, remote verification and one response OK. Strategy owns review and conditional development merge.

## Decision classification

D0 reversible owner-directed optional reviewer, explicit operator route, isolated credentials and preserved acceptance. No deployment.

## Deferred human adjudication

- Decision: NONE

## Metadata

```oap-metadata
{
  "id": "049-a",
  "title": "Add the optional single-target GaMS Chat Completions reviewer",
  "objective": "049",
  "status": "FINAL",
  "phase": "GAMS_REVIEWER",
  "repository": "ulfe-lmi/slaif-llm-response-language-repair",
  "default_branch": "main",
  "base_sha": "a9ec6fda44ef056f6a49b07e90acea3a1a4042f1",
  "branch": "oap/049-gams-reviewer",
  "pr_mode": "CREATE_NEW_PR",
  "pr": null,
  "dependencies": [
    "048"
  ],
  "local_work": "Preserve all untracked files, keys, research, worktrees, existing branches and immutable records. Tracked clean on main.",
  "prior_review": "PR54 merged at accepted main after 048-d. Remote main and private references aligned. No open PR.",
  "provenance": [
    {
      "kind": "H",
      "reference": "Owner 2026-12-13 requests agreed GaMS 12B grammar/legal interface during training with both foreground coding agents via OAP."
    },
    {
      "kind": "A",
      "reference": "Accepted architecture 2.9 reviewer, policy, deadline, protection and original-span acceptance contracts, LR-001 through LR-014."
    },
    {
      "kind": "E",
      "reference": "Current proxy.main constructs ResponsesReviewer and batch-v1 only. Separate reviewer requires isolated credentials, compact JSON and Chat Completions."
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
  "governance_ref": "a9ec6fda44ef056f6a49b07e90acea3a1a4042f1",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "95605344eee1a785d4a6305143c4654f3d1a268451ecfd524c2938aec04ed377",
    "ARCHITECTURE.md": "1e45653db84d48344440fa569e1c5d8c1b44ceb8da27514a0f6916ee0fc68972",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "2fdb021a54484278d96d89e5cb1759ef355f08010695cbff063b609aecf90400",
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
    "source": "Owner 2026-12-13 requests agreed GaMS 12B grammar/legal interface during training with both foreground coding agents via OAP.",
    "accepted_ref": "a9ec6fda44ef056f6a49b07e90acea3a1a4042f1",
    "old_sha256": "1e45653db84d48344440fa569e1c5d8c1b44ceb8da27514a0f6916ee0fc68972",
    "scope": "Architecture 2.9 to 2.10 only current reviewer/config/transport/usage/limits and appended 18.12, affected compact clauses, map and manifest hashes/measurements. Preserve historical sections and other contracts."
  }
}
```
