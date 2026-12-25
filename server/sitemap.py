# -*- coding: utf-8 -*-
"""財報引擎 sitemap XML（由 API 即時產出，不依賴建置當下的 live 站）。"""

from __future__ import annotations

from datetime import date
from xml.sax.saxutils import escape

DEFAULT_ORIGIN = "https://fs.quantgems.com"

HUB_PATHS = (
    ("/", "1.0", "daily"),
    ("/financial-statements", "0.9", "daily"),
    ("/financial-screener", "0.9", "daily"),
)


def _url_entry(origin: str, path: str, lastmod: str, priority: str, changefreq: str) -> str:
    loc = escape(f"{origin.rstrip('/')}{path}")
    return "\n".join(
        [
            "  <url>",
            f"    <loc>{loc}</loc>",
            f"    <lastmod>{escape(lastmod)}</lastmod>",
            f"    <changefreq>{escape(changefreq)}</changefreq>",
            f"    <priority>{escape(priority)}</priority>",
            "  </url>",
        ]
    )


def build_sitemap_xml(
    origin: str,
    codes: list[str],
    *,
    today: str | None = None,
) -> str:
    lastmod = today or date.today().isoformat()
    seen: set[str] = set()
    entries = [_url_entry(origin, path, lastmod, pri, freq) for path, pri, freq in HUB_PATHS]
    for raw in codes:
        code = str(raw or "").strip().upper()
        if not code or code in seen:
            continue
        seen.add(code)
        entries.append(
            _url_entry(origin, f"/stock/{code}", lastmod, "0.7", "weekly"),
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(entries)
        + "\n</urlset>\n"
    )
