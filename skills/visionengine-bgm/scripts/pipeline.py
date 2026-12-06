#!/usr/bin/env python3
"""Build, review and render one piece with music-skill.

    python pipeline.py review  PIECE_DIR
    python pipeline.py render  PIECE_DIR [--name r1] [--jobs 1]

Config: --config, else $MUSIC_SKILL_CONFIG, else the runtime config resolved by
scripts/_env.py (cloud /vec/tools/ve-bgm or local ~/.music-skill).
Answer review questions by adding 'id: reason' lines to decisions in compose.py
(or by fixing the notes), then review again.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import ensure_runtime  # noqa: E402

ensure_runtime(("numpy",))

import _env  # noqa: E402
import _resources  # noqa: E402

SKILL_DIR = _env.SKILL_DIR
S = _env.require_engine()
ENV = dict(os.environ)
ENV["MUSIC_SKILL_SCRIPTS"] = str(S)
ENV["PYTHONDONTWRITEBYTECODE"] = "1"
ENV["PYTHONPATH"] = os.pathsep.join(
    [str(Path(__file__).resolve().parent), str(S), ENV.get("PYTHONPATH", "")]
).rstrip(os.pathsep)


def run(*cmd, cwd):
    return subprocess.run(
        [str(part) for part in cmd], cwd=cwd, text=True, capture_output=True, env=ENV
    )


def run_stream(*cmd, cwd):
    process = subprocess.Popen(
        [str(part) for part in cmd], cwd=cwd, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=ENV,
    )
    lines = []
    assert process.stdout is not None
    for line in process.stdout:
        lines.append(line)
        print(line, end="", flush=True)
    return process.wait(), "".join(lines)


LOCK_STALE_SECONDS = 2 * 60 * 60


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            kernel32.OpenProcess.restype = ctypes.c_void_p
            kernel32.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
            kernel32.GetExitCodeProcess.argtypes = [
                ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong),
            ]
            kernel32.GetExitCodeProcess.restype = ctypes.c_int
            kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
            handle = kernel32.OpenProcess(0x1000, False, int(pid))
            if not handle:
                return False
            try:
                code = ctypes.c_ulong()
                ok = kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
                return bool(ok) and code.value == 259  # STILL_ACTIVE
            finally:
                kernel32.CloseHandle(handle)
        except (AttributeError, OSError, ValueError, OverflowError):
            return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except (OSError, OverflowError):
        return True
    return True


class RenderLock:
    """One BGM render per container. Two 4 GiB instances' worth of FluidSynth do not fit."""

    def __init__(self, path: Path):
        self.path = path
        self.held = False

    def _read(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def acquire(self, project: Path, name: str) -> tuple[bool, dict]:
        now = time.time()
        for _ in range(2):
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
            except FileExistsError:
                holder = self._read()
                if not holder:
                    # Another process may be between O_EXCL and its first write.
                    try:
                        age = now - self.path.stat().st_mtime
                    except OSError:
                        age = 0
                    if age < 5:
                        return False, holder
                try:
                    started = float(holder.get("started") or 0)
                except (TypeError, ValueError):
                    started = 0
                try:
                    pid = int(holder.get("pid") or 0)
                except (TypeError, ValueError):
                    pid = 0
                if (started and now - started > LOCK_STALE_SECONDS) or not _pid_alive(pid):
                    try:
                        self.path.unlink()
                    except FileNotFoundError:
                        pass
                    except OSError:
                        return False, holder
                    continue
                return False, holder
            except OSError as exc:
                return False, {"error": str(exc)}
            payload = {
                "pid": os.getpid(),
                "started": now,
                "project": str(project),
                "name": name,
            }
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False)
            self.held = True
            return True, payload
        return False, self._read()

    def release(self) -> None:
        if not self.held:
            return
        holder = self._read()
        try:
            owner = int(holder.get("pid") or 0)
        except (TypeError, ValueError):
            owner = 0
        if owner == os.getpid():
            try:
                self.path.unlink()
            except OSError:
                pass
        self.held = False


def analysis_duration(project: Path):
    for name in ("an/analysis.json", "analysis.json"):
        path = project / name
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return float(data["duration"]), path
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return None, None


def validated_seconds(text: str):
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            data = json.loads(line)
        except ValueError:
            continue
        value = data.get("seconds") if isinstance(data, dict) else None
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            try:
                return float(value)
            except ValueError:
                pass
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["review", "render"])
    ap.add_argument("piece")
    ap.add_argument("--name", default="r1")
    ap.add_argument("--config")
    ap.add_argument("--jobs", type=int, default=1,
                    help="parts rendered at once; must be 1 (concurrent parts can OOM)")
    a = ap.parse_args()

    d = Path(a.piece).resolve()
    if not d.is_dir():
        sys.exit(f"project directory not found: {d}")
    if d == SKILL_DIR or SKILL_DIR in d.parents or str(d).startswith("/vec/builtin-skills"):
        sys.exit(
            "Do not work inside the skill or the shared plugin cache. "
            "Create the project under the workspace (for example bgm/<name>/)."
        )

    cfg = a.config or os.environ.get("MUSIC_SKILL_CONFIG")
    if not cfg:
        resolved = _env.resolve_config()
        cfg = str(resolved) if resolved else None
    if cfg:
        ENV["MUSIC_SKILL_CONFIG"] = str(cfg)
    elif a.cmd == "render":
        sys.exit(
            "No renderer config found. Cloud: /vec/tools/ve-bgm/configs/<APP_VERSION>.json; "
            "local: ~/.music-skill/local-config.studio.json (see references/setup.md)."
        )

    budget = None
    if a.cmd == "render":
        budget = _resources.report(d)
        print(_resources.budget_line(budget), flush=True)
        if budget["max_seconds"] <= 0:
            sys.exit(_resources.no_render_message(budget))
        if a.jobs > 1:
            sys.exit(
                f"--jobs {a.jobs} is not supported: render one part at a time (--jobs 1). "
                "Concurrent parts add FluidSynth memory and can OOM; the duration cap "
                "is measured with --jobs 1."
            )
        duration, _where = analysis_duration(d)
        if duration is not None and duration > budget["max_video_seconds"] + 0.5:
            sys.exit(_resources.over_limit_message(duration, budget, source="视频"))
        if duration is None:
            print("WARNING: an/analysis.json not found; only the composed cue length will be checked.")

    py = sys.executable
    r = run(py, "compose.py", cwd=d)
    print(r.stdout.strip() or r.stderr.strip())
    if r.returncode:
        sys.exit(1)

    r = run(py, S / "studio.py", "validate", "song.json", cwd=d)
    if "ERROR" in r.stdout + r.stderr:
        print((r.stdout + r.stderr).strip())
        sys.exit(1)

    seconds = None
    if budget is not None:
        seconds = validated_seconds(r.stdout + r.stderr)
        if seconds is not None and seconds > budget["max_music_seconds"] + 0.5:
            sys.exit(_resources.over_limit_message(seconds, budget, source="配乐"))
        if seconds is None:
            print("WARNING: could not read the cue length from validate; relying on the video check.")
        estimate = _resources.disk_for_seconds(seconds or budget["max_music_seconds"])
        free = _resources.disk_free(d)
        if free is not None and free < estimate:
            sys.exit(
                f"磁盘可用 {_resources.format_bytes(free)} 小于本次预计 "
                f"{_resources.format_bytes(estimate)}；请先清理空间（r1/cache 可删）。"
            )

    if a.cmd == "review":
        shutil.rmtree(d / "rv", ignore_errors=True)
        args = [py, S / "studio.py", "review", "song.json", "--output", "rv"]
        if cfg:
            args += ["--config", cfg]
        r = run(*args, cwd=d)
        if r.returncode:
            print((r.stdout + r.stderr).strip())
            sys.exit(r.returncode)
        out = r.stdout
        print(out[out.find("Plan:"):out.find("Style")] if "Plan:" in out else out[-3000:])
        return

    lock_dir = Path("/tmp") if os.name != "nt" and Path("/tmp").is_dir() else Path(tempfile.gettempdir())
    lock = RenderLock(lock_dir / "ve-bgm-render.lock")
    ok, holder = lock.acquire(d, a.name)
    if not ok:
        pid = holder.get("pid", "?")
        detail = f" (pid {pid})" if pid != "?" else ""
        sys.exit(
            f"this container already has a BGM render running{detail}; "
            "wait for it to finish and retry. Two concurrent renders can OOM."
        )
    try:
        shutil.rmtree(d / a.name, ignore_errors=True)
        args = [
            py, S / "studio.py", "round", "song.json",
            "--config", str(cfg), "--output", a.name, "--jobs", str(max(1, a.jobs)),
        ]
        code, out = run_stream(*args, cwd=d)
        if code:
            print(out[-2000:])
            sys.exit(code)
        print("master:", d / a.name / "render" / "master.wav")
    finally:
        lock.release()


if __name__ == "__main__":
    main()
