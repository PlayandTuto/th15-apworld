"""Pack the th15 folder into th15.apworld. Run: python build.py"""
import json
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parent
with zipfile.ZipFile(root / "th15.apworld", "w", zipfile.ZIP_DEFLATED) as z:
    for path in sorted((root / "th15").rglob("*")):
        if path.is_dir() or "__pycache__" in path.parts:
            continue
        name = path.relative_to(root).as_posix()
        if path.name == "archipelago.json":
            manifest = json.loads(path.read_text(encoding="utf-8"))
            z.writestr(name, json.dumps({**manifest, "version": 7, "compatible_version": 7}))
        else:
            z.write(path, name)
print("Created th15.apworld")
