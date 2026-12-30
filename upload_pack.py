"""Monthly upload pack: everything needed to schedule the month's videos by hand.

Nothing is published automatically: you upload and schedule the videos yourself with each
platform's own scheduler (YouTube Studio, TikTok Studio, Meta Business Suite for Facebook and
Instagram). This avoids developer accounts, API audits and any automated access to the sites.

Usage: .venv/Scripts/python.exe upload_pack.py YYYY-MM

Creates output/shorts/upload/YYYY-MM/:
- one folder per week (e.g. "2027-W02/") with all its videos, to select and upload together. Each is named
  after its title, so the platforms pre-fill the title from the file name. Characters Windows forbids in
  file names (? : " etc.) are replaced by look-alikes: the sheets flag those titles to paste by hand;
- in the same folder, DESCRIPTIONS.txt: the texts to paste for every video of the week, in publishing order;
- UPLOAD.md: for each video, its slot (channel/publishing.json), title, description and hashtags
  per platform, ready to copy, with a checkbox per platform.
Once a video is online everywhere, mark it published: archive.py publish YYYY-Www NN
"""
import datetime as dt
import json
import re
import shutil
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import plan_month

ROOT = Path(__file__).parent
# Windows forbids these in file names: replace them by look-alike characters.
LOOKALIKE = {"?": "？", ":": "꞉", '"': "”", "/": "∕", "\\": "⧵", "*": "∗", "<": "‹", ">": "›", "|": "ǀ"}


def file_title(title):
    """Title usable as a Windows file name, and whether it differs from the real title."""
    title_q = re.sub(r'"([^"]*)"', "“\\1”", title)    # paired quotes become curly quotes
    name = "".join(LOOKALIKE.get(c, c) for c in title_q).rstrip(" .")
    return name, name != title


DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def slot_time(week, ep, cfg):
    """Datetime of a slot ("01".."06" or "sunday"): ISO week + "<day> HH:MM" from channel/publishing.json."""
    spec = cfg["slots"].get(ep)
    if not spec:
        return None
    day, hm = spec.lower().split()
    year, w = map(int, re.fullmatch(r"(\d{4})-W(\d{2})", week).groups())
    date = dt.date.fromisocalendar(year, w, DAYS.index(day) + 1)
    h, m = map(int, hm.split(":"))
    return dt.datetime(date.year, date.month, date.day, h, m, tzinfo=ZoneInfo(cfg["timezone"]))


def captions(d):
    tags = d.get("hashtags", [])
    short_tags = [t for t in tags if t.lower() != "#shorts"]
    youtube = {"Title": d["title"], "Description": d["description"] + "\n\n" + " ".join(tags)}
    if d.get("pinned_comment"):
        youtube["Pinned comment (post it, then pin it)"] = d["pinned_comment"]
    if d.get("series"):
        youtube["Playlist (series)"] = d["series"]
    return {
        "YouTube": youtube,
        "TikTok": {"Caption": d["title"] + "\n\n" + " ".join(short_tags)},
        "Facebook": {"Caption": d["title"] + "\n\n" + d["description"] + "\n\n" + " ".join(short_tags)},
        "Instagram": {"Caption": d["title"] + "\n\n" + d["description"] + "\n\n" + " ".join(short_tags)},
    }


def sheet_lines(d, platforms):
    """Everything to paste for one video, platform by platform."""
    lines = []
    for platform, fields in captions(d).items():
        if platform in platforms:
            lines += [f"[ {platform.upper()} ]", ""]
            for field, text in fields.items():
                lines += [f"--- {field} ---", text, ""]
    return lines


def paste_sheet(path, d, when, platforms, notes=()):
    """Plain text file for one video (extracts of the long videos)."""
    path.write_text("\n".join([f"PUBLISH: {when}", *notes, "", *sheet_lines(d, platforms)]), encoding="utf-8")


def week_sheet(path, week, entries, cfg):
    """DESCRIPTIONS.txt of a week: the schedule first, then the texts of each video in publishing order."""
    bar = "=" * 70
    lines = [f"{week} - {len(entries)} video(s), times in {cfg['timezone']}",
             f"YouTube settings: {cfg.get('youtube_settings', '-')}", ""]
    lines += [f"{n}. {when:%a %d %b, %H:%M}  {d['title']}" for n, (when, _, _, _, d) in enumerate(entries, 1)]
    for n, (when, _, _, _, d) in enumerate(entries, 1):
        lines += ["", bar, f"{n}. {when:%a %d %b %Y, %H:%M} - {d['title']}", bar, ""]
        if d["_title_changed"]:
            lines += ["(!) The file name uses look-alike characters: paste the title below by hand.", ""]
        lines += sheet_lines(d, cfg["platforms"])
    path.write_text("\n".join(lines), encoding="utf-8")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2 or not re.fullmatch(r"\d{4}-\d{2}", sys.argv[1]):
        sys.exit(__doc__)
    month = sys.argv[1]
    year, mon = map(int, month.split("-"))
    cfg = json.loads((ROOT / "channel" / "publishing.json").read_text(encoding="utf-8"))
    now = dt.datetime.now(ZoneInfo(cfg["timezone"]))
    out = ROOT / "output" / "shorts" / "upload" / month
    out.mkdir(parents=True, exist_ok=True)

    entries, missing = [], []
    for week, _, _ in plan_month.iso_weeks(year, mon):
        scripts = sorted((ROOT / "weeks" / week).glob("*.json"))
        titles = {file_title(json.loads(p.read_text(encoding="utf-8-sig"))["title"])[0] for p in scripts}
        for old in (out / week).glob("*.mp4"):        # title changed since the last pack
            if old.stem not in titles:
                old.unlink()
        for script in scripts:
            ep, slug = script.stem[:2], script.stem
            video = ROOT / "output" / "shorts" / "renders" / week / slug / f"{slug}.mp4"
            when = slot_time(week, "sunday" if "-sunday-" in slug else ep, cfg)
            if not video.exists():
                missing.append(f"{week}/{slug}")
                continue
            if when is None:
                missing.append(f"{week}/{slug} (no slot for episode {ep} in channel/publishing.json)")
                continue
            d = json.loads(script.read_text(encoding="utf-8-sig"))
            folder = out / week
            fname, changed = file_title(d["title"])
            folder.mkdir(exist_ok=True)
            target = folder / (fname + ".mp4")
            if not target.exists() or target.stat().st_size != video.stat().st_size:
                shutil.copy2(video, target)
            name = f"{folder.name}/{target.name}"
            d["_title_changed"] = changed
            credits = video.parent / "credits.txt"
            if credits.exists():
                from make_short import image_credit_line
                line = image_credit_line([l for l in credits.read_text(encoding="utf-8").splitlines() if l])
                if line:
                    d["description"] += "\n" + line
            entries.append((when, week, ep, name, d))

    entries.sort(key=lambda e: e[0])
    for week in {e[1] for e in entries}:
        week_sheet(out / week / "DESCRIPTIONS.txt", week, [e for e in entries if e[1] == week], cfg)
    lines = [f"# Upload pack — {month}", "",
             f"Timezone: {cfg['timezone']}. Schedule each video at its slot with the platform's own scheduler",
             "(YouTube Studio, TikTok Studio, Meta Business Suite for Facebook + Instagram).",
             f"YouTube settings: {cfg.get('youtube_settings', '-')}",
             "When a video is online everywhere: `.venv/Scripts/python.exe archive.py publish <week> <ep>`.", ""]
    if missing:
        lines += ["**Not rendered yet** (run make_short.py, then rebuild this pack):", ""]
        lines += [f"- {m}" for m in missing] + [""]
    for when, week, ep, name, d in entries:
        late = "  ⚠️ slot already past" if when < now else ""
        lines += ["---", "", f"## {when:%a %d %b %Y, %H:%M} — {d['title']}{late}", "",
                  f"File: `{name}` · {week} episode {ep}", ""]
        if d.pop("_title_changed"):
            lines += ["⚠️ The file name uses look-alike characters (Windows): paste the real title below.", ""]
        lines += [
                  " · ".join(f"- [ ] {p}" if i == 0 else f"[ ] {p}" for i, p in enumerate(cfg["platforms"])), ""]
        for platform, fields in captions(d).items():
            if platform not in cfg["platforms"]:
                continue
            lines.append(f"**{platform}**")
            for field, text in fields.items():
                lines += [f"{field}:", "```", text, "```"]
            lines.append("")
    (out / "UPLOAD.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] {len(entries)} video(s) in {out.relative_to(ROOT)} (checklist: UPLOAD.md)")
    for m in missing:
        print(f"  [!] not rendered: {m}")
    late = [e for e in entries if e[0] < now]
    if late:
        print(f"  [!] {len(late)} slot(s) already past: publish them now or pick new times")


if __name__ == "__main__":
    main()
