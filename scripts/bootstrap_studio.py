"""Automatic environment checker, dependency installer & first-run initializer for CS2 INSIGHT Studio.

Stdlib-only so it can run on any Python 3.11+ interpreter (bundled portable runtime,
local .venv, or system Python) before launching ``cs2cam.webui``.

Strict R18 compliance: NEVER starts, stops, or writes to Steam or CS2 installation paths.
"""
from __future__ import annotations

import argparse
import importlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

REQUIRED_MODULES: tuple[tuple[str, str], ...] = (
    ("demoparser2", "demoparser2"),
    ("numpy", "numpy"),
    ("pandas", "pandas"),
    ("trimesh", "trimesh"),
    ("PIL", "pillow"),
)

OPTIONAL_MODULES: tuple[tuple[str, str], ...] = (
    ("awpy", "awpy"),
    ("scenedetect", "scenedetect"),
    ("cv2", "opencv-python-headless"),
)

CN_MIRROR_URL = "https://pypi.tuna.tsinghua.edu.cn/simple"


def _can_import(module_name: str) -> bool:
    try:
        importlib.import_module(module_name)
        return True
    except Exception:
        return False


def _ensure_src_on_path(repo_root: Path) -> None:
    src_dir = repo_root / "src"
    if src_dir.is_dir():
        s = str(src_dir)
        if s not in sys.path:
            sys.path.insert(0, s)


def _find_uv(repo_root: Path) -> Path | None:
    bundled = repo_root / "runtime" / "uv" / "uv.exe"
    if bundled.is_file():
        return bundled
    found = shutil.which("uv")
    return Path(found) if found else None


def _check_missing(check_optional: bool = True) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    missing_req = [(m, pkg) for m, pkg in REQUIRED_MODULES if not _can_import(m)]
    missing_opt = (
        [(m, pkg) for m, pkg in OPTIONAL_MODULES if not _can_import(m)]
        if check_optional
        else []
    )
    return missing_req, missing_opt


def _run_install_cmd(cmd: list[str], cwd: Path) -> bool:
    print(f"[SETUP] 执行: {' '.join(cmd)}", flush=True)
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    proc = subprocess.run(cmd, cwd=str(cwd), env=env)
    return proc.returncode == 0


def _install_missing(repo_root: Path, pkgs: list[str]) -> bool:
    if not pkgs:
        return True

    py_exe = sys.executable
    uv_exe = _find_uv(repo_root)
    wheels_dir = repo_root / "runtime" / "wheels"
    has_wheels = wheels_dir.is_dir() and any(wheels_dir.glob("*.whl"))

    # 1. Offline wheelhouse first (zero network required)
    if has_wheels:
        print(f"[SETUP] 检测到本地离线依赖包目录 {wheels_dir}，优先离线安装...", flush=True)
        if uv_exe:
            if _run_install_cmd(
                [
                    str(uv_exe),
                    "pip",
                    "install",
                    "--python",
                    py_exe,
                    "--break-system-packages",
                    "--no-index",
                    "--find-links",
                    str(wheels_dir),
                    *pkgs,
                ],
                repo_root,
            ):
                return True
        if _run_install_cmd(
            [
                py_exe,
                "-m",
                "pip",
                "install",
                "--break-system-packages",
                "--no-index",
                "--find-links",
                str(wheels_dir),
                *pkgs,
            ],
            repo_root,
        ):
            return True

    # 2. Online install: try Tsinghua mirror first (fast in CN), then default PyPI
    strategies: list[list[str]] = []
    if uv_exe:
        strategies.append(
            [str(uv_exe), "pip", "install", "--python", py_exe, "--break-system-packages", "--index-url", CN_MIRROR_URL, *pkgs]
        )
        strategies.append([str(uv_exe), "pip", "install", "--python", py_exe, "--break-system-packages", *pkgs])
    strategies.append(
        [py_exe, "-m", "pip", "install", "--break-system-packages", "-i", CN_MIRROR_URL, "--no-warn-script-location", *pkgs]
    )
    strategies.append([py_exe, "-m", "pip", "install", "--break-system-packages", "--no-warn-script-location", *pkgs])

    for cmd in strategies:
        if _run_install_cmd(cmd, repo_root):
            return True
    return False


def _init_workspace(repo_root: Path) -> str:
    """Ensure portable default workspace & directories exist (R18 read-only w.r.t. Steam)."""
    _ensure_src_on_path(repo_root)
    from cs2cam.config import ensure_dirs, load_config

    cfg = load_config()
    ensure_dirs(cfg)
    return str(cfg.get("workspace", ""))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Auto-detect and configure cs2cam Studio runtime.")
    parser.add_argument("--root", default=None, help="cs2cam root directory")
    parser.add_argument("--check-only", action="store_true", help="only verify environment, do not install")
    parser.add_argument("--no-optional", action="store_true", help="skip optional [mesh,style] check")
    args = parser.parse_args(argv)

    repo_root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parent.parent
    _ensure_src_on_path(repo_root)

    if sys.version_info < (3, 11):
        print(
            f"[ERROR] 需要 Python 3.11+，当前版本为 {sys.version.split()[0]} ({sys.executable})",
            file=sys.stderr,
        )
        return 2

    is_bundled = (repo_root / "runtime" / "python").resolve() in Path(sys.executable).resolve().parents
    runtime_tag = "内置免安装 Python" if is_bundled else "本地 Python"
    print(f"[ENV] {runtime_tag} {sys.version.split()[0]} -> {sys.executable}", flush=True)

    missing_req, missing_opt = _check_missing(check_optional=not args.no_optional)

    if not missing_req and not missing_opt:
        if not _can_import("cs2cam"):
            print("[ERROR] 无法导入 cs2cam 包，请确认 src/cs2cam 目录完整。", file=sys.stderr)
            return 3
        ws = _init_workspace(repo_root)
        print(f"[OK] 核心与扩展依赖全部就绪（工作区: {ws}）", flush=True)
        return 0

    if args.check_only:
        if missing_req:
            print(f"[MISSING-REQUIRED] {', '.join(p for _, p in missing_req)}", file=sys.stderr)
        if missing_opt:
            print(f"[MISSING-OPTIONAL] {', '.join(p for _, p in missing_opt)}", file=sys.stderr)
        return 1 if missing_req else 0

    to_install = [pkg for _, pkg in missing_req] + [pkg for _, pkg in missing_opt]
    print(f"[SETUP] 检测到缺失依赖: {', '.join(to_install)}，开始自动安装配置...", flush=True)
    ok = _install_missing(repo_root, to_install)

    # Re-verify after installation
    importlib.invalidate_caches()
    still_req, still_opt = _check_missing(check_optional=not args.no_optional)
    if still_req:
        print(
            f"[ERROR] 核心依赖自动安装失败（仍缺: {', '.join(p for _, p in still_req)}）。\n"
            f"[HINT] 请检查网络连接后重试，或使用包含内置依赖的 win64-portable.zip 完整便携包。",
            file=sys.stderr,
        )
        return 4
    if still_opt and not ok:
        print(
            f"[WARN] 部分可选扩展未安装（{', '.join(p for _, p in still_opt)}），"
            f"核心功能与 NoMesh 离线模式仍可正常启动。",
            flush=True,
        )

    ws = _init_workspace(repo_root)
    print(f"[OK] 自动安装与工作区初始化完成（工作区: {ws}）", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
