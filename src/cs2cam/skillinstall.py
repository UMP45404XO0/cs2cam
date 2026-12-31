"""Install the cs2-auto-cam Agent Skill from the repository into the agent skills directory."""
from __future__ import annotations

import os
import shutil
import time
from pathlib import Path

DEFAULT_SKILL_DEST = Path.home() / ".agents" / "skills" / "cs2-auto-cam"


def _source_dir(source_root: str | None) -> Path:
    if source_root:
        root = Path(source_root)
        if root.name.lower() == "skills":
            candidate = root / "cs2-auto-cam"
            if candidate.is_dir():
                return candidate
        cand = root / "skills" / "cs2-auto-cam"
        if cand.is_dir():
            return cand
        return root
    return Path(__file__).resolve().parents[2] / "skills" / "cs2-auto-cam"


def install_skill(dest: str | None = None, source_root: str | None = None) -> str:
    """Copy SKILL.md (and sibling files) into dest, backing up an existing SKILL.md."""
    src = _source_dir(source_root)
    skill_md = src / "SKILL.md"
    if not skill_md.is_file():
        raise FileNotFoundError(f"skill source not found: {skill_md}")
    dest_dir = Path(dest) if dest else Path(os.environ.get("CS2CAM_SKILL_DEST", str(DEFAULT_SKILL_DEST)))
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / "SKILL.md"
    if target.exists():
        stamp = time.strftime("%Y%m%d_%H%M%S")
        backup = dest_dir / f"SKILL.md.bak.{stamp}"
        n = 1
        while backup.exists():
            backup = dest_dir / f"SKILL.md.bak.{stamp}_{n}"
            n += 1
        shutil.copy2(target, backup)
    for item in src.iterdir():
        if item.is_file():
            shutil.copy2(item, dest_dir / item.name)
    return str(target.resolve())
