#!/usr/bin/env python3
"""Search Connpass groups indirectly from the v2 group field."""

from __future__ import annotations

from _connpass import bounded_api_count, build_common_parser, fail, fetch_events, json_dump, parse_prefecture, run_cli


def main() -> None:
    parser = build_common_parser("Search Connpass groups indirectly from events.")
    parser.add_argument("--keyword", required=True, help="Keyword passed to Connpass event search.")
    parser.add_argument("--prefecture", type=parse_prefecture, help="Connpass v2 prefecture filter for the backing event search. Accepts codes like aichi and Japanese names like 愛知.")
    parser.add_argument("--count", type=int, default=10, help="Max groups to return. Must be 1..100.")
    args = parser.parse_args()

    if args.count < 1 or args.count > 100:
        fail("--count must be between 1 and 100.")

    payload = fetch_events(
        {
            "keyword": args.keyword,
            "prefecture": args.prefecture,
            "count": bounded_api_count(args.count, multiplier=5, minimum=50),
            "order": 2,
        }
    )
    events = payload.get("events")
    if not isinstance(events, list):
        fail("Connpass API payload did not contain an events list.")

    groups: dict[object, dict[str, object]] = {}
    for event in events:
        group = event.get("group")
        if not isinstance(group, dict):
            continue
        group_id = group.get("id")
        if group_id in groups:
            continue
        groups[group_id] = {
            "series_id": group_id,
            "subdomain": group.get("subdomain"),
            "title": group.get("title"),
            "url": group.get("url"),
            "sample_event_id": event.get("id"),
            "sample_event_title": event.get("title"),
            "sample_place": event.get("place"),
        }

    result = {"query": args.keyword, "prefecture": args.prefecture, "groups": list(groups.values())[: args.count]}
    if args.format == "json":
        json_dump(result)
        return

    if not result["groups"]:
        print("No groups found.")
        return
    for group in result["groups"]:
        print(
            f"[{group['series_id']}] {group['title']} "
            f"sample_event=[{group['sample_event_id']}] {group['sample_event_title']}"
        )


if __name__ == "__main__":
    run_cli(main)
