"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE. Verified loader."""

from __future__ import annotations

import hashlib
import os
import re
import sqlite3
import stat
import sys
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from config import (
    BIGRAM_MEMBER,
    EXPERIMENT_LABEL,
    FULL_MEMBER_MAX_BYTES,
    NGRAMS,
    TRIGRAM_MEMBER,
    UNIGRAM_PROFILE_FULL,
    UNIGRAM_PROFILE_LEGACY,
    UNIGRAM_ROW_LIMIT_FULL,
    UNIGRAM_ROW_LIMIT_LEGACY,
    UNIGRAM_ROW_MAX_BYTES,
    WORDS,
    WORDS_ENTIRE_MEMBER,
    WORDS_FULL,
    WORDS_MEMBER,
    ArchiveSpec,
)


class CorpusError(ValueError):
    pass


@dataclass(frozen=True)
class Evidence:
    state: str
    count: int | None
    key: str


def _safe_archive(path: Path, spec: ArchiveSpec) -> None:
    try:
        info = path.lstat()
    except OSError as exc:
        raise CorpusError("archive is unavailable") from exc
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise CorpusError("archive must be a regular non-symlink with link count one")
    if info.st_uid != os.getuid() or info.st_size != spec.size:
        raise CorpusError("archive owner or size identity mismatch")
    md5 = hashlib.md5(usedforsecurity=False)
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            md5.update(block)
            sha.update(block)
    if md5.hexdigest() != spec.md5 or sha.hexdigest() != spec.sha256:
        raise CorpusError("archive digest identity mismatch")


def _member_header(archive: ZipFile, member: str, spec: ArchiveSpec) -> ZipInfo:
    try:
        info = archive.getinfo(member)
    except KeyError as exc:
        raise CorpusError("required archive member is missing") from exc
    if info.is_dir() or info.filename != member:
        raise CorpusError("archive member is not the expected regular member")
    with archive.open(info) as handle:
        for _ in range(14):
            if not handle.readline():
                raise CorpusError("member preamble is truncated")
        header = handle.readline()
        marker = handle.readline()
    if not header.endswith(b"\r\n") or hashlib.sha256(header).hexdigest() != spec.header_sha256:
        raise CorpusError("member header identity mismatch")
    if len(header.rstrip(b"\r\n").split(b"\t")) != spec.header_columns:
        raise CorpusError("member header width mismatch")
    marker_fields = marker.rstrip(b"\r\n").split(b"\t")
    if hashlib.sha256(marker).hexdigest() != spec.marker_sha256:
        raise CorpusError("member marker identity mismatch")
    if len(marker_fields) != spec.header_columns + 1 or marker_fields[-1] != b"":
        raise CorpusError("member marker width mismatch")
    return info


def _rows(
    archive: ZipFile, info: ZipInfo, width: int, max_rows: int
) -> Iterator[list[str]]:
    with archive.open(info) as handle:
        for _ in range(14):
            handle.readline()
        handle.readline()
        marker = handle.readline()
        if not marker.endswith(b"\r\n"):
            raise CorpusError("member marker is not CRLF terminated")
        for seen, raw in enumerate(handle, 1):
            if len(raw) > UNIGRAM_ROW_MAX_BYTES or not raw.endswith(b"\r\n"):
                raise CorpusError("member row violates bounded CRLF format")
            fields = raw[:-2].split(b"\t")
            if len(fields) != width:
                raise CorpusError("member row width mismatch")
            try:
                decoded = [field.decode("utf-8") for field in fields]
            except UnicodeDecodeError as exc:
                raise CorpusError("member row is not UTF-8") from exc
            decoded = [
                value[1:-1].replace('""', '"')
                if len(value) >= 2 and value[0] == value[-1] == '"'
                else value
                for value in decoded
            ]
            if not decoded[0] or "\x00" in raw.decode("utf-8", "strict"):
                raise CorpusError("member row contains an invalid field")
            if raw == marker:
                raise CorpusError("duplicate marker row")
            if seen > max_rows:
                raise CorpusError("member row limit exceeded")
            yield decoded


def _integer(value: str) -> int:
    if not re.fullmatch(r"[0-9]+", value):
        raise CorpusError("frequency is not a non-negative integer")
    return int(value)


@dataclass(frozen=True)
class _UnigramProfile:
    """Order 055-a, R1: one explicit versioned unigram ingestion
    profile - pinned spec/member, finite row limit, explicit key
    normalization, (full only) finite member size bound, (full only)
    provenance extras and row validation, and (full only) atomic
    publication."""

    spec: ArchiveSpec
    member: str
    max_rows: int
    normalization: str
    max_member_bytes: int | None
    full: bool


_UNIGRAM_PROFILES: dict[str, _UnigramProfile] = {
    UNIGRAM_PROFILE_LEGACY: _UnigramProfile(
        WORDS, WORDS_MEMBER, UNIGRAM_ROW_LIMIT_LEGACY, "lower", None, False
    ),
    UNIGRAM_PROFILE_FULL: _UnigramProfile(
        WORDS_FULL,
        WORDS_ENTIRE_MEMBER,
        UNIGRAM_ROW_LIMIT_FULL,
        "casefold",
        FULL_MEMBER_MAX_BYTES,
        True,
    ),
}


def _remove_tmp(path: Path) -> None:
    """Best-effort cleanup of an OWNED temporary path: unlink only a
    plain regular file or a symlink (never follow, never delete a
    directory)."""
    try:
        if path.is_symlink() or path.is_file():
            path.unlink()
    except OSError:
        pass


def _is_self_source(output: Path, source: Path) -> bool:
    """Order 055-a, R1 (full profile): True iff ``output`` names the
    same file as ``source`` - equal resolved path, or the same
    (device, inode) when both currently exist.  A successful atomic
    build must never be able to replace its own input archive."""
    try:
        if output.resolve() == source.resolve():
            return True
        out_stat = os.lstat(output)
        src_stat = os.lstat(source)
    except OSError:
        return False
    return (out_stat.st_dev, out_stat.st_ino) == (src_stat.st_dev, src_stat.st_ino)


def _build_index(
    target: Path,
    words_zip: ZipFile,
    ngrams_zip: ZipFile,
    word_info: ZipInfo,
    bi_info: ZipInfo,
    tri_info: ZipInfo,
    profile: _UnigramProfile,
) -> int:
    """The existing build loop against ONE target path; returns the
    number of unigram input rows read.  Order 055-a, R1: the member,
    the explicit finite row limit and the key normalization come from
    the selected profile; the schema, n-gram members, aggregation and
    integer validation are the historical behavior.  The full profile
    adds its provenance extras and row/count validation; the legacy
    profile keeps the existing meta keys and values exactly."""
    connection = sqlite3.connect(target)
    try:
        connection.executescript(
            """
            PRAGMA journal_mode=DELETE;
            CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS unigram (word TEXT PRIMARY KEY, count INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS bigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS trigram(
                phrase TEXT PRIMARY KEY, count INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS middle (
                left_word TEXT NOT NULL, right_word TEXT NOT NULL,
                middle_word TEXT NOT NULL, count INTEGER NOT NULL,
                PRIMARY KEY(left_word, right_word, middle_word)
            );
            DELETE FROM meta; DELETE FROM unigram; DELETE FROM bigram;
            DELETE FROM trigram; DELETE FROM middle;
            """
        )
        rows_read = 0
        for row in _rows(
            words_zip, word_info, profile.spec.header_columns, profile.max_rows
        ):
            rows_read += 1
            if profile.normalization == "casefold":
                word = row[0].casefold()
                if not word or not re.fullmatch(r"[^\s]+", word):
                    raise CorpusError("invalid unigram form")
            else:
                word = row[0].lower()
                if not word or word != row[0] or not re.fullmatch(r"[^\s]+", word):
                    raise CorpusError("invalid lowercase unigram form")
            connection.execute(
                "INSERT INTO unigram(word,count) VALUES(?,?) "
                "ON CONFLICT(word) DO UPDATE SET count=count+excluded.count",
                (word, _integer(row[4])),
            )
        for _kind, info, table, expected_words in (
            ("bigram", bi_info, "bigram", 2),
            ("trigram", tri_info, "trigram", 3),
        ):
            for row in _rows(
                ngrams_zip, info, NGRAMS.header_columns, UNIGRAM_ROW_LIMIT_LEGACY
            ):
                phrase = row[0].lower()
                words = phrase.split()
                if len(words) != expected_words or phrase != row[0].lower():
                    raise CorpusError("n-gram phrase shape mismatch")
                count = _integer(row[1])
                connection.execute(
                    f"INSERT INTO {table}(phrase,count) VALUES(?,?)", (phrase, count)
                )
                if expected_words == 3:
                    connection.execute(
                        "INSERT INTO middle(left_word,right_word,middle_word,count) "
                        "VALUES(?,?,?,?)",
                        (words[0], words[2], words[1], count),
                    )
        provenance = {
            "words_archive_sha256": profile.spec.sha256,
            "ngrams_archive_sha256": NGRAMS.sha256,
            "words_member": profile.member,
            "bigram_member": BIGRAM_MEMBER,
            "trigram_member": TRIGRAM_MEMBER,
            "unigram_absence": "UNAVAILABLE",
            "ngram_absence": "CENSORED",
            "ngram_cutoff": "2 per million; denominator unknown",
        }
        if profile.full:
            distinct = int(
                connection.execute("SELECT COUNT(*) FROM unigram").fetchone()[0]
            )
            if rows_read == 0 or distinct == 0 or distinct > rows_read:
                raise CorpusError("unigram count sanity check failed")
            if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise CorpusError("index integrity check failed")
            # SQLite integer addition overflow is silently stored as a
            # REAL: the full profile must fail cleanly (never publish)
            # if its input domain ever admits an overflowing total.
            if (
                connection.execute(
                    "SELECT COUNT(*) FROM unigram "
                    "WHERE typeof(count) != 'integer'"
                ).fetchone()[0]
                != 0
            ):
                raise CorpusError("unigram count overflow detected")
            provenance.update(
                unigram_profile=UNIGRAM_PROFILE_FULL,
                unigram_normalization=profile.normalization,
                unigram_rows=str(rows_read),
                unigram_distinct=str(distinct),
            )
        connection.executemany(
            "INSERT INTO meta(key,value) VALUES(?,?)", provenance.items()
        )
        connection.commit()
    finally:
        connection.close()
    return rows_read


def prepare(
    words_archive: str | Path,
    ngrams_archive: str | Path,
    output: str | Path,
    *,
    unigram_profile: str = UNIGRAM_PROFILE_LEGACY,
) -> dict[str, object]:
    """Build the experiment index after complete archive identity
    checks.  Order 055-a, R1: ``unigram_profile`` selects the explicit
    ingestion profile - the legacy default is the historical exact
    behavior (short member, existing meta and CLI output unchanged);
    the full profile ingests the complete lowercase-forms member with
    casefolded keys (the runtime query space) under its own finite
    bounds and publishes the artifact atomically: a unique owned
    temporary sibling is built, proves finite counts and
    ``integrity_check``, then renames onto ``output``; a failure
    removes the temporary path and never touches a pre-existing
    output.  A symlink output is refused, never followed."""
    profile = _UNIGRAM_PROFILES.get(unigram_profile)
    if profile is None:
        raise CorpusError("unknown unigram profile")
    words_path, ngrams_path, db_path = Path(words_archive), Path(ngrams_archive), Path(output)
    _safe_archive(words_path, profile.spec)
    _safe_archive(ngrams_path, NGRAMS)
    with ZipFile(words_path) as words_zip, ZipFile(ngrams_path) as ngrams_zip:
        word_info = _member_header(words_zip, profile.member, profile.spec)
        if (
            profile.max_member_bytes is not None
            and word_info.file_size > profile.max_member_bytes
        ):
            raise CorpusError("member exceeds the finite size bound")
        bi_info = _member_header(ngrams_zip, BIGRAM_MEMBER, NGRAMS)
        tri_info = _member_header(ngrams_zip, TRIGRAM_MEMBER, NGRAMS)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        if db_path.is_symlink():
            raise CorpusError("output must not be a symlink")
        if profile.full:
            for source in (words_path, ngrams_path):
                if _is_self_source(db_path, source):
                    raise CorpusError("output must not equal an input archive")
            fd, tmp_name = tempfile.mkstemp(
                dir=str(db_path.parent),
                prefix="." + db_path.name + ".",
                suffix=".prepare-tmp",
            )
            os.close(fd)
            tmp_path = Path(tmp_name)
            try:
                _build_index(
                    tmp_path, words_zip, ngrams_zip,
                    word_info, bi_info, tri_info, profile,
                )
                if db_path.is_symlink():
                    raise CorpusError("output must not be a symlink")
                os.replace(tmp_path, db_path)
            finally:
                _remove_tmp(tmp_path)
        else:
            _build_index(
                db_path, words_zip, ngrams_zip,
                word_info, bi_info, tri_info, profile,
            )
    result: dict[str, object] = {
        "output": str(db_path),
        "words": profile.member,
        "ngrams": [BIGRAM_MEMBER, TRIGRAM_MEMBER],
    }
    if profile.full:
        result["unigram_profile"] = unigram_profile
    return result


class Corpus:
    def __init__(self, path: str | Path):
        self.connection = sqlite3.connect(Path(path))
        self.connection.row_factory = sqlite3.Row

    def close(self) -> None:
        self.connection.close()

    def unigram(self, word: str) -> Evidence:
        row = self.connection.execute(
            "SELECT count FROM unigram WHERE word=?", (word.casefold(),)
        ).fetchone()
        return (
            Evidence("EXACT", int(row[0]), word.casefold())
            if row
            else Evidence("UNAVAILABLE", None, word.casefold())
        )

    def ngram(self, phrase: str, length: int) -> Evidence:
        if length not in (2, 3):
            raise ValueError("only bigrams and trigrams are supported")
        table = "bigram" if length == 2 else "trigram"
        key = " ".join(part.casefold() for part in phrase.split())
        row = self.connection.execute(
            f"SELECT count FROM {table} WHERE phrase=?", (key,)
        ).fetchone()
        return Evidence("EXACT", int(row[0]), key) if row else Evidence("CENSORED", None, key)

    def alternatives(self, left: str, right: str) -> list[tuple[str, int]]:
        rows = self.connection.execute(
            "SELECT middle_word,count FROM middle WHERE left_word=? AND right_word=? "
            "ORDER BY count DESC,middle_word",
            (left.casefold(), right.casefold()),
        ).fetchall()
        return [(str(row[0]), int(row[1])) for row in rows]

    def __enter__(self) -> Corpus:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


def main(argv: list[str]) -> int:
    if len(argv) == 1 and argv[0] == "prepare":
        raise SystemExit("prepare requires --words-archive, --ngrams-archive, and --output")
    import argparse

    parser = argparse.ArgumentParser(description=EXPERIMENT_LABEL)
    sub = parser.add_subparsers(dest="command", required=True)
    command = sub.add_parser("prepare")
    command.add_argument("--words-archive", required=True)
    command.add_argument("--ngrams-archive", required=True)
    command.add_argument("--output", required=True)
    command.add_argument(
        "--unigram-profile",
        choices=("legacy", "full"),
        default="legacy",
        help="explicit unigram ingestion profile (default: legacy)",
    )
    args = parser.parse_args(argv)
    if args.command == "prepare":
        import json

        profile = {
            "legacy": UNIGRAM_PROFILE_LEGACY,
            "full": UNIGRAM_PROFILE_FULL,
        }[args.unigram_profile]
        print(
            json.dumps(
                prepare(
                    args.words_archive,
                    args.ngrams_archive,
                    args.output,
                    unigram_profile=profile,
                ),
                sort_keys=True,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
