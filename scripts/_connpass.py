#!/usr/bin/env python3
"""Shared Connpass API helpers for local skill scripts."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import os
import sys
import textwrap
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable, NoReturn

API_BASE_URL = "https://connpass.com/api/v2/events/"
DEFAULT_TIMEOUT_SECONDS = 20
USER_AGENT = "connpass-skill/0.1 (+https://github.com/openai/codex)"
MAX_API_COUNT = 100
PREFECTURE_ALIASES = {
    "online": "online",
    "オンライン": "online",
    "北海道": "hokkaido",
    "青森": "aomori",
    "岩手": "iwate",
    "宮城": "miyagi",
    "秋田": "akita",
    "山形": "yamagata",
    "福島": "fukushima",
    "茨城": "ibaraki",
    "栃木": "tochigi",
    "群馬": "gunma",
    "埼玉": "saitama",
    "千葉": "chiba",
    "東京": "tokyo",
    "東京都": "tokyo",
    "神奈川": "kanagawa",
    "山梨": "yamanashi",
    "長野": "nagano",
    "新潟": "niigata",
    "富山": "toyama",
    "石川": "ishikawa",
    "福井": "fukui",
    "岐阜": "gifu",
    "静岡": "shizuoka",
    "愛知": "aichi",
    "三重": "mie",
    "滋賀": "shiga",
    "京都": "kyoto",
    "大阪": "osaka",
    "兵庫": "hyogo",
    "奈良": "nara",
    "和歌山": "wakayama",
    "鳥取": "tottori",
    "島根": "shimane",
    "岡山": "okayama",
    "広島": "hiroshima",
    "山口": "yamaguchi",
    "徳島": "tokushima",
    "香川": "kagawa",
    "愛媛": "ehime",
    "高知": "kochi",
    "福岡": "fukuoka",
    "佐賀": "saga",
    "長崎": "nagasaki",
    "熊本": "kumamoto",
    "大分": "oita",
    "宮崎": "miyazaki",
    "鹿児島": "kagoshima",
    "沖縄": "okinawa",
}


class ConnpassError(RuntimeError):
    """Raised when a Connpass request or normalization step fails."""


def build_common_parser(description: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "--format",
        choices=("json", "text"),
        default="json",
        help="Output format.",
    )
    return parser


def parse_date(value: str) -> dt.date:
    try:
        return dt.date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Invalid date '{value}'. Use YYYY-MM-DD."
        ) from exc


def parse_yyyymm(value: str) -> str:
    if re.fullmatch(r"\d{6}", value):
        return value
    raise argparse.ArgumentTypeError(f"Invalid year-month '{value}'. Use YYYYMM.")


def parse_yyyymmdd(value: str) -> str:
    if re.fullmatch(r"\d{8}", value):
        return value
    raise argparse.ArgumentTypeError(f"Invalid date '{value}'. Use YYYYMMDD.")


def parse_prefecture(value: str) -> str:
    normalized = value.strip().casefold()
    if normalized in PREFECTURE_ALIASES:
        return PREFECTURE_ALIASES[normalized]
    raise argparse.ArgumentTypeError(f"Invalid prefecture '{value}'. Use a connpass v2 code such as tokyo or a Japanese name such as 東京.")


def parse_datetime(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    normalized = value.replace("Z", "+00:00")
    try:
        parsed = dt.datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=dt.timezone.utc)
    return parsed


def current_api_key() -> str | None:
    return os.getenv("CONNPASS_API_KEY") or None


def require_api_key() -> str:
    api_key = current_api_key()
    if api_key:
        return api_key
    raise ConnpassError("CONNPASS_API_KEY is required because connpass API v2 rejects unauthenticated requests.")


def build_request(params: dict[str, Any]) -> urllib.request.Request:
    clean_params = {
        key: value
        for key, value in params.items()
        if value is not None and value != ""
    }
    query = urllib.parse.urlencode(clean_params, doseq=True)
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        "X-API-Key": require_api_key(),
    }
    return urllib.request.Request(f"{API_BASE_URL}?{query}", headers=headers)


def fetch_events(params: dict[str, Any]) -> dict[str, Any]:
    request = build_request(params)
    try:
        with urllib.request.urlopen(request, timeout=DEFAULT_TIMEOUT_SECONDS) as response:
            payload = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace").strip()
        if exc.code == 401:
            raise ConnpassError("Connpass API v2 rejected the request with HTTP 401. Check CONNPASS_API_KEY.") from exc
        if exc.code == 403:
            raise ConnpassError("Connpass API v2 rejected the request with HTTP 403. Check API key scope and request rate.") from exc
        if exc.code == 429:
            raise ConnpassError("Connpass API v2 rate limit exceeded (HTTP 429). Retry after waiting at least one second.") from exc
        raise ConnpassError(
            f"Connpass API request failed with HTTP {exc.code}: {truncate(detail, 160)}"
        ) from exc
    except urllib.error.URLError as exc:
        raise ConnpassError(f"Connpass API request failed: {exc.reason}") from exc

    try:
        parsed = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise ConnpassError("Connpass API returned non-JSON content.") from exc

    if not isinstance(parsed, dict):
        raise ConnpassError("Connpass API returned an unexpected payload shape.")
    return parsed


def json_dump(data: Any) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def truncate(value: str, limit: int) -> str:
    if len(value) <= limit:
        return value
    return value[: max(limit - 1, 0)] + "…"


def bounded_api_count(requested: int, *, multiplier: int, minimum: int) -> int:
    return min(max(requested * multiplier, minimum), MAX_API_COUNT)


def normalize_event(raw: dict[str, Any]) -> dict[str, Any]:
    started_at = parse_datetime(raw.get("started_at"))
    ended_at = parse_datetime(raw.get("ended_at"))
    group = raw.get("group") if isinstance(raw.get("group"), dict) else None

    return {
        "event_id": raw.get("id"),
        "title": raw.get("title"),
        "catch": raw.get("catch"),
        "description": raw.get("description"),
        "event_url": raw.get("url"),
        "image_url": raw.get("image_url"),
        "hash_tag": raw.get("hash_tag"),
        "started_at": raw.get("started_at"),
        "ended_at": raw.get("ended_at"),
        "published_at": raw.get("published_at"),
        "started_date": started_at.date().isoformat() if started_at else None,
        "ended_date": ended_at.date().isoformat() if ended_at else None,
        "limit": raw.get("limit"),
        "event_type": raw.get("event_type"),
        "open_status": raw.get("open_status"),
        "accepted": raw.get("accepted"),
        "waiting": raw.get("waiting"),
        "place": raw.get("place"),
        "address": raw.get("address"),
        "lat": raw.get("lat"),
        "lon": raw.get("lon"),
        "owner_id": raw.get("owner_id"),
        "owner_nickname": raw.get("owner_nickname"),
        "owner_display_name": raw.get("owner_display_name"),
        "series": {
            "id": group.get("id"),
            "subdomain": group.get("subdomain"),
            "title": group.get("title"),
            "url": group.get("url"),
        }
        if group
        else None,
        "updated_at": raw.get("updated_at"),
    }


def filter_events_by_date(
    events: list[dict[str, Any]],
    start_date: dt.date | None,
    end_date: dt.date | None,
) -> list[dict[str, Any]]:
    if start_date is None and end_date is None:
        return events

    filtered: list[dict[str, Any]] = []
    for event in events:
        started_at = parse_datetime(event.get("started_at"))
        event_date = started_at.date() if started_at else None
        if event_date is None:
            continue
        if start_date and event_date < start_date:
            continue
        if end_date and event_date > end_date:
            continue
        filtered.append(event)
    return filtered


def filter_events_by_area(
    events: list[dict[str, Any]],
    area: str | None,
) -> list[dict[str, Any]]:
    if not area:
        return events

    needle = area.casefold()
    filtered: list[dict[str, Any]] = []
    for event in events:
        haystacks = [
            str(event.get("place") or ""),
            str(event.get("address") or ""),
            str(event.get("title") or ""),
            str(event.get("catch") or ""),
        ]
        if any(needle in candidate.casefold() for candidate in haystacks):
            filtered.append(event)
    return filtered


@dataclass
class TextRow:
    left: str
    right: str


def print_event_summary(events: list[dict[str, Any]]) -> None:
    if not events:
        print("No events found.")
        return

    for event in events:
        parts = [
            f"[{event.get('event_id')}] {event.get('title') or '(no title)'}",
            event.get("started_at") or "date: unknown",
            event.get("place") or event.get("address") or "location: unknown",
            event.get("event_url") or "url: unavailable",
        ]
        print("\n".join(parts))
        print()


def print_event_detail(event: dict[str, Any]) -> None:
    rows = [
        TextRow("event_id", str(event.get("event_id") or "")),
        TextRow("title", str(event.get("title") or "")),
        TextRow("started_at", str(event.get("started_at") or "")),
        TextRow("ended_at", str(event.get("ended_at") or "")),
        TextRow("place", str(event.get("place") or "")),
        TextRow("address", str(event.get("address") or "")),
        TextRow("owner", str(event.get("owner_nickname") or "")),
        TextRow("status", str(event.get("open_status") or "")),
        TextRow("accepted", str(event.get("accepted") or "")),
        TextRow("waiting", str(event.get("waiting") or "")),
        TextRow("url", str(event.get("event_url") or "")),
    ]
    for row in rows:
        if row.right:
            print(f"{row.left}: {row.right}")
    description = str(event.get("description") or "")
    if description:
        print("description:")
        print(textwrap.shorten(" ".join(description.split()), width=400, placeholder="…"))


def fail(message: str) -> NoReturn:
    print(message, file=sys.stderr)
    raise SystemExit(1)


def run_cli(main_func: Callable[[], None]) -> None:
    try:
        main_func()
    except ConnpassError as exc:
        fail(str(exc))
