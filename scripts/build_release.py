"""Build and audit clean GitHub Release artifacts for cs2cam.

Produces:
- ``dist/cs2cam-<release_label>-github.zip`` (lightweight source-only repo + launchers + docs + recipes; zero binaries)
- ``dist/cs2cam-<version>-py3-none-any.whl`` & ``.tar.gz`` (via ``uv build`` if available)
- ``dist/cs2cam-<release_label>-win64-portable.zip`` (optional ``--portable`` / ``--portable-only`` all-in-one
  Windows bundle with standalone relocatable Python 3.11+ + pre-installed ``[mesh,style]`` dependencies + ``uv.exe``)
- ``dist/SHA256SUMS.txt``

Also performs a strict zero-leakage audit so private/user files (``.dem``, ``.mesh``,
``.mp4``, ``config.json``, ``preferences.json``, etc.) can NEVER enter any release archive.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

FORBIDDEN_EXTS = {".dem", ".vpk", ".exe", ".dll", ".mesh", ".glb", ".gltf", ".npz", ".mp4", ".mov", ".wav", ".tga"}
PORTABLE_FORBIDDEN_EXTS = {".dem", ".vpk", ".mesh", ".glb", ".gltf", ".npz", ".mp4", ".mov", ".wav", ".tga"}
FORBIDDEN_NAMES = {"config.json", "camera_convention.json", "preferences.json", "ui_prefs.json"}
EXCLUDED_REL_PATHS = {"docs/refs-1wantu-bilibili-study.md"}

# Subtrees inside standalone Python that are unneeded for cs2cam WebUI/CLI and inflate zip size
PYTHON_TRIM_SUBDIRS = (
    "Lib/test",
    "Lib/idlelib",
    "Lib/tkinter",
    "Lib/turtledemo",
    "Lib/ensurepip",
    "tcl",
    "libs",
    "include",
    "Doc",
)
PYTHON_TRIM_FILES = (
    "DLLs/tcl90.dll",
    "DLLs/tcl9tk90.dll",
    "DLLs/_tkinter.pyd",
    "DLLs/tk86t.dll",
    "DLLs/tcl86t.dll",
)

BUNDLE_INCLUDES = (
    "src",
    "docs",
    "skills",
    "tests",
    "scripts",
    "pyproject.toml",
    "uv.lock",
    "README.md",
    "CHANGELOG.md",
    "LICENSE",
    "AGENTS.md",
    ".gitignore",
    "config.example.json",
    "launch_studio.bat",
    "launch_studio.ps1",
    ".github",
)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _read_version(repo_root: Path) -> str:
    init_py = repo_root / "src" / "cs2cam" / "__init__.py"
    for line in init_py.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("__version__"):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return "0.0.0"


def _read_release_label(repo_root: Path, version: str) -> str:
    init_py = repo_root / "src" / "cs2cam" / "__init__.py"
    for line in init_py.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("__release_label__"):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return f"Release{version}"


def _collect_release_files(repo_root: Path) -> list[Path]:
    files: list[Path] = []
    for rel in BUNDLE_INCLUDES:
        p = repo_root / rel
        if p.is_file():
            files.append(p)
        elif p.is_dir():
            for fp in sorted(p.rglob("*")):
                if not fp.is_file():
                    continue
                if "__pycache__" in fp.parts or ".pytest_cache" in fp.parts or ".agents" in fp.parts:
                    continue
                if fp.suffix.lower() in {".pyc", ".pyo"}:
                    continue
                rel_posix = fp.relative_to(repo_root).as_posix()
                if rel_posix in EXCLUDED_REL_PATHS:
                    continue
                files.append(fp)
    return files


def audit_files(files: list[Path], repo_root: Path) -> list[str]:
    violations: list[str] = []
    for fp in files:
        rel = str(fp.relative_to(repo_root)).replace("\\", "/")
        if fp.suffix.lower() in FORBIDDEN_EXTS:
            violations.append(f"forbidden extension: {rel}")
        if fp.name.lower() in FORBIDDEN_NAMES:
            violations.append(f"forbidden private file: {rel}")
    return violations


def _detect_standalone_python(explicit_python_home: str | None = None) -> Path:
    if explicit_python_home:
        p = Path(explicit_python_home).resolve()
        if (p / "python.exe").is_file():
            return p
        raise FileNotFoundError(f"--python-home does not contain python.exe: {p}")

    base = Path(sys.base_prefix).resolve()
    if (base / "python.exe").is_file():
        return base
    raise FileNotFoundError(f"Could not locate base Python installation at {base}")


def _build_portable_bundle(
    repo_root: Path,
    files: list[Path],
    out_dir: Path,
    version: str,
    release_label: str,
    python_home: str | None = None,
) -> tuple[Path, dict]:
    """Assemble and smoke-test a zero-install Windows portable zip with Python + all deps."""
    py_base = _detect_standalone_python(python_home)
    uv_bin = shutil.which("uv")
    if not uv_bin:
        raise RuntimeError("Building portable bundle requires `uv` on PATH to install clean wheels.")

    stage_parent = Path(tempfile.mkdtemp(prefix="cs2cam_portable_stage_", dir=str(repo_root.parent)))
    uv_cache = Path(tempfile.mkdtemp(prefix="cs2cam_uv_cache_", dir=str(repo_root.parent)))
    try:
        root_name = f"cs2cam-{release_label}-win64-portable"
        stage_root = stage_parent / root_name
        stage_root.mkdir(parents=True, exist_ok=True)

        # 1. Copy clean repo files
        for fp in files:
            rel = fp.relative_to(repo_root)
            dst = stage_root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(fp, dst)

        # 2. Copy standalone Python runtime (excluding unneeded test/tk/cache bloat)
        runtime_py_dir = stage_root / "runtime" / "python"
        shutil.copytree(
            py_base,
            runtime_py_dir,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", "*.pdb"),
        )
        for sub in PYTHON_TRIM_SUBDIRS:
            shutil.rmtree(runtime_py_dir / sub, ignore_errors=True)
        for rel_f in PYTHON_TRIM_FILES:
            (runtime_py_dir / rel_f).unlink(missing_ok=True)
        # Remove uv's EXTERNALLY-MANAGED marker in our private portable copy so pip/uv can self-heal
        for marker in runtime_py_dir.rglob("EXTERNALLY-MANAGED"):
            marker.unlink(missing_ok=True)

        # Clean out any pre-existing non-stdlib packages except pip/wheel/setuptools if present
        staged_py_exe = runtime_py_dir / "python.exe"
        if not staged_py_exe.is_file():
            raise RuntimeError(f"Staged python.exe missing: {staged_py_exe}")

        # 3. Copy standalone uv.exe into runtime/uv/ for future self-healing / upgrades
        runtime_uv_dir = stage_root / "runtime" / "uv"
        runtime_uv_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(Path(uv_bin), runtime_uv_dir / "uv.exe")

        # 4. Populate staged Python's site-packages with cs2cam[mesh,style] (fast local .venv copy or uv pip install)
        sp_dir = runtime_py_dir / "Lib" / "site-packages"
        venv_sp = repo_root / ".venv" / "Lib" / "site-packages"
        venv_py = repo_root / ".venv" / "Scripts" / "python.exe"
        dev_exclude_prefixes = (
            "pytest",
            "_pytest",
            "iniconfig",
            "pluggy",
            "__pycache__",
            "_editable_impl",
            "__editable__",
        )

        copied_from_venv = False
        if venv_sp.is_dir() and venv_py.is_file():
            # Verify staged Python matches .venv Python major.minor ABI
            v_check = subprocess.run(
                [str(staged_py_exe), "-c", "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')"],
                capture_output=True, text=True,
            )
            v_venv = subprocess.run(
                [str(venv_py), "-c", "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')"],
                capture_output=True, text=True,
            )
            if v_check.returncode == 0 and v_venv.returncode == 0 and v_check.stdout.strip() == v_venv.stdout.strip():
                for item in venv_sp.iterdir():
                    low = item.name.lower()
                    if any(low.startswith(pref) for pref in dev_exclude_prefixes):
                        continue
                    if low.startswith("cs2cam") and (low.endswith(".pth") or low.endswith(".dist-info") or low == "cs2cam"):
                        continue
                    dst = sp_dir / item.name
                    if item.is_dir():
                        if dst.exists():
                            shutil.rmtree(dst, ignore_errors=True)
                        shutil.copytree(
                            item,
                            dst,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
                        )
                    elif item.is_file():
                        shutil.copy2(item, dst)
                # Install cs2cam itself non-editably with zero network: prefer local wheel, else direct package copy
                whl_candidates = sorted(out_dir.glob(f"cs2cam-{version}-*.whl"))
                if whl_candidates:
                    whl_env = dict(os.environ)
                    whl_env["UV_CACHE_DIR"] = str(uv_cache)
                    whl_env["PYTHONUTF8"] = "1"
                    proc = subprocess.run(
                        [
                            uv_bin, "pip", "install",
                            "--python", str(staged_py_exe),
                            "--break-system-packages",
                            "--offline",
                            "--no-deps",
                            "--link-mode", "copy",
                            str(whl_candidates[0]),
                        ],
                        cwd=str(repo_root),
                        env=whl_env,
                        capture_output=True, text=True, encoding="utf-8", errors="replace",
                        timeout=30,
                    )
                    if proc.returncode != 0:
                        raise RuntimeError(f"uv pip install cs2cam wheel failed: {proc.stderr[-600:]}")
                else:
                    shutil.copytree(
                        repo_root / "src" / "cs2cam",
                        sp_dir / "cs2cam",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
                    )
                    dist_info = sp_dir / f"cs2cam-{version}.dist-info"
                    dist_info.mkdir(parents=True, exist_ok=True)
                    (dist_info / "METADATA").write_text(
                        f"Metadata-Version: 2.1\nName: cs2cam\nVersion: {version}\n",
                        encoding="utf-8",
                    )
                    (dist_info / "INSTALLER").write_text("cs2cam-portable\n", encoding="utf-8")
                copied_from_venv = True

        if not copied_from_venv:
            install_env = dict(os.environ)
            install_env["PYTHONUTF8"] = "1"
            install_cmd = [
                uv_bin,
                "pip",
                "install",
                "--python",
                str(staged_py_exe),
                "--break-system-packages",
                "--index-url",
                "https://pypi.tuna.tsinghua.edu.cn/simple",
                "--link-mode",
                "copy",
                f"{repo_root}[mesh,style]",
            ]
            proc = subprocess.run(
                install_cmd,
                cwd=str(repo_root),
                env=install_env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if proc.returncode != 0:
                raise RuntimeError(
                    f"uv pip install into portable runtime failed (rc={proc.returncode}):\n"
                    f"{proc.stdout[-800:]}\n{proc.stderr[-800:]}"
                )

        # Remove bytecode caches, third-party test suites (saves space & removes numpy .npz test fixtures),
        # and any editable .pth files referencing host paths
        for pycache in list(runtime_py_dir.rglob("__pycache__")):
            shutil.rmtree(pycache, ignore_errors=True)
        for pkg_name in ("numpy", "pandas", "pyarrow", "scipy"):
            pkg_dir = sp_dir / pkg_name
            if pkg_dir.is_dir():
                for tdir in list(pkg_dir.rglob("tests")):
                    if tdir.is_dir():
                        shutil.rmtree(tdir, ignore_errors=True)
        for pth in list(sp_dir.glob("*.pth")):
            txt = pth.read_text(encoding="utf-8", errors="ignore")
            if str(repo_root).lower() in txt.lower():
                pth.unlink(missing_ok=True)

        # 5. Isolated clean-PC smoke test (strip host PATH so ONLY bundled runtime is visible)
        clean_ws = stage_parent / "_clean_ws"
        clean_ws.mkdir(parents=True, exist_ok=True)
        clean_env = {
            "SYSTEMROOT": os.environ.get("SYSTEMROOT", r"C:\Windows"),
            "WINDIR": os.environ.get("WINDIR", r"C:\Windows"),
            "COMSPEC": os.environ.get("COMSPEC", r"C:\Windows\System32\cmd.exe"),
            "PATH": r"C:\Windows\System32;C:\Windows",
            "TEMP": str(clean_ws),
            "TMP": str(clean_ws),
            "LOCALAPPDATA": str(clean_ws),
            "APPDATA": str(clean_ws),
            "USERPROFILE": str(clean_ws),
            "PYTHONUTF8": "1",
            "PYTHONNOUSERSITE": "1",
            "PYTHONPATH": str(stage_root / "src"),
        }
        smoke_boot = subprocess.run(
            [str(staged_py_exe), str(stage_root / "scripts" / "bootstrap_studio.py"), "--root", str(stage_root), "--check-only"],
            cwd=str(stage_root),
            env=clean_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if smoke_boot.returncode != 0:
            raise RuntimeError(
                f"Portable clean-PC bootstrap smoke test failed (rc={smoke_boot.returncode}):\n"
                f"{smoke_boot.stdout}\n{smoke_boot.stderr}"
            )
        smoke_ui = subprocess.run(
            [str(staged_py_exe), "-m", "cs2cam.webui", "--help"],
            cwd=str(stage_root),
            env=clean_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if smoke_ui.returncode != 0:
            raise RuntimeError(
                f"Portable clean-PC webui --help failed (rc={smoke_ui.returncode}):\n"
                f"{smoke_ui.stdout}\n{smoke_ui.stderr}"
            )

        # 6. Audit staged files for private data leakage
        staged_files = [p for p in sorted(stage_root.rglob("*")) if p.is_file()]
        bad = []
        for fp in staged_files:
            rel = fp.relative_to(stage_root).as_posix()
            if fp.suffix.lower() in PORTABLE_FORBIDDEN_EXTS:
                bad.append(f"forbidden extension: {rel}")
            if fp.name.lower() in FORBIDDEN_NAMES:
                bad.append(f"forbidden private file: {rel}")
        if bad:
            raise RuntimeError(f"Portable bundle leakage audit failed: {bad[:10]}")

        # 7. Compress into dist/cs2cam-<release_label>-win64-portable.zip
        portable_zip = out_dir / f"{root_name}.zip"
        with zipfile.ZipFile(portable_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for fp in staged_files:
                arcname = f"{root_name}/" + fp.relative_to(stage_root).as_posix()
                zf.write(fp, arcname)

        meta = {
            "python_source": str(py_base),
            "n_files": len(staged_files),
            "smoke_bootstrap": smoke_boot.stdout.strip(),
            "smoke_webui_help_ok": True,
        }
        return portable_zip, meta
    finally:
        shutil.rmtree(stage_parent, ignore_errors=True)
        shutil.rmtree(uv_cache, ignore_errors=True)


def build_release(
    repo_root: Path,
    out_dir: Path,
    check_only: bool = False,
    portable: bool = False,
    portable_only: bool = False,
    python_home: str | None = None,
) -> dict:
    version = _read_version(repo_root)
    release_label = _read_release_label(repo_root, version)
    files = _collect_release_files(repo_root)
    violations = audit_files(files, repo_root)
    if violations:
        return {"ok": False, "version": version, "release_label": release_label, "violations": violations}

    if check_only:
        return {
            "ok": True,
            "version": version,
            "release_label": release_label,
            "check_only": True,
            "n_files_audited": len(files),
            "violations": [],
        }

    out_dir.mkdir(parents=True, exist_ok=True)
    if not portable_only:
        for old_art in list(out_dir.glob("*")):
            if old_art.is_file() and old_art.name != ".gitignore":
                old_art.unlink(missing_ok=True)

    artifacts: list[Path] = []
    uv_build_ok = False
    uv_build_msg = ""

    if not portable_only:
        # 1. Build lightweight GitHub-ready source release zip (zero binaries)
        zip_path = out_dir / f"cs2cam-{release_label}-github.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for fp in files:
                arcname = f"cs2cam-{release_label}/" + str(fp.relative_to(repo_root)).replace("\\", "/")
                zf.write(fp, arcname)
        artifacts.append(zip_path)

        # 2. Build wheel & sdist with uv build if available (CN mirror + bounded timeout)
        uv_bin = shutil.which("uv")
        if uv_bin:
            uv_cache = Path(tempfile.mkdtemp(prefix="cs2cam_uv_cache_", dir=str(repo_root.parent)))
            env = dict(os.environ)
            env["UV_CACHE_DIR"] = str(uv_cache)
            env.setdefault("UV_DEFAULT_INDEX", "https://pypi.tuna.tsinghua.edu.cn/simple")
            try:
                proc = subprocess.run(
                    [uv_bin, "build", "--out-dir", str(out_dir)],
                    cwd=str(repo_root),
                    env=env,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=45,
                )
                uv_build_ok = proc.returncode == 0
                uv_build_msg = (proc.stdout + proc.stderr).strip()[-400:]
            except subprocess.TimeoutExpired:
                uv_build_ok = False
                uv_build_msg = "uv build timed out after 45s (skipped wheel/sdist; zips unaffected)"
            finally:
                shutil.rmtree(uv_cache, ignore_errors=True)
            for art in sorted(out_dir.glob(f"cs2cam-{version}*")):
                if art.suffix in (".whl", ".gz") and art not in artifacts:
                    artifacts.append(art)

        # 3. Verify source zip has zero forbidden files
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = zf.namelist()
            zip_bad = [
                n for n in names
                if Path(n).suffix.lower() in FORBIDDEN_EXTS or Path(n).name.lower() in FORBIDDEN_NAMES
            ]
        if zip_bad:
            return {"ok": False, "version": version, "violations": zip_bad}

    portable_meta: dict | None = None
    if portable or portable_only:
        portable_zip, portable_meta = _build_portable_bundle(
            repo_root, files, out_dir, version, release_label, python_home=python_home
        )
        artifacts.append(portable_zip)

    # Refresh SHA256SUMS.txt over all release artifacts currently in out_dir
    all_dist_artifacts = sorted(
        p for p in out_dir.iterdir()
        if p.is_file() and p.name not in {".gitignore", "SHA256SUMS.txt"}
    )
    sums_lines = [f"{_sha256(a)}  {a.name}" for a in all_dist_artifacts]
    sums_path = out_dir / "SHA256SUMS.txt"
    sums_path.write_text("\n".join(sums_lines) + "\n", encoding="utf-8")

    return {
        "ok": True,
        "version": version,
        "release_label": release_label,
        "n_files_bundled": len(files),
        "uv_build_ok": uv_build_ok,
        "uv_build_msg": uv_build_msg,
        "portable": portable_meta,
        "artifacts": [
            {
                "name": a.name,
                "path": str(a),
                "size_mb": round(a.stat().st_size / (1024.0 * 1024.0), 2),
                "sha256": _sha256(a),
            }
            for a in all_dist_artifacts
        ],
        "sha256sums": str(sums_path),
    }


def main() -> int:
    p = argparse.ArgumentParser(description="Build and audit cs2cam Release artifacts.")
    p.add_argument("--out-dir", default=None, help="output dist directory (default: <repo>/dist)")
    p.add_argument("--check-only", action="store_true", help="audit file list without writing archives")
    p.add_argument("--portable", action="store_true", help="also build Windows all-in-one portable zip with Python + deps")
    p.add_argument("--portable-only", action="store_true", help="only build Windows all-in-one portable zip")
    p.add_argument("--python-home", default=None, help="explicit standalone Python directory for --portable")
    args = p.parse_args()
    repo_root = Path(__file__).resolve().parent.parent
    out_dir = Path(args.out_dir) if args.out_dir else (repo_root / "dist")
    res = build_release(
        repo_root,
        out_dir,
        check_only=args.check_only,
        portable=args.portable,
        portable_only=args.portable_only,
        python_home=args.python_home,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
