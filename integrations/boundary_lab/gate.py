"""The Boundary Lab link, tested for real and without anyone at the mouse. Run after install.py, with HornFab's Python:

    .venv\\Scripts\\python.exe integrations\\boundary_lab\\gate.py
    .venv\\Scripts\\python.exe integrations\\boundary_lab\\gate.py --horn <run> <design> --horn <run> <design>

Three stored horns of different types go to the real Boundary Lab window, get solved with its own Solve button, and come back
scored. One is changed there. One is saved, reopened, and has its scoring killed half way. Then a goal is picked in the panel and five horn types are built for it. HornFab's
own engine solves the same horns at the same frequencies, and the two are compared. A robot (robot.py) does the clicking.

Exit 0: every line passed. 1: a line failed, or something stopped. 3: the graphics card is busy, nothing was done.
The report is ``runs/.boundary_lab/gate/<time>/report.md`` with ``report.json`` and the logs beside it.
"""
import argparse
import json
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from hornlab_search import config as config_mod  # noqa: E402
from hornlab_search.cli import _backend  # noqa: E402
from hornlab_search.design.space import DesignSpace  # noqa: E402
from hornlab_search.gui import boundary_lab as app  # noqa: E402
from hornlab_search.gui import data  # noqa: E402
from hornlab_search.search import evaluate as ev_mod  # noqa: E402
from hornlab_search.search.gpulock import GpuBusyError, gpu_lock  # noqa: E402
from hornlab_search.solve import worker  # noqa: E402
from hornlab_search.solve.cache import load_response  # noqa: E402
from hornlab_search.system.boundarylab import library, link  # noqa: E402
from hornlab_search.system.boundarylab import speaker as link_speaker  # noqa: E402
from hornlab_search.types import Design  # noqa: E402

#: Pass lines of WP1 (docs/handoffs/boundary_lab_integration_2026-12-25/04_WORK_PACKAGES.md). Never widen them here.
BEAM_DB, SCORE = 0.05, 0.01
#: Beams are compared where they are within this many dB of the loudest point at each frequency, as in evidence E18.
LOUD_DB = 20.0
#: Windows' own count per program is this coarse: the screen, the browser and the desktop move it by about as much on their own.
CARD_MB = 150
#: Five types that are built in different ways, all judged by one of the owner's own goals.
TYPES = ("conical", "hl__osse_rrect_morph_v7", "rosse_baseline", "hl__biradial_es_style_v7", "salmon_elliptical")
GOAL = "home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml"
#: Stage 5's line: a solved file from the last night is on screen with its plots within this many seconds.
OPEN_S = 5.0
FAILED = ("could not", "stopped", "not the one", "was not drawn", "different version", "refused", "too few", "Only ")


class Stop(RuntimeError):
    pass


class Window:
    """One Boundary Lab window with the robot in it."""

    def __init__(self, folder: Path, minutes: float):
        self.folder, self.log, self.at, self.minutes = folder, folder / "robot.ndjson", 0, minutes
        self.state, self.events, self.steps = {}, [], 0
        (folder / "do").mkdir(parents=True, exist_ok=True)

    def do(self, op, **kw):
        self.steps += 1                                    # Windows' clock can give two steps the same time
        tmp = self.folder / "do" / f"{self.steps:06d}.tmp"
        tmp.write_text(json.dumps({"op": op, **kw}), encoding="utf-8")
        tmp.replace(tmp.with_suffix(".json"))

    def read(self):
        lines = self.log.read_text(encoding="utf-8").splitlines(keepends=True) if self.log.is_file() else []
        fresh = [json.loads(x) for x in lines[self.at:] if x.endswith("\n")]
        self.at += len(fresh)
        for e in fresh:
            self.state[e["key"]] = e["value"]
        self.events += fresh
        return fresh

    def wait(self, what, test, minutes=None, may_fail=False):
        end = time.time() + 60 * (minutes or self.minutes)
        while time.time() < end:
            for e in self.read():
                if e["key"] in ("question", "robot_error"):
                    print(f"    Boundary Lab: {str(e['value'])[:300]}")
                    if "Solve failed" in str(e["value"]) and not may_fail:
                        raise Stop(f"while waiting for {what}, Boundary Lab said: {' '.join(e['value'][1:])[:300]}")
                if e["key"] == "status" and any(x in str(e["value"]) for x in FAILED) and not may_fail:
                    raise Stop(f"while waiting for {what}: {e['value']}")
            got = test()
            if got:
                return got
            time.sleep(0.25)
        raise Stop(f"nothing after {minutes or self.minutes:g} minutes, waiting for {what}. Last status: {self.state.get('status')!r}")

    def ready(self, horn=None, minutes=None):
        """Drawn, and Boundary Lab is free. ``horn`` names the design that has to be in the panel."""
        s = self.state
        return self.wait("the horn to be drawn", lambda: s.get("status") == "Ready to solve" and s.get("busy") is False
                         and (horn is None or (s.get("horn") or {}).get("design") == horn), minutes)

    def close(self):
        self.do("close")
        time.sleep(3)
        self.read()

    def wait_closed(self, runs):
        end = time.time() + 60
        while link.panel_open(runs):
            if time.time() > end:
                raise Stop("Boundary Lab did not close")
            time.sleep(0.5)


def pick(runs: Path, count=3) -> list[tuple[str, str]]:
    """The newest best horns of different types that the link takes, finest sphere first (one window keeps the first one's setting)."""
    found = {}
    for s in sorted(data.list_runs(runs), key=lambda s: str(s.get("id")).split("~")[-1], reverse=True):
        run_dir = data._resolve_run(runs, s["id"])
        best = link._read(run_dir / "best.json") or {}
        h, kind = best.get("design_hash"), str(s.get("generator") or best.get("family"))
        here = run_dir / "designs" / str(h)
        if (link._read(run_dir / "run.json") or {}).get("backend") == "boundary_lab":
            continue                                       # one of the link's own results
        if not h or kind in found or not all((here / f).is_file() for f in ("mesh.msh", "response.npz")):
            continue
        try:
            rec = link.recipe(run_dir, s["id"], h)
        except Exception as exc:  # noqa: BLE001 - an old or special run the link refuses is only skipped
            print(f"  skipped {s['id']}: {str(exc)[:110]}")
            continue
        if rec["sliders"] and rec["horn"].get("score") is not None:
            found[kind] = (rec["solve"]["sphere_step_deg"], s["id"], h)
        if len(found) == count:
            break
    return [(r, h) for _step, r, h in sorted(found.values())]


def compare(a, b) -> dict:
    """Largest differences between two solves of one horn at the same frequencies, in dB, where it is loud."""
    order = [int(np.argmin(np.abs(np.asarray(b.freqs_hz) - f))) for f in a.freqs_hz]
    if np.abs(np.asarray(b.freqs_hz)[order] / np.asarray(a.freqs_hz) - 1).max() > link.FREQ_TOL:
        raise Stop("the two solves are not at the same frequencies")

    def worst(p, q):
        q = q[order]
        level = 20 * np.log10(np.abs(q) + 1e-30)
        return float(np.abs(20 * np.log10(np.abs(p) / np.abs(q)))[level > level.max(axis=1, keepdims=True) - LOUD_DB].max())
    return {"horizontal_db": worst(a.p_h, b.p_h), "vertical_db": worst(a.p_v, b.p_v), "sphere_db": worst(a.p_balloon, b.p_balloon)}


def our_engine(runs: Path, row: dict, folder: Path):
    """The same horn at the same frequencies on HornFab's own engine, today. (score, response)"""
    run = runs / row["run"]
    cfg = config_mod.load_config(run / "config.yaml")
    if cfg.solve.backend == "beat_cuda":                   # the way the nights solve. Old type files still name the slow path
        cfg.solve.cuda_fused = True
    d = link._read(run / "designs" / row["design"] / "design.json")
    work = folder / "ours" / row["design"]
    work.mkdir(parents=True, exist_ok=True)
    ev = ev_mod.evaluate(Design(d["family"], d["params"]), DesignSpace.from_config(cfg), cfg, "screen", work, None, _backend(cfg),
                         ctx=ev_mod.make_context(cfg, None, ndjson=work / "search.ndjson"))
    if ev.error:
        raise Stop(f"HornFab's own engine failed on {row['design']}: {ev.error.splitlines()[0]}")
    return ev.objective, load_response(work / "designs" / row["design"] / "response.npz")


def kill_scoring(folder: Path, seconds=120) -> bool:
    """Kill HornFab's scoring process of this shared folder, the way a crash would. True when one was caught."""
    end = time.time() + seconds
    while time.time() < end:
        if os.name == "nt":
            out = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | "
                                  "Where-Object { $_.CommandLine -like '*boundarylab.link file*' } | ForEach-Object { \"$($_.ProcessId) $($_.CommandLine)\" }"],
                                 capture_output=True, text=True).stdout
        else:
            out = subprocess.run(["pgrep", "-af", "boundarylab.link file"], capture_output=True, text=True).stdout
        pids = [x.split()[0] for x in out.splitlines() if str(folder) in x]
        for pid in pids:
            subprocess.run(["taskkill", "/F", "/PID", pid] if os.name == "nt" else ["kill", "-9", pid], capture_output=True)
        if pids:
            return True
        time.sleep(0.2)
    return False


def card_mb(place: str):
    """Memory in use on the graphics card that no other running program holds, or None without an NVIDIA one.

    What Boundary Lab's folder or HornFab's engine still runs counts, and so does memory without an owner, which is what a crash leaves.
    The owner's other programs come and go on the same card. They are taken off by what Windows says each one holds.
    """
    try:
        used = int(subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.split()[0])
    except (OSError, ValueError, IndexError):
        return None
    if os.name != "nt":
        return used
    ask = ("$o=@{}; Get-CimInstance Win32_Process | ForEach-Object { $o[[string]$_.ProcessId] = \"$($_.Name) $($_.CommandLine)\" }; "
           "(Get-Counter '\\GPU Process Memory(*)\\Dedicated Usage').CounterSamples | ForEach-Object { if ($_.InstanceName -match 'pid_(\\d+)_') "
           "{ \"$([int]($_.CookedValue/1MB))|$($o[$Matches[1]])\" } }")
    for line in subprocess.run(["powershell", "-NoProfile", "-Command", ask], capture_output=True, text=True, errors="replace").stdout.splitlines():
        mb, _bar, who = line.partition("|")
        if mb.strip().isdigit() and who.strip() and "julia" not in who.lower() and place.lower() not in who.lower() and "hornlab_beat_bem" not in who:
            used -= int(mb)
    return used


def left_behind(place: str) -> list[str]:
    """Processes started from Boundary Lab's folder that are still there: its window, its Julia, its Python."""
    if os.name == "nt":
        out = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'julia|python' } | "
                              "ForEach-Object { \"$($_.ProcessId) $($_.Name) $($_.CommandLine)\" }"], capture_output=True, text=True).stdout
    else:
        out = subprocess.run(["pgrep", "-af", "julia|python"], capture_output=True, text=True).stdout
    return [" ".join(x.split()[:2]) for x in out.splitlines() if place.lower() in x.lower()]


class Gate:
    def __init__(self, runs, engine, minutes):
        self.runs, self.engine, self.minutes = runs, engine, minutes
        self.shared = link.folder(runs)
        self.folder = self.shared / "gate" / time.strftime("%Y%m%dT%H%M%S")
        self.installed = app._installed(runs)
        if self.installed is None:
            raise SystemExit("The plugin isn't installed yet. Run integrations/boundary_lab/install.py first.")
        if self.installed["command"][1:] != ["-m", "blab.cli", "gui"]:
            raise SystemExit("The robot needs a source folder of Boundary Lab, not the installed program.")
        self.lines, self.window, self.distance, self.n = [], None, None, 0

    def line(self, what, value, limit=None, ok=None):
        ok = (value <= limit) if ok is None else bool(ok)
        shown = f"{value:.4f}" if isinstance(value, float) else str(value)
        self.lines.append({"what": what, "value": value, "limit": limit, "ok": ok})
        print(f"  {'PASS' if ok else 'FAIL'}  {what}: {shown}" + (f" (limit {limit})" if limit is not None else ""), flush=True)

    # ---------------------------------------------------------------- the window

    def robot(self):
        self.n += 1
        self.window = Window(self.folder / f"window{self.n}", self.minutes)
        return {**self.installed, "command": [self.installed["command"][0], str(ROOT / "integrations/boundary_lab/robot.py"),
                                              str(self.window.folder), self.engine]}

    def send(self, run, design, distance):
        """HornFab's own button, except that the window it opens has the robot in it."""
        if self.window and link.panel_open(self.runs) and self.distance != distance:
            # An open project keeps its own distance, and then nothing is the same test. So a new project, in the same warm window.
            self.distance = distance
            self.window.state.pop("status", None)
            self.load_here(link.save_starter(self.runs, link.recipe(data._resolve_run(self.runs, run), run, design)))
            return self.window.ready(design, 5)
        fresh = not link.panel_open(self.runs)
        self.distance = distance if fresh else self.distance
        app._started.clear()
        app._installed = lambda _runs, r=self.robot() if fresh else self.installed: r
        app.send(self.runs, {"run": run, "design": design})
        if not fresh:
            self.window.state.pop("status", None)
        self.window.ready(design, 5)

    def load_here(self, project):
        """Another project in the open window. Boundary Lab asks about unsaved changes, and the robot may drop its own."""
        self.window.do("discard")
        time.sleep(1)
        link.hand_over_project(self.runs, project)

    def reopen(self, project):
        with open(self.shared / "boundary_lab.log", "ab") as log:
            subprocess.Popen([*self.robot()["command"], str(project)], cwd=self.installed["cwd"], stdin=subprocess.DEVNULL, stdout=log,
                             stderr=subprocess.STDOUT, start_new_session=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def solve(self) -> dict:
        had = len(link.results(self.runs, 10**9))
        began = time.time()
        self.window.do("solve")
        row = self.window.wait("the score", lambda: next(iter(link.results(self.runs, 10**9)[had:]), None))
        self.window.wait("the panel to show it", lambda: str(self.window.state.get("status", "")).startswith("Saved in HornFab"), 1)
        row["trip_s"] = round(time.time() - began, 1)
        return row

    # ---------------------------------------------------------------- the trips

    def there_and_back(self, run, design):
        rec = link.recipe(data._resolve_run(self.runs, run), run, design)
        print(f"\n{rec['horn']['type']} ({design} from {rec['horn']['name']})", flush=True)
        self.send(run, design, rec["solve"]["distance_m"])
        self.window.do("frequencies", **{k: rec["solve"][k] for k in ("min_hz", "max_hz", "count")})
        time.sleep(2)
        row = self.solve()
        self.window.do("picture", to=str(self.folder / f"{design}.png"))
        self.line(f"{design} came back as itself, on the same mesh", row["design"], ok=row["design"] == design)
        self.against_ours(row)
        there = data._resolve_run(self.runs, run) / "designs" / design
        if row["fair"]:                                    # the archived solve has these very frequencies
            back = load_response(self.runs / row["run"] / "designs" / design / "response.npz")
            for k, v in compare(back, load_response(there / "response.npz")).items():
                self.line(f"{design} against the archived solve, {k.replace('_db', '')} dB", v, BEAM_DB)
            self.line(f"{design} score against the archived one", abs(row["score"] - row["parent"]["same_points"]), SCORE)
        else:
            print("        not compared with the archived score: " + " ".join(row["notes"]))
        return rec, row

    def against_ours(self, row):
        score, ours = our_engine(self.runs, row, self.folder)
        back = load_response(self.runs / row["run"] / "designs" / row["design"] / "response.npz")
        for k, v in compare(back, ours).items():
            self.line(f"{row['design']} against our engine now, {k.replace('_db', '')} dB", v, BEAM_DB)
        self.line(f"{row['design']} score {row['score']:.4f} against our engine's {score:.4f}", abs(row["score"] - score), SCORE)
        wide = " x ".join(f"{x:.0f}" for x in row.get("width_deg") or [] if x is not None)
        print(f"        {row['trip_s']} s from Solve to score. {wide} degrees, DI {row.get('di_db') or float('nan'):.1f} dB")

    def change_it(self, rec):
        print("\nChanged in Boundary Lab", flush=True)
        for s in rec["sliders"][:6]:
            now = (float(rec["knobs"][s["key"]]) - s["lo"]) / (s["hi"] - s["lo"])
            self.window.state.pop("status", None)
            self.window.do("slide", key=s["key"], at=now + (0.15 if now < 0.5 else -0.15))
            try:
                self.window.ready(minutes=3)
            except Stop as exc:
                print(f"        {s['label']}: {exc}")
                continue
            row = self.solve()
            self.line(f"{s['label']} moved, filed as a new horn", row["design"], ok=row["edited"])
            self.line("and compared fairly with the stored horn", str(self.window.state.get("against")), ok=row["fair"])
            self.against_ours(row)
            return row
        raise Stop("none of the first sliders gave a horn that can be drawn")

    def save_reopen_kill(self, rec, row):
        print("\nSaved, reopened, and the scoring killed half way", flush=True)
        kept, project = self.window.state.get("knobs"), self.folder / "saved.blab"
        self.window.do("save", to=str(project))
        self.window.wait("the project to be saved", lambda: self.window.state.get("saved"), 2)
        self.window.close()
        self.window.wait_closed(self.runs)
        self.reopen(project)
        self.window.wait("the panel", lambda: self.window.state.get("knobs"), 5)
        self.line("the reopened project still holds the changed horn", row["design"], ok=self.window.state["knobs"] == kept)
        lo, hi = rec["solve"]["min_hz"], rec["solve"]["max_hz"]
        time.sleep(3)
        self.window.do("frequencies", min_hz=lo, max_hz=max(lo + 10, int((lo * hi) ** 0.5)), count=4)
        time.sleep(2)
        had = len(link.results(self.runs, 10**9))
        self.window.do("solve")
        caught = kill_scoring(self.shared, 60 * self.minutes)
        self.line("HornFab's scoring was killed", caught, ok=caught)
        said = self.window.wait("the panel to say so", lambda: "The solve is safe" in str(self.window.state.get("status")), 1, may_fail=True)
        self.line("the panel says the solve is safe, and it is on disk", said, ok=any((self.shared / "from_bl").glob("*.npz")))
        self.window.close()
        self.window.wait_closed(self.runs)
        self.reopen(project)
        again = self.window.wait("the solve to be sent again", lambda: next(iter(link.results(self.runs, 10**9)[had:]), None), 5, may_fail=True)
        self.line("the next start filed it by itself, as the same horn", again["design"], ok=again["design"] == row["design"])

    def lists(self, horn):
        """My horns, New horn and the goal, used the way a person does."""
        print("\nPicked in the panel: a stored horn, a goal, and five horn types for it", flush=True)
        self.window.wait("the lists", lambda: self.window.state.get("lists"), 2, may_fail=True)
        self.window.do("tab", at=1)
        time.sleep(2)
        self.window.do("picture", to=str(self.folder / "my_horns.png"))
        self.load(1, horn, horn)
        self.line("a horn picked under My horns is drawn", horn, ok=True)
        self.window.state.pop("status", None)
        self.window.do("goal", id=GOAL)
        self.window.wait("the goal to change", lambda: self.window.state.get("goal_id") == GOAL and self.window.state.get("status") == "Ready to solve"
                         and self.window.state.get("busy") is False, 2)
        self.window.do("tab", at=2)
        time.sleep(1)
        self.window.do("picture", to=str(self.folder / "new_horn.png"))
        for kind in TYPES:
            rec = library.horn(self.runs, {"type": kind, "goal": GOAL})["recipe"]
            print(f"\n{rec['horn']['name']}", flush=True)
            self.load(2, f"{rec['horn']['name']} {kind}", rec["horn"]["design"])
            self.line(f"{rec['horn']['name']} is judged by the goal picked before it", self.window.state.get("goal_id"), ok=self.window.state.get("goal_id") == GOAL)
            self.window.do("frequencies", **{k: rec["solve"][k] for k in ("min_hz", "max_hz", "count")})
            time.sleep(1.5)
            row = self.solve()
            self.window.do("picture", to=str(self.folder / f"type_{kind}.png"))
            self.line("the goal's name stands next to the score", row["goal"], ok=row["goal"] in str(self.window.state.get("judged")) and row["goal"] == rec["goal"]["name"])
            self.against_ours(row)
            self.line("and it is in HornFab's list of runs", row["run"], ok=any(s["id"] == row["run"] for s in data.list_runs(self.runs)))

    def night(self):
        """Last night's files: each opens with its plots, fast, and still knows its horn."""
        got = link._read(self.shared / "nights" / "latest.json") or {}
        if len(got.get("horns") or []) < 5:
            raise Stop("no files from a night. Run: python -m hornlab_search.system.boundarylab.link night runs")
        print(f"\nThe night of {got['night']}, opened from the panel's own list", flush=True)
        state = lambda k, what: (self.window.state.get(k) or {}).get(what)  # noqa: E731
        first = got["horns"][0]
        if self.window and link.panel_open(self.runs):     # keep a warm window
            self.window.state.pop("horn", None)
            self.load_here(first["file"])
            self.window.wait("the first file", lambda: state("horn", "design") == first["design"], 2, may_fail=True)
        else:
            self.reopen(first["file"])                     # a window to start from; the clock runs for the list
        self.window.wait("this night in the list", lambda: self.window.state.get("lists") and self.window.state.get("night") == got["night"], 2, may_fail=True)
        self.window.do("tab", at=1)
        time.sleep(1)
        self.window.do("picture", to=str(self.folder / "last_night.png"))
        for i, h in enumerate([*got["horns"][1:], first]):
            before, began = state("drawn", "run"), time.time()
            self.window.do("find", at=1, text=h["design"], night=True)
            self.window.wait("the plots", lambda: state("drawn", "plots") and state("drawn", "run") != before and state("horn", "design") == h["design"], 1, may_fail=True)  # noqa: B023
            self.line(f"{h['name']} opened with its plots drawn, seconds", round(time.time() - began, 2), OPEN_S)
            self.line("and it still knows its horn and run", h["design"], ok=state("horn", "run") == h["run"] and state("drawn", "solved") > 5)
            time.sleep(1)
            self.window.do("picture", to=str(self.folder / f"night_{i + 1}.png"))
        rec = link.recipe(data._resolve_run(self.runs, first["run"]), first["run"], first["design"])
        self.window.do("frequencies", **{k: rec["solve"][k] for k in ("min_hz", "max_hz", "count")})
        time.sleep(1.5)
        row = self.solve()                                 # the horn itself first, then a change is the same test
        self.line("solved again, it is the same horn from the same run", row["design"], ok=row["design"] == first["design"] and row["parent"]["run"] == first["run"])
        self.against_ours(row)
        if rec["sliders"]:
            row = self.change_it(rec)
            self.line("the change is compared with the right parent", row["parent"]["design"], ok=row["parent"]["design"] == first["design"] and row["parent"]["run"] == first["run"])
        else:
            print("        this night's horns have no free dimensions, so there is no slider to move")

    def speaker(self, name):
        """The button on a speaker's page: one project, solved with its own Solve button, the score back in HornFab."""
        print(f"\n{name}, a whole speaker with its real woofer and the air in the box", flush=True)
        warm = bool(self.window) and link.panel_open(self.runs)
        app._installed = lambda _runs, r=self.installed if warm else self.robot(): r
        worker.shutdown(verify=True)                       # our own engine, here for the comparison. A speaker needs the whole card
        self.window.do("discard") if warm else None
        log = lambda: app._speakers(self.runs)  # noqa: E731
        had, began = len(log()), time.time()
        got = app.speaker(ROOT, self.runs, {"name": name})
        self.window.wait("the speaker", lambda: "woofer" in (self.window.state.get("project") or {}).get("channels", []) and self.window.state.get("busy") is False, 3, may_fail=True)
        shown = self.window.state["project"]
        self.line(f"built and open with horn, box and the {got['setting']} crossover, seconds", round(time.time() - began, 1), 60.0)
        self.line("both parts are tabs, each driver has its own channel", f"{shown['tabs']} {shown['channels']}", ok=len(shown["tabs"]) == 2 and {"horn", "woofer"} <= set(shown["channels"]))
        if warm:
            self.line("in the window that was already open", got["sent"], ok=got["sent"] == "panel")
        time.sleep(2)
        self.window.do("solve")
        row = self.window.wait("the speaker's score", lambda: next(iter(log()[had:]), None))
        self.window.wait("the panel to show it", lambda: "whole speaker" in str(self.window.state.get("judged")), 1)
        time.sleep(1)
        self.window.do("picture", to=str(self.folder / "speaker.png"))
        case = ROOT / "system_runs" / "boundary_lab" / "cases" / row["filed"] / "case"
        again = link_speaker._score(case, data._resolve_run(self.runs, link_speaker.find(ROOT, name).horn_run) / "designs" / link_speaker.find(ROOT, name).case["design_hash"])
        self.line(f"speaker score {row['score']:.3f} is what HornFab's own scorer gives the filed speaker", abs(row["score"] - again["score"]), SCORE)
        self.line("nothing was changed on the way", json.loads((case / "case.json").read_text(encoding="utf-8"))["boundary_lab"]["as_sent"],
                  ok=json.loads((case / "case.json").read_text(encoding="utf-8"))["boundary_lab"]["as_sent"] is True)
        print(f"        HornFab's own solve, without the box air, scores {row['own_score']:.3f}. {round(time.time() - began)} s in all")

    def load(self, tab, text, design):
        self.window.state.pop("status", None)
        self.window.do("find", at=tab, text=text)
        self.window.ready(design, 3)

    # ---------------------------------------------------------------- the report

    def report(self, stopped=None):
        ok = not stopped and all(x["ok"] for x in self.lines)
        rows = link.results(self.runs, 10**9)
        meta = link._read(self.runs / rows[-1]["run"] / "designs" / rows[-1]["design"] / "boundary_lab.json", {}) if rows else {}
        out = {"ok": ok, "stopped": stopped, "engine": meta.get("engine"), "app": meta.get("app"), "platform": sys.platform, "lines": self.lines}
        (self.folder / "report.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
        text = [f"# Boundary Lab link, gate run {self.folder.name}", "", f"**{'PASSED' if ok else 'FAILED'}**" + (f": {stopped}" if stopped else ""), "",
                f"Boundary Lab `{(meta.get('app') or {}).get('commit')}`, engine {meta.get('engine')}, {sys.platform}.", "",
                "| | What | Value | Limit |", "|---|---|---|---|"]
        text += [f"| {'pass' if x['ok'] else '**FAIL**'} | {x['what']} | {x['value'] if not isinstance(x['value'], float) else format(x['value'], '.4f')} | "
                 f"{'' if x['limit'] is None else x['limit']} |" for x in self.lines]
        (self.folder / "report.md").write_text("\n".join(text) + "\n", encoding="utf-8")
        print(f"\n{'PASSED' if ok else 'FAILED'}  {sum(x['ok'] for x in self.lines)} of {len(self.lines)} lines. {self.folder / 'report.md'}")
        return 0 if ok else 1

    def clean(self, before):
        """Nothing of Boundary Lab stays behind once its window is closed, and the card is as free as before."""
        end = time.time() + 40
        worker.shutdown(verify=True)                       # our own engine, started here for the comparison
        while (left := left_behind(self.installed["cwd"])) and time.time() < end:
            time.sleep(1)
        self.line("nothing of Boundary Lab is left running", ", ".join(left) or "nothing", ok=not left)
        after = card_mb(self.installed["cwd"])
        while before is not None and after - before > CARD_MB and time.time() < end:
            time.sleep(1)
            after = card_mb(self.installed["cwd"])
        if before is not None:
            self.line("graphics card memory left behind, in MB", after - before, CARD_MB)

    def run(self, horns, only=None):
        self.folder.mkdir(parents=True, exist_ok=True)
        stopped, before = None, card_mb(self.installed["cwd"])
        try:
            for run, _design in horns:                     # better now than after the first solve
                _backend(config_mod.load_config(data._resolve_run(self.runs, run) / "config.yaml"))
            if only == "night":
                self.night()
            elif only == "speaker":
                self.speaker("wrap051")
            elif only == "lists":
                self.send(*horns[0], link.recipe(data._resolve_run(self.runs, horns[0][0]), *horns[0])["solve"]["distance_m"])
            else:
                for run, design in horns:
                    rec, _row = self.there_and_back(run, design)
                self.save_reopen_kill(rec, self.change_it(rec))
            if only in (None, "lists"):
                self.lists(horns[0][1])
            if only is None:                               # all in the window that is open, so the solver starts cold only where a restart is the test
                self.speaker("wrap051")
                self.night()
        except Exception as exc:  # noqa: BLE001 - a crash still closes the window and still leaves a report
            stopped = str(exc) or type(exc).__name__
            if not isinstance(exc, Stop):
                traceback.print_exc()
            print(f"\nSTOPPED: {stopped}")
        finally:
            if self.window:
                self.window.do("picture", to=str(self.folder / "last.png"))
                time.sleep(1)
                self.window.close()
            try:
                self.clean(before)
            except Exception as exc:  # noqa: BLE001 - the report says so, whatever it was
                self.line("cleaning up", str(exc), ok=False)
        return self.report(stopped)


def main() -> int:
    ap = argparse.ArgumentParser(description="Test the Boundary Lab link for real.")
    ap.add_argument("--horn", nargs=2, action="append", metavar=("RUN", "DESIGN"), help="use these instead of picking three")
    ap.add_argument("--runs", type=Path, default=ROOT / "runs")
    ap.add_argument("--only", choices=("lists", "night", "speaker"),
                    help="only the part that picks a goal and builds five horn types, last night's files, or a whole speaker")
    ap.add_argument("--engine", default="auto", help="beat_cuda or beat_cpu; default: what Boundary Lab is set to")
    ap.add_argument("--minutes", type=float, default=30, help="longest wait for one solve (the first one also prepares Julia)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")      # a redirected Windows console can't print every letter
    runs = a.runs.resolve()
    gate = Gate(runs, a.engine, a.minutes)
    if link.panel_open(runs):
        print("Close Boundary Lab first: the robot needs its own window.")
        return 1
    try:
        with gpu_lock("boundary lab link gate", runs, "refuse"):
            horns = a.horn or ([] if a.only in ("night", "speaker") else pick(runs, 1 if a.only else 3))
            if not horns and a.only not in ("night", "speaker"):
                print("No stored horn fits. Give some with --horn RUN DESIGN.")
                return 1
            return gate.run(horns, a.only)
    except GpuBusyError as exc:
        print(exc)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
