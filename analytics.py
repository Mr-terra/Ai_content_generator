"""What works on the channel, from YouTube Studio exports (downloaded by hand: no API, no automation).

1. YouTube Studio > Analytics > Advanced mode > pick the period > Content (videos) > Export (CSV).
   Unzip it into analytics/ (any sub-folder name, e.g. analytics/2027-01-15/). Add the columns
   Impressions, Impressions click-through rate, Average view duration, Average percentage viewed and,
   for Shorts, "Stayed to watch" (Viewed vs. swiped away) before exporting.
2. Optional, per long video: Advanced mode > that video > Audience retention > Export, saved as
   analytics/retention/<slug or title>.csv (the drops are mapped to the script blocks).
3. .venv/Scripts/python.exe analytics.py   -> analytics/report-YYYY-MM-DD.md (and a summary here)
Then distil the lessons into channel/learnings.md (skill update-learnings). analytics/ stays local.
English and French Studio column names are recognised. Benchmarks are rough orders of magnitude.
"""
import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent
DIR = ROOT / "analytics"

# field -> keywords (lower case); the first column whose name contains one of them is used
COLUMNS = {
    "title": ["video title", "titre de la vidéo", "titre"],
    "published": ["publish time", "heure de publication", "date de publication"],
    "duration": ["duration", "durée"],
    "views": ["views", "vues"],
    "impressions": ["impressions"],
    "ctr": ["click-through", "taux de clics"],
    "avd": ["average view duration", "durée moyenne de visionnage"],
    "avp": ["average percentage viewed", "pourcentage moyen regardé", "pourcentage moyen de visionnage"],
    "stayed": ["stayed to watch", "swiped", "balay", "regardé (vs", "choisi de regarder"],
    "subs": ["subscribers gained", "subscribers", "abonnés obtenus", "abonnés"],
    "likes": ["likes", "j'aime"],
    "comments": ["comments added", "commentaires ajoutés", "commentaires"],
    "shares": ["shares", "partages"],
}
EXCLUDE = {"duration": ["average", "moyenne"], "views": ["engaged", "engagées"], "impressions": ["click", "clics"],
           "subs": ["lost", "perdus"]}


def _norm(s):
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def _num(v):
    if v is None:
        return None
    v = str(v).strip().replace("\u202f", "").replace("\xa0", "").replace(" ", "")
    if not v or v in ("-", "—"):
        return None
    if ":" in v:  # h:mm:ss or m:ss
        secs = 0.0
        for p in v.split(":"):
            secs = secs * 60 + float(p.replace(",", "."))
        return secs
    v = v.replace("%", "")
    if v.count(",") == 1 and "." not in v:
        v = v.replace(",", ".")
    try:
        return float(v.replace(",", ""))
    except ValueError:
        return None


def _map_header(header):
    found = {}
    low = [h.lower().strip() for h in header]
    for field, keys in COLUMNS.items():
        for i, h in enumerate(low):
            if any(k in h for k in keys) and not any(x in h for x in EXCLUDE.get(field, [])) and i not in found.values():
                found[field] = i
                break
    return found


def read_tables():
    """Videos from every 'Table data' style CSV in analytics/ (latest file wins per title)."""
    videos = {}
    files = sorted((p for p in DIR.rglob("*.csv") if "retention" not in p.parts), key=lambda p: p.stat().st_mtime)
    for f in files:
        with f.open(encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.reader(fh))
        if not rows:
            continue
        cols = _map_header(rows[0])
        if "title" not in cols or "views" not in cols:
            continue  # chart data or totals
        for r in rows[1:]:
            if len(r) <= cols["title"] or not r[cols["title"]].strip() or r[0].strip().lower() in ("total", "totaux"):
                continue
            v = {k: (r[i].strip() if k in ("title", "published") else _num(r[i])) for k, i in cols.items() if i < len(r)}
            videos[_norm(v["title"])] = v
    return videos


def scripts_index():
    """Our scripts by normalised title: kind (short/long/extract), week, hook, hook_text, words."""
    idx = {}
    for p in sorted((ROOT / "weeks").glob("*/*.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8-sig"))
        except (json.JSONDecodeError, KeyError):
            continue
        if "title" not in d or "scenes" not in d:
            continue
        first = d["scenes"][0]["narration"] if d["scenes"] else ""
        idx[_norm(d["title"])] = {"kind": "short", "week": p.parent.name, "file": f"{p.parent.name}/{p.name}",
                                  "hook": re.split(r"(?<=[.!?])\s", re.sub(r"\[pause[^\]]*\]", "", first))[0],
                                  "hook_text": d.get("hook_text", ""),
                                  "words": sum(len(s["narration"].split()) for s in d["scenes"])}
    for p in sorted((ROOT / "longform").glob("*/script.json")):
        d = json.loads(p.read_text(encoding="utf-8-sig"))
        blocks = [b for ch in d.get("chapters", []) for b in ch["blocks"]]
        hook = blocks[0]["narration"] if blocks else ""
        idx[_norm(d["title"])] = {"kind": "long", "slug": p.parent.name, "week": "", "file": f"longform/{p.parent.name}",
                                  "hook": hook[:140], "hook_text": "", "words": 0}
        for s in d.get("shorts", []):
            idx[_norm(s["title"])] = {"kind": "extract", "week": "", "file": f"longform/{p.parent.name} {s['from']}",
                                      "hook": "", "hook_text": s.get("hook_text", ""), "words": 0}
    return idx


def retention_drops(path, duration, slug=None, n=3):
    """Steepest drops of an audience retention export -> [(seconds, drop in points, block id)]."""
    with path.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh))
    h = [c.lower() for c in rows[0]]
    pi = next((i for i, c in enumerate(h) if "position" in c), None)
    ri = next((i for i, c in enumerate(h) if "retention" in c or "rétention" in c), None)
    if pi is None or ri is None:
        return [], None
    pts = sorted((_num(r[pi]), _num(r[ri])) for r in rows[1:] if len(r) > max(pi, ri) and _num(r[pi]) is not None)
    pts = [(p / 100 if p > 1.0001 else p, v) for p, v in pts if v is not None]
    at30 = next((v for p, v in pts if p * duration >= 30), None) if duration else None
    marks = {}
    tl = ROOT / "output/longform" / (slug or "") / "timeline.json"
    if slug and tl.exists():
        marks = json.loads(tl.read_text(encoding="utf-8"))["marks"]
    drops = []
    for (p0, v0), (p1, v1) in zip(pts, pts[1:]):
        if p0 * duration < 30:   # the first 30 s are judged on their own (at30)
            continue
        t = p1 * duration if duration else p1
        bid = next((k for k, (a, b) in marks.items() if a <= t < b), "")
        drops.append((t, v0 - v1, bid))
    drops.sort(key=lambda d: -d[1])
    return drops[:n], at30


def _fmt_t(s):
    return f"{int(s // 60)}:{int(s % 60):02d}" if s is not None else "-"


def _f(v, suffix="", nd=1):
    return "-" if v is None else f"{v:.{nd}f}{suffix}"


def main():
    global DIR
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 2 and sys.argv[1] == "--dir":
        DIR = Path(sys.argv[2])
    if not DIR.exists():
        DIR.mkdir()
        sys.exit(f"Put YouTube Studio exports in {DIR} first.\n" + __doc__)
    videos = read_tables()
    if not videos:
        sys.exit("No 'Table data' CSV with a video title and views column found in analytics/.\n" + __doc__)
    idx = scripts_index()
    shorts, longs, unknown = [], [], []
    for key, v in videos.items():
        meta = idx.get(key) or next((m for k, m in idx.items() if k and (k in key or key in k)), None)
        v["meta"] = meta or {}
        kind = (meta or {}).get("kind") or ("short" if (v.get("duration") or 999) <= 180 else "long")
        (longs if kind == "long" else shorts).append(v)
        if not meta:
            unknown.append(v["title"])

    today = dt.date.today().isoformat()
    md = [f"# Analytics report — {today}", "",
          f"{len(shorts)} Shorts, {len(longs)} long videos (exports in analytics/). Rough benchmarks: "
          "Shorts stayed-to-watch ≥ 70 % good, < 60 % weak hook; Shorts average % viewed ≥ 80 % good "
          "(> 100 % = rewatches, the loop works); long videos CTR ≥ 5 % good, < 3 % weak packaging; "
          "long average % viewed ≥ 40 % good, < 30 % weak.", ""]
    flags = []
    if shorts:
        key = "stayed" if any(s.get("stayed") is not None for s in shorts) else "avp"
        shorts.sort(key=lambda s: -(s.get(key) or 0))
        md += ["## Shorts", "", "| Title | Week | Views | Stayed % | Avg % viewed | Avg view | Likes | Subs | hook_text |",
               "|---|---|---|---|---|---|---|---|---|"]
        for s in shorts:
            m = s["meta"]
            md.append(f"| {s['title']} | {m.get('week', '')} | {_f(s.get('views'), nd=0)} | {_f(s.get('stayed'))} | "
                      f"{_f(s.get('avp'))} | {_f(s.get('avd'), ' s', 0)} | {_f(s.get('likes'), nd=0)} | "
                      f"{_f(s.get('subs'), nd=0)} | {m.get('hook_text', '').replace('|', ' / ')} |")
            if s.get("stayed") is not None and s["stayed"] < 60:
                flags.append(f"Short \"{s['title']}\": stayed to watch {s['stayed']:.0f} % → first 2 s (hook, hook_text, first image)")
            if s.get("avp") is not None and s["avp"] < 60:
                flags.append(f"Short \"{s['title']}\": {s['avp']:.0f} % viewed → middle drags or the payoff comes too late")
        md += ["", f"### Best and worst hooks (by {'stayed to watch' if key == 'stayed' else 'average % viewed'})", ""]
        for label, part in (("Best", shorts[:3]), ("Worst", shorts[-3:][::-1] if len(shorts) > 3 else [])):
            for s in part:
                md.append(f"- {label}: **{_f(s.get(key))} %** — \"{s['meta'].get('hook', '?')}\" ({s['title']})")
        weeks = {}
        for s in shorts:
            if s["meta"].get("week") and s.get(key) is not None:
                weeks.setdefault(s["meta"]["week"], []).append(s[key])
        if weeks:
            md += ["", "### Average per week (theme)", ""]
            md += [f"- {w}: {sum(v) / len(v):.1f} % ({len(v)} Shorts)" for w, v in sorted(weeks.items())]
        md.append("")
    if longs:
        md += ["## Long videos", "", "| Title | Views | Impressions | CTR % | Avg view | Avg % viewed | Subs |",
               "|---|---|---|---|---|---|---|"]
        for v in sorted(longs, key=lambda x: -(x.get("views") or 0)):
            md.append(f"| {v['title']} | {_f(v.get('views'), nd=0)} | {_f(v.get('impressions'), nd=0)} | {_f(v.get('ctr'))} | "
                      f"{_fmt_t(v.get('avd'))} | {_f(v.get('avp'))} | {_f(v.get('subs'), nd=0)} |")
            if v.get("ctr") is not None and v["ctr"] < 3:
                flags.append(f"Long \"{v['title']}\": CTR {v['ctr']:.1f} % → title/thumbnails (check Test & compare results)")
            if v.get("avp") is not None and v["avp"] < 30:
                flags.append(f"Long \"{v['title']}\": {v['avp']:.0f} % viewed → see the retention drops below")
        md.append("")
        rdir = DIR / "retention"
        for v in longs:
            slug = v["meta"].get("slug")
            f = None
            if rdir.exists():
                f = next((p for p in rdir.glob("*.csv") if _norm(p.stem) in (_norm(slug or "-"), _norm(v["title"]))
                          or (slug and _norm(slug) in _norm(p.stem))), None)
            if not f:
                continue
            drops, at30 = retention_drops(f, v.get("duration") or 0, slug)
            md += [f"### Retention — {v['title']}", "", f"- Still watching at 0:30: {_f(at30)} %"]
            md += [f"- Drop of {d:.1f} pts around {_fmt_t(t)}" + (f" (block {b})" if b else "") for t, d, b in drops]
            md.append("")
            if at30 is not None and at30 < 60:
                flags.append(f"Long \"{v['title']}\": only {at30:.0f} % still there at 0:30 → hook/intro (first block)")
    md += ["## To look at", ""] + ([f"- {f}" for f in flags] or ["- Nothing under the benchmarks."]) + [""]
    if unknown:
        md += ["## Not matched to a script", ""] + [f"- {t}" for t in unknown] + [""]
    out = DIR / f"report-{today}.md"
    out.write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md[:2]))
    for f in flags:
        print(f"  [!] {f}")
    print(f"[OK] {out} ({len(shorts)} Shorts, {len(longs)} long videos)")


if __name__ == "__main__":
    main()
