# FINAL REPORT 045-b — Reconcile the twenty-target default and regression axes

```oap-report
{
  "id": "045-b",
  "result": "COMPLETE",
  "order_path": "oap/orders/045-b-review-target-default-20-forward-correction.md",
  "order_sha256": "b199e119193cc38d6dc688d1be11cd92c2e5047e523aac6a30ee7a29be94146d",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "a4ff4122484758f23cea131b282ce594a9cde706cc1fba4151c08614243b9e9d",
    "ARCHITECTURE.md": "eb09646c45055cf442c30b061967dbaa9e3e22989ad09b9d867bc5947daa4610",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "7c97e9ce014e92323b0e295fbc9807fe173ad5ee386d45e6097978fc3cba4768",
    "oap/governance/WORKSPACE-LAYOUT.json": "90f8b69f4054dffb4d93313da54841ccfddafdca511b86604765d51b63631d16",
    "oap/prompts/coding-round.md": "c682b1bbe016429bf4712a4174ae5ca4ec8b78ab36ebbc2c9b3ce625d83d3ffd",
    "oap/prompts/ica-start.md": "2311778a8c2f8cbfa24bbc9be1eed30d14289f3d82c2b5e8da70d806b12d70f4",
    "oap/prompts/strategic-start.md": "ba91f90ef1a8692472661900f1f91faacafa1a47954222c0e75e2f9d9752f6ae",
    "oap/strategic-instructions/AGENTS.md": "c08be7ea6f50ff218948e06ca942d40ce370b041f3580035a4f8ae8ef37c8221",
    "oap/strategic-instructions/OAP-COMMUNICATION-strategic.md": "83c87a5277ca798609422927e47caa2babab2cf555824813cbbe7f4ac2531ea5",
    "oap/strategic-instructions/strategic_model_init_material.md": "ac972d8e5fcd58b263df11d044aafed9fb1017d2173157d829fbc2953a1ba3b6"
  },
  "publication_commit": "SELF",
  "implementation_head": "42cb7983694d9ad33a2345a8aec77aa0aa49e9f4",
  "publication_verified": false,
  "pr_mode": "AMEND_EXISTING_PR",
  "pr": 51,
  "pr_url": "https://github.com/ulfe-lmi/slaif-llm-response-language-repair/pull/51",
  "pr_state": "open",
  "branch": "oap/045-review-target-default-20",
  "base_sha": "c91ec8215b68f94c883d17c0381f00b7acd1209a",
  "starting_remote_sha": "cb9b97a4cd29314f446b48e2be682c82f367ee87",
  "no_merge": true,
  "checks": [
    {
      "command": "Bounded 221-case suite (ordered reconciliation axes + current-default TwentyTargetDefaultTests) via qualified Python3.12.15/Pandoc3.7.0.2 (CONCEPT_PANDOC)",
      "result": "PASSED",
      "sha": "42cb7983694d9ad33a2345a8aec77aa0aa49e9f4",
      "publication_head_claim": false,
      "note": "Ran 221 tests in 84.600s, exit 0, no skips; log formal221-at-Ib.log"
    },
    {
      "command": "REPO_ROOT/.venv/bin/ruff check src scripts tests",
      "result": "PASSED",
      "sha": "42cb7983694d9ad33a2345a8aec77aa0aa49e9f4",
      "publication_head_claim": false
    },
    {
      "command": "REPO_ROOT/.venv/bin/mypy src tests/contract",
      "result": "PASSED",
      "sha": "42cb7983694d9ad33a2345a8aec77aa0aa49e9f4",
      "publication_head_claim": false
    },
    {
      "command": "uv lock --check",
      "result": "PASSED",
      "sha": "42cb7983694d9ad33a2345a8aec77aa0aa49e9f4",
      "publication_head_claim": false
    },
    {
      "command": "python3 oap/bin/oap_cli.py candidate-review --order oap/orders/045-b-review-target-default-20-forward-correction.md --order-sha256 b199e119193cc38d6dc688d1be11cd92c2e5047e523aac6a30ee7a29be94146d --accepted-ref c91ec8215b68f94c883d17c0381f00b7acd1209a --order-id 045-b",
      "result": "PASSED",
      "sha": "42cb7983694d9ad33a2345a8aec77aa0aa49e9f4",
      "publication_head_claim": false,
      "note": "candidate review valid; four standalone governance bullets parsed against trusted N"
    },
    {
      "command": "python3 oap/bin/check_whitespace.py --base 2832fa1e51bdf3641aabbd81feab8ddb64a876da --revision 42cb7983694d9ad33a2345a8aec77aa0aa49e9f4",
      "result": "PASSED",
      "sha": "42cb7983694d9ad33a2345a8aec77aa0aa49e9f4",
      "publication_head_claim": false
    },
    {
      "command": "python3 oap/bin/check_whitespace.py --base 82ea1e6f4173934fa47bb34ee6a6f78338d3603a --revision 42cb7983694d9ad33a2345a8aec77aa0aa49e9f4",
      "result": "PASSED",
      "sha": "42cb7983694d9ad33a2345a8aec77aa0aa49e9f4",
      "publication_head_claim": false
    },
    {
      "command": "Precommit 221-case epoch (UNCOMMITTED working source at activation 5229038, CONCEPT_PANDOC not exported)",
      "result": "FAILED",
      "sha": "5229038961f85407fde10faf263dfd57a2106a3e",
      "publication_head_claim": false,
      "note": "7 setUp failures + 4 skips in 80.481s; ALL failures were the qualified-Pandoc environment gate (missing CONCEPT_PANDOC), zero product/test assertions. Retained honestly as an uncommitted source epoch (log bounded221.log); superseded by the formal at-I_b PASSED run. Not a stock-test pass and not labeled as a tested commit."
    },
    {
      "command": "Final-head CI (Application baseline, Research reproducibility, OAP bootstrap acceptance, OAP report history; full 13-command baseline and cleanup)",
      "result": "NOT RUN",
      "sha": "42cb7983694d9ad33a2345a8aec77aa0aa49e9f4",
      "publication_head_claim": false,
      "note": "Not observable before SELF commit/push; strategy must check the published final head. No future CI success claimed here."
    }
  ],
  "critical_action": "NONE",
  "pr_observed_at": "2026-11-29T04:13:23Z",
  "report_written_at": "2026-11-29T04:16:19Z",
  "implementation": "Same-PR correction on PR51/branch oap/045-review-target-default-20, sole non-report commit I_b 42cb798 (parent activation 5229038). Test-only axis reconciliation, zero runtime/docs/governance/projection byte changes: (1) test_evidence_budget EngineEarlyLateTests/ProxyRoundTripTests setUp policies add explicit targets_per_call=4 beside characters_per_call=100000; (2) test_analysis_policy UsefulRepairTests/FreshRequestAfterBypassTests pass an explicit old-four policy to BOTH the real ResponsesReviewer and its real RepairEngine, and ProxyRoundTripTests passes the same explicit-four policy into its existing paired _Harness; (3) test_composed_validation test_multiword_adjacent_group_rejects_whole and test_composed_never_queries_internal_span_words and (4) test_runtime_acceptance PhraseConsumerTests._run change only the default-specific detector-callback maximum from 4 to the actual current default 20 (selection maximum B*T at B=1, not a corpus-query row limit); (5) test_repair_details_integration three two-batch fixtures pass the explicit old-four policy so 6 targets still produce the intended two actual batches. Two workflow candidate-review pins (application-baseline.yml, oap-bootstrap.yml) rebound to immutable order 045-b path/hash/id against accepted N; research machine counter oap_reports_reviewed 110->111 paired with this SELF report (112 physical reports, 007-o exclusion unchanged). All payloads, fake responses, quota values, evidence_failure, known/unknown usage, counts, n-gram-key/internal-span-word/mapping/rejection/repaired-text assertions, data, injected boundaries and production query limits unchanged.",
  "documentation": "No documentation byte changes in this correction. Ha INSTALL/default/runtime-config instructions and architecture 2.6 remain exact: explicit operator TOML values (including old 4) are honored until edited and the proxy is restarted (no hot reload), omitted values inherit defaults, and twenty is a maximum rather than a promised correction count. Only the affected test-axis comments and the PR/report accuracy were updated.",
  "criteria": "A1 PASSED: the order-bound candidate-review validator accepted the corrected four-bullet authorization against trusted N and preserved the qualified architecture 2.6 current source bytes and all old history (candidate review valid at I_b). A2 PASSED: every prior meaningful regression keeps its assertions and original purpose - old fixed-four/two-batch/eligibility/quota axes are now explicit, the actual current-default callback maximum 20 is asserted where intended, and the unchanged new twenty-target cases still prove one call, supported edits beyond four, 21-cap, 1024/1025, TOML edit/restart and lower-prompt rejection (221-case suite green at I_b). A3 PARTIAL: CI pins/counter are accurate and locally proven, but all-four final-head CI with the full 13-command baseline and cleanup is NOT RUN before push and must be checked by strategy on the published final head. A4 IN PROGRESS: normal same-PR SELF publication with literal parent I_b, push, and remote verification follow; strategy independently reviews and conditionally merges development only.",
  "negative_paths": "No weakening of any evidence/ngram/mapping/usage/cancel assertion. The old four-target and two-batch fixtures keep their exact payloads, quota values, fault injections, exact original/final metadata, both actual calls, aggregated usage, reset and coordinate assertions; only the policy axis is made explicit. The three callback assertions record the real current default selection maximum (20), not a relaxed limit. No broad exception catch, cap increase, test deletion, monkeypatch of DEFAULT_POLICY, or common-harness change. The precommit epoch failure was an environment gate (missing CONCEPT_PANDOC), not a suppressed product assertion, and is preserved and recovered, not hidden.",
  "boundary_fidelity": "Fakes stay outside the real named boundary: only the main upstream and the review endpoint are synthetic owned loopback servers; the proxy, RepairEngine, Pandoc, read-only SQLite corpus and the real ResponsesReviewer protocol client are actual code. The explicit-four fixtures pin the policy instance to BOTH the real engine and its paired real reviewer (same instance), preserving the original proof axes without disguising the default-20 path, which the unchanged TwentyTargetDefaultTests prove on the actual default.",
  "setup": "Qualified Python 3.12.15 (.venv) and pinned Pandoc 3.7.0.2 via CONCEPT_PANDOC; existing locked dependencies; no new setup. Two recoveries reported honestly: (1) the first precommit 221 epoch failed 7 setUp / 4 skip because CONCEPT_PANDOC was not exported - an environment-only gate, recovered by the formal at-I_b run with CONCEPT_PANDOC set; (2) during a pre-commit lint check a plain git stash/pop was used to compare against HEAD and all eight working paths were restored intact with no loss (root preservation incident/snapshot exists); this was outside the ordered non-stash constraint and is disclosed here rather than claimed away. No broad catch, skip, or assertion weakening in any code change.",
  "privacy": "Preserved the 5152 untracked files, unchanged list identity, ignored unread key.txt 0600, and all old branches/worktrees/orders/reports/private histories. No raw owner text, target/replacement, review prompt/output, or credentials in this report or any public file. Private finite logs captured at the root-supplied STRATEGIC_HOME location (dirs 700 / files 600): bounded221.log (precommit epoch), formal221-at-Ib.log, checks-at-Ib.log. No external model repair calls, new data acquisition, or redistribution.",
  "limits": "Final-head CI (all four named checks plus the full 13-command baseline and cleanup) is not observable before this report's own publication and is NOT claimed; strategy verifies it on the published final head. No live/deployed-backend/linguistic-quality/MVP claim and no separate human evaluation dataset. The precommit epoch is an uncommitted-source observation, not a committed fix.",
  "human_gates": "Decision NONE; no CRITICAL append. No human milestone acceptance or deployment authority asserted. Owner existing development/publication recovery/RTX allowances remain; no separate human evaluation dataset required. Strategy owns further bounded order/review/development merge, not coding.",
  "scope": "Same 045-b / same branch / actual PR51 only, AMEND_EXISTING_PR. Non-report implementation I_b 42cb798 committed and pushed; this report is the sole-path SELF with literal parent I_b. No new PR, no merge/auto-merge, no deployment, no history rewrite, no parser fallback, no acceptance relaxation, no gateway/provider/model/service/network/GPU changes."
}
```

Result: COMPLETE

Implementation head SHA: 42cb7983694d9ad33a2345a8aec77aa0aa49e9f4

Report publication commit: SELF

This correction reconciles the twenty-target default regression axes on the same PR.
The bounded 221-case suite, Ruff, strict mypy, uv lock, the order-bound candidate-review,
and both whitespace bases all pass at the actual implementation head I_b. Final-head CI is
checked by strategy on the published head after this SELF report.

This document does not claim its future push, remote verification, final-head CI, merge,
deployment, or milestone acceptance has occurred.
