# Work order 046-d — Finish the remaining passthrough fixture migration

Status: FINAL

## Identity

046-d, objective046, AMEND_EXISTING_PR52, existing branch oap/046-post-llm-verification-option; ulfe-lmi/slaif-llm-response-language-repair, default main. Accepted M=1c5bdc50feab106b16b92c9cb12f17353b32222b. Current remote H=e1c91b554da4a398390cfc11d8e004f0f704cda5, sole report-only child of I=5a7f90e905fb44b46fb262fdeae18e92d8625686. Only the two original foreground panes; primary implements/publishes, secondary independently reviews/checks read-only.

## Provenance

H: owner requires finish current T1/defaulttrue/false-corpus-only-both-stages change, mandatory structural checks, both existing agents, one PR, preserve all work/issued records, no new suites/full local run/CI behavior/gates/repeated permissions, authorized development merge after existing checks, no deployment. E: primary current-H PassthroughTests.test_plain_final_answer_with_tools_is_actually_repaired FAILED0.635s with RC1, complete private log readonly-passthrough-probe-e1c91b5.log. Secondary d-prep-passthrough-trace.md confirms the class-wide t0+t1 payload and missing policy on both constructors. A: existing046-a architecture2.7 and046-b/c explicit fixture policy contract. An observed executable failure, not merely pending CI, requires this same-PR correction.

## Current verified state

PR52 OPEN at H;046-c report REMOTE verified,115 reports/history valid. H research, bootstrap and report-history checks pass; application run46349260695/job141618739066 FAILED:11 outcomes,2289 passed,58 skipped,735 subtests passed,1704.97s; cleanup PASSED. The bounded tail captures passthrough inherited positives and does not enumerate all11 names. Preserve tracked-clean H,5152 untracked names/hash73fe9ef2757fee5c06ff9cf6ec4fdfebec04a733de7688bb4ce0158521e10b8f, ignored key0600/untracked, all branches/worktrees/private histories and every issued a/b/c order/report byte. No reset/stash/clean/amend/force.

## Governance

Metadata identities are trusted M. Authorize only the already-reviewed cumulative046-a canonical delta relative M; all four current-H files below MUST remain byte-exact in this round:

- ARCHITECTURE.md
- ARCHITECTURE-for-agents.md
- oap/governance/DISTILLATION-MAP.md
- oap/governance/MANIFEST.json

Frozen SHA256 respectively:3e88843fa36a76f04cac8e82795b100a2eeb9ce9cc78dfdb1c881ad1022fd79c;03233fb2561334b0a716c6b6118efd975576244ff267fa6c2f29f0c11e5511e9;a472455620d4174af237dd3726e3114d7cdce054ec029645af6961bac1aee069;32a83d1cfc6a2bc8630a72055979fa53ad4be1138fdb3b1d4bf68a375bbc1fcb. PLAN/CRITICAL/laws/security/testing/seeds/layout/locks/old records remain frozen. LR001-014 unchanged; no new CRIT or policy dilemma. Existing GFI180 membership/classes unchanged; fingerprint-only changes solely if an existing tracked record requires this round's normal metadata.

## Goal and dependencies

Finish046-a/b/c compatibility, not a new product objective. Reconcile the existing transparent passthrough fixture's intended two-target scripted response while keeping actual product DEFAULT1 and all runtime behavior unchanged. Same PR52 through existing final-head CI and authorized development merge, no deployment.

## Scope

Only concept-verification/tests/test_passthrough.py PassthroughTests.setUp: add the existing named TWO_TARGET_FIXTURE_POLICY import and pass that SAME object to both real ResponsesReviewer and RepairEngine constructors. The class-wide scripted _EDIT_T0_KEEP_T1 contract needs two selected IDs; do not alter the payload, expected output or any assertions. No new parameters or helper class is needed. Other existing fixture plumbing only if current CI or a targeted reconciliation probe exposes a concrete additional default-migration failure, with exact-case proof before a minimal same-default compatibility fix; no speculative blanket changes.

Normal round metadata only: existing two workflow candidate-review path/hash/id bindings to046-d/trustedM (no behavior/jobs/checks/budgets); research/RESEARCH-STATE.md only oap_reports_reviewed114->115 paired with one d report (116 physical,007-o exclusion,registry42/incidents2 unchanged); own d order/active/report; genuine existing-inventory fingerprints if necessary. No operator-doc changes are needed.

## Non-goals

No runtime/default/parser/Pandoc/protection/source-span/corpus/acceptance/metadata/logprobs/usage/cancellation/budget/reasoning/CLI/dependency/data/backend/service/auth/network/GPU change. No new test cases/suites, full local pytest/discovery/baseline, new gates/CI behavior/research/dataset/live model calls/deployment. No weakened/deleted assertions, changed faults/skips/xfails or validation bypass. No new PR/agent/process or rewritten issued records.

## Files and boundaries

Exact active order plus normal compact coding contracts; inspect only the proven test_passthrough constructor pair and named focused cases. Primary's pre-fix failure and secondary trace already establish the cause; do not repeat pre-fix discovery. Preserve all previous c fixes, source hashes and passing evidence. Root monitors already-running old CI diagnostics for any genuinely additional failure; report observed names and truncated evidence honestly.

## Requirements

1. Implement only the three-line import/two-constructor explicit fixture policy fix, plus a concise fixture comment if useful. SAME policy object reaches both actual constructors. Product DEFAULT1 and the real OneTargetDefaultTests remain unchanged. Preserve every expected byte, metadata/usage field, fault, route, status and assertion; no post-construction engine policy assignment or default monkeypatch.
2. Primary implements while secondary reviews the actual diff and runs existing focused checks: PassthroughTests.test_plain_final_answer_with_tools_is_actually_repaired, .test_streaming_final_answer_is_repaired_consistently, .test_explicit_trace_setting_still_records_the_repaired_text, .test_clean_answer_is_unchanged_without_review, .test_structured_and_stored_requests_bypass_repair, .test_tool_response_is_byte_identical; also the three repaired-output positives inherited by R6LogprobsEdgeCaseTests and R1BarrierRegressionTests; plus existing OneTargetDefaultTests as the real default guard. Complete private output/actual exit and source-hash binding; no full local suite/new tests. Do not rerun unchanged already-qualified c checks. A further real failure gets smallest-case diagnosis, not guessed assertions.
3. Freeze all runtime and canonical/history sources; apply only normal round metadata above. Existing configured Ruff src scripts tests, strict mypy src tests/contract, uv lock, order-bound candidate-review and both whitespace bases only. No new lint scope/gate. Full13-command baseline+cleanup remains in the four existing CI checks, not duplicated locally.
4. Commit/push the complete minimal correction on existing PR52 before final report composition. Independently clear actual diff and bind focused evidence to literal I_d or transparently the exact source bytes subsequently committed. Brief factual private report/preflight while canonical absent, exact copy/sole-path SELF with literal implementation parent, push/normal REMOTE verify/one response OK then idle. No post-SELF mutation. Record future CI NOT RUN/PENDING; do not claim a worktree run executed literally at a future commit or relabel failed probes passed. Do not wait for prospective pre-SELF report-count checks to pass.
5. Root reviews actual final head, all existing CI names and actual13 commands+cleanup; only after success, expected-SHA development merge, remote/default verification, safe local FF/backed-up private accepted refresh. No deployment/new permission request or milestone claim. Preserve every published a/b/c/d record; do not manufacture a passing history.

## Acceptance criteria

A1 six named positive/negative passthrough cases and actual-default guard pass with unchanged assertions; A2 actual T1/defaulttrue/false-corpus-only-both-stages and all structural guards remain byte-frozen; A3 sources/history/untracked/key/worktrees and same-PR normal publication valid; A4 exact final-head existing checks/full13+cleanup pass before authorized development merge. A4 is pending until actually observed.

## Verification

Existing qualified .venv Python3.12.15 and explicit Pandoc3.7.0.2; real proxy/engine/SQLite/reviewer with synthetic owned external peers. Focused cases only; complete private logs/actual exit, distinguish PASSED/FAILED/NOT RUN/PENDING. Existing whitespace bases2832fa1e51bdf3641aabbd81feab8ddb64a876da and82ea1e6f4173934fa47bb34ee6a6f78338d3603a. No additional local full run or live model call.

## Local setup and constraints

Only the existing two foreground agents with owner argv/profile/model/home/auth unchanged, explicit OAP_ROLE=coding. Primary sole committer/PR/report/FIFO publisher; secondary read-only. One control consumed outside model; no extra wait or new agents/Codex processes. Private dirs0700/files0600, umask077, reject symlinks/wrong owner. No credential reads/copies or scratch clones. No protected service changes; existing dependencies only.

## Documentation

Only necessary fixture comment and concise factual d report. Existing operator docs/runtime architecture are correct. Do not rewrite old reports or repeat their wording/count/SHA overclaims. Future publication and CI are not past evidence.

## Git and report publication

SamePR52/branch; normal immutable order then active(two writes), activation-only commit and normal foreground dispatch/FIFO. Trusted-M accepted-view publication recovery only with strict backups/finally exact restoration of four current candidate files before model handoff; no old-view bytes staged or candidate authority promoted. Primary normal SELF/REMOTE/one OK; secondary review/checks in parallel. Existing publication/recovery authorization persists.

## Decision classification

D0 existing test fixture compatibility with an explicit owner-selected default; no product agreement or new CRIT. Strongest counterargument: a larger fixture policy can conceal a default regression. Mitigate with the actual-default guard and unchanged product sources, unchanged assertions, independent review and mandatory existing final-head CI. Ordinary test failures are work, not new gates.

## Deferred human adjudication

- Decision: NONE

## Metadata

```oap-metadata
{
  "id": "046-d",
  "title": "Reconcile the remaining transparent passthrough two-target fixture on PR52",
  "objective": "046",
  "status": "FINAL",
  "phase": "OBSERVED_PASSTHROUGH_FIXTURE_RECONCILIATION",
  "repository": "ulfe-lmi/slaif-llm-response-language-repair",
  "default_branch": "main",
  "base_sha": "1c5bdc50feab106b16b92c9cb12f17353b32222b",
  "branch": "oap/046-post-llm-verification-option",
  "pr_mode": "AMEND_EXISTING_PR",
  "pr": 52,
  "dependencies": [
    "045"
  ],
  "local_work": "SamePR52/branchatREMOTEverifiedHe1c91b5,parentI5a7f90e,115historyvalid;trackedclean,5152untrackednameshash73fe9ef2757fee5c06ff9cf6ec4fdfebec04a733de7688bb4ce0158521e10b8f,key0600untracked,allworktrees/branches/issueda-b-crecordsprivatehistoriespreserved. No reset/stash/clean/amend/force.",
  "prior_review": "046-cREMOTEverifiedatHe1c91b554da4a398390cfc11d8e004f0f704cda5,soleSELFparent5a7f90e,115historyvalid. Other3requiredHcheckspass; application46349260695/job141618739066 actuallyFAILED11outcomes2289passed58skipped735subtestspassed1704.97s,cleanupPASSED;boundedtaildoesnotenumerateall11names. PrimarycurrentH exact tests.test_passthrough.PassthroughTests.test_plain_final_answer_with_tools_is_actually_repaired FAILED0.635s RC1; no sourceedits. This observedfailure, not merelypendingCI, requires correction.",
  "provenance": [
    {
      "kind": "H",
      "reference": "Owner2026-11-30 finishcurrentchange, bothoriginalforegroundagents parallel implementation/review, T1/defaulttrue falsecorpus-onlybothstages/mandatorystructuralchecks,onePR,preserveissuedrecords,nonewsuites/full-local/CIbehavior/gates/repeatedpermissions;authorizeddevelopmentmergeonceexistingchecksPASS,nodeploy. Latestownerquestionsrepeatedfailures;finishactualdefaultmigration."
    },
    {
      "kind": "E",
      "reference": "PrimaryatliteralcurrentHe1c91b5 reproduced tests.test_passthrough.PassthroughTests.test_plain_final_answer_with_tools_is_actually_repaired FAILED0.635s RC1, completeprivate readonly-passthrough-probe-e1c91b5.log. PassthroughTests.setUp script_EDIT_T0_KEEP_T1 has t0+t1, real reviewer andengine omitpolicy; defaultT1 correctlyrejectsextraID sooriginalreturned. Secondarysinglefiletrace d-prep-passthrough-trace.md confirmsminimal3linepolicyfix andsixexistingfocusedcases. CurrentH applicationCI nowFAILED11outcomes2289passed58skipped735subtestspassed1704.97s,cleanupPASSED. TailcapturesPassthroughinheritedpositives butnotall11names; remainingdefaultconstructors gettargetedreadonlyprobe, notfullsuite."
    },
    {
      "kind": "A",
      "reference": "Reviewed046-a runtime/ARCH2.7 and046-b/c explicitintendedfixturepolicy pattern. Allruntime/fourcanonicals frozen. No product/default/schema/guardchange;actualDEFAULT1proofseparate."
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
  "governance_ref": "1c5bdc50feab106b16b92c9cb12f17353b32222b",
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
  "architecture_revision": {
    "authorized": true,
    "source": "Carry forward only the existing owner-authorized046-a architecture2.7 cumulative delta from trustedM;046-d adds no architecture or policy change.",
    "accepted_ref": "1c5bdc50feab106b16b92c9cb12f17353b32222b",
    "old_sha256": "0d2fcb5f2ed4e4ea13b0af1062301820bac10c66d58cfd1715c882c6888629ad",
    "scope": "Cumulative authorization relativeM for already-reviewed046-a fourcanonical deltas; allfour remain byte-identical atHe1c91b5 thisround. Only actualfailedexistingfixture policy plumbing and normalroundmetadata maychange. No candidatepromotion/lawrewrite/newrevision."
  }
}
```
