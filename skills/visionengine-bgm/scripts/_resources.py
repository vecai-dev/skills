"""Measure the render budget: cgroup memory/CPU, disk, and a max cue length.

Stdlib only.  The numbers in PROFILES come from the 2026-12 benchmark in the
platform image (4 GiB / 2 vCPU, nine-part orchestral cue, `--jobs 1`) and are
deliberately the *measured* peaks; a 1.2 safety factor and a backend reserve
are applied on top before a duration is recommended.

The same module is used by `doctor.py` (show the budget), `resources.py`
(machine-readable / human-readable output) and `pipeline.py` (refuse a render
that cannot fit).  No environment variable can raise the cap.
"""
from __future__ import annotations

import ctypes
import json
import os
import shutil
import sys
from pathlib import Path

GIB = 1024 ** 3
MIB = 1024 ** 2
SAFETY = 1.2
RESERVE_BYTES = {"cloud": 1 * GIB, "local": 512 * MIB}
MIN_RENDER_BYTES = 2 * GIB
TEN_MIN_MIN_BYTES = 8 * GIB

# Measured: 30 s / 3 min / 5 min / 10 min orchestral cues, image 0.0.198.
# target_seconds is what the user asked for; actual_seconds is the rendered
# music (including the tail), which is what `studio.py validate` reports.
PROFILES = (
    {"label": "30s", "target_seconds": 30, "actual_seconds": 32,
     "peak_bytes": 768 * MIB, "wall_seconds": 87, "disk_bytes": 667 * 1024 ** 2},
    {"label": "3min", "target_seconds": 180, "actual_seconds": 193,
     "peak_bytes": int(1.91 * GIB), "wall_seconds": 281, "disk_bytes": int(3.2 * GIB)},
    {"label": "5min", "target_seconds": 300, "actual_seconds": 313,
     "peak_bytes": int(2.42 * GIB), "wall_seconds": 433, "disk_bytes": int(5.1 * GIB)},
    {"label": "10min", "target_seconds": 600, "actual_seconds": 609,
     "peak_bytes": 4 * GIB, "wall_seconds": 894, "disk_bytes": 10 * GIB},
)

_CGROUP_V2_MEMORY_MAX = Path("/sys/fs/cgroup/memory.max")
_CGROUP_V2_MEMORY_CURRENT = Path("/sys/fs/cgroup/memory.current")
_CGROUP_V2_CPU_MAX = Path("/sys/fs/cgroup/cpu.max")
_CGROUP_V1_MEMORY_MAX = Path("/sys/fs/cgroup/memory/memory.limit_in_bytes")
_CGROUP_V1_MEMORY_CURRENT = Path("/sys/fs/cgroup/memory/memory.usage_in_bytes")
_CGROUP_V1_CPU_QUOTA = Path("/sys/fs/cgroup/cpu/cpu.cfs_quota_us")
_CGROUP_V1_CPU_PERIOD = Path("/sys/fs/cgroup/cpu/cpu.cfs_period_us")


def format_bytes(value: int | None) -> str:
    if value is None:
        return "unknown"
    if value >= GIB:
        return f"{value / GIB:.1f} GiB"
    if value >= MIB:
        return f"{value / MIB:.0f} MiB"
    return f"{value} B"


def format_seconds(value: float) -> str:
    if value <= 0:
        return "0s"
    total = int(round(value))
    minutes, seconds = divmod(total, 60)
    if minutes and seconds:
        return f"{minutes}m{seconds:02d}s"
    if minutes:
        return f"{minutes}min"
    return f"{seconds}s"


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return None


def _read_int(path: Path) -> int | None:
    text = _read_text(path)
    if text in (None, "", "max"):
        return None
    try:
        value = int(text)
    except ValueError:
        return None
    # cgroup v1 writes a huge number for "unlimited".
    if value <= 0 or value >= (1 << 60):
        return None
    return value


def _windows_memory_bytes() -> int | None:
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    try:
        status = MEMORYSTATUSEX()
        status.dwLength = ctypes.sizeof(status)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return None
        return int(status.ullTotalPhys)
    except (AttributeError, OSError, ValueError):
        return None


def host_memory_bytes() -> int | None:
    """Total physical memory, used when no cgroup limit is visible."""
    text = _read_text(Path("/proc/meminfo"))
    if text:
        for line in text.splitlines():
            if line.startswith("MemTotal:"):
                parts = line.split()
                if len(parts) >= 2:
                    try:
                        return int(parts[1]) * 1024
                    except ValueError:
                        pass
    if os.name == "nt":
        return _windows_memory_bytes()
    try:
        return int(os.sysconf("SC_PHYS_PAGES")) * int(os.sysconf("SC_PAGE_SIZE"))
    except (AttributeError, OSError, ValueError):
        return None


def memory_limit(mode: str) -> tuple[int, str]:
    """Return (bytes, source). Cloud without a cgroup limit assumes 4 GiB."""
    value = _read_int(_CGROUP_V2_MEMORY_MAX)
    if value is not None:
        return value, "cgroup v2"
    value = _read_int(_CGROUP_V1_MEMORY_MAX)
    if value is not None:
        return value, "cgroup v1"
    host = host_memory_bytes()
    if mode == "cloud":
        # Never trust the host's 64-256 GiB when the container limit is hidden:
        # that would recommend a 10-minute cue for a 4 GiB instance.
        return 4 * GIB, "no cgroup limit, assuming 4 GiB"
    if host:
        return host, "host"
    return 4 * GIB, "unknown, assuming 4 GiB"


def memory_current() -> int | None:
    return _read_int(_CGROUP_V2_MEMORY_CURRENT) or _read_int(_CGROUP_V1_MEMORY_CURRENT)


def cpu_limit() -> tuple[float, str]:
    text = _read_text(_CGROUP_V2_CPU_MAX)
    if text:
        parts = text.split()
        if len(parts) >= 2 and parts[0] != "max":
            try:
                return float(parts[0]) / float(parts[1]), "cgroup v2"
            except (ValueError, ZeroDivisionError):
                pass
    quota = _read_int(_CGROUP_V1_CPU_QUOTA)
    period = _read_int(_CGROUP_V1_CPU_PERIOD)
    if quota is not None and period:
        return quota / period, "cgroup v1"
    return float(os.cpu_count() or 1), "host"


def disk_free(path: Path) -> int | None:
    try:
        return shutil.disk_usage(path).free
    except OSError:
        return None


def detect_mode(cwd: Path | None = None) -> str:
    text = str(Path(cwd or Path.cwd()).resolve())
    if Path("/vec/tools/ve-bgm").is_dir():
        return "cloud"
    if text.startswith("/vec/") or "/sys-veconline" in text or "/sys-skills" in text:
        return "cloud"
    return "local"


def recommend(memory_limit_bytes: int, cpu: float, mode: str,
              disk_free_bytes: int | None = None) -> dict:
    """Pick the longest measured profile that fits with safety + reserve.

    Pure function (no cgroup reads), so it can be tested with 2/4/8 GiB.
    """
    cpu = max(0.1, float(cpu))
    reserve = RESERVE_BYTES.get(mode, RESERVE_BYTES["local"])
    eligible: list[tuple[dict, int]] = []
    for profile in PROFILES:
        if profile["target_seconds"] >= 600 and memory_limit_bytes < TEN_MIN_MIN_BYTES:
            continue
        needed = int(profile["peak_bytes"] * SAFETY) + reserve
        if needed <= memory_limit_bytes:
            eligible.append((profile, needed))

    warnings: list[str] = []
    if not eligible:
        return {
            "mode": mode,
            "memory_limit_bytes": memory_limit_bytes,
            "cpu_limit": cpu,
            "reserve_bytes": reserve,
            "max_seconds": 0,
            "safe_seconds": 0,
            "max_video_seconds": 0,
            "max_music_seconds": 0,
            "expected_wall_seconds": 0,
            "expected_disk_bytes": 0,
            "headroom_bytes": 0,
            "warnings": [
                f"memory limit {format_bytes(memory_limit_bytes)} is below the ~"
                f"{format_bytes(MIN_RENDER_BYTES)} needed for a 30 s render"
            ],
        }

    max_profile, needed = eligible[-1]
    index = PROFILES.index(max_profile)
    safe_profile = PROFILES[index - 1] if index > 0 else max_profile
    target = max_profile["target_seconds"]
    headroom = memory_limit_bytes - needed
    wall = max_profile["wall_seconds"] * max(1.0, 2.0 / cpu)

    if target < 600:
        warnings.append(
            f"single render is capped at {format_seconds(target)} in this environment; "
            "longer videos must be cut or scored in parts"
        )
    if target >= 300:
        warnings.append(
            "run one render per container: two concurrent BGM renders can exhaust "
            f"{format_bytes(memory_limit_bytes)} even when each fits alone"
        )
    if headroom < 256 * MIB and safe_profile["target_seconds"] < target:
        warnings.append(
            f"only {format_bytes(headroom)} headroom at {format_seconds(target)}; "
            f"prefer {format_seconds(safe_profile['target_seconds'])}"
        )
    if cpu < 2:
        warnings.append(
            f"CPU limit {cpu:g} < 2: renders take about {2.0 / cpu:.1f}x longer "
            f"(a {format_seconds(target)} cue about {format_seconds(wall)})"
        )
    expected_disk = max_profile["disk_bytes"]
    if disk_free_bytes is not None:
        if disk_free_bytes < expected_disk:
            warnings.append(
                f"free disk {format_bytes(disk_free_bytes)} is below the estimated "
                f"{format_bytes(expected_disk)} for this cue; free space first"
            )
        elif disk_free_bytes < expected_disk * 1.5:
            warnings.append(
                f"free disk {format_bytes(disk_free_bytes)} is tight for the estimated "
                f"{format_bytes(expected_disk)}; removing r1/cache after delivery helps"
            )

    return {
        "mode": mode,
        "memory_limit_bytes": memory_limit_bytes,
        "cpu_limit": cpu,
        "reserve_bytes": reserve,
        "max_seconds": target,
        "safe_seconds": safe_profile["target_seconds"],
        "max_video_seconds": target,
        "max_music_seconds": max_profile["actual_seconds"] + 10,
        "expected_wall_seconds": int(round(wall)),
        "expected_disk_bytes": expected_disk,
        "headroom_bytes": headroom,
        "warnings": warnings,
    }


def report(cwd: Path | None = None) -> dict:
    """Full budget report for the current container / host."""
    cwd = Path(cwd or Path.cwd()).resolve()
    mode = detect_mode(cwd)
    limit, source = memory_limit(mode)
    current = memory_current()
    cpu, cpu_source = cpu_limit()
    free = disk_free(cwd)
    result = recommend(limit, cpu, mode, free)
    result.update({
        "memory_limit_gib": round(limit / GIB, 2),
        "memory_current_bytes": current,
        "memory_source": source,
        "cpu_source": cpu_source,
        "disk_free_bytes": free,
        "disk_dir": str(cwd),
        "safety_factor": SAFETY,
    })
    if source.startswith(("no cgroup", "unknown")):
        result["warnings"].append(
            f"memory limit source: {source}; treating the environment as "
            f"{format_bytes(limit)}"
        )
    if current is not None and current > limit * 0.5:
        result["warnings"].append(
            f"the container is already using {format_bytes(current)} of "
            f"{format_bytes(limit)}; leave more headroom for the backend"
        )
    return result


def budget_line(result: dict) -> str:
    if result["max_seconds"] <= 0:
        return "Budget: no render (memory too low)"
    return (
        f"Budget: max {format_seconds(result['max_seconds'])} per render "
        f"(safe {format_seconds(result['safe_seconds'])})"
    )


def describe(result: dict, include_warnings: bool = True) -> list[str]:
    lines = [
        f"Runtime:    {result['mode']}",
        f"Memory:     {format_bytes(result['memory_limit_bytes'])} limit, "
        f"{format_bytes(result['memory_current_bytes']) if result.get('memory_current_bytes') else 'n/a'} "
        f"used ({result['memory_source']})",
        f"CPU:        {result['cpu_limit']:g} vCPU ({result.get('cpu_source', 'unknown')})",
    ]
    if result.get("disk_free_bytes") is not None:
        lines.append(
            f"Disk:       {format_bytes(result['disk_free_bytes'])} free at {result['disk_dir']}"
        )
    lines.append(budget_line(result))
    if result["max_seconds"] > 0:
        lines.append("Policy:     --jobs 1; one render per container")
    if include_warnings:
        lines.extend(f"WARNING: {warning}" for warning in result["warnings"])
    return lines


def no_render_message(result: dict) -> str:
    return (
        f"当前环境内存上限 {format_bytes(result['memory_limit_bytes'])} 过低，"
        "无法安全渲染 BGM。\n"
        f"  30 秒配乐约需 {format_bytes(MIN_RENDER_BYTES)} 可用内存；"
        "请提高容器内存，或改用本地环境渲染。"
    )


def over_limit_message(seconds: float, result: dict, source: str = "视频") -> str:
    if result["max_seconds"] <= 0:
        return no_render_message(result)
    return (
        f"{source}时长 {format_seconds(seconds)} 超过当前环境建议的单次上限 "
        f"{format_seconds(result['max_seconds'])}。\n"
        f"  检测到内存 {format_bytes(result['memory_limit_bytes'])}"
        f"（{result['memory_source']}），已预留 "
        f"{format_bytes(result['reserve_bytes'])} 给后端；CPU {result['cpu_limit']:g} 核。\n"
        "  请先把素材剪短到上限内，或分段制作（每段单独渲染，再拼接成片）；\n"
        "  更长视频需要管理员提高 ve-veconline-ai 的内存：8 GiB 可支持单次 10 分钟。"
    )


def disk_for_seconds(seconds: float) -> int:
    """Conservative output+cache estimate, from the measured ~1.1 GiB/min."""
    return max(512 * MIB, int(float(seconds) * 17.5 * MIB + 100 * MIB))


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Show the BGM render budget (memory, CPU, disk, max cue)."
    )
    parser.add_argument("--dir", default=".", help="directory whose disk is checked")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    result = report(Path(args.dir))
    if args.json:
        print(json.dumps(result, indent=1, ensure_ascii=False))
    else:
        print("\n".join(describe(result)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
