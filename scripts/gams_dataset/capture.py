"""Offline detector capture (order 057-a, primary).

Runs the PINNED production :class:`proxy.RepairEngine` over one
completed answer with a local keep-all recording reviewer (ZERO
network: every proposal is keep, no replacement is ever accepted, so
the repaired text always equals the completed original).  The engine
is built with the EXACT same startup preparation as the runnable
entry point (one decoded profile snapshot feeds the same strict
parsers: review, protection, GaMS, COLESLAW, grammar, foreign,
display; the COLESLAW index is opened once and schema-validated;
qualified Pandoc is checked), so the prepared targets, protection and
routes are the actual production ones.

Instrumentation (offline monkey-patches, restored before return):

* the module-level ``detect`` call - captures the ACTUAL pre-selection
  detector candidate pool (complete alarm spans with their evidence)
  BEFORE the deterministic non-overlap selection and the length-
  scaled maximum truncate it;
* the module-level ``prepare_targets`` calls - map every dispatched
  response-local target id to its authoritative original occurrence
  (start, end, exact slice) without re-finding substrings;
* the module-level ``compose_protection`` result - the protected
  intervals used for supplemental preparation;
* ``RepairEngine._dispatch_group_work`` - the proved group's noun
  span, original member token spans/options and member target ids
  (for rebased second members the ORIGINAL plan-time occurrence is
  cited; the re-derived request used the updated local view).

The capture engine forces ``display_mark_spans=True`` purely as an
observation switch: it only makes the detector fill the selection
pool.  No hook runs here, so the returned repaired text is NEVER
marked; no wire, network or display change results.

Target rows (schema 1, joined by IDs only): every selected
(dispatched) target plus every eligible alarm that was not selected
- preparable-but-not-selected targets carry the exact production
serializer payload they would have ridden (explicitly supplemental,
never counted as production calls); targets the production
``prepare_targets`` refuses are recorded without a payload; a proved
group's old adjacent anchor span is recorded as group-replaced
(the noun is never re-marked, the two member rows carry the actual
payloads).
"""

from __future__ import annotations

import sys
import threading
from pathlib import Path
from typing import Any

from gams_dataset import SCHEMA_VERSION, stable_id, utf8_sha256
from gams_dataset.store import LedgerStore

_MODULE_DIR = Path(__file__).resolve().parents[2]
_CONCEPT_DIR = _MODULE_DIR / "concept-verification"


class CaptureError(Exception):
    """Invalid profile/index or an unsafe capture state."""


def _concept_sys_path() -> None:
    """Make the pinned concept-verification modules importable (the
    offline collector never mutates the runtime proxy)."""
    if str(_CONCEPT_DIR) not in sys.path:
        sys.path.insert(0, str(_CONCEPT_DIR))


def build_capture_engine(
    profile_path: str | Path, corpus_index: str | Path, *, pandoc: Any = None
) -> Any:
    """The pinned production engine over a private offline profile.

    ``profile_path`` is the operator's private TOML (the exact same
    strict parser chain as the runnable entry point);
    ``corpus_index`` the pinned read-only corpus.  The reviewer is the
    local keep-all recording reviewer - the GaMS base URL in the
    profile is intentionally never dialed."""
    _concept_sys_path()
    import proxy  # noqa: E402
    from pandoc_protection import (  # noqa: E402
        check_pandoc,
        resolve_pandoc_spec,
    )
    from protection_policy import load_protection_policy  # noqa: E402
    from review_policy import (  # noqa: E402
        load_config_document,
        load_gams_policy,
        parse_coleslaw_policy_document,
        parse_display_policy_document,
        parse_foreign_policy_document,
        parse_grammar_policy_document,
        parse_review_policy_document,
        validate_coleslaw_selection,
        validate_foreign_selection,
        validate_gams_selection,
        validate_grammar_selection,
    )

    profile_path = Path(profile_path)
    try:
        document = load_config_document(str(profile_path))
        gams = load_gams_policy(document=document)
        # GaMS route: the reviewer instruction is never read or sent.
        policy = parse_review_policy_document(
            document, include_instruction=not gams.enabled
        )
        protection = load_protection_policy(document=document)
        coleslaw = parse_coleslaw_policy_document(document)
        grammar = parse_grammar_policy_document(document)
        foreign = parse_foreign_policy_document(document)
        parse_display_policy_document(document)
        if gams.enabled:
            validate_gams_selection(gams, policy)
        if coleslaw.enabled:
            validate_coleslaw_selection(coleslaw, gams)
        if grammar.enabled:
            validate_grammar_selection(grammar, gams, coleslaw)
        if foreign.enabled:
            validate_foreign_selection(foreign, gams, coleslaw)
    except Exception as exc:  # noqa: BLE001 - one fixed boundary label
        raise CaptureError(f"profile: {type(exc).__name__}") from exc

    coleslaw_index = None
    if coleslaw.enabled:
        from coleslaw_index import ColeslawIndex  # noqa: E402

        try:
            coleslaw_index = ColeslawIndex(Path(coleslaw.index_path))
        except ValueError as exc:
            raise CaptureError(f"coleslaw index: {exc}") from exc
    if (
        (grammar.enabled or foreign.enabled)
        and coleslaw_index is not None
        and int(getattr(coleslaw_index, "schema_version", 1)) < 2
    ):
        raise CaptureError(
            "coleslaw index: the grammar and foreign routes require schema version 2"
        )
    foreign_route = None
    if foreign.enabled:
        from foreign_detection import ForeignRoute  # noqa: E402

        foreign_route = ForeignRoute(index=coleslaw_index, policy=foreign)

    pandoc_spec = pandoc
    if pandoc_spec is None and protection.repair_enabled and protection.pandoc_parsing:
        try:
            pandoc_spec = resolve_pandoc_spec()
            check_pandoc(pandoc_spec)
        except Exception as exc:  # noqa: BLE001 - one fixed boundary label
            raise CaptureError(f"pandoc: {type(exc).__name__}") from exc

    reviewer = RecordingKeepReviewer(policy)
    # Observation-only span collection: the presentation hook never
    # runs in offline capture, so the delivered text stays unmarked.
    return proxy.RepairEngine(
        Path(corpus_index),
        reviewer,
        pandoc=pandoc_spec,
        policy=policy,
        protection=protection,
        gams_edge_trim=gams.enabled,
        coleslaw=coleslaw_index,
        grammar=coleslaw_index if grammar.enabled else None,
        foreign=foreign_route,
        display_mark_spans=True,
        display_runtime_enabled=False,
    )


class RecordingKeepReviewer:
    """The local zero-network reviewer: every target is KEEP.

    Records, per review call, the EXACT production payload each
    single target would have ridden (the production serializer: the
    trimmed pred/za windows plus the moznosti alternatives riding on
    the target) keyed by the response-local target id.  Usage stays
    explicitly unknown (None): no exchange happened."""

    def __init__(self, policy: Any) -> None:
        self.policy = policy
        self.lock = threading.Lock()
        # target id -> payload string, in call order
        self.payloads: dict[str, str] = {}
        self.calls: list[dict[str, Any]] = []

    def reset(self) -> None:
        """Clear every recorded call/payload (per-answer state): a
        reused engine must never carry an earlier answer's payloads
        or call ledger into the next capture."""
        with self.lock:
            self.calls.clear()
            self.payloads.clear()

    def review_batch(self, sentence: str, targets: tuple) -> Any:
        _concept_sys_path()
        from batch_review import BatchProposal, BatchResult  # noqa: E402
        from config import REVIEW_BATCH_CONTEXT_CODEPOINTS  # noqa: E402
        from gams_reviewer import (  # noqa: E402
            build_gams_content,
            trim_gams_context,
        )

        limit = min(REVIEW_BATCH_CONTEXT_CODEPOINTS, self.policy.context_codepoints)
        proposals: dict[str, Any] = {}
        record: dict[str, Any] = {"sentence_codepoints": len(sentence), "targets": []}
        for target in targets:
            pred, za = trim_gams_context(
                target.before_target, target.after_target, limit, target.target
            )
            payload = build_gams_content(pred, target.target, za, target.suggestions)
            with self.lock:
                self.payloads[target.id] = payload
            record["targets"].append(
                {"id": target.id, "payload_sha256": utf8_sha256(payload)}
            )
            proposals[target.id] = BatchProposal(target.id, True, None, False)
        with self.lock:
            self.calls.append(record)
        return BatchResult(proposals, None)


class CaptureSession:
    """One answer's instrumentation state (patch context + records).

    Usage: ``with CaptureSession(engine) as session: report =
    capture_answer(engine, session, answer)``.  The patches are
    restored on context exit even on error."""

    def __init__(self, engine: Any) -> None:
        self.engine = engine
        self._real_detect: Any = None
        self._real_prepare: Any = None
        self._real_compose: Any = None
        self._real_group: Any = None
        # selection pool: one list of plain candidate dicts per detect call
        self.selection_pools: list[list[dict[str, Any]]] = []
        # dispatched: (target_id, start, end, slice_text) in call order
        self.dispatched: list[tuple[str, int, int, str]] = []
        # protected intervals captured from compose_protection
        self.protected: tuple[tuple[int, int], ...] = ()
        # groups: noun span, member spans/options, member target ids
        self.groups: list[dict[str, Any]] = []

    def __enter__(self) -> CaptureSession:
        _concept_sys_path()
        import proxy  # noqa: E402

        session = self
        real_detect = proxy.detect
        real_prepare = proxy.prepare_targets
        real_compose = proxy.compose_protection

        def detect_wrap(text, corpus, intervals, **kwargs):
            result = real_detect(text, corpus, intervals, **kwargs)
            pool = kwargs.get("selection_pool")
            if pool is not None:
                session.selection_pools.append(
                    [dict(candidate.as_dict()) for candidate in pool]
                )
            return result

        def prepare_wrap(text, occurrences, protected, policy, *args, **kwargs):
            result = real_prepare(text, occurrences, protected, policy, *args, **kwargs)
            if result:
                for occurrence, target in zip(occurrences, result, strict=True):
                    start, end, slice_text = occurrence
                    session.dispatched.append((target.id, start, end, slice_text))
            return result

        def compose_wrap(text, outcome, **kwargs):
            intervals = real_compose(text, outcome, **kwargs)
            session.protected = tuple((i.start, i.end) for i in intervals)
            return intervals

        proxy.detect = detect_wrap
        proxy.prepare_targets = prepare_wrap
        proxy.compose_protection = compose_wrap
        self._real_detect, self._real_prepare, self._real_compose = (
            real_detect,
            real_prepare,
            real_compose,
        )

        engine = self.engine
        real_group = engine._dispatch_group_work

        def group_wrap(text, intervals, protected, policy, corpus, work):
            group = work.group
            lead, modifier = work.member_targets
            session.groups.append(
                {
                    "noun": (group.noun.start, group.noun.end, group.noun.text),
                    "members": [
                        (
                            member.token.start,
                            member.token.end,
                            member.token.text,
                            tuple(member.options),
                        )
                        for member in group.members
                    ],
                    "target_ids": (lead.id, modifier.id),
                }
            )
            return real_group(text, intervals, protected, policy, corpus, work)

        engine._dispatch_group_work = group_wrap
        self._real_group = real_group
        return self

    def __exit__(self, *exc_info: object) -> None:
        _concept_sys_path()
        import proxy  # noqa: E402

        proxy.detect = self._real_detect
        proxy.prepare_targets = self._real_prepare
        proxy.compose_protection = self._real_compose
        if self._real_group is not None:
            object.__setattr__(self.engine, "_dispatch_group_work", self._real_group)
            # Dataclass instance attribute assignment is plain storage.
            self.engine._dispatch_group_work = self._real_group
        return False


def route_from_evidence(evidence: dict[str, Any]) -> str:
    """The closed route label of one detector candidate."""
    if evidence.get("grammar_route"):
        return "grammar"
    if evidence.get("foreign_route"):
        return "foreign"
    if evidence.get("coleslaw_phrase") is True:
        return "coleslaw_phrase"
    return "spelling"


def gams_payload(
    text: str, start: int, end: int, policy: Any, protection: Any, suggestions: tuple = ()
) -> str | None:
    """The exact production payload for ONE occurrence of the
    immutable original, or None when the production
    ``prepare_targets`` refuses it (the same fail-closed boundary)."""
    _concept_sys_path()
    from batch_review import prepare_targets  # noqa: E402
    from config import REVIEW_BATCH_CONTEXT_CODEPOINTS  # noqa: E402
    from gams_reviewer import (  # noqa: E402
        build_gams_content,
        trim_gams_context,
    )

    prepared = prepare_targets(
        text,
        ((start, end, text[start:end]),),
        (),
        policy,
        id_offset=0,
        protection=protection,
        gams_edge_trim=True,
        suggestions=suggestions,
    )
    if prepared is None:
        return None
    limit = min(REVIEW_BATCH_CONTEXT_CODEPOINTS, policy.context_codepoints)
    target = prepared[0]
    pred, za = trim_gams_context(
        target.before_target, target.after_target, limit, target.target
    )
    return build_gams_content(pred, target.target, za, target.suggestions)


def capture_answer(engine: Any, session: CaptureSession, answer: str) -> dict[str, Any]:
    """Run one completed answer through the pinned engine and build
    the content-complete target records (the ledger rows are written
    by the caller together with the answer row)."""
    reviewer: RecordingKeepReviewer = engine.reviewer
    # Per-answer state: clear any earlier answer's call ledger and
    # payloads BEFORE this answer's dispatch (a reused engine must
    # never carry them over).  reset() takes the lock itself.
    reviewer.reset()
    engine.begin_request()
    repaired = engine.repair(answer)
    spans = engine.take_detection_spans()
    details = engine.take_details()
    # The keep-all reviewer accepts nothing: the repaired text is the
    # exact completed original (assert the invariant, never trust it).
    if repaired != answer:
        raise CaptureError("keep-all capture must not edit the original")

    pool: dict[tuple[int, int], dict[str, Any]] = {}
    for row in session.selection_pools:
        for candidate in row:
            pool[(int(candidate["start"]), int(candidate["end"]))] = candidate
    # The presentation-rewritten span list (group anchors replaced by
    # their two proved member spans) is the authoritative alarm set.
    alarm_spans: set[tuple[int, int]] = set(spans or ())
    dispatched = session.dispatched
    group_by_member: dict[str, tuple[int, dict[str, Any]]] = {}
    for ordinal, group in enumerate(session.groups):
        for _step, target_id in enumerate(group["target_ids"]):
            group_by_member[target_id] = (ordinal, group)
    anchor_spans: set[tuple[int, int]] = set()
    for group in session.groups:
        member2 = group["members"][1]
        noun = group["noun"]
        anchor_spans.add((int(member2[0]), int(noun[1])))

    policy = engine.policy
    protection = engine.protection
    # The reviewer's actual call ledger is authoritative (a plan-time
    # preparation may be re-derived or never called, so the prepare
    # hook alone over-counts group members).
    with reviewer.lock:
        actual_calls = [
            [entry["id"] for entry in call["targets"]]
            for call in reviewer.calls
        ]
        payloads = dict(reviewer.payloads)
    # Response-local id -> the preparation that PRODUCED it (last
    # wins: an ordinary target is prepared exactly once; a rebased
    # group member is re-derived on the updated view and its binding
    # is the ORIGINAL plan-time occurrence cited from the group).
    prepared_by_id: dict[str, tuple[int, int, str]] = {}
    for target_id, start, end, slice_text in dispatched:
        prepared_by_id[target_id] = (start, end, slice_text)

    selected_rows: list[dict[str, Any]] = []
    selected_spans: set[tuple[int, int]] = set()
    called_ids: set[str] = set()
    for call_ids in actual_calls:
        for target_id in call_ids:
            called_ids.add(target_id)
            start = end = 0
            slice_text = ""
            group_dependency: dict[str, Any] | None = None
            view_revision = 1
            group_step: int | None = None
            if target_id in group_by_member:
                ordinal, group = group_by_member[target_id]
                step = list(group["target_ids"]).index(target_id)
                group_step = step
                view_revision = 1 if step == 0 else 2
                # The member's ORIGINAL plan-time occurrence is the
                # cited coordinate (a re-derived request used the
                # updated local view; its payload, not its offsets).
                member = group["members"][step]
                start, end = int(member[0]), int(member[1])
                slice_text = member[2]
                noun = group["noun"]
                group_dependency = {
                    "group": ordinal,
                    "member": step,
                    "noun": [int(noun[0]), int(noun[1])],
                    "members": [[int(m[0]), int(m[1])] for m in group["members"]],
                }
            else:
                binding = prepared_by_id.get(target_id)
                if binding is None:
                    raise CaptureError("actual review target has no preparation binding")
                start, end, slice_text = binding
            candidate = pool.get((start, end))
            route = route_from_evidence(candidate["evidence"]) if candidate else "spelling"
            selected_spans.add((start, end))
            selected_rows.append(
                {
                    "start": start,
                    "end": end,
                    "slice": slice_text,
                    "payload": payloads.get(target_id),
                    "route": route,
                    "selection_reason": "selected",
                    "supplemental": False,
                    "group_dependency": group_dependency,
                    "view_revision": view_revision,
                    "group_step": group_step,
                }
            )
    # Plan members whose prepared target was never actually called
    # (a failed first exchange, an unprovable re-derivation):
    # recorded separately, never counted as reviewed.
    for ordinal, group in enumerate(session.groups):
        for step, target_id in enumerate(group["target_ids"]):
            if target_id in called_ids:
                continue
            member = group["members"][step]
            noun = group["noun"]
            selected_rows.append(
                {
                    "start": int(member[0]),
                    "end": int(member[1]),
                    "slice": member[2],
                    "payload": None,
                    "route": "grammar",
                    "selection_reason": "eligible-not-selected:group-member-uncalled",
                    "supplemental": True,
                    "group_dependency": {
                        "group": ordinal,
                        "member": step,
                        "noun": [int(noun[0]), int(noun[1])],
                        "members": [[int(m[0]), int(m[1])] for m in group["members"]],
                    },
                    "view_revision": 1,
                    "group_step": step,
                }
            )

    supplemental_rows: list[dict[str, Any]] = []
    for (start, end) in sorted(alarm_spans):
        if (start, end) in selected_spans or (start, end) in anchor_spans:
            continue
        candidate = pool.get((start, end))
        if candidate is None:
            continue
        suggestions = tuple(
            candidate["evidence"].get("coleslaw_suggestions", ())
        )
        payload = gams_payload(
            answer, start, end, policy, protection, suggestions
        )
        if payload is None:
            reason = "eligible-not-selected:not-preparable"
        else:
            reason = "eligible-not-selected:review-budget"
        supplemental_rows.append(
            {
                "start": start,
                "end": end,
                "slice": answer[start:end],
                "payload": payload,
                "route": route_from_evidence(candidate["evidence"]),
                "selection_reason": reason,
                "supplemental": True,
                "group_dependency": None,
                "view_revision": 1,
                "group_step": None,
            }
        )
    # The proved groups' old adjacent anchors: the two member spans
    # replaced them in the alarm list, so the anchor itself is
    # recorded once as group-replaced (the noun is never re-marked).
    for group_ordinal, group in enumerate(session.groups):
        member2 = group["members"][1]
        noun = group["noun"]
        anchor = (int(member2[0]), int(noun[1]))
        anchor_rows = [
            row for row in supplemental_rows if (row["start"], row["end"]) == anchor
        ]
        if not anchor_rows:
            candidate = pool.get(anchor)
            supplemental_rows.append(
                {
                    "start": anchor[0],
                    "end": anchor[1],
                    "slice": answer[anchor[0] : anchor[1]],
                    "payload": None,
                    "route": route_from_evidence(candidate["evidence"]) if candidate else "grammar",
                    "selection_reason": "eligible-not-selected:group-replaced",
                    "supplemental": True,
                    "group_dependency": {
                        "group": group_ordinal,
                        "member": None,
                        "noun": [int(noun[0]), int(noun[1])],
                        "members": [[int(m[0]), int(m[1])] for m in group["members"]],
                    },
                    "view_revision": 1,
                    "group_step": None,
                }
            )

    rows: list[dict[str, Any]] = sorted(
        selected_rows + supplemental_rows, key=lambda row: (row["start"], row["end"])
    )
    return {
        "rows": rows,
        "detection_spans": [list(span) for span in (spans or ())],
        "details": details,
        "review_calls": len(reviewer.calls),
        "selection_pool_size": sum(len(item) for item in session.selection_pools),
    }


def answer_row(
    task: dict[str, Any],
    backend: str,
    backend_revision: str,
    decoding_profile: str,
    original: str,
    attempt_number: int,
) -> dict[str, Any]:
    """The order 057-a answer ledger row (stable IDs only)."""
    digest = utf8_sha256(original)
    answer_id = stable_id(
        "answer", task["task_id"], backend, backend_revision, decoding_profile, digest
    )
    return {
        "schema": SCHEMA_VERSION,
        "task_id": task["task_id"],
        "answer_id": answer_id,
        "group_id": task["group_id"],
        "split": task["split"],
        "domain": task["domain"],
        "backend": backend,
        "backend_revision": backend_revision,
        "decoding_profile": decoding_profile,
        "original": original,
        "digest": digest,
        "attempt_number": attempt_number,
        "attempt_id": stable_id("attempt", task["task_id"], backend, attempt_number),
    }


def target_row(answer: dict[str, Any], record: dict[str, Any]) -> dict[str, Any]:
    """The order 057-a target ledger row for one captured record."""
    item_id = stable_id(
        "target",
        answer["answer_id"],
        record["start"],
        record["end"],
        record["route"],
        record["view_revision"],
        record["group_step"],
    )
    return {
        "schema": SCHEMA_VERSION,
        "item_id": item_id,
        "answer_id": answer["answer_id"],
        "start": record["start"],
        "end": record["end"],
        "slice": record["slice"],
        "payload": record["payload"],
        "route": record["route"],
        "selection_reason": record["selection_reason"],
        "supplemental": record["supplemental"],
        "group_dependency": record["group_dependency"],
        "view_revision": record["view_revision"],
    }


def write_answer_rows(
    store: LedgerStore,
    tasks_by_id: dict[str, dict[str, Any]],
    items: list[
        tuple[dict[str, Any], dict[str, Any], dict[str, Any]]
    ],
) -> dict[str, int]:
    """Persist one answer row plus its target rows (idempotent).

    ``items`` is a list of (task_row, answer_record, capture_report);
    rows already present in the ledgers are counted, not rewritten.
    Returns content-free counts."""
    counts = {"answers_added": 0, "answers_existing": 0, "targets_added": 0, "targets_existing": 0}
    for task, answer, report in items:
        row = answer_row(
            task,
            answer["backend"],
            answer["backend_revision"],
            answer["decoding_profile"],
            answer["original"],
            answer["attempt_number"],
        )
        if store.answers.get(row["answer_id"]) is not None:
            counts["answers_existing"] += 1
        else:
            store.answers.add(row)
            counts["answers_added"] += 1
        for record in report["rows"]:
            target = target_row(row, record)
            if store.targets.get(target["item_id"]) is not None:
                counts["targets_existing"] += 1
            else:
                store.targets.add(target)
                counts["targets_added"] += 1
    store.write_manifest()
    return counts
