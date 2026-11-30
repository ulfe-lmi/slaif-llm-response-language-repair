# Work order 048-a — Configurable protection and validation switches

Status: FINAL

## Identity

048-a, objective048, CREATE_NEW_PR; ulfe-lmi/slaif-llm-response-language-repair, default main, accepted N=df95c31e9fe9a08a9db3b2fd6092d259b8d0b3e9. One branch oap/048-protection-policy-switches, one new PR (create and observe its real number). Strategy publishes activation. Only existing foreground coding panes83/23, verified owner argv codex --yolo --profile early-beta; no new coding process. Primary owns implementation/commits/PR/report/FIFO; secondary is read-only review/focused-check owner in parallel.

## Provenance

H: owner explicitly requests ALL proposed protection switches in the config file, including Pandoc parsing, source mapping, Unicode/grapheme safety and exact-span patch integrity; ALL enabled by default, for optional changed functionality without redesign; one bounded PR, close supervision, no detours. This explicitly supersedes earlier unconditional-Pandoc/mandatory-proof policy ONLY when the corresponding operator switch is false; default behavior retains all earlier guarantees. A: accepted architecture2.8 sections6-12; current immutable review config and active mapper/residual/detector/acceptance/patch boundaries. E: exact deployed trace diagnosed slash compound excluded as relative-path before LLM; pretečno was selected but reviewer kept it. No prompt/spelling fix belongs in this PR.

## Current verified state

Remote default/localmain=N, trackedclean; no open PR,048unused. PR53/047-a merged and independently reviewed; all4 final-head CI plus actual13baselinecommands/cleanup passed. Preserve5152untrackednames/hash73fe9ef2757fee5c06ff9cf6ec4fdfebec04a733de7688bb4ce0158521e10b8f,key.txt0600ignored/untracked,13worktrees/allbranches/issuedrecords/privatehistories. No reset/stash/clean/amend/force. Private accepted refs=N. No deployment/backend edits in this order; preserve operator-customized prompt and existing diagnostics.

## Governance

Trusted metadata identities are accepted N. Authorize only these canonical/projection changes for the new owner-selected optional policies:

- ARCHITECTURE.md
- ARCHITECTURE-for-agents.md
- oap/governance/DISTILLATION-MAP.md
- oap/governance/MANIFEST.json

Root architecture2.8->2.9: current header/intro, bounded default-policy qualifications in sections3/6-7/9-12/14, exact new config/effects table and concise appended18.11. Preserve historical18.1-18.10bytes. Compact A-SPAN-01,A-PROTECT-01,A-DETECT-01,A-ACCEPT-01/02,A-PATCH-01,A-CONFIG-01 (A-LIMIT-01 only conditional Pandoc applicability if needed) may change ONLY to document the all-true default and explicit-off exceptions; preserve all unrelated obligations/formulas. Condense affected clauses to stay <=20000B (current19996); totalcoding<=50000B. Sync corresponding map/manifest identities/obligations and exact CONTEXT-BUDGET byte measurements, including existing strategic-core measurement, and GFI fingerprints without changing180inventory membership/classes. PLAN/CRITICAL/laws/SECURITY/TESTING/layout/helpers/protocol/seeds/issuedrecords frozen. LR001-014 default mode unchanged; explicit off-mode scope is owner-authorized, not a quality/readiness claim. No new CRIT.

## Goal and dependencies

Move the listed runtime decisions behind strict startup TOML booleans, with genuine effects and all defaults true. Preserve current default output, protection, failures and API behavior. No new parser, research programme, linguistic-policy experiment or architecture redesign. Depends on accepted047 external instruction/config baseline.

## Scope

Active runnable modules only: new small immutable protection_policy.py if useful; review_policy.py,repair-proxy.toml,protected.py,protection_residuals.py,pandoc_protection.py,runtime_detection.py,batch_review.py,runtime_acceptance.py,composed_validation.py,repair.py apply_edits ONLY,proxy.py necessary wiring. qwen_client.py only if actual policy/constructor propagation requires it. Preserve frozen historical repair.accept and research/curated/prose_boundary.py bytes; reuse its pure recognizers/helpers from runtime adapter. No parser/regex rewrite or new content rules. Preserve default reviewer-prompt.txt exactly; no prompt tuning, detector scoring/ranking/formulas or review budgets/defaults changed; no corpus/data acquisition/dependencies, API routes/schema/envelopes, mandatory logprobs removal/details, streaming behavior, capture/admission/timeouts/cancellation, auth/network/GPU/backend changes. No deployment, new agents, hotreload, warning/approval gates, CI behavior change, full local suite/baseline or unrelated cleanup.

Normal metadata only: own order/active/report; existing two workflow candidate-review path/hash/id bindings to048-a/trustedN only; research oap_reports_reviewed118->119 paired with this final report (120physical,007-o exclusion,registry42/incidents2unchanged). Preserve every earlier order/report.

## Non-goals

Only the scoped switches and their direct runtime/config/docs/tests. No unrelated changes, new gates, full local suite, research, live model calls or deployment. Preserve all issued records.

## Files and boundaries

Read compact coding sources and exact order; inspect only active modules listed in Scope and relevant existing tests, plus bounded rootarchitecture sections6-12. Primary implements; secondary reviews and runs focused checks.

## Exact configuration contract

Same selected repair-proxy.toml (explicit selection/CONCEPT_CONFIG/shipped precedence retained), loaded ONCE before bind/model/corpus into immutable per-instance options. Preserve existing ReviewPolicy constructors, positional fields, timeout replace(), [review] behavior and prompt-file snapshot. Missing new sections/keys in older external configs imply true. New sections:

```toml
[repair]
enabled = true

[protection]
urls = true
paths = true
relative_paths = true
shell_commands = true
shell_flags = true
environment_variables = true
identifiers = true
uppercase_identifiers = true
numbers_and_units = true
tex_parentheses = true
tex_brackets = true
tex_environments = true
unterminated_tex_parentheses = true
unterminated_tex_brackets = true
json_fragments = true
config_fragments = true
xml_fragments = true
quoted_text = true
html_element_contents = true
blockquotes = true
pandoc_parsing = true
exact_source_mapping = true
unicode_grapheme_safety = true
exact_span_patch_integrity = true
```

These are the complete new keys. Exact TOML bool only; integer0/1, strings, arrays/tables/null-equivalents, unknown sections/keys refuse startup with fixed content/value/secret-free labels. No environment counterparts/hot reload/templating or permissive unknown-key fallback. No dormant tool_argument switch (unused by runnable proxy).

## Requirements

1. Implement typed immutable config/options and actual runtime propagation. Ship every new key explicitly true. Absent section/key remains true for old configs and direct callers. The same effective snapshot governs all relevant phases; custom/false flags survive main() construction and dataclasses.replace. Ordinary ReviewPolicy values, reviewer-only effort and default instruction bytes unchanged. Prefer one small options dataclass; no generic plugin/registry/framework.
2. Content switches gate their individual recognizers BEFORE union/merge. Turning one off must not subtract a span independently protected by another enabled rule. Shell command lines and flags are independently controllable despite legacy shared reason label. TeX delimiter and unterminated-delimiter flags must have real, separately documented effects; do not accidentally retain the disabled malformed-opener rule through the inherited helper. Reuse the frozen helpers/constants without modifying research sources. With all flags true, intervals must equal accepted behavior. quoted_text=false permits ordinary quoted contents; html_element_contents=false permits ordinary contents but leaves Pandoc-recognized tags denied; blockquotes=false walks eligible contents while nested code/links retain their enabled protection. A false content rule never overrides missing source positions or another enabled rule.
3. pandoc_parsing=true retains pinned3.7.0.2 startup/capability/version and per-document parsing/failure/resource contracts. Explicit false skips resolution/check/subprocess/AST protection at startup AND repair; no weaker-parser fallback/search. Remaining enabled residual recognizers still run on original text. AST-dependent exact_source_mapping/quoted_text/html_element_contents/blockquotes have no AST effect while parsing is false; document this dependency. No fake AST rendering or substring relocation in either mode.
4. exact_source_mapping=true preserves current original-slice/position/NFC provenance proofs and fail-closed outcomes. Explicit false trusts usable numeric Pandoc positions WITHOUT those exact-original text/NFC provenance vetoes. Coordinates still must be syntactically interpretable and within original geometry; absent/unusable positions cannot address a region and are not invented. Keep original code-point slices and actual parser geometry; no new mapping algorithm/parser. This flag is not allowed to remain accepted-but-unused.
5. unicode_grapheme_safety=true preserves all current source/content/replacement and neighbor-boundary grapheme guards. Explicit false skips those guards consistently through Pandoc grants, detector target gates, batch preparation, individual/composed acceptance and final patch application. Other independent lexical word/phrase grammar, UTF8/protocol encoding and enabled source-mapping checks remain applicable; no tokenizer redesign to manufacture candidates. Cover an actual otherwise-vetoed combining/joining-boundary case and any remaining overlapping gate explicitly.
6. exact_span_patch_integrity=true preserves current stale-target/slice/whole-token/neighbor proof, cross-batch selection identity/overlap checks, composed rebasing/mapping proof and final patch/protected-slice verification. Explicit false skips those proof/veto checks at their real phases, including preparation and individual/composed acceptance/final apply, instead of immediately vetoing the same edit later under a redundant equivalent check. Basic typed finite in-range original code-point geometry, replacement types, batch-v1 response schema, word/phrase/size limits, enabled protected-interval barriers, resource/cancellation and truthful metadata remain. Corpus linguistic approval remains governed solely by existing post_llm_verification at both stages; do not silently skip all composed/corpus checking just because this flag is false. Off modes still splice the immutable original using supplied coordinates in the existing deterministic order, never render/regenerate/search. Defaults retain all guarantees; false proof flags intentionally remove the corresponding guarantees and docs must say so. If an experimental combination cannot prove llm_language_repair details, preserve existing unavailable outcome rather than inventing coordinates or altering that API schema.
7. repair.enabled=false bypasses optional repair before Pandoc/corpus/detection/reviewer work (including no Pandoc startup qualification); answer text unchanged and zero review calls. Keep main generation/transport/failure/cancellation semantics and mandatory defined-location logprobs removal/automatic honest repair details in supported JSON/SSE. No raw-HTTP-byte identity claim when metadata normalization applies. All settings are still strictly parsed/validated once at startup; false is not permission to ignore malformed configuration.
8. Add only focused cases in existing test modules and keep existing assertions/default negative tests intact. A table-driven true/false case for each content rule at the real runtime boundary; overlap case; independent shell/math behavior; selected-file/main snapshot wiring and bool/missing/unknown-key refusals; real absence of Pandoc invocation/startup dependency when off; actual source-mismatch/grapheme/stale-or-overlap cases distinguishing each validation switch; default-equivalence regression; small real-engine and JSON/SSE round trips for relative_paths=false and repair.enabled=false. Fakes must be outside the named parser/config/detector/patch/HTTP boundary. No all-combinations matrix, new suite, live model calls or full local run. Necessary affected fake constructor/call signatures may be updated narrowly for additive optional kwargs, preserving payloads/timing/assertions; no blanket fake rewrites or broad catches.
9. Document every key/default/effect, restart requirement, interactions (another enabled rule may protect same slice), and the guarantees lost when proof/Unicode/Pandoc flags are false. INSTALL/config comments plus brief conceptREADME reference only; architecture/projection changes as authorized above. No prompt quality or README redesign. Complete configured Ruff src/scripts/tests, strict mypy src/tests/contract, uv lock --check, exact-order candidate-review, both existing whitespace bases. Record actual statuses/source hashes once; no repeated unchanged checks.
10. Primary selective commit/push/one real PR before final report, literal implementation SHA, sole-path SELF, normal REMOTE verification and exactly one response OK then idle. Secondary CLEAR and source binding before SELF. Keep report compact/truthful; future finalCI PENDING. Root independently reviews final head/all required existing CI then authorized development merge with expected SHA; no deployment.

## Acceptance criteria

A1 all25 booleans shipped true; old configs/default behavior preserved, strict selected-file startup snapshot reaches runtime. A2 each content and all4 validation switches have tested real effects; overlap/dependency semantics documented; no active no-op keys. A3 global bypass zero optional work and unchanged answer text with JSON/SSE metadata semantics preserved. A4 scope/docs/history/preservation, onePR SELF/REMOTE and meaningful independent focused checks valid. A5 allfour existing final-head CI and actual13baselinecommands+cleanup PASSED before root delegated development merge; never duplicate the full run locally.

## Verification

Qualified existing Python3.12.15/Pandoc3.7.0.2. Secondary runs test_review_policy plus new focused switch cases in existing test_pandoc_protection/test_review_batch/test_runtime_detection/test_runtime_acceptance/test_composed_validation/test_concept modules as actually added. Reuse relevant existing PandocStartupTests/ResidualReuseTests/AcceptancePatchTests, PrepareTargetsTests and existing mapping/patch/HTTP cases touched by the change; avoid entire unrelated large modules. Name the actual selected commands in private evidence/report and bind to implementation bytes. All-true default negative checks remain enabled. No liveQwen, separate human evaluation dataset, new gate or CI job/behavior changes. Existing whitespace bases2832fa1e51bdf3641aabbd81feab8ddb64a876da and82ea1e6f4173934fa47bb34ee6a6f78338d3603a.

## Local setup and constraints

Only existing foreground agents, explicit OAP_ROLE=coding, unchanged owner homes/model/profile/argv/auth. Control consumed once outside model; primary alone sends response. Native private0700/0600, real FIFOs only at configured FIFO_HOME. No secrets/raw owner text/prompts/replacements in public reports; synthetic fixtures only. No backend/service/network/auth/GPU/dependency work. Preserve custom operator prompts and private diagnostics. No reset/stash/clean/amend/force. Stop at a concrete blocker, not speculative architectural alternatives; report it promptly to strategy while independent work continues.

## Documentation

INSTALL/config comments and conceptREADME reference; exact switch/default/effect/dependency table. Authorize only bounded current architecture/projection/identity changes above. No general documentation redesign.

## Git and report publication

One new branch/PR for048-a; normal immutable order/active activation, implementation and realPR before report, literal implementationSHA, sole-path SELF, push/REMOTEverify/oneOK/idle. Root handles required final-head checks and authorized development merge, no deployment.

## Decision classification

Owner-explicit reversible configuration evolution, D0 within this bounded implementation. Disabling validation may permit machine-content or incorrectly located/Unicode-unsafe changes; this is the explicitly requested opt-out, not an autonomous lowering of defaults. All-true shipped/omitted defaults preserve accepted behavior, narrow tests/docs demonstrate each opt-out, and restoring true plus restart reverses it. No new D1 issue remains unresolved and no CRIT is introduced. Default PLAN guarantees remain protected; explicit owner false-mode exceptions are stated here and in current architecture, not retroactively inserted into PLAN/history.

## Deferred human adjudication

- Decision: NONE

## Metadata

```oap-metadata
{
  "id": "048-a",
  "title": "Make all proposed protection and validation rules individually configurable with enabled defaults",
  "objective": "048",
  "status": "FINAL",
  "phase": "CONFIGURABLE_PROTECTION_POLICY",
  "repository": "ulfe-lmi/slaif-llm-response-language-repair",
  "default_branch": "main",
  "base_sha": "df95c31e9fe9a08a9db3b2fd6092d259b8d0b3e9",
  "branch": "oap/048-protection-policy-switches",
  "pr_mode": "CREATE_NEW_PR",
  "pr": null,
  "dependencies": [
    "047"
  ],
  "local_work": "Preserve5152untrackednameshash73fe9ef2757fee5c06ff9cf6ec4fdfebec04a733de7688bb4ce0158521e10b8f,key0600ignoreduntracked,13worktrees/allbranches/issuedrecords/privatehistories;trackedcleanatN.Noreset/stash/clean/amend/force.",
  "prior_review": "PR53/047mergedatN;all4finalCI+13baselinecommandsandcleanupPASS;localmain/privateacceptedrefsN;noopenPR,048unused;foregroundpanes83/23verifiedsamePIDargv/cwd.",
  "provenance": [
    {
      "kind": "H",
      "reference": "Owner2026-11-30: ALL proposed config switches including Pandoc/mapping/Unicode/exact-span integrity, ALLenabled;oneboundedPR,closelysuperviseexistingforegroundagents,no detours."
    },
    {
      "kind": "A",
      "reference": "Acceptedarchitecture2.8sections6-12;immutableconfigstartup;currentPandoc/residual/detector/prepare/accept/composed/apply boundaries."
    },
    {
      "kind": "E",
      "reference": "Exactdeployedtrace/read-onlydiagnosis:slashcompoundrelative-pathfalsepositive;pretecnoselectedbutreviewerkept.Diagnosticreceiptsprivate;no realtextpublished."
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
  "governance_ref": "df95c31e9fe9a08a9db3b2fd6092d259b8d0b3e9",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "1383dfda58453352643c8f1139ace90132e07d57bcebb9db1cf187467c6fab01",
    "ARCHITECTURE.md": "2417f1880fb8c59323a16f6fbdd95e55674e750b77fa556771be8619e264e488",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "55107d7129c4d9d9e7a0d31c051a8feb7012a762275ea8afb579849fbbfb43cc",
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
    "source": "Owner explicit all-switches decision; all-true defaults preserve accepted policy, false modes deliberately optionalize named guards only.",
    "accepted_ref": "df95c31e9fe9a08a9db3b2fd6092d259b8d0b3e9",
    "old_sha256": "2417f1880fb8c59323a16f6fbdd95e55674e750b77fa556771be8619e264e488",
    "scope": "Bounded2.8to2.9config/defaultqualificationssections3/6-7/9-12/14plusnewconfigtableand18.11;preserve18.1-18.10bytes;affectedcompactclauses/map/manifest/measurements/fingerprintsonly;noPLAN/law/historychange."
  }
}
```
