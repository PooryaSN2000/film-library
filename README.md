# Film Library

A minimal, self-contained offline catalog for browsing movies and TV series with IMDb ratings, vote counts, genres, plot summaries, video quality metadata, and exact season/episode coverage.

**Live panel:** https://pooryasn2000.github.io/film-library/

## Features

- **Single-file offline UI** — `index.html` works directly in any browser with zero external dependencies.
- **IMDb metadata** — official English titles, ratings and vote counts from IMDb's public `title.ratings.tsv.gz` dataset, genres, plot summaries, runtimes, directors, and countries.
- **Quality & edition info** — resolution, source (`BluRay`, `WEB-DL`, `WEBRip`), codec (`x265`, `x264`), bit depth, audio, subtitles, and special editions (`Criterion`, `Extended`, `Remastered`, `IMAX`).
- **TV series coverage** — exact season and episode ranges per show, plus missing-episode and special-episode detection.
- **Local watch-status tracker** — cycle between `To Watch`, `Watching`, `Watched`, and `Unwatched` (stored in `localStorage`) with JSON backup and restore.
- **Fast search, sorting & filters** — filter by type, genre, IMDb rating, year/decade, quality, or watch status; sort any column; pick a random title; export filtered results to CSV.

## Refreshing the catalog

```bash
export FILM_ROOT="/path/to/Film"
python3 build_catalog.py
python3 build_html.py
```

The generated `index.html` uses relative paths (`Movies/...`, `Series/...`) and omits personal filesystem paths and release-group names before publishing.
