"""Shared, standard-library OAP validation. No model or network calls on import.

Metadata is JSON inside one named Markdown fence. Markdown remains readable;
only actual metadata is rejected for unresolved future facts. Files are bounded.
Authority cannot be authenticated by a Markdown label, hash or environment role.
"""
from __future__ import annotations

import base64
import contextlib
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import select
import stat
import subprocess
import tempfile
import time

ID_RE = re.compile(r"[0-9]{3}-[a-z]{1,2}\Z")
SHA_RE = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?\Z")
COMMIT_RE = re.compile(r"[0-9a-f]{40}\Z")
HASH_RE = re.compile(r"[0-9a-f]{64}\Z")
MAX_FILE = 2_000_000
CRIT_SECTIONS = (
    "Dilemma", "Decision taken", "Reasoning", "Alternatives considered",
    "Strongest argument that this decision is wrong", "Assumptions",
    "Failure mode and blast radius", "Mitigations and evidence",
    "Reversibility and rollback", "Safe autonomous continuation", "Exact human gate",
    "Exact question for the human adjudicator", "Strategic attestation",
    "Human disposition", "Resolution",
)
CRIT_FIELDS = ("Status", "Introduced by", "Category", "Severity", "Decision confidence",
               "Required human gate", "Affected components")
ORDER_SECTIONS = ("Identity", "Provenance", "Current verified state", "Governance",
                  "Goal and dependencies", "Scope", "Non-goals", "Files and boundaries",
                  "Requirements", "Acceptance criteria", "Verification", "Local setup and constraints",
                  "Documentation", "Git and report publication", "Decision classification",
                  "Deferred human adjudication")
DISPOSITIONS = {"ACCEPTED", "REJECTED", "CHANGE REQUIRED", "DEFERRED"}
RESULTS = {"COMPLETE", "PARTIAL", "BLOCKED", "FAILED"}
CHECKS = {"PASSED", "FAILED", "SKIPPED", "NOT RUN", "BLOCKED", "PENDING", "MISSING"}
READ_SET = ["AGENTS.md", "oap/coding-instructions/AGENTS.md", "ARCHITECTURE-for-agents.md",
            "OAP-COMMUNICATION-coding-agent.md", "SECURITY.md", "TESTING.md"]
GOV_SOURCE = ["PLAN.md", "ARCHITECTURE.md", "oap/strategic-instructions/AGENTS.md",
              "oap/strategic-instructions/OAP-COMMUNICATION-strategic.md",
              "oap/governance/WORKSPACE-LAYOUT.json"]
SUFFIX_ORDER = tuple(chr(c) for c in range(97, 123)) + tuple(
    a + b for a in (chr(c) for c in range(97, 123))
    for b in (chr(c) for c in range(97, 123))
)
TRANSCRIPT_FILENAME_RE = re.compile(
    r"(?P<id>[0-9]{3}-[a-z]{1,2})-[a-z0-9]+(?:-[a-z0-9]+)*\.md\Z"
)

# These identities are executable protocol law.  The JSON file is a readable
# durable record, but it cannot create or widen an exception by itself.
REPORT_HISTORY_MANIFEST = {
    "schema_version": 1,
    "scope": "oap/reports",
    "incidents": [
        {
            "incident_id": "RHI-0001",
            "path": "oap/reports/006-a-unigram-lexicon-importer.md",
            "reason": "Historical report metadata repair changed a published report path.",
            "first_touch": {
                "commit": "e16c3303aab40a914d7edf22520cbf2bf81f1095",
                "blob": "1c6ae72871bcd0c5ae7fc19aac3d5c1bd3e438c6",
                "content_sha256": "6f5fbd33b21bcf7799e6a0652490f5da3bf13b738ad4ed73389f99086970d152",
                "byte_size": 12344,
            },
            "mutation": {
                "commit": "767062ac2b2c543c6bc6fdffae2a3fc3a39a786c",
                "blob": "39eb8b6e0b39a6632cd48526866e64735196597e",
                "content_sha256": "b35301f28954364f592ea292c7cde49427b5498044d7e7eff9c2706372569c4f",
                "byte_size": 13569,
            },
            "actual_implementation_head": "4f3c3d66dbc8c48b6445e973e3ada61bafb131b5",
            "frozen_current": {
                "blob": "39eb8b6e0b39a6632cd48526866e64735196597e",
                "content_sha256": "b35301f28954364f592ea292c7cde49427b5498044d7e7eff9c2706372569c4f",
                "byte_size": 13569,
            },
            "status": "KNOWN_HISTORICAL_VIOLATION_FROZEN",
            "evidence_scope": "Exact two-touch Git history and frozen final blob only; no immutable SELF or actual-parent proof is inferred.",
        },
        {
            "incident_id": "RHI-0002",
            "path": "oap/reports/006-c-support-observed-terminal-tab-and-complete-smoke.md",
            "reason": "Historical report reconciliation changed a published report path.",
            "first_touch": {
                "commit": "241d069a12f8a9c312e8dec57de43ce61c5bf1a2",
                "blob": "625e05a2e8e97bd6c37de977c2c5d7c1f215d995",
                "content_sha256": "b2d8aab338f9ad2a697315900a62cde09cf16200fa0dcad462df088bdbf5fce4",
                "byte_size": 14093,
            },
            "mutation": {
                "commit": "898ccbc04ea1c8450f93ce3f1b7cc0869f97e9f9",
                "blob": "78f3a03445921b903eca38800a239622bfe121be",
                "content_sha256": "c4d1a3274c798d382c24476a3518b48f67beeb6b69a17370dbf120134305f3cd",
                "byte_size": 15655,
            },
            "actual_implementation_head": "6e626fce9df874f569984bd0d810412f7685f0d8",
            "frozen_current": {
                "blob": "78f3a03445921b903eca38800a239622bfe121be",
                "content_sha256": "c4d1a3274c798d382c24476a3518b48f67beeb6b69a17370dbf120134305f3cd",
                "byte_size": 15655,
            },
            "status": "KNOWN_HISTORICAL_VIOLATION_FROZEN",
            "evidence_scope": "Exact two-touch Git history and frozen final blob only; no immutable SELF or actual-parent proof is inferred.",
        },
    ],
}
REPORT_HISTORY_MANIFEST_PATH = "oap/REPORT-HISTORY-INCIDENTS.json"
HISTORY_CHECK_NAME = "OAP report history"
FORWARD_RECOVERY_VALIDATION_ERRORS = ("REPORT_CHECK", "REPORT_FIELD", "REPORT_PARENT")
FORWARD_RECOVERY_SCHEMA = 1
# Report paths for which a receipt-bound quarantine proof is currently in
# flight: nested history checks treat exactly those paths as quarantined,
# never re-proving (recursion guard) and never silently accepting.
_RECOVERY_IN_FLIGHT: set[str] = set()


class OAPError(Exception):
    def __init__(self, code, detail=""):
        self.code = code
        super().__init__(code + (": " + detail if detail else ""))


def require(value, code, detail=""):
    if not value:
        raise OAPError(code, detail)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe_path(path, *, kind=None, private=False, missing=False):
    """Reject every symlink component; root-owned system ancestors are allowed.

    The final object must be current-user owned. No chmod or creation here.
    """
    p = Path(os.path.abspath(path))
    for item in reversed((p, *p.parents)):
        try:
            s = item.lstat()
        except FileNotFoundError:
            continue
        require(not stat.S_ISLNK(s.st_mode), "UNSAFE_SYMLINK")
        require(s.st_uid in (0, os.getuid()), "WRONG_ANCESTOR_OWNER")
        # /tmp is permitted only as sticky system ancestor of owned fixtures.
        require(not s.st_mode & stat.S_IWOTH or bool(s.st_mode & stat.S_ISVTX), "UNSAFE_ANCESTOR_MODE")
        if item != p:
            require(stat.S_ISDIR(s.st_mode), "WRONG_ANCESTOR_TYPE")
    if not p.exists():
        require(missing, "MISSING_PATH")
        return p
    s = p.lstat()
    require(s.st_uid == os.getuid(), "WRONG_OWNER")
    if kind:
        check = {"file": stat.S_ISREG, "dir": stat.S_ISDIR, "fifo": stat.S_ISFIFO}[kind]
        require(check(s.st_mode), "WRONG_TYPE", kind)
    if private:
        expected = 0o700 if stat.S_ISDIR(s.st_mode) else 0o600
        require(stat.S_IMODE(s.st_mode) == expected, "PRIVATE_MODE")
    return p


def topology(bootstrap, repo, strategy):
    roots = [safe_path(p, kind="dir", missing=True) for p in (bootstrap, repo, strategy)]
    for i, x in enumerate(roots):
        for y in roots[i + 1:]:
            require(x != y and x not in y.parents and y not in x.parents, "NESTED_ROOTS")
    return roots


def read(path, limit=MAX_FILE):
    p = safe_path(path, kind="file")
    require(p.stat().st_size <= limit, "OVERSIZED_FILE")
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as f:
        data = f.read(limit + 1)
    require(len(data) <= limit, "OVERSIZED_FILE")
    return data


def jsread(path):
    try:
        return json.loads(read(path), object_pairs_hook=unique_pairs)
    except (ValueError, UnicodeError) as e:
        raise OAPError("INVALID_JSON") from e


def unique_pairs(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, "DUPLICATE_JSON_KEY")
        result[k] = v
    return result


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def workspace_layout(repo=None):
    repo = Path(repo) if repo is not None else Path(__file__).resolve().parents[2]
    path = repo / 'oap/governance/WORKSPACE-LAYOUT.json'
    safe_path(path, missing=True)
    if not path.exists():
        return None
    value = jsread(path)
    require(value.get('schema_version') == 1 and value.get('strategic_storage') in ('owner-selected-sync', 'native'), 'LAYOUT_SCHEMA')
    require(meaningful(value.get('authority')), 'LAYOUT_AUTHORITY_REFERENCE')
    s, f = Path(value.get('strategic_home', '')), Path(value.get('fifo_home', ''))
    require(s.is_absolute() and f.is_absolute() and len(s.parts) >= 4 and len(f.parts) >= 4, 'LAYOUT_ABSOLUTE_PATHS')
    require(s != Path.home() and f != Path.home(), 'LAYOUT_BROAD_ROOT')
    require(s != f and s not in f.parents and f not in s.parents, 'LAYOUT_FIFO_OVERLAP')
    require(f != repo and f not in repo.parents and repo not in f.parents, 'LAYOUT_FIFO_OVERLAP')
    dispatch = value.get('coding_dispatch', 'legacy')
    require(dispatch in ('legacy', 'foreground'), 'LAYOUT_DISPATCH')
    if dispatch == 'foreground':
        # The versioned record stores the exact relaunch argv: the codex
        # binary first, then its launch arguments. Suffix-only records are
        # not a valid versioned layout shape.
        launch = value.get('foreground_launch')
        require(isinstance(launch, list) and 2 <= len(launch) <= 12 and
                launch[0] == 'codex' and
                all(isinstance(x, str) and re.fullmatch(r'[A-Za-z0-9_.-]+', x) for x in launch),
                'LAYOUT_FOREGROUND_LAUNCH')
    return value


def coding_dispatch_mode(repo=None):
    """Owner-selected coding dispatch for this host: legacy or foreground."""
    layout = workspace_layout(repo)
    return layout.get('coding_dispatch', 'legacy') if layout else 'legacy'


def strategic_path(path, *, repo=None, kind=None, missing=False):
    """Only the owner's exact sync subtree has different POSIX mode semantics.

    The exception applies only when the versioned layout record selects the
    historical owner-selected-sync storage. A native layout (or any other
    path) uses strict private modes. No symlink, type, ownership or
    broad-directory check is bypassed. Launch also checks accepted governance,
    so candidate-authored layout hashes cannot authorize activation.
    """
    p = safe_path(path, kind=kind, missing=missing)
    layout = workspace_layout(repo)
    root = Path(layout['strategic_home']) if layout and layout.get('strategic_storage') == 'owner-selected-sync' else None
    synced = root is not None and (p == root or root in p.parents)
    return safe_path(p, kind=kind, missing=missing, private=not synced)


def fifo_home(repo, strategy):
    layout = workspace_layout(repo)
    if layout and Path(strategy) == Path(layout['strategic_home']):
        return safe_path(layout['fifo_home'], kind='dir', private=True, missing=True)
    return safe_path(strategy, kind='dir', private=True, missing=True)


def make_private_dirs(path):
    """Create only missing directories; never chmod an existing parent tree."""
    path = safe_path(path, kind='dir', private=True, missing=True)
    missing = []
    p = path
    while not p.exists():
        missing.append(p)
        p = p.parent
    for p in reversed(missing):
        p.mkdir(mode=0o700)
        safe_path(p, kind='dir', private=True)


def atomic(path, data, *, mode=0o644, immutable=False):
    p = safe_path(path, missing=True)
    safe_path(p.parent, kind="dir")
    if p.exists():
        old = read(p)
        if old == data:
            return "identical"
        require(not immutable, "IMMUTABLE_CONFLICT")
    fd, tmp = tempfile.mkstemp(prefix=".oap-write-", dir=p.parent)
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if immutable:
            try:
                os.link(tmp, p, follow_symlinks=False)
            except FileExistsError:
                require(read(p) == data, "IMMUTABLE_CONFLICT")
            except OSError as exc:
                import errno
                require(exc.errno in (errno.EPERM, errno.EOPNOTSUPP, errno.ENOSYS), 'IMMUTABLE_LINK_FAILED')
                # Sync mounts may reject hard links and RENAME_NOREPLACE. Serialize
                # cooperating local writers, recheck the exact final target under
                # that lock, then atomically rename a completely flushed temporary
                # file. This is not a distributed lock across multiple machines.
                guard = p.parent / ('.oap-immutable-' + digest(p.name.encode())[:20] + '.lock')
                with lock(guard):
                    safe_path(p, missing=True)
                    if p.exists():
                        require(read(p) == data, 'IMMUTABLE_CONFLICT')
                    else:
                        os.replace(tmp, p)
        else:
            os.replace(tmp, p)
        d = os.open(p.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(d)
        finally:
            os.close(d)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return "written"


@contextlib.contextmanager
def lock(path):
    p = safe_path(path, missing=True)
    fd = os.open(p, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        require(os.fstat(fd).st_uid == os.getuid() and stat.S_ISREG(os.fstat(fd).st_mode), "UNSAFE_LOCK")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as e:
            raise OAPError("LOCKED") from e
        yield
    finally:
        os.close(fd)


def git(repo, *args, check=True):
    env = os.environ.copy()
    env['GIT_OPTIONAL_LOCKS'] = '0'
    command = [
        "git", "-C", str(repo),
        "-c", "gc.auto=0",
        "-c", "maintenance.auto=false",
        "-c", "gc.autoDetach=false",
        *args,
    ]
    p = subprocess.run(command, capture_output=True, timeout=30, env=env)
    if check:
        require(p.returncode == 0, "GIT_FAILURE", args[0])
    return p.stdout if check else p


def git_blob(repo, ref, path):
    require(bool(SHA_RE.fullmatch(ref)), "TRUSTED_REF_REQUIRED")
    require(not path.startswith("/") and ".." not in Path(path).parts, "UNSAFE_RELATIVE_PATH")
    return git(repo, "show", f"{ref}:{path}")


def _tree_blob(repo, revision, path, *, index=False):
    require(not path.startswith("/") and ".." not in Path(path).parts, "UNSAFE_RELATIVE_PATH")
    if index:
        result = git(repo, "show", ":" + path, check=False)
        require(result.returncode == 0, "TREE_PATH_MISSING", path)
        return result.stdout
    return git_blob(repo, revision, path)


def _report_history_events(repo, revision):
    """Return every add/modify/delete event for report Markdown paths."""
    raw = git(
        repo,
        "log",
        "--reverse",
        "--format=@@%H %P",
        "--name-status",
        "--diff-filter=AMDR",
        "--find-renames=0",
        revision,
        "--",
        "oap/reports",
    ).decode("utf-8", "strict")
    events, commit, parents = [], None, ()
    for line in raw.splitlines():
        if line.startswith("@@"):
            pieces = line[2:].split()
            require(len(pieces) >= 1 and SHA_RE.fullmatch(pieces[0]), "REPORT_HISTORY_LOG")
            commit, parents = pieces[0], tuple(pieces[1:])
            continue
        if not line or commit is None:
            continue
        fields_ = line.split("\t")
        status = fields_[0]
        kind = status[:1]
        if kind not in {"A", "M", "D", "R"}:
            continue
        paths = fields_[1:]
        require(paths and all(path.startswith("oap/reports/") for path in paths), "REPORT_HISTORY_PATH")
        if kind == "R":
            require(len(paths) == 2, "REPORT_HISTORY_RENAME")
            events.extend(
                {
                    "commit": commit,
                    "parents": parents,
                    "status": status,
                    "path": path,
                }
                for path in paths
            )
        else:
            require(len(paths) == 1, "REPORT_HISTORY_PATH")
            events.append(
                {"commit": commit, "parents": parents, "status": kind, "path": paths[0]}
            )
    return [event for event in events if event["path"].endswith(".md")]


def _commit_paths(repo, commit):
    raw = git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "-z", commit)
    return raw.rstrip(b"\0").decode("utf-8", "strict").split("\0") if raw else []


def _report_history_manifest(repo, revision):
    result = git(repo, "cat-file", "-e", f"{revision}:{REPORT_HISTORY_MANIFEST_PATH}", check=False)
    if result.returncode:
        return None
    try:
        manifest = json.loads(
            _tree_blob(repo, revision, REPORT_HISTORY_MANIFEST_PATH), object_pairs_hook=unique_pairs
        )
    except (ValueError, UnicodeError) as exc:
        raise OAPError("REPORT_HISTORY_MANIFEST_INVALID") from exc
    require(manifest == REPORT_HISTORY_MANIFEST, "REPORT_HISTORY_MANIFEST_MISMATCH")
    return manifest


def _require_commit_parent_and_path(repo, commit, parent, path):
    parents = git(repo, "rev-list", "--parents", "-n", "1", commit).decode().split()
    require(len(parents) == 2 and parents[1] == parent, "REPORT_PARENT")
    require(_commit_paths(repo, commit) == [path], "REPORT_ONLY_PATH")


def _quarantine_recognition(repo, resolved, report_path, *, index):
    """Receipt-bound quarantine recognition for exactly one report path.

    Returns the structural recovery proof when the tree at ``resolved`` holds
    a unique successor order whose prior_report_recovery receipt quarantines
    this exact report and that proof succeeds; None when no such proof
    exists, so the caller fails closed.  A proof already in flight for this
    path (a nested history check inside the recovery itself) is reported as
    an in-flight quarantine instead of being re-proven."""
    if report_path in _RECOVERY_IN_FLIGHT:
        return {"in_flight": True, "report_path": report_path,
                "classification": "INVALID_QUARANTINED"}
    match = TRANSCRIPT_FILENAME_RE.fullmatch(Path(report_path).name)
    if match is None:
        return None
    ident = match["id"]
    candidates = []
    raw = git(repo, "ls-tree", "-r", "--name-only", resolved, "--",
              "oap/orders").decode("utf-8", "strict")
    for order_path in raw.splitlines():
        if not order_path.startswith("oap/orders/"):
            continue
        order_match = TRANSCRIPT_FILENAME_RE.fullmatch(Path(order_path).name)
        if order_match is None or order_match["id"] == ident:
            continue
        try:
            order_meta = metadata(git_blob(repo, resolved, order_path), "oap-metadata")
        except OAPError:
            continue
        receipt = order_meta.get("prior_report_recovery")
        if isinstance(receipt, dict) and receipt.get("prior_id") == ident:
            candidates.append((order_path, order_meta))
    if len(candidates) != 1:
        return None
    order_path, order_meta = candidates[0]
    order_data = git_blob(repo, resolved, order_path)
    try:
        order = validate_order(order_data, repo, order_meta["id"], Path(order_path).name)
        return _historical_report_recovery(repo, order, order_data,
                                           history_revision=resolved,
                                           transcript_index=index)
    except OAPError:
        return None


def check_report_history(repo, revision="HEAD", *, index=False, require_manifest=False):
    """Enforce add-once report history and the two frozen historical incidents."""
    repo = safe_path(repo, kind="dir")
    resolved = _revision(repo, "HEAD" if index else revision)
    manifest = _report_history_manifest(repo, resolved) if not index else None
    if index:
        result = git(repo, "show", ":" + REPORT_HISTORY_MANIFEST_PATH, check=False)
        if result.returncode == 0:
            try:
                manifest = json.loads(
                    result.stdout,
                    object_pairs_hook=unique_pairs,
                )
            except (ValueError, UnicodeError) as exc:
                raise OAPError("REPORT_HISTORY_MANIFEST_INVALID") from exc
            require(manifest == REPORT_HISTORY_MANIFEST, "REPORT_HISTORY_MANIFEST_MISMATCH")
    if require_manifest:
        require(manifest is not None, "REPORT_HISTORY_MANIFEST_MISSING")

    events = _report_history_events(repo, resolved)
    by_path = {}
    for event in events:
        by_path.setdefault(event["path"], []).append(event)
    tree_paths_raw = git(repo, "ls-tree", "-r", "--name-only", resolved, "--", "oap/reports")
    tree_paths = {
        p for p in tree_paths_raw.decode("utf-8", "strict").splitlines() if p.endswith(".md")
    }
    incidents = {entry["path"]: entry for entry in REPORT_HISTORY_MANIFEST["incidents"]}
    known = []
    mutations = []
    quarantined = []
    for path in sorted(tree_paths):
        path_events = by_path.get(path, [])
        require(path_events, "REPORT_HISTORY_NO_TOUCH", path)
        if path in incidents:
            entry = incidents[path]
            require(len(path_events) == 2, "REPORT_HISTORY_INCIDENT_SEQUENCE", path)
            first, mutation = path_events
            require(first["status"] == "A" and mutation["status"] == "M", "REPORT_HISTORY_INCIDENT_STATUS", path)
            require(first["commit"] == entry["first_touch"]["commit"], "REPORT_HISTORY_INCIDENT_COMMIT", path)
            require(mutation["commit"] == entry["mutation"]["commit"], "REPORT_HISTORY_INCIDENT_COMMIT", path)
            _require_commit_parent_and_path(repo, first["commit"], entry["actual_implementation_head"], path)
            _require_commit_parent_and_path(repo, mutation["commit"], first["commit"], path)
            for event, identity in ((first, entry["first_touch"]), (mutation, entry["mutation"])):
                data = git_blob(repo, event["commit"], path)
                require(git(repo, "rev-parse", f"{event['commit']}:{path}").decode().strip() == identity["blob"], "REPORT_HISTORY_INCIDENT_BLOB", path)
                require(len(data) == identity["byte_size"] and digest(data) == identity["content_sha256"], "REPORT_HISTORY_INCIDENT_CONTENT", path)
            current = _tree_blob(repo, resolved, path, index=index)
            frozen = entry["frozen_current"]
            require(git(repo, "rev-parse", f"{resolved}:{path}").decode().strip() == frozen["blob"], "REPORT_HISTORY_FROZEN_BLOB", path)
            require(len(current) == frozen["byte_size"] and digest(current) == frozen["content_sha256"], "REPORT_HISTORY_FROZEN_CONTENT", path)
            known.append({"path": path, "status": entry["status"], "evidence_scope": entry["evidence_scope"]})
            mutations.append(path)
            continue
        require(len(path_events) == 1 and path_events[0]["status"] == "A", "REPORT_HISTORY_MUTATION", path)
        event = path_events[0]
        data = _tree_blob(repo, resolved, path, index=index)
        report_meta = metadata(data, "oap-report")
        implementation = report_meta.get("implementation_head")
        require(SHA_RE.fullmatch(str(implementation or "")), "REPORT_HISTORY_IMPLEMENTATION_HEAD", path)
        require(_commit_paths(repo, event["commit"]) == [path], "REPORT_ONLY_PATH", path)
        parents = git(repo, "rev-list", "--parents", "-n", "1", event["commit"]).decode().split()
        require(len(parents) == 2, "REPORT_PARENT", path)
        if parents[1] != implementation:
            proof = _quarantine_recognition(repo, resolved, path, index=index)
            require(proof is not None, "REPORT_PARENT", path)
            if proof.get("in_flight"):
                quarantined.append({"report_path": path,
                                    "classification": "INVALID_QUARANTINED",
                                    "in_flight": True})
            else:
                quarantined.append({
                    "prior_id": proof["prior_id"],
                    "report_path": path,
                    "classification": proof["classification"],
                    "validation_error": proof["validation_error"],
                    "corrective_id": proof["id"],
                    "publication_commit": proof["publication_commit"],
                })
            continue
    require(set(mutations) == set(incidents).intersection(tree_paths), "REPORT_HISTORY_MUTATION_SET")
    return {
        "result": "valid",
        "revision": resolved,
        "known_incidents": known,
        "frozen_mutation_paths": sorted(mutations),
        "quarantined_reports": quarantined,
        "report_count": len(tree_paths),
    }


def section_map(text, prefix="## "):
    """Only headings outside fences count as register/order structure."""
    out, current, lines, fence = {}, None, [], None
    for line in text.splitlines(keepends=True):
        opening = re.match(r"^(`{3,}|~{3,})([^\n]*)\n?$", line)
        if fence:
            if re.fullmatch(re.escape(fence[0]) + "{" + str(fence[1]) + r",}\s*", line):
                fence = None
            if current is not None:
                lines.append(line)
            continue
        if opening:
            fence = (opening[1][0], len(opening[1]))
        if not fence and line.startswith(prefix) and not line.startswith(prefix[0] * (len(prefix) - 1) + "#"):
            if current is not None:
                require(current not in out, "DUPLICATE_SECTION", current[:80])
                out[current] = "".join(lines)
            current, lines = line[len(prefix):].strip(), []
        elif current is not None:
            lines.append(line)
    require(fence is None, "UNCLOSED_FENCE")
    if current is not None:
        require(current not in out, "DUPLICATE_SECTION")
        out[current] = "".join(lines)
    return out


def fenced(data, tag):
    pattern = rb"(?m)^(`{3,}|~{3,})" + re.escape(tag.encode()) + rb"\n"
    found = list(re.finditer(pattern, data))
    require(len(found) == 1, "PAYLOAD_FENCE_COUNT", tag)
    f = found[0]
    end = re.search(rb"(?m)^" + re.escape(f[1]) + rb"\r?$", data[f.end():])
    require(end is not None, "UNCLOSED_PAYLOAD")
    return data[f.end():f.end() + end.start()]


def metadata(data, tag):
    try:
        m = json.loads(fenced(data, tag), object_pairs_hook=unique_pairs)
    except (ValueError, UnicodeError) as e:
        raise OAPError("INVALID_METADATA") from e
    require(isinstance(m, dict), "INVALID_METADATA")
    return m


def meaningful(v):
    return isinstance(v, str) and bool(v.strip()) and not re.search(r"\b(?:VERIFY|TBD|TODO|UNRESOLVED)\b|<[^>]+>", v)


def validate_id(value):
    require(isinstance(value, str) and bool(ID_RE.fullmatch(value)), "INVALID_ID")
    return value


def suffix_next(s):
    require(bool(re.fullmatch("[a-z]{1,2}", s)), "INVALID_SUFFIX")
    seq = [chr(c) for c in range(97, 123)]
    seq += [a + b for a in seq[:] for b in seq[:]]
    n = seq.index(s) + 1
    require(n < len(seq), "SUFFIX_EXHAUSTED")
    return seq[n]


def matching(repo, kind, ident):
    paths = list((Path(repo) / "oap" / kind).glob(ident + "-*.md"))
    require(len(paths) <= 1, "AMBIGUOUS_ID")
    return paths[0] if paths else None


def active_id(repo):
    p = Path(repo) / "oap/active"
    safe_path(p, missing=True)
    if not p.exists():
        return None
    data = read(p, 32)
    require(bool(re.fullmatch(rb"[0-9]{3}-[a-z]{1,2}\n", data)), "INVALID_ACTIVE")
    return data[:-1].decode("ascii")


def fields(block, bold=False):
    pat = r"(?m)^- \*\*([^*\n]+):\*\* (.*)$" if bold else r"(?m)^- ([^:\n]+): ?(.*)$"
    return unique_pairs(re.findall(pat, block))


def critical_payload(data, ident, action="APPEND", objective=None, pr=None):
    text = data.decode("utf-8")
    require(data.endswith(b"\n"), "PAYLOAD_FINAL_LF")
    require(not re.search(r'(?m)^#{1,6} HUMAN ADJUDICATION\b', text) and "HUMAN_ACCEPTED" not in text, "AGENT_HUMAN_DISPOSITION")
    top = section_map(text)
    require(len(top) == 1, "CRITICAL_PAYLOAD_STRUCTURE")
    title, body = next(iter(top.items()))
    if action == "UPDATE":
        require(title.startswith("MITIGATION UPDATE — " + ident + " — "), "MITIGATION_ID")
        f = fields(body)
        for k in ("Evidence", "Mitigation", "Remaining gate", "Objective"):
            require(meaningful(f.get(k)), "MITIGATION_FIELD", k)
        require(f.get("Status") in ("MITIGATED", "SUPERSEDED_PENDING"), "MITIGATION_STATUS")
        return
    require(title.startswith(ident + " — ") and len(title) > len(ident) + 4, "CRITICAL_ID")
    f = fields(body, bold=True)
    for key in CRIT_FIELDS:
        require(meaningful(f.get(key)), "CRITICAL_FIELD", key)
    require(f["Status"] == "OPEN — HUMAN ADJUDICATION REQUIRED", "CRITICAL_STATUS")
    require(f["Category"] in {"security", "authorization", "data integrity", "privacy", "operations", "architecture", "dependency", "other"}, "CRITICAL_CATEGORY")
    require(f["Severity"] in {"low", "medium", "high", "critical"}, "CRITICAL_SEVERITY")
    require(f["Decision confidence"] in {"low", "medium", "high"}, "CRITICAL_CONFIDENCE")
    intro = re.fullmatch(r"PR #([1-9][0-9]*) / OAP objective ([0-9]{3}-[a-z]{1,2})", f["Introduced by"])
    require(intro is not None, "CRITICAL_PR_IDENTITY")
    if objective is not None:
        require(intro[2] == objective and int(intro[1]) == pr, "CRITICAL_PR_IDENTITY")
    sections = section_map(body, "### ")
    require(set(sections) == set(CRIT_SECTIONS), "CRITICAL_SECTIONS")
    for key in CRIT_SECTIONS:
        require(meaningful(sections[key].strip()), "CRITICAL_SECTION_EMPTY", key)
    require(sections["Strategic attestation"].strip() == "ALL FIVE CRITICAL-ENTRY CONDITIONS SATISFIED", "CRITICAL_ATTESTATION")
    require(sections["Human disposition"].strip() == "PENDING — append separately; do not edit this entry.", "AGENT_HUMAN_DISPOSITION")
    require(sections["Resolution"].strip() == "PENDING — cleared only by the latest appended human ACCEPTED disposition.", "AGENT_HUMAN_DISPOSITION")


def critical_state(data, *, verified_humans=()):
    top = section_map(data.decode("utf-8"))
    entries, humans, duplicates, updates = {}, {}, [], []
    for title, body in top.items():
        match = re.match(r"^(CRIT-[0-9]{4}) — ", title)
        if match:
            ident = match[1]
            if ident in entries:
                duplicates.append(ident)
            require(ident not in entries, "DUPLICATE_CRITICAL_ID")
            # Preserve canonical schema validation even after legitimate growth.
            critical_payload(("## " + title + "\n" + body).encode(), ident)
            entries[ident] = fields(body, bold=True)["Required human gate"]
        elif title.startswith("HUMAN ADJUDICATION"):
            m = re.fullmatch(r"HUMAN ADJUDICATION — (CRIT-[0-9]{4}) — ([0-9]{4}-[0-9]{2}-[0-9]{2})", title)
            require(m is not None and m[1] in entries, "HUMAN_RECORD_ID")
            try:
                dt.date.fromisoformat(m[2])
            except ValueError as e:
                raise OAPError("HUMAN_RECORD_DATE") from e
            f = fields(body)
            require(f.get("Decision") in DISPOSITIONS, "HUMAN_DISPOSITION_VALUE")
            require(meaningful(f.get("Authority")), "HUMAN_AUTHORITY_MISSING")
            require("Conditions or required follow-up" in f and "Evidence/reference" in f, "HUMAN_RECORD_FIELDS")
            record_hash = digest(("## " + title + "\n" + body).encode())
            humans[m[1]] = {"decision": f["Decision"], "provenance_verified": record_hash in verified_humans}
        elif title.startswith("MITIGATION UPDATE"):
            m = re.match(r"MITIGATION UPDATE — (CRIT-[0-9]{4}) — ", title)
            require(m and m[1] in entries, "MITIGATION_ID")
            critical_payload(("## " + title + "\n" + body).encode(), m[1], "UPDATE")
            updates.append(m[1])
    accepted = [i for i, h in humans.items() if h["decision"] == "ACCEPTED" and h["provenance_verified"]]
    return {"ids": list(entries), "duplicates": duplicates, "latest_human": humans,
            "accepted": accepted, "open": [i for i in entries if i not in accepted],
            "gates": entries, "mitigation_updates": updates,
            "provenance_note": "Markdown names do not authenticate humans; only externally verified records can clear a gate."}


def gate(state, applicable, *, external=False, human_authorized=False):
    require(all(i in state["ids"] for i in applicable), "UNKNOWN_CRITICAL_GATE")
    require(not set(applicable).intersection(state["open"]), "OPEN_HUMAN_GATE")
    require(not external or human_authorized, "SEPARATE_HUMAN_AUTHORITY_REQUIRED")


def governance(repo, mode="bootstrap", accepted_ref=None, allowed_changes=(), strategy=None):
    repo = safe_path(repo, kind="dir")
    m = jsread(repo / "oap/governance/MANIFEST.json")
    require(m.get("schema_version") == 1 and m.get("coding_read_set") == READ_SET, "GOVERNANCE_READ_SET")
    source_lock = jsread(repo / "oap/bootstrap-sources.lock.json")
    for item in source_lock["sources"]:
        b = read(repo / item["installed"])
        require(len(b) == item["bytes"] and digest(b) == item["sha256"], "IMMUTABLE_SOURCE_DRIFT", item["source"])
    for rel, expected in m["identities"].items():
        require(digest(read(repo / rel)) == expected["sha256"], "GOVERNANCE_DRIFT", rel)
        require(len(read(repo / rel)) == expected["bytes"], "GOVERNANCE_SIZE", rel)
    require(set(GOV_SOURCE + READ_SET).issubset(m["identities"]), "GOVERNANCE_IDENTITY_COVERAGE")
    require(m.get("tokenizer") == "UNMEASURED" or meaningful(m.get("tokenizer")), "TOKENIZER_PROVENANCE")
    budgets = {READ_SET[0]: 2048, READ_SET[1]: 12000, READ_SET[2]: 20000, READ_SET[3]: 10000}
    for rel, bound in budgets.items():
        require(len(read(repo / rel)) <= bound, "CONTEXT_BUDGET", rel)
    total = sum(len(read(repo / p)) for p in READ_SET)
    require(total <= 50000 and total == m["coding_bytes"], "CONTEXT_BUDGET_TOTAL")
    compact = b"\n".join(read(repo / p) for p in READ_SET).decode()
    for i in range(1, 15):
        require(f"LR-{i:03}" in compact and f"LR-{i:03}" in m["coverage"], "MISSING_LR_COVERAGE")
    for clause, source in m["coverage"].items():
        require(source["file"] in m["identities"], "COVERAGE_REFERENCE")
        require(clause in read(repo / source["file"]).decode(), "MISSING_COMPACT_CLAUSE", clause)
        require(source.get("source") and source.get("comparison"), "COVERAGE_MEANING_MISSING")
    distillation = read(repo / 'oap/governance/DISTILLATION-MAP.md').decode()
    for source in GOV_SOURCE:
        require(m['identities'][source]['sha256'] in distillation, 'DISTILLATION_SOURCE_STALE', source)
    require(m['identities']['ARCHITECTURE.md']['sha256'] in read(repo/'ARCHITECTURE-for-agents.md').decode(), 'COMPACT_SOURCE_STALE')
    live = read(repo / "CRITICAL.md")
    seed = read(repo / "docs/bootstrap/CRITICAL.md")
    require(live.startswith(seed), "CRITICAL_SEED_PREFIX")
    if mode == "bootstrap":
        for p in ("PLAN.md", "ARCHITECTURE.md", "CRITICAL.md"):
            require(read(repo / p) == read(repo / "docs/bootstrap" / p), "BOOTSTRAP_SOURCE_DRIFT", p)
    else:
        require(accepted_ref is not None, "TRUSTED_REF_REQUIRED")
        accepted = json.loads(git_blob(repo, accepted_ref, "oap/governance/MANIFEST.json"))
        require(live.startswith(git_blob(repo, accepted_ref, "CRITICAL.md")), "CRITICAL_HISTORY_REWRITE")
        require(read(repo / "PLAN.md") == git_blob(repo, accepted_ref, "PLAN.md"), "PROTECTED_PLAN_CHANGE")
        changes = []
        for p in set(accepted["identities"]) | set(m["identities"]):
            if read(repo / p) != git_blob(repo, accepted_ref, p):
                changes.append(p)
        if read(repo/'oap/governance/MANIFEST.json') != git_blob(repo, accepted_ref, 'oap/governance/MANIFEST.json'):
            changes.append('oap/governance/MANIFEST.json')
        require(mode == "candidate-review" or not changes, "UNACCEPTED_GOVERNANCE")
        require(set(changes).issubset(allowed_changes), "UNORDERED_GOVERNANCE_CHANGE")
        # Accepted source integrity is checked against Git, not candidate expected values.
        require(read(repo / "oap/bootstrap-sources.lock.json") == git_blob(repo, accepted_ref, "oap/bootstrap-sources.lock.json"), "SOURCE_LOCK_REWRITE")
    if strategy is not None:
        st = strategic_path(strategy, repo=repo, kind="dir")
        for p in ("AGENTS.md", "OAP-COMMUNICATION-strategic.md", "strategic_model_init_material.md"):
            rel = "oap/strategic-instructions/" + p
            expected = git_blob(repo, accepted_ref, rel) if mode == "candidate-review" else read(repo / rel)
            require(read(st / p) == expected, "STRATEGIC_COPY_DRIFT", p)
        for p in ("PLAN.md", "ARCHITECTURE.md", "CRITICAL.md"):
            require(not (st / p).exists(), "PRIVATE_CANONICAL_MIRROR")
    critical_state(live)
    return {"structure": "valid", "coding_bytes": total, "tokens": "UNMEASURED",
            "mode": mode, "semantic_proof": False, "human_authorization_proof": False}


PROTECTED_GOVERNANCE_PATHS = (
    "PLAN.md", "ARCHITECTURE.md", "CRITICAL.md",
    "oap/bootstrap-sources.lock.json", "docs/bootstrap",
)

# The single protected path an explicitly authorized current-source order may
# revise; every other protected path stays unconditionally protected.
ARCHITECTURE_REVISION_PATH = "ARCHITECTURE.md"


def architecture_revision_allows(repo, order_meta, accepted_ref):
    """True iff this order explicitly authorizes a current ARCHITECTURE.md revision.

    Bound to the pinned order and one literal trusted accepted ref: the
    architecture_revision block must be present, ``authorized`` must be True,
    its ``accepted_ref`` must equal the literal trusted ref, and its
    ``old_sha256`` must equal the SHA-256 of the accepted ref's ARCHITECTURE.md
    blob. A missing, forged or mutated authorization never authorizes the
    protected path; every other protected path is unaffected.
    """
    rev = order_meta.get("architecture_revision")
    if not isinstance(rev, dict) or rev.get("authorized") is not True:
        return False
    if rev.get("accepted_ref") != accepted_ref:
        return False
    old = str(rev.get("old_sha256") or "")
    if not HASH_RE.fullmatch(old):
        return False
    try:
        accepted_arch = digest(git_blob(repo, accepted_ref, ARCHITECTURE_REVISION_PATH))
    except OAPError:
        return False
    return old == accepted_arch


def ordered_governance_paths(order_data):
    """Extract the exact allowed source-path set from one order's Governance section."""
    sections = section_map(order_data.decode())
    require("Governance" in sections, "ORDER_SECTION", "Governance")
    paths = []
    for line in sections["Governance"].splitlines():
        line = line.strip()
        if line.startswith("- "):
            path = line[2:].strip()
            require(re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", path), "GOVERNANCE_PATH_SHAPE", path)
            paths.append(path)
    require(paths, "GOVERNANCE_PATHS_EMPTY")
    require(len(set(paths)) == len(paths), "GOVERNANCE_PATHS_DUPLICATE")
    return paths


def candidate_review(repo, order_path, accepted_ref, *, order_id=None, order_sha256=None):
    """Order-bound shared candidate review against one literal trusted ref.

    The authorization is bound to the immutable committed order: its
    governance_ref must be the literal trusted accepted ref and its
    governance identity map must equal the trusted ref's manifest (accepted
    source integrity comes from Git, never from candidate self-hashes). The
    allowed change set is exactly the order's Governance bullet list, trusted
    only when the order bytes match the explicitly pinned published digest
    (a mutated allowlist cannot authorize anything else); protected sources
    and unlisted paths are rejected.
    """
    repo = safe_path(repo, kind="dir")
    require(COMMIT_RE.fullmatch(str(accepted_ref or "")), "TRUSTED_REF_REQUIRED")
    require(HASH_RE.fullmatch(str(order_sha256 or "")), "ORDER_DIGEST_REQUIRED")
    order_file = safe_path(repo / order_path, kind="file")
    data = read(order_file)
    require(digest(data) == order_sha256, "ORDER_DIGEST_MISMATCH")
    m = validate_order(data, repo, order_id, Path(order_path).name)
    require(m.get("governance_ref") == accepted_ref, "ORDER_GOVERNANCE_REF_MISMATCH")
    paths = ordered_governance_paths(data)
    still_protected = set(PROTECTED_GOVERNANCE_PATHS)
    if architecture_revision_allows(repo, m, accepted_ref):
        still_protected.discard(ARCHITECTURE_REVISION_PATH)
    require(not set(paths) & still_protected, "PROTECTED_PATH_IN_ALLOWLIST")
    current = jsread(repo / "oap/governance/MANIFEST.json")
    accepted_manifest = json.loads(git_blob(repo, accepted_ref, "oap/governance/MANIFEST.json"))
    known = set(current["identities"]) | set(accepted_manifest["identities"]) | {"oap/governance/MANIFEST.json"}
    require(set(paths) <= known, "UNORDERED_GOVERNANCE_CHANGE")
    result = governance(repo, "candidate-review", accepted_ref, paths)
    return {"result": "candidate review valid", "order": m["id"], "order_path": order_path,
            "accepted_ref": accepted_ref, "allowed_changes": paths, "governance": result}


def validate_order(data, repo, ident=None, filename=None):
    m = metadata(data, "oap-metadata")
    validate_id(m.get("id"))
    if ident:
        require(m["id"] == ident, "ORDER_ID_MISMATCH")
    if filename:
        require(re.fullmatch(re.escape(m["id"]) + r"-[a-z0-9]+(?:-[a-z0-9]+)*\.md", filename), "ORDER_FILENAME")
    require(m.get("status") == "FINAL", "ORDER_NOT_FINAL")
    for k in ("title", "repository", "default_branch", "branch", "phase", "local_work", "prior_review"):
        require(meaningful(m.get(k)), "ORDER_UNRESOLVED_FIELD", k)
    require(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", m["repository"]), "REPOSITORY_ID")
    require(m.get("objective") == m["id"][:3], "OBJECTIVE_MISMATCH")
    require(SHA_RE.fullmatch(str(m.get("base_sha", ""))), "ORDER_BASE_SHA")
    is_a = m["id"].endswith("-a")
    require(m.get("pr_mode") == ("CREATE_NEW_PR" if is_a else "AMEND_EXISTING_PR"), "PR_MODE")
    require(m.get("pr") is None if is_a else type(m.get("pr")) is int and m["pr"] > 0, "PR_IDENTITY")
    require(m["branch"] != m["default_branch"] and not m["branch"].startswith("-"), "BRANCH_BOUNDARY")
    require(isinstance(m.get("provenance"), list) and m["provenance"], "MISSING_PROVENANCE")
    for p in m["provenance"]:
        require(p.get("kind") in "HAEIC" and len(p["kind"]) == 1 and meaningful(p.get("reference")), "INVALID_PROVENANCE")
    require(m.get("decision_class") in ("D0", "D1", "D2"), "DECISION_CLASS")
    if m["decision_class"] == "D2":
        require(m.get("safe_preparation") is True and m.get("real_boundary_blocked") is True, "D2_BOUNDARY_BLOCKED")
    require(isinstance(m.get("dependencies"), list) and all(re.fullmatch(r"[0-9]{3}", str(x)) for x in m["dependencies"]), "DEPENDENCIES")
    require(isinstance(m.get("lr"), list) and m["lr"] and set(m["lr"]).issubset({f"LR-{i:03}" for i in range(1, 15)}), "ORDER_LR")
    require(isinstance(m.get("relevant_gates"), list), "RELEVANT_GATES")
    require(isinstance(m.get("required_checks"), list) and m["required_checks"] and all(meaningful(c) for c in m["required_checks"]), "REQUIRED_CHECKS")
    # An immutable historical order names the governance at its original base.
    current = json.loads(git_blob(repo, m.get('governance_ref', m['base_sha']), 'oap/governance/MANIFEST.json'))
    require(m.get("governance") == {p: x["sha256"] for p, x in current["identities"].items()}, "ORDER_GOVERNANCE_IDENTITY")
    sections = section_map(data.decode())
    for k in ORDER_SECTIONS:
        require(k in sections, "ORDER_SECTION", k)
        require(k == "Deferred human adjudication" or sections[k].strip(), "ORDER_SECTION", k)
    require(meaningful(sections['Current verified state'].strip()), "ORDER_CURRENT_STATE_UNRESOLVED")
    # Metadata and control sections must be resolved; arbitrary quoted fixture text is data.
    dha = re.findall(r"(?m)^- Decision: (.+)$", sections["Deferred human adjudication"])
    require(len(dha) == 1, "DHA_DECLARATION")
    require(dha[0] == "NONE" or re.fullmatch(r"APPEND CRIT-[0-9]{4}", dha[0]), "DHA_DECLARATION")
    m["dha"] = dha[0]
    update = re.findall(r"(?m)^- Mitigation update: (.+)$", sections["Deferred human adjudication"])
    require(len(update) <= 1, "MITIGATION_DECLARATION")
    if update:
        require(dha[0] == "NONE" and re.fullmatch(r"UPDATE CRIT-[0-9]{4}", update[0]), "MITIGATION_DECLARATION")
    action = dha[0] if dha[0] != "NONE" else (update[0] if update else None)
    require(m["decision_class"] != "D1" or action is not None or m["relevant_gates"], "UNREGISTERED_D1")
    if action:
        op, crit = action.split()
        payload = fenced(data, "critical-entry" if op == "APPEND" else "critical-update")
        require(m.get("critical_payload_bytes") == len(payload) and m.get("critical_payload_sha256") == digest(payload), "CRITICAL_PAYLOAD_HASH")
        require(type(m.get("critical_prior_bytes")) is int and m["critical_prior_bytes"] >= 0 and HASH_RE.fullmatch(str(m.get("critical_prior_sha256", ""))), "CRITICAL_PRIOR_REFERENCE")
        critical_payload(payload, crit, op, m["id"] if op == "APPEND" else None, m["pr"])
        m["critical_action"], m["critical_id"], m["payload"] = op, crit, payload
    else:
        require(b"critical-entry\n" not in data and b"critical-update\n" not in data, "UNAUTHORIZED_CRITICAL_PAYLOAD")
    return m


class GitHub:
    """Read-only gh boundary. Tests inject an explicit fake executable."""
    def __init__(self, repository, executable="gh"):
        require(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository), "REPOSITORY_ID")
        self.repository, self.executable = repository, executable

    def api(self, suffix):
        endpoint = f"repos/{self.repository}" + (f"/{suffix}" if suffix else "")
        p = subprocess.run([self.executable, "api", endpoint], capture_output=True, timeout=30)
        require(p.returncode == 0, "REMOTE_UNVERIFIED")
        try:
            return json.loads(p.stdout)
        except ValueError as e:
            raise OAPError("REMOTE_INVALID_JSON") from e

    def pr(self, number):
        value = self.api(f"pulls/{number}")
        base_repo = value.get("base", {}).get("repo", {})
        require(value.get("number") == number, "REMOTE_PR_IDENTITY")
        if base_repo.get("full_name") != self.repository:
            canonical = self.api("")
            require(type(canonical.get("id")) is int and canonical["id"] > 0
                    and type(base_repo.get("id")) is int
                    and base_repo["id"] == canonical["id"]
                    and isinstance(canonical.get("full_name"), str)
                    and base_repo.get("full_name") == canonical.get("full_name"),
                    "REMOTE_PR_IDENTITY")
        return value

    def matches_repository(self, repository):
        """Resolve a historical name through GitHub, never a local alias list."""
        if repository == self.repository:
            return True
        current = self.api("")
        historical = GitHub(repository, self.executable).api("")
        return (type(current.get("id")) is int and current["id"] > 0
                and type(historical.get("id")) is int
                and current["id"] == historical["id"]
                and isinstance(current.get("full_name"), str)
                and current["full_name"] == historical.get("full_name"))

    def branch_prs(self, branch):
        from urllib.parse import quote
        return self.api("pulls?state=all&head=" + quote(self.repository.split("/")[0] + ":" + branch, safe=""))


def _commit_identity(repo, commit, path):
    """Return the exact Git object identity and bytes for one committed path."""
    require(COMMIT_RE.fullmatch(commit), "RECOVERY_COMMIT_ID")
    data = git_blob(repo, commit, path)
    blob = git(repo, "rev-parse", f"{commit}:{path}").decode().strip()
    require(COMMIT_RE.fullmatch(blob), "RECOVERY_BLOB_ID")
    return {"blob": blob, "bytes": len(data), "sha256": digest(data), "data": data}


def _commit_parent_and_only_path(repo, commit, parent, path, *, code="REPORT_PARENT"):
    parents = git(repo, "rev-list", "--parents", "-n", "1", commit).decode().split()
    require(len(parents) == 2 and parents[1] == parent, code)
    require(_commit_paths(repo, commit) == [path], "REPORT_ONLY_PATH")


def _recovery_path(path, kind, ident):
    """Validate the only two path shapes a recovery receipt may name."""
    code = {"reports": "RECOVERY_REPORT_PATH", "orders": "RECOVERY_ORDER_PATH"}[kind]
    require(isinstance(path, str), code)
    parsed = Path(path)
    require(not parsed.is_absolute() and str(parsed) == path and len(parsed.parts) == 3,
            code)
    require(parsed.parts[:2] == ("oap", kind), code)
    match = TRANSCRIPT_FILENAME_RE.fullmatch(parsed.name)
    require(match is not None and match["id"] == ident, code)
    return parsed


def _committed_recovery_path(repo, revision, kind, ident, declared):
    """Bind a receipt path to the unique matching path in the named tree."""
    code = {"reports": "RECOVERY_REPORT_PATH", "orders": "RECOVERY_ORDER_PATH"}[kind]
    paths = []
    for path in git(repo, "ls-tree", "-r", "--name-only", revision, "--", "oap/" + kind).decode("utf-8", "strict").splitlines():
        parsed = Path(path)
        match = TRANSCRIPT_FILENAME_RE.fullmatch(parsed.name)
        if len(parsed.parts) == 3 and parsed.parts[:2] == ("oap", kind) and match and match["id"] == ident:
            paths.append(path)
    require(len(paths) == 1 and paths[0] == declared, code)


def _prove_transcript_recovery_context(repo, publication, new_order, new_order_data,
                                       new_order_path, prior_report, prior_report_path,
                                       *, revision, index, report_data, report_path):
    """Bind quarantine to the selected transcript tree and its ancestry."""
    resolved = _revision(repo, "HEAD" if index else revision)
    entries, _ = _transcript_entries(repo, index=index, revision=resolved)
    orders = _parse_transcript_files(entries, "orders")
    require(new_order["id"] in orders, "RECOVERY_ORDER_NOT_SELECTED")
    selected_order_path, selected_order_data = orders[new_order["id"]]
    require(selected_order_path == new_order_path and selected_order_data == new_order_data,
            "RECOVERY_ORDER_SELECTION")
    ordered = _transcript_order(list(orders))
    prior_id = new_order["prior_report_recovery"]["prior_id"]
    require(prior_id in ordered and ordered.index(new_order["id"]) == ordered.index(prior_id) + 1,
            "RECOVERY_TRANSCRIPT_SEQUENCE")
    require(report_path == prior_report_path and report_data == prior_report["data"],
            "RECOVERY_REPORT_SELECTION")
    require(publication != resolved or index, "RECOVERY_TRANSCRIPT_CHRONOLOGY")
    require(git(repo, "merge-base", "--is-ancestor", publication, resolved, check=False).returncode == 0,
            "RECOVERY_TRANSCRIPT_ANCESTRY")

    # A committed correction must have been introduced by a descendant commit
    # after the fixed publication. An index correction is necessarily uncommitted
    # during pre-publication review, so its staged addition is the evidence.
    introductions = git(repo, "log", "--reverse", "--format=%H", "--diff-filter=A",
                        resolved, "--", new_order_path).decode().splitlines()
    exists_in_revision = git(repo, "cat-file", "-e", f"{resolved}:{new_order_path}", check=False).returncode == 0
    if index and not exists_in_revision:
        staged = git(repo, "diff", "--cached", "--name-status", "-z", "--", new_order_path, check=False)
        require(staged.returncode == 0 and b"\0" in staged.stdout and
                staged.stdout.split(b"\0", 1)[0] in (b"A", b"M"),
                "RECOVERY_TRANSCRIPT_CHRONOLOGY")
    else:
        require(len(introductions) == 1, "RECOVERY_TRANSCRIPT_CHRONOLOGY")
        introduced = introductions[0]
        require(introduced != publication and
                git(repo, "merge-base", "--is-ancestor", publication, introduced, check=False).returncode == 0 and
                git(repo, "merge-base", "--is-ancestor", introduced, resolved, check=False).returncode == 0,
                "RECOVERY_TRANSCRIPT_CHRONOLOGY")


def _historical_report_recovery(repo, new_order, new_order_data, *, remote=None,
                                transcript_revision=None, transcript_index=False,
                                transcript_report_data=None, transcript_report_path=None,
                                new_order_path=None, history_revision=None):
    """Prove a published invalid report can only be followed by its exact next order.

    This is deliberately a structural proof.  It never repairs or treats the prior
    report as accepted; callers use the returned quarantine record to keep that
    distinction visible in transcript output.
    """
    recovery = new_order.get("prior_report_recovery")
    require(isinstance(recovery, dict), "RECOVERY_LINKAGE_MISSING")
    require(recovery.get("schema_version") == FORWARD_RECOVERY_SCHEMA, "RECOVERY_SCHEMA")
    prior_id = recovery.get("prior_id")
    validate_id(prior_id)
    require(prior_id != new_order["id"], "RECOVERY_SAME_ID")
    require(recovery.get("classification") == "INVALID_QUARANTINED", "RECOVERY_CLASSIFICATION")
    require(recovery.get("corrective_id") == new_order["id"], "RECOVERY_CORRECTIVE_ID")
    require(meaningful(recovery.get("reason")), "RECOVERY_REASON")
    prior_objective, prior_suffix = prior_id.split("-", 1)
    objective, suffix = new_order["id"].split("-", 1)
    require(prior_objective == objective, "RECOVERY_NUMERIC_ADVANCE")
    require(suffix == suffix_next(prior_suffix), "RECOVERY_SUFFIX_SEQUENCE")
    require(recovery.get("repository") == new_order["repository"], "RECOVERY_REPOSITORY")
    require(recovery.get("branch") == new_order["branch"], "RECOVERY_BRANCH")
    require(type(new_order.get("pr")) is int and recovery.get("pr") == new_order["pr"], "RECOVERY_PR")
    report_path = str(_recovery_path(recovery.get("report_path"), "reports", prior_id))
    order_path = str(_recovery_path(recovery.get("order_path"), "orders", prior_id))
    require(Path(report_path).name == Path(order_path).name, "RECOVERY_ORDER_PATH")
    publication = recovery.get("publication_commit")
    implementation_parent = recovery.get("implementation_parent")
    require(COMMIT_RE.fullmatch(str(publication or "")), "RECOVERY_PUBLICATION_COMMIT")
    require(COMMIT_RE.fullmatch(str(implementation_parent or "")), "RECOVERY_IMPLEMENTATION_PARENT")
    require(recovery.get("validation_error") in FORWARD_RECOVERY_VALIDATION_ERRORS, "RECOVERY_VALIDATION_ERROR")
    parent_mismatch = recovery.get("validation_error") == "REPORT_PARENT"
    reported_head = recovery.get("reported_implementation_head")
    delta_commits = recovery.get("parent_delta_commits")
    delta_paths = recovery.get("parent_delta_paths")
    if parent_mismatch:
        # A parent-mismatch receipt must additionally pin the claimed code head
        # and the complete first-parent delta between it and the actual parent.
        require(COMMIT_RE.fullmatch(str(reported_head or "")), "RECOVERY_REPORTED_HEAD")
        require(reported_head != implementation_parent, "RECOVERY_REPORTED_HEAD")
        require(isinstance(delta_commits, list) and delta_commits and
                all(type(c) is str and COMMIT_RE.fullmatch(c) for c in delta_commits),
                "RECOVERY_PARENT_DELTA")
        require(isinstance(delta_paths, list) and len(delta_paths) == len(delta_commits) and
                all(type(p) is str and p for p in delta_paths), "RECOVERY_PARENT_DELTA")
    require(recovery.get("authority") and meaningful(recovery.get("authority")), "RECOVERY_AUTHORITY")
    require(recovery.get("evidence_scope") and meaningful(recovery.get("evidence_scope")), "RECOVERY_EVIDENCE_SCOPE")
    report_sha = recovery.get("report_sha256")
    require(HASH_RE.fullmatch(str(report_sha or "")), "RECOVERY_REPORT_SHA")
    order_sha = recovery.get("order_sha256")
    require(HASH_RE.fullmatch(str(order_sha or "")), "RECOVERY_ORDER_SHA")
    report_blob = recovery.get("report_blob")
    require(COMMIT_RE.fullmatch(str(report_blob or "")), "RECOVERY_REPORT_BLOB")
    _committed_recovery_path(repo, publication, "reports", prior_id, report_path)
    _committed_recovery_path(repo, publication, "orders", prior_id, order_path)
    prior_order = _commit_identity(repo, publication, order_path)
    prior_report = _commit_identity(repo, publication, report_path)
    require(prior_order["sha256"] == order_sha, "RECOVERY_ORDER_BYTES")
    require(prior_report["blob"] == report_blob, "RECOVERY_REPORT_BLOB")
    require(prior_report["sha256"] == report_sha, "RECOVERY_REPORT_BYTES")
    require(prior_report["bytes"] == len(prior_report["data"]), "RECOVERY_REPORT_BYTES")
    require(git(repo, "rev-parse", f"{publication}^{{commit}}").decode().strip() == publication, "RECOVERY_PUBLICATION_COMMIT")
    _commit_parent_and_only_path(repo, publication, implementation_parent, report_path,
                                 code="RECOVERY_REPORT_PARENT")
    events = [e for e in _report_history_events(repo, publication) if e["path"] == report_path]
    require(len(events) == 1 and events[0]["status"] == "A" and events[0]["commit"] == publication,
            "RECOVERY_REPORT_FIRST_PUBLICATION")
    prior_order_meta = validate_order(prior_order["data"], repo, prior_id, Path(order_path).name)
    prior_report_meta = metadata(prior_report["data"], "oap-report")
    require(prior_report_meta.get("id") == prior_id, "RECOVERY_REPORT_ID")
    require(prior_report_meta.get("order_path") == order_path, "RECOVERY_REPORT_ORDER")
    require(prior_report_meta.get("pr_mode") == prior_order_meta["pr_mode"], "RECOVERY_PRIOR_PR")
    require(prior_report_meta.get("pr") == new_order["pr"], "RECOVERY_PRIOR_PR")
    if prior_order_meta["pr_mode"] == "AMEND_EXISTING_PR":
        require(prior_report_meta.get("pr") == prior_order_meta["pr"], "RECOVERY_PRIOR_PR")
    if parent_mismatch:
        # The receipt quarantines the commit-parent defect only: the body must
        # itself be fully valid, and the first-parent chain from the claimed
        # code head to the actual parent must be exactly the pinned delta.
        require(prior_report_meta.get("implementation_head") == reported_head,
                "RECOVERY_REPORTED_HEAD")
        try:
            validate_report(prior_report["data"], prior_order_meta, prior_order["data"], order_path)
        except OAPError as error:
            require(False, "RECOVERY_VALIDATION_ERROR", error.code)
        # CRIT-0001 authorizes the parent-mismatch route one-off, for the
        # exact 058-a report corrected by 058-b only.  No other pair may use
        # it, even with a fully valid body and a fully proven delta chain.
        require(new_order["id"] == "058-b" and prior_id == "058-a", "RECOVERY_SCOPE")
        require(git(repo, "merge-base", "--is-ancestor", reported_head,
                    implementation_parent, check=False).returncode == 0,
                "RECOVERY_PARENT_DELTA")
        chain = git(repo, "rev-list", "--first-parent", "--reverse",
                    f"{reported_head}..{implementation_parent}").decode().split()
        require(chain == delta_commits, "RECOVERY_PARENT_DELTA")
        for delta_commit, delta_path in zip(delta_commits, delta_paths):
            changed = git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r",
                          delta_commit).decode()
            require(changed.splitlines() == [delta_path], "RECOVERY_PARENT_DELTA_PATH")
    else:
        require(prior_report_meta.get("implementation_head") == implementation_parent,
                "RECOVERY_IMPLEMENTATION_PARENT")
        try:
            validate_report(prior_report["data"], prior_order_meta, prior_order["data"], order_path)
        except OAPError as error:
            require(error.code == recovery.get("validation_error"), "RECOVERY_VALIDATION_ERROR", error.code)
        else:
            raise OAPError("RECOVERY_PRIOR_REPORT_VALID")

    if transcript_revision is not None:
        require(isinstance(new_order_data, bytes) and isinstance(transcript_report_data, bytes),
                "RECOVERY_TRANSCRIPT_SELECTION")
        require(isinstance(new_order_path, str), "RECOVERY_ORDER_PATH")
        _prove_transcript_recovery_context(
            repo, publication, new_order, new_order_data, new_order_path, prior_report, report_path,
            revision=transcript_revision, index=transcript_index,
            report_data=transcript_report_data, report_path=transcript_report_path,
        )

    # The history checker is an independent proof that existing incidents and the
    # old report path remain frozen; it does not validate report check claims.
    # Transcript ancestry is checked first so a disconnected tree cannot hide
    # behind a copied report path and receive a less-specific history error.
    _RECOVERY_IN_FLIGHT.add(report_path)
    try:
        check_report_history(repo, publication, require_manifest=True)
        pinned_revision = history_revision or (
            "HEAD" if transcript_revision is None else transcript_revision)
        check_report_history(repo, pinned_revision, index=transcript_index, require_manifest=True)
    finally:
        _RECOVERY_IN_FLIGHT.discard(report_path)

    if remote is not None:
        require(remote.repository == new_order["repository"], "RECOVERY_REMOTE_REPOSITORY")
        pr = remote.pr(new_order["pr"])
        require(pr.get("state") == "open" and pr.get("merged") is not True and not pr.get("draft", False),
                "RECOVERY_PR_NOT_OPEN")
        require(pr.get("head", {}).get("sha") == publication and pr.get("head", {}).get("ref") == new_order["branch"],
                "RECOVERY_REMOTE_HEAD")
        require(pr.get("base", {}).get("ref") == new_order["default_branch"], "RECOVERY_REMOTE_BASE")
        require(pr.get("base", {}).get("repo", {}).get("full_name") == new_order["repository"], "RECOVERY_REMOTE_REPOSITORY")
        peers = remote.branch_prs(new_order["branch"])
        require(len(peers) == 1 and peers[0].get("number") == new_order["pr"], "RECOVERY_DUPLICATE_PR")
    return {
        "result": "forward recovery structurally proved",
        "id": new_order["id"],
        "prior_id": prior_id,
        "classification": "INVALID_QUARANTINED",
        "validation_error": recovery.get("validation_error"),
        "publication_commit": publication,
        "report_path": report_path,
        "order_path": order_path,
        "report_blob": report_blob,
        "report_sha256": report_sha,
        "order_sha256": order_sha,
        "remote_verified": remote is not None,
    }


def prove_forward_report_recovery(repo, ident, *, remote=None, order_data=None, order_path=None,
                                  transcript_revision=None, transcript_index=False,
                                  transcript_report_data=None, transcript_report_path=None):
    """Public structural recovery entry point used by publication and transcripts."""
    repo = Path(repo)
    validate_id(ident)
    if order_data is None:
        path = matching(repo, "orders", ident)
        require(path is not None, "ACTIVE_ORDER_MISSING")
        order_path, order_data = str(path.relative_to(repo)), read(path)
    else:
        require(isinstance(order_path, str), "RECOVERY_ORDER_PATH")
    _recovery_path(order_path, "orders", ident)
    current_order_path = order_path
    order = validate_order(order_data, repo, ident, Path(order_path).name)
    return _historical_report_recovery(
        repo, order, order_data, remote=remote,
        transcript_revision=transcript_revision, transcript_index=transcript_index,
        transcript_report_data=transcript_report_data, transcript_report_path=transcript_report_path,
        new_order_path=current_order_path,
    )


MERGED_TAIL_CLASSIFICATION = "PUBLISHED_POST_MERGE_BRANCH_REPORT"
MERGED_TAIL_ACCEPTANCE = "PUBLICATION_EVIDENCE_ONLY_NOT_SCIENTIFIC_ACCEPTANCE"
MERGED_TAIL_RECEIPT_FIELDS = (
    "prior_id", "pr", "frozen_pr_head", "merge_commit", "retained_branch",
    "publication_commit", "implementation_parent", "report_path", "report_sha256",
    "order_path", "order_sha256", "classification", "acceptance",
)


def merged_tail_receipt(repo, ident, incoming=None):
    """Find the explicit merged-tail receipt binding one prior report.

    The receipt lives in the oap-metadata block of exactly one order (the
    next-objective order that requires the prior tail). An explicitly passed
    incoming receipt (the not-yet-written source order at first publication
    or dry run) is preferred; otherwise the published order files on disk
    are scanned (publication is the order write then active write, not a
    Git commit; an order may remain uncommitted until the implementation
    commit).
    The receipt is data, not authority: every bound fact is re-proven by
    merged_tail_proof.
    """
    validate_id(ident)
    if incoming is not None:
        require(isinstance(incoming, dict), "MERGED_TAIL_RECEIPT_REQUIRED")
        require(incoming.get("prior_id") == ident, "MERGED_TAIL_RECEIPT_REQUIRED")
        return (None, None, incoming)
    found = None
    orders_dir = Path(repo) / "oap" / "orders"
    if orders_dir.exists():
        for path in sorted(orders_dir.iterdir()):
            if not TRANSCRIPT_FILENAME_RE.fullmatch(path.name):
                continue
            try:
                meta = metadata(read(path), "oap-metadata")
            except OAPError:
                continue
            receipt = meta.get("merged_tail_recovery")
            if isinstance(receipt, dict) and receipt.get("prior_id") == ident:
                require(found is None, "MERGED_TAIL_RECEIPT_AMBIGUOUS")
                found = (str(path.relative_to(repo)), meta, receipt)
    return found


def merged_tail_proof(repo, ident, receipt, *, remote, default_branch):
    """Prove one explicitly bound post-merge branch publication end to end.

    Recognizes only the explicit merged-tail case: a merged same-repository PR
    whose frozen head is an ancestor of a later report commit on the original
    retained branch, with that merge on the current default branch. The result
    is publication evidence only: never integrated, accepted or scientific.
    """
    repo = Path(repo)
    require(remote is not None, "MERGED_TAIL_REMOTE_REQUIRED")
    require(isinstance(receipt, dict), "MERGED_TAIL_RECEIPT_REQUIRED")
    require(receipt.get("prior_id") == ident, "MERGED_TAIL_RECEIPT_REQUIRED")
    for key in MERGED_TAIL_RECEIPT_FIELDS:
        require(key in receipt, "MERGED_TAIL_RECEIPT_REQUIRED", key)
    require(type(receipt["pr"]) is int and receipt["pr"] > 0, "MERGED_TAIL_RECEIPT_REQUIRED", "pr")
    for key in ("frozen_pr_head", "merge_commit", "publication_commit", "implementation_parent"):
        require(COMMIT_RE.fullmatch(str(receipt[key] or "")), "MERGED_TAIL_RECEIPT_REQUIRED", key)
    for key in ("retained_branch", "report_path", "order_path"):
        require(meaningful(receipt[key]), "MERGED_TAIL_RECEIPT_REQUIRED", key)
    require(HASH_RE.fullmatch(str(receipt["report_sha256"] or "")), "MERGED_TAIL_RECEIPT_REQUIRED", "report_sha256")
    require(HASH_RE.fullmatch(str(receipt["order_sha256"] or "")), "MERGED_TAIL_RECEIPT_REQUIRED", "order_sha256")
    require(receipt.get("classification") == MERGED_TAIL_CLASSIFICATION, "MERGED_TAIL_CLASSIFICATION")
    require(receipt.get("acceptance") == MERGED_TAIL_ACCEPTANCE, "MERGED_TAIL_ACCEPTANCE")
    require(meaningful(default_branch), "MERGED_TAIL_RECEIPT_REQUIRED", "default_branch")
    report_path = str(receipt["report_path"])
    order_path = str(receipt["order_path"])
    _recovery_path(report_path, "reports", ident)
    _recovery_path(order_path, "orders", ident)

    publication = receipt["publication_commit"]
    parent = receipt["implementation_parent"]
    # Exact report parent, only changed path and content at the publication.
    git(repo, "cat-file", "-e", publication + "^{commit}")
    parents = git(repo, "rev-list", "--parents", "-n", "1", publication).decode().split()
    require(len(parents) == 2 and parents[1] == parent, "MERGED_TAIL_REPORT_PARENT")
    require(_commit_paths(repo, publication) == [report_path], "MERGED_TAIL_REPORT_ONLY_PATH")
    report_bytes = git_blob(repo, publication, report_path)
    require(digest(report_bytes) == receipt["report_sha256"], "MERGED_TAIL_REPORT_BYTES")
    # Exact original order: bytes at the publication and preserved at HEAD.
    order_bytes = git_blob(repo, publication, order_path)
    require(digest(order_bytes) == receipt["order_sha256"], "MERGED_TAIL_ORDER_BYTES")
    head = _revision(repo, "HEAD")
    require(git(repo, "cat-file", "-e", f"{head}:{order_path}", check=False).returncode == 0,
            "MERGED_TAIL_ORDER_DRIFT")
    require(git_blob(repo, head, order_path) == order_bytes, "MERGED_TAIL_ORDER_DRIFT")
    # Frozen PR head is a real ancestor of the later report commit.
    require(git(repo, "merge-base", "--is-ancestor", receipt["frozen_pr_head"], publication, check=False).returncode == 0,
            "MERGED_TAIL_FROZEN_HEAD_ANCESTRY")
    # Merge ancestry on the current default: exact PR-merge shape (frozen head
    # is the second parent) and the merge on the live default branch.
    git(repo, "cat-file", "-e", receipt["merge_commit"] + "^{commit}")
    merge_parents = git(repo, "rev-list", "--parents", "-n", "1", receipt["merge_commit"]).decode().split()
    require(len(merge_parents) == 3 and merge_parents[2] == receipt["frozen_pr_head"], "MERGED_TAIL_MERGE_SHAPE")
    require(git(repo, "merge-base", "--is-ancestor", receipt["frozen_pr_head"], receipt["merge_commit"], check=False).returncode == 0,
            "MERGED_TAIL_FROZEN_HEAD_ANCESTRY")
    default_head = remote.api("branches/" + default_branch)["commit"]["sha"]
    require(COMMIT_RE.fullmatch(str(default_head)), "MERGED_TAIL_DEFAULT_HEAD")
    compare = remote.api("compare/" + receipt["merge_commit"] + "..." + default_head)
    require(compare.get("status") in ("identical", "ahead"), "MERGED_TAIL_MERGE_NOT_ON_DEFAULT")
    # The current retained branch head equals the specified report commit.
    branch_api = remote.api("branches/" + receipt["retained_branch"].replace("%", "%25").replace("/", "%2F"))
    require(branch_api.get("commit", {}).get("sha") == publication, "MERGED_TAIL_RETAINED_BRANCH_HEAD")
    local_tip = git(repo, "rev-parse", "--verify", "--quiet", "refs/heads/" + receipt["retained_branch"], check=False)
    if local_tip.returncode == 0:
        require(local_tip.stdout.decode().strip() == publication, "MERGED_TAIL_RETAINED_BRANCH_HEAD")
    # Original same-repository PR identity, original branch/ref, real merged
    # state and the frozen head GitHub keeps at the merge point.
    pr = remote.pr(receipt["pr"])
    require(pr.get("number") == receipt["pr"], "MERGED_TAIL_PR_IDENTITY")
    require(pr.get("base", {}).get("repo", {}).get("full_name") == remote.repository, "MERGED_TAIL_PR_IDENTITY")
    require(pr.get("head", {}).get("repo", {}).get("full_name") == remote.repository, "MERGED_TAIL_PR_SAME_REPOSITORY")
    require(pr.get("head", {}).get("ref") == receipt["retained_branch"], "MERGED_TAIL_PR_BRANCH")
    # GitHub REST reports a merged PR as state "closed" with merged=true and a
    # merged_at timestamp; the merge commit itself is pinned below.
    require(pr.get("merged") is True and pr.get("state") == "closed", "MERGED_TAIL_NOT_MERGED")
    try:
        dt.datetime.fromisoformat(str(pr.get("merged_at", "")).replace("Z", "+00:00"))
    except ValueError as e:
        raise OAPError("MERGED_TAIL_NOT_MERGED") from e
    require(pr.get("head", {}).get("sha") == receipt["frozen_pr_head"], "MERGED_TAIL_FROZEN_HEAD")
    require(pr.get("merge_commit_sha") == receipt["merge_commit"], "MERGED_TAIL_MERGE_COMMIT")
    require(pr.get("base", {}).get("ref") == default_branch, "MERGED_TAIL_PR_BASE")
    # The report's check SHAs are ancestors of its recorded implementation head.
    report_meta = metadata(report_bytes, "oap-report")
    require(report_meta.get("id") == ident, "MERGED_TAIL_REPORT_ID")
    require(report_meta.get("implementation_head") == parent, "MERGED_TAIL_REPORT_PARENT")
    for check in report_meta.get("checks", []):
        require(git(repo, "merge-base", "--is-ancestor", str(check.get("sha", "")), parent, check=False).returncode == 0,
                "MERGED_TAIL_CHECK_SHA_ANCESTRY")
    try:
        observed = dt.datetime.fromisoformat(pr.get("created_at", "").replace("Z", "+00:00"))
        written = dt.datetime.fromisoformat(report_meta.get("pr_observed_at", ""))
        require(observed <= written, "MERGED_TAIL_PR_CREATED_AFTER_REPORT")
    except (ValueError, TypeError) as e:
        raise OAPError("MERGED_TAIL_PR_CREATED_AFTER_REPORT") from e
    return {
        "id": ident,
        "pr": receipt["pr"],
        "classification": MERGED_TAIL_CLASSIFICATION,
        "acceptance": MERGED_TAIL_ACCEPTANCE,
        "publication_commit": publication,
        "implementation_parent": parent,
        "frozen_pr_head": receipt["frozen_pr_head"],
        "merge_commit": receipt["merge_commit"],
        "retained_branch": receipt["retained_branch"],
        "report_path": report_path,
        "default_head": default_head,
        "evidence_scope": "explicit receipt proven against local Git and remote GitHub facts; publication evidence only",
    }


def transition(repo, new, remote, *, new_order_data=None, new_order_path=None, merged_tail_receipt_data=None):
    old_id = active_id(repo)
    if old_id == new["id"]:
        require(matching(repo, "reports", old_id) is None, "COMPLETED_REPLAY")
        if new.get("prior_report_recovery") is not None:
            prove_forward_report_recovery(repo, new["id"], remote=remote,
                                          order_data=new_order_data, order_path=new_order_path)
        return
    if old_id is None:
        require(new["id"] == "000-a", "INITIAL_ORDER_ID")
        require(not list((Path(repo) / "oap/orders").glob("*.md")) or matching(repo, "orders", new["id"]) is not None, "ORPHAN_HISTORY")
        require(remote.api('branches/'+new['default_branch'])['commit']['sha'] == new['base_sha'], 'STALE_DEFAULT_HEAD')
        return
    old_path = matching(repo, "orders", old_id)
    require(old_path is not None, "ACTIVE_ORDER_MISSING")
    old = validate_order(read(old_path), repo, old_id, old_path.name)
    recovery = new.get("prior_report_recovery")
    report_path = matching(repo, "reports", old_id)
    require(report_path is not None, "PRIOR_REPORT_MISSING")
    if recovery is not None:
        require(isinstance(recovery, dict) and recovery.get("prior_id") == old_id,
                "RECOVERY_ACTIVE_MISMATCH")
        proof = prove_forward_report_recovery(
            repo, new["id"], remote=remote, order_data=new_order_data, order_path=new_order_path,
        )
        require(str(report_path.relative_to(repo)) == proof["report_path"], "RECOVERY_REPORT_PATH")
        require(read(report_path) == git_blob(repo, proof["publication_commit"], proof["report_path"]),
                "RECOVERY_REPORT_BYTES")
    else:
        verify_report(repo, old_id, remote=remote, receipt=merged_tail_receipt_data)
    previous_report = metadata(read(report_path), "oap-report")
    pr = remote.pr(previous_report["pr"])
    if new["objective"] == old["objective"]:
        require(new["id"].split("-")[1] == suffix_next(old_id.split("-")[1]), "ROUND_SEQUENCE")
        require(new["branch"] == old["branch"] and new["pr"] == previous_report["pr"] and pr["state"] == "open", "SAME_PR_REQUIRED")
    else:
        require(int(new["objective"]) == int(old["objective"]) + 1 and new["id"].endswith("-a"), "OBJECTIVE_SEQUENCE")
        report_commit = git(repo, "log", "-1", "--format=%H", "--", str(report_path.relative_to(repo))).decode().strip()
        if pr.get("merged") is True and pr.get("head", {}).get("sha") != report_commit:
            # The prior PR was merged with a later report on the original
            # retained branch: a new-objective transition requires the
            # explicit merged-tail receipt on the incoming order, and the
            # full tuple is proven again by ancestry (no bypass).
            receipt = merged_tail_receipt_data or new.get("merged_tail_recovery")
            require(isinstance(receipt, dict) and receipt.get("prior_id") == old_id, "MERGED_TAIL_RECEIPT_REQUIRED")
            merged_tail_proof(repo, old_id, receipt, remote=remote, default_branch=new["default_branch"])
            # Preservation by ancestry: the original report commit must be
            # carried in the current branch history, not merely copied bytes.
            require(git(repo, "merge-base", "--is-ancestor", receipt["publication_commit"], "HEAD", check=False).returncode == 0,
                    "MERGED_TAIL_PRESERVATION_ANCESTRY")
        abandoned = new.get("prior_disposition") == "ABANDONED" and meaningful(new.get("abandonment_rationale")) and meaningful(new.get("dependency_reassessment")) and pr["state"] == "closed"
        require(pr.get("merged") is True or abandoned, "PRIOR_NOT_MERGED_OR_DISPOSED")
        default = remote.api("branches/" + new["default_branch"])
        require(default["commit"]["sha"] == new["base_sha"], "STALE_DEFAULT_HEAD")


def publish(repo, source, ident, *, strategy=None, accepted_ref=None, dry_run=False, remote=None, fault=None):
    repo = Path(repo)
    require(os.environ.get("OAP_ROLE") == "strategic", "ROLE_REQUIRED")
    data = read(source)
    m = validate_order(data, repo, ident, Path(source).name)
    governance(repo, "accepted-runtime", accepted_ref, strategy=strategy)
    current = jsread(repo / 'oap/governance/MANIFEST.json')
    require(m['governance'] == {p:x['sha256'] for p,x in current['identities'].items()}, 'STALE_ORDER_GOVERNANCE')
    require(remote is not None and remote.repository == m["repository"], "REMOTE_REQUIRED")
    target = repo / "oap/orders" / Path(source).name
    require(matching(repo, "reports", ident) is None, "COMPLETED_REPLAY")
    if dry_run:
        transition(repo, m, remote, new_order_data=data,
                   new_order_path=str(target.relative_to(repo)),
                   merged_tail_receipt_data=m.get("merged_tail_recovery"))
        if target.exists():
            require(read(target) == data, "IMMUTABLE_CONFLICT")
        return {"result": "valid dry run", "writes": 0}
    with lock(repo / "oap/.publish.lock"):
        transition(repo, m, remote, new_order_data=data,
                   new_order_path=str(target.relative_to(repo)),
                   merged_tail_receipt_data=m.get("merged_tail_recovery"))
        peers = remote.branch_prs(m["branch"])
        require(len(peers) <= 1, "DUPLICATE_PR")
        if m["pr_mode"] == "AMEND_EXISTING_PR":
            require(len(peers) == 1 and peers[0]["number"] == m["pr"], "SAME_PR_REQUIRED")
        elif peers:
            # Only identical recovery of a previously published a may adopt a PR.
            require(target.exists() and read(target) == data, "UNEXPECTED_EXISTING_PR")
        require(matching(repo, "orders", ident) in (None, target), "ORDER_FILENAME_CONFLICT")
        atomic(target, data, immutable=True)
        if fault:
            fault("order-written")
        atomic(repo / "oap/active", (ident + "\n").encode())
    return {"result": "published", "signal_sent": False, "id": ident}


def append_critical(repo, source, ident, *, accepted_ref, dry_run=False, fault=None):
    repo = Path(repo)
    require(os.environ.get("OAP_ROLE") == "coding", "ROLE_REQUIRED")
    aid = active_id(repo)
    require(aid is not None, "INACTIVE")
    opath = matching(repo, "orders", aid)
    require(opath is not None, "ACTIVE_ORDER_MISSING")
    order = validate_order(read(opath), repo, aid, opath.name)
    require(order.get("critical_id") == ident, "APPEND_NOT_AUTHORIZED")
    payload = read(source)
    require(payload == order["payload"], "APPEND_BYTES_MISMATCH")
    require(matching(repo, "reports", aid) is None, "REPORT_ALREADY_EXISTS")
    prior = git_blob(repo, accepted_ref, "CRITICAL.md")
    require(len(prior) == order["critical_prior_bytes"] and digest(prior) == order["critical_prior_sha256"], "UNTRUSTED_CRITICAL_BASE")
    require(prior.startswith(read(repo / "docs/bootstrap/CRITICAL.md")), "CRITICAL_SEED_PREFIX")
    state = critical_state(prior)
    if order["critical_action"] == "APPEND":
        require(ident not in state["ids"], "DUPLICATE_CRITICAL_ID")
    else:
        require(ident in state["ids"], "MITIGATION_ID")
    target = repo / "CRITICAL.md"
    def run():
        current = read(target)
        if current == prior + payload:
            return {"result": "already applied", "id": ident}
        require(current == prior, "CRITICAL_STALE_OR_REWRITTEN")
        critical_state(prior + payload)
        if dry_run:
            return {"result": "valid dry run", "writes": 0}
        if fault:
            fault("before-append")
        atomic(target, prior + payload)
        if fault:
            fault("after-append")
        return {"result": "appended", "id": ident}
    if dry_run:
        return run()
    with lock(repo / "oap/.critical.lock"):
        return run()


def validate_report(data, order, order_data, order_path):
    r = metadata(data, "oap-report")
    require(r.get("id") == order["id"] and r.get("result") in RESULTS, "REPORT_ID_RESULT")
    require(r.get("order_path") == order_path and r.get("order_sha256") == digest(order_data), "REPORT_ORDER_IDENTITY")
    require(r.get("governance") == order["governance"], "REPORT_GOVERNANCE")
    require(r.get("publication_commit") == "SELF", "REPORT_SELF")
    require(SHA_RE.fullmatch(str(r.get("implementation_head", ""))), "REPORT_IMPLEMENTATION_SHA")
    require(r.get("publication_verified") is False, "FUTURE_PUBLICATION_CLAIM")
    require(r.get("pr_mode") == order["pr_mode"] and type(r.get("pr")) is int and r["pr"] > 0, "REPORT_PR")
    require(r.get("pr_url") == f"https://github.com/{order['repository']}/pull/{r['pr']}", "REPORT_PR_URL")
    require(r.get("pr_state") == "open" and r.get("branch") == order["branch"] and r.get("base_sha") == order["base_sha"], "REPORT_BRANCH_BASE")
    require(SHA_RE.fullmatch(str(r.get("starting_remote_sha", ""))), "REPORT_START_SHA")
    require(r.get("no_merge") is True, "REPORT_MERGE_AUTHORITY")
    for k in ("implementation", "documentation", "criteria", "negative_paths", "boundary_fidelity", "setup", "privacy", "limits", "human_gates", "scope"):
        require(meaningful(r.get(k)), "REPORT_FIELD", k)
    require(isinstance(r.get("checks"), list) and r["checks"], "REPORT_CHECKS")
    for c in r["checks"]:
        require(meaningful(c.get("command")) and c.get("result") in CHECKS and COMMIT_RE.fullmatch(str(c.get("sha", ""))), "REPORT_CHECK")
        require(c.get("publication_head_claim") is not True, "FUTURE_CI_CLAIM")
    require(re.fullmatch(r"NONE|APPENDED CRIT-[0-9]{4}|MITIGATION UPDATED CRIT-[0-9]{4}|CANDIDATE REPORTED", str(r.get("critical_action"))), "REPORT_CRITICAL_ACTION")
    if "critical_action" in order:
        want = ("APPENDED " if order["critical_action"] == "APPEND" else "MITIGATION UPDATED ") + order["critical_id"]
        require(r["critical_action"] == want, "REPORT_CRITICAL_ACTION")
    try:
        observed = dt.datetime.fromisoformat(r["pr_observed_at"])
        written = dt.datetime.fromisoformat(r["report_written_at"])
        require(observed.tzinfo and written.tzinfo and observed <= written, "REPORT_CHRONOLOGY")
    except (KeyError, ValueError, TypeError) as e:
        raise OAPError("REPORT_CHRONOLOGY") from e
    return r


def validate_report_draft(repo, source, ident, *, expected_head=None):
    """Validate an unpublished report against the actual implementation head."""
    repo = Path(repo)
    validate_id(ident)
    require(active_id(repo) == ident, "DRAFT_ACTIVE_MISMATCH")
    require(matching(repo, "reports", ident) is None, "DRAFT_REPORT_ALREADY_PUBLISHED")
    opath = matching(repo, "orders", ident)
    require(opath is not None, "DRAFT_ORDER_MISSING")
    order_data = read(opath)
    order = validate_order(order_data, repo, ident, opath.name)
    data = read(source)
    report = validate_report(data, order, order_data, str(opath.relative_to(repo)))
    actual = git(repo, "rev-parse", "HEAD").decode().strip()
    require(COMMIT_RE.fullmatch(actual), "DRAFT_HEAD_INVALID")
    if expected_head is not None:
        require(COMMIT_RE.fullmatch(str(expected_head)), "DRAFT_HEAD_INVALID")
        require(expected_head == actual, "DRAFT_HEAD_MISMATCH")
    require(report["implementation_head"] == actual, "DRAFT_IMPLEMENTATION_HEAD")
    for check in report["checks"]:
        require(COMMIT_RE.fullmatch(check["sha"]), "REPORT_CHECK")
        require(git(repo, "cat-file", "-e", check["sha"] + "^{commit}", check=False).returncode == 0,
                "DRAFT_CHECK_MISSING")
        require(git(repo, "merge-base", "--is-ancestor", check["sha"], actual, check=False).returncode == 0,
                "DRAFT_CHECK_ANCESTRY")
    return {"result": "valid unpublished report draft", "id": ident,
            "order_path": str(opath.relative_to(repo)), "implementation_head": actual,
            "publication_verified": False, "remote_verified": False}


def _revision(repo, revision):
    require(isinstance(revision, str) and (revision == "HEAD" or SHA_RE.fullmatch(revision)),
            "INVALID_REVISION")
    resolved = git(repo, "rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip()
    require(SHA_RE.fullmatch(resolved), "INVALID_REVISION")
    return resolved


def _index_entries(repo, prefixes):
    raw = git(repo, "ls-files", "--stage", "-z", "--", *prefixes)
    entries = {}
    for record in raw.split(b"\0"):
        if not record:
            continue
        header, path = record.split(b"\t", 1)
        mode, object_id, stage = header.split()
        require(mode in (b"100644", b"100755"), "TRANSCRIPT_UNSAFE_TYPE")
        require(stage == b"0", "INDEX_UNMERGED")
        require(re.fullmatch(rb"[0-9a-f]{40}", object_id), "INDEX_ENTRY_INVALID")
        name = path.decode("utf-8")
        require(name not in entries, "AMBIGUOUS_ID")
        entries[name] = git(repo, "cat-file", "blob", object_id.decode())
    return entries


def _transcript_entries(repo, *, index, revision):
    if index:
        entries = _index_entries(repo, ("oap/orders", "oap/reports"))
        active_entries = _index_entries(repo, ("oap/active",))
        return entries, active_entries.get("oap/active")
    records = git(repo, "ls-tree", "-r", "-z", revision, "--",
                  "oap/orders", "oap/reports").split(b"\0")
    entries = {}
    for record in records:
        if not record:
            continue
        header, raw_path = record.split(b"\t", 1)
        mode, object_type, object_id = header.split()
        require(mode in (b"100644", b"100755") and object_type == b"blob", "TRANSCRIPT_UNSAFE_TYPE")
        require(re.fullmatch(rb"[0-9a-f]{40}", object_id), "TRANSCRIPT_OBJECT_INVALID")
        path = raw_path.decode("utf-8")
        entries[path] = git(repo, "cat-file", "blob", object_id.decode())
    active = _revision_entry(repo, revision, "oap/active")
    return entries, active


def _revision_entry(repo, revision, path):
    result = git(repo, "ls-tree", "-z", revision, "--", path, check=False)
    require(result.returncode == 0, "GIT_FAILURE", "ls-tree")
    records = [record for record in result.stdout.split(b"\0") if record]
    require(len(records) <= 1, "AMBIGUOUS_ID")
    if not records:
        return None
    header, raw_path = records[0].split(b"\t", 1)
    mode, object_type, object_id = header.split()
    require(raw_path.decode("utf-8") == path, "TRANSCRIPT_PATH")
    require(mode in (b"100644", b"100755") and object_type == b"blob", "TRANSCRIPT_UNSAFE_TYPE")
    require(re.fullmatch(rb"[0-9a-f]{40}", object_id), "TRANSCRIPT_OBJECT_INVALID")
    return git(repo, "cat-file", "blob", object_id.decode())


def _worktree_active(repo):
    path = Path(repo) / "oap/active"
    safe_path(path, missing=True)
    return read(path, 32) if path.exists() else None


def _parse_transcript_files(entries, kind):
    prefix = "oap/" + kind + "/"
    result = {}
    for path, data in entries.items():
        if not path.startswith(prefix):
            continue
        name = path[len(prefix):]
        if name == ".gitkeep":
            continue
        match = TRANSCRIPT_FILENAME_RE.fullmatch(name)
        require(match is not None, kind.upper() + "_FILENAME")
        ident = validate_id(match["id"])
        require(ident not in result, "AMBIGUOUS_ID")
        result[ident] = (path, data)
    return result


def _transcript_order(ids):
    require(ids, "TRANSCRIPT_NO_ORDERS")
    grouped = {}
    for ident in ids:
        objective, suffix = ident.split("-", 1)
        grouped.setdefault(int(objective), []).append(suffix)
    objectives = sorted(grouped)
    require(objectives[0] == 0 and objectives == list(range(0, objectives[-1] + 1)),
            "TRANSCRIPT_OBJECTIVE_GAP")
    ordered = []
    for objective in objectives:
        suffixes = grouped[objective]
        ranks = sorted(SUFFIX_ORDER.index(suffix) for suffix in suffixes)
        require(ranks == list(range(0, ranks[-1] + 1)), "TRANSCRIPT_SUFFIX_GAP")
        ordered.extend(f"{objective:03}-{SUFFIX_ORDER[rank]}" for rank in ranks)
    return ordered


def _validate_committed_report(repo, revision, report_path, report_data, order_path, order_data,
                               report, implementation_head):
    report_commit = git(repo, "log", "-1", "--format=%H", revision, "--", report_path).decode().strip()
    require(SHA_RE.fullmatch(report_commit), "REPORT_NOT_COMMITTED")
    parents = git(repo, "rev-list", "--parents", "-n", "1", report_commit).decode().split()
    require(len(parents) == 2 and parents[1] == implementation_head, "REPORT_PARENT")
    changed = git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "-z", report_commit)
    changed_paths = changed.rstrip(b"\0").decode().split("\0") if changed else []
    require(changed_paths == [report_path], "REPORT_ONLY_PATH")
    require(git_blob(repo, report_commit, report_path) == report_data, "REPORT_CONTENT_DRIFT")
    require(git_blob(repo, revision, order_path) == order_data, "COMMITTED_ORDER_DRIFT")
    for check in report["checks"]:
        result = git(repo, "merge-base", "--is-ancestor", check["sha"], implementation_head, check=False)
        require(result.returncode == 0, "UNOBSERVED_CHECK_SHA")


def check_transcript(repo, *, index=False, revision=None, expected_id=None):
    """Validate published transcript state from the index or one committed tree.

    The selected tree is the source of transcript truth.  The worktree active
    pointer is compared byte-for-byte so a same-size atomic write cannot hide
    behind Git's status/stat cache.
    """
    repo = safe_path(repo, kind="dir")
    require(bool(index) ^ (revision is not None), "TRANSCRIPT_MODE_REQUIRED")
    if expected_id is not None:
        validate_id(expected_id)
    resolved = _revision(repo, "HEAD" if index else revision)
    entries, selected_active = _transcript_entries(repo, index=index, revision=resolved)
    worktree_active = _worktree_active(repo)
    if index:
        require(worktree_active == selected_active, "ACTIVE_INDEX_MISMATCH")
    else:
        require(worktree_active == selected_active, "ACTIVE_COMMIT_MISMATCH")
    if expected_id is not None:
        require(selected_active == (expected_id + "\n").encode(), "EXPECTED_ACTIVE_MISMATCH")

    orders = _parse_transcript_files(entries, "orders")
    reports = _parse_transcript_files(entries, "reports")
    for ident in reports:
        require(ident in orders, "REPORT_ORDER_MISSING")
    if selected_active is None:
        history = check_report_history(repo, resolved, index=index)
        require(not orders and not reports, "ACTIVE_REQUIRED")
        return {"result": "valid", "mode": "index" if index else "revision",
                "revision": resolved, "active": None, "orders": [], "reports": []}
    require(bool(re.fullmatch(rb"[0-9]{3}-[a-z]{1,2}\n", selected_active)), "INVALID_ACTIVE")
    active = selected_active[:-1].decode("ascii")
    if not orders:
        require(not reports, "ACTIVE_ORDER_MISSING")
        raise OAPError("ACTIVE_ORDER_MISSING")
    ordered = _transcript_order(list(orders))
    latest = ordered[-1]
    require(active in orders, "ACTIVE_ORDER_MISSING")
    require(active == latest, "TRANSCRIPT_LATEST_MISMATCH")

    validated_orders = {}
    for ident in ordered:
        path, data = orders[ident]
        validated_orders[ident] = validate_order(data, repo, ident, Path(path).name)
    quarantined = []
    validated_report_ids = []
    for ident, (path, data) in reports.items():
        order_path, order_data = orders[ident]
        require(path.rsplit("/", 1)[-1] == order_path.rsplit("/", 1)[-1], "REPORT_FILENAME")
        try:
            report = validate_report(data, validated_orders[ident], order_data, order_path)
            _validate_committed_report(repo, resolved, path, data, order_path, order_data,
                                       report, report["implementation_head"])
        except OAPError as error:
            if error.code not in FORWARD_RECOVERY_VALIDATION_ERRORS:
                raise
            links = []
            for candidate in ordered:
                if candidate == ident or candidate not in validated_orders:
                    continue
                candidate_recovery = validated_orders[candidate].get("prior_report_recovery")
                if isinstance(candidate_recovery, dict) and candidate_recovery.get("prior_id") == ident:
                    links.append(candidate)
            if error.code == "REPORT_PARENT" and not links:
                # An ordinary parent mismatch with no exact successor receipt
                # stays the hard REPORT_PARENT failure; only a receipt-bound
                # mismatch is quarantine-eligible.
                raise
            require(len(links) == 1, "RECOVERY_LINKAGE_MISSING")
            proof = prove_forward_report_recovery(
                repo, links[0], order_data=orders[links[0]][1], order_path=orders[links[0]][0],
                transcript_revision=resolved, transcript_index=index,
                transcript_report_data=data, transcript_report_path=path,
            )
            quarantined.append({"id": ident, "classification": "INVALID_QUARANTINED",
                                "validation_error": error.code, "corrective_id": links[0],
                                "publication_commit": proof["publication_commit"],
                                "report_path": path})
            continue
        validated_report_ids.append(ident)
    for ident in ordered:
        if ident not in reports:
            require(ident == active, "TRANSCRIPT_NONCURRENT_UNFINISHED")
    # Run the shared history guard after any invalid-report recovery proof. This
    # preserves ancestry as the first boundary for a disconnected copied tree;
    # the guard still gates every successful transcript result.
    history = check_report_history(repo, resolved, index=index)
    return {"result": "valid", "mode": "index" if index else "revision",
            "revision": resolved, "active": active, "latest": latest,
            "orders": ordered, "reports": [ident for ident in ordered if ident in validated_report_ids],
            "quarantined_reports": quarantined, "report_history": history}


def verify_report(repo, ident, *, commit=None, remote=None, receipt=None):
    repo = Path(repo)
    validate_id(ident)
    opath, rpath = matching(repo, "orders", ident), matching(repo, "reports", ident)
    require(opath is not None and rpath is not None, "REPORT_OR_ORDER_MISSING")
    report_commit = commit or git(repo, "log", "-1", "--format=%H", "--", str(rpath.relative_to(repo))).decode().strip()
    history = check_report_history(repo, report_commit)
    order_data = read(opath)
    order = validate_order(order_data, repo, ident, opath.name)
    require(rpath.name == opath.name, "REPORT_FILENAME")
    data = read(rpath)
    r = validate_report(data, order, order_data, str(opath.relative_to(repo)))
    report_rel = str(rpath.relative_to(repo))
    if commit is None:
        commit = report_commit
    require(SHA_RE.fullmatch(commit or ""), "REPORT_NOT_COMMITTED")
    parents = git(repo, "rev-list", "--parents", "-n", "1", commit).decode().split()
    require(len(parents) == 2 and parents[1] == r["implementation_head"], "REPORT_PARENT")
    changed = git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "-z", commit).decode().strip("\0").split("\0")
    require(changed == [report_rel], "REPORT_ONLY_PATH")
    require(git_blob(repo, commit, report_rel) == data, "REPORT_CONTENT_DRIFT")
    require(git_blob(repo, commit, str(opath.relative_to(repo))) == order_data, "COMMITTED_ORDER_DRIFT")
    for c in r["checks"]:
        require(git(repo, "merge-base", "--is-ancestor", c["sha"], r["implementation_head"], check=False).returncode == 0, "UNOBSERVED_CHECK_SHA")
    merged = None
    if remote is not None:
        require(remote.repository == order["repository"]
                or remote.matches_repository(order["repository"]), "REMOTE_PR_IDENTITY")
        pr = remote.pr(r["pr"])
        if not (pr.get("head", {}).get("sha") == commit and pr.get("head", {}).get("ref") == r["branch"]):
            # A merged PR whose head GitHub froze earlier may carry one later
            # report on the original retained branch. Recognize only the
            # explicit merged-tail case, bound by an order-carried receipt
            # whose PR and retained branch are pinned to the original
            # validated report and order.
            found = merged_tail_receipt(repo, ident, incoming=receipt)
            require(found is not None, "REMOTE_HEAD_MISMATCH")
            receipt = found[2]
            require(receipt.get("pr") == r["pr"], "MERGED_TAIL_RECEIPT_PR_MISMATCH")
            require(receipt.get("retained_branch") == r["branch"], "MERGED_TAIL_RECEIPT_BRANCH_MISMATCH")
            require(receipt.get("prior_id") == ident, "MERGED_TAIL_RECEIPT_REQUIRED")
            merged = merged_tail_proof(repo, ident, receipt, remote=remote,
                                       default_branch=order["default_branch"])
            require(merged["publication_commit"] == commit, "REMOTE_HEAD_MISMATCH")
        require(dt.datetime.fromisoformat(pr["created_at"].replace("Z", "+00:00")) <= dt.datetime.fromisoformat(r["pr_observed_at"]), "PR_CREATED_AFTER_REPORT")
        # Shared remote commit-level checks for both cases: the report commit
        # itself must carry the exact parent, only path and content remotely.
        rc = remote.api("commits/" + commit)
        require([p["sha"] for p in rc["parents"]] == [r["implementation_head"]], "REMOTE_REPORT_PARENT")
        require([f["filename"] for f in rc["files"]] == [report_rel], "REMOTE_REPORT_ONLY_PATH")
        blob = remote.api("contents/" + report_rel + "?ref=" + commit)
        require(blob.get("encoding") == "base64" and base64.b64decode(blob["content"]) == data, "REMOTE_REPORT_CONTENT")
        if merged is not None:
            # Exact original order, verified remotely at the report commit.
            order_blob = remote.api("contents/" + str(opath.relative_to(repo)) + "?ref=" + commit)
            require(order_blob.get("encoding") == "base64" and base64.b64decode(order_blob["content"]) == order_data, "REMOTE_ORDER_DRIFT")
    result = {"result": "verified", "scope": "remote" if remote and merged is None else ("merged-tail publication evidence only" if merged else "local only"),
              "commit": commit, "id": ident, "report_history": history}
    if merged is not None:
        result["merged_tail"] = merged
    return result


def protocol_state(repo, *, strategy=None, remote=None):
    repo = Path(repo)
    critical = critical_state(read(repo / "CRITICAL.md"))
    ident = active_id(repo)
    if ident is None:
        return {"state": "INACTIVE", "critical": critical}
    path = matching(repo, "orders", ident)
    require(path is not None, "ACTIVE_ORDER_MISSING")
    order = validate_order(read(path), repo, ident, path.name)
    recovery = None
    if order.get("prior_report_recovery") is not None:
        # Before the corrective report exists, only the initial publisher
        # transition may require the quarantined publication to remain the
        # remote PR head. Once the corrective order is active, local structural
        # recovery must remain usable across implementation/report descendants;
        # the current report, when present, is verified remotely below.
        recovery = prove_forward_report_recovery(repo, ident)
    state = "READY"
    publication_evidence = None
    if matching(repo, "reports", ident):
        state = "PUBLICATION_RECONCILIATION_REQUIRED"
        if remote:
            verified = verify_report(repo, ident, remote=remote)
            state = "REVIEW_READY"
            publication_evidence = verified.get("merged_tail")
    elif strategy and (Path(strategy) / "workorders/consumed.json").exists():
        if jsread(Path(strategy) / "workorders/consumed.json").get("id") == ident:
            state = "RECOVERY_REQUIRED"
    result = {"state": state, "id": ident, "branch": order["branch"], "pr": order["pr"], "critical": critical}
    if publication_evidence is not None:
        # Post-merge branch publication: strategy may review, but the report
        # stays classified as publication evidence, not integrated work. The
        # state keeps the review-ready dispatch semantics; the scope field
        # preserves the truthful distinction.
        result["publication_scope"] = publication_evidence["classification"]
        result["publication_acceptance"] = publication_evidence["acceptance"]
        result["publication_evidence"] = publication_evidence
    if recovery is not None:
        result["prior_report_recovery"] = recovery
    return result


def fifo(path, action, *, timeout=None):
    p = safe_path(path, kind="fifo", private=True)
    start = time.monotonic()
    def remaining():
        if timeout is None:
            return 0.2
        left = timeout - (time.monotonic() - start)
        require(left > 0, "FIFO_TIMEOUT")
        return min(left, 0.2)
    if action == "send":
        while True:
            try:
                fd = os.open(p, os.O_WRONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
                break
            except OSError as e:
                import errno
                if e.errno != errno.ENXIO:
                    raise
                select.select([], [], [], remaining())
        try:
            view = memoryview(b"OK")
            while view:
                _, writable, _ = select.select([], [fd], [], remaining())
                if writable:
                    view = view[os.write(fd, view):]
        finally:
            os.close(fd)
        return {"frame": "OK", "bytes": 2}
    require(action == "wait", "FIFO_ACTION")
    fd = os.open(p, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    data, connected = bytearray(), False
    try:
        while True:
            ready, _, _ = select.select([fd], [], [], remaining())
            if not ready:
                continue
            chunk = os.read(fd, 4096)
            if chunk:
                connected = True
                data.extend(chunk)
                require(len(data) <= 2 and b"OK".startswith(data), "FIFO_INVALID_FRAME")
            elif connected:
                require(bytes(data) == b"OK", "FIFO_INVALID_FRAME")
                return {"frame": "OK", "bytes": 2}
            else:
                # A writer closed without bytes: EOF is an invalid empty frame.
                raise OAPError("FIFO_EMPTY_FRAME")
    finally:
        os.close(fd)


def _pane_children(pid):
    """Direct children of one process, read strictly from its own /proc entry."""
    children = []
    task_dir = Path("/proc") / str(pid) / "task"
    try:
        tids = [int(e.name) for e in task_dir.iterdir() if e.name.isdigit()]
    except OSError:
        return children
    for tid in tids:
        try:
            for name in Path(task_dir / str(tid) / "children").read_text().split():
                children.append(int(name))
        except (OSError, ValueError):
            continue
    return children


def _proc_stat_fields(pid):
    """(ppid, pgrp, tty_nr, tpgid) from one process's own /proc stat entry.

    Fields after the closing paren of the (possibly spaced) comm field:
    state, ppid, pgrp, session, tty_nr, tpgid. tpgid is the kernel-reported
    foreground process group of the process's controlling terminal.
    """
    try:
        stat_data = (Path("/proc") / str(pid) / "stat").read_text()
    except OSError:
        return None
    try:
        parts = stat_data.rsplit(")", 1)[1].split()
        return int(parts[1]), int(parts[2]), int(parts[4]), int(parts[5])
    except (IndexError, ValueError):
        return None


def _pane_ppid(pid):
    """Parent PID of one process, read strictly from its own /proc entry."""
    fields = _proc_stat_fields(pid)
    return fields[0] if fields is not None else None


def _tmux_server_pid(pane_pid):
    """The tmux server PID that directly owns this pane shell, or None.

    A tmux pane shell is a direct child of the tmux server (argv[0] `tmux`
    or `tmux: server`). The explicitly selected pane PID is verified against
    its own parent, so a mere descendant of tmux is not accepted as a pane.
    """
    server = _pane_ppid(pane_pid)
    if server is None:
        return None
    try:
        argv = [a.decode("utf-8", "replace")
                for a in (Path("/proc") / str(server) / "cmdline").read_bytes().split(b"\0") if a]
    except OSError:
        return None
    if argv and Path(argv[0]).name.split(":", 1)[0] == "tmux":
        return server
    return None


def foreground_pane(repo, pane_pid, launch_args):
    """Verify the explicitly selected foreground coding pane from its PID.

    The walk is scoped to the selected pane PID: its strict ancestor chain
    must be a tmux pane, and its descendant chain must contain exactly one
    Codex process with the exact launch argv and repository cwd. Unrelated
    processes are never inspected. The pane fails closed when it is
    missing/dead, not a tmux pane, or the match is missing/wrong/ambiguous.
    Returns the verified Codex PID.
    """
    repo = Path(os.path.abspath(repo)).resolve()
    require(isinstance(pane_pid, int) and pane_pid > 0, "PANE_PID_INVALID")
    require(isinstance(launch_args, list) and launch_args, "PANE_LAUNCH_INVALID")
    if not (Path("/proc") / str(pane_pid) / "cmdline").exists():
        raise OAPError("PANE_DEAD")
    if _tmux_server_pid(pane_pid) is None:
        raise OAPError("PANE_NOT_TMUX_PANE")
    matches = []
    frontier, seen = [pane_pid], set()
    while frontier:
        next_frontier = []
        for pid in frontier:
            if pid in seen:
                continue
            seen.add(pid)
            try:
                cmdline_path = Path("/proc") / str(pid) / "cmdline"
                argv = [a.decode("utf-8", "replace") for a in cmdline_path.read_bytes().split(b"\0") if a]
            except (OSError, ValueError):
                argv = []
            if argv and Path(argv[0]).name == "codex" and argv[1:] == list(launch_args):
                try:
                    if (Path("/proc") / str(pid) / "cwd").resolve() == repo:
                        matches.append(pid)
                except OSError:
                    pass
            next_frontier.extend(_pane_children(pid))
        frontier = next_frontier
    require(len(matches) == 1, "PANE_ARGV_MISMATCH" if not matches else "PANE_AMBIGUOUS")
    # The matched Codex must be the pane tty's actual foreground process:
    # it must have a controlling terminal whose kernel-reported foreground
    # process group (tpgid) equals its own process group. An inert
    # background stub with the right argv/cwd is not the foreground.
    match = matches[0]
    match_fields = _proc_stat_fields(match)
    # The matched Codex must lead its own foreground process group on a real
    # controlling terminal: pgrp == tpgid == matched PID. A backgrounded
    # child ("&") in a non-interactive, job-control-off shell inherits the
    # shell's group, so its pgrp/tpgid equal the shell PID, not its own, and
    # is rejected. This does not require equality with the pane shell group.
    require(match_fields is not None and match_fields[2] != 0
            and match_fields[1] == match_fields[3] and match_fields[1] > 0
            and match_fields[1] == match,
            "PANE_NOT_FOREGROUND")
    return match
def strategic_gate(remote, pr_number, reviewed_sha, required_checks, *, merge_effect,
                   repo=None, report_id=None):
    require(os.environ.get("OAP_ROLE") == "strategic", "ROLE_REQUIRED")
    require(merge_effect == "development-only", "MERGE_D2_EFFECT")
    require(required_checks, "REQUIRED_CHECKS_MISSING")
    require(HISTORY_CHECK_NAME in required_checks, "HISTORY_CHECK_REQUIRED")
    require(repo is not None, "REPORT_REPOSITORY_REQUIRED")
    pr = remote.pr(pr_number)
    require(pr["state"] == "open" and not pr.get("draft", False), "PR_NOT_REVIEWABLE")
    require(pr["head"]["sha"] == reviewed_sha, "REVIEW_HEAD_CHANGED")
    repo = Path(repo)
    ident = report_id or active_id(repo)
    require(ident is not None, "ACTIVE_REQUIRED")
    verified = verify_report(repo, ident, remote=remote)
    require(verified["commit"] == reviewed_sha, "REVIEW_REPORT_HEAD_MISMATCH")
    runs = remote.api(f"commits/{reviewed_sha}/check-runs?per_page=100")
    require(runs.get("total_count", 0) <= 100, "CHECK_PAGINATION_REQUIRED")
    by_name = {}
    for c in runs["check_runs"]:
        by_name.setdefault(c["name"], []).append(c)
    for name in required_checks:
        require(name in by_name, "REQUIRED_CHECK_MISSING")
        require(all(c.get("head_sha") == reviewed_sha and c.get("status") == "completed" and c.get("conclusion") == "success" for c in by_name[name]), "REQUIRED_CHECK_NOT_GREEN")
    return {"result": "structural development gate valid", "reviewed_sha": reviewed_sha,
            "merge_performed": False, "semantic_review_required": True, "deployment_authorized": False,
            "report_verified": True}


def verify_merge(remote, pr_number, default_branch):
    pr = remote.pr(pr_number)
    require(pr.get("merged") is True and pr.get("merge_commit_sha"), "MERGE_UNVERIFIED")
    head = remote.api("branches/" + default_branch)["commit"]["sha"]
    compare = remote.api("compare/" + pr["merge_commit_sha"] + "..." + head)
    require(compare.get("status") in ("identical", "ahead"), "MERGE_NOT_ON_DEFAULT")
    return {"merged": True, "default_head": head, "deployment_authorized": False}


def check_ica(repo, source, current_main):
    repo = Path(repo)
    m = metadata(read(source), "oap-ica")
    require(m.get("status") == "FINAL" and m.get("milestone") in ("DEMONSTRATOR", "MVP", "SERVICE"), "ICA_STATUS_SCOPE")
    require(SHA_RE.fullmatch(current_main or "") and m.get("main_sha") == current_main, "ICA_STALE_MAIN")
    require(m.get("architecture_sha256") == digest(git_blob(repo, current_main, "ARCHITECTURE.md")), "ICA_SOURCE_REVISION")
    require(m.get("plan_sha256") == digest(git_blob(repo, current_main, "PLAN.md")), "ICA_PLAN_REVISION")
    require(meaningful(m.get("auditor")) and meaningful(m.get("context_provenance")), "ICA_INDEPENDENCE_PROVENANCE")
    require(m.get("input_order") == ["human_scope", "full_architecture", "current_main", "strategic_claims"], "ICA_INPUT_ORDER")
    expected_bytes = git_blob(repo, current_main, 'oap/audit/requirements.json')
    require(read(repo/'oap/audit/requirements.json') == expected_bytes, 'ICA_MATRIX_SOURCE_DRIFT')
    expected = json.loads(expected_bytes)
    needed = {r["id"] for r in expected if m["milestone"] in r["milestones"]}
    require(isinstance(m.get("matrix"), list), "ICA_MATRIX")
    rows = m["matrix"]
    require(len({r.get("id") for r in rows}) == len(rows), "ICA_DUPLICATE_REQUIREMENT")
    require({r.get("id") for r in rows} == needed, "ICA_REQUIREMENT_COVERAGE")
    for row in rows:
        require(row.get("class") in {"IMPLEMENTED", "PARTIAL", "ABSENT", "UNPROVEN"}, "ICA_CLASS")
        if row["class"] == "IMPLEMENTED":
            require(row.get("tested_sha") == current_main and all(meaningful(row.get(k)) for k in ("runtime_path", "evidence", "negative_paths")), "ICA_EVIDENCE_MISSING")
        else:
            require(meaningful(row.get("gap")), "ICA_GAP_MISSING")
    require(m.get("deployment_authorized") is False and m.get("human_milestone_accepted") is False, "ICA_AUTHORITY")
    return {"schema": "valid", "gaps": [r["id"] for r in rows if r["class"] != "IMPLEMENTED"],
            "independence": "declared, requires separate verification", "semantic_acceptance": "NOT CERTIFIED"}
