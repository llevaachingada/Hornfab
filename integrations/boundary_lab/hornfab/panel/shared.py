"""What the panel and the horn builder share: where HornFab is, the shared folder, and running a HornFab command.

Standard library only. This plugin never imports HornFab; it runs HornFab's own Python and reads the file it leaves.
"""
import json
import os
import subprocess
import time
import uuid
from pathlib import Path

PROTOCOL = 2
MODULE = "hornlab_search.system.boundarylab.link"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
#: Panel-side notes that are not part of a horn's recipe.
PANEL_KEYS = ("draw_on_open", "stored_knobs", "own_goal", "whole", "solved")
#: Designs whose horn needs a second drawing, left by the builder for the panel (see backend.STEP).
draw_again = set()


def settings():
    """``hornfab.json`` beside provider.json, written by the installer: HornFab's python, root and runs folder."""
    path = Path(__file__).resolve().parents[1] / "hornfab.json"
    try:
        s = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ValueError("HornFab isn't set up on this computer. Run the plugin installer from the HornFab folder.") from None
    if not Path(s["python"]).is_file():
        raise ValueError(f"HornFab's Python is no longer at {s['python']}. Run the plugin installer again.")
    return s


def shared_folder(s=None):
    return Path((s or settings())["runs"]) / ".boundary_lab"


def read(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def replace(tmp, path):
    """``os.replace`` that waits its turn: on Windows a virus scanner or a reader can hold either file for a moment."""
    for _ in range(40):
        try:
            return os.replace(tmp, path)
        except PermissionError:
            time.sleep(0.05)
    return os.replace(tmp, path)


def write(path, obj):
    """Write beside, then rename: a reader never sees half a file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex[:8]}")
    tmp.write_text(json.dumps(obj), encoding="utf-8")
    replace(tmp, path)
    return path


def run(args, log):
    """Start HornFab's own Python with ``args``, in the surroundings the installer saw, not Boundary Lab's. Chatter goes to ``log``."""
    s = settings()
    theirs = ("PYTHON", "QT_", "JULIA_", "BLAB_")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(theirs) and k.upper() != "PATH"}
    env |= s.get("env") or {}
    with open(log, "wb") as out:
        return subprocess.Popen([s["python"], *args], cwd=s["root"], env=env, stdin=subprocess.DEVNULL, stdout=out,
                                stderr=subprocess.STDOUT, creationflags=NO_WINDOW, start_new_session=True)


def open_window(installed, project):
    """Another Boundary Lab window on ``project``, started the way the HornFab app starts one."""
    return subprocess.Popen([*installed["command"], str(project)], cwd=installed.get("cwd") or None, stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW, start_new_session=True)


def start(what, target, log):
    """``mesh <folder>`` or ``file <solve.json>``: the two commands of HornFab's link."""
    return run(["-m", MODULE, what, str(target)], log)


class Ask:
    """One question to HornFab (``library`` or ``horn``), answered by a file while Boundary Lab stays usable."""

    def __init__(self, what, question=None):
        self.what, self.folder, self.told = what, shared_folder() / "ask" / uuid.uuid4().hex[:12], False
        write(self.folder / "ask.json", question or {})
        self.process = start(what, self.folder, self.folder / "hornfab.log")

    def answer(self):
        """The answer, once. None while there is none yet."""
        ended = self.process.poll() is not None
        got = None if self.told else read(self.folder / "answer.json")
        if got is None and ended and not self.told:
            got = {"ok": False, "message": "HornFab stopped before it answered: " + last_line(self.folder / "hornfab.log")}
        self.told = self.told or got is not None
        return got

    def over(self):
        """True when nothing more comes. The lists go on drawing pictures after they answered."""
        if self.process.poll() is None:
            return False
        for p in self.folder.glob("*"):
            p.unlink(missing_ok=True)
        try:
            self.folder.rmdir()
        except OSError:
            pass
        return True


def last_line(log):
    try:
        lines = [x for x in Path(log).read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()]
    except OSError:
        lines = []
    return lines[-1][:300] if lines else ""


def recipe(source):
    return {k: v for k, v in source.items() if k not in PANEL_KEYS}


def gpu_in_use(runs):
    """The start time of a HornFab GPU job that is running now, or None. A lock left by a dead job doesn't count."""
    lock = read(Path(runs) / ".gpu.lock")
    if not lock or not _alive(int(lock.get("pid") or 0)):
        return None
    return str(lock.get("start_time") or "")[:16].replace("T", " ") or "unknown"


def _alive(pid):
    if pid <= 0:
        return False
    if os.name == "nt":                          # os.kill(pid, 0) would send Ctrl-C on Windows, so ask the system instead
        import ctypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.restype = ctypes.c_void_p
        h = k.OpenProcess(0x1000, False, pid)
        if not h:
            return ctypes.get_last_error() == 5
        code = ctypes.c_ulong()
        k.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(code))
        k.CloseHandle(ctypes.c_void_p(h))
        return code.value == 259
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        pass
    return True
