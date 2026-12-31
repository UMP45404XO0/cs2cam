"""Full-round player documentary inspector & unlimited-duration thematic storyboard planner.

Reads per-round player kills, survival intervals, weapons, C4 and utility anchors,
and builds a complete, unlimited-duration multi-act camera plan tracking one chosen
player across an entire live round from freeze_end to round_end (strictly bounded
before round_officially_ended / cs_win_panel_match / disconnect).
"""
from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .highlights import STORYBOARD_META, _load_round_bounds, _team_map


def _load_world_anchors_map(demo_name: str, config: dict) -> dict[int, list[dict[str, Any]]]:
    p = Path(config["analysis_dir"]) / demo_name / "world_anchors.json"
    if not p.is_file():
        return {}
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        items = raw.get("anchors") if isinstance(raw, dict) else (raw if isinstance(raw, list) else [])
    except Exception:
        return {}
    out: dict[int, list[dict[str, Any]]] = {}
    for a in items or []:
        if not isinstance(a, dict):
            continue
        rn = int(a.get("round_num") or 0)
        out.setdefault(rn, []).append(a)
    return out

REASON_ZH: dict[str, str] = {
    "t_killed": "T 全员阵亡",
    "ct_killed": "CT 全员阵亡",
    "bomb_defused": "C4 已拆除",
    "bomb_exploded": "C4 引爆",
    "target_bombed": "C4 引爆",
    "time_expired": "时间耗尽",
    "round_draw": "回合平局",
    "ct_win": "CT 获胜",
    "t_win": "T 获胜",
}


def _kill_badge(n_kills: int) -> str:
    if n_kills >= 5:
        return f"ACE {n_kills}杀"
    if n_kills == 4:
        return "4K 四杀"
    if n_kills == 3:
        return "3K 三杀"
    if n_kills == 2:
        return "2K 双杀"
    if n_kills == 1:
        return "1K 击杀"
    return "全程跟拍"


def _load_meta_and_tables(demo_name: str, config: dict) -> tuple[Path, dict, pd.DataFrame, pd.DataFrame, dict]:
    adir = Path(config["analysis_dir"]) / demo_name
    meta_p = adir / "meta.json"
    ev_p = adir / "events.csv"
    tr_p = adir / "tracks.csv"
    if not meta_p.is_file() or not tr_p.is_file():
        raise FileNotFoundError(f"missing parsed analysis for demo={demo_name!r} in {adir}")
    meta = json.loads(meta_p.read_text(encoding="utf-8"))
    ev = pd.read_csv(ev_p) if ev_p.is_file() and ev_p.stat().st_size > 8 else pd.DataFrame()
    tr = pd.read_csv(tr_p)
    players_meta = {}
    pl_p = adir / "players.json"
    if pl_p.is_file():
        try:
            players_meta = json.loads(pl_p.read_text(encoding="utf-8"))
        except Exception:
            players_meta = {}
    return adir, meta, ev, tr, players_meta


def _safe_round_window(
    rb: dict[str, int | None],
    tickrate: int,
    max_demo_tick: int,
    win_panel_tick: int | None,
) -> tuple[int, int]:
    st = int(rb.get("start_tick") or 0)
    frz = rb.get("freeze_end_tick")
    live_start = int(frz) if frz is not None and int(frz) >= st else (st + int(round(1.0 * tickrate)))
    end_t = rb.get("end_tick")
    off_t = rb.get("officially_ended_tick")
    nxt_t = rb.get("next_start_tick")
    is_final = bool(rb.get("is_final_round"))

    eof_cap = max(live_start + tickrate, max_demo_tick - int(round(1.5 * tickrate)))
    caps = [eof_cap]
    if end_t is not None:
        tail = int(round(0.55 * tickrate)) if is_final else int(round(1.25 * tickrate))
        caps.append(int(end_t) + tail)
    if off_t is not None and int(off_t) > live_start:
        caps.append(int(off_t) - int(round(0.35 * tickrate)))
    if nxt_t is not None and int(nxt_t) > live_start:
        caps.append(int(nxt_t) - int(round(0.8 * tickrate)))
    if is_final and win_panel_tick is not None and int(win_panel_tick) > live_start:
        caps.append(int(win_panel_tick) - int(round(0.65 * tickrate)))

    safe_end = min(caps)
    if safe_end <= live_start + int(round(1.0 * tickrate)):
        safe_end = min(eof_cap, (int(end_t) if end_t is not None else live_start + 15 * tickrate))
    return int(live_start), int(max(live_start + tickrate, safe_end))


def summarize_rounds_players(demo_name: str, config: dict) -> dict[str, Any]:
    """Return paginated-friendly per-round kill & player activity summary for the demo."""
    adir, meta, ev, tr, players_meta = _load_meta_and_tables(demo_name, config)
    tickrate = int(meta.get("tickrate") or 64)
    max_demo_tick = int(meta.get("max_tick") or (int(tr["tick"].max()) if len(tr) else 0))
    win_panel_tick = meta.get("cs_win_panel_match_tick")
    round_bounds = _load_round_bounds(demo_name, config)
    anchors_by_round = _load_world_anchors_map(demo_name, config)
    teams_global = _team_map(tr)

    # Filter real kill events (skip world/suicide pseudo kills)
    if len(ev):
        ev = ev.copy()
        if "event_type" in ev.columns:
            ev = ev[ev["event_type"].astype(str).str.lower().isin({"kill", "player_death"})]
        if "weapon" in ev.columns:
            ev = ev[~ev["weapon"].astype(str).str.lower().isin({"world", "worldspawn", "trigger_hurt"})]
        if "attacker_steamid" in ev.columns and "victim_steamid" in ev.columns:
            ev = ev[ev["attacker_steamid"].notna() & (ev["attacker_steamid"] != ev["victim_steamid"])]

    # Pre-index tracks by tick for fast per-round slicing
    tr_ticks = pd.to_numeric(tr["tick"], errors="coerce").fillna(-1).astype(int)
    tr_sid = pd.to_numeric(tr["steamid"], errors="coerce").fillna(0).astype("int64")
    has_alive = "is_alive" in tr.columns
    if has_alive:
        tr_alive = tr["is_alive"].astype(bool)
    else:
        tr_alive = pd.Series(True, index=tr.index)

    # Build round list from rounds.csv (fallback to distinct round_num in events)
    round_nums = sorted(round_bounds.keys())
    if not round_nums and len(ev) and "round_num" in ev.columns:
        round_nums = sorted({int(x) for x in pd.to_numeric(ev["round_num"], errors="coerce").dropna().astype(int) if x > 0})

    rounds_out: list[dict[str, Any]] = []
    highlight_rounds: list[int] = []
    total_kills_all = 0

    for rn in round_nums:
        rb = round_bounds.get(rn) or {}
        live_start, safe_end = _safe_round_window(rb, tickrate, max_demo_tick, win_panel_tick)
        st = int(rb.get("start_tick") or live_start)
        end_t = int(rb.get("end_tick") or safe_end)
        live_dur = round(max(0.0, (safe_end - live_start) / float(tickrate)), 2)

        # Round events
        if len(ev) and "round_num" in ev.columns:
            rev = ev[
                (pd.to_numeric(ev["round_num"], errors="coerce").fillna(-1).astype(int) == rn)
                & (pd.to_numeric(ev["tick"], errors="coerce").fillna(-1).astype(int) >= st)
                & (pd.to_numeric(ev["tick"], errors="coerce").fillna(-1).astype(int) <= safe_end + tickrate)
            ].sort_values("tick")
        else:
            rev = pd.DataFrame()

        # Round tracks
        rtr_mask = (tr_ticks >= live_start) & (tr_ticks <= safe_end)
        rtr = tr.loc[rtr_mask]

        # Collect players active in this round
        players_map: dict[int, dict[str, Any]] = {}
        if len(rtr):
            rtr_sids = tr_sid.loc[rtr_mask]
            rtr_al = tr_alive.loc[rtr_mask]
            rtr_tk = tr_ticks.loc[rtr_mask]
            for sid_val, grp in rtr.groupby(rtr_sids):
                sid = int(sid_val)
                if sid <= 0:
                    continue
                al_mask = rtr_al.loc[grp.index]
                al_ticks = rtr_tk.loc[grp.index][al_mask]
                if len(al_ticks) == 0:
                    continue
                t0 = int(al_ticks.min())
                t1 = int(al_ticks.max())
                nm = str(grp["name"].dropna().iloc[0]) if "name" in grp.columns and len(grp["name"].dropna()) else str(sid)
                tm = str(grp["team"].dropna().iloc[0]) if "team" in grp.columns and len(grp["team"].dropna()) else teams_global.get(sid, "")
                players_map[sid] = {
                    "steamid": str(sid),
                    "steamid_int": sid,
                    "name": nm,
                    "team": tm,
                    "kills_count": 0,
                    "headshots": 0,
                    "deaths": 0,
                    "survived": True,
                    "death_tick": None,
                    "death_rel_sec": None,
                    "alive_start_tick": t0,
                    "alive_end_tick": t1,
                    "alive_duration_sec": round(max(0.0, (t1 - t0) / float(tickrate)), 1),
                    "weapons": [],
                    "c4_involved": False,
                    "kill_details": [],
                }

        # Attach kill & death info
        for _, row in rev.iterrows():
            kt = int(row["tick"])
            rel = round(max(0.0, (kt - live_start) / float(tickrate)), 1)
            a_sid = int(row["attacker_steamid"]) if pd.notna(row.get("attacker_steamid")) else 0
            v_sid = int(row["victim_steamid"]) if pd.notna(row.get("victim_steamid")) else 0
            a_name = str(row.get("attacker_name") or a_sid)
            v_name = str(row.get("victim_name") or v_sid)
            wpn = str(row.get("weapon") or "")
            hs = bool(row.get("headshot")) if pd.notna(row.get("headshot")) else False
            ns = bool(row.get("noscope")) if pd.notna(row.get("noscope")) else False
            ts = bool(row.get("thrusmoke")) if pd.notna(row.get("thrusmoke")) else False
            pen = bool(row.get("penetrated")) if pd.notna(row.get("penetrated")) else False

            if a_sid > 0:
                if a_sid not in players_map:
                    players_map[a_sid] = {
                        "steamid": str(a_sid),
                        "steamid_int": a_sid,
                        "name": a_name,
                        "team": teams_global.get(a_sid, ""),
                        "kills_count": 0,
                        "headshots": 0,
                        "deaths": 0,
                        "survived": True,
                        "death_tick": None,
                        "death_rel_sec": None,
                        "alive_start_tick": live_start,
                        "alive_end_tick": safe_end,
                        "alive_duration_sec": live_dur,
                        "weapons": [],
                        "c4_involved": False,
                        "kill_details": [],
                    }
                pl = players_map[a_sid]
                pl["kills_count"] += 1
                if hs:
                    pl["headshots"] += 1
                if wpn and wpn not in pl["weapons"]:
                    pl["weapons"].append(wpn)
                pl["kill_details"].append(
                    {
                        "tick": kt,
                        "rel_sec": rel,
                        "victim_name": v_name,
                        "victim_steamid": str(v_sid),
                        "weapon": wpn,
                        "headshot": hs,
                        "noscope": ns,
                        "thrusmoke": ts,
                        "penetrated": pen,
                    }
                )
            if v_sid > 0 and v_sid in players_map:
                vpl = players_map[v_sid]
                vpl["deaths"] += 1
                vpl["survived"] = False
                if vpl["death_tick"] is None or kt < int(vpl["death_tick"]):
                    vpl["death_tick"] = kt
                    vpl["death_rel_sec"] = rel

        # Round world anchors (C4 + utility)
        r_anchors = anchors_by_round.get(rn, [])
        c4_events = []
        util_cnt = 0
        for a in r_anchors:
            kind = str(a.get("kind") or "")
            at = int(a.get("tick") or 0)
            if "bomb" in kind or kind == "c4":
                c4_events.append(
                    {
                        "kind": kind,
                        "label": str(a.get("label") or kind),
                        "tick": at,
                        "rel_sec": round(max(0.0, (at - live_start) / float(tickrate)), 1),
                    }
                )
                a_sid = int(a.get("steamid") or 0)
                if a_sid in players_map:
                    players_map[a_sid]["c4_involved"] = True
            else:
                util_cnt += 1

        plist = list(players_map.values())
        for pl in plist:
            pl["badge"] = _kill_badge(int(pl["kills_count"]))
        plist.sort(key=lambda x: (-int(x["kills_count"]), -int(x["headshots"]), -float(x["alive_duration_sec"]), x["name"]))

        rk = int(len(rev))
        total_kills_all += rk
        top_k = int(plist[0]["kills_count"]) if plist else 0
        top_name = str(plist[0]["name"]) if plist else ""
        if top_k >= 2:
            highlight_rounds.append(rn)

        reason = str(rb.get("reason") or "")
        rounds_out.append(
            {
                "round_num": rn,
                "start_tick": st,
                "freeze_end_tick": live_start,
                "end_tick": end_t,
                "safe_end_tick": safe_end,
                "is_final_round": bool(rb.get("is_final_round")),
                "live_duration_sec": live_dur,
                "winner": str(rb.get("winner") or ""),
                "reason": reason,
                "reason_zh": REASON_ZH.get(reason.lower(), reason or "回合结束"),
                "total_kills": rk,
                "top_kills": top_k,
                "top_player_name": top_name,
                "c4_events": c4_events,
                "utility_count": util_cnt,
                "players": plist,
            }
        )

    return {
        "demo_name": demo_name,
        "map_name": str(meta.get("map_name") or ""),
        "tickrate": tickrate,
        "demo_source": str(meta.get("demo_source") or "auto"),
        "n_rounds": len(rounds_out),
        "total_kills": total_kills_all,
        "highlight_rounds": highlight_rounds,
        "rounds": rounds_out,
    }


def _resolve_player_in_round(round_info: dict[str, Any], player_query: str) -> dict[str, Any]:
    q = str(player_query or "").strip()
    players = round_info.get("players") or []
    if not players:
        raise ValueError(f"round {round_info.get('round_num')} has no tracked players")
    if not q:
        return players[0]
    ql = q.lower()
    for p in players:
        if p["steamid"] == q or str(p["name"]).lower() == ql:
            return p
    for p in players:
        if ql in str(p["name"]).lower():
            return p
    raise ValueError(f"player {player_query!r} not found in round {round_info.get('round_num')}")


def _speed_at_window(tr_p: pd.DataFrame, a_tick: int, b_tick: int, tickrate: int) -> float:
    sub = tr_p[(tr_p["tick"] >= a_tick) & (tr_p["tick"] <= b_tick)].sort_values("tick")
    if len(sub) < 2:
        return 0.0
    dx = np.diff(sub["X"].to_numpy(dtype=float))
    dy = np.diff(sub["Y"].to_numpy(dtype=float))
    dt = np.diff(sub["tick"].to_numpy(dtype=float)) / float(tickrate)
    dt = np.where(dt <= 1e-4, 1.0, dt)
    speeds = np.hypot(dx, dy) / dt
    return float(np.median(speeds)) if len(speeds) else 0.0


def _build_full_round_cameras(
    start_tick: int,
    end_tick: int,
    kills: list[dict[str, Any]],
    tr_player: pd.DataFrame,
    tickrate: int,
    *,
    death_tick: int | None = None,
    killer_steamid: int | None = None,
    killer_name: str | None = None,
    c4_events: list[dict[str, Any]] | None = None,
    theme_prompt: str = "",
) -> list[dict[str, Any]]:
    """Build unlimited-duration, story-driven multi-act camera segments across the entire round."""
    c4_events = c4_events or []
    min_seg = max(int(round(1.0 * tickrate)), 48)
    beat_len = int(round(4.2 * tickrate))
    raw_cuts: list[dict[str, Any]] = []

    def _add(role: str, tmpl: str, a: int, b: int, intent: str, *, vsid: int | None = None, vname: str | None = None):
        a_i = max(start_tick, int(a))
        b_i = min(end_tick, int(b))
        if b_i - a_i < max(24, int(round(0.45 * tickrate))):
            return
        meta = STORYBOARD_META.get(tmpl) or {}
        seg: dict[str, Any] = {
            "role": role,
            "template": tmpl,
            "start_tick": a_i,
            "end_tick": b_i,
            "perspective_family": meta.get("family", "static"),
            "camera_desc": meta.get("label", tmpl),
            "narrative_intent": intent,
        }
        if vsid:
            seg["victim_steamid"] = int(vsid)
        if vname:
            seg["victim_name"] = str(vname)
        raw_cuts.append(seg)

    # Determine player's active segment end (if player died mid-round, aftermath extends to round end)
    alive_end = min(end_tick, int(death_tick) + int(round(1.0 * tickrate))) if death_tick else end_tick

    # 1. Opening beat: establish map geography & spawn rollout intention
    open_dur = min(int(round(3.8 * tickrate)), max(min_seg, (alive_end - start_tick) // 4))
    first_k_tick = int(kills[0]["tick"]) if kills else None
    if first_k_tick is not None and first_k_tick - start_tick < open_dur + int(round(1.8 * tickrate)):
        open_dur = max(min_seg, (first_k_tick - start_tick) // 2)
    open_end = min(alive_end, start_tick + open_dur)
    _add(
        "round_opening",
        "map_fixed_panorama",
        start_tick,
        open_end,
        "开篇全景定调：交代回合出生点路线、地形纵深与战术出发意图",
    )

    cursor = open_end

    # Helper to fill an exploration/approach gap [a, b] with rhythm-varied thematic beats
    # Zero jitter, 1wantU-inspired static zoom + dual-anchor + smooth movement tracking
    approach_cycle_static = ["narrative_static_zoom", "dual_anchor_depth", "static_pure_closeup", "hero_closeup"]
    approach_cycle_move = ["trail_follow", "dual_anchor_depth", "narrative_static_zoom", "tracking_side", "over_shoulder"]
    cycle_i = 0

    def _fill_approach(a: int, b: int, phase_label: str):
        nonlocal cycle_i
        if b - a < min_seg:
            return
        n_beats = max(1, int(round((b - a) / float(beat_len))))
        step = (b - a) / float(n_beats)
        for bi in range(n_beats):
            ba = int(round(a + bi * step))
            bb = int(round(a + (bi + 1) * step)) if bi < n_beats - 1 else b
            if bb - ba < 32:
                continue
            # Check if a C4 event falls inside this beat -> force S-tier dual_anchor_depth!
            has_c4 = any(ba - tickrate <= int(c["tick"]) <= bb + tickrate for c in c4_events)
            spd = _speed_at_window(tr_player, ba, bb, tickrate)
            if has_c4:
                tmpl = "dual_anchor_depth"
                intent = f"{phase_label}：一镜穿两物将主角与 C4 战术点位同框构图，强化回合主题"
            elif spd >= 85.0:
                tmpl = approach_cycle_move[cycle_i % len(approach_cycle_move)]
                intent = f"{phase_label}：平稳跟拍玩家跑位与转点路线，交代主动拉扯意图"
            else:
                tmpl = approach_cycle_static[cycle_i % len(approach_cycle_static)]
                intent = f"{phase_label}：静镜光学变焦凝视架枪/道具准备，营造静谧压迫感"
            cycle_i += 1
            _add("round_intent", tmpl, ba, bb, intent)

    # 2. Walk through all kills chronologically with pre-kill setup -> strike -> aftermath
    for idx, k in enumerate(kills):
        kt = int(k["tick"])
        if kt < start_tick or kt > alive_end:
            continue
        vsid = int(k["victim_steamid"]) if k.get("victim_steamid") else None
        vname = str(k.get("victim_name") or "")
        wpn = str(k.get("weapon") or "")
        next_kt = int(kills[idx + 1]["tick"]) if idx + 1 < len(kills) else None

        pre_start = max(cursor, kt - int(round(1.9 * tickrate)))
        if pre_start - cursor >= min_seg:
            _fill_approach(cursor, pre_start, "战术铺垫" if idx == 0 else "转点接敌")
            cursor = pre_start

        # Pre-kill dual-subject framing (non-overlapping predator + prey)
        strike_start = max(cursor, kt - int(round(0.45 * tickrate)))
        if strike_start - cursor >= int(round(0.65 * tickrate)):
            _add(
                "engage_setup",
                "predator_prey_static" if vsid else "narrative_static_zoom",
                cursor,
                strike_start,
                f"接敌照面：双主体不重叠构图捕捉与 {vname or '对手'} 的交火前瞬间",
                vsid=vsid,
                vname=vname,
            )
            cursor = strike_start

        # Kill climax beat
        max_strike_end = min(alive_end, kt + int(round(1.15 * tickrate)))
        if next_kt is not None:
            max_strike_end = min(max_strike_end, (kt + next_kt) // 2)
        strike_tmpl = "dual_anchor_depth" if (idx % 2 == 0 and vsid) else "over_shoulder"
        _add(
            "kill_climax",
            strike_tmpl,
            cursor,
            max_strike_end,
            f"第 {idx + 1} 杀高潮（{wpn} → {vname}）：近景张力呈现击杀动作与准星意图",
            vsid=vsid,
            vname=vname,
        )
        cursor = max_strike_end

        # Reaction beat if room before next kill
        react_end = min(alive_end, kt + int(round(2.45 * tickrate)))
        if next_kt is not None:
            react_end = min(react_end, next_kt - int(round(1.4 * tickrate)))
        if react_end - cursor >= int(round(0.85 * tickrate)):
            react_tmpl = "victim_front" if (vsid and idx % 2 == 0) else "narrative_static_zoom"
            _add(
                "kill_reaction",
                react_tmpl,
                cursor,
                react_end,
                f"击杀反馈：定格 {vname or '对手'} 倒地与战场余韵",
                vsid=vsid,
                vname=vname,
            )
            cursor = react_end

    # 3. Remaining alive window up to alive_end (or death moment)
    if alive_end - cursor >= min_seg:
        tail_hold = min(int(round(3.6 * tickrate)), (alive_end - cursor) // 2)
        if death_tick is not None and alive_end - cursor > tail_hold + min_seg:
            _fill_approach(cursor, alive_end - tail_hold, "阵亡前对峙")
            _add(
                "final_duel",
                "predator_prey_static" if killer_steamid else "hero_closeup",
                alive_end - tail_hold,
                alive_end,
                f"最终交火：完整交代主角与 {killer_name or '对手'} 的决胜对枪",
                vsid=killer_steamid,
                vname=killer_name,
            )
        else:
            split_t = max(cursor, alive_end - tail_hold)
            if split_t - cursor >= min_seg:
                _fill_approach(cursor, split_t, "残局掌控")
            _add(
                "round_closing",
                "dual_anchor_depth" if c4_events else "narrative_static_zoom",
                split_t,
                alive_end,
                "回合收束：静镜缓缓变焦收尾，定格回合胜负与主题余韵",
            )
        cursor = alive_end

    # 4. If player died mid-round and significant round time remains, follow aftermath cleanly to round_end
    if end_tick - cursor >= min_seg:
        # Never hover over an empty vanished body — anchor to killer or C4 site aftermath
        rem = end_tick - cursor
        n_post = max(1, min(6, int(round(rem / float(beat_len)))))
        step = rem / float(n_post)
        post_tmpls = ["victim_front", "narrative_static_zoom", "dual_anchor_depth"]
        for pi in range(n_post):
            pa = int(round(cursor + pi * step))
            pb = int(round(cursor + (pi + 1) * step)) if pi < n_post - 1 else end_tick
            if pb - pa < 32:
                continue
            tmpl = post_tmpls[pi % len(post_tmpls)]
            _add(
                "round_aftermath",
                tmpl,
                pa,
                pb,
                f"回合余韵跟进（至回合结束）：延续战局至终场，聚焦{'对手 ' + killer_name if killer_name else 'C4 与残局点位'}",
                vsid=killer_steamid,
                vname=killer_name,
            )

    # Guarantee contiguous coverage across [start_tick, end_tick]
    if not raw_cuts:
        _add("round_closing", "narrative_static_zoom", start_tick, end_tick, "完整回合静镜变焦跟拍")
    else:
        raw_cuts[0]["start_tick"] = start_tick
        for i in range(1, len(raw_cuts)):
            raw_cuts[i]["start_tick"] = raw_cuts[i - 1]["end_tick"]
        raw_cuts[-1]["end_tick"] = end_tick
        raw_cuts = [c for c in raw_cuts if c["end_tick"] - c["start_tick"] >= 16]

    return raw_cuts


def plan_full_round_player(
    demo_name: str,
    config: dict,
    round_num: int,
    player: str,
    *,
    director_style: str = "narrative_story",
    theme_prompt: str = "",
    include_pov_pass: bool = False,
) -> dict[str, Any]:
    """Plan an unlimited-duration, thematic full-round documentary for one player in one round."""
    adir, meta, ev, tr, players_meta = _load_meta_and_tables(demo_name, config)
    summary = summarize_rounds_players(demo_name, config)
    r_match = next((r for r in summary["rounds"] if int(r["round_num"]) == int(round_num)), None)
    if r_match is None:
        raise ValueError(f"round {round_num} not found in demo {demo_name!r}")

    pl = _resolve_player_in_round(r_match, player)
    sid = int(pl["steamid_int"])
    pname = str(pl["name"])
    tickrate = int(summary["tickrate"])

    # Compute exact full-round boundaries (no duration cap, safe before round_end / scoreboard / disconnect)
    start_tick = max(int(r_match["freeze_end_tick"]), int(pl["alive_start_tick"]))
    end_tick = int(r_match["safe_end_tick"])

    # Respect player disconnect if they left before round end
    disc_map = (players_meta.get("disconnect_ticks") or {}) if isinstance(players_meta, dict) else {}
    disc_t = disc_map.get(str(sid)) or disc_map.get(sid)
    if disc_t is not None and int(disc_t) > start_tick + tickrate:
        end_tick = min(end_tick, int(disc_t) - int(round(0.25 * tickrate)))

    if end_tick <= start_tick + tickrate:
        end_tick = min(int(r_match["safe_end_tick"]), start_tick + int(round(5.0 * tickrate)))

    # Player's track slice for speed/intent detection
    tr_sids = pd.to_numeric(tr["steamid"], errors="coerce").fillna(0).astype("int64")
    tr_p = tr.loc[(tr_sids == sid) & (tr["tick"] >= start_tick) & (tr["tick"] <= end_tick)].copy()

    # Check if player died during this round and who killed them
    death_tick = pl.get("death_tick")
    killer_sid = None
    killer_name = None
    if death_tick is not None and len(ev):
        dev = ev[
            (pd.to_numeric(ev["victim_steamid"], errors="coerce").fillna(0).astype("int64") == sid)
            & (pd.to_numeric(ev["tick"], errors="coerce").fillna(-1).astype(int) == int(death_tick))
        ]
        if len(dev):
            row0 = dev.iloc[0]
            if pd.notna(row0.get("attacker_steamid")):
                killer_sid = int(row0["attacker_steamid"])
                killer_name = str(row0.get("attacker_name") or killer_sid)

    kills_for_shot = [
        {
            "tick": int(k["tick"]),
            "time_sec": round(int(k["tick"]) / float(tickrate), 3),
            "victim_steamid": int(k["victim_steamid"]) if str(k.get("victim_steamid") or "").isdigit() else 0,
            "victim_name": str(k.get("victim_name") or ""),
            "weapon": str(k.get("weapon") or ""),
            "headshot": bool(k.get("headshot")),
            "noscope": bool(k.get("noscope")),
            "thrusmoke": bool(k.get("thrusmoke")),
            "penetrated": bool(k.get("penetrated")),
        }
        for k in (pl.get("kill_details") or [])
    ]

    cams = _build_full_round_cameras(
        start_tick,
        end_tick,
        kills_for_shot,
        tr_p,
        tickrate,
        death_tick=int(death_tick) if death_tick is not None else None,
        killer_steamid=killer_sid,
        killer_name=killer_name,
        c4_events=r_match.get("c4_events") or [],
        theme_prompt=theme_prompt,
    )
    for j, c in enumerate(cams, 1):
        c["cam_id"] = f"shot_01:cam_{j}"

    dur_sec = round((end_tick - start_tick) / float(tickrate), 2)
    title_badge = pl.get("badge") or "全程跟拍"
    desc = f"R{round_num} 完整回合跟拍 · {pname}（{title_badge} · {dur_sec:.1f}s 至回合结束）"
    if theme_prompt.strip():
        desc += f" · 主题：{theme_prompt.strip()[:48]}"

    main_shot: dict[str, Any] = {
        "id": "shot_01",
        "group_id": f"round_{int(round_num):02d}",
        "round_num": int(round_num),
        "player_steamid": sid,
        "player_name": pname,
        "attacker_steamid": sid,
        "attacker_name": pname,
        "team": str(pl.get("team") or ""),
        "start_tick": int(start_tick),
        "end_tick": int(end_tick),
        "start_sec": round(start_tick / float(tickrate), 2),
        "end_sec": round(end_tick / float(tickrate), 2),
        "duration": dur_sec,
        "duration_sec": dur_sec,
        "n_kills": len(kills_for_shot),
        "kills": kills_for_shot,
        "template": "narrative_static_zoom",
        "variant": "full_round_player",
        "pass_mode": "multi_perspective_main",
        "score": round(80.0 + len(kills_for_shot) * 6.0, 2),
        "event_desc": desc,
        "description": desc,
        "cameras": cams,
        "unlimited_duration": True,
        "theme_prompt": theme_prompt.strip(),
        "round_winner": r_match.get("winner"),
        "round_reason_zh": r_match.get("reason_zh"),
    }

    shots = [main_shot]
    if include_pov_pass:
        pov_shot = {
            **{k: v for k, v in main_shot.items() if k not in ("id", "cameras", "pass_mode", "template")},
            "id": "shot_02",
            "pass_mode": "first_person_pov",
            "template": "native_pov",
            "description": f"R{round_num} 完整回合第一人称 POV · {pname}（{dur_sec:.1f}s）",
            "cameras": [
                {
                    "cam_id": "shot_02:cam_1",
                    "role": "first_person_pov",
                    "template": "native_pov",
                    "start_tick": int(start_tick),
                    "end_tick": int(end_tick),
                }
            ],
        }
        shots.append(pov_shot)

    shotlist: dict[str, Any] = {
        "demo_name": demo_name,
        "map_name": str(summary["map_name"]),
        "tickrate": tickrate,
        "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "mode": "full_round_player",
        "variant": "full_round_player",
        "director_style": director_style,
        "round_num": int(round_num),
        "focus_player": {"steamid": str(sid), "name": pname, "team": str(pl.get("team") or "")},
        "unlimited_duration": True,
        "theme_prompt": theme_prompt.strip(),
        "n_shots": len(shots),
        "shots": shots,
    }

    (adir / "shotlist.json").write_text(json.dumps(shotlist, ensure_ascii=False, indent=2), encoding="utf-8")
    md_lines = [
        f"# {demo_name} — 第 {round_num} 回合完整人物跟拍（不限时）",
        "",
        f"- 地图：`{summary['map_name']}` · 回合：`R{round_num}`（{r_match.get('winner')} · {r_match.get('reason_zh')}）",
        f"- 主角：`{pname}`（{pl.get('team')} · {title_badge}）",
        f"- 区间：`tick {start_tick} → {end_tick}`（总时长 **`{dur_sec:.1f}s`**，共 `{len(cams)}` 个叙事分段）",
        "",
        "| 段 | 角色 | 机位模板 | 时长(s) | 叙事意图 |",
        "|---|---|---|---|---|",
    ]
    for j, c in enumerate(cams, 1):
        cdur = (int(c["end_tick"]) - int(c["start_tick"])) / float(tickrate)
        md_lines.append(f"| {j:02d} | {c['role']} | `{c['template']}` | {cdur:.1f} | {c.get('narrative_intent', '')} |")
    (adir / "shotlist.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return shotlist
