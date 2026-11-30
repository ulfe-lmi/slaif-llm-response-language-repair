# FINAL REPORT 046-a — Post-LLM linguistic verification made explicit, one span per review call

```oap-report
{
  "id": "046-a",
  "result": "COMPLETE",
  "order_path": "oap/orders/046-a-post-llm-verification-option.md",
  "order_sha256": "e216cc76bb044150e8cfbcaee5e94d7b2a3a090de23ad0c7052f8f183b05ac5b",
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
  "implementation_head": "5ff4435f3a129298d1fc8f400c0155ce03da5d9f",
  "publication_verified": false,
  "pr_mode": "CREATE_NEW_PR",
  "pr": 52,
  "pr_url": "https://github.com/ulfe-lmi/slaif-llm-response-language-repair/pull/52",
  "pr_state": "open",
  "branch": "oap/046-post-llm-verification-option",
  "base_sha": "1c5bdc50feab106b16b92c9cb12f17353b32222b",
  "starting_remote_sha": "1c5bdc50feab106b16b92c9cb12f17353b32222b",
  "no_merge": true,
  "checks": [
    {
      "command": "Focused 34-case suite (OneTargetDefaultTests 2 + test_post_llm_verification 28 + four named ProxyIntegrationTests transport cases) via .venv Python 3.12.15 with CONCEPT_PANDOC=/usr/bin/pandoc (3.7.0.2)",
      "result": "PASSED",
      "sha": "5ff4435f3a129298d1fc8f400c0155ce03da5d9f",
      "publication_head_claim": false,
      "note": "Ran 34 tests in 14.423s, OK, no skips (log final-focused-5ff4435.log); OneTargetDefaultTests send exactly one span per call on the actual default policy via real HTTP; the post_llm suite covers the exact-bool config, startup-before-side-effects and strict-vs-false paired behavior; the four transport cases are the three explicit two-target-policy methods plus the default-policy T-independent isolation case"
    },
    {
      "command": "Root-independent focused 30-case suite (OneTargetDefaultTests 2 + test_post_llm_verification 28) at I1",
      "result": "PASSED",
      "sha": "c264464c071f8d2d67c1cb009adedcb00ca5f0d0",
      "publication_head_claim": false,
      "note": "30 passed in 5.687s at literal I1 (receipts root-focused-c264464.json/log); root one-target focused wire log root-one-target-focused.log shows 1 span in each of 2 real default-policy calls"
    },
    {
      "command": ".venv/bin/ruff check src scripts tests",
      "result": "PASSED",
      "sha": "5ff4435f3a129298d1fc8f400c0155ce03da5d9f",
      "publication_head_claim": false,
      "note": "configured lint scope; the 17 pre-existing findings in concept-verification test files are outside this configured scope and were deliberately not fixed or classified per owner instruction"
    },
    {
      "command": ".venv/bin/mypy src tests/contract",
      "result": "PASSED",
      "sha": "5ff4435f3a129298d1fc8f400c0155ce03da5d9f",
      "publication_head_claim": false,
      "note": "strict, 14 files"
    },
    {
      "command": "uv lock --check",
      "result": "PASSED",
      "sha": "5ff4435f3a129298d1fc8f400c0155ce03da5d9f",
      "publication_head_claim": false,
      "note": "uv.lock byte-identical to accepted M"
    },
    {
      "command": "python3 oap/bin/oap_cli.py candidate-review --order oap/orders/046-a-post-llm-verification-option.md --order-sha256 e216cc76bb044150e8cfbcaee5e94d7b2a3a090de23ad0c7052f8f183b05ac5b --accepted-ref 1c5bdc50feab106b16b92c9cb12f17353b32222b --order-id 046-a",
      "result": "PASSED",
      "sha": "5ff4435f3a129298d1fc8f400c0155ce03da5d9f",
      "publication_head_claim": false,
      "note": "candidate review valid against trusted M; coding_bytes 41338 within the unchanged 50000 cap"
    },
    {
      "command": "python3 oap/bin/check_whitespace.py --base 2832fa1e51bdf3641aabbd81feab8ddb64a876da --revision 5ff4435f3a129298d1fc8f400c0155ce03da5d9f",
      "result": "PASSED",
      "sha": "5ff4435f3a129298d1fc8f400c0155ce03da5d9f",
      "publication_head_claim": false,
      "note": "6 pre-existing incident paths in oap/orders and oap/reports, none from this round"
    },
    {
      "command": "python3 oap/bin/check_whitespace.py --base 82ea1e6f4173934fa47bb34ee6a6f78338d3603a --revision 5ff4435f3a129298d1fc8f400c0155ce03da5d9f",
      "result": "PASSED",
      "sha": "5ff4435f3a129298d1fc8f400c0155ce03da5d9f",
      "publication_head_claim": false,
      "note": "6 pre-existing incident paths in oap/orders and oap/reports, none from this round"
    },
    {
      "command": "443-case affected test run (UNCOMMITTED working source above activation 5b6b246, pre fixture pins, CONCEPT_PANDOC set)",
      "result": "FAILED",
      "sha": "5b6b246d62c1d7ae507f95786e57ce7507a54afc",
      "publication_head_claim": false,
      "note": "10 failures + 2 errors in 443 cases (log test-run-affected.log); all in multi-target fixture policy expectations after the owner-steered one-span default plus two adapter signature sites; fixed in I1/I2 by explicit policy pins with assertions preserved. Uncommitted working-tree epoch, superseded by the formal focused PASSED runs at I1 and I; not a stock-test pass and not labeled as a tested commit."
    },
    {
      "command": "Extra full local suite: .venv/bin/python -m unittest discover -s concept-verification/tests -t .",
      "result": "NOT RUN",
      "sha": "5b6b246d62c1d7ae507f95786e57ce7507a54afc",
      "publication_head_claim": false,
      "note": "Owned run (parent python 4135230 under bash 4135229) started 00:32:34Z on uncommitted working source and was cleanly cancelled and reaped on the owner testing constraint of 2026-11-30 (no extensive local testing for the numeric adjustment); no result of this run is claimed anywhere; the earlier 1401-case full discover (OK, pre-default-change checkpoint) remains the only local full-suite evidence (log full-discover-default1.log)"
    },
    {
      "command": "Full local 13-command baseline and cleanup",
      "result": "NOT RUN",
      "sha": "5ff4435f3a129298d1fc8f400c0155ce03da5d9f",
      "publication_head_claim": false,
      "note": "Owner testing constraint 2026-11-30: not duplicated locally; runs in final-head CI"
    },
    {
      "command": "Final-head CI (Application baseline, Research reproducibility, OAP bootstrap acceptance, OAP report history; full 13-command baseline and cleanup)",
      "result": "NOT RUN",
      "sha": "5ff4435f3a129298d1fc8f400c0155ce03da5d9f",
      "publication_head_claim": false,
      "note": "Not observable before SELF commit/push; strategy must check the published final head. No future CI success claimed here."
    }
  ],
  "critical_action": "NONE",
  "pr_observed_at": "2026-11-30T01:08:09Z",
  "report_written_at": "2026-11-30T01:40:41Z",
  "implementation": "Same-branch CREATE_NEW_PR publication on PR52/branch oap/046-post-llm-verification-option from trusted M 1c5bdc50, two non-report commits: I1 c264464 (17 files) implements the product, the operator docs and the new 1094-line 28-case tests/test_post_llm_verification.py; final I 5ff4435 (13 files) completes the DOC-1/DOC-2 architecture corrections, the full governance reconciliation, the order-bound CI pins, the research counter, the observed multi-target fixture pins and two import-order fixes. Product: new [review] post_llm_verification exact-bool TOML option (type is bool; integers 0/1, strings and null rejected with content-free startup errors before bind/model/corpus side effects) in repair-proxy.toml and review_policy.py, Python and shipped default true, omitted field true, explicit false honored, final defaulted dataclass field preserving positional ReviewPolicy construction compatibility, immutable per instance (edit and restart, no hot reload), never sent upstream; with false, runtime_acceptance.accept and composed_validation.validate_composed skip ONLY the post-review corpus linguistic approval (no unigram/ngram corpus comparison or censored-context veto) at both the individual and the composed stage, after ALL mandatory structural/Pandoc/protected/exact-span/lexical-shape guards, under the fixed honest label accepted-llm-proposal and never independent-evidence; detection, detector corpus eligibility, proposal bounds, budgets, lifecycle, logprobs and metadata behavior unchanged; an AST comparison proves the entire acceptance executable body identical to accepted M except the single opt-out branch. Attributed owner steering 2026-11-30 (private receipt owner-steering-20261130.json; recorded in docs/revision record/this report without rewriting the issued order or history): targets_per_call shipped and Python default 20 -> 1 (one span per review call; still operator-configurable), explicitly superseding the order unchanged-other-defaults statement for this one numeric field only; all other budgets preserved (B=ceil(N/1024), prompt 16384, post_llm_verification and all other defaults); no CI behavior change or extensive testing for the numeric adjustment; focused actual one-target wire proof: OneTargetDefaultTests (2 cases) send exactly one span in each of two real default-policy HTTP calls. Strategic-review corrections to existing R1/R7 applied before publication: compact A-CONFIG-01 restored the fixed-value/secret-free pre-bind refusal and the SAME effective policy instance to engine/reviewer within the unchanged cap; the default-true-only rule scoped explicitly to corpus linguistic rules so mandatory structural conditions cannot be read as conditional; INSTALL wording corrected to To disable post-LLM linguistic verification with an explicit [review] TOML snippet. Test fixture pins (no product code, no new tests, no global DEFAULT_POLICY monkeypatch, frozen legacy config.py constants untouched): explicit two-target policy at the three multi-target ProxyIntegrationTests methods (test_review_transport.py) and at the test_review_batch two-occurrence fixture, the SAME effective policy object passed to BOTH the real ResponsesReviewer (constructor accepts policy, qwen_client.py line 137 - root correction of the secondary false no-policy claim, receipt root-transport-review-correction.json) and its paired real RepairEngine; the T-independent isolation case keeps the default policy; default-path proofs remain on the actual default. Governance: architecture 2.6 -> 2.7 with sections 9-14 narrowly qualified (strict formula retained conditional on true), 18.1-18.8 byte-exact, 18.9 owner-authorization exception appended, DOC-1 (with true every CORPUS ACCEPTANCE behavior is byte-identical to 2.6; T1 selection deliberately changed) and DOC-2 grammar corrections; compact A-ACCEPT-02/A-CONFIG-01 re-pinned to 2.7 (19996B within the unchanged 20000B cap); DISTILLATION-MAP/MANIFEST/CONTEXT-BUDGET realigned to actual byte totals and fingerprints with fingerprint-only membership unchanged; law files, SECURITY.md and TESTING.md verified unchanged (root accepted the no-law-edit rationale: the owner-authorized option is fully recorded in ARCH 10/11/12/18.9 and the compact obligations). The two existing application-baseline/oap-bootstrap workflow candidate-review pins rebound to 046-a path/exact order hash e216cc76bb044150e8cfbcaee5e94d7b2a3a090de23ad0c7052f8f183b05ac5b/M with no gate or budget change; research/RESEARCH-STATE.md oap_reports_reviewed 111 -> 112 paired with this single 046 report (113 physical reports, 007-o exclusion, registry 42 and incidents 2 unchanged).",
  "documentation": "Operator-facing R7 updates in README.md, INSTALL.md, QUICKSTART.md and concept-verification/README.md: exact [review] TOML snippet, true default, edit-and-restart without hot reload, detection remains selective and the corpus remains required for detection, false accepts structurally safe LLM local proposals without independent corpus approval and may lower linguistic reliability, structural/protected/exact-span safety remains mandatory, and the option is not a whole-answer grammar checker and makes no independent-quality claim; installation wording corrected to To disable post-LLM linguistic verification with the explicit TOML snippet. Architecture 2.7 current-source claims advanced in the affected sections only with historical 18.1-18.8 and PLAN preserved; compact obligations, distillation-map rows and manifest identities updated with exact measurements and the CONTEXT-BUDGET table within unchanged caps.",
  "criteria": "A1 PASSED: typed immutable startup TOML behavior proven - omitted true, explicit true, explicit false honored, exact-bool rejection of 0/1/strings/null with content-free startup errors before bind/model/corpus side effects, restart-to-apply, flag never on the wire (test_post_llm_verification plus updated test_review_policy, 28/28 at I1 and I). A2 PASSED: actual paired strict-vs-false JSON and SSE boundary proofs with real proxy, RepairEngine, pinned Pandoc 3.7.0.2, read-only RuntimeCorpus, real ResponsesReviewer and owned synthetic transport peer - strict default rejects missing/censored replacement support, false accepts the same structurally safe proposal with exact original/delivered/edit coordinates and non-answer metadata preservation, no post-review corpus queries under false while the detector still uses the corpus, fixed accepted-llm-proposal label, multi-edit adjacent composed propagation with all mapping/rebasing/stale-neighbor/barrier/protected/whole-token proof and combined exact-patch validation retained. A3 PASSED locally, PARTIAL for final CI: all mandatory parser/protection/proposal/shape/span/mapping/patch negatives and existing lifecycle/logprobs/metadata behavior preserved and detector remains selective; the four named final-head CI gates and the full 13-command baseline with cleanup are NOT RUN before push and strategy checks them on the published final head. A4 IN PROGRESS: current docs/architecture/compact/law projections reconciled within unchanged budgets and protected history (compact 19996B) and the qualified focused checks plus configured Ruff, strict mypy, uv lock, order-bound candidate-review and both whitespace bases all green at I; final-head CI remains for strategy. A5 IN PROGRESS: actual single PR52 published and this sole-path SELF commit with literal parent I follows, with normal remote verification; no deployment and no quality/MVP claim.",
  "negative_paths": "No weakening of any structural, protection, span, mapping, patch, evidence, n-gram, usage, cancel, logprobs or metadata assertion. The observed multi-target fixture corrections pin explicit policies at the fixture boundaries (two-target policy in three ProxyIntegrationTests methods and the review-batch two-occurrence fixture; SAME effective policy instance to reviewer and engine) and keep every original payload, fault injection, exact coordinate, usage, reset and assertion; no broad monkeypatch of product DEFAULT_POLICY and no change to the frozen legacy config.py constants. The two import-order fixes are style-only. The 443-case pre-fix epoch (10 failures + 2 errors) and the cancelled 00:32:34Z full discover are disclosed honestly and neither is claimed; the CANCELLED run is not a pass. The 17 pre-existing ruff findings in concept-verification test files are outside the configured ruff check src scripts tests scope and were deliberately not fixed or classified per owner instruction.",
  "boundary_fidelity": "Fakes stay outside the real named boundary: only the main upstream and the review endpoint are synthetic owned loopback servers on finite ephemeral ports; the proxy, RepairEngine, pinned Pandoc 3.7.0.2, read-only SQLite corpus and the real ResponsesReviewer protocol client (which accepts the policy at construction, qwen_client.py line 137) are actual code. The default path is proven on the actual default policy without monkeypatching (OneTargetDefaultTests real HTTP), and the explicit-policy fixtures pass the SAME effective instance to both the real reviewer and the real engine, preserving the original proof axes.",
  "setup": "Qualified Python 3.12.15 (.venv) and pinned Pandoc 3.7.0.2 via CONCEPT_PANDOC=/usr/bin/pandoc; existing locked dependencies; no new setup, dependency, service, port, network, auth, model or profile change. Two process-discipline incidents disclosed: (1) an owned extra full unittest discover started 00:32:34Z after the owner testing constraint and was cleanly cancelled and reaped with no orphan processes - CANCELLED, not passed; (2) a pre-publication 443-case working-tree epoch failed on the fixture policy expectations and was recovered by the explicit pins.",
  "privacy": "Preserved the 5152 untracked files with unchanged list identity (NUL-list SHA256 73fe9ef2757fee5c06ff9cf6ec4fdfebec04a733de7688bb4ce0158521e10b8f), ignored unread key.txt 0600 (never staged, printed or read), and all branches, worktrees, issued orders, prior reports and private histories. No raw owner text, target/replacement, review prompt/output, customer data or credentials in this report or any public file. Private receipts at the STRATEGIC_HOME workorders location (dirs 0700 / files 0600): owner-steering-20261130.json, owner-finish-direction-20261130.json, parallel-owner-authorization.json, secondary-foreground-assignment.txt, strategic-reconciliation.json, root-focused-c264464.json/log, root-one-target-focused.log, root-transport-review-correction.json, root-integrity-5ff4435.json, final-focused-5ff4435.log, full-discover-default1.log, test-run-affected.log and secondary-review/ read-only review artifacts (its scratch copy was removed by root). No external model repair calls, new data acquisition, or redistribution.",
  "limits": "Final-head CI (all four named checks plus the full 13-command baseline and cleanup) and the full local baseline are NOT RUN before publication per the owner testing constraint and are NOT claimed; strategy verifies them on the published final head. The cancelled 00:32:34Z discover result is nowhere claimed; the pre-change 1401-case full discover remains the only local full-suite evidence. No live Qwen call, deployed-backend, linguistic-quality or MVP claim; no human evaluation dataset. The 17 pre-existing ruff findings in concept-verification test files are out of the configured lint scope and untouched.",
  "human_gates": "Decision NONE; no CRITICAL append. The attributed owner steering (one span per review call default, no extensive testing for the numeric adjustment, parallel two-pane coordination, stop-and-finish) is recorded in private receipts and in this report without rewriting the issued order or history. Strategy owns the further bounded review, conditional development merge, local FF and private accepted refresh; coding performs no merge, automerge or deployment.",
  "scope": "Same 046-a, same branch, actual single PR52 (CREATE_NEW_PR). Non-report implementation commits I1 c264464 and final I 5ff4435 committed and pushed; this report is the sole-path SELF with literal parent 5ff4435f3a129298d1fc8f400c0155ce03da5d9f. No new PR, no merge/automerge, no deployment, no history rewrite, no new agent/process/model/profile/home/auth change, no new suite, gate or CI behavior change, no parser fallback, no acceptance relaxation, no gateway/provider/model/service/network/GPU change."
}
```

Result: COMPLETE

Implementation head SHA: 5ff4435f3a129298d1fc8f400c0155ce03da5d9f

Report publication commit: SELF

This round makes post-LLM linguistic verification an explicit default-enabled TOML option
and ships the owner-steered one-span-per-review-call default on the same single PR.
The focused 34-case suite (including the actual default-policy one-target wire and the
strict-vs-false paired proofs), the configured Ruff, strict mypy, uv lock, the order-bound
candidate-review and both whitespace bases all pass at the actual implementation head I.
Final-head CI is checked by strategy on the published head after this SELF report.

This document does not claim its future push, remote verification, final-head CI, merge,
deployment, or milestone acceptance has occurred.
