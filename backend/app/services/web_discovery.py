"""Auto-Discovery Web Research Seeding service.

Given a user topic or policy question on Home, discovers candidate public web
articles (via optional Tavily Search API when `TAVILY_API_KEY` is configured,
plus keyless public Wikipedia MediaWiki Search and Hacker News Algolia story
search) so users can inspect titles/snippets/domains and explicitly select
which URLs to feed into CrowdLens's SSRF-hardened URL ingestion pipeline.

All outbound requests use pinned, validated public HTTPS connections from
`app.utils.url_fetcher`. Discovery never silently fetches full article bodies
or triggers LLM calls.
"""

from __future__ import annotations

import html
import json
import os
import re
import time
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import quote, urlencode, urlparse

from ..utils.url_fetcher import (
    USER_AGENT,
    _assert_public_host,
    _open_connection,
    _validated_url,
)

MAX_DISCOVERY_BYTES = 512 * 1024  # 512 KB per API JSON payload
DISCOVERY_TIMEOUT = 10  # seconds
MIN_QUERY_LEN = 3
MAX_QUERY_LEN = 300
DEFAULT_LIMIT = 5
MAX_LIMIT = 8

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")
_SKIP_DOMAINS = frozenset({
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "youtu.be",
    "twitter.com",
    "x.com",
    "news.ycombinator.com",
    "imgur.com",
    "i.imgur.com",
    "apps.apple.com",
    "play.google.com",
})
_SKIP_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp4", ".mp3", ".zip", ".tar.gz", ".exe")


class WebDiscoveryError(RuntimeError):
    """Raised when web source discovery fails or receives invalid input."""


def _clean_snippet(raw: Any, max_len: int = 240) -> str:
    text = html.unescape(_HTML_TAG_RE.sub(" ", str(raw or "")))
    text = _WHITESPACE_RE.sub(" ", text).strip()
    if len(text) <= max_len:
        return text
    cut = text[: max_len - 1]
    space = cut.rfind(" ")
    if space > max_len // 2:
        cut = cut[:space]
    return cut.rstrip(" ,;:-") + "…"


def _canonical_url_key(url: str) -> str:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower().removeprefix("www.")
    path = (parsed.path or "/").rstrip("/") or "/"
    query = f"?{parsed.query}" if parsed.query else ""
    return f"{host}{path}{query}"


def _is_usable_article_url(url: str) -> bool:
    try:
        parsed, host = _validated_url(url)
    except ValueError:
        return False
    lower_host = host.lower()
    if lower_host in _SKIP_DOMAINS:
        return False
    lower_path = (parsed.path or "").lower()
    if any(lower_path.endswith(ext) for ext in _SKIP_EXTENSIONS):
        return False
    return True


def _pinned_json_request(
    url: str,
    *,
    method: str = "GET",
    body: Optional[Dict[str, Any]] = None,
    extra_headers: Optional[Dict[str, str]] = None,
    timeout: float = DISCOVERY_TIMEOUT,
) -> Dict[str, Any]:
    """Perform a pinned, SSRF-validated HTTPS JSON request with bounded read."""
    parsed, host = _validated_url(url)
    addresses = _assert_public_host(host)
    conn = _open_connection(parsed, host, addresses[0])
    response = None
    deadline = time.monotonic() + timeout
    try:
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
            "Accept-Encoding": "identity",
        }
        payload_bytes: Optional[bytes] = None
        if body is not None:
            payload_bytes = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
            headers["Content-Length"] = str(len(payload_bytes))
        if extra_headers:
            headers.update(extra_headers)
        conn.request(method, path, body=payload_bytes, headers=headers)
        response = conn.getresponse()
        if response.status != 200:
            raise WebDiscoveryError(f"Discovery provider returned HTTP {response.status}")
        chunks: List[bytes] = []
        total = 0
        while True:
            if time.monotonic() > deadline:
                raise WebDiscoveryError("Discovery request timed out.")
            chunk = response.read(min(32768, MAX_DISCOVERY_BYTES + 1 - total))
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_DISCOVERY_BYTES:
                raise WebDiscoveryError("Discovery response exceeded byte limit.")
            chunks.append(chunk)
        raw = b"".join(chunks).decode("utf-8", errors="replace")
        parsed_json = json.loads(raw)
        if not isinstance(parsed_json, dict):
            raise WebDiscoveryError("Discovery response was not a JSON object.")
        return parsed_json
    except WebDiscoveryError:
        raise
    except Exception as exc:
        raise WebDiscoveryError(f"Discovery request failed: {exc}") from exc
    finally:
        if response is not None:
            response.close()
        conn.close()


def _search_tavily(
    query: str,
    limit: int,
    api_key: str,
    fetcher: Callable[..., Dict[str, Any]],
) -> List[Dict[str, Any]]:
    payload = fetcher(
        "https://api.tavily.com/search",
        method="POST",
        body={
            "api_key": api_key,
            "query": query,
            "search_depth": "basic",
            "max_results": min(limit, MAX_LIMIT),
            "include_answer": False,
        },
    )
    items: List[Dict[str, Any]] = []
    for row in payload.get("results") or []:
        if not isinstance(row, dict):
            continue
        url = str(row.get("url") or "").strip().replace(",", "%2C")
        if not _is_usable_article_url(url):
            continue
        domain = (urlparse(url).hostname or "").lower().removeprefix("www.")
        items.append({
            "url": url,
            "title": _clean_snippet(row.get("title") or domain, 140),
            "snippet": _clean_snippet(row.get("content") or "", 240),
            "domain": domain,
            "source_kind": "web",
            "published_at": str(row.get("published_date") or "").strip() or None,
        })
    return items


def _search_hn_algolia(
    query: str,
    limit: int,
    fetcher: Callable[..., Dict[str, Any]],
) -> List[Dict[str, Any]]:
    params = urlencode({
        "query": query,
        "tags": "story",
        "hitsPerPage": max(limit * 2, 8),
    })
    payload = fetcher(f"https://hn.algolia.com/api/v1/search?{params}")
    items: List[Dict[str, Any]] = []
    for hit in payload.get("hits") or []:
        if not isinstance(hit, dict):
            continue
        url = str(hit.get("url") or "").strip().replace(",", "%2C")
        if not _is_usable_article_url(url):
            continue
        domain = (urlparse(url).hostname or "").lower().removeprefix("www.")
        title = _clean_snippet(hit.get("title") or domain, 140)
        story_text = hit.get("story_text") or ""
        points = hit.get("points")
        comments = hit.get("num_comments")
        if story_text:
            snippet = _clean_snippet(story_text, 240)
        else:
            meta_bits = [f"Public article on {domain}"]
            if isinstance(points, int) and points > 0:
                meta_bits.append(f"{points} HN points")
            if isinstance(comments, int) and comments > 0:
                meta_bits.append(f"{comments} discussion comments")
            snippet = " · ".join(meta_bits)
        items.append({
            "url": url,
            "title": title,
            "snippet": snippet,
            "domain": domain,
            "source_kind": "article",
            "published_at": str(hit.get("created_at") or "").strip()[:10] or None,
        })
        if len(items) >= limit:
            break
    return items


def _search_wikipedia(
    query: str,
    limit: int,
    fetcher: Callable[..., Dict[str, Any]],
) -> List[Dict[str, Any]]:
    params = urlencode({
        "action": "query",
        "list": "search",
        "srsearch": query,
        "srlimit": min(limit, 5),
        "format": "json",
        "utf8": "1",
    })
    payload = fetcher(f"https://en.wikipedia.org/w/api.php?{params}")
    query_obj = payload.get("query") if isinstance(payload.get("query"), dict) else {}
    items: List[Dict[str, Any]] = []
    for row in query_obj.get("search") or []:
        if not isinstance(row, dict):
            continue
        title = str(row.get("title") or "").strip()
        if not title:
            continue
        slug = quote(title.replace(" ", "_"), safe="()_-.'")
        url = f"https://en.wikipedia.org/wiki/{slug}"
        if not _is_usable_article_url(url):
            continue
        items.append({
            "url": url,
            "title": f"{title} — Wikipedia",
            "snippet": _clean_snippet(row.get("snippet") or "", 240),
            "domain": "en.wikipedia.org",
            "source_kind": "wikipedia",
            "published_at": str(row.get("timestamp") or "").strip()[:10] or None,
        })
    return items


def discover_web_sources(
    query: str,
    *,
    limit: int = DEFAULT_LIMIT,
    fetcher: Optional[Callable[..., Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Discover candidate public web URLs for a scenario topic/question."""
    cleaned = _WHITESPACE_RE.sub(" ", str(query or "")).strip()
    if len(cleaned) < MIN_QUERY_LEN:
        raise ValueError(f"Enter at least {MIN_QUERY_LEN} characters to discover web sources.")
    if len(cleaned) > MAX_QUERY_LEN:
        raise ValueError(f"Discovery query must be at most {MAX_QUERY_LEN} characters.")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in cleaned):
        raise ValueError("Discovery query contains invalid control characters.")

    try:
        resolved_limit = max(1, min(int(limit), MAX_LIMIT))
    except (TypeError, ValueError):
        resolved_limit = DEFAULT_LIMIT

    http_fetch = fetcher or _pinned_json_request
    tavily_key = (os.environ.get("TAVILY_API_KEY") or "").strip()

    provider_jobs: List[Tuple[str, Callable[[], List[Dict[str, Any]]]]] = []
    if tavily_key:
        provider_jobs.append(
            ("tavily", lambda: _search_tavily(cleaned, resolved_limit, tavily_key, http_fetch))
        )
    provider_jobs.append(
        ("articles", lambda: _search_hn_algolia(cleaned, resolved_limit, http_fetch))
    )
    provider_jobs.append(
        ("wikipedia", lambda: _search_wikipedia(cleaned, max(2, min(3, resolved_limit)), http_fetch))
    )

    combined: List[Dict[str, Any]] = []
    seen_keys = set()
    providers_used: List[str] = []
    warnings: List[str] = []
    succeeded_any = False

    for name, fn in provider_jobs:
        if len(combined) >= resolved_limit:
            break
        try:
            found = fn()
            succeeded_any = True
            providers_used.append(name)
            for item in found:
                key = _canonical_url_key(item["url"])
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                combined.append(item)
                if len(combined) >= resolved_limit:
                    break
        except Exception as exc:
            warnings.append(f"{name}: {exc}")

    if not succeeded_any:
        raise WebDiscoveryError(
            "Could not reach public web discovery providers right now. "
            "Paste source URLs manually or upload local documents."
        )

    return {
        "query": cleaned,
        "sources": combined[:resolved_limit],
        "providers_used": providers_used,
        "warnings": warnings,
    }
