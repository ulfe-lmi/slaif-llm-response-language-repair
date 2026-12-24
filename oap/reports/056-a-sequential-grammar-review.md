# FINAL REPORT 056-a - Review linked grammatical corrections sequentially

```oap-report
{
  "id": "056-a",
  "result": "COMPLETE",
  "order_path": "oap/orders/056-a-sequential-grammar-review.md",
  "order_sha256": "27582929f2bf0aed3c4ac792919ae8f4018e3062dba9fc98ec26a612ead390ec",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "63e3c43b4fe09b48504212399bd7df717bad127596fbe20f285276b99e73ba5a",
    "ARCHITECTURE.md": "2f7a01f704fca4bc8625ea98d9d36a685893f3723ee04c2a4205040ba88dac78",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "8b9ce3e322573686b072a3a367060a11fcd3055ac5ac98df808e039a8ad9834d",
    "oap/governance/WORKSPACE-LAYOUT.json": "90f8b69f4054dffb4d93313da54841ccfddafdca511b86604765d51b63631d16",
    "oap/prompts/coding-round.md": "c682b1bbe016429bf4712a4174ae5ca4ec8b78ab36ebbc2c9b3ce625d83d3ffd",
    "oap/prompts/ica-start.md": "2311778a8c2f8cbfa24bbc9be1eed30d14289f3d82c2b5e8da70d806b12d70f4",
    "oap/prompts/strategic-start.md": "ba91f90ef1a8692472661900f1f91faacafa1a47954222c0e75e2f9d9752f6ae",
    "oap/strategic-instructions/AGENTS.md": "c08be7ea6f50ff218948e06ca942d40ce370b041f3580035a4f8ae8ef37c8221",
    "oap/strategic-instructions/OAP-COMMUNICATION-strategic.md": "83c87a5277ca798609422927e47caa2babab2cf555824813cbbe7f4ac2531ea5",
    "oap/strategic-instructions/strategic_model_init_material.md": "ac972d8e5fcd58b263df11d044aafed9fb1017d2173157d829fbc2953a1ba3b6"
  },
  "publication_commit": "SELF",
  "implementation_head": "88c68a8c0925a3d55aaa16fe4254dd60b02a3651",
  "publication_verified": false,
  "pr_mode": "CREATE_NEW_PR",
  "pr": 62,
  "pr_url": "https://github.com/ulfe-lmi/slaif-llm-response-language-repair/pull/62",
  "pr_state": "open",
  "branch": "oap/056-sequential-grammar-review",
  "base_sha": "25cc61ec8e3ab22e3bd1128c9a03b1ed465d27bd",
  "starting_remote_sha": "25cc61ec8e3ab22e3bd1128c9a03b1ed465d27bd",
  "no_merge": true,
  "critical_action": "NONE",
  "pr_observed_at": "2026-12-24T07:05:35+00:00",
  "report_written_at": "2026-12-24T07:05:35+00:00",
  "implementation": "R1 (secondary pane; grammar_detection.py, tests/test_grammar_detection.py): the pure group proof derive_modifier_group and the one-word modifier_options helper on the schema-v2 COLESLAW index - a bounded two-modifier fixed-noun group derived ONLY from an already-eligible adjacent modifier-noun agreement alarm, positively proving exact original contiguity, protected non-overlapping spans, each modifier's supported lemma/POS and its attested inflection for the IDENTICAL anchored noun; lookup failure keeps the existing early fail-closed GrammarLookupError boundary and the preserved noun is never edited by the group. R1 proxy planning (proxy.py): a group is derived only from an already selected anchor (grammar route or legacy COLESLAW phrase - either exact positively proven anchor), reserves its FULL two-call potential at the anchor's existing score/span rank BEFORE lower-ranked ordinary work fills the length-scaled allowance, reserves the noun plus both modifier coordinates against overlapping ordinary work, and skips an established group that does not fit AS A UNIT (neither member rides the ordinary route); ordinary work overlapping any established group's member spans is excluded whether or not that group was admitted (the no-partial-fallback rule), while unrelated work still runs within its allowance. R2 proxy dispatch: a group is ONE dispatch work item - one call per original member in source order on the existing GaMS single-target wire shape; before the second member is sent, the first proposal must pass option membership AND the existing accept on the exact source candidate (original intervals/neighbors, configured strict switch), and only an approved same-lemma option enters the local view (null/identity is keep); the rebased second slice and the unchanged noun slice must equal their exact original tokens before the second dispatch, with the second member's structured eligibility and options recomputed on the updated view (modifier_options on the unchanged source slice); the final group gate requires BOTH members to hold an accepted in-option record (a partial group drops its surviving record with the existing composed-rejected disposition, keeping unrelated edits and the actual call/usage ledger) and the domain recheck re-derives options against the rebased member and the fixed original noun. R3: the existing process-wide reviewer slots, per-exchange attempt ledger and closed failure vocabulary are retained; with strict verification ON and grouped work present that answer's work runs on the owner thread (the view-edit evidence gate runs the existing owner-thread corpus SQL) still through the process-wide slots, and default-off strict retains parallel groups; cancellation never starts more work, and each member's completed usage is recorded at its exchange return (synchronized for the concurrent workers) - a cancellation between the two members keeps the completed known first result while a mid-second-call cancellation stays unknown and is never partial-as-total. Each admitted group's old adjacent anchor span (second modifier start through noun end) is replaced in the display detection spans by the two proved modifier spans; unrelated pre-selection spans stay and the noun is never marked from the old agreement anchor. No new endpoint, no whole-answer prompt, no re-rendered or regenerated text. Forward commits: activation ae0b85f3 (order and oap/active), implementation edde13f384bed58b294e91c7c9653b4151cee403 (13 paths), counter 88c68a8c0925a3d55aaa16fe4254dd60b02a3651 (134 to 135, paired with this report). No merge, no history rewrite.",
  "documentation": "ARCHITECTURE.md revision 2.18 (secondary pane): the group derivation, sequential single-member dispatch on the updated local view, upfront call reservation and no-partial-fallback, group compatibility with the unchanged noun before final exact-original-span composition, the strict-mode owner-thread serialization note and the display-span presentation, plus revision record 18.20 citing the actual previous revision 2.17 2f7a01f704fca4bc8625ea98d9d36a685893f3723ee04c2a4205040ba88dac78. Compact projection (secondary pane) at 19,996 bytes within the 20,000-byte limit, carrying the new root hash and the 056-a pointer. INSTALL.md (secondary pane): the bounded operator-facing group behavior. Distillation map rows A-DETECT-01, A-QUESTION-01, A-ACCEPT-01, A-ACCEPT-02 and A-PATCH-01 carry the UPDATED 056-a comparisons; manifest identities and coverage refreshed (coding_bytes 41338); generated inventory refreshed; both workflow candidate-review pins refreshed to the 056-a pins (order sha256 27582929f2bf0aed3c4ac792919ae8f4018e3062dba9fc98ec26a612ead390ec, accepted ref 25cc61ec8e3ab22e3bd1128c9a03b1ed465d27bd) with the existing run line behavior unchanged. Only affected operator behavior and architecture were documented; the optional switches retain their existing opt-ins.",
  "criteria": "R1 PASSED: the group proof derives only from positively eligible adjacent alarms - the focused helper suite (secondary pane) proves the contiguity/protection/option-set requirements, protected overlap abstention, stale-token and incorrect-slice abstention and the identical-noun filter, and a real v2 index derived the exact original modifier spans with positive alternatives against the unchanged noun. R2 PASSED: through the actual RepairEngine chain the length-expanding first edit rebases the second member's call on the updated local view with final exact original-coordinate edits and the whole answer preserving the noun; early keep and invalid second proposals preserve the group with no partial group edit; the normal HTTP endpoint regression (secondary pane) proves the positive exact request/context/offset path through the actual transport, while the zero calls on the clean control and the original reply on a malformed second call come from the independent private actual-v2 reviewer-wire probe. R3 PASSED: with B=1 the established group is skipped as a unit with zero review calls and an honest skipped record; independent groups run through the existing process-wide slots in parallel (two-group probe: the two first requests overlapped and each second request observed its own approved first edit); strict plus concurrency-2 grouped work runs on the owner thread without worker failure at four charged attempts; cancellation before the second dispatch reports one attempt with the exact completed first-call usage, and a mid-second-call cancellation reports two attempts with unknown usage; the budget reservation keeps the length-scaled cap. R4 PASSED: the focused regressions (secondary pane) cover the expansion rebase, group preservation under keep and refusal, unit-skip under the one-call cap, strict plus concurrency-2 and the cancellation usage ledger - the core file passes 10 tests including 6 group subtests and this pane's final-bytes run passed 209 focused tests. Acceptance: a proven group yields exact original-offset edits for the qualifying modifiers, preserves the anchored noun and fails closed under cancellation, insufficient call budget, protocol failure or incomplete proof; the final existing CI is PENDING (root-owned) for the development merge.",
  "negative_paths": "No runtime default change (the group path engages only when the GaMS edge trim and the grammar route are both enabled AND a group is positively proven; every other construction keeps the established ordinary route byte-identical), no new route, protocol endpoint or client, no GaMS wire shape change, no model prompting change, no live deployment, no detection-threshold change, no CI behavior change (both candidate pins rebound to this order with the existing run line behavior unchanged), no new milestone gates, no merge, no history rewrite, no reset/stash/clean/amend/force, no new agents or sessions, no subagents or background codex exec. No secrets, no private host paths, no raw corpus text, target or replacement values, review prompt or output, customer data or credentials in this report or any public file. All prior orders, reports, the immutable history and untracked private data remain byte-for-byte preserved.",
  "boundary_fidelity": "The candidate-review is the actual normal helper over the committed 056-a order bytes (digest-pinned in the command) and the actual working tree at the implementation commit edde13f384bed58b294e91c7c9653b4151cee403: it compares every canonical identity against the trusted 25cc61ec8e3ab22e3bd1128c9a03b1ed465d27bd git blobs, and the canonical deltas are exactly the four order-authorized governance paths, proven through Git. Both whitespace bases ran at the literal 88c68a8c0925a3d55aaa16fe4254dd60b02a3651 and passed with exactly the six pinned historical incident paths. The configured statics ran at the final pre-publication bytes (88c68a8c0925a3d55aaa16fe4254dd60b02a3651). The focused evidence is this pane's actual 209-test run at the final bytes plus the strategy-pane independent nine-case real-v2 loopback wire probe and the two-path cancellation usage probe, all in the private workorder directory. Every check SHA is a literal committed head and no check claims the publication head.",
  "setup": "Qualified Python 3.12 (.venv) for all governance helpers and the configured statics; the qualified Pandoc 3.7.0.2 for the focused runs via CONCEPT_PANDOC, invoked from concept-verification with PYTHONPATH=.:tests and ../.venv/bin/python. Synthetic loopback fixtures with a real schema-v2 COLESLAW index fixture and the actual local real-v2 index for the independent evidence; no live model calls. No new setup, dependency, service, port, network, auth, model or profile change in this round.",
  "privacy": "Preserved all untracked names (.rclone-speed-test/, .research-test-scratch/, corpus/), the ignored caches, all worktrees, branches and private histories. The activation commit staged exactly the order and oap/active, the implementation commit staged exactly the 13 in-scope paths, the counter commit staged exactly research/RESEARCH-STATE.md, and this SELF stages only the report path. No raw owner text, target or replacement values, review prompt or output, customer data, credentials or private host paths in this report or any public file. Private coordination notes and the independent evidence remain under the private workorders directory at 0700/0600.",
  "limits": "Honest limits: final-head CI is PENDING and not observed at this head - no future pass is claimed; the full local baseline was NOT RUN per the order's non-goals; the real-v2 wire and cancellation probes are local controlled diagnostic scope (controlled loopback replies and a private real-v2 index), never a production performance or live-quality guarantee, and the measured group timings (one two-member group at 0.303 s for two calls versus 0.177 s for the isolated one-call path, two parallel groups at 0.372 s, same configured concurrency) are local/fixture workload, not deployed model latency; the concept-verification tree remains outside the configured ruff and mypy scopes (every changed file passes ruff clean after the in-round import-order lint fix). No live model quality is claimed: all transport evidence is synthetic loopback plus the controlled no-network reviewer replay.",
  "human_gates": "Decision NONE; no CRITICAL append. Root/strategy owns the final-head CI observation, the authorized development merge after the four required final-head checks pass, and the quiescent accepted-view refresh. The previous deployed revision remains deployed; no deployment happens through this round and the new behavior stays behind the existing explicit opt-ins (GaMS plus enabled grammar route plus positive group proof), reversible by disabling either switch.",
  "scope": "056-a, CREATE_NEW_PR, PR 62 (open), branch oap/056-sequential-grammar-review, base main 25cc61ec8e3ab22e3bd1128c9a03b1ed465d27bd. The remote main was at 25cc61ec8e3ab22e3bd1128c9a03b1ed465d27bd at start and the branch was pushed from it; the single push after this report advances the branch to this report's commit. Forward commits: activation ae0b85f3 (2 paths), implementation edde13f384bed58b294e91c7c9653b4151cee403 (13 paths) and counter 88c68a8c0925a3d55aaa16fe4254dd60b02a3651 (1 path) are committed. This COMPLETE report is the sole-path SELF with literal parent 88c68a8, followed by one push, REMOTE verification and one exact response OK. All prior orders and reports are preserved; no new suite, gate or CI behavior change, no deployment, no history rewrite, no new agent or process.",
  "checks": [
    {
      "command": "OAP_ROLE=coding python3 oap/bin/oap_cli.py candidate-review --repo-root . --order oap/orders/056-a-sequential-grammar-review.md --order-sha256 27582929f2bf0aed3c4ac792919ae8f4018e3062dba9fc98ec26a612ead390ec --accepted-ref 25cc61ec8e3ab22e3bd1128c9a03b1ed465d27bd --order-id 056-a",
      "result": "PASSED",
      "sha": "edde13f384bed58b294e91c7c9653b4151cee403",
      "note": "Actual EXIT=0 at literal edde13f384bed58b294e91c7c9653b4151cee403: structure valid, coding_bytes 41338, allowed_changes exactly the four order-authorized governance paths (ARCHITECTURE.md, ARCHITECTURE-for-agents.md, oap/governance/DISTILLATION-MAP.md, oap/governance/MANIFEST.json). Every canonical identity was compared against the trusted 25cc61ec8e3ab22e3bd1128c9a03b1ed465d27bd git blobs; the canonical deltas are limited to exactly those four paths (architecture revision 2.18, compact projection at 19,996 bytes within the 20,000-byte limit, map and manifest refresh, generated inventory), all proven through Git.",
      "publication_head_claim": false
    },
    {
      "command": ".venv/bin/python -B oap/bin/check_whitespace.py --repo-root . --base 82ea1e6f4173934fa47bb34ee6a6f78338d3603a --revision 88c68a8c0925a3d55aaa16fe4254dd60b02a3651",
      "result": "PASSED",
      "sha": "88c68a8c0925a3d55aaa16fe4254dd60b02a3651",
      "note": "Actual EXIT=0 at literal 88c68a8c0925a3d55aaa16fe4254dd60b02a3651: result PASSED with exactly the six pinned historical incident paths, no new diagnostics.",
      "publication_head_claim": false
    },
    {
      "command": ".venv/bin/python -B oap/bin/check_whitespace.py --repo-root . --base 2832fa1e51bdf3641aabbd81feab8ddb64a876da --revision 88c68a8c0925a3d55aaa16fe4254dd60b02a3651",
      "result": "PASSED",
      "sha": "88c68a8c0925a3d55aaa16fe4254dd60b02a3651",
      "note": "Actual EXIT=0 at literal 88c68a8c0925a3d55aaa16fe4254dd60b02a3651: result PASSED with exactly the six pinned historical incident paths, no new diagnostics.",
      "publication_head_claim": false
    },
    {
      "command": "uv lock --check; .venv/bin/ruff check src scripts tests; .venv/bin/ruff check over the five changed concept-verification files (grammar_detection.py, proxy.py, tests/test_coleslaw_integration.py, tests/test_grammar_detection.py, tests/test_grammar_integration.py); .venv/bin/mypy src tests/contract",
      "result": "PASSED",
      "sha": "88c68a8c0925a3d55aaa16fe4254dd60b02a3651",
      "note": "All actual at the final pre-publication bytes (88c68a8c0925a3d55aaa16fe4254dd60b02a3651, a markdown-only counter delta over edde13f384bed58b294e91c7c9653b4151cee403): lock resolves 31 packages, ruff All checks passed on the configured repo scope and on every changed concept-verification file after the in-round import-order lint fix in tests/test_grammar_integration.py, mypy Success: no issues found in 14 source files. Configured scopes unchanged and not broadened.",
      "publication_head_claim": false
    },
    {
      "command": "From concept-verification with CONCEPT_PANDOC set to the qualified Pandoc 3.7.0.2 executable and PYTHONPATH=.:tests: at 88c68a8c0925a3d55aaa16fe4254dd60b02a3651 -m unittest test_grammar_integration test_coleslaw_integration test_composed_validation test_review_batch test_grammar_detection",
      "result": "PASSED",
      "sha": "88c68a8c0925a3d55aaa16fe4254dd60b02a3651",
      "note": "Actual EXIT=0, zero failures, zero errors, zero skips: 209 focused tests at the final bytes (test_grammar_integration including the five new 056-a group regressions with 6 group subtests - expansion rebase, group preservation under keep and refusal, unit-skip under the one-call cap, strict plus concurrency-2, cancellation usage ledger; the secondary-pane normal HTTP group regression in test_coleslaw_integration; composed validation; review batch; grammar detection helper suite). No full local suite.",
      "publication_head_claim": false
    },
    {
      "command": "Independent real-v2 wire and cancellation evidence in the private workorder directory trubar-improvements (pinned Pandoc, real schema-v2 index, controlled loopback GamsReviewer replies; no remote requests, no provider calls)",
      "result": "PASSED",
      "sha": "88c68a8c0925a3d55aaa16fe4254dd60b02a3651",
      "note": "Strategy independent evidence at the final bytes: the nine-case real-v2 loopback wire probe passed (exact positive edits on the original coordinates, two independent parallel groups with overlapping first requests and each second request observing its own approved first edit at 0.372 s, invalid/unattested/null second proposals leaving both original group members unchanged with two recorded exchanges, the one-call cap dispatching zero, an identical protected inline-code occurrence left exact, and the strict case at four charged attempts with no unapproved prompt context); the cancellation usage probe passed both paths (one completed known first call plus cancellation before the second dispatch reports one attempt with the exact completed 15/5/20 usage, while a mid-second-call cancellation reports two attempts with unknown usage). Labeled scope: local controlled diagnostic evidence, never a production performance or live-quality guarantee.",
      "publication_head_claim": false
    },
    {
      "command": "Full local baseline (Application baseline driver, 13-command suite)",
      "result": "NOT RUN",
      "sha": "88c68a8c0925a3d55aaa16fe4254dd60b02a3651",
      "note": "Not run per the order's non-goals (no duplicate local full suite); it runs in final-head CI.",
      "publication_head_claim": false
    },
    {
      "command": "Final-head CI (Application baseline, Research reproducibility, OAP bootstrap acceptance, OAP report history)",
      "result": "PENDING",
      "sha": "88c68a8c0925a3d55aaa16fe4254dd60b02a3651",
      "note": "Not observed at this head; root owns the final-head CI and the authorized development merge. The workflow candidate-review pins are the 056-a pins (order sha256 27582929f2bf0aed3c4ac792919ae8f4018e3062dba9fc98ec26a612ead390ec, accepted ref 25cc61ec8e3ab22e3bd1128c9a03b1ed465d27bd, order-id 056-a) in both workflows with the existing run line behavior unchanged. No future pass is claimed.",
      "publication_head_claim": false
    }
  ]
}
```
