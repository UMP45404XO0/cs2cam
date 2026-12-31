"""Tests for the codified engineering & cinematography experience registry."""
from __future__ import annotations

import json
import pathlib

from cs2cam.cli import main as cli_main
from cs2cam.experience import (
    HLAE_SOURCE2_GOTCHAS,
    MILESTONES,
    SAFETY_INVARIANTS,
    check_experience_drift,
    get_experience_summary,
)


def test_experience_drift_check_passes() -> None:
    res = check_experience_drift()
    assert res["ok"] is True, f"Experience drift detected: {res['errors']}"
    assert res["errors"] == []
    live = res["live_counts"]
    assert live["camera_templates"] >= 44
    assert live["builtin_recipes"] >= 13
    assert live["perspective_families"] == [
        "dynamic_motion",
        "enemy_death",
        "first_person",
        "over_shoulder",
        "panoramic",
        "static",
    ]
    assert live["motion_states"] == ["DYNAMIC", "SLOW_DRIFT", "STATIC"]
    assert live["map_fixed_spots"]["de_dust2"] >= 30
    for m_req in ("de_mirage", "de_inferno", "de_nuke", "de_ancient", "de_anubis", "de_train"):
        assert live["map_fixed_spots"][m_req] >= 24
    assert {"auto", "wanmei", "5e", "b5", "faceit", "valve"}.issubset(set(live["demo_sources"]))


def test_experience_summary_sections_and_invariants() -> None:
    summary = get_experience_summary()
    assert summary["project"]["runtime_llm_required"] is False
    assert [m["id"] for m in MILESTONES] == [f"M{i}" for i in range(19)]
    assert SAFETY_INVARIANTS["rule_id"] == "R18"
    assert SAFETY_INVARIANTS["never_auto_start_or_kill_steam"] is True
    assert SAFETY_INVARIANTS["zero_write_steam_and_game_dirs"] is True
    assert len(HLAE_SOURCE2_GOTCHAS) >= 10

    sec = get_experience_summary(section="safety")
    assert list(sec.keys()) == ["safety"]


def test_cli_experience_check_and_section(capsys) -> None:
    rc = cli_main(["experience", "--check"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True

    rc2 = cli_main(["experience", "--section", "milestones"])
    assert rc2 == 0
    payload2 = json.loads(capsys.readouterr().out)
    assert len(payload2["milestones"]) == 19


def test_engineering_experience_doc_structure() -> None:
    doc = pathlib.Path(__file__).resolve().parent.parent / "docs" / "engineering-experience.md"
    assert doc.is_file()
    text = doc.read_text(encoding="utf-8")
    fences = sum(1 for line in text.splitlines() if line.strip().startswith("```"))
    assert fences % 2 == 0
    assert "38704fe" in text
    assert "check_experience_drift" in text
    assert "runtime" in text.lower() or "运行时零 llm" in text.lower()
