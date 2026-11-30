"""Scene images from free sources whose licences allow monetized videos (see channel/media.md).

Sources, tried in order until one returns a result:
- "pexels"  : Pexels API (Pexels License: free commercial use, no attribution required). Key: PEXELS_API_KEY
- "pixabay" : Pixabay API (Pixabay Content License: free commercial use). Key: PIXABAY_API_KEY
- "nasa"    : NASA Image and Video Library (public domain in most cases, no key). Best for space topics.
Order: scene "image_source" > script "image_source" > config.json "image_sources".
API keys are read from the environment or from the local .env file (never committed).
Every downloaded image gets a .txt file next to it with its source, author and page (credits).
"""
import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

NASA_API = "https://images-api.nasa.gov/search"
PEXELS_API = "https://api.pexels.com/v1/search"
PIXABAY_API = "https://pixabay.com/api/"
UA = {"User-Agent": "ai-short-generator/1.0"}
_warned = set()


def _slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60]


def _key(name):
    if os.environ.get(name):
        return os.environ[name]
    env = Path(".env")
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            k, _, v = line.partition("=")
            if k.strip() == name and v.strip():
                return v.strip().strip('"').strip("'")
    return None


def _get_json(url, headers=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def _download(url, target):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        target.write_bytes(r.read())


def _nasa(query, pick):
    params = urllib.parse.urlencode({"q": query, "media_type": "image"})
    items = _get_json(f"{NASA_API}?{params}")["collection"]["items"]
    if not items:
        return None
    item = items[min(pick, len(items) - 1)]
    files = [f for f in _get_json(item["href"]) if f.lower().endswith(".jpg")]
    if not files:
        return None
    chosen = next((f for s in ("~large.jpg", "~medium.jpg", "~orig.jpg") for f in files if f.endswith(s)), files[0])
    info = item["data"][0]
    return {"url": urllib.parse.quote(chosen.replace("http://", "https://"), safe=":/~"),
            "credit": {"Source": "NASA Image and Video Library", "ID": info.get("nasa_id"),
                       "Title": info.get("title"), "Author": info.get("center") or "NASA",
                       "Page": f"https://images.nasa.gov/details/{info.get('nasa_id')}",
                       "License": "NASA media usage guidelines (generally not copyrighted)"}}


def _pexels(query, pick):
    key = _key("PEXELS_API_KEY")
    if not key:
        return "nokey"
    params = urllib.parse.urlencode({"query": query, "orientation": "portrait", "per_page": 15})
    photos = _get_json(f"{PEXELS_API}?{params}", {"Authorization": key}).get("photos", [])
    if not photos:
        return None
    p = photos[min(pick, len(photos) - 1)]
    return {"url": p["src"].get("large2x") or p["src"]["original"],
            "credit": {"Source": "Pexels", "ID": p["id"], "Title": p.get("alt") or query,
                       "Author": p.get("photographer"), "Page": p.get("url"),
                       "License": "Pexels License (https://www.pexels.com/license/)"}}


def _pixabay(query, pick):
    key = _key("PIXABAY_API_KEY")
    if not key:
        return "nokey"
    params = urllib.parse.urlencode({"key": key, "q": query[:100], "image_type": "photo",
                                     "orientation": "vertical", "per_page": 20, "safesearch": "true"})
    hits = _get_json(f"{PIXABAY_API}?{params}").get("hits", [])
    if not hits:
        return None
    h = hits[min(pick, len(hits) - 1)]
    return {"url": h.get("largeImageURL") or h["webformatURL"],
            "credit": {"Source": "Pixabay", "ID": h["id"], "Title": h.get("tags") or query,
                       "Author": h.get("user"), "Page": h.get("pageURL"),
                       "License": "Pixabay Content License (https://pixabay.com/service/license-summary/)"}}


PROVIDERS = {"nasa": _nasa, "pexels": _pexels, "pixabay": _pixabay}


def fetch_image(query, sources, cache_dir: Path, pick=0):
    """First image found for `query` among `sources` (list, in order). Returns a cached path or None."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    for src in sources:
        if src not in PROVIDERS:
            raise ValueError(f'Unknown image source "{src}" (use: {", ".join(PROVIDERS)})')
        target = cache_dir / f"{src}-{_slug(query)}-{pick}.jpg"
        if target.exists():
            return target
        found = PROVIDERS[src](query, pick)
        if found == "nokey":
            if src not in _warned:
                print(f"  [i] {src}: no API key ({src.upper()}_API_KEY in .env), source skipped")
                _warned.add(src)
            continue
        if not found:
            continue
        _download(found["url"], target)
        target.with_suffix(".txt").write_text(
            "".join(f"{k}: {v}\n" for k, v in found["credit"].items()), encoding="utf-8")
        return target
    return None


def credit_of(image: Path):
    """Credit fields of a downloaded image (empty for local images without a .txt)."""
    txt = Path(image).with_suffix(".txt")
    if not txt.exists():
        return {}
    return dict(line.split(": ", 1) for line in txt.read_text(encoding="utf-8").splitlines() if ": " in line)
