---
name: connpass-skill
description: Search Connpass events, event details, groups, nickname-based users, and nickname-based schedules directly from a local skill without relying on an external MCP server. Use when the user wants Japanese tech event discovery, Connpass event details, community discovery, or a participant or organizer schedule from Connpass.
compatibility: Requires Python 3 and CONNPASS_API_KEY for connpass API v2 requests.
---

# Connpass Skill

Use this skill when the user needs information that should come from Connpass rather than general web search.

## Trigger conditions

- Use this skill for Connpass event search by keyword, date, and optional area text.
- Use this skill for event detail lookup by event ID or a previously listed result.
- Use this skill for group discovery by keyword, including region names inside the keyword.
- Use this skill for nickname-based user lookup or nickname-based schedule lookup on Connpass.
- Do not use this skill for non-Connpass event platforms unless the user explicitly asks to compare sources.

## Core workflow

1. Classify the request as one of: event search, event detail, group discovery, user lookup, schedule lookup.
2. Normalize relative dates into explicit dates before calling a script.
3. Prefer script output in JSON when the result will be post-processed.
4. Run the narrowest script that matches the request.
5. For event search, relax filters in this order: date, area text, keyword.
6. For event detail, user lookup, group discovery, and schedule lookup, do not broaden identifiers silently; present compact candidate choices when resolution is ambiguous.
7. Return concise factual results first, then one next-step suggestion only when useful.

## Script routing

- Event discovery: `scripts/search_events.py`
- Event detail: `scripts/get_event.py`
- User lookup: `scripts/search_users.py`
- Group lookup: `scripts/search_groups.py`
- Schedule lookup: `scripts/get_schedule.py`
- Prefer `--format json` when another tool or follow-up step will consume the result.

## CLI usage

- Common option for every script: `--format json|text` (default: `json`)
- Before running scripts, export `CONNPASS_API_KEY` because connpass API v2 requires `X-API-Key`.
- Event discovery:
  `python3 scripts/search_events.py --keyword "AI" --prefecture 東京 --local-start-date 2026-07-01 --local-end-date 2026-07-31 --count 10 --order 2 --format json`
- Event detail:
  `python3 scripts/get_event.py --event-id 123456 --format json`
- User lookup:
  `python3 scripts/search_users.py --nickname alice --role participant --count 10 --format json`
- Group lookup:
  `python3 scripts/search_groups.py --keyword "Rust" --prefecture 愛知 --count 10 --format json`
- Schedule lookup:
  `python3 scripts/get_schedule.py --nickname alice --role participant --local-start-date 2026-07-01 --local-end-date 2026-07-31 --count 20 --format json`

## Prefecture values

- connpass API v2 の正式値は英字コード。
- スクリプトは英字コードと日本語名の両方を受け付ける。
- 公式の指定値:
  `online, hokkaido, aomori, iwate, miyagi, akita, yamagata, fukushima, ibaraki, tochigi, gunma, saitama, chiba, tokyo, kanagawa, yamanashi, nagano, niigata, toyama, ishikawa, fukui, gifu, shizuoka, aichi, mie, shiga, kyoto, osaka, hyogo, nara, wakayama, tottori, shimane, okayama, hiroshima, yamaguchi, tokushima, kagawa, ehime, kochi, fukuoka, saga, nagasaki, kumamoto, oita, miyazaki, kagoshima, okinawa`
- スクリプト独自の入力補助:
  `オンライン, 北海道, 青森, 岩手, 宮城, 秋田, 山形, 福島, 茨城, 栃木, 群馬, 埼玉, 千葉, 東京, 東京都, 神奈川, 山梨, 長野, 新潟, 富山, 石川, 福井, 岐阜, 静岡, 愛知, 三重, 滋賀, 京都, 大阪, 兵庫, 奈良, 和歌山, 鳥取, 島根, 岡山, 広島, 山口, 徳島, 香川, 愛媛, 高知, 福岡, 佐賀, 長崎, 熊本, 大分, 宮崎, 鹿児島, 沖縄`

## Supported API filters

- `search_events.py` の connpass API v2 直結引数:
  `--keyword`, `--keyword-or`, `--prefecture`, `--group-id`, `--subdomain`, `--ym`, `--ymd`, `--publish-ym`, `--publish-ymd`, `--count`, `--start`, `--order`
- ローカル後段フィルタ:
  `--area`, `--local-start-date`, `--local-end-date`
- `get_schedule.py` の `--local-start-date`, `--local-end-date` もローカル後段フィルタであり、connpass API の正式引数ではない。

## Failure handling

- If `CONNPASS_API_KEY` is missing, stop immediately and tell the user that connpass API v2 requires an API key.
- If the date is ambiguous, convert it into an explicit date range before execution.
- If event discovery returns empty results, retry once with fewer filters.
- If a user or event cannot be uniquely identified, present compact candidate choices.
- If the API returns `401`, tell the user to check `CONNPASS_API_KEY`.
- If the API returns `403` or `429`, tell the user to check API key scope and request rate before retrying.
- If the API times out or returns another error, report that the Connpass request failed and avoid fabricating data.
