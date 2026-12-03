"""Agent ping — prove skill discovery, skill grants and skill loading actually work.

Static checks are free and always run. ``--live`` adds real model calls (they cost
tokens and need a working provider).

Usage (from the repository root)::

    .venv\\Scripts\\python.exe tools/agent/ping_agents.py
    .venv\\Scripts\\python.exe tools/agent/ping_agents.py --live
    .venv\\Scripts\\python.exe tools/agent/ping_agents.py --live --model ollama-cloud/deepseek-v4.1-flash:1017

Exit codes: 0 all checks passed, 1 at least one check failed.

This is a diagnostic, not a test-suite gate: the live half needs a funded model
provider and is not run in CI.

Static checks prove the files are well formed and that the pinned plugin's own
validator accepts the effective config; they do not prove that Slim registered an
agent or that an agent loaded a skill in a real session. Runtime behaviour needs
``--live`` (or a fresh session) and is a separate claim. The native
``opencode debug agent`` path does not load the Slim plugin, so plugin agents
cannot be inspected there.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CONTAINER = REPO.parent

SKILLS_DIR = REPO / ".claude" / "skills"

# Assertion baseline: the hornlab skills this checkout is expected to ship. The live
# list below is derived from SKILLS_DIR so the check cannot silently under-report.
EXPECTED_HORNLAB_SKILLS = [
    "hornlab-acoustic-grounding",
    "hornlab-acoustic-integrity",
    "hornlab-archive-selection",
    "hornlab-brief-scoring",
    "hornlab-directional-sculpt",
    "hornlab-evidence",
    "hornlab-find",
    "hornlab-generator-family",
    "hornlab-gpu-job",
    "hornlab-night-queue",
    "hornlab-render",
    "hornlab-research-routing",
    "hornlab-search-economy",
    "hornlab-shape-check",
    "hornlab-system-integration",
    "hornlab-test-targeting",
    "hornlab-typology-research",
]

# HornFab specialist roster (handoff 2026-12-02 s2/s3). Every id must be a configured
# agent with its own prompt, dispatch sentence and explicit skill grant.
EXPECTED_SPECIALIST_AGENTS = [
    "horn-acoustics",
    "horn-geometry",
    "horn-optimization",
    "horn-systems",
    "horn-research",
    "horn-verifier",
]

# Model fallback chains that already worked before the specialist roster landed. Adding
# specialists is allowed; silently changing these is not.
BASE_PRESET_ROLES = {
    "orchestrator": ["opencode-go/deepseek-v4.1-flash", "opencode-go/glm-5.3-flash"],
    "oracle": ["opencode-go/glm-5.3-flash", "opencode-go/deepseek-v4.1-flash"],
    "fixer": ["opencode-go/deepseek-v4.1-flash", "opencode-go/glm-5.3-flash"],
    "explorer": ["opencode-go/deepseek-v4.1-flash", "opencode-go/glm-5.3-flash"],
    "librarian": ["opencode-go/deepseek-v4.1-flash", "opencode-go/glm-5.3-flash"],
    "designer": ["opencode-go/deepseek-v4.1-flash", "opencode-go/glm-5.3-flash"],
}

# Names the runtime already owns. A custom agent's `displayName` must not equal any of these:
# the installed 3.0.8 runtime aborts the whole project config load with
# "displayName '<id>' conflicts with an agent name" and silently keeps the previous roster,
# while the plugin's own `doctor` still reports the file as valid (observed 2026-12-03).
BUILTIN_AGENT_NAMES = [
    "orchestrator",
    "oracle",
    "fixer",
    "explorer",
    "librarian",
    "designer",
    "council",
    "observer",
]
NATIVE_AGENT_NAMES = ["build", "plan", "general", "compaction", "summary", "title"]

SLIM_CONFIG = REPO / ".opencode" / "oh-my-opencode-slim.json"
CONTAINER_SLIM_CONFIG = CONTAINER / ".opencode" / "oh-my-opencode-slim.json"

HOME = Path(os.environ.get("USERPROFILE") or Path.home())
GLOBAL_CONFIG_DIR = HOME / ".config" / "opencode"
PLUGIN_CACHE_DIR = HOME / ".cache" / "opencode" / "packages"
PLUGIN_NAME = "oh-my-opencode-slim"
PLUGIN_CLI = Path("dist") / "cli" / "index.js"



def discover_hornlab_skills(root: Path = SKILLS_DIR) -> list[str]:
    """hornlab-* skill directories that actually contain a SKILL.md, sorted by name."""
    if not root.is_dir():
        return []
    return sorted(
        entry.name
        for entry in root.iterdir()
        if entry.is_dir() and entry.name.startswith("hornlab-") and (entry / "SKILL.md").is_file()
    )


HORNLAB_SKILLS = discover_hornlab_skills()

RBASSIST_SKILLS = [
    "rbassist-cloud-desktop-clickthrough",
    "rbassist-desktop-snapshot",
    "rbassist-native-qt-design-contract",
    "rbassist-pyside-design-system-refactor",
    "rbassist-pyside-gui-fixer",
    "rbassist-real-pyside-validation",
]

ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def opencode_cmd() -> list[str]:
    exe = shutil.which("opencode.exe")
    if exe:
        return [exe]
    npm = Path(os.environ.get("APPDATA", "")) / "npm" / "node_modules" / "opencode-ai" / "bin" / "opencode.exe"
    if npm.exists():
        return [str(npm)]
    shim = shutil.which("opencode")
    if shim:
        return [shim]
    raise SystemExit("opencode executable not found (set PATH or install opencode)")


def run(cmd: list[str], cwd: Path, timeout: int) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def clean(text: str) -> str:
    return ANSI.sub("", text or "")


def strip_jsonc(text: str) -> str:
    """Drop ``//``/``/* */`` comments and trailing commas so ``json`` accepts a .jsonc file."""
    out: list[str] = []
    i, n = 0, len(text)
    in_string = False
    while i < n:
        ch = text[i]
        if in_string:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue
        if ch == '"':
            in_string = True
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] not in "\r\n":
                i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            i = n if end < 0 else end + 2
            continue
        out.append(ch)
        i += 1
    return re.sub(r",(\s*[}\]])", r"\1", "".join(out))


def load_config(path: Path):
    return json.loads(strip_jsonc(path.read_text(encoding="utf-8-sig")))


def shorten(text: str, limit: int = 300) -> str:
    joined = " | ".join(ln.strip() for ln in text.splitlines() if ln.strip())
    joined = joined.encode("ascii", "replace").decode()
    return joined[:limit] + ("..." if len(joined) > limit else "")


def pinned_plugin_version() -> tuple[str | None, str]:
    """Plugin id from the effective global config: ``(version or None, source/why)``."""
    for name in ("opencode.json", "opencode.jsonc"):
        path = GLOBAL_CONFIG_DIR / name
        if not path.is_file():
            continue
        try:
            data = load_config(path)
        except Exception as exc:  # noqa: BLE001 - report, do not crash the ping
            return None, f"{path} unreadable: {exc}"
        entries = data.get("plugin") if isinstance(data, dict) else None
        for entry in entries or []:
            if isinstance(entry, str):
                match = re.fullmatch(re.escape(PLUGIN_NAME) + r"@(\S+)", entry.strip())
                if match:
                    return match.group(1), f"{name}: {entry.strip()}"
        return None, f"{path} has no {PLUGIN_NAME}@<version> plugin entry"
    return None, f"no opencode.json/.jsonc under {GLOBAL_CONFIG_DIR}"


def resolve_plugin_cli() -> tuple[list[str] | None, str, str | None]:
    """Resolve the pinned plugin's own validator CLI: ``(argv, label, problem)``."""
    node = shutil.which("node")
    if not node:
        return None, "", "node not found on PATH"
    version, source = pinned_plugin_version()
    if version:
        pkg = PLUGIN_CACHE_DIR / f"{PLUGIN_NAME}@{version}" / "node_modules" / PLUGIN_NAME
        cli = pkg / PLUGIN_CLI
        label = f"{PLUGIN_NAME}@{version}"
        if cli.is_file():
            return [node, str(cli)], label, None
        installed = (
            sorted(p.name for p in PLUGIN_CACHE_DIR.glob(f"{PLUGIN_NAME}@*") if p.is_dir())
            if PLUGIN_CACHE_DIR.is_dir()
            else []
        )
        return None, label, (
            f"{label} pinned by {source} is not installed ({cli}); installed: {installed or 'none'}"
        )
    candidates = (
        [
            p
            for p in PLUGIN_CACHE_DIR.glob(f"{PLUGIN_NAME}@*")
            if (p / "node_modules" / PLUGIN_NAME / PLUGIN_CLI).is_file()
        ]
        if PLUGIN_CACHE_DIR.is_dir()
        else []
    )
    if not candidates:
        return None, "", (
            f"{source}; no installed {PLUGIN_NAME}@* package with {PLUGIN_CLI} "
            f"under {PLUGIN_CACHE_DIR}"
        )
    newest = max(candidates, key=lambda p: (p.stat().st_mtime, p.name))
    version = newest.name.split("@", 1)[1]
    return (
        [node, str(newest / "node_modules" / PLUGIN_NAME / PLUGIN_CLI)],
        f"{PLUGIN_NAME}@{version} (fallback)",
        None,
    )


def parse_skills(text: str) -> list[str]:
    start = text.find("[")
    if start < 0:
        return []
    return sorted(s["name"] for s in json.JSONDecoder().raw_decode(text[start:])[0])


RESULTS: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""))


def doctor_check(label: str, cwd: Path, resolved: tuple[list[str] | None, str, str | None]) -> None:
    """Run the installed plugin's own validator from ``cwd`` and require exit 0."""
    argv, pkg_label, problem = resolved
    name = f"{label}: installed plugin doctor passes"
    if problem:
        check(name, False, problem)
        return
    try:
        proc = run(argv + ["doctor"], cwd, timeout=180)
    except Exception as exc:  # noqa: BLE001 - report, do not crash the ping
        check(name, False, f"{pkg_label}: {exc}")
        return
    ok = proc.returncode == 0
    detail = f"{pkg_label} exit {proc.returncode}"
    if not ok:
        detail += ": " + shorten(clean(proc.stdout + proc.stderr))
    check(name, ok, detail)


def rbassist_problems(data: dict) -> list[str]:
    """The orchestrator's cross-project exclusion list must still deny every rbassist skill."""
    agents = data.get("agents")
    orch = agents.get("orchestrator") if isinstance(agents, dict) else None
    if not isinstance(orch, dict):
        return ["agents.orchestrator missing"]
    removed = orch.get("skills_remove")
    if not isinstance(removed, list):
        return ["agents.orchestrator.skills_remove missing"]
    problems = []
    missing = [s for s in RBASSIST_SKILLS if s not in removed]
    if missing:
        problems.append(f"skills_remove missing {missing}")
    granted = [
        s for s in (orch.get("skills") or []) if isinstance(s, str) and s.startswith("rbassist-")
    ]
    if granted:
        problems.append(f"explicit rbassist grant {granted}")
    return problems


def specialist_problems(data: dict) -> list[str]:
    """Every expected specialist: own prompt, dispatch sentence and explicit safe skills."""
    agents = data.get("agents")
    agents = agents if isinstance(agents, dict) else {}
    problems: list[str] = []
    for agent_id in EXPECTED_SPECIALIST_AGENTS:
        spec = agents.get(agent_id)
        if not isinstance(spec, dict):
            problems.append(f"{agent_id}: missing under agents")
            continue
        for field in ("prompt", "orchestratorPrompt"):
            value = spec.get(field)
            if not isinstance(value, str) or not value.strip():
                problems.append(f"{agent_id}: empty {field}")
        skills = spec.get("skills")
        if not isinstance(skills, list):
            problems.append(f"{agent_id}: no explicit skills array")
            continue
        if not skills:
            problems.append(f"{agent_id}: empty skills array")
        if "*" in skills:
            problems.append(f"{agent_id}: wildcard skill grant")
        leaked = [s for s in skills if isinstance(s, str) and s.startswith("rbassist-")]
        if leaked:
            problems.append(f"{agent_id}: rbassist grant {leaked}")
    return problems


def preset_problems(data: dict) -> list[str]:
    """The active preset must keep the model fallback chains that already worked."""
    name = data.get("preset")
    presets = data.get("presets")
    if not isinstance(presets, dict) or name not in presets:
        return [f"preset {name!r} not found under presets"]
    block = presets.get(name) or {}
    problems: list[str] = []
    for role, models in BASE_PRESET_ROLES.items():
        role_block = block.get(role) if isinstance(block, dict) else None
        if not isinstance(role_block, dict):
            problems.append(f"{role}: missing from preset {name}")
            continue
        actual = role_block.get("model")
        if actual != models:
            problems.append(f"{role}: model {actual} != {models}")
    return problems


def displayname_problems(data: dict) -> list[str]:
    """A `displayName` equal to an agent name aborts the runtime config load (not schema-checked)."""
    agents = data.get("agents")
    agents = agents if isinstance(agents, dict) else {}
    taken = set(agents) | set(BUILTIN_AGENT_NAMES) | set(NATIVE_AGENT_NAMES)
    problems: list[str] = []
    seen: dict[str, str] = {}
    for agent_id, spec in agents.items():
        if not isinstance(spec, dict):
            continue
        name = spec.get("displayName")
        if not isinstance(name, str) or not name:
            continue
        name = name.strip().lstrip("@")  # the runtime trims and drops a leading mention sigil
        if not name:
            continue
        if name in taken:
            problems.append(f"{agent_id}: displayName {name!r} conflicts with an agent name")
        if name in seen:
            problems.append(f"{agent_id}: displayName {name!r} duplicates {seen[name]}")
        seen[name] = agent_id
    return problems


def slim_config_checks(label: str, path: Path) -> None:
    """Static assertions on one specialised effective-config layer."""
    parse_name = f"{label}: slim config parses"
    names = [
        f"{label}: orchestrator grants no rbassist skill",
        f"{label}: {len(EXPECTED_SPECIALIST_AGENTS)} specialist agents configured",
        f"{label}: active preset keeps base model lists",
        f"{label}: no displayName shadows an agent name",
    ]
    try:
        data = load_config(path)
        if not isinstance(data, dict):
            raise ValueError("top level is not a JSON object")
    except Exception as exc:  # noqa: BLE001 - report, do not crash the ping
        check(parse_name, False, f"{path.name}: {exc}")
        for name in names:
            check(name, False, f"{path.name}: not parsed")
        return
    check(parse_name, True, str(path.relative_to(REPO.parent)))

    problems = rbassist_problems(data)
    check(
        names[0],
        not problems,
        f"skills_remove denies all {len(RBASSIST_SKILLS)}" if not problems else shorten("; ".join(problems)),
    )

    problems = specialist_problems(data)
    check(
        names[1],
        not problems,
        (
            "prompt + orchestratorPrompt + explicit skills"
            if not problems
            else shorten("; ".join(problems))
        ),
    )

    problems = preset_problems(data)
    check(
        names[2],
        not problems,
        f"{data.get('preset')} unchanged" if not problems else shorten("; ".join(problems)),
    )

    problems = displayname_problems(data)
    check(
        names[3],
        not problems,
        "no displayName equals an agent id" if not problems else shorten("; ".join(problems)),
    )


def static_checks() -> None:
    bin_cmd = opencode_cmd()

    for label, cwd in (("canonical", REPO), ("container", CONTAINER)):
        proc = run(bin_cmd + ["debug", "skill"], cwd, timeout=180)
        text = clean(proc.stdout + proc.stderr)
        try:
            names = parse_skills(text)
        except Exception as exc:  # noqa: BLE001 - report, do not crash the ping
            check(f"{label}: skill list parses", False, str(exc))
            continue
        missing = [s for s in EXPECTED_HORNLAB_SKILLS if s not in names]
        unexpected = [s for s in names if s.startswith("hornlab-") and s not in EXPECTED_HORNLAB_SKILLS]
        not_on_disk = [s for s in EXPECTED_HORNLAB_SKILLS if s not in HORNLAB_SKILLS]
        extra_on_disk = [s for s in HORNLAB_SKILLS if s not in EXPECTED_HORNLAB_SKILLS]
        problems = [
            f"missing {missing}" if missing else "",
            f"unexpected {unexpected}" if unexpected else "",
            f"missing on disk {not_on_disk}" if not_on_disk else "",
            f"unexpected on disk {extra_on_disk}" if extra_on_disk else "",
        ]
        problems = [p for p in problems if p]
        check(
            f"{label}: all {len(EXPECTED_HORNLAB_SKILLS)} hornlab skills discoverable",
            not problems,
            f"{len(names)} skills" if not problems else "; ".join(problems),
        )

    proc = run(bin_cmd + ["debug", "config"], cwd=REPO, timeout=180)
    check("canonical: config parses", proc.returncode == 0, f"exit {proc.returncode}")

    # The native ``debug agent`` path never loads the Slim plugin, so plugin agents cannot be
    # inspected there. Validate the installed plugin's view of the config instead, plus the
    # static grants/prompts/models it has to end up with.
    plugin = resolve_plugin_cli()
    for label, cwd in (("canonical", REPO), ("container", CONTAINER)):
        doctor_check(label, cwd, plugin)

    slim_config_checks("canonical", SLIM_CONFIG)
    if CONTAINER_SLIM_CONFIG.is_file():
        slim_config_checks("container", CONTAINER_SLIM_CONFIG)

    print()
    print("Static checks done. Live checks: --live (costs tokens).")


def run_prompt(bin_cmd: list[str], cwd: Path, prompt: str, model: str | None, timeout: int) -> str:
    cmd = list(bin_cmd)
    if model:
        cmd += ["-m", model]
    cmd += ["run", "--dir", str(cwd), prompt]
    proc = run(cmd, cwd, timeout=timeout)
    return clean(proc.stdout + proc.stderr)


def live_checks(model: str | None) -> None:
    bin_cmd = opencode_cmd()

    out = run_prompt(
        bin_cmd,
        REPO,
        "PING (read-only). Use the skill tool to load skill hornlab-gpu-job, then reply with exactly one line: "
        "PING-ORCHESTRATOR OK: <first 6 words of the body>. Do not call any other tool.",
        model,
        timeout=420,
    )
    check("live: orchestrator loads a hornlab skill", "PING-ORCHESTRATOR OK" in out, tail(out))

    out = run_prompt(
        bin_cmd,
        REPO,
        "PING (read-only). Delegate exactly once to @fixer with: 'Use the skill tool to load skill "
        "hornlab-gpu-job, then reply with one line: PING-FIXER OK: <first 6 words of the body>. Do not call any "
        "other tool.' Then report the child's reply verbatim. Do not perform the task yourself.",
        model,
        timeout=600,
    )
    check("live: delegated fixer loads a hornlab skill", "PING-FIXER OK" in out, tail(out))

    out = run_prompt(
        bin_cmd,
        REPO,
        "PING (read-only, no tools). From your own instructions and available-skill list: do you require "
        "rbassist-real-pyside-validation for rbassist/desktop changes, and do any rbassist-* skills appear? "
        "Reply exactly: PING-ISOLATION: (<yes/no>); rbassist skills: (<none|names>).",
        model,
        timeout=420,
    )
    normalized = re.sub(r"[()]", "", out.lower())
    check(
        "live: no rbassist directive or skill in HornLab",
        "ping-isolation: no" in normalized and "rbassist skills: none" in normalized,
        tail(out),
    )


def tail(text: str, limit: int = 220) -> str:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    joined = " | ".join(lines[-2:])[:limit]
    return joined.encode("ascii", "replace").decode()


def main(argv: list[str] | None = None) -> int:
    try:
        reconfigure = getattr(sys.stdout, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001 - older or embedded stdout
        pass

    parser = argparse.ArgumentParser(description="Ping OpenCode agents for skill discovery and loading.")
    parser.add_argument("--live", action="store_true", help="also run model-backed skill-load pings (costs tokens)")
    parser.add_argument("--model", default=None, help="override the run model, e.g. ollama-cloud/deepseek-v4.1-flash:1017")
    args = parser.parse_args(argv)

    static_checks()
    if args.live:
        print()
        live_checks(args.model)

    failed = [name for name, ok, _ in RESULTS if not ok]
    print()
    print(f"{len(RESULTS) - len(failed)}/{len(RESULTS)} checks passed")
    if failed:
        print("failed: " + ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
