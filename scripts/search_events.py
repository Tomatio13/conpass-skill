#!/usr/bin/env python3
"""Search Connpass events with v2 API filters and optional local post-filters."""

from __future__ import annotations

from _connpass import (
    bounded_api_count,
    build_common_parser,
    fail,
    fetch_events,
    filter_events_by_area,
    filter_events_by_date,
    json_dump,
    normalize_event,
    parse_date,
    parse_prefecture,
    parse_yyyymm,
    parse_yyyymmdd,
    print_event_summary,
    run_cli,
)


def main() -> None:
    parser = build_common_parser("Search Connpass events.")
    parser.add_argument("--keyword", action="append", help="Connpass v2 keyword filter. Repeat to AND multiple values.")
    parser.add_argument("--keyword-or", action="append", help="Connpass v2 keyword_or filter. Repeat to OR multiple values.")
    parser.add_argument("--prefecture", type=parse_prefecture, help="Connpass v2 prefecture filter. Accepts codes like tokyo and Japanese names like 東京.")
    parser.add_argument("--group-id", type=int, action="append", help="Connpass v2 group_id filter. Repeat to pass multiple IDs.")
    parser.add_argument("--subdomain", action="append", help="Connpass v2 subdomain filter. Repeat to pass multiple values.")
    parser.add_argument("--ym", type=parse_yyyymm, action="append", help="Connpass v2 YYYYMM event month filter.")
    parser.add_argument("--ymd", type=parse_yyyymmdd, action="append", help="Connpass v2 YYYYMMDD event day filter.")
    parser.add_argument("--publish-ym", type=parse_yyyymm, action="append", help="Connpass v2 YYYYMM publish month filter.")
    parser.add_argument("--publish-ymd", type=parse_yyyymmdd, action="append", help="Connpass v2 YYYYMMDD publish day filter.")
    parser.add_argument("--area", help="Local post-filter applied to place/address/title/catch. Not a connpass API parameter.")
    parser.add_argument("--local-start-date", type=parse_date, help="Local inclusive post-filter start date (YYYY-MM-DD). Not a connpass API parameter.")
    parser.add_argument("--local-end-date", type=parse_date, help="Local inclusive post-filter end date (YYYY-MM-DD). Not a connpass API parameter.")
    parser.add_argument("--count", type=int, default=10, help="Max results to return after filtering. Must be 1..100.")
    parser.add_argument("--start", type=int, default=1, help="Connpass v2 start offset. Must be 1 or greater.")
    parser.add_argument(
        "--order",
        type=int,
        choices=(1, 2, 3),
        default=2,
        help="Connpass order: 1=updated, 2=start date, 3=newest.",
    )
    args = parser.parse_args()

    if args.count < 1 or args.count > 100:
        fail("--count must be between 1 and 100.")
    if args.start < 1:
        fail("--start must be 1 or greater.")
    if args.local_start_date and args.local_end_date and args.local_start_date > args.local_end_date:
        fail("--local-start-date must be earlier than or equal to --local-end-date.")
    if args.group_id and any(group_id < 1 for group_id in args.group_id):
        fail("--group-id values must be positive.")

    payload = fetch_events(
        {
            "keyword": args.keyword,
            "keyword_or": args.keyword_or,
            "prefecture": args.prefecture,
            "group_id": args.group_id,
            "subdomain": args.subdomain,
            "ym": args.ym,
            "ymd": args.ymd,
            "publish_ym": args.publish_ym,
            "publish_ymd": args.publish_ymd,
            "start": args.start,
            "count": bounded_api_count(args.count, multiplier=3, minimum=30),
            "order": args.order,
        }
    )
    events = payload.get("events")
    if not isinstance(events, list):
        fail("Connpass API payload did not contain an events list.")

    filtered = filter_events_by_date(events, args.local_start_date, args.local_end_date)
    filtered = filter_events_by_area(filtered, args.area)
    normalized = [normalize_event(event) for event in filtered[: args.count]]

    result = {
        "results_returned": len(normalized),
        "results_available": payload.get("results_available"),
        "results_start": payload.get("results_start"),
        "filters": {
            "keyword": args.keyword,
            "keyword_or": args.keyword_or,
            "prefecture": args.prefecture,
            "group_id": args.group_id,
            "subdomain": args.subdomain,
            "ym": args.ym,
            "ymd": args.ymd,
            "publish_ym": args.publish_ym,
            "publish_ymd": args.publish_ymd,
            "area": args.area,
            "local_start_date": args.local_start_date.isoformat() if args.local_start_date else None,
            "local_end_date": args.local_end_date.isoformat() if args.local_end_date else None,
            "start": args.start,
            "order": args.order,
        },
        "events": normalized,
    }

    if args.format == "json":
        json_dump(result)
        return
    print_event_summary(normalized)


if __name__ == "__main__":
    run_cli(main)
