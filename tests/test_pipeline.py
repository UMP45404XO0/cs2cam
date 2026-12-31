import math

import pandas as pd

from cs2cam.compile import _choose_candidate, _write_campath, _cfg_quote
from cs2cam.highlights import _template_for
from cs2cam.mesh import NoMesh
from cs2cam.post import _parse_black, _parse_silence, _safe_name, _event_short
from cs2cam.shots import generate_keyframes


def _track() -> pd.DataFrame:
    rows = []
    for tick in range(1000, 1101):
        rows.append(
            {
                "tick": tick,
                "steamid": 123,
                "X": -1000.0 + (tick - 1000) * 2.0,
                "Y": 500.0,
                "Z": 0.0,
                "yaw": 0.0,
            }
        )
    return pd.DataFrame(rows)


def test_lock_follow_keyframes_position_and_time():
    kfs = generate_keyframes(_track(), 1000, 1064, "lock_follow")
    assert len(kfs) == 5  # dt=0.25s -> every 16 ticks, plus end tick
    assert kfs[0]["t"] == 1000 / 64
    assert kfs[-1]["t"] == 1064 / 64
    # target moves along +X with yaw=0 -> camera sits behind (-X) and to the right (-Y)
    assert kfs[0]["x"] < -1000.0
    assert abs(kfs[0]["y"] - (500.0 - 25.0)) < 1e-6
    assert math.isfinite(kfs[0]["pitch"]) and math.isfinite(kfs[0]["yaw"])


def test_write_campath_applies_signs(tmp_path):
    kfs = [
        {"t": 10.0, "x": 1.0, "y": 2.0, "z": 3.0, "fov": 90.0, "pitch": -10.0, "yaw": 20.0},
        {"t": 11.0, "x": 4.0, "y": 5.0, "z": 6.0, "fov": 80.0, "pitch": -15.0, "yaw": -30.0},
    ]
    p = tmp_path / "x.xml"
    _write_campath(p, kfs, {"pitch_sign": -1, "yaw_sign": 1})
    text = p.read_text(encoding="utf-8")
    assert "<campath>" in text and "<points>" in text
    assert 't="10.000000"' in text
    assert 'ry="10.0000"' in text and 'rz="20.0000"' in text and 'rx="0.0000"' in text


def test_cfg_quote_wraps_and_escapes():
    assert _cfg_quote(r"C:\a b\c.xml") == r'"C:\a b\c.xml"'


def test_choose_candidate_nomesh_falls_back_to_high_follow():
    shot = {"start_tick": 1000, "end_tick": 1064}
    chosen = _choose_candidate(_track(), shot, "lock_follow", NoMesh(), 64)
    assert chosen is not None
    assert chosen["fallback"] == "high_follow_nomesh"
    assert chosen["height_override"] == 240.0
    assert chosen["dist_scale"] == 0.25
    # camera stays nearly above the target rather than trailing far behind
    kf0 = chosen["keyframes"][0]
    target_x = -1000.0
    assert abs(kf0["x"] - target_x) < 150.0 * 0.25 + 1.0


def test_template_selection_rules():
    assert _template_for(["awp"], 1, 100.0, None) == "lock_follow"
    assert _template_for(["famas", "famas"], 2, 100.0, None) == "orbit"
    assert _template_for(["ak47"], 1, 300.0, None) == "over_shoulder"
    assert _template_for(["ak47"], 1, 900.0, None) == "low_push_in"


def test_post_parsers():
    err = "black_start:1.0 black_end:2.5 black_start:4.0 black_end:5.0"
    assert _parse_black(err, 10.0) == 0.25
    sil = "silence_start: 0 silence_end: 2.0 silence_start: 5.0 silence_end: 5.5"
    assert _parse_silence(sil, 10.0) == 0.25
    assert _safe_name("印花姬") == "印花姬"
    assert _event_short({"kills": [{"weapon": "ak"}, {"weapon": "ak"}, {"weapon": "ak"}]}) == "triple_kill"
    assert _event_short({"kills": [{"weapon": "AWP"}]}) == "sniper"
