# Quotas, cost control and x402 status

A FELPRA answer that costs three calls when one would do is a design error: it burns a shared
per-IP quota, adds latency, and dilutes the answer with re-served cache. This file is the budgeting
reference.

## What is live right now (verified 2026-12-22)

| | Free (default) | Pro (`X-API-Key` or `Authorization: Bearer`) |
|---|---|---|
| Key required | No | Yes |
| Daily calls | 1,500 per **IP** | 50,000 per key |
| Burst | 60 / minute | 200 / minute |
| Price | Free | Not published; **metered billing starts only after the operator's public SLA gate**; early access by email to `contact@felpra.ai` |

Sources: `https://api.felpra.ai/pricing`, `https://api.felpra.ai/keys`,
`get_system_card().full_data.plans`, and the `X-RateLimit-*` headers on every response.

- Keys determine the rate-limit tier. Usage is attributed per key through a one-way fingerprint, the
  operator holds no payment details, and a leaked key is revoked and reissued on request.
- **x402 is not live.** There is no `402 Payment Required` challenge, no payment header, no per-call
  settlement endpoint, and no mention of x402 on `/pricing` or `/keys` as of 2026-12-22. Per-call
  stablecoin settlement for autonomous agents is the operator's stated direction, not an available
  feature. An agent must therefore **not** look for a 402 payment flow, must not send payment headers,
  and must not promise a user "the API will bill you per call". If a 402 ever appears, treat it as a
  non-payment error and report it exactly as returned.
- No SLA on any tier (`full_data.status.sla: "none"` on the system card). Plan for degradation, not uptime
  guarantees.

## How quota is counted

- Every `tools/call` decrements the daily counter by 1 (`X-RateLimit-Daily-Remaining` drops by one).
- `initialize` and `tools/list` were observed **not** to decrement it (2026-11-29). Handshakes and
  schema refreshes are effectively free — discover tools, do not probe them with `tools/call`.
- An errored call still reaches the server. A call that returns `truncated` or an empty section was
  paid for: re-calling with a wider `limit` usually pays twice for the same trim. Narrow instead.
- A Pro tool called on the free plan returns HTTP 403 with `error_code: tier_blocked_pro`; an
  operator-only tool returns `tier_blocked_internal`. Neither is worth a retry: answer from the tools
  `tools/list` shows.
- Only `get_account_status` needs a connected account; without one it returns HTTP 401
  `{"error_code": "account_required", "action": "connect_account", "retryable": true}`. Do not spend
  a call on it unless the user asks about their own plan or remaining quota.

## Quota signals to read, not guess

Every response carries:

- Headers: `X-RateLimit-Tier`, `X-RateLimit-Daily-Limit`, `X-RateLimit-Daily-Remaining`,
  `X-RateLimit-Minute-Remaining`.
- `_value_signals{tier_default, tier_default_limits{daily, minute}, data_freshness_seconds,
  what_pro_unlocks, pricing_url, key_signup_url, schema_version}`.
- HTTP 429 with `Retry-After` when a limit is hit. Wait that many seconds; never tight-loop retry.

Plan the remaining conversation from `daily-remaining`, not from a guess: below ~50 remaining, switch
to single-call Quick answers (`get_daily_brief` or one `get_symbol_context`) and say that the day's
quota is nearly spent.

## Respect the freshness TTL (the biggest saver)

Each response states how long it may be reused. Re-calling the identical tool with identical
arguments inside that window returns the same content for full price. Values as of 2026-12-22:

| Tool | `ai_summary_ttl_seconds` / `data_freshness_seconds` |
|---|---|
| `get_signals` | 60 s |
| `get_trade_history` | 30 s |
| `get_ledger_integrity`, `get_resolved_predictions`, `get_regime_changes` | 120 s |
| `get_daily_brief`, `explain_decision`, `get_active_predictions` | 300 s |
| `get_system_card` | 900 s |

`get_system_card` is served from a server cache of about 15 minutes (`meta.cache.age_sec`), the same
span as its 900 s summary TTL, so a re-call inside that window returns the same card.

Entity-context tools (`get_symbol_context`, `get_group_context`, `get_market_context`,
`get_macro_context`, `get_news_context`) carry no TTL field; they are assembled per request from
cached sources — `meta.cache.hit` / `cache.age_sec` and `meta.computed_at` tell you how fresh the
underlying computation is. For follow-up questions in the same session, reuse the earlier response
while `meta.computed_at` is minutes old, with the data time it carries, instead of calling again.

Also note the engine's own clocks: the position map is recomputed every 15 minutes for crypto and
every 5 minutes for stocks while the market is open (no new bars when closed), macro regimes daily. A
call 30 seconds after the previous one cannot contain a newer cycle.

## Cost-optimal call patterns

| Situation | Do | Don't |
|---|---|---|
| "How's the market?" | one `get_daily_brief` (all markets by default) | three market calls, or a whole-market `get_signals` scan |
| One symbol | one `get_symbol_context` | `get_signals` + `get_market_context` on top for a "what's the state" question |
| "Why?" | read `position_map.roles[].conditions` in the `get_symbol_context` response you hold | `explain_decision` — it describes the stopped engine |
| Sector rotation | one `get_market_context` with `limit: 25` (its groups), plus `get_regime_changes` for what moved | one `get_group_context` per sector |
| Scan many symbols | one `get_signals` for the market with `interval` and `bias_filter`, `limit` ≤ 50 | one `get_symbol_context` per symbol |
| "Can I trust the record?" | `get_ledger_integrity`, plus `get_resolved_predictions` for rows or a recomputation | calling Pro tools on the free plan to see whether they answer |
| Bulk prediction rows | page with `limit` 100–500 deliberately, follow `next_cursor` | fetching `limit: 500` "just in case" on every audit |
| Repeating a question in a chat | reuse the cached answer inside its TTL | "refreshing" to look diligent |

Budgets per question type are in the routing table in SKILL.md: a brief, one symbol or a "why" is 1
call, a rotation or macro answer 1–2, a record check 1–3. The system card is one extra call per
conversation.

Planning arithmetic on the free tier: 1,500 calls/day ≈ 1,500 single-call answers, or ≈ 500 record
checks with a recomputation. A single unlimited chat loop that re-calls `get_signals` every turn will
exhaust the day in under an hour.

## Multi-user and hosted-agent pitfalls

- The free tier is keyed by **IP**, so every user behind the same NAT, VPN, CI runner or serverless
  egress pool shares one 1,500/day bucket, and one noisy agent starves the rest. For a hosted agent or
  a team, request a Pro key (50,000/day per key) and attribute calls per tenant.
- Framework-level retries multiply cost: a tool timeout retried three times is three calls. Retry only
  on 429 (after `Retry-After`) or 5xx, with exponential backoff plus jitter, at most three attempts.
- Parallel fan-out (`Promise.all` over a watchlist) hits the 60/minute burst ceiling instantly in
  markets with many symbols. Serialise or batch by market.
- Never spread requests across IPs, rotate proxies, share one key across tenants, or scrape the
  endpoints to escape limits. The operator runs a public beta for AI agents; the correct move when
  quota is tight is a Pro key or a smaller answer.

## Degradation policy (when quota or the service fails)

1. Serve the last answer you hold, with its `computed_at` and an explicit "quota exhausted, this is
   the state as of {time}" note.
2. If the pipeline is degraded (`freshness.degraded_components`, `stale`, `late`), quote the figures
   with `data_age_seconds` and say freshness is degraded — do not silently substitute.
3. Never fabricate a number to fill a failed call. A missing figure is reported as missing.
4. On 429, wait `Retry-After`; if the remaining daily quota is 0, stop calling for the day.

## If a metered / x402 environment is enabled later

The skill should keep working unchanged in that world, with four extra rules:

1. **Verify before paying.** The ledger tools (`get_active_predictions`, `get_resolved_predictions`,
   `get_ledger_integrity`) are on the free plan today (`plans.free_includes`). Confirm that still
   holds in the system card, look at the free evidence first, then decide whether the metered call is
   worth it.
2. **One call, one answer.** With per-call pricing the Quick pattern is the default, and a Deep chain
   needs a reason the user would recognise.
3. **Agree the price ceiling with the user** before any paid call: which tools may be paid for, the
   maximum per call and per session, and what happens when the ceiling is reached. Never let an agent
   auto-pay silently in the user's name.
4. **Log every paid call** — tool, arguments, amount, response `request_id`, and what it changed in the
   answer — so the user can audit spend. If a payment challenge ever arrives that the user has not
   authorised, stop and report it instead of paying.

## Tier differences worth remembering when budgeting

| Capability | Free | Pro |
|---|---|---|
| Context tools, position map, news, regime changes (72 h / 720 h back) | yes | yes |
| Prediction ledger (open and resolved predictions, daily hash chain) | yes | yes |
| Measured hit-rate tables (macro prediction accuracy, signal and sector calibration, strategy leaderboard) | no | yes |
| `get_trade_history` | closed trades, 24 h after close | real-time + live positions and decision logs |
| Entity context links | only links that touch the requested entity | full correlation / lead-lag maps |
| Bulk export of prediction → trade → outcome | no | yes |
| Limits | 1,500/day per IP, 60/min | 50,000/day per key, 200/min |
