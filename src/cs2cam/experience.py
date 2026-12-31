"""Codified engineering & cinematography experience registry for cs2cam (M0-M14).

This module is the single machine-readable source of truth capturing lessons
learned across M0-M14 so future humans, agents, DSH plugins, or standalone apps
can query verified invariants, HLAE/Source2 gotchas, cinematography rules, and
quality gates directly from code—with zero LLM runtime dependencies.

Use ``cs2cam experience`` (or ``cs2cam experience --check``) to inspect live
counts and detect drift against sibling modules.
"""
from __future__ import annotations

from typing import Any

EXPERIENCE_SCHEMA_VERSION = 1
DOCUMENTED_HEAD_MILESTONE = "M18"
DOCUMENTED_BASELINE_COMMIT = "6be1c8e"
DOCUMENTED_CODE_COMMIT = "38704fe"

PROJECT_OVERVIEW: dict[str, Any] = {
    "name": "cs2cam",
    "version": "1.0.0",
    "runtime_llm_required": False,
    "runtime_stack": (
        "Python >= 3.11",
        "demoparser2",
        "numpy",
        "pandas",
        "trimesh",
        "pillow",
        "awpy (optional --extra mesh, Rust BVH)",
        "scenedetect + opencv-python-headless (optional --extra style)",
        "HLAE (AfxHookSource2, Windows only, external)",
        "ffmpeg / ffprobe (external)",
    ),
    "pipeline": ("analyze", "plan", "compile", "render", "post", "ui"),
    "verified_environment": {
        "os": "Windows 10/11",
        "cs2_version": "1.42.0.2",
        "cs2_client_version": 2000955,
        "hlae_version": "2.193.2.0",
        "afx_hook_source2_version": "0.42.2",
        "gpu_tested": "NVIDIA GeForce RTX 4090",
    },
}

MILESTONES: tuple[dict[str, Any], ...] = (
    {
        "id": "M0",
        "commit": "e21ed85",
        "title": "Baseline snapshot and core bug fixes",
        "key_lessons": (
            "Add __main__.py so `python -m cs2cam` works reliably.",
            "Fix contact sheet horizontal pasting (was overwriting x=0).",
            "Filter multi-kill windows by attacker and bind per-kill victims instead of last_victim.",
            "Strip leading/trailing whitespace from CS2 demo player names.",
        ),
    },
    {
        "id": "M1",
        "commit": "cdc3908",
        "title": "AwpyVisibilityMesh Rust BVH integration & setup_tools fix",
        "key_lessons": (
            "Source2Viewer-CLI 21.2 release asset name is `cli-windows-x64.zip`, not `source2viewer-cli*win-x64`.",
            "Match awpy-data release tag directly to CS2 steam.inf ClientVersion (e.g. 2000955).",
            "de_dust2.mesh (239,917 tris) gives 88.6% direct-kill LOS (124/140), 0/5 wallbang false positives, ~0.62ms per 1000 rays.",
        ),
    },
    {
        "id": "M2",
        "commit": "cdc3908",
        "title": "High-resolution 32Hz data layer",
        "key_lessons": (
            "4Hz sampling (SAMPLE_STEP=16) misses <100ms flicks (measured 8.86 deg / 2 ticks ~= 283 deg/s); use 32Hz tracks_hires.csv.",
            "Read full Source2 property `CCSPlayerPawn.CCSPlayer_CameraServices.m_iFOV` (returns 0/90/40/15/10), never short aliases.",
            "Export smokes.csv, players.json, duck_amount, and slot/entity mappings during analyze.",
        ),
    },
    {
        "id": "M3",
        "commit": "71e984c",
        "title": "Offline director composition engine (director.py)",
        "key_lessons": (
            "Score cameras purely on 3D projection + Rust BVH raycasts + smoke spheres: zero LLM calls, zero game launches.",
            "Multi-candidate search with Top-3 ranking, DIRECTOR_STYLES, and JSON overrides lifts scores from ~48-56 to ~94+.",
        ),
    },
    {
        "id": "M4",
        "commit": "a03eabe",
        "title": "Director Studio UI & pixel occlusion QC",
        "key_lessons": (
            "Serve a lightweight stdlib-only local web UI (`cs2cam ui`) for radar preview, candidate switching, and feedback.",
            "Audit rendered pixels in `post.py` for wall/smoke occlusion in addition to offline BVH geometry checks.",
        ),
    },
    {
        "id": "M5",
        "commit": "072544e",
        "title": "Zero-write mirv_script_load runner & R18 Steam safety",
        "key_lessons": (
            "Never write .dem/.cfg/console.log into SteamLibrary; keep scripts, campaths, renders, and mmcfg inside workspace.",
            "Read-only console.log byte-offset slicing prevents stale log pollution across renders.",
            "Live A/B on ff.dem cut rendered pixel occlusion from 0.1167 to 0.0333 (flagged 1->0, shot_04 0.5833->0.0).",
        ),
    },
    {
        "id": "M6",
        "commit": "e70da52",
        "title": "AWP E0/E1/E2 diagnosis & verified spec_mode 2",
        "key_lessons": (
            "`capture beforeUi` strips Panorama UI including the sniper scope overlay; there is NO `capture afterUi` option (default normal stream includes UI).",
            "In CS2 1.42.0.2, `spec_player <slot>` requires `spec_mode 2` for In-Eye FirstPerson; `spec_mode 4` stays Free Cam.",
            "Keep first-person templates blocked by default (`allow_first_person=False`); isolate `native_pov` in dedicated opt-in passes.",
        ),
    },
    {
        "id": "M7",
        "commit": "c44feec",
        "title": "Slowmo, sampler motion blur & native Z-depth DoF",
        "key_lessons": (
            "HLAE 2.193.2.0 natively supports `mirv_streams add depth` (pyramidalLinear/depthF) and `mirv_streams settings add sampler`.",
            "Pair `demo_timescale 0.500` around kills with companion `*_dof.mp4` post synthesis.",
        ),
    },
    {
        "id": "M8",
        "commit": "03aeb4e",
        "title": "Quantitative evaluation reports & handoff discipline",
        "key_lessons": (
            "Always persist machine-readable eval reports and independent deliverable verification scripts.",
        ),
    },
    {
        "id": "M9",
        "commit": "e70da52",
        "title": "narrative_mix preset & occlusion/NoMesh drop tracking",
        "key_lessons": (
            "Log dropped segments with explicit reasons under both Mesh and NoMesh instead of forcing broken cameras.",
        ),
    },
    {
        "id": "M10",
        "commit": "3ad24d6",
        "title": "AnimGraph2 killer invisibility/freeze fix & Dust2 fixed spots",
        "key_lessons": (
            "Fix invisible/frozen killer models with `spec_autodirector 0`, `spec_mode 4`, `cl_demo_predict 0`, `cl_interpolate 1`, `mirv_fix forceClInterpRatio 1`, and a 128-tick warm-up before recording.",
            "Combine architectural fixed map spots with moving cameras in 20s+ multi-angle storyboards.",
        ),
    },
    {
        "id": "M11",
        "commit": "466767d",
        "title": "4-corner frustum, 3x dense checks, LOS clamp & preview pruning",
        "key_lessons": (
            "Center-ray visibility alone lets wall edges clip camera corners; test all 4 near-plane frustum corners plus dense sub-samples.",
            "Prune only stale preview `.mp4` files by version (keep latest 2), never touching non-MP4 metadata or master outputs.",
        ),
    },
    {
        "id": "M12",
        "commit": "5eb0585",
        "title": "30 Dust2 fixed spots, all_kills_storyboard & reel assembly",
        "key_lessons": (
            "Expand verified c36 fixed spots (de_dust2: 30/30 passing) and chord-midpoint ray checks to stop arcs clipping corners.",
            "Use `post.assemble_complete_reel` to seamlessly join multi-pass renders into single deliverable MP4s.",
        ),
    },
    {
        "id": "M13",
        "commit": "bc11004",
        "title": "cinema_30s preset & 夜半未寝 dynamic-static grammar",
        "key_lessons": (
            "Enforce `min_kills >= 2` (ban 1K) and hard `>= 30.0s` assembled duration with raw short passes archived to `_passes/`.",
            "Model 3 motion states (`STATIC / SLOW_DRIFT / DYNAMIC`) and adapt pacing by combat class (`burst_close / tactical_clutch / mid_long_duel`).",
            "Add `low_side_action` knee-height angle and strong `cam_in_smoke_ratio` penalty (CS2 smoke volume z+62, r>=144u).",
            "Split `native_pov` streams: non-scoped weapons use clean HUD-free `normal (beforeUi)`; scoped snipers use `pov` stream + `demoui 0`.",
        ),
    },
    {
        "id": "M14",
        "commit": "38704fe",
        "title": "2024+ cross-platform study, close-up prominence & predator-prey dual framing",
        "key_lessons": (
            "Restrain far panoramic shots (1 per group, <=18% target; M14 achieved 7.9%) and push close-up subject prominence (`closeup_pct=74.9%`, `mean_subject_height_frac=0.6068`).",
            "Promote `victim_death_pure` and `static_pure_closeup` (zero translation drift) to first-class creative options.",
            "Use `predator_prey_static` / `predator_prey_track` with bidirectional anchor flipping and dynamic telephoto FOV (48-68 deg) on first and final kills.",
            "Protect dual-subject rescue from dropping `other_df`, and deduplicate camera angles across passes (Pass 3 vs Pass 1).",
        ),
    },
    {
        "id": "M15",
        "commit": "v1.0.0",
        "title": "Release v1.0.0 Studio: declarative recipes + BVH validator, Tier 0/1/2 AI routing, Vision QC & local preference tuner",
        "key_lessons": (
            "Declarative camera recipes (`src/cs2cam/recipes/*.json` + `<workspace>/recipes/*.json`) let humans and AI author new camera moves as clamped JSON audited by real BVH meshes without touching core geometry code.",
            "Tier 0/1/2 dual-slot routing (`llm.py` stdlib-only) keeps core rendering 100% offline, unlocks DeepSeek (Tier 1) brief planning & diagnostics, and silently degrades Gemini (Tier 2) proof-sheet review & video recipe export to local pixel/rhythm analysis.",
            "Local preference telemetry (`preferences.py`) feeds candidate switches & ratings back into the 35-point artistic director budget while keeping the 65-point BVH safety barrier untouched.",
            "Portable config discovery (`%LOCALAPPDATA%\\cs2cam`), R18 read-only environment detection (`cs2cam init`), `cs2cam-studio` WebUI, GitHub CI, and `scripts/build_release.py` deliver a clean GitHub Release bundle with zero private/binary leakage.",
        ),
    },
    {
        "id": "M16",
        "commit": "v1.1.0",
        "title": "3-Platform Demo Engine (完美/5E/官匹) + 1wantU丶 Narrative Cinematography (Zero-Shake, Focal Zoom, S-Tier Dual-Anchor Depth)",
        "key_lessons": (
            "Three CS2 demo platforms (`wanmei`, `5e`, `valve`) have distinct warmup/knife/disconnect fingerprints; auto-detection + explicit 4-option selector (`auto|wanmei|5e|valve`) filters warmup/knife/world/self-kill disconnect noise and extracts exact `freeze_end_tick`, `round_end`, `cs_win_panel_match_tick`, and 3D `world_anchors.json` (C4/utility/fallen enemies).",
            "Final-round highlights MUST cap strictly before `round_end + 0.55s` and `cs_win_panel_match - 0.65s` (never capturing post-match victory scoreboard or disconnected players); when duration is short, extend `start_tick` BACKWARD toward `freeze_end_tick` instead of extending forward.",
            "Empirical study of static-zoom cadence (82.1% static+static-zoom) and non-overlapping dual-anchor separation (76.2%, mean sep=0.446); post-edit camera shake (7.8%) is explicitly rejected via universal `_stabilize_keyframes` and `shake_ratio` scoring.",
            "New `narrative_story` director style, `narrative_static_zoom` & `dual_anchor_depth` templates, two declarative recipes (`narrative_static_zoom_lens.json`, `dual_anchor_story_depth.json`), S-tier highest-grade scoring for non-overlapping dual-anchor depth framing, and Chinese keyword routing (`叙事感/叙事/故事/主题`) deliver story-driven zero-shake cinema.",
        ),
    },
    {
        "id": "M17",
        "commit": "v1.0.0",
        "title": "v1.0.0 Master Cinema Cinematography Expansion: 8 Film-Grade Camera Techniques, 7-DOF Roll Export, Optical Dolly Zoom, 180-Deg Axis & Mad Max Center-Trace",
        "key_lessons": (
            "Unlock full 7-DOF HLAE `mirv_campath` export by writing clamped `rx` roll (`[-25°, +25°]`) in `compile._write_campath` and adding `roll_start`/`roll_end`, `dolly_zoom_lock`, and `sine_in_out`/`quart_out`/`expo_in_out` easing curves to declarative recipes.",
            "Add 8 professional film cinematography templates grounded in Hollywood & international DP grammar (`dolly_zoom_vertigo`, `dutch_tilt_tension`, `gods_eye_topdown`, `kubrick_corridor`, `spielberg_oner_arc`, `crash_zoom_impact`, `worms_eye_monument`, `parallax_cover_reveal`) plus 5 new declarative recipes (total 13 built-in recipes).",
            "Enforce exact Hitchcock Vertigo optical invariance `D(t) * tan(FOV(t)/2) = const` on `dolly_zoom_vertigo` and `dolly_zoom_lock` recipes so projected subject width stays locked while background architecture dramatically warps.",
            "Upgrade `director.py` with two cinema styles (`auteur_cinema`, `action_fury`), Mad Max center-trace framing (`u_ideal=0.50` for rapid action cuts), explicit 180-degree axis-of-action consistency (`compute_axis_side` / `evaluate_180_rule_consistency`), and two curated film variants (`auteur_film`, `action_master`) + `master_cinema_v101` preset.",
        ),
    },
    {
        "id": "M18",
        "commit": "v1.0.0",
        "title": "7-Map Competitive CS2 Adaptation (Mirage/Inferno/Nuke/Ancient/Anubis/Train) + Bounded NoMesh & B5/FACEIT Platforms",
        "key_lessons": (
            "Embed official CS2 `ClientVersion=2000955` (`PatchVersion=1.42.0.2`, Dec 16 2026) map calibration, multi-level `verticalsections` (`de_nuke z_cutoff=-495.0`, `de_train z_cutoff=-50.0`), BVH-probed 3D callout floor/ceiling envelopes (`map_profiles.py`), and offline 1024x1024 NoMesh tactical vector radar PNG generation so all 7 competitive maps work with zero `awpy_data` cache.",
            "Expand `map_spots.py` from 30 `de_dust2` spots to 177 BVH-verified architectural fixed spots across all 7 maps (`de_dust2: 30, de_mirage: 24, de_inferno: 24, de_nuke: 25, de_ancient: 26, de_anubis: 24, de_train: 24`, 100% passing `clearance(r=32u)` + 4-corner frustum checks on real `.mesh` files) and enforce solid concrete slab isolation on `de_nuke` (`z=-495.0`) so Upper A and Lower B never cross-select.",
            "Fix `mesh.load_radar_info` to parse Source2 `verticalsections.default.AltitudeMin` into `z_cutoff`, and fix `compile._clip_continuous_track` to clip both killer & victim tracks within `+-192` ticks so round-transition teleports never bleed through Gaussian smoothing across map walls.",
            "Expand demo platform compatibility to 6 choices (`auto|wanmei|5e|b5|faceit|valve`) with B5 (`b5csgo`/`b5esports`) & FACEIT (`faceit`/`esea`) header auto-detection, pre-match melee knife-round filtering (`filter_knife_rounds`), MR3/MR6 overtime preservation, and non-combat coach/GOTV slot filtering (`filter_coach_spectators`).",
        ),
    },
)

SAFETY_INVARIANTS: dict[str, Any] = {
    "rule_id": "R18",
    "never_auto_start_or_kill_steam": True,
    "zero_write_steam_and_game_dirs": True,
    "runner_mode": "mirv_script_load",
    "required_launch_flags": (
        "-insecure",
        "+sv_lan 1",
        "-afxDisableSteamStorage",
    ),
    "required_env_isolation": ("USRLOCALCSGO=<workspace>\\mmcfg",),
    "sandbox_registry_readonly_probe": (
        "Check HKCU\\Software\\Valve\\Steam with KEY_SET_VALUE without writing; "
        "omit -steam, SteamPath, and SteamClientLaunch when unwritable."
    ),
    "steam_pid_guard": (
        "Snapshot steam.exe PIDs before launch; terminate only newly spawned rogue child PIDs "
        "and never touch the user's pre-existing ActiveProcess.pid."
    ),
    "default_allow_first_person": False,
    "note": "Offline local .dem playback only. Never connect HLAE-injected CS2 to VAC or competitive servers.",
}

HLAE_SOURCE2_GOTCHAS: tuple[dict[str, str], ...] = (
    {
        "id": "fov_property_name",
        "symptom": "FOV appears empty or 0 during demo parsing.",
        "root_cause": "Short aliases like `fov` / `player_fov` do not expose Source2 camera FOV.",
        "fix": "Query `CCSPlayerPawn.CCSPlayer_CameraServices.m_iFOV` (and `m_iFOVStart`) -> returns 0/90/40/15/10.",
    },
    {
        "id": "unscope_on_kill_tick",
        "symptom": "`is_scoped=False` exactly on AWP kill tick `kt`.",
        "root_cause": "CS2 unscopes on the exact firing tick `kt`.",
        "fix": "Inspect `kt-24 .. kt-1` window (consistently `scoped=1`, `m_iFOV=40/10`) rather than single tick `kt`.",
    },
    {
        "id": "beforeui_vs_default_ui",
        "symptom": "AWP sniper scope black overlay disappears; docs mistakenly mention `capture afterUi`.",
        "root_cause": "Official HLAE Source2 `mirv_streams` has no `capture afterUi`; default `normal` stream captures after UI, while `capture beforeUi` strips UI and scope masks.",
        "fix": "Use `normal` (`beforeUi`) for HUD-free third-person & non-scoped POV; use a separate default `pov` stream + `cl_draw_only_deathnotices 1` + `demoui 0` for scoped snipers.",
    },
    {
        "id": "spec_mode_2_vs_4",
        "symptom": "`spec_player <i>` with `spec_mode 4` stays in Free Cam / No Player.",
        "root_cause": "In CS2 1.42.0.2, In-Eye FirstPerson is `spec_mode 2`; `spec_mode 4` is Free Cam.",
        "fix": "Use `spec_mode 2` with slot lookup (`specPlayerByName` / `cs2cam_spec`) only inside isolated `native_pov` segments; keep `spec_mode 4` for campath segments.",
    },
    {
        "id": "animgraph2_freeze_invisibility",
        "symptom": "Killer model turns invisible or freezes like a statue after demo seek.",
        "root_cause": "Source2 AnimGraph2 interpolation & prediction state desync on rapid `demo_gototick` jumps.",
        "fix": "Run `spec_autodirector 0`, `spec_mode 4`, `cl_demo_predict 0`, `cl_interpolate 1`, `mirv_fix forceClInterpRatio 1`, plus a 128-tick warm-up before capture.",
    },
    {
        "id": "campath_tail_hold_and_quotes",
        "symptom": "Camera snaps back to native POV at clip end, or `mirv_campath load` fails on paths with spaces.",
        "root_cause": "Exhausted campath releases camera; unquoted paths break Source2 console parsing.",
        "fix": "Append a 3-second hold keyframe at end of every XML; always quote XML paths and use `mirv_campath offset current` + `mirv_campath hold 1`.",
    },
    {
        "id": "smoke_sphere_geometry",
        "symptom": "Camera clips into the edge of active smoke plumes and outputs grey frames.",
        "root_cause": "Demo smoke event coordinates sit on the floor, not plume center.",
        "fix": "Model active CS2 smoke volumes around `z + 62` with radius `>= 144u` and penalize `cam_in_smoke_ratio` strongly (allow high over-smoke fallback).",
    },
    {
        "id": "sandbox_steam_popup",
        "symptom": "Dialog 'Steam registry path is not writable' spawns inside restricted sandboxes.",
        "root_cause": "Passing `-steam` when `HKCU\\Software\\Valve\\Steam` is read-only makes `cs2.exe` spawn a sandboxed child `steam.exe`.",
        "fix": "Probe `KEY_SET_VALUE` read-only; omit `-steam`, `SteamPath`, and `SteamClientLaunch` when unwritable; guard with pre/post `steam.exe` PID diffing.",
    },
    {
        "id": "tool_version_matching",
        "symptom": "Setup fails to download Source2Viewer-CLI or awpy map mesh mismatches demo geometry.",
        "root_cause": "Asset names and CS2 map builds change across releases.",
        "fix": "Match `cli-windows-x64.zip` for VRF 21.2+ and `awpy-data` release tag matching `steam.inf ClientVersion` (e.g. `2000955`).",
    },
    {
        "id": "console_encoding_and_names",
        "symptom": "UnicodeEncodeError on Windows GBK console or missed player match on demo names.",
        "root_cause": "Windows default shell codepage is GBK; CS2 demo player names can carry leading spaces.",
        "fix": "Set `PYTHONIOENCODING=utf-8` in scripts, write CSV as UTF-8-sig, and `.strip()` player names on parse/match.",
    },
)

CINEMATOGRAPHY_LESSONS: dict[str, Any] = {
    "reference_benchmarks": {
        "baseline_bilibili_videos": 30,
        "yebanweiqin_dust2": {
            "videos": 3,
            "total_duration_sec": 521.08,
            "total_shots": 168,
            "state_change_ratio_range": (0.607, 0.641),
        },
        "refs_2024plus": {
            "new_youtube_candidates": 25,
            "verified_meta_count": 4,
            "analyzed_video": "YT_9ta7g6W1-iw.mp4",
            "analyzed_duration_sec": 90.01,
            "analyzed_shots": 37,
            "state_change_ratio": 0.528,
            "motion_pct_by_dur": {"STATIC": 16.1, "SLOW_DRIFT": 52.0, "DYNAMIC": 31.9},
        },
    },
    "core_rules": (
        "Maintain 3-state dynamic-static rhythm (`STATIC`, `SLOW_DRIFT`, `DYNAMIC`) with frequent transitions (target state_change_ratio >= 0.55; M14 achieved 0.75).",
        "Adapt shot pacing to combat context: `burst_close` (tighter cuts, more dynamic), `tactical_clutch` (longer holds, static/slow drift), `mid_long_duel` (balanced).",
        "Use telephoto FOV compression (44-62 deg for close-ups, 48-68 deg dynamic for dual duels) rather than wide 80-90 deg lenses.",
        "Keep pure far panoramic establishing shots restrained (1 per group, <= 18% target; M14 achieved 7.9%) and emphasize close-up subject framing (`closeup_pct >= 50%`; M14 achieved 74.9%, mean height 0.6068).",
        "Include pure victim death views (`victim_death_pure`) and zero-translation static close-ups (`static_pure_closeup`) as first-class storytelling beats.",
        "Frame first and final kills with `predator_prey_static` / `predator_prey_track` (bidirectional anchor flip, `require_both_subjects=True`, never drop `other_df` during rescue).",
        "Deduplicate angles across multi-pass assemblies (e.g., Pass 3 uses complementary angles relative to Pass 1) and apply `avoid_template` penalties against back-to-back jump cuts.",
        "Use knee-height side tracking (`low_side_action`, z~=30u) for aggressive push silhouette shots.",
    ),
    "combat_profiles": ("burst_close", "tactical_clutch", "mid_long_duel"),
    "telephoto_fov_ranges": {
        "hero_closeup": (50.0, 56.0),
        "victim_death_pure": (50.0, 56.0),
        "static_pure_closeup": (56.0, 56.0),
        "predator_prey": (48.0, 68.0),
    },
}

QUALITY_GATES: dict[str, Any] = {
    "cinema_30s_creative_gates": {
        "min_kills": 2,
        "min_duration_sec": 30.0,
        "max_far_panoramic_ratio": 0.18,
        "min_closeup_ratio": 0.50,
        "required_perspectives": ("panoramic", "static", "over_shoulder", "enemy_death", "first_person"),
        "require_dual_on_first_and_last_kill": True,
    },
    "offline_bvh_gates": {
        "checks": (
            "vis_center",
            "vis_full",
            "frustum4",
            "clr28",
            "path_clear",
            "dense_4x_clear",
            "dense_4x_full",
        ),
        "m14_verified_means": 1.0,
        "m14_failing_segments": 0,
        "cam_in_smoke_ratio_target": 0.0,
    },
    "render_post_gates": {
        "black_ratio_max_exclusive": 0.05,
        "require_audio_stream": True,
        "require_visual_qc_ok": True,
        "require_anim_fluidity_ok": True,
        "require_proof_sheet_visual_review": True,
        "preview_prune_keep_latest": 2,
        "raw_short_passes_dir": "_passes/",
    },
    "m14_live_baseline": {
        "demo": "9215178296163191052_0.dem",
        "player": "UMP45_404XO0",
        "n_groups": 4,
        "n_segments_total": 49,
        "total_delivered_duration_sec": 156.548,
        "far_panoramic_pct": 7.9,
        "closeup_pct": 74.9,
        "mean_subject_height_frac": 0.6068,
        "state_change_ratio": 0.75,
        "victim_pure_count": 7,
        "static_pure_count": 14,
        "r04_final_kill_dual": {
            "cam_id": "shot_04:cam_10",
            "template": "predator_prey_track",
            "anchor_flipped": True,
            "both_in_frame_ratio": 1.0,
            "both_visible_ratio": 1.0,
            "subject_height_mean": 0.7737,
        },
        "pytest_passed": 61,
    },
}

ARCHITECTURE_LESSONS: tuple[str, ...] = (
    "Keep core pipeline (`analyze -> plan -> compile -> render -> post -> ui`) 100% deterministic with zero LLM runtime dependency.",
    "Always run offline 4x BVH + smoke audit before launching CS2/HLAE so broken rigs fail fast in seconds instead of minutes.",
    "Separate pass capture concerns: isolate `native_pov` in dedicated passes while keeping campath passes locked to `spec_mode 4`.",
    "Archive superseded master variants (e.g., `variants/cinema_30s_m13_prev/master/`) and keep `_passes/` separate from deliverable MP4s.",
    "Verify every milestone with an independent script (ffprobe, pixel QC, anim_fluidity, Markdown fence/table checks, R18 PID intact).",
    "Keep user-editable overrides and creative presets declarative (`CREATIVE_PRESETS`, `MULTICAM_VARIANTS`, `DIRECTOR_STYLES`).",
)

OPEN_ITEMS_AND_ROADMAP: tuple[dict[str, str], ...] = (
    {
        "id": "cross_map_spots",
        "status": "completed_M18",
        "detail": "Expanded map_spots.py (177 BVH-verified spots), map_profiles.py (NoMesh envelopes & offline vector radars), and cached 2000955 .mesh files across all 7 competitive maps (de_dust2, de_mirage, de_inferno, de_nuke, de_ancient, de_anubis, de_train).",
    },
    {
        "id": "demoui_0_sniper_pov_live",
        "status": "pending_verification_R13",
        "detail": "Confirm `demoui 0` hides the bottom timeline bar on live AWP/SSG08 multi-kill `pov` streams (9215178296163191052_0.dem multi-kills used USP-S/Galil/AK-47).",
    },
    {
        "id": "fx_and_music_sync",
        "status": "planned",
        "detail": "Integrate existing `--slowmo` / `--depth-stream` (*_dof.mp4) flags with music beat-sync editing.",
    },
    {
        "id": "webui_creative_presets",
        "status": "planned",
        "detail": "Expose CREATIVE_PRESETS, motion-state balance, and 6-family perspective coverage dashboards in webui.py.",
    },
    {
        "id": "gated_ref_platforms",
        "status": "pending_verification_R13",
        "detail": "Douyin link 7708610375738002728 returned HTTP 404 without login cookies; some YouTube downloads hit cookie gates. Never bypass anti-bot/login walls.",
    },
)

EXPECTED_PERSPECTIVE_FAMILIES: tuple[str, ...] = (
    "dynamic_motion",
    "enemy_death",
    "first_person",
    "over_shoulder",
    "panoramic",
    "static",
)

EXPECTED_MOTION_STATES: tuple[str, ...] = ("DYNAMIC", "SLOW_DRIFT", "STATIC")

KEY_TEMPLATES_REFERENCED: tuple[str, ...] = (
    "predator_prey_static",
    "predator_prey_track",
    "hero_closeup",
    "victim_death_pure",
    "static_pure_closeup",
    "static_angle",
    "low_side_action",
    "over_shoulder",
    "death_eye",
    "death_cam",
    "victim_front",
    "map_fixed_panorama",
)


def _live_registry_counts() -> dict[str, Any]:
    from .demo_parse import DEMO_SOURCES
    from .director import DIRECTOR_STYLES
    from .highlights import (
        CREATIVE_PRESETS,
        MOTION_STATES,
        MULTICAM_VARIANTS,
        PERSPECTIVE_FAMILIES,
        STORYBOARD_META,
    )
    from .map_profiles import SUPPORTED_MAPS
    from .map_spots import MAP_SPOTS
    from .recipes import list_recipes
    from .render import ANTICHEAT_PROCESSES
    from .shots import DEFAULT_PARAMS

    builtin_recipes = [r for r in list_recipes() if r.get("_source") == "builtin"]

    return {
        "camera_templates": len(DEFAULT_PARAMS),
        "builtin_recipes": len(builtin_recipes),
        "perspective_mapped_templates": len(PERSPECTIVE_FAMILIES),
        "perspective_families": sorted(set(PERSPECTIVE_FAMILIES.values())),
        "motion_mapped_templates": len(MOTION_STATES),
        "motion_states": sorted(set(MOTION_STATES.values())),
        "creative_presets": sorted(CREATIVE_PRESETS.keys()),
        "multicam_variants": sorted(MULTICAM_VARIANTS.keys()),
        "storyboard_meta_entries": len(STORYBOARD_META),
        "director_styles": sorted(DIRECTOR_STYLES.keys()),
        "supported_maps": list(SUPPORTED_MAPS),
        "demo_sources": list(DEMO_SOURCES),
        "map_fixed_spots": {k: len(v) for k, v in MAP_SPOTS.items()},
        "anticheat_processes_guarded": len(ANTICHEAT_PROCESSES),
    }


def check_experience_drift() -> dict[str, Any]:
    """Verify codified experience constants stay in sync with live code registries."""
    from .highlights import CREATIVE_PRESETS, MOTION_STATES, PERSPECTIVE_FAMILIES
    from .map_spots import MAP_SPOTS
    from .shots import DEFAULT_PARAMS

    errors: list[str] = []
    live = _live_registry_counts()

    missing_templates = [t for t in KEY_TEMPLATES_REFERENCED if t not in DEFAULT_PARAMS]
    if missing_templates:
        errors.append(f"Missing templates in shots.DEFAULT_PARAMS: {missing_templates}")

    unmapped_persp = sorted(set(DEFAULT_PARAMS.keys()) - set(PERSPECTIVE_FAMILIES.keys()))
    if unmapped_persp:
        errors.append(f"Templates missing from highlights.PERSPECTIVE_FAMILIES: {unmapped_persp}")

    unmapped_motion = sorted(set(DEFAULT_PARAMS.keys()) - set(MOTION_STATES.keys()))
    if unmapped_motion:
        errors.append(f"Templates missing from highlights.MOTION_STATES: {unmapped_motion}")

    if tuple(live["perspective_families"]) != EXPECTED_PERSPECTIVE_FAMILIES:
        errors.append(
            f"Perspective families drifted: live={live['perspective_families']} expected={list(EXPECTED_PERSPECTIVE_FAMILIES)}"
        )

    if tuple(live["motion_states"]) != EXPECTED_MOTION_STATES:
        errors.append(
            f"Motion states drifted: live={live['motion_states']} expected={list(EXPECTED_MOTION_STATES)}"
        )

    c30 = CREATIVE_PRESETS.get("cinema_30s")
    if not c30:
        errors.append("Missing CREATIVE_PRESETS['cinema_30s']")
    else:
        gate = QUALITY_GATES["cinema_30s_creative_gates"]
        for key in ("min_kills", "min_duration_sec", "max_far_panoramic_ratio", "min_closeup_ratio"):
            if c30.get(key) != gate[key]:
                errors.append(f"cinema_30s.{key} drifted: live={c30.get(key)} expected={gate[key]}")

    if live["map_fixed_spots"].get("de_dust2", 0) < 30:
        errors.append(f"Expected >= 30 de_dust2 fixed spots, got {live['map_fixed_spots'].get('de_dust2', 0)}")

    for m_req in ("de_mirage", "de_inferno", "de_nuke", "de_ancient", "de_anubis", "de_train"):
        cnt = live["map_fixed_spots"].get(m_req, 0)
        if cnt < 24:
            errors.append(f"Expected >= 24 {m_req} fixed spots, got {cnt}")

    for src_req in ("wanmei", "5e", "b5", "faceit", "valve"):
        if src_req not in live.get("demo_sources", []):
            errors.append(f"Missing demo_source platform: {src_req}")

    if live.get("builtin_recipes", 0) < 6:
        errors.append(f"Expected >= 6 built-in declarative recipes, got {live.get('builtin_recipes', 0)}")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "live_counts": live,
        "schema_version": EXPERIENCE_SCHEMA_VERSION,
        "documented_head_milestone": DOCUMENTED_HEAD_MILESTONE,
        "documented_code_commit": DOCUMENTED_CODE_COMMIT,
        "dust2_spot_total": len(MAP_SPOTS.get("de_dust2", ())),
    }


def get_experience_summary(section: str | None = None) -> dict[str, Any]:
    """Return the full codified experience registry (or one named section)."""
    data: dict[str, Any] = {
        "schema_version": EXPERIENCE_SCHEMA_VERSION,
        "documented_head_milestone": DOCUMENTED_HEAD_MILESTONE,
        "documented_baseline_commit": DOCUMENTED_BASELINE_COMMIT,
        "documented_code_commit": DOCUMENTED_CODE_COMMIT,
        "project": PROJECT_OVERVIEW,
        "live_counts": _live_registry_counts(),
        "milestones": list(MILESTONES),
        "safety": SAFETY_INVARIANTS,
        "hlae_gotchas": list(HLAE_SOURCE2_GOTCHAS),
        "cinematography": CINEMATOGRAPHY_LESSONS,
        "quality_gates": QUALITY_GATES,
        "architecture": list(ARCHITECTURE_LESSONS),
        "roadmap": list(OPEN_ITEMS_AND_ROADMAP),
    }
    if section is None or section == "all":
        return data
    if section not in data:
        raise ValueError(f"Unknown experience section: {section!r}. Choices: {sorted(data.keys())}")
    return {section: data[section]}
