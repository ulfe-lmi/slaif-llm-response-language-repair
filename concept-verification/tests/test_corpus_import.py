"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE.

Order 055-a, R1/R2 (importer scope): the explicit unigram ingestion
profiles through the ACTUAL prepare path on synthetic pinned-identity
archives.  The public fixtures assert the format contract (width,
strict CRLF, header/marker identity, integer validation, per-profile
finite row limit, explicit casing policy, aggregation, provenance,
atomicity, self-source and overflow guards); the real pinned-archive
builds are qualified at private operator paths, never committed.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import sqlite3
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config  # noqa: E402
from config import (  # noqa: E402
    BIGRAM_MEMBER,
    TRIGRAM_MEMBER,
    UNIGRAM_PROFILE_FULL,
    UNIGRAM_PROFILE_LEGACY,
    WORDS_ENTIRE_MEMBER,
    WORDS_MEMBER,
)

import corpus  # noqa: E402


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _member(preamble: int, header: bytes, marker: bytes, rows: list[bytes]) -> bytes:
    body = b"".join(
        f"preamble-line-{index:02d}\r\n".encode() for index in range(preamble)
    )
    return body + header + marker + b"".join(rows)


WORDS_HEADER = b"form\tlemma\tupos\textra\tcount\r\n"
WORDS_MARKER = b"m1\tm2\tm3\tm4\tm5\t\r\n"
NGRAM_HEADER = b"phrase\tcount\r\n"
NGRAM_MARKER = b"m1\tm2\t\r\n"


def _row(form: str, count: str, *, fields: int = 5) -> bytes:
    cols = [form.encode()] + [b"x"] * (fields - 2) + [count.encode()]
    return b"\t".join(cols) + b"\r\n"


def _zip_bytes(members: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def _spec(name: str, blob: bytes, members: tuple[str, ...],
          header: bytes, width: int, marker: bytes) -> config.ArchiveSpec:
    return config.ArchiveSpec(
        name,
        len(blob),
        hashlib.md5(blob, usedforsecurity=False).hexdigest(),
        _sha(blob),
        members,
        _sha(header),
        width,
        _sha(marker),
    )


def _words_members(short_rows: list[bytes], entire_rows: list[bytes]) -> bytes:
    return _zip_bytes(
        {
            WORDS_MEMBER: _member(14, WORDS_HEADER, WORDS_MARKER, short_rows),
            WORDS_ENTIRE_MEMBER: _member(14, WORDS_HEADER, WORDS_MARKER, entire_rows),
        }
    )


def _ngrams_members(
    bi_rows: list[bytes], tri_rows: list[bytes]
) -> bytes:
    return _zip_bytes(
        {
            BIGRAM_MEMBER: _member(14, NGRAM_HEADER, NGRAM_MARKER, bi_rows),
            TRIGRAM_MEMBER: _member(14, NGRAM_HEADER, NGRAM_MARKER, tri_rows),
        }
    )


def _bi(phrase: str, count: str) -> bytes:
    return f"{phrase}\t{count}\r\n".encode()


def _tri(phrase: str, count: str) -> bytes:
    return f"{phrase}\t{count}\r\n".encode()


class ImporterFixture(unittest.TestCase):
    """Owns the synthetic archives and patches ONLY the importer's
    module-level spec/profile bindings (restore guaranteed)."""

    SHORT_ROWS: list[bytes] = [
        _row("alpha", "5"),
        _row("beta", "3"),
        _row("alpha", "7"),
    ]
    ENTIRE_ROWS: list[bytes] = [
        _row("Alpha", "5"),
        _row("beta", "3"),
        _row("alpha", "7"),
    ]
    BI_ROWS: list[bytes] = [_bi("je tako", "20")]
    TRI_ROWS: list[bytes] = [_tri("je tako zapisano", "20")]

    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        root = Path(self._temp.name)
        self.workdir = root / "work"
        self.workdir.mkdir()
        words_blob = _words_members(self.SHORT_ROWS, self.ENTIRE_ROWS)
        ngrams_blob = _ngrams_members(self.BI_ROWS, self.TRI_ROWS)
        self.words_path = self.workdir / "words.zip"
        self.ngrams_path = self.workdir / "ngrams.zip"
        self.words_path.write_bytes(words_blob)
        self.ngrams_path.write_bytes(ngrams_blob)
        self.words_spec = _spec(
            "synthetic-words",
            words_blob,
            (WORDS_MEMBER, WORDS_ENTIRE_MEMBER),
            WORDS_HEADER,
            5,
            WORDS_MARKER,
        )
        self.ngrams_spec = _spec(
            "synthetic-ngrams",
            ngrams_blob,
            (BIGRAM_MEMBER, TRIGRAM_MEMBER),
            NGRAM_HEADER,
            2,
            NGRAM_MARKER,
        )
        self.profiles = {
            UNIGRAM_PROFILE_LEGACY: corpus._UnigramProfile(
                self.words_spec, WORDS_MEMBER, 2_000_000, "lower", None, False
            ),
            UNIGRAM_PROFILE_FULL: corpus._UnigramProfile(
                self.words_spec, WORDS_ENTIRE_MEMBER, 2_000_000, "casefold",
                1_000_000_000, True,
            ),
        }
        self._short: list[bytes] = list(self.SHORT_ROWS)
        self._entire: list[bytes] = list(self.ENTIRE_ROWS)
        self._patches = [
            mock.patch.object(corpus, "NGRAMS", self.ngrams_spec),
            mock.patch.object(corpus, "_UNIGRAM_PROFILES", self.profiles),
        ]
        for patch in self._patches:
            patch.start()

    def tearDown(self) -> None:
        for patch in reversed(self._patches):
            patch.stop()
        self._temp.cleanup()

    def _output(self, name: str = "index.sqlite") -> Path:
        return self.workdir / name

    def _prepare(self, profile: str = UNIGRAM_PROFILE_LEGACY,
                 output: Path | None = None) -> dict[str, object]:
        return corpus.prepare(
            self.words_path,
            self.ngrams_path,
            output or self._output(),
            unigram_profile=profile,
        )

    def _replaced_short(self, rows: list[bytes]):
        return self._replaced_words(WORDS_MEMBER, rows)

    def _replaced_entire(self, rows: list[bytes]):
        return self._replaced_words(WORDS_ENTIRE_MEMBER, rows)

    def _replaced_words(self, member: str, rows: list[bytes]):
        from dataclasses import replace

        short = rows if member == WORDS_MEMBER else self._short
        entire = rows if member == WORDS_ENTIRE_MEMBER else self._entire
        blob = _words_members(short, entire)
        self.words_path.write_bytes(blob)
        spec = _spec(
            "synthetic-words",
            blob,
            (WORDS_MEMBER, WORDS_ENTIRE_MEMBER),
            WORDS_HEADER,
            5,
            WORDS_MARKER,
        )
        profiles = {
            UNIGRAM_PROFILE_LEGACY: replace(
                self.profiles[UNIGRAM_PROFILE_LEGACY], spec=spec
            ),
            UNIGRAM_PROFILE_FULL: replace(
                self.profiles[UNIGRAM_PROFILE_FULL], spec=spec
            ),
        }
        self._short, self._entire = short, entire
        return mock.patch.multiple(
            corpus,
            NGRAMS=self.ngrams_spec,
            _UNIGRAM_PROFILES=profiles,
        )


    @staticmethod
    def _meta(db: Path) -> dict[str, str]:
        connection = sqlite3.connect(db)
        try:
            return dict(
                connection.execute("SELECT key, value FROM meta").fetchall()
            )
        finally:
            connection.close()

    @staticmethod
    def _unigrams(db: Path) -> dict[str, int]:
        connection = sqlite3.connect(db)
        try:
            return dict(
                connection.execute(
                    "SELECT word, count FROM unigram ORDER BY word"
                ).fetchall()
            )
        finally:
            connection.close()


class LegacyProfileTests(ImporterFixture):
    """The legacy default keeps the historical exact behavior."""

    def test_legacy_counts_aggregation_and_meta(self) -> None:
        result = self._prepare(UNIGRAM_PROFILE_LEGACY)
        db = Path(cast_str(result["output"]))
        self.assertEqual(self._unigrams(db), {"alpha": 12, "beta": 3})
        meta = self._meta(db)
        self.assertEqual(
            set(meta),
            {
                "words_archive_sha256",
                "ngrams_archive_sha256",
                "words_member",
                "bigram_member",
                "trigram_member",
                "unigram_absence",
                "ngram_absence",
                "ngram_cutoff",
            },
        )
        self.assertEqual(meta["words_member"], WORDS_MEMBER)
        self.assertEqual(meta["unigram_absence"], "UNAVAILABLE")
        self.assertEqual(
            result,
            {
                "output": str(db),
                "words": WORDS_MEMBER,
                "ngrams": [BIGRAM_MEMBER, TRIGRAM_MEMBER],
            },
        )

    def test_legacy_requires_already_lowercase_forms(self) -> None:
        self.profiles[UNIGRAM_PROFILE_LEGACY] = corpus._UnigramProfile(
            self.words_spec,
            WORDS_MEMBER,
            2_000_000,
            "lower",
            None,
            False,
        )
        with (
            self._replaced_short([_row("Alpha", "5")]),
            self.assertRaises(corpus.CorpusError) as caught,
        ):
            self._prepare(UNIGRAM_PROFILE_LEGACY)
        self.assertIn("invalid lowercase unigram form", str(caught.exception))

    def test_legacy_row_limit_is_the_profile_bound(self) -> None:
        self.profiles[UNIGRAM_PROFILE_LEGACY] = corpus._UnigramProfile(
            self.words_spec, WORDS_MEMBER, 2, "lower", None, False
        )
        # exactly at the cap: accepted
        with self._replaced_short(self.SHORT_ROWS[:2]):
            self._prepare(UNIGRAM_PROFILE_LEGACY)
        # one row beyond the cap: the finite bound refuses
        with (
            self._replaced_short(self.SHORT_ROWS),
            self.assertRaises(corpus.CorpusError) as caught,
        ):
            self._prepare(UNIGRAM_PROFILE_LEGACY)
        self.assertIn("member row limit exceeded", str(caught.exception))

    def test_cli_legacy_output_shape_unchanged(self) -> None:
        out = self._output("cli.sqlite")
        stream = io.StringIO()
        with mock.patch.object(
            sys, "stdout", stream
        ), mock.patch.object(
            sys,
            "argv",
            [
                "corpus.py",
                "prepare",
                "--words-archive",
                str(self.words_path),
                "--ngrams-archive",
                str(self.ngrams_path),
                "--output",
                str(out),
            ],
        ):
            corpus.main(sys.argv[1:])
        payload = json.loads(stream.getvalue())
        self.assertEqual(
            set(payload), {"output", "words", "ngrams"}
        )
        self.assertEqual(payload["words"], WORDS_MEMBER)
        self.assertTrue(out.exists())

class FullProfileTests(ImporterFixture):
    """The explicit full profile: casefold keys, own bounds, extras."""

    def test_full_casefold_keys_and_summed_counts(self) -> None:
        result = self._prepare(UNIGRAM_PROFILE_FULL)
        db = Path(cast_str(result["output"]))
        # "Alpha" and "alpha" are ONE casefolded key; counts summed
        self.assertEqual(self._unigrams(db), {"alpha": 12, "beta": 3})
        meta = self._meta(db)
        self.assertEqual(meta["unigram_profile"], UNIGRAM_PROFILE_FULL)
        self.assertEqual(meta["unigram_normalization"], "casefold")
        self.assertEqual(meta["unigram_rows"], "3")
        self.assertEqual(meta["unigram_distinct"], "2")
        self.assertEqual(meta["words_member"], WORDS_ENTIRE_MEMBER)
        self.assertEqual(
            set(result), {"output", "words", "ngrams", "unigram_profile"}
        )

    def test_full_casefold_differs_from_lower(self) -> None:
        # 'ß' lowercases to itself but casefolds to 'ss': the key MUST
        # be the casefolded form (the runtime query space).
        with self._replaced_entire([_row("ß", "4"), _row("ss", "1")]):
            result = self._prepare(UNIGRAM_PROFILE_FULL)
        db = Path(cast_str(result["output"]))
        self.assertEqual(self._unigrams(db), {"ss": 5})

    def test_full_member_size_bound(self) -> None:
        self.profiles[UNIGRAM_PROFILE_FULL] = corpus._UnigramProfile(
            self.words_spec, WORDS_ENTIRE_MEMBER, 2_000_000, "casefold", 10, True
        )
        with self.assertRaises(corpus.CorpusError) as caught:
            self._prepare(UNIGRAM_PROFILE_FULL)
        self.assertIn("finite size bound", str(caught.exception))

    def test_full_row_limit_boundaries(self) -> None:
        self.profiles[UNIGRAM_PROFILE_FULL] = corpus._UnigramProfile(
            self.words_spec, WORDS_ENTIRE_MEMBER, 2, "casefold", 1_000_000_000, True
        )
        with self._replaced_entire(self.ENTIRE_ROWS[:2]):
            self._prepare(UNIGRAM_PROFILE_FULL)
        with (
            self._replaced_entire(self.ENTIRE_ROWS),
            self.assertRaises(corpus.CorpusError) as caught,
        ):
            self._prepare(UNIGRAM_PROFILE_FULL)
        self.assertIn("member row limit exceeded", str(caught.exception))

    def test_full_rejects_invalid_rows(self) -> None:
        cases = {
            "bad width": [b"alpha\t5\r\n"],
            "missing CRLF": [_row("alpha", "5").replace(b"\r\n", b"\n")],
            "duplicate marker": [WORDS_MARKER],
            "non-integer count": [_row("alpha", "x")],
            "negative count": [_row("alpha", "-1")],
            "empty form": [_row("", "5")],
            "whitespace form": [_row("a b", "5")],
            "nul field": [b"al\x00pha\tx\ty\tz\t5\r\n"],
        }
        for label, rows in cases.items():
            with (
                self.subTest(label),
                self._replaced_entire(rows),
                self.assertRaises(corpus.CorpusError),
            ):
                self._prepare(UNIGRAM_PROFILE_FULL)

    def test_full_overlong_row_is_bounded(self) -> None:
        long_row = _row("a" * 40, "5")
        with (
            self._replaced_entire([long_row]),
            mock.patch.object(corpus, "UNIGRAM_ROW_MAX_BYTES", 32),
            self.assertRaises(corpus.CorpusError) as caught,
        ):
            self._prepare(UNIGRAM_PROFILE_FULL)
        self.assertIn("bounded CRLF", str(caught.exception))

    def test_atomic_failure_leaves_preexisting_output_untouched(self) -> None:
        db = self._output()
        seed = b"sentinel-bytes"
        db.write_bytes(seed)
        with (
            self._replaced_entire([_row("alpha", "5"), b"broken\r\n"]),
            self.assertRaises(corpus.CorpusError),
        ):
            self._prepare(UNIGRAM_PROFILE_FULL)
        self.assertEqual(db.read_bytes(), seed)
        self.assertEqual(list(self.workdir.glob(".index.sqlite.*")), [])

    def test_atomic_success_publishes_and_cleans(self) -> None:
        result = self._prepare(UNIGRAM_PROFILE_FULL)
        db = Path(cast_str(result["output"]))
        self.assertTrue(db.exists() and not db.is_symlink())
        self.assertEqual(list(self.workdir.glob("*.prepare-tmp*")), [])
        # n-gram pipeline identity is preserved in the full build
        connection = sqlite3.connect(db)
        try:
            self.assertEqual(
                connection.execute(
                    "SELECT phrase, count FROM bigram"
                ).fetchall(),
                [("je tako", 20)],
            )
            self.assertEqual(
                connection.execute(
                    "SELECT left_word, right_word, middle_word, count "
                    "FROM middle"
                ).fetchall(),
                [("je", "zapisano", "tako", 20)],
            )
        finally:
            connection.close()

    def test_symlink_output_refused_even_when_dangling(self) -> None:
        target = self.workdir / "nowhere.sqlite"
        link = self.workdir / "linked.sqlite"
        link.symlink_to(target)  # dangling
        with self.assertRaises(corpus.CorpusError) as caught:
            self._prepare(UNIGRAM_PROFILE_FULL, output=link)
        self.assertIn("symlink", str(caught.exception))
        self.assertFalse(target.exists())

    def test_output_equal_to_input_archive_refused(self) -> None:
        before = self.words_path.read_bytes()
        with self.assertRaises(corpus.CorpusError) as caught:
            self._prepare(UNIGRAM_PROFILE_FULL, output=self.words_path)
        self.assertIn("input archive", str(caught.exception))
        self.assertEqual(self.words_path.read_bytes(), before)

    def test_self_source_helper_path_and_inode(self) -> None:
        real = self.workdir / "real.bin"
        real.write_bytes(b"data")
        other = self.workdir / "other.bin"
        other.write_bytes(b"data")
        # equal resolved path (through a symlink to the same file)
        alias = self.workdir / "alias.bin"
        alias.symlink_to(real)
        self.assertTrue(corpus._is_self_source(alias, real))
        self.assertTrue(corpus._is_self_source(real, alias))
        # same (device, inode) via hard link
        twin = self.workdir / "twin.bin"
        os.link(real, twin)
        self.assertTrue(corpus._is_self_source(twin, real))
        # distinct files: never the self source
        self.assertFalse(corpus._is_self_source(other, real))
        # nonexistent output: only the resolved-path comparison applies
        self.assertFalse(
            corpus._is_self_source(self.workdir / "nope.sqlite", real)
        )

    def test_overflowing_total_fails_cleanly(self) -> None:
        rows = [
            _row("alpha", str(2**63 - 1)),
            _row("alpha", "5"),
        ]
        with self._replaced_entire(rows), self.assertRaises(corpus.CorpusError) as caught:
            self._prepare(UNIGRAM_PROFILE_FULL)
        self.assertIn("overflow", str(caught.exception))
        self.assertFalse(self._output().exists())
        self.assertEqual(list(self.workdir.glob("*.prepare-tmp*")), [])

    def test_large_in_range_total_stays_integer(self) -> None:
        rows = [
            _row("alpha", str(2**63 - 1 - 5)),
            _row("alpha", "5"),
        ]
        with self._replaced_entire(rows):
            result = self._prepare(UNIGRAM_PROFILE_FULL)
        db = Path(cast_str(result["output"]))
        connection = sqlite3.connect(db)
        try:
            kinds = connection.execute(
                "SELECT DISTINCT typeof(count) FROM unigram"
            ).fetchall()
            self.assertEqual([kind[0] for kind in kinds], ["integer"])
            self.assertEqual(
                self._unigrams(db), {"alpha": 2**63 - 1}
            )
        finally:
            connection.close()

class RuntimeReadBackTests(ImporterFixture):
    """The runtime read path is unchanged for full-shaped indexes."""

    def test_runtime_corpus_reads_full_index(self) -> None:
        result = self._prepare(UNIGRAM_PROFILE_FULL)
        db = Path(cast_str(result["output"]))
        with corpus.Corpus(db) as loaded:
            # runtime lookup space is casefolded
            self.assertEqual(loaded.unigram("ALPHA").state, "EXACT")
            self.assertEqual(loaded.unigram("ALPHA").count, 12)
            self.assertEqual(loaded.unigram("ALPHA").key, "alpha")
            self.assertEqual(loaded.unigram("missing").state, "UNAVAILABLE")
            self.assertEqual(loaded.ngram("je tako", 2).count, 20)
            self.assertEqual(loaded.ngram("never present", 2).state, "CENSORED")
            self.assertEqual(
                loaded.alternatives("je", "zapisano"), [("tako", 20)]
            )


def cast_str(value: object) -> str:
    return str(value)


if __name__ == "__main__":
    unittest.main()
