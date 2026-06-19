#!/usr/bin/env python3
"""Get one Connpass event by event ID."""

from __future__ import annotations

from _connpass import (
    build_common_parser,
    fail,
    fetch_events,
    json_dump,
    normalize_event,
    print_event_detail,
    run_cli,
)


def main() -> None:
    parser = build_common_parser("Get one Connpass event by event ID.")
    parser.add_argument("--event-id", type=int, required=True, help="Connpass event ID.")
    args = parser.parse_args()

    if args.event_id < 1:
        fail("--event-id must be positive.")

    payload = fetch_events({"event_id": args.event_id, "count": 1})
    events = payload.get("events")
    if not isinstance(events, list):
        fail("Connpass API payload did not contain an events list.")
    if not events:
        fail(f"Event {args.event_id} was not found.")

    event = normalize_event(events[0])
    if args.format == "json":
        json_dump(event)
        return
    print_event_detail(event)


if __name__ == "__main__":
    run_cli(main)
