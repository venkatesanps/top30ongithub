"""Rebuild a plugin skill's Claude app zip from its folder, deterministically:

  python3 scripts/zip_skill.py plugins/<plugin>/skills/<skill> plugins/<plugin>/claude-ai/<skill>.zip
"""
import sys, zipfile
from pathlib import Path
skill, out = Path(sys.argv[1]), Path(sys.argv[2])
files = sorted(f for f in skill.rglob("*") if f.is_file() and "__pycache__" not in f.parts)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for f in files:
        zi = zipfile.ZipInfo(f"{skill.name}/{f.relative_to(skill)}", (2026, 12, 3, 0, 0, 0))
        zi.compress_type = zipfile.ZIP_DEFLATED
        zi.external_attr = 0o644 << 16
        z.writestr(zi, f.read_bytes())
print(out, len(files), "files")
