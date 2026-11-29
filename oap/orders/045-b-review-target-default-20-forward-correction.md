# Work order 045-b — Reconcile the twenty-target default and regression axes

Status: FINAL

## Identity

Objective 045, corrective round 045-b, AMEND_EXISTING_PR. Keep actual open PR
#51, https://github.com/ulfe-lmi/slaif-llm-response-language-repair/pull/51,
and branch oap/045-review-target-default-20. Repository
ulfe-lmi/slaif-llm-response-language-repair, default main, trusted accepted base
c91ec8215b68f94c883d17c0381f00b7acd1209a. Use only the existing foreground coding
pane adopted by the verified dispatcher. No new/background coding agents.

## Provenance

H: Owner requests the default twenty instead of four and runtime configuration.
A: Issued immutable 045-a and accepted architecture 2.5 sections 9/10/14/18.
E: Actual initial-I CI run 46217369412/job141204407541 failed full pytest:
17 failed, 2251 passed, 58 skipped, 726 subtests passed, 1621.58 s, cleanup PASSED.
The failures are sixteen default/batch-fixture regressions plus the prospective
report counter before the a report. Actual run46217369402 passed226 bootstrap
tests then failed GOVERNANCE_PATHS_EMPTY: root incorrectly wrote the four allowed
Governance paths inline in 045-a; its existing parser requires separate bullets.
I: Root actual Ha focused31tests reproduced13failures in analysis/composed/phrase/
details cases; prior actual I eleven quota tests had2failures/1error. A private
in-memory test-source replay of the exact bounded changes below passed47tests in
40.871s, including the unchanged five real-transport default20 cases. This is
counterfactual evidence, not a committed fix or a stock-test PASS. Exact private
receipts root-all-default-fixture-counterfactual.json/output and
root-045a-I-evidence-budget-regression.json remain preserved. No raw owner text.

## Current verified state

Observed03:34:08UTC: remote main is accepted N above; PR51 is OPEN, same repository
and branch, head Ha=cb9b97a4cd29314f446b48e2be682c82f367ee87. Ha adds only
045-a's factual BLOCKED report; its sole parent is implementation
I=5c35f73eeefa92f2556cf0caf5a69fc49ee0351d. Normal root REMOTE report verification
passed, physical report count111, and the sole response reader received exact OK
and closed. The existing V100-selected foreground coding session is idle; do not
replay a or create another PR. Tracked worktree clean. Preserve5152untracked files,
unchanged list identity, ignored unread key.txt0600, all old orders/reports,
branches/worktrees/private drafts and incident history. No deployment occurred.

## Governance

Against the exact trusted accepted N, allowed current source/projection paths are:

- ARCHITECTURE.md
- ARCHITECTURE-for-agents.md
- oap/governance/DISTILLATION-MAP.md
- oap/governance/MANIFEST.json

This formally authorizes only the already ordered2.5-to-2.6 numeric-default delta
present in Ha: T4to20, derivedmaximum128to640, prompt8192to16384, affected current
clauses and appended18.8; every prior history record and unrelated clause stay
byte-exact. Preserve the qualified existing candidate bytes in this correction;
do not introduce2.7 or rewrite attribution to045-a. Full architecture SHA256
0d2fcb5f2ed4e4ea13b0af1062301820bac10c66d58cfd1715c882c6888629ad;
compact b06d4d2eb909291d7f752724dd1980df8ca1a236140b3522a483bf3e0fa237cd;
map1409e0ec381f7562ab9d37226f3323f27460d327f81a6dc00c0aa69137004fec;
manifestcc8032a7be07f8f5a49d87d7540d54a4171f8b2071930e860e3d0bfc4af62fc0.
Metadata retains accepted-N identities and the real old architecture hash, never
candidate self-authority. PLAN, CRITICAL, bootstrap sources/seeds, helper law,
old orders/reports and every unrelated source stay frozen. LR-001 through LR-014
remain mandatory. No new judgment debt; Decision NONE.

## Goal and dependencies

Finish the same configurable twenty-target default after the factual a report.
Resolve the order-format blocker and affected regression axes without changing
runtime code or weakening evidence/protection. Existing operator TOML values,
startup loading, prompt/request/output/call/resource/failure semantics remain as
ordered in a. No deployment, live-model traffic or new milestone gate.

## Scope

Only the five existing test files specified below, their narrowly adjacent
explanatory comments, two existing workflow candidate-review pins,
research/RESEARCH-STATE.md machine oap_reports_reviewed110to111, and own b
order/active/report. The counter pairs with one additional report:112physical
reports, established007-o exclusion unchanged. Registry42/incidents2 unchanged.
Retain all runtime/docs/architecture/projections/GFI/context values from Ha.
No blanket replacement of4, DEFAULT_POLICY monkeypatch or common harness change.

## Non-goals

No new product code or knob/hot reload, detector/ranking/acceptance/query quota
change, prompt/instruction/schema change, parser/Pandoc/protection/metadata/logprobs/
usage/cancellation change, dependency/model-weight/GPU/gateway/provider/network/
service/port/credential change, corpus acquisition/redistribution, research
programme, separate human evaluation dataset, ICA certification or deployment.
No new/background agents, Codex exec, reset/clean/stash/amend/force push, history
rewrite, merge or auto-merge by coding.

## Files and boundaries

Read the normal compact coding set, this exact active order, a report and the
relevant test/workflow/counter snippets. Do not read strategic checkpoints, old
handoffs, incident histories, future drafts, full strategic doctrine or broad
historical reports. Normal helper entry points already exist; do not investigate
their implementation for routine publication. If a new concrete failure requires
wider product mutation, report it to strategy; finish safe independent work.

## Requirements

1. Preserve issued045-a and its report exactly. Continue PR51/same branch. This
   round supersedes the earlier diagnosis that only two quota fixtures needed
   reconciliation: the full CI and direct Ha reproduction identify all16 affected
   product-test cases. The17th failure was the pre-report counter, now paired by
   Ha. A pending check alone is not the reason for this corrective round.
2. In test_evidence_budget.py only EngineEarlyLateTests and ProxyRoundTripTests
   setUp policies: add explicit targets_per_call=4 beside existing
   characters_per_call=100000. Preserve all payloads, fake responses, quota values,
   evidence_failure, known/unknown usage, counts and other assertions. Make the
   adjacent test-only axis comments accurate; no runtime budget change.
3. In test_analysis_policy.py only UsefulRepairTests and
   FreshRequestAfterBypassTests: use an explicit old-four review policy for BOTH
   the real ResponsesReviewer and its real RepairEngine, since their unchanged
   fake responses contain exactly four proposal IDs. In ProxyRoundTripTests only,
   pass the same explicit-four policy into its existing _Harness (which already
   pairs real engine/reviewer). Preserve all original analysis-eligibility limits,
   N/N+1 and UTF-8/Unicode/CRLF/exact-slice assertions, useful replacement, usage,
   bypass and follow-on request checks. These tests' default limits mean the
   unchanged analysis gate. Do not pin the entire module or alter common harnesses.
4. In test_composed_validation.py change only the two default-specific callback
   assertions for ComposedEngineTests.test_multiword_adjacent_group_rejects_whole
   and MappingBoundaryTests.test_composed_never_queries_internal_span_words:
   expected [("local-context",4)] becomes [("local-context",20)]. In
   test_runtime_acceptance.py change the one analogous assertion inside
   PhraseConsumerTests._run (covering its three cases) to20. This tuple records
   the detector selection maximum at B=1, not a corpus-query row limit. Keep all
   original ngram-key, internal-span-word, mapping, rejection and repaired-text
   assertions, all data, injected boundaries and production query limits unchanged.
5. In test_repair_details_integration.py only three existing fixtures:
   DetailsAcceptanceTests.test_batch_failure_returns_original_empty_edits,
   DetailsRequestLocalTests.test_request_local_reset_between_exchanges and
   DetailsMultiEditTests.test_multiple_length_changing_repeated_occurrences:
   pass explicit old-four policy to their existing _Harness so six targets still
   produce the intended actual two batches. Preserve fault injection, exact
   original/final metadata, both actual calls, aggregated usage, reset, repeated
   occurrences and all coordinate/assertion checks. Other details cases keep
   their actual current default. Add only narrowly useful axis comments.
6. Pin candidate-review in application-baseline.yml and oap-bootstrap.yml to this
   exact immutable b path/hash/id and accepted N. Keep all commands, 2400-second
   command timeout,60-minute job timeout,13-command driver and cleanup intact.
   Run the actual order-bound candidate-review; no parser weakening/manual PASS
   substitute. Update only the machine report counter110to111, paired with b's
   normal SELF report; preserve registry/incident counters and old prose/history.
7. Run supported Python3.12/pinned Pandoc focused tests below, configured Ruff,
   strict mypy, uv lock --check, order-bound candidate-review and both whitespace
   bases2832fa1e51bdf3641aabbd81feab8ddb64a876da and
   82ea1e6f4173934fa47bb34ee6a6f78338d3603a. Record actual tested SHA or honest
   uncommitted source hashes; do not relabel private counterfactuals as stock
   tests. Final-head CI must prove all four named checks and full13-command
   baseline/cleanup. Do not duplicate the long full baseline locally. Preserve
   failures and real exit status; no broad catches, skips or assertion deletion.
8. Normal publication: non-report implementation I_b, push/update SAME PR51,
   factual private report/preflight/canonical identical copy/sole-path SELF with
   literal parent I_b/push/normal REMOTE verify/ONE response OK then idle. No extra
   draft-approval pause. Reports distinguish implementation from final-head CI
   not observable before their own publication. No future push/CI/merge claims.
   Refresh PR title/body around final defaults, existing TOML edit/restart behavior
   and actual validation rather than the obsolete a-only blocker. No new PR.

## Acceptance criteria

A1 Existing validator accepts the correct four-bullet authorization against trusted
N and preserves qualified architecture2.6/current source bytes and all old history.
A2 Every prior meaningful regression keeps its assertions and original purpose:
old fixed-four/two-batch/eligibility/quota axes are explicit; actual current-default
callback maximum20 is asserted where intended. Unchanged new20-target cases still
prove one call, supported edits beyond four,21cap,1024/1025,TOML edit/restart and
lower prompt rejection. A3 Accurate CI pins/counter, all4final-head CI green with
all13baseline commands/cleanup proved. A4 Normal same-PR SELF/REMOTE publication;
strategy independently reviews and conditionally merges development only.

## Verification

From concept-verification, use the existing qualified Python/Pandoc environment.
The following named local suite is deliberately bounded to changed axes and the
positive current-default path; capture its real exit status and private log:

```sh
"$PYTHON312" -B -m unittest -v tests.test_review_policy tests.test_review_batch tests.test_evidence_budget.EngineEarlyLateTests tests.test_evidence_budget.ProxyRoundTripTests tests.test_analysis_policy.UsefulRepairTests tests.test_analysis_policy.FreshRequestAfterBypassTests tests.test_analysis_policy.ProxyRoundTripTests tests.test_composed_validation.ComposedEngineTests tests.test_composed_validation.MappingBoundaryTests tests.test_runtime_acceptance.PhraseConsumerTests tests.test_repair_details_integration.DetailsAcceptanceTests.test_batch_failure_returns_original_empty_edits tests.test_repair_details_integration.DetailsRequestLocalTests tests.test_repair_details_integration.DetailsMultiEditTests tests.test_scaled_review_integration.TwentyTargetDefaultTests
```

Expected coverage is221existing cases including the47-case reconciliation replay,
but report actual execution/counts, not this expectation as proof. Actual final-head
CI: Application baseline, Research reproducibility, OAP bootstrap acceptance,
OAP report history. Full scaled-review, transport, malformed, Unicode, code/math,
span integrity, failure/cancellation and usage regressions remain in full CI.
Missing/pending/cancelled is not PASS. Fakes stay outside the real named boundary.
No live/deployed-backend/linguistic-quality/MVP claim; no separate evaluation data.

## Local setup and constraints

Use only the adopted original foreground pane/PID/cwd/owner argv
codex --yolo --profile early-beta, with OAP_ROLE=coding explicit in helper
environments. Control was consumed once outside the model; do not read it again.
No new/background processes acting as coding agents, role-home/auth/profile/default
model config changes, or restart of a living agent. Session scheduling is managed
by strategy. Private dirs/files0700/0600, reject symlinks/wrong owner/type. Preserve
5152untracked and ignored unread key0600. No raw owner text, target/replacement,
review prompts/output or credentials in public reports. Protect all services,
GPUs/models, networks and occupied ports. No new dependency/data setup needed.

## Documentation

Keep Ha INSTALL/default/runtime-config instructions and architecture2.6 exact;
existing explicit values remain until edit/restart, omitted values inherit defaults,
and twenty is a maximum rather than promised corrections. Only affected test-axis
comments and final PR/report accuracy need updating. No unrelated doc rewrite.

## Git and report publication

Root publishes immutable b then active pointer separately, activation-only commit,
verified foreground dispatch/ONE control OK and one response reader. At a quiescent
checkpoint root may temporarily materialize the exact trusted-N four-file governance
view for normal accepted-runtime publication checks, with committed candidate byte
backups and finally restoration. No old source bytes are staged/committed; candidate
bytes must be restored and order-bound candidate review pass before coding handoff.
Private accepted authority stays N until accepted merge. Coding publishes normal
same-PR SELF/report/REMOTE/ONE OK, then idle. Root independently verifies reports,
actual final diff/CI, risks and deployment effects before expected-head development
merge, then remote/default/local FF/private accepted refresh. No backend deployment.

## Decision classification

D0 owner-directed default reconciliation and root order-format repair. The strongest
reason against merge remains greater review latency/output pressure and more CPU
candidate work; unchanged finite bounds, strict evidence, explicit operator lower
values and real positive/negative tests contain it. Fixed-fixture policies preserve
existing proof axes without disguising the default20 path. Revert bounded commits
if needed; no external migration. No new CRIT admission conditions are met.

## Deferred human adjudication

- Decision: NONE

## Metadata

```oap-metadata
{
  "id": "045-b",
  "title": "Reconcile twenty-target defaults, preserve regression axes and correct order-bound authorization",
  "objective": "045",
  "status": "FINAL",
  "phase": "TWENTY_TARGET_DEFAULT_REGRESSION_RECONCILIATION",
  "repository": "ulfe-lmi/slaif-llm-response-language-repair",
  "default_branch": "main",
  "base_sha": "c91ec8215b68f94c883d17c0381f00b7acd1209a",
  "branch": "oap/045-review-target-default-20",
  "pr_mode": "AMEND_EXISTING_PR",
  "pr": 51,
  "dependencies": [
    "044"
  ],
  "local_work": "Tracked clean at remotely verified Ha; preserve5152untracked/list73fe9ef2757fee5c06ff9cf6ec4fdfebec04a733de7688bb4ce0158521e10b8f, ignored unread key0600, all old branches/worktrees/orders/reports/private histories and original foreground sessions.",
  "prior_review": "045-a factualBLOCKED report Ha cb9b97a4cd29314f446b48e2be682c82f367ee87 soleparentI5c35f73eeefa92f2556cf0caf5a69fc49ee0351d; rootnormalREMOTEverify/oneOKcomplete/reporthistory111. ActualinitialI fullpytest17FAIL2251PASS58SKIP/726subtests/1621.58s/cleanupPASS. DirectHa31tests13FAIL pluspriorI11quota3failures; private47-caseinmemorycounterfactual40.871sPASS, NOTcommittedfix. Preservea; samePR51 remainsOPEN. Currentdefaultcallbackmaximum20 is intended, not a corpus-query rowlimit change.",
  "provenance": [
    {
      "kind": "H",
      "reference": "Owner2026-11-29: lift default4to20 and preserve operator runtime setting; no separate human evaluation dataset, existing foreground-only/profile/publication/RTX authorizations."
    },
    {
      "kind": "A",
      "reference": "Immutable045-a; trustedacceptedN ARCHITECTURE2.5 sections9/10/14/18; unchangedLR001..014; samePR correction preservingalreadyqualified2.6 default/projectiondelta and everyhistoryrecord."
    },
    {
      "kind": "E",
      "reference": "ActualGitHub initialI baseline run46217369412/job141204407541 https://github.com/ulfe-lmi/slaif-llm-response-language-repair/actions/runs/46217369412/job/141204407541 :fullpytest17failed2251passed58skipped726subtests1621.58s,cleanupPASSED. Bootstraprun46217369402 passed226tests thenfailedGOVERNANCE_PATHS_EMPTY causedbyrootpublishedinlineallowlist."
    },
    {
      "kind": "I",
      "reference": "RootdirectHa31focusedtests13fail9.512s inanalysis/composed/phrase/details; priorI11quotatests2fail1error26.400s. Privateinmemorysameproduct47-casecounterfactualwithonlyscopedtestpolicy/default-expectationchangesALLPASS40.871s, includingunchangedactual20target5caseclass. Receiptsroot-all-default-fixture-counterfactual.json/output androot-045a-I-evidence-budget-regression.json. Counterfactualisnotcommittedfix; executor must implement/test it normally."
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
  "governance_ref": "c91ec8215b68f94c883d17c0381f00b7acd1209a",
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
  "architecture_revision": {
    "authorized": true,
    "source": "Explicit owner2026-11-29 target cap20/operator runtime configuration; D0 accompanying bounded prompt default16384 needed by observed20target11596cp prompt. All independent acceptance/protection/call allowance/failure semantics unchanged. 045-b formally corrects the four-path allowlist and preserves the already qualified Ha 2.6 bytes without a new architecture revision.",
    "accepted_ref": "c91ec8215b68f94c883d17c0381f00b7acd1209a",
    "old_sha256": "eb09646c45055cf442c30b061967dbaa9e3e22989ad09b9d867bc5947daa4610",
    "scope": "Advance architecture2.5to2.6: only current targets_per_call default4to20, derived selection defaultmaximum128to640, reviewer prompt default8192to16384, affected current tables/sections9/10/14/defaultparagraph and append18.8 revision record. Preserve all prior revision records and unrelated clauses. Update compact/map/manifest together against acceptedbase."
  }
}
```
