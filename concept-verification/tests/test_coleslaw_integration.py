"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE.

Order 050-a, R4: COLESLAW aggregate-evidence integration through the
ACTUAL runnable chain - real TCP client -> real ConceptProxy (strict
JSON and SSE modes, real admission/intake/setup/capture) -> real
RepairEngine (pinned Pandoc via CONCEPT_PANDOC, real read-only tiny
SQLite corpus, real runtime detection, real acceptance, real composed
validation) -> real GamsReviewer with its real owned transport child ->
real read-only COLESLAW index (synthetic SQLite file) -> fake main
upstream and fake GaMS Chat Completions endpoint, both synthetic
loopback servers OUTSIDE the boundary.  No live model calls:
synthetic text only, fake keys only.

Ordered evidence (primary): one attested agreement pair becomes the
EXACT two-word target with its attested alternatives in the GaMS
``moznosti`` array, one attested close spelling becomes the single-word
target's alternatives, the no-index control keeps the wire byte-shape
with an EMPTY array, explicit true keeps the strict corpus
acceptance gate in force, JSON and SSE delivery agree, a non-space
source gap produces no phrase and zero review calls, and a reviewer
reply containing only the adjective of the agreement pair leaves the
entire phrase unchanged while the neighboring unrelated accepted edit
remains (order 055-a, R3).
"""

from __future__ import annotations

import contextlib
import json
import os
import socket
import sqlite3
import sys
import tempfile
import threading
import unittest
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import coleslaw_index  # noqa: E402
import proxy  # noqa: E402
import review_policy  # noqa: E402
from gams_reviewer import GamsReviewer  # noqa: E402
from tests.test_gams_integration import (  # noqa: E402
    _gams_envelope,
    _main_handler,
    _MainState,
    _sse_completed_event,
)
from tests.test_responses_contract import _json_completed  # noqa: E402
from tests.test_review_batch import (  # noqa: E402
    _contract_body,
    _real_spec,
    _tc_delta,
    _tc_item_done,
    _tc_part_done,
    _tc_raw,
)
from tests.test_scaled_review_integration import (  # noqa: E402
    _hold_until_close,
    _LoopbackServer,
    _post_to_proxy,
    _read_http_request,
    _read_http_response,
    _send_http_response,
)

# Synthetic fixture answer: one attested agreement pair (``novo
# zakon``) and one attested close spelling (``zpisano``); every other
# word is corpus-known so no other legacy suspicion exists.
ANSWER = "To je novo zakon in drugi zpisano zapis."
PHRASE_TARGET = "novo zakon"
PHRASE_REPLACEMENT = "novi zakon"
WORD_TARGET = "zpisano"
WORD_REPLACEMENT = "zapisano"
GAP_ANSWER = "To je novo. zakon zapis."

# Order 056-a group regression fixture: two directly contiguous
# modifiers before one preserved noun; the COLESLAW phrase evidence
# positively supports BOTH modifiers for the SAME anchored noun
# (synthetic public example, exact token offsets below).
GROUP_ANSWER = "To je modrega velikega kuča."
GROUP_LEAD = "modrega"
GROUP_LEAD_REPLACEMENT = "modra"
GROUP_EXACT = "velikega"
GROUP_EXACT_REPLACEMENT = "velika"
GROUP_NOUN_RANGE = (23, 27)


def _corpus_db(root: Path) -> Path:
    """Owned tiny real SQLite corpus: known filler words only (the
    replacement words are deliberately ABSENT so the explicit-true
    strict case has no corpus support to accept on)."""
    db = root / "tiny-coleslaw.sqlite"
    connection = sqlite3.connect(db)
    connection.executescript(
        """
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE unigram (word TEXT PRIMARY KEY, count INTEGER NOT NULL);
        CREATE TABLE bigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
        CREATE TABLE trigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
        CREATE TABLE middle (left_word TEXT, right_word TEXT, middle_word TEXT, count INTEGER,
            PRIMARY KEY(left_word,right_word,middle_word));
        INSERT INTO unigram VALUES
            ('to',100),('je',100),('novo',50),('zakon',50),('in',100),
            ('drugi',50),('zapis',100);
        """
    )
    connection.commit()
    connection.close()
    return db


def _index_db(root: Path, *, with_pair: bool = True) -> Path:
    """Synthetic COLESLAW index: the observed pair (novo/fem) x (zakon/
    masc) has NO supported compatible agreement, so ``.phrase`` offers
    the repeatedly-attested agreeing pair (novi, zakon); ``zpisano``
    is a hapax whose one-insertion form ``zapisano`` is attested in
    several documents.  ``with_pair=False`` removes the agreeing pair
    row (valid abstention control)."""
    # Legacy v1 layout: declared as schema 1, which the v2 reader
    # still accepts (order 051-a).
    db = root / "coleslaw-index.sqlite"
    connection = sqlite3.connect(db)
    connection.executescript(
        f"""
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE word_stats (form TEXT PRIMARY KEY, occurrences INTEGER,
            documents INTEGER, groups INTEGER, upos TEXT, lemma TEXT, cng TEXT);
        CREATE TABLE pair_stats (left_form TEXT, right_form TEXT,
            occurrences INTEGER, documents INTEGER, left_lemma TEXT,
            right_lemma TEXT, cng TEXT);
        INSERT INTO meta VALUES
            ('index_format', '{coleslaw_index.COLESLAW_INDEX_FORMAT}'),
            ('schema_version', '1');
        INSERT INTO word_stats VALUES
            ('novo', 10, 3, 1, 'ADJ', 'nov', 'Case=Nom|Gender=Fem|Number=Sing'),
            ('novi', 50, 10, 1, 'ADJ', 'nov', 'Case=Nom|Gender=Masc|Number=Sing'),
            ('zakon', 60, 12, 1, 'NOUN', 'zakon', 'Case=Nom|Gender=Masc|Number=Sing'),
            ('zpisano', 1, 1, 1, 'VERB', 'zpisati', NULL),
            ('zapisano', 200, 30, 1, 'VERB', 'zapisati', NULL);
        """
    )
    if with_pair:
        connection.execute(
            "INSERT INTO pair_stats VALUES"
            " ('novi','zakon',80,15,'nov','zakon',"
            " 'Case=Nom|Gender=Masc|Number=Sing')"
        )
    connection.commit()
    connection.close()
    return db


def _group_index_db(root: Path) -> Path:
    """Synthetic schema-v2 COLESLAW index for the 056-a group
    regression: the observed pair (velikega/masc) x (kuča/fem) has NO
    supported compatible agreement, and the repeatedly attested pairs
    (velika, kuča) and (modra, kuča) agree with the observed noun -
    so the pure group proof admits the preceding modifier modrega
    next to the anchor's exact modifier velikega.  The matching
    lemma/form rows let the ENABLED grammar route itself prove the
    adjacent alarm (option ``velika kuča``); pattern_stats stays
    empty (a missing pattern is 0, never support)."""
    db = root / "group-index.sqlite"
    connection = sqlite3.connect(db)
    connection.executescript(
        """
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE word_stats (form TEXT PRIMARY KEY, occurrences INTEGER,
            documents INTEGER, groups INTEGER, upos TEXT, lemma TEXT, cng TEXT);
        CREATE TABLE pair_stats (left_form TEXT, right_form TEXT,
            occurrences INTEGER, documents INTEGER, left_lemma TEXT,
            right_lemma TEXT, cng TEXT);
        CREATE TABLE lemma_forms (form TEXT, lemma TEXT, upos TEXT,
            "case" TEXT, gender TEXT, number TEXT, verbform TEXT,
            degree TEXT, occurrences INTEGER, documents INTEGER);
        CREATE TABLE pattern_stats (left_upos TEXT, left_case TEXT,
            left_gender TEXT, left_number TEXT, left_verbform TEXT,
            right_upos TEXT, right_case TEXT, right_gender TEXT,
            right_number TEXT, right_verbform TEXT, occurrences INTEGER);
        INSERT INTO meta VALUES
            ('index_format', 'coleslaw-index'),
            ('schema_version', '2');
        INSERT INTO word_stats VALUES
            ('kuča', 60, 12, 1, 'NOUN', 'kuča', 'Case=Nom|Gender=Fem|Number=Sing'),
            ('modrega', 8, 3, 1, 'ADJ', 'moder', 'Case=Gen|Gender=Masc|Number=Sing'),
            ('velikega', 10, 3, 1, 'ADJ', 'velik', 'Case=Gen|Gender=Masc|Number=Sing');
        INSERT INTO pair_stats VALUES
            ('velika', 'kuča', 80, 15, 'velik', 'kuča',
                'Case=Nom|Gender=Fem|Number=Sing'),
            ('modra', 'kuča', 40, 8, 'moder', 'kuča',
                'Case=Nom|Gender=Fem|Number=Sing');
        INSERT INTO lemma_forms VALUES
            ('velikega', 'velik', 'ADJ', 'Gen', 'Masc', 'Sing', NULL, 'Pos', 10, 3),
            ('velika', 'velik', 'ADJ', 'Nom', 'Fem', 'Sing', NULL, 'Pos', 50, 10),
            ('modrega', 'moder', 'ADJ', 'Gen', 'Masc', 'Sing', NULL, 'Pos', 8, 3),
            ('modra', 'moder', 'ADJ', 'Nom', 'Fem', 'Sing', NULL, 'Pos', 40, 8),
            ('kuča', 'kuča', 'NOUN', 'Nom', 'Fem', 'Sing', NULL, NULL, 60, 12);
        """
    )
    connection.commit()
    connection.close()
    return db


class _ColeslawHarness:
    """One real ConceptProxy (strict mode) with the REAL RepairEngine
    (real coleslaw index or None), the REAL GamsReviewer pointed at the
    dynamic fake GaMS Chat Completions endpoint, and the answer bound
    to the fake main upstream - both fakes outside the boundary."""

    def __init__(
        self,
        answer: str,
        *,
        index_path: Path | None,
        gams_payloads: list[bytes],
        policy: review_policy.ReviewPolicy,
        stream: bool = False,
        grammar: bool = False,
    ) -> None:
        # ``grammar`` (order 056-a) enables the opt-in grammar route on
        # the SAME validated read-only index (schema v2 only); the
        # default False keeps every pre-056-a harness construction
        # byte-identical.
        if grammar and index_path is None:
            raise ValueError("grammar requires an index")
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.db = _corpus_db(root)
        self.index: object | None = (
            coleslaw_index.ColeslawIndex(index_path) if index_path is not None else None
        )
        if stream:
            completed = _json_completed(answer)
            payload = _tc_raw(
                _tc_delta("m", answer),
                _tc_part_done(text=answer),
                _tc_item_done(parts=[{"type": "output_text", "text": answer}]),
                _sse_completed_event(json.loads(completed.decode("utf-8"))),
            )
            content_type = "text/event-stream"
        else:
            payload, content_type = _json_completed(answer), "application/json"
        self.gams_requests: list[dict[str, object]] = []
        self.gams_calls = threading.Event()
        self.gams_payloads = gams_payloads
        self.gams_index = 0
        self.released = threading.Event()
        self.main_requests: list[dict[str, object]] = []
        self.main_state = _MainState(payload, content_type)
        self.main_server = _LoopbackServer(
            "main-upstream", _main_handler(self.main_requests, self.main_state)
        )
        self.gams_server = _LoopbackServer("gams-endpoint", self._gams_handle)
        self.main_server.start()
        self.gams_server.start()
        self.policy = policy
        self.reviewer = GamsReviewer(
            f"http://127.0.0.1:{self.gams_server.port}/v1",
            "gams-12b",
            api_key="fake-gams-key",
            policy=policy,
        )
        engine = proxy.RepairEngine(
            self.db,
            self.reviewer,
            pandoc=_real_spec(),
            policy=policy,
            gams_edge_trim=True,
            coleslaw=self.index,
            grammar=self.index if grammar else None,
        )
        self.proxy_server = proxy.ConceptProxy(
            ("127.0.0.1", 0),
            f"http://127.0.0.1:{self.main_server.port}",
            engine,
        )
        self.thread = threading.Thread(
            target=self.proxy_server.serve_forever, name="proxy-serve", daemon=False
        )
        self.thread.start()

    def _gams_handle(self, client: socket.socket) -> None:
        line, headers, body = _read_http_request(client)
        self.gams_requests.append({"line": line, "headers": headers, "body": body})
        index = min(self.gams_index, len(self.gams_payloads) - 1)
        self.gams_index += 1
        self.gams_calls.set()
        _send_http_response(client, self.gams_payloads[index], "application/json")
        _hold_until_close(client, self.released)

    def wait_gams_calls(self, count: int) -> bool:
        for _ in range(count):
            self.gams_calls.wait(15.0)
            while len(self.gams_requests) < count:
                self.gams_calls.wait(15.0)
        return len(self.gams_requests) >= count

    def _inner(self, record: dict[str, object]) -> tuple[list[str], dict[str, object]]:
        body = json.loads(bytes(record["body"]).decode("utf-8"))
        message = body["messages"][0]
        pairs = json.loads(message["content"], object_pairs_hook=lambda p: p)
        return [key for key, _ in pairs], dict(pairs)


    def exchange(self, stream: bool) -> tuple[int, dict[str, str], bytes]:
        client = socket.create_connection(
            ("127.0.0.1", self.proxy_server.server_port), timeout=30
        )
        try:
            _post_to_proxy(client, _contract_body(stream))
            return _read_http_response(client)
        finally:
            client.close()

    def close(self) -> None:
        self.main_state.released.set()
        self.released.set()
        with contextlib.suppress(Exception):
            self.proxy_server.shutdown()
        with contextlib.suppress(Exception):
            self.proxy_server.server_close()
        for server in (self.main_server, self.gams_server):
            with contextlib.suppress(Exception):
                server.close()
        self.thread.join(8.0)
        self.temp.cleanup()


class ColeslawIntegrationTests(unittest.TestCase):
    """Real-chain COLESLAW regressions (order 050-a, R4)."""

    def setUp(self) -> None:
        configured = os.environ.get("CONCEPT_PANDOC", "").strip()
        if not configured:
            raise unittest.SkipTest("qualified CONCEPT_PANDOC not configured")
        self.harness: _ColeslawHarness | None = None

    def tearDown(self) -> None:
        if self.harness is not None:
            self.harness.close()

    @staticmethod
    def _answer_text(body: bytes) -> str:
        envelope = json.loads(body.decode("utf-8"))
        return envelope["output"][0]["content"][0]["text"]

    def _inner(self, harness: _ColeslawHarness, record: dict[str, object]) -> dict[str, object]:
        keys, inner = harness._inner(record)
        # Inner keys in the exact order pred, izraz, za, moznosti.
        self.assertEqual(keys, ["pred", "izraz", "za", "moznosti"])
        return inner

    def _policy(self, **overrides: object) -> review_policy.ReviewPolicy:
        # characters_per_call=32 keeps B=2 on the 40-code-point
        # fixture (two one-target GaMS calls), the shipped defaults
        # otherwise.
        base = replace(review_policy.DEFAULT_POLICY, characters_per_call=32)
        return replace(base, **overrides)  # type: ignore[arg-type]

    def test_attested_phrase_and_word_alternatives_reach_the_wire(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            index_path = _index_db(Path(temp))
            self.harness = _ColeslawHarness(
                ANSWER,
                index_path=index_path,
                gams_payloads=[
                    _gams_envelope(PHRASE_REPLACEMENT),
                    _gams_envelope(WORD_REPLACEMENT),
                ],
                policy=self._policy(),
            )
            status, _headers, body = self.harness.exchange(stream=False)
            self.assertEqual(status, 200)
            repaired = self._answer_text(body)
            self.assertEqual(
                repaired,
                "To je novi zakon in drugi zapisano zapis.",
            )
            self.assertTrue(self.harness.wait_gams_calls(2))
            self.assertEqual(len(self.harness.gams_requests), 2)
            # Source order: the phrase target first, the single-word
            # target second - each with its bounded attested
            # alternatives and nothing else on the wire.
            phrase_inner = self._inner(self.harness, self.harness.gams_requests[0])
            self.assertEqual(phrase_inner["izraz"], PHRASE_TARGET)
            self.assertEqual(phrase_inner["moznosti"], [PHRASE_REPLACEMENT])
            word_inner = self._inner(self.harness, self.harness.gams_requests[1])
            self.assertEqual(word_inner["izraz"], WORD_TARGET)
            self.assertEqual(word_inner["moznosti"], [WORD_REPLACEMENT])
            for inner in (phrase_inner, word_inner):
                self.assertIsInstance(inner["pred"], str)
                self.assertIsInstance(inner["za"], str)
            # No reviewer instruction text anywhere on the wire.
            for record in self.harness.gams_requests:
                self.assertNotIn("naravna izbira", bytes(record["body"]).decode("utf-8"))
            # The forwarded main request is untouched.
            self.assertEqual(len(self.harness.main_requests), 1)

    def test_no_index_control_keeps_wire_shape_with_empty_array(self) -> None:
        self.harness = _ColeslawHarness(
            ANSWER,
            index_path=None,
            gams_payloads=[_gams_envelope(WORD_REPLACEMENT)],
            policy=self._policy(),
        )
        status, _headers, body = self.harness.exchange(stream=False)
        self.assertEqual(status, 200)
        repaired = self._answer_text(body)
        # Only the legacy single is targeted; the agreement pair is
        # untouched and the wire array stays empty.
        self.assertEqual(repaired, "To je novo zakon in drugi zapisano zapis.")
        self.assertTrue(self.harness.wait_gams_calls(1))
        self.assertEqual(len(self.harness.gams_requests), 1)
        inner = self._inner(self.harness, self.harness.gams_requests[0])
        self.assertEqual(inner["izraz"], WORD_TARGET)
        self.assertEqual(inner["moznosti"], [])

    def test_explicit_true_keeps_strict_acceptance_gate(self) -> None:
        # The corpus has NO support for either replacement (neither
        # "novi"/"novi zakon" nor "zapisano" rows): under the
        # operator-explicit strict mode BOTH structurally safe
        # proposals are rejected at acceptance and the completed
        # original is delivered with empty edits.
        with tempfile.TemporaryDirectory() as temp:
            index_path = _index_db(Path(temp))
            self.harness = _ColeslawHarness(
                ANSWER,
                index_path=index_path,
                gams_payloads=[
                    _gams_envelope(PHRASE_REPLACEMENT),
                    _gams_envelope(WORD_REPLACEMENT),
                ],
                policy=self._policy(post_llm_verification=True),
            )
            status, _headers, body = self.harness.exchange(stream=False)
            self.assertEqual(status, 200)
            self.assertEqual(self._answer_text(body), ANSWER)
            details = json.loads(body.decode("utf-8"))["llm_language_repair"]
            self.assertEqual(details["edits"], [])
            self.assertTrue(self.harness.wait_gams_calls(2))
            self.assertEqual(len(self.harness.gams_requests), 2)

    def test_adjective_only_fragment_leaves_phrase_keeps_neighbor_edit(self) -> None:
        # Order 055-a, R3: the reviewer proposes only the adjective
        # of the proved agreement pair for the phrase target - the
        # corrected surface "novi" (a valid pair member only inside
        # the full pair) and the uncorrected surface "novo".  A
        # proper one-token fragment of the two-token target must
        # leave the ENTIRE phrase byte-identical to the original,
        # while the neighboring unrelated accepted edit
        # (zpisano -> zapisano) remains delivered.
        for fragment in ("novi", "novo"):
            with tempfile.TemporaryDirectory() as temp:
                index_path = _index_db(Path(temp))
                harness = _ColeslawHarness(
                    ANSWER,
                    index_path=index_path,
                    gams_payloads=[
                        _gams_envelope(fragment),
                        _gams_envelope(WORD_REPLACEMENT),
                    ],
                    policy=self._policy(),
                )
                self.harness = harness
                try:
                    status, _headers, body = harness.exchange(stream=False)
                    self.assertEqual(status, 200)
                    # The phrase span is untouched; only the word
                    # edit is applied to the exact original.
                    self.assertEqual(
                        self._answer_text(body),
                        "To je novo zakon in drugi zapisano zapis.",
                    )
                    details = json.loads(body.decode("utf-8"))["llm_language_repair"]
                    self.assertEqual(
                        [edit["replacement"] for edit in details["edits"]],
                        [WORD_REPLACEMENT],
                    )
                    self.assertTrue(harness.wait_gams_calls(2))
                    self.assertEqual(len(harness.gams_requests), 2)
                    # The wire still carries the full attested pair
                    # (and only it) for the phrase target, and the
                    # attested close spelling for the word target.
                    phrase_inner = self._inner(harness, harness.gams_requests[0])
                    self.assertEqual(phrase_inner["izraz"], PHRASE_TARGET)
                    self.assertEqual(phrase_inner["moznosti"], [PHRASE_REPLACEMENT])
                    word_inner = self._inner(harness, harness.gams_requests[1])
                    self.assertEqual(word_inner["izraz"], WORD_TARGET)
                    self.assertEqual(word_inner["moznosti"], [WORD_REPLACEMENT])
                finally:
                    harness.close()
                    self.harness = None

    def test_group_members_reviewed_sequentially_keep_noun_original_ranges(self) -> None:
        # Order 056-a, on the ENABLED grammar route (schema-v2
        # synthetic index, grammar=self.index): a proven
        # two-modifier fixed-noun group is ONE work item reviewed
        # sequentially over the normal HTTP route: one exact original
        # member at a time in source order over the existing
        # single-target wire shape, the SECOND request observing the
        # approved first edit in its updated context, the anchored
        # noun preserved, and the metadata ranges the exact ORIGINAL
        # coordinates.
        with tempfile.TemporaryDirectory() as temp:
            index_path = _group_index_db(Path(temp))
            self.harness = _ColeslawHarness(
                GROUP_ANSWER,
                index_path=index_path,
                gams_payloads=[
                    _gams_envelope(GROUP_LEAD_REPLACEMENT),
                    _gams_envelope(GROUP_EXACT_REPLACEMENT),
                ],
                # B = ceil(29 / 16) = 2: exactly the group's full
                # potential calls against the length-scaled allowance.
                policy=self._policy(characters_per_call=16),
                grammar=True,
            )
            status, _headers, body = self.harness.exchange(stream=False)
            self.assertEqual(status, 200)
            # Both modifiers corrected, the anchored noun preserved.
            self.assertEqual(self._answer_text(body), "To je modra velika kuča.")
            details = json.loads(body.decode("utf-8"))["llm_language_repair"]
            self.assertEqual(details["original_text"], GROUP_ANSWER)
            # Exact ORIGINAL-coordinate edit ranges (never rebased),
            # one per group member in source order.
            self.assertEqual(
                [
                    (
                        edit["original_start"],
                        edit["original_end"],
                        edit["replacement"],
                    )
                    for edit in details["edits"]
                ],
                [
                    (6, 13, GROUP_LEAD_REPLACEMENT),
                    (14, 22, GROUP_EXACT_REPLACEMENT),
                ],
            )
            # No edit touches the preserved noun's original range.
            for edit in details["edits"]:
                self.assertNotIn(
                    (edit["original_start"], edit["original_end"]),
                    [GROUP_NOUN_RANGE],
                )
            self.assertTrue(self.harness.wait_gams_calls(2))
            self.assertEqual(len(self.harness.gams_requests), 2)
            self.assertEqual(len(self.harness.main_requests), 1)
            # Source order: the lead member first with its bounded
            # same-noun options (the ORIGINAL local view), then the
            # exact member.
            lead_inner = self._inner(self.harness, self.harness.gams_requests[0])
            self.assertEqual(lead_inner["izraz"], GROUP_LEAD)
            self.assertEqual(lead_inner["moznosti"], [GROUP_LEAD_REPLACEMENT])
            self.assertIn(GROUP_EXACT, str(lead_inner["za"]))
            exact_inner = self._inner(self.harness, self.harness.gams_requests[1])
            self.assertEqual(exact_inner["izraz"], GROUP_EXACT)
            self.assertEqual(exact_inner["moznosti"], [GROUP_EXACT_REPLACEMENT])
            # The second request sees the approved first edit in its
            # context, never the stale original.
            self.assertIn(GROUP_LEAD_REPLACEMENT, str(exact_inner["pred"]))
            self.assertNotIn(GROUP_LEAD, str(exact_inner["pred"]))

    def test_sse_delivery_matches_json(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            index_path = _index_db(Path(temp))
            self.harness = _ColeslawHarness(
                ANSWER,
                index_path=index_path,
                gams_payloads=[
                    _gams_envelope(PHRASE_REPLACEMENT),
                    _gams_envelope(WORD_REPLACEMENT),
                ],
                policy=self._policy(),
                stream=True,
            )
            status, _headers, body = self.harness.exchange(stream=True)
            self.assertEqual(status, 200)
            repaired = "To je novi zakon in drugi zapisano zapis."
            # The delivered content (delta and completed output) carries
            # the repaired text; the repair metadata quotes the
            # ORIGINAL in original_text only.
            for line in body.decode("utf-8").splitlines():
                if line.startswith("data: ") and line.startswith(
                    'data: {"type":"response.output_text.delta"'
                ):
                    event = json.loads(line[len("data: "):])
                    self.assertEqual(event["delta"], repaired)
                if line.startswith("data: ") and '"response.completed"' in line:
                    completed = json.loads(line[len("data: "):])
                    response = completed["response"]
                    content = response["output"][0]["content"][0]
                    self.assertEqual(content["text"], repaired)
                    details = response["llm_language_repair"]
                    self.assertEqual(details["original_text"], ANSWER)
                    self.assertEqual(
                        [edit["replacement"] for edit in details["edits"]],
                        [PHRASE_REPLACEMENT, WORD_REPLACEMENT],
                    )
            self.assertTrue(self.harness.wait_gams_calls(2))
            phrase_inner = self._inner(self.harness, self.harness.gams_requests[0])
            self.assertEqual(phrase_inner["izraz"], PHRASE_TARGET)
            self.assertEqual(phrase_inner["moznosti"], [PHRASE_REPLACEMENT])

    def test_non_space_gap_produces_no_phrase_and_zero_calls(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            index_path = _index_db(Path(temp))
            self.harness = _ColeslawHarness(
                GAP_ANSWER,
                index_path=index_path,
                gams_payloads=[_gams_envelope(PHRASE_REPLACEMENT)],
                policy=self._policy(),
            )
            status, _headers, body = self.harness.exchange(stream=False)
            self.assertEqual(status, 200)
            self.assertEqual(self._answer_text(body), GAP_ANSWER)
            self.assertEqual(self.harness.gams_requests, [])
            self.assertEqual(len(self.harness.main_requests), 1)


if __name__ == "__main__":
    unittest.main()
