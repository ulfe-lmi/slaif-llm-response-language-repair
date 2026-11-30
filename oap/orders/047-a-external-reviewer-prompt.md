# Work order 047-a — External reviewer instruction file

Status: FINAL

## Identity

047-a, objective047, CREATE_NEW_PR; ulfe-lmi/slaif-llm-response-language-repair, default main, accepted N=2a66ccdda776e7c4006826f7f23ad8e741620602. One branch oap/047-external-reviewer-prompt, one new PR (no fabricated number). Strategy creates activation on that branch; primary implements/publishes, secondary reviews/checks read-only in parallel. Only existing foreground panes83/23; no new coding process.

## Provenance

H: owner requests reviewer prompt in outside configurable file, no five-hour OAP expansion; current wording must be default in file shipped with repo, no baked-in active prompt. E: accepted and deployed BATCH_INSTRUCTION is the same hardcoded1055-character instruction (SHA256c0936dfd0c8cb8cecb567e080cc8beb6145d342351c9384b1efb8564d2f94211); no prompt-file configuration exists. A: accepted architecture2.7section10/A-CONFIG-01, isolated reviewer and mandatory protocol/span safeguards.

## Current verified state

Remote default main and local main equal N; tracked clean, no open PR,047 unused. PR52/046 merged; allfour finalCI/13baselinecommands+cleanup passed. Active046-f is completed and REMOTE verified (118reporthistoryrecords). Preserve5152untrackednames/hash73fe9ef2757fee5c06ff9cf6ec4fdfebec04a733de7688bb4ce0158521e10b8f, ignored/untracked key0600,13worktrees,allbranches/privatehistories/issuedrecords. No reset/stash/clean/amend/force. Deployed trace configuration is separate owner-authorized diagnosis; this order does not deploy or touch it. Inert historical seed coverage is not marked accepted by assigning this owner-requested next objective.

## Governance

Trusted metadata identities are accepted N. Only these canonical/projection paths may change for the instruction-file contract:

- ARCHITECTURE.md
- ARCHITECTURE-for-agents.md
- oap/governance/DISTILLATION-MAP.md
- oap/governance/MANIFEST.json

Authorize bounded architecture2.7->2.8 in section10/current header and new concise18.10; preserve historical18.1-18.9bytes. Update A-CONFIG-01 and its matching map/manifest only, preserving every existing obligation. Compact cap20000B/current19996B: condense affected A-CONFIG wording to fit, never unrelated safety clauses. Necessary CONTEXT-BUDGET exact measurements and GENERATED-FILES fingerprint updates only; preserve inventory membership/classes. PLAN/CRITICAL/laws/SECURITY/TESTING/layout/helpers/protocol/seeds/issuedrecords frozen. LR001-014 unchanged. No new CRIT.

## Goal and dependencies

One small feature: active reviewer instruction comes exclusively from a shipped default UTF-8 file or an operator-selected external file; current instruction remains the default. Operator edits the file and restarts. No prompt-content change, quality experiment or research programme. Existing safety checks remain outside the editable prompt.

## Scope

Active prompt/config path only: concept-verification/review_policy.py, batch_review.py, repair-proxy.toml, one adjacent shipped reviewer-prompt.txt, and qwen_client.py/proxy.py wiring only if necessary. Prefer existing immutable policy propagation; preserve existing positional constructors and defaults. Relevant existing tests only, plus a few focused integration/startup cases in existing modules. Necessary INSTALL/config reference and brief README/conceptREADME wording only.

Normal round metadata: own order/active/report; existing two workflow candidate-review path/hash/id bindings to047-a/trustedN only; research/RESEARCH-STATE.md oap_reports_reviewed117->118 paired with own report (119physical,007-o exclusion,registry42/incidents2 unchanged); necessary canonical/projection identities/measurements/fingerprints above. No jobs/checks/budgets/CI behavior changes.

## Non-goals

No changed reviewer wording/defaults, response schema/IDs/context layout, main-generation instructions, detector/selection/batch defaults, post_llm_verification behavior, parser/Pandoc/source-span/patch/corpus/protection/metadata/logprobs/usage/cancellation/admission/timeout/network/auth/GPU changes. No live model testing, new suite/full local suite/baseline, new gates, roadmap expansion or unrelated cleanup. Frozen historical research prompt helpers stay unchanged; no active hardcoded instruction or fallback remains. No deployment or new agents/processes.

## Files and boundaries

Normal compact read set and exact order; bounded full-source excerpt ARCHITECTURE section10 policy paragraphs only. Primary implements/config/docs/PR/report; secondary independently reviews current config tests/constructor callers and actual diff, then focusedchecks. Do not load fullresearch/OAP histories. Existing modules: test_review_policy (including entrypoint/wire), test_review_batch.BuildPromptTests, test_review_batch.TransportTests, and relevant constructor preservation tests. Actual source/entrypoint integration matters; fake external reviewer HTTP peer is permitted, fake inside loader/prompt boundary is not evidence.

## Requirements

1. Move the current active BATCH_INSTRUCTION wording into shipped reviewer-prompt.txt; no literal natural-language instruction/default/fallback in active Python code. Default instruction bytes/format stay equivalent to the accepted1055-character text, with a documented terminal-newline convention if necessary. Loading the file is mandatory; missing default file is an error, not a baked-in fallback. Keep batch-v1 target JSON framing/strict parser mandatory in code even if an operator writes a poor instruction.
2. Add typed [review] prompt_file path selection. Omitted key deterministically uses the shipped adjacent prompt file, including older externalTOMLs that omit it. Explicit absolute path is honored; explicit relative path resolves against the selected TOML directory, never arbitrary process cwd. Invalid explicit selection never falls back. Load UTF-8 text once into an immutable per-instance snapshot before bind/reviewer/corpus work; changing file afterwards affects only a restart/newinstance. No hot reload, historical search, templating, code execution, extra switches or silent substitution. Preserve default-policy/direct constructor compatibility. Fixed content-free refusal for missing/unreadable/nonregular/invalidUTF8/empty-whitespace/oversized instruction; bound reads using existing configured prompt limit, no unbounded file read. Preserve credentials and path/content privacy.
3. The SAME effective instruction snapshot reaches the actual build_prompt and real ResponsesReviewer wire request; append existing bounded target JSON exactly as before. Keep all configured combined prompt/request/response/output limits, effort and fresh isolated one-pass semantics unchanged. File content cannot bypass strict response schema, original spans/protection or CPU checks. No other default changes, avoiding legacy fixture migration.
4. Primary adds only meaningful focused tests in existing modules: shipped-file default with no active literal fallback; external path's actual request body includes selected instruction; relative resolution/omitted-key compatibility; immutable snapshot; fixed startup refusal (missing/defaultmissing, wrongtype, invalidUTF8, blank and oversized/nonregular) before listener/reviewer/model. Secondary reviews diff and runs existing test_review_policy module + test_review_batch.BuildPromptTests + TransportTests (small focused set), plus new focused cases. Do not add a suite or repeat a full localrun. Preserve existing assertions/faults; reconcile only actually affected field-count/constructor expectations, never blanket fixture changes.
5. Document the exact key, shipped file, external-file example, relative rule, restart requirement and required JSON contract. Explain prompt wording is operator-editable while machine protection/schema remain mandatory. Update only bounded architecture/projection metadata described above. Use existing configured Ruff src/scripts/tests, strict mypy src/tests/contract, uv lock, candidate-review exactorder/hash/N, and both existing whitespace bases; no extra lint/gates.
6. Commit/push one coherent implementation on the one newPR before finalreport; secondary CLEAR/sourcebinding before SELF. Accurate compact report with literal implementationSHA, report-only SELF, normal REMOTE verification/one responseOK then idle; do not spend time on repeated report prose or wait for prospective pre-SELF counters. Future CI PENDING, not claimed passed. Root handles existing final-head CI/development review and authorized merge; no deployment or permissions already granted requested.

## Acceptance criteria

A1 default prompt is a shipped file and external selection reaches actual request unchanged in intent, no active baked-in fallback. A2 startup snapshot/path-resolution/negative refusal proven with bounded focused checks; old configs/defaults and machine safeguards preserved. A3 operator docs/source identities/oldrecords/localpreservation and onePR SELF/REMOTE publication valid. A4 existing allfour finalheadCI and actual13baselinecommands+cleanup PASSED before delegated development merge. Do not duplicate that fullrun locally or create new gates.

## Verification

Qualified existing Python3.12.15/Pandoc3.7.0.2; focused existing modules and addedcases only, actual exits/private complete logs/sourcebinding; fake outside real boundary only. No liveQwen. Existing whitespace bases2832fa1e51bdf3641aabbd81feab8ddb64a876da and82ea1e6f4173934fa47bb34ee6a6f78338d3603a. Existing CI behavior untouched; first substantive execution update should contain actual implementation/PR and focusedresults or exact reproducible blocker.

## Local setup and constraints

Only original foreground agents, verified owner argv codex --yolo --profile early-beta and unchanged homes/model/auth. Explicit OAP_ROLE=coding; control consumed once outside model. Primary sole committer/PR/report/FIFO; secondary read-only. Native private0700/0600,umask077,rejectsymlinks/wrongowners; no credential reads/copies/scratchclones. Preserve backend tracing/private evidence; no services/network/backend changes.

## Documentation

INSTALL external-file instructions and short linked README/config reference; shipped prompt itself is editable documentation. No unrelated documentation redesign. Concise factual report, no future push/CI claims or relabeling failed probes. No added research/milestone paperwork.

## Git and report publication

CREATE_NEW_PR on oap/047-external-reviewer-prompt, parent acceptedN. Strategy activation contains only own order/active. Normal publication order then active(two writes), foregrounddispatch/onecontrol, then implementation/onePR/literalI/report-onlySELF/push/normalREMOTE/oneOK/idle. No immutablehistory rewrites. Developmentmerge only after root expected-head review/all existingchecks; no deployment.

## Decision classification

D0 owner-requested reversible configuration evolution. Strongest counterargument: editable prompts can weaken reviewer behavior or request incompatible output. Mitigate identical shipped default, explicit operator file/startup snapshot, immutable mandatory schema/protection/span checks, unchanged limits and tests. Owner explicitly selects configurability; no unresolved D1 question or CRIT.

## Deferred human adjudication

- Decision: NONE

## Metadata

```oap-metadata
{
  "id": "047-a",
  "title": "Load the reviewer instruction from a shipped or operator-selected external text file",
  "objective": "047",
  "status": "FINAL",
  "phase": "EXTERNAL_REVIEWER_PROMPT_FILE",
  "repository": "ulfe-lmi/slaif-llm-response-language-repair",
  "default_branch": "main",
  "base_sha": "2a66ccdda776e7c4006826f7f23ad8e741620602",
  "branch": "oap/047-external-reviewer-prompt",
  "pr_mode": "CREATE_NEW_PR",
  "pr": null,
  "dependencies": [
    "046"
  ],
  "local_work": "Remote/localmain at acceptedN2a66ccdda776e7c4006826f7f23ad8e741620602, trackedclean; noopenPR,047unused. Preserve5152untrackednameshash73fe9ef2757fee5c06ff9cf6ec4fdfebec04a733de7688bb4ce0158521e10b8f,key0600ignoreduntracked,13worktrees/allbranches/issuedrecords/privatehistories. Noreset/stash/clean/amend/force.",
  "prior_review": "PR52/objective046merged at acceptedN2a66ccdda776e7c4006826f7f23ad8e741620602;allfourfinalchecks,13baselinecommandsandcleanupPASSED. Localmain/privateacceptedrefs synchronized. Nativeforegroundpanes83and23 verified; no activeunfinishedcodinground. Currentdeployedtracingdiagnosisoutsideproductsource; no deploymentinthisorder.",
  "provenance": [
    {
      "kind": "H",
      "reference": "Owner2026-11-30: make reviewer prompt configurable in outside file without five-hour OAP run; nothing baked in, current wording is default in file shipped with repo. One bounded implementation, focusedchecks, no process expansion."
    },
    {
      "kind": "E",
      "reference": "Inspected actual deployedbatch_review.BATCH_INSTRUCTION:1055codepoints,SHA256c0936dfd0c8cb8cecb567e080cc8beb6145d342351c9384b1efb8564d2f94211,matchingacceptedsource. CurrentconfigKNOWN_FIELDS hasno prompt setting;activebuild_prompt prependsliteralconstant. Existingstrictstartupconfig andpolicy propagationprovidebounded integrationpoint."
    },
    {
      "kind": "A",
      "reference": "AcceptedARCH2.7section10/A-CONFIG-01 andisolatedbatch-v1/exactspanprotectioncontracts. Onlyinstructionstorage/selectionchanges;allmachineprotocol/safety,budgets,defaultwording remain."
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
  "governance_ref": "2a66ccdda776e7c4006826f7f23ad8e741620602",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "03233fb2561334b0a716c6b6118efd975576244ff267fa6c2f29f0c11e5511e9",
    "ARCHITECTURE.md": "3e88843fa36a76f04cac8e82795b100a2eeb9ce9cc78dfdb1c881ad1022fd79c",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "a472455620d4174af237dd3726e3114d7cdce054ec029645af6961bac1aee069",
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
    "source": "Owner external reviewer instruction-file decision; bounded D0 configuration/storage evolution only. No changed default wording or linguistic scope.",
    "accepted_ref": "2a66ccdda776e7c4006826f7f23ad8e741620602",
    "old_sha256": "3e88843fa36a76f04cac8e82795b100a2eeb9ce9cc78dfdb1c881ad1022fd79c",
    "scope": "Advance currentARCH2.7to2.8 onlyforsection10 instructionfile/startupconfig andcorrespondingA-CONFIG-01/projections. Preservehistorical18.1-18.9bytes,appendbrief18.10;no otherlaw/productpolicychange. Fourcanonical/projectionpathsbelow;CONTEXT-BUDGETmeasurements/GFIfingerprintsnecessaryonly."
  }
}
```
