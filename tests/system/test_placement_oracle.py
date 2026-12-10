"""WP7a placement-regression harness, slice 1: vendored oracle, self-test, S fixture.

Scope: pure CPU; standard library plus pytest only. This module does **not**
import or exercise ``hornlab_search.system.placement`` (it does not exist yet)
and adds no production placement, optimizer, GPU or dispatch code. It:

1. pins the vendored oracle at
   ``tests/system/fixtures/placement/hornfab_placement_regression_oracle.py``
   to the dossier source digest and proves the copy's body is byte-identical
   to the source (only a vendor header was added);
2. runs the oracle's ``--self-test`` in a subprocess and pins its exact output
   line, then exercises the oracle's own ``check()`` on a mutated output;
3. seeds the first S-type synthetic placement fixture (WP7a section 6.1:
   S = synthetic offline CPU, in code) with a support-admission PASS/FAIL pair.

This is harness/provenance coverage, not production placement coverage. The
P01-P30 matrix and the P07 support test against real placement code remain
future slices; see
``docs/handoffs/acoustic_intelligence_2026-12-09/WP7A_PLACEMENT_REGRESSION_PLAN.md``
sections 4-6 and 6.2.
"""
from __future__ import annotations

import copy
import functools
import hashlib
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
ORACLE_PATH = (
    REPO / "tests" / "system" / "fixtures" / "placement"
    / "hornfab_placement_regression_oracle.py"
)

SOURCE_RELATIVE = (
    "docs/handoffs/acoustic_intelligence_2026-12-09/"
    "hornfab_placement_regression_oracle.py"
)
SOURCE_PATH_LITERAL = "C:/Users/hunte/Hrns/hornlab-search/" + SOURCE_RELATIVE
SOURCE_SHA256 = "d8e6cffa7443252c7d34ab81e01ad191a4bbf0f3b56541f3c81d57962a3c3863"

HEADER_END = b"# ---- END VENDOR HEADER ----"

# `--self-test` appends the oracle's own scope disclaimer, so the full final
# line is pinned exactly and the brief's required line is pinned as its prefix.
SELF_TEST_PREFIX = "ORACLE SELF-TEST PASS: 7 fixtures, 12 output mutations rejected"
SELF_TEST_LINE = SELF_TEST_PREFIX + "; NOT production coverage."
EXPECTED_MUTATIONS = 12

# S-type fixture (synthetic offline CPU, in code): support admission.
# Expected values are independent literals, including the geometry reference
# vertical spacing |horn_axis_y - woofer_axis_y|; the oracle's declared
# admission contract is pinned separately below so a silent fixture edit fails.
S_SUPPORT_FIXTURE = {
    # A fully supported pose is admitted.
    "valid": dict(
        horn_y_mm=350.0, woofer_y_mm=100.0, dz_mm=-25.0, tau_ms=0.10,
        support=True, eligible=True, spacing_mm=250.0,
    ),
    # An unverified cantilever pose is refused even though it is otherwise clear.
    "cantilever": dict(
        horn_y_mm=250.0, woofer_y_mm=150.0, dz_mm=25.0, tau_ms=0.0,
        support=False, eligible=False, spacing_mm=100.0,
    ),
}


@functools.lru_cache(maxsize=1)
def _oracle():
    """Import the vendored oracle by path; never a skip if the copy is absent."""
    assert ORACLE_PATH.is_file(), f"vendored oracle missing: {ORACLE_PATH}"
    spec = importlib.util.spec_from_file_location(
        "wp7a_placement_oracle_v1", ORACLE_PATH)
    assert spec is not None and spec.loader is not None, "cannot build oracle spec"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_vendored_body_matches_source_sha256():
    """The vendored oracle is the pinned source file plus a header, nothing else."""
    raw = ORACLE_PATH.read_bytes()
    assert HEADER_END in raw, "vendor header END marker missing"
    header, body = raw.split(HEADER_END, 1)
    body = body.split(b"\n", 1)[1]  # drop the remainder of the marker line

    # Defensive only: a checkout that converted EOLs must not fake a content
    # difference or hide one. Content identity is still exact after this.
    if b"\r\n" in body:
        body = body.replace(b"\r\n", b"\n")

    digest = hashlib.sha256(body).hexdigest()
    assert digest == SOURCE_SHA256, (
        f"vendored oracle body differs from the pinned source: "
        f"{digest} != {SOURCE_SHA256}")

    header_text = header.decode("ascii")
    assert SOURCE_PATH_LITERAL in header_text, "header must name the absolute source path"
    assert SOURCE_RELATIVE in header_text, "header must name the repo-relative source path"
    assert "Source SHA-256" in header_text and SOURCE_SHA256 in header_text, (
        "header must carry the pinned source SHA-256")


def test_self_test_subprocess_exit_zero_and_exact_line():
    """`--self-test` exits 0 and prints the exact pinned final line."""
    proc = subprocess.run(
        [sys.executable, str(ORACLE_PATH), "--self-test"],
        capture_output=True, text=True, encoding="utf-8", timeout=120,
    )
    assert proc.returncode == 0, (
        f"oracle --self-test exited {proc.returncode}\n"
        f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}")

    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    assert lines, "oracle --self-test printed nothing"
    assert lines[-1] == SELF_TEST_LINE, (
        f"self-test final line changed: {lines[-1]!r}")
    assert lines[-1].startswith(SELF_TEST_PREFIX), (
        "required self-test line is not the prefix of the printed line")

    rejected = lines[:-1]
    assert len(rejected) == EXPECTED_MUTATIONS, (
        f"expected {EXPECTED_MUTATIONS} mutation-rejection lines, got {len(rejected)}")
    assert len(set(rejected)) == len(rejected), "duplicate mutation-rejection lines"
    malformed = [line for line in rejected if not re.fullmatch(r"REJECTED [a-z_]+", line)]
    assert not malformed, f"malformed mutation-rejection lines: {malformed}"


def test_mutation_rejection_uses_oracle_check():
    """The oracle's own check() rejects a mutated output; the clean one passes."""
    oracle = _oracle()
    good = oracle.illustrative_output()
    assert oracle.check(good) == len(oracle.CASES)

    bad = copy.deepcopy(good)
    bad["cases"]["tradeoff_and_dominance"]["selected_ids"] = ["dominated"]
    with pytest.raises(
            AssertionError,
            match="selection empty or outside admissible frontier"):
        oracle.check(bad)


def test_s_support_case_expected_pass_fail():
    """S fixture: supported pose PASS, unverified cantilever pose FAIL.

    The rows are constructed through the oracle's own ``make_row`` so the
    synthetic input shape matches the adapter contract. The expected verdicts
    are literals; the oracle's declared admission expectations are then pinned
    to them, so editing either side without the other fails.
    """
    oracle = _oracle()
    _inputs, expected, _frontier = oracle.CASES["admission"]

    for cid, spec in S_SUPPORT_FIXTURE.items():
        row = oracle.make_row(
            cid, spec["horn_y_mm"], spec["woofer_y_mm"], spec["dz_mm"],
            spec["tau_ms"], support=spec["support"])
        assert row["mechanical_support_verified"] is spec["support"]

        # Independent geometry reference: spacing is relative, never absolute y.
        spacing = abs(spec["horn_y_mm"] - spec["woofer_y_mm"])
        assert spacing == spec["spacing_mm"]
        assert expected[cid] == (spec["eligible"], spec["spacing_mm"], spec["tau_ms"])

    # A PASS claim for the unsupported pose must be refused by the contract.
    bad = copy.deepcopy(oracle.illustrative_output())
    for evaluated in bad["cases"]["admission"]["evaluated"]:
        if evaluated["id"] == "cantilever":
            evaluated["eligible"] = True
    with pytest.raises(
            AssertionError,
            match="admission/cantilever: invalid eligibility"):
        oracle.check(bad)
