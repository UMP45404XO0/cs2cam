"""HLAE renderer: zero-write mirv_script_load runner with R18 Steam safety."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import time
from pathlib import Path

from .config import csgo_dir


class SteamSafetyError(RuntimeError):
    """Raised when launching/rendering would violate R18 Steam or VAC safety rules."""


ANTICHEAT_PROCESSES = (
    "faceitclient.exe",
    "faceitservice.exe",
    "5eclient.exe",
    "5ebox.exe",
    "pwclient.exe",
    "pwarena.exe",
    "perfectworldarena.exe",
    "pwac.exe",
    "b5csgo.exe",
)


def _all_process_pids() -> dict[str, set[int]]:
    """Return ``{image_name_lower: {pids}}`` using a single ``tasklist`` call."""
    out: dict[str, set[int]] = {}
    try:
        proc = subprocess.run(
            ["tasklist", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
        for line in (proc.stdout or "").splitlines():
            parts = [p.strip().strip('"') for p in line.split('","')]
            if len(parts) >= 2 and parts[0]:
                try:
                    pid = int(parts[1])
                except ValueError:
                    continue
                out.setdefault(parts[0].lower(), set()).add(pid)
    except Exception:
        pass
    return out


def _running_anticheat_processes() -> list[str]:
    """Detect active third-party competitive anti-cheat clients in a single process snapshot."""
    procs = _all_process_pids()
    return [img for img in ANTICHEAT_PROCESSES if procs.get(img.lower())]


def _record_dir_video_stats(root: Path) -> tuple[int, int]:
    """Return ``(n_video_files, total_video_bytes)`` currently written under ``root``."""
    n = 0
    total = 0
    if not root.is_dir():
        return 0, 0
    for p in root.rglob("*"):
        if p.is_file() and p.suffix.lower() in (".mp4", ".mov", ".mkv", ".avi"):
            n += 1
            try:
                total += p.stat().st_size
            except OSError:
                pass
    return n, total


def _steam_running_appid() -> int:
    """Read-only lookup of HKCU\\Software\\Valve\\Steam\\RunningAppID."""
    try:
        import winreg

        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Valve\Steam",
            0,
            winreg.KEY_READ,
        )
        try:
            val, _ = winreg.QueryValueEx(key, "RunningAppID")
            return int(val or 0)
        finally:
            key.Close()
    except (ImportError, OSError, ValueError, TypeError):
        return 0


def _assert_vac_safe_launch(cmdline: str, command: list[str], js_path: Path | None = None) -> None:
    """Hard pre-launch VAC safety gate: never launch HLAE without full offline isolation."""
    low = cmdline.lower()
    if "-insecure" not in low:
        raise SteamSafetyError("VAC safety abort: -insecure missing from CS2 launch cmdline")
    if "+sv_lan 1" not in low:
        raise SteamSafetyError("VAC safety abort: +sv_lan 1 missing from CS2 launch cmdline")
    if "-afxdisablesteamstorage" not in low:
        raise SteamSafetyError("VAC/Steam safety abort: -afxDisableSteamStorage missing")
    if "-allow_third_party_software" in low:
        raise SteamSafetyError("VAC safety abort: -allow_third_party_software is forbidden")
    if "+connect" in low or " connect " in low:
        raise SteamSafetyError("VAC safety abort: server connect command detected in cmdline")
    if not any(str(arg).startswith("USRLOCALCSGO=") for arg in command):
        raise SteamSafetyError("Steam safety abort: USRLOCALCSGO isolation env missing")
    if js_path is not None and js_path.is_file():
        js_low = js_path.read_text(encoding="utf-8", errors="replace").lower()
        if re.search(r'"\s*connect\s+', js_low):
            raise SteamSafetyError("VAC safety abort: server connect command detected in runner JS")


def _free_gb(path: Path) -> float:
    target = path
    while not target.exists() and target.parent != target:
        target = target.parent
    try:
        return shutil.disk_usage(target).free / (1024**3)
    except OSError:
        return 0.0


def _image_pids(image_name: str) -> set[int]:
    pids: set[int] = set()
    prefix = image_name.lower()
    try:
        proc = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {image_name}", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
        for line in (proc.stdout or "").splitlines():
            parts = [p.strip().strip('"') for p in line.split('","')]
            if len(parts) >= 2 and parts[0].lower().startswith(prefix):
                try:
                    pids.add(int(parts[1]))
                except ValueError:
                    pass
    except Exception:
        pass
    return pids


def _steam_pids() -> set[int]:
    """Return PIDs of running steam.exe processes."""
    return _image_pids("steam.exe")


def _cs2_pids() -> set[int]:
    """Return PIDs of running cs2.exe processes."""
    return _image_pids("cs2.exe")


def _steam_active_process_pid() -> int:
    """Read-only lookup of HKCU\\Software\\Valve\\Steam\\ActiveProcess\\pid.

    Catches an already-running desktop Steam instance even when child
    `tasklist` calls inside a restricted sandbox token cannot enumerate it.
    """
    try:
        import winreg

        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Valve\Steam\ActiveProcess",
            0,
            winreg.KEY_READ,
        )
        try:
            pid, _ = winreg.QueryValueEx(key, "pid")
            return int(pid or 0)
        finally:
            key.Close()
    except (ImportError, OSError, ValueError, TypeError):
        return 0


def _steam_running() -> bool:
    if _steam_pids():
        return True
    active_pid = _steam_active_process_pid()
    if active_pid <= 0:
        return False
    # Under restricted sandbox tokens, tasklist may hide steam.exe itself while
    # still enumerating its child steamwebhelper.exe processes. If neither
    # steam.exe nor steamwebhelper.exe exists, ActiveProcess.pid is stale.
    return bool(_image_pids("steamwebhelper.exe"))


def _steam_registry_writable() -> bool:
    """Read-only probe checking whether HKCU\\Software\\Valve\\Steam is writable.

    Never creates, modifies, or deletes any registry key or value.
    Returns False under restricted sandbox tokens so `-steam` can be omitted.
    """
    try:
        import winreg

        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Valve\Steam",
            0,
            winreg.KEY_SET_VALUE,
        )
        key.Close()
        return True
    except (ImportError, OSError):
        return False


def _cleanup_rogue_steam(pre_pids: set[int], log: list[str]) -> list[int]:
    """Terminate ONLY newly spawned steam.exe PIDs absent from ``pre_pids``.

    Never touches any pre-existing user Steam process.
    """
    rogue = sorted(_steam_pids() - pre_pids)
    killed: list[int] = []
    for pid in rogue:
        log.append(f"R18 watchdog: killing newly spawned rogue steam.exe pid={pid}")
        try:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True, timeout=30)
            killed.append(pid)
        except Exception as exc:
            log.append(f"R18 watchdog failed killing pid={pid}: {exc}")
    return killed


def _find_files(root: Path) -> tuple[list[str], list[str]]:
    videos: list[str] = []
    audios: list[str] = []
    if root.is_dir():
        for p in sorted(root.rglob("*")):
            if not p.is_file():
                continue
            ext = p.suffix.lower()
            if ext in (".mp4", ".mov", ".mkv", ".avi"):
                videos.append(str(p))
            elif ext == ".wav":
                audios.append(str(p))
    return videos, audios


def _resolve_playdemo_arg(demo_src: Path, demo_name: str, csgo_root: Path) -> str:
    """Return a playdemo path without copying or writing anything into csgo_root."""
    src_res = demo_src.resolve()
    root_res = csgo_root.resolve()
    try:
        return src_res.relative_to(root_res).as_posix()
    except ValueError:
        pass
    existing_staged = csgo_root / "replays" / "cs2cam" / f"{demo_name}.dem"
    try:
        if existing_staged.is_file() and existing_staged.stat().st_size == demo_src.stat().st_size:
            return f"replays/cs2cam/{demo_name}.dem"
    except OSError:
        pass
    return src_res.as_posix()


def _rewrite_spec_player_cmd(line: str) -> str:
    """Rewrite quoted ``spec_player`` names to ``cs2cam_spec`` for slot lookup."""
    return re.sub(r'\bspec_player\s+\\?"([^"\\]+)\\?"', r'cs2cam_spec "\1"', line)


def _write_runner_js(
    cfg_path: Path,
    campath_cfgs: list[str],
    js_path: Path,
    playdemo_in_js: str | None = None,
) -> Path:
    """Translate cs2cam_run.cfg + helper cfgs into a self-contained mirv-script JS runner.

    Eliminates copying any cfg/helper files into the CS2 game directory and
    resolves ``spec_player "<name>"`` to controller entity index via AfxHookSource2.
    """
    helpers: dict[str, list[str]] = {}
    for hpath in campath_cfgs or []:
        p = Path(hpath)
        if not p.is_file():
            raise RuntimeError(f"campath helper cfg missing: {p}")
        lines = [
            re.sub(
                r"\bexec\s+(cs2cam_(?:cam_\d+_\d+|pass_\d+))\.cfg\b",
                r"\1",
                _rewrite_spec_player_cmd(ln.strip()),
            )
            for ln in p.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.strip().startswith(("//", "#"))
        ]
        helpers[p.stem] = lines

    setup_lines: list[str] = []
    for raw in cfg_path.read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        if not s or s.startswith(("//", "#")):
            continue
        s = re.sub(r"\bexec\s+(cs2cam_(?:cam_\d+_\d+|pass_\d+))\.cfg\b", r"\1", s)
        # Preserve outer mirv_cmd quoting while routing quoted spec_player names through cs2cam_spec.
        if re.search(r'\bspec_player\s+\\?"[^"\\]+\\?"', s):
            if s.lower().startswith("mirv_cmd "):
                s = re.sub(r'\bspec_player\s+\\"([^"\\]+)\\"', r'cs2cam_spec \\"\1\\"', s)
            else:
                s = _rewrite_spec_player_cmd(s)
        setup_lines.append(s)

    js_lines = [
        '"use strict";',
        "{",
        "  function specPlayerByName(target) {",
        '    const want = String(target || "").replace(/^"+|"+$/g, "").trim().toLowerCase();',
        "    if (!want) return false;",
        "    for (let i = 1; i <= 64; i++) {",
        "      const ent = mirv.getEntityFromIndex(i);",
        "      if (ent !== null && ent.isPlayerController()) {",
        '        const nm = String(ent.getSanitizedPlayerName() || "").trim().toLowerCase();',
        "        if (nm === want) {",
        '          mirv.exec("spec_player " + i);',
        '          mirv.exec("spec_mode 2");',
        "          return true;",
        "        }",
        "      }",
        "    }",
        '    mirv.message("[cs2cam] specPlayerByName miss: " + target + "\\n");',
        "    return false;",
        "  }",
        "  function execLine(ln) {",
        '    const m = /^cs2cam_spec\\s+"([^"]+)"$/i.exec(String(ln || "").trim());',
        "    if (m) { specPlayerByName(m[1]); return; }",
        "    mirv.exec(ln);",
        "  }",
        '  const specKey = "cs2cam_cmd/cs2cam_spec";',
        "  if (globalThis[specKey] !== undefined) {",
        "    try { globalThis[specKey].unregister(); } catch (_) {}",
        "    delete globalThis[specKey];",
        "  }",
        "  const specCmd = new AdvancedfxConCommand((args) => {",
        "    const parts = [];",
        "    for (let i = 1; i < args.argC(); i++) { parts.push(args.argV(i)); }",
        '    specPlayerByName(parts.join(" "));',
        "  });",
        "  globalThis[specKey] = specCmd;",
        '  specCmd.register("cs2cam_spec", "");',
        f"  const helpers = {json.dumps(helpers, ensure_ascii=False, indent=2)};",
        f"  const setupLines = {json.dumps(setup_lines, ensure_ascii=False, indent=2)};",
        "  for (const [cmdName, cmdLines] of Object.entries(helpers)) {",
        '    const key = "cs2cam_cmd/" + cmdName;',
        "    if (globalThis[key] !== undefined) {",
        "      try { globalThis[key].unregister(); } catch (_) {}",
        "      delete globalThis[key];",
        "    }",
        "    const cmd = new AdvancedfxConCommand(() => {",
        "      for (const ln of cmdLines) { execLine(ln); }",
        "    });",
        "    globalThis[key] = cmd;",
        '    cmd.register(cmdName, "");',
        "  }",
        '  mirv.exec("mirv_cmd clear");',
        "  for (const ln of setupLines) { execLine(ln); }",
    ]
    if playdemo_in_js:
        js_lines.append(f"  mirv.exec({json.dumps('playdemo ' + json.dumps(playdemo_in_js), ensure_ascii=False)});")
    js_lines += [
        '  mirv.message("[cs2cam] runner loaded\\n");',
        "}",
        "",
    ]
    js_path.parent.mkdir(parents=True, exist_ok=True)
    js_path.write_text("\n".join(js_lines), encoding="utf-8")
    return js_path


def render_shots(
    demo_name: str,
    config: dict,
    preset: str = "master",
    dry_run: bool = False,
    keep_deathnotice: bool = False,
    keep_steam: bool = False,  # deprecated & ignored: cs2cam never starts or stops Steam (R18)
) -> dict:
    """Render all compiled shots via HLAE using zero-write mirv_script_load mode."""
    del keep_steam
    cfg_dir = Path(config["cfg_dir"])
    compile_meta_path = cfg_dir / "compile_meta.json"
    if not compile_meta_path.is_file():
        raise RuntimeError("compile_meta.json missing; run `cs2cam compile` first")
    compile_meta = json.loads(compile_meta_path.read_text(encoding="utf-8"))
    preset_cfg = json.loads((Path(__file__).parent / "presets" / f"{preset}.json").read_text(encoding="utf-8"))
    analysis_meta = json.loads((Path(config["analysis_dir"]) / demo_name / "meta.json").read_text(encoding="utf-8"))

    hlae_dir = Path(config.get("hlae_dir") or Path(config.get("hlae_exe", "")).parent)
    hlae_exe = Path(config.get("hlae_exe") or hlae_dir / "HLAE.exe")
    hook_dll = hlae_dir / "x64" / "AfxHookSource2.dll"
    cs2_exe = Path(config["cs2_exe"])
    steam_dir = Path(config.get("steam_dir", r"C:\Program Files (x86)\Steam"))
    cfg_path = Path(compile_meta["cfg_path"])
    record_dir = Path(compile_meta["record_dir"])
    csgo_root = csgo_dir(config)
    console_log = csgo_root / "console.log"
    mmcfg_dir = Path(config["workspace"]) / "mmcfg"
    mmcfg_dir.mkdir(parents=True, exist_ok=True)

    log: list[str] = []
    errors: list[str] = []
    if not cfg_path.is_file():
        errors.append(f"cfg missing: {cfg_path}")
    if not hlae_exe.is_file():
        errors.append(f"HLAE.exe missing: {hlae_exe}")
    if not cs2_exe.is_file():
        errors.append(f"cs2.exe missing: {cs2_exe}")
    if not hook_dll.is_file():
        errors.append(f"AfxHookSource2.dll missing: {hook_dll}")
    if config.get("insecure") is not True:
        errors.append("config.insecure is not true")
    direct = (config.get("launchers") or {}).get("direct")
    if direct and Path(direct).is_file():
        if "-insecure" not in Path(direct).read_text(encoding="utf-8", errors="replace"):
            errors.append("launcher file does not contain -insecure")
    free_gb = _free_gb(cs2_exe.parent if cs2_exe.exists() else Path(config["workspace"]))
    if free_gb < 20:
        errors.append(f"free space {free_gb:.1f} GB < 20 GB")
    if errors:
        raise RuntimeError("; ".join(errors))

    width = int(preset_cfg.get("width", 1920))
    height = int(preset_cfg.get("height", 1080))
    demo_src = Path(analysis_meta["demo_path"])
    if not demo_src.is_file():
        alt = csgo_root / "replays" / f"{demo_name}.dem"
        if alt.is_file():
            demo_src = alt
        else:
            alt2 = csgo_root / f"{demo_name}.dem"
            if alt2.is_file():
                demo_src = alt2
            else:
                raise RuntimeError(f"demo file not found: {analysis_meta.get('demo_path')}")

    playdemo_arg = _resolve_playdemo_arg(demo_src, demo_name, csgo_root)
    playdemo_in_js = playdemo_arg if " " in playdemo_arg else None
    js_path = cfg_dir / "cs2cam_run.js"
    _write_runner_js(cfg_path, compile_meta.get("campath_cfgs", []) or [], js_path, playdemo_in_js=playdemo_in_js)
    js_posix = js_path.resolve().as_posix()
    js_arg = f'\\"{js_posix}\\"' if " " in js_posix else js_posix

    reg_writable = _steam_registry_writable()
    play_part = "" if playdemo_in_js else f" +playdemo {playdemo_arg}"
    steam_flag = "-steam " if reg_writable else ""
    cmdline = (
        f"{steam_flag}-insecure -perfectworld -console +sv_lan 1 -afxDisableSteamStorage "
        f"-game csgo -w {width} -h {height} -condebug{play_part} +mirv_script_load {js_arg}"
    )
    command = [
        str(hlae_exe),
        "-customLoader",
        "-noGui",
        "-autoStart",
        "-hookDllPath",
        str(hook_dll),
        "-programPath",
        str(cs2_exe),
        "-cmdLine",
        cmdline,
        "-addEnv",
        f"USRLOCALCSGO={mmcfg_dir}",
        "-addEnv",
        "SteamAppId=730",
    ]
    if reg_writable:
        command += [
            "-addEnv",
            f"SteamPath={steam_dir}",
            "-addEnv",
            "SteamClientLaunch=1",
            "-addEnv",
            "SteamGameId=730",
            "-addEnv",
            "SteamOverlayGameId=730",
        ]
    command_str = subprocess.list2cmdline(command)

    if dry_run:
        return {
            "demo_name": demo_name,
            "preset": preset,
            "dry_run": True,
            "steam_registry_writable": reg_writable,
            "mmcfg_dir": str(mmcfg_dir),
            "record_dir": str(record_dir),
            "cfg_path": str(cfg_path),
            "runner_js": str(js_path),
            "expected_duration_sec": compile_meta.get("expected_duration_sec"),
            "demo_path": str(demo_src),
            "playdemo_arg": playdemo_arg,
            "command": command,
            "command_str": command_str,
            "console_log": str(console_log),
            "console_errors": [],
            "console_log_missing": False,
            "video_files": [],
            "audio_files": [],
            "elapsed_sec": 0.0,
            "exit_code": None,
            "notes": [
                "dry-run only: nothing was launched or copied",
                "zero-write mode: uses mirv_script_load + USRLOCALCSGO without writing to csgo_dir",
                "R18 Steam safety: never auto-starts or stops user Steam",
            ],
        }

    # R18 + VAC single-pass pre-launch safety gate (verify once before launch; no repetitive polling)
    _assert_vac_safe_launch(cmdline, command, js_path=js_path)
    if not _steam_running():
        raise SteamSafetyError(
            "Steam is not running (ActiveProcess.pid=0). Please open Steam normally from your desktop before rendering; "
            "cs2cam never auto-starts Steam (R18)."
        )
    running_ac = _running_anticheat_processes()
    if running_ac:
        raise SteamSafetyError(
            f"VAC/AC safety abort: competitive anti-cheat client(s) running ({', '.join(running_ac)}). "
            "Close all third-party anti-cheat/platform clients before running HLAE offline demo rendering."
        )
    running_appid = _steam_running_appid()
    if running_appid != 0:
        raise SteamSafetyError(
            f"VAC/Steam safety abort: Steam reports RunningAppID={running_appid}. "
            "Close any running Steam game before offline HLAE rendering."
        )
    proc_snap = _all_process_pids()
    existing_cs2 = proc_snap.get("cs2.exe", set())
    if existing_cs2:
        raise RuntimeError(
            f"cs2.exe is already running (pid {sorted(existing_cs2)}); close it before rendering "
            "(a second instance would block the -insecure launch)"
        )
    existing_hlae = proc_snap.get("hlae.exe", set())
    if existing_hlae:
        raise SteamSafetyError(
            f"VAC/HLAE safety abort: stale HLAE.exe already running (pid {sorted(existing_hlae)}); "
            "close it before launching a new offline render."
        )

    pre_steam_pids = set(proc_snap.get("steam.exe", set()))
    active_pid = _steam_active_process_pid()
    if active_pid > 0:
        pre_steam_pids.add(active_pid)
    log.append(f"R18 pre-check: steam_registry_writable={reg_writable} pre_steam_pids={sorted(pre_steam_pids)}")

    # Zero-write mode: keep record_dir inside workspace; never touch csgo_dir.
    record_dir.mkdir(parents=True, exist_ok=True)
    try:
        console_prev_size = console_log.stat().st_size if console_log.is_file() else 0
    except OSError:
        console_prev_size = 0

    n_compiled = max(1, len(compile_meta.get("shots", []) or []))
    timeout = float(compile_meta.get("expected_duration_sec", 10.0)) * 4.5 + n_compiled * 15.0 + 180.0
    start = time.time()
    exit_code = None
    timed_out = False
    stall_reason: str | None = None
    rogue_killed: list[int] = []
    cs2_pids: set[int] = set()
    proc = None
    try:
        proc = subprocess.Popen(
            command,
            cwd=str(hlae_dir),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
        )
        log.append(f"started HLAE pid={proc.pid}")
        appear_deadline = time.time() + 120
        while time.time() < appear_deadline:
            cs2_pids = _cs2_pids()
            if cs2_pids:
                break
            if proc.poll() is not None:
                time.sleep(2)
                cs2_pids = _cs2_pids()
                break
            time.sleep(1.5)
        # Single post-launch R18 rogue-Steam check (avoids spamming tasklist during recording)
        rogue = _cleanup_rogue_steam(pre_steam_pids, log)
        if rogue:
            rogue_killed.extend(rogue)
        if rogue_killed:
            for pid in [*_cs2_pids(), proc.pid]:
                try:
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True, timeout=30)
                except Exception:
                    pass
            exit_code = 1
        elif cs2_pids:
            log.append(f"cs2 started pid={sorted(cs2_pids)}")
            cs2_start_t = time.time()
            deadline = start + timeout
            last_vid_count, last_vid_bytes = 0, 0
            last_vid_growth_t = cs2_start_t
            no_start_limit = 150.0
            stall_limit = 180.0
            while cs2_pids and time.time() < deadline:
                alive = {p for p in cs2_pids if p in _cs2_pids()}
                if not alive:
                    cs2_pids = set()
                    break
                now_t = time.time()
                v_cnt, v_bytes = _record_dir_video_stats(record_dir)
                if v_cnt != last_vid_count or v_bytes != last_vid_bytes:
                    last_vid_count, last_vid_bytes = v_cnt, v_bytes
                    last_vid_growth_t = now_t
                elif last_vid_count == 0 and (now_t - cs2_start_t) >= no_start_limit:
                    stall_reason = f"CS2 启动 {int(no_start_limit)}s 后仍未开始写入视频（可能卡在主界面或 Demo 未加载）"
                    log.append(stall_reason)
                    break
                elif last_vid_count > 0 and (now_t - last_vid_growth_t) >= stall_limit:
                    stall_reason = f"视频输出已停滞超过 {int(stall_limit)}s（可能已达 Demo 末尾返回主界面，未触发 quit）"
                    log.append(stall_reason)
                    break
                time.sleep(3)
            if rogue_killed:
                pass
            elif stall_reason or (cs2_pids and time.time() >= deadline):
                timed_out = True
                for pid in [*cs2_pids, proc.pid]:
                    try:
                        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True, timeout=30)
                    except Exception:
                        pass
                exit_code = 1
            else:
                time.sleep(1)
                rc = proc.poll() if proc.poll() is not None else None
                exit_code = rc if rc is not None else 0
                log.append("cs2 exited")
        else:
            log.append("cs2.exe did not appear after HLAE launch")
            rc = proc.poll()
            exit_code = rc if rc is not None else 1
    finally:
        # Ensure no spawned HLAE or cs2 process is ever left behind after abort/interrupt.
        for pid in sorted(cs2_pids & _cs2_pids()):
            try:
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True, timeout=30)
            except Exception:
                pass
        if proc is not None and proc.poll() is None:
            try:
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True, timeout=30)
            except Exception:
                pass
        extra = _cleanup_rogue_steam(pre_steam_pids, log)
        if extra:
            rogue_killed.extend(extra)
    elapsed = round(time.time() - start, 1)

    console_text = ""
    console_log_missing = True
    if console_log.is_file():
        console_log_missing = False
        try:
            raw_bytes = console_log.read_bytes()
            slice_bytes = raw_bytes[console_prev_size:] if len(raw_bytes) >= console_prev_size else raw_bytes
            console_text = slice_bytes.decode("utf-8", errors="replace")
        except OSError:
            console_text = ""
    console_errors: list[str] = []
    for line in console_text.splitlines():
        low = line.lower()
        if "unknown command" in low or "afxerror" in low or ("mirv" in low and "error" in low):
            if line.strip() and line.strip() not in console_errors:
                console_errors.append(line.strip())
    console_errors = console_errors[-40:]
    videos, audios = _find_files(record_dir)
    if rogue_killed:
        console_errors.append(f"R18 watchdog killed rogue steam.exe PIDs: {sorted(set(rogue_killed))}")
    if stall_reason:
        console_errors.append(stall_reason)
    elif timed_out:
        console_errors.append(f"render timed out after {timeout:.0f}s and was killed")
    if not videos:
        console_errors.append("no video files produced in record_dir")

    result = {
        "demo_name": demo_name,
        "preset": preset,
        "dry_run": False,
        "steam_registry_writable": reg_writable,
        "pre_steam_pids": sorted(pre_steam_pids),
        "post_steam_pids": sorted(_steam_pids()),
        "rogue_steam_killed": sorted(set(rogue_killed)),
        "mmcfg_dir": str(mmcfg_dir),
        "record_dir": str(record_dir),
        "cfg_path": str(cfg_path),
        "runner_js": str(js_path),
        "playdemo_arg": playdemo_arg,
        "command": command,
        "command_str": command_str,
        "console_log": str(console_log),
        "console_errors": console_errors,
        "console_log_missing": console_log_missing,
        "video_files": videos,
        "audio_files": audios,
        "elapsed_sec": elapsed,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "logs": log,
    }
    render_dir = Path(config["render_dir"]) / demo_name
    render_dir.mkdir(parents=True, exist_ok=True)
    (render_dir / "render_meta.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if rogue_killed:
        raise SteamSafetyError(f"R18 aborted render: rogue steam.exe spawned and killed: {sorted(set(rogue_killed))}")
    return result


RENDER_NOTICES: list[dict[str, str]] = [
    {
        "id": "no_close_cs2",
        "level": "critical",
        "title": "切勿手动关闭 CS2 或 HLAE 窗口",
        "detail": "开始后系统会自动拉起离线 CS2 并按运镜脚本逐段录制，录完会自动退出。中途手动关闭会导致成片缺失、黑屏或音画损坏。",
    },
    {
        "id": "no_minimize_lock",
        "level": "quality",
        "title": "不要最小化 CS2、锁屏或切入其他全屏游戏",
        "detail": "渲染期间尽量保持 CS2 窗口处于正常前台/可见渲染状态，不要锁屏、休眠或运行占满 GPU 的全屏程序，以保证 60fps 稳定出片与音画同步。",
    },
    {
        "id": "vac_offline",
        "level": "safety",
        "title": "已强制断开 Valve / VAC 服务器连接",
        "detail": "本次 HLAE 启动强制携带 -insecure +sv_lan 1 -afxDisableSteamStorage 与独立工作区 USRLOCALCSGO 隔离，仅离线回放本地 .dem，绝不连接任何在线服务器。",
    },
    {
        "id": "close_anticheat",
        "level": "safety",
        "title": "提前关闭第三方对战平台与反作弊客户端",
        "detail": "请确认已退出 5E、完美世界竞技平台、FACEIT、B5 等反作弊进程，避免与 HLAE 离线录屏发生冲突。",
    },
    {
        "id": "steam_and_single_instance",
        "level": "critical",
        "title": "保持桌面 Steam 正常运行，且不要提前开着 CS2",
        "detail": "请确保桌面端 Steam 已登录运行且没有运行其他游戏；若已手动打开 CS2 或旧版 HLAE，请先关闭后再开始渲染。",
    },
    {
        "id": "quality_and_disk",
        "level": "quality",
        "title": "高质量成片建议（预设、叠加层与磁盘空间）",
        "detail": "建议关闭显卡 OSD / 录屏叠加层（如 GeForce Experience、OBS、微星小飞机），确保磁盘剩余空间 ≥ 20 GB；正式出片选 master (1080p60)，快速验收选 preview (720p30)。",
    },
]


HLAE_OFFICIAL_LINKS: list[dict[str, str]] = [
    {"label": "HLAE 官网 (advancedfx.org)", "url": "https://www.advancedfx.org/"},
    {"label": "HLAE GitHub 官方下载（最新版）", "url": "https://github.com/advancedfx/advancedfx/releases/latest"},
]

FFMPEG_OFFICIAL_LINKS: list[dict[str, str]] = [
    {"label": "FFmpeg 官网", "url": "https://ffmpeg.org/download.html"},
    {"label": "Windows 静态版 (Gyan.dev)", "url": "https://www.gyan.dev/ffmpeg/builds/"},
]


def _resolve_demo_exists(demo_name: str, config: dict, compile_meta: dict) -> tuple[bool, str]:
    """Check whether the source .dem file required by CS2 playdemo actually exists on disk."""
    if not demo_name:
        return False, "当前未选择 Demo"
    candidates: list[Path] = []
    demos_dir = Path(config.get("demos_dir") or Path(config["workspace"]) / "demos")
    candidates.append(demos_dir / (demo_name if demo_name.lower().endswith(".dem") else f"{demo_name}.dem"))
    if compile_meta.get("demo_path"):
        candidates.append(Path(str(compile_meta["demo_path"])))
    meta_path = Path(config.get("analysis_dir") or Path(config["workspace"]) / "analysis") / demo_name / "meta.json"
    if meta_path.is_file():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if meta.get("demo_path"):
                candidates.append(Path(str(meta["demo_path"])))
        except Exception:
            pass
    for p in candidates:
        try:
            if p.is_file():
                return True, str(p)
        except OSError:
            continue
    return False, str(candidates[0])


def preflight_render_check(demo_name: str, config: dict, preset: str = "preview") -> dict:
    """Read-only R18 & VAC preflight check before launching an HLAE .mp4 render."""
    cfg_dir = Path(config["cfg_dir"])
    compile_meta_path = cfg_dir / "compile_meta.json"
    compile_meta: dict = {}
    compiled_ready = False
    if compile_meta_path.is_file():
        try:
            compile_meta = json.loads(compile_meta_path.read_text(encoding="utf-8"))
            compiled_ready = bool(
                compile_meta.get("demo_name") == demo_name
                and Path(compile_meta.get("cfg_path", "")).is_file()
            )
        except Exception:
            compile_meta = {}
            compiled_ready = False

    hlae_exe_raw = str(config.get("hlae_exe") or "").strip()
    hlae_dir_raw = str(config.get("hlae_dir") or "").strip()
    hlae_dir = Path(hlae_dir_raw) if hlae_dir_raw else (Path(hlae_exe_raw).parent if hlae_exe_raw else Path())
    hlae_exe = Path(hlae_exe_raw) if hlae_exe_raw else (hlae_dir / "HLAE.exe" if hlae_dir_raw else Path())
    hook_dll = hlae_dir / "x64" / "AfxHookSource2.dll" if str(hlae_dir) not in ("", ".") else Path()
    cs2_exe_raw = str(config.get("cs2_exe") or "").strip()
    cs2_exe = Path(cs2_exe_raw) if cs2_exe_raw else Path()
    mmcfg_dir = Path(config["workspace"]) / "mmcfg"

    ffmpeg_cfg = str(config.get("ffmpeg_exe") or "").strip()
    ffmpeg_found = (
        ffmpeg_cfg
        if (ffmpeg_cfg and Path(ffmpeg_cfg).is_file())
        else (shutil.which(ffmpeg_cfg) if ffmpeg_cfg else None)
        or shutil.which("ffmpeg")
        or ""
    )

    insecure_ok = config.get("insecure") is True
    hlae_exe_ok = bool(hlae_exe_raw or hlae_dir_raw) and hlae_exe.is_file()
    hook_dll_ok = bool(hlae_exe_raw or hlae_dir_raw) and hook_dll.is_file()
    hlae_ok = hlae_exe_ok and hook_dll_ok
    cs2_ok = bool(cs2_exe_raw) and cs2_exe.is_file()
    ffmpeg_ok = bool(ffmpeg_found)
    demo_ok, demo_path_info = _resolve_demo_exists(demo_name, config, compile_meta)

    proc_snap = _all_process_pids()
    active_steam_pid = _steam_active_process_pid()
    steam_ok = (
        active_steam_pid > 0
        or bool(proc_snap.get("steam.exe"))
        or bool(proc_snap.get("steamwebhelper.exe"))
    )
    reg_writable = _steam_registry_writable()
    ac_procs = [img for img in ANTICHEAT_PROCESSES if proc_snap.get(img.lower())]
    running_appid = _steam_running_appid()
    existing_cs2 = sorted(proc_snap.get("cs2.exe", set()))
    existing_hlae = sorted(proc_snap.get("hlae.exe", set()))
    free_gb = round(_free_gb(cs2_exe.parent if cs2_exe.exists() else Path(config["workspace"])), 1)
    disk_ok = free_gb >= 20.0

    # Specific HLAE failure sub-diagnosis
    if hlae_ok:
        hlae_detail = f"已就绪：{hlae_exe}（含 x64\\AfxHookSource2.dll）"
        hlae_cause = ""
    elif not hlae_exe_ok:
        hlae_detail = (
            f"未检测到 HLAE.exe（当前配置路径：{hlae_exe_raw or '未填写'}）"
        )
        hlae_cause = "电脑尚未安装 HLAE，或尚未把解压后的 HLAE.exe 路径写入本机配置。"
    else:
        hlae_detail = f"已找到 HLAE.exe，但缺失核心组件 x64\\AfxHookSource2.dll（{hook_dll}）"
        hlae_cause = "HLAE 压缩包解压不完整、下载了不支持 CS2 的旧版本，或 AfxHookSource2.dll 被安全软件/Windows Defender 误隔离。"

    hlae_steps = [
        "点击下方官方链接进入 HLAE 官网或 GitHub Releases，下载最新正式版（推荐 hlae_*_setup.exe 或绿色压缩包）。",
        "解压/安装到不含中文和特殊符号的目录（如 D:\\Tools\\HLAE），确认目录内存在 HLAE.exe 与 x64\\AfxHookSource2.dll。",
        "若缺少 AfxHookSource2.dll，请检查 Windows 安全中心保护历史记录并将其还原/加入排除项。",
        "点击下方「一键 R18 只读探测」自动发现路径，或进入「本机环境设置」手动指定 HLAE.exe 后点「重新检测」。",
    ]

    checks = [
        {
            "id": "hlae_installed",
            "label": "HLAE 离线录制引擎（HLAE.exe + AfxHookSource2.dll）",
            "ok": hlae_ok,
            "severity": "blocker",
            "detail": hlae_detail,
            "cause": hlae_cause or "未安装 HLAE 或缺少 x64\\AfxHookSource2.dll。",
            "steps": hlae_steps,
            "links": HLAE_OFFICIAL_LINKS,
            "quick_action": "reprobe_env",
        },
        {
            "id": "cs2_installed",
            "label": "Counter-Strike 2 游戏客户端（cs2.exe）",
            "ok": cs2_ok,
            "severity": "blocker",
            "detail": f"已就绪：{cs2_exe}" if cs2_ok else f"未找到 cs2.exe（当前路径：{cs2_exe_raw or '未填写'}）",
            "cause": "尚未安装 CS2，或游戏安装在非默认 Steam 库盘（如 D:\\SteamLibrary）尚未探测。",
            "steps": [
                "确认已在 Steam 客户端完整安装 Counter-Strike 2。",
                "点击下方「一键 R18 只读探测」自动从 Steam libraryfolders.vdf 识别游戏路径。",
                "若仍未命中，打开「本机环境设置」手动填入 ...\\Counter-Strike Global Offensive\\game\\bin\\win64\\cs2.exe 并保存。",
            ],
            "links": [],
            "quick_action": "reprobe_env",
        },
        {
            "id": "ffmpeg_installed",
            "label": "FFmpeg 视频封装工具（ffmpeg.exe）",
            "ok": ffmpeg_ok,
            "severity": "blocker",
            "detail": f"已就绪：{ffmpeg_found}" if ffmpeg_ok else "系统 PATH 与配置中均未检测到 ffmpeg.exe",
            "cause": "缺少 FFmpeg 时，HLAE 录制的原始画面流与音轨无法自动封装输出为 .mp4 成片。",
            "steps": [
                "推荐在终端一键安装：winget install Gyan.FFmpeg（装完重启一下 Studio 即可生效）。",
                "或点击下方链接下载 Gyan.dev Windows 静态版压缩包，解压后把 bin\\ffmpeg.exe 所在目录加入系统 PATH。",
                "完成后点击右上角「重新检测」。",
            ],
            "links": FFMPEG_OFFICIAL_LINKS,
            "quick_action": "recheck",
        },
        {
            "id": "vac_isolation",
            "label": "Valve / VAC 离线断开保护",
            "ok": insecure_ok,
            "severity": "blocker",
            "detail": (
                "已锁定 -insecure +sv_lan 1 -afxDisableSteamStorage 与独立 mmcfg 隔离"
                if insecure_ok
                else "config.json 中 insecure 未锁定为 true，已禁止启动"
            ),
            "cause": "R18 安全红线强制要求所有 HLAE 回放必须运行在 -insecure 离线模式，禁止以任何方式接触 VAC 保护服务器。",
            "steps": [
                "打开工作区 config.json，确认并设置 \"insecure\": true。",
                "或在「本机环境设置」中重新保存一次配置以自动恢复离线安全锁。",
                "完成后点击「重新检测」。",
            ],
            "links": [],
            "quick_action": "open_env_settings",
        },
        {
            "id": "steam_running",
            "label": "桌面 Steam 运行状态",
            "ok": steam_ok,
            "severity": "blocker",
            "detail": (
                f"Steam 正在运行（注册表可写={reg_writable}）"
                if steam_ok
                else "未检测到运行中的 Steam，请先从桌面手动打开并登录"
            ),
            "cause": "CS2 离线回放依赖已登录的桌面 Steam；受 R18 红线约束，本工具绝不自动启动、重启或关闭你的 Steam。",
            "steps": [
                "请从桌面或开始菜单手动启动 Steam 并完成账号登录（停留在后台托盘即可，无需打开 CS2）。",
                "确认 Steam 已正常在线后，点击「重新检测」。",
            ],
            "links": [],
            "quick_action": "recheck",
        },
        {
            "id": "anticheat",
            "label": "第三方反作弊客户端检测",
            "ok": len(ac_procs) == 0,
            "severity": "blocker",
            "detail": (
                "未检测到 5E / 完美 / FACEIT / B5 等反作弊进程"
                if not ac_procs
                else ("检测到冲突进程：" + ", ".join(ac_procs))
            ),
            "cause": "对战平台反作弊驱动与 HLAE 注入器存在强冲突，同时运行可能导致拦截失败、崩溃或平台误判风险。",
            "steps": [
                "右键 Windows 右下角系统托盘图标，彻底退出 5E / 完美世界竞技平台 / FACEIT / B5 等客户端。",
                "按 Ctrl+Shift+Esc 打开任务管理器，确认上述进程已完全结束。",
                "点击「重新检测」确认无残留后继续。",
            ],
            "links": [],
            "quick_action": "recheck",
        },
        {
            "id": "running_game",
            "label": "Steam 其他游戏占用检测",
            "ok": running_appid == 0,
            "severity": "blocker",
            "detail": (
                "当前无正在运行的 Steam 游戏"
                if running_appid == 0
                else f"检测到 Steam 正在运行游戏（AppID={running_appid}）"
            ),
            "cause": "Steam 同时只能承载一个活跃游戏会话，其他游戏占用会导致离线 CS2 拉起失败。",
            "steps": [
                "先正常保存并退出当前正在运行的 Steam 游戏。",
                "等待 2–3 秒待 Steam 状态恢复空闲后，点击「重新检测」。",
            ],
            "links": [],
            "quick_action": "recheck",
        },
        {
            "id": "existing_cs2",
            "label": "已有 CS2 / HLAE 实例检测",
            "ok": len(existing_cs2) == 0 and len(existing_hlae) == 0,
            "severity": "blocker",
            "detail": (
                "无残留 cs2.exe / HLAE.exe 实例"
                if (not existing_cs2 and not existing_hlae)
                else f"检测到已有进程 cs2={existing_cs2} hlae={existing_hlae}"
            ),
            "cause": "已有打开的 CS2 游戏窗口或上次异常中断残留的 cs2.exe / HLAE.exe，重复启动会导致注入冲突或黑屏。",
            "steps": [
                "若游戏窗口仍在桌面上，请先正常退出 CS2。",
                "若桌面无窗口但仍提示残留，打开任务管理器结束列出的 cs2.exe / HLAE.exe（切勿结束 steam.exe）。",
                "完成后点击「重新检测」。",
            ],
            "links": [],
            "quick_action": "recheck",
        },
        {
            "id": "disk_space",
            "label": "磁盘剩余空间 (≥ 20 GB)",
            "ok": disk_ok,
            "severity": "blocker",
            "detail": f"可用空间 {free_gb:.1f} GB" + ("" if disk_ok else "（低于 20 GB 安全门槛）"),
            "cause": "HLAE 录制高帧率画面流时临时文件体积较大，磁盘不足 20 GB 会在录制中途写入失败导致成片损坏。",
            "steps": [
                "清理当前分区临时文件或历史录像，至少释放 20 GB 可用空间。",
                "或在「本机环境设置」中将工作区目录切换到剩余空间充足的硬盘分区（如 D:\\ 或 E:\\）。",
                "快速验收也可先切换右上角预设为 preview (720p30) 以降低临时占用。",
            ],
            "links": [],
            "quick_action": "open_env_settings",
        },
        {
            "id": "demo_file_ready",
            "label": "当前 Demo 录像源文件（.dem）",
            "ok": demo_ok,
            "severity": "blocker",
            "detail": f"源文件就绪：{demo_path_info}" if demo_ok else f"未找到 .dem 源文件（预期：{demo_path_info}）",
            "cause": "离线渲染需要 CS2 实际加载原始 .dem 文件回放；若文件被移动、重命名或删除，分析缓存无法替代原录像。",
            "steps": [
                "关闭本弹窗回到「01 导入本地 Demo」，重新拖拽导入或重新指定该 .dem 文件路径。",
                "或将原 .dem 文件放回工作区 demos/ 目录后点击「重新检测」。",
            ],
            "links": [],
            "quick_action": "close_to_import",
        },
    ]

    blockers = [f"{c['label']}：{c['detail']}" for c in checks if not c["ok"] and c["severity"] == "blocker"]
    warnings: list[str] = []
    if not compiled_ready:
        warnings.append("当前 Demo 尚未编译或编译目标不一致；开始渲染前会自动为你执行一次导演编译。")
    if preset == "preview":
        warnings.append("当前为 preview (720p30) 快速预览预设；如需高质量最终成片，建议在上方切换为 master (1080p60)。")
    if steam_ok and not reg_writable:
        warnings.append("检测到受限沙箱环境（Steam 注册表只读），已自动启用 R18 沙箱保护模式（省略 -steam 参数并开启 PID 守卫）。")

    return {
        "ok": len(blockers) == 0,
        "demo_name": demo_name,
        "preset": preset,
        "compiled_ready": compiled_ready,
        "compile_preset": compile_meta.get("preset") if compiled_ready else None,
        "n_compiled_shots": len(compile_meta.get("shots") or []) if compiled_ready else 0,
        "expected_duration_sec": compile_meta.get("expected_duration_sec") if compiled_ready else None,
        "vac_isolation": {
            "insecure": insecure_ok,
            "server_disconnected": insecure_ok,
            "flags": ["-insecure", "+sv_lan 1", "-afxDisableSteamStorage", f"USRLOCALCSGO={mmcfg_dir}"],
        },
        "checks": checks,
        "blockers": blockers,
        "warnings": warnings,
        "notices": RENDER_NOTICES,
    }
