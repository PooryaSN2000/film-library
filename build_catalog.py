#!/usr/bin/env python3
"""
Scans a local Film directory (Movies & Series) set via FILM_ROOT,
fetches accurate IMDb metadata (official title, rating, votes, genres, plot),
and saves catalog_data.json for build_html.py.
"""

import concurrent.futures
import gzip
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

FILM_ROOT = Path(os.environ.get("FILM_ROOT", "/path/to/Film"))
OUTPUT_DIR = Path(__file__).resolve().parent
CACHE_DIR = OUTPUT_DIR / ".cache"
RATINGS_GZ = CACHE_DIR / "title.ratings.tsv.gz"
DATA_JSON = OUTPUT_DIR / "catalog_data.json"
OUTPUT_HTML = OUTPUT_DIR / "index.html"

VIDEO_EXTS = {
    ".mkv", ".mp4", ".avi", ".mov", ".wmv",
    ".m4v", ".webm", ".flv", ".ts", ".mpg", ".mpeg",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}

# Search query aliases for folder names with typos or missing punctuation.
# Always resolved live via IMDb's suggestion API (no guessed IDs).
QUERY_ALIASES = {
    "movie:Oppenhimer 2023": ("Oppenheimer", 2023),
    "movie:No Hard Feeling 2023": ("No Hard Feelings", 2023),
    "movie:Leilas Brothers 2022": ("Leila's Brothers", 2022),
    "movie:Everything Every where ALL at Once 2022": ("Everything Everywhere All at Once", 2022),
    "movie:Good Luck Have Fun Don t Die 2025": ("Good Luck, Have Fun, Don't Die", 2025),
    "movie:Dead Mans Wire 2026": ("Dead Man's Wire", 2025),
    "movie:Dont Look Up 2021": ("Don't Look Up", 2021),
    "movie:One Flew Over the Cuckoos Nest 1975": ("One Flew Over the Cuckoo's Nest", 1975),
    "movie:Schindlers List 1993": ("Schindler's List", 1993),
    "movie:Batman The Dark Knight Rises 2012": ("The Dark Knight Rises", 2012),
    "movie:Killers Of The Flower Moon 2023": ("Killers of the Flower Moon", 2023),
    "movie:LA BOLA NEGRA 2026": ("La Bola Negra", 2026),
    "movie:Spider Man No Way Home 2021": ("Spider-Man: No Way Home", 2021),
    "movie:Spider Man Brand New Day 2026": ("Spider-Man: Brand New Day", 2026),
    "movie:The Sheep Detectives 2026": ("Three Bags Full: A Sheep Detective Movie", 2026),
    "movie:Harry Potter and the Sorcerers Stone 2001": ("Harry Potter and the Sorcerer's Stone", 2001),
    "movie:Harry Potter and the Half Blood Prince 2009": ("Harry Potter and the Half-Blood Prince", 2009),
    "series:Black Mirrors": ("Black Mirror", None),
    "series:Margo's Go Money Troubles": ("Margo's Got Money Troubles", None),
    "series:Nobody Want This": ("Nobody Wants This", None),
    "series:The Queens Gambit": ("The Queen's Gambit", None),
    "series:The End of the F...ing World": ("The End of the F***ing World", None),
    "series:Widows Bay": ("Widow's Bay", None),
    "series:Money Heist": ("Money Heist", None),
    "series:Harry Potter": ("Harry Potter", 2026),
    "series:Dark Matter": ("Dark Matter", 2024),
    "series:Cosmos": ("Cosmos: A Spacetime Odyssey", 2014),
    "series:Shameless": ("Shameless", 2011),
    "series:Spartacus": ("Spartacus", 2010),
    "series:Spider Noir": ("Spider-Noir", None),
}

MANUAL_OVERRIDES = {
    "movie:Amelie 2001": "tt0211915",
    "movie:Leon The Professional 1994": "tt0110413",
    "movie:Se7en 1995": "tt0114369",
    "movie:Possible Love 2026": "tt37803364",
}

QUALITY_RE = re.compile(
    r"\b(1080p|720p|2160p|4k|480p|BluRay|WEB-DL|WEBRip|HDRip|BRRip|DVDRip|"
    r"EXTENDED|REMASTERED|REPACK|PROPER|UNRATED|DIRECTORS?\.?CUT|x264|x265|HEVC|"
    r"10bit|8bit|6CH|8CH|2CH|5\.1|DDP5\.1|AAC|AC3|DTS|SoftSub|HardSub|"
    r"PSA|YIFY|RARBG|Tigole|MkvCage|Pahe|EBTV|EmpireBestTv|EmpireBestTV|"
    r"HazMatt|AvaMovie|FoxMovie|Farda|AMZN|NF|Joy|afm72|RMTeam|mSD)\b",
    re.I,
)


def human_size(num_bytes: int) -> str:
    if num_bytes <= 0:
        return "0 B"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if num_bytes < 1024.0:
            return f"{num_bytes:.1f} {unit}" if unit in ("GB", "TB") else f"{num_bytes:.0f} {unit}"
        num_bytes /= 1024.0
    return f"{num_bytes:.1f} PB"


def format_ranges(nums: list[int]) -> str:
    """Turn [1,2,3,5,7,8,9] into '1–3, 5, 7–9'."""
    if not nums:
        return ""
    s = sorted(set(nums))
    ranges = []
    start = prev = s[0]
    for n in s[1:]:
        if n == prev + 1:
            prev = n
        else:
            ranges.append(f"{start}–{prev}" if prev > start else f"{start}")
            start = prev = n
    ranges.append(f"{start}–{prev}" if prev > start else f"{start}")
    return ", ".join(ranges)


def parse_movie_title_year(raw_name: str) -> tuple[str, int | None]:
    """Extract clean title and release year from folder/file name."""
    name = re.sub(r"\.(mkv|mp4|avi|mov|wmv|m4v|webm|flv|ts|mpg|mpeg)$", "", raw_name, flags=re.I)
    # Strip leading collection index like "1. "
    name = re.sub(r"^\d+\.\s+", "", name)
    # Replace dots/underscores with spaces
    name = re.sub(r"[._]+", " ", name).strip()
    # Find year (prefer last 4-digit year 1900-2030)
    year = None
    m_year = re.search(r"\b(19\d{2}|20[0-3]\d)\b", name)
    if m_year:
        # Check if there's another year later (e.g., "2001 A Space Odyssey 1968")
        years = list(re.finditer(r"\b(19\d{2}|20[0-3]\d)\b", name))
        chosen = years[-1]
        year = int(chosen.group(1))
        name = name[: chosen.start()].strip()
    # Remove any trailing quality tags
    name = QUALITY_RE.sub("", name)
    name = re.sub(r"\s+", " ", name).strip(" -–—._")
    return name, year


def scan_movies() -> list[dict]:
    movies_dir = FILM_ROOT / "Movies"
    raw_items = []

    def add_movie(entry_path: Path, collection: str | None = None):
        if entry_path.is_file():
            if entry_path.suffix.lower() not in VIDEO_EXTS:
                return
            size = entry_path.stat().st_size
            raw_label = entry_path.stem
            vid_files = [entry_path.name]
        else:
            vids = [p for p in entry_path.rglob("*") if p.is_file() and p.suffix.lower() in VIDEO_EXTS]
            if not vids:
                return
            size = sum(p.stat().st_size for p in vids)
            raw_label = entry_path.name
            vid_files = sorted(p.name for p in vids)

        parsed_title, year = parse_movie_title_year(raw_label)
        raw_items.append({
            "raw_name": raw_label,
            "parsed_title": parsed_title,
            "year": year,
            "collection": collection,
            "size_bytes": size,
            "size_label": human_size(size),
            "path": str(entry_path.relative_to(FILM_ROOT)),
            "file_count": len(vid_files),
            "duplicate_paths": [],
        })

    for entry in sorted(movies_dir.iterdir(), key=lambda p: p.name.lower()):
        if entry.is_dir():
            subdirs = [p for p in entry.iterdir() if p.is_dir()]
            direct_vids = [p for p in entry.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXTS]
            if subdirs and not direct_vids:
                # Collection folder (e.g. Harry Potter)
                for sub in sorted(subdirs, key=lambda p: p.name.lower()):
                    add_movie(sub, collection=entry.name)
            else:
                add_movie(entry)
        elif entry.is_file() and entry.suffix.lower() in VIDEO_EXTS:
            add_movie(entry)

    # Deduplicate identical movies (e.g. "The Invite 2026" folder + standalone mkv)
    deduped = {}
    for item in raw_items:
        norm = re.sub(r"[^a-z0-9]", "", item["parsed_title"].lower())
        key = (norm, item["year"])
        if key in deduped:
            existing = deduped[key]
            existing["duplicate_paths"].append(item["path"])
        else:
            deduped[key] = item

    return sorted(deduped.values(), key=lambda x: x["parsed_title"].lower())


def scan_series() -> list[dict]:
    series_dir = FILM_ROOT / "Series"
    items = []

    for entry in sorted(series_dir.iterdir(), key=lambda p: p.name.lower()):
        if not entry.is_dir():
            continue
        vids = sorted(
            [p for p in entry.rglob("*") if p.is_file() and p.suffix.lower() in VIDEO_EXTS],
            key=lambda p: str(p.relative_to(entry)).lower(),
        )
        if not vids:
            continue

        total_size = sum(p.stat().st_size for p in vids)
        seasons_eps: dict[int, set[int]] = defaultdict(set)
        specials: dict[int, list[str]] = defaultdict(list)
        extras: list[str] = []
        dup_count = 0
        seen_ep_keys: set[tuple[int, int]] = set()

        for v in vids:
            rel = str(v.relative_to(entry))
            m = re.search(
                r"[Ss]\s*(\d{1,2})\s*[-_.]?\s*[Ee][Pp]?\s*(\d{1,3})(?:\s*[-&]\s*[Ee]?(\d{1,3}))?",
                v.name,
            )
            if not m:
                m = re.search(r"(\d{1,2})[xX](\d{1,3})", v.name)
            if m:
                s_num = int(m.group(1))
                e_num = int(m.group(2))
                if e_num == 0:
                    specials[s_num].append(v.name)
                else:
                    if (s_num, e_num) in seen_ep_keys:
                        dup_count += 1
                    seen_ep_keys.add((s_num, e_num))
                    seasons_eps[s_num].add(e_num)
                    if m.lastindex and m.lastindex >= 3 and m.group(3):
                        e2 = int(m.group(3))
                        seen_ep_keys.add((s_num, e2))
                        seasons_eps[s_num].add(e2)
            else:
                extras.append(v.name)

        seasons_list = []
        total_episodes = 0
        for s_num in sorted(seasons_eps.keys()):
            eps = sorted(seasons_eps[s_num])
            total_episodes += len(eps)
            seasons_list.append({
                "season": s_num,
                "episodes": eps,
                "count": len(eps),
                "range": format_ranges(eps),
            })

        total_specials = sum(len(v) for v in specials.values())
        seasons_summary = " · ".join(
            f"S{s['season']:02d} ({s['count']})" for s in seasons_list
        )

        items.append({
            "raw_name": entry.name,
            "parsed_title": entry.name.strip(),
            "seasons": seasons_list,
            "season_count": len(seasons_list),
            "episode_count": total_episodes,
            "specials_count": total_specials,
            "specials": {f"S{k:02d}": v for k, v in sorted(specials.items())},
            "extras": extras,
            "duplicate_files": dup_count,
            "seasons_summary": seasons_summary,
            "size_bytes": total_size,
            "size_label": human_size(total_size),
            "path": str(entry.relative_to(FILM_ROOT)),
        })

    return items


def download_ratings_db() -> dict[str, tuple[float, int]]:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    if not RATINGS_GZ.exists():
        print("Downloading IMDb official title.ratings.tsv.gz (~8.8 MB)...")
        url = "https://datasets.imdbws.com/title.ratings.tsv.gz"
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
        RATINGS_GZ.write_bytes(data)
        print(f"Saved {human_size(len(data))} to {RATINGS_GZ}")
    else:
        print(f"Using cached {RATINGS_GZ}")

    ratings = {}
    with gzip.open(RATINGS_GZ, "rt", encoding="utf-8") as f:
        header = next(f, None)
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) == 3:
                ratings[parts[0]] = (float(parts[1]), int(parts[2]))
    print(f"Loaded {len(ratings):,} IMDb rating entries.")
    return ratings


def imdb_suggest(query: str, kind: str, target_year: int | None = None) -> str | None:
    """Resolve title query to best matching IMDb tconst ID via IMDb suggestion API."""
    clean_q = re.sub(r"[^a-zA-Z0-9\s']", " ", query)
    clean_q = re.sub(r"\s+", " ", clean_q).strip()
    if not clean_q:
        return None
    search_str = f"{clean_q} {target_year}" if target_year else clean_q
    encoded = urllib.parse.quote(search_str.lower())
    url = f"https://v3.sg.media-imdb.com/suggestion/x/{encoded}.json"
    data = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            break
        except Exception:
            time.sleep(0.6 * (attempt + 1))
    if data is None:
        return None

    results = [d for d in data.get("d", []) if str(d.get("id", "")).startswith("tt")]
    if not results:
        # Retry without year if year search gave nothing
        if target_year:
            return imdb_suggest(query, kind, target_year=None)
        return None

    want_qids = {"movie", "tvMovie"} if kind == "movie" else {"tvSeries", "tvMiniSeries", "tvSpecial"}
    norm_q = re.sub(r"[^a-z0-9]", "", query.lower())

    def score(d: dict) -> float:
        s = 0.0
        qid = d.get("qid", "")
        if qid in want_qids:
            s += 50.0
        elif qid in ("videoGame", "podcastSeries", "tvEpisode", "musicVideo"):
            s -= 40.0

        label = d.get("l", "")
        norm_l = re.sub(r"[^a-z0-9]", "", label.lower())
        if norm_l == norm_q:
            s += 40.0
        elif norm_q and norm_q in norm_l:
            s += 15.0
        elif norm_l and norm_l in norm_q:
            s += 10.0

        y = d.get("y")
        if target_year and y:
            diff = abs(int(y) - int(target_year))
            if diff == 0:
                s += 35.0
            elif diff == 1:
                s += 20.0
            elif diff == 2:
                s += 5.0
            else:
                s -= min(diff, 20)

        rank = d.get("rank", 999999)
        if isinstance(rank, (int, float)) and rank > 0:
            s += max(0.0, 15.0 - (rank / 2000.0))
        return s

    best = max(results, key=score)
    return best.get("id")


def fetch_cinemeta(imdb_id: str, kind: str) -> dict | None:
    cm_kind = "movie" if kind == "movie" else "series"
    url = f"https://v3-cinemeta.strem.io/meta/{cm_kind}/{imdb_id}.json"
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("meta")
        except Exception:
            time.sleep(0.6 * (attempt + 1))
    return None


def enrich_item(item: dict, kind: str, ratings_db: dict[str, tuple[float, int]]) -> dict:
    raw_name = item["raw_name"]
    override_key = f"{kind}:{raw_name}"
    alt_key = f"{kind}:{item['parsed_title']} {item.get('year') or ''}".strip() if kind == "movie" else override_key
    imdb_id = MANUAL_OVERRIDES.get(override_key) or MANUAL_OVERRIDES.get(alt_key)

    if not imdb_id:
        alias = QUERY_ALIASES.get(override_key) or QUERY_ALIASES.get(alt_key)
        if alias:
            q_title, q_year = alias
        else:
            q_title = item["parsed_title"]
            q_year = item.get("year") if kind == "movie" else None
        imdb_id = imdb_suggest(q_title, kind, target_year=q_year)

    meta = fetch_cinemeta(imdb_id, kind) if imdb_id else None

    # Fallback suggestion title/year if Cinemeta has no entry (e.g., some unreleased 2026 titles)
    title = (meta or {}).get("name") or item["parsed_title"]
    plot = ((meta or {}).get("description") or "").strip()
    genres = (meta or {}).get("genre") or (meta or {}).get("genres") or []
    release_info = str((meta or {}).get("releaseInfo") or (meta or {}).get("year") or item.get("year") or "")
    runtime = (meta or {}).get("runtime") or ""
    director = (meta or {}).get("director") or []
    if isinstance(director, str):
        director = [director]
    country = (meta or {}).get("country") or ""
    status = (meta or {}).get("status") or ""

    rating = None
    votes = None
    if imdb_id and imdb_id in ratings_db:
        rating, votes = ratings_db[imdb_id]
    elif meta and meta.get("imdbRating"):
        try:
            rating = float(meta["imdbRating"])
        except (ValueError, TypeError):
            rating = None

    year_num = item.get("year")
    if not year_num and release_info:
        ym = re.search(r"(\d{4})", release_info)
        if ym:
            year_num = int(ym.group(1))

    result = {
        **item,
        "type": kind,
        "imdb_id": imdb_id,
        "title": title,
        "year": year_num,
        "release_info": release_info,
        "rating": round(rating, 1) if rating is not None else None,
        "votes": votes,
        "genres": genres,
        "plot": plot,
        "runtime": runtime,
        "director": director,
        "country": country,
        "imdb_url": f"https://www.imdb.com/title/{imdb_id}/" if imdb_id else None,
    }
    if kind == "series" and status:
        result["status"] = status
    return result


def main():
    scan_only = "--scan-only" in sys.argv
    movies = scan_movies()
    series = scan_series()
    print(f"Scanned {len(movies)} movies and {len(series)} series.")

    if scan_only:
        for m in movies:
            print(f"  MOVIE: {m['parsed_title']} ({m['year']}) [{m['size_label']}] dup={len(m['duplicate_paths'])}")
        for s in series:
            print(f"  SERIES: {s['parsed_title']} [{s['seasons_summary']}] total={s['episode_count']}ep dup={s['duplicate_files']} extras={len(s['extras'])}")
        return

    ratings_db = download_ratings_db()

    print("Fetching IMDb metadata for movies & series (parallel)...")
    enriched_movies = []
    enriched_series = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        movie_futs = {pool.submit(enrich_item, m, "movie", ratings_db): m for m in movies}
        series_futs = {pool.submit(enrich_item, s, "series", ratings_db): s for s in series}
        for f in concurrent.futures.as_completed(movie_futs):
            enriched_movies.append(f.result())
        for f in concurrent.futures.as_completed(series_futs):
            enriched_series.append(f.result())

    enriched_movies.sort(key=lambda x: (x["title"] or "").lower())
    enriched_series.sort(key=lambda x: (x["title"] or "").lower())

    total_bytes = sum(x["size_bytes"] for x in enriched_movies) + sum(x["size_bytes"] for x in enriched_series)
    total_episodes = sum(x["episode_count"] for x in enriched_series)

    # Trim verbose internal fields for clean JSON
    clean_movies = []
    for m in enriched_movies:
        clean_movies.append({
            "id": m["imdb_id"] or f"m_{m['raw_name']}",
            "type": "movie",
            "title": m["title"],
            "folderName": m["raw_name"],
            "year": m["year"],
            "releaseInfo": m["release_info"],
            "rating": m["rating"],
            "votes": m["votes"],
            "genres": m["genres"],
            "plot": m["plot"],
            "runtime": m["runtime"],
            "director": m["director"],
            "country": m["country"],
            "collection": m["collection"],
            "sizeBytes": m["size_bytes"],
            "sizeLabel": m["size_label"],
            "path": m["path"],
            "imdbUrl": m["imdb_url"],
            "duplicatePaths": m["duplicate_paths"],
        })

    clean_series = []
    for s in enriched_series:
        clean_series.append({
            "id": s["imdb_id"] or f"s_{s['raw_name']}",
            "type": "series",
            "title": s["title"],
            "folderName": s["raw_name"],
            "year": s["year"],
            "releaseInfo": s["release_info"],
            "rating": s["rating"],
            "votes": s["votes"],
            "genres": s["genres"],
            "plot": s["plot"],
            "runtime": s["runtime"],
            "country": s["country"],
            "status": s.get("status", ""),
            "seasonCount": s["season_count"],
            "episodeCount": s["episode_count"],
            "specialsCount": s["specials_count"],
            "specials": s["specials"],
            "extras": s["extras"],
            "duplicateFiles": s["duplicate_files"],
            "seasons": s["seasons"],
            "seasonsSummary": s["seasons_summary"],
            "sizeBytes": s["size_bytes"],
            "sizeLabel": s["size_label"],
            "path": s["path"],
            "imdbUrl": s["imdb_url"],
        })

    payload = {
        "generatedAt": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "sourcePath": str(FILM_ROOT),
        "stats": {
            "movieCount": len(clean_movies),
            "seriesCount": len(clean_series),
            "totalTitles": len(clean_movies) + len(clean_series),
            "totalEpisodes": total_episodes,
            "totalSizeBytes": total_bytes,
            "totalSizeLabel": human_size(total_bytes),
            "ratedCount": sum(1 for x in clean_movies + clean_series if x["rating"] is not None),
        },
        "movies": clean_movies,
        "series": clean_series,
    }

    DATA_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {DATA_JSON} — {len(clean_movies)} movies, {len(clean_series)} series, {total_episodes} episodes.")

    # Quick QA report
    missing_id = [x["folderName"] for x in clean_movies + clean_series if not x["imdbUrl"]]
    missing_rating = [x["title"] for x in clean_movies + clean_series if x["rating"] is None]
    missing_plot = [x["title"] for x in clean_movies + clean_series if not x["plot"]]
    print(f"Missing IMDb ID ({len(missing_id)}): {missing_id}")
    print(f"Missing rating ({len(missing_rating)}): {missing_rating[:20]}")
    print(f"Missing plot ({len(missing_plot)}): {missing_plot[:20]}")


if __name__ == "__main__":
    main()
