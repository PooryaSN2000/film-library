#!/usr/bin/env python3
"""
Builds a single self-contained offline index.html from catalog_data.json
with quality/release extraction, watch-status tracker, filters, random pick,
missing-episode detection, and clean minimal UI.
"""

import json
from pathlib import Path

OUTPUT_DIR = Path(__file__).resolve().parent
DATA_JSON = OUTPUT_DIR / "catalog_data.json"
OUTPUT_HTML = OUTPUT_DIR / "index.html"

HTML_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Film Library — Offline Catalog</title>
  <style>
    :root {
      color-scheme: light dark;
      --bg: #fafafa;
      --surface: #ffffff;
      --surface-subtle: #f4f4f5;
      --surface-hover: #f0f0f2;
      --border: #e4e4e7;
      --border-strong: #d4d4d8;
      --text: #18181b;
      --text-muted: #52525b;
      --text-faint: #71717a;
      --accent: #18181b;
      --accent-fg: #fafafa;
      --star: #b45309;
      --star-bg: #fef3c7;
      --rt-fresh-bg: #fee2e2;
      --rt-fresh-fg: #b91c1c;
      --rt-rotten-bg: #f4f4f5;
      --rt-rotten-fg: #52525b;
      --mc-high-bg: #dcfce7;
      --mc-high-fg: #15803d;
      --mc-mid-bg: #fef9c3;
      --mc-mid-fg: #a16207;
      --mc-low-bg: #fee2e2;
      --mc-low-fg: #b91c1c;
      --movie-bg: #eff6ff;
      --movie-fg: #1d4ed8;
      --series-bg: #f0fdf4;
      --series-fg: #15803d;
      --watched-bg: #dcfce7;
      --watched-fg: #166534;
      --watching-bg: #dbeafe;
      --watching-fg: #1e40af;
      --towatch-bg: #f3e8ff;
      --towatch-fg: #6b21a8;
      --chip-bg: #f4f4f5;
      --chip-fg: #3f3f46;
      --warn-bg: #fef9c3;
      --warn-fg: #854d0e;
      --shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
      --radius: 8px;
      --radius-sm: 5px;
      --font-sans: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }

    @media (prefers-color-scheme: dark) {
      :root:not([data-theme="light"]) {
        --bg: #0f0f11;
        --surface: #18181b;
        --surface-subtle: #202024;
        --surface-hover: #242429;
        --border: #2a2a30;
        --border-strong: #3a3a42;
        --text: #f4f4f5;
        --text-muted: #a1a1aa;
        --text-faint: #868691;
        --accent: #f4f4f5;
        --accent-fg: #18181b;
        --star: #fbbf24;
        --star-bg: rgba(251, 191, 36, 0.14);
        --rt-fresh-bg: rgba(239, 68, 68, 0.16);
        --rt-fresh-fg: #fca5a5;
        --rt-rotten-bg: #27272a;
        --rt-rotten-fg: #a1a1aa;
        --mc-high-bg: rgba(34, 197, 94, 0.16);
        --mc-high-fg: #86efac;
        --mc-mid-bg: rgba(250, 204, 21, 0.16);
        --mc-mid-fg: #fde047;
        --mc-low-bg: rgba(239, 68, 68, 0.16);
        --mc-low-fg: #fca5a5;
        --movie-bg: rgba(59, 130, 246, 0.16);
        --movie-fg: #93c5fd;
        --series-bg: rgba(34, 197, 94, 0.14);
        --series-fg: #86efac;
        --watched-bg: rgba(34, 197, 94, 0.18);
        --watched-fg: #86efac;
        --watching-bg: rgba(59, 130, 246, 0.18);
        --watching-fg: #93c5fd;
        --towatch-bg: rgba(168, 85, 247, 0.18);
        --towatch-fg: #d8b4fe;
        --chip-bg: #27272a;
        --chip-fg: #d4d4d8;
        --warn-bg: rgba(250, 204, 21, 0.12);
        --warn-fg: #fde047;
        --shadow: none;
      }
    }

    :root[data-theme="dark"] {
      --bg: #0f0f11;
      --surface: #18181b;
      --surface-subtle: #202024;
      --surface-hover: #242429;
      --border: #2a2a30;
      --border-strong: #3a3a42;
      --text: #f4f4f5;
      --text-muted: #a1a1aa;
      --text-faint: #868691;
      --accent: #f4f4f5;
      --accent-fg: #18181b;
      --star: #fbbf24;
      --star-bg: rgba(251, 191, 36, 0.14);
      --rt-fresh-bg: rgba(239, 68, 68, 0.16);
      --rt-fresh-fg: #fca5a5;
      --rt-rotten-bg: #27272a;
      --rt-rotten-fg: #a1a1aa;
      --mc-high-bg: rgba(34, 197, 94, 0.16);
      --mc-high-fg: #86efac;
      --mc-mid-bg: rgba(250, 204, 21, 0.16);
      --mc-mid-fg: #fde047;
      --mc-low-bg: rgba(239, 68, 68, 0.16);
      --mc-low-fg: #fca5a5;
      --movie-bg: rgba(59, 130, 246, 0.16);
      --movie-fg: #93c5fd;
      --series-bg: rgba(34, 197, 94, 0.14);
      --series-fg: #86efac;
      --watched-bg: rgba(34, 197, 94, 0.18);
      --watched-fg: #86efac;
      --watching-bg: rgba(59, 130, 246, 0.18);
      --watching-fg: #93c5fd;
      --towatch-bg: rgba(168, 85, 247, 0.18);
      --towatch-fg: #d8b4fe;
      --chip-bg: #27272a;
      --chip-fg: #d4d4d8;
      --warn-bg: rgba(250, 204, 21, 0.12);
      --warn-fg: #fde047;
      --shadow: none;
    }

    *, *::before, *::after {
      box-sizing: border-box;
    }

    body {
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: var(--font-sans);
      font-size: 14px;
      line-height: 1.5;
      -webkit-font-smoothing: antialiased;
    }

    .sr-only {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip-path: inset(50%);
      white-space: nowrap;
    }

    .app {
      max-width: 1400px;
      margin: 0 auto;
      padding: 26px 22px 48px;
    }

    /* Header */
    .header {
      display: flex;
      flex-wrap: wrap;
      align-items: flex-end;
      justify-content: space-between;
      gap: 16px;
      padding-bottom: 18px;
      border-bottom: 1px solid var(--border);
    }

    .brand h1 {
      margin: 0;
      font-size: 22px;
      font-weight: 650;
      letter-spacing: -0.02em;
    }

    .brand-meta {
      margin-top: 3px;
      font-size: 12px;
      color: var(--text-faint);
      font-family: var(--font-mono);
    }

    .header-right {
      display: flex;
      align-items: center;
      gap: 18px;
      flex-wrap: wrap;
    }

    .stats {
      display: flex;
      gap: 18px;
      flex-wrap: wrap;
    }

    .stat {
      display: flex;
      flex-direction: column;
      line-height: 1.25;
    }

    .stat-value {
      font-size: 16px;
      font-weight: 600;
      font-variant-numeric: tabular-nums;
      letter-spacing: -0.01em;
    }

    .stat-label {
      font-size: 10.5px;
      color: var(--text-faint);
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }

    .header-actions {
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
    }

    .icon-btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 5px;
      height: 32px;
      padding: 0 10px;
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      background: var(--surface);
      color: var(--text-muted);
      font-size: 12px;
      font-weight: 500;
      font-family: inherit;
      cursor: pointer;
      transition: border-color 0.15s, color 0.15s, background 0.15s;
      white-space: nowrap;
    }

    .icon-btn:hover {
      border-color: var(--border-strong);
      color: var(--text);
      background: var(--surface-subtle);
    }

    .icon-btn-primary {
      background: var(--accent);
      color: var(--accent-fg);
      border-color: var(--accent);
    }

    .icon-btn-primary:hover {
      opacity: 0.9;
      background: var(--accent);
      color: var(--accent-fg);
    }

    .icon-btn:focus-visible,
    .tab-btn:focus-visible,
    .title-trigger:focus-visible,
    .status-dot-btn:focus-visible,
    th > button:focus-visible,
    input:focus-visible,
    select:focus-visible,
    .status-pill-btn:focus-visible {
      outline: 2px solid var(--text);
      outline-offset: 2px;
    }

    /* Controls toolbar */
    .controls {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
      padding: 14px 0 12px;
    }

    @media (min-width: 1120px) {
      .controls {
        flex-wrap: nowrap;
      }
      .search-wrap {
        flex: 1 1 180px;
        min-width: 140px;
      }
      .select-input {
        flex: 0 1 auto;
        min-width: 0;
        max-width: 150px;
        padding: 0 6px;
      }
    }

    .tabs {
      display: inline-flex;
      flex-shrink: 0;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      padding: 2px;
      gap: 2px;
    }

    .tab-btn {
      border: 0;
      background: transparent;
      color: var(--text-muted);
      font-family: inherit;
      font-size: 12px;
      font-weight: 500;
      padding: 5px 8px;
      border-radius: 4px;
      cursor: pointer;
      transition: background 0.12s, color 0.12s;
      white-space: nowrap;
    }

    .tab-btn[aria-pressed="true"] {
      background: var(--surface);
      color: var(--text);
      box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06);
    }

    .tab-count {
      font-size: 10.5px;
      color: var(--text-faint);
      font-variant-numeric: tabular-nums;
      margin-left: 2px;
    }

    .search-wrap {
      flex: 1 1 200px;
      position: relative;
      display: flex;
      align-items: center;
    }

    .search-icon {
      position: absolute;
      left: 9px;
      color: var(--text-faint);
      pointer-events: none;
    }

    .search-input {
      width: 100%;
      height: 32px;
      padding: 0 10px 0 29px;
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      background: var(--surface);
      color: var(--text);
      font-family: inherit;
      font-size: 12.5px;
    }

    .search-input::placeholder {
      color: var(--text-faint);
    }

    .select-input {
      height: 32px;
      padding: 0 8px;
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      background: var(--surface);
      color: var(--text);
      font-family: inherit;
      font-size: 12px;
      cursor: pointer;
    }

    .result-bar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 10px;
      font-size: 12px;
      color: var(--text-faint);
    }

    .result-hint {
      font-family: var(--font-mono);
      font-size: 11px;
    }

    .clear-btn {
      border: 0;
      background: none;
      padding: 0;
      color: var(--text-muted);
      text-decoration: underline;
      font-family: inherit;
      font-size: 12px;
      cursor: pointer;
    }

    .clear-btn:hover {
      color: var(--text);
    }

    /* Table container */
    .table-wrapper {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      overflow-x: auto;
      max-inline-size: 100%;
      container-type: inline-size;
    }

    table {
      width: 100%;
      border-collapse: separate;
      border-spacing: 0;
      text-align: left;
      --label-1: "Title";
      --label-2: "Year";
      --label-3: "IMDb";
      --label-4: "Votes";
      --label-5: "RT";
      --label-6: "MC";
      --label-7: "Quality";
      --label-8: "Genres";
      --label-9: "Plot / Seasons";
      --label-10: "Size";
    }

    caption {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip-path: inset(50%);
      white-space: nowrap;
    }

    thead {
      position: sticky;
      inset-block-start: 0;
      z-index: 2;
      background: var(--surface-subtle);
    }

    th {
      font-size: 11px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.045em;
      color: var(--text-muted);
      border-bottom: 1px solid var(--border);
      padding: 10px 10px;
      white-space: nowrap;
      vertical-align: middle;
    }

    th:has(> button) {
      padding: 0;
    }

    th > button {
      width: 100%;
      min-height: 36px;
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 10px 10px;
      border: 0;
      background: transparent;
      color: inherit;
      font: inherit;
      letter-spacing: inherit;
      text-transform: inherit;
      cursor: pointer;
      white-space: nowrap;
    }

    th > button:hover {
      color: var(--text);
    }

    th.num,
    td.num {
      text-align: right;
      font-variant-numeric: tabular-nums;
    }

    th.num > button {
      justify-content: flex-end;
    }

    .sort-icon {
      display: inline-block;
      width: 10px;
      font-size: 9px;
      opacity: 0.3;
      transition: opacity 0.15s;
    }

    th[aria-sort] > button {
      color: var(--text);
    }
    th[aria-sort="ascending"] .sort-icon { opacity: 1; }
    th[aria-sort="ascending"] .sort-icon::after { content: "▲"; }
    th[aria-sort="descending"] .sort-icon { opacity: 1; }
    th[aria-sort="descending"] .sort-icon::after { content: "▼"; }
    th:not([aria-sort]) .sort-icon::after { content: "↕"; }

    tbody tr {
      transition: background 0.1s;
    }
    tbody tr:hover {
      background: var(--surface-hover);
    }
    tbody tr[hidden] {
      display: none;
    }
    tbody th,
    tbody td {
      padding: 11px 10px;
      border-bottom: 1px solid var(--border);
      vertical-align: top;
      font-weight: 400;
    }
    tbody tr:last-child th,
    tbody tr:last-child td {
      border-bottom: 0;
    }

    .col-title {
      min-width: 260px;
      max-width: 310px;
    }

    .title-cell-wrap {
      display: flex;
      align-items: flex-start;
      gap: 10px;
    }

    .poster-thumb {
      flex-shrink: 0;
      width: 36px;
      height: 54px;
      border-radius: 4px;
      object-fit: cover;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      display: block;
    }

    .poster-fallback {
      flex-shrink: 0;
      width: 36px;
      height: 54px;
      border-radius: 4px;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      color: var(--text-faint);
      font-size: 11px;
      font-weight: 650;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      text-transform: uppercase;
      letter-spacing: 0.03em;
    }

    .title-cell-content {
      flex: 1;
      min-width: 0;
    }

    .dialog-top-hero {
      display: flex;
      gap: 18px;
      align-items: flex-start;
      margin-bottom: 14px;
    }

    .dialog-poster {
      flex-shrink: 0;
      width: 110px;
      height: 165px;
      border-radius: 8px;
      object-fit: cover;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      display: block;
    }

    .dialog-poster-fallback {
      flex-shrink: 0;
      width: 110px;
      height: 165px;
      border-radius: 8px;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      color: var(--text-faint);
      font-size: 22px;
      font-weight: 650;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }

    .dialog-hero-main {
      flex: 1;
      min-width: 0;
    }

    @media (max-width: 520px) {
      .dialog-top-hero {
        flex-direction: column;
        align-items: center;
        text-align: center;
      }
      .dialog-meta,
      .status-bar {
        justify-content: center;
      }
    }

    /* Grid View */
    .grid-view {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(156px, 1fr));
      gap: 14px;
    }

    .grid-view[hidden] {
      display: none;
    }

    .grid-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 8px;
      overflow: hidden;
      display: flex;
      flex-direction: column;
      cursor: pointer;
      transition: transform 0.12s, border-color 0.15s, box-shadow 0.15s;
      position: relative;
    }

    .grid-card:hover {
      border-color: var(--border-strong);
      transform: translateY(-2px);
      box-shadow: 0 6px 18px rgba(0, 0, 0, 0.08);
    }

    .grid-card[hidden] {
      display: none;
    }

    .grid-poster-wrap {
      position: relative;
      aspect-ratio: 2 / 3;
      background: var(--surface-subtle);
      overflow: hidden;
    }

    .grid-poster {
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }

    .grid-poster-fallback {
      width: 100%;
      height: 100%;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 26px;
      font-weight: 650;
      color: var(--text-faint);
      background: var(--surface-subtle);
    }

    .grid-rating-overlay {
      position: absolute;
      top: 7px;
      left: 7px;
      background: rgba(15, 15, 18, 0.82);
      color: #fbbf24;
      font-size: 11px;
      font-weight: 650;
      padding: 2px 6px;
      border-radius: 4px;
      font-variant-numeric: tabular-nums;
      backdrop-filter: blur(4px);
    }

    .grid-status-overlay {
      position: absolute;
      top: 7px;
      right: 7px;
      width: 14px;
      height: 14px;
      margin: 0;
      border: 1.5px solid rgba(255, 255, 255, 0.85);
      background: rgba(15, 15, 18, 0.55);
      backdrop-filter: blur(3px);
    }

    .grid-body {
      padding: 9px 10px 10px;
      display: flex;
      flex-direction: column;
      gap: 3px;
    }

    .grid-title {
      font-size: 12.5px;
      font-weight: 600;
      color: var(--text);
      line-height: 1.3;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }

    .grid-meta {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 4px;
      font-size: 11px;
      color: var(--text-faint);
      font-variant-numeric: tabular-nums;
    }

    /* Similar Titles */
    .similar-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(92px, 1fr));
      gap: 10px;
    }

    .similar-card {
      border: 1px solid var(--border);
      background: var(--surface-subtle);
      border-radius: 6px;
      padding: 0;
      overflow: hidden;
      cursor: pointer;
      text-align: left;
      font: inherit;
      color: var(--text);
      transition: border-color 0.15s, transform 0.12s;
    }

    .similar-card:hover {
      border-color: var(--border-strong);
      transform: translateY(-1px);
    }

    .similar-poster {
      width: 100%;
      aspect-ratio: 2 / 3;
      object-fit: cover;
      display: block;
      background: var(--surface);
    }

    .similar-poster-fallback {
      width: 100%;
      aspect-ratio: 2 / 3;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 15px;
      font-weight: 650;
      color: var(--text-faint);
      background: var(--surface);
    }

    .similar-info {
      padding: 5px 6px 6px;
    }

    .similar-title {
      font-size: 11px;
      font-weight: 600;
      line-height: 1.25;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }

    .similar-sub {
      margin-top: 2px;
      font-size: 10px;
      color: var(--text-faint);
      font-variant-numeric: tabular-nums;
    }

    .collection-link-btn {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      border: 1px solid var(--border-strong);
      background: var(--surface-subtle);
      color: var(--text);
      border-radius: 5px;
      padding: 3px 8px;
      font-size: 11.5px;
      font-weight: 500;
      font-family: inherit;
      cursor: pointer;
    }

    .collection-link-btn:hover {
      background: var(--surface-hover);
    }

    /* Stats Modal */
    .stats-kpi-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
      gap: 10px;
      margin-bottom: 16px;
    }

    .stats-kpi {
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 10px 12px;
    }

    .stats-kpi-val {
      font-size: 18px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
      letter-spacing: -0.02em;
    }

    .stats-kpi-lbl {
      font-size: 10.5px;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--text-faint);
    }

    .bar-list {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }

    .bar-row {
      display: grid;
      grid-template-columns: 115px 1fr 42px;
      align-items: center;
      gap: 8px;
      font-size: 12px;
    }

    .bar-label {
      color: var(--text-muted);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .bar-track {
      height: 8px;
      background: var(--surface-subtle);
      border-radius: 999px;
      overflow: hidden;
      border: 1px solid var(--border);
    }

    .bar-fill {
      height: 100%;
      background: var(--text);
      border-radius: 999px;
    }

    .bar-count {
      text-align: right;
      font-variant-numeric: tabular-nums;
      color: var(--text-faint);
      font-size: 11.5px;
    }

    .progress-bar {
      display: flex;
      height: 10px;
      border-radius: 999px;
      overflow: hidden;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      margin-bottom: 8px;
    }

    .top-list {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }

    .top-item {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      border: 1px solid var(--border);
      background: var(--surface-subtle);
      border-radius: 6px;
      padding: 6px 10px;
      font: inherit;
      font-size: 12.5px;
      color: var(--text);
      cursor: pointer;
      text-align: left;
    }

    .top-item:hover {
      background: var(--surface-hover);
      border-color: var(--border-strong);
    }

    .stats-two-col {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 16px;
    }

    .collection-chip-list {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }

    .title-row {
      display: flex;
      align-items: flex-start;
      gap: 7px;
    }

    .status-dot-btn {
      flex-shrink: 0;
      margin-top: 4px;
      width: 11px;
      height: 11px;
      padding: 0;
      border-radius: 50%;
      border: 1.5px solid var(--border-strong);
      background: transparent;
      cursor: pointer;
      transition: background 0.15s, border-color 0.15s;
    }
    .status-dot-btn[data-status="watched"] {
      background: #22c55e;
      border-color: #16a34a;
    }
    .status-dot-btn[data-status="watching"] {
      background: #3b82f6;
      border-color: #2563eb;
    }
    .status-dot-btn[data-status="towatch"] {
      background: #a855f7;
      border-color: #9333ea;
    }

    .title-trigger {
      border: 0;
      background: none;
      padding: 0;
      margin: 0;
      text-align: left;
      font: inherit;
      font-size: 13.5px;
      font-weight: 600;
      color: var(--text);
      cursor: pointer;
      line-height: 1.35;
    }
    .title-trigger:hover {
      text-decoration: underline;
      text-underline-offset: 2px;
    }

    .title-sub {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 5px;
      margin-top: 4px;
      margin-left: 18px;
      font-size: 11.5px;
      color: var(--text-faint);
    }

    .type-badge {
      display: inline-flex;
      align-items: center;
      font-size: 10px;
      font-weight: 600;
      padding: 1px 6px;
      border-radius: 999px;
      letter-spacing: 0.02em;
    }
    .type-movie { background: var(--movie-bg); color: var(--movie-fg); }
    .type-series { background: var(--series-bg); color: var(--series-fg); }

    .status-tag {
      font-size: 10px;
      font-weight: 600;
      padding: 1px 6px;
      border-radius: 999px;
    }
    .status-tag-watched { background: var(--watched-bg); color: var(--watched-fg); }
    .status-tag-watching { background: var(--watching-bg); color: var(--watching-fg); }
    .status-tag-towatch { background: var(--towatch-bg); color: var(--towatch-fg); }

    .top250-badge {
      display: inline-flex;
      align-items: center;
      font-size: 10px;
      font-weight: 700;
      padding: 1px 6px;
      border-radius: 4px;
      background: var(--star-bg);
      color: var(--star);
      font-variant-numeric: tabular-nums;
      letter-spacing: 0.01em;
      white-space: nowrap;
    }

    .grid-top250-overlay {
      position: absolute;
      bottom: 7px;
      left: 7px;
      background: rgba(180, 83, 9, 0.92);
      color: #fffbeb;
      font-size: 10px;
      font-weight: 700;
      padding: 2px 6px;
      border-radius: 4px;
      font-variant-numeric: tabular-nums;
      backdrop-filter: blur(4px);
    }

    .dup-dot {
      display: inline-block;
      font-size: 10px;
      padding: 0 5px;
      border-radius: 4px;
      background: var(--warn-bg);
      color: var(--warn-fg);
      font-weight: 600;
    }

    .rating-pill {
      display: inline-flex;
      align-items: center;
      gap: 3px;
      font-weight: 650;
      font-size: 12.5px;
      padding: 2px 6px;
      border-radius: 5px;
      background: var(--star-bg);
      color: var(--star);
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }

    .rt-pill,
    .mc-pill {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      font-weight: 650;
      font-size: 12px;
      padding: 2px 6px;
      border-radius: 5px;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }
    .rt-fresh { background: var(--rt-fresh-bg); color: var(--rt-fresh-fg); }
    .rt-rotten { background: var(--rt-rotten-bg); color: var(--rt-rotten-fg); }
    .mc-high { background: var(--mc-high-bg); color: var(--mc-high-fg); }
    .mc-mid { background: var(--mc-mid-bg); color: var(--mc-mid-fg); }
    .mc-low { background: var(--mc-low-bg); color: var(--mc-low-fg); }

    .score-mini-group {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
    }

    .score-chip-block {
      display: flex;
      flex-direction: column;
      gap: 2px;
    }

    .score-chip-label {
      font-size: 10px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--text-faint);
    }

    .score-links {
      margin-left: auto;
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }

    .rating-empty {
      color: var(--text-faint);
      font-size: 12px;
    }

    .votes-cell,
    .year-cell,
    .size-cell {
      font-size: 12.5px;
      color: var(--text-muted);
      white-space: nowrap;
    }

    /* Quality cell */
    .quality-cell {
      min-width: 135px;
      max-width: 175px;
    }

    .q-main {
      font-family: var(--font-mono);
      font-size: 11.5px;
      font-weight: 600;
      color: var(--text);
      white-space: nowrap;
    }

    .q-sub {
      margin-top: 3px;
      display: flex;
      flex-wrap: wrap;
      gap: 3px;
    }

    .q-chip {
      font-family: var(--font-mono);
      font-size: 10px;
      padding: 1px 4px;
      border-radius: 3px;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      color: var(--text-muted);
      white-space: nowrap;
    }

    .q-chip-edition {
      background: var(--star-bg);
      border-color: transparent;
      color: var(--star);
      font-weight: 600;
    }

    .genre-list {
      display: flex;
      flex-wrap: wrap;
      gap: 4px;
      max-width: 165px;
    }

    .chip {
      display: inline-block;
      font-size: 11px;
      padding: 2px 6px;
      border-radius: 4px;
      background: var(--chip-bg);
      color: var(--chip-fg);
      white-space: nowrap;
    }

    .plot-col {
      min-width: 240px;
      max-width: 390px;
    }

    .plot-text {
      margin: 0;
      font-size: 12.5px;
      line-height: 1.45;
      color: var(--text-muted);
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }

    .seasons-inline {
      display: flex;
      flex-wrap: wrap;
      gap: 4px;
      margin-bottom: 4px;
    }

    .season-pill {
      display: inline-flex;
      align-items: center;
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 500;
      padding: 1px 5px;
      border-radius: 4px;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      color: var(--text);
      white-space: nowrap;
    }

    .season-pill-total {
      background: var(--series-bg);
      border-color: transparent;
      color: var(--series-fg);
      font-family: var(--font-sans);
      font-weight: 600;
    }

    .empty-state {
      padding: 48px 24px;
      text-align: center;
      color: var(--text-faint);
      font-size: 13.5px;
    }

    /* Responsive stacked card layout on narrow containers */
    @container (width < 760px) {
      table, thead, tbody, tr, th, td {
        display: block;
      }
      thead { display: none; }
      tbody tr {
        padding: 14px;
        border-bottom: 1px solid var(--border);
      }
      tbody tr:last-child { border-bottom: 0; }
      tbody th, tbody td {
        border-bottom: 0;
        padding: 3px 0;
        max-width: none;
        min-width: 0;
      }
      tbody th { margin-bottom: 6px; }
      td.num { text-align: left; }
      td:nth-child(2)::before { content: var(--label-2) ": "; color: var(--text-faint); font-size: 11.5px; }
      td:nth-child(3)::before { content: var(--label-3) ": "; color: var(--text-faint); font-size: 11.5px; }
      td:nth-child(4)::before { content: var(--label-4) ": "; color: var(--text-faint); font-size: 11.5px; }
      td:nth-child(5)::before { content: var(--label-5) ": "; color: var(--text-faint); font-size: 11.5px; }
      td:nth-child(6)::before { content: var(--label-6) ": "; color: var(--text-faint); font-size: 11.5px; }
      td:nth-child(10)::before { content: var(--label-10) ": "; color: var(--text-faint); font-size: 11.5px; }
      td:nth-child(7), td:nth-child(8), td:nth-child(9) { margin-top: 6px; }
      .genre-list { max-width: none; }
    }

    /* Native Modal Dialog */
    dialog:modal {
      width: min(720px, calc(100vw - 24px));
      max-height: min(88vh, 860px);
      padding: 0;
      border: 1px solid var(--border-strong);
      border-radius: 12px;
      background: var(--surface);
      color: var(--text);
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.25);
      overflow: hidden;
      overscroll-behavior: contain;
    }

    dialog[open]:modal {
      display: flex;
      flex-direction: column;
    }

    dialog::backdrop {
      background: rgba(0, 0, 0, 0.45);
      backdrop-filter: blur(2px);
      overflow: hidden;
      overscroll-behavior: contain;
    }

    .dialog-inner {
      flex: 1 1 auto;
      min-height: 0;
      padding: 22px 24px 24px;
      overflow-y: auto;
      overscroll-behavior: contain;
    }

    .dialog-header {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 16px;
      margin-bottom: 14px;
    }

    .dialog-title {
      margin: 0;
      font-size: 20px;
      font-weight: 650;
      letter-spacing: -0.02em;
      line-height: 1.25;
    }

    .dialog-meta {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 7px;
      margin-top: 6px;
      font-size: 12.5px;
      color: var(--text-muted);
    }

    .dialog-close {
      flex-shrink: 0;
      width: 30px;
      height: 30px;
      border: 1px solid var(--border);
      border-radius: 6px;
      background: var(--surface-subtle);
      color: var(--text-muted);
      font-size: 16px;
      line-height: 1;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }
    .dialog-close:hover {
      color: var(--text);
      border-color: var(--border-strong);
    }

    .dialog-rating-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 12px;
      padding: 12px 14px;
      border-radius: 8px;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      margin-bottom: 14px;
    }

    .dialog-rating-big {
      font-size: 22px;
      font-weight: 700;
      color: var(--star);
      font-variant-numeric: tabular-nums;
      line-height: 1;
    }

    .dialog-rating-sub {
      font-size: 12.5px;
      color: var(--text-muted);
      font-variant-numeric: tabular-nums;
    }

    .imdb-link {
      margin-left: auto;
      font-size: 12.5px;
      font-weight: 500;
      color: var(--text);
      text-decoration: none;
      padding: 5px 10px;
      border-radius: 5px;
      border: 1px solid var(--border-strong);
      background: var(--surface);
    }
    .imdb-link:hover { background: var(--surface-hover); }

    .status-bar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
      margin-bottom: 16px;
    }

    .status-bar-label {
      font-size: 11px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--text-faint);
      margin-right: 4px;
    }

    .status-pill-btn {
      font-family: inherit;
      font-size: 12px;
      font-weight: 500;
      padding: 4px 10px;
      border-radius: 999px;
      border: 1px solid var(--border-strong);
      background: var(--surface);
      color: var(--text-muted);
      cursor: pointer;
    }
    .status-pill-btn[aria-pressed="true"] {
      background: var(--accent);
      color: var(--accent-fg);
      border-color: var(--accent);
    }

    .dialog-section {
      margin-top: 16px;
    }

    .dialog-section h2 {
      margin: 0 0 6px;
      font-size: 11px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--text-faint);
    }

    .dialog-plot {
      margin: 0;
      font-size: 14px;
      line-height: 1.6;
      color: var(--text);
    }

    .season-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 12.5px;
      border: 1px solid var(--border);
      border-radius: 6px;
      overflow: hidden;
    }

    .season-table th,
    .season-table td {
      padding: 8px 10px;
      border-bottom: 1px solid var(--border);
      text-align: left;
      font-variant-numeric: tabular-nums;
    }
    .season-table tr:last-child td { border-bottom: 0; }
    .season-table th {
      background: var(--surface-subtle);
      font-size: 11px;
      color: var(--text-muted);
    }

    .missing-tag {
      display: inline-block;
      margin-left: 6px;
      font-size: 11px;
      padding: 0 5px;
      border-radius: 4px;
      background: var(--warn-bg);
      color: var(--warn-fg);
      font-family: var(--font-mono);
    }

    .path-row {
      display: flex;
      gap: 6px;
      align-items: stretch;
    }

    .mono-path {
      flex: 1;
      font-family: var(--font-mono);
      font-size: 11.5px;
      color: var(--text-muted);
      background: var(--surface-subtle);
      padding: 8px 10px;
      border-radius: 6px;
      word-break: break-word;
      border: 1px solid var(--border);
    }

    .warn-note {
      margin-top: 8px;
      padding: 7px 10px;
      border-radius: 6px;
      background: var(--warn-bg);
      color: var(--warn-fg);
      font-size: 12px;
    }

    .kv-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
      gap: 10px;
      margin-top: 10px;
      font-size: 12.5px;
    }

    .kv-item strong {
      display: block;
      font-size: 10.5px;
      color: var(--text-faint);
      font-weight: 500;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }

    .quality-box {
      padding: 12px 14px;
      border-radius: 8px;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
    }

    .footer {
      margin-top: 20px;
      text-align: center;
      font-size: 11.5px;
      color: var(--text-faint);
    }
  </style>
</head>
<body>
  <div class="app">
    <header class="header">
      <div class="brand">
        <h1>Film Library</h1>
        <div class="brand-meta" id="brand-meta">Offline snapshot</div>
      </div>
      <div class="header-right">
        <div class="stats" id="header-stats"></div>
        <div class="header-actions">
          <button type="button" class="icon-btn icon-btn-primary" id="random-pick" title="Pick a random title from current list">Pick</button>
          <button type="button" class="icon-btn" id="open-stats" title="Library insights and statistics">Stats</button>
          <button type="button" class="icon-btn" id="export-csv" title="Export filtered rows to CSV">CSV</button>
          <button type="button" class="icon-btn" id="backup-status" title="Download watch status backup JSON">Backup</button>
          <button type="button" class="icon-btn" id="restore-status" title="Restore watch status backup JSON">Restore</button>
          <input type="file" id="restore-input" accept="application/json" hidden>
          <button type="button" class="icon-btn" id="theme-toggle" title="Toggle light / dark theme">Theme</button>
        </div>
      </div>
    </header>

    <div class="controls">
      <div class="tabs" role="group" aria-label="Content type">
        <button type="button" class="tab-btn" data-filter-type="all" aria-pressed="true">
          All <span class="tab-count" id="count-all">0</span>
        </button>
        <button type="button" class="tab-btn" data-filter-type="movie" aria-pressed="false">
          Movies <span class="tab-count" id="count-movie">0</span>
        </button>
        <button type="button" class="tab-btn" data-filter-type="series" aria-pressed="false">
          Series <span class="tab-count" id="count-series">0</span>
        </button>
      </div>

      <div class="tabs" role="group" aria-label="View mode">
        <button type="button" class="tab-btn" data-view-mode="table" aria-pressed="true">Table</button>
        <button type="button" class="tab-btn" data-view-mode="grid" aria-pressed="false">Grid</button>
      </div>

      <div class="search-wrap">
        <svg class="search-icon" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
          <circle cx="11" cy="11" r="8"></circle>
          <path d="m21 21-4.3-4.3"></path>
        </svg>
        <input type="search" id="search-input" class="search-input" placeholder="Search title, plot, genre, director, quality…" aria-label="Search catalog">
      </div>

      <select id="genre-filter" class="select-input" aria-label="Filter by genre">
        <option value="">All genres</option>
      </select>

      <select id="rating-filter" class="select-input" aria-label="Minimum IMDb rating">
        <option value="0">Any rating</option>
        <option value="9">IMDb 9.0+</option>
        <option value="8.5">IMDb 8.5+</option>
        <option value="8">IMDb 8.0+</option>
        <option value="7.5">IMDb 7.5+</option>
        <option value="7">IMDb 7.0+</option>
        <option value="6">IMDb 6.0+</option>
      </select>

      <select id="year-filter" class="select-input" aria-label="Filter by year or decade">
        <option value="">All years</option>
        <option value="2025-2026">2025–2026</option>
        <option value="2020s">2020s</option>
        <option value="2010s">2010s</option>
        <option value="2000s">2000s</option>
        <option value="1990s">1990s</option>
        <option value="classic">Classic (&lt;1990)</option>
      </select>

      <select id="quality-filter" class="select-input" aria-label="Filter by quality or release">
        <option value="">All qualities</option>
        <option value="bluray">BluRay</option>
        <option value="web-dl">WEB-DL</option>
        <option value="webrip">WEBRip</option>
        <option value="edition">Extended / Remastered / IMAX</option>
        <option value="x265">x265 / HEVC</option>
        <option value="10bit">10bit</option>
        <option value="softsub">SoftSub</option>
        <option value="dubbed">Farsi Dubbed</option>
        <option value="complete">Complete Series</option>
        <option value="incomplete">Incomplete Series</option>
        <option value="awards">Oscar / Emmy Winners</option>
        <option value="top250">IMDb Top 250</option>
        <option value="duplicates">Has duplicates</option>
      </select>

      <select id="status-filter" class="select-input" aria-label="Filter by watch status">
        <option value="">All statuses</option>
        <option value="watched">Watched</option>
        <option value="watching">Watching</option>
        <option value="towatch">To Watch</option>
        <option value="unwatched">Unwatched</option>
      </select>
    </div>

    <div class="result-bar">
      <div>
        <span id="visible-summary">Showing 0 titles</span>
        <span id="watched-summary" style="margin-left:10px"></span>
      </div>
      <div style="display:flex;align-items:center;gap:12px">
        <span class="result-hint">Press / to search · Click dot to cycle watch status</span>
        <button type="button" class="clear-btn" id="clear-filters" hidden>Reset filters</button>
      </div>
    </div>

    <div class="sr-only" role="status" aria-live="polite" id="live-status"></div>

    <div class="table-wrapper" id="table-wrapper" role="region" aria-labelledby="catalog-caption" tabindex="0">
      <table id="catalog-table">
        <caption id="catalog-caption">Offline movie and TV series dataset</caption>
        <thead>
          <tr>
            <th scope="col" data-type="text" aria-sort="ascending">
              <button type="button" commandfor="catalog-table" command="--sort" aria-description="Sortable">
                Title <span class="sort-icon" aria-hidden="true"></span>
              </button>
            </th>
            <th scope="col" class="num" data-type="number">
              <button type="button" commandfor="catalog-table" command="--sort" aria-description="Sortable">
                Year <span class="sort-icon" aria-hidden="true"></span>
              </button>
            </th>
            <th scope="col" class="num" data-type="number">
              <button type="button" commandfor="catalog-table" command="--sort" aria-description="Sortable">
                IMDb <span class="sort-icon" aria-hidden="true"></span>
              </button>
            </th>
            <th scope="col" class="num" data-type="number">
              <button type="button" commandfor="catalog-table" command="--sort" aria-description="Sortable">
                Votes <span class="sort-icon" aria-hidden="true"></span>
              </button>
            </th>
            <th scope="col" class="num" data-type="number" title="Rotten Tomatoes Tomatometer">
              <button type="button" commandfor="catalog-table" command="--sort" aria-description="Sortable">
                RT <span class="sort-icon" aria-hidden="true"></span>
              </button>
            </th>
            <th scope="col" class="num" data-type="number" title="Metacritic Metascore">
              <button type="button" commandfor="catalog-table" command="--sort" aria-description="Sortable">
                MC <span class="sort-icon" aria-hidden="true"></span>
              </button>
            </th>
            <th scope="col" data-type="text">
              <button type="button" commandfor="catalog-table" command="--sort" aria-description="Sortable">
                Quality <span class="sort-icon" aria-hidden="true"></span>
              </button>
            </th>
            <th scope="col" data-type="text">
              <button type="button" commandfor="catalog-table" command="--sort" aria-description="Sortable">
                Genres <span class="sort-icon" aria-hidden="true"></span>
              </button>
            </th>
            <th scope="col">Plot / Seasons</th>
            <th scope="col" class="num" data-type="number">
              <button type="button" commandfor="catalog-table" command="--sort" aria-description="Sortable">
                Size <span class="sort-icon" aria-hidden="true"></span>
              </button>
            </th>
          </tr>
        </thead>
        <tbody id="catalog-tbody"></tbody>
      </table>
      <div class="empty-state" id="empty-state" hidden>No titles match the current search or filters.</div>
    </div>

    <div class="grid-view" id="grid-view" hidden></div>
    <div class="empty-state" id="grid-empty-state" hidden>No titles match the current search or filters.</div>

    <footer class="footer">
      Click any title for full IMDb plot summary, release quality details, and exact episode breakdown. Watch status is saved locally in this browser.
    </footer>
  </div>

  <dialog id="detail-dialog" closedby="any" aria-labelledby="dialog-title">
    <div class="dialog-inner" id="dialog-body"></div>
  </dialog>

  <dialog id="stats-dialog" closedby="any" aria-labelledby="stats-dialog-title">
    <div class="dialog-inner" id="stats-body"></div>
  </dialog>

  <script id="catalog-data" type="application/json">__CATALOG_JSON__</script>
  <script>
    (() => {
      const STORAGE_KEY = "film-catalog-watch-status-v1";
      const VIEW_KEY = "film-catalog-view-mode-v1";
      const DATA = JSON.parse(document.getElementById("catalog-data").textContent);
      const ITEMS = [...DATA.movies, ...DATA.series];
      const ITEM_BY_KEY = new Map();

      let watchStatus = {};
      try {
        watchStatus = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}") || {};
      } catch {
        watchStatus = {};
      }

      const STATUS_LABELS = {
        watched: "Watched",
        watching: "Watching",
        towatch: "To Watch",
      };
      const STATUS_CYCLE = ["", "towatch", "watching", "watched"];

      ITEMS.forEach((item, idx) => {
        item._key = String(idx);
        const q = item.quality || {};
        item._search = [
          item.title,
          item.folderName,
          item.plot,
          (item.genres || []).join(" "),
          (item.director || []).join(" "),
          (item.writer || []).join(" "),
          (item.cast || []).join(" "),
          item.awards || "",
          item.collection || "",
          item.country || "",
          item.seasonsSummary || "",
          item.filename || "",
          q.qualityLabel || "",
          q.codec || "",
          q.bitDepth || "",
          q.group || "",
          q.subs || "",
          (q.editions || []).join(" "),
        ].join(" ").toLowerCase();
        ITEM_BY_KEY.set(item._key, item);
      });

      const table = document.getElementById("catalog-table");
      const tableWrapper = document.getElementById("table-wrapper");
      const gridView = document.getElementById("grid-view");
      const gridEmptyEl = document.getElementById("grid-empty-state");
      const tbody = document.getElementById("catalog-tbody");
      const statusEl = document.getElementById("live-status");
      const emptyEl = document.getElementById("empty-state");
      const visibleSummaryEl = document.getElementById("visible-summary");
      const watchedSummaryEl = document.getElementById("watched-summary");
      const clearBtn = document.getElementById("clear-filters");
      const searchInput = document.getElementById("search-input");
      const genreSelect = document.getElementById("genre-filter");
      const ratingSelect = document.getElementById("rating-filter");
      const yearSelect = document.getElementById("year-filter");
      const qualitySelect = document.getElementById("quality-filter");
      const statusSelect = document.getElementById("status-filter");
      const dialog = document.getElementById("detail-dialog");
      const dialogBody = document.getElementById("dialog-body");
      const statsDialog = document.getElementById("stats-dialog");
      const statsBody = document.getElementById("stats-body");
      const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: "base" });

      let activeType = "all";
      let activeCollection = "";
      let viewMode = localStorage.getItem(VIEW_KEY) === "grid" ? "grid" : "table";
      const rowsByKey = new Map();
      const cardsByKey = new Map();

      function esc(str) {
        return String(str ?? "")
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;")
          .replace(/'/g, "&#39;");
      }

      function saveWatchStatus() {
        try {
          localStorage.setItem(STORAGE_KEY, JSON.stringify(watchStatus));
        } catch {}
      }

      function getStatus(item) {
        return watchStatus[item.id] || "";
      }

      function formatVotes(v) {
        if (v == null || Number.isNaN(v)) return "—";
        if (v >= 1_000_000) return (v / 1_000_000).toFixed(1).replace(/\.0$/, "") + "M";
        if (v >= 1_000) return (v / 1_000).toFixed(v >= 100_000 ? 0 : 1).replace(/\.0$/, "") + "K";
        return String(v);
      }

      function exactVotes(v) {
        if (v == null || Number.isNaN(v)) return "No votes yet";
        return Number(v).toLocaleString("en-US") + " votes";
      }

      function findMissingEpisodes(eps) {
        if (!eps || eps.length === 0) return [];
        const maxEp = Math.max(...eps);
        const set = new Set(eps);
        const missing = [];
        for (let i = 1; i <= maxEp; i++) {
          if (!set.has(i)) missing.push(i);
        }
        return missing;
      }

      function updateHeaderStats() {
        const watchedCount = ITEMS.filter((it) => getStatus(it) === "watched").length;
        const watchingCount = ITEMS.filter((it) => getStatus(it) === "watching").length;
        const towatchCount = ITEMS.filter((it) => getStatus(it) === "towatch").length;
        document.getElementById("header-stats").innerHTML = `
          <div class="stat"><span class="stat-value">${DATA.stats.movieCount}</span><span class="stat-label">Movies</span></div>
          <div class="stat"><span class="stat-value">${DATA.stats.seriesCount}</span><span class="stat-label">Series</span></div>
          <div class="stat"><span class="stat-value">${DATA.stats.totalEpisodes.toLocaleString("en-US")}</span><span class="stat-label">Episodes</span></div>
          <div class="stat"><span class="stat-value">${esc(DATA.stats.totalSizeLabel)}</span><span class="stat-label">On Disk</span></div>
          <div class="stat"><span class="stat-value">${watchedCount}</span><span class="stat-label">Watched</span></div>
        `;
        const parts = [];
        if (watchedCount) parts.push(`${watchedCount} watched`);
        if (watchingCount) parts.push(`${watchingCount} watching`);
        if (towatchCount) parts.push(`${towatchCount} to watch`);
        watchedSummaryEl.textContent = parts.length ? `· ${parts.join(" · ")}` : "";
      }

      // Header metadata
      const genDate = (DATA.generatedAt || "").replace("T", " ").slice(0, 16);
      document.getElementById("brand-meta").textContent = `${DATA.sourcePath} · Updated ${genDate}`;
      document.getElementById("count-all").textContent = ITEMS.length;
      document.getElementById("count-movie").textContent = DATA.movies.length;
      document.getElementById("count-series").textContent = DATA.series.length;

      // Populate genre filter
      const genreSet = new Set();
      ITEMS.forEach((it) => (it.genres || []).forEach((g) => genreSet.add(g)));
      [...genreSet].sort().forEach((g) => {
        const opt = document.createElement("option");
        opt.value = g;
        opt.textContent = g;
        genreSelect.appendChild(opt);
      });

      // Count collections for detail & stats modals
      const colMap = new Map();
      ITEMS.forEach((it) => {
        if (it.collection) colMap.set(it.collection, (colMap.get(it.collection) || 0) + 1);
      });

      function updateRowStatusUI(item) {
        const tr = rowsByKey.get(item._key);
        const st = getStatus(item);
        const dotTitle = st ? `Status: ${STATUS_LABELS[st]} (click to change)` : "Mark status (click to cycle)";
        if (tr) {
          const dot = tr.querySelector(".status-dot-btn");
          dot.dataset.status = st;
          dot.title = dotTitle;
          dot.setAttribute("aria-label", dotTitle);
          const tagSlot = tr.querySelector(".status-tag-slot");
          tagSlot.innerHTML = st && STATUS_LABELS[st]
            ? `<span class="status-tag status-tag-${st}">${STATUS_LABELS[st]}</span>`
            : "";
        }
        const card = cardsByKey.get(item._key);
        if (card) {
          const cDot = card.querySelector(".status-dot-btn");
          cDot.dataset.status = st;
          cDot.title = dotTitle;
          cDot.setAttribute("aria-label", dotTitle);
        }
      }

      function titleInitials(title) {
        return String(title || "?")
          .replace(/^(the|a|an)\s+/i, "")
          .trim()
          .split(/\s+/)
          .slice(0, 2)
          .map((w) => w[0] || "")
          .join("")
          .toUpperCase() || "?";
      }

      function posterMarkup(item, cls, fallbackCls) {
        const init = esc(titleInitials(item.title));
        if (!item.poster) {
          return `<div class="${fallbackCls}" aria-hidden="true">${init}</div>`;
        }
        return `<img class="${cls}" src="${esc(item.poster)}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" data-fallback-cls="${fallbackCls}" data-initials="${init}">`;
      }

      // Build table rows and grid cards once
      const frag = document.createDocumentFragment();
      const gridFrag = document.createDocumentFragment();
      ITEMS.forEach((item) => {
        const tr = document.createElement("tr");
        tr.dataset.key = item._key;
        tr.dataset.type = item.type;

        const isSeries = item.type === "series";
        const typeBadge = `<span class="type-badge ${isSeries ? "type-series" : "type-movie"}">${isSeries ? "Series" : "Movie"}</span>`;
        const collectionBadge = item.collection ? `<span>· ${esc(item.collection)}</span>` : "";
        const runtimeSpan = item.runtime ? `<span>· ${esc(item.runtime)}</span>` : "";
        const hasDup = (item.duplicatePaths && item.duplicatePaths.length > 0) || item.duplicateFiles > 0;
        const dupBadge = hasDup ? `<span class="dup-dot" title="Duplicate files detected on drive">DUP</span>` : "";
        const top250Badge = item.top250Rank
          ? `<span class="top250-badge" title="IMDb Top 250 ${isSeries ? "TV Shows" : "Movies"} #${item.top250Rank}">Top #${item.top250Rank}</span>`
          : "";

        const ratingHtml = item.rating != null
          ? `<span class="rating-pill">★ ${item.rating.toFixed(1)}</span>`
          : `<span class="rating-empty">—</span>`;

        const rtHtml = item.rtScore != null
          ? `<span class="rt-pill ${item.rtScore >= 60 ? "rt-fresh" : "rt-rotten"}" title="Rotten Tomatoes Tomatometer: ${item.rtScore}%">${item.rtScore}%</span>`
          : `<span class="rating-empty">—</span>`;

        const mcCls = item.mcScore >= 61 ? "mc-high" : item.mcScore >= 40 ? "mc-mid" : "mc-low";
        const mcHtml = item.mcScore != null
          ? `<span class="mc-pill ${mcCls}" title="Metacritic Metascore: ${item.mcScore}/100">${item.mcScore}</span>`
          : `<span class="rating-empty">—</span>`;

        const q = item.quality || {};
        const qChips = [];
        if (q.editions && q.editions.length) {
          q.editions.forEach((ed) => qChips.push(`<span class="q-chip q-chip-edition">${esc(ed)}</span>`));
        }
        if (q.codec) qChips.push(`<span class="q-chip">${esc(q.codec)}</span>`);
        if (q.bitDepth) qChips.push(`<span class="q-chip">${esc(q.bitDepth)}</span>`);
        if (q.group) qChips.push(`<span class="q-chip">${esc(q.group)}</span>`);
        const qualityHtml = q.qualityLabel
          ? `<div class="q-main">${esc(q.qualityLabel)}</div>${qChips.length ? `<div class="q-sub">${qChips.join("")}</div>` : ""}`
          : `<span class="rating-empty">—</span>`;

        const genres = item.genres || [];
        const genresHtml = genres.length
          ? `<div class="genre-list">${genres.slice(0, 3).map((g) => `<span class="chip">${esc(g)}</span>`).join("")}</div>`
          : `<span class="rating-empty">—</span>`;

        let plotColHtml = "";
        if (isSeries) {
          const pills = (item.seasons || []).map(
            (s) => `<span class="season-pill" title="Episodes ${esc(s.range)}">S${String(s.season).padStart(2, "0")}: ${s.count}</span>`
          ).join("");
          const totalLabel = item.isComplete === true
            ? `${item.seasonCount}S · ${item.episodeCount} ep ✓`
            : item.isComplete === false && item.officialEpisodeCount
              ? `${item.seasonCount}/${item.officialSeasonCount}S · ${item.episodeCount}/${item.officialEpisodeCount} ep`
              : `${item.seasonCount}S · ${item.episodeCount} ep`;
          const totalClass = item.isComplete === false ? "season-pill dup-dot" : "season-pill season-pill-total";
          const totalPill = `<span class="${totalClass}" title="${item.isComplete === true ? "All official episodes present" : item.isComplete === false ? "Missing seasons or episodes on drive" : ""}">${totalLabel}</span>`;
          const plotPreview = item.plot ? `<p class="plot-text">${esc(item.plot)}</p>` : "";
          plotColHtml = `<div class="seasons-inline">${totalPill}${pills}</div>${plotPreview}`;
        } else {
          plotColHtml = item.plot
            ? `<p class="plot-text">${esc(item.plot)}</p>`
            : `<span class="rating-empty">No summary available</span>`;
        }

        const yearVal = item.year ?? -1;
        const yearDisp = item.releaseInfo && isSeries ? item.releaseInfo : (item.year ?? "—");
        const ratingVal = item.rating ?? -1;
        const votesVal = item.votes ?? -1;

        tr.innerHTML = `
          <th scope="row" class="col-title" data-value="${esc(item.title)}">
            <div class="title-cell-wrap">
              ${posterMarkup(item, "poster-thumb", "poster-fallback")}
              <div class="title-cell-content">
                <div class="title-row">
                  <button type="button" class="status-dot-btn" data-cycle-status="${item._key}" data-status=""></button>
                  <button type="button" class="title-trigger" data-open="${item._key}">${esc(item.title)}</button>
                </div>
                <div class="title-sub">${typeBadge}${top250Badge}<span class="status-tag-slot"></span>${dupBadge}${collectionBadge}${runtimeSpan}</div>
              </div>
            </div>
          </th>
          <td class="num year-cell" data-value="${yearVal}">${esc(yearDisp)}</td>
          <td class="num" data-value="${ratingVal}">${ratingHtml}</td>
          <td class="num votes-cell" data-value="${votesVal}" title="${esc(exactVotes(item.votes))}">${formatVotes(item.votes)}</td>
          <td class="num" data-value="${item.rtScore ?? -1}">${rtHtml}</td>
          <td class="num" data-value="${item.mcScore ?? -1}">${mcHtml}</td>
          <td class="quality-cell" data-value="${esc(q.qualityLabel || "")}">${qualityHtml}</td>
          <td data-value="${esc(genres.join(", "))}">${genresHtml}</td>
          <td class="plot-col">${plotColHtml}</td>
          <td class="num size-cell" data-value="${item.sizeBytes || 0}">${esc(item.sizeLabel)}</td>
        `;

        rowsByKey.set(item._key, tr);
        frag.appendChild(tr);

        const card = document.createElement("article");
        card.className = "grid-card";
        card.dataset.key = item._key;
        card.innerHTML = `
          <div class="grid-poster-wrap">
            ${posterMarkup(item, "grid-poster", "grid-poster-fallback")}
            ${item.rating != null ? `<span class="grid-rating-overlay">★ ${item.rating.toFixed(1)}</span>` : ""}
            ${item.top250Rank ? `<span class="grid-top250-overlay" title="IMDb Top 250 ${isSeries ? "TV" : "Movies"} #${item.top250Rank}">Top #${item.top250Rank}</span>` : ""}
            <button type="button" class="status-dot-btn grid-status-overlay" data-cycle-status="${item._key}" data-status=""></button>
          </div>
          <div class="grid-body">
            <div class="grid-title">${esc(item.title)}</div>
            <div class="grid-meta">
              <span>${esc(item.year ?? "—")} · ${isSeries ? `${item.seasonCount}S` : "Movie"}</span>
              <span>${item.rtScore != null ? `${item.rtScore}%` : ""}${item.rtScore != null && item.mcScore != null ? " · " : ""}${item.mcScore != null ? `MC ${item.mcScore}` : ""}</span>
            </div>
          </div>
        `;
        cardsByKey.set(item._key, card);
        gridFrag.appendChild(card);
        updateRowStatusUI(item);
      });
      tbody.appendChild(frag);
      gridView.appendChild(gridFrag);
      updateHeaderStats();

      function applyViewMode(mode) {
        viewMode = mode === "grid" ? "grid" : "table";
        localStorage.setItem(VIEW_KEY, viewMode);
        document.querySelectorAll("[data-view-mode]").forEach((b) => {
          b.setAttribute("aria-pressed", String(b.dataset.viewMode === viewMode));
        });
        tableWrapper.hidden = viewMode !== "table";
        gridView.hidden = viewMode !== "grid";
        applyFilters();
      }

      document.querySelectorAll("[data-view-mode]").forEach((btn) => {
        btn.addEventListener("click", () => applyViewMode(btn.dataset.viewMode));
      });

      document.addEventListener("error", (e) => {
        const img = e.target;
        if (img.tagName !== "IMG" || !img.dataset.fallbackCls) return;
        const div = document.createElement("div");
        div.className = img.dataset.fallbackCls;
        div.setAttribute("aria-hidden", "true");
        div.textContent = img.dataset.initials || "?";
        img.replaceWith(div);
      }, true);

      // Sorting (modern-web-guidance sortable-table pattern)
      function reorderRows(orderedRows) {
        const move = typeof tbody.moveBefore === "function"
          ? (row) => tbody.moveBefore(row, null)
          : (row) => tbody.appendChild(row);
        const moveCard = typeof gridView.moveBefore === "function"
          ? (el) => gridView.moveBefore(el, null)
          : (el) => gridView.appendChild(el);
        for (const row of orderedRows) {
          move(row);
          const card = cardsByKey.get(row.dataset.key);
          if (card) moveCard(card);
        }
      }

      function sortBy(button, forcedDirection) {
        const th = button.closest("th");
        const current = th.getAttribute("aria-sort");
        const direction = forcedDirection || (current === "ascending" ? "descending" : "ascending");

        for (const header of table.tHead.rows[0].cells) {
          header.removeAttribute("aria-sort");
        }
        th.setAttribute("aria-sort", direction);

        const colIdx = th.cellIndex;
        const type = th.dataset.type || "text";
        const factor = direction === "ascending" ? 1 : -1;

        const rows = [...tbody.rows];
        const keyed = rows.map((row) => {
          const cell = row.cells[colIdx];
          const raw = cell.dataset.value ?? cell.textContent.trim();
          return { row, val: type === "number" ? Number(raw) : raw };
        });

        keyed.sort((a, b) => {
          if (type === "number") {
            const aMissing = a.val < 0;
            const bMissing = b.val < 0;
            if (aMissing && !bMissing) return 1;
            if (!aMissing && bMissing) return -1;
            return factor * (a.val - b.val);
          }
          return factor * collator.compare(a.val, b.val);
        });

        reorderRows(keyed.map((k) => k.row));
        statusEl.textContent = `Sorted by ${button.textContent.trim()}, ${direction}, ${rows.length} rows`;
      }

      table.addEventListener("command", (event) => {
        if (event.command === "--sort") sortBy(event.source);
      });

      if (!("commandForElement" in HTMLButtonElement.prototype)) {
        for (const button of table.tHead.querySelectorAll('button[command="--sort"]')) {
          button.addEventListener("click", () => sortBy(button));
        }
      }

      function matchYearFilter(item, yf) {
        if (!yf) return true;
        const y = item.year;
        if (!y) return false;
        if (yf === "2025-2026") return y >= 2025;
        if (yf === "2020s") return y >= 2020 && y <= 2029;
        if (yf === "2010s") return y >= 2010 && y <= 2019;
        if (yf === "2000s") return y >= 2000 && y <= 2009;
        if (yf === "1990s") return y >= 1990 && y <= 1999;
        if (yf === "classic") return y < 1990;
        return true;
      }

      function matchQualityFilter(item, qf) {
        if (!qf) return true;
        const q = item.quality || {};
        const src = (q.source || "").toLowerCase();
        const eds = (q.editions || []).map((e) => e.toLowerCase());
        if (qf === "bluray") return src === "bluray";
        if (qf === "web-dl") return src === "web-dl";
        if (qf === "webrip") return src === "webrip";
        if (qf === "edition") return eds.some((e) => /extended|remastered|imax|director|unrated|criterion|open matte/.test(e));
        if (qf === "x265") return (q.codec || "").toLowerCase() === "x265";
        if (qf === "10bit") return (q.bitDepth || "").toLowerCase() === "10bit";
        if (qf === "softsub") return (q.subs || "").toLowerCase() === "softsub";
        if (qf === "dubbed") return eds.some((e) => e.includes("dubbed"));
        if (qf === "complete") return item.type === "series" && item.isComplete === true;
        if (qf === "incomplete") return item.type === "series" && item.isComplete === false;
        if (qf === "awards") return /won\s+\d+\s+(oscar|primetime emmy|emmy|golden globe)/i.test(item.awards || "");
        if (qf === "top250") return item.top250Rank != null;
        if (qf === "duplicates") return (item.duplicatePaths && item.duplicatePaths.length > 0) || item.duplicateFiles > 0;
        return true;
      }

      // Filtering
      function applyFilters() {
        const q = searchInput.value.trim().toLowerCase();
        const genre = genreSelect.value;
        const minRating = Number(ratingSelect.value) || 0;
        const yf = yearSelect.value;
        const qf = qualitySelect.value;
        const cf = activeCollection;
        const sf = statusSelect.value;
        let visible = 0;

        for (const item of ITEMS) {
          const tr = rowsByKey.get(item._key);
          const card = cardsByKey.get(item._key);
          const matchType = activeType === "all" || item.type === activeType;
          const matchGenre = !genre || (item.genres || []).includes(genre);
          const matchRating = minRating === 0 || (item.rating != null && item.rating >= minRating);
          const matchQuery = !q || item._search.includes(q);
          const matchYear = matchYearFilter(item, yf);
          const matchQuality = matchQualityFilter(item, qf);
          const matchCol = !cf || item.collection === cf;
          const st = getStatus(item);
          const matchStatus = !sf || (sf === "unwatched" ? !st : st === sf);
          const show = matchType && matchGenre && matchRating && matchQuery && matchYear && matchQuality && matchCol && matchStatus;
          tr.hidden = !show;
          if (card) card.hidden = !show;
          if (show) visible++;
        }

        const hasFilter = activeType !== "all" || Boolean(q) || Boolean(genre) || minRating > 0 || Boolean(yf) || Boolean(qf) || Boolean(cf) || Boolean(sf);
        clearBtn.hidden = !hasFilter;
        emptyEl.hidden = viewMode !== "table" || visible > 0;
        gridEmptyEl.hidden = viewMode !== "grid" || visible > 0;
        const colSuffix = cf ? ` in ${cf}` : "";
        visibleSummaryEl.textContent = visible === ITEMS.length
          ? `Showing all ${visible} titles`
          : `Showing ${visible} of ${ITEMS.length} titles${colSuffix}`;
        statusEl.textContent = `${visible} titles shown`;
      }

      document.querySelectorAll(".tab-btn[data-filter-type]").forEach((btn) => {
        btn.addEventListener("click", () => {
          activeType = btn.dataset.filterType;
          document.querySelectorAll(".tab-btn[data-filter-type]").forEach((b) => {
            b.setAttribute("aria-pressed", String(b === btn));
          });
          applyFilters();
        });
      });

      [searchInput, genreSelect, ratingSelect, yearSelect, qualitySelect, statusSelect].forEach((el) => {
        el.addEventListener(el === searchInput ? "input" : "change", applyFilters);
      });

      clearBtn.addEventListener("click", () => {
        activeType = "all";
        activeCollection = "";
        document.querySelectorAll(".tab-btn[data-filter-type]").forEach((b) => {
          b.setAttribute("aria-pressed", String(b.dataset.filterType === "all"));
        });
        searchInput.value = "";
        genreSelect.value = "";
        ratingSelect.value = "0";
        yearSelect.value = "";
        qualitySelect.value = "";
        statusSelect.value = "";
        applyFilters();
      });

      // Keyboard shortcut: / focuses search, Esc clears search if dialog closed
      document.addEventListener("keydown", (e) => {
        if (dialog.open) return;
        if (e.key === "/" && document.activeElement !== searchInput && !["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement.tagName)) {
          e.preventDefault();
          searchInput.focus();
          searchInput.select();
        } else if (e.key === "Escape" && document.activeElement === searchInput && searchInput.value) {
          searchInput.value = "";
          applyFilters();
        }
      });

      function findSimilarTitles(target) {
        const tGenres = new Set(target.genres || []);
        const tDir = new Set([...(target.director || []), ...(target.writer || [])].map((x) => x.toLowerCase()));
        return ITEMS
          .filter((it) => it._key !== target._key)
          .map((it) => {
            let score = 0;
            if (target.collection && it.collection === target.collection) score += 100;
            const iDir = [...(it.director || []), ...(it.writer || [])];
            iDir.forEach((d) => { if (tDir.has(d.toLowerCase())) score += 14; });
            (it.genres || []).forEach((g) => { if (tGenres.has(g)) score += 8; });
            if (it.type === target.type) score += 2;
            if (it.rating != null && target.rating != null) {
              score += Math.max(0, 3 - Math.abs(it.rating - target.rating));
            }
            return { item: it, score };
          })
          .filter((x) => x.score >= 10)
          .sort((a, b) => b.score - a.score || (b.item.rating || 0) - (a.item.rating || 0))
          .slice(0, 6)
          .map((x) => x.item);
      }

      // Detail Dialog
      function openDetail(item) {
        const isSeries = item.type === "series";
        const typeBadge = `<span class="type-badge ${isSeries ? "type-series" : "type-movie"}">${isSeries ? "Series" : "Movie"}</span>`;
        const metaParts = [typeBadge];
        if (item.releaseInfo) metaParts.push(`<span>${esc(item.releaseInfo)}</span>`);
        if (item.runtime) metaParts.push(`<span>· ${esc(item.runtime)}</span>`);
        if (item.country) metaParts.push(`<span>· ${esc(item.country)}</span>`);
        if (item.status) metaParts.push(`<span>· ${esc(item.status)}</span>`);

        const mcModalCls = item.mcScore >= 61 ? "mc-high" : item.mcScore >= 40 ? "mc-mid" : "mc-low";
        const ratingBlock = `
          <div class="dialog-rating-row">
            <div class="score-mini-group">
              <div class="score-chip-block">
                <span class="score-chip-label">IMDb</span>
                <div class="dialog-rating-big">${item.rating != null ? "★ " + item.rating.toFixed(1) : "—"}</div>
                <div class="dialog-rating-sub">${esc(exactVotes(item.votes))}${item.top250Rank ? ` · <strong style="color:var(--star)">Top #${item.top250Rank}</strong>` : ""}</div>
              </div>
              ${item.rtScore != null ? `
                <div class="score-chip-block">
                  <span class="score-chip-label">Rotten Tomatoes</span>
                  <span class="rt-pill ${item.rtScore >= 60 ? "rt-fresh" : "rt-rotten"}" style="font-size:15px;padding:4px 9px">${item.rtScore}%</span>
                </div>
              ` : ""}
              ${item.mcScore != null ? `
                <div class="score-chip-block">
                  <span class="score-chip-label">Metacritic</span>
                  <span class="mc-pill ${mcModalCls}" style="font-size:15px;padding:4px 9px">${item.mcScore}</span>
                </div>
              ` : ""}
            </div>
            <div class="score-links">
              ${item.imdbUrl ? `<a class="imdb-link" href="${esc(item.imdbUrl)}" target="_blank" rel="noopener noreferrer">IMDb ↗</a>` : ""}
              ${item.rtUrl ? `<a class="imdb-link" href="${esc(item.rtUrl)}" target="_blank" rel="noopener noreferrer">RT ↗</a>` : ""}
              ${item.mcUrl ? `<a class="imdb-link" href="${esc(item.mcUrl)}" target="_blank" rel="noopener noreferrer">MC ↗</a>` : ""}
            </div>
          </div>
        `;

        const currentStatus = getStatus(item);
        const statusBarHtml = `
          <div class="status-bar" role="group" aria-label="Watch status">
            <span class="status-bar-label">Status</span>
            ${[
              ["", "Unwatched"],
              ["towatch", "To Watch"],
              ["watching", "Watching"],
              ["watched", "Watched"],
            ].map(([val, lbl]) => `<button type="button" class="status-pill-btn" data-set-status="${val}" aria-pressed="${String(currentStatus === val)}">${lbl}</button>`).join("")}
          </div>
        `;

        const genresHtml = (item.genres || []).length
          ? `<div class="dialog-section"><h2>Genres</h2><div class="genre-list">${item.genres.map((g) => `<span class="chip">${esc(g)}</span>`).join("")}</div></div>`
          : "";

        const plotHtml = `
          <div class="dialog-section">
            <h2>IMDb Plot Summary</h2>
            <p class="dialog-plot">${item.plot ? esc(item.plot) : "No plot summary available."}</p>
          </div>
        `;

        const awardsHtml = item.awards
          ? `<div class="dialog-section"><h2>Awards</h2><div class="mono-path" style="font-family:var(--font-sans);color:var(--text)">${esc(item.awards)}</div></div>`
          : "";

        const crewItems = [];
        if ((item.director || []).length) crewItems.push(["Director", item.director.join(", ")]);
        if ((item.writer || []).length) crewItems.push([isSeries ? "Creator / Writer" : "Writer", item.writer.join(", ")]);
        if ((item.cast || []).length) crewItems.push(["Cast", item.cast.join(", ")]);
        if (item.released) crewItems.push(["Released", item.released]);
        const crewHtml = crewItems.length
          ? `<div class="dialog-section"><h2>Cast &amp; Crew</h2><div class="kv-grid" style="margin-top:0">${crewItems.map(([k, v]) => `<div class="kv-item"><strong>${esc(k)}</strong>${esc(v)}</div>`).join("")}</div></div>`
          : "";

        // Release / Quality section
        const q = item.quality || {};
        const qFields = [];
        if (q.resolution) qFields.push(["Resolution", q.resolution]);
        if (q.source) qFields.push(["Source", q.source]);
        if (q.codec) qFields.push(["Codec", q.codec]);
        if (q.bitDepth) qFields.push(["Bit Depth", q.bitDepth]);
        if (q.audio) qFields.push(["Audio", q.audio]);
        if (q.subs) qFields.push(["Subtitles", q.subs]);
        if (q.group) qFields.push(["Release Group", q.group]);
        if (q.container) qFields.push(["Container", q.container]);
        if (q.editions && q.editions.length) qFields.push(["Edition", q.editions.join(", ")]);

        const qualitySectionHtml = qFields.length
          ? `
            <div class="dialog-section">
              <h2>Release &amp; Quality Info${isSeries ? " (dominant)" : ""}</h2>
              <div class="quality-box">
                <div class="kv-grid" style="margin-top:0">
                  ${qFields.map(([k, v]) => `<div class="kv-item"><strong>${esc(k)}</strong>${esc(v)}</div>`).join("")}
                </div>
                ${item.filename ? `<div class="mono-path" style="margin-top:10px;background:var(--surface)">${esc(item.filename)}</div>` : ""}
              </div>
            </div>
          `
          : "";

        let seasonsHtml = "";
        if (isSeries) {
          const rows = (item.seasons || []).map((s) => {
            const missing = (s.missingEpisodes && s.missingEpisodes.length)
              ? s.missingEpisodes
              : findMissingEpisodes(s.episodes);
            const countText = s.officialCount != null
              ? `${s.count} / ${s.officialCount} ${s.complete ? "✓" : ""}`
              : `${s.count} episode${s.count === 1 ? "" : "s"}`;
            const missingHtml = missing.length
              ? `<span class="missing-tag" title="Missing episodes from official list">Missing: ${missing.slice(0, 12).join(", ")}${missing.length > 12 ? "…" : ""}</span>`
              : "";
            return `
              <tr>
                <td><strong>Season ${s.season}</strong></td>
                <td>${countText}</td>
                <td>Ep ${esc(s.range)}${missingHtml}</td>
              </tr>
            `;
          }).join("");

          const missingSeasonsHtml = (item.missingSeasons && item.missingSeasons.length)
            ? `<div class="warn-note"><strong>Missing seasons on drive:</strong> Season ${item.missingSeasons.join(", Season ")}</div>`
            : "";

          const specialsEntries = Object.entries(item.specials || {});
          const specialsHtml = specialsEntries.length
            ? `<div class="warn-note"><strong>Specials (E00):</strong> ${specialsEntries.map(([s, list]) => `${esc(s)}: ${list.length} file${list.length === 1 ? "" : "s"}`).join(" · ")}</div>`
            : "";

          const extrasHtml = (item.extras || []).length
            ? `<div class="warn-note"><strong>Extra video${item.extras.length === 1 ? "" : "s"}:</strong> ${item.extras.map(esc).join(", ")}</div>`
            : "";

          const dupHtml = item.duplicateFiles > 0
            ? `<div class="warn-note"><strong>Cleanup note:</strong> ${item.duplicateFiles} duplicate episode file${item.duplicateFiles === 1 ? "" : "s"} detected in this folder.</div>`
            : "";

          const compTitle = item.officialEpisodeCount
            ? `${item.seasonCount}/${item.officialSeasonCount} seasons · ${item.episodeCount}/${item.officialEpisodeCount} episodes${item.isComplete ? " ✓ Complete" : ""}`
            : `${item.seasonCount} seasons · ${item.episodeCount} episodes`;

          seasonsHtml = `
            <div class="dialog-section">
              <h2>Seasons &amp; Episodes on Drive (${compTitle})</h2>
              <table class="season-table">
                <thead><tr><th>Season</th><th>Count</th><th>Episodes Available</th></tr></thead>
                <tbody>${rows}</tbody>
              </table>
              ${missingSeasonsHtml}
              ${specialsHtml}
              ${extrasHtml}
              ${dupHtml}
            </div>
          `;
        }

        const dirHtml = (item.director || []).length
          ? `<div class="kv-item"><strong>Director</strong>${esc(item.director.join(", "))}</div>`
          : "";
        const colHtml = item.collection
          ? `<div class="kv-item"><strong>Collection</strong><button type="button" class="collection-link-btn" data-filter-col="${esc(item.collection)}">${esc(item.collection)} (${colMap.get(item.collection) || 0})</button></div>`
          : "";
        const dupMovieHtml = (item.duplicatePaths || []).length
          ? `<div class="warn-note"><strong>Duplicate copy also found at:</strong> ${item.duplicatePaths.map(esc).join(", ")}</div>`
          : "";
        const fullPath = item.path;

        const similar = findSimilarTitles(item);
        const similarHtml = similar.length
          ? `
            <div class="dialog-section">
              <h2>${item.collection ? "In Collection &amp; Similar on Your Drive" : "Similar on Your Drive"}</h2>
              <div class="similar-grid">
                ${similar.map((sim) => `
                  <button type="button" class="similar-card" data-open-sim="${sim._key}">
                    ${posterMarkup(sim, "similar-poster", "similar-poster-fallback")}
                    <div class="similar-info">
                      <div class="similar-title">${esc(sim.title)}</div>
                      <div class="similar-sub">${sim.rating != null ? "★ " + sim.rating.toFixed(1) : "—"} · ${esc(sim.year ?? "")}</div>
                    </div>
                  </button>
                `).join("")}
              </div>
            </div>
          `
          : "";

        dialogBody.innerHTML = `
          <div class="dialog-header">
            <div style="min-width:0;flex:1">
              <h1 class="dialog-title" id="dialog-title">${esc(item.title)}</h1>
              <div class="dialog-meta">${metaParts.join(" ")}</div>
            </div>
            <button type="button" class="dialog-close" id="dialog-close-btn" aria-label="Close details" autofocus>×</button>
          </div>
          <div class="dialog-top-hero">
            ${posterMarkup(item, "dialog-poster", "dialog-poster-fallback")}
            <div class="dialog-hero-main">
              ${ratingBlock}
              ${statusBarHtml}
            </div>
          </div>
          ${plotHtml}
          ${genresHtml}
          ${crewHtml}
          ${awardsHtml}
          ${qualitySectionHtml}
          ${seasonsHtml}
          <div class="dialog-section">
            <h2>Drive Details</h2>
            <div class="path-row">
              <div class="mono-path">${esc(fullPath)}</div>
              <button type="button" class="icon-btn" id="copy-path-btn" style="height:auto">Copy</button>
            </div>
            <div class="kv-grid">
              <div class="kv-item"><strong>Size on Disk</strong>${esc(item.sizeLabel)}</div>
              <div class="kv-item"><strong>Folder Name</strong>${esc(item.folderName)}</div>
              ${dirHtml}
              ${colHtml}
            </div>
            ${dupMovieHtml}
          </div>
          ${similarHtml}
        `;

        document.getElementById("dialog-close-btn").addEventListener("click", () => dialog.close());
        dialogBody.querySelectorAll("[data-open-sim]").forEach((btn) => {
          btn.addEventListener("click", () => {
            const sim = ITEM_BY_KEY.get(btn.dataset.openSim);
            if (sim) openDetail(sim);
          });
        });
        dialogBody.querySelectorAll("[data-filter-col]").forEach((btn) => {
          btn.addEventListener("click", () => {
            activeCollection = btn.dataset.filterCol;
            dialog.close();
            applyFilters();
          });
        });
        document.getElementById("copy-path-btn").addEventListener("click", async (ev) => {
          try {
            await navigator.clipboard.writeText(fullPath);
            ev.target.textContent = "Copied!";
            setTimeout(() => { ev.target.textContent = "Copy"; }, 1400);
          } catch {
            ev.target.textContent = "Select path";
          }
        });
        dialogBody.querySelectorAll("[data-set-status]").forEach((btn) => {
          btn.addEventListener("click", () => {
            const val = btn.dataset.setStatus;
            if (val) watchStatus[item.id] = val;
            else delete watchStatus[item.id];
            saveWatchStatus();
            updateRowStatusUI(item);
            updateHeaderStats();
            dialogBody.querySelectorAll("[data-set-status]").forEach((b) => {
              b.setAttribute("aria-pressed", String(b === btn));
            });
            if (statusSelect.value) applyFilters();
          });
        });

        dialog.showModal();
      }

      function handleCatalogClick(e) {
        const dot = e.target.closest("[data-cycle-status]");
        if (dot) {
          e.stopPropagation();
          const item = ITEM_BY_KEY.get(dot.dataset.cycleStatus);
          if (!item) return;
          const cur = getStatus(item);
          const next = STATUS_CYCLE[(STATUS_CYCLE.indexOf(cur) + 1) % STATUS_CYCLE.length];
          if (next) watchStatus[item.id] = next;
          else delete watchStatus[item.id];
          saveWatchStatus();
          updateRowStatusUI(item);
          updateHeaderStats();
          if (statusSelect.value) applyFilters();
          statusEl.textContent = `${item.title} marked as ${next ? STATUS_LABELS[next] : "Unwatched"}`;
          return;
        }
        const trigger = e.target.closest("[data-open]");
        if (trigger) {
          const item = ITEM_BY_KEY.get(trigger.dataset.open);
          if (item) openDetail(item);
          return;
        }
        const el = e.target.closest("[data-key]");
        if (el && !window.getSelection().toString()) {
          const item = ITEM_BY_KEY.get(el.dataset.key);
          if (item) openDetail(item);
        }
      }

      tbody.addEventListener("click", handleCatalogClick);
      gridView.addEventListener("click", handleCatalogClick);

      // Stats Modal
      function openStatsModal() {
        const rated = ITEMS.filter((x) => x.rating != null);
        const avgRating = rated.length
          ? (rated.reduce((sum, x) => sum + x.rating, 0) / rated.length).toFixed(2)
          : "—";
        const rtRated = ITEMS.filter((x) => x.rtScore != null);
        const avgRt = rtRated.length
          ? Math.round(rtRated.reduce((sum, x) => sum + x.rtScore, 0) / rtRated.length) + "%"
          : "—";
        const mcRated = ITEMS.filter((x) => x.mcScore != null);
        const avgMc = mcRated.length
          ? Math.round(mcRated.reduce((sum, x) => sum + x.mcScore, 0) / mcRated.length)
          : "—";

        const watched = ITEMS.filter((x) => getStatus(x) === "watched").length;
        const watching = ITEMS.filter((x) => getStatus(x) === "watching").length;
        const towatch = ITEMS.filter((x) => getStatus(x) === "towatch").length;
        const unwatched = ITEMS.length - watched - watching - towatch;
        const pct = (n) => `${((n / ITEMS.length) * 100).toFixed(1)}%`;

        const genreCounts = new Map();
        ITEMS.forEach((it) => (it.genres || []).forEach((g) => genreCounts.set(g, (genreCounts.get(g) || 0) + 1)));
        const topGenres = [...genreCounts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8);
        const maxG = topGenres[0]?.[1] || 1;

        const decades = [
          ["2020s", (y) => y >= 2020],
          ["2010s", (y) => y >= 2010 && y <= 2019],
          ["2000s", (y) => y >= 2000 && y <= 2009],
          ["1990s", (y) => y >= 1990 && y <= 1999],
          ["Classic (<1990)", (y) => y < 1990],
        ].map(([label, fn]) => [label, ITEMS.filter((it) => it.year && fn(it.year)).length]);
        const maxD = Math.max(...decades.map((d) => d[1]), 1);

        const dirCounts = new Map();
        DATA.movies.forEach((m) => (m.director || []).forEach((d) => dirCounts.set(d, (dirCounts.get(d) || 0) + 1)));
        const topDirs = [...dirCounts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 7);
        const maxDir = topDirs[0]?.[1] || 1;

        const srcCounts = new Map();
        DATA.movies.forEach((m) => {
          const s = (m.quality && m.quality.source) || "Other";
          srcCounts.set(s, (srcCounts.get(s) || 0) + 1);
        });
        const topSrc = [...srcCounts.entries()].sort((a, b) => b[1] - a[1]);
        const maxSrc = topSrc[0]?.[1] || 1;

        const topMovies = [...DATA.movies].filter((x) => x.rating != null).sort((a, b) => b.rating - a.rating || (b.votes || 0) - (a.votes || 0)).slice(0, 5);
        const topSeries = [...DATA.series].filter((x) => x.rating != null).sort((a, b) => b.rating - a.rating || (b.votes || 0) - (a.votes || 0)).slice(0, 5);

        const completeS = DATA.series.filter((s) => s.isComplete === true).length;
        const incompleteS = DATA.series.filter((s) => s.isComplete === false).length;

        const renderBars = (rows, max) => `<div class="bar-list">${rows.map(([lbl, cnt]) => `
          <div class="bar-row">
            <span class="bar-label" title="${esc(lbl)}">${esc(lbl)}</span>
            <div class="bar-track"><div class="bar-fill" style="width:${(cnt / max * 100).toFixed(1)}%"></div></div>
            <span class="bar-count">${cnt}</span>
          </div>
        `).join("")}</div>`;

        statsBody.innerHTML = `
          <div class="dialog-header">
            <div>
              <h1 class="dialog-title" id="stats-dialog-title">Library Insights</h1>
              <div class="dialog-meta">${DATA.stats.movieCount} movies · ${DATA.stats.seriesCount} series · ${DATA.stats.totalEpisodes.toLocaleString("en-US")} episodes</div>
            </div>
            <button type="button" class="dialog-close" id="stats-close-btn" aria-label="Close statistics" autofocus>×</button>
          </div>

          <div class="stats-kpi-grid">
            <div class="stats-kpi"><div class="stats-kpi-val">${avgRating}</div><div class="stats-kpi-lbl">Avg IMDb</div></div>
            <div class="stats-kpi"><div class="stats-kpi-val">${avgRt}</div><div class="stats-kpi-lbl">Avg RT</div></div>
            <div class="stats-kpi"><div class="stats-kpi-val">${avgMc}</div><div class="stats-kpi-lbl">Avg Metacritic</div></div>
            <div class="stats-kpi"><div class="stats-kpi-val">${DATA.stats.top250MovieCount || 0}M · ${DATA.stats.top250SeriesCount || 0}S</div><div class="stats-kpi-lbl">IMDb Top 250</div></div>
            <div class="stats-kpi"><div class="stats-kpi-val">${completeS}/${DATA.series.length}</div><div class="stats-kpi-lbl">Complete Series</div></div>
          </div>

          <div class="dialog-section">
            <h2>Watch Progress (${watched} of ${ITEMS.length} watched)</h2>
            <div class="progress-bar">
              <div style="width:${pct(watched)};background:#22c55e" title="Watched: ${watched}"></div>
              <div style="width:${pct(watching)};background:#3b82f6" title="Watching: ${watching}"></div>
              <div style="width:${pct(towatch)};background:#a855f7" title="To Watch: ${towatch}"></div>
            </div>
            <div style="font-size:12px;color:var(--text-faint)">Watched: ${watched} · Watching: ${watching} · To Watch: ${towatch} · Unwatched: ${unwatched}</div>
          </div>

          <div class="stats-two-col">
            <div class="dialog-section"><h2>Top Genres</h2>${renderBars(topGenres, maxG)}</div>
            <div class="dialog-section"><h2>Release Decades</h2>${renderBars(decades, maxD)}</div>
          </div>

          <div class="stats-two-col">
            <div class="dialog-section"><h2>Top Movie Directors</h2>${renderBars(topDirs, maxDir)}</div>
            <div class="dialog-section"><h2>Movie Sources (${incompleteS} incomplete series)</h2>${renderBars(topSrc, maxSrc)}</div>
          </div>

          <div class="dialog-section">
            <h2>Collections &amp; Franchises</h2>
            <div class="collection-chip-list">
              ${[...colMap.entries()].sort((a, b) => b[1] - a[1]).map(([name, cnt]) => `<button type="button" class="collection-link-btn" data-stats-col="${esc(name)}">${esc(name)} (${cnt})</button>`).join("")}
            </div>
          </div>

          <div class="stats-two-col">
            <div class="dialog-section">
              <h2>Top Rated Movies</h2>
              <div class="top-list">
                ${topMovies.map((it) => `<button type="button" class="top-item" data-stats-open="${it._key}"><span>${esc(it.title)}</span><strong style="color:var(--star)">★ ${it.rating.toFixed(1)}</strong></button>`).join("")}
              </div>
            </div>
            <div class="dialog-section">
              <h2>Top Rated Series</h2>
              <div class="top-list">
                ${topSeries.map((it) => `<button type="button" class="top-item" data-stats-open="${it._key}"><span>${esc(it.title)}</span><strong style="color:var(--star)">★ ${it.rating.toFixed(1)}</strong></button>`).join("")}
              </div>
            </div>
          </div>
        `;

        document.getElementById("stats-close-btn").addEventListener("click", () => statsDialog.close());
        statsBody.querySelectorAll("[data-stats-open]").forEach((btn) => {
          btn.addEventListener("click", () => {
            const item = ITEM_BY_KEY.get(btn.dataset.statsOpen);
            statsDialog.close();
            if (item) openDetail(item);
          });
        });
        statsBody.querySelectorAll("[data-stats-col]").forEach((btn) => {
          btn.addEventListener("click", () => {
            activeCollection = btn.dataset.statsCol;
            statsDialog.close();
            applyFilters();
          });
        });
        statsDialog.showModal();
      }

      document.getElementById("open-stats").addEventListener("click", openStatsModal);

      // Random Pick
      document.getElementById("random-pick").addEventListener("click", () => {
        const visibleRows = [...tbody.rows].filter((r) => !r.hidden);
        if (!visibleRows.length) return;
        const pick = visibleRows[Math.floor(Math.random() * visibleRows.length)];
        const item = ITEM_BY_KEY.get(pick.dataset.key);
        if (item) openDetail(item);
      });

      // Backup / Restore watch status JSON
      document.getElementById("backup-status").addEventListener("click", () => {
        const blob = new Blob([JSON.stringify(watchStatus, null, 2)], { type: "application/json" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "film-library-watch-status.json";
        a.click();
        URL.revokeObjectURL(a.href);
      });

      const restoreInput = document.getElementById("restore-input");
      document.getElementById("restore-status").addEventListener("click", () => restoreInput.click());
      restoreInput.addEventListener("change", async () => {
        const file = restoreInput.files?.[0];
        if (!file) return;
        try {
          const parsed = JSON.parse(await file.text());
          if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
            watchStatus = parsed;
            saveWatchStatus();
            ITEMS.forEach(updateRowStatusUI);
            updateHeaderStats();
            applyFilters();
            statusEl.textContent = "Watch status backup restored";
          }
        } catch {
          statusEl.textContent = "Invalid backup file";
        }
        restoreInput.value = "";
      });

      // Fallback light-dismiss when <dialog closedby> is unsupported
      if (!("closedBy" in HTMLDialogElement.prototype)) {
        for (const dlg of [dialog, statsDialog]) {
          const outside = (e) => {
            const r = dlg.getBoundingClientRect();
            return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
          };
          let pressedOutside = false;
          dlg.addEventListener("pointerdown", (e) => { pressedOutside = outside(e); });
          dlg.addEventListener("pointerup", (e) => { if (pressedOutside && outside(e)) dlg.close(); });
        }
      }

      // Theme toggle (persisted)
      const themeToggle = document.getElementById("theme-toggle");
      const savedTheme = localStorage.getItem("film-catalog-theme");
      if (savedTheme) document.documentElement.dataset.theme = savedTheme;
      themeToggle.addEventListener("click", () => {
        const current = document.documentElement.dataset.theme;
        const prefersDark = matchMedia("(prefers-color-scheme: dark)").matches;
        const isDark = current ? current === "dark" : prefersDark;
        const next = isDark ? "light" : "dark";
        document.documentElement.dataset.theme = next;
        localStorage.setItem("film-catalog-theme", next);
      });

      // CSV export
      document.getElementById("export-csv").addEventListener("click", () => {
        const headers = ["Type", "Title", "Year", "IMDb Rating", "IMDb Votes", "Rotten Tomatoes %", "Metacritic", "Top 250 Rank", "Quality", "Codec", "Bit Depth", "Edition", "Group", "Genres", "Seasons Summary", "Watch Status", "Plot", "Size", "Path"];
        const csvEsc = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
        const lines = [headers.join(",")];
        for (const row of tbody.rows) {
          if (row.hidden) continue;
          const it = ITEM_BY_KEY.get(row.dataset.key);
          const q = it.quality || {};
          lines.push([
            it.type,
            it.title,
            it.year ?? "",
            it.rating ?? "",
            it.votes ?? "",
            it.rtScore ?? "",
            it.mcScore ?? "",
            it.top250Rank ?? "",
            q.qualityLabel || "",
            q.codec || "",
            q.bitDepth || "",
            (q.editions || []).join("; "),
            q.group || "",
            (it.genres || []).join("; "),
            it.seasonsSummary || "",
            getStatus(it) || "unwatched",
            it.plot || "",
            it.sizeLabel,
            it.path,
          ].map(csvEsc).join(","));
        }
        const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "film-library.csv";
        a.click();
        URL.revokeObjectURL(a.href);
      });

      applyViewMode(viewMode);
    })();
  </script>
</body>
</html>
"""


def main():
    raw = DATA_JSON.read_text(encoding="utf-8")
    safe_json = raw.replace("</", "<\\/")
    html = HTML_TEMPLATE.replace("__CATALOG_JSON__", safe_json)
    OUTPUT_HTML.write_text(html, encoding="utf-8")
    size_kb = OUTPUT_HTML.stat().st_size / 1024
    print(f"Wrote {OUTPUT_HTML} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
