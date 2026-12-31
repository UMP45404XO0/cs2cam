from pathlib import Path
import time

import numpy as np

from cs2cam.config import load_config
from cs2cam.mesh import AwpyVisibilityMesh, NoMesh, load_map_mesh, load_radar_info
from cs2cam.setup_tools import match_source2viewer_asset


def test_setup_tools_source2viewer_asset_matcher():
    assert match_source2viewer_asset("cli-windows-x64.zip") is True
    assert match_source2viewer_asset("Source2Viewer-CLI-win-x64.zip") is True
    assert match_source2viewer_asset("cli-linux-x64.zip") is False
    assert match_source2viewer_asset("cli-windows-arm64.zip") is False
    assert match_source2viewer_asset("Source2Viewer.exe") is False


def test_isolated_workspace_degrades_to_nomesh(tmp_path):
    cfg = {
        "workspace": str(tmp_path),
        "cache_dir": str(tmp_path / "cache"),
        "logs_dir": str(tmp_path / "logs"),
        "tools_dir": str(tmp_path / "tools"),
    }
    m = load_map_mesh("de_dust2", cfg)
    assert isinstance(m, NoMesh)
    assert m.occlusion_checked is False
    assert m.is_visible((0, 0, 0), (100, 0, 0)) is True
    assert m.is_visible_many([(0, 0, 0), (1, 1, 1)], [(10, 0, 0), (20, 0, 0)]).all()
    assert m.clearance_many([(0, 0, 0), (1, 1, 1)], radius=24.0).all()


def test_real_awpy_dust2_mesh_when_cached():
    cfg = load_config()
    mesh_file = Path(cfg["cache_dir"]) / "awpy_data" / "2000955" / "geometry" / "de_dust2.mesh"
    if not mesh_file.is_file():
        return
    m = load_map_mesh("de_dust2", cfg)
    assert isinstance(m, AwpyVisibilityMesh)
    assert m.occlusion_checked is True
    assert m.triangle_count > 10000
    # Cross-map ray through solid walls must be occluded
    assert m.is_visible((1200.0, 2400.0, 64.0), (-1600.0, 2400.0, 64.0)) is False
    # Short local unobstructed ray in A site / mid air
    assert m.is_visible((1100.0, 2500.0, 180.0), (1150.0, 2500.0, 180.0)) is True
    # Batch speed sanity
    starts = np.repeat(np.array([[1100.0, 2500.0, 180.0]], dtype=np.float32), 200, axis=0)
    ends = np.repeat(np.array([[1150.0, 2500.0, 180.0]], dtype=np.float32), 200, axis=0)
    t0 = time.perf_counter()
    res = m.is_visible_many(starts, ends)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert len(res) == 200 and res.all() and elapsed_ms < 100.0
    # Radar info present
    radar = load_radar_info("de_dust2", cfg)
    assert radar is not None and radar["radar_path"] and Path(radar["radar_path"]).is_file()
