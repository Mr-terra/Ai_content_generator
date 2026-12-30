"""Narration only, for the viewer test (.claude/skills/viewer-test): no title, no file name, no topic.

  python viewer_text.py weeks/2027-W03            (every script of the week)
  python viewer_text.py weeks/2027-W03/05-x.json
"""
import json
import sys
from pathlib import Path

from src.voice import strip_markers

sys.stdout.reconfigure(encoding="utf-8")
target = Path(sys.argv[1])
for n, f in enumerate(sorted(target.glob("*.json")) if target.is_dir() else [target], 1):
    print(f"\n=== Short {n} ===")
    for i, sc in enumerate(json.loads(f.read_text(encoding="utf-8-sig"))["scenes"], 1):
        print(f"{i}. {strip_markers(sc['narration'])}")
