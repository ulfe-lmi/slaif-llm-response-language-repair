# FINAL REPORT 046-b — Reconcile observed legacy multi-span CI fixtures with the one-span default

```oap-report
{
  "id": "046-b",
  "result": "COMPLETE",
  "order_path": "oap/orders/046-b-legacy-multi-span-fixture-reconciliation.md",
  "order_sha256": "fdacf69d8dc982f7cd2cd0addfd5b363391bbaa50ef4b7deef7a62770197c01c",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "b06d4d2eb909291d7f752724dd1980df8ca1a236140b3522a483bf3e0fa237cd",
    "ARCHITECTURE.md": "0d2fcb5f2ed4e4ea13b0af1062301820bac10c66d58cfd1715c882c6888629ad",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "1409e0ec381f7562ab9d37226f3323f27460d327f81a6dc00c0aa69137004fec",
    "oap/governance/WORKSPACE-LAYOUT.json": "90f8b69f4054dffb4d93313da54841ccfddafdca511b86604765d51b63631d16",
    "oap/prompts/coding-round.md": "c682b1bbe016429bf4712a4174ae5ca4ec8b78ab36ebbc2c9b3ce625d83d3ffd",
    "oap/prompts/ica-start.md": "2311778a8c2f8cbfa24bbc9be1eed30d14289f3d82c2b5e8da70d806b12d70f4",
    "oap/prompts/strategic-start.md": "ba91f90ef1a8692472661900f1f91faacafa1a47954222c0e75e2f9d9752f6ae",
    "oap/strategic-instructions/AGENTS.md": "c08be7ea6f50ff218948e06ca942d40ce370b041f3580035a4f8ae8ef37c8221",
    "oap/strategic-instructions/OAP-COMMUNICATION-strategic.md": "83c87a5277ca798609422927e47caa2babab2cf555824813cbbe7f4ac2531ea5",
    "oap/strategic-instructions/strategic_model_init_material.md": "ac972d8e5fcd58b263df11d044aafed9fb1017d2173157d829fbc2953a1ba3b6"
  },
  "publication_commit": "SELF",
  "implementation_head": "d90265d2f5ba4d2615036d2d02bcd3c96762a3a5",
  "publication_verified": false,
  "pr_mode": "AMEND_EXISTING_PR",
  "pr": 52,
  "pr_url": "https://github.com/ulfe-lmi/slaif-llm-response-language-repair/pull/52",
  "pr_state": "open",
  "branch": "oap/046-post-llm-verification-option",
  "base_sha": "1c5bdc50feab106b16b92c9cb12f17353b32222b",
  "starting_remote_sha": "329bbe20859f6a35f935b71c91b47a27d67ee5a3",
  "no_merge": true,
  "checks": [
    {
      "command": "84-case focused suite (RuntimeEvidenceHttpTests, LogprobsRemovalTests, ScaledReviewFirstCheckpointTests, two upstream useful two-target controls, OneTargetDefaultTests, post_llm_verification) via .venv Python 3.12.15 with CONCEPT_PANDOC=/usr/bin/pandoc (3.7.0.2)",
      "result": "PASSED",
      "sha": "bac8d625c7664437d10537bf9bcf9dabf2da8170",
      "publication_head_claim": false,
      "note": "Ran 84 tests in 105.471s, OK, exit 0 (log b-focused-at-Ib.log); includes the actual T1 default wire proof (OneTargetDefaultTests 2/2) and the true/false both-stage post_llm_verification proofs (28/28); I_b2 afterwards touches only the out-of-scope composed test file"
    },
    {
      "command": "tests.test_composed_validation existing module (30 tests, including the two corrected selection-maximum cases) at I_b2",
      "result": "PASSED",
      "sha": "d90265d2f5ba4d2615036d2d02bcd3c96762a3a5",
      "publication_head_claim": false,
      "note": "Ran 30 tests in 5.449s, OK, exit 0 (log composed-module.log); both formerly failing composed cases reproduced FAILED pre-fix (actual 2 vs expected 1; events [] vs two ACCEPTED) and pass post-fix at I_b2 (logs composed-internal-span-repro.log, composed-multiword-repro.log, composed-fixed-cases.log)"
    },
    {
      "command": ".venv/bin/ruff check src scripts tests",
      "result": "PASSED",
      "sha": "bac8d625c7664437d10537bf9bcf9dabf2da8170",
      "publication_head_claim": false,
      "note": "configured scope, on the I_b working tree; I_b2 changes only concept-verification test files outside that scope"
    },
    {
      "command": ".venv/bin/mypy src tests/contract",
      "result": "PASSED",
      "sha": "bac8d625c7664437d10537bf9bcf9dabf2da8170",
      "publication_head_claim": false,
      "note": "strict, 14 source files, on the I_b working tree; I_b2 changes only files outside that scope"
    },
    {
      "command": "uv lock --check",
      "result": "PASSED",
      "sha": "bac8d625c7664437d10537bf9bcf9dabf2da8170",
      "publication_head_claim": false,
      "note": "uv.lock byte-identical to accepted M"
    },
    {
      "command": "python3 oap/bin/oap_cli.py candidate-review --repo-root . --order oap/orders/046-b-legacy-multi-span-fixture-reconciliation.md --order-sha256 fdacf69d8dc982f7cd2cd0addfd5b363391bbaa50ef4b7deef7a62770197c01c --accepted-ref 1c5bdc50feab106b16b92c9cb12f17353b32222b --order-id 046-b",
      "result": "PASSED",
      "sha": "bac8d625c7664437d10537bf9bcf9dabf2da8170",
      "publication_head_claim": false,
      "note": "candidate review valid against trusted M; the four allowed governance bullets are byte-exact at I_b; coding_bytes 41338"
    },
    {
      "command": "python3 oap/bin/check_whitespace.py --base 2832fa1e51bdf3641aabbd81feab8ddb64a876da --revision bac8d625c7664437d10537bf9bcf9dabf2da8170",
      "result": "PASSED",
      "sha": "bac8d625c7664437d10537bf9bcf9dabf2da8170",
      "publication_head_claim": false,
      "note": "6 pre-existing incident paths in oap/orders and oap/reports, none from this round"
    },
    {
      "command": "python3 oap/bin/check_whitespace.py --base 82ea1e6f4173934fa47bb34ee6a6f78338d3603a --revision bac8d625c7664437d10537bf9bcf9dabf2da8170",
      "result": "PASSED",
      "sha": "bac8d625c7664437d10537bf9bcf9dabf2da8170",
      "publication_head_claim": false,
      "note": "6 pre-existing incident paths in oap/orders and oap/reports, none from this round"
    },
    {
      "command": "Full local 13-command baseline and cleanup",
      "result": "NOT RUN",
      "sha": "d90265d2f5ba4d2615036d2d02bcd3c96762a3a5",
      "publication_head_claim": false,
      "note": "Not duplicated locally per owner testing constraint; runs in final-head CI"
    },
    {
      "command": "Final-head CI (Application baseline, Research reproducibility, OAP bootstrap acceptance, OAP report history; full 13-command baseline and cleanup)",
      "result": "NOT RUN",
      "sha": "d90265d2f5ba4d2615036d2d02bcd3c96762a3a5",
      "publication_head_claim": false,
      "note": "Not observable before SELF commit/push; strategy/root must check the published final head before the authorized development merge. No future CI success claimed here."
    }
  ],
  "critical_action": "NONE",
  "pr_observed_at": "2026-11-30T01:08:09Z",
  "report_written_at": "2026-11-30T02:40:11Z",
  "implementation": "Same-PR correction on PR52/branch oap/046-post-llm-verification-option, two non-report commits: I_b bac8d62 (7 files) and I_b2 d90265d (1 file). Root D0 fixture-layer-only changes; no product code, no runtime/architecture/law/operator-doc changes, no new tests: (1) the shared protocol _Harness (test_responses_contract.py) now defaults to the clearly documented TWO_TARGET_FIXTURE_POLICY (replace(DEFAULT_POLICY, targets_per_call=2)) matching its legacy two-target scripted-payload contract; explicit caller policy wins and the product DEFAULT_POLICY is untouched; (2) _EvidenceHarness (test_runtime_corpus.py) and (3) _SseSetupHarness (test_upstream_setup.py) each pass the SAME explicit T2 fixture instance to BOTH the real ResponsesReviewer and the real RepairEngine; (4) the scaled default-low checkpoint (test_scaled_review_integration.py) keeps the actual T1 default (no fixture policy) and expects only the FIRST selected span repaired, with all wire/low assertions retained; (5) I_b2 corrects two composed fixture selection-maximum expectations to the explicit T2 value B*T=2: test_multiword_adjacent_group_rejects_whole now pins _TWO_TARGET_POLICY on its real engine (a multi-word conflict proof, not an intentional default test) and test_composed_never_queries_internal_span_words keeps its explicit T2 engine; the actual-default detect maximum of 1 in the default-engine test is preserved. Round metadata only: the two existing workflow candidate-review pins rebound to 046-b path/exact order hash fdacf69d/M with no gate, budget or behavior change; research/RESEARCH-STATE.md oap_reports_reviewed 112 -> 113 paired with this report (114 physical reports, 007-o exclusion, registry 42 and incidents 2 unchanged); no GENERATED-FILES.json change required because no changed path is inventory-tracked and the four canonicals are byte-frozen.",
  "documentation": "No operator/architecture/law changes: the four canonical sources (ARCHITECTURE.md, ARCHITECTURE-for-agents.md, oap/governance/DISTILLATION-MAP.md, oap/governance/MANIFEST.json) are byte-frozen at their a-head values this round. Only concise fixture-policy comments were added at the four fixture sites and the two composed expectations.",
  "criteria": "A1 PASSED: the existing intended multi-span edit/late-corpus/usage/logprobs paths pass under explicit fixture policy with every assertion retained (84-case focused suite OK at I_b; full existing composed module 30/30 OK at I_b2; both formerly failing composed cases reproduced FAILED pre-fix and pass post-fix with actual exit 0). A2 PASSED: the actual T1 / default true / false-both-stage proofs still pass (OneTargetDefaultTests 2/2 on the real default policy, post_llm_verification 28/28, scaled default-low checkpoint on actual T1) and all runtime sources are unchanged. A3 PASSED: the four canonical sources byte-frozen and history, 5152 untracked (NUL-list 73fe9ef2...), ignored key, and worktrees preserved; only the necessary round metadata (order pins, research counter) changed. A4 IN PROGRESS: this same-PR sole-path SELF and normal REMOTE verification follow; the four existing final-head checks and the full 13-command baseline plus cleanup are NOT RUN before push and must pass before the authorized development merge (strategy/root verifies the published final head); no deployment, no new local full suite, no new gate.",
  "negative_paths": "No weakened assertion, no skipped or xfail test, no broad catch, no bypassed validation, no production code edit. The fixture changes only pin explicit policies at fixture boundaries (documented T2 shared protocol harness default; SAME T2 instance to both real constructors in the evidence and paced-SSE harnesses; scaled default-low kept on actual T1 with the first-span-only expectation; composed expectations at B*T=2 under explicit T2). No monkeypatch of product DEFAULT_POLICY, no new tests, no runtime schema enforcement change. The single default-specific scaled expectation is the intended T1 behavior (only the first selected span is repaired), not a concealed rejection.",
  "boundary_fidelity": "Fakes stay outside the real named boundary (synthetic owned loopback main/review peers only); the proxy, RepairEngine, pinned Pandoc 3.7.0.2, read-only SQLite corpus and the real ResponsesReviewer protocol client are actual code. Explicit fixture policy instances are passed as the SAME object to both the real reviewer and the real engine constructors, and the actual runtime default remains proven on the real default without monkeypatching.",
  "setup": "Qualified Python 3.12.15 (.venv) and pinned Pandoc 3.7.0.2 via CONCEPT_PANDOC=/usr/bin/pandoc; existing locked dependencies; no new setup, dependency, service, port, network, auth, model or profile change. One pre-fix focused pipeline run whose tail pipe could not qualify an exit code was stopped on root finding and is nowhere claimed; every qualifying run retains complete private output and the actual process return code.",
  "privacy": "Preserved the 5152 untracked files (NUL-list SHA256 73fe9ef2757fee5c06ff9cf6ec4fdfebec04a733de7688bb4ce0158521e10b8f), ignored unread key.txt 0600 (never staged, printed or read), and all branches, worktrees, issued orders, prior reports and private histories. No raw owner text, target/replacement, review prompt/output, customer data or credentials in this report or any public file. Private receipts at the STRATEGIC_HOME workorders location (dirs 0700 / files 0600): b-focused-postfix-H.log, b-focused-at-Ib.log, composed-internal-span-repro.log, composed-multiword-repro.log, composed-fixed-cases.log, composed-module.log and the secondary read-only review artifact 046b-final-review-clear.md (CLEAR at literal d90265d, 19 focused PASS at bac8d62, both formerly failing composed cases 2/2 PASS, exit 0).",
  "limits": "Prior 046-a report factual errata (corrections to the a evidence claims without rewriting a): (1) the 443-case FAILED epoch preceded the T1 steering and its failures included the callback adapter signature mismatch; (2) the 17 unconfigured Ruff findings were not all classified pre-existing; (3) the cancelled discover log is not earlier full-pass proof; (4) no full local run qualifies the current head; (5) the ignored original key remained untracked/unchanged but an unnecessary same-host 0600 scratch copy was created and removed (no values used, printed or committed); (6) false intentionally relaxes corpus approval only. The final-head CI (all four named checks plus the full 13-command baseline and cleanup) and the full local baseline are NOT RUN before publication and NOT claimed; strategy/root verifies them on the published final head before the authorized development merge. No live Qwen call, deployed-backend, linguistic-quality or MVP claim; no human evaluation dataset.",
  "human_gates": "Decision NONE; no CRITICAL append. The owner steering (one span per review call default, no extensive local testing for the numeric adjustment, both existing foreground agents, complete only the necessary reconciliation) is recorded in the order and private receipts without rewriting issued records. Strategy/root owns the final-head review, conditional development merge, local FF and private accepted refresh; coding performs no merge, automerge or deployment.",
  "scope": "Same 046-b, same branch, actual single PR52 (AMEND_EXISTING_PR). Non-report implementation commits I_b bac8d62 and I_b2 d90265d committed and pushed; this report is the sole-path SELF with literal parent d90265d2f5ba4d2615036d2d02bcd3c96762a3a5. No new PR, no merge/automerge, no deployment, no history rewrite, no new agent/process, no new suite, gate or CI behavior change, no product/default/detector/acceptance/parser/protection/span/metadata/logprobs/lifecycle/budget change."
}
```

Result: COMPLETE

Implementation head SHA: d90265d2f5ba4d2615036d2d02bcd3c96762a3a5

Report publication commit: SELF

This round reconciles the observed legacy multi-span CI fixtures with the
owner-selected one-span default on the same single PR. The 84-case focused
suite passes at I_b and the full existing composed module (30 tests,
including the two corrected selection-maximum cases) passes at I_b2;
configured Ruff, strict mypy, uv lock, the order-bound candidate-review and
both whitespace bases pass at I_b. Final-head CI is checked by strategy/root
on the published head after this SELF report.

This document does not claim its future push, remote verification, final-head CI, merge,
deployment, or milestone acceptance has occurred.
