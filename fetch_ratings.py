#!/usr/bin/env python3
"""
Fetches exact Rotten Tomatoes (Tomatometer %) and Metacritic (Metascore)
scores for all items in catalog_data.json using Wikidata SPARQL (P1258/P1712)
to resolve official slugs, then reading each page's structured score.
"""

import concurrent.futures
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_JSON = ROOT / "catalog_data.json"

HEADERS_WD = {"User-Agent": "FilmLibraryCatalog/1.0 (https://github.com/PooryaSN2000/film-library)"}
HEADERS_WEB = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}


def fetch_wikidata_slugs(imdb_ids: list[str]) -> dict[str, dict[str, str]]:
    slugs: dict[str, dict[str, str]] = {}
    # Batch in chunks of 100 to keep SPARQL query compact
    for i in range(0, len(imdb_ids), 100):
        chunk = [x for x in imdb_ids[i : i + 100] if x.startswith("tt")]
        values = " ".join(f'"{x}"' for x in chunk)
        sparql = f"""
SELECT ?imdb ?rt ?mc WHERE {{
  VALUES ?imdb {{ {values} }}
  ?item wdt:P345 ?imdb .
  OPTIONAL {{ ?item wdt:P1258 ?rt . }}
  OPTIONAL {{ ?item wdt:P1712 ?mc . }}
}}
"""
        url = "https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(sparql)
        req = urllib.request.Request(url, headers=HEADERS_WD)
        with urllib.request.urlopen(req, timeout=25) as r:
            rows = json.loads(r.read().decode("utf-8"))["results"]["bindings"]
        for row in rows:
            iid = row["imdb"]["value"]
            entry = slugs.setdefault(iid, {})
            if "rt" in row and not entry.get("rt"):
                entry["rt"] = row["rt"]["value"]
            if "mc" in row and not entry.get("mc"):
                entry["mc"] = row["mc"]["value"]
    return slugs


def parse_rt_score(slug: str) -> tuple[int | None, str]:
    url = f"https://www.rottentomatoes.com/{slug.lstrip('/')}"
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers=HEADERS_WEB)
            with urllib.request.urlopen(req, timeout=14) as r:
                html = r.read().decode("utf-8", errors="ignore")
            m_ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
            if m_ld:
                try:
                    ld = json.loads(m_ld.group(1))
                    rv = ld.get("aggregateRating", {}).get("ratingValue")
                    if rv is not None:
                        val = int(round(float(rv)))
                        if 0 <= val <= 100:
                            return val, url
                except Exception:
                    pass
            m_sc = re.search(r'"criticsScore":\{[^}]*?"score":"?(\d+)"?', html)
            if m_sc:
                val = int(m_sc.group(1))
                if 0 <= val <= 100:
                    return val, url
            return None, url
        except Exception:
            time.sleep(0.5)
    return None, url


def parse_mc_score(slug: str) -> tuple[int | None, str]:
    clean = slug.strip("/")
    url = f"https://www.metacritic.com/{clean}/"
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers=HEADERS_WEB)
            with urllib.request.urlopen(req, timeout=14) as r:
                html = r.read().decode("utf-8", errors="ignore")
            for pat in (
                r'"metascore":\{"score":(\d+)',
                r'aria-label="Metascore\s+(\d+)\s+out\s+of\s+100"',
                r'title="Metascore\s+(\d+)\s+out\s+of\s+100"',
                r'"ratingValue":(\d{1,3})',
            ):
                m = re.search(pat, html)
                if m:
                    val = int(m.group(1))
                    if 0 <= val <= 100:
                        return val, url
            return None, url
        except Exception:
            time.sleep(0.5)
    return None, url


def process_item(item: dict, slug_info: dict[str, str]):
    rt_slug = slug_info.get("rt")
    mc_slug = slug_info.get("mc")
    rt_score = None
    rt_url = None
    mc_score = None
    mc_url = None
    if rt_slug:
        rt_score, rt_url = parse_rt_score(rt_slug)
    if mc_slug:
        mc_score, mc_url = parse_mc_score(mc_slug)
    return (item, rt_score, rt_url, mc_score, mc_url)


def main():
    data = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    items = data["movies"] + data["series"]
    imdb_ids = [it["id"] for it in items if it.get("id", "").startswith("tt")]

    print(f"Querying Wikidata SPARQL for {len(imdb_ids)} IMDb IDs...")
    slugs = fetch_wikidata_slugs(imdb_ids)
    rt_slug_count = sum(1 for v in slugs.values() if v.get("rt"))
    mc_slug_count = sum(1 for v in slugs.values() if v.get("mc"))
    print(f"Found Wikidata slugs: RT={rt_slug_count}, MC={mc_slug_count}")

    print("Fetching Rotten Tomatoes & Metacritic scores (parallel)...")
    rt_ok = 0
    mc_ok = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        futs = [pool.submit(process_item, it, slugs.get(it.get("id"), {})) for it in items]
        for f in concurrent.futures.as_completed(futs):
            it, rt_s, rt_u, mc_s, mc_u = f.result()
            it["rtScore"] = rt_s
            it["rtUrl"] = rt_u if rt_s is not None else None
            it["mcScore"] = mc_s
            it["mcUrl"] = mc_u if mc_s is not None else None
            if rt_s is not None:
                rt_ok += 1
            if mc_s is not None:
                mc_ok += 1

    data["stats"]["rtCount"] = rt_ok
    data["stats"]["mcCount"] = mc_ok
    DATA_JSON.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Done! Saved RT scores: {rt_ok}/{len(items)}, Metacritic scores: {mc_ok}/{len(items)}")


if __name__ == "__main__":
    main()
