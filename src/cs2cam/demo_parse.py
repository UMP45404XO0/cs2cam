"""Parse a CS2 .dem into analysis/<demo>/{meta.json,events.csv,rounds.csv,tracks.csv}."""
from __future__ import annotations

import datetime
import json
import math
import re
from pathlib import Path

import pandas as pd

from .config import demo_name_of, ensure_dirs, resolve_demo_path

EVENT_COLUMNS = [
    "round_num",
    "tick",
    "time_sec",
    "attacker_name",
    "attacker_steamid",
    "attacker_pos_x",
    "attacker_pos_y",
    "attacker_pos_z",
    "victim_name",
    "victim_steamid",
    "victim_pos_x",
    "victim_pos_y",
    "victim_pos_z",
    "weapon",
    "headshot",
    "noscope",
    "thrusmoke",
    "penetrated",
    "distance",
    "event_type",
]

OPTIONAL_EVENT_FIELDS = ["noscope", "thrusmoke", "penetrated", "headshot", "distance", "weapon"]

TRACK_COLUMNS = ["tick", "time_sec", "steamid", "name", "team_num", "X", "Y", "Z", "pitch", "yaw", "health"]

TRACK_PROPS = ["X", "Y", "Z", "pitch", "yaw", "health", "team_num", "name"]

HIRES_TRACK_COLUMNS = [
    "tick",
    "time_sec",
    "steamid",
    "name",
    "team_num",
    "X",
    "Y",
    "Z",
    "pitch",
    "yaw",
    "health",
    "is_scoped",
    "m_iFOV",
    "duck_amount",
]

HIRES_EXTRA_PROPS = {
    "is_scoped": "CCSPlayerPawn.m_bIsScoped",
    "m_iFOV": "CCSPlayerPawn.CCSPlayer_CameraServices.m_iFOV",
    "duck_amount": "CCSPlayerPawn.CCSPlayer_MovementServices.m_flDuckAmount",
}

SMOKE_COLUMNS = ["start_tick", "end_tick", "x", "y", "z", "radius"]
SMOKE_RADIUS = 144.0

SAMPLE_STEP = 16
HIRES_STEP = 2


def tick_to_time(tick: int, tickrate: int = 64) -> float:
    return float(tick) / float(tickrate)


def time_to_tick(sec: float, tickrate: int = 64) -> int:
    return int(round(float(sec) * float(tickrate)))


def _bool(v) -> bool:
    if v is None:
        return False
    try:
        if isinstance(v, float) and math.isnan(v):
            return False
    except (TypeError, ValueError):
        pass
    return bool(v)


def _num(v) -> float | None:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    if math.isnan(f):
        return None
    return f


def _detect_tickrate(parser) -> int:
    try:
        sc = parser.parse_event("server_cvar")
        if len(sc) == 0:
            return 64
        cols = {c.lower(): c for c in sc.columns}
        name_col = cols.get("cvar_name") or cols.get("cvarname")
        val_col = cols.get("cvar_value") or cols.get("cvarvalue")
        if name_col and val_col:
            mask = sc[name_col].astype(str).str.contains("tickrate", case=False, na=False)
            vals = sc.loc[mask, val_col].astype(str)
            for v in vals:
                f = _num(v)
                if f and 16 <= f <= 128:
                    return int(round(f))
        for c in sc.columns:
            if "cvar" in c.lower() and sc[c].dtype == object:
                mask = sc[c].astype(str).str.lower().str.contains("tickrate")
                if mask.any():
                    for v in sc.loc[mask, cols.get(val_col, c)].astype(str):
                        f = _num(v)
                        if f and 16 <= f <= 128:
                            return int(round(f))
    except Exception:
        pass
    return 64


DEMO_SOURCES = ("auto", "wanmei", "5e", "b5", "faceit", "valve")
DEMO_SOURCE_LABELS = {
    "auto": "自动识别",
    "wanmei": "完美世界竞技平台 (PWA)",
    "5e": "5E对战平台 (5EPlay)",
    "b5": "B5对战平台 (B5CSGO)",
    "faceit": "FACEIT 国际平台",
    "valve": "官匹 (Valve Matchmaking)",
}
PLATFORM_PROFILES: dict[str, dict] = {
    "wanmei": {
        "label": DEMO_SOURCE_LABELS["wanmei"],
        "has_knife_round": True,
        "has_overtime": True,
        "has_coach_slots": False,
        "typical_tickrate": 64,
        "notes": "完美世界竞技平台：CS2 64-tick sub-tick GOTV，含热身与部分赛制刀局，需过滤赛后断线 world 击杀。",
    },
    "5e": {
        "label": DEMO_SOURCE_LABELS["5e"],
        "has_knife_round": True,
        "has_overtime": True,
        "has_coach_slots": False,
        "typical_tickrate": 64,
        "notes": "5E对战平台：独立服热身 + 拼刀选边 + 赛后战绩表截断。",
    },
    "b5": {
        "label": DEMO_SOURCE_LABELS["b5"],
        "has_knife_round": True,
        "has_overtime": True,
        "has_coach_slots": True,
        "typical_tickrate": 64,
        "notes": "B5对战平台：独立竞技服强制热身与拼刀选边（!stay/!switch 引发回合重启），支持加时与教练位过滤。",
    },
    "faceit": {
        "label": DEMO_SOURCE_LABELS["faceit"],
        "has_knife_round": True,
        "has_overtime": True,
        "has_coach_slots": True,
        "typical_tickrate": 64,
        "notes": "FACEIT/ESEA：强制拼刀选边、MR3/MR6 加时赛（>24 回合）、教练/裁判观战槽位过滤。",
    },
    "valve": {
        "label": DEMO_SOURCE_LABELS["valve"],
        "has_knife_round": False,
        "has_overtime": True,
        "has_coach_slots": False,
        "typical_tickrate": 64,
        "notes": "Valve 官方竞技/优先模式：标准 64-tick sub-tick GOTV，无拼刀回合，优先模式含单轮加时。",
    },
}
NON_COMBAT_WEAPONS = frozenset({"world", "worldspawn", "trigger_hurt", ""})
_B5_WORD_RE = re.compile(r"(?<![a-z0-9])b5(?![a-z0-9])", re.IGNORECASE)


def normalize_demo_source(demo_source: str | None) -> str:
    s = str(demo_source or "auto").strip().lower().replace(" ", "").replace("-", "").replace("_", "").replace(".", "")
    aliases = {
        "auto": "auto",
        "自动": "auto",
        "wanmei": "wanmei",
        "pwa": "wanmei",
        "pw": "wanmei",
        "perfectworld": "wanmei",
        "完美": "wanmei",
        "完美世界": "wanmei",
        "5e": "5e",
        "5eplay": "5e",
        "5ewin": "5e",
        "b5": "b5",
        "b5csgo": "b5",
        "b5cs2": "b5",
        "b5esports": "b5",
        "b5对战": "b5",
        "b5对战平台": "b5",
        "b5平台": "b5",
        "b5竞技": "b5",
        "faceit": "faceit",
        "faceitcom": "faceit",
        "fc": "faceit",
        "esea": "faceit",
        "valve": "valve",
        "mm": "valve",
        "official": "valve",
        "官匹": "valve",
    }
    return aliases.get(s, "auto")


def detect_demo_source(
    header: dict,
    events_present: set[str] | None = None,
    had_warmup: bool = False,
    requested: str | None = None,
) -> str:
    """Detect whether a CS2 demo originates from Perfect World, 5E, B5, FACEIT, or Valve MM."""
    if normalize_demo_source(requested) != "auto":
        return normalize_demo_source(requested)
    srv = str((header or {}).get("server_name") or "").lower()
    gdir = str((header or {}).get("game_directory") or "").lower()
    evs = events_present or set()
    if any(k in srv for k in ("完美", "wanmei", "perfect world", "pwa")) or "cs2-linux-server" in gdir:
        return "wanmei"
    if any(k in srv for k in ("b5csgo", "b5esports", "b5对战", "b5竞技")) or _B5_WORD_RE.search(srv) or "b5csgo" in gdir or _B5_WORD_RE.search(gdir):
        return "b5"
    if any(k in srv for k in ("faceit", "esea")) or "faceit" in gdir:
        return "faceit"
    if "valve" in srv or "/opt/srcds/cs2" in gdir:
        return "valve"
    if "5e" in srv or gdir.strip() == "/data/cs2/game/csgo" or ("round_announce_warmup" in evs and had_warmup):
        return "5e"
    return "valve"


def filter_knife_rounds(
    rounds: list[dict],
    deaths: pd.DataFrame,
    eff_source: str,
    warmup_end_tick: int = 0,
) -> tuple[list[dict], int, int]:
    """Exclude pre-match melee knife rounds (5E / B5 / FACEIT / PWA) while preserving live & OT rounds.

    Returns ``(filtered_rounds, new_warmup_end_tick, knife_rounds_filtered)``.
    """
    if eff_source not in ("5e", "wanmei", "b5", "faceit") or len(rounds) < 2 or deaths is None or len(deaths) == 0:
        return list(rounds), int(warmup_end_tick), 0
    if "weapon" not in deaths.columns or "tick" not in deaths.columns:
        return list(rounds), int(warmup_end_tick), 0

    rem = list(rounds)
    wm = int(warmup_end_tick)
    filtered = 0
    # Check at most the first 2 rounds in case a platform emits a warmup+knife double-restart
    min_kills = 2 if eff_source in ("b5", "faceit") else 3
    for _ in range(2):
        if len(rem) < 2:
            break
        r0 = rem[0]
        r0_st = int(r0["start_tick"])
        r0_en = int(r0["end_tick"]) if r0.get("end_tick") is not None else int(rem[1]["start_tick"])
        r0_d = deaths[(deaths["tick"] >= r0_st) & (deaths["tick"] <= r0_en)]
        if len(r0_d) < min_kills:
            break
        weaps = r0_d["weapon"].astype(str).str.lower()
        # Exclude non-combat world deaths before measuring melee ratio
        combat_mask = ~weaps.isin(NON_COMBAT_WEAPONS)
        combat_w = weaps[combat_mask]
        if len(combat_w) < min_kills:
            break
        knife_ratio = float(combat_w.str.contains("knife|bayonet|fists|melee", regex=True).mean())
        if knife_ratio >= 0.80:
            filtered += 1
            wm = max(wm, int(rem[1]["start_tick"]))
            rem = rem[1:]
        else:
            break
    return rem, wm, filtered


def filter_coach_spectators(
    tracks: pd.DataFrame,
    active_combat_steamids: set[int] | None = None,
) -> tuple[pd.DataFrame, int]:
    """Remove non-combat coach / GOTV spectator slots (common in FACEIT & B5 tournament demos).

    A player is dropped ONLY when they never appear on Team 2 (T) or Team 3 (CT) with
    positive health AND never appear in ``active_combat_steamids``. Live players are never dropped.
    """
    if tracks is None or len(tracks) == 0 or "steamid" not in tracks.columns:
        return tracks, 0
    combat_sids = set(active_combat_steamids or ())
    keep_sids: set[int] = set()
    all_sids: set[int] = set()
    for sid_raw, grp in tracks.groupby("steamid"):
        sid = int(sid_raw)
        all_sids.add(sid)
        if sid in combat_sids:
            keep_sids.add(sid)
            continue
        teams = pd.to_numeric(grp["team_num"], errors="coerce").fillna(0) if "team_num" in grp.columns else pd.Series([2])
        hp = pd.to_numeric(grp["health"], errors="coerce").fillna(0) if "health" in grp.columns else pd.Series([100])
        has_live_pawn = bool(((teams.isin([2, 3])) & (hp > 0)).any())
        if has_live_pawn:
            keep_sids.add(sid)
    dropped = len(all_sids - keep_sids)
    if dropped == 0:
        return tracks, 0
    return tracks[tracks["steamid"].isin(keep_sids)].reset_index(drop=True), dropped


def _round_bounds(parser, tickrate: int, demo_source: str = "auto") -> tuple[list[dict], int]:
    """Return ``(live_rounds, warmup_end_tick)`` with warmup/knife restarts filtered out.

    Also populates ``freeze_end_tick``, ``officially_ended_tick``, ``is_final_round``,
    ``cs_win_panel_match_tick``, and ``match_end_tick`` on each round entry so highlight
    planning strictly respects freeze time and stops before post-match victory panels /
    player disconnects on Perfect World, 5E, and Valve official demos.
    """
    starts = parser.parse_event("round_start")
    ends = parser.parse_event("round_end")
    match_start_tick = 0
    for ev_name in ("begin_new_match", "round_announce_match_start"):
        try:
            mdf = parser.parse_event(ev_name)
            if mdf is not None and len(mdf):
                mt = int(mdf["tick"].max())
                if ev_name == "begin_new_match" and mt > 0:
                    match_start_tick = mt
                    break
                if match_start_tick == 0 and mt > 0:
                    match_start_tick = mt
        except Exception:
            continue

    freeze_end_ticks: list[int] = []
    try:
        fdf = parser.parse_event("round_freeze_end")
        if fdf is not None and len(fdf):
            freeze_end_ticks = sorted({int(t) for t in fdf["tick"].tolist()})
    except Exception:
        pass

    officially_ended_ticks: list[int] = []
    try:
        odf = parser.parse_event("round_officially_ended")
        if odf is not None and len(odf):
            officially_ended_ticks = sorted({int(t) for t in odf["tick"].tolist()})
    except Exception:
        pass

    cs_win_panel_match_tick = 0
    try:
        wdf = parser.parse_event("cs_win_panel_match")
        if wdf is not None and len(wdf):
            cs_win_panel_match_tick = int(wdf["tick"].min())
    except Exception:
        pass

    raw_starts: list[dict] = []
    if len(starts):
        for _, r in starts.iterrows():
            rn = int(r["round"])
            tk = int(r["tick"])
            if rn >= 1:
                raw_starts.append({"round": rn, "start_tick": tk})
    raw_starts.sort(key=lambda x: x["start_tick"])

    # Collapse duplicate round_start events for the same round number (keep the latest restart)
    # and drop warmup starts occurring strictly before begin_new_match (allowing a 2s tolerance).
    had_warmup = False
    dedup_by_round: dict[int, int] = {}
    for s in raw_starts:
        rn, tk = s["round"], s["start_tick"]
        if match_start_tick > 2 * tickrate and tk < match_start_tick - 2 * tickrate:
            had_warmup = True
            continue
        if rn in dedup_by_round:
            had_warmup = True
        dedup_by_round[rn] = tk

    s_rows = [{"round": rn, "start_tick": tk} for rn, tk in sorted(dedup_by_round.items(), key=lambda kv: kv[1])]
    if not s_rows and raw_starts:
        s_rows = [raw_starts[-1]]

    e_rows: dict[int, dict] = {}
    if len(ends):
        for _, r in ends.iterrows():
            rn = int(r["round"])
            tk = int(r["tick"])
            if rn < 1:
                continue
            r_start = dedup_by_round.get(rn, 0)
            if tk < r_start:
                continue
            e_rows[rn] = {
                "end_tick": tk,
                "winner": str(r.get("winner", "")),
                "reason": str(r.get("reason", "")),
            }

    rounds = []
    for i, s in enumerate(s_rows):
        rn = s["round"]
        st_tk = int(s["start_tick"])
        next_st = int(s_rows[i + 1]["start_tick"]) if i + 1 < len(s_rows) else None
        end_tick = e_rows.get(rn, {}).get("end_tick")
        if end_tick is None:
            end_tick = next_st
        # Match round_freeze_end strictly inside [st_tk, end_tick or next_st]
        hi_bound = int(end_tick) if end_tick is not None else (next_st if next_st is not None else st_tk + 30 * tickrate)
        frz_candidates = [ft for ft in freeze_end_ticks if st_tk <= ft <= hi_bound]
        freeze_end = frz_candidates[0] if frz_candidates else None
        # Match round_officially_ended after end_tick (or before next_st)
        off_lo = int(end_tick) if end_tick is not None else st_tk
        off_hi = next_st if next_st is not None else (off_lo + 12 * tickrate)
        off_candidates = [ot for ot in officially_ended_ticks if off_lo <= ot <= off_hi]
        officially_ended = off_candidates[0] if off_candidates else None
        rounds.append(
            {
                "round_num": rn,
                "start_tick": st_tk,
                "freeze_end_tick": freeze_end,
                "end_tick": end_tick,
                "officially_ended_tick": officially_ended,
                "winner": e_rows.get(rn, {}).get("winner"),
                "reason": e_rows.get(rn, {}).get("reason"),
            }
        )
    rounds.sort(key=lambda r: r["round_num"])
    final_end_tick = int(rounds[-1]["end_tick"]) if (rounds and rounds[-1].get("end_tick") is not None) else 0
    if cs_win_panel_match_tick > 0 and final_end_tick > 0:
        match_end_tick = min(final_end_tick, cs_win_panel_match_tick)
    else:
        match_end_tick = final_end_tick or cs_win_panel_match_tick
    for idx, r in enumerate(rounds):
        r["is_final_round"] = (idx == len(rounds) - 1)
        r["cs_win_panel_match_tick"] = cs_win_panel_match_tick if cs_win_panel_match_tick > 0 else None
        r["match_end_tick"] = match_end_tick if match_end_tick > 0 else None
    warmup_end_tick = int(rounds[0]["start_tick"]) if (had_warmup and rounds) else 0
    return rounds, warmup_end_tick


def _round_for_tick(rounds: list[dict], tick: int) -> int:
    cur = rounds[0]["round_num"] if rounds else 1
    for r in rounds:
        if r["start_tick"] <= tick:
            cur = r["round_num"]
        else:
            break
    return cur


def _merge_windows(windows: list[tuple[int, int]], max_tick: int) -> list[tuple[int, int]]:
    cleaned = []
    for a, b in windows:
        lo = max(0, int(a))
        hi = min(max_tick, int(b))
        if hi >= lo:
            cleaned.append((lo, hi))
    if not cleaned:
        return []
    cleaned.sort()
    merged = [cleaned[0]]
    for lo, hi in cleaned[1:]:
        if lo <= merged[-1][1] + 4:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    return merged


def _extract_smokes(demo_path: Path, parser, tickrate: int) -> pd.DataFrame:
    """Extract smoke volumes directly from the open demoparser2 instance (avoids re-parsing the full .dem)."""
    try:
        det = parser.parse_event("smokegrenade_detonate")
        if det is not None and len(det):
            dur = int(round(18.0 * tickrate))
            exp_by_eid: dict[int, int] = {}
            try:
                exp = parser.parse_event("smokegrenade_expired")
                if exp is not None and len(exp) and "entityid" in exp.columns:
                    for _, er in exp.iterrows():
                        try:
                            exp_by_eid[int(er["entityid"])] = int(er["tick"])
                        except (TypeError, ValueError):
                            pass
            except Exception:
                pass
            rows = []
            for _, r in det.iterrows():
                st = int(r["tick"])
                en = st + dur
                if "entityid" in det.columns:
                    try:
                        eid = int(r["entityid"])
                        if eid in exp_by_eid and exp_by_eid[eid] > st:
                            en = exp_by_eid[eid]
                    except (TypeError, ValueError):
                        pass
                rows.append(
                    {
                        "start_tick": st,
                        "end_tick": en,
                        "x": float(r.get("x", 0.0)),
                        "y": float(r.get("y", 0.0)),
                        "z": float(r.get("z", 0.0)),
                        "radius": SMOKE_RADIUS,
                    }
                )
            return pd.DataFrame(rows, columns=SMOKE_COLUMNS)
    except Exception:
        pass
    try:
        import awpy

        d = awpy.Demo(str(demo_path))
        sm = d.smokes
        if sm is not None and sm.height > 0:
            pdf = sm.to_pandas()
            rows = []
            for _, r in pdf.iterrows():
                rows.append(
                    {
                        "start_tick": int(r["start_tick"]),
                        "end_tick": int(r["end_tick"]),
                        "x": float(r["x"]),
                        "y": float(r["y"]),
                        "z": float(r["z"]),
                        "radius": SMOKE_RADIUS,
                    }
                )
            return pd.DataFrame(rows, columns=SMOKE_COLUMNS)
    except Exception:
        pass
    return pd.DataFrame(columns=SMOKE_COLUMNS)


def _extract_players(parser, info_name: dict[int, str], info_team: dict[int, int], last_tick: int) -> dict[str, dict]:
    players: dict[str, dict] = {}
    for sid, name in info_name.items():
        players[str(sid)] = {
            "steamid": int(sid),
            "name": name,
            "team_num": int(info_team.get(sid, 0)),
            "user_id": None,
            "entity_id": None,
        }
    try:
        probe_ticks = sorted({min(last_tick, max(1, int(last_tick * f))) for f in (0.05, 0.25, 0.6)})
        df = parser.parse_ticks(["user_id", "entity_id"], ticks=probe_ticks)
        if df is not None and len(df):
            for _, r in df.iterrows():
                try:
                    sid = int(r["steamid"])
                except (TypeError, ValueError):
                    continue
                key = str(sid)
                entry = players.setdefault(
                    key,
                    {
                        "steamid": sid,
                        "name": str(r.get("name", f"player_{sid}")).strip(),
                        "team_num": int(info_team.get(sid, 0)),
                        "user_id": None,
                        "entity_id": None,
                    },
                )
                if entry["user_id"] is None and pd.notna(r.get("user_id")):
                    entry["user_id"] = int(r["user_id"])
                if entry["entity_id"] is None and pd.notna(r.get("entity_id")):
                    entry["entity_id"] = int(r["entity_id"])
    except Exception:
        pass
    return players


def _extract_hires_tracks(
    parser,
    kill_ticks: list[int],
    last_tick: int,
    tickrate: int,
    info_name: dict[int, str],
    info_team: dict[int, int],
    step: int = HIRES_STEP,
) -> pd.DataFrame:
    if not kill_ticks:
        return pd.DataFrame(columns=HIRES_TRACK_COLUMNS)
    lead = int(round(3.5 * tickrate))
    tail = int(round(2.5 * tickrate))
    windows = _merge_windows([(t - lead, t + tail) for t in kill_ticks], max_tick=last_tick)
    ticks_set: set[int] = set()
    for lo, hi in windows:
        for tk in range(lo, hi + 1, max(1, int(step))):
            ticks_set.add(tk)
        ticks_set.add(hi)
    ticks = sorted(ticks_set)
    if not ticks:
        return pd.DataFrame(columns=HIRES_TRACK_COLUMNS)
    props = list(TRACK_PROPS) + list(HIRES_EXTRA_PROPS.values())
    try:
        df = parser.parse_ticks(props, ticks=ticks)
    except Exception:
        df = parser.parse_ticks(list(TRACK_PROPS), ticks=ticks)
    if df is None or len(df) == 0:
        return pd.DataFrame(columns=HIRES_TRACK_COLUMNS)
    df = df.copy()
    for short, full in HIRES_EXTRA_PROPS.items():
        if full in df.columns:
            df[short] = df[full]
        elif short not in df.columns:
            df[short] = 0 if short != "is_scoped" else False
    df["time_sec"] = df["tick"].astype(float) / tickrate
    for c in ("X", "Y", "Z", "pitch", "yaw", "health", "m_iFOV", "duck_amount"):
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df["is_scoped"] = df["is_scoped"].fillna(False).astype(bool)
    df["m_iFOV"] = df["m_iFOV"].fillna(0).astype(int)
    df["duck_amount"] = df["duck_amount"].fillna(0.0).astype(float)
    df = df.dropna(subset=["X", "Y", "Z", "tick"])
    if "name" not in df.columns:
        df["name"] = df["steamid"].map(lambda s: info_name.get(int(s), f"player_{int(s)}"))
    df["name"] = df["name"].astype(str).str.replace("b'", "", regex=False).str.rstrip("'").str.strip()
    df["steamid"] = df["steamid"].astype("int64")
    if "team_num" not in df.columns:
        df["team_num"] = df["steamid"].map(info_team).fillna(0).astype(int)
    return df[HIRES_TRACK_COLUMNS]


def _nearest_track(track_by_id: dict[int, pd.DataFrame], steamid: int, tick: int, max_dt: int = 32):
    df = track_by_id.get(int(steamid)) if steamid is not None else None
    if df is None or df.empty:
        return None
    idx = (df["tick"] - tick).abs().idxmin()
    row = df.loc[idx]
    if abs(int(row["tick"]) - tick) > max_dt:
        return None
    return row


def _extract_world_anchors(
    parser,
    rounds: list[dict],
    track_by_id: dict[int, pd.DataFrame],
    kill_rows: list[dict],
    tickrate: int,
    warmup_end_tick: int,
    match_end_tick: int,
) -> list[dict]:
    """Extract real 3D narrative world anchors (C4, utility throws/detonations, fallen enemies)."""
    anchors: list[dict] = []
    round_end_map = {int(r["round_num"]): int(r["end_tick"]) for r in rounds if r.get("end_tick") is not None}

    def _valid_tick(tk: int) -> bool:
        if warmup_end_tick > 0 and tk < warmup_end_tick:
            return False
        if match_end_tick > 0 and tk > match_end_tick + int(0.5 * tickrate):
            return False
        return True

    # 1. C4 planted / dropped (resolve exact 3D position from planter/dropper track at that tick)
    for ev_name, kind, life_sec in (
        ("bomb_planted", "c4_planted", 40.0),
        ("bomb_dropped", "c4_dropped", 18.0),
    ):
        try:
            df = parser.parse_event(ev_name)
        except Exception:
            df = None
        if df is None or len(df) == 0:
            continue
        for _, r in df.iterrows():
            tk = int(r["tick"])
            if not _valid_tick(tk):
                continue
            try:
                usid = int(r.get("user_steamid"))
            except (TypeError, ValueError):
                usid = None
            prow = _nearest_track(track_by_id, usid, tk) if usid is not None else None
            if prow is None:
                continue
            rn = _round_for_tick(rounds, tk)
            r_end = round_end_map.get(rn, tk + int(life_sec * tickrate))
            anchors.append(
                {
                    "kind": kind,
                    "category": "c4",
                    "round_num": rn,
                    "start_tick": tk,
                    "end_tick": min(r_end, tk + int(life_sec * tickrate)),
                    "x": round(float(prow["X"]), 1),
                    "y": round(float(prow["Y"]), 1),
                    "z": round(float(prow["Z"]) + 8.0, 1),
                    "actor_steamid": int(usid or 0),
                    "label": "已安放 C4" if kind == "c4_planted" else "掉落 C4",
                }
            )

    # 2. Utility detonations / burns (exact x, y, z directly from CS2 game events)
    for ev_name, kind, lbl, pre_s, post_s in (
        ("hegrenade_detonate", "he_grenade", "高爆手雷", 1.2, 2.0),
        ("flashbang_detonate", "flashbang", "闪光弹", 1.0, 1.5),
        ("inferno_startburn", "molotov", "燃烧弹火区", 0.6, 7.0),
        ("smokegrenade_detonate", "smoke_grenade", "烟雾弹落点", 1.0, 6.0),
    ):
        try:
            df = parser.parse_event(ev_name)
        except Exception:
            df = None
        if df is None or len(df) == 0:
            continue
        for _, r in df.iterrows():
            tk = int(r["tick"])
            if not _valid_tick(tk):
                continue
            try:
                x, y, z = float(r.get("x")), float(r.get("y")), float(r.get("z"))
            except (TypeError, ValueError):
                continue
            if math.isnan(x) or math.isnan(y) or math.isnan(z):
                continue
            rn = _round_for_tick(rounds, tk)
            r_end = round_end_map.get(rn, tk + int(post_s * tickrate))
            try:
                usid = int(r.get("user_steamid") or 0)
            except (TypeError, ValueError):
                usid = 0
            anchors.append(
                {
                    "kind": kind,
                    "category": "utility",
                    "round_num": rn,
                    "start_tick": max(0, tk - int(pre_s * tickrate)),
                    "end_tick": min(r_end, tk + int(post_s * tickrate)),
                    "x": round(x, 1),
                    "y": round(y, 1),
                    "z": round(z + 12.0, 1),
                    "actor_steamid": usid,
                    "label": lbl,
                }
            )

    # 3. Fallen enemy / dropped weapon spots from confirmed combat kills
    for kr in kill_rows:
        vx, vy, vz = kr.get("victim_pos_x"), kr.get("victim_pos_y"), kr.get("victim_pos_z")
        if any(v is None or (isinstance(v, float) and math.isnan(v)) for v in (vx, vy, vz)):
            continue
        tk = int(kr["tick"])
        rn = int(kr["round_num"])
        r_end = round_end_map.get(rn, tk + int(12.0 * tickrate))
        anchors.append(
            {
                "kind": "fallen_enemy",
                "category": "fallen_enemy",
                "round_num": rn,
                "start_tick": tk,
                "end_tick": min(r_end, tk + int(12.0 * tickrate)),
                "x": round(float(vx), 1),
                "y": round(float(vy), 1),
                "z": round(float(vz) + 16.0, 1),
                "actor_steamid": int(kr.get("attacker_steamid") or 0),
                "victim_steamid": int(kr.get("victim_steamid") or 0),
                "weapon": str(kr.get("weapon") or ""),
                "label": f"阵亡对手 ({kr.get('victim_name', '')})",
            }
        )

    anchors.sort(key=lambda a: (a["round_num"], a["start_tick"]))
    return anchors


def parse_demo(demo_path: str, config: dict, force: bool = False, demo_source: str = "auto") -> dict:
    """Parse a demo (idempotent unless force=True). Returns meta dict."""
    ensure_dirs(config)
    path = resolve_demo_path(demo_path, config)
    demo_name = demo_name_of(path)
    out_dir = Path(config["analysis_dir"]) / demo_name
    meta_path = out_dir / "meta.json"
    req_source = normalize_demo_source(demo_source)
    if meta_path.is_file() and not force:
        existing = json.loads(meta_path.read_text(encoding="utf-8"))
        if req_source == "auto" or existing.get("demo_source") == req_source:
            return existing

    from demoparser2 import DemoParser

    parser = DemoParser(str(path))
    header = parser.parse_header()
    tickrate = _detect_tickrate(parser)
    map_name = header.get("map_name", "unknown")
    try:
        events_present = set(parser.list_game_events())
    except Exception:
        events_present = set()
    rounds, warmup_end_tick = _round_bounds(parser, tickrate, demo_source=req_source)
    detected_source = detect_demo_source(header, events_present=events_present, had_warmup=(warmup_end_tick > 0))
    eff_source = detected_source if req_source == "auto" else req_source
    match_end_tick = int(rounds[-1].get("match_end_tick") or 0) if rounds else 0
    cs_win_panel_match_tick = int(rounds[-1].get("cs_win_panel_match_tick") or 0) if rounds else 0

    player_info = parser.parse_player_info()
    info_name = {}
    info_team = {}
    if len(player_info):
        for _, r in player_info.iterrows():
            try:
                sid = int(r["steamid"])
            except (TypeError, ValueError):
                continue
            info_name[sid] = str(r.get("name", f"player_{sid}")).strip()
            info_team[sid] = int(r.get("team_number", 0) or 0)

    deaths = parser.parse_event("player_death")
    death_cols = set(deaths.columns)
    fields_missing = [f for f in OPTIONAL_EVENT_FIELDS if f not in death_cols]

    # Detect & filter 5E / B5 / FACEIT / Perfect World pre-match melee knife rounds
    rounds, warmup_end_tick, knife_rounds_filtered = filter_knife_rounds(
        rounds, deaths, eff_source, warmup_end_tick=warmup_end_tick
    )

    last_tick = 0
    if len(deaths):
        last_tick = max(last_tick, int(deaths["tick"].max()))
    for r in rounds:
        if r["end_tick"]:
            last_tick = max(last_tick, int(r["end_tick"]))
    if last_tick <= 0:
        last_tick = int(rounds[-1]["start_tick"] + tickrate * 60) if rounds else tickrate * 120

    ticks = list(range(0, last_tick + 1, SAMPLE_STEP))
    tracks = parser.parse_ticks(TRACK_PROPS, ticks=ticks)
    tracks = tracks.copy()
    tracks["time_sec"] = tracks["tick"].astype(float) / tickrate
    for c in ("X", "Y", "Z", "pitch", "yaw", "health"):
        if c in tracks.columns:
            tracks[c] = pd.to_numeric(tracks[c], errors="coerce")
    tracks = tracks.dropna(subset=["X", "Y", "Z", "tick"])
    if "name" not in tracks.columns:
        tracks["name"] = tracks["steamid"].map(lambda s: info_name.get(int(s), f"player_{int(s)}"))
    tracks["name"] = tracks["name"].astype(str).str.replace("b'", "", regex=False).str.rstrip("'").str.strip()
    tracks["steamid"] = tracks["steamid"].astype("int64")
    if "team_num" not in tracks.columns:
        tracks["team_num"] = tracks["steamid"].map(info_team).fillna(0).astype(int)
    tracks = tracks[TRACK_COLUMNS]
    # Filter non-combat FACEIT / B5 coach & GOTV spectator slots without ever dropping live players
    combat_sids: set[int] = set()
    if len(deaths):
        for col in ("attacker_steamid", "user_steamid"):
            if col in deaths.columns:
                for val in deaths[col].dropna().tolist():
                    try:
                        iv = int(val)
                        if iv > 0:
                            combat_sids.add(iv)
                    except (TypeError, ValueError):
                        pass
    tracks, coach_slots_filtered = filter_coach_spectators(tracks, active_combat_steamids=combat_sids)
    out_dir.mkdir(parents=True, exist_ok=True)
    tracks.to_csv(out_dir / "tracks.csv", index=False, encoding="utf-8-sig")

    track_by_id = {int(sid): df.sort_values("tick").reset_index(drop=True) for sid, df in tracks.groupby("steamid")}

    events_rows = []
    kill_rows = []
    warmup_kills_filtered = 0
    filtered_non_combat_kills = 0
    post_match_cutoff = (match_end_tick + int(0.5 * tickrate)) if match_end_tick > 0 else 0
    if len(deaths):
        deaths = deaths.sort_values("tick").reset_index(drop=True)
        for _, r in deaths.iterrows():
            tick = int(r["tick"])
            if warmup_end_tick > 0 and tick < warmup_end_tick:
                warmup_kills_filtered += 1
                continue
            weapon_str = str(r.get("weapon", "") or "").strip()
            attacker_sid = r.get("attacker_steamid")
            victim_sid = r.get("user_steamid")
            try:
                asid = int(attacker_sid)
            except (TypeError, ValueError):
                asid = None
            try:
                vsid = int(victim_sid)
            except (TypeError, ValueError):
                vsid = None
            # Filter out disconnect self-kills (weapon="world"), world/fall suicides, and post-match deaths
            if (
                weapon_str.lower() in NON_COMBAT_WEAPONS
                or asid is None
                or asid == 0
                or (vsid is not None and asid == vsid)
                or (post_match_cutoff > 0 and tick > post_match_cutoff)
            ):
                filtered_non_combat_kills += 1
                continue
            arow = _nearest_track(track_by_id, asid, tick) if asid is not None else None
            vrow = _nearest_track(track_by_id, vsid, tick) if vsid is not None else None
            attacker_name = str(r.get("attacker_name", "") or "").strip()
            victim_name = str(r.get("user_name", "") or "").strip()
            if not attacker_name and asid is not None:
                attacker_name = info_name.get(asid, f"player_{asid}")
            if not victim_name and vsid is not None:
                victim_name = info_name.get(vsid, f"player_{vsid}")
            row = {
                "round_num": _round_for_tick(rounds, tick),
                "tick": tick,
                "time_sec": tick_to_time(tick, tickrate),
                "attacker_name": attacker_name,
                "attacker_steamid": int(asid) if asid is not None else 0,
                "attacker_pos_x": float(arow["X"]) if arow is not None else float("nan"),
                "attacker_pos_y": float(arow["Y"]) if arow is not None else float("nan"),
                "attacker_pos_z": float(arow["Z"]) if arow is not None else float("nan"),
                "victim_name": victim_name,
                "victim_steamid": int(vsid) if vsid is not None else 0,
                "victim_pos_x": float(vrow["X"]) if vrow is not None else float("nan"),
                "victim_pos_y": float(vrow["Y"]) if vrow is not None else float("nan"),
                "victim_pos_z": float(vrow["Z"]) if vrow is not None else float("nan"),
                "weapon": weapon_str,
                "headshot": _bool(r.get("headshot", False)),
                "noscope": _bool(r.get("noscope", False)),
                "thrusmoke": _bool(r.get("thrusmoke", False)),
                "penetrated": _bool(r.get("penetrated", False)),
                "distance": _num(r.get("distance", None)),
                "event_type": "player_death",
            }
            kill_rows.append(row)
            events_rows.append(row)

    events_df = pd.DataFrame(kill_rows, columns=EVENT_COLUMNS)
    events_df.to_csv(out_dir / "events.csv", index=False, encoding="utf-8-sig")

    rounds_rows = []
    for r in rounds:
        rounds_rows.append(
            {
                "round_num": r["round_num"],
                "start_tick": r["start_tick"],
                "freeze_end_tick": r.get("freeze_end_tick"),
                "end_tick": r["end_tick"],
                "officially_ended_tick": r.get("officially_ended_tick"),
                "winner": r.get("winner"),
                "reason": r.get("reason"),
            }
        )
    pd.DataFrame(
        rounds_rows,
        columns=["round_num", "start_tick", "freeze_end_tick", "end_tick", "officially_ended_tick", "winner", "reason"],
    ).to_csv(out_dir / "rounds.csv", index=False, encoding="utf-8-sig")

    smokes_df = _extract_smokes(Path(path), parser, tickrate)
    smokes_df.to_csv(out_dir / "smokes.csv", index=False, encoding="utf-8-sig")

    players_map = _extract_players(parser, info_name, info_team, last_tick)
    # Record disconnect ticks per player so highlight planning never tracks a disconnected player
    try:
        disc_df = parser.parse_event("player_disconnect")
        if disc_df is not None and len(disc_df):
            for _, dr in disc_df.iterrows():
                try:
                    dsid = str(int(dr.get("user_steamid") or dr.get("xuid")))
                    dtk = int(dr["tick"])
                    if dsid in players_map:
                        players_map[dsid].setdefault("disconnect_ticks", []).append(dtk)
                except (TypeError, ValueError):
                    pass
    except Exception:
        pass
    (out_dir / "players.json").write_text(json.dumps(players_map, ensure_ascii=False, indent=2), encoding="utf-8")

    world_anchors = _extract_world_anchors(
        parser, rounds, track_by_id, kill_rows, tickrate, warmup_end_tick, match_end_tick
    )
    (out_dir / "world_anchors.json").write_text(
        json.dumps({"demo_name": demo_name, "anchors": world_anchors}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    kill_ticks = [int(r["tick"]) for r in kill_rows]
    hires_df = _extract_hires_tracks(parser, kill_ticks, last_tick, tickrate, info_name, info_team, step=HIRES_STEP)
    if len(hires_df):
        hires_df.to_csv(out_dir / "tracks_hires.csv", index=False, encoding="utf-8-sig")

    cfg_cs2_version = str(config.get("cs2_version", "") or "")
    patch_version = str(header.get("patch_version", "") or "")
    version_match = bool(patch_version and cfg_cs2_version and patch_version == "".join(cfg_cs2_version.split(".")))

    max_tick = int(tracks["tick"].max()) if len(tracks) else int(last_tick)
    if len(hires_df):
        max_tick = max(max_tick, int(hires_df["tick"].max()))
    meta = {
        "demo_path": str(Path(path).resolve()),
        "demo_name": demo_name,
        "demo_source": eff_source,
        "demo_source_detected": detected_source,
        "demo_source_requested": req_source,
        "demo_source_label": DEMO_SOURCE_LABELS.get(eff_source, eff_source),
        "map_name": map_name,
        "tickrate": tickrate,
        "max_tick": max_tick,
        "warmup_end_tick": int(warmup_end_tick),
        "warmup_kills_filtered": int(warmup_kills_filtered),
        "knife_rounds_filtered": int(knife_rounds_filtered),
        "coach_slots_filtered": int(coach_slots_filtered),
        "has_overtime": bool(len(rounds) > 24),
        "filtered_non_combat_kills": int(filtered_non_combat_kills),
        "match_end_tick": int(match_end_tick),
        "cs_win_panel_match_tick": int(cs_win_panel_match_tick),
        "n_world_anchors": len(world_anchors),
        "server_name": header.get("server_name", ""),
        "demo_version": header.get("demo_version_name", "") or header.get("demo_version_guid", ""),
        "header": header,
        "n_events": len(events_rows),
        "n_rounds": len(rounds),
        "n_kills": len(events_rows),
        "n_smokes": int(len(smokes_df)),
        "cs2_version": cfg_cs2_version,
        "patch_version": patch_version,
        "version_match": version_match,
        "fields_missing": fields_missing,
        "n_track_rows": int(len(tracks)),
        "n_hires_rows": int(len(hires_df)),
        "hires_step": HIRES_STEP,
        "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "out_dir": str(out_dir),
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta
