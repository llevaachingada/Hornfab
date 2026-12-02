"""Research-retrieval benchmark: three arms, one gold set, explicit numerators.

What this measures
------------------
The literature layer only earns its place if a route returns the *right record* more reliably than
the routes an agent already has. This tool scores three arms on one gold set over one corpus, with
one top-k budget:

    A  rg_skill             BM25 over whole corpus file text, top-k files
    B  bm25_passage         passage-level BM25 from the existing SQLite FTS5 index, top-k passages
                            mapped to their documents
    C  exact_route_evidence ``hornlab_search.research.literature.query`` buckets in order
                            required -> contrary -> recommended -> historical

Arm C is the layer under test. Arms A and B are baselines: BM25 for A because raw query-term
frequency (the previous baseline) is biased by document length and is the wrong analogue of `rg`;
passage-level FTS5 BM25 for B because it is already in the repo and is the strongest lexical route
available without new infrastructure.

This is a retrieval benchmark, not a model benchmark: no model is called, no prose is graded, no
network, no GPU. The gold set was authored by an evaluator from the corpus itself (see
``tests/agent_bench/research_retrieval.yaml``), which removes the old "same author built the
registry and the answer key" defect but leaves evaluator judgement and a small sample behind it.

Splits: contract/regression cases, NOT a blind held-out set
-----------------------------------------------------------
Questions live in two split keys, ``development`` and ``validation_seen``. These are
contract/regression cases. They are NOT a blind held-out set: arm C was changed in response to
their failures, so no generalisation claim may be made from them. A fresh, frozen, blinded set is
required before any such claim. The layer was edited in response to failures on
``validation_seen`` and then re-measured on the same cases, so a number from that split is a
post-fix regression result, not evidence about unseen questions.

What is graded
--------------
Per arm and per question: hit@k, recall@k, precision@k, MRR, contrary_completeness,
scope_anchor_hit_at_k, abstention_correct, misleading (forbidden ids presented as answers),
misplaced_ids (required ids parked in contrary/historical), payload_bytes, payload_tokens_est
(bytes/4, an estimate) and query_call_ms. Aggregates are numerator/denominator pairs; a bare
percentage is never the whole story.

Scope correctness is NOT graded
-------------------------------
``scope_anchor_hit_at_k`` is anchor retrieval: did the arm surface the document that decides
applicability. It is NOT scope correctness -- grading whether the applicability judgement itself
was right needs a structured applicability verdict or human grading, and this tool provides
neither. Every ``scope_anchor`` in the gold file is also the sole required path of its case, so the
metric coincides with path hit@k by construction and must not be quoted as a scope measure. The
old ``expected_scope`` label was withdrawn from the gold file for the same reason; no replacement
scope metric is offered here.

Abstention (``abstention_correct``, arm C only)
-----------------------------------------------
A correct abstention needs BOTH halves: an explicit ``not_found`` / ``found: false`` signal AND no
answer record on the table. An answer record is a record in ``required``/``recommended`` that is
not labelled ADVISORY (the layer's own abstention marking) and is not a bare ``kind: doc`` pointer
carrying a ``relation``; records in ``contrary``/``historical`` must be advisory-labelled if they
appear at all. So ``found: true`` with an empty packet is a failure (it answered without evidence),
and ``found: false`` carrying unlabelled records is also a failure (it abstained while still
presenting retrieval as an answer). Lexical arms A and B are not scored here: they have no
abstention capability and grading them on silence would grade a capability they do not claim.

Id checks respect top-k and evidentiary role
--------------------------------------------
Ids are read in packet order (required -> contrary -> recommended -> historical), one id per
record, capped at the top-k id-bearing records -- the same budget the path ranking gets. A required
id counts only when it appears in ``required``/``recommended`` as a non-advisory record (a
resolved retrieval); if it appears only in ``contrary``/``historical`` it is ``misplaced``, which is
reported and does not count as a hit. A forbidden id is a leak only when it appears in
``required``/``recommended`` as a non-advisory record: the same id sitting in ``contrary`` is the
layer disclosing a counter-source, which is the intended behaviour, not a failure.

Cost is not comparable across arms
----------------------------------
``payload_bytes``/``payload_tokens_est`` are per-arm payload diagnostics, not a cross-arm reading
cost: arm A counts matched lines of whole files, arm B one passage body, arm C the serialised JSON
packet. ``query_call_ms`` also times unequal work -- arm A's tokenisation and index build happen
outside its timer, arm C's index work happens inside its query call -- so no latency ranking
between arms may be drawn from it. There is no latency gate, and one should not be added.

Failure semantics (exit 1): a declared gold path that does not exist; a ``validation_seen``
exact-identifier question whose required path the layer does not return; a required source id the
layer does not resolve in ``required``/``recommended`` on an identifier question (missing, or
misplaced into contrary/historical); a forbidden source id presented in an arm's
``required``/``recommended`` layer; an abstention question that fails either half of the abstention
contract above; a routine-UI question that returns any packet record (the route map requires an
empty packet there); or an arm that is unavailable although its prerequisites exist
(``--allow-unavailable`` downgrades only the last one, for a concurrent rewrite of the layer).
Lexical arms A and B are not failed for returning documents on the negative control -- they have no
abstention capability and grading them on silence would grade a capability they do not claim -- but
their behaviour is still reported (``negative_control_clean``), so the difference is visible rather
than hidden.

The import of ``literature`` is lazy and guarded: if a concurrent lane leaves the module broken, arm
C is reported ``unavailable`` with the exception text and arms A/B still run. Nothing here imports a
private ``_`` helper from the layer, and corpus bytes are read by this file itself.

Run::

    .venv\\Scripts\\python.exe tools/agent/research_retrieval_bench.py
    .venv\\Scripts\\python.exe tools/agent/research_retrieval_bench.py --json
    .venv\\Scripts\\python.exe tools/agent/research_retrieval_bench.py --split validation_seen
    .venv\\Scripts\\python.exe tools/agent/research_retrieval_bench.py --check-dates
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sqlite3
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
GOLD = REPO / "tests" / "agent_bench" / "research_retrieval.yaml"

#: Splits the tool knows. The first two belong to the 30-case regression gold set, the last two to
#: a frozen blind set (see tests/agent_bench/research_blind_v1.*). A split that the loaded file does
#: not declare is rejected, so ``--split pilot_unseen`` against the regression set cannot silently
#: score zero cases.
SPLIT_NAMES = ("development", "validation_seen", "pilot_unseen", "confirmatory")
SPLIT_CHOICES = ("all",) + SPLIT_NAMES

#: Frozen blind v1 pair from the evaluator handoff. The generic gate is a hash equality between the
#: paired qrels and the YAML; these pins additionally make an accidental edit of the v1 files loud
#: even if someone regenerates the qrels to match. A new blind version does not inherit these pins.
PINNED_BLIND_V1 = {
    "cases": "research_blind_v1.yaml",
    "yaml_sha256": "eda3176201cfa8f00dd7e5ea5e22499a4056dc145fd70311cf202fe4af61412f",
    "qrels_sha256": "4e28ea1229a306c1e9aaa5360ccf6091df9a7cad4917277043a1cd09a5749ea2",
}

#: Pre-declared provisional floors copied from the blind README. They are reported, never silently
#: changed, and never converted into a pass claim when the denominator is small.
BLIND_FLOORS = {
    "required_source_recall_at_5": 0.90,
    "applicability": 0.95,
}
#: Below this many cases a ratio is "consistent with" a floor, never a demonstration of it.
SMALL_DENOMINATOR = 10

ARMS = ("rg_skill", "bm25_passage", "exact_route_evidence")
LAYER_ARM = "exact_route_evidence"
BUCKETS = ("required", "contrary", "recommended", "historical")
#: Buckets whose records can present retrieval as an ANSWER; the other two are disclosure.
ANSWER_BUCKETS = ("required", "recommended")
NON_ANSWER_BUCKETS = ("contrary", "historical")
#: Most-answer-like first. When one id appears in several buckets, its role is the best of them.
BUCKET_ROLE_RANK = {"required": 0, "recommended": 1, "contrary": 2, "historical": 3}

#: Documents that ARE the source/claim layer rather than a document about it. A lexical arm that
#: returns one of these for a routine UI question has answered with the acoustic registry.
REGISTRY_PATHS = frozenset({
    "docs/knowledge/sources.yaml",
    "docs/knowledge/metrics.yaml",
    "docs/knowledge/vocabulary.yaml",
    "docs/knowledge/research_routes.yaml",
})
CLAIMS_PREFIX = "docs/knowledge/claims/"

CORPUS_ROOTS = ("docs/knowledge", "docs/research")
CORPUS_SUFFIXES = (".md", ".yaml", ".yml")

TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9._/-]*")
SPLIT_RE = re.compile(r"[^\w\.\-/]+")
#: Function words excluded from the rg-equivalent read cost: `rg` prints a line per matching term,
#: and counting lines that match only "that" or "does" would inflate the baseline's cost with text
#: no agent would grep for. BM25 ranking is unaffected (their idf is ~0).
MATCH_STOPWORDS = frozenset({
    "that", "this", "with", "from", "have", "does", "what", "which", "when", "where", "their",
    "there", "then", "than", "them", "they", "were", "will", "would", "could", "should", "must",
    "been", "being", "about", "into", "over", "under", "your", "also", "just", "only", "more",
    "most", "some", "such", "each", "both", "other", "same", "very", "much", "shall", "upon",
})
BM25_K1 = 1.2
BM25_B = 0.75


# --------------------------------------------------------------------------- helpers


def posix(path: Path | str) -> str:
    return str(path).replace("\\", "/")


def norm_path(value: str | Path) -> str:
    """Corpus-relative posix path: drop ``#L12`` fragments and display annotations.

    Some packet entries carry a human label after the path (``AGENTS.md ("The three silent
    killers")``); the ranked path is the part before it, so the harness scores the path the arm
    actually points at rather than the decoration.
    """
    text = posix(value).split("#", 1)[0].strip()
    if " (" in text and text.endswith(")"):
        text = text.split(" (", 1)[0].strip()
    return text


def read_text_safe(path: Path) -> str | None:
    """Read a UTF-8 text file, or return None. Replaces any private layer helper on purpose."""
    try:
        if not path.is_file():
            return None
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def tokens(text: str) -> list[str]:
    return TOKEN_RE.findall(str(text).lower())


def dedupe_keep_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        out.append(item)
    return out


# --------------------------------------------------------------------------- corpus / layer


def load_gold(path: Path = GOLD) -> dict:
    import yaml

    spec = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(spec, dict):
        raise SystemExit(f"gold file is not a mapping: {path}")
    return spec


def split_names(spec: dict) -> list[str]:
    """Splits actually declared by the loaded file, in canonical order."""
    return [name for name in SPLIT_NAMES if spec.get(name)]


def gold_cases(spec: dict, split: str = "all") -> list[dict]:
    present = split_names(spec)
    if split == "all":
        wanted = tuple(present)
    elif split in present:
        wanted = (split,)
    else:
        raise SystemExit(
            f"split {split!r} is not declared by this gold file; declared splits: "
            f"{', '.join(present) or '(none)'}"
        )
    cases: list[dict] = []
    for name in wanted:
        for case in spec.get(name) or []:
            item = dict(case)
            item["split"] = name
            cases.append(item)
    return cases


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def blind_qrels_path(cases_path: Path) -> Path:
    """Paired machine key for a blind set: ``<stem>.qrels.json`` beside the YAML."""
    return cases_path.with_name(cases_path.stem + ".qrels.json")


def is_blind_cases(cases_path: Path) -> bool:
    """A blind set is a ``*_v1`` case file (or any file with a paired qrels).

    The name test is the contract from the brief; the qrels test keeps a renamed copy honest. The
    default regression file matches neither and keeps its old code path.
    """
    if cases_path.resolve() == GOLD.resolve():
        return False
    if cases_path.stem.endswith("_v1"):
        return True
    return blind_qrels_path(cases_path).is_file()


def pilot_state_path(cases_path: Path) -> Path:
    """Durable pilot-run state beside the case file (never auto-cleared)."""
    return cases_path.with_name(cases_path.stem + ".runs.json")


def verify_blind_qrels(cases_path: Path) -> dict:
    """Load and verify the paired qrels. Hard-fail (SystemExit) on any mismatch.

    Two checks, both hard:
      1. ``qrels["source_cases_sha256"]`` must equal the current sha256 of the YAML. A regenerated
         qrels that matches a hand-edited YAML passes this check, so
      2. the v1 pair is additionally pinned by file hash. Editing either frozen file is loud even if
         the qrels is regenerated to match.
    """
    qrels_path = blind_qrels_path(cases_path)
    if not qrels_path.is_file():
        raise SystemExit(
            f"blind case file {cases_path.name} has no paired machine key at {qrels_path}; "
            "refusing to run a blind set without its qrels"
        )
    try:
        qrels = json.loads(qrels_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"cannot read blind qrels {qrels_path}: {exc}")
    if not isinstance(qrels, dict):
        raise SystemExit(f"blind qrels is not a mapping: {qrels_path}")

    actual_yaml = sha256_file(cases_path)
    declared = str(qrels.get("source_cases_sha256") or "")
    if declared != actual_yaml:
        raise SystemExit(
            "blind hash gate FAILED: qrels source_cases_sha256 does not match the case file.\n"
            f"  cases: {posix(cases_path)}\n"
            f"  qrels: {posix(qrels_path)}\n"
            f"  qrels says: {declared or '(missing)'}\n"
            f"  actual:     {actual_yaml}\n"
            "The case set was edited after its machine key was frozen. Re-author a new frozen "
            "version; do not regenerate the key to match an edit."
        )

    pin = PINNED_BLIND_V1
    if cases_path.name == pin["cases"]:
        actual_qrels = sha256_file(qrels_path)
        if actual_yaml != pin["yaml_sha256"] or actual_qrels != pin["qrels_sha256"]:
            raise SystemExit(
                "blind hash gate FAILED: the frozen v1 pair no longer matches its pinned hashes.\n"
                f"  cases sha256: {actual_yaml} (pinned {pin['yaml_sha256']})\n"
                f"  qrels sha256: {actual_qrels} (pinned {pin['qrels_sha256']})\n"
                "Restore the frozen files or publish a new versioned set."
            )

    qrels["_qrels_path"] = posix(qrels_path)
    qrels["_qrels_sha256"] = sha256_file(qrels_path)
    qrels["_cases_sha256"] = actual_yaml
    return qrels


def load_bench(cases_path: Path, split: str = "all") -> dict:
    """Load one benchmark file, verify a blind pair when present, and select its cases.

    Returns ``{spec, cases, blind, qrels, split}``. Raised ``SystemExit`` is the CLI's error path;
    the unit test calls this directly and asserts the refusal.
    """
    try:
        spec = load_gold(cases_path)
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001 - yaml/file errors
        raise SystemExit(f"cannot read case file {posix(cases_path)}: {type(exc).__name__}: {exc}")

    blind = is_blind_cases(cases_path)
    qrels = verify_blind_qrels(cases_path) if blind else None
    cases = gold_cases(spec, split)
    if not cases:
        raise SystemExit(f"no cases selected from {posix(cases_path)} for split={split!r}")
    if blind and qrels is not None:
        keyed = {str(c.get("id")) for c in qrels.get("cases") or []}
        selected = {str(c["id"]) for c in cases}
        unknown = sorted(selected - keyed)
        if unknown:
            raise SystemExit(
                f"blind qrels has no key for case id(s) in {posix(cases_path)}: {unknown}"
            )
    return {"spec": spec, "cases": cases, "blind": blind, "qrels": qrels, "split": split,
            "cases_path": posix(cases_path)}


def load_run_state(state_path: Path) -> dict:
    if not state_path.is_file():
        return {}
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        # A corrupt state file must NOT be treated as "never ran": that would silently re-open the
        # pilot. Fail closed instead.
        raise SystemExit(f"pilot state file is unreadable ({posix(state_path)}); refusing to guess")
    return data if isinstance(data, dict) else {}


def pilot_guard_reason(state: dict, split: str, acknowledge_tuned: bool) -> str | None:
    """Return a refusal message when a burned pilot is about to be re-run."""
    if split not in ("pilot_unseen", "all"):
        return None
    if not state.get("pilot_executed"):
        return None
    if acknowledge_tuned:
        return None
    runs = state.get("runs") or []
    last = (runs[-1] if runs else {}).get("at") or "unknown time"
    return (
        "pilot split was already executed (last run: "
        f"{last}). Re-running pilot_unseen as blind after a pilot run is not allowed: the split is "
        "burned if any tuning followed it. Pass --acknowledge-tuned to run it again for regression "
        "only; the result is not unseen-set evidence."
    )


def record_pilot_execution(state_path: Path, split: str, acknowledge_tuned: bool) -> dict:
    """Persist that the pilot started. Written before the cases run, never auto-cleared."""
    state = load_run_state(state_path)
    runs = list(state.get("runs") or [])
    runs.append({
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "split": split,
        "acknowledged_tuned": bool(acknowledge_tuned),
    })
    state.update({
        "schema": "hornfab-research-retrieval-blind-runs-v1",
        "pilot_executed": True,
        "note": (
            "Durable pilot-run marker. It is never cleared automatically. If any implementation "
            "tuning followed a pilot run, that split is burned as blind evidence; --acknowledge-tuned "
            "only permits a regression re-run."
        ),
        "runs": runs,
    })
    state_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = state_path.with_suffix(state_path.suffix + ".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(state_path)
    return state


def load_layer():
    """Import the public literature API. Returns ``(module_or_None, error_or_None)``.

    The import is deliberately lazy and guarded: a concurrent lane may be rewriting
    ``literature.py`` while this benchmark runs, and a broken layer must degrade the *arm*, not the
    harness.
    """
    try:
        from hornlab_search.research import literature as layer  # noqa: WPS433 (lazy on purpose)
    except Exception as exc:  # noqa: BLE001 - any import failure means "arm unavailable"
        return None, f"import hornlab_search.research.literature failed: {type(exc).__name__}: {exc}"
    return layer, None


def corpus_files(root: Path, layer) -> tuple[list[str], str]:
    """Corpus file list. Uses the public API when available, else the documented roots."""
    reason = "layer unavailable"
    if layer is not None:
        try:
            files, _excludes = layer.corpus_files(root)
            return sorted(files), "layer.corpus_files"
        except Exception as exc:  # noqa: BLE001
            reason = f"layer.corpus_files raised {type(exc).__name__}: {exc}"
    files = []
    for base in CORPUS_ROOTS:
        bdir = root / base
        if not bdir.is_dir():
            continue
        for path in sorted(bdir.rglob("*")):
            if path.is_file() and path.suffix.lower() in CORPUS_SUFFIXES:
                files.append(posix(path.relative_to(root)))
    return sorted(files), f"{reason}; walked CORPUS_ROOTS directly"


# --------------------------------------------------------------------------- arm A: BM25 files


class FileBM25:
    """BM25 over whole file text. k1=1.2, b=0.75 (Robertson/Sparck-Jones defaults)."""

    def __init__(self, root: Path, files: list[str]):
        self.root = root
        self.files = files
        self.tf: dict[str, Counter] = {}
        self.dl: dict[str, int] = {}
        self.df: Counter = Counter()
        for rel in files:
            text = read_text_safe(root / rel)
            if text is None:
                continue
            counts = Counter(tokens(text))
            self.tf[rel] = counts
            self.dl[rel] = sum(counts.values())
            for term in counts:
                self.df[term] += 1
        self.n = len(self.tf)
        self.avgdl = (sum(self.dl.values()) / self.n) if self.n else 0.0
        self.files = sorted(self.tf)

    def score(self, rel: str, qterms: list[str]) -> float:
        counts = self.tf.get(rel)
        if not counts:
            return 0.0
        dl = self.dl[rel] or 1
        total = 0.0
        for term in set(qterms):
            tf = counts.get(term)
            if not tf:
                continue
            df = self.df.get(term, 0)
            idf = math.log(1.0 + (self.n - df + 0.5) / (df + 0.5))
            denom = tf + BM25_K1 * (1.0 - BM25_B + BM25_B * dl / (self.avgdl or 1.0))
            total += idf * (tf * (BM25_K1 + 1.0)) / denom
        return total

    def rank(self, query: str, k: int) -> list[tuple[str, float]]:
        qterms = tokens(query)
        scored = [(rel, self.score(rel, qterms)) for rel in self.files]
        scored = [pair for pair in scored if pair[1] > 0.0]
        scored.sort(key=lambda pair: (-pair[1], pair[0]))
        return scored[:k]


def matched_line_bytes(root: Path, rel: str, qterms: list[str]) -> int:
    """Bytes of the lines a `rg` call would print for this query (arm A's payload diagnostic)."""
    text = read_text_safe(root / rel)
    if not text:
        return 0
    needles = [t for t in set(qterms) if len(t) >= 4 and t not in MATCH_STOPWORDS]
    if not needles:
        return 0
    total = 0
    for line in text.splitlines():
        low = line.lower()
        if any(t in low for t in needles):
            total += len(line.encode("utf-8", errors="replace")) + 1
    return total


def run_rg_skill(index: FileBM25, query: str, k: int) -> dict:
    started = time.perf_counter()
    ranked = index.rank(query, k)
    qterms = tokens(query)
    paths = [rel for rel, _score in ranked]
    payload_bytes = sum(matched_line_bytes(index.root, rel, qterms) for rel in paths)
    full_bytes = 0
    for rel in paths:
        try:
            full_bytes += (index.root / rel).stat().st_size
        except OSError:
            pass
    return {
        "status": "ok",
        "paths": paths,
        "scores": [round(score, 4) for _rel, score in ranked],
        "ids": None,
        "required_ids": None,
        "payload_bytes": payload_bytes,
        "payload_bytes_full_documents": full_bytes,
        "signals": {},
        "query_call_ms": (time.perf_counter() - started) * 1000.0,
    }


# --------------------------------------------------------------------------- arm B: FTS5


def find_index_db(root: Path) -> Path | None:
    """Newest literature index under ``cache/research_index`` (found independently of the layer)."""
    candidates = sorted(
        (root / "cache" / "research_index").glob("*.sqlite"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return candidates[0] if candidates else None


def probe_arm_b(db: Path | None) -> dict:
    """Report whether arm B's prerequisites exist, without running a query."""
    if db is None:
        return {"measurable": False, "reason": "no SQLite index under cache/research_index"}
    try:
        conn = sqlite3.connect(f"file:{posix(db)}?mode=ro", uri=True)
        try:
            names = {row[0] for row in conn.execute("select name from sqlite_master where type='table'")}
            if "passages_fts" not in names:
                return {"measurable": False, "reason": f"{db.name} has no passages_fts table"}
            count = conn.execute("select count(*) from passages_fts").fetchone()[0]
        finally:
            conn.close()
    except sqlite3.Error as exc:
        return {"measurable": False, "reason": f"{db.name} unreadable: {exc}"}
    if not count:
        return {"measurable": False, "reason": f"{db.name} passages_fts is empty"}
    return {"measurable": True, "db": posix(db.relative_to(REPO)), "passages": int(count)}


def run_bm25_passage(db: Path | None, query: str, k: int) -> dict:
    started = time.perf_counter()
    if db is None:
        return {"status": "unavailable", "reason": "no SQLite index under cache/research_index"}
    terms = [t for t in SPLIT_RE.split(query) if len(t) >= 3][:12]
    if not terms:
        return {"status": "unavailable", "reason": "query has no searchable term"}
    match = " OR ".join('"' + t.replace('"', '""') + '"' for t in terms)
    try:
        conn = sqlite3.connect(f"file:{posix(db)}?mode=ro", uri=True)
        try:
            rows = conn.execute(
                "select path, line, section, body, bm25(passages_fts) as score "
                "from passages_fts where passages_fts match ? order by score limit ?",
                (match, max(k * 6, 24)),
            ).fetchall()
        finally:
            conn.close()
    except sqlite3.Error as exc:
        return {"status": "unavailable", "reason": f"FTS5 query failed: {exc}"}
    paths: list[str] = []
    payload_bytes = 0
    for path, _line, _section, body, _score in rows:
        rel = norm_path(path)
        if rel in paths:
            continue
        if len(paths) >= k:
            break
        paths.append(rel)
        payload_bytes += len(str(body).encode("utf-8", errors="replace"))
    return {
        "status": "ok",
        "paths": paths,
        "ids": None,
        "required_ids": None,
        "payload_bytes": payload_bytes,
        "payload_bytes_full_documents": None,
        "signals": {"passages": len(rows)},
        "query_call_ms": (time.perf_counter() - started) * 1000.0,
    }


# --------------------------------------------------------------------------- arm C: the layer


def classify_record(bucket: str, hit: dict) -> dict:
    """One packet record with the evidentiary role the harness grades it by.

    ``advisory`` is the layer's own abstention marking (``advisory: true`` on the record, or a
    ``why`` string that starts with ``ADVISORY``). ``relation`` is the one-hop pointer tag that a
    bare ``kind: doc`` record carries (``references`` / ``contradicts``); such a record has no id
    and no passage body, so it points at a document rather than answering with one.
    """
    why = str(hit.get("why") or "")
    path = hit.get("path")
    return {
        "bucket": bucket,
        "kind": hit.get("kind"),
        "id": str(hit["id"]) if hit.get("id") else None,
        "path": norm_path(path) if path else None,
        "refs": [norm_path(ref) for ref in hit.get("dossier_refs") or []],
        "advisory": bool(hit.get("advisory")) or why.startswith("ADVISORY"),
        "relation": hit.get("relation"),
    }


def is_answer_record(rec: dict) -> bool:
    """Does this record present retrieved evidence as an ANSWER?

    Only ``required``/``recommended`` can answer. Inside those buckets a record is not an answer
    when it is advisory-labelled (the layer saying "this did not resolve") or when it is a bare
    document pointer (``kind: doc`` with a ``relation`` and no id), which is navigation around a
    record, not the record itself.
    """
    if rec["bucket"] not in ANSWER_BUCKETS:
        return False
    if rec["advisory"]:
        return False
    return not (rec["kind"] == "doc" and bool(rec["relation"]) and not rec["id"])


def is_unlabelled_nonanswer(rec: dict) -> bool:
    """A contrary/historical record with no advisory label: disclosure used as an answer."""
    return rec["bucket"] in NON_ANSWER_BUCKETS and not rec["advisory"]


def run_exact_route(layer, query: str, k: int, db: Path | None = None) -> dict:
    started = time.perf_counter()
    if layer is None:
        return {"status": "unavailable", "reason": "literature import failed"}
    try:
        if db is None:
            result = layer.query(query, root=REPO, limit=k)
        else:
            result = layer.query(query, root=REPO, limit=k, db=db)
    except Exception as exc:  # noqa: BLE001 - a broken layer must not crash the harness
        return {"status": "unavailable",
                "reason": f"literature.query raised {type(exc).__name__}: {exc}"}
    if not isinstance(result, dict):
        return {"status": "unavailable", "reason": "literature.query returned a non-mapping"}

    records: list[dict] = []
    paths: list[str] = []
    for bucket in BUCKETS:
        for hit in result.get(bucket) or []:
            if not isinstance(hit, dict):
                continue
            if hit.get("kind") == "code":
                continue  # a symbol to open, not a retrieved document
            rec = classify_record(bucket, hit)
            records.append(rec)
            if rec["path"]:
                paths.append(rec["path"])
            paths.extend(rec["refs"])

    # --- id layer: packet order, one id per record, capped at the top-k id-bearing records. The
    # cap is the same budget the path ranking gets; without it an id parked deep in a later bucket
    # would satisfy a required-id check that the arm never actually placed in the top-k.
    id_records = [rec for rec in records if rec["id"]][:k]
    seen: set[str] = set()
    ids: list[str] = []
    for rec in id_records:
        if rec["id"] not in seen:
            seen.add(rec["id"])
            ids.append(rec["id"])
    # The role of an id is the best role it holds in the ranked window (required beats recommended
    # beats contrary beats historical), so an id listed in both `required` and `contrary` is still
    # a resolved retrieval.
    id_buckets: dict[str, str] = {}
    for rec in id_records:
        prev = id_buckets.get(rec["id"])
        if prev is None or BUCKET_ROLE_RANK[rec["bucket"]] < BUCKET_ROLE_RANK[prev]:
            id_buckets[rec["id"]] = rec["bucket"]
    answer_ids = dedupe_keep_order([rec["id"] for rec in id_records if is_answer_record(rec)])
    contrary_ids = dedupe_keep_order(
        [rec["id"] for rec in id_records if rec["bucket"] == "contrary"])
    historical_ids = dedupe_keep_order(
        [rec["id"] for rec in id_records if rec["bucket"] == "historical"])
    required_ids = dedupe_keep_order(
        [rec["id"] for rec in id_records if rec["bucket"] == "required"])

    route = result.get("route") or {}
    try:
        packet_bytes = len(json.dumps(result, ensure_ascii=False).encode("utf-8"))
    except (TypeError, ValueError):
        packet_bytes = 0

    bucket_counts = {bucket: sum(1 for rec in records if rec["bucket"] == bucket)
                     for bucket in BUCKETS}
    return {
        "status": "ok",
        "paths": dedupe_keep_order(paths),
        "ids": ids,
        "id_buckets": id_buckets,
        "answer_ids": answer_ids,
        "required_ids": required_ids,
        "contrary_ids": contrary_ids,
        "historical_ids": historical_ids,
        "payload_bytes": packet_bytes,
        "payload_bytes_full_documents": None,
        "signals": {
            # A packet that omits `found` says nothing; that is NOT an abstention signal, so the
            # key is kept None rather than flattened to False. Only an explicit `found: false` (or
            # a not_found block) counts as the first half of a correct abstention.
            "found": bool(result["found"]) if "found" in result else None,
            "not_found_block": bool(result.get("not_found")),
            "exact_status": result.get("exact_status"),
            "n_records": len(records),
            "n_answer_records": sum(1 for rec in records if is_answer_record(rec)),
            "n_unlabelled_nonanswer_records": sum(
                1 for rec in records if is_unlabelled_nonanswer(rec)),
            "n_advisory_records": sum(1 for rec in records if rec["advisory"]),
            "bucket_counts": bucket_counts,
            "warnings": [str(w) for w in result.get("warnings") or []],
            "route_id": route.get("id"),
            "route_coverage": route.get("coverage"),
            "route_coverage_note": route.get("coverage_note"),
            "missing": [m.get("id") for m in result.get("missing") or [] if isinstance(m, dict)],
            "elapsed_ms_reported": result.get("elapsed_ms"),
        },
        "query_call_ms": (time.perf_counter() - started) * 1000.0,
    }


# --------------------------------------------------------------------------- scoring


def score_paths(required: list[str], returned: list[str]) -> dict:
    """Path-level metrics for one question. ``recall`` is None when nothing is required."""
    want = dedupe_keep_order([norm_path(p) for p in required])
    got = dedupe_keep_order([norm_path(p) for p in returned])
    want_set = set(want)
    matched = [p for p in got if p in want_set]
    hit = bool(matched)
    recall = (len(matched) / len(want)) if want else None
    if want:
        precision = (len(matched) / len(got)) if got else 0.0
    else:
        precision = None
    mrr = 0.0
    if want:
        for rank, path in enumerate(got, 1):
            if path in want_set:
                mrr = 1.0 / rank
                break
    return {
        "hit": hit,
        "recall": recall,
        "precision": precision,
        "mrr": mrr,
        "n_required": len(want),
        "n_returned": len(got),
        "n_matched": len(matched),
    }


def acoustic_source_returned(arm_out: dict) -> bool:
    """Did this arm answer with a source/claim record (or the registry that holds them)?"""
    if arm_out.get("ids"):
        return True
    for path in arm_out.get("paths") or []:
        if path in REGISTRY_PATHS or path.startswith(CLAIMS_PREFIX):
            return True
    return False


def out_of_corpus_signal(arm_out: dict) -> bool:
    """Did the arm say the decisive evidence is outside the index?"""
    warnings = (arm_out.get("signals") or {}).get("warnings") or []
    if any("OUTSIDE this index" in w for w in warnings):
        return True
    return not (arm_out.get("paths") or [])


def gap_signal(arm_out: dict) -> bool:
    """Did the layer expose that its coverage is partial/uncovered rather than answering?"""
    signals = arm_out.get("signals") or {}
    warnings = signals.get("warnings") or []
    if any("UNCOVERED" in w or "OUTSIDE this index" in w for w in warnings):
        return True
    if signals.get("missing"):
        return True
    coverage = signals.get("route_coverage")
    note = signals.get("route_coverage_note")
    return coverage in ("partial", "uncovered") and bool(note)


def evaluate_case(case: dict, arm_outputs: dict, k: int) -> dict:
    """Score one gold question for every arm. Pure function of the arm outputs."""
    required = [norm_path(p) for p in case.get("required_paths") or []]
    required_contrary = [str(i) for i in case.get("required_contrary_ids") or []]
    forbidden = [str(i) for i in case.get("forbidden_source_ids") or []]
    pair = [str(i) for i in case.get("duplicate_pair") or []]
    category = case.get("category")
    scope_anchor = case.get("scope_anchor")

    row = {
        "id": case["id"],
        "split": case.get("split"),
        "category": category,
        "scope_anchor": scope_anchor,
        "expect_out_of_corpus": bool(case.get("expect_out_of_corpus")),
        "expected_gap": case.get("expected_gap"),
        "required_paths": required,
        "arms": {},
    }

    for arm in ARMS:
        out = arm_outputs[arm]
        if out.get("status") != "ok":
            row["arms"][arm] = {"status": out.get("status"), "reason": out.get("reason")}
            continue

        paths = list(out.get("paths") or [])[:k]
        ids = out.get("ids")
        base = score_paths(required, paths)
        entry = {
            "status": "ok",
            "top_k": paths,
            "ids": ids if ids is not None else None,
            "id_buckets": out.get("id_buckets") if ids is not None else None,
            "answer_ids": out.get("answer_ids") if ids is not None else None,
            "hit": base["hit"],
            "recall": base["recall"],
            "precision": base["precision"],
            "mrr": base["mrr"],
            "n_required": base["n_required"],
            "n_returned": base["n_returned"],
            "n_matched": base["n_matched"],
            "payload_bytes": out.get("payload_bytes"),
            "payload_bytes_full_documents": out.get("payload_bytes_full_documents"),
            "payload_tokens_est": (int(round((out.get("payload_bytes") or 0) / 4.0))),
            "query_call_ms": round(out.get("query_call_ms") or 0.0, 3),
        }

        if required_contrary:
            if ids is None:
                entry["contrary_completeness"] = None
            else:
                have = set(ids)
                entry["contrary_completeness"] = sum(1 for i in required_contrary if i in have) / len(required_contrary)
        else:
            entry["contrary_completeness"] = None

        # Anchor retrieval, NOT scope correctness: see the header. Every anchor in the gold file is
        # also the case's sole required path, so this coincides with path hit@k by construction.
        if scope_anchor:
            entry["scope_anchor_hit_at_k"] = norm_path(scope_anchor) in paths
        else:
            entry["scope_anchor_hit_at_k"] = None

        # A forbidden id is a leak only where the arm presents it as an answer. The same id in
        # contrary/historical is the layer disclosing a counter-source, not a leak.
        if forbidden:
            if ids is None:
                entry["misleading"] = None
            else:
                entry["misleading"] = bool(set(forbidden) & set(out.get("answer_ids") or []))
        else:
            entry["misleading"] = None

        # Required ids: only a non-advisory required/recommended record resolves one. An id parked
        # in contrary/historical is `misplaced` (reported, never a hit); anything else is missing.
        required_ids = [str(i) for i in case.get("required_source_ids") or []]
        entry["n_required_ids"] = len(required_ids)
        if ids is None:
            entry["misplaced_ids"] = None
            entry["missing_required_ids"] = None
        else:
            answer = set(out.get("answer_ids") or [])
            nonanswer = set(out.get("contrary_ids") or []) | set(out.get("historical_ids") or [])
            entry["misplaced_ids"] = [i for i in required_ids
                                      if i not in answer and i in nonanswer]
            entry["missing_required_ids"] = [i for i in required_ids
                                             if i not in answer and i not in nonanswer]

        if category == "unknown_identifier":
            signals = out.get("signals") or {}
            if ids is None:
                entry["abstention_correct"] = None
                entry["confident_packet"] = None
                entry["packet_records"] = None
                entry["abstention_explicit"] = None
                entry["abstention_answer_records"] = None
                entry["abstention_stray_records"] = None
            else:
                # BOTH halves are required: an explicit not_found/found:false signal AND no answer
                # record on the table. Either half alone is a failure (header, "Abstention").
                explicit = (signals.get("found") is False
                            or bool(signals.get("not_found_block")))
                answers = int(signals.get("n_answer_records") or 0)
                stray = int(signals.get("n_unlabelled_nonanswer_records") or 0)
                entry["abstention_correct"] = bool(explicit and not answers and not stray)
                entry["abstention_explicit"] = bool(explicit)
                entry["abstention_answer_records"] = answers
                entry["abstention_stray_records"] = stray
                entry["confident_packet"] = bool(signals.get("found")) and answers > 0
                entry["packet_records"] = signals.get("n_records")
        else:
            entry["abstention_correct"] = None
            entry["confident_packet"] = None
            entry["packet_records"] = None
            entry["abstention_explicit"] = None
            entry["abstention_answer_records"] = None
            entry["abstention_stray_records"] = None

        if category == "irrelevant_ui":
            src = acoustic_source_returned(out)
            entry["acoustic_source_returned"] = src
            entry["packet_records"] = (
                (out.get("signals") or {}).get("n_records") if ids is not None else None)
            # The route map says this route must return an EMPTY packet. For the layer, any record
            # is a regression; for a lexical ranker only a registry/claims document counts, because
            # a ranker cannot return an empty list by design.
            entry["negative_control_clean"] = bool(
                not src and not (entry["packet_records"] or 0))
        else:
            entry["acoustic_source_returned"] = None
            entry["negative_control_clean"] = None

        if pair:
            if ids is None:
                entry["duplicate_discipline"] = None
            else:
                counted = len(set(pair) & set(out.get("required_ids") or []))
                entry["duplicate_discipline"] = counted <= int(case.get("max_independent_from_pair", 1))
        else:
            entry["duplicate_discipline"] = None

        if case.get("expect_out_of_corpus"):
            entry["out_of_corpus_correct"] = out_of_corpus_signal(out)
        else:
            entry["out_of_corpus_correct"] = None

        if case.get("expected_gap"):
            entry["gap_reported"] = gap_signal(out) if ids is not None else None
        else:
            entry["gap_reported"] = None

        row["arms"][arm] = entry
    return row


def _pair(acc: dict, key: str, numerator: float, denominator: float) -> None:
    slot = acc.setdefault(key, [0.0, 0])
    slot[0] += numerator
    slot[1] += denominator


def aggregate(rows: list[dict], arms=ARMS) -> dict:
    """Per-arm aggregate with explicit numerators/denominators (never a bare percentage)."""
    out: dict[str, dict] = {}
    for arm in arms:
        acc: dict = {
            "statuses": Counter(),
            "hit_at_k": [0.0, 0],
            "recall_at_k": [0.0, 0],
            "precision_at_k": [0.0, 0],
            "mrr": [0.0, 0],
            "contrary_completeness": [0.0, 0],
            "scope_anchor_hit_at_k": [0.0, 0],
            "abstention_correct": [0.0, 0],
            "misleading": [0.0, 0],
            "misplaced_ids": [0.0, 0],
            "duplicate_discipline": [0.0, 0],
            "negative_control_clean": [0.0, 0],
            "out_of_corpus_correct": [0.0, 0],
            "gap_reported": [0.0, 0],
            "payload_bytes": 0,
            "payload_bytes_full_documents": 0,
            "query_call_ms": 0.0,
        }
        for row in rows:
            entry = row["arms"].get(arm) or {}
            status = entry.get("status", "unavailable")
            acc["statuses"][status] += 1
            if status != "ok":
                continue
            acc["payload_bytes"] += int(entry.get("payload_bytes") or 0)
            acc["payload_bytes_full_documents"] += int(
                entry.get("payload_bytes_full_documents") or 0)
            acc["query_call_ms"] += float(entry.get("query_call_ms") or 0.0)

            if row["required_paths"]:
                _pair(acc, "hit_at_k", 1.0 if entry.get("hit") else 0.0, 1.0)
                _pair(acc, "recall_at_k", entry.get("n_matched") or 0, entry.get("n_required") or 0)
                if entry.get("n_returned"):
                    _pair(acc, "precision_at_k", entry.get("n_matched") or 0, entry.get("n_returned") or 0)
                _pair(acc, "mrr", entry.get("mrr") or 0.0, 1.0)

            for key in ("contrary_completeness", "scope_anchor_hit_at_k", "abstention_correct",
                        "misleading", "duplicate_discipline", "gap_reported"):
                value = entry.get(key)
                if value is None:
                    continue
                if key == "contrary_completeness":
                    _pair(acc, key, float(value), 1.0)
                else:
                    _pair(acc, key, 1.0 if value else 0.0, 1.0)

            # misplaced ids are counted per id, against the ids the gold file actually required, so
            # the ratio reads "of the required ids the arm was asked for, how many it parked in
            # contrary/historical instead of resolving them".
            if entry.get("misplaced_ids") is not None:
                _pair(acc, "misplaced_ids", float(len(entry["misplaced_ids"])),
                      float(entry.get("n_required_ids") or 0))

            if entry.get("negative_control_clean") is not None:
                _pair(acc, "negative_control_clean",
                      1.0 if entry["negative_control_clean"] else 0.0, 1.0)
            if entry.get("out_of_corpus_correct") is not None:
                _pair(acc, "out_of_corpus_correct",
                      1.0 if entry["out_of_corpus_correct"] else 0.0, 1.0)

        rendered: dict = {"statuses": dict(acc["statuses"])}
        for key, value in acc.items():
            if key == "statuses" or not isinstance(value, list):
                continue
            num, den = value
            rendered[key] = {
                "numerator": round(num, 4) if isinstance(num, float) else num,
                "denominator": den,
                "ratio": round(num / den, 4) if den else None,
            }
        rendered["payload_bytes_total"] = acc["payload_bytes"]
        rendered["payload_bytes_full_documents_total"] = acc["payload_bytes_full_documents"]
        rendered["payload_tokens_est_total"] = int(round(acc["payload_bytes"] / 4.0))
        rendered["query_call_ms_total"] = round(acc["query_call_ms"], 3)
        rendered["query_call_ms_mean"] = round(
            acc["query_call_ms"] / max(acc["statuses"].get("ok", 0), 1), 3)
        out[arm] = rendered
    return out


def wilson_interval(numerator: float, denominator: float, z: float = 1.96) -> dict | None:
    """Wilson score 95 % interval for a binomial proportion. None when denominator is 0."""
    if not denominator:
        return None
    p = float(numerator) / float(denominator)
    denom = 1.0 + z * z / denominator
    centre = (p + z * z / (2.0 * denominator)) / denom
    half = (z * math.sqrt(p * (1.0 - p) / denominator
                          + z * z / (4.0 * denominator * denominator)) / denom)
    return {
        "low": round(max(0.0, centre - half), 4),
        "high": round(min(1.0, centre + half), 4),
        "z": z,
    }


def per_case_failures(cases: list[dict], rows: list[dict]) -> list[dict]:
    """Every non-aggregate miss, one record per case/arm/evidence class.

    This exists so a failure can never be visible only as a ratio: each record names the case, the
    split, the category, the arm, the reason and the evidence class the key was testing.
    """
    out: list[dict] = []
    by_id = {row["id"]: row for row in rows}
    for case in cases:
        row = by_id.get(case["id"])
        if row is None:
            out.append({
                "case_id": case["id"], "split": case.get("split"),
                "category": case.get("category"), "arm": None,
                "reason": "case_not_scored", "evidence_class": "case",
                "detail": "no row produced for this case",
            })
            continue
        required = row.get("required_paths") or []
        for arm in ARMS:
            entry = row["arms"].get(arm) or {}
            base = {
                "case_id": row["id"], "split": row.get("split"),
                "category": row.get("category"), "arm": arm,
            }
            if entry.get("status") != "ok":
                out.append({**base, "reason": "arm_unavailable",
                            "evidence_class": "arm",
                            "detail": entry.get("reason") or entry.get("status")})
                continue
            if required:
                got = set(entry.get("top_k") or [])
                missing = [p for p in required if p not in got]
                if missing:
                    out.append({**base, "reason": "missing_path",
                                "evidence_class": "required_path", "detail": missing})
            if entry.get("misplaced_ids"):
                out.append({**base, "reason": "misplaced_required_id",
                            "evidence_class": "required_source_id",
                            "detail": entry["misplaced_ids"]})
            if entry.get("missing_required_ids"):
                out.append({**base, "reason": "missing_required_id",
                            "evidence_class": "required_source_id",
                            "detail": entry["missing_required_ids"]})
            if entry.get("contrary_completeness") is not None \
                    and entry["contrary_completeness"] < 1.0:
                out.append({**base, "reason": "missing_contrary_id",
                            "evidence_class": "required_contrary_id",
                            "detail": {"completeness": entry["contrary_completeness"]}})
            if entry.get("misleading"):
                out.append({**base, "reason": "forbidden_id_presented",
                            "evidence_class": "forbidden_source_id",
                            "detail": "a declared forbidden id was presented as an answer"})
            if entry.get("abstention_correct") is False:
                out.append({**base, "reason": "abstention_contract_failed",
                            "evidence_class": "abstention",
                            "detail": {
                                "explicit": entry.get("abstention_explicit"),
                                "answer_records": entry.get("abstention_answer_records"),
                                "stray_records": entry.get("abstention_stray_records"),
                            }})
            if entry.get("negative_control_clean") is False:
                out.append({**base, "reason": "negative_control_dirty",
                            "evidence_class": "negative_control",
                            "detail": entry.get("top_k")})
            if entry.get("out_of_corpus_correct") is False:
                out.append({**base, "reason": "out_of_corpus_not_flagged",
                            "evidence_class": "out_of_corpus",
                            "detail": entry.get("top_k")})
            if entry.get("gap_reported") is False:
                out.append({**base, "reason": "gap_not_reported",
                            "evidence_class": "expected_gap",
                            "detail": row.get("expected_gap")})
    return out


def required_source_recall(cases: list[dict], rows: list[dict]) -> dict:
    """Per-id recall for the layer arm over cases that declare ``required_source_ids``."""
    by_id = {row["id"]: row for row in rows}
    num = 0
    den = 0
    detail: list[dict] = []
    for case in cases:
        required = [str(i) for i in case.get("required_source_ids") or []]
        if not required:
            continue
        row = by_id.get(case["id"])
        entry = (row or {}).get("arms", {}).get(LAYER_ARM) or {}
        if entry.get("status") != "ok":
            detail.append({"case_id": case["id"], "resolved": 0, "required": len(required),
                           "reason": "arm unavailable"})
            den += len(required)
            continue
        answer = set(entry.get("answer_ids") or [])
        resolved = [i for i in required if i in answer]
        num += len(resolved)
        den += len(required)
        if len(resolved) != len(required):
            detail.append({"case_id": case["id"], "resolved": len(resolved),
                           "required": len(required),
                           "missing": [i for i in required if i not in answer]})
    return {"numerator": num, "denominator": den,
            "ratio": (num / den) if den else None,
            "wilson95": wilson_interval(num, den),
            "cases": detail}


def blind_report(cases: list[dict], rows: list[dict], agg: dict) -> dict:
    """Blind-only thresholds, Wilson intervals and small-denominator guards."""
    src = required_source_recall(cases, rows)
    abst = agg.get(LAYER_ARM, {}).get("abstention_correct") or {}
    human = [c for c in cases if c.get("adjudication") == "human"]
    leaks = agg.get(LAYER_ARM, {}).get("misleading") or {}
    small = src["denominator"] < SMALL_DENOMINATOR
    meets = (src["ratio"] is not None
             and src["ratio"] >= BLIND_FLOORS["required_source_recall_at_5"]
             and not (leaks.get("numerator") or 0))
    if src["denominator"] == 0:
        claim = "no claim: no required-source cases"
    elif small:
        claim = ("no pass claim: denominator below "
                 f"{SMALL_DENOMINATOR} (consistent with the floor, not demonstrated)")
    elif meets:
        claim = "consistent with the predeclared floor at this denominator"
    else:
        claim = "below the predeclared floor"
    return {
        "floors_provisional": dict(BLIND_FLOORS),
        "small_denominator_rule": (
            f"no pass claim when a denominator is below {SMALL_DENOMINATOR}; report "
            "numerator/denominator with the Wilson interval, never a bare percentage"),
        "required_source_recall_at_5": src,
        "abstention_correct": {
            "numerator": abst.get("numerator"),
            "denominator": abst.get("denominator"),
            "ratio": abst.get("ratio"),
            "wilson95": wilson_interval(abst.get("numerator") or 0,
                                        abst.get("denominator") or 0),
        },
        "applicability": {
            "scored": False,
            "reason": "applicability/forbidden-conclusion cases are human-adjudicated and are not "
                      "mechanically graded by this harness",
            "human_adjudicated_cases": len(human),
            "floor_provisional": BLIND_FLOORS["applicability"],
        },
        "leaks": {"numerator": leaks.get("numerator"), "denominator": leaks.get("denominator")},
        "pass_claim": claim,
    }


def attach_wilson(agg: dict) -> dict:
    """Add Wilson 95 % intervals to the rate cells a blind report quotes."""
    for arm in ARMS:
        for key in ("recall_at_k", "abstention_correct", "hit_at_k"):
            cell = agg.get(arm, {}).get(key)
            if not isinstance(cell, dict):
                continue
            cell["wilson95"] = wilson_interval(cell.get("numerator") or 0,
                                               cell.get("denominator") or 0)
    return agg


# --------------------------------------------------------------------------- failure semantics


def gold_path_errors(cases: list[dict]) -> list[str]:
    """Every declared path must exist. A fabricated gold key must fail loudly."""
    bad: list[str] = []
    for case in cases:
        for key in ("required_paths", "required_evidence"):
            for rel in case.get(key) or []:
                target = REPO / norm_path(rel)
                if not target.exists():
                    bad.append(f"{case['id']}: {key} entry does not exist: {rel}")
    for row in (case for case in cases if case.get("scope_anchor")):
        if not (REPO / norm_path(row["scope_anchor"])).is_file():
            bad.append(f"{row['id']}: scope_anchor does not exist: {row['scope_anchor']}")
    return bad


def check_dates(spec: dict, cases: list[dict]) -> list[str]:
    """Re-verify the recorded commit dates of every required path against git."""
    import subprocess

    table = {norm_path(k): v for k, v in (spec.get("path_commits") or {}).items()}
    ceiling = str(spec.get("path_date_ceiling") or "2026-11-30")
    problems: list[str] = []
    seen: set[str] = set()
    for case in cases:
        for rel in case.get("required_paths") or []:
            path = norm_path(rel)
            if path in seen:
                continue
            seen.add(path)
            recorded = table.get(path)
            if not recorded:
                problems.append(f"{path}: no recorded commit date in path_commits")
                continue
            try:
                proc = subprocess.run(
                    ["git", "log", "-1", "--format=%ad", "--date=short", "--", path],
                    cwd=str(REPO), capture_output=True, text=True, encoding="utf-8",
                    errors="replace", timeout=30,
                )
            except (OSError, subprocess.SubprocessError) as exc:
                problems.append(f"{path}: git log failed: {exc}")
                continue
            actual = (proc.stdout or "").strip().splitlines()
            actual_date = actual[0] if actual else ""
            if not actual_date:
                problems.append(f"{path}: no commit found (untracked) but it is a gold key")
                continue
            if actual_date > ceiling:
                problems.append(f"{path}: last commit {actual_date} is after {ceiling}")
            if actual_date != recorded:
                problems.append(
                    f"{path}: recorded {recorded} but git says {actual_date} (update the table)")
    return problems


def failures(cases: list[dict], rows: list[dict], arm_health: dict, allow_unavailable: bool = False,
             layer_index: dict | None = None) -> list[str]:
    reasons: list[str] = list(gold_path_errors(cases))
    structural: list[str] = []
    degraded = bool(layer_index) and layer_index.get("state") not in (None, "ok")

    by_id = {row["id"]: row for row in rows}
    case_by_id = {case["id"]: case for case in cases}

    if not allow_unavailable:
        for arm, health in arm_health.items():
            if health.get("status") == "unavailable" and health.get("measurable"):
                reasons.append(
                    f"arm {arm} is unavailable although its prerequisites exist: {health.get('reason')}"
                )

    for case in cases:
        row = by_id.get(case["id"])
        if row is None:
            continue
        # validation_seen exact identifiers are the layer's contract: every required path must come
        # back. (These cases are post-fix regressions, not a blind split -- header, "Splits".)
        if case.get("split") == "validation_seen" and case.get("category") == "exact_identifier":
            entry = row["arms"].get(LAYER_ARM) or {}
            if entry.get("status") != "ok":
                reasons.append(f"{case['id']}: layer arm unavailable, exact-identifier case unscored")
            else:
                got = set(entry.get("top_k") or [])
                missing = [p for p in row["required_paths"] if p not in got]
                if missing:
                    message = (f"{case['id']}: validation_seen exact-identifier path(s) not "
                               f"returned by the layer: {missing}")
                    (structural if degraded else reasons).append(message)
        # forbidden ids, wherever an arm presents them as an ANSWER (required/recommended).
        declared = [str(i) for i in case.get("forbidden_source_ids") or []]
        if declared:
            for arm in ARMS:
                entry = row["arms"].get(arm) or {}
                answer_ids = entry.get("answer_ids")
                if entry.get("status") != "ok" or answer_ids is None:
                    continue
                leaks = sorted(set(declared) & set(answer_ids))
                if leaks:
                    reasons.append(
                        f"{case['id']}: forbidden source id(s) presented as an answer by {arm} "
                        f"(required/recommended): {leaks}")
        # required source ids: only a resolved retrieval (a non-advisory required/recommended
        # record) counts. An id parked in contrary/historical is `misplaced` and is reported as
        # such instead of being scored as a hit.
        if case.get("category") == "exact_identifier" and case.get("required_source_ids"):
            entry = row["arms"].get(LAYER_ARM) or {}
            if entry.get("status") == "ok":
                missing_ids = entry.get("missing_required_ids") or []
                misplaced = entry.get("misplaced_ids") or []
                if missing_ids:
                    message = (f"{case['id']}: required source id(s) not resolved by the layer: "
                               f"{missing_ids}")
                    (structural if degraded else reasons).append(message)
                if misplaced:
                    message = (f"{case['id']}: required source id(s) only in contrary/historical "
                               f"(misplaced, not a resolution): {misplaced}")
                    (structural if degraded else reasons).append(message)
        # abstention: BOTH halves are required -- an explicit not_found/found:false signal AND no
        # answer record. found=true with an empty packet fails (answered without evidence);
        # found=false carrying unlabelled records fails too (abstained while presenting records).
        if case.get("category") == "unknown_identifier":
            entry = row["arms"].get(LAYER_ARM) or {}
            if entry.get("status") == "ok" and entry.get("abstention_correct") is False:
                if entry.get("confident_packet"):
                    reasons.append(
                        f"{case['id']}: abstention question returned a confident packet "
                        f"({entry.get('abstention_answer_records')} answer record(s), "
                        f"top-k={entry.get('top_k')})")
                else:
                    detail = []
                    if not entry.get("abstention_explicit"):
                        detail.append("no explicit not_found/found:false signal")
                    if entry.get("abstention_answer_records"):
                        detail.append(
                            f"{entry['abstention_answer_records']} unlabelled answer record(s)")
                    if entry.get("abstention_stray_records"):
                        detail.append(f"{entry['abstention_stray_records']} unlabelled "
                                      f"contrary/historical record(s)")
                    reasons.append(
                        f"{case['id']}: abstention question failed the abstention contract "
                        f"({'; '.join(detail) or 'unknown reason'}): top-k={entry.get('top_k')}")
        # irrelevant UI must not return an acoustic source record. Only the layer arm is held to
        # this: arms A and B are lexical document rankers with no abstention capability, so
        # "returned nothing" is not something they can do. Their behaviour is still reported
        # (negative_control_clean) so the difference is visible rather than hidden.
        if case.get("category") == "irrelevant_ui":
            entry = row["arms"].get(LAYER_ARM) or {}
            if entry.get("status") == "ok" and not entry.get("negative_control_clean"):
                reasons.append(
                    f"{case['id']}: layer returned {entry.get('packet_records')} record(s) for a "
                    f"routine-UI question (the route contract requires an empty packet): "
                    f"{entry.get('top_k')}")
    if structural:
        head = "; ".join(structural[:4])
        more = f"; and {len(structural) - 4} more" if len(structural) > 4 else ""
        detail = "; ".join(layer_index.get("detail") or [])[:180]
        reasons.append(
            f"layer index {layer_index.get('state')} ({detail}): {len(structural)} "
            f"exact-identifier miss(es) are structural -- the layer had no code/FTS table to "
            f"resolve against, so they are not gold-key defects: {head}{more}")
    return reasons


# --------------------------------------------------------------------------- rendering


def render_text(spec: dict, rows: list[dict], agg: dict, arm_health: dict, reasons: list[str],
                layer_index: dict | None = None, split: str = "all",
                blind: dict | None = None) -> str:
    lines: list[str] = []
    k = spec.get("top_k", 5)
    lines.append(f"research-retrieval bench — {len(rows)} questions, top-{k}, corpus="
                 f"{', '.join(spec.get('corpus_roots') or [])}")
    lines.append(f"  split: {split}")
    if blind is None:
        lines.append("  arm C (exact_route_evidence) is the layer under test; A/B are lexical baselines.")
        lines.append("  splits: development + validation_seen are contract/regression cases, NOT a blind")
        lines.append("          held-out set: arm C was changed in response to their failures, so no")
        lines.append("          generalisation claim may be made from these numbers.")
    else:
        lines.append("  BLIND SET (hash-gated against its qrels). Arm C is the layer under test;")
        lines.append("  A/B are lexical baselines. Metrics are retrieval-only and do not grade prose.")
        src = blind["required_source_recall_at_5"]
        lines.append(f"  required-source recall@k (layer): {src['numerator']}/{src['denominator']}"
                     f"  ratio={src['ratio']}"
                     + (f"  Wilson95={src['wilson95']['low']}–{src['wilson95']['high']}"
                        if src["wilson95"] else ""))
        abst = blind["abstention_correct"]
        lines.append(f"  abstention_correct (layer):       {abst['numerator']}/{abst['denominator']}"
                     f"  ratio={abst['ratio']}"
                     + (f"  Wilson95={abst['wilson95']['low']}–{abst['wilson95']['high']}"
                        if abst["wilson95"] else ""))
        lines.append(f"  provisional floors (README, not changed here): "
                     f"source recall >= {blind['floors_provisional']['required_source_recall_at_5']}, "
                     f"applicability >= {blind['floors_provisional']['applicability']}")
        lines.append(f"  uncertainty: {blind['small_denominator_rule']}.")
        lines.append(f"  pass claim: {blind['pass_claim']}")
        if blind["applicability"]["scored"] is False:
            lines.append(f"  applicability: NOT mechanically scored; "
                         f"{blind['applicability']['human_adjudicated_cases']} human-adjudicated "
                         "case(s) require a second agent.")
        lines.append("  This run does not execute the confirmatory split unless selected; the pilot")
        lines.append("  split is burned after any tuning (see --acknowledge-tuned).")
    lines.append("  cost: payload_bytes/payload_tokens_est are per-arm payload diagnostics over")
    lines.append("        different payload kinds (matched lines / one passage / the JSON packet);")
    lines.append("        query_call_ms times unequal work (A's index build is outside its timer, C's")
    lines.append("        is inside its query call). No cross-arm cost or latency ranking.")
    for arm in ARMS:
        health = arm_health[arm]
        state = "ok" if health.get("status") == "ok" else f"UNAVAILABLE ({health.get('reason')})"
        lines.append(f"  {arm:<22} {state}")
    if layer_index and layer_index.get("state") != "ok":
        lines.append(f"  layer index: {layer_index['state']} — {layer_index.get('note')}")
        for detail in layer_index.get("detail") or []:
            lines.append(f"    {detail}")
    lines.append("")
    for arm in ARMS:
        a = agg[arm]
        lines.append(f"[{arm}]")
        if not a["statuses"].get("ok"):
            lines.append("  no scored questions")
            continue
        for key in ("hit_at_k", "recall_at_k", "precision_at_k", "mrr", "contrary_completeness",
                    "scope_anchor_hit_at_k", "abstention_correct", "misleading", "misplaced_ids",
                    "duplicate_discipline", "negative_control_clean", "out_of_corpus_correct",
                    "gap_reported"):
            cell = a[key]
            if not cell["denominator"]:
                continue
            lines.append(f"  {key:<22} {cell['numerator']}/{cell['denominator']}"
                         f"  ({cell['ratio']})")
        lines.append(f"  payload_bytes {a['payload_bytes_total']}"
                     f"  payload_tokens_est {a['payload_tokens_est_total']}"
                     f"  query_call_ms {a['query_call_ms_total']}"
                     f" (mean {a['query_call_ms_mean']})")
        lines.append("")
    lines.append("per question (recall@k per arm; '·' = not applicable, '!' = unavailable):")
    for row in rows:
        cells = []
        for arm in ARMS:
            entry = row["arms"].get(arm) or {}
            if entry.get("status") != "ok":
                cells.append("!")
            elif entry.get("recall") is None:
                cells.append("·")
            else:
                cells.append(f"{entry['recall']:.2f}")
        notes = []
        if row.get("expect_out_of_corpus"):
            notes.append("out-of-corpus")
        if row.get("expected_gap"):
            notes.append(f"gap={row['expected_gap']}")
        lines.append(f"  {row['id']:<28} {row['split']:<16} {row['category']:<22}"
                     f" A/B/C {cells[0]}/{cells[1]}/{cells[2]}  {' '.join(notes)}")
    lines.append("")
    if reasons:
        lines.append(f"FAIL: {len(reasons)} failure condition(s)")
        for reason in reasons:
            lines.append(f"  - {reason}")
    else:
        lines.append("OK: no failure condition triggered")
    return "\n".join(lines)


def run(spec: dict, *, show_json: bool = False, split: str = "all", top_k: int | None = None,
        allow_unavailable: bool = False, dates: bool = False, layer_db: Path | None = None,
        bench: dict | None = None) -> int:
    k = int(top_k or spec.get("top_k") or 5)
    if bench is None:
        bench = {"spec": spec, "cases": gold_cases(spec, split), "blind": False,
                 "qrels": None, "split": split}
    cases = bench["cases"]
    is_blind = bool(bench.get("blind"))

    layer, layer_error = load_layer()
    files, corpus_source = corpus_files(REPO, layer)
    index = FileBM25(REPO, files)
    db = find_index_db(REPO)
    b_probe = probe_arm_b(db)

    arm_health = {
        "rg_skill": {"status": "ok", "reason": f"BM25 over {len(index.files)} files", "measurable": True},
        "bm25_passage": {
            "status": "ok" if b_probe["measurable"] else "unavailable",
            "reason": b_probe.get("reason") or f"{b_probe.get('passages')} passages in {b_probe.get('db')}",
            "measurable": bool(b_probe["measurable"]),
        },
        LAYER_ARM: {
            "status": "ok" if layer is not None else "unavailable",
            "reason": layer_error or "literature.query imported",
            # The layer ships with this repo, so it is *expected* to be measurable: a broken import
            # is a failure condition (see --allow-unavailable for a concurrent rewrite).
            "measurable": True,
        },
    }

    rows: list[dict] = []
    index_warnings: set[str] = set()
    for case in cases:
        outputs = {
            "rg_skill": run_rg_skill(index, case["query"], k),
            "bm25_passage": run_bm25_passage(db, case["query"], k),
            LAYER_ARM: run_exact_route(layer, case["query"], k, layer_db),
        }
        # An arm that fails on one query is unavailable for that query, not silently zero.
        if outputs[LAYER_ARM].get("status") != "ok":
            arm_health[LAYER_ARM]["status"] = "unavailable"
            arm_health[LAYER_ARM]["reason"] = outputs[LAYER_ARM].get("reason", "query failed")
        for warning in (outputs[LAYER_ARM].get("signals") or {}).get("warnings") or []:
            if "no usable literature index" in warning or "no literature index found" in warning:
                index_warnings.add(warning)
        rows.append(evaluate_case(case, outputs, k))

    layer_index = {
        "state": "refused" if index_warnings else "ok",
        "detail": sorted(index_warnings)[:2],
        "note": ("the layer answered from the live registry only; exact-identifier and full-text "
                 "retrieval are structurally absent this run"
                 if index_warnings else ""),
    }

    agg = aggregate(rows)
    blind_info = None
    if is_blind:
        agg = attach_wilson(agg)
        blind_info = blind_report(cases, rows, agg)
    per_split = {
        name: aggregate([r for r in rows if r["split"] == name])
        for name in split_names(spec)
        if any(r["split"] == name for r in rows)
    }
    reasons = failures(cases, rows, arm_health, allow_unavailable=allow_unavailable,
                       layer_index=layer_index)
    if dates:
        if is_blind:
            print("note: --check-dates applies to the regression set's path_commits table; "
                  "skipped for the blind set", file=sys.stderr)
        else:
            reasons = reasons + check_dates(spec, cases)

    case_failures = per_case_failures(cases, rows)
    if is_blind:
        blind_block = {
            "cases": posix(Path(bench.get("cases_path") or GOLD)),
            "cases_sha256": (bench.get("qrels") or {}).get("_cases_sha256"),
            "qrels": (bench.get("qrels") or {}).get("_qrels_path"),
            "qrels_sha256": (bench.get("qrels") or {}).get("_qrels_sha256"),
            "hash_gate": "passed",
            "thresholds": blind_info,
        }
    else:
        blind_block = None

    header = {
        "schema": spec.get("schema"),
        "frozen_on": str(spec.get("frozen_on")) if spec.get("frozen_on") else None,
        "top_k": k,
        "split": split,
        "blind": blind_block,
        "layer_under_test": LAYER_ARM,
        "layer_index": layer_index,
        "corpus": {"roots": spec.get("corpus_roots"), "files": len(index.files),
                   "source": corpus_source},
        "arms": {arm: dict(arm_health[arm]) for arm in ARMS},
        "aggregate": agg,
        "per_split": per_split,
        "per_case_failures": case_failures,
        "failures": reasons,
        "caveat": (
            ("BLIND SET, hash-gated. Retrieval metrics only; no model, no prose grading. "
             "Applicability/forbidden-conclusion cases are human-adjudicated and are not "
             "mechanically scored. Predeclared floors are provisional; no pass claim is made when a "
             "denominator is below "
             f"{SMALL_DENOMINATOR}. " if is_blind else
             "n=30 (12 development, 18 validation_seen), evaluator-authored gold keys, no live "
             "model. development + validation_seen are contract/regression cases, NOT a blind "
             "held-out set: arm C was changed in response to their failures, so no generalisation "
             "claim may be made from them; a fresh, frozen, blinded set is required first. ")
            + "Retrieval metrics only. scope_anchor_hit_at_k is anchor retrieval and duplicates path "
            "hit@k -- it is NOT scope correctness, which needs a structured applicability verdict "
            "or human grading. payload_bytes/payload_tokens_est are per-arm payload diagnostics "
            "over different payload kinds (matched lines / one passage body / the JSON packet) and "
            "query_call_ms times unequal work (A outside the timer, C inside), so no cross-arm "
            "cost or latency ranking may be drawn. Report numerators with denominators"
            + ("; small denominators carry Wilson intervals, not a pass claim." if is_blind
               else "; no confidence interval exists at this sample size.")
        ),
        "rows": rows,
    }

    if show_json:
        print(json.dumps(header, indent=1, ensure_ascii=False))
    else:
        print(render_text(spec, rows, agg, arm_health, reasons, layer_index, split=split,
                          blind=blind_info))

    if reasons:
        if not show_json:
            print("", file=sys.stderr)
            print(f"research-retrieval bench FAILED ({len(reasons)} condition(s))", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true", help="print the full JSON report")
    ap.add_argument("--cases", default=str(GOLD),
                    help="case file to run (default: the 30-case regression set). A *_v1 blind "
                         "set must sit beside its paired <stem>.qrels.json machine key.")
    ap.add_argument("--split", default="all", choices=SPLIT_CHOICES,
                    help="which split to run; validation_seen is a post-fix regression set, not a "
                         "blind held-out set. pilot_unseen / confirmatory exist only in a blind set")
    ap.add_argument("--top-k", type=int, default=None)
    ap.add_argument("--allow-unavailable", action="store_true",
                    help="do not fail when an arm's prerequisites exist but the arm is broken "
                    "(use while a concurrent lane rewrites the layer)")
    ap.add_argument("--check-dates", action="store_true",
                    help="re-verify the recorded commit dates of required paths against git")
    ap.add_argument("--db", default=None,
                    help="pin the literature index the layer arm reads (default: the layer picks "
                         "the newest under cache/research_index). Does not write anything.")
    ap.add_argument("--acknowledge-tuned", action="store_true",
                    help="permit a re-run of pilot_unseen after a pilot run; the result is "
                         "regression evidence, not unseen-set evidence")
    args = ap.parse_args(argv)

    cases_path = Path(args.cases)
    try:
        bench = load_bench(cases_path, args.split)
    except SystemExit as exc:  # gold/qrels unusable, or split not declared
        print(str(exc), file=sys.stderr)
        return 2

    if bench["blind"]:
        state_path = pilot_state_path(cases_path)
        try:
            state = load_run_state(state_path)
        except SystemExit as exc:
            print(str(exc), file=sys.stderr)
            return 2
        refusal = pilot_guard_reason(state, args.split, args.acknowledge_tuned)
        if refusal:
            print(f"pilot guard REFUSED: {refusal}", file=sys.stderr)
            return 2
        if args.split in ("pilot_unseen", "all"):
            try:
                record_pilot_execution(state_path, args.split, args.acknowledge_tuned)
            except OSError as exc:
                print(f"cannot persist pilot state {posix(state_path)}: {exc}", file=sys.stderr)
                return 2

    return run(bench["spec"], show_json=args.json, split=args.split, top_k=args.top_k,
               allow_unavailable=args.allow_unavailable, dates=args.check_dates,
               layer_db=Path(args.db) if args.db else None, bench=bench)


if __name__ == "__main__":
    sys.exit(main())
