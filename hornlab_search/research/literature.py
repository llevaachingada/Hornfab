"""Literature registry index and retrieval for HornFab agents (additive research layer).

Contract: ``docs/knowledge/RESEARCH_BASIS_SCHEMA_2026-12-01.md``. This module implements the
"source / claim / concept / route" layers' query surface. It is deliberately separate from the M1
evidence snapshot (``build.py``, ``SCHEMA="hornfab-research-snapshot-m1"``): nothing here is imported
by the solver, mesher, GPU path, objective or GUI job runner, and nothing here changes M1.

Design rules, each of which is tested:

* No network I/O anywhere, including ``build``. A query is answerable offline and from the index.
* No execution of retrieved content. Documents are opaque text. Locators are repo-relative POSIX
  paths; an out-of-root path is rejected rather than emitted (``Registry.rel`` returns absolute
  paths for out-of-root files, which M1 tolerates and this module must not repeat).
* Deterministic: sorted manifests, explicit tie-breaks, no wall-clock value in any hash.
* ONE corpus reader, two modes. ``HeadReader`` reads an explicit ``git ls-tree`` file list and the
  committed bytes at a pinned commit; ``WorktreeReader`` makes a single snapshot pass (enumerate
  once, read each file's bytes once and keep them). ``build_index`` and ``query`` both go through
  it, so a head build can never mix committed documents with uncommitted registry records and a
  document's hash can never disagree with the passages taken from it.
* A build stores every source, claim, concept, metric and route in the database with its path,
  line and content hash; ``query`` answers from those frozen records. Drift between the frozen set
  and the working tree is reported as ``stale`` with the paths and their direction (added /
  modified / deleted) instead of being silently mixed in.
* Staleness is not one key among thirty: a stale index states so as the FIRST line of the text
  packet and makes the ``query`` CLI exit non-zero unless ``--allow-stale`` says the frozen-but-
  outdated records are being quoted on purpose.
* The evidence bridge (``docs/knowledge/EVIDENCE_BRIDGE.yaml``) is validated by ``doctor``, because
  nothing else reads it: each edge's locator, JSON pointer, M1 finding id, target id, and the
  numbers its ``holds`` sentence quotes are all re-checked against the artifact.
* FTS5 handles prose only. Exact identifiers (DOI, patent, AES id, knob, family, metric) are
  resolved through a normalised ``codes`` table, because FTS5 *errors* on unquoted
  ``10.17743/jaes.2022.0265`` and on ``s11081-007-9029-8``.
* ``--include`` filters the DOCUMENT corpus only; it is recorded in the manifest and never filters
  or admits a structured record.
* Publication is atomic (unique temp name, ``os.replace``, manifest written last as the
  completeness marker). An index is only ever read when its manifest exists, parses and matches
  the database's schema and ``manifest_sha256``; selection is by recorded ``built_utc``, never by
  mtime alone.
* A hit is not evidence, not a reading and not an authorization. Access level and rights travel
  with every result.

Usage::

    python -m hornlab_search.research literature build
    python -m hornlab_search.research literature query "bb_h wider HF" --json
    python -m hornlab_search.research literature doctor --strict
    python -m hornlab_search.research literature coverage
    python -m hornlab_search.research literature resolve-source SRC-AES-22841
"""
from __future__ import annotations

import hashlib
import copy
from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any, Iterable

from .provenance import Registry, iso, parse_utc, sha256

SCHEMA = "hornfab-literature-index-m1"
GENERATOR = "research-literature/1"
DEFAULT_OUT_DIR = "cache/research_index"

#: Corpus roots, repo-relative POSIX. ``docs/evidence`` and ``runs`` are deliberately excluded:
#: they are M1's evidence surface, and including them is what made a measured ``rg`` baseline
#: return 8,650 lines for one metric name.
CORPUS_ROOTS = ("docs/knowledge", "docs/research")
CORPUS_SUFFIXES = (".md", ".yaml", ".yml")
MAX_DOC_BYTES = 2 * 1024 * 1024
MAX_PASSAGE_CHARS = 1400

KNOWLEDGE = Path("docs/knowledge")
SOURCES_REL = "docs/knowledge/sources.yaml"
CLAIMS_DIR = "docs/knowledge/claims"
VOCAB_REL = "docs/knowledge/vocabulary.yaml"
METRICS_REL = "docs/knowledge/metrics.yaml"
ROUTES_REL = "docs/knowledge/research_routes.yaml"
#: The evidence bridge: the reverse join from the knowledge layer (claims/routes) to evidence that
#: ALREADY exists. It adds no finding, re-scores nothing and grants nothing — which is exactly why
#: nothing else reads it, and why ``doctor`` validates it instead of trusting 25 unchecked edges.
#: The file is new, so a checkout without it is not an error (see ``_bridge_checks``).
BRIDGE_REL = "docs/knowledge/EVIDENCE_BRIDGE.yaml"
#: The M1 snapshot that ``locator_m1_finding`` ids are resolved against. The bridge may name it.
M1_FINDINGS_REL = "docs/research/research_view_2026-11-27/snapshot_bc737b91/findings.ndjson"
#: Bridge schema this module knows how to validate.
BRIDGE_SCHEMA = "hornfab-evidence-bridge-v1"

ACCESS_LEVELS = ["metadata_only", "abstract_seen", "excerpt_seen", "full_text_available",
                 "relevant_sections_read", "full_text_read"]
#: `public_document_available` is an AVAILABILITY statement (the work's text is publicly reachable),
#: not a read level. It is a legitimate closed-vocabulary value precisely so that "we know a public
#: copy exists" is never silently promoted into "we read it".
ACCESS_AVAILABILITY = ["public_document_available"]
RIGHTS = ["public_domain", "open_license", "private_authorized", "public_document", "unknown",
          "restricted"]
CLAIM_STATUS = ["unreviewed", "supported_with_scope", "disputed", "refuted", "insufficient",
                "legacy_prose"]
CLAIM_KINDS = ["physical_principle", "heuristic", "implementation_behavior", "empirical_result",
               "design_preference", "hypothesis"]
METRIC_ROLES = ["weighted_objective_term", "diagnostic_reported", "gate", "policy"]

#: Legacy labels carried by records written before this schema. Preserved verbatim on the record,
#: reported by ``doctor`` under ``legacy`` (never an error, never a warning that fails ``--strict``),
#: and never silently promoted to a read level or a claim status.
LEGACY_EXEMPTIONS: dict[tuple[str, str, str], str] = {
    # (layer, record_id, field) -> the one legacy value allowed for exactly that record
    ("source", "SRC-KEELE-US4308932A", "access_status"): "public_patent_text_and_drawings",
    ("claim", "KH-001", "status"): "source_verified",
    ("claim", "KH-001", "kind"): "empirical_design_heuristic",
}
LEGACY_LABELS = {
    "public_patent_text_and_drawings": "availability, not a read level",
    "source_verified": "claim-side label, not a source access level",
    "empirical_design_heuristic": "claim kind carried by KH-001 before the closed vocabulary",
}

#: The four YAML registries. Structured records always come from these paths plus the claim notes,
#: whatever ``--include`` says: ``--include`` filters the DOCUMENT corpus and nothing else.
REGISTRY_FILES = (SOURCES_REL, VOCAB_REL, METRICS_REL, ROUTES_REL)
#: Tables a usable index must have. A DB without them predates the frozen-corpus layout and is
#: reported as unusable rather than answered from.
INDEX_TABLES = ("meta", "docs", "passages", "codes", "records", "structured")

TITLE_RE = re.compile(r"^\s{0,4}#\s+(.*\S)\s*$")
FRONT_MATTER_RE = re.compile(r"^---\r?\n(.*?)\r?\n---\r?\n", re.S)
CODE_SAFE = re.compile(r"[^a-z0-9]+")

#: Route selection reports at most this many candidates...
ROUTE_CANDIDATES = 3
#: ...and calls the pick AMBIGUOUS when the top-two score gap is below this. A tie is gap 0.
ROUTE_AMBIGUITY_GAP = 2
#: A declared family or metric OUTRANKS a free-text term (2-3 points). This is what makes
#: ``family="rows_bb_v1"`` with empty prose select that family's route instead of nothing.
SCORE_FAMILY_TRIGGER = 8
SCORE_METRIC_TRIGGER = 6
#: Routes whose purpose is to say "no acoustic literature belongs here". Ids, not a code path, so a
#: second negative-control route is a data change.
ROUTINE_ROUTE_IDS = ("routine_no_research",)
#: At most this many passages from one document may enter the top-k (document diversity).
PASSAGES_PER_DOCUMENT = 2
#: A code artifact (file, symbol path or CLI flag). Naming one with no scientific scope is code
#: navigation, not an acoustic question — the routine route's own "ordinary code navigation" case.
CODE_ARTIFACT_RE = re.compile(
    r"\b[\w/\\]+\.(?:py|js|mjs|ts|tsx|json|ya?ml|toml|cfg|ini|ndjson)\b"
    r"|\s--?[A-Za-z][\w\-]{2,}\b")
#: Input that names exactly one work/standard/claim rather than a topic.
IDENTIFIER_PATTERNS: tuple[tuple[str, re.Pattern], ...] = (
    ("source_id", re.compile(r"\bSRC-[A-Z0-9][A-Z0-9\-]{2,}\b", re.I)),
    ("claim_id", re.compile(r"\bKH-\d{2,4}\b", re.I)),
    ("doi", re.compile(r"\b10\.\d{4,9}/[^\s\"'<>)\]]+", re.I)),
    ("patent_publication", re.compile(r"\b(?:US|EP|WO|DE|JP|GB|CN|KR)\s?\d{6,}[A-Z]{1,2}\d?\b")),
    ("arxiv", re.compile(r"\barXiv:\s*(\d{4}\.\d{4,5})", re.I)),
    ("aes_elibrary_id", re.compile(r"\bAES[\s\-:]*(?:e-?library[\s\-:]*)?(\d{3,6})\b", re.I)),
    ("standard_designation",
     re.compile(r"\b(?:IEC|ISO|ANSI|CEA|DIN|BS|JIS)\s?\d{3,6}(?:[-:]\d{1,4})?\b", re.I)),
)


class Request:
    """One typed request: free text plus the fields that decide ROUTE and SCOPE.

    ``family`` and ``metric`` are not decoration. They enter route selection (``match_routes``), so
    a request that names a family selects that family's route even when the prose shares no word
    with it. ``intent`` is the caller's own statement of scientific intent; its presence is what
    stops the ``routine_no_research`` short-circuit from swallowing a real question.
    """

    __slots__ = ("text", "family", "metric", "route", "intent")

    def __init__(self, text: str = "", family: str | None = None, metric: str | None = None,
                 route: str | None = None, intent: str | None = None):
        self.text = str(text or "")
        self.family = str(family or "").strip()
        self.metric = str(metric or "").strip()
        self.route = str(route or "").strip()
        self.intent = str(intent or "").strip()

    @property
    def declared_families(self) -> list[str]:
        return [self.family] if self.family else []

    def to_dict(self) -> dict:
        return {"text": self.text, "family": self.family or None, "metric": self.metric or None,
                "route": self.route or None, "intent": self.intent or None}

    def __repr__(self) -> str:  # pragma: no cover - debugging only
        return f"Request({self.to_dict()!r})"


# --------------------------------------------------------------------------- small helpers

def norm_code(value: Any) -> str:
    """Normalise an identifier to ``[a-z0-9]`` for exact matching.

    ``10.17743/jaes.2022.0265`` -> ``1017743jaes20220265``; ``s11081-007-9029-8`` ->
    ``s1108100790298``; ``g_bb_h`` -> ``gbbh``. FTS5 cannot be trusted with these (see module
    docstring), so equality lives here.
    """
    return CODE_SAFE.sub("", str(value or "").lower())


def _posix(rel: str | Path) -> str:
    return str(rel).replace("\\", "/")


def _within(root: Path, rel: str) -> bool:
    """True when ``rel`` stays inside ``root`` (no absolute paths, no ``..`` escape)."""
    p = Path(rel)
    if p.is_absolute() or re.match(r"^[A-Za-z]:", str(rel)):
        return False
    try:
        (root / p).resolve().relative_to(root.resolve())
    except (ValueError, OSError):
        return False
    return True


def _read_text(path: Path) -> str | None:
    try:
        if path.stat().st_size > MAX_DOC_BYTES:
            return None
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


@lru_cache(maxsize=128)
def _parse_yaml(text: str, loader):
    return loader(text)


def _load_yaml_text(text: str):
    """Reuse small successful parses by exact text, without sharing mutable values."""
    import yaml  # keep the module importable without PyYAML

    if len(text) > 65536:
        return yaml.safe_load(text)
    return copy.deepcopy(_parse_yaml(text, yaml.safe_load))


def parse_front_matter(text: str) -> tuple[dict | None, int]:
    """Return ``(front_matter_dict_or_None, first_body_line_1_based)``.

    A file with no front matter is *not* an error: the legacy prose claims KH-002 and KH-003 are
    indexed as ``legacy_prose`` rather than being rewritten.
    """
    m = FRONT_MATTER_RE.match(text)
    if not m:
        return None, 1
    try:
        data = _load_yaml_text(m.group(1))
    except Exception:  # malformed front matter is a doctor finding, not a crash
        return None, 1
    if not isinstance(data, dict):
        return None, 1
    return data, text[:m.end()].count("\n") + 1


def section_of(lines: list[str], index0: int) -> str:
    for i in range(index0, -1, -1):
        m = TITLE_RE.match(lines[i])
        if m:
            return m.group(1).strip()
    return ""


# --------------------------------------------------------------------------- corpus readers

def _lf_bytes(data: bytes) -> bytes:
    """CRLF -> LF, so a checkout's EOL setting cannot fake a changed document."""
    return data.replace(b"\r\n", b"\n")


def _decode(data: bytes) -> str:
    return data.decode("utf-8-sig", "replace")


def _git_run(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(root), capture_output=True)


def git_rev(root: Path, ref: str = "HEAD") -> str:
    """Resolve a git ref to a full commit sha. Raises ``ValueError`` outside a repository."""
    r = _git_run(Path(root), "rev-parse", "--verify", f"{ref}^{{commit}}")
    if r.returncode != 0:
        raise ValueError(f"cannot resolve git ref {ref!r} at {root}: "
                         f"{r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("ascii", "replace").strip()


def git_ls_files(root: Path, commit: str) -> list[str]:
    """Every path tracked at ``commit``, repo-relative POSIX, sorted. One subprocess."""
    r = _git_run(Path(root), "ls-tree", "-r", "-z", "--name-only", "--full-tree", commit)
    if r.returncode != 0:
        raise ValueError(f"cannot list the tree of {commit!r} at {root}: "
                         f"{r.stderr.decode('utf-8', 'replace').strip()}")
    return sorted(p for p in r.stdout.decode("utf-8", "replace").split("\0") if p)


def _file_entry(rel: str, data: bytes, layer: str) -> dict:
    return {"path": rel, "layer": layer, "sha256": sha256(data),
            "sha256_lf": sha256(_lf_bytes(data)), "bytes": len(data)}


class CorpusReader:
    """One way to read the corpus: a pinned git commit, or one pass over the working tree.

    ``build_index`` and ``query`` share this abstraction so that "immutable corpus" means the same
    thing in both modes. A reader caches the bytes it reads: a document's hash and the passages
    taken from it always come from ONE read, so they can never disagree.
    """

    mode = "worktree"
    missing_reason = "unreadable"

    def __init__(self, root: Path, commit: str | None = None):
        self.root = Path(root).resolve()
        self.commit = commit
        self.excludes: list[dict] = []
        self._cache: dict[str, bytes | None] = {}
        self._reasons: dict[str, str] = {}
        self._listing: list[str] | None = None

    # ---- subclass hooks
    def _list(self) -> list[str]:
        raise NotImplementedError

    def _read_uncached(self, rel: str) -> bytes | None:
        raise NotImplementedError

    # ---- public surface
    def listing(self) -> list[str]:
        """Every file under ``CORPUS_ROOTS``, repo-relative POSIX and sorted (no suffix filter)."""
        if self._listing is None:
            self._listing = sorted(self._list())
        return self._listing

    def read(self, rel: str) -> bytes | None:
        """Bytes for ``rel``, read at most once."""
        rel = _posix(rel)
        if rel not in self._cache:
            self._cache[rel] = self._read_uncached(rel)
            if self._cache[rel] is None:
                self._reasons.setdefault(rel, self.missing_reason)
        return self._cache[rel]

    def text(self, rel: str) -> str | None:
        data = self.read(rel)
        return None if data is None else _decode(data)

    def sha(self, rel: str) -> str | None:
        data = self.read(rel)
        return None if data is None else sha256(data)

    def documents(self, includes: Iterable[str] | None = None) -> tuple[list[tuple[str, bytes]],
                                                                        list[dict]]:
        """The document corpus ``(rel, bytes)`` after suffix/include/escape filtering."""
        globs = [str(g) for g in (includes or [])]
        docs: list[tuple[str, bytes]] = []
        excludes = list(self.excludes)
        for rel in self.listing():
            if Path(rel).suffix.lower() not in CORPUS_SUFFIXES:
                excludes.append({"path": rel, "reason": "suffix"})
                continue
            if globs and not any(Path(rel).match(g) for g in globs):
                excludes.append({"path": rel, "reason": "include_filter"})
                continue
            if not _within(self.root, rel):
                excludes.append({"path": rel, "reason": "path_escape"})
                continue
            data = self.read(rel)
            if data is None:
                excludes.append({"path": rel, "reason": self._reasons.get(rel, "unreadable")})
                continue
            if len(data) > MAX_DOC_BYTES:
                excludes.append({"path": rel, "reason": "too_large"})
                continue
            docs.append((rel, data))
        return docs, excludes


class WorktreeReader(CorpusReader):
    """One snapshot pass over the checkout: enumerate once, read each file's bytes once."""

    mode = "worktree"
    missing_reason = "missing"

    def _list(self) -> list[str]:
        files: list[str] = []
        for base in CORPUS_ROOTS:
            bdir = self.root / base
            if not bdir.is_dir():
                self.excludes.append({"path": base, "reason": "missing_root"})
                continue
            for path in sorted(bdir.rglob("*")):
                if not path.is_file():
                    continue
                files.append(_posix(path.relative_to(self.root)))
        return files

    def _read_uncached(self, rel: str) -> bytes | None:
        p = self.root / rel
        try:
            if p.stat().st_size > MAX_DOC_BYTES:
                self._reasons[rel] = "too_large"
                return None
            return p.read_bytes()
        except OSError:
            return None


class HeadReader(CorpusReader):
    """The committed corpus: an explicit ``git ls-tree`` file list, bytes from the pinned commit."""

    mode = "head"
    missing_reason = "absent_at_commit"

    def __init__(self, root: Path, commit: str | None = None):
        super().__init__(root, commit)
        self.commit = git_rev(self.root, commit or "HEAD")
        self.registry = Registry(self.root, self.commit)
        prefix = _git_run(self.root, "rev-parse", "--show-prefix").stdout.decode(
            "utf-8", "replace").strip()
        self._prefix = prefix.replace("\\", "/")

    def _gitpath(self, rel: str) -> str:
        return f"{self._prefix}{rel}"

    def _list(self) -> list[str]:
        files: list[str] = []
        for path in git_ls_files(self.root, self.commit):
            if self._prefix:
                if not path.startswith(self._prefix):
                    continue
                path = path[len(self._prefix):]
            if not any(path == base or path.startswith(base + "/") for base in CORPUS_ROOTS):
                continue
            files.append(path)
        return files

    def _read_uncached(self, rel: str) -> bytes | None:
        return self.registry.git_bytes(self._gitpath(rel))


def _registry_paths(reader: CorpusReader) -> list[str]:
    """Paths that supply structured records. Independent of ``--include`` by construction."""
    paths = [rel for rel in REGISTRY_FILES if reader.read(rel) is not None]
    for rel in reader.listing():
        if Path(rel).parent.as_posix() == CLAIMS_DIR and Path(rel).suffix.lower() == ".md":
            paths.append(rel)
    return sorted(set(paths))


def _index_kind(rel: str) -> str:
    if rel in REGISTRY_FILES:
        return "registry"
    if Path(rel).parent.as_posix() == CLAIMS_DIR:
        return "claims"
    return "documents"


# --------------------------------------------------------------------------- registry layers

def _label_problem(layer: str, record_id: str, field: str, value: str,
                   path: str) -> dict:
    """A label outside the closed vocabulary: an ERROR, unless it is one of the narrow exemptions."""
    if LEGACY_EXEMPTIONS.get((layer, record_id, field)) == value:
        return {"kind": "legacy_label", "severity": "legacy", "layer": layer,
                "id": record_id, "field": field, "value": value, "path": path,
                "note": LEGACY_LABELS.get(value, "legacy label preserved verbatim")}
    return {"kind": {"access_status": "unknown_access_label",
                     "rights": "unknown_rights_label",
                     "status": "unknown_claim_status",
                     "kind": "unknown_claim_kind"}[field],
            "severity": "error", "layer": layer, "id": record_id, "field": field,
            "value": value, "path": path,
            "note": "not in the closed vocabulary; a new value needs a schema decision, not a "
                    "silent extension"}


def _sources_from_text(text: str | None,
                       rel: str = SOURCES_REL) -> tuple[list[dict], list[dict]]:
    """Read ``sources.yaml`` from bytes already in hand. Returns ``(records, problems)``."""
    problems: list[dict] = []
    if text is None:
        return [], [{"kind": "missing_file", "path": rel}]
    try:
        import yaml
        raw = yaml.safe_load(text)
    except Exception as exc:
        return [], [{"kind": "unparseable_yaml", "path": rel, "detail": str(exc)}]
    if not isinstance(raw, list):
        return [], [{"kind": "wrong_top_level_shape", "path": rel,
                     "detail": "expected a list of work records"}]

    seen: dict[str, int] = {}
    out: list[dict] = []
    for i, rec in enumerate(raw):
        if not isinstance(rec, dict) or not rec.get("id"):
            problems.append({"kind": "record_without_id", "path": rel, "index": i})
            continue
        sid = str(rec["id"])
        if sid in seen:
            problems.append({"kind": "duplicate_source_id", "id": sid, "path": rel})
            continue
        seen[sid] = i
        ident = dict(rec.get("identity") or {})
        # accept the preserved legacy flat keys without rewriting the original record
        for legacy, target in (("landing_url", "landing_url"), ("full_text_url", "full_text_url"),
                               ("authors_or_institution", "authors"),
                               ("doi", "doi"), ("patent_publication", "patent_publication")):
            if rec.get(legacy) and target not in ident:
                ident[target] = rec[legacy]
        code_set: set[str] = {norm_code(sid)}
        for key in ("doi", "patent_publication", "aes_elibrary_id", "arxiv", "pubmed_id",
                    "standard_designation", "publisher_item"):
            if ident.get(key):
                code_set.add(norm_code(ident[key]))
        for key in ("landing_url", "canonical_url", "secondary_url", "full_text_url"):
            val = ident.get(key) or rec.get(key)
            if val:
                code_set.add(norm_code(val))
                tail = _posix(str(val)).rstrip("/").rsplit("/", 1)[-1]
                code_set.add(norm_code(tail))
        for alias in rec.get("aliases") or []:
            code_set.add(norm_code(alias))
        access = str(rec.get("access_status") or "unknown")
        if access not in ACCESS_LEVELS and access not in ACCESS_AVAILABILITY:
            problems.append(_label_problem("source", sid, "access_status", access, rel))
        rights = str(rec.get("rights") or "unknown")
        if rights not in RIGHTS:
            problems.append(_label_problem("source", sid, "rights", rights, rel))
        out.append({
            "id": sid,
            "title": str(rec.get("title") or ""),
            "type": str(rec.get("type") or "unknown"),
            "year": rec.get("year"),
            "identity": ident,
            "aliases": list(rec.get("aliases") or []),
            "access_status": access,
            "rights": rights,
            "access_observations": list(rec.get("access_observations") or []),
            "dossier_refs": list(rec.get("dossier_refs") or []),
            "corrections": list(rec.get("corrections") or []),
            "independence_group": str(rec.get("independence_group") or ""),
            "what_it_establishes": rec.get("what_source_actually_establishes"),
            "what_it_does_not_establish": rec.get("what_it_does_not_establish"),
            "codes": sorted(c for c in code_set if c),
            "raw": rec,
        })
    return out, problems


def _claims_from_files(files: list[tuple[str, str | None]]) -> tuple[list[dict], list[dict]]:
    """Parse claim notes from ``(rel, text)`` pairs already read by a ``CorpusReader``."""
    problems: list[dict] = []
    out: list[dict] = []
    for rel, text in files:
        if text is None:
            problems.append({"kind": "unreadable", "path": rel})
            continue
        fm, body_line = parse_front_matter(text)
        if fm is None or not fm.get("id"):
            out.append({"id": Path(rel).stem.split("_")[0], "path": rel, "line": 1,
                        "status": "legacy_prose", "kind": "unknown", "statement": None,
                        "legacy": True, "raw": {}})
            continue
        cid = str(fm["id"])
        status = str(fm.get("status") or "unreviewed")
        kind = str(fm.get("kind") or "unknown")
        if status not in CLAIM_STATUS:
            problems.append(_label_problem("claim", cid, "status", status, rel))
        if kind not in CLAIM_KINDS:
            problems.append(_label_problem("claim", cid, "kind", kind, rel))
        evidence = []
        for edge in fm.get("evidence") or []:
            if isinstance(edge, dict) and edge.get("ref"):
                evidence.append({"relation": str(edge.get("relation") or "supports"),
                                 "ref": str(edge["ref"]),
                                 "locator": str(edge.get("locator") or ""),
                                 "note": str(edge.get("note") or "")})
        out.append({"id": cid, "path": rel, "line": body_line,
                    "status": status, "kind": kind,
                    "statement": fm.get("statement") or fm.get("short_title"),
                    "scope": fm.get("scope") or {},
                    "does_not_apply_when": fm.get("does_not_apply_when") or {},
                    "evidence": evidence,
                    "code_anchors": [a for a in (fm.get("code_anchors") or []) if isinstance(a, dict)],
                    "review": fm.get("review") or {},
                    "legacy": False, "raw": fm})
    return out, problems


def load_sources(root: Path) -> tuple[list[dict], list[dict]]:
    """Load and normalise ``docs/knowledge/sources.yaml`` from the live tree."""
    return _sources_from_text(_read_text(Path(root) / SOURCES_REL), SOURCES_REL)


def load_claims(root: Path) -> tuple[list[dict], list[dict]]:
    """Load structured claim notes from ``docs/knowledge/claims/*.md`` in the live tree."""
    root = Path(root)
    cdir = root / CLAIMS_DIR
    if not cdir.is_dir():
        return [], [{"kind": "missing_dir", "path": CLAIMS_DIR}]
    files = [(_posix(p.relative_to(root)), _read_text(p)) for p in sorted(cdir.glob("*.md"))]
    return _claims_from_files(files)


def _yaml_mapping_from_text(text: str | None, rel: str) -> tuple[dict, list[dict]]:
    if text is None:
        return {}, [{"kind": "missing_file", "path": rel}]
    try:
        import yaml
        data = yaml.safe_load(text)
    except Exception as exc:
        return {}, [{"kind": "unparseable_yaml", "path": rel, "detail": str(exc)}]
    if not isinstance(data, dict):
        return {}, [{"kind": "wrong_top_level_shape", "path": rel, "detail": "expected a mapping"}]
    return data, []


def _vocabulary_from_text(text: str | None,
                          rel: str = VOCAB_REL) -> tuple[list[dict], list[dict]]:
    data, problems = _yaml_mapping_from_text(text, rel)
    concepts = [c for c in (data.get("concepts") or []) if isinstance(c, dict) and c.get("id")]
    for c in concepts:
        if not c.get("forbidden_equivalences"):
            problems.append({"kind": "concept_without_forbidden_equivalence", "severity": "warning",
                             "id": c["id"], "path": rel})
    return concepts, problems


def _metrics_from_text(text: str | None,
                       rel: str = METRICS_REL) -> tuple[list[dict], list[dict]]:
    data, problems = _yaml_mapping_from_text(text, rel)
    metrics = [m for m in (data.get("metrics") or []) if isinstance(m, dict) and m.get("symbol")]
    for m in metrics:
        role = str(m.get("role") or "")
        if role not in METRIC_ROLES:
            problems.append({"kind": "unknown_metric_role", "severity": "warning",
                             "symbol": m["symbol"], "value": role, "path": rel})
        if m.get("default") is not None or m.get("weight") is not None:
            problems.append({"kind": "metric_metadata_carries_a_value", "severity": "error",
                             "symbol": m["symbol"], "path": rel,
                             "note": "metrics.yaml is linkage-only; values live in code/SCORING_REFERENCE.md"})
    return metrics, problems


def _routes_from_text(text: str | None,
                      rel: str = ROUTES_REL) -> tuple[list[dict], list[dict]]:
    data, problems = _yaml_mapping_from_text(text, rel)
    routes = [r for r in (data.get("routes") or []) if isinstance(r, dict) and r.get("id")]
    for r in routes:
        if r.get("authorization") not in (None, "none"):
            problems.append({"kind": "route_grants_authorization", "id": r["id"],
                             "value": r.get("authorization"),
                             "note": "no route may authorize a campaign, gate, weight or solve"})
    return routes, problems


def load_vocabulary(root: Path) -> tuple[list[dict], list[dict]]:
    return _vocabulary_from_text(_read_text(Path(root) / VOCAB_REL), VOCAB_REL)


def load_metrics(root: Path) -> tuple[list[dict], list[dict]]:
    return _metrics_from_text(_read_text(Path(root) / METRICS_REL), METRICS_REL)


def load_routes(root: Path) -> tuple[list[dict], list[dict]]:
    return _routes_from_text(_read_text(Path(root) / ROUTES_REL), ROUTES_REL)


def _registry_snapshot(reader: CorpusReader) -> tuple[dict[str, list[dict]], list[dict], list[dict]]:
    """Structured layers + the registry file entries that supplied them.

    Deliberately independent of ``--include``: that flag filters the document corpus only, and it
    must never silently filter or admit a source/claim/concept/metric/route record.
    """
    layers: dict[str, list[dict]] = {}
    problems: list[dict] = []
    entries: list[dict] = []

    sources, sp = _sources_from_text(reader.text(SOURCES_REL), SOURCES_REL)
    claims, cp = _claims_from_files([
        (rel, reader.text(rel))
        for rel in reader.listing()
        if Path(rel).parent.as_posix() == CLAIMS_DIR and Path(rel).suffix.lower() == ".md"])
    concepts, vp = _vocabulary_from_text(reader.text(VOCAB_REL), VOCAB_REL)
    metrics, mp = _metrics_from_text(reader.text(METRICS_REL), METRICS_REL)
    routes, rp = _routes_from_text(reader.text(ROUTES_REL), ROUTES_REL)

    layers.update(sources=sources, claims=claims, concepts=concepts, metrics=metrics,
                  routes=routes)
    problems.extend(sp + cp + vp + mp + rp)
    if not claims and not any(p.get("kind") in ("unparseable_yaml", "missing_file") for p in cp):
        problems.append({"kind": "missing_dir", "path": CLAIMS_DIR})

    for rel in _registry_paths(reader):
        data = reader.read(rel)
        if data is not None:
            entries.append(_file_entry(rel, data, _index_kind(rel)))
    return layers, entries, problems


# --------------------------------------------------------------------------- corpus walk

def corpus_files(root: Path, includes: Iterable[str] | None = None) -> tuple[list[str], list[dict]]:
    """Sorted repo-relative POSIX paths under ``CORPUS_ROOTS``. Nothing outside them."""
    docs, excludes = WorktreeReader(root).documents(includes)
    return sorted(rel for rel, _ in docs), excludes


def _yaml_items(text: str, keys: Iterable[str]) -> list[tuple[str, int, str]]:
    """Split a YAML document into ``(item_id, line_1_based, text_block)`` by top-level item.

    PyYAML does not report line numbers, so the marker line is located by a regex on the rendered
    key. Deterministic and good enough for locators: the reported line is where the item starts.
    """
    lines = text.splitlines()
    starts: list[tuple[int, str]] = []
    for i, line in enumerate(lines):
        m = re.match(r"^\s{0,2}-\s+(?:id|symbol):\s*(\S+)\s*$", line)
        if m:
            starts.append((i, m.group(1).strip("\"'")))
    if not starts:
        return []
    out: list[tuple[str, int, str]] = []
    for n, (start, item_id) in enumerate(starts):
        end = starts[n + 1][0] if n + 1 < len(starts) else len(lines)
        block = "\n".join(lines[start:end])
        out.append((item_id, start + 1, block[:MAX_PASSAGE_CHARS]))
    return out


def _md_blocks(text: str, body_line: int) -> list[tuple[str, int, str]]:
    """Split Markdown into heading-scoped blocks; each block keeps its starting line and section."""
    lines = text.splitlines()
    heading_idx = [i for i, line in enumerate(lines) if TITLE_RE.match(line)]
    if not heading_idx:
        chunk = "\n".join(lines)
        return [("", body_line, chunk[:MAX_PASSAGE_CHARS])] if chunk.strip() else []
    blocks: list[tuple[str, int, str]] = []
    for n, start in enumerate(heading_idx):
        end = heading_idx[n + 1] if n + 1 < len(heading_idx) else len(lines)
        body = "\n".join(lines[start:end]).strip()
        if not body:
            continue
        title = TITLE_RE.match(lines[start]).group(1).strip()
        blocks.append((title, start + 1, body[:MAX_PASSAGE_CHARS]))
    return blocks


# --------------------------------------------------------------------------- index build

DDL = """
create table if not exists meta(key text primary key, value text not null);
create table if not exists docs(
  doc_id integer primary key, path text not null, kind text not null, sha256 text not null,
  bytes integer not null, title text not null);
create table if not exists passages(
  passage_id integer primary key, doc_id integer not null, line integer not null,
  section text not null, body text not null, source_id text, claim_id text);
create table if not exists codes(
  code text not null, doc_id integer not null, line integer not null,
  source_id text, kind text not null, path text not null default '');
create index if not exists codes_code on codes(code);
create table if not exists records(
  record_id text not null, layer text not null, path text not null, line integer not null);
create table if not exists structured(
  row_id integer primary key, layer text not null, record_id text not null,
  path text not null, line integer not null, sha256 text not null,
  file_sha256 text not null, body text not null);
create index if not exists structured_layer on structured(layer, record_id);
"""

FTS_DDL = """
create virtual table if not exists passages_fts using fts5(
  body, section, path unindexed, doc_id unindexed, line unindexed, tokenize='unicode61');
"""


def _doc_kind(rel: str) -> str:
    if rel == SOURCES_REL:
        return "sources"
    if rel.startswith(CLAIMS_DIR + "/"):
        return "claim"
    if rel == VOCAB_REL:
        return "vocabulary"
    if rel == METRICS_REL:
        return "metrics"
    if rel == ROUTES_REL:
        return "routes"
    if rel.startswith("docs/research/"):
        return "dossier"
    return "knowledge"


def _utcnow():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc)


def _line_in(text: str, needle: str) -> int:
    for i, line in enumerate(text.splitlines(), start=1):
        if line.strip() == needle.strip():
            return i
    return 1


def _structured_body(record: dict) -> str:
    # Insertion order from YAML is stable, so this is deterministic; sort_keys would crash on a
    # YAML 1.1 key such as ``on:`` (parsed as the boolean True) mixed with string keys.
    return json.dumps(record, ensure_ascii=False, default=str)


def _insert_structured(conn, layer: str, record_id: str, path: str, line: int,
                       record: dict, file_sha: str) -> None:
    body = _structured_body(record)
    conn.execute(
        "insert into structured(layer,record_id,path,line,sha256,file_sha256,body) "
        "values(?,?,?,?,?,?,?)",
        (layer, str(record_id), path, int(line or 1), sha256(body.encode("utf-8")),
         file_sha or "", body))


def _publish(src: Path, dst: Path) -> str:
    """Atomically move ``src`` onto ``dst``. Returns ``"replaced"`` or ``"kept_existing"``.

    ``os.replace`` is atomic, so a reader sees the old file or the new one and never a partial
    write. On Windows a concurrent reader can hold ``dst`` open; then the identical existing file
    is kept and only our own temp is removed. No other build's output is ever deleted.
    """
    last: Exception | None = None
    for attempt in range(60):
        try:
            os.replace(src, dst)
            return "replaced"
        except PermissionError as exc:  # a reader/builder holds the destination open
            last = exc
            time.sleep(min(0.02 * (attempt + 1), 0.25))
    if dst.exists() and src.exists():
        src.unlink()
        return "kept_existing"
    raise last if last is not None else PermissionError(f"cannot publish {dst}")


def build_index(root: Path, *, source_mode: str = "worktree", includes: Iterable[str] | None = None,
                out: Path | None = None, commit: str | None = None) -> dict:
    """Build the literature index. Returns the manifest dict.

    ``source_mode="head"`` reads an explicit ``git ls-tree`` file list and the committed bytes at
    ``commit``; ``"worktree"`` makes ONE pass over the checkout. Both modes go through a
    ``CorpusReader``, and the manifest records the mode, the commit, each file's hash and the
    ``--include`` filter. ``--include`` filters the DOCUMENT corpus only: every structured record
    is read from its registry file whether or not a glob would have admitted that file.
    """
    root = Path(root).resolve()
    if source_mode not in ("worktree", "head"):
        raise ValueError("source_mode must be 'worktree' or 'head'")
    include_globs = sorted({str(g) for g in (includes or [])})
    reader = HeadReader(root, commit) if source_mode == "head" else WorktreeReader(root)
    docs, excludes = reader.documents(include_globs)

    layers, registry_entries, problems = _registry_snapshot(reader)
    sources, claims = layers["sources"], layers["claims"]
    concepts, metrics, routes = layers["concepts"], layers["metrics"], layers["routes"]

    manifest_sources = [{"path": rel, "sha256": sha256(data),
                         "sha256_lf": sha256(_lf_bytes(data)), "bytes": len(data),
                         "kind": _doc_kind(rel)} for rel, data in docs]
    file_sha = {entry["path"]: entry["sha256"] for entry in registry_entries}

    ident = {
        "schema": SCHEMA,
        "generator": GENERATOR,
        "source_mode": reader.mode,
        "source_commit": reader.commit if source_mode == "head" else None,
        "include": include_globs,
        "include_scope": "documents only; structured records are never filtered by --include",
        "sources": sorted(manifest_sources, key=lambda e: e["path"]),
        "registry_files": sorted(registry_entries, key=lambda e: e["path"]),
        "excludes": sorted(excludes, key=lambda e: (e["path"], e["reason"])),
        "counts": {"sources": len(sources), "claims": len(claims), "concepts": len(concepts),
                   "metrics": len(metrics), "routes": len(routes), "docs": len(manifest_sources)},
    }
    manifest_sha = sha256(json.dumps(ident, sort_keys=True, ensure_ascii=False).encode("utf-8"))
    built_utc = iso(_utcnow())

    out_dir = Path(out) if out else root / DEFAULT_OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"{(ident['source_commit'] or 'worktree')[:12]}_{manifest_sha[:8]}"
    db_path = out_dir / f"{stem}.sqlite"
    manifest_path = db_path.with_suffix(".manifest.json")
    nonce = f"{os.getpid()}-{uuid.uuid4().hex[:12]}"
    tmp_db = out_dir / f".{stem}.{nonce}.sqlite.tmp"
    tmp_manifest = out_dir / f".{stem}.{nonce}.manifest.json.tmp"

    line_maps: dict[str, dict[str, int]] = {}
    for rel in REGISTRY_FILES:
        text = reader.text(rel) or ""
        line_maps[rel] = {item_id: line for item_id, line, _ in _yaml_items(text, ())}

    try:
        conn = sqlite3.connect(tmp_db)
        fts = True
        try:
            conn.executescript(DDL)
            try:
                conn.executescript(FTS_DDL)
            except sqlite3.OperationalError:
                fts = False  # deterministic exact+token fallback is used by query()

            doc_ids: dict[str, int] = {}
            for i, src in enumerate(ident["sources"], start=1):
                rel = src["path"]
                doc_ids[rel] = i
                data = reader.read(rel)
                text = "" if data is None else _decode(data)
                title = ""
                for line in text.splitlines()[:40]:
                    m = TITLE_RE.match(line)
                    if m:
                        title = m.group(1).strip()
                        break
                conn.execute(
                    "insert into docs(doc_id,path,kind,sha256,bytes,title) values(?,?,?,?,?,?)",
                    (i, rel, src["kind"], src["sha256"], src["bytes"], title))

                if not text:
                    continue
                fm, body_line = parse_front_matter(text) if rel.endswith(".md") else (None, 1)
                kind = src["kind"]
                if rel.endswith((".yaml", ".yml")):
                    items = _yaml_items(text, ())
                    if items:
                        for item_id, line, body in items:
                            sid = item_id if kind == "sources" else None
                            cid = item_id if kind == "claim" else None
                            _insert_passage(conn, fts, i, rel, line, item_id, body, sid, cid)
                    else:
                        _insert_passage(conn, fts, i, rel, 1, "", text[:MAX_PASSAGE_CHARS],
                                        None, None)
                else:
                    for section, line, body in _md_blocks(text, body_line):
                        sid = None
                        cid = str(fm["id"]) if (fm and fm.get("id")) else None
                        _insert_passage(conn, fts, i, rel, line, section, body, sid, cid)

            for rec in sources:
                line = line_maps[SOURCES_REL].get(rec["id"]) or _line_in(
                    reader.text(SOURCES_REL) or "", f"- id: {rec['id']}")
                conn.execute("insert into records(record_id,layer,path,line) values(?,?,?,?)",
                             (rec["id"], "source", SOURCES_REL, line))
                _insert_structured(conn, "source", rec["id"], SOURCES_REL, line, rec,
                                   file_sha.get(SOURCES_REL, ""))
                for code in rec["codes"]:
                    conn.execute(
                        "insert into codes(code,doc_id,line,source_id,kind,path) "
                        "values(?,?,?,?,?,?)",
                        (code, doc_ids.get(SOURCES_REL, 0), line, rec["id"], "source",
                         SOURCES_REL))
            for claim in claims:
                line = claim.get("line") or 1
                conn.execute("insert into records(record_id,layer,path,line) values(?,?,?,?)",
                             (claim["id"], "claim", claim["path"], line))
                _insert_structured(conn, "claim", claim["id"], claim["path"], line, claim,
                                   file_sha.get(claim["path"], ""))
                conn.execute(
                    "insert into codes(code,doc_id,line,source_id,kind,path) values(?,?,?,?,?,?)",
                    (norm_code(claim["id"]), doc_ids.get(claim["path"], 0), line, None, "claim",
                     claim["path"]))
            for concept in concepts:
                line = line_maps[VOCAB_REL].get(concept["id"]) or 1
                conn.execute("insert into records(record_id,layer,path,line) values(?,?,?,?)",
                             (concept["id"], "concept", VOCAB_REL, line))
                _insert_structured(conn, "concept", concept["id"], VOCAB_REL, line, concept,
                                   file_sha.get(VOCAB_REL, ""))
                for code in {norm_code(concept["id"]),
                             *(norm_code(a) for a in concept.get("aliases") or [])}:
                    if code:
                        conn.execute(
                            "insert into codes(code,doc_id,line,source_id,kind,path) "
                            "values(?,?,?,?,?,?)",
                            (code, doc_ids.get(VOCAB_REL, 0), line, None, "concept", VOCAB_REL))
            for metric in metrics:
                line = line_maps[METRICS_REL].get(str(metric["symbol"])) or 1
                conn.execute("insert into records(record_id,layer,path,line) values(?,?,?,?)",
                             (str(metric["symbol"]), "metric", METRICS_REL, line))
                _insert_structured(conn, "metric", str(metric["symbol"]), METRICS_REL, line,
                                   metric, file_sha.get(METRICS_REL, ""))
                for part in str(metric["symbol"]).split("/"):
                    code = norm_code(part)
                    if code:
                        conn.execute(
                            "insert into codes(code,doc_id,line,source_id,kind,path) "
                            "values(?,?,?,?,?,?)",
                            (code, doc_ids.get(METRICS_REL, 0), line, None, "metric",
                             METRICS_REL))
            for route in routes:
                line = line_maps[ROUTES_REL].get(route["id"]) or 1
                conn.execute("insert into records(record_id,layer,path,line) values(?,?,?,?)",
                             (route["id"], "route", ROUTES_REL, line))
                _insert_structured(conn, "route", route["id"], ROUTES_REL, line, route,
                                   file_sha.get(ROUTES_REL, ""))
                conn.execute(
                    "insert into codes(code,doc_id,line,source_id,kind,path) values(?,?,?,?,?,?)",
                    (norm_code(route["id"]), doc_ids.get(ROUTES_REL, 0), line, None, "route",
                     ROUTES_REL))

            meta = {"schema": SCHEMA, "generator": GENERATOR, "source_mode": reader.mode,
                    "source_commit": ident["source_commit"] or "",
                    "manifest_sha256": manifest_sha,
                    "built_utc": built_utc,
                    "include": json.dumps(include_globs),
                    "fts5": "yes" if fts else "no",
                    "counts": json.dumps(ident["counts"], sort_keys=True)}
            for k, v in meta.items():
                conn.execute("insert into meta(key,value) values(?,?)", (k, v))
            conn.commit()
            check = conn.execute("pragma quick_check").fetchone()
            if not check or str(check[0]).lower() != "ok":
                raise RuntimeError(f"literature index failed its integrity check: {check}")
        finally:
            conn.close()

        if _publish(tmp_db, db_path) == "kept_existing":
            meta_existing, _, reasons = _db_meta_and_layers(db_path)
            if reasons or meta_existing.get("manifest_sha256") != manifest_sha:
                raise RuntimeError(
                    f"a different database already occupies {db_path} and could not be replaced: "
                    + "; ".join(reasons or ["manifest_sha256 mismatch"]))

        manifest = dict(ident, manifest_sha256=manifest_sha, db=_rel(root, db_path),
                        built_utc=built_utc, problems=problems)
        tmp_manifest.write_text(
            json.dumps(manifest, sort_keys=True, indent=1, ensure_ascii=False) + "\n",
            encoding="utf-8")
        if _publish(tmp_manifest, manifest_path) == "kept_existing":
            try:
                existing = json.loads(manifest_path.read_text(encoding="utf-8"))
            except Exception:
                existing = {}
            if existing.get("manifest_sha256") != manifest_sha:
                raise RuntimeError(f"{manifest_path} exists with a different manifest")
        return manifest
    finally:
        for leftover in (tmp_db, tmp_manifest):
            try:
                leftover.unlink()
            except OSError:
                pass



def _insert_passage(conn, fts: bool, doc_id: int, rel: str, line: int, section: str,
                    body: str, source_id: str | None, claim_id: str | None) -> None:
    cur = conn.execute(
        "insert into passages(doc_id,line,section,body,source_id,claim_id) values(?,?,?,?,?,?)",
        (doc_id, line, section, body, source_id, claim_id))
    if fts:
        conn.execute(
            "insert into passages_fts(rowid,body,section,path,doc_id,line) values(?,?,?,?,?,?)",
            (cur.lastrowid, body, section, rel, doc_id, line))


# --------------------------------------------------------------------------- query

def _query_codes(text: str) -> list[str]:
    out = {norm_code(text)}
    for token in re.split(r"[\s,;]+", text):
        if len(token) >= 4:
            out.add(norm_code(token))
    return sorted(c for c in out if len(c) >= 4)


def _trigger_text(text: str) -> str:
    """Normalise a request for trigger matching: separators become spaces.

    ``mouth-size`` and ``mouth size`` are the same trigger, ``cd_nacc`` matches ``cd nacc``, and
    ``RX?`` still matches the trigger term ``RX``. Applied to BOTH sides, so punctuation in a
    query cannot silently miss a route; dots are kept because ``10.17743`` and ``3.5 kHz`` are not
    safe to split.
    """
    spaced = re.sub(r"[^\w\.]+", " ", str(text).lower())
    return re.sub(r"\s+", " ", spaced).strip(" .")


def match_routes(text: str, routes: list[dict], *, family: str | None = None,
                 metric: str | None = None) -> list[dict]:
    """Route matches by trigger term / family / metric / symptom. Deterministic.

    ``family`` and ``metric`` are DECLARED, so they are compared for equality after separator
    normalisation (``directional_throat_v5`` must not match ``directional_throat_v5g``) and score
    high enough to beat a free-text term: a declared family alone is a route selection, not a hint.
    """
    low = _trigger_text(text)
    fam_key = _trigger_text(family or "")
    met_key = _trigger_text(metric or "")
    hits = []
    for route in routes:
        trig = route.get("triggers") or {}
        score = 0
        why: list[str] = []
        for term in trig.get("terms") or []:
            t = _trigger_text(term)
            if t and f" {t} " in f" {low} ":
                score += 3 if " " in t else 2
                why.append(f"term:{term}")
        for key in ("families", "metrics", "symptoms"):
            for item in trig.get(key) or []:
                if _trigger_text(item) and _trigger_text(item) in low:
                    score += 2
                    why.append(f"{key}:{item}")
        if fam_key:
            for item in trig.get("families") or []:
                if _trigger_text(item) == fam_key:
                    score += SCORE_FAMILY_TRIGGER
                    why.append(f"family={family}")
                    break
        if met_key:
            for item in trig.get("metrics") or []:
                if _trigger_text(item) == met_key:
                    score += SCORE_METRIC_TRIGGER
                    why.append(f"metric={metric}")
                    break
        if score:
            hits.append({"id": route["id"], "score": score, "why": why, "route": route})
    hits.sort(key=lambda h: (-h["score"], h["id"]))
    return hits


def select_route(hits: list[dict], requested: str | None = None) -> dict:
    """Turn scored route hits into ``(chosen, candidates, ambiguous, runners_up)``.

    ``candidates`` is the deterministic top 3 as ``{id, score, why}``. The top candidate is chosen
    even when the pick is close, because a packet with no route is worse than a packet that states
    its doubt — but ``ambiguous`` is then True and the runners-up are named.
    """
    candidates = [{"id": h["id"], "score": h["score"], "why": list(h["why"])}
                  for h in hits[:ROUTE_CANDIDATES]]
    if requested:
        return {"chosen": None, "candidates": candidates, "ambiguous": False, "runners_up": []}
    if not hits:
        return {"chosen": None, "candidates": [], "ambiguous": False, "runners_up": []}
    gap = (hits[0]["score"] - hits[1]["score"]) if len(hits) > 1 else ROUTE_AMBIGUITY_GAP
    ambiguous = bool(len(hits) > 1 and gap < ROUTE_AMBIGUITY_GAP)
    runners = [h["id"] for h in hits[1:ROUTE_CANDIDATES]] if ambiguous else []
    return {"chosen": hits[0]["route"], "candidates": candidates, "ambiguous": ambiguous,
            "runners_up": runners}


def family_universe(routes: Iterable[dict] = (), claims: Iterable[dict] = (),
                    concepts: Iterable[dict] = ()) -> list[str]:
    """Every family name the registries know, sorted. One list for scope matching and coverage."""
    names: set[str] = set()
    for route in routes or []:
        for fam in (route.get("triggers") or {}).get("families") or []:
            names.add(str(fam))
    for claim in claims or []:
        for key in ("scope", "does_not_apply_when"):
            for fam in (claim.get(key) or {}).get("families") or []:
                names.add(str(fam))
    for concept in concepts or []:
        for fam in concept.get("families") or []:
            names.add(str(fam))
    return sorted(n for n in names if n)


def families_in_text(text: str, universe: Iterable[str]) -> list[str]:
    """Families a free-text request names, using the same separator normalisation as triggers."""
    low = f" {_trigger_text(text)} "
    found = [str(fam) for fam in universe
             if _trigger_text(fam) and f" {_trigger_text(fam)} " in low]
    return sorted(set(found))


def claim_applicability(claim: dict, requested: Iterable[str]) -> tuple[str, str]:
    """``(applicability, reason)`` for one claim against the families the request declares.

    Tri-state and never optimistic: with no declared family the answer is ``unknown``, because
    "nobody said which family" must never be read as "it applies".
    """
    requested = [str(f) for f in requested or []]
    if not requested:
        return "unknown", "the request declares no family"
    scope_fams = [str(f) for f in ((claim.get("scope") or {}).get("families") or [])]
    dnap = claim.get("does_not_apply_when") or {}
    excluded = [str(f) for f in (dnap.get("families") or [])]
    contexts = [str(c) for c in (dnap.get("contexts") or [])]
    hit = [f for f in requested if f in excluded]
    if hit:
        reason = f"does_not_apply_when.families names {hit[0]}"
        if contexts:
            reason += f" (contexts: {', '.join(contexts)})"
        return "incompatible", reason
    if scope_fams:
        inside = [f for f in requested if f in scope_fams]
        if inside:
            return "applicable", f"scope.families includes {inside[0]}"
        return "incompatible", f"scope.families names only {scope_fams}"
    return "unknown", "claim declares no family in scope"


def concept_applicability(concept: dict, requested: Iterable[str],
                          claim_by_id: dict[str, dict]) -> tuple[str, str]:
    """``(applicability, reason)`` for one concept: its own families, else its claims' scopes."""
    requested = [str(f) for f in requested or []]
    if not requested:
        return "unknown", "the request declares no family"
    fams = [str(f) for f in concept.get("families") or []]
    if fams:
        inside = [f for f in requested if f in fams]
        if inside:
            return "applicable", f"concept families include {inside[0]}"
        return "incompatible", f"concept is registered for families {fams}"
    verdicts: list[tuple[str, str, str]] = []
    for cid in concept.get("claims") or []:
        claim = claim_by_id.get(str(cid))
        if claim is not None:
            verdict, why = claim_applicability(claim, requested)
            verdicts.append((verdict, str(cid), why))
    for wanted in ("applicable", "incompatible", "unknown"):
        for verdict, cid, why in verdicts:
            if verdict == wanted:
                return verdict, f"claim {cid}: {why}"
    return "unknown", "concept names no family and links no family-scoped claim"


_AES_NEARBY_RE = re.compile(r"\bAES\s+(?:[A-Za-z][\w\-]*\s+){0,3}(\d{3,6})\b", re.I)


def identifier_probes(text: str) -> list[dict]:
    """Every work/standard/claim the input names, in pattern order, deduped by (kind, value).

    More than one matters: "do we hold AES 998877 or DOI 10.9999/x" names two identifiers and
    BOTH must be resolved (or both reported not found). A request that names a topic returns [].
    """
    found: list[dict] = []
    seen: set[tuple[str, str]] = set()

    def add(kind: str, value: str, hit: str) -> None:
        key = (kind, norm_code(value))
        if value and key not in seen:
            seen.add(key)
            found.append({"kind": kind, "value": str(value), "text": hit})

    for kind, pattern in IDENTIFIER_PATTERNS:
        for m in pattern.finditer(str(text or "")):
            value = m.group(1) if m.groups() else m.group(0)
            add(kind, str(value), m.group(0))
    # "AES elibrary paper 998877": the id sits a few words after the AES token.
    for m in _AES_NEARBY_RE.finditer(str(text or "")):
        add("aes_elibrary_id", m.group(1), m.group(0))
    return found


def identifier_probe(text: str) -> dict | None:
    """The first identifier the input names, or ``None`` for a topic-shaped request."""
    probes = identifier_probes(text)
    return probes[0] if probes else None


_REFERENCE_RE = re.compile(r"(?:docs|runs|examples|tools)/[\w./\-]+\.(?:md|ya?ml)")
_BARE_REFERENCE_RE = re.compile(r"`([\w.\-]+\.(?:md|ya?ml))`")
#: Reference expansion reads at most this many candidates per query and adds at most EXPANSION_MAX.
EXPANSION_SCAN = 40
EXPANSION_MAX = 6
#: A request that asks whether something APPLIES ("may I relabel…", "do the polars still describe
#: it…") is a scope question: the document that decides the scope IS the answer, so it leads.
SCOPE_QUESTION_RE = re.compile(
    r"\b(?:may i|can i|should i|still (?:describe|apply|valid|stand)|instead of|re-?label|"
    r"applicab\w*|comparable|same (?:axis|leaderboard|scale)|be reused|valid for|"
    r"does (?:that|this) (?:still|apply))\b", re.I)


def _label_tokens(text: str) -> list[str]:
    return [t for t in re.split(r"[^\w\-]+", str(text or "").lower()) if t]


def label_in_text(label: str, low: str) -> bool:
    """Whole-token match of a concept label/alias, so ``J`` and ``rip`` are not arbitrary substrings.

    A multi-token label needs all of its tokens present as words (``V relief`` needs both);
    a single-token label needs one whole word. This is what lets the alias ``J`` select the
    objective-identity concept without matching every word containing the letter.
    """
    tokens = _label_tokens(label)
    if not tokens:
        return False
    text_tokens = set(_label_tokens(low))
    return all(t in text_tokens for t in tokens)


def _corpus_refs(root: Path, rel: str, corpus: Iterable[str]) -> list[str]:
    """Repo-relative corpus documents that ``rel`` points at, in order of appearance."""
    text = _read_text(Path(root) / rel) or ""
    corpus = list(corpus)
    by_name: dict[str, list[str]] = {}
    for path in corpus:
        by_name.setdefault(path.rsplit("/", 1)[-1], []).append(path)
    out: list[str] = []
    for pattern, bare in ((_REFERENCE_RE, False), (_BARE_REFERENCE_RE, True)):
        for m in pattern.finditer(text):
            ref = str(m.group(0) if not bare else m.group(1)).strip()
            if bare or "/" not in ref:
                options = by_name.get(ref.rsplit("/", 1)[-1], [])
                if len(options) != 1:
                    continue
                ref = options[0]
            if any(ref.startswith(base + "/") for base in CORPUS_ROOTS) and ref not in out:
                out.append(ref)
    return out


def _connect(db: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(f"file:{_posix(db)}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _db_meta(conn) -> dict:
    return {r["key"]: r["value"] for r in conn.execute("select key,value from meta")}


def _rel(root: Path, path: Path) -> str:
    try:
        return _posix(Path(path).relative_to(root))
    except ValueError:
        return _posix(path)


def _db_meta_and_layers(db: Path, *, connection=None, load_layers=True) -> tuple[dict, dict[str, list[dict]], list[str]]:
    """Open a DB read-only and read ``meta`` plus every frozen structured record.

    Never raises: a truncated, half-published or pre-frozen-corpus database is reported through
    ``reasons`` so callers can refuse it instead of answering from it.
    """
    layers: dict[str, list[dict]] = {k: [] for k in
                                     ("source", "claim", "concept", "metric", "route")}
    reasons: list[str] = []
    try:
        conn = connection if connection is not None else _connect(db)
    except sqlite3.Error as exc:
        return {}, layers, [f"unopenable: {exc}"]
    try:
        tables = {r["name"] for r in
                  conn.execute("select name from sqlite_master where type='table'")}
        missing = [t for t in INDEX_TABLES if t not in tables]
        if missing:
            reasons.append("missing_tables:" + ",".join(missing))
        meta = _db_meta(conn)
        if not missing and load_layers:
            for row in conn.execute("select layer, body from structured order by row_id"):
                layers.setdefault(str(row["layer"]), []).append(json.loads(row["body"]))
    except (sqlite3.Error, ValueError, TypeError) as exc:
        return {}, layers, [f"corrupt: {exc}"]
    finally:
        if connection is None:
            conn.close()
    return meta, layers, reasons


def _index_info(db: Path, root: Path, *, connection=None, load_layers=True) -> dict:
    """What a candidate index is, and whether it may be answered from."""
    db = Path(db)
    info: dict[str, Any] = {
        "path": db, "rel": _rel(root, db), "ok": False, "reasons": [],
        "mode": None, "commit": None, "built_utc": None, "manifest_sha256": None,
        "manifest": None, "meta": {}, "layers": {k: [] for k in
                                                 ("source", "claim", "concept", "metric", "route")},
    }
    manifest_path = db.with_suffix(".manifest.json")
    manifest: dict | None = None
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception as exc:
            info["reasons"].append(f"unparseable_manifest: {exc}")
    else:
        info["reasons"].append("missing_manifest")

    meta, layers, reasons = _db_meta_and_layers(db, connection=connection, load_layers=load_layers)
    info["meta"], info["layers"] = meta, layers
    info["reasons"].extend(reasons)
    if meta.get("schema") != SCHEMA:
        info["reasons"].append("schema_mismatch")

    if manifest is not None and isinstance(manifest, dict):
        if manifest.get("schema") != SCHEMA:
            info["reasons"].append("manifest_schema_mismatch")
        if not meta.get("manifest_sha256") or \
                meta.get("manifest_sha256") != manifest.get("manifest_sha256"):
            info["reasons"].append("manifest_sha_mismatch")
        info.update(mode=manifest.get("source_mode"), commit=manifest.get("source_commit"),
                    manifest_sha256=manifest.get("manifest_sha256"), manifest=manifest)
        info["built_utc"] = meta.get("built_utc") or manifest.get("built_utc")
    elif manifest is not None:
        info["reasons"].append("manifest_wrong_shape")
    info["ok"] = not info["reasons"]
    return info


def _index_candidates(root: Path) -> list[dict]:
    d = Path(root) / DEFAULT_OUT_DIR
    if not d.is_dir():
        return []
    return [_index_info(db, root) for db in sorted(d.glob("*.sqlite"))]


def _latest_db(root: Path, *, candidates=None) -> dict | None:
    """The newest index that may be answered from, or ``None``.

    A candidate is usable only when its manifest exists, parses, and matches the database
    (schema + ``manifest_sha256``) and the database has the frozen-corpus tables. Selection is by
    recorded ``built_utc``, never by mtime alone; ``mode``/``commit`` travel with the result so
    callers can state what they are answering from.
    """
    verified = [info for info in (_index_candidates(root) if candidates is None else candidates)
                if info["ok"]]
    if not verified:
        return None
    verified.sort(key=lambda i: (str(i.get("built_utc") or ""),
                                 i["path"].stat().st_mtime, i["path"].name), reverse=True)
    return verified[0]


def _batch_latest_db(root: Path) -> dict | None:
    """Fully validate candidates in priority order, stopping at the first usable one.

    The metadata-only pass is only a shortlist: structured JSON is always decoded for
    the selected candidate, and a corrupt newer candidate cannot hide an older valid one.
    Nothing is retained between requests. If metadata changes during selection, fall back
    to the ordinary full scan.
    """
    d = root / DEFAULT_OUT_DIR
    if not d.is_dir():
        return None
    shortlist = [_index_info(db, root, load_layers=False) for db in sorted(d.glob("*.sqlite"))]
    shortlist = [item for item in shortlist if item["ok"]]
    shortlist.sort(key=lambda i: (str(i.get("built_utc") or ""),
                                  i["path"].stat().st_mtime, i["path"].name), reverse=True)
    for partial in shortlist:
        full = _index_info(partial["path"], root)
        if full["ok"]:
            if any(full[k] != partial[k] for k in ("meta", "manifest", "built_utc")):
                return _latest_db(root)
            return full
    return None


def _entry_matches(entry: dict, data: bytes) -> bool:
    if sha256(data) == entry.get("sha256"):
        return True
    expected = entry.get("sha256_lf")
    return bool(expected) and sha256(_lf_bytes(data)) == expected


def _stale_detail(root: Path, manifest: dict | None) -> dict:
    """Every path whose current worktree bytes differ from the frozen set, with a direction."""
    manifest = manifest or {}
    entries: dict[str, dict] = {}
    for entry in manifest.get("sources") or []:
        entries[str(entry["path"])] = entry
    for entry in manifest.get("registry_files") or []:
        entries.setdefault(str(entry["path"]), entry)

    reader = WorktreeReader(root)
    docs, _ = reader.documents(manifest.get("include") or [])
    current: dict[str, bytes] = {rel: data for rel, data in docs}
    for rel in _registry_paths(reader):
        if rel not in current:
            data = reader.read(rel)
            if data is not None:
                current[rel] = data

    added = sorted(set(current) - set(entries))
    deleted = sorted(set(entries) - set(current))
    modified = sorted(rel for rel in set(current) & set(entries)
                      if not _entry_matches(entries[rel], current[rel]))
    changes = ([{"path": p, "direction": "added"} for p in added]
               + [{"path": p, "direction": "modified"} for p in modified]
               + [{"path": p, "direction": "deleted"} for p in deleted])
    return {"stale": bool(changes), "added": added, "modified": modified, "deleted": deleted,
            "changes": changes, "tracked": len(entries)}


# One attachment may issue several queries against the same frozen research corpus. The
# batch is request-local, lazy and never survives a caller's with-block. A read transaction
# pins structured rows, locators and FTS to one SQLite revision. Only pinned queries share
# expansion paths. Live registry fallbacks rescan. No mtime/TTL cache or shared connection.
_QUERY_BATCH = ContextVar("literature_query_batch", default=None)


@contextmanager
def query_batch(root: Path):
    state = {"root": Path(root).resolve(), "connection": None}
    token = _QUERY_BATCH.set(state)
    try:
        yield
    finally:
        try:
            if state["connection"] is not None:
                state["connection"].close()
        finally:
            _QUERY_BATCH.reset(token)


def _query_selection(root: Path, db: Path | None):
    """Return index/candidates/read connection/staleness; reuse only a pinned frozen revision."""
    state = _QUERY_BATCH.get()
    batch = state if db is None and state is not None and state["root"] == root else None
    if batch is not None and batch["connection"] is not None:
        return copy.deepcopy(batch["index"]), [], batch["connection"], copy.deepcopy(batch["stale"])
    if db is not None:
        return _index_info(Path(db), root), [], None, None
    if batch is not None:
        index = _batch_latest_db(root)
        # Retain the complete diagnostics and live fallback when no candidate is usable.
        candidates = _index_candidates(root) if index is None else []
    else:
        candidates = _index_candidates(root)
        index = _latest_db(root, candidates=candidates)
    if batch is None or index is None:
        return index, candidates, None, None
    conn = _connect(index["path"])
    try:
        conn.execute("BEGIN")
        pinned = _index_info(index["path"], root, connection=conn)
        if not pinned["ok"] or pinned != index:
            raise ValueError("research index changed while opening request snapshot")
        stale = _stale_detail(root, pinned["manifest"])
    except BaseException:
        conn.close()
        raise
    batch.update(connection=conn, index=pinned, stale=stale)
    return copy.deepcopy(pinned), [], conn, copy.deepcopy(stale)


def _fts_quote(text: str) -> str:
    return '"' + str(text).replace('"', '""') + '"'


#: Words that carry no retrieval signal. Kept short and explicit: every entry here is a word that
#: appears in the corpus's prose in every section, so matching it only adds noise.
TERM_STOPWORDS = frozenset("""
about above across after again against all almost along already also although always among another
any anyone anything are around because been before being below between both but can cannot could
did does doing done down during each either else enough even ever every few first for four from
further has have having here how however into its itself just last least less like made make many
may might more most much must near need neither never next no none nor not now off often once one
only onto other others otherwise our out over own perhaps quite rather really same several shall
should since some someone something still such than that the their them then there therefore these
they thing things this those though three through thus to together too toward two under until upon
use used using very was want way were what whatever when where whether which while who whom why will
with within without would yes yet you your yours
""".split())


def _query_terms(text: str, limit: int = 10) -> list[str]:
    """Distinct search terms, lowercased, in query order. Separators are dropped, not the words."""
    raw = [t for t in re.split(r"[^\w\.\-/]+", str(text or ""))
           if len(t) >= 3 and t.lower() not in TERM_STOPWORDS]
    return list(dict.fromkeys(t.lower() for t in raw))[:limit]


def _intent_signals(req: Request, text: str,
                    metric_symbols: Iterable[str] = ()) -> list[str]:
    """Why this request is scientific rather than routine. An EMPTY list means "no signal".

    A routine route may only short-circuit when there is nothing scientific to ground: no declared
    family, no metric, no identifier, no claim id, and no explicitly requested route.
    """
    signals: list[str] = []
    if req.family:
        signals.append(f"family:{req.family}")
    if req.metric:
        signals.append(f"metric:{req.metric}")
    if req.intent:
        signals.append(f"intent:{req.intent}")
    if req.route:
        signals.append(f"route:{req.route}")
    probe = identifier_probe(text)
    if probe:
        signals.append(f"identifier:{probe['value']}")
    low = str(text or "").lower()
    for symbol in metric_symbols:
        if symbol and label_in_text(str(symbol), low):
            signals.append(f"metric-in-text:{symbol}")
            break
    return signals


def _route_view(route: dict) -> dict:
    return {"id": route["id"], "question": route.get("question", ""),
            "coverage": route.get("coverage"),
            "coverage_note": route.get("coverage_note"),
            "authorization": route.get("authorization", "none")}


def _readiness(result: dict) -> dict:
    """Whether this packet may be called CERTIFIABLE, and every reason it may not.

    Advisory queries always return the packet; ``--require-ready`` is the only caller that turns
    this into a non-zero exit. Blocking conditions are the packet's own: a stale index, a missing
    required source, an edge that did not verify, an edge whose own status is stale/unavailable, a
    contradictory edge, and any bridge warning.
    """
    blocking: list[dict] = []
    if result.get("stale"):
        index = result.get("index") or {}
        blocking.append({"kind": "stale_index",
                         "detail": f"index built {index.get('built_utc') or 'unknown'}, "
                                   f"{len(result.get('stale_paths') or [])} path(s) changed"})
    for item in result.get("missing") or []:
        blocking.append({"kind": "missing", "id": item.get("id"), "why": item.get("why")})
    for edge in result.get("bridge_edges") or []:
        check = edge.get("check") or {}
        if edge.get("status") == "resolved" and (check.get("resolved") is not True
                                                 or check.get("ok") is not True):
            blocking.append({"kind": "bridge_edge_unverified", "edge": edge.get("id"),
                             "detail": check.get("detail")})
        if edge.get("status") in ("stale", "unavailable"):
            blocking.append({"kind": f"bridge_status_{edge['status']}", "edge": edge.get("id")})
        if edge.get("relation") == "contradicts":
            blocking.append({"kind": "contradictory_edge", "edge": edge.get("id")})
    for warning in result.get("bridge_warnings") or []:
        blocking.append({"kind": "bridge_warning", "detail": warning})
    return {"certifiable": not blocking, "mode": result.get("readiness_mode") or "advisory",
            "checked_edges": len(result.get("bridge_edges") or []), "blocking": blocking}


def _stamp(result: dict, started: float) -> dict:
    """Shared tail for every return path: elapsed time, readiness and the access legend."""
    if result.get("readiness") is None:
        result["readiness"] = _readiness(result)
    result["elapsed_ms"] = round((time.perf_counter() - started) * 1000.0, 1)
    result["access_legend"] = {"levels": ACCESS_LEVELS, "availability": ACCESS_AVAILABILITY,
                               "rights": RIGHTS,
                               "note": "a retrieved link is not evidence of reading or of permission"}
    return result


def _source_locators(root: Path, db_path: Path | None,
                     sources: list[dict], *, connection=None) -> dict[str, dict]:
    """``source id -> {path, line}``: a locator the caller can actually open."""
    out: dict[str, dict] = {}
    if db_path is not None:
        try:
            conn = connection if connection is not None else _connect(db_path)
            try:
                for row in conn.execute(
                        "select record_id, path, line from records where layer='source'"):
                    out[str(row["record_id"])] = {"path": row["path"], "line": int(row["line"])}
            finally:
                if connection is None:
                    conn.close()
        except sqlite3.Error:
            out = {}
    if not out:
        text = _read_text(Path(root) / SOURCES_REL) or ""
        lines = {iid: ln for iid, ln, _ in _yaml_items(text, ())}
        for rec in sources:
            out[rec["id"]] = {"path": SOURCES_REL, "line": lines.get(rec["id"], 1)}
    return out


def _live_code_rows(root: Path, sources: list[dict], claims: list[dict],
                    concepts: list[dict], metrics: list[dict], routes: list[dict],
                    codes: Iterable[str]) -> list[dict]:
    """The ``codes`` table's rows, rebuilt from the live registry (no index available)."""
    want = {str(c) for c in codes if c}
    if not want:
        return []
    line_maps: dict[str, dict[str, int]] = {}
    for rel in REGISTRY_FILES:
        line_maps[rel] = {iid: ln for iid, ln, _ in
                          _yaml_items(_read_text(Path(root) / rel) or "", ())}
    rows: list[dict] = []

    def add(code: str, layer: str, record_id: str, path: str, line: int,
            source_id: str | None = None) -> None:
        if code and code in want:
            rows.append({"code": code, "layer": layer, "record_id": record_id,
                         "key": str(source_id or record_id), "source_id": source_id,
                         "path": path, "line": int(line or 1), "title": ""})

    for rec in sources:
        for code in rec.get("codes") or []:
            add(code, "source", rec["id"], SOURCES_REL,
                line_maps[SOURCES_REL].get(rec["id"], 1), rec["id"])
    for claim in claims:
        add(norm_code(claim["id"]), "claim", claim["id"], claim["path"], claim.get("line") or 1)
    for concept in concepts:
        for code in {norm_code(concept["id"]),
                     *(norm_code(a) for a in concept.get("aliases") or [])}:
            if code:
                add(code, "concept", concept["id"], VOCAB_REL,
                    line_maps[VOCAB_REL].get(concept["id"], 1))
    for met in metrics:
        for part in str(met["symbol"]).split("/"):
            code = norm_code(part)
            if code:
                add(code, "metric", str(met["symbol"]), METRICS_REL,
                    line_maps[METRICS_REL].get(str(met["symbol"]), 1))
    for route in routes:
        add(norm_code(route["id"]), "route", route["id"], ROUTES_REL,
            line_maps[ROUTES_REL].get(route["id"], 1))
    return rows


def _exact_status(probe: dict | None, code_rows: list[dict]) -> str | None:
    """``resolved`` / ``not_found`` / ``ambiguous`` for ONE identifier, else ``None``.

    Kept as the single-identifier form of the status rule that ``query`` applies per identifier;
    the per-code record set is what makes ``ambiguous`` mean "one code, two records".
    """
    if probe is None:
        return None
    records: set[str] = set()
    for row in code_rows:
        records.add(str(row.get("key") or row.get("record_id")))
    if not records:
        return "not_found"
    return "resolved" if len(records) == 1 else "ambiguous"


def query(text: str = "", *, root: Path, db: Path | None = None, limit: int = 8,
          route: str | None = None, family: str | None = None, metric: str | None = None,
          request: Request | None = None, intent: str | None = None,
          readiness: str = "advisory") -> dict:
    """Resolve one request to a bucketed source/claim/route packet. Read-only.

    With a usable index the records come from that database and from nowhere else, so a frozen
    head build answers with committed values even in a dirty tree; any drift between the frozen
    set and the working tree is reported as ``stale`` with the paths and their direction. Without
    a usable index the live registry is read and the packet says so.

    The request is TYPED (``Request``): ``family`` and ``metric`` select the route, the route pick
    is reported as candidates with an explicit ``route_ambiguous`` flag, every claim/concept
    carries a tri-state ``applicability``, identifier-shaped input gets an ``exact_status``, and
    the ``routine_no_research`` route with no scientific intent returns an EMPTY packet on purpose.

    ``readiness="advisory"`` (default) never changes the packet; it only fills ``readiness`` so the
    caller can see WHY the packet is not certifiable. The CLI's ``--require-ready`` is the one place
    that turns that verdict into a non-zero exit.
    """
    root = Path(root).resolve()
    started = time.perf_counter()
    req = request if isinstance(request, Request) else Request(
        text=text, family=family, metric=metric, route=route, intent=intent)
    text = req.text
    warnings: list[str] = []
    index, candidates, connection, batch_stale = _query_selection(root, db)

    if db is not None:
        if not index["ok"]:
            warnings.append(
                f"index {_rel(root, Path(db))} is not usable ({'; '.join(index['reasons'])}): "
                "answers below come from the LIVE registry, not from a frozen build")
    else:
        if index is None:
            if candidates:
                warnings.append(
                    "no usable literature index: "
                    + "; ".join(f"{c['rel']} ({', '.join(c['reasons'])})" for c in candidates[:3])
                    + ". Answers below come from the LIVE registry; run `literature build`.")
            else:
                warnings.append(
                    "no literature index found; run `python -m hornlab_search.research literature "
                    "build`. Answers below come from the registry files only.")

    if index is not None and index["ok"]:
        frozen = index["layers"]
        sources = frozen.get("source") or []
        claims = frozen.get("claim") or []
        concepts = frozen.get("concept") or []
        metrics = frozen.get("metric") or []
        routes = frozen.get("route") or []
        db_path = index["path"]
    else:
        sources, _ = load_sources(root)
        claims, _ = load_claims(root)
        concepts, _ = load_vocabulary(root)
        metrics, _ = load_metrics(root)
        routes, _ = load_routes(root)
        db_path = None

    stale = batch_stale if batch_stale is not None else (
        _stale_detail(root, index["manifest"]) if db_path is not None else {
            "stale": False, "added": [], "modified": [], "deleted": [], "changes": [], "tracked": 0})

    result: dict[str, Any] = {
        "query": text, "request": req.to_dict(), "root_mode": index["mode"] if db_path is not None
        else "live", "index": None, "route": None, "route_candidates": [], "route_ambiguous": False,
        "concepts": [], "metrics": [],
        "required": [], "recommended": [], "contrary": [], "historical": [],
        "missing": [], "forbidden_equivalences": [], "applicability_warnings": [],
        "exact_status": None, "exact": None, "diversity": None, "routine": False,
        "bridge_edges": [], "bridge_warnings": [], "derived_corrections": [],
        "readiness": None, "readiness_mode": readiness,
        "warnings": warnings,
        "stale": stale["stale"], "stale_paths": stale["changes"],
    }
    if db_path is not None:
        meta = index["meta"]
        result["index"] = {k: meta.get(k) for k in
                           ("schema", "generator", "source_mode", "source_commit",
                            "manifest_sha256", "fts5", "built_utc")}
        result["index"].update(db=index["rel"], mode=index["mode"], stale=stale["stale"],
                               stale_paths=stale["changes"])
        if stale["stale"]:
            result["warnings"].append(
                f"index STALE: the working tree changed after this {index['mode']} index was "
                f"built ({len(stale['changes'])} path(s): "
                f"{len(stale['added'])} added, {len(stale['modified'])} modified, "
                f"{len(stale['deleted'])} deleted). Answers below are the FROZEN values from "
                f"{index['rel']}, not current files; rebuild to refresh.")
        if index["mode"] == "worktree":
            result["warnings"].append(
                "index built from the WORKING TREE: values are a frozen snapshot of an uncommitted "
                "tree, not a committed, reproducible corpus")

    by_id = {r["id"]: r for r in sources}
    claim_by_id = {c["id"]: c for c in claims}
    concept_by_id = {c["id"]: c for c in concepts}
    locators = _source_locators(root, db_path, sources, connection=connection)
    universe = family_universe(routes, claims, concepts)
    declared_all = sorted({*req.declared_families, *families_in_text(text, universe)})
    known_universe = set(universe)
    declared_families = [f for f in declared_all if f in known_universe]
    unknown_families = [f for f in declared_all if f not in known_universe]
    result["request"]["families"] = declared_all
    result["request"]["known_families"] = declared_families
    result["request"]["unknown_families"] = unknown_families
    result["request"]["scope_known"] = bool(declared_families)
    for fam in unknown_families:
        # An unregistered family cannot be judged: "no record names it" is not "it applies".
        result["applicability_warnings"].append(
            f"family {fam!r} is not a registered family (no route, claim or concept names it): "
            "applicability is UNKNOWN for every record here, never 'applicable'")

    # --- route selection: an explicit --route wins, then family/metric triggers, then free text.
    hits = match_routes(text, routes, family=req.family or None, metric=req.metric or None)
    picked = select_route(hits, requested=req.route or None)
    result["route_candidates"] = picked["candidates"]
    chosen = None
    if req.route:
        chosen = next((r for r in routes if r["id"] == req.route), None)
        if chosen is None:
            known = sorted(str(r["id"]) for r in routes)
            result["error"] = {"kind": "unknown_route", "route": req.route,
                               "known_routes": known}
            result["warnings"].append(
                f"route '{req.route}' is not in {ROUTES_REL}: no packet was produced. Known "
                f"routes: {', '.join(known[:10])}"
                + (" ..." if len(known) > 10 else ""))
            result["found"] = False
            return _stamp(result, started)
    else:
        chosen = picked["chosen"]
        result["route_ambiguous"] = picked["ambiguous"]
        if picked["ambiguous"] and len(hits) > 1:
            runner_text = ", ".join(f"{h['id']} ({h['score']})" for h in hits[1:ROUTE_CANDIDATES])
            result["warnings"].append(
                f"route ambiguous: '{hits[0]['id']}' scores {hits[0]['score']} against "
                f"{runner_text} — the gap is below {ROUTE_AMBIGUITY_GAP}. The best candidate is "
                "reported below, but the runners-up are candidates too; pass --route to choose "
                "one and record the choice.")

    # --- negative control: routine request, no scientific intent -> EMPTY packet, on purpose.
    if chosen is not None and str(chosen["id"]) in ROUTINE_ROUTE_IDS:
        signals = _intent_signals(req, text, [m["symbol"] for m in metrics])
        result["intent_signals"] = signals
        if not signals:
            result["route"] = _route_view(chosen)
            result["required_evidence"] = list(chosen.get("required_evidence") or [])
            result["next_step"] = chosen.get("next_step")
            result["routine"] = True
            result["found"] = True
            result["warnings"].append(
                f"routine request: no acoustic grounding applies (route '{chosen['id']}' is the "
                "negative control). Required/recommended/contrary/historical and concepts/metrics "
                "are empty BY DESIGN; do not attach literature to UI copy, tooling or renames.")
            return _stamp(result, started)

    # --- the same negative control for a pure code-navigation request that matched no route.
    # "Where is night_status.py defined" names a file and a flag and nothing acoustic; the route
    # map's own symptom for it is "ordinary code navigation".
    if chosen is None and CODE_ARTIFACT_RE.search(text):
        signals = _intent_signals(req, text, [m["symbol"] for m in metrics])
        if not signals:
            result["intent_signals"] = []
            result["routine"] = True
            result["found"] = True
            result["warnings"].append(
                "routine request: this names a code artifact (file, symbol or CLI flag) and no "
                "scientific scope, so no acoustic grounding applies. The packet is empty BY "
                "DESIGN; answer from code and navigation only.")
            return _stamp(result, started)

    if chosen:
        result["route"] = _route_view(chosen)
        result["required_evidence"] = list(chosen.get("required_evidence") or [])
        result["next_step"] = chosen.get("next_step")
        for equiv in chosen.get("forbidden_equivalences") or []:
            result["forbidden_equivalences"].append({"text": equiv, "from": f"route:{chosen['id']}"})
        for sid in chosen.get("required_source_ids") or []:
            rec = by_id.get(sid)
            if rec is None:
                result["missing"].append({"id": sid, "why": "required by the route but absent from sources.yaml"})
            else:
                result["required"].append(_source_entry(rec, root, why="route-required",
                                                        locator=locators.get(str(sid))))
        for sid in chosen.get("contrary_source_ids") or []:
            rec = by_id.get(sid)
            if rec:
                result["contrary"].append(_source_entry(rec, root, why="route-contrary",
                                                        locator=locators.get(str(sid))))
        for sid in chosen.get("historical_source_ids") or []:
            rec = by_id.get(sid)
            if rec:
                result["historical"].append(_source_entry(rec, root, why="route-historical",
                                                          locator=locators.get(str(sid))))
        if chosen.get("coverage") == "uncovered":
            result["warnings"].append(
                f"route '{chosen['id']}' is UNCOVERED locally: {chosen.get('coverage_note', '')}")
        if not (chosen.get("required_source_ids") or []):
            result["warnings"].append(
                f"route '{chosen['id']}' pins no required source: every hit below is ADVISORY and "
                "does not constitute grounding")
        for out in chosen.get("out_of_corpus_evidence") or []:
            result.setdefault("out_of_corpus_evidence", []).append(str(out))
        if result.get("out_of_corpus_evidence"):
            result["warnings"].append(
                "decisive empirical evidence for this route lives OUTSIDE this index "
                "(docs/evidence or runs): consult the M1 research snapshot before concluding")
        for anchor in chosen.get("code_anchors") or []:
            if isinstance(anchor, dict):
                result["required"].append({
                    "kind": "code", "path": anchor.get("path"), "symbol": anchor.get("symbol"),
                    "why": f"route:{chosen['id']} code anchor", "access": None})
        for rel in chosen.get("contracts") or []:
            result["required"].append({"kind": "contract", "path": str(rel),
                                       "why": f"route:{chosen['id']} construction contract"})
        if chosen.get("doc_anchor"):
            result["required"].append({"kind": "doc", "path": str(chosen["doc_anchor"]),
                                       "why": f"route:{chosen['id']} canonical document"})
    elif hits:
        result["warnings"].append("routes matched but none was selected")

    # --- concept / metric resolution by alias, each with a tri-state family applicability
    low = text.lower()
    seen_concepts: set[str] = set()
    for concept in concepts:
        cid = str(concept["id"])
        names = [cid, *(concept.get("aliases") or [])]
        by_name = any(label_in_text(n, low) for n in names if str(n).strip())
        by_family = bool(req.family) and req.family in (concept.get("families") or [])
        if (not by_name and not by_family) or cid in seen_concepts:
            continue
        seen_concepts.add(cid)
        verdict, why = concept_applicability(concept, declared_families, claim_by_id)
        result["concepts"].append({
            "id": cid, "label": concept.get("label"),
            "provenance": concept.get("provenance"),
            "claims": list(concept.get("claims") or []),
            "families": list(concept.get("families") or []),
            # A concept's canonical document is how a *deciding* document becomes reachable when no
            # source record nominates it. Emitted (and rendered) rather than kept in the YAML only.
            "doc_anchor": concept.get("doc_anchor") or concept.get("documents") or None,
            "matched_by": "alias" if by_name else "family",
            "applicability": verdict, "applicability_reason": why})
        if verdict != "applicable":
            result["applicability_warnings"].append(
                f"concept {cid}: applicability={verdict} ({why})")
        for equiv in concept.get("forbidden_equivalences") or []:
            result["forbidden_equivalences"].append(
                {"text": equiv, "from": f"concept:{cid}"})

    seen_metrics: set[str] = set()
    for met in metrics:
        symbol = str(met["symbol"])
        if symbol in seen_metrics:
            continue
        if (metric and metric == symbol) or symbol.lower() in low \
                or str(met.get("label") or "").lower() in low:
            seen_metrics.add(symbol)
            result["metrics"].append(_metric_entry(met))

    # --- claims: concept/metric scope, the query text, and the declared family all put a claim in
    # play. Every non-supporting edge of a claim in play is ALWAYS surfaced.
    claim_hits: list[str] = []

    def _put_in_play(cid: Any) -> None:
        if cid and str(cid) not in claim_hits:
            claim_hits.append(str(cid))

    for concept in result["concepts"]:
        for cid in concept.get("claims") or []:
            _put_in_play(cid)
    for met in result["metrics"]:
        for cid in met.get("claims") or []:
            _put_in_play(cid)
    for claim in claims:
        if claim["id"].lower() in low:
            _put_in_play(claim["id"])
    if declared_families:
        declared = set(declared_families)
        for claim in claims:
            scoped = {str(f) for f in ((claim.get("scope") or {}).get("families") or [])}
            excluded = {str(f) for f in
                        ((claim.get("does_not_apply_when") or {}).get("families") or [])}
            if (scoped & declared) or (excluded & declared):
                _put_in_play(claim["id"])
    for cid in sorted(claim_hits):
        claim = claim_by_id.get(cid)
        if claim is None:
            result["missing"].append({"id": cid, "why": "concept/metric references a claim that does not exist"})
            continue
        verdict, why_app = claim_applicability(claim, declared_families)
        result["recommended"].append(_claim_entry(
            claim, why="scope match", applicability=verdict, applicability_reason=why_app))
        if verdict != "applicable":
            result["applicability_warnings"].append(
                f"claim {cid}: applicability={verdict} ({why_app})")

    in_play: set[str] = set(claim_hits)
    for item in (result["required"] + result["contrary"] + result["historical"]):
        if item.get("kind") == "source" and item.get("id"):
            in_play.add(str(item["id"]))
    for claim in claims:
        adverse = [e for e in (claim.get("evidence") or [])
                   if e.get("relation") in ("contradicts", "qualifies")]
        if not adverse:
            continue
        claim_in_play = claim["id"] in claim_hits or any(
            str(e.get("ref") or "") in in_play for e in (claim.get("evidence") or []))
        if not claim_in_play:
            continue
        for edge in adverse:
            result["contrary"].append({
                "kind": "claim_edge", "id": claim["id"], "claim": claim["id"],
                "relation": edge["relation"], "ref": edge["ref"],
                "locator": edge["locator"], "note": edge["note"],
                "why": f"claim {claim['id']} carries {edge['relation']} evidence"})

    # --- index lookups: exact codes first, then FTS / tokenised fallback. The DB was already read
    # once for meta + frozen records; codes/FTS come from the same file, never from the live tree.
    probe = identifier_probe(text)
    codes = _query_codes(text) if str(text).strip() else []
    code_rows: list[dict] = []
    passages: list[dict] = []
    if db_path is not None:
        conn = connection if connection is not None else _connect(db_path)
        try:
            meta = index["meta"]
            if codes:
                q = ("select distinct code, kind, source_id, doc_id, line, path from codes "
                     "where code in (%s)" % ",".join("?" * len(codes)))
                for row in conn.execute(q, codes).fetchall():
                    doc = conn.execute("select path, kind, title from docs where doc_id=?",
                                       (row["doc_id"],)).fetchone()
                    path = row["path"] or (doc["path"] if doc else None)
                    code_rows.append({
                        "code": row["code"], "layer": row["kind"], "record_id": row["source_id"],
                        "source_id": row["source_id"],
                        "key": str(row["source_id"] or
                                   f"{row['kind']}:{path}:{row['line']}"),
                        "path": path, "line": int(row["line"] or 1),
                        "title": doc["title"] if doc else ""})
                    if row["source_id"] and row["source_id"] in by_id:
                        result["required"].append(_source_entry(
                            by_id[row["source_id"]], root, why="exact identifier",
                            locator=locators.get(str(row["source_id"]))))
                        continue
                    if path is None:
                        continue
                    result["required"].append({
                        "kind": "exact_identifier", "id": row["source_id"],
                        "matched_code": row["code"], "record_layer": row["kind"],
                        "path": path, "line": int(row["line"] or 1),
                        "title": doc["title"] if doc else "",
                        "why": "exact identifier match (normalised)"})
            if meta.get("fts5") == "yes":
                terms = _query_terms(text)
                if terms:
                    # OR-recall, then require a real term overlap so a single common word cannot
                    # drag an unrelated dossier into the packet. Precision is the metric this
                    # layer is measured on (the rg baseline returns whole dossiers).
                    match = " OR ".join(_fts_quote(t) for t in terms)
                    need = 1 if len(terms) <= 2 else 2
                    try:
                        rows = conn.execute(
                            "select f.path as path, f.doc_id as doc_id, f.line as line, "
                            "f.section as section, f.body as body, "
                            "ps.source_id as source_id, ps.claim_id as claim_id, "
                            "bm25(passages_fts) as score "
                            "from passages_fts f join passages ps on ps.passage_id = f.rowid "
                            "where passages_fts match ? order by score, f.path, f.line "
                            "limit ?", (match, max(limit * 8, 32))).fetchall()
                    except sqlite3.OperationalError as exc:
                        rows = []
                        result["warnings"].append(
                            f"full-text query failed ({exc}): no passage recall for this request")
                    for row in rows:
                        blob = (str(row["body"]) + " " + str(row["section"])).lower()
                        hit_terms = [t for t in terms if t in blob]
                        if len(hit_terms) < need:
                            continue
                        why = f"full-text (bm25, {len(hit_terms)}/{len(terms)} terms)"
                        # A passage that IS a structured record resolves to the record, not to
                        # the YAML/Markdown text: the record carries scope, corrections,
                        # independence_group and dossier locators the passage cannot.
                        if row["source_id"] and row["source_id"] in by_id:
                            entry = _source_entry(by_id[row["source_id"]], root,
                                                  why=f"{why}; record block hit",
                                                  locator=locators.get(str(row["source_id"])))
                            entry["score"] = round(-float(row["score"]), 6)
                            passages.append(entry)
                            continue
                        if row["claim_id"] and row["claim_id"] in claim_by_id:
                            claim = claim_by_id[row["claim_id"]]
                            verdict, why_app = claim_applicability(claim, declared_families)
                            entry = _claim_entry(claim, why=f"{why}; claim note hit",
                                                 applicability=verdict,
                                                 applicability_reason=why_app)
                            entry["score"] = round(-float(row["score"]), 6)
                            passages.append(entry)
                            continue
                        window = _excerpt_around(row["body"], terms)
                        passages.append({
                            "kind": "passage", "path": row["path"], "line": int(row["line"]),
                            "section": row["section"], "excerpt": window,
                            "matched_excerpt": window, "matched_terms": hit_terms,
                            "why": why, "score": round(-float(row["score"]), 6)})
            else:
                result["warnings"].append(
                    "FTS5 unavailable at build time: exact/token fallback in use")
                passages = _fallback_passages(conn, _query_terms(text))
        finally:
            if connection is None:
                conn.close()
    else:
        code_rows = _live_code_rows(root, sources, claims, concepts, metrics, routes, codes)
        # The live path resolves identifiers too: an index is a cache, not a prerequisite for
        # saying "this DOI is SRC-…". Without this the status would say "resolved" while the
        # packet carried nothing, which is worse than either answer.
        for row in code_rows:
            if row.get("source_id") and row["source_id"] in by_id:
                result["required"].append(_source_entry(
                    by_id[row["source_id"]], root, why="exact identifier (live registry)",
                    locator=locators.get(str(row["source_id"]))))
            elif row.get("path"):
                result["required"].append({
                    "kind": "exact_identifier", "id": row.get("record_id"),
                    "matched_code": row["code"], "record_layer": row["layer"],
                    "path": row["path"], "line": int(row.get("line") or 1), "title": "",
                    "why": "exact identifier match (normalised, live registry)"})

    probes = identifier_probes(text)
    per_code: dict[str, set[str]] = {}
    for row in code_rows:
        per_code.setdefault(str(row["code"]), set()).add(
            str(row.get("key") or row.get("record_id")))
    exact_entries: list[dict] = []
    for probe in probes:
        # a code belongs to this identifier when its normalised form matches the identifier's
        want = {norm_code(probe["value"])} | {c for c in codes
                                              if norm_code(probe["value"]) in c or c in norm_code(
                                                  probe["value"])}
        matched = [{"code": code, "key": key} for code, keys in per_code.items()
                   if code in want for key in keys]
        records = sorted({str(r["key"]) for r in matched})
        exact_entries.append({"input": probe, "status": _exact_status(probe, matched),
                             "records": records[:6]})
    if probes:
        statuses = [e["status"] for e in exact_entries]
        status = ("not_found" if "not_found" in statuses
                  else ("ambiguous" if "ambiguous" in statuses else "resolved"))
        result["exact_status"] = status
        result["exact"] = {"inputs": exact_entries, "codes": codes[:6], "status": status,
                           "input": probes[0]}
        unresolved = [e["input"]["value"] for e in exact_entries if e["status"] == "not_found"]
        ambiguous = [e["input"]["value"] for e in exact_entries if e["status"] == "ambiguous"]
        if unresolved:
            result["warnings"].append(
                f"identifier(s) {', '.join(repr(u) for u in unresolved)} NOT in the registry "
                "(exact_status=not_found). Prose hits below are ADVISORY matches, not a "
                "resolution: report NOT FOUND and give the search terms instead of a summary.")
        if ambiguous:
            result["warnings"].append(
                f"identifier(s) {', '.join(repr(a) for a in ambiguous)} map to more than one "
                "record (exact_status=ambiguous): name which record is meant before using it.")
        if status == "not_found":
            for item in passages:
                item["advisory"] = True
                item["why"] = "ADVISORY (identifier NOT resolved): " + str(item.get("why"))
    else:
        status = None

    # --- passages: BM25 ascending (best first), then path, then line — never path alone.
    # Document diversity keeps at most PASSAGES_PER_DOCUMENT passages from one document.
    passages.sort(key=lambda p: (-float(p.get("score") or 0.0), str(p["path"]), int(p["line"])))
    kept, trimmed = _diversify_passages(passages, PASSAGES_PER_DOCUMENT)
    if trimmed:
        trimmed_paths = sorted({str(p["path"]) for p in trimmed})
        result["diversity"] = {"per_document": PASSAGES_PER_DOCUMENT, "trimmed": len(trimmed),
                               "paths": trimmed_paths,
                               "note": f"at most {PASSAGES_PER_DOCUMENT} passages per document"}
        result["warnings"].append(
            f"diversity: {len(trimmed)} passage(s) dropped because their document already had "
            f"{PASSAGES_PER_DOCUMENT} passages in the top-k ({', '.join(trimmed_paths)})")
    result["recommended"].extend(kept)

    # --- the document that DECIDES a claim's scope travels with the claim (item 3 + item 7).
    # These are added AFTER the bucket cap: a disclosed deciding document must never push a real
    # retrieval hit out of the packet.
    surfaced = {str(i.get("path")) for i in
                result["required"] + result["recommended"] + result["contrary"] + result["historical"]
                if i.get("path")}
    scope_docs: list[dict] = []
    for item in list(result["recommended"]):
        if item.get("kind") != "claim":
            continue
        claim = claim_by_id.get(str(item.get("id")))
        if claim is None:
            continue
        for doc in _evidence_documents(claim, root):
            if doc["path"] in surfaced:
                continue
            surfaced.add(doc["path"])
            scope_docs.append(doc)
            if len(scope_docs) >= 6:
                break
        if len(scope_docs) >= 6:
            break
    if scope_docs:
        result["scope_documents"] = [d["path"] for d in scope_docs]

    # --- one hop: corpus documents the retrieved documents point at. Bounded and disclosed.
    expanded: list[dict] = []
    if index is None or index.get("mode") != "head":
        everything = (result["required"] + result["recommended"] + result["contrary"]
                      + result["historical"])
        expanded, meta = _expansion_items(root, everything, _query_terms(text),
                                          _expansion_paths(root, connection))
        if meta.get("scanned"):
            result["expansion"] = meta
    # A claim's deciding document always leads the recommended bucket: "may I relabel this?" is
    # answered by the document that states the scope. A scope question additionally records that
    # it IS one, so the reader knows the applicability verdict is the answer, not a passage.
    if SCOPE_QUESTION_RE.search(text):
        result["scope_question"] = True
        result["warnings"].append(
            "this is an applicability (scope) question: the applicability verdicts and the "
            "scope_documents below are the answer; a passage is not")
    leading = list(scope_docs)
    if leading:
        result["recommended"] = leading + list(result["recommended"])

    # --- independence: two records in one group are ONE line of work, never two anchors.
    notes = _independence_report(result)
    if notes:
        result["independence_note"] = "; ".join(notes)
        result["independence_notes"] = notes
        result["warnings"].append(
            "independence: " + "; ".join(notes) + " — disclosed, not deduplicated")

    # --- gap accounting: a PARTIAL route is a gap too, and a missing required id is named.
    if chosen is not None:
        missing_required = [str(sid) for sid in (chosen.get("required_source_ids") or [])
                            if str(sid) not in by_id]
        coverage = chosen.get("coverage")
        note = chosen.get("coverage_note") or ""
        if coverage == "partial":
            line = f"route '{chosen['id']}' is PARTIAL, not answered from local holdings"
            if note:
                line += f": {note}"
            if missing_required:
                line += f" Required id(s) absent locally: {', '.join(missing_required)}."
            result["warnings"].append(line)
            if missing_required:
                result["missing"].append({
                    "id": str(chosen["id"]),
                    "why": (f"route is PARTIAL and requires {', '.join(missing_required)}, absent "
                            f"from {SOURCES_REL}" + (f": {note}" if note else ""))})
        elif missing_required:
            result["warnings"].append(
                f"route '{chosen['id']}' requires {', '.join(missing_required)}, absent from "
                f"{SOURCES_REL}: a required source is missing locally, so this packet is "
                "incomplete (not an answer).")
    # A route can also be the reason a packet record is thin: a source the packet carries may
    # belong to a route whose own coverage is partial/uncovered. That gap is reported, with the
    # absent ids, instead of the record being presented as if the holdings were complete.
    packet_sources = {str(i.get("id")) for i in
                      result["required"] + result["recommended"] + result["contrary"]
                      + result["historical"] if i.get("kind") == "source" and i.get("id")}
    if packet_sources:
        for route in routes:
            if str(route.get("id")) == (chosen or {}).get("id"):
                continue
            coverage = route.get("coverage")
            if coverage not in ("partial", "uncovered"):
                continue
            pinned = {str(sid) for sid in (route.get("required_source_ids") or [])}
            if not (pinned & packet_sources):
                continue
            absent = sorted(str(sid) for sid in (route.get("required_source_ids") or [])
                            if str(sid) not in by_id)
            why = (f"route '{route['id']}' covers {', '.join(sorted(pinned & packet_sources))} "
                   f"and is {coverage.upper()}"
                   + (f": {route.get('coverage_note')}" if route.get("coverage_note") else ""))
            if absent:
                why += f" Required id(s) absent from {SOURCES_REL}: {', '.join(absent)}."
            result["missing"].append({"id": str(route["id"]), "why": why})
            result["warnings"].append(why)

    # --- dedupe + explicit deterministic ordering (never by access level, never by similarity alone).
    # `required` is the "must be considered" bucket: truncating it would silently hide a route
    # requirement, so it gets a floor well above the similarity limit.
    caps = {"required": max(limit * 3, 12), "contrary": max(limit * 2, 10),
            "historical": limit, "recommended": limit, "missing": max(limit, 6)}
    for bucket, cap in caps.items():
        result[bucket] = _dedupe(result[bucket], cap)

    # --- evidence bridge: typed assertions attached to the claims this packet carries. The edges are
    # added AFTER the cap and live in their own UNCAPPED bucket: an edge is the one item here that
    # must never be lost to `--limit`, because dropping it would hide a failed check.
    bridge_ctx = _bridge_load(root)
    in_play_targets = {(str(item.get("kind")), str(item.get("id")))
                       for bucket in ("required", "recommended", "contrary", "historical")
                       for item in result[bucket]
                       if item.get("kind") in ("claim", "route") and item.get("id")}
    # A claim the REQUEST puts in play is a target even when the bucket cap cut its entry: the
    # edges must not vanish because `--limit` truncated the claim they belong to.
    in_play_targets |= {("claim", str(cid)) for cid in claim_hits}
    if chosen is not None:
        in_play_targets.add(("route", str(chosen["id"])))
    bridge_records, bridge_errors, bridge_warnings = _bridge_evaluate(
        bridge_ctx, set(claim_by_id), {str(r["id"]) for r in routes}, targets=in_play_targets)
    result["bridge_edges"] = bridge_records
    result["bridge_warnings"] = [str(w.get("why") or w.get("detail") or w.get("kind"))
                                 for w in bridge_warnings]
    for bucket in ("required", "recommended", "contrary", "historical"):
        for item in result[bucket]:
            if item.get("kind") != "claim" or not item.get("id"):
                continue
            mine = [rec for rec in bridge_records
                    if rec.get("target", {}).get("kind") == "claim"
                    and str(rec.get("target", {}).get("id")) == str(item["id"])]
            if mine:
                item["bridge_edges"] = mine
    for problem in bridge_errors:
        result["warnings"].append(
            "evidence bridge: " + str(problem.get("why") or problem.get("detail")
                                      or problem.get("kind") or "edge not verified"))
    corrections, correction_errors, correction_warnings = _load_derived_corrections(root)
    packet_claims = {str(item.get("id")) for bucket in
                     ("required", "recommended", "contrary", "historical")
                     for item in result[bucket] if item.get("kind") == "claim" and item.get("id")}
    packet_claims |= {str(cid) for cid in claim_hits}
    packet_families = set(declared_families)
    result["derived_corrections"] = [
        c for c in corrections
        if (isinstance(c.get("target"), dict) and str(c["target"].get("id")) in packet_claims)
        or (str((c.get("scope") or {}).get("family") or "") in packet_families)]
    for problem in correction_errors:
        result["warnings"].append("derived correction: " + str(problem.get("kind") or "invalid"))
    for warning in correction_warnings:
        result["warnings"].append("derived correction: " + str(warning.get("kind") or "warning"))

    # disclosed deciding documents go AFTER the cap so they never displace a retrieval hit
    tail = [d for d in scope_docs + expanded
            if str(d.get("path")) not in {str(i.get("path")) for i in result["recommended"]}]
    if tail:
        tail_seen: set[str] = set()
        for doc in tail:
            key = str(doc.get("path"))
            if key in tail_seen:
                continue
            tail_seen.add(key)
            result["recommended"].append(doc)

    if status == "not_found":
        # An identifier that does not resolve is a NOT FOUND, not a confident packet: the route
        # may still explain how to search, but nothing here may read as a resolution.
        result["found"] = False
        result["not_found"] = {
            "message": ("the identifier named in this request is not in the registry — do not "
                        "fabricate a source, summary or equation; report NOT FOUND and give the "
                        "search terms"),
            "identifiers": [e["input"] for e in exact_entries],
            "search_terms": _query_terms(text),
            "corpus": {"roots": list(CORPUS_ROOTS),
                       "excludes": ["docs/evidence (M1 surface)", "runs"]},
            "index_stamp": result.get("index"),
        }
    elif not any(result[b] for b in ("required", "recommended", "contrary", "historical")) \
            and not chosen:
        result["found"] = False
        result["not_found"] = {
            "message": ("no local record of this request — do not fabricate a source, summary or "
                        "equation; report the gap and give the search terms"),
            "search_terms": _query_terms(text),
            "corpus": {"roots": list(CORPUS_ROOTS), "excludes": ["docs/evidence (M1 surface)", "runs"]},
            "index_stamp": result.get("index"),
        }
    else:
        result["found"] = True

    return _stamp(result, started)


def _source_entry(rec: dict, root: Path, why: str, locator: dict | None = None) -> dict:
    refs = [r for r in rec.get("dossier_refs") or [] if _within(root, str(r).split("#")[0])]
    identity = {k: v for k, v in rec["identity"].items()
                if k in ("doi", "patent_publication", "patent_kind", "patent_family",
                         "aes_elibrary_id", "landing_url", "canonical_url", "secondary_url",
                         "full_text_url", "standard_designation", "arxiv", "pubmed_id")}
    entry = {"kind": "source", "id": rec["id"], "title": rec["title"], "type": rec["type"],
             "year": rec.get("year"), "access": rec["access_status"], "rights": rec["rights"],
             "identity": identity,
             "urls": sorted(str(v) for k, v in identity.items()
                            if isinstance(v, str) and v.lower().startswith("http")),
             "dossier_refs": refs, "corrections": rec.get("corrections") or [],
             "independence_group": rec.get("independence_group") or "",
             "scope_note": rec.get("what_it_does_not_establish"), "why": why}
    if locator:
        entry["path"] = locator.get("path")
        entry["line"] = locator.get("line")
    return entry


def _claim_entry(claim: dict, why: str, applicability: str | None = None,
                 applicability_reason: str | None = None) -> dict:
    entry = {"kind": "claim", "id": claim["id"], "path": claim["path"],
             "line": claim.get("line"), "status": claim["status"], "claim_kind": claim["kind"],
             "statement": claim.get("statement"), "why": why,
             "scope": claim.get("scope") or {},
             "review": claim.get("review") or {},
             "evidence": [{"relation": e["relation"], "ref": e["ref"],
                           "locator": e.get("locator", ""), "note": e.get("note", "")}
                          for e in claim.get("evidence") or []]}
    if applicability is not None:
        entry["applicability"] = applicability
        entry["applicability_reason"] = applicability_reason
    return entry


def _metric_entry(met: dict) -> dict:
    return {"symbol": met["symbol"], "label": met.get("label"), "role": met.get("role"),
            "objective_versions": met.get("objective_versions") or [],
            "inputs": list(met.get("inputs") or []),
            "code": dict(met.get("code") or {}),
            "claims": list(met.get("claims") or []),
            "source_ids": list(met.get("source_ids") or []),
            "concept": met.get("concept"),
            "units": met.get("units"),
            "registration_status": met.get("registration_status"),
            "doc_anchor": met.get("doc_anchor"),
            "failure_mode": met.get("failure_mode"),
            "forbidden_equivalences": met.get("forbidden_equivalences") or []}


def _excerpt(body: str, width: int = 240) -> str:
    flat = " ".join(str(body).split())
    return flat[:width] + ("..." if len(flat) > width else "")


def _excerpt_around(body: str, terms: Iterable[str], width: int = 240) -> str:
    """The window of text around the FIRST matched term, not the first 240 characters."""
    flat = " ".join(str(body).split())
    low = flat.lower()
    positions = [low.find(str(t).lower()) for t in terms if len(str(t)) >= 2]
    positions = [p for p in positions if p >= 0]
    if not positions:
        return _excerpt(flat, width)
    start = max(0, min(positions) - (width // 3))
    end = start + width
    window = flat[start:end]
    return ("..." if start > 0 else "") + window + ("..." if end < len(flat) else "")


def _diversify_passages(items: list[dict],
                        per_doc: int = PASSAGES_PER_DOCUMENT) -> tuple[list[dict], list[dict]]:
    """Keep at most ``per_doc`` passages per document; return ``(kept, trimmed)``."""
    counts: dict[str, int] = {}
    kept: list[dict] = []
    trimmed: list[dict] = []
    for item in items:
        path = str(item.get("path") or "")
        used = counts.get(path, 0)
        if used >= per_doc:
            trimmed.append(item)
            continue
        counts[path] = used + 1
        kept.append(item)
    return kept, trimmed


def _fallback_passages(conn, terms: Iterable[str], scan_limit: int = 4000) -> list[dict]:
    """Tokenised ranking for a schema/index without FTS: term coverage, then occurrences.

    Whole-phrase ``LIKE '%query%'`` is what this replaces: it missed every reordered or partial
    request and returned rows in document order rather than by relevance.
    """
    low_terms = [str(t).lower() for t in terms if len(str(t)) >= 3]
    if not low_terms:
        return []
    rows = conn.execute(
        "select d.path as path, p.line as line, p.section as section, p.body as body "
        "from passages p join docs d on d.doc_id = p.doc_id "
        "order by p.doc_id, p.line limit ?", (scan_limit,)).fetchall()
    scored: list[tuple] = []
    for row in rows:
        blob = (str(row["body"]) + " " + str(row["section"])).lower()
        present = [t for t in low_terms if t in blob]
        if not present:
            continue
        occurrences = sum(blob.count(t) for t in present)
        scored.append((-len(present), -occurrences, str(row["path"]), int(row["line"]),
                       present, row))
    scored.sort(key=lambda s: s[:4])
    out: list[dict] = []
    for neg_terms, neg_occ, path, line, present, row in scored:
        window = _excerpt_around(row["body"], present)
        out.append({"kind": "passage", "path": path, "line": line, "section": row["section"],
                    "excerpt": window, "matched_excerpt": window,
                    "matched_terms": list(present),
                    "why": f"token fallback ({len(present)}/{len(low_terms)} terms)",
                    "score": round(-float(neg_terms) + min(-float(neg_occ), 999.0) / 1000.0, 6)})
    return out


def _corpus_paths(root: Path) -> list[str]:
    """Every corpus document path under ``CORPUS_ROOTS`` (paths only; no bytes read)."""
    out: list[str] = []
    for base in CORPUS_ROOTS:
        bdir = Path(root) / base
        if not bdir.is_dir():
            continue
        for path in sorted(bdir.rglob("*")):
            if path.is_file() and path.suffix.lower() in CORPUS_SUFFIXES:
                out.append(_posix(path.relative_to(root)))
    return out


def _expansion_paths(root: Path, connection: sqlite3.Connection | None) -> list[str]:
    """Enumerate paths once for queries on the same pinned request connection."""
    batch = _QUERY_BATCH.get()
    if connection is None or batch is None or batch["connection"] is not connection:
        return _corpus_paths(root)
    if "expansion_paths" not in batch:
        batch["expansion_paths"] = _corpus_paths(root)
    return batch["expansion_paths"]


def _evidence_documents(claim: dict, root: Path, limit: int = 4) -> list[dict]:
    """The local documents that decide a claim's scope, taken from its own evidence edges."""
    out: list[dict] = []
    for edge in claim.get("evidence") or []:
        ref = str(edge.get("ref") or "")
        if not (ref.startswith("docs/") or ref.endswith((".md", ".yaml", ".yml"))):
            continue
        if not _within(root, ref) or not (Path(root) / ref).is_file():
            continue
        out.append({"kind": "doc", "path": ref, "line": None, "ref": ref,
                    "relation": edge.get("relation"),
                    "locator": edge.get("locator") or "",
                    "why": f"claim {claim['id']} evidence ({edge.get('relation')}): the document "
                           "that decides its scope"})
        if len(out) >= limit:
            break
    return out


def _expansion_items(root: Path, items: list[dict], terms: Iterable[str],
                     corpus: Iterable[str]) -> tuple[list[dict], dict]:
    """ONE hop: corpus documents the retrieved documents point at, ranked by term relevance.

    This is not a second retriever. It answers exactly one question a packet reader has to ask
    anyway — "the document I was given cites which local document for this?" — and it is bounded,
    deterministic and disclosed. Refs are read from the documents already in the packet, in order
    of appearance, so a document that a retrieved doc points at early wins over a footnote.
    """
    terms = [str(t) for t in terms if len(str(t)) >= 4]
    present = {str(i.get("path")) for i in items if i.get("path")}
    # A registry YAML is already represented in the packet by its records; the documents worth a
    # hop are the Markdown dossiers it points at. The YAML is still READ (its dossier_refs are the
    # citations), it is just never itself added as a hop target.
    docs = [str(i["path"]) for i in items
            if i.get("path") and str(i["path"]).endswith((".md", ".yaml", ".yml"))]
    candidates: list[str] = []
    for rel in dict.fromkeys(docs):
        for ref in _corpus_refs(root, rel, corpus):
            if ref in present or ref in candidates or not ref.endswith(".md"):
                continue
            candidates.append(ref)
            if len(candidates) >= EXPANSION_SCAN:
                break
        if len(candidates) >= EXPANSION_SCAN:
            break
    scored: list[tuple] = []
    for rel in candidates[:EXPANSION_SCAN]:
        text = _read_text(Path(root) / rel) or ""
        lines = text.splitlines()
        title = ""
        for line in lines[:40]:
            m = TITLE_RE.match(line)
            if m:
                title = m.group(1).lower()
                break
        heads = " ".join(line.lower() for line in lines if TITLE_RE.match(line))
        body = text.lower()
        head_hits = sum(1 for t in terms if t in heads)
        title_hits = sum(1 for t in terms if t in title)
        body_hits = sum(1 for t in terms if t in body)
        if not head_hits and body_hits < 2:
            continue
        scored.append((-head_hits, -title_hits, -body_hits, rel))
    scored.sort(key=lambda s: s[:4])
    out: list[dict] = []
    for neg_head, neg_title, neg_body, rel in scored[:EXPANSION_MAX]:
        out.append({"kind": "doc", "path": rel, "line": None, "ref": rel,
                    "relation": "references",
                    "why": f"referenced by a retrieved document "
                           f"({-neg_head} heading / {-neg_body} body term match)"})
    return out, {"scanned": len(candidates[:EXPANSION_SCAN]), "kept": len(out),
                 "per_query": EXPANSION_MAX,
                 "note": "one-hop reference expansion over corpus documents (worktree text)"}


def _independence_report(result: dict) -> list[str]:
    """Demote a second member of one ``independence_group`` out of ``required`` and disclose it.

    Two records in one group are ONE line of work. Counting both as required grounding is the
    error; deleting the second would hide it, so it moves to ``recommended`` naming the group.
    """
    groups: dict[str, list[dict]] = {}
    kept: list[dict] = []
    demoted: list[dict] = []
    for item in result["required"]:
        group = str(item.get("independence_group") or "")
        if item.get("kind") == "source" and group:
            if group in groups:
                first = groups[group][0].get("id")
                item["why"] = (f"same independence_group '{group}' as {first}: disclosed, NOT "
                               "independent corroboration")
                demoted.append(item)
                groups[group].append(item)
                continue
            groups[group] = [item]
        kept.append(item)
    result["required"] = kept
    if demoted:
        result["recommended"] = list(demoted) + list(result["recommended"])
    notes: list[str] = []
    for group, members in sorted(groups.items()):
        if len(members) < 2:
            continue
        ids = [str(m.get("id")) for m in members]
        notes.append(f"{', '.join(ids)} share independence_group '{group}': one line of work, "
                     "not independent corroboration")
    return notes


#: Explicit hit rank: exact identifier resolution outranks a route anchor, which outranks a source
#: record, a claim and finally a prose passage. Access level is deliberately NOT a rank input.
_HIT_RANK = {
    "scope_decision": 0, "exact_identifier": 0, "code": 1, "contract": 2, "doc": 2, "source": 3,
    "claim": 4, "claim_edge": 5, "passage": 6, "missing": 7,
}


def _hit_sort_key(item: dict) -> tuple:
    kind = str(item.get("kind"))
    if kind == "passage":
        return (_HIT_RANK.get(kind, 9), -float(item.get("score") or 0.0),
                str(item.get("path") or ""), int(item.get("line") or 0), "")
    return (_HIT_RANK.get(kind, 9), 0.0, str(item.get("path") or item.get("ref") or ""),
            int(item.get("line") or 0), str(item.get("id") or item.get("symbol") or ""))


def _dedupe(items: list[dict], limit: int) -> list[dict]:
    """Identity dedupe + deterministic order. The key carries the EDGE identity, not the file:
    two distinct evidence edges on one source (different relation, locator or ref) both survive.
    """
    seen: set[tuple] = set()
    out: list[dict] = []
    for item in items:
        key = (item.get("kind"), item.get("id") or item.get("path"), item.get("line"),
               item.get("ref"), item.get("relation"), item.get("locator"),
               item.get("symbol"))
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    out.sort(key=_hit_sort_key)
    return out[:limit]

# --------------------------------------------------------------------------- evidence bridge

#: Sentinel for "the locator did not resolve", so a failed locator is one error and not two.
_MISSING = object()

#: A number as a ``holds`` sentence quotes it, and as a JSON artifact stores it. Identifier-safe on
#: purpose: ``rolled_bb_h065_th025`` and ``30e9fc43aa80`` are NOT numbers, and a hyphenated range
#: ``21.7-22.1`` is two positive numbers rather than one negative one (the sign is only read where
#: the previous character is not part of a token).
_BRIDGE_NUMBER_RE = re.compile(
    r"(?<![A-Za-z0-9_])(-?)(\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)(?![A-Za-z0-9_])")


def _bridge_numbers(text: str) -> list[str]:
    """The numbers a ``holds`` / artifact string quotes, in order, identifier-safe."""
    return [m.group(1) + m.group(2) for m in _BRIDGE_NUMBER_RE.finditer(str(text or ""))]


def _bridge_tolerance(token: str) -> float:
    """Half of the last digit the quoted number actually printed.

    A quote is a claim at its own precision: ``54.8392`` is ±0.00005, ``2.71e-06`` is ±5e-09 and a
    bare integer such as ``8000`` is ±0.5. Nothing here widens a tolerance to make a run pass; the
    rule is fixed by the number of digits in the sentence being checked.
    """
    m = re.fullmatch(r"(-?)(\d+)(?:\.(\d+))?(?:[eE]([-+]?\d+))?", str(token))
    if not m:
        return 0.0
    return 0.5 * 10.0 ** (int(m.group(4) or 0) - len(m.group(3) or ""))


def _bridge_haystack(value: Any) -> list[float]:
    """Every number inside a JSON value, including numbers embedded in its strings and keys.

    A pointer may resolve to a list or a dict (``H`` is a 29-point array, ``min_re_z_from_900`` is a
    scalar), so the comparison is against the STRUCTURE the pointer selected, never against a single
    scalar guess.
    """
    out: list[float] = []
    stack = [value]
    while stack:
        cur = stack.pop()
        if isinstance(cur, bool) or cur is None:
            continue
        if isinstance(cur, (int, float)):
            out.append(float(cur))
        elif isinstance(cur, str):
            for token in _bridge_numbers(cur):
                try:
                    out.append(float(token))
                except ValueError:  # pragma: no cover - the regex only emits numeric tokens
                    pass
        elif isinstance(cur, dict):
            stack.extend(cur.keys())
            stack.extend(cur.values())
        elif isinstance(cur, (list, tuple)):
            stack.extend(cur)
    return out


def _bridge_matches(token: str, haystack: list[float]) -> bool:
    try:
        value = float(token)
    except ValueError:  # pragma: no cover - defensive
        return False
    tol = _bridge_tolerance(token)
    return any(abs(value - x) <= tol for x in haystack)


def _bridge_pointer(document: Any, pointer: str) -> Any:
    """RFC 6901 lookup. Raises ``KeyError`` / ``IndexError`` / ``ValueError`` when unresolvable."""
    if pointer == "":
        return document
    if not pointer.startswith("/"):
        raise ValueError(f"a JSON pointer starts with '/': {pointer!r}")
    cur = document
    for raw in pointer.split("/")[1:]:
        token = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(cur, list):
            if not token.isdigit() or (len(token) > 1 and token.startswith("0")):
                raise ValueError(f"bad array index {token!r}")
            cur = cur[int(token)]
        elif isinstance(cur, dict):
            if token not in cur:
                raise KeyError(token)
            cur = cur[token]
        else:
            raise KeyError(token)
    return cur


#: Bridge schemas this module validates. v2 adds a TYPED assertion per edge: an exact locator, a
#: named measure with unit/precision/frequency index, a declared identity and an artifact hash. v1
#: (``holds`` plus a string locator) stays accepted, and its edges are never silently reclassified:
#: they keep being re-checked by the textual checker at TEXTUAL strength.
BRIDGE_SCHEMAS = ("hornfab-evidence-bridge-v1", "hornfab-evidence-bridge-v2")
BRIDGE_RELATIONS = ("supports", "contradicts", "qualifies")
BRIDGE_EVIDENCE_CLASSES = ("simulation", "physical_measurement", "derived_finding",
                           "geometry_check", "theory")
BRIDGE_STATUSES = ("resolved", "unavailable", "stale")
BRIDGE_LOCATOR_KINDS = ("json_pointer", "m1_finding", "m1_cell")
BRIDGE_SHA_BASIS = ("raw", "lf_normalized")
#: A DERIVED correction records a value the knowledge layer derived from an artifact whose LABEL does
#: not match its computation. It is bridge-adjacent (same reader, same doctor), not a claim.
DERIVED_CORRECTIONS_REL = "docs/knowledge/derived/DERIVED_CORRECTIONS.yaml"
DERIVED_SCHEMA = "hornfab-derived-corrections-v1"


def _bridge_sha256(path: Path, basis: str = "lf_normalized") -> str:
    """sha256 of an artifact on the declared byte basis.

    ``lf_normalized`` is the basis the M1 research view records (CRLF -> LF before hashing), so a
    checkout whose line endings differ is not a false mismatch; ``raw`` hashes the bytes untouched.
    """
    raw = path.read_bytes()
    if basis == "raw":
        return hashlib.sha256(raw).hexdigest()
    text = raw.decode("utf-8", errors="replace")
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def _bridge_precision_tolerance(precision: int) -> float:
    """Half of the last digit a declared precision prints: ``precision=4`` -> 0.00005."""
    return 0.5 * 10.0 ** (-int(precision))


def _bridge_cell_value(cell: Any) -> Any:
    """An M1 finding cell stores its value under ``v``; a bare value is accepted as itself."""
    if isinstance(cell, dict) and "v" in cell:
        return cell["v"]
    return cell


def _bridge_as_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _packet_jsonable(value: Any) -> Any:
    """Make a whole query packet JSON-serialisable with ``sort_keys=True``.

    YAML 1.1 parses a bare ``on:`` key in a claim's ``review:`` mapping as boolean ``True``. The
    packet is allowed to carry that field for the reader, but mixed bool/str keys make
    ``json.dumps(sort_keys=True)`` raise ``TypeError``. Coerce every non-string key to text at the
    rendering boundary only: the corpus, the index and the stored claim records are untouched.
    """
    if isinstance(value, dict):
        return {(k if isinstance(k, str) else str(k)): _packet_jsonable(v)
                for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_packet_jsonable(v) for v in value]
    return value


def _bridge_jsonable(value: Any) -> Any:
    """Round-trip a record through JSON so a YAML date or tuple can never break ``--json``."""
    try:
        return json.loads(json.dumps(value, default=str, sort_keys=True))
    except (TypeError, ValueError):  # pragma: no cover - defensive
        return str(value)


def _bridge_edge_id(index: int, edge: dict) -> str:
    """Stable edge id: an explicit ``id`` wins, else ``<index>-<target kind>-<target>-<relation>``."""
    explicit = str(edge.get("id") or "").strip()
    if explicit:
        return explicit
    target = edge.get("target") if isinstance(edge.get("target"), dict) else {}
    return (f"{index:02d}-{str(target.get('kind') or '?')}-"
            f"{str(target.get('id') or '?')}-{str(edge.get('relation') or '?')}")


def _bridge_is_v2(edge: dict) -> bool:
    """An edge is v2 when it carries a typed locator/measure/legacy block; otherwise it is v1."""
    return (isinstance(edge.get("locator"), dict) or isinstance(edge.get("measure"), dict)
            or isinstance(edge.get("legacy"), dict) or "evidence_class" in edge)


def _bridge_target(edge: dict) -> dict:
    target = edge.get("target") if isinstance(edge.get("target"), dict) else {}
    return {"kind": target.get("kind"), "id": target.get("id")}


def _bridge_target_problem(target: dict, claim_ids: set[str], route_ids: set[str]) -> str:
    """``""`` when the target names a real claim/route, else the reason it does not."""
    target_kind = str(target.get("kind") or "")
    target_id = str(target.get("id") or "")
    if not target_id or target_kind not in ("claim", "route"):
        return "a target must be {kind: claim|route, id: <id>}"
    if target_kind == "claim" and target_id not in claim_ids:
        return f"no note under {CLAIMS_DIR} declares id {target_id}"
    if target_kind == "route" and target_id not in route_ids:
        return f"{ROUTES_REL} declares no route {target_id}"
    return ""


def _bridge_identity_pairs(block: Any) -> dict[str, Any]:
    """Flat identity fields, so a declared identity and an artifact compare key by key."""
    out: dict[str, Any] = {}
    if not isinstance(block, dict):
        return out
    for key in ("run_id", "design_id", "snapshot_id"):
        if block.get(key) not in (None, ""):
            out[key] = block[key]
    mesh = block.get("mesh") if isinstance(block.get("mesh"), dict) else {}
    for key in ("epw", "backend", "dof_range"):
        if mesh.get(key) not in (None, ""):
            out[f"mesh.{key}"] = mesh[key]
    solve = block.get("solve") if isinstance(block.get("solve"), dict) else {}
    for key in ("frequency_grid", "di_source", "interpolation"):
        if solve.get(key) not in (None, ""):
            out[f"solve.{key}"] = solve[key]
    score = block.get("score") if isinstance(block.get("score"), dict) else {}
    for key in ("objective_version", "frozen", "brief", "brief_hash"):
        if score.get(key) not in (None, ""):
            out[f"score.{key}"] = score[key]
    return out


def _bridge_identity_equal(declared: Any, observed: Any) -> bool:
    """Same value, with numbers compared numerically (6 == 6.0) and lists element-wise."""
    if isinstance(declared, (list, tuple)) or isinstance(observed, (list, tuple)):
        left = list(declared) if isinstance(declared, (list, tuple)) else [declared]
        right = list(observed) if isinstance(observed, (list, tuple)) else [observed]
        return len(left) == len(right) and all(
            _bridge_identity_equal(a, b) for a, b in zip(left, right))
    left_num, right_num = _bridge_as_float(declared), _bridge_as_float(observed)
    if left_num is not None and right_num is not None:
        return abs(left_num - right_num) <= 1e-12
    return str(declared) == str(observed)


def _bridge_artifact_identity(document: Any, pointer: str = "",
                              finding: Any = None) -> dict[str, Any]:
    """Identity fields the ARTIFACT itself exposes at the locator's scope.

    Only fields the artifact actually carries are returned. A declared identity field the artifact
    does not expose is reported as unverifiable rather than silently accepted, so an identity is
    never assumed just because the edge asserts it.
    """
    candidates: list[dict] = []
    if isinstance(finding, dict):
        candidates.append(finding)
    if isinstance(document, dict):
        candidates.append(document)
        if pointer.startswith("/"):
            cur: Any = document
            for raw in pointer.split("/")[1:]:
                token = raw.replace("~1", "/").replace("~0", "~")
                try:
                    if isinstance(cur, list):
                        cur = cur[int(token)]
                    elif isinstance(cur, dict):
                        cur = cur[token]
                    else:
                        break
                except (KeyError, IndexError, ValueError):
                    break
                if isinstance(cur, dict):
                    candidates.append(cur)
    flat: dict[str, Any] = {}
    for cand in candidates:
        for key in ("epw", "backend", "n_dof", "dof_range", "objective_version", "frozen",
                    "brief", "brief_hash", "run_id", "design_id", "snapshot_id",
                    "frequency_grid"):
            if key in cand and key not in flat:
                flat[key] = cand[key]
    out: dict[str, Any] = {}
    for key in ("run_id", "design_id", "snapshot_id"):
        if key in flat:
            out[key] = flat[key]
    if "epw" in flat:
        out["mesh.epw"] = flat["epw"]
    if "backend" in flat:
        out["mesh.backend"] = flat["backend"]
    if "dof_range" in flat:
        out["mesh.dof_range"] = flat["dof_range"]
    if "n_dof" in flat:
        out["mesh.n_dof"] = flat["n_dof"]
    if "frequency_grid" in flat:
        out["solve.frequency_grid"] = flat["frequency_grid"]
    for key in ("objective_version", "frozen", "brief", "brief_hash"):
        if key in flat:
            out[f"score.{key}"] = flat[key]
    return out


def _bridge_frequency_grid(document: Any, pointer: str = "",
                           finding: Any = None) -> list | None:
    """The ``freqs`` grid an array index is an index INTO, or ``None`` when the artifact has none."""
    def as_grid(value: Any) -> list | None:
        if isinstance(value, (list, tuple)) and value:
            return list(value)
        return None

    if isinstance(finding, dict):
        grid = as_grid(finding.get("freqs"))
        if grid is not None:
            return grid
    if not isinstance(document, dict):
        return None
    segments = [s for s in pointer.split("/")[1:] if s] if pointer.startswith("/") else []
    for cut in range(len(segments), -1, -1):
        base = "/" + "/".join(segments[:cut]) if cut else ""
        candidate = (base + "/freqs") if base else "/freqs"
        try:
            grid = as_grid(_bridge_pointer(document, candidate))
        except (KeyError, IndexError, ValueError):
            continue
        if grid is not None:
            return grid
    return None


def _bridge_load(root: Path) -> dict:
    """Read the bridge once and hold every referent an edge resolves against.

    Loader-level failures are reported ONCE here (``bridge_missing`` / ``bridge_unparseable`` /
    ``bridge_schema_mismatch``); the per-edge checkers then work from the returned context. A
    checkout with no bridge file has no bridge layer at all, so that is a warning only where the M1
    findings file the layer would join actually exists.

    The M1 side is a reverse join only: this loader reads ``findings.ndjson`` and the sibling
    ``manifest.json`` and never writes to the snapshot.
    """
    root = Path(root).resolve()
    ctx: dict[str, Any] = {
        "root": root, "present": False, "data": None, "schema": None, "edges": [],
        "findings": {}, "findings_rel": M1_FINDINGS_REL, "findings_reason": "",
        "snapshot_id": None, "identities": {}, "measures": {}, "document_cache": {},
        "errors": [], "warnings": [],
        "summary": {"path": BRIDGE_REL, "present": False, "schema": None, "edges": 0,
                    "checked": 0, "unavailable": 0, "numeric_checked": 0,
                    "numeric_unchecked": 0, "mismatches": 0, "typed_edges": 0,
                    "legacy_edges": 0, "typed_checked": 0, "legacy_checked": 0,
                    "typed_ok": 0, "legacy_ok": 0, "stale_edges": 0,
                    "contradicted_edges": 0, "derived_corrections": 0},
    }
    bridge_path = root / BRIDGE_REL
    if not bridge_path.is_file():
        if (root / M1_FINDINGS_REL).is_file():
            ctx["warnings"].append({
                "layer": "bridge", "kind": "bridge_missing", "path": BRIDGE_REL,
                "note": "the M1 snapshot this checkout carries has no evidence bridge: claims/routes "
                        "are joined to nothing machine-checked"})
        return ctx
    ctx["present"] = True
    ctx["summary"]["present"] = True

    try:
        data = _load_yaml_text(bridge_path.read_text(encoding="utf-8"))
    except Exception as exc:  # unparseable is a broken file, not an absent one
        ctx["errors"].append({"layer": "bridge", "kind": "bridge_unparseable", "path": BRIDGE_REL,
                              "detail": str(exc)})
        return ctx
    if not isinstance(data, dict):
        ctx["errors"].append({"layer": "bridge", "kind": "bridge_unparseable", "path": BRIDGE_REL,
                              "detail": "expected a mapping with `edges` and `unavailable`"})
        return ctx
    ctx["data"] = data
    ctx["schema"] = data.get("schema")
    ctx["summary"]["schema"] = ctx["schema"]
    if ctx["schema"] not in (None, *BRIDGE_SCHEMAS):
        ctx["warnings"].append({"layer": "bridge", "kind": "bridge_schema_mismatch",
                                "path": BRIDGE_REL, "value": ctx["schema"],
                                "expected": " | ".join(BRIDGE_SCHEMAS)})

    for row in data.get("identities") or []:
        if isinstance(row, dict) and row.get("id"):
            ctx["identities"][str(row["id"])] = row
    for row in data.get("measures") or []:
        if isinstance(row, dict) and row.get("name"):
            ctx["measures"][str(row["name"])] = row

    findings_rel = _posix(str(data.get("m1_findings") or M1_FINDINGS_REL)).strip()
    ctx["findings_rel"] = findings_rel
    if not _within(root, findings_rel) or not (root / findings_rel).is_file():
        ctx["findings"] = None
        ctx["findings_reason"] = f"unreadable or missing: {findings_rel}"
    else:
        try:
            loaded: dict[str, dict] = {}
            for line in (root / findings_rel).read_text(encoding="utf-8").splitlines():
                if line.strip():
                    obj = json.loads(line)
                    if isinstance(obj, dict) and obj.get("id"):
                        loaded[str(obj["id"])] = obj
            ctx["findings"] = loaded
        except Exception as exc:
            ctx["findings"] = None
            ctx["findings_reason"] = f"{findings_rel}: {exc}"
    manifest_rel = _posix(Path(findings_rel).parent / "manifest.json")
    if _within(root, manifest_rel) and (root / manifest_rel).is_file():
        try:
            manifest = json.loads((root / manifest_rel).read_text(encoding="utf-8"))
            if isinstance(manifest, dict):
                ctx["snapshot_id"] = manifest.get("snapshot_id")
        except Exception:  # pragma: no cover - a broken manifest is reported by the M1 layer
            pass

    raw_edges = data.get("edges")
    if raw_edges is not None and not isinstance(raw_edges, list):
        ctx["errors"].append({"layer": "bridge", "kind": "bridge_unparseable", "path": BRIDGE_REL,
                              "detail": "`edges` must be a list"})
        raw_edges = []
    for row in raw_edges or []:
        if isinstance(row, dict):
            ctx["edges"].append(row)
        else:
            # an edge that is not a mapping would otherwise vanish: `edges` is the whole point
            ctx["warnings"].append({"layer": "bridge", "kind": "bridge_malformed_edge",
                                    "path": BRIDGE_REL, "value": str(row)[:120],
                                    "note": "an entry under `edges` is not a mapping and was skipped"})
    ctx["summary"]["edges"] = len(ctx["edges"])

    def load_document(rel: str) -> tuple[Any, str | None]:
        cache = ctx["document_cache"]
        if rel in cache:
            return cache[rel], None
        try:
            text = (root / rel).read_text(encoding="utf-8")
            if Path(rel).suffix.lower() == ".ndjson":
                value = [json.loads(line) for line in text.splitlines() if line.strip()]
            else:
                value = json.loads(text)
        except Exception as exc:
            return None, str(exc)
        cache[rel] = value
        return value, None

    ctx["load_document"] = load_document
    return ctx


def _bridge_check_edge_legacy(ctx: dict, index: int, edge: dict,
                              target_why: str = "") -> tuple[dict, list[dict], list[dict]]:
    """Re-check ONE v1 edge exactly as before: the locator, then the numbers quoted by ``holds``.

    This is the TEXTUAL checker and its strength is recorded as ``textual``: it proves the sentence
    quotes numbers that exist in the artifact the locator selects, not that the attribution is right
    (a value belonging to another run in the same file still passes here). It is kept, not deleted,
    because the edges already on disk were written to this contract.
    """
    root = ctx["root"]
    summary = ctx["summary"]
    errors: list[dict] = []
    warnings: list[dict] = []
    record: dict[str, Any] = {
        "kind": "bridge_edge", "edge": index, "id": _bridge_edge_id(index, edge),
        "schema": "hornfab-evidence-bridge-v1", "target": _bridge_target(edge),
        "relation": edge.get("relation"),
        "locator": edge.get("locator") or edge.get("locator_m1_finding"),
        "identity": edge.get("identity"), "holds": str(edge.get("holds") or ""),
        "note": edge.get("note"), "evidence_class": None, "status": "resolved",
        "measure": None, "scope": edge.get("scope") or {}, "caveats": [],
        "reason": str(edge.get("note") or ""),
        "legacy": {"holds": str(edge.get("holds") or ""), "check_strength": "textual"},
        "check": {"strength": "textual", "resolved": False, "ok": None, "detail": ""},
    }
    summary["legacy_edges"] += 1
    if target_why:
        record["check"]["detail"] = target_why
        record["check"]["ok"] = False
        return _bridge_jsonable(record), errors, warnings

    locator = edge.get("locator")
    finding_id = edge.get("locator_m1_finding")
    value: Any = _MISSING
    document: Any = None
    json_target = False
    path_part = ""
    target_ref = str(locator or finding_id or "")
    if finding_id and not locator:
        target_ref = f"{ctx['findings_rel']}#{finding_id}"
        if ctx["findings"] is None:
            errors.append({"layer": "bridge", "kind": "bridge_missing_file", "edge": index,
                           "target": target_ref, "path": ctx["findings_rel"],
                           "detail": ctx["findings_reason"]})
        elif str(finding_id) not in ctx["findings"]:
            errors.append({"layer": "bridge", "kind": "bridge_unknown_finding", "edge": index,
                           "id": str(finding_id), "target": target_ref,
                           "path": ctx["findings_rel"]})
        else:
            value = document = ctx["findings"][str(finding_id)]
            summary["checked"] += 1
            json_target = True
    elif locator:
        raw = str(locator)
        path_part, _, pointer = raw.partition("#")
        path_part = _posix(path_part.strip())
        pointer = pointer.strip()
        target_ref = raw
        if not path_part.startswith("docs/") or not _within(root, path_part):
            errors.append({"layer": "bridge", "kind": "bridge_bad_locator", "edge": index,
                           "path": path_part, "target": target_ref,
                           "why": "a locator must be a repo-relative path under docs/"})
        elif not (root / path_part).is_file():
            errors.append({"layer": "bridge", "kind": "bridge_missing_file", "edge": index,
                           "path": path_part, "target": target_ref})
        elif Path(path_part).suffix.lower() in (".json", ".ndjson"):
            document, problem = ctx["load_document"](path_part)
            if problem is not None:
                errors.append({"layer": "bridge", "kind": "bridge_unparseable", "edge": index,
                               "path": path_part, "target": target_ref, "detail": problem})
            else:
                try:
                    value = (_bridge_pointer(document, pointer) if pointer else document)
                except (KeyError, IndexError, ValueError) as exc:
                    errors.append({"layer": "bridge", "kind": "bridge_bad_pointer", "edge": index,
                                   "path": path_part,
                                   "pointer": f"#{pointer}" if pointer else "",
                                   "target": target_ref, "detail": str(exc)})
                else:
                    summary["checked"] += 1
                    json_target = True
    else:
        errors.append({"layer": "bridge", "kind": "bridge_bad_locator", "edge": index,
                       "target": _bridge_target(edge),
                       "why": "an edge declares neither `locator` nor `locator_m1_finding`"})

    holds = str(edge.get("holds") or "")
    quoted = _bridge_numbers(holds)
    record["check"]["resolved"] = value is not _MISSING
    if not quoted or value is _MISSING:
        # nothing numeric asserted, or the locator already failed (one error, not two)
        record["check"]["ok"] = False if errors else None
        record["check"]["detail"] = ("no numeric assertion in `holds`" if not quoted
                                     else "locator did not resolve")
        return _bridge_jsonable(record), errors, warnings
    if not json_target:
        summary["numeric_unchecked"] += 1
        warnings.append({"layer": "bridge", "kind": "bridge_holds_unchecked", "edge": index,
                         "path": path_part, "numbers": quoted,
                         "note": "the locator points at a non-JSON artifact: the numbers quoted by "
                                 "`holds` are NOT re-checked"})
        record["check"]["detail"] = "non-JSON locator: numbers not re-checked"
        return _bridge_jsonable(record), errors, warnings

    hay_target = _bridge_haystack(value)
    hay_artifact = hay_target if document is value else _bridge_haystack(document)
    matched = [token for token in quoted if _bridge_matches(token, hay_target)]
    absent = [token for token in quoted if not _bridge_matches(token, hay_artifact)]
    summary["numeric_checked"] += 1
    summary["legacy_checked"] += 1
    if not matched:
        summary["mismatches"] += 1
        errors.append({"layer": "bridge", "kind": "bridge_holds_mismatch", "edge": index,
                       "target": target_ref, "number": (absent or quoted)[0], "numbers": quoted,
                       "why": "no number quoted by `holds` appears in the value the locator "
                              "selects: the sentence and the pointer disagree"})
        record["check"]["ok"] = False
        record["check"]["detail"] = "no quoted number matches the selected value"
    else:
        for token in absent:
            summary["mismatches"] += 1
            errors.append({"layer": "bridge", "kind": "bridge_holds_mismatch", "edge": index,
                           "target": target_ref, "number": token,
                           "why": "the number appears nowhere in the artifact the locator points at"})
        if errors:
            record["check"]["ok"] = False
        else:
            summary["legacy_ok"] += 1
            record["check"]["ok"] = True
            record["check"]["detail"] = "quoted numbers present (textual strength only)"
    return _bridge_jsonable(record), errors, warnings


def _bridge_check_edge_v2(ctx: dict, index: int, edge: dict,
                          target_why: str = "") -> tuple[dict, list[dict], list[dict]]:
    """Re-check ONE typed edge against the artifact and cell it names.

    In order: closed vocabularies; the locator resolves to the EXACT cell (never a haystack); the
    artifact hash on its declared byte basis; the measure's value, unit, precision and frequency
    index; then the declared identity against what the artifact itself exposes. A declared identity
    field the artifact does not carry is reported UNVERIFIABLE rather than accepted.
    """
    root = ctx["root"]
    summary = ctx["summary"]
    errors: list[dict] = []
    warnings: list[dict] = []
    record: dict[str, Any] = {
        "kind": "bridge_edge", "edge": index, "id": _bridge_edge_id(index, edge),
        "schema": "hornfab-evidence-bridge-v2", "target": _bridge_target(edge),
        "relation": str(edge.get("relation") or ""),
        "evidence_class": str(edge.get("evidence_class") or ""),
        "status": str(edge.get("status") or "resolved"),
        "locator": edge.get("locator"), "measure": edge.get("measure"),
        "scope": edge.get("scope") or {}, "caveats": list(edge.get("caveats") or []),
        "reason": str(edge.get("reason") or edge.get("note") or ""),
        "identity": edge.get("identity"), "artifact": edge.get("artifact") or {},
        "legacy": edge.get("legacy") or {},
        "check": {"strength": "typed", "resolved": False, "ok": None, "detail": ""},
    }
    summary["typed_edges"] += 1

    def fail(kind: str, **fields: Any) -> None:
        errors.append({"layer": "bridge", "kind": kind, "edge": index, "id": record["id"], **fields})

    relation = record["relation"]
    if relation not in BRIDGE_RELATIONS:
        fail("bridge_bad_relation", value=relation, allowed=list(BRIDGE_RELATIONS))
    if record["evidence_class"] not in BRIDGE_EVIDENCE_CLASSES:
        fail("bridge_bad_evidence_class", value=record["evidence_class"],
             allowed=list(BRIDGE_EVIDENCE_CLASSES))
    if record["status"] not in BRIDGE_STATUSES:
        fail("bridge_bad_status", value=record["status"], allowed=list(BRIDGE_STATUSES))
    if relation == "contradicts":
        summary["contradicted_edges"] += 1
    if record["status"] == "stale":
        summary["stale_edges"] += 1
        warnings.append({"layer": "bridge", "kind": "bridge_edge_stale", "edge": index,
                         "id": record["id"],
                         "why": "the edge records that its own evidence is stale: it may be read "
                                "advisiely but it cannot certify a packet"})
    if record["caveats"] and not all(isinstance(c, str) for c in record["caveats"]):
        warnings.append({"layer": "bridge", "kind": "bridge_bad_caveats", "edge": index,
                         "id": record["id"], "note": "`caveats` must be a list of strings"})
    if not record["reason"].strip():
        warnings.append({"layer": "bridge", "kind": "bridge_edge_without_reason", "edge": index,
                         "id": record["id"],
                         "note": "a typed edge states WHY it exists: without a reason the edge is "
                                 "an assertion without an argument"})
    if target_why:
        record["check"]["detail"] = target_why
        record["check"]["ok"] = False
        return _bridge_jsonable(record), errors, warnings

    # --- artifact hash, on the declared byte basis. A missing artifact is an ERROR.
    artifact = edge.get("artifact")
    art_path = ""
    if artifact:
        if not isinstance(artifact, dict):
            fail("bridge_bad_artifact", why="`artifact` must be a mapping {path, sha256, sha256_basis}")
        else:
            art_path = _posix(str(artifact.get("path") or "").strip())
            basis = str(artifact.get("sha256_basis") or "lf_normalized").strip()
            declared_sha = str(artifact.get("sha256") or "").strip()
            if basis not in BRIDGE_SHA_BASIS:
                fail("bridge_bad_artifact", path=art_path, value=basis,
                     why="sha256_basis must be raw or lf_normalized")
            elif not art_path.startswith("docs/") or not _within(root, art_path):
                fail("bridge_bad_locator", path=art_path,
                     why="an artifact path must be a repo-relative path under docs/")
            elif not (root / art_path).is_file():
                fail("bridge_missing_artifact", path=art_path,
                     why="a declared artifact must exist: a missing artifact is an error, not a "
                         "warning")
            elif declared_sha:
                try:
                    digest = _bridge_sha256(root / art_path, basis)
                except OSError as exc:
                    fail("bridge_missing_artifact", path=art_path, detail=str(exc))
                else:
                    record["check"]["artifact_sha256"] = digest
                    record["check"]["artifact_sha256_basis"] = basis
                    if digest.lower() != declared_sha.lower():
                        fail("bridge_artifact_hash_mismatch", path=art_path, basis=basis,
                             declared=declared_sha, computed=digest,
                             why="the declared bytes and the file on disk disagree; a value read "
                                 "from different bytes is not the same evidence")

    # --- status unavailable: the boundary is the assertion, so the reason is what is checked.
    if record["status"] == "unavailable":
        record["check"]["detail"] = "status=unavailable: no locator/measure is asserted"
        return _bridge_jsonable(record), errors, warnings

    # --- locator: the EXACT cell, never a haystack.
    locator = edge.get("locator")
    value: Any = _MISSING
    document: Any = None
    finding: Any = None
    pointer = ""
    if not isinstance(locator, dict):
        fail("bridge_bad_locator", value=locator,
             why="a v2 locator is a mapping: {kind: json_pointer|m1_finding|m1_cell, ...}")
    else:
        kind = str(locator.get("kind") or "")
        if kind not in BRIDGE_LOCATOR_KINDS:
            fail("bridge_bad_locator", value=kind, allowed=list(BRIDGE_LOCATOR_KINDS))
        elif kind == "json_pointer":
            path_part = _posix(str(locator.get("path") or "").strip())
            pointer = str(locator.get("pointer") or "").strip()
            if not path_part.startswith("docs/") or not _within(root, path_part):
                fail("bridge_bad_locator", path=path_part,
                     why="a locator must be a repo-relative path under docs/")
            elif not (root / path_part).is_file():
                errors.append({"layer": "bridge", "kind": "bridge_missing_file", "edge": index,
                               "id": record["id"], "path": path_part})
            else:
                document, problem = ctx["load_document"](path_part)
                if problem is not None:
                    fail("bridge_unparseable", path=path_part, detail=problem)
                else:
                    try:
                        value = (_bridge_pointer(document, pointer) if pointer else document)
                    except (KeyError, IndexError, ValueError) as exc:
                        fail("bridge_bad_pointer", path=path_part,
                             pointer=f"#{pointer}" if pointer else "", detail=str(exc))
                    else:
                        summary["checked"] += 1
        else:
            fid = str(locator.get("finding_id") or "").strip()
            cell = str(locator.get("cell") or "").strip()
            declared_snapshot = str(locator.get("snapshot_id") or "").strip()
            if declared_snapshot and ctx["snapshot_id"] and declared_snapshot != ctx["snapshot_id"]:
                fail("bridge_snapshot_mismatch", declared=declared_snapshot,
                     actual=ctx["snapshot_id"],
                     why="the edge names a snapshot, but the findings file belongs to another one")
            if ctx["findings"] is None:
                errors.append({"layer": "bridge", "kind": "bridge_missing_file", "edge": index,
                               "id": record["id"], "path": ctx["findings_rel"],
                               "detail": ctx["findings_reason"]})
            elif fid not in ctx["findings"]:
                errors.append({"layer": "bridge", "kind": "bridge_unknown_finding", "edge": index,
                               "id": record["id"], "finding_id": fid,
                               "path": ctx["findings_rel"]})
            else:
                finding = ctx["findings"][fid]
                cells = finding.get("cells") if isinstance(finding.get("cells"), dict) else {}
                if kind == "m1_cell":
                    if not cell:
                        fail("bridge_bad_locator", finding_id=fid,
                             why="an m1_cell locator must name `cell`")
                    elif cell not in cells:
                        errors.append({"layer": "bridge", "kind": "bridge_unknown_cell",
                                       "edge": index, "id": record["id"], "finding_id": fid,
                                       "cell": cell, "path": ctx["findings_rel"]})
                    else:
                        value = _bridge_cell_value(cells[cell])
                        document = finding
                        summary["checked"] += 1
                else:
                    value = finding
                    document = finding
                    summary["checked"] += 1

    # --- measure: the exact value, at its own precision, with its unit and frequency index.
    measure = edge.get("measure")
    resolved: Any = _MISSING
    if not isinstance(measure, dict):
        fail("bridge_bad_measure", why="a v2 edge declares `measure` {name, value, unit, precision}")
    else:
        name = str(measure.get("name") or "").strip()
        declared_value = _bridge_as_float(measure.get("value"))
        unit = str(measure.get("unit") or "").strip()
        try:
            precision = int(measure.get("precision"))
        except (TypeError, ValueError):
            precision = None
        if not name or declared_value is None or not unit or precision is None or precision < 0:
            fail("bridge_bad_measure", name=name, value=measure.get("value"), unit=unit,
                 precision=measure.get("precision"),
                 why="a measure needs a name, a numeric value, a unit and an integer precision")
        elif value is _MISSING:
            pass  # the locator already failed: one error, not two
        else:
            cell_value = value
            if isinstance(value, dict) and name in (value.get("cells") or {}):
                cell_value = _bridge_cell_value(value["cells"][name])
            elif isinstance(value, dict) and record["status"] == "resolved" and finding is None:
                # a pointer that selected a whole run: name the FIELD it must hit
                if name in value:
                    cell_value = value[name]
                else:
                    fail("bridge_unknown_cell", name=name,
                         why="the locator selects a mapping that has no field of this name")
                    cell_value = _MISSING
            if cell_value is not _MISSING:
                index_value = measure.get("frequency_index")
                declared_hz = _bridge_as_float(measure.get("frequency_hz"))
                if declared_hz is not None and index_value is None:
                    fail("bridge_bad_measure", name=name,
                         why="frequency_hz needs frequency_index: a frequency without an index "
                             "does not say which grid cell is asserted")
                idx: int | None = None
                if index_value is not None:
                    try:
                        idx = int(index_value)
                    except (TypeError, ValueError):
                        idx = None
                if isinstance(cell_value, (list, tuple)):
                    if idx is None:
                        fail("bridge_bad_measure", name=name,
                             why="the locator selects an array: name the frequency_index asserted")
                    elif idx < 0 or idx >= len(cell_value):
                        fail("bridge_bad_measure", name=name, frequency_index=index_value,
                             length=len(cell_value),
                             why="the frequency index is outside the selected array")
                    else:
                        resolved = cell_value[idx]
                else:
                    resolved = cell_value
                if idx is not None and pointer.startswith("/"):
                    # A pointer that ends in an array index already SELECTS a grid cell. If the
                    # measure names a different frequency_index, the two assertions disagree: the
                    # value would be read from one cell and reported as another cell's frequency.
                    tail = [s for s in pointer.split("/")[1:] if s]
                    last = tail[-1].replace("~1", "/").replace("~0", "~") if tail else ""
                    if last.isdigit() and int(last) != idx:
                        fail("bridge_frequency_index_mismatch", name=name, pointer=pointer,
                             pointer_index=int(last), frequency_index=idx,
                             why="the pointer selects a different grid cell than the measure's "
                                 "frequency_index; the asserted Hz belongs to another index")
                        resolved = _MISSING
                if idx is not None and resolved is not _MISSING:
                    # The index is anchored to the artifact's OWN grid whether the pointer selected
                    # the array or one element of it: a swapped index is a different frequency.
                    grid = _bridge_frequency_grid(document, pointer, finding)
                    if grid is None:
                        fail("bridge_frequency_unavailable", name=name,
                             why="the artifact exposes no `freqs` grid at this scope, so the index "
                                 "cannot be anchored to a frequency")
                    elif idx < 0 or idx >= len(grid):
                        fail("bridge_frequency_unavailable", name=name,
                             frequency_index=idx, grid_length=len(grid))
                    elif declared_hz is not None:
                        grid_hz = _bridge_as_float(grid[idx])
                        tol_hz = max(0.5 * 10.0 ** (-min(precision, 2)), 1e-9)
                        if grid_hz is not None and abs(grid_hz - declared_hz) > tol_hz:
                            fail("bridge_frequency_mismatch", name=name,
                                 frequency_index=idx, declared_hz=declared_hz, grid_hz=grid_hz,
                                 why="the asserted frequency is not the frequency at that index "
                                     "of this artifact's own grid")
                if resolved is not _MISSING:
                    resolved_num = _bridge_as_float(resolved)
                    if resolved_num is None:
                        fail("bridge_measure_mismatch", name=name, declared=declared_value,
                             resolved=resolved,
                             why="the locator resolves to a non-numeric value")
                    else:
                        declared_tol = _bridge_as_float(measure.get("tolerance"))
                        precision_tol = _bridge_precision_tolerance(precision)
                        if declared_tol is not None and declared_tol < 0:
                            fail("bridge_bad_measure", name=name, tolerance=declared_tol,
                                 why="a tolerance cannot be negative")
                        elif declared_tol is not None and declared_tol > precision_tol:
                            fail("bridge_bad_measure", name=name, tolerance=declared_tol,
                                 precision_tolerance=precision_tol,
                                 why="a tolerance may not exceed the half-digit of the declared "
                                     "precision: that would widen the assertion")
                        else:
                            tol = precision_tol if declared_tol is None else declared_tol
                            record["check"]["resolved_value"] = resolved_num
                            if abs(resolved_num - declared_value) > tol + 1e-12:
                                fail("bridge_measure_mismatch", name=name,
                                     declared=declared_value, resolved=resolved_num,
                                     tolerance=tol,
                                     why="the asserted value is not the value at the exact cell the "
                                         "locator selects")
                    expected_unit = None
                    if name in ctx["measures"]:
                        expected_unit = str(ctx["measures"][name].get("unit") or "").strip() or None
                    if expected_unit is None and isinstance(document, dict) \
                            and isinstance(document.get("units"), dict):
                        expected_unit = str(document["units"].get(name) or "").strip() or None
                    if expected_unit is not None and unit.lower() != expected_unit.lower():
                        fail("bridge_unit_mismatch", name=name, declared=unit,
                             expected=expected_unit,
                             why="the unit is part of the assertion: the same number in another unit "
                                 "is another measurement")
                    elif expected_unit is None:
                        record["check"]["unit_unverified"] = True

    # --- identity: compare declared fields against what the artifact itself exposes.
    identity = edge.get("identity")
    identity_ref = edge.get("identity_ref")
    if isinstance(identity, str) and identity.strip() and not identity_ref:
        identity_ref = identity
    declared_block = ctx["identities"].get(str(identity_ref)) if identity_ref else None
    if identity_ref and declared_block is None:
        fail("bridge_unknown_identity", identity_ref=str(identity_ref),
             allowed=sorted(ctx["identities"]))
    identity_block: dict[str, Any] = {}
    if isinstance(identity, dict):
        identity_block = identity
    elif isinstance(declared_block, dict):
        identity_block = declared_block
    if isinstance(identity, dict) and isinstance(declared_block, dict):
        for key, declared_value in _bridge_identity_pairs(identity).items():
            pairs = _bridge_identity_pairs(declared_block)
            if key in pairs and not _bridge_identity_equal(declared_value, pairs[key]):
                fail("bridge_identity_mismatch", field=key, declared=declared_value,
                     identity_ref=str(identity_ref), identity_value=pairs[key],
                     why="the edge's inline identity disagrees with the identity it cites")
    if identity_block:
        observed = _bridge_artifact_identity(document, pointer, finding)
        unverifiable: list[str] = []
        for key, declared_value in _bridge_identity_pairs(identity_block).items():
            if key in observed:
                if not _bridge_identity_equal(declared_value, observed[key]):
                    fail("bridge_identity_mismatch", field=key, declared=declared_value,
                         artifact=observed[key],
                         why="the artifact on disk was produced under another identity")
            elif key == "mesh.dof_range" and "mesh.n_dof" in observed:
                dof = _bridge_as_float(observed["mesh.n_dof"])
                try:
                    lo, hi = float(declared_value[0]), float(declared_value[1])
                except (TypeError, ValueError, IndexError):
                    unverifiable.append(key)
                else:
                    if dof is None or not (lo <= dof <= hi):
                        fail("bridge_identity_mismatch", field=key, declared=declared_value,
                             artifact=observed["mesh.n_dof"],
                             why="the artifact's solved DOF count is outside the declared range")
            else:
                unverifiable.append(key)
        if unverifiable:
            warnings.append({"layer": "bridge", "kind": "bridge_identity_unverifiable",
                             "edge": index, "id": record["id"], "fields": unverifiable,
                             "note": "the artifact does not expose these identity fields, so they "
                                     "are declared but NOT verified"})

    # --- an OPTIONAL legacy block on a converted edge keeps its old sentence check. Dropping it
    # silently would reclassify an assertion the file still declares.
    legacy = edge.get("legacy")
    if isinstance(legacy, dict) and str(legacy.get("holds") or "").strip():
        quoted = _bridge_numbers(str(legacy["holds"]))
        strength = str(legacy.get("check_strength") or "textual")
        legacy_check: dict[str, Any] = {"strength": strength, "ok": None, "detail": ""}
        if strength != "textual":
            warnings.append({"layer": "bridge", "kind": "bridge_bad_legacy_strength",
                             "edge": index, "id": record["id"], "value": strength,
                             "note": "a `legacy` block is a textual assertion: check_strength must "
                                     "be 'textual'"})
            legacy_check["detail"] = "check_strength must be textual"
        elif quoted and value is not _MISSING:
            hay = _bridge_haystack(value)
            hay_doc = hay if document is value else _bridge_haystack(document)
            matched = [token for token in quoted if _bridge_matches(token, hay)]
            absent = [token for token in quoted if not _bridge_matches(token, hay_doc)]
            if not matched:
                summary["mismatches"] += 1
                fail("bridge_holds_mismatch", strength="textual", numbers=quoted,
                     why="no number quoted by `legacy.holds` appears in the value the locator "
                         "selects")
                legacy_check["ok"] = False
            elif absent:
                for token in absent:
                    summary["mismatches"] += 1
                    fail("bridge_holds_mismatch", strength="textual", number=token,
                         why="the number appears nowhere in the artifact the locator points at")
                legacy_check["ok"] = False
            else:
                legacy_check["ok"] = True
                legacy_check["detail"] = "quoted numbers present (textual strength only)"
        else:
            legacy_check["detail"] = "no numeric assertion in legacy.holds"
        record["legacy"] = dict(record["legacy"], check=legacy_check)

    record["check"]["resolved"] = resolved is not _MISSING
    if not errors and record["check"]["resolved"]:
        summary["typed_checked"] += 1
        summary["typed_ok"] += 1
        record["check"]["ok"] = True
        record["check"]["detail"] = "typed value/unit/precision/frequency/identity verified"
    elif errors:
        record["check"]["ok"] = False
        record["check"]["detail"] = record["check"]["detail"] or "typed check failed"
    else:
        record["check"]["detail"] = record["check"]["detail"] or "typed check did not resolve"
    return _bridge_jsonable(record), errors, warnings


def _bridge_evaluate(ctx: dict, claim_ids: set[str], route_ids: set[str],
                     targets: Iterable[tuple[str, str]] | None = None
                     ) -> tuple[list[dict], list[dict], list[dict]]:
    """Check edges and return ``(records, errors, warnings)``.

    ``targets`` restricts evaluation to the edges a packet actually carries (query); ``None`` checks
    every edge (doctor). An edge outside ``targets`` is neither evaluated nor counted.
    """
    errors: list[dict] = []
    warnings: list[dict] = []
    records: list[dict] = []
    wanted = None if targets is None else {(str(kind), str(tid)) for kind, tid in targets}
    for index, edge in enumerate(ctx["edges"]):
        target = edge.get("target") if isinstance(edge.get("target"), dict) else {}
        target_kind = str(target.get("kind") or "")
        target_id = str(target.get("id") or "")
        if wanted is not None and (target_kind, target_id) not in wanted:
            continue
        target_why = _bridge_target_problem(target, claim_ids, route_ids)
        if target_why:
            errors.append({"layer": "bridge", "kind": "bridge_dangling_target", "edge": index,
                           "target": {"kind": target.get("kind"), "id": target.get("id")},
                           "why": target_why})
        if _bridge_is_v2(edge):
            record, edge_errors, edge_warnings = _bridge_check_edge_v2(
                ctx, index, edge, target_why)
        else:
            record, edge_errors, edge_warnings = _bridge_check_edge_legacy(
                ctx, index, edge, target_why)
        errors.extend(edge_errors)
        warnings.extend(edge_warnings)
        records.append(record)
    return records, errors, warnings


def _load_derived_corrections(root: Path) -> tuple[list[dict], list[dict], list[dict]]:
    """Read ``DERIVED_CORRECTIONS.yaml``: values derived from an artifact whose LABEL is wrong.

    A correction is valid only when it says where the computation is (path + line + predicate), what
    its scan floor and realised first frequency are, and what its label claims. The predicate must
    contain the scan floor, the realised frequency cannot be below the floor, and a correction whose
    label equals the floor is not a correction (there would be nothing to correct). No write happens
    here or anywhere in this module.
    """
    root = Path(root).resolve()
    path = root / DERIVED_CORRECTIONS_REL
    errors: list[dict] = []
    warnings: list[dict] = []
    if not path.is_file():
        return [], errors, warnings
    try:
        data = _load_yaml_text(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append({"layer": "derived", "kind": "derived_unparseable",
                       "path": DERIVED_CORRECTIONS_REL, "detail": str(exc)})
        return [], errors, warnings
    if not isinstance(data, dict):
        errors.append({"layer": "derived", "kind": "derived_unparseable",
                       "path": DERIVED_CORRECTIONS_REL,
                       "detail": "expected a mapping with `corrections`"})
        return [], errors, warnings
    if data.get("schema") not in (None, DERIVED_SCHEMA):
        warnings.append({"layer": "derived", "kind": "derived_schema_mismatch",
                         "path": DERIVED_CORRECTIONS_REL, "value": data.get("schema"),
                         "expected": DERIVED_SCHEMA})
    rows = data.get("corrections")
    if rows is not None and not isinstance(rows, list):
        errors.append({"layer": "derived", "kind": "derived_unparseable",
                       "path": DERIVED_CORRECTIONS_REL, "detail": "`corrections` must be a list"})
        rows = []
    corrections: list[dict] = []
    for index, row in enumerate(rows or []):
        if not isinstance(row, dict):
            warnings.append({"layer": "derived", "kind": "derived_malformed",
                             "path": DERIVED_CORRECTIONS_REL, "value": str(row)[:120]})
            continue
        cid = str(row.get("id") or "").strip()
        if not cid:
            errors.append({"layer": "derived", "kind": "derived_missing_field", "row": index,
                           "field": "id"})
            continue
        correction = _bridge_jsonable(row)
        corrections.append(correction)
        computation = row.get("computation") if isinstance(row.get("computation"), dict) else {}
        artifact = row.get("artifact") if isinstance(row.get("artifact"), dict) else {}
        missing = [field for field, present in (
            ("computation.path", bool(computation.get("path"))),
            ("computation.line", computation.get("line") is not None),
            ("computation.predicate", bool(computation.get("predicate"))),
            ("scan_floor_hz", row.get("scan_floor_hz") is not None),
            ("realised_min_frequency_hz", row.get("realised_min_frequency_hz") is not None),
            ("label_says_hz", row.get("label_says_hz") is not None),
            ("artifact.path", bool(artifact.get("path"))),
        ) if not present]
        if missing:
            errors.append({"layer": "derived", "kind": "derived_missing_field", "id": cid,
                           "fields": missing})
            continue
        comp_path = _posix(str(computation["path"]))
        if not _within(root, comp_path) or not (root / comp_path).is_file():
            errors.append({"layer": "derived", "kind": "derived_missing_computation", "id": cid,
                           "path": comp_path})
        else:
            try:
                lines = (root / comp_path).read_text(encoding="utf-8", errors="replace").splitlines()
                line_no = int(computation["line"])
                line_text = lines[line_no - 1] if 0 < line_no <= len(lines) else ""
            except (OSError, TypeError, ValueError):
                line_text = ""
            predicate = str(computation["predicate"]).strip()
            compact_line = line_text.replace(" ", "")
            if not line_text:
                errors.append({"layer": "derived", "kind": "derived_missing_computation", "id": cid,
                               "path": comp_path, "line": computation.get("line")})
            elif compact_line and predicate.replace(" ", "") not in compact_line:
                errors.append({"layer": "derived", "kind": "derived_predicate_mismatch", "id": cid,
                               "path": comp_path, "line": computation.get("line"),
                               "predicate": predicate})
        art_path = _posix(str(artifact["path"]))
        if not _within(root, art_path) or not (root / art_path).is_file():
            errors.append({"layer": "derived", "kind": "derived_missing_artifact", "id": cid,
                           "path": art_path})
        else:
            declared_sha = str(artifact.get("sha256") or "").strip()
            basis = str(artifact.get("sha256_basis") or "lf_normalized").strip()
            if basis not in BRIDGE_SHA_BASIS:
                errors.append({"layer": "derived", "kind": "derived_bad_artifact", "id": cid,
                               "path": art_path, "value": basis})
            elif declared_sha:
                try:
                    digest = _bridge_sha256(root / art_path, basis)
                except OSError as exc:
                    errors.append({"layer": "derived", "kind": "derived_missing_artifact",
                                   "id": cid, "path": art_path, "detail": str(exc)})
                else:
                    if digest.lower() != declared_sha.lower():
                        errors.append({"layer": "derived", "kind": "derived_artifact_hash_mismatch",
                                       "id": cid, "path": art_path, "basis": basis,
                                       "declared": declared_sha, "computed": digest})
        floor = _bridge_as_float(row.get("scan_floor_hz"))
        realised = _bridge_as_float(row.get("realised_min_frequency_hz"))
        label = _bridge_as_float(row.get("label_says_hz"))
        if floor is not None and realised is not None and realised < floor:
            errors.append({"layer": "derived", "kind": "derived_impossible_scan", "id": cid,
                           "scan_floor_hz": floor, "realised_min_frequency_hz": realised,
                           "why": "the realised first frequency cannot be below the scan floor"})
        if floor is not None and label is not None and label == floor:
            errors.append({"layer": "derived", "kind": "derived_not_a_correction", "id": cid,
                           "scan_floor_hz": floor, "label_says_hz": label,
                           "why": "the label agrees with the predicate: there is nothing to correct"})
        if floor is not None and str(computation.get("predicate") or "") \
                and str(int(floor)) not in str(computation.get("predicate")):
            errors.append({"layer": "derived", "kind": "derived_predicate_mismatch", "id": cid,
                           "scan_floor_hz": floor,
                           "predicate": computation.get("predicate"),
                           "why": "the scan floor the entry states does not appear in its predicate"})
    return corrections, errors, warnings


def _bridge_checks(root: Path, claim_ids: set[str], route_ids: set[str]
                   ) -> tuple[list[dict], list[dict], dict]:
    """Validate the evidence bridge: targets, locators, typed assertions and the derived corrections.

    ``docs/knowledge/EVIDENCE_BRIDGE.yaml`` joins a claim or route to evidence that already exists.
    Nothing else in the codebase reads it, so every one of its edges would otherwise be guarded only
    by convention. Returns ``(errors, warnings, summary)``; every finding carries ``layer="bridge"``
    so it sits under the doctor's existing lists.

    What IS checked, per edge:
      * the ``target`` names an existing claim note or route (else ``bridge_dangling_target``);
      * a v1 edge's locator (string) resolves and the numbers quoted by ``holds`` appear in the value
        it selects: TEXTUAL strength, reported as ``legacy`` (``bridge_holds_unchecked`` when the
        locator points at a non-JSON artifact, ``bridge_holds_mismatch`` when a number is absent);
      * a v2 edge's locator (mapping) resolves to the EXACT cell, and its ``measure`` matches that
        cell's value at the declared precision, in the declared unit, at the declared frequency index
        of the artifact's own grid (``bridge_measure_mismatch`` / ``bridge_unit_mismatch`` /
        ``bridge_frequency_mismatch`` / ``bridge_frequency_unavailable``);
      * a v2 edge's ``artifact`` exists (``bridge_missing_artifact`` is an ERROR, not a warning) and
        hashes to its declared sha256 on the declared byte basis, CRLF -> LF for ``lf_normalized``
        (``bridge_artifact_hash_mismatch``);
      * a v2 edge's declared ``identity`` agrees with the identity the artifact itself exposes
        (``bridge_identity_mismatch``); a field the artifact does not expose is reported as
        ``bridge_identity_unverifiable`` rather than accepted.

    What is NOT checked, deliberately: that a v1 ``holds`` sentence's ATTRIBUTION is right. That is
    exactly what the typed form exists for. Neither form re-reads the evidence, and neither grants
    anything.
    """
    root = Path(root).resolve()
    ctx = _bridge_load(root)
    summary = ctx["summary"]
    errors: list[dict] = list(ctx["errors"])
    warnings: list[dict] = list(ctx["warnings"])
    if ctx["data"] is None:
        return errors, warnings, summary

    records, edge_errors, edge_warnings = _bridge_evaluate(ctx, claim_ids, route_ids)
    errors.extend(edge_errors)
    warnings.extend(edge_warnings)
    summary["results"] = records

    data = ctx["data"]
    unavailable = [r for r in (data.get("unavailable") or []) if isinstance(r, dict)]
    summary["unavailable"] = len(unavailable)
    for row_index, row in enumerate(unavailable):
        target = row.get("target") if isinstance(row.get("target"), dict) else {}
        why = _bridge_target_problem(target, claim_ids, route_ids)
        if why:
            errors.append({"layer": "bridge", "kind": "bridge_dangling_target", "row": row_index,
                           "target": {"kind": target.get("kind"), "id": target.get("id")},
                           "why": why})
        if not str(row.get("reason") or "").strip():
            warnings.append({"layer": "bridge", "kind": "bridge_unavailable_without_reason",
                             "row": row_index,
                             "target": {"kind": target.get("kind"), "id": target.get("id")},
                             "note": "an `unavailable` row states a boundary of the file; it must "
                                     "say why the evidence cannot be expressed here"})

    corrections, derived_errors, derived_warnings = _load_derived_corrections(root)
    errors.extend(derived_errors)
    warnings.extend(derived_warnings)
    summary["derived_corrections"] = len(corrections)
    return errors, warnings, summary


# --------------------------------------------------------------------------- doctor / coverage

def doctor(root: Path, *, strict: bool = False) -> dict:
    """Structural validation. Every finding is an error, a warning, or a recorded legacy exemption.

    ``strict=True`` turns the presence of ANY warning into ``ok: False``. A label outside the
    closed vocabulary is an error in both modes unless it is one of the narrow, named legacy
    exemptions (Keele's availability label; KH-001's pre-schema status/kind), which are reported
    under ``legacy`` and never fail the run.

    The evidence bridge (``docs/knowledge/EVIDENCE_BRIDGE.yaml``) is validated here as well: it is
    the only reader that file has, and its findings carry ``layer="bridge"`` under the same
    ``errors``/``warnings`` lists. See ``_bridge_checks`` for what is and is not re-checked.
    """
    root = Path(root).resolve()
    errors: list[dict] = []
    warnings: list[dict] = []
    legacy: list[dict] = []

    sources, sp = load_sources(root)
    claims, cp = load_claims(root)
    concepts, vp = load_vocabulary(root)
    metrics, mp = load_metrics(root)
    routes, rp = load_routes(root)
    # Severity is explicit and decided where the label is read:
    #   error  -> a broken reference or a label outside the closed vocabulary
    #   legacy -> a named pre-schema label, preserved verbatim
    #   absent -> a migration warning
    for group in (sp, cp, vp, mp, rp):
        for problem in group:
            severity = problem.get("severity", "error")
            target = {"error": errors, "legacy": legacy}.get(severity, warnings)
            target.append({"layer": "registry", **problem})

    ids = {r["id"] for r in sources}
    claim_ids = {c["id"] for c in claims}
    route_ids = {r["id"] for r in routes}

    # broken dossier locators (path must exist; a #Lnnn anchor must be within the file)
    for rec in sources:
        for ref in rec.get("dossier_refs") or []:
            rel, _, anchor = str(ref).partition("#")
            if not _within(root, rel):
                errors.append({"layer": "source", "id": rec["id"], "kind": "locator_path_escape",
                               "ref": ref})
                continue
            p = root / rel
            if not p.is_file():
                errors.append({"layer": "source", "id": rec["id"], "kind": "locator_missing_file",
                               "ref": ref})
                continue
            if anchor.startswith("L"):
                try:
                    want = int(anchor[1:])
                except ValueError:
                    warnings.append({"layer": "source", "id": rec["id"],
                                     "kind": "unparsed_anchor", "ref": ref})
                    continue
                text = _read_text(p) or ""
                n = text.count("\n") + 1
                if want > n:
                    errors.append({"layer": "source", "id": rec["id"],
                                   "kind": "anchor_beyond_eof", "ref": ref, "lines": n})

    # dangling ids across layers
    for route in routes:
        for key in ("required_source_ids", "contrary_source_ids", "historical_source_ids"):
            for sid in route.get(key) or []:
                if sid not in ids:
                    errors.append({"layer": "route", "id": route["id"], "kind": "dangling_source_id",
                                   "field": key, "source": sid})
    for claim in claims:
        for edge in claim.get("evidence") or []:
            ref = str(edge["ref"])
            if ref.startswith("SRC-") and ref not in ids:
                errors.append({"layer": "claim", "id": claim["id"], "kind": "dangling_source_edge",
                               "source": ref})
            elif ref.startswith("docs/") and not (root / ref).is_file():
                errors.append({"layer": "claim", "id": claim["id"], "kind": "missing_evidence_file",
                               "ref": ref})
    for concept in concepts:
        for cid in concept.get("claims") or []:
            if cid not in claim_ids:
                errors.append({"layer": "concept", "id": concept["id"], "kind": "dangling_claim",
                               "claim": cid})
        for sid in concept.get("sources") or []:
            if sid not in ids:
                errors.append({"layer": "concept", "id": concept["id"], "kind": "dangling_source_id",
                               "source": sid})
    for met in metrics:
        for cid in met.get("claims") or []:
            if cid not in claim_ids:
                errors.append({"layer": "metric", "symbol": met["symbol"], "kind": "dangling_claim",
                               "claim": cid})
        code = (met.get("code") or {})
        if code.get("path") and not (root / code["path"]).exists():
            errors.append({"layer": "metric", "symbol": met["symbol"], "kind": "missing_code_path",
                           "path": code["path"]})

    # a source may not claim a read level without a local proof locator
    for rec in sources:
        if rec["access_status"] in ("full_text_read", "relevant_sections_read"):
            proof = [o for o in rec.get("access_observations") or [] if isinstance(o, dict) and o.get("proof")]
            if not proof:
                errors.append({"layer": "source", "id": rec["id"],
                               "kind": "read_level_without_proof",
                               "value": rec["access_status"]})

    # index freshness: only a VERIFIED index (manifest present, parseable and matching the DB's
    # schema + manifest_sha256) may be reported as the current one, and drift is reported per path
    # with its direction. Deleted files are stale, never "absent and fine".
    db = _latest_db(root)
    candidates = _index_candidates(root)
    index_state: dict[str, Any] = {
        "db": db["rel"] if db else None,
        "mode": db["mode"] if db else None,
        "source_mode": db["mode"] if db else None,
        "source_commit": db["commit"] if db else None,
        "manifest_sha256": db["manifest_sha256"] if db else None,
        "built_utc": db["built_utc"] if db else None,
    }
    if db is None:
        if candidates:
            index_state["rejected"] = [{"db": c["rel"], "reasons": c["reasons"]}
                                       for c in candidates]
            warnings.append({"layer": "index", "kind": "no_usable_index",
                             "note": "index files exist but none is complete and self-consistent; "
                                     "rebuild with `literature build`",
                             "rejected": index_state["rejected"][:10]})
        else:
            warnings.append({"layer": "index", "kind": "no_index",
                             "note": "run `literature build` before relying on query output"})
    else:
        detail = _stale_detail(root, db["manifest"])
        index_state["stale"] = [c["path"] for c in detail["changes"]]
        index_state["stale_paths"] = detail["changes"]
        index_state["tracked"] = detail["tracked"]
        if detail["stale"]:
            warnings.append({"layer": "index", "kind": "stale_index",
                             "note": "the working tree changed after the index was built",
                             "paths": [c["path"] for c in detail["changes"]][:20],
                             "changes": detail["changes"][:20]})

    # evidence bridge: the join from claims/routes to evidence that already exists. Nothing else
    # reads that file, so its edges are checked here or nowhere.
    bridge_errors, bridge_warnings, bridge = _bridge_checks(root, claim_ids, route_ids)
    errors.extend(bridge_errors)
    warnings.extend(bridge_warnings)

    bridge_report = {k: v for k, v in bridge.items() if k != "results"}
    return {"schema": SCHEMA, "ok": not errors and not (strict and warnings), "strict": strict,
            "errors": errors, "warnings": warnings, "legacy": legacy, "index": index_state,
            "bridge": bridge_report,
            "counts": {"sources": len(sources), "claims": len(claims), "concepts": len(concepts),
                       "metrics": len(metrics), "routes": len(routes),
                       "bridge_edges": bridge["edges"], "bridge_edges_checked": bridge["checked"],
                       "bridge_edges_typed": bridge["typed_edges"],
                       "bridge_edges_legacy": bridge["legacy_edges"],
                       "bridge_edges_typed_ok": bridge["typed_ok"],
                       "bridge_edges_legacy_ok": bridge["legacy_ok"],
                       "bridge_edges_stale": bridge["stale_edges"],
                       "bridge_edges_contradicting": bridge["contradicted_edges"],
                       "derived_corrections": bridge["derived_corrections"]}}


def coverage(root: Path) -> dict:
    """Which families, metrics and routes have a research anchor, and which are explicit gaps.

    The family list is the UNION of what is IMPLEMENTED (a generator module that declares
    ``KIND``/``KINDS``), what the ROUTES name, and what the CLAIMS/CONCEPTS name — because each of
    those is a real way for a family to exist, and a union is the only list that cannot hide one.
    Every family carries SEPARATE dimensions instead of one ``bool``: "implemented" says nothing
    about whether a source is registered, was read, or was ever measured. Two families in this repo
    are dispatched by name rather than through a list (``crowe_hv_area_aspect_v1``,
    ``record_body``) and a third is implemented but dispatched nowhere (``throat_sculpt_v1``); the
    first two are reported under ``dispatch`` and the third under ``orphans``.
    """
    root = Path(root).resolve()
    concepts, _ = load_vocabulary(root)
    metrics, _ = load_metrics(root)
    routes, _ = load_routes(root)
    sources, _ = load_sources(root)

    # --- 1. what the code implements (the registry's dispatch lists are the authority).
    dispatch: dict[str, list[str]] = {}
    kinds_by_module: dict[str, list[str]] = {}
    registry_error = ""
    try:  # noqa: BLE001 - coverage must still answer when the generator package cannot import
        import importlib
        fr = importlib.import_module("hornlab_search.design.generators.family_registry")
    except Exception as exc:  # pragma: no cover - reported, never hidden
        registry_error = f"{type(exc).__name__}: {exc}"
        fr = None
    if fr is not None:
        for name in ("grid_families", "mesh_build_families", "generated_space_families",
                     "generated_knobs_families", "bo_surface_families"):
            fn = getattr(fr, name, None)
            if fn is None:
                continue
            try:
                modules = list(fn())
            except Exception:  # pragma: no cover - a broken list is reported, not fatal
                dispatch[name] = []
                continue
            names: list[str] = []
            for module in modules:
                stem = getattr(module, "__name__", "").rsplit(".", 1)[-1]
                names.append(stem)
                kinds_by_module[stem] = _module_kinds(module)
            dispatch[name] = names
    dispatched_stems = {stem for names in dispatch.values() for stem in names}

    # --- 2. what a module declares but nothing dispatches: sorted from source, so a module that
    # cannot be imported is still visible. Private helper modules are not families.
    declared = _declared_kinds_by_source()
    orphans: list[str] = []
    for stem in sorted(declared):
        if stem in dispatched_stems:
            continue
        for kind in declared[stem]:
            if kind not in orphans:
                orphans.append(kind)

    implemented: dict[str, list[str]] = {}
    for stem, kinds in sorted(kinds_by_module.items()):
        for kind in kinds:
            implemented.setdefault(kind, []).append(stem)
    for kind in orphans:
        implemented.setdefault(kind, []).append("(orphan)")

    family_source = ("family_registry (dispatch lists + module KIND/KINDS) + routes + claims + "
                     "concepts")
    if registry_error:
        family_source = (f"routes + claims + concepts only (family_registry unavailable: "
                         f"{registry_error})")

    # --- 3. the union of every family the registries and the code name.
    names: set[str] = set(implemented)
    route_families: dict[str, set[str]] = {}
    for route in routes:
        for fam in (route.get("triggers") or {}).get("families") or []:
            route_families.setdefault(str(fam), set()).add(route["id"])
            names.add(str(fam))
    claim_families: dict[str, set[str]] = {}
    for claim in _load_claim_records(root):
        fams = [str(f) for f in ((claim.get("scope") or {}).get("families") or [])]
        for fam in fams:
            claim_families.setdefault(fam, set()).add(str(claim.get("id")))
            names.add(fam)
    for concept in concepts:
        for fam in concept.get("families") or []:
            names.add(str(fam))

    by_id = {rec["id"]: rec for rec in sources}
    access_rank = {level: i for i, level in enumerate(ACCESS_LEVELS)}
    claims, _ = load_claims(root)
    claim_by_id = {c["id"]: c for c in claims}

    def _dispatch_of(kind: str) -> list[str]:
        stems = set(implemented.get(kind, []))
        return sorted(name for name, mods in dispatch.items() if stems & set(mods))

    families: list[dict] = []
    for kind in sorted(names):
        route_ids = sorted(route_families.get(kind, set()))
        claim_ids = sorted(claim_families.get(kind, set()))
        source_ids: set[str] = set()
        for route_id in route_ids:
            route = next((r for r in routes if r["id"] == route_id), None)
            for key in ("required_source_ids", "contrary_source_ids", "historical_source_ids"):
                for sid in (route or {}).get(key) or []:
                    source_ids.add(str(sid))
        for cid in claim_ids:
            claim = claim_by_id.get(cid) or {}
            for edge in claim.get("evidence") or []:
                if str(edge.get("ref") or "").startswith("SRC-"):
                    source_ids.add(str(edge["ref"]))
            for sid in ((claim.get("scope") or {}).get("sources") or []):
                if str(sid).startswith("SRC-"):
                    source_ids.add(str(sid))
        registered = sorted(sid for sid in source_ids if sid in by_id)
        levels = [by_id[sid]["access_status"] for sid in registered
                  if by_id[sid]["access_status"] in access_rank]
        best_level = max(levels, key=lambda lv: access_rank[lv]) if levels else "none"
        empirical = [cid for cid in claim_ids
                     if str((claim_by_id.get(cid) or {}).get("kind")) in
                     ("empirical_result", "implementation_behavior")
                     and str((claim_by_id.get(cid) or {}).get("status")) in
                     ("supported_with_scope", "disputed")]
        out_of_corpus: list[str] = []
        for route_id in route_ids:
            route = next((r for r in routes if r["id"] == route_id), None) or {}
            out_of_corpus.extend(str(x) for x in (route.get("out_of_corpus_evidence") or []))
        is_implemented = kind in implemented
        route_linked = bool(route_ids)
        if not is_implemented:
            readiness = "not_implemented"
        elif route_linked and registered and access_rank.get(best_level, -1) >= 2:
            readiness = "grounded"
        elif route_linked or registered or claim_ids:
            readiness = "partial"
        else:
            readiness = "uncovered"
        families.append({
            "family": kind,
            "implemented": is_implemented,
            "modules": implemented.get(kind, []),
            "dispatch": _dispatch_of(kind),
            "route_linked": route_linked,
            "routes": route_ids,
            "claims": claim_ids,
            "source_registered": bool(registered),
            "source_ids": registered,
            "source_read_level": best_level,
            "empirical_validation": {"claims": empirical, "out_of_corpus": out_of_corpus,
                                     "status": "measured" if empirical else
                                     ("out_of_corpus_only" if out_of_corpus else "none")},
            "readiness": readiness,
            # kept for the older coverage consumers: "covered" now means ROUTE-LINKED
            "covered": route_linked,
            "status": "covered" if route_linked else "uncovered",
        })

    metric_rows = [{"symbol": m["symbol"], "role": m.get("role"),
                    "sources": bool(m.get("claims") or m.get("source_ids")),
                    "status": "covered" if (m.get("claims") or m.get("source_ids")) else "no_local_anchor"}
                   for m in metrics]

    route_rows = [{"id": r["id"], "coverage": r.get("coverage"),
                   "required_sources": len(r.get("required_source_ids") or []),
                   "contrary_sources": len(r.get("contrary_source_ids") or []),
                   "evidence_out_of_corpus": list(r.get("out_of_corpus_evidence") or []),
                   "note": r.get("coverage_note")} for r in routes]

    by_access: dict[str, int] = {}
    for rec in sources:
        by_access[rec["access_status"]] = by_access.get(rec["access_status"], 0) + 1

    return {"schema": SCHEMA, "family_source": family_source,
            "family_source_detail": {"dispatch_lists": sorted(dispatch),
                                     "registry_error": registry_error or None,
                                     "declared_from": "generators package source (ast)"},
            "families": families,
            "families_implemented": [f["family"] for f in families if f["implemented"]],
            "families_uncovered": [f["family"] for f in families if not f["route_linked"]],
            "families_not_implemented": [f["family"] for f in families if not f["implemented"]],
            "orphans": orphans,
            "dimensions": ["implemented", "route_linked", "source_registered",
                           "source_read_level", "empirical_validation", "readiness"],
            "metrics": metric_rows,
            "metrics_without_anchor": [m["symbol"] for m in metric_rows if not m["sources"]],
            "routes": route_rows,
            "routes_uncovered": [r["id"] for r in route_rows if r["coverage"] == "uncovered"],
            "sources_by_access": dict(sorted(by_access.items())),
            "sources_total": len(sources),
            "note": ("coverage counts anchors, not evidence quality: implemented says a generator "
                     "declares the kind, route_linked says a route names it, source_registered "
                     "says a source is pinned or cited, source_read_level is the best observed "
                     "access level, empirical_validation says a scoped claim or out-of-corpus "
                     "artifact exists. None of these is proof of correctness.")}


def _module_kinds(module) -> list[str]:
    """Every family kind a generator module declares in ``KIND`` or ``KINDS``."""
    out: list[str] = []
    for attr in ("KINDS", "KIND"):
        value = getattr(module, attr, None)
        if isinstance(value, (list, tuple)):
            out.extend(str(v) for v in value)
        elif isinstance(value, str) and value:
            out.append(value)
    return list(dict.fromkeys(out))


def _declared_kinds_by_source() -> dict[str, list[str]]:
    """``module stem -> declared KIND/KINDS`` read from source, so an unimportable module still
    appears. Private modules (``_x.py``) are implementation detail, not families.
    """
    import ast

    root = Path(__file__).resolve().parents[1] / "design" / "generators"
    out: dict[str, list[str]] = {}
    if not root.is_dir():
        return out
    for path in sorted(root.glob("*.py")):
        if path.name.startswith("_"):
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        except (OSError, SyntaxError):
            continue
        kinds: list[str] = []
        for node in tree.body:
            if not isinstance(node, ast.Assign):
                continue
            targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if not ({"KIND", "KINDS"} & set(targets)):
                continue
            if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                kinds.append(node.value.value)
            elif isinstance(node.value, (ast.Tuple, ast.List)):
                for element in node.value.elts:
                    if isinstance(element, ast.Constant) and isinstance(element.value, str):
                        kinds.append(element.value)
        if kinds:
            out[path.stem] = list(dict.fromkeys(kinds))
    return out


def _load_claim_records(root: Path) -> list[dict]:
    claims, _ = load_claims(root)
    return claims


def resolve_source(source_id: str, root: Path) -> dict:
    sources, problems = load_sources(root)
    rec = next((r for r in sources if r["id"] == source_id), None)
    if rec is None:
        codes = _query_codes(source_id)
        rec = next((r for r in sources if any(c in r["codes"] for c in codes)), None)
    if rec is None:
        return {"found": False, "id": source_id, "problems": problems,
                "hint": "search sources.yaml by DOI/patent/AES id; never fabricate a record"}
    routes, _ = load_routes(root)
    used_by = [r["id"] for r in routes
               if source_id in ((r.get("required_source_ids") or [])
                                + (r.get("contrary_source_ids") or [])
                                + (r.get("historical_source_ids") or []))]
    return {"found": True, "record": rec, "used_by_routes": used_by, "root": _posix(root)}


# --------------------------------------------------------------------------- rendering

def _markdown_id(item: dict) -> str:
    if item.get("kind") == "code":
        return f"{item.get('path')}::{item.get('symbol')}"
    return str(item.get("id") or item.get("path") or item.get("ref") or item.get("symbol") or "?")


def _markdown_summary(item: dict) -> str:
    """One line: the id (or locator) and why. Used for the all-items mandatory summary."""
    return f"- `{_markdown_id(item)}` — {item.get('why') or item.get('kind') or ''}"


def _render_detail(item: dict) -> list[str]:
    """Full detail for one hit. Never the only place an id appears: see the mandatory summary."""
    out: list[str] = []
    kind = item.get("kind")
    if kind == "source":
        out.append(f"- `{item['id']}` {item.get('title', '')} "
                   f"({item.get('type')}, {item.get('year')}) access={item.get('access')} "
                   f"rights={item.get('rights')} — {item.get('why')}")
        if item.get("path"):
            out.append(f"  - locator: {item['path']}:{item.get('line')}")
        for url in item.get("urls") or []:
            out.append(f"  - identity: {url}")
        if item.get("independence_group"):
            out.append(f"  - independence_group: {item['independence_group']}")
        for correction in item.get("corrections") or []:
            out.append(f"  - correction: {correction}")
        if item.get("scope_note"):
            out.append(f"  - does NOT establish: {item['scope_note']}")
        for ref in (item.get("dossier_refs") or [])[:2]:
            out.append(f"  - local: {ref}")
    elif kind == "claim":
        out.append(f"- `{item['id']}` [{item.get('status')}] {item.get('path')}:{item.get('line')}"
                   + (f" applicability={item['applicability']}" if item.get("applicability") else ""))
        if item.get("applicability") and item.get("applicability_reason"):
            out.append(f"  - scope verdict: {item['applicability_reason']}")
        if item.get("statement"):
            out.append(f"  - {str(item['statement']).strip()[:300]}")
        scope = item.get("scope") or {}
        if scope:
            out.append("  - scope: " + ", ".join(f"{k}={v}" for k, v in scope.items())[:300])
        review = item.get("review") or {}
        if review:
            out.append("  - review: " + ", ".join(f"{k}={v}" for k, v in review.items())[:200])
        for edge in item.get("evidence") or []:
            out.append(f"  - evidence {edge['relation']}: {edge['ref']} "
                       f"@ {edge.get('locator') or '(no locator)'}"
                       + (f" — {edge['note']}" if edge.get("note") else ""))
    elif kind == "claim_edge":
        out.append(f"- `{item.get('claim') or item.get('id')}` {item.get('relation')} "
                   f"{item.get('ref')} @ {item.get('locator') or '(no locator)'} — {item.get('why')}")
        if item.get("note"):
            out.append(f"  - {item['note']}")
    elif kind == "bridge_edge":
        check = item.get("check") or {}
        target = item.get("target") or {}
        locator = item.get("locator")
        locator_text = locator if isinstance(locator, str) else json.dumps(
            locator, sort_keys=True, ensure_ascii=False)
        out.append(f"- `{item.get('id')}` {item.get('relation')} "
                   f"[{item.get('evidence_class') or 'unclassified'}] "
                   f"status={item.get('status')} -> {target.get('kind')}:{target.get('id')}")
        out.append(f"  - locator: {locator_text}")
        measure = item.get("measure")
        if isinstance(measure, dict):
            line = (f"  - measure: {measure.get('name')} = {measure.get('value')} "
                    f"{measure.get('unit')} @ precision {measure.get('precision')}")
            if measure.get("frequency_index") is not None:
                line += (f" (frequency_index {measure.get('frequency_index')}"
                         + (f" = {measure.get('frequency_hz')} Hz"
                            if measure.get("frequency_hz") is not None else "") + ")")
            out.append(line)
        out.append(f"  - check: {check.get('strength')} resolved={check.get('resolved')} "
                   f"ok={check.get('ok')}"
                   + (f" — {check['detail']}" if check.get("detail") else ""))
        if item.get("reason"):
            out.append(f"  - reason: {item['reason']}")
        for caveat in (item.get("caveats") or [])[:3]:
            out.append(f"  - caveat: {caveat}")
    elif kind == "passage":
        marker = "ADVISORY " if item.get("advisory") else ""
        out.append(f"- {marker}{item.get('path')}:{item.get('line')} "
                   f"[{item.get('section') or 'section'}] — "
                   f"{item.get('matched_excerpt') or item.get('excerpt')}")
    elif kind == "code":
        out.append(f"- code: {item.get('path')} :: {item.get('symbol')} — {item.get('why')}")
    elif kind in ("doc", "scope_decision"):
        out.append(f"- {item.get('path')} — {item.get('why')}"
                   + (f" @ {item['locator']}" if item.get("locator") else ""))
    elif kind == "exact_identifier":
        out.append(f"- `{item.get('id') or item.get('matched_code')}` "
                   f"{item.get('record_layer')} at {item.get('path')}:{item.get('line')} "
                   f"— {item.get('why')}")
    else:
        out.append(f"- {json.dumps(_packet_jsonable(item), sort_keys=True, ensure_ascii=False, default=str)[:300]}")
    return out


def to_markdown(result: dict) -> str:
    """Compact agent-facing packet. Keep it small: ids, locators, why, and what not to conflate.

    A mandatory bucket (``required``, ``contrary``) is NEVER cut silently: every item's id and why
    appear as a one-line summary first, then the first N in detail, then an explicit overflow line
    listing the remaining ids.

    A STALE index states that FIRST, before the heading: a frozen answer read as a current one is
    the one failure this packet must not allow, and a warning buried under the packet is ignorable.
    """
    out: list[str] = []
    if result.get("stale"):
        index = result.get("index") or {}
        changed = len(result.get("stale_paths") or [])
        out.append(f"STALE INDEX: built {index.get('built_utc') or 'unknown'}, "
                   f"{changed} path(s) changed — verify against the M1 snapshot before quoting")
    out.append(f"# Research packet: {result['query']}")
    if result.get("routine"):
        out.append("routine: YES — no acoustic grounding applies; this packet is empty BY DESIGN")
    if result.get("route"):
        r = result["route"]
        out.append(f"route: `{r['id']}` (coverage: {r['coverage']}) — {r['question']}")
        if r.get("coverage_note"):
            out.append(f"- coverage note: {r['coverage_note']}")
    candidates = result.get("route_candidates") or []
    if candidates:
        out.append("route candidates: "
                   + ", ".join(f"`{c['id']}` ({c['score']})" for c in candidates))
        if result.get("route_ambiguous"):
            out.append("- AMBIGUOUS pick: the top two scores are within "
                       f"{ROUTE_AMBIGUITY_GAP}; pass --route to decide and record it")
    if result.get("exact_status"):
        detail = result.get("exact") or {}
        inputs = detail.get("inputs") or ([{"input": detail["input"]}] if detail.get("input") else [])
        named = ", ".join(f"{i['input'].get('kind')} {i['input'].get('value')}"
                          for i in inputs if i.get("input"))
        out.append(f"exact_status: {result['exact_status']}" + (f" ({named})" if named else ""))
        for entry in inputs:
            if entry.get("status") == "not_found":
                out.append(f"- NOT FOUND: {entry['input'].get('value')} — do not summarize or cite "
                           "it as resolved; give the search terms")
    if result.get("independence_note"):
        out.append(f"independence: {result['independence_note']}")
    if result.get("index"):
        ix = result["index"]
        out.append(f"index: {ix.get('schema')} mode={ix.get('source_mode')} "
                   f"commit={(ix.get('source_commit') or '')[:12]} fts5={ix.get('fts5')}")
    for warning in result.get("warnings") or []:
        out.append(f"WARNING: {warning}")
    for warning in result.get("applicability_warnings") or []:
        out.append(f"APPLICABILITY: {warning}")

    evidence = result.get("required_evidence") or []
    if evidence:
        out.append("\n## Required evidence")
        for line in evidence:
            out.append(f"- {line}")
    if result.get("next_step"):
        out.append(f"\nnext step: {result['next_step']}")

    def block(title: str, items: list[dict], limit: int = 6, mandatory: bool = False) -> None:
        if not items:
            return
        out.append(f"\n## {title}")
        if mandatory:
            for item in items:
                out.append(_markdown_summary(item))
            out.append(f"\n### detail (first {min(limit, len(items))} of {len(items)})")
            for item in items[:limit]:
                out.extend(_render_detail(item))
            if len(items) > limit:
                rest = items[limit:]
                out.append(f"overflow: {len(rest)} more — query with --json or --limit — ids: "
                           + ", ".join(_markdown_id(i) for i in rest))
            return
        for item in items[:limit]:
            out.extend(_render_detail(item))
        if len(items) > limit:
            out.append(f"overflow: {len(items) - limit} more — query with --json or --limit — ids: "
                       + ", ".join(_markdown_id(i) for i in items[limit:]))

    block("Required (must be considered)", result.get("required") or [], mandatory=True)
    block("Contrary / limiting evidence", result.get("contrary") or [], mandatory=True)
    block("Recommended", result.get("recommended") or [])
    block("Historical (provenance, not current)", result.get("historical") or [])
    block("Missing / unresolved", result.get("missing") or [])

    # The evidence bridge is UNCAPPED here on purpose: every edge id is printed even at --limit 1,
    # because an edge the reader cannot see is an edge check that might as well not have run.
    edges = result.get("bridge_edges") or []
    if edges:
        out.append("\n## Evidence bridge")
        out.append(f"edges (all {len(edges)}, uncapped): "
                   + ", ".join(f"`{e.get('id')}`" for e in edges))
        failed = [e for e in edges if (e.get("check") or {}).get("ok") is not True]
        if failed:
            out.append("not verified: " + ", ".join(f"`{e.get('id')}`" for e in failed))
        for edge in edges[:4]:
            out.extend(_render_detail(edge))
        if len(edges) > 4:
            out.append(f"overflow: {len(edges) - 4} more bridge edge(s) — ids: "
                       + ", ".join(f"`{e.get('id')}`" for e in edges[4:]))
    corrections = result.get("derived_corrections") or []
    if corrections:
        out.append("\n## Derived corrections")
        for correction in corrections[:4]:
            out.append(f"- `{correction.get('id')}` — label says "
                       f"{correction.get('label_says_hz')} Hz, computed from "
                       f"{correction.get('scan_floor_hz')} Hz "
                       f"(first realised {correction.get('realised_min_frequency_hz')} Hz)")
        if len(corrections) > 4:
            out.append("overflow: " + ", ".join(f"`{c.get('id')}`" for c in corrections[4:]))
    readiness = result.get("readiness") or {}
    if readiness.get("certifiable") is False:
        out.append(f"\nreadiness: NOT CERTIFIABLE ({len(readiness.get('blocking') or [])} blocking "
                   "item(s)) — advisory only; see the readiness block in --json")
    if result.get("metrics"):
        out.append("\n## Metrics")
        for met in result["metrics"][:6]:
            out.append(f"- `{met['symbol']}` role={met['role']} "
                       f"versions={met['objective_versions']}")
            if met.get("inputs"):
                out.append(f"  - inputs: {', '.join(str(i) for i in met['inputs'])}")
            code = met.get("code") or {}
            if code:
                out.append(f"  - code: {code.get('path')} :: {code.get('symbol')}")
            links = list(met.get("claims") or []) + list(met.get("source_ids") or [])
            if links:
                out.append(f"  - links: {', '.join(str(x) for x in links)}")
            if met.get("failure_mode"):
                out.append(f"  - failure mode: {met['failure_mode']}")
    if result.get("concepts"):
        out.append("\n## Concepts")
        for concept in result["concepts"][:8]:
            out.append(f"- `{concept['id']}` {concept.get('label')} "
                       f"(provenance: {concept.get('provenance')}, "
                       f"applicability: {concept.get('applicability')})")
            if concept.get("applicability_reason"):
                out.append(f"  - {concept['applicability_reason']}")
            if concept.get("doc_anchor"):
                out.append(f"  - deciding document: {concept['doc_anchor']}")
    if result.get("forbidden_equivalences"):
        out.append("\n## Do NOT conflate")
        seen = set()
        for equiv in result["forbidden_equivalences"]:
            if equiv["text"] in seen:
                continue
            seen.add(equiv["text"])
            out.append(f"- {equiv['text']}  [{equiv['from']}]")
    out.append("\n---")
    out.append("A retrieval hit is not evidence, not a reading, and not an authorization. "
               "Literature may justify a test; it never authorizes a campaign, gate, weight or GPU solve.")
    out.append("A retrieval hit is not evidence; an edge check is not scientific review.")
    return "\n".join(out)


# --------------------------------------------------------------------------- CLI

def add_subcommands(subparsers) -> None:
    """Add the nested ``literature`` subcommand. ``build`` behaviour is untouched."""
    lit = subparsers.add_parser(
        "literature", help="literature registry index and retrieval (CPU only, read-only, no network)")
    sub = lit.add_subparsers(dest="litcmd", required=True)

    b = sub.add_parser("build", help="build the literature index under cache/research_index")
    b.add_argument("--root", default=".")
    b.add_argument("--source-mode", default="worktree", choices=["worktree", "head"])
    b.add_argument("--include", action="append", default=None,
                   help="glob filter, repeatable (default: all Markdown/YAML under the corpus roots)")
    b.add_argument("--out", default=None)
    b.add_argument("--commit", default=None, help="git ref for --source-mode head")

    q = sub.add_parser("query", help="resolve a request to a bucketed source/claim packet")
    q.add_argument("text")
    q.add_argument("--root", default=".")
    q.add_argument("--db", default=None)
    q.add_argument("--limit", type=int, default=8)
    q.add_argument("--route", default=None)
    q.add_argument("--family", default=None)
    q.add_argument("--metric", default=None)
    q.add_argument("--json", action="store_true")
    q.add_argument("--allow-stale", action="store_true",
                   help="acknowledge quoting frozen-but-outdated records: exit 0 even when the "
                        "index is stale (the packet still prints the STALE INDEX line first)")
    q.add_argument("--require-ready", action="store_true",
                   help="exit 4 when the packet is not certifiable (stale index, missing required "
                        "source, unverified/stale/contradictory bridge edge, bridge warning)")

    d = sub.add_parser("doctor", help="structural validation of the registry, claims and index")
    d.add_argument("--root", default=".")
    d.add_argument("--strict", action="store_true")

    c = sub.add_parser("coverage", help="which families/metrics/routes have a research anchor")
    c.add_argument("--root", default=".")
    c.add_argument("--json", action="store_true")

    r = sub.add_parser("resolve-source", help="resolve one source id or identifier to its record")
    r.add_argument("source_id")
    r.add_argument("--root", default=".")


def dispatch(args) -> int:
    root = Path(getattr(args, "root", ".") or ".").resolve()
    cmd = getattr(args, "litcmd", None)
    if cmd == "build":
        manifest = build_index(root, source_mode=args.source_mode,
                              includes=args.include, commit=args.commit,
                              out=Path(args.out) if args.out else None)
        print(f"literature index: {manifest['db']}")
        print(f"  source_mode={manifest['source_mode']} "
              f"commit={(manifest['source_commit'] or 'n/a')} "
              f"manifest={manifest['manifest_sha256'][:12]}")
        print(f"  counts={json.dumps(manifest['counts'], sort_keys=True)}")
        if manifest["source_mode"] == "worktree":
            print("  NOTE: built from the WORKING TREE. Results are not a committed, reproducible index.")
        if manifest["problems"]:
            print(f"  {len(manifest['problems'])} registry finding(s); run `literature doctor`")
        return 0
    if cmd == "query":
        require_ready = bool(getattr(args, "require_ready", False))
        result = query(args.text, root=root, db=Path(args.db) if args.db else None,
                       limit=args.limit, route=args.route, family=args.family, metric=args.metric,
                       readiness="required" if require_ready else "advisory")
        allow_stale = bool(getattr(args, "allow_stale", False))
        error = result.get("error") or {}
        if error.get("kind") == "unknown_route":
            # An invalid --route is an ERROR, not a packet with a warning: silently continuing
            # would let an agent quote a different route's evidence as if it had been chosen.
            print(f"literature query: unknown route {error['route']!r}; not in {ROUTES_REL}. "
                  f"Known routes: {', '.join(error.get('known_routes') or [])}", file=sys.stderr)
            print(json.dumps(_packet_jsonable(result), sort_keys=True, indent=1,
                             ensure_ascii=False, default=str)
                  if args.json else to_markdown(result))
            return 2
        print(json.dumps(_packet_jsonable(result), sort_keys=True, indent=1,
                         ensure_ascii=False, default=str)
              if args.json else to_markdown(result))
        if result.get("stale") and not allow_stale:
            # Exit 0 here would let a stale packet be quoted as current: the caller must either
            # rebuild the index or say out loud that it is quoting frozen-but-outdated records.
            index = result.get("index") or {}
            print(f"literature query: index is STALE (built {index.get('built_utc') or 'unknown'}, "
                  f"{len(result.get('stale_paths') or [])} path(s) changed since). Answers above "
                  "are FROZEN values, not current files: run `literature build`, or pass "
                  "--allow-stale to quote them knowingly.", file=sys.stderr)
            return 3
        readiness = result.get("readiness") or {}
        if require_ready and not readiness.get("certifiable"):
            # Exit 4 sits AFTER the unknown-route (2) and stale (3) exits: a broken route or a
            # frozen answer is the more specific failure and must keep its own code.
            blocking = readiness.get("blocking") or []
            for item in blocking[:10]:
                print(f"literature query: not certifiable - {item.get('kind')}"
                      + (f" ({item.get('edge') or item.get('id')})"
                         if item.get("edge") or item.get("id") else "")
                      + (f": {item['detail']}" if item.get("detail") else ""), file=sys.stderr)
            if len(blocking) > 10:
                print(f"literature query: ... and {len(blocking) - 10} more blocking item(s)",
                      file=sys.stderr)
            print(f"literature query: packet is NOT CERTIFIABLE ({len(blocking)} blocking item(s)). "
                  "It stays advisory: do not quote it as evidence.", file=sys.stderr)
            return 4
        return 0
    if cmd == "doctor":
        report = doctor(root, strict=args.strict)
        print(json.dumps(report, sort_keys=True, indent=1, ensure_ascii=False))
        counts = report.get("counts") or {}
        bridge = (f"bridge: {counts.get('bridge_edges_checked', 0)}/"
                  f"{counts.get('bridge_edges', 0)} edge(s) checked"
                  f" ({counts.get('bridge_edges_typed', 0)} typed, "
                  f"{counts.get('bridge_edges_legacy', 0)} legacy textual"
                  + (f", {counts.get('derived_corrections', 0)} derived correction(s)"
                     if counts.get("derived_corrections") else "") + ")")
        if report["errors"]:
            print(f"doctor: {len(report['errors'])} error(s), {len(report['warnings'])} warning(s), "
                  f"{len(report.get('legacy') or [])} legacy label(s); {bridge}", file=sys.stderr)
            return 1
        print(f"doctor: ok ({len(report['warnings'])} warning(s), "
              f"{len(report.get('legacy') or [])} legacy label(s); {bridge})", file=sys.stderr)
        return 0
    if cmd == "coverage":
        report = coverage(root)
        print(json.dumps(report, sort_keys=True, indent=1, ensure_ascii=False)
              if args.json else _coverage_markdown(report))
        return 0
    if cmd == "resolve-source":
        report = resolve_source(args.source_id, root)
        print(json.dumps(report, sort_keys=True, indent=1, ensure_ascii=False, default=str))
        return 0 if report.get("found") else 2
    return 2


def _coverage_markdown(report: dict) -> str:
    families = report["families"]
    implemented = sum(1 for f in families if f["implemented"])
    routed = sum(1 for f in families if f["route_linked"])
    registered = sum(1 for f in families if f["source_registered"])
    lines = ["# Literature coverage", "",
             f"family source: {report['family_source']}",
             f"families: {len(families)} (implemented {implemented}, route-linked {routed}, "
             f"source-registered {registered}, orphans {len(report['orphans'])})",
             "orphans (implemented, in NO dispatch list): "
             + (", ".join(report["orphans"]) or "(none)"),
             "not implemented (named by a registry, no module declares the kind): "
             + (", ".join(report["families_not_implemented"]) or "(none)"),
             f"sources: {report['sources_total']} by access: "
             f"{json.dumps(report['sources_by_access'])}",
             "",
             "## Families "
             "(implemented | route | source | read level | empirical | readiness)"]
    for fam in families:
        empirical = fam["empirical_validation"]["status"]
        lines.append(f"- {fam['family']}: impl={'yes' if fam['implemented'] else 'no'} "
                     f"route={len(fam['routes'])} source={len(fam['source_ids'])} "
                     f"read={fam['source_read_level']} empirical={empirical} "
                     f"readiness={fam['readiness']}"
                     + (f" (routes: {', '.join(fam['routes'])})" if fam["routes"] else ""))
    lines.append("")
    lines.append("## Routes")
    for route in report["routes"]:
        lines.append(f"- {route['id']}: {route['coverage']} "
                     f"required={route['required_sources']} contrary={route['contrary_sources']}")
        for out in route.get("evidence_out_of_corpus") or []:
            lines.append(f"  - evidence OUT OF CORPUS: {out}")
    lines.append("")
    lines.append("## Metrics without a local anchor")
    lines.append(", ".join(report["metrics_without_anchor"]) or "(none)")
    lines.append("")
    lines.append(report["note"])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Standalone entry point (``python -m hornlab_search.research.literature ...``)."""
    import argparse
    parser = argparse.ArgumentParser(prog="hornlab_search.research.literature")
    add_subcommands(parser.add_subparsers(dest="cmd", required=True))
    args = parser.parse_args(argv)
    args.root = getattr(args, "root", ".")
    return dispatch(args)
