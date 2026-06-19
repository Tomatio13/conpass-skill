#!/usr/bin/env python3
"""Get a Connpass user's public schedule with optional local date post-filters."""

from __future__ import annotations

from _connpass import (
    bounded_api_count,
    build_common_parser,
    fail,
    fetch_events,
    filter_events_by_date,
    json_dump,
    normalize_event,
    parse_date,
    print_event_summary,
    run_cli,
)


def main() -> None:
    parser = build_common_parser("Get a Connpass user schedule.")
    parser.add_argument("--nickname", required=True, help="Connpass nickname.")
    parser.add_argument("--local-start-date", type=parse_date, help="Local inclusive post-filter start date (YYYY-MM-DD). Not a connpass API parameter.")
    parser.add_argument("--local-end-date", type=parse_date, help="Local inclusive post-filter end date (YYYY-MM-DD). Not a connpass API parameter.")
    parser.add_argument("--count", type=int, default=20, help="Max results to return after filtering. Must be 1..100.")
    parser.add_argument(
        "--role",
        choices=("participant", "owner"),
        default="participant",
        help="Interpret nickname as participant or owner.",
    )
    args = parser.parse_args()

    if args.count < 1 or args.count > 100:
        fail("--count must be between 1 and 100.")
    if args.local_start_date and args.local_end_date and args.local_start_date > args.local_end_date:
        fail("--local-start-date must be earlier than or equal to --local-end-date.")

    param_name = "nickname" if args.role == "participant" else "owner_nickname"
    payload = fetch_events(
        {
            param_name: args.nickname,
            "count": bounded_api_count(args.count, multiplier=3, minimum=30),
            "order": 2,
        }
    )
    events = payload.get("events")
    if not isinstance(events, list):
        fail("Connpass API payload did not contain an events list.")

    filtered = filter_events_by_date(events, args.local_start_date, args.local_end_date)
    normalized = [normalize_event(event) for event in filtered[: args.count]]
    result = {
        "nickname": args.nickname,
        "role": args.role,
        "results_returned": len(normalized),
        "events": normalized,
    }

    if args.format == "json":
        json_dump(result)
        return
    print_event_summary(normalized)


if __name__ == "__main__":
    run_cli(main)
