---
name: produce-week
description: Render one or more weeks of scripts into videos, check durations, rebuild the month's upload pack. Use for "produce week YYYY-Www" / "lance la prod".
---

# Produce

Rules: never publish or upload anything; never edit config.json, scripts or channel files; never commit.

1. FFmpeg may be missing from the Bash PATH: prepend
   `$(ls -d /c/Users/*/AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg*/*/bin | head -1)`.
2. Render: `.venv/Scripts/python.exe make_short.py weeks/YYYY-Www [more weeks or script.json]`
   (long: run in the background and wait for the notification; keep only the last lines of output).
3. For each video read the duration it prints. Bounds: `min_duration` / `max_duration` in config.json.
   Report scenes without an image and errors.
4. Upload pack of each month touched: `.venv/Scripts/python.exe upload_pack.py YYYY-MM`.
Return ≤ 10 lines: per video `NN — duration s (OK/OUT)`, errors, pack path, past slots.
