#!/usr/bin/env python3
"""Resolve Connpass users indirectly from participant or owner event results."""

from __future__ import annotations

from _connpass import bounded_api_count, build_common_parser, fail, fetch_events, json_dump, run_cli


def main() -> None:
    parser = build_common_parser("Search Connpass users indirectly from events.")
    parser.add_argument("--nickname", required=True, help="Nickname to search for.")
    parser.add_argument(
        "--role",
        choices=("participant", "owner"),
        default="participant",
        help="Search participant nickname or owner nickname in connpass v2.",
    )
    parser.add_argument("--count", type=int, default=10, help="Max user candidates to return. Must be 1..100.")
    args = parser.parse_args()

    if args.count < 1 or args.count > 100:
        fail("--count must be between 1 and 100.")

    param_name = "nickname" if args.role == "participant" else "owner_nickname"
    payload = fetch_events({param_name: args.nickname, "count": bounded_api_count(args.count, multiplier=3, minimum=30), "order": 2})
    events = payload.get("events")
    if not isinstance(events, list):
        fail("Connpass API payload did not contain an events list.")

    candidates: dict[tuple[object, object], dict[str, object]] = {}
    for event in events:
        key = (event.get("owner_id"), event.get("owner_nickname"))
        if key not in candidates:
            candidates[key] = {
                "owner_id": event.get("owner_id"),
                "nickname": event.get("owner_nickname"),
                "sample_event_id": event.get("id"),
                "sample_event_title": event.get("title"),
            }

    result = {"query": args.nickname, "role": args.role, "users": list(candidates.values())[: args.count]}
    if args.format == "json":
        json_dump(result)
        return

    if not result["users"]:
        print("No users found.")
        return
    for user in result["users"]:
        print(
            f"{user['nickname']} (owner_id={user['owner_id']}) "
            f"sample_event=[{user['sample_event_id']}] {user['sample_event_title']}"
        )


if __name__ == "__main__":
    run_cli(main)
