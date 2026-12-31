"""cs2cam command line interface (17 subcommands)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import (
    demo_name_of,
    detect_environment,
    ensure_dirs,
    load_config,
    resolve_demo_path,
    save_config,
)
from .demo_parse import DEMO_SOURCES
from .highlights import MULTICAM_VARIANTS


def _dump(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2, default=str))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="cs2cam",
        description="Automatic cinematic camera generator for Counter-Strike 2 demos.",
    )
    p.add_argument("--config", default=None, help="path to config.json")
    sub = p.add_subparsers(dest="command", required=True)

    ini = sub.add_parser("init", help="auto-detect CS2/HLAE/ffmpeg (R18 read-only) and optionally write config.json")
    ini.add_argument("--workspace", default=None, help="target workspace directory")
    ini.add_argument("--write", action="store_true", help="write detected settings into config.json")

    sp = sub.add_parser("setup", help="verify / download HLAE and Source2Viewer-CLI")
    sp.add_argument("--force", action="store_true")

    sub.add_parser("doctor", help="check environment and print JSON diagnostics")

    ex = sub.add_parser("experience", help="print codified M0-M15 engineering & cinematography experience")
    ex.add_argument("--check", action="store_true", help="verify experience constants match live code registries")
    ex.add_argument(
        "--section",
        default=None,
        choices=[
            "all",
            "project",
            "live_counts",
            "milestones",
            "safety",
            "hlae_gotchas",
            "cinematography",
            "quality_gates",
            "architecture",
            "roadmap",
        ],
        help="show only one section of the experience registry",
    )

    rc = sub.add_parser("recipes", help="manage declarative camera recipes (recipes/*.json) and run BVH audit")
    rc_sub = rc.add_subparsers(dest="recipes_cmd", required=True)
    rc_sub.add_parser("list", help="list built-in and workspace user recipes")
    rc_sub.add_parser("schema", help="print declarative recipe JSON schema & safety bounds")
    rc_val = rc_sub.add_parser("validate", help="validate recipe schema and run BVH/geometry audit")
    rc_val.add_argument("target", nargs="?", default=None, help="recipe id, recipe:<id>, or path to JSON file")
    rc_val.add_argument("--all", action="store_true", help="validate all discovered recipes")
    rc_val.add_argument("--demo", default=None, help="optional analyzed demo name for real map BVH mesh audit")

    dr = sub.add_parser("direct", help="Tier 1 DeepSeek (or Tier 0 offline) natural-language brief -> directing plan JSON")
    dr.add_argument("demo")
    dr.add_argument("--brief", required=True, help="creative directing brief in Chinese or English")
    dr.add_argument("--shot", default=None, help="optional shot_id to scope overrides")
    dr.add_argument("--apply", action="store_true", help="save clamped overrides to director_overrides.json")
    dr.add_argument("--offline", action="store_true", help="force Tier 0 offline deterministic planner")

    dg = sub.add_parser("explain", help="Tier 1 DeepSeek (or Tier 0 offline) human-readable diagnostics & fixes")
    dg.add_argument("demo")
    dg.add_argument("--log-file", default=None, help="optional log file to include in diagnosis")
    dg.add_argument("--offline", action="store_true", help="force Tier 0 offline gotcha matcher")

    vs = sub.add_parser("vision", help="Tier 2 Gemini (or Tier 0 offline) proof-sheet review & video recipe export")
    vs_sub = vs.add_subparsers(dest="vision_cmd", required=True)
    vs_rev = vs_sub.add_parser("review", help="review one cuts_proof.jpg / contact_sheet.png and optionally auto-repair")
    vs_rev.add_argument("demo")
    vs_rev.add_argument("--image", default=None, help="optional image path")
    vs_rev.add_argument("--shot", default=None, help="optional shot_id focus")
    vs_rev.add_argument("--auto-apply", action="store_true", help="apply clamped repair overrides")
    vs_rev.add_argument("--recompile", action="store_true", help="recompile touched shots after applying overrides")
    vs_rev.add_argument("--offline", action="store_true", help="force offline pixel QC")
    vs_ext = vs_sub.add_parser("extract-recipe", help="export a validated style + declarative camera recipe from a reference video")
    vs_ext.add_argument("video", help="path to reference video (.mp4/.mkv/.webm)")
    vs_ext.add_argument("--out", default=None, help="optional output JSON bundle path")
    vs_ext.add_argument("--name", default=None, help="optional recipe display name")
    vs_ext.add_argument("--save", action="store_true", help="save extracted recipe into <workspace>/recipes/")
    vs_ext.add_argument("--offline", action="store_true", help="force offline OpenCV rhythm extractor")

    pf = sub.add_parser("prefs", help="inspect, fit, enable, or reset local director preference weights")
    pf_sub = pf.add_subparsers(dest="prefs_cmd", required=True)
    pf_sub.add_parser("show", help="show current local preference store & effective director weights")
    pf_fit = pf_sub.add_parser("fit", help="fit director weights from recorded local interactions")
    pf_fit.add_argument("--base-style", default=None, choices=["cinematic", "dynamic", "tactical_ob", "narrative_story"])
    pf_fit.add_argument("--enable", action="store_true", help="enable learned weights for compile")
    pf_rst = pf_sub.add_parser("reset", help="reset preference weights to defaults")
    pf_rst.add_argument("--keep-events", action="store_true")

    a = sub.add_parser("analyze", help="parse a demo into events/tracks/meta")
    a.add_argument("demo")
    a.add_argument("--force", action="store_true")
    a.add_argument(
        "--platform",
        "--demo-source",
        dest="demo_source",
        default="auto",
        choices=list(DEMO_SOURCES),
        help="demo source platform: auto / wanmei (完美) / 5e (5E) / b5 (B5) / faceit (FACEIT) / valve (官匹)",
    )

    pl = sub.add_parser("plan", help="score highlights and write shotlist")
    pl.add_argument("demo")
    pl.add_argument("--top", type=int, default=6)
    pl.add_argument("--player", default=None)
    pl.add_argument("--rounds", default=None)
    pl.add_argument("--style-ref", default=None)
    pl.add_argument("--multicam", action="store_true", help="same-take multi-camera cuts (third-person/action/reaction)")
    pl.add_argument(
        "--variant",
        default="classic",
        choices=list(MULTICAM_VARIANTS),
        help="multi-camera style / creative preset (e.g. cinema_30s, storyboard, narrative_mix)",
    )
    pl.add_argument("--min-kills", type=int, default=None, help="minimum kills per event (e.g. 2 to ban single-kill clips)")
    pl.add_argument("--min-duration", type=float, default=0.0, help="minimum assembled duration per event in seconds (e.g. 30 for cinema_30s)")
    pl.add_argument("--round-focus", type=int, default=None, help="plan unlimited-duration full-round documentary for one round + --player")
    pl.add_argument("--theme-prompt", default="", help="thematic intent note for --round-focus full-round planning")

    c = sub.add_parser("compile", help="compile shotlist into HLAE campaths and cfg")
    c.add_argument("demo")
    c.add_argument("--preset", default="master")
    c.add_argument("--keep-deathnotice", action="store_true")
    c.add_argument("--shots", default=None, help="comma-separated shot IDs to compile (e.g. shot_01,shot_03)")
    c.add_argument(
        "--director-style",
        default="cinematic",
        choices=["cinematic", "dynamic", "tactical_ob", "narrative_story"],
        help="offline director composition scoring preset",
    )
    c.add_argument("--allow-native-pov", action="store_true", help="opt-in diagnostic native_pov dual-stream support (default OFF)")
    c.add_argument("--slowmo", type=float, default=None, help="optional slow-motion timescale around kills (e.g. 0.5)")
    c.add_argument("--motion-blur", type=int, default=0, help="optional HLAE built-in sampler multiplier (e.g. 4)")
    c.add_argument("--depth-stream", action="store_true", help="optional native Source2 Z-depth stream for DoF post")

    r = sub.add_parser("render", help="render with HLAE (or print the command with --dry-run)")
    r.add_argument("demo")
    r.add_argument("--preset", default="master")
    r.add_argument("--dry-run", action="store_true")
    r.add_argument("--keep-deathnotice", action="store_true")

    po = sub.add_parser("post", help="post-process takes into final clips and QC report")
    po.add_argument("demo")
    po.add_argument("--preset", default="master")

    au = sub.add_parser("auto", help="analyze -> plan -> compile -> render -> post")
    au.add_argument("demo")
    au.add_argument("--preset", default="master")
    au.add_argument("--top", type=int, default=6)
    au.add_argument("--player", default=None)
    au.add_argument("--rounds", default=None)
    au.add_argument("--style-ref", default=None)
    au.add_argument("--multicam", action="store_true", help="same-take multi-camera cuts (third-person/action/reaction)")
    au.add_argument(
        "--variant",
        default="classic",
        choices=list(MULTICAM_VARIANTS),
        help="multi-camera style / creative preset (e.g. cinema_30s, storyboard, narrative_mix)",
    )
    au.add_argument("--min-kills", type=int, default=None, help="minimum kills per event (e.g. 2 to ban single-kill clips)")
    au.add_argument("--min-duration", type=float, default=0.0, help="minimum assembled duration per event in seconds (e.g. 30 for cinema_30s)")
    au.add_argument("--allow-native-pov", action="store_true", help="opt-in native_pov dual-stream support (auto-enabled by cinema_30s)")
    au.add_argument("--keep-deathnotice", action="store_true")
    au.add_argument("--director-style", default="cinematic", choices=["cinematic", "dynamic", "tactical_ob", "narrative_story"])
    au.add_argument(
        "--platform",
        "--demo-source",
        dest="demo_source",
        default="auto",
        choices=list(DEMO_SOURCES),
        help="demo source platform: auto / wanmei / 5e / b5 / faceit / valve",
    )
    au.add_argument("--dry-run", action="store_true")

    sk = sub.add_parser("install-skill", help="install the cs2-auto-cam Agent Skill")
    sk.add_argument("--dest", default=None)

    ui = sub.add_parser("ui", help="launch local CS2 INSIGHT Studio web UI (stdlib only)")
    ui.add_argument("demo", nargs="?", default=None, help="optional demo stem (auto-detects if omitted)")
    ui.add_argument("--host", default="127.0.0.1")
    ui.add_argument("--port", type=int, default=8765)
    ui.add_argument("--open", action="store_true", help="open the UI in the default browser")
    ui.add_argument("--native", action="store_true", help="open native PyWebView window if installed")
    return p


def _resolve_style_profile(style_ref: str, demo_name: str, cfg: dict) -> dict:
    path = Path(style_ref)
    if path.is_file() and path.suffix.lower() == ".json":
        return json.loads(path.read_text(encoding="utf-8"))
    from .style import extract_style

    out = Path(cfg["analysis_dir"]) / demo_name / "style_profile.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    return extract_style(str(path), str(out))


def _run_auto(args, cfg: dict) -> int:
    ensure_dirs(cfg)
    demo_path = resolve_demo_path(args.demo, cfg)
    demo_name = demo_name_of(demo_path)
    steps: dict = {}

    from .demo_parse import parse_demo

    meta = parse_demo(demo_path, cfg, demo_source=getattr(args, "demo_source", "auto"))
    steps["analyze"] = {"n_kills": meta.get("n_kills"), "map_name": meta.get("map_name")}
    print(f"[auto] analyze ok: {meta.get('n_kills')} kills on {meta.get('map_name')}", file=sys.stderr)

    from .highlights import plan_highlights

    style_profile = _resolve_style_profile(args.style_ref, demo_name, cfg) if args.style_ref else None
    shotlist = plan_highlights(
        demo_name,
        cfg,
        top_n=args.top,
        player=args.player,
        rounds=args.rounds,
        style_profile=style_profile,
        multicam=bool(args.multicam or (args.variant != "classic")),
        multicam_variant=args.variant,
        min_kills=args.min_kills,
        min_duration_sec=float(args.min_duration or 0.0),
    )
    steps["plan"] = {"n_shots": len(shotlist.get("shots", []))}
    print(f"[auto] plan ok: {len(shotlist.get('shots', []))} shots", file=sys.stderr)

    from .compile import compile_shots

    compiled = compile_shots(
        demo_name,
        cfg,
        preset=args.preset,
        keep_deathnotice=args.keep_deathnotice,
        director_style=args.director_style,
        allow_native_pov=bool(args.allow_native_pov or args.variant == "cinema_30s"),
    )
    steps["compile"] = {
        "n_compiled": compiled.get("n_compiled"),
        "expected_duration_sec": compiled.get("expected_duration_sec"),
        "occlusion_checked": compiled.get("occlusion_checked"),
    }
    print(
        f"[auto] compile ok: {compiled.get('n_compiled')} shots, ~{compiled.get('expected_duration_sec')}s",
        file=sys.stderr,
    )

    from .render import render_shots

    rendered = render_shots(
        demo_name,
        cfg,
        preset=args.preset,
        dry_run=args.dry_run,
        keep_deathnotice=args.keep_deathnotice,
    )
    steps["render"] = rendered
    if args.dry_run:
        _dump({"demo": demo_name, "dry_run": True, "steps": steps})
        return 0
    if not rendered.get("ok"):
        _dump({"demo": demo_name, "ok": False, "steps": steps})
        return 1

    from .post import post_process

    post_res = post_process(demo_name, cfg, preset=args.preset)
    steps["post"] = post_res
    _dump({"demo": demo_name, "ok": bool(post_res.get("ok")), "steps": steps})
    return 0 if post_res.get("ok") else 1


def _dispatch(args) -> int:
    cmd = args.command
    if cmd == "install-skill":
        from .skillinstall import install_skill

        _dump(install_skill(args.dest))
        return 0

    if cmd == "experience":
        from .experience import check_experience_drift, get_experience_summary

        if args.check:
            res = check_experience_drift()
            _dump(res)
            return 0 if res.get("ok") else 1
        _dump(get_experience_summary(section=args.section))
        return 0

    if cmd == "init":
        det = detect_environment(args.workspace)
        out = {"detected": det, "written": False}
        if args.write:
            ws = args.workspace or det["recommended_workspace"]
            cfg_obj = {
                "workspace": ws,
                "steam_dir": det.get("steam_dir") or "",
                "cs2_exe": det.get("cs2_exe") or "",
                "hlae_dir": det.get("hlae_dir") or "",
                "hlae_exe": det.get("hlae_exe") or "",
                "insecure": True,
                "llm": {
                    "text": {
                        "enabled": True,
                        "provider": "openai_compat",
                        "base_url": "https://api.deepseek.com/v1",
                        "api_key_env": "DEEPSEEK_API_KEY",
                        "model": "deepseek-chat",
                    },
                    "vision": {
                        "enabled": True,
                        "provider": "gemini",
                        "base_url": "https://generativelanguage.googleapis.com/v1beta",
                        "api_key_env": "GEMINI_API_KEY",
                        "model": "gemini-2.5-flash",
                    },
                },
            }
            saved = save_config(cfg_obj, Path(ws) / "config.json")
            reloaded = load_config(saved["config_path"])
            ensure_dirs(reloaded)
            out["written"] = True
            out["saved"] = saved
        _dump(out)
        return 0

    cfg = load_config(args.config)

    if cmd == "recipes":
        from .recipes import get_recipe_schema_doc, list_recipes, validate_recipe_bvh

        subcmd = args.recipes_cmd
        if subcmd == "list":
            _dump({"recipes": list_recipes(cfg)})
            return 0
        if subcmd == "schema":
            _dump(get_recipe_schema_doc())
            return 0
        if subcmd == "validate":
            if args.all:
                recs = list_recipes(cfg)
                results = [validate_recipe_bvh(r["id"], demo_name=args.demo, config=cfg, max_samples=2) for r in recs]
                all_ok = all(r.get("ok") for r in results)
                _dump({"ok": all_ok, "count": len(results), "results": results})
                return 0 if all_ok else 1
            if not args.target:
                print("cs2cam recipes validate: specify <target> or --all", file=sys.stderr)
                return 2
            res = validate_recipe_bvh(args.target, demo_name=args.demo, config=cfg)
            _dump(res)
            return 0 if res.get("ok") else 1

    if cmd == "direct":
        from .insight import InsightAgent

        ag = InsightAgent(demo_name_of(args.demo), cfg)
        res = ag.direct_from_brief(
            args.brief,
            shot_id=args.shot,
            apply_overrides=bool(args.apply),
            use_llm=not bool(args.offline),
        )
        _dump(res)
        return 0 if res.get("ok") else 1

    if cmd == "explain":
        from .insight import InsightAgent

        log_text = ""
        if args.log_file and Path(args.log_file).is_file():
            log_text = Path(args.log_file).read_text(encoding="utf-8", errors="replace")
        ag = InsightAgent(demo_name_of(args.demo), cfg)
        res = ag.explain_diagnostics(extra_log_text=log_text, use_llm=not bool(args.offline))
        _dump(res)
        return 0 if res.get("ok") else 1

    if cmd == "vision":
        from .vision import export_recipe_from_video, review_proof_sheet

        subcmd = args.vision_cmd
        if subcmd == "review":
            res = review_proof_sheet(
                demo_name_of(args.demo),
                cfg,
                image_path=args.image,
                shot_id=args.shot,
                auto_apply=bool(args.auto_apply),
                recompile=bool(args.recompile),
                use_vision=not bool(args.offline),
            )
            _dump(res)
            return 0 if res.get("ok") else 1
        if subcmd == "extract-recipe":
            res = export_recipe_from_video(
                args.video,
                cfg,
                out_path=args.out,
                recipe_name=args.name,
                save_to_recipes=bool(args.save),
                use_vision=not bool(args.offline),
            )
            _dump(res)
            return 0 if res.get("ok") else 1

    if cmd == "prefs":
        from .preferences import (
            fit_preference_weights,
            get_effective_style_overrides,
            load_preferences,
            reset_preferences,
        )

        subcmd = args.prefs_cmd
        if subcmd == "show":
            st = load_preferences(cfg)
            st["effective"] = get_effective_style_overrides(cfg, st.get("base_style") or "cinematic")
            _dump(st)
            return 0
        if subcmd == "fit":
            st = fit_preference_weights(cfg, base_style=args.base_style, enable=True if args.enable else None)
            st["effective"] = get_effective_style_overrides(cfg, st.get("base_style") or "cinematic")
            _dump(st)
            return 0
        if subcmd == "reset":
            st = reset_preferences(cfg, keep_events=bool(args.keep_events))
            _dump(st)
            return 0

    if cmd == "setup":
        from .setup_tools import run_setup

        _dump(run_setup(cfg, force=args.force))
        return 0

    if cmd == "doctor":
        from .doctor import run_doctor

        res = run_doctor(cfg)
        _dump(res)
        return 0 if res.get("ok") else 1

    if cmd == "analyze":
        ensure_dirs(cfg)
        from .demo_parse import parse_demo

        demo_path = resolve_demo_path(args.demo, cfg)
        _dump(parse_demo(demo_path, cfg, force=args.force, demo_source=getattr(args, "demo_source", "auto")))
        return 0

    if cmd == "plan":
        ensure_dirs(cfg)
        from .highlights import plan_highlights

        demo_name = demo_name_of(args.demo)
        style_profile = _resolve_style_profile(args.style_ref, demo_name, cfg) if args.style_ref else None
        _dump(
            plan_highlights(
                demo_name,
                cfg,
                top_n=args.top,
                player=args.player,
                rounds=args.rounds,
                style_profile=style_profile,
                multicam=bool(args.multicam or (args.variant != "classic")),
                multicam_variant=args.variant,
                min_kills=args.min_kills,
                min_duration_sec=float(args.min_duration or 0.0),
            )
        )
        return 0

    if cmd == "compile":
        ensure_dirs(cfg)
        from .compile import compile_shots

        shots_filter = [s.strip() for s in args.shots.split(",") if s.strip()] if args.shots else None
        _dump(
            compile_shots(
                demo_name_of(args.demo),
                cfg,
                preset=args.preset,
                keep_deathnotice=args.keep_deathnotice,
                shots_filter=shots_filter,
                director_style=args.director_style,
                allow_native_pov=args.allow_native_pov,
                slowmo_scale=args.slowmo,
                motion_blur=int(args.motion_blur or 0),
                depth_stream=bool(args.depth_stream),
            )
        )
        return 0

    if cmd == "render":
        ensure_dirs(cfg)
        from .render import render_shots

        res = render_shots(
            demo_name_of(args.demo),
            cfg,
            preset=args.preset,
            dry_run=args.dry_run,
            keep_deathnotice=args.keep_deathnotice,
        )
        _dump(res)
        return 0 if (args.dry_run or res.get("ok")) else 1

    if cmd == "post":
        ensure_dirs(cfg)
        from .post import post_process

        res = post_process(demo_name_of(args.demo), cfg, preset=args.preset)
        _dump(res)
        return 0 if res.get("ok") else 1

    if cmd == "auto":
        return _run_auto(args, cfg)

    if cmd == "ui":
        ensure_dirs(cfg)
        from .webui import serve_ui

        dn = demo_name_of(args.demo) if args.demo else None
        serve_ui(
            dn,
            cfg,
            host=args.host,
            port=args.port,
            open_browser=args.open,
            native_window=bool(args.native),
        )
        return 0

    raise ValueError(f"unknown command: {cmd}")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return _dispatch(args)
    except Exception as exc:
        print(f"cs2cam: error: {type(exc).__name__}: {exc}", file=sys.stderr)
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
