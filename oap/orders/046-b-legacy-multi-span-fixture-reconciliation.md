# Work order 046-b — Reconcile existing multi-span CI fixtures

Status: FINAL

## Identity

046-b, objective046, AMEND_EXISTING_PR52, branch oap/046-post-llm-verification-option; ulfe-lmi/slaif-llm-response-language-repair/defaultmain. Trusted accepted M=1c5bdc50feab106b16b92c9cb12f17353b32222b. Published a head H=329bbe20859f6a35f935b71c91b47a27d67ee5a3, parent I=5ff4435f3a129298d1fc8f400c0155ce03da5d9f. Same PR, two existing foreground agents only.

## Provenance

H: owner2026-11-30 requires T1/defaulttrue verification, false corpus-only bypass both stages, mandatory structural checks, preserve work/OAP, no new suites/full localrun/CIbehavior/gates/permission pauses; continue through existing-check developmentmerge, no deployment. E: existing I applicationCI run46335582180/job141575055377 fullpytest93failureoutcomes/2230passes/58skips/712subtestpasses. Its pre-report counter mismatch is already fixed by a SELF. Root reproduced currentH tests.test_runtime_corpus.RuntimeEvidenceHttpTests.test_http_healthy_controls FAILED0.632s. A: reviewed046-a/architecture2.7; implementation semantics remain correct and frozen.

## Current verified state

PR52OPEN atH; a report REMOTEverified, sole parent/path,113reporthistoryvalid.34focusedPASSatI. Hresearch/history/bootstrapPASS; application run46336501630/job141577946358 is FAILED. Concrete currentH reproduction independently confirms this correction, not merely pendingCI. Trackedclean; preserve5152untracked nameshash73fe9ef2757fee5c06ff9cf6ec4fdfebec04a733de7688bb4ce0158521e10b8f, ignoredkey0600untracked, all worktrees/branches/issued records. No reset/stash/clean/amend/force.

## Governance

Metadata identities are trustedM. These standalone paths authorize only the cumulative already-reviewed046-a source delta againstM; they MUST remain byte-exact atH this round:

- ARCHITECTURE.md
- ARCHITECTURE-for-agents.md
- oap/governance/DISTILLATION-MAP.md
- oap/governance/MANIFEST.json

Frozen SHA256: ARCHITECTURE.md=3e88843fa36a76f04cac8e82795b100a2eeb9ce9cc78dfdb1c881ad1022fd79c; compact=03233fb2561334b0a716c6b6118efd975576244ff267fa6c2f29f0c11e5511e9; map=a472455620d4174af237dd3726e3114d7cdce054ec029645af6961bac1aee069; manifest=32a83d1cfc6a2bc8630a72055979fa53ad4be1138fdb3b1d4bf68a375bbc1fcb. PLAN/CRITICAL/seeds/layout/locks/laws/security/testing and old orders/reports frozen; all caps unchanged. Fingerprint-only updates only if existing inventory requires changed round metadata, membership/classes unchanged. Root's existing quiescent accepted-M publication view is permitted with strict backups/finally restoration before model handoff; never promote candidate hashes or commit old-view bytes. LR001-014 unchanged. Decision NONE.

## Goal and dependencies

Depend on046-a without replay. Existing fixtures requiring multiple targets must explicitly request their intended batch size; production T1/defaulttrue/false-corpus-only-both-stages and every structural/Pandoc/exactspan guard remain unchanged. One PR52 through existing CI and authorized developmentmerge; nodeploy.

## Scope

Existing test_responses_contract.py shared protocol _Harness, test_runtime_corpus.py _EvidenceHarness, test_scaled_review_integration.py default-low checkpoint; test_upstream_setup.py useful controls only if its policy boundary needs a change. Related existing callers (e.g. repair_details) only if an actual failure requires explicit fixturepolicy. No runtime files/new tests. Existing workflow order/base/hash bindings ->046-b only (no behavior/job/timeout/check changes). research/RESEARCH-STATE.md only oap_reports_reviewed112->113 paired with one b report (114physical,007-o exclusion; registry42/incidents2 unchanged). Ownb order/active/report; genuine existing-inventory fingerprint metadata only.

## Non-goals

No product/default/detector/acceptance/parser/protection/span/metadata/logprobs/lifecycle/budget/reasoning/CLI/dependency/data/backend/network/auth/GPU change. No new testsuite/testcase/full localrun/localbaseline/livecalls/gate/research/dataset/deployment. No weakened assertions, skipped tests, xfail, broad catches or bypassed validation. No new PR/agent/Codexprocess or rewritten issued record.

## Files and boundaries

Normal compact read set and exactb order; inspect only named failures and relevant shared fixture constructors. Primary implements/publishes; secondary READ-ONLY reviews and runs existing focused checks in parallel. Extra scripted t1 against actual T1 correctly rejects the batch before intended late corpus/usage paths; fix fixture configuration, never runtime schema enforcement.

## Requirements

1. Explicitly pin intended multi-span fixtures to T2 (or existing T4 scenario), SAME effective policy object to real ResponsesReviewer and RepairEngine; explicit caller policy wins. A documented shared protocol fixture may default to its intended legacy multi-span policy when its fakepayload contract requires it. Never monkeypatch product DEFAULT_POLICY. Preserve actual runtime-default proof in OneTargetDefaultTests and tests intentionally asserting defaults. Default-low wire checkpoint must keep actual T1 and low-effort assertions; update only the expected selected first span, not force a larger policy into a default test.
2. Preserve every positive/negative assertion, fault injection, exact slices, usage/status, schema/ID, metadata/logprobs and late-abort proof. Late-corpus tests must reach their intended evidence boundary; logprobs accepted-edit matrices must actually accept the intended edit again. No changing expected output to conceal rejection; no production code edits.
3. Run ONLY existing focused failing cases/classes needed: RuntimeEvidenceHttpTests, LogprobsRemovalTests JSON/SSE matrices, default-low checkpoint and two upstream useful controls, plus existing OneTargetDefaultTests/already-written post_llm_verification checks. Qualified Python3.12.15/Pandoc3.7.0.2; actual proxy/engine/SQLite/reviewer, synthetic outside peers, finite cleanup. Full unfiltered failures private. No full localdiscover/fullpytest/baseline, new suites or livecalls. A different failure gets exact-case diagnosis, not unrelated expansion.
4. Freeze four canonical sources above; update only round bindings/counter and necessary fingerprints. Existing configuredRuff src scripts tests, strictmypy src tests/contract, uvlock, order-bound candidate-review and both existingwhitespacebases only; no additional lintscope/gate/style/law cleanup. Existing finalCI remains four checks and full13baselinecommands+cleanup, not duplicated locally.
5. Normal samePR publication: committed literal I_b/focused evidence/push, private reportpreflight while canonicalabsent, exactcopy/soleSELF(parentI_b)/push/REMOTEverify/one responseOKthenidle. No postSELF mutation. Do not wait for prospective report-count checks before report exists; futureCI NOTRUN/PENDING honestly. Strategy checks actualfinalhead, mergesdevelopment onlyafter existing checks pass, localFF/backedupprivateacceptedrefresh; nodeploy.
6. Brief factual report, correcting a evidence overclaims without rewriting a:443failed epoch preceded T1steering (callback adapters); unconfigured17Ruff findings were not all classifiedpreexisting; cancelled log is not earlier full-pass proof; no full localrun qualifies currenthead; ignored originalkey remaineduntracked/unchanged but unnecessary samehost0600scratchcopy was created/removed (no values used/printed/committed). False intentionally relaxes corpusapproval only. No rawcustomertext/prompts/proposals/credentialvalues.

## Acceptance criteria

A1 Existing intended multi-span edit/latecorpus/usage/logprobs paths pass under explicit fixturepolicy with all assertions retained. A2 actual T1/defaulttrue/false-both-stage proofs still pass and runtime sources unchanged. A3 frozen governance/history/untracked/key/worktrees preserved, necessary roundmetadata only. A4 valid samePR SELF/REMOTE and four existing finalheadchecks/full13baseline+cleanup pass before authorizeddevelopmentmerge, no deploy/newlocalfullsuite/gate.

## Verification

R3 focused selectors only, actual entry boundaries/owned external fakes. Existing configured lint/mypy/lock/candidate and whitespacebases2832fa1e51bdf3641aabbd81feab8ddb64a876da and82ea1e6f4173934fa47bb34ee6a6f78338d3603a. Exact requiredCI names inmetadata. Distinguish PASSED/FAILED/SKIPPED/NOTRUN/PENDING with literal testedSHA; no future or fakeancestor claims.

## Local setup and constraints

Only original two foreground agents, unchanged ownerargv/profile/home/model, OAP_ROLE=coding explicit. Primary sole committer/PR/report/FIFO, secondary readonlyreview. One control consumed outside model, no extra wait. No new/backgroundagents/Codexexec. Private artifacts0700/0600, no symlinks. No key/auth/session reads/copies or scratchrepo clone/simulation. Existing dependencies only; protected services untouched.

## Documentation

No operator/architecture changes: existing behavior documentation is correct. Only concise fixture-policy comments and factual b report; canonical source bytes frozen.

## Git and report publication

SamePR52/branch; root immutableb thenactive(two writes), activation-onlycommit and normal foregrounddispatch/FIFO under trustedM publicationview ifneeded. Backup/restore candidate exactly before modelhandoff; never stage/commit oldcanonicalview. Preserve a order/report bytes. Primary normalSELF/REMOTE; secondaryreadonlyparallelreview. Root finalheadreview/requiredCI/expectedSHAdevelopmentmerge/localFF/privateacceptedrefresh, nodeploy.

## Decision classification

D0 compatibility with explicitowner-selected default; no product agreement change/newCRIT. Strongest counterargument: blanket fixture policies could hide actualdefault behavior. Mitigate with explicit documented legacy fixture contract, caller overrides, actualdefault1 wire proof untouched, all fault/assertions retained, independent review/existingCI. No new permission/gate.

## Deferred human adjudication

- Decision: NONE

## Metadata

```oap-metadata
{
  "id": "046-b",
  "title": "Reconcile existing multi-span integration fixtures with the owner-selected one-span default",
  "objective": "046",
  "status": "FINAL",
  "phase": "OBSERVED_CI_FIXTURE_RECONCILIATION",
  "repository": "ulfe-lmi/slaif-llm-response-language-repair",
  "default_branch": "main",
  "base_sha": "1c5bdc50feab106b16b92c9cb12f17353b32222b",
  "branch": "oap/046-post-llm-verification-option",
  "pr_mode": "AMEND_EXISTING_PR",
  "pr": 52,
  "dependencies": [
    "045"
  ],
  "local_work": "Same branch and PR52 at remotely verified sole report H329bbe2, parentI5ff4435; tracked clean,5152untracked nameshash73fe9ef2unchanged, ignoredkey0600untracked. Preserve all issuedorders/reports/worktrees/branches/private artifacts. No stash/reset/clean/amend/force.",
  "prior_review": "046-a report REMOTEverified at329bbe20859f6a35f935b71c91b47a27d67ee5a3, parent5ff4435, sole reportpath,113historyvalid.34focusedPASSatI; currentHresearch/history/bootstrapPASS, application run46336501630/job141577946358 FAILED. I applicationCI46335582180 failedfullpytest93outcomes2230pass58skip712subtests;1prospectivereportcountfailurefixedbySELF. Root reproduced currentH RuntimeEvidenceHttpTests.test_http_healthy_controls FAILEDin0.632s. This is an observed correction, not a suffix merely for pendingCI.",
  "provenance": [
    {
      "kind": "H",
      "reference": "Owner2026-11-30: targets_per_call default1; noCIbehaviorchanges/extensivelocaltests; useboth existingforegroundagents, preservework/OAPrecords, completeonlynecessaryreconciliation, publishonePR and continueauthorizeddevelopmentmergeonceexistingcheckspass. No deployment."
    },
    {
      "kind": "E",
      "reference": "Existing Applicationbaseline CIatimplementationI5ff4435 run46335582180/job141575055377:fullpytestFAILED93outcomes2230passed58skipped712subtestspassed,cleanupPASSED. Bounded diagnostic names LogprobsRemovalTests, RuntimeEvidenceHttpTests, ScaledReviewFirstCheckpointTests low-effortdefault, upstreamsetupusefultwo-target JSON/SSE. SourcefunctionalcodeidenticalatpublishedH; rootHsingle-test reproductionFAILED0.632s with unchangedoriginal instead of expectedtwoedits. No livecalls."
    },
    {
      "kind": "A",
      "reference": "Owner-approved046-a implementation atI5ff4435/H329bbe2: T1default and defaulttrue corpusverification option, false corpus-onlybypass bothstages, allstructural/Pandoc/exactspan/lifecycle/logprobs mandatory. Currentarchitecture2.7 is preserved byte-exact thisround."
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
    "source": "Carryforward only the explicit owner-authorized046-a architecture2.7 change from acceptedM; owner latest authorizes necessary samePR corrections. This round introduces NO architecture or policy change.",
    "accepted_ref": "1c5bdc50feab106b16b92c9cb12f17353b32222b",
    "old_sha256": "0d2fcb5f2ed4e4ea13b0af1062301820bac10c66d58cfd1715c882c6888629ad",
    "scope": "Cumulative candidate authorization relative to trusted acceptedM for the already-reviewed046-a architecture2.7/currentcompact/map/manifest. Preserve all four current H329bbe2 bytes exactly as frozen in Governance; no new source revision, clause change, hash self-authorization or law edits. Only observed test-fixture compatibility and normal round publication metadata may change."
  }
}
```
